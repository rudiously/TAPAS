"""Exploratory Getis-Ord Gi* for Phase 1 Landsat observations."""

import argparse
from functools import lru_cache
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from scipy.special import ndtr
from shapely import STRtree

from pipeline.tapas_real import (
    CITY_COVERAGE_THRESHOLD_PCT, MIN_HOTSPOT_CELLS, REAL_ROOT, TARGET,
    city_crs, write_json,
)

DEFAULT_RADIUS_M = 750.0
FDR_ALPHA = 0.05
PHASE1_STATUS = REAL_ROOT / "city_data_status.json"
HOTSPOT_STATUS = REAL_ROOT / "hotspot_summary.json"
QA_NOTICE = "Exploratory analysis of legacy Landsat-derived observations. Pixel-level QA has not been independently verified."
OBSERVATION_FIELDS = ["grid_id", "city", "observation_date", TARGET, "geometry"]


def city_analysis_root(city, info=None):
    root = REAL_ROOT / city
    if info is None:
        info = json.loads(PHASE1_STATUS.read_text())["cities"].get(city, {}) if PHASE1_STATUS.is_file() else {}
    release = info.get("analysis_release")
    return root / release if release and Path(release).name == release else root


@lru_cache(maxsize=2)
def read_observation_release(path, modified_ns, size):
    return gpd.read_parquet(path)


def load_city_observations(info):
    source = info.get("observations_file")
    if not source:
        return None
    root = REAL_ROOT.resolve()
    path = (root.parent.parent / source).resolve()
    if not path.is_relative_to(root / info["city"]):
        raise ValueError("Observation path must be inside the selected city's real-data folder")
    version = path.stat()
    frame = read_observation_release(path, version.st_mtime_ns, version.st_size).copy()
    if not frame.city.eq(info["city"]).all() or not frame.data_classification.isin(
        ["real_legacy_validation", "real_satellite_qa"]
    ).all():
        raise ValueError("Expected satellite observations for the selected city")
    if frame[["grid_id", "observation_date"]].isna().any().any() or frame.duplicated(
        ["grid_id", "observation_date"]
    ).any():
        raise ValueError("Missing or duplicate grid-date identifiers")
    if frame.crs is None or not frame.geometry.is_valid.all() or frame.geometry.is_empty.any():
        raise ValueError("Expected valid georeferenced grid geometries")
    return frame


def distance_weights(coordinates, radius_m):
    """Binary fixed-distance weights, including self in every neighbourhood."""
    if not np.isfinite(radius_m) or radius_m <= 0:
        raise ValueError("Neighbourhood radius must be positive and finite")
    tree = cKDTree(coordinates)
    pairs = tree.query_pairs(radius_m, output_type="ndarray")
    cells = np.arange(len(coordinates))
    i, j = pairs.T
    rows = np.concatenate((cells, i, j))
    cols = np.concatenate((cells, j, i))
    return csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(cells), len(cells)))


def gi_star(values, coordinates, radius_m):
    """Return z-scores aligned with the inputs and non-self neighbour counts."""
    values = np.asarray(values, dtype=float)
    valid = np.isfinite(values) & np.isfinite(coordinates).all(axis=1)
    z = np.full(len(values), np.nan)
    neighbour_counts = np.zeros(len(values), dtype=int)
    if not valid.any():
        return z, neighbour_counts
    weights = distance_weights(coordinates[valid], radius_m)
    k = np.asarray(weights.sum(axis=1)).ravel()
    neighbour_counts[valid] = k.astype(int) - 1
    x = values[valid]
    n = len(x)
    if n < 2 or x.min() == x.max():
        return z, neighbour_counts
    spread = x.std()
    # For binary weights, sum(w²) = sum(w) = k. Centering before the sum
    # avoids subtracting nearly equal temperatures after aggregation.
    denominator = spread * np.sqrt(k * (n - k) / (n - 1))
    local = np.full(n, np.nan)
    np.divide(weights @ (x - x.mean()), denominator, out=local,
              where=(k > 1) & (denominator > 0))
    z[valid] = local
    return z, neighbour_counts


def adjust_bh(p_values):
    """Benjamini–Hochberg adjusted p-values, excluding unevaluated cells."""
    p_values = np.asarray(p_values, dtype=float)
    adjusted = np.full(p_values.shape, np.nan)
    valid = np.flatnonzero(np.isfinite(p_values))
    order = valid[np.argsort(p_values[valid])]
    ranked = p_values[order] * len(order) / np.arange(1, len(order) + 1)
    adjusted[order] = np.minimum(1, np.minimum.accumulate(ranked[::-1])[::-1])
    return adjusted


