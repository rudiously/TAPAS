"""Mode-specific model inventory, explanations and calibration readiness."""

import json
from typing import Literal

import numpy as np
import pandas as pd

from models.tapas_hotspots import HOTSPOT_STATUS
from models import tapas_train as training
from pipeline.config import MODEL_FILE, MODEL_DIR, SHAP_FILE, SCALER_FILE

Mode = Literal["real_data", "synthetic_demo", "observed_data"]
Variant = Literal["constrained", "unconstrained"]


def read_json(path):
    return json.loads(path.read_text()) if path.is_file() else {}


def model_report(mode, city=None):
    if mode not in ("real_data", "synthetic_demo"):
        return None, {}
    root = training.ARTIFACT_ROOT / mode
    roots = (root / city, root, root / "pooled") if mode == "real_data" and city else (root,)
    for release in roots:
        pointer = read_json(release / "latest.json")
        if not pointer:
            continue
        path = release / pointer["run_id"]
        report = read_json(path / "report.json")
        if report.get("mode") == mode and (not city or city in report.get("training_cities", [])) and all(
            (path / f"{variant}.json").is_file() for variant in ("constrained", "unconstrained")
        ):
            return path, report
    return None, {}


def city_status(city):
    observations = training.data_status().get(city, {})
    hotspots = read_json(HOTSPOT_STATUS).get("cities", {}).get(city, {})
    real_path, real = model_report("real_data", city)
    demo_path, demo = model_report("synthetic_demo")
    in_demo = city in demo.get("training_cities", [])
    in_real = city in real.get("training_cities", [])
    return {
        "city": city, "observed_lst_available": bool(observations.get("valid_grid_cells")),
        "statistical_hotspots_available": bool(hotspots.get("available")),
        "phase1_training_eligible": bool(observations.get("real_data_training_eligible")),
        "real_model_available": in_real, "synthetic_demo_model_available": in_demo,
        "legacy_demo_available": all(path.is_file() for path in (MODEL_FILE, SCALER_FILE, SHAP_FILE,
                                                                 MODEL_DIR / "feature_names.json")),
        "shap_available": {
            "real_data": bool(in_real and (real_path / "importance.json").is_file()),
            "synthetic_demo": bool(in_demo and (demo_path / "importance.json").is_file()),
            "observed_data": False,
        },
        "uncertainty_available": False,
    }


def reliability(city, mode):
    path, report = model_report(mode, city)
    city_state = city_status(city)
    available = path is not None and city in report.get("training_cities", [])
    selection = training.data_status().get(city, {})
    if mode == "real_data":
        reason = None if available else "No trained real-data model covers this city."
    elif mode == "synthetic_demo":
        reason = None if available else "No Phase 5 demo artifact covers this city. The legacy demo has a separate API."
    else:
        reason = "Observed LST and Gi* are satellite observations and spatial statistics."
    validity = {method: entry["status"] for method, entry in report.get("validation", {}).items()} if available else {}
    return {
        **city_state, "mode": mode, "available": available,
        "mode_notice": training.DEMO_NOTICE if mode == "synthetic_demo" else None,
        "reason": reason,
        "requirements": training.REAL_REQUIREMENTS if mode == "real_data" and not available else [],
        "feature_availability": {
            "training_features": report.get("features", []) if available else [],
            "city_reported_real_predictors": selection.get("available_real_predictors", []),
            "missing_predictors": [key for key in training.PREDICTOR_RANGES
                                   if key not in selection.get("available_real_predictors", [])],
        },
        "validation_availability": validity,
        "spatial_generalisation": validity.get("spatial_block", "unavailable"),
        "temporal_generalisation": validity.get("temporal_holdout", "unavailable"),
        "cross_city_generalisation": validity.get("leave_one_city_out", "unavailable"),
        "provenance": report.get("provenance", {}).get(city) if available else (
            {"satellite_sources": selection.get("sources", [])} if mode == "observed_data" else None),
        "run_id": report.get("run_id") if available else None,
        "evaluation_scope": report.get("scope", "single-city" if len(report.get("training_cities", [])) == 1 else "pooled") if available else None,
        "explanations_available": city_state["shap_available"][mode],
        "prediction_uncertainty": {
            "available": False, "method_prepared": "split conformal on held-out spatial block maxima",
            "reason": "No independent, eligible real-data spatial calibration set has been evaluated.",
        },
        "known_limitations": [
            "Model contributions explain fitted predictions and do not establish causation.",
            "Spatial blocking avoids repeated cell leakage. Adjacent blocks can remain correlated.",
        ],
    }


