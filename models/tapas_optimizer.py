"""Bounded, reproducible NSGA-II for hypothetical TAPAS planning areas."""

from datetime import date
from time import perf_counter
from typing import Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator
from scipy.optimize import linprog

from models import tapas_inventory
from models.tapas_cooling import (
    CATALOGUE, Coefficient, CoolingRequest, Hours, Number, PositiveArea,
    location_context, record_effect,
)

NOTICE = ("Assumption-based optimisation. Results depend on supplied costs, physical assumptions "
          "and available intervention areas. Site-specific feasibility has not been verified.")
NAMES = tuple(CATALOGUE)
RESOURCES = (
    "installation_budget_inr", "maintenance_budget_inr_year", "water_budget_l",
    "total_area_m2", "roof_area_m2", "planting_area_m2", "pavement_area_m2",
    "water_site_area_m2", "ground_area_m2",
)
WEIGHTS = {"energy": 0.4, "installation": 0.3, "maintenance": 0.15, "water": 0.15}
LIMITATIONS = [
    "Energy terms are additive only for explicitly disjoint footprints with independent period-average responses.",
    "Roof options share the same roof budget. Planting and water-site options share the ground budget.",
    "Coupled temperature changes are unavailable. Single-measure temperature changes use the supplied Phase 3 coefficient.",
    "The optimiser uses area-proportional costs and water use. Fixed servicing costs and water loads are outside this model.",
    "Costs and physical inputs are hypothetical. The observed Landsat context is excluded from suitability and objective calculations.",
    "The reported frontier is non-dominated among evaluated allocations. The continuous global frontier is approximated.",
]


class Limits(BaseModel):
    model_config = ConfigDict(extra="forbid")
    installation_budget_inr: Number = Field(ge=0, le=1e16)
    maintenance_budget_inr_year: Number = Field(ge=0, le=1e16)
    water_budget_l: Number = Field(ge=0, le=1e13)
    total_area_m2: Number = Field(ge=0, le=1e12)
    roof_area_m2: Number = Field(ge=0, le=1e12)
    planting_area_m2: Number = Field(ge=0, le=1e12)
    pavement_area_m2: Number = Field(ge=0, le=1e12)
    water_site_area_m2: Number = Field(ge=0, le=1e12)
    ground_area_m2: Number = Field(ge=0, le=1e12)


class Allocation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    min_area_m2: Number = Field(default=0, ge=0, le=1e12)
    max_area_m2: Number = Field(ge=0, le=1e12)
    installation_cost_inr_m2: Number = Field(ge=0, le=1e7)
    maintenance_cost_inr_m2_year: Number = Field(ge=0, le=1e7)
    physical: dict[str, Number]

    @model_validator(mode="after")
    def check_bounds(self):
        if self.min_area_m2 > self.max_area_m2:
            raise ValueError("Minimum treated area exceeds maximum")
        return self


class OptimizationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["assumption_based", "data_supported"] = "assumption_based"
    mapped_limits: StrictBool = False
    grid_id: str | None = Field(default=None, min_length=1, max_length=100)
    cluster_id: str | None = Field(default=None, min_length=1, max_length=100)
    observation_date: date | None = None
    reference_area_m2: PositiveArea = Field(ge=0.001)
    period_hours: Hours = 6
    heat_transfer_w_m2_k: Coefficient | None = None
    assume_disjoint_independent: StrictBool = False
    limits: Limits
    interventions: dict[str, Allocation] = Field(min_length=1, max_length=5)
    min_treated_area_m2: Number = Field(default=0, ge=0, le=1e12)
    min_energy_reduction_w_m2: Number = Field(default=0, ge=0, le=1e8)
    population_size: int = Field(default=36, strict=True, ge=8, le=96)
    generations: int = Field(default=24, strict=True, ge=1, le=80)
    seed: int = Field(default=42, strict=True, ge=0, le=2**32 - 1)

    @model_validator(mode="after")
    def check_request(self):
        if self.mapped_limits and (self.mode != "assumption_based" or not self.grid_id):
            raise ValueError("Mapped limits require assumption-based optimisation and one observed grid")
        if self.grid_id and self.cluster_id:
            raise ValueError("Select one observed grid or cluster")
        if self.limits.total_area_m2 > self.reference_area_m2:
            raise ValueError("Total available area must fit inside the reference footprint")
        for name, option in self.interventions.items():
            if name not in CATALOGUE:
                raise ValueError(f"Unknown intervention: {name}")
            expected = set(CATALOGUE[name]["parameters"]) - {
                "available_area_m2", "available_water_l", "maintenance_water_l",
            }
            if set(option.physical) != expected:
                raise ValueError(f"{name} physical inputs must be exactly: {', '.join(sorted(expected))}")
        return self


