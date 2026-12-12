"""TAPAS model reliability and mode-specific explainability."""

from datetime import date

from fastapi import APIRouter, Depends, Query

from api.deps import get_city_id
from models import tapas_reliability as ml

router = APIRouter(prefix="/api/v1/ml", tags=["ml"])


@router.get("/status")
def status(mode: ml.Mode = "observed_data", city: str = Depends(get_city_id)):
    return ml.reliability(city, mode)


@router.get("/metrics")
def metrics(mode: ml.Mode = "observed_data", city: str = Depends(get_city_id)):
    response = ml.reliability(city, mode)
    _, report = ml.model_report(mode, city)
    return {**response, "evaluation": report["validation"] if response["available"] else {},
            "training_sample_count": report.get("training_sample_count") if response["available"] else None,
            "settings": report.get("settings", {}) if response["available"] else {},
            "training_grid_count": report.get("training_grid_count") if response["available"] else None,
            "observation_dates": report.get("observation_dates", []) if response["available"] else [],
            "feature_definitions": report.get("feature_definitions", {}) if response["available"] else {},
            "constraints": dict(zip(report["features"], report["constraint_vector"])) if response["available"] else {}}


@router.get("/drivers")
def drivers(mode: ml.Mode = "observed_data", variant: ml.Variant = "constrained",
            city: str = Depends(get_city_id)):
    response = ml.reliability(city, mode)
    if not response["explanations_available"]:
        return {**response, "available": False, "global_importance": [], "city_importance": []}
    path, _ = ml.model_report(mode, city)
    importance = ml.read_json(path / "importance.json")[variant]

    def ranked(values):
        return [{"feature": key, "importance": value, **importance.get("direction", {}).get(key, {})}
                for key, value in sorted(values.items(), key=lambda pair: -pair[1])]

    return {**response, "variant": variant, "global_importance": ranked(importance["global"]),
            "city_importance": ranked(importance["cities"].get(city, {}))}


@router.get("/explain")
def explain(mode: ml.Mode = "observed_data", variant: ml.Variant = "constrained",
            grid_id: str = Query(min_length=1, max_length=100), observation_date: date | None = None,
            city: str = Depends(get_city_id)):
    response = ml.reliability(city, mode)
    if not response["explanations_available"]:
        return {**response, "available": False, "explanation": None}
    try:
        explanation = ml.explain_cell(city, mode, variant, grid_id,
                                      observation_date.isoformat() if observation_date else None)
    except (ValueError, OSError, KeyError):
        explanation = None
    return {**response, "available": explanation is not None, "explanation": explanation,
            "reason": None if explanation else "No unique compatible predictor row for that city, grid and date."}