def explain_cell(city, mode, variant, grid_id, observation_date=None):
    path, report = model_report(mode, city)
    source = report.get("provenance", {}).get(city)
    if not source:
        return None
    if mode == "synthetic_demo":
        X, _, metadata, current = training.demo_city_data(city)
        if observation_date:
            return None
    else:
        X, target, metadata, current = training.real_city_data(city, training.data_status().get(city, {}))
    if source != current:
        return None
    mask = metadata.grid_id.eq(grid_id)
    if observation_date:
        mask &= metadata.observation_date.eq(observation_date)
    if mask.sum() != 1:
        return None
    row = X.loc[mask].reindex(columns=report["features"])
    needed = training.MIN_PREDICTORS if mode == "real_data" else 1
    if row.notna().sum(axis=1).iloc[0] < needed:
        return None
    from xgboost import XGBRegressor

    model = XGBRegressor(n_jobs=1)
    model.load_model(path / f"{variant}.json")
    values = training.tree_shap(model, row)[0]
    contributions = [
        {"feature": key, "value": float(value) if pd.notna(value) else None, "shap": float(contribution)}
        for key, value, contribution in zip(row.columns, row.iloc[0], values[:-1])
    ]
    predicted = float(values.sum())
    observed = float(target.loc[mask].iloc[0]) if mode == "real_data" else None
    return {"grid_id": grid_id, "observation_date": metadata.loc[mask, "observation_date"].iloc[0],
            "base_value": float(values[-1]), "predicted_lst": predicted, "variant": variant, "run_id": report["run_id"],
            "observed_lst": observed, "residual_observed_minus_predicted": observed - predicted if observed is not None else None,
            "contributions": sorted(contributions, key=lambda item: -abs(item["shap"]))}


def calibrate_spatial(actual, predicted, calibration_blocks, training_blocks, alpha, *, mode):
    """Prepare a conservative block-max residual quantile for independent real calibration blocks.

    Callers must reserve calibration blocks before tuning and justify block exchangeability.
    This interface is never run on demo data by the API.
    """
    if mode != "real_data":
        return {"available": False, "reason": "Calibration is reserved for eligible real data."}
    if not 0 < alpha < 1:
        raise ValueError("alpha must be within (0, 1)")
    actual, predicted = (np.asarray(values, dtype=float) for values in (actual, predicted))
    if actual.shape != predicted.shape:
        raise ValueError("Expected paired calibration values")
    residuals = np.abs(actual - predicted)
    if residuals.ndim != 1 or len(residuals) != len(calibration_blocks) or not np.isfinite(residuals).all():
        raise ValueError("Expected finite paired residuals and block labels")
    if set(calibration_blocks) & set(training_blocks):
        raise ValueError("Calibration blocks overlap model training")
    maxima = pd.Series(residuals).groupby(list(calibration_blocks)).max().sort_values()
    rank = int(np.ceil((len(maxima) + 1) * (1 - alpha)))
    if rank > len(maxima):
        return {"available": False, "reason": "Insufficient independent calibration blocks."}
    return {"available": True, "radius_celsius": float(maxima.iloc[rank - 1]),
            "alpha": alpha, "calibration_blocks": len(maxima)}
