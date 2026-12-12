"""
Cooling scenario simulation endpoint.
"""

from datetime import date
from math import isfinite
import json
from fastapi import APIRouter, HTTPException, Depends, Query

from api.schemas import ScenarioRequest, ScenarioResponse, PresetScenario
from pipeline.config import city_presets_file
from api.deps import get_city_id
from models import tapas_cooling, tapas_inventory

router = APIRouter(prefix="/api/v1/scenarios", tags=["scenarios"])


@router.post("/simulate", response_model=ScenarioResponse)
async def simulate_scenario(request: ScenarioRequest, city_id: str = Depends(get_city_id)):
    """
    Simulate a custom cooling intervention scenario for one city.
    """
    try:
        from models.simulate import simulate_scenario as run_simulation

        interventions = {i.type: i.intensity for i in request.interventions}

        # Run simulation
        result = run_simulation(
            city_id=city_id,
            interventions=interventions,
            target_cells=request.target_cells,
        )

        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/presets", response_model=list[PresetScenario])
async def get_presets(city_id: str = Depends(get_city_id)):
    """
    Returns list of pre-computed scenario summaries for one city.
    """
    presets_file = city_presets_file(city_id)
    if not presets_file.exists():
        return []

    with open(presets_file) as f:
        return json.load(f)


@router.get("/interventions")
def get_tapas_interventions():
    return {
        "modes": ["assumption_based", "data_supported"],
        "assumption_notice": tapas_cooling.ASSUMPTION_NOTICE,
        "common_parameters": tapas_cooling.COMMON,
        "interventions": tapas_cooling.CATALOGUE,
    }


@router.get("/feasibility")
def get_tapas_feasibility(
    grid_id: str | None = Query(default=None, min_length=1, max_length=100),
    cluster_id: str | None = Query(default=None, min_length=1, max_length=100),
    observation_date: date | None = None,
    period_hours: float = Query(default=24, ge=0.25, le=24),
    city_id: str = Depends(get_city_id),
):
    if grid_id and cluster_id:
        raise HTTPException(422, "Select either a grid or a cluster")
    try:
        return tapas_cooling.feasibility(city_id, grid_id, cluster_id, observation_date, period_hours)
    except tapas_cooling.UnknownLocation as error:
        raise HTTPException(404, str(error)) from error
    except FileNotFoundError as error:
        raise HTTPException(503, "A required city observation artifact is unavailable") from error


@router.post("/tapas/simulate")
def run_tapas_simulation(request: tapas_cooling.CoolingRequest, city_id: str = Depends(get_city_id)):
    try:
        return tapas_cooling.simulate(city_id, request)
    except tapas_cooling.UnknownLocation as error:
        raise HTTPException(404, str(error)) from error
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    except FileNotFoundError as error:
        raise HTTPException(503, "A required city observation artifact is unavailable") from error


@router.get("/priority")
def get_priority(grid_id: str = Query(min_length=1, max_length=100), observation_date: date | None = None,
                 weights: str | None = Query(None, max_length=512), city_id: str = Depends(get_city_id)):
    try:
        values = tapas_inventory.WEIGHTS if weights is None else json.loads(weights)
        if (not isinstance(values, dict) or set(values) != set(tapas_inventory.WEIGHTS)
            or any(type(v) not in (float, int) or not isfinite(v) or not 0 <= v <= 1 for v in values.values())
            or sum(values.values()) <= 0):
            raise ValueError("Provide five nonnegative weights between zero and one")
        context, frame, _ = tapas_cooling.location_context(city_id, grid_id, observation_date=observation_date)
        inventory = tapas_inventory.evidence(city_id, frame)
        return tapas_inventory.priority(city_id, grid_id, context["observation_date"], inventory, values)
    except tapas_cooling.UnknownLocation as error:
        raise HTTPException(404, str(error)) from error
    except (ValueError, OverflowError) as error:
        raise HTTPException(422, str(error)) from error

@router.get("/mapped-grids")
def get_mapped_grids(city_id: str = Depends(get_city_id)):
    return {"grid_ids": sorted(path.stem for path in tapas_inventory.cache_folder(city_id).glob("*.json"))}
