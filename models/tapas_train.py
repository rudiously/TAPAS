"""Train isolated, mode-specific TAPAS models with leakage-safe evaluation."""

import argparse
from hashlib import sha256
import json
from uuid import uuid4

import numpy as np
import pandas as pd
from pyproj import Transformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut
from sklearn.pipeline import make_pipeline

from models.tapas_hotspots import PHASE1_STATUS
from pipeline.config import CITIES, MODEL_DIR, city_features_file
from pipeline.ml_features import DEMO_FEATURES, FEATURE_DEFINITIONS, MONOTONIC_DEFAULTS
from pipeline.tapas_real import PREDICTOR_RANGES, REAL_ROOT, city_crs, load_training_data, write_json

ARTIFACT_ROOT = MODEL_DIR.parent / "tapas_artifacts"
DEMO_NOTICE = ("Demonstration model trained on synthetic data. Performance and feature "
               "explanations do not establish real-world predictive accuracy.")
REAL_REQUIREMENTS = [
    "QA-verified Landsat target accepted by the Phase 1 training loader",
    "At least two genuine populated predictors with verified source metadata",
    "At least 30 target rows with two or more supported predictor values per city",
]
METHODS = ("spatial_block", "temporal_holdout", "joint_holdout", "leave_one_city_out")
MODELS = ("ridge", "unconstrained", "constrained")
MIN_PREDICTORS = 2
MIN_CITY_ROWS = 30


def data_status():
    return json.loads(PHASE1_STATUS.read_text())["cities"] if PHASE1_STATUS.is_file() else {}


def source_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def safe_predictors(frame, mode, verified=None):
    """Explicit allowlists exclude LST, its derivatives, location and date."""
    if mode == "synthetic_demo":
        allowed = DEMO_FEATURES
    elif mode == "real_data":
        allowed = [key for key in PREDICTOR_RANGES if key in (verified or ())]
    else:
        raise ValueError("Model training requires an explicit training mode")
    columns = [key for key in allowed if key in frame]
    return frame[columns].replace([np.inf, -np.inf], np.nan)


def real_city_data(city, declaration):
    source = declaration.get("observations_file")
    if not declaration.get("real_data_training_eligible") or not declaration.get("pixel_qa_verified") or not source:
        raise ValueError(REAL_REQUIREMENTS[0])
    path = (REAL_ROOT.parent.parent / source).resolve()
    if not path.is_relative_to((REAL_ROOT / city).resolve()):
        raise ValueError("Invalid city data path")
    _, target, frame = load_training_data(path)
    if not frame.city.eq(city).all() or not frame.data_classification.eq("real_satellite_qa").all():
        raise ValueError(REAL_REQUIREMENTS[0])
    sources = declaration.get("verified_predictor_sources", {})
    verified = {key for key, item in sources.items() if item.get("verified") is True and item.get("source")}
    X = safe_predictors(frame, "real_data", verified)
    X = X.loc[:, X.notna().any(axis=0)]
    if X.shape[1] < MIN_PREDICTORS:
        raise ValueError(REAL_REQUIREMENTS[1])
    rows = X.notna().sum(axis=1).ge(MIN_PREDICTORS).to_numpy()
    if rows.sum() < MIN_CITY_ROWS:
        raise ValueError(REAL_REQUIREMENTS[2])
    selected = frame.loc[rows]
    points = selected.geometry.centroid
    metadata = selected[["city", "grid_id", "observation_date", "sentinel_scene_id"]].copy()
    metadata["x"], metadata["y"] = points.x, points.y
    provenance = {"path": source, "sha256": source_hash(path), "satellite_sources": declaration["sources"],
                  "verified_predictor_sources": {key: sources[key] for key in X}}
    return X.loc[rows], target.loc[rows], metadata, provenance


def demo_city_data(city):
    path = city_features_file(city)
    frame = pd.read_parquet(path)
    X = safe_predictors(frame, "synthetic_demo")
    target = frame["lst_mean"]
    rows = np.isfinite(target) & X.notna().any(axis=1)
    metadata = frame.loc[rows, ["grid_id"]].copy()
    metadata["city"] = city
    metadata["observation_date"] = None
    transform = Transformer.from_crs(4326, city_crs(city), always_xy=True)
    metadata["x"], metadata["y"] = transform.transform(
        frame.loc[rows, "centroid_lon"].to_numpy(), frame.loc[rows, "centroid_lat"].to_numpy())
    source = path.resolve().relative_to(REAL_ROOT.parent.parent.resolve())
    return X.loc[rows], target.loc[rows], metadata, {"path": str(source), "sha256": source_hash(path),
                                                   "classification": "C1 generated synthetic features and target"}


