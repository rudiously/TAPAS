"""Compare QA-masked hotspot recurrence under three fixed neighbourhood radii."""

import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from models.tapas_hotspots import FDR_ALPHA, adjust_bh, city_analysis_root, distance_weights, load_city_observations
from pipeline.tapas_real import REAL_ROOT, TARGET, city_crs, write_json

RADII = (500, 750, 1000)
MIN_DATES = 3


def permutation_significance(values, coordinates, radius, permutations, seed):
    """Shuffle observed temperatures over the fixed valid grid for each date.

    With fixed binary weights, absolute centred local sums have the same
    ordering as absolute Gi* scores within a cell's permutation distribution.
    """
    weights = distance_weights(coordinates, radius)
    degree = np.asarray(weights.sum(axis=1)).ravel()
    centered = values - values.mean()
    observed = weights @ centered
    evaluated = (degree > 1) & (degree < len(values)) & (np.ptp(values) > 0)
    exceedances = np.ones(len(values), dtype=int)
    rng = np.random.default_rng(seed)
    for _ in range(permutations):
        shuffled = weights @ rng.permutation(centered)
        exceedances += np.abs(shuffled) >= np.abs(observed) - 1e-10
    p = np.where(evaluated, exceedances / (permutations + 1), np.nan)
    significant = adjust_bh(p) <= FDR_ALPHA
    return significant & (observed > 0), significant & (observed < 0)


def recurrence(observations, radius, permutations, seed):
    dates = []
    for day, frame in observations.groupby("observation_date", sort=True):
        visible = frame.sort_values("grid_id")
        points = visible.geometry.centroid
        hot, cold = permutation_significance(
            visible[TARGET].to_numpy(), np.column_stack([points.x, points.y]),
            radius, permutations, seed + len(dates),
        )
        dates.append(visible.assign(hot=hot, cold=cold))
    joined = pd.concat(dates)
    summary = joined.groupby("grid_id").agg(
        valid_dates=(TARGET, "size"), significant_hot_dates=("hot", "sum"),
        significant_cold_dates=("cold", "sum"), mean_lst_celsius=(TARGET, "mean"),
        lst_sd_celsius=(TARGET, "std"),
    )
    summary["hotspot_frequency"] = summary.significant_hot_dates / summary.valid_dates
    summary["recurrence_class"] = np.select(
        [summary.valid_dates < MIN_DATES,
         (summary.significant_hot_dates >= 2) & (summary.hotspot_frequency >= 0.5),
         summary.significant_hot_dates > 0],
        ["insufficient_observations", "recurring_hotspot", "occasional_hotspot"],
        default="no_recurring_hotspot_detected",
    )
    grid = joined.drop_duplicates("grid_id").set_index("grid_id")[["geometry"]]
    return gpd.GeoDataFrame(summary.join(grid).reset_index(), crs=observations.crs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--status", type=Path, default=REAL_ROOT / "city_data_status_live_attempt.json")
    parser.add_argument("--city", default="pune")
    parser.add_argument("--permutations", type=int, default=999)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.permutations < 1 or args.seed < 0:
        parser.error("Expected a positive permutation count and a nonnegative seed.")
    if not args.status.is_file():
        parser.exit(1, "Run strict satellite acquisition to generate the live status report first.\n")
    info = json.loads(args.status.read_text())["cities"].get(args.city, {})
    try:
        publish_persistence(info, permutations=args.permutations, seed=args.seed)
    except ValueError as error:
        parser.exit(1, f"{error}\n")


def publish_persistence(info, *, permutations, seed):
    city = info.get("city")
    days = info.get("hotspot_eligible_dates", [])
    if not info.get("pixel_qa_verified") or len(days) < MIN_DATES:
        raise ValueError("Persistence requires at least three QA-masked acquisitions meeting study coverage.\n")
    observations = load_city_observations(info)
    if observations is None:
        raise ValueError("Observation dataset is unavailable.\n")
    valid = observations.observation_date.isin(days) & np.isfinite(observations[TARGET])
    observations = observations.loc[valid].to_crs(city_crs(city))
    if observations.observation_date.nunique() < MIN_DATES or not observations.data_classification.eq("real_satellite_qa").all():
        raise ValueError("The observation file does not contain three usable QA-masked acquisitions.\n")
    results = {radius: recurrence(observations, radius, permutations, seed) for radius in RADII}
    baseline = results[750]
    recurrent = {radius: set(result.loc[result.recurrence_class == "recurring_hotspot", "grid_id"])
                 for radius, result in results.items()}
    reference = recurrent[750]
    sensitivity = {
        radius: {"recurring_cells": len(cells),
                 "jaccard_vs_750m": len(cells & reference) / len(cells | reference) if cells | reference else None}
        for radius, cells in recurrent.items()
    }
    output = city_analysis_root(city, info) / "persistence"
    output.mkdir(parents=True, exist_ok=True)
    baseline.to_parquet(output / "persistence.parquet", index=False)
    (output / "persistence.geojson").write_text(baseline.to_crs(4326).to_json(drop_id=True))
    write_json(output / "quality.json", {
        "city": city, "observations_file": info["observations_file"],
        "minimum_p_value": 1 / (permutations + 1),
        "bh_floor_rank_at_max_date_cells": int(np.ceil(observations.groupby("observation_date").size().max() / ((permutations + 1) * FDR_ALPHA))),
        "dates": sorted(observations.observation_date.unique()),
        "permutations": permutations, "seed": seed, "fdr_alpha": FDR_ALPHA,
        "minimum_valid_dates": MIN_DATES, "classification_counts": baseline.recurrence_class.value_counts().to_dict(),
        "sensitivity": sensitivity,
        "limitations": [
            "Permutation inference uses temperature exchangeability across the valid grid as its null.",
            "Small permutation counts limit p-value resolution and power after multiple-testing correction.",
            "Recurrence describes the analyzed dates and does not estimate the probability of future heat.",
        ],
    })
    print(output)


if __name__ == "__main__":
    main()
