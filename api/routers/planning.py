"""Observed overview, city reliability and authoritative planning reports."""

import csv
from datetime import datetime, date
from io import StringIO
import json
from typing import Literal
from zoneinfo import ZoneInfo

import pandas as pd

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator

from api.routers.hotspots import get_gi_star_stats
from api.routers.ml import drivers
from models import tapas_optimizer as optimizer, tapas_cooling as cooling
from models import tapas_reliability as ml
from models.tapas_hotspots import HOTSPOT_STATUS, PHASE1_STATUS, REAL_ROOT, city_analysis_root, load_city_observations
from pipeline.config import CITIES
from pipeline.tapas_real import TARGET

router = APIRouter(prefix="/api/v1", tags=["planning"])


def availability(observations, hotspot):
    coverage = observations.get("observation_coverage_pct")
    if not observations.get("valid_grid_cells"):
        status = "Unavailable"
    elif not observations.get("pixel_qa_verified"):
        status = "Legacy observations"
    elif coverage is not None and coverage < 100:
        status = "QA-verified · partial coverage"
    else:
        status = "QA-verified"
    return {
        "observations": status,
        "hotspots": ("Available" if hotspot.get("available") and observations.get("pixel_qa_verified") else
                     "Exploratory" if hotspot.get("available") else
                     "Insufficient data" if observations.get("valid_grid_cells") else "Unavailable"),
        "site_specific_cooling": "Unavailable",
        "site_specific_optimization": "Unavailable",
        "hypothetical_planning": "Assumption-based",
    }


def verified_predictors(observations):
    return [name for name, source in observations.get("verified_predictor_sources", {}).items()
            if source.get("verified") is True and source.get("source")
            and name in observations.get("available_real_predictors", [])]


def observed_summary(city, observations, hotspot, day=None):
    dates = observations.get("acquisition_dates", [])
    day = day or (dates[-1] if dates else None)
    daily = next((item for item in hotspot.get("date_stats", []) if item["observation_date"] == day), {})
    stats = observations.get("observed_lst_celsius") or {}
    coverage = (observations.get("coverage_pct_by_date") or {}).get(day)
    cells = (observations.get("valid_grid_cells_by_date") or {}).get(day)
    if len(dates) > 1 and not daily:
        frame = load_city_observations(observations)
        values = frame.loc[frame.observation_date.eq(day), TARGET].dropna() if frame is not None else []
        stats = {"mean": float(values.mean()), "max": float(values.max())} if len(values) else {}
    return {
        "city": city, "city_name": CITIES[city]["name"], "observation_date": day,
        "acquisition_dates": dates,
        "mean_lst_c": daily.get("mean_observed_lst_celsius", stats.get("mean")),
        "max_lst_c": daily.get("max_observed_lst_celsius", stats.get("max")),
        "valid_cells": cells if len(dates) != 1 else observations.get("valid_grid_cells", cells),
        "observation_coverage_pct": coverage if len(dates) != 1 else observations.get("observation_coverage_pct", coverage),
        "hot_cells": daily.get("fdr_hotspot_count"), "cold_cells": daily.get("fdr_coldspot_count"),
        "cluster_count": daily.get("cluster_count"), "data_quality_status": observations.get("status", "unavailable"),
        "pixel_qa_verified": observations.get("pixel_qa_verified"),
        "sources": [source for source in observations.get("sources", [])
                    if day and source["acquired_at"].startswith(day)],
        "limitations": observations.get("known_limitations", ["No observation artifact available."]),
        "availability": availability(observations, hotspot),
    }


def observed_overview(city):
    observations = ml.read_json(PHASE1_STATUS).get("cities", {})
    hotspots = ml.read_json(HOTSPOT_STATUS).get("cities", {})
    days = [day for key in CITIES for day in hotspots.get(key, {}).get("date_stats", [])]
    records = [observations[key] for key in CITIES if key in observations]
    return {"mode": "observed_data", "platform": {
        "supported_cities": len(CITIES),
        "satellite_observations": sum(row["rows"] for row in records) if records else None,
        "hotspot_eligible_cities": sum(row.get("hotspot_analysis_eligible", False) for row in records) if records else None,
        "hot_cells": sum(day["fdr_hotspot_count"] for day in days) if days else None,
        "cold_cells": sum(day["fdr_coldspot_count"] for day in days) if days else None,
        "clusters": sum(day["cluster_count"] for day in days) if days else None,
        "cooling_interventions": len(cooling.CATALOGUE),
    }, "verified_coverage": {
        "qa_verified_cities": sum(bool(row.get("pixel_qa_verified")) for row in records),
        "qa_verified_observations": sum(row["rows"] for row in records if row.get("pixel_qa_verified")),
        "real_model_cities": sum(bool(ml.model_report("real_data", key)[0]) for key in CITIES),
    }, "selected_city": observed_summary(city, observations.get(city, {}), hotspots.get(city, {}))}