def training_data(mode, per_city_limit, seed, cities=None):
    if mode not in ("synthetic_demo", "real_data"):
        raise ValueError("Select an explicit training mode")
    status = data_status()
    batches, provenance, rejected = [], {}, {}
    for city in cities or CITIES:
        try:
            data = demo_city_data(city) if mode == "synthetic_demo" else real_city_data(city, status.get(city, {}))
        except (ValueError, OSError, KeyError) as error:
            rejected[city] = str(error)
            continue
        X, y, meta, source = data
        if per_city_limit and len(X) > per_city_limit:
            # Sample locations rather than dates so temporal evaluation retains repeated sites.
            ids = meta.grid_id.drop_duplicates()
            ids = ids.sample(n=min(per_city_limit, len(ids)), random_state=seed)
            keep = meta.grid_id.isin(ids)
            X, y, meta = X.loc[keep], y.loc[keep], meta.loc[keep]
        if mode == "real_data" and len(X) < MIN_CITY_ROWS:
            rejected[city] = "Sampling leaves fewer than 30 eligible real observations."
            continue
        provenance[city] = source
        batches.append((X, y, meta))
    if not batches:
        return None, provenance, rejected
    X, y, meta = (pd.concat(items, ignore_index=True) for items in zip(*batches))
    order = DEMO_FEATURES if mode == "synthetic_demo" else tuple(PREDICTOR_RANGES)
    return (X.reindex(columns=[key for key in order if key in X]), y, meta), provenance, rejected


def spatial_groups(meta, block_m):
    return (meta.city.astype(str) + ":" + np.floor(meta.x / block_m).astype(int).astype(str)
            + ":" + np.floor(meta.y / block_m).astype(int).astype(str))


def temporal_partition(meta):
    dates = pd.to_datetime(meta.observation_date, errors="coerce")
    latest_by_city = dates.groupby(meta.city).max().dropna()
    if dates.nunique() < 2 or latest_by_city.empty:
        return None
    # A shared cutoff covers both cities while keeping training dates earlier
    # than every evaluation date. Purge repeated optical mosaics from training.
    boundary = latest_by_city.min()
    earlier = dates.lt(boundary)
    testing = dates.ge(boundary)
    if "sentinel_scene_id" in meta:
        scenes = meta.sentinel_scene_id.fillna("").str.split("|")
        held_out = {scene for group in scenes[testing] for scene in group if scene}
        earlier &= ~scenes.map(lambda group: bool(held_out.intersection(group)))
    return (earlier.to_numpy(), testing.to_numpy()) if earlier.any() and testing.any() else None


def validation_splits(meta, method, block_m=2500):
    if method == "temporal_holdout":
        masks = temporal_partition(meta)
        if masks is None:
            return [], "No earlier training rows and independent optical scenes are available."
        return [(np.flatnonzero(masks[0]), np.flatnonzero(masks[1]))], None
    if method in ("spatial_block", "joint_holdout"):
        # Assign repeated observations of the same registered cell to its first block.
        base = meta.assign(block=spatial_groups(meta, block_m))
        groups = base.groupby(["city", "grid_id"], sort=False).block.transform("first")
        count = groups.nunique()
        if count < 2:
            return [], "At least two occupied spatial blocks are required."
        splits = list(GroupKFold(n_splits=min(4, count)).split(meta, groups=groups))
        if method == "spatial_block":
            return splits, None
        masks = temporal_partition(meta)
        if masks is None:
            return [], "Joint holdout requires usable earlier dates and independent optical scenes."
        earlier, testing = masks
        joint = [(train[earlier[train]], test[testing[test]]) for train, test in splits]
        joint = [(train, test) for train, test in joint if len(train) and len(test)]
        return joint, None if joint else "No disjoint spatial and temporal partitions."
    if method == "leave_one_city_out":
        if meta.city.nunique() < 2:
            return [], "At least two training-eligible cities are required."
        return list(LeaveOneGroupOut().split(meta, groups=meta.city)), None
    raise ValueError(f"Unknown validation method: {method}")


def monotonic_vector(columns, constraints):
    if set(constraints) - set(MONOTONIC_DEFAULTS) or any(type(value) is not int or value not in (-1, 0, 1)
                                                       for value in constraints.values()):
        raise ValueError("Constraints must use compatible features and integer directions of -1, 0 or 1")
    return tuple(constraints.get(column, 0) for column in columns)


