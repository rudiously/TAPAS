"""
Cooling Scenario Simulation Engine

Modifies feature vectors per intervention rules, re-predicts LST
using the trained model, and computes cooling deltas.
"""

import json
from numbers import Real
import numpy as np
import pandas as pd

from pipeline.feature_transforms import compute_derived_features
from pipeline.config import (
    MODEL_FILE, SCALER_FILE, MODEL_DIR,
    INTERVENTIONS, city_features_file, city_presets_file
)


def load_model_and_data(city_id: str):
    """Load the (shared, multi-city) trained model + scaler, and this
    city's own feature data."""
    import xgboost as xgb
    import joblib

    model = xgb.XGBRegressor()
    model.load_model(str(MODEL_FILE))

    scaler = joblib.load(SCALER_FILE)

    features_df = pd.read_parquet(city_features_file(city_id))

    feature_names_file = MODEL_DIR / "feature_names.json"
    with open(feature_names_file) as f:
        feature_names = json.load(f)

    return model, scaler, features_df, feature_names


LAND_COVER = ["frac_vegetation", "frac_impervious", "frac_bare_soil", "frac_water"]
FEATURE_RANGES = {
    "ndvi_mean": (-1, 1),
    "ndbi_mean": (-1, 1),
    "tree_canopy_frac": (0, 1),
    "water_area_frac": (0, 1),
    "solar_radiation": (0, 1500),
    "dist_to_water": (0, 10000),
}
DERIVED_INPUTS = {
    "veg_imperv_ratio": ("frac_vegetation", "frac_impervious"),
    "green_deficit": ("frac_vegetation", "park_area_frac"),
    "cooling_potential": ("frac_vegetation", "solar_radiation"),
}


def _validate_intervention(intervention, intensity):
    if intervention not in INTERVENTIONS:
        raise ValueError(f"Unknown intervention: {intervention}")
    if isinstance(intensity, bool) or not isinstance(intensity, Real) or not 0 <= intensity <= 1:
        raise ValueError("Intervention intensity must be a finite number from 0 to 1")


def _cover_changes(rows, intervention, intensity):
    """Use only known cover pools. Track conversion as a transfer of area."""
    cover = rows.reindex(columns=LAND_COVER).astype(float)
    known = cover.apply(np.isfinite).all(axis=1) & cover.ge(0).all(axis=1)
    cover = cover.where(known, 0)
    cover = cover.div(cover.sum(axis=1).clip(lower=1), axis=0)
    vegetation, impervious, soil, water = [cover[name] for name in LAND_COVER]
    if intervention == "tree_cover":
        desired = (0.30 * intensity * known).clip(upper=1 - vegetation)
        soil_used = desired.clip(upper=soil)
        paving_used = (desired - soil_used).clip(upper=impervious.clip(upper=0.15 * intensity))
        treated = soil_used + paving_used
        cover["frac_vegetation"] += treated
        cover["frac_bare_soil"] -= soil_used
        cover["frac_impervious"] -= paving_used
        return cover, treated / 0.30
    if intervention in ("green_roofs", "cool_roofs"):
        # C1 has no roof footprints. Buildings and impervious cover are demo proxies.
        buildings = rows.get("building_density", pd.Series(0.0, index=rows.index)).fillna(0)
        treated = (0.15 * intensity * buildings.gt(0)).clip(upper=impervious)
        if intervention == "green_roofs":
            cover["frac_vegetation"] += treated
            cover["frac_impervious"] -= treated
        return cover, treated / 0.15
    if intervention == "water_bodies":
        treated = (0.05 * intensity * known).clip(upper=soil)
        cover["frac_water"] = water + treated
        cover["frac_bare_soil"] -= treated
        return cover, treated / 0.05
    roads = rows.get("road_density", pd.Series(0.0, index=rows.index)).fillna(0)
    treated = (0.10 * intensity * roads.gt(0)).clip(upper=impervious)
    return cover, treated / 0.10


def apply_intervention(features: pd.DataFrame, intervention: str,
                       intensity: float, target_cells: list[str] | None = None) -> pd.DataFrame:
    """Modify C1 demo features only within the eligible, requested cells."""
    _validate_intervention(intervention, intensity)
    modified = features.copy()
    if target_cells is None:
        mask = features["tier"].isin(["critical", "high"])
    else:
        unknown = set(target_cells).difference(features["grid_id"])
        if unknown:
            raise ValueError(f"Unknown target cells: {', '.join(sorted(unknown))}")
        mask = features["grid_id"].isin(target_cells)
    if intensity == 0 or not mask.any():
        return modified
    cover, effective = _cover_changes(features.loc[mask], intervention, intensity)
    active = effective.index[effective.gt(0)]
    if not len(active):
        return modified
    if intervention in ("tree_cover", "green_roofs", "water_bodies"):
        modified.loc[active, LAND_COVER] = cover.loc[active, LAND_COVER]
    for feature, delta in INTERVENTIONS[intervention]["feature_mods"].items():
        if feature in LAND_COVER or feature not in FEATURE_RANGES or feature not in modified:
            continue
        values = modified.loc[active, feature]
        strength = effective.loc[active]
        updated = values * (1 + delta * strength) if feature == "solar_radiation" else values + delta * strength
        modified.loc[active, feature] = updated.clip(*FEATURE_RANGES[feature])
    derived = compute_derived_features(modified.copy())
    for output, inputs in DERIVED_INPUTS.items():
        if not set(inputs).issubset(modified.columns):
            continue
        changed = modified.loc[active, list(inputs)].ne(features.loc[active, list(inputs)]).any(axis=1)
        ids = changed.index[changed]
        modified.loc[ids, output] = derived.loc[ids, output]
    return modified