def coefficients(request, names):
    """Get area-proportional objectives by evaluating Phase 3 at one treated m²."""
    rows, temperatures = [], []
    for name in names:
        option = request.interventions[name]
        params = dict(option.physical, installation_cost_inr_m2=option.installation_cost_inr_m2,
                      maintenance_cost_inr_m2_year=option.maintenance_cost_inr_m2_year,
                      treated_fraction=1, available_area_m2=min(1, request.reference_area_m2))
        if "available_water_l" in CATALOGUE[name]["parameters"]:
            # Evaluate unit-area demand separately from the shared portfolio water limit.
            params["available_water_l"] = 1e13
        scenario = CoolingRequest(mode="assumption_based", period_hours=request.period_hours,
                                  heat_transfer_w_m2_k=request.heat_transfer_w_m2_k,
                                  analysis_area_m2=request.reference_area_m2,
                                  interventions=[{"type": name, "parameters": params}])
        item = scenario.interventions[0]
        effect = record_effect(item, item.parameters, request.reference_area_m2, scenario)
        if effect["feasibility_status"] != "conditional":
            raise ValueError(f"Invalid physical inputs for {name}: {effect['constraints']}")
        area = effect["treated_area_m2"]
        rows.append([effect["delta_surface_energy_w_m2"] / area,
                     effect["installation_cost_inr"] / area,
                     effect["maintenance_cost_inr_year"] / area,
                     effect["water_demand_l_per_period"] / area])
        temp = effect["conditional_surface_temperature_change_c"]
        temperatures.append(np.nan if temp is None else -temp / area)
    return np.array(rows), np.array(temperatures)


def constraint_matrix(request, names, rates):
    def indicator(*allowed):
        return np.array([name in allowed for name in names], dtype=float)

    matrix = np.vstack([
        rates[:, 1:].T, np.ones(len(names)), indicator("cool_roofs", "green_roofs"),
        indicator("tree_cover"), indicator("reflective_pavements"), indicator("water_cooling"),
        indicator("tree_cover", "water_cooling"), -np.ones(len(names)), rates[:, 0],
    ])
    limits = [getattr(request.limits, key) for key in RESOURCES]
    rhs = np.array([*limits, -request.min_treated_area_m2, -request.min_energy_reduction_w_m2])
    return matrix, rhs


def dominance(values, other):
    return ((values[:, None] <= other[None, :]).all(axis=2)
            & (values[:, None] < other[None, :]).any(axis=2))


def non_dominated_sort(scores, violations):
    """Deb constraint dominance: feasible before infeasible, then lower violation."""
    feasible = violations == 0
    pairwise = dominance(scores, scores)
    wins = (
        (feasible[:, None] & ~feasible[None, :])
        | (feasible[:, None] & feasible[None, :] & pairwise)
        | (~feasible[:, None] & ~feasible[None, :] & (violations[:, None] < violations[None, :]))
    )
    count = wins.sum(axis=0)
    fronts = []
    while (count == 0).any():
        front = np.flatnonzero(count == 0)
        fronts.append(front)
        count[front] = -1
        count -= wins[front].sum(axis=0)
    return fronts