def make_model(variant, columns, constraints, trees, seed):
    if variant == "ridge":
        return make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), Ridge())
    from xgboost import XGBRegressor
    direction = monotonic_vector(columns, constraints if variant == "constrained" else {})
    return XGBRegressor(n_estimators=trees, max_depth=4, learning_rate=0.1, tree_method="hist",
                        monotone_constraints=direction, random_state=seed, n_jobs=1, verbosity=0)


def scores(actual, predicted):
    return {"rmse": float(np.sqrt(mean_squared_error(actual, predicted))),
            "mae": float(mean_absolute_error(actual, predicted)),
            "r2": float(r2_score(actual, predicted)) if len(actual) > 1 and np.ptp(actual) > 0 else None}


def evaluate(X, y, meta, constraints, trees, seed, block_m, methods):
    report = {}
    for method in METHODS:
        splits, reason = validation_splits(meta, method, block_m) if method in methods else ([], None)
        if method not in methods or not splits:
            report[method] = {"status": "not_requested" if method not in methods else "unavailable",
                              "reason": "Method not requested." if method not in methods else reason}
            continue
        models = {}
        for variant in MODELS:
            outcomes, local_outcomes = [], []
            for fold, (train, test) in enumerate(splits):
                model = make_model(variant, X.columns, constraints, trees, seed)
                model.fit(X.iloc[train], y.iloc[train])
                predicted = model.predict(X.iloc[test])
                if meta.city.nunique() > 1 and method != "leave_one_city_out":
                    for city in meta.city.iloc[test].unique():
                        local_train = train[meta.city.iloc[train].eq(city).to_numpy()]
                        local_test = meta.city.iloc[test].eq(city).to_numpy()
                        if len(local_train) < MIN_CITY_ROWS:
                            continue
                        local_model = make_model(variant, X.columns, constraints, trees, seed)
                        local_model.fit(X.iloc[local_train], y.iloc[local_train])
                        rows = test[local_test]
                        local_outcomes.append(pd.DataFrame({
                            "city": city, "observed": y.iloc[rows].to_numpy(),
                            "pooled": predicted[local_test], "local": local_model.predict(X.iloc[rows]),
                        }))
                outcomes.append(pd.DataFrame({"actual": y.iloc[test].to_numpy(), "prediction": predicted,
                                              "city": meta.city.iloc[test].to_numpy(),
                                              "date": meta.observation_date.iloc[test].to_numpy(),
                                              "fold": fold}))
            pooled = pd.concat(outcomes)
            models[variant] = {
                **scores(pooled.actual, pooled.prediction),
                "testing_sample_count": len(pooled),
                "per_fold": {str(fold): scores(group.actual, group.prediction) for fold, group in pooled.groupby("fold")},
                "per_date": {day: {**scores(group.actual, group.prediction), "count": len(group)}
                             for day, group in pooled.groupby("date")},
                "cities": {city: {**scores(group.actual, group.prediction), "testing_sample_count": len(group)}
                           for city, group in pooled.groupby("city")},
            }
            if local_outcomes:
                matched = pd.concat(local_outcomes)
                models[variant]["matched_city_comparison"] = {
                    city: {"n": len(group), "pooled": scores(group.observed, group.pooled),
                           "city_specific": scores(group.observed, group.local)}
                    for city, group in matched.groupby("city")
                }
        report[method] = {"status": "evaluated", "models": models, "folds": [
            {"training_sample_count": len(train), "testing_sample_count": len(test),
             "training_grid_count": len(meta.iloc[train].drop_duplicates(["city", "grid_id"])),
             "testing_grid_count": len(meta.iloc[test].drop_duplicates(["city", "grid_id"])),
             "shared_grid_count": len(meta.iloc[train][["city", "grid_id"]].drop_duplicates().merge(
                 meta.iloc[test][["city", "grid_id"]].drop_duplicates(), on=["city", "grid_id"])),
             "training_dates": sorted(meta.observation_date.iloc[train].dropna().unique().tolist()),
             "testing_dates": sorted(meta.observation_date.iloc[test].dropna().unique().tolist()),
             "testing_cities": sorted(meta.city.iloc[test].unique().tolist())} for train, test in splits
        ]}
    return report


def tree_shap(model, X):
    """XGBoost's exact TreeSHAP contribution matrix, including the last bias column."""
    from xgboost import DMatrix
    return model.get_booster().predict(DMatrix(X, nthread=1), pred_contribs=True)


