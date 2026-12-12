"""TAPAS multi-objective optimisation routes."""

from fastapi import APIRouter, Depends, HTTPException

from api.deps import get_city_id
from models import tapas_optimizer as optimizer
from models.tapas_cooling import CATALOGUE, UnknownLocation

router = APIRouter(prefix="/api/v1/optimization", tags=["optimization"])


@router.get("/config")
def configuration():
    return {
        "notice": optimizer.NOTICE, "interventions": CATALOGUE,
        "example": optimizer.example_request(), "balance_weights": optimizer.WEIGHTS,
        "limits": {"population_size": [8, 96], "generations": [1, 80]},
    }


@router.post("/run")
def run(request: optimizer.OptimizationRequest, city: str = Depends(get_city_id)):
    try:
        return optimizer.optimize(city, request)
    except UnknownLocation as error:
        raise HTTPException(404, str(error)) from error
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    except FileNotFoundError as error:
        raise HTTPException(503, "An observation artifact is unavailable") from error