def crowding_distance(scores):
    size = len(scores)
    distances = np.zeros(size)
    if size <= 2:
        return np.full(size, np.inf)
    for column in scores.T:
        order = np.argsort(column, kind="stable")
        spread = column[order[-1]] - column[order[0]]
        if spread > 0:
            distances[order[[0, -1]]] = np.inf
            distances[order[1:-1]] += (column[order[2:]] - column[order[:-2]]) / spread
    return distances


def unique_allocations(rows):
    """Deduplicate to eight decimal places without rounding returned areas."""
    _, indices = np.unique(np.round(rows, 8), axis=0, return_index=True)
    return rows[np.sort(indices)]


def pareto_indices(scores):
    """Return indices non-dominated among all supplied feasible objective vectors."""
    return np.concatenate([
        offset + np.flatnonzero(~dominance(scores, scores[offset:offset + 128]).any(axis=0))
        for offset in range(0, len(scores), 128)
    ]) if len(scores) else np.empty(0, dtype=int)


def evolve(request, rates, matrix, rhs, low, high):
    rng = np.random.default_rng(request.seed)
    size, dimension = request.population_size, len(low)
    scale = np.maximum(np.abs(rhs), 1)
    normalized = matrix / scale[:, None]
    caps = rhs / scale
    upper = normalized[:len(RESOURCES)]
    resource_caps = caps[:len(RESOURCES)]
    groups = [np.arange(dimension)] if request.assume_disjoint_independent else [
        np.array([axis]) for axis in range(dimension)
    ]
    seeds, viable_groups = [], []
    for group in groups:
        bounds = [(low[i], high[i]) if i in group else (low[i], 0.0) for i in range(dimension)]
        if any(a > b for a, b in bounds):
            continue
        sample = linprog(rates[:, 0], A_ub=normalized, b_ub=caps, bounds=bounds, method="highs")
        if sample.status == 2:
            continue
        if not sample.success:
            raise RuntimeError(f"Feasibility solver did not converge: {sample.message}")
        viable_groups.append(group)
        seeds.append(sample.x)
        for objective in [np.ones(dimension), *rates[:, 1:].T]:
            sample = linprog(objective, A_ub=normalized, b_ub=caps, bounds=bounds, method="highs")
            if sample.success:
                seeds.append(sample.x)
    if not seeds:
        return np.empty((0, dimension)), 0

    evaluated = []

    def violations(rows):
        excess = rows @ normalized.T - caps
        return np.maximum(excess - 1e-9, 0).sum(axis=1)

    def repair(rows):
        if not request.assume_disjoint_independent:
            for row in rows:
                group = viable_groups[rng.integers(len(viable_groups))]
                active = np.flatnonzero(row > 1e-8)
                if len(active) == 1 and any(np.array_equal(active, option) for option in viable_groups):
                    continue
                row[~np.isin(np.arange(dimension), group)] = 0
        extra = np.maximum(rows - low, 0)
        impact = extra @ upper.T
        ratios = np.full_like(impact, np.inf)
        np.divide(np.maximum(resource_caps - upper @ low, 0), impact, out=ratios, where=impact > 0)
        return low + extra * np.minimum(1, ratios.min(axis=1))[:, None]

    population = repair(rng.uniform(low, high, size=(size, dimension)))
    anchors = unique_allocations(np.array(seeds))
    population[:min(size, len(anchors))] = anchors[:size]
    evaluated.append(anchors)
    evaluated.append(population)
    for _ in range(request.generations):
        objectives = population @ rates
        fronts = non_dominated_sort(objectives, violations(population))
        rank = np.empty(size, dtype=int)
        crowding = np.empty(size)
        for i, front in enumerate(fronts):
            rank[front] = i
            crowding[front] = crowding_distance(objectives[front])
        a, b = rng.integers(size, size=(2, 2 * size))
        best = (rank[a] < rank[b]) | ((rank[a] == rank[b]) & (crowding[a] >= crowding[b]))
        parents = population[np.where(best, a, b)]
        mix = rng.random((size, dimension))
        children = mix * parents[:size] + (1 - mix) * parents[size:]
        mutate = rng.random(children.shape) < 1 / dimension
        children += mutate * rng.normal(0, 0.15, children.shape) * (high - low)
        children = repair(np.clip(children, low, high))
        evaluated.append(children)
        combined = np.vstack((population, children))
        objectives = combined @ rates
        survivors = []
        for front in non_dominated_sort(objectives, violations(combined)):
            space = size - len(survivors)
            order = np.argsort(-crowding_distance(objectives[front]), kind="stable") if len(front) > space else slice(None)
            survivors.extend(front[order][:space])
            if len(survivors) == size:
                break
        population = combined[survivors]
    all_rows = unique_allocations(np.vstack(evaluated))
    feasible = all_rows[violations(all_rows) == 0]
    return feasible, len(all_rows)