def classify(z_scores):
    z = np.asarray(z_scores, dtype=float)
    return np.select(
        [~np.isfinite(z), z >= 2.576, z >= 1.96, z >= 1.645,
         z <= -2.576, z <= -1.96, z <= -1.645],
        ["not_evaluated", "very_hot_hotspot", "hot_hotspot", "moderate_hotspot",
         "very_cold_coldspot", "cold_coldspot", "moderate_coldspot"],
        default="not_significant",
    )


def identify_clusters(frame, day, city):
    """Queen-contiguous connected components of FDR-significant hot cells."""
    hot = frame.loc[frame.fdr_significant & (frame.gi_z_score > 0)]
    ids = pd.Series(pd.NA, index=frame.index, dtype="string")
    if hot.empty:
        return ids, []
    geometries = hot.geometry.to_numpy()
    # Tolerance accommodates sub-centimetre reprojection and coordinate rounding.
    edges = STRtree(geometries).query(geometries, predicate="dwithin", distance=0.01)
    n = len(hot)
    graph = csr_matrix((np.ones(edges.shape[1]), (edges[0], edges[1])), shape=(n, n))
    _, labels = connected_components(graph, directed=False)
    clusters = []
    for label, members in hot.groupby(labels, sort=True):
        cluster_id = f"{city}-{day}-H{label + 1:03d}"
        ids.loc[members.index] = cluster_id
        clusters.append({
            "cluster_id": cluster_id, "observation_date": day, "cell_count": len(members),
            "area_km2": float(members.geometry.area.sum() / 1_000_000),
            "mean_observed_lst_celsius": float(members[TARGET].mean()),
            "max_observed_lst_celsius": float(members[TARGET].max()),
            "mean_gi_z_score": float(members.gi_z_score.mean()),
            "statistical_significance": "benjamini_hochberg_fdr_significant_hot_cells",
        })
    return ids, clusters


def analyze_date(frame, city, day, radius_m, quality):
    local = frame[OBSERVATION_FIELDS].to_crs(city_crs(city)).sort_values("grid_id").reset_index(drop=True)
    centroids = local.geometry.centroid
    values = local[TARGET].to_numpy(dtype=float)
    valid = np.isfinite(values)
    anomaly = np.full(len(values), np.nan)
    if valid.any():
        anomaly[valid] = values[valid] - values[valid].mean()
    z, k = gi_star(values, np.column_stack([centroids.x, centroids.y]), radius_m)
    local[TARGET] = np.where(valid, values, np.nan)
    local["lst_anomaly_celsius"] = anomaly
    local["gi_z_score"] = z
    local["nominal_p_value"] = 2 * ndtr(-np.abs(z))
    local["fdr_adjusted_p_value"] = adjust_bh(local.nominal_p_value)
    local["nominal_classification"] = classify(z)
    local["fdr_significant"] = local.fdr_adjusted_p_value <= FDR_ALPHA
    local["neighbour_count"] = k
    local["statistical_status"] = np.select(
        [~valid, k == 0, ~np.isfinite(z)], ["missing_observation", "isolated", "undefined"],
        default="evaluated",
    )
    local["data_quality_status"] = quality
    local["cluster_id"], clusters = identify_clusters(local, day, city)
    evaluated = np.isfinite(z)
    counts = local.nominal_classification.value_counts().to_dict()
    stats = {
        "observation_date": day,
        "valid_cells": int(valid.sum()), "evaluated_cells": int(evaluated.sum()),
        "isolated_cells": int((local.statistical_status == "isolated").sum()),
        "mean_observed_lst_celsius": float(local[TARGET].mean()),
        "max_observed_lst_celsius": float(local[TARGET].max()),
        "nominal_hotspot_count": int(sum(counts.get(key, 0) for key in (
            "very_hot_hotspot", "hot_hotspot", "moderate_hotspot"))),
        "nominal_coldspot_count": int(sum(counts.get(key, 0) for key in (
            "very_cold_coldspot", "cold_coldspot", "moderate_coldspot"))),
        "nominal_class_counts": counts,
        "fdr_hotspot_count": int((local.fdr_significant & (local.gi_z_score > 0)).sum()),
        "fdr_coldspot_count": int((local.fdr_significant & (local.gi_z_score < 0)).sum()),
        "cluster_count": len(clusters),
    }
    return local, stats, clusters


