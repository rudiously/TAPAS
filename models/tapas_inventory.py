"""Mapped surface inventory and transparent screening for an observed grid."""

import json

import geopandas as gpd
import pandas as pd
from shapely import union_all
from shapely.geometry import shape

from models.tapas_hotspots import city_analysis_root
from pipeline.tapas_real import REAL_ROOT

WEIGHTS = {"anomaly": 0.30, "recurrence": 0.30, "statistical": 0.20, "candidate": 0.15, "infrastructure": 0.05}
FORMULA = "Weighted mean of observed components: positive anomaly capped at 10°C / 10, recurrence fraction, significant hot flag, distinct candidate fraction and infrastructure availability. Missing components are omitted."
SCREENING = {
    "cool_roofs": ("roof", "Roof geometry, material, ownership and coating compatibility"),
    "green_roofs": ("roof", "Structural loading, drainage, access and irrigation"),
    "tree_cover": ("park", "Plantable space, existing trees, buried utilities, ownership and irrigation"),
    "reflective_pavements": ("pavement", "Paving material, traffic, glare and pedestrian conditions"),
    "water_cooling": (None, "Permitted site, safe water source, water balance and maintenance"),
}


def cache_folder(city):
    return REAL_ROOT / city / "infrastructure"


def measures(features, boundary):
    groups = {}
    for feature in features:
        kind = feature["properties"]["surface"]
        geometry = shape(feature["geometry"])
        if geometry.is_valid and not geometry.is_empty:
            groups.setdefault(kind, []).append(geometry.intersection(boundary))
    surfaces = {key: union_all(items) for key, items in groups.items()}
    building = surfaces.get("building", union_all([]))
    water = surfaces.get("water", union_all([]))
    pavement = surfaces.get("pavement", union_all([])).difference(building.union(water))
    park = surfaces.get("park", union_all([])).difference(building.union(water).union(pavement))
    values = {name: (float(surfaces[name].length if name == "road" else surfaces[name].area)
                      if name in surfaces else None) for name in ("building", "road", "park", "water", "pavement")}
    limits = {"roof": float(building.area) or None, "park": float(park.area) or None,
              "pavement": float(pavement.area) or None}
    return values, limits


def evidence(city, frame):
    if frame is None or len(frame) != 1:
        return None
    row = frame.iloc[0]
    grid_id = row.grid_id
    path = cache_folder(city) / f"{grid_id}.json"
    partial = json.loads(path.read_text()) if path.is_file() else None
    mapped, limits, display = {}, {}, []
    if partial:
        features = gpd.GeoDataFrame.from_features(partial["features"], crs=4326) if partial["features"] else None
        projected = features.to_crs(frame.crs).__geo_interface__["features"] if features is not None else []
        mapped, limits = measures(projected, row.geometry)
        if features is not None:
            outline = frame.to_crs(4326).geometry.iloc[0]
            clipped = features.loc[features.geometry.intersects(outline)].copy()
            clipped.geometry = clipped.geometry.intersection(outline)
            display = clipped.__geo_interface__["features"]
    screens = {}
    for name, (pool, checks) in SCREENING.items():
        cap = limits.get(pool)
        excluded = pool in ("park", "pavement") and mapped.get(pool) and not cap
        status = "candidate_area_identified" if cap else "excluded_by_known_constraints" if excluded else "insufficient_evidence"
        screens[name] = {"status": status,
                         "known_constraints": ["Mapped overlap removes the candidate envelope"] if excluded else [],
                         "missing_information": checks.split(", "),
                         "candidate_area_m2": cap, "surface_pool": pool,
                         "support": {"roof": "Mapped building footprint envelope", "park": "Mapped park search envelope",
                                     "pavement": "Explicitly mapped paved area"}.get(pool) if cap else None,
                         "field_verification": checks}
    proxies = {key: float(row[key]) if key in row and pd.notna(row[key]) else None
               for key in ("frac_vegetation", "frac_water")}
    return {"grid_id": grid_id, "mapped": mapped, "proxies": proxies, "candidate_limits_m2": limits, "screens": screens,
            "source": partial["source"] if partial else None, "features": display,
            "limitations": ["OpenStreetMap ways are incomplete. Missing mapping is unknown.",
                            "Candidate limits are screening envelopes. Site suitability requires field verification."]}


def priority(city, grid_id, day, inventory, weights):
    root = city_analysis_root(city)
    path = root / "hotspots" / "hotspots.parquet"
    daily = pd.read_parquet(path, columns=["lst_anomaly_celsius", "gi_z_score", "fdr_significant"],
                            filters=[("grid_id", "==", grid_id), ("observation_date", "==", day)]) if path.is_file() else None
    path = root / "persistence" / "persistence.parquet"
    history = pd.read_parquet(path, columns=["hotspot_frequency", "valid_dates"],
                              filters=[("grid_id", "==", grid_id)]) if path.is_file() else None
    values = {"anomaly": None, "recurrence": None, "statistical": None, "candidate": None,
              "infrastructure": float(bool(inventory["source"]))}
    if daily is not None and not daily.empty:
        row = daily.iloc[0]
        values["anomaly"] = min(1., max(0., float(row.lst_anomaly_celsius) / 10))
        if pd.notna(row.gi_z_score):
            values["statistical"] = float(row.fdr_significant and row.gi_z_score > 0)
    if history is not None and not history.empty and history.iloc[0].valid_dates >= 3:
        values["recurrence"] = float(history.iloc[0].hotspot_frequency)
    areas = [area for area in inventory["candidate_limits_m2"].values() if area is not None]
    if areas:
        values["candidate"] = min(1., sum(areas) / 250000)
    total = sum(weights[key] for key, value in values.items() if value is not None)
    score = sum(value * weights[key] for key, value in values.items() if value is not None) / total if total else None
    return {"score": score, "weights": weights, "components": values, "formula": FORMULA}