def recommended(solutions):
    candidates = [solution for solution in solutions
                  if solution["energy_reduction_w_m2"] > 1e-12 and solution["treated_area_m2"] > 1e-8]
    if not candidates:
        return {}
    values = np.array([[-s["energy_reduction_w_m2"], s["installation_cost_inr"],
                        s["annual_maintenance_inr"], s["water_demand_l"]] for s in candidates], dtype=float)
    normalized = np.zeros_like(values)
    spread = np.ptp(values, axis=0)
    np.divide(values - values.min(axis=0), spread, out=normalized, where=spread > 0)
    choices = {
        "maximum_cooling": (np.lexsort((values[:, 1], values[:, 0]))[0], "Highest energy reduction, then lowest installation cost."),
        "lowest_cost": (np.lexsort((values[:, 0], values[:, 1]))[0], "Lowest installation cost among positive-cooling portfolios that meet the request minima."),
        "balanced": (np.argmin(normalized @ np.array(list(WEIGHTS.values()))),
                     "Lowest weighted min–max-normalised score among positive-cooling frontier portfolios."),
        "water_efficient": (np.lexsort((values[:, 1], values[:, 0], values[:, 3]))[0],
                            "Lowest water demand, then highest energy reduction and lowest installation cost."),
    }
    return {name: {"solution_id": candidates[index]["solution_id"], "selection_rule": rule}
            for name, (index, rule) in choices.items()}