@router.get("/reliability/cities")
def city_reliability():
    observations = ml.read_json(PHASE1_STATUS).get("cities", {})
    hotspots = ml.read_json(HOTSPOT_STATUS).get("cities", {})
    cities = []
    for city in CITIES:
        obs, spot = observations.get(city, {}), hotspots.get(city, {})
        cities.append({
            **observed_summary(city, obs, spot), **ml.city_status(city),
            "verified_predictors": verified_predictors(obs),
            "missing_predictors": [name for name in ml.training.PREDICTOR_RANGES
                                   if name not in obs.get("available_real_predictors", [])],
        })
    return {"cities": cities}


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    grid_id: str | None = Field(None, min_length=1, max_length=100)
    cluster_id: str | None = Field(None, min_length=1, max_length=100)
    observation_date: date | None = None

    @model_validator(mode="after")
    def check_area(self):
        if self.grid_id and self.cluster_id:
            raise ValueError("Select one grid cell or hotspot cluster")
        return self


class ScenarioRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    city: str
    inputs: cooling.CoolingRequest


class OptimizationRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    city: str
    inputs: optimizer.OptimizationRequest
    solution_id: str = Field(pattern=r"^S[0-9]{4,6}$")


class ReportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    city: str
    area: Selection = Field(default_factory=Selection)
    scenario: ScenarioRecord | None = None
    optimization: OptimizationRecord | None = None
    include_synthetic_demo: bool = False


def allocation_csv(report):
    file = StringIO()
    writer = csv.writer(file)
    writer.writerow(["city", "observation_date", "solution_id", "intervention", "allocated_area_m2",
                     "installation_cost_inr", "annual_maintenance_inr", "water_per_period_l",
                     "portfolio_energy_reduction_w_m2", "assumptions_json", "constraints_json",
                     "source_scene_ids", "analysis_mode", "limitations"])
    section = report["optimization"]
    solution = section.get("solution")
    amounts = solution["allocations_m2"] if solution else {}
    effects = {item["intervention"]: item for item in report["scenario"].get("effects", [])}
    if not amounts:
        amounts = {key: item["treated_area_m2"] for key, item in effects.items()
                   if item.get("treated_area_m2") is not None}
    scene_ids = "; ".join(source["id"] for source in report["observations"]["sources"])
    for intervention, area in amounts.items():
        if solution:
            inputs = section["assumptions"]["interventions"][intervention]
            installation = area * inputs["installation_cost_inr_m2"]
            upkeep = area * inputs["maintenance_cost_inr_m2_year"]
            # Totals belong to the portfolio; do not repeat them as per-intervention amounts.
            water = None
            energy = solution["energy_reduction_w_m2"]
            assumptions = {"intervention": inputs, "water_demand_total_l": solution["water_demand_l"],
                           "period_hours": section["assumptions"]["period_hours"],
                           "reference_area_m2": section["assumptions"]["reference_area_m2"]}
            constraints = section["assumptions"]["limits"]
        else:
            item = effects[intervention]
            installation, upkeep, water = (item.get("installation_cost_inr"),
                                            item.get("maintenance_cost_inr_year"),
                                            item.get("water_demand_l_per_period"))
            energy = None
            assumptions = item["assumptions"]
            constraints = item.get("constraints", [])
        writer.writerow([report["city"], report["area"]["observation_date"],
                         solution["solution_id"] if solution else None, intervention, area,
                         installation, upkeep, water, energy, json.dumps(assumptions),
                         json.dumps(constraints), scene_ids, report["analysis_mode"],
                         " | ".join(report["limitations"])])
    return file.getvalue()