def base_status(info, radius_m):
    return {
        "city": info["city"], "city_name": info["city_name"],
        "available": False, "observations_available": bool(info.get("observations_file")),
        "reason": None, "method": "getis_ord_gi_star", "data_quality_status": info["status"],
        "data_classification": info["data_classification"],
        "pixel_qa_verified": info["pixel_qa_verified"], "sources": info["sources"],
        "study_bounds_wgs84": info.get("study_bounds_wgs84"),
        "observation_acquisition_dates": info["acquisition_dates"],
        "observation_coverage_pct": info["observation_coverage_pct"],
        "total_grid_cells": info["total_grid_cells"], "observed_lst_celsius": info["observed_lst_celsius"],
        "valid_grid_cells": info["valid_grid_cells"], "analysis_dates": [],
        "notice": QA_NOTICE if info["data_classification"] == "real_legacy_validation" else None,
        "radius_m": radius_m, "fdr_alpha": FDR_ALPHA, "date_stats": [], "clusters": [],
    }


def process_city(info, radius_m):
    city = info["city"]
    output = city_analysis_root(city, info) / "hotspots"
    stats = base_status(info, radius_m)
    frames = []
    if not info["hotspot_analysis_eligible"]:
        coverage = info["observation_coverage_pct"]
        coverage_label = f"{coverage:.2f}%" if coverage is not None else "unavailable"
        stats["reason"] = (
            f"No acquisition meets the exploratory threshold of {CITY_COVERAGE_THRESHOLD_PCT:g}% "
            f"coverage and {MIN_HOTSPOT_CELLS} observed cells. "
            f"Reported coverage: {coverage_label}. Observed cells: {info['valid_grid_cells']}."
        )
    else:
        try:
            observations = load_city_observations(info)
            if observations is None:
                raise ValueError("No Phase 1 observation dataset")
            for day, group in observations.groupby("observation_date", sort=True):
                if day not in info["hotspot_eligible_dates"]:
                    continue
                valid_count = np.isfinite(group[TARGET].to_numpy(dtype=float)).sum()
                if valid_count < MIN_HOTSPOT_CELLS or (
                    100 * valid_count / info["total_grid_cells"] < CITY_COVERAGE_THRESHOLD_PCT
                ):
                    continue
                analyzed, daily, clusters = analyze_date(group, city, day, radius_m, info["status"])
                daily["observation_coverage_pct"] = 100 * int(valid_count) / info["total_grid_cells"]
                frames.append(analyzed)
                stats["date_stats"].append(daily)
                stats["clusters"].extend(clusters)
            stats["analysis_dates"] = [day["observation_date"] for day in stats["date_stats"]]
            stats["available"] = any(day["evaluated_cells"] > 0 for day in stats["date_stats"])
            if not stats["available"]:
                stats["reason"] = "No acquisition had enough usable observations and valid neighbourhoods."
        except Exception as error:
            stats = base_status(info, radius_m)
            stats["reason"] = f"City analysis failed ({type(error).__name__}): {error}"
            frames = []
    if frames:
        results = gpd.GeoDataFrame(pd.concat(frames, ignore_index=True), crs=city_crs(city))
        output.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output) as tmp:
            staged = Path(tmp)
            results.to_parquet(staged / "hotspots.parquet", index=False)
            (staged / "hotspots.geojson").write_text(results.to_crs(4326).to_json(drop_id=True))
            for name in ("hotspots.parquet", "hotspots.geojson"):
                (staged / name).replace(output / name)
        stats["hotspot_geojson_available"] = True
    else:
        stats["hotspot_geojson_available"] = False
    write_json(output / "hotspot_stats.json", stats)
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--radius-m", type=float, default=DEFAULT_RADIUS_M)
    args = parser.parse_args()
    if not np.isfinite(args.radius_m) or args.radius_m <= 0:
        parser.error("--radius-m must be positive and finite")
    phase1 = json.loads(PHASE1_STATUS.read_text())
    reports = {}
    for city, info in phase1["cities"].items():
        report = process_city(info, args.radius_m)
        reports[city] = report
        print(f"{city}: {'processed' if report['available'] else report['reason']}", flush=True)
    write_json(HOTSPOT_STATUS, {
        "radius_m": args.radius_m, "fdr_alpha": FDR_ALPHA, "city_count": len(reports),
        "processed_city_count": sum(report["available"] for report in reports.values()),
        "cities": reports,
    })
    if not any(report["available"] for report in reports.values()):
        parser.exit(1, "No cities had analyzable satellite observations. See hotspot_summary.json.\n")


if __name__ == "__main__":
    main()