def optimize(city, request):
    start = perf_counter()
    context, frame, _ = location_context(city, request.grid_id, request.cluster_id, request.observation_date)
    result = {
        "status": "infeasible", "method": "NSGA-II (NumPy)", "city": city, "mode": request.mode,
        "label": NOTICE, "location_bound": False,
        "site_data_status": "verified_site_predictors_unavailable",
        "observed_context": {key: value for key, value in context.items() if key not in ("clusters", "grid_ids")},
        "solutions": [], "recommendations": {}, "pareto_solution_count": 0,
        "feasible_solution_count": 0, "evaluated_solution_count": 0,
        "assumptions": request.model_dump(mode="json"), "balance_weights": WEIGHTS,
        "units": {"area": "m²", "energy": "W/m² of reference area", "installation": "INR",
                  "maintenance": "INR/year", "water": "L per analysis period", "temperature": "°C (surface)"},
        "limitations": LIMITATIONS,
    }
    if request.mode == "data_supported":
        result.update(status="verified_inputs_unavailable",
                      reason="Current city datasets lack verified site predictors and spatial resource allocations.",
                      execution_seconds=perf_counter() - start)
        return result
    names = [name for name in NAMES if name in request.interventions]
    low = np.array([request.interventions[name].min_area_m2 for name in names])
    high = np.array([request.interventions[name].max_area_m2 for name in names])
    rates, temperature = coefficients(request, names)
    matrix, rhs = constraint_matrix(request, names, rates)
    if request.mapped_limits:
        inventory = tapas_inventory.evidence(city, frame)
        result["surface_inventory"] = {key: value for key, value in inventory.items() if key != "features"}
        result["site_data_status"] = "mapped_candidate_limits" if inventory["source"] else "mapped_limits_unavailable"
        if not inventory["source"]:
            result.update(reason="Mapped infrastructure is unavailable for this grid.",
                          execution_seconds=perf_counter() - start)
            return result
        if not any(inventory["screens"][name]["candidate_area_m2"] for name in names):
            result.update(reason="No mapped candidate area supports the selected interventions.",
                          execution_seconds=perf_counter() - start)
            return result
        for index, name in enumerate(names):
            cap = inventory["screens"][name]["candidate_area_m2"]
            high[index] = min(high[index], cap or 0)
        for budget, surface in (("roof_area_m2", "roof"), ("planting_area_m2", "park"),
                                ("pavement_area_m2", "pavement"), ("water_site_area_m2", None)):
            index = RESOURCES.index(budget)
            rhs[index] = min(rhs[index], inventory["candidate_limits_m2"].get(surface) or 0)
        if (low > high).any():
            result.update(reason="An intervention minimum exceeds its mapped candidate limit.",
                          execution_seconds=perf_counter() - start)
            return result
    feasible, evaluated = evolve(request, rates, matrix, rhs, low, high)
    result.update(feasible_solution_count=len(feasible), evaluated_solution_count=evaluated)
    if not len(feasible):
        result.update(reason="No allocation satisfies the supplied bounds, resource caps and minimum requirements.",
                      execution_seconds=perf_counter() - start)
        return result
    scores = feasible @ rates
    indices = pareto_indices(scores)
    indices = sorted(indices, key=lambda i: (scores[i, 0], *scores[i, 1:], *feasible[i]))
    solutions = []
    for ordinal, index in enumerate(indices, 1):
        row, score = feasible[index], scores[index]
        live = np.flatnonzero(row > 0)
        surface_change = float(row[live[0]] * temperature[live[0]]) if len(live) == 1 and np.isfinite(
            temperature[live[0]]) else None
        residual = rhs - matrix @ row
        solutions.append({
            "solution_id": f"S{ordinal:04d}", "allocations_m2": dict(zip(names, row.tolist())),
            "mode": request.mode, "site_data_status": result["site_data_status"],
            "treated_area_m2": float(row.sum()), "energy_reduction_w_m2": float(-score[0]),
            "conditional_surface_cooling_c": surface_change,
            "installation_cost_inr": float(score[1]), "annual_maintenance_inr": float(score[2]),
            "water_demand_l": float(score[3]),
            "installation_budget_utilisation_pct": float(100 * score[1] / rhs[0]) if rhs[0] else None,
            "constraints_satisfied": True,
            "constraint_slack": dict(zip((*RESOURCES, "min_treated_area_m2", "min_energy_reduction_w_m2"),
                                         residual.tolist())),
        })
    result.update(status="ok", solutions=solutions, pareto_solution_count=len(solutions),
                  recommendations=recommended(solutions), execution_seconds=perf_counter() - start)
    return result


def example_request():
    return {
        "reference_area_m2": 1000, "period_hours": 6, "heat_transfer_w_m2_k": 20,
        "assume_disjoint_independent": True, "min_treated_area_m2": 50,
        "population_size": 36, "generations": 24, "seed": 42,
        "limits": dict(zip(RESOURCES, (80000, 10000, 140, 350, 220, 200, 180, 100, 220))),
        "interventions": {
            name: {"min_area_m2": 0, "max_area_m2": 150,
                   "installation_cost_inr_m2": cost, "maintenance_cost_inr_m2_year": upkeep,
                   "physical": {key: field["example"] for key, field in CATALOGUE[name]["parameters"].items()
                                if key not in ("available_area_m2", "available_water_l", "maintenance_water_l")}}
            for name, cost, upkeep in zip(NAMES, (650, 400, 1000, 300, 550), (60, 40, 150, 30, 100))
        },
    }
