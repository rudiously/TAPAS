"""Conditional solar and latent heat calculations for TAPAS scenarios."""

from datetime import date
import json
from typing import Annotated, Literal

import geopandas as gpd
import numpy as np
from pydantic import StrictBool, BaseModel, ConfigDict, Field, model_validator

from models import tapas_inventory
from models.tapas_hotspots import PHASE1_STATUS, QA_NOTICE, city_analysis_root, load_city_observations
from pipeline.config import CITIES
from pipeline.tapas_real import REAL_ROOT, TARGET, city_crs

ASSUMPTION_NOTICE = "Assumption-based cooling scenario — not a validated site-specific prediction."
LATENT_HEAT_J_KG = 2.45e6
LIMITATIONS = [
    "Flux changes are averaged over the analysis area and the specified period.",
    "The reduced energy balance omits storage, advection and changes in longwave radiation.",
    "Any temperature change is a conditional surface-temperature response. Air temperature and thermal comfort are outside the model.",
    "Cost inputs are illustrative assumptions in INR, with annual maintenance reported separately.",
]
Number = Annotated[float, Field(strict=True, allow_inf_nan=False)]
PositiveArea = Annotated[Number, Field(gt=0, le=1e12)]
Hours = Annotated[Number, Field(ge=0.25, le=24)]
Coefficient = Annotated[Number, Field(ge=1, le=200)]


def parameter(label, minimum, maximum, example, step, verified_column=None):
    return {"label": label, "min": minimum, "max": maximum, "example": example,
            "step": step, "verified_column": verified_column}


COMMON = {
    "treated_fraction": parameter("Fraction of available surface treated", 0, 1, 0.5, 0.01),
    "installation_cost_inr_m2": parameter("Installation cost (₹/m² treated)", 0, 1e7, 500, 1),
    "maintenance_cost_inr_m2_year": parameter("Annual maintenance (₹/m² treated/year)", 0, 1e7, 50, 1),
}
SOLAR = {
    "solar_w_m2": parameter("Mean incoming shortwave (W/m²)", 0, 1500, 600, 1,
                            "incoming_solar_w_m2"),
}
WATER = {
    "evaporation_mm": parameter("Additional evaporation or ET (mm per period)", 0, 50, 1, 0.01),
    "water_efficiency": parameter("Fraction of supplied water evaporated", 0.01, 1, 0.8, 0.01),
    "available_water_l": parameter("Available water (L per period)", 0, 1e13, 1000, 1,
                                   "available_water_l_per_period"),
}


def area(label, column):
    return {"available_area_m2": parameter(label, 0, 1e12, 200, 1, column)}


def albedo(label, column):
    return {
        "existing_albedo": parameter(f"Existing {label} albedo", 0, 1, 0.2, 0.01, column),
        "proposed_albedo": parameter(f"Proposed {label} albedo", 0, 1, 0.6, 0.01),
    }


CATALOGUE = {
    "tree_cover": {
        "label": "Urban tree cover", "surface_pool": "ground",
        "parameters": {**area("Available planting area (m²)", "plantable_area_m2"), **SOLAR, **WATER,
                       "existing_albedo": parameter("Ground albedo beneath new canopy", 0, 1, 0.2,
                                                    0.01, "planting_ground_albedo"),
                       "shade_fraction": parameter("Shortwave blocked over mature canopy footprint", 0, 1, 0.5, 0.01),
                       "maturity_fraction": parameter("Fraction of planned canopy maturity", 0, 1, 0.75, 0.01)},
    },
    "cool_roofs": {
        "label": "Cool roofs", "surface_pool": "roof",
        "parameters": {**area("Available roof area (m²)", "available_roof_area_m2"),
                       **albedo("roof", "roof_albedo"), **SOLAR},
    },
    "green_roofs": {
        "label": "Green roofs", "surface_pool": "roof",
        "parameters": {**area("Suitable roof area (m²)", "suitable_green_roof_area_m2"), **WATER},
    },
    "reflective_pavements": {
        "label": "Reflective pavements", "surface_pool": "pavement",
        "parameters": {**area("Available pavement area (m²)", "available_pavement_area_m2"),
                       **albedo("pavement", "pavement_albedo"), **SOLAR},
    },
    "water_cooling": {
        "label": "Water-based cooling", "surface_pool": "ground",
        "parameters": {**area("Available land for water cooling (m²)", "available_water_site_area_m2"),
                       **WATER,
                       "maintenance_water_l": parameter("Extra service water (L per period)", 0, 1e13, 0, 1)},
    },
}