def simulate_scenario(city_id: str, interventions: dict[str, float],
                      target_cells: list[str] = None) -> dict:
    """
    Simulate a complete cooling scenario for one city, with one or more
    interventions.

    Args:
        city_id: which city's feature data to simulate on
        interventions: dict of {intervention_name: intensity}
        target_cells: optional list of grid_ids

    Returns:
        Scenario results dict with summary and per-cell details
    """
    for intervention, intensity in interventions.items():
        _validate_intervention(intervention, intensity)
    model, scaler, features_df, feature_names = load_model_and_data(city_id)
    grid_ids = features_df["grid_id"].values

    # ─── Baseline prediction (always needed before we can even decide
    #     which cells count as "hotspots" right now) ───
    X_original = features_df[feature_names].fillna(0)
    X_orig_scaled = scaler.transform(X_original)
    lst_original = model.predict(X_orig_scaled)

    mean_lst_orig = lst_original.mean()
    std_lst_orig = lst_original.std()

    def classify(lst, mean, std):
        if lst > mean + 2 * std:
            return "critical"
        elif lst > mean + 1 * std:
            return "high"
        elif lst > mean:
            return "moderate"
        elif lst > mean - 1 * std:
            return "normal"
        else:
            return "cool"

    tiers_before = [classify(l, mean_lst_orig, std_lst_orig) for l in lst_original]

    # ─── Resolve the target-cell set ONCE, from this same baseline,
    #     so "which cells get modified" and "which cells count as
    #     hotspots" can never disagree with each other ───
    if target_cells is not None:
        resolved_targets = list(target_cells)
    else:
        resolved_targets = [
            gid for gid, t in zip(grid_ids, tiers_before) if t in ("critical", "high")
        ]
    changed_by_intervention = {}

    # Apply all interventions using that exact same target set
    modified_df = features_df.copy()
    for intervention, intensity in interventions.items():
        updated = apply_intervention(modified_df, intervention, intensity, resolved_targets)
        columns = feature_names
        changed_by_intervention[intervention] = int(
            updated[columns].fillna(0).ne(modified_df[columns].fillna(0)).any(axis=1).sum()
        )
        modified_df = updated

    # Re-predict on the modified features
    X_modified = modified_df[feature_names].fillna(0)
    target_mask = X_modified.ne(X_original).any(axis=1).to_numpy()
    n_target = int(target_mask.sum())
    X_mod_scaled = scaler.transform(X_modified)
    lst_modified = model.predict(X_mod_scaled)

    delta_t = lst_modified - lst_original
    tiers_after = [classify(l, mean_lst_orig, std_lst_orig) for l in lst_modified]

    hotspots_before = sum(1 for t in tiers_before if t in ["critical", "high"])
    hotspots_after = sum(1 for t in tiers_after if t in ["critical", "high"])

    # Cost estimate, based on the area actually targeted
    total_cost = sum(
        INTERVENTIONS[k]["cost_per_km2_million"] * v * changed_by_intervention[k] * 0.25
        for k, v in interventions.items()
        if k in INTERVENTIONS
    )

    # Mean/max cooling computed ONLY over the targeted cells. Averaging
    # across the full city (most of which were never touched and have
    # delta_t == 0) drowns out the real per-cell effect of the
    # intervention, so we report the number that actually answers
    # "how much did the cells we intervened on cool down".
    delta_t_targeted = delta_t[target_mask] if n_target > 0 else delta_t

    # Build cell results (vectorized — avoids 10k+ row-by-row .iloc calls)
    cell_results = [
        {
            "grid_id": gid,
            "lst_before": round(float(lb), 2),
            "lst_after": round(float(la), 2),
            "delta_t": round(float(dt), 2),
            "tier_before": tb,
            "tier_after": ta,
        }
        for gid, lb, la, dt, tb, ta in zip(
            grid_ids, lst_original, lst_modified, delta_t, tiers_before, tiers_after
        )
    ]

    return {
        "summary": {
            "cells_modified": n_target,
            "mean_cooling_c": round(float(delta_t_targeted.mean()), 2),
            "max_cooling_c": round(float(delta_t_targeted.min()), 2),
            "hotspots_before": hotspots_before,
            "hotspots_after": hotspots_after,
            "hotspot_reduction_pct": round(
                (hotspots_before - hotspots_after) / max(hotspots_before, 1) * 100, 1
            ),
            "cost_estimate_m": round(total_cost, 1),
            "cost_efficiency_c_per_m": round(
                abs(float(delta_t_targeted.mean())) / max(total_cost, 0.1), 3
            ) if total_cost > 0 else 0,
        },
        "cell_results": cell_results,
    }


def load_preset_scenarios(city_id: str):
    """Load pre-computed scenario results for one city."""
    presets_file = city_presets_file(city_id)
    if not presets_file.exists():
        return []
    with open(presets_file) as f:
        return json.load(f)