def planning_report(request):
    city = request.city
    if city not in CITIES:
        raise HTTPException(404, "Unknown city")
    selection = request.area
    location, _, obs = cooling.location_context(city, **selection.model_dump())
    day = location["observation_date"]
    modes = set()
    for record in (request.scenario, request.optimization):
        if record is None:
            continue
        item = record.inputs
        modes.add(item.mode)
        if record.city != city or (item.grid_id, item.cluster_id) != (selection.grid_id, selection.cluster_id) or (
            item.observation_date and item.observation_date.isoformat() != day
        ):
            raise HTTPException(422, "Scenario or optimisation city and area must match the report selection")

    # Replay typed inputs on the server rather than accepting client-supplied metrics or allocations.
    inventory = cooling.feasibility(city, selection.grid_id, observation_date=selection.observation_date)["surface_inventory"] if selection.grid_id else None
    if inventory:
        inventory.pop("features", None)
    scenario = cooling.simulate(city, request.scenario.inputs) if request.scenario else {"status": "not_supplied"}
    if request.scenario:
        if scenario["observed_context"]["observation_date"] != day:
            raise HTTPException(422, "Scenario acquisition does not match the report selection")
        scenario["status"] = scenario["feasibility_status"]
        scenario.pop("spatial_results", None)
    portfolio = {"status": "not_supplied"}
    if request.optimization:
        result = optimizer.optimize(city, request.optimization.inputs)
        if result["observed_context"]["observation_date"] != day:
            raise HTTPException(422, "Optimisation acquisition does not match the report selection")
        solution = next((item for item in result["solutions"] if item["solution_id"] == request.optimization.solution_id), None)
        if solution is None:
            raise HTTPException(422, "Selected solution is unavailable for these optimisation inputs")
        portfolio = {key: result[key] for key in ("status", "mode", "assumptions", "units", "limitations")}
        portfolio["solution"] = solution
        portfolio["strategies"] = {key: item["selection_rule"] for key, item in result["recommendations"].items()
                                   if item["solution_id"] == request.optimization.solution_id}

    spot = get_gi_star_stats(city)
    observations = observed_summary(city, obs, spot, day)
    selected_cluster = next((item for item in spot.get("clusters", [])
                             if item["cluster_id"] == selection.cluster_id), None)
    selected_grid = None
    if selection.grid_id and day in spot.get("analysis_dates", []):
        path = city_analysis_root(city) / "hotspots" / "hotspots.parquet"
        if path.is_file():
            data = pd.read_parquet(path, columns=[
                "grid_id", "observation_date", "observed_lst_celsius", "gi_z_score",
                "nominal_p_value", "fdr_adjusted_p_value", "fdr_significant", "statistical_status",
            ], filters=[("grid_id", "==", selection.grid_id), ("observation_date", "==", day)])
            if not data.empty:
                selected_grid = json.loads(data.to_json(orient="records"))[0]
    heat = ml.reliability(city, "real_data")
    heat["verified_predictors"] = verified_predictors(obs)
    if heat["real_model_available"]:
        _, model = ml.model_report("real_data", city)
        heat["city_evaluation"] = {
            method: {variant: result["cities"][city] for variant, result in entry.get("models", {}).items()
                     if city in result.get("cities", {})}
            for method, entry in model.get("validation", {}).items()
            if entry.get("status") == "evaluated"
        }
    if heat["explanations_available"] and selection.grid_id:
        try:
            heat["cell_explanation"] = ml.explain_cell(city, "real_data", "constrained", selection.grid_id, day)
        except (ValueError, OSError, KeyError):
            heat["cell_explanation"] = None
    persistence_root = city_analysis_root(city) / "persistence"
    persistence = ml.read_json(persistence_root / "quality.json")
    if persistence and selection.grid_id:
        path = persistence_root / "persistence.parquet"
        if path.is_file():
            cell = pd.read_parquet(path, columns=[
                "grid_id", "valid_dates", "significant_hot_dates", "recurrence_class", "hotspot_frequency",
            ], filters=[("grid_id", "==", selection.grid_id)])
            if not cell.empty:
                persistence["selected_grid"] = json.loads(cell.to_json(orient="records"))[0]
    synthetic = drivers(mode="synthetic_demo", city=city) if request.include_synthetic_demo else None
    limitations = [
        "Surface temperatures and spatial statistics do not establish intervention suitability.",
        "Assumption-based outputs require field verification before any implementation decision.",
    ]
    if not observations["valid_cells"]:
        limitations.append("No observed Landsat temperature is available for the selected city acquisition.")
    if observations["valid_cells"] and not observations["pixel_qa_verified"]:
        limitations.append("Pixel-level Landsat QA could not be independently verified.")
    if not heat["real_model_available"]:
        limitations.append("Verified predictors and an eligible real-data model are unavailable.")
    if not heat["uncertainty_available"]:
        limitations.append("Calibrated prediction uncertainty is unavailable.")
    return {
        "city": city, "city_name": CITIES[city]["name"],
        "generated_at": datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(),
        "analysis_mode": "assumption_based_planning" if "assumption_based" in modes else
        "data_supported_planning" if modes else "observed_data",
        "area": {key: location.get(key) for key in
                 ("grid_id", "cluster_id", "observation_date", "observed_baseline_lst_celsius", "target_area_m2", "observed_cells")},
        "observations": observations,
        "hotspots": {"available": observations["hot_cells"] is not None, "method": "Getis-Ord Gi*",
                     "radius_m": spot.get("radius_m"), "fdr_alpha": spot.get("fdr_alpha"),
                     "cluster": selected_cluster, "grid": selected_grid, "hot_cells": observations["hot_cells"],
                     "cold_cells": observations["cold_cells"], "reason": spot.get("reason"),
                     "geojson": (f"/api/v1/hotspots/gi-star?city={city}&observation_date={day}"
                                 if observations["hot_cells"] is not None and spot.get("hotspot_geojson_available") else None)},
        "surface_inventory": inventory, "heat_drivers": heat, "hotspot_persistence": persistence or None, "synthetic_demo": synthetic, "scenario": scenario,
        "optimization": portfolio, "limitations": limitations,
    }


@router.post("/reports/generate")
def generate_report(request: ReportRequest, format: Literal["json", "csv"] = "json"):
    try:
        report = planning_report(request)
    except cooling.UnknownLocation as error:
        raise HTTPException(404, str(error)) from error
    except FileNotFoundError as error:
        raise HTTPException(503, "A required observation artifact is unavailable") from error
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    if format == "csv":
        return Response(allocation_csv(report), media_type="text/csv",
                        headers={"Content-Disposition": 'attachment; filename="tapas-allocation.csv"'})
    return report