class Intervention(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["tree_cover", "cool_roofs", "green_roofs", "reflective_pavements", "water_cooling"]
    parameters: dict[str, Number]


class CoolingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["assumption_based", "data_supported"]
    mapped_limits: StrictBool = False
    grid_id: str | None = Field(None, min_length=1, max_length=100)
    cluster_id: str | None = Field(None, min_length=1, max_length=100)
    observation_date: date | None = None
    analysis_area_m2: PositiveArea | None = None
    period_hours: Hours
    heat_transfer_w_m2_k: Coefficient | None = None
    low_heat_transfer_w_m2_k: Coefficient | None = None
    high_heat_transfer_w_m2_k: Coefficient | None = None
    interventions: list[Intervention] = Field(min_length=1, max_length=5)

    @model_validator(mode="after")
    def validate_scenario(self):
        if self.mapped_limits and (self.mode != "assumption_based" or not self.grid_id):
            raise ValueError("Mapped limits require an assumption-based scenario and one observed grid")
        if self.grid_id is not None and self.cluster_id is not None:
            raise ValueError("Select either a grid or a cluster")
        if not self.grid_id and not self.cluster_id and self.observation_date and self.mode == "data_supported":
            raise ValueError("An observation date alone does not identify a calculation location")
        if self.mode == "assumption_based" and self.analysis_area_m2 is None:
            raise ValueError("Supply the hypothetical analysis area")
        if self.mode == "data_supported" and self.analysis_area_m2 is not None:
            raise ValueError("Data-supported area is calculated from selected cell geometry")
        if len({item.type for item in self.interventions}) != len(self.interventions):
            raise ValueError("Each intervention can appear only once")
        low, central, high = (self.low_heat_transfer_w_m2_k, self.heat_transfer_w_m2_k,
                              self.high_heat_transfer_w_m2_k)
        if (low is not None or high is not None) and (
            None in (low, central, high) or not low <= central <= high
        ):
            raise ValueError("Provide ordered low, central and high heat-transfer coefficients")
        for item in self.interventions:
            specs = {**COMMON, **CATALOGUE[item.type]["parameters"]}
            if "treated_fraction" not in item.parameters:
                raise ValueError("Supply a treated fraction for every intervention")
            for key, value in item.parameters.items():
                spec = specs.get(key)
                if spec is None:
                    raise ValueError(f"Unknown parameter {key} for {item.type}")
                if not spec["min"] <= value <= spec["max"]:
                    raise ValueError(f"{key} must be within [{spec['min']}, {spec['max']}]")
                if self.mode == "data_supported" and spec["verified_column"]:
                    raise ValueError(f"{key} must come from verified predictors in data-supported mode")
            if item.type in ("cool_roofs", "reflective_pavements") and (
                {"existing_albedo", "proposed_albedo"} <= item.parameters.keys()
                and item.parameters["proposed_albedo"] < item.parameters["existing_albedo"]
            ):
                raise ValueError("Proposed reflective albedo must be at least the existing albedo")
        return self


class UnknownLocation(LookupError):
    pass


def location_context(city, grid_id=None, cluster_id=None, observation_date=None, inventory=False):
    status_path = city_analysis_root(city) / "hotspots" / "hotspot_stats.json"
    hotspots = json.loads(status_path.read_text()) if status_path.is_file() else {}
    phase1 = json.loads(PHASE1_STATUS.read_text()) if PHASE1_STATUS.is_file() else {"cities": {}}
    info = phase1["cities"].get(city, {})
    clusters = hotspots.get("clusters", [])
    dates = info.get("acquisition_dates", [])
    selected = None
    day = observation_date.isoformat() if observation_date else None
    if cluster_id:
        selected = next((cluster for cluster in clusters if cluster["cluster_id"] == cluster_id), None)
        if not selected or (day and selected["observation_date"] != day):
            raise UnknownLocation("Hotspot cluster unavailable for this city and acquisition")
        day = selected["observation_date"]
    day = day or (dates[-1] if dates else None)
    if observation_date and day not in dates:
        raise UnknownLocation("Satellite acquisition unavailable for this city")
    context = {
        "city": city, "city_name": CITIES[city]["name"], "grid_id": grid_id, "cluster_id": cluster_id,
        "observation_date": day, "acquisition_dates": dates, "observed_baseline_lst_celsius": None,
        "target_area_m2": None, "observed_cells": 0, "grid_ids": [], "clusters": clusters,
        "hotspot_available": bool(hotspots.get("available")),
        "hotspot_unavailable_reason": hotspots.get("reason") or (
            None if hotspots.get("available") else "Hotspot clusters are unavailable for this city."
        ),
        "pixel_qa_verified": bool(info.get("pixel_qa_verified")),
        "notice": QA_NOTICE if info.get("data_classification") == "real_legacy_validation" else None,
        "sources": [source for source in info.get("sources", [])
                    if source["acquired_at"][:10] == day or source.get("collection") == "sentinel-2-l2a"],
    }
    frame = load_city_observations(info) if (grid_id or cluster_id or inventory) and info else None
    if frame is not None:
        frame = frame.loc[frame.observation_date.eq(day) & np.isfinite(frame[TARGET])]
        if inventory:
            context["grid_ids"] = sorted(frame.grid_id.unique().tolist())
        if grid_id:
            frame = frame.loc[frame.grid_id.eq(grid_id)]
        if cluster_id:
            path = status_path.with_name("hotspots.parquet")
            cluster_cells = gpd.read_parquet(path, columns=["grid_id", "cluster_id", "observation_date", "geometry"])
            members = cluster_cells.loc[cluster_cells.cluster_id.eq(cluster_id)
                                        & cluster_cells.observation_date.eq(day), "grid_id"]
            frame = frame.loc[frame.grid_id.isin(members)]
            if len(frame) != selected["cell_count"]:
                raise UnknownLocation("Cluster membership no longer matches current observations")
        if len(frame):
            frame = frame.to_crs(city_crs(city))
            context["observed_baseline_lst_celsius"] = float(frame[TARGET].mean())
            context["observed_cells"] = len(frame)
            context["target_area_m2"] = float(frame.geometry.area.sum())
    if (grid_id or cluster_id) and (frame is None or frame.empty):
        raise UnknownLocation("No observed grid cells for this selection")
    return context, frame, info


def verified_inputs(frame, info, item, period_hours):
    specs = CATALOGUE[item.type]["parameters"]
    required = {key: spec["verified_column"] for key, spec in specs.items() if spec["verified_column"]}
    if "solar_w_m2" in required or "available_water_l" in required:
        required["period_hours"] = "predictor_period_hours"
    if frame is None or frame.empty:
        return {}, ["observed_grid_or_cluster", *required.values()]
    sources = info.get("verified_predictor_sources", {})
    missing = []
    result = {}
    if not info.get("pixel_qa_verified") or not frame.data_classification.eq("real_satellite_qa").all():
        missing.append("qa_verified_observation")
    for key, column in required.items():
        source = sources.get(column, {})
        if column not in frame or source.get("verified") is not True or not source.get("source"):
            missing.append(column)
            continue
        values = frame[column].to_numpy(dtype=float)
        low, high = (period_hours, period_hours) if key == "period_hours" else (
            specs[key]["min"], specs[key]["max"]
        )
        if not (np.isfinite(values) & (values >= low) & (values <= high)).all():
            missing.append(column)
            continue
        if key != "period_hours":
            result[key] = values
    return result, missing


def record_effect(item, assumptions, area_m2, scenario):
    definition = CATALOGUE[item.type]
    active = assumptions["treated_fraction"] > 0
    required = {"available_area_m2"}
    if item.type in ("cool_roofs", "reflective_pavements"):
        required.update(("existing_albedo", "proposed_albedo", "solar_w_m2"))
    if item.type == "tree_cover":
        required.update(("existing_albedo", "solar_w_m2", "shade_fraction", "maturity_fraction"))
    if item.type in ("tree_cover", "green_roofs", "water_cooling"):
        required.update(WATER)
    missing = sorted(required.difference(assumptions)) if active else []
    result = {
        "intervention": item.type, "surface_pool": definition["surface_pool"],
        "assumptions": assumptions, "analysis_area_m2": area_m2, "period_hours": scenario.period_hours,
        "treated_area_m2": 0.0 if not active else None, "available_area_m2": assumptions.get("available_area_m2"),
        "feasibility_status": "inputs_missing" if missing else "no_treatment",
        "missing_required_inputs": missing, "constraints": [],
        "delta_absorbed_shortwave_w_m2": None, "delta_latent_heat_w_m2": None,
        "delta_surface_energy_w_m2": None, "conditional_surface_temperature_change_c": None,
        "conditional_cooling_benefit_c": None, "sensitivity": None, "estimated_post_intervention_lst_celsius": None,
        "water_demand_l_per_period": 0.0 if not active else None,
        "installation_cost_inr_m2": assumptions.get("installation_cost_inr_m2"),
        "maintenance_cost_inr_m2_year": assumptions.get("maintenance_cost_inr_m2_year"),
        "installation_cost_inr": 0.0 if not active else None,
        "maintenance_cost_inr_year": 0.0 if not active else None,
    }
    if missing:
        return result
    if not active:
        result.update(delta_absorbed_shortwave_w_m2=0.0, delta_latent_heat_w_m2=0.0,
                      delta_surface_energy_w_m2=0.0, conditional_surface_temperature_change_c=0.0,
                      conditional_cooling_benefit_c=0.0)
        return result
    available = assumptions["available_area_m2"]
    if not 0 < available <= area_m2 + 1e-6:
        result.update(feasibility_status="infeasible", constraints=["Available area must be positive and fit within the analysis area."])
        return result
    treated = available * assumptions["treated_fraction"]
    fraction = treated / area_m2
    maturity = assumptions.get("maturity_fraction", 1.0)
    et_depth = assumptions.get("evaporation_mm", 0.0) * maturity
    water = (et_depth * treated / assumptions.get("water_efficiency", 1.0)
             + assumptions.get("maintenance_water_l", 0.0))
    if water > assumptions.get("available_water_l", 0.0):
        result.update(feasibility_status="infeasible", water_demand_l_per_period=water,
                      constraints=["Water demand exceeds the explicitly available supply."])
        return result
    shortwave = 0.0
    if item.type in ("cool_roofs", "reflective_pavements"):
        change = assumptions["proposed_albedo"] - assumptions["existing_albedo"]
        if change < 0:
            result.update(feasibility_status="infeasible", constraints=["Proposed albedo is lower than the verified existing albedo."])
            return result
        shortwave = -assumptions["solar_w_m2"] * change * fraction
    if item.type == "tree_cover":
        shortwave = (-assumptions["solar_w_m2"] * (1 - assumptions["existing_albedo"])
                     * assumptions["shade_fraction"] * maturity * fraction)
    latent = LATENT_HEAT_J_KG * et_depth * fraction / (scenario.period_hours * 3600)
    net = shortwave - latent
    coefficient = scenario.heat_transfer_w_m2_k
    delta = net / coefficient if coefficient else None
    if scenario.low_heat_transfer_w_m2_k is not None:
        result["sensitivity"] = {
            "type": "coefficient_sensitivity_not_confidence_interval",
            "low_cooling_c": -net / scenario.high_heat_transfer_w_m2_k,
            "central_cooling_c": -delta,
            "high_cooling_c": -net / scenario.low_heat_transfer_w_m2_k,
        }
    result.update(
        feasibility_status="conditional", treated_area_m2=treated,
        effective_canopy_area_m2=treated * maturity if item.type == "tree_cover" else None,
        delta_absorbed_shortwave_w_m2=shortwave, delta_latent_heat_w_m2=latent,
        delta_surface_energy_w_m2=net, conditional_surface_temperature_change_c=delta,
        conditional_cooling_benefit_c=-delta if delta is not None else None,
        water_demand_l_per_period=water,
    )
    for unit, total in (("installation_cost_inr_m2", "installation_cost_inr"),
                        ("maintenance_cost_inr_m2_year", "maintenance_cost_inr_year")):
        if unit in assumptions:
            result[total] = treated * assumptions[unit]
    return result


def portfolio(effects, area_m2):
    """Screen simultaneous allocations; withhold combined cooling for multiple active measures."""
    live = [effect for effect in effects if effect["assumptions"]["treated_fraction"] > 0]
    issues = []
    if any(effect["feasibility_status"] != "conditional" for effect in live):
        issues.append("One or more measures are missing inputs or infeasible.")
    elif live:
        pools = [effect["surface_pool"] for effect in live]
        if len(set(pools)) < len(pools):
            issues.append("Multiple measures compete for the same surface pool. Disjoint allocation is unverified.")
        if sum(effect["available_area_m2"] for effect in live) > area_m2 + 1e-6:
            issues.append("Declared surface pools exceed the analysis footprint.")
        water_effects = [effect for effect in live if "available_water_l" in effect["assumptions"]]
        if water_effects and sum(effect["water_demand_l_per_period"] for effect in water_effects) > min(
            effect["assumptions"]["available_water_l"] for effect in water_effects
        ):
            issues.append("Combined demands exceed the conservative shared water budget.")
    rollup = {}
    for metric in ("treated_area_m2", "water_demand_l_per_period",
                   "installation_cost_inr", "maintenance_cost_inr_year"):
        values = [effect[metric] for effect in effects]
        rollup[metric] = sum(values) if not issues and None not in values else None
    return {
        "feasibility_status": "allocation_unresolved" if issues else "conditional" if live else "no_treatment",
        "constraints": issues, **rollup,
        "conditional_surface_temperature_change_c": (
            live[0]["conditional_surface_temperature_change_c"] if len(live) == 1 and not issues
            else 0.0 if not live else None
        ),
        "method": "Single active measure" if len(live) <= 1 else
        "Individual effects only. Coupled surface-energy responses are unresolved.",
    }


def feasibility(city, grid_id=None, cluster_id=None, observation_date=None, period_hours=24):
    context, frame, info = location_context(city, grid_id, cluster_id, observation_date, inventory=True)
    context["surface_inventory"] = tapas_inventory.evidence(city, frame) if grid_id else None
    context["data_supported_feasibility"] = {}
    for key in CATALOGUE:
        candidate = Intervention(type=key, parameters={"treated_fraction": 0.5})
        verified, missing = verified_inputs(frame if grid_id or cluster_id else None, info, candidate, period_hours)
        status, capacity = "inputs_missing", None
        if not missing:
            areas = verified["available_area_m2"]
            if (areas > frame.geometry.area.to_numpy() + 1e-6).any():
                status = "surface_capacity_invalid"
            else:
                capacity = float(areas.sum())
                status = "predictors_available" if capacity > 0 else "no_available_surface"
        context["data_supported_feasibility"][key] = {
            "status": status, "max_treatable_area_m2": capacity,
            "missing_required_inputs": missing, "reference_period_hours": period_hours,
        }
    return context


def simulate(city, scenario):
    context, frame, info = location_context(
        city, scenario.grid_id, scenario.cluster_id, scenario.observation_date
    )
    assumptions_mode = scenario.mode == "assumption_based"
    response = {
        "city": city, "mode": scenario.mode, "location_bound": False,
        "label": ASSUMPTION_NOTICE if assumptions_mode else "Data-supported conditional surface-energy scenario.",
        "observed_context": {key: value for key, value in context.items() if key not in ("grid_ids", "clusters")},
        "heat_transfer_assumptions": {
            "central_w_m2_k": scenario.heat_transfer_w_m2_k,
            "low_w_m2_k": scenario.low_heat_transfer_w_m2_k,
            "high_w_m2_k": scenario.high_heat_transfer_w_m2_k,
        },
        "scenario_input_provenance": "User-entered hypothetical values" if assumptions_mode else
        "Verified predictor columns and user-entered intervention design and cost assumptions",
        "model_limitations": LIMITATIONS,
        "missing_required_inputs": [], "effects": [], "portfolio": None, "spatial_results": None,
    }
    if assumptions_mode:
        inventory = tapas_inventory.evidence(city, frame) if scenario.mapped_limits else None
        if scenario.mapped_limits:
            response["surface_inventory"] = {key: value for key, value in inventory.items() if key != "features"}
            response["label"] = "Mapped candidate limits with assumption-based surface-energy estimates."
            response["scenario_input_provenance"] = "Mapped candidate caps and user-entered physical and cost assumptions"
        effects = []
        pool_totals = {}
        for item in scenario.interventions:
            params = dict(item.parameters)
            if scenario.mapped_limits and params["treated_fraction"] > 0:
                screen = inventory["screens"][item.type]
                cap = screen["candidate_area_m2"]
                if cap is None:
                    raise ValueError(f"No mapped candidate limit for {item.type}")
                params["available_area_m2"] = min(params.get("available_area_m2", cap), cap)
                pool = screen["surface_pool"]
                pool_totals[pool] = pool_totals.get(pool, 0) + params["available_area_m2"] * params["treated_fraction"]
                if pool_totals[pool] > cap + 1e-6:
                    raise ValueError(f"Combined treated areas exceed the mapped {pool} limit")
            effect = record_effect(item, params, scenario.analysis_area_m2, scenario)
            if scenario.mapped_limits and effect["feasibility_status"] == "conditional":
                response["surface_inventory"]["screens"][item.type]["status"] = "conditionally_feasible"
            effects.append(effect)
        response.update(effects=effects, portfolio=portfolio(effects, scenario.analysis_area_m2))
        response["missing_required_inputs"] = sorted({
            key for effect in effects for key in effect["missing_required_inputs"]
        })
        response["feasibility_status"] = (
            effects[0]["feasibility_status"] if len(effects) == 1 else response["portfolio"]["feasibility_status"]
        )
        return response

    inputs = [verified_inputs(frame, info, item, scenario.period_hours) for item in scenario.interventions]
    response["missing_required_inputs"] = sorted({field for _, missing in inputs for field in missing})
    if response["missing_required_inputs"]:
        response["feasibility_status"] = "verified_inputs_unavailable"
        return response

    response["location_bound"] = True
    used_columns = {spec["verified_column"] for item in scenario.interventions
                    for spec in CATALOGUE[item.type]["parameters"].values() if spec["verified_column"]}
    response["verified_predictor_sources"] = {
        key: info["verified_predictor_sources"][key] for key in used_columns | {"predictor_period_hours"}
        if key in info["verified_predictor_sources"]
    }
    cell_results = []
    for index, (_, cell) in enumerate(frame.iterrows()):
        area_m2 = float(cell.geometry.area)
        effects = []
        for item, (verified, _) in zip(scenario.interventions, inputs):
            params = {**item.parameters, **{key: float(values[index]) for key, values in verified.items()}}
            effect = record_effect(item, params, area_m2, scenario)
            delta = effect["conditional_surface_temperature_change_c"]
            if delta is not None:
                effect["estimated_post_intervention_lst_celsius"] = float(cell[TARGET]) + delta
            effects.append(effect)
        aggregate = portfolio(effects, area_m2)
        cell_results.append({
            "grid_id": cell.grid_id, "observed_baseline_lst_celsius": float(cell[TARGET]),
            "effects": effects, "portfolio": aggregate,
        })
    response["cell_results"] = cell_results
    if len(cell_results) == 1:
        response["effects"] = cell_results[0]["effects"]
        response["portfolio"] = cell_results[0]["portfolio"]
    response["missing_required_inputs"] = sorted({
        key for cell in cell_results for effect in cell["effects"] for key in effect["missing_required_inputs"]
    })
    statuses = [effect["feasibility_status"] for cell in cell_results for effect in cell["effects"]]
    allocation_issues = any(cell["portfolio"]["constraints"] for cell in cell_results)
    response["feasibility_status"] = (
        "inputs_missing" if response["missing_required_inputs"] else
        "allocation_unresolved" if len(scenario.interventions) > 1 and allocation_issues else
        "infeasible" if "infeasible" in statuses else
        "conditional" if "conditional" in statuses else "no_treatment"
    )
    deltas = [record["portfolio"]["conditional_surface_temperature_change_c"] for record in cell_results]
    if all(delta is not None for delta in deltas):
        spatial = frame[["grid_id", TARGET, "geometry"]].copy()
        spatial["conditional_post_lst_celsius"] = spatial[TARGET] + deltas
        response["spatial_results"] = json.loads(spatial.to_crs(4326).to_json(drop_id=True))
    return response