def train(mode, rows_per_city=120, trees=40, seed=42, block_m=2500, methods=METHODS, constraints=None, scope=None):
    constraints = MONOTONIC_DEFAULTS if constraints is None else constraints
    cities = (scope,) if scope in CITIES else None
    bundle, provenance, rejected = (training_data(mode, rows_per_city, seed, cities)
                                    if cities else training_data(mode, rows_per_city, seed))
    if bundle is None:
        return {"available": False, "mode": mode, "reason": "No eligible training data",
                "requirements": REAL_REQUIREMENTS if mode == "real_data" else [], "rejected_cities": rejected}
    X, y, meta = bundle
    if scope == "pooled" and meta.city.nunique() < 2:
        return {"available": False, "mode": mode, "reason": "Pooled training requires two eligible cities.",
                "rejected_cities": rejected}
    vector = monotonic_vector(X.columns, constraints)
    evaluation = evaluate(X, y, meta, constraints, trees, seed, block_m, methods)
    root = ARTIFACT_ROOT / mode
    if scope:
        root = root / scope
    run_id = uuid4().hex
    output = root / run_id
    output.mkdir(parents=True)
    importance = {}
    if mode == "real_data":
        from joblib import dump

        ridge = make_model("ridge", X.columns, constraints, trees, seed).fit(X, y)
        dump(ridge, output / "ridge.joblib")
    for variant in ("unconstrained", "constrained"):
        model = make_model(variant, X.columns, constraints, trees, seed)
        model.fit(X, y)
        model.save_model(output / f"{variant}.json")
        values = tree_shap(model, X)
        importance[variant] = {
            "global": dict(zip(X.columns, np.abs(values[:, :-1]).mean(axis=0).astype(float))),
            "direction": {
                col: {"positive": float(np.mean(values[:, i] > 0)),
                      "negative": float(np.mean(values[:, i] < 0))}
                for i, col in enumerate(X.columns)
            },
            "cities": {city: dict(zip(X.columns, np.abs(values[meta.city.eq(city), :-1]).mean(axis=0).astype(float)))
                       for city in sorted(meta.city.unique())},
        }
    report = {
        "available": True, "mode": mode, "run_id": run_id, "notice": DEMO_NOTICE if mode == "synthetic_demo" else None,
        "scope": scope or "legacy_release", "training_sample_count": len(X), "training_grid_count": len(meta.drop_duplicates(["city", "grid_id"])), "training_cities": sorted(meta.city.unique()),
        "observation_dates": sorted(meta.observation_date.dropna().unique().tolist()),
        "features": list(X.columns), "feature_definitions": {name: FEATURE_DEFINITIONS[name] for name in X},
        "constraint_vector": list(vector), "validation": evaluation, "provenance": provenance,
        "settings": {"trees": trees, "rows_per_city_location_limit": rows_per_city, "seed": seed, "block_m": block_m},
        "explanation": "Exact TreeSHAP on fitted model reference rows. Contributions describe the model.",
        "rejected_cities": rejected,
    }
    write_json(output / "importance.json", importance)
    write_json(output / "report.json", report)
    write_json(root / "latest.json", {"run_id": run_id})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True, choices=("real_data", "synthetic_demo"))
    parser.add_argument("--scope", choices=("pooled", *CITIES), help="Write a separate pooled or city-specific real-data release.")
    parser.add_argument("--rows-per-city", type=int, default=120, help="Maximum distinct grid IDs per city. Zero uses all.")
    parser.add_argument("--trees", type=int, default=40)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--block-m", type=int, default=2500)
    parser.add_argument("--validation", nargs="+", choices=METHODS, default=METHODS)
    parser.add_argument("--constraints", type=json.loads, default=MONOTONIC_DEFAULTS)
    args = parser.parse_args()
    if args.rows_per_city < 0 or args.trees < 1 or args.block_m < 1 or not isinstance(args.constraints, dict):
        parser.error("Use nonnegative sample limits, positive tree/block sizes and a constraint object.")
    if args.scope and args.mode != "real_data":
        parser.error("Scoped releases require real-data mode.")
    methods = [method for method in args.validation if method != "leave_one_city_out"] if args.scope in CITIES else args.validation
    report = train(args.mode, args.rows_per_city, args.trees, args.seed, args.block_m, methods, args.constraints, args.scope)
    print(json.dumps(report, indent=2, allow_nan=False))
    if not report["available"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
