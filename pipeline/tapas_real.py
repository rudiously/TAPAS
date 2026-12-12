"""Build TAPAS city observation tables without reading demo predictors."""

import argparse
from datetime import date, timedelta
from importlib.util import find_spec
import json
import re
from tempfile import TemporaryDirectory
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree

import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import Transformer
from shapely.geometry import box

from pipeline.config import (
    CITIES, CITY_BBOX, GRID_CELL_SIZE_M, LANDSAT_OFFSET, LANDSAT_SCALE_FACTOR,
    PROCESSED_DIR, utm_epsg_for,
)

STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
CITY_CONFIG = {
    **CITIES,
    "phoenix": {"name": "Phoenix (legacy)", "bbox": CITY_BBOX, "center": (-112.07, 33.45)},
}
INDIAN_CITIES = tuple(city for city, config in CITIES.items() if config["country"] == "India")
CRS = utm_epsg_for(*CITIES["pune"]["center"])
TARGET = "observed_lst_celsius"
REAL_ROOT = PROCESSED_DIR.parent / "real"
REAL_DIR = REAL_ROOT / "pune"
CITY_COVERAGE_THRESHOLD_PCT = 50.0
MIN_HOTSPOT_CELLS = 30
PILOT = (73.838, 18.520, 73.855, 18.537)
QA_REJECT = 0b111111
ST_B10_VALID_DN = (293, 61440)
PREDICTOR_RANGES = {
    "ndvi_mean": (-1, 1), "ndbi_mean": (-1, 1), "ndwi_mean": (-1, 1),
    "estimated_albedo": (0, 1), "frac_vegetation": (0, 1),
    "frac_water": (0, 1), "frac_impervious": (0, 1),
    "building_density": (0, 1), "elevation_m": (-500, 9000),
    "air_temp_max": (-90, 65), "wind_speed_mean": (0, 120),
    "solar_radiation": (0, 1500),
}
OPTICAL = tuple(PREDICTOR_RANGES)[:6]
REQUIRED = {
    "grid_id", "city", "observation_date", "geometry", TARGET,
    "landsat_scene_id", "data_classification", "valid_lst_samples",
    "lst_sample_coverage", "sentinel_scene_id", "optical_sample_coverage",
}


def city_crs(city):
    return utm_epsg_for(*CITY_CONFIG[city]["center"])


def city_bbox(city):
    bounds = CITY_CONFIG[city]["bbox"]
    return tuple(bounds[key] for key in ("west", "south", "east", "north"))


def build_grid(bbox, resolution=100, city="pune"):
    if not 30 <= resolution <= 1000:
        raise ValueError("Grid resolution must be 30–1000 m")
    crs = city_crs(city)
    bounds = Transformer.from_crs(4326, crs, always_xy=True).transform_bounds(*bbox)
    xmin, ymin, xmax, ymax = bounds
    xs = range(int(np.floor(xmin / resolution)), int(np.ceil(xmax / resolution)))
    ys = range(int(np.floor(ymin / resolution)), int(np.ceil(ymax / resolution)))
    return gpd.GeoDataFrame(
        [
            (f"{city}-{crs.split(':')[1]}-{resolution}-{x}-{y}", city,
             box(x * resolution, y * resolution, (x + 1) * resolution, (y + 1) * resolution))
            for y in ys for x in xs
        ],
        columns=["grid_id", "city", "geometry"], crs=crs,
    )


def landsat_celsius(dn, qa):
    """Return calibrated ST_B10 with fill, cloud, cirrus, shadow and snow masked."""
    valid_qa = np.isfinite(qa)
    flags = np.where(valid_qa, qa, QA_REJECT).astype(np.uint16)
    valid = valid_qa & ((flags & QA_REJECT) == 0) & (dn >= ST_B10_VALID_DN[0]) & (dn <= ST_B10_VALID_DN[1])
    return np.where(valid, dn * LANDSAT_SCALE_FACTOR + LANDSAT_OFFSET - 273.15, np.nan)


def ratio(a, b):
    out = np.full(a.shape, np.nan)
    np.divide(a - b, a + b, out=out, where=(a + b) > 0)
    return out


def optical_features(bands, scl):
    # SCL 4 vegetation, 5 bare/built surfaces, 6 water, 7 unclassified.
    good = np.isin(scl, [4, 5, 6, 7])
    blue, green, red, nir, swir1, swir2 = (
        np.where(good & (band >= 0) & (band <= 1), band, np.nan)
        for band in bands
    )
    albedo = (
        0.356 * blue + 0.130 * red + 0.373 * nir
        + 0.085 * swir1 + 0.072 * swir2 - 0.0018
    )
    return {
        "ndvi_mean": ratio(nir, red), "ndbi_mean": ratio(swir1, nir),
        "ndwi_mean": ratio(green, nir),
        "estimated_albedo": np.where((albedo >= 0) & (albedo <= 1), albedo, np.nan),
        "frac_vegetation": np.where(good, scl == 4, np.nan),
        "frac_water": np.where(good, scl == 6, np.nan),
    }


def validate(frame, require_training=False):
    missing = REQUIRED.union(PREDICTOR_RANGES) - set(frame)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    if frame.empty or frame[list(REQUIRED - {"sentinel_scene_id", "optical_sample_coverage",
                                              "lst_sample_coverage", "valid_lst_samples"})].isna().any().any():
        raise ValueError("Missing observation, grid, or provenance values")
    cities = frame.city.unique()
    if len(cities) != 1 or cities[0] not in CITY_CONFIG:
        raise ValueError("Expected one registered city per observation file")
    if frame.crs != city_crs(cities[0]) or not frame.geometry.is_valid.all() or frame.geometry.is_empty.any():
        raise ValueError("Invalid geometry or CRS")
    if not np.isfinite(frame[TARGET]).all():
        raise ValueError("Nonfinite observed temperature")
    pd.to_datetime(frame.observation_date, format="%Y-%m-%d", errors="raise")
    if frame.duplicated(["city", "grid_id", "observation_date"]).any():
        raise ValueError("Duplicate grid-date records")
    classes = set(frame.data_classification)
    if classes not in ({"real_satellite_qa"}, {"real_legacy_validation"}):
        raise ValueError("Unsupported or synthetic data classification")
    for name, (low, high) in PREDICTOR_RANGES.items():
        if not frame[name].dropna().between(low, high).all():
            raise ValueError(f"Out-of-range feature: {name}")
    if require_training:
        if classes != {"real_satellite_qa"}:
            raise ValueError("Training requires QA-masked satellite observations")
        if not frame.lst_sample_coverage.between(0, 1, inclusive="right").all() or not (
            frame.valid_lst_samples > 0
        ).all():
            raise ValueError("Invalid Landsat sample coverage")
        if not any(frame[name].notna().any() for name in PREDICTOR_RANGES):
            raise ValueError("Training requires at least one real predictor")


def load_training_data(path):
    """Phase 2 entry point. Apply the predictor allowlist and keep missing values."""
    frame = gpd.read_parquet(path)
    validate(frame, require_training=True)
    cols = [name for name in PREDICTOR_RANGES if frame[name].notna().any()]
    return frame[cols], frame[TARGET], frame


def raster_layout(grid, pitch):
    from rasterio.features import rasterize
    from rasterio.transform import from_origin

    x0, y0, x1, y1 = grid.total_bounds
    width, height = int(np.ceil((x1 - x0) / pitch)), int(np.ceil((y1 - y0) / pitch))
    transform = from_origin(x0, y1, pitch, pitch)
    labels = rasterize(
        ((geom, i) for i, geom in enumerate(grid.geometry, start=1)),
        out_shape=(height, width), transform=transform, dtype="int32",
    )
    return transform, labels, grid.crs


def diagnostic(error):
    """Strip URL query strings which can include short-lived asset credentials."""
    return re.sub(r"(https?://[^\s'\"?]+)\?[^\s'\"]+", r"\1", str(error))


def read_band(item, keys, layout):
    import planetary_computer
    import rasterio
    from rasterio.vrt import WarpedVRT

    asset = next((item.assets[key] for key in keys if key in item.assets), None)
    if asset is None:
        raise ValueError(f"{item.id} lacks {keys}")
    transform, labels, crs = layout
    height, width = labels.shape
    with rasterio.Env(GDAL_HTTP_TIMEOUT=35, GDAL_HTTP_CONNECTTIMEOUT=10, GDAL_HTTP_MAX_RETRY=0, GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open(planetary_computer.sign(asset.href)) as src:
            with WarpedVRT(src, crs=crs, transform=transform, width=width,
                           height=height, dtype="float32", nodata=np.nan) as vrt:
                return vrt.read(1)


def aggregate(values, labels, cells):
    valid = (labels > 0) & np.isfinite(values)
    counts = np.bincount(labels[valid], minlength=cells + 1)[1:]
    sums = np.bincount(labels[valid], weights=values[valid], minlength=cells + 1)[1:]
    total = np.bincount(labels.ravel(), minlength=cells + 1)[1:]
    means = np.divide(sums, counts, out=np.full(cells, np.nan), where=counts > 0)
    coverage = np.divide(counts, total, out=np.zeros(cells), where=total > 0)
    return means, counts, coverage


def sentinel_reflectance(item, layout):
    import planetary_computer

    keys = [("B02", 1), ("B03", 2), ("B04", 3), ("B08", 7), ("B11", 11), ("B12", 12)]
    # Read ESA product-level quantification and per-band BOA offsets. Baseline
    # 04.00 onward requires offsets for the provider's original L2A DNs.
    metadata = item.assets.get("product-metadata")
    if metadata is None:
        raise ValueError(f"{item.id} lacks product metadata for reflectance calibration")
    with urlopen(planetary_computer.sign(metadata.href), timeout=35) as response:
        root = ElementTree.parse(response).getroot()
    values = {element.tag.split("}")[-1]: element.text for element in root.iter()}
    quantification = float(values["BOA_QUANTIFICATION_VALUE"])
    baseline = float(values["PROCESSING_BASELINE"])
    offsets = {
        int(element.attrib["band_id"]): float(element.text)
        for element in root.iter() if element.tag.split("}")[-1] == "BOA_ADD_OFFSET"
    }
    bands = []
    for key, band_id in keys:
        dn = read_band(item, (key,), layout)
        offset = offsets[band_id] if baseline >= 4 else offsets.get(band_id, 0)
        bands.append(np.where(dn > 0, (dn + offset) / quantification, np.nan))
    return bands


def scene_entry(item, keys):
    return {
        "id": item.id, "collection": item.collection_id,
        "acquired_at": item.properties["datetime"],
        "platform": item.properties.get("platform"),
        "processing_level": item.properties.get("landsat:processing_level"),
        "published_pixel_spacing_m": item.properties.get("gsd"),
        "scene_cloud_cover_pct": item.properties.get("eo:cloud_cover"),
        "assets": {key: item.assets[key].href for key in keys if key in item.assets},
    }


def acquisition_frame(grid, landsat, thermal_layout, minimum_coverage):
    dn = read_band(landsat, ("lwir11", "ST_B10"), thermal_layout)
    qa = read_band(landsat, ("qa_pixel", "QA_PIXEL"), thermal_layout)
    means, counts, coverage = aggregate(landsat_celsius(dn, qa), thermal_layout[1], len(grid))
    frame = grid.copy()
    frame[TARGET] = means
    frame["valid_lst_samples"] = counts
    frame["lst_sample_coverage"] = coverage
    frame["observation_date"] = landsat.datetime.date().isoformat()
    frame["landsat_scene_id"] = landsat.id
    frame["data_classification"] = "real_satellite_qa"
    return frame.loc[(counts > 0) & (coverage >= minimum_coverage)].copy()


def add_sentinel(frame, layout, cells, items, issues):
    """Mosaic QA-masked features from a single Sentinel acquisition day."""
    mosaic = None
    used = []
    for item in items:
        try:
            scl = read_band(item, ("SCL",), layout)
            features = optical_features(sentinel_reflectance(item, layout), scl)
        except Exception as error:
            issues.append(f"Sentinel-2 {item.id}: {type(error).__name__}: {diagnostic(error)}")
            continue
        clear = np.isfinite(features["frac_vegetation"])
        if mosaic is None:
            mosaic = {key: np.full_like(values, np.nan, dtype=float) for key, values in features.items()}
        take = clear & ~np.isfinite(mosaic["frac_vegetation"])
        if take.any():
            for key in mosaic:
                mosaic[key][take] = features[key][take]
            used.append(item)
    if not used:
        return []
    for name, values in mosaic.items():
        means, _, _ = aggregate(values, layout[1], cells)
        frame[name] = means[frame.index]
    _, _, coverage = aggregate(mosaic["frac_vegetation"], layout[1], cells)
    frame["optical_sample_coverage"] = coverage[frame.index]
    frame["sentinel_scene_id"] = "|".join(item.id for item in used)
    return used


def fill_unavailable(frame):
    for name in (*PREDICTOR_RANGES, "optical_sample_coverage"):
        if name not in frame:
            frame[name] = np.nan
    if "sentinel_scene_id" not in frame:
        frame["sentinel_scene_id"] = pd.Series(pd.NA, index=frame.index, dtype="string")
    return frame


def open_catalog():
    packages = ("pystac_client", "planetary_computer", "rasterio")
    missing = [package for package in packages if find_spec(package) is None]
    if missing:
        raise ModuleNotFoundError(f"Missing live dependencies: {', '.join(missing)}")
    from pystac_client import Client
    from pystac_client.stac_api_io import StacApiIO

    return Client.open(STAC_URL, stac_io=StacApiIO(timeout=15, max_retries=0))


def live_observations(args, city, catalog):
    grid = build_grid(PILOT if args.pilot else city_bbox(city), args.resolution, city)
    lonlat = grid.to_crs(4326).total_bounds.tolist()
    thermal_keys = ("lwir11", "ST_B10", "qa_pixel", "QA_PIXEL", "st_qa", "ST_QA", "qa")
    optical_keys = ("B02", "B03", "B04", "B08", "B11", "B12", "SCL", "product-metadata")
    items = list(catalog.search(
        method="GET", collections=["landsat-c2-l2"], bbox=lonlat,
        datetime=f"{args.start}/{args.end}", max_items=60,
        query={"eo:cloud_cover": {"lt": 60}, "platform": {"in": ["landsat-8", "landsat-9"]}},
    ).items())
    items.sort(key=lambda item: (item.properties.get("eo:cloud_cover", 100), item.id))
    thermal_layout = raster_layout(grid, 30)
    optical_layout = raster_layout(grid, 20)
    frames, sources, issues = [], [], []
    processed_dates = set()
    checkpoint = getattr(args, "checkpoint", None)
    if checkpoint and checkpoint.is_dir():
        for manifest in sorted(checkpoint.glob("*/checkpoint.json")):
            record = json.loads(manifest.read_text())
            cached = gpd.read_parquet(manifest.parent / "observations.parquet")
            validate(cached)
            if not cached.city.eq(city).all():
                raise ValueError("Checkpoint city mismatch")
            frames.append(cached)
            sources.extend(record["sources"])
            issues.extend(record["issues"])
            processed_dates.add(date.fromisoformat(manifest.parent.name))
            if len(frames) >= args.dates:
                break
    for item in items[:max(8, args.dates * 4)]:
        if len(frames) >= args.dates:
            break
        source_start, issue_start = len(sources), len(issues)
        day = item.datetime.date()
        if day in processed_dates or not any(key in item.assets for key in thermal_keys[:2]):
            continue
        try:
            frame = acquisition_frame(grid, item, thermal_layout, args.min_coverage)
        except (OSError, ValueError, RuntimeError) as error:
            issues.append(f"Landsat {item.id}: {type(error).__name__}: {diagnostic(error)}")
            continue
        if frame.empty:
            issues.append(f"Landsat {item.id}: no grid cells meet sample coverage threshold")
            continue
        if getattr(args, "require_live", False) and (
            len(frame) < MIN_HOTSPOT_CELLS or 100 * len(frame) / len(grid) < CITY_COVERAGE_THRESHOLD_PCT
        ):
            issues.append(f"Landsat {item.id}: insufficient study-grid coverage")
            continue
        processed_dates.add(day)
        sources.append(scene_entry(item, thermal_keys))
        try:
            matches = list(catalog.search(
                method="GET", collections=["sentinel-2-l2a"], bbox=lonlat, max_items=40,
                datetime=f"{day - timedelta(days=10)}/{day + timedelta(days=10)}",
                query={"eo:cloud_cover": {"lt": 60}},
            ).items())
            matches.sort(key=lambda scene: (
                abs((scene.datetime.date() - day).days),
                scene.properties.get("eo:cloud_cover", 100), scene.id,
            ))
            by_day = {}
            for scene in matches:
                by_day.setdefault(scene.datetime.date(), []).append(scene)
            best_coverage = 0
            best_scenes = []
            for group in list(by_day.values())[:4]:
                candidate = frame.copy()
                used = add_sentinel(candidate, optical_layout, len(grid), group, issues)
                if not used:
                    continue
                score = candidate.optical_sample_coverage.mean()
                if score > best_coverage:
                    best_coverage, best_scenes, best_frame = score, used, candidate
                if best_coverage >= 0.98:
                    break
            if best_scenes:
                frame = best_frame
                sources.extend(scene_entry(scene, optical_keys) for scene in best_scenes)
            else:
                issues.append(f"No usable Sentinel-2 mosaic for {day}.")
        except Exception as error:
            issues.append(f"Sentinel-2 search for {day}: {type(error).__name__}: {diagnostic(error)}")
        frame = fill_unavailable(frame)
        frames.append(frame)
        if checkpoint:
            output = checkpoint / day.isoformat()
            output.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=output) as staging:
                pending = Path(staging) / "observations.parquet"
                frame.to_parquet(pending, index=False)
                pending.replace(output / pending.name)
            write_json(output / "checkpoint.json", {"sources": sources[source_start:], "issues": issues[issue_start:]})
        print(f"{city} {day}: {len(frame)}/{len(grid)} valid grid cells", flush=True)
        if len(frames) >= args.dates:
            break
    if not frames:
        raise RuntimeError(f"No QA-masked Landsat grid observations obtained. {issues}")
    return gpd.GeoDataFrame(pd.concat(frames, ignore_index=True), crs=grid.crs), len(grid), sources, issues


def legacy_observations(city="pune"):
    path = PROCESSED_DIR / city / "landsat_validation.geojson"
    meta_path = path.with_name("landsat_validation_meta.json")
    meta = json.loads(meta_path.read_text())
    frame = gpd.read_file(path)[["grid_id", "geometry", "lst_satellite_c"]]
    observed = pd.to_numeric(frame.lst_satellite_c, errors="raise")
    finite = observed.notna() & np.isfinite(observed)
    scene = re.fullmatch(r"(LC08|LC09)_L2SP_\d{6}_(\d{8})_\d{2}_T[12]", meta["scene_id"])
    acquired = pd.Timestamp(meta["scene_datetime"])
    bounds = box(*city_bbox(city))
    footprint = frame.to_crs(4326)
    if (
        meta["city_id"] != city or scene is None
        or scene[2] != acquired.strftime("%Y%m%d")
        or meta.get("platform") != f"landsat-{int(scene[1][2:])}"
        or "Landsat Collection 2 Level-2 Surface Temperature" not in meta["source"]
        or len(frame) != meta["total_cells"] or finite.sum() != meta["cells_covered"]
        or (observed.notna() & ~finite).any()
        or not frame.grid_id.is_unique or frame.grid_id.isna().any()
        or not frame.geometry.is_valid.all() or frame.geometry.is_empty.any()
        or not footprint.geometry.intersects(bounds.buffer(0.02)).all()
    ):
        raise ValueError("Bundled observations do not match recorded Landsat provenance or footprint")
    total = len(frame)
    frame = frame.loc[finite].rename(columns={"lst_satellite_c": TARGET}).to_crs(city_crs(city))
    frame["city"] = city
    frame["observation_date"] = acquired.date().isoformat()
    frame["landsat_scene_id"] = meta["scene_id"]
    frame["data_classification"] = "real_legacy_validation"
    frame["valid_lst_samples"] = np.nan
    frame["lst_sample_coverage"] = np.nan
    source = {
        "id": meta["scene_id"], "acquired_at": meta["scene_datetime"],
        "platform": meta["platform"], "source": meta["source"],
        "scene_cloud_cover_pct": meta["cloud_cover_pct"],
        "files": [str(file.relative_to(PROCESSED_DIR.parent.parent)) for file in (path, meta_path)],
    }
    issues = ["Bundled zonal means only. Raw pixels and QA bands are unavailable.",
              "Legacy nominal 500 m geometry is retained and only reprojected."]
    return fill_unavailable(frame), total, [source], issues


def quality_report(frame, total, sources, issues, resolution, city="pune", classification=None):
    if classification is None:
        classification = frame.data_classification.iloc[0]
    qa_verified = classification == "real_satellite_qa"
    counts = frame.groupby("observation_date").grid_id.nunique().to_dict()
    for source in sources:
        if source.get("collection") != "sentinel-2-l2a":
            counts.setdefault(source["acquired_at"][:10], 0)
    dates = sorted(counts)
    coverage = 100 * len(frame) / (total * len(dates)) if total and dates else None
    predictors = [name for name in PREDICTOR_RANGES if frame[name].notna().any()]
    eligible_dates = [
        day for day in dates if counts[day] >= MIN_HOTSPOT_CELLS
        and 100 * counts[day] / total >= CITY_COVERAGE_THRESHOLD_PCT
    ]
    training_eligible = False
    training_reason = "QA-masked LST and real predictors are required."
    if qa_verified:
        try:
            validate(frame, require_training=True)
            training_eligible = True
            training_reason = None
        except ValueError as error:
            training_reason = str(error)
    if coverage is None:
        status = classification
    elif not eligible_dates:
        status = "insufficient_observation_coverage"
    elif qa_verified:
        status = "real_data_qa_verified"
    else:
        status = "legacy_satellite_qa_unverified"
    return {
        "city": city, "city_name": CITY_CONFIG[city]["name"], "status": status,
        "data_classification": classification, "sources": sources, "acquisition_dates": dates,
        "grid_resolution_m": resolution, "crs": city_crs(city), "total_grid_cells": total,
        "valid_grid_cells": int(frame.grid_id.nunique()), "observation_coverage_pct": coverage,
        "coverage_pct_by_date": {day: 100 * counts[day] / total for day in dates},
        "valid_grid_cells_by_date": counts, "rows": len(frame), "columns": list(frame),
        "available_real_predictors": predictors,
        "missing_feature_pct": {
            name: float(100 * frame[name].isna().mean()) if len(frame) else None
            for name in PREDICTOR_RANGES
        },
        "observed_lst_celsius": (
            frame[TARGET].agg(["min", "max", "mean"]).to_dict() if len(frame) else None
        ),
        "pixel_qa_verified": qa_verified,
        "cloud_masking": (
            "Landsat QA_PIXEL bits 0–5 and ST_B10 valid DN; Sentinel clear SCL classes 4–7"
            if qa_verified else "Raw pixel QA unavailable. Scene-level cloud percentage is metadata only."
        ),
        "hotspot_analysis_eligible": bool(eligible_dates),
        "hotspot_scope": (
            ("qa_verified" if qa_verified else "exploratory_legacy_only") if eligible_dates else None
        ),
        "hotspot_eligible_dates": eligible_dates,
        "real_data_training_eligible": training_eligible,
        "real_data_training_blocker": training_reason,
        "known_limitations": issues + [
            "Grid aggregation does not increase the native thermal observation resolution.",
            "SCL vegetation and water fractions and estimated albedo are optical proxies.",
            "Impervious fraction, buildings, elevation and weather are unavailable in this implementation.",
        ],
    }


def unavailable_report(city, issue, invalid_bundle=False):
    from pyarrow.parquet import ParquetFile

    path = PROCESSED_DIR / city / "features.parquet"
    total = None
    if path.is_file():
        try:
            # Only inspect the row count. Never import synthetic predictor or target values.
            total = ParquetFile(path).metadata.num_rows
        except (OSError, ValueError):
            pass
    classification = "synthetic_demo_only" if total is not None and not invalid_bundle else "data_unavailable"
    frame = fill_unavailable(pd.DataFrame(columns=["grid_id", "observation_date", TARGET]))
    return quality_report(frame, total, [], [issue], GRID_CELL_SIZE_M, city, classification)


def write_json(path, report):
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as staging:
        pending = Path(staging) / path.name
        pending.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
        pending.replace(path)


def publish(frame, report, output):
    output.mkdir(parents=True, exist_ok=True)
    if not frame.empty:
        path = output / "observations.parquet"
        # Keep existing compatible exports byte-for-byte on repeat offline runs.
        if not path.exists() or not frame.reset_index(drop=True).equals(gpd.read_parquet(path)):
            with TemporaryDirectory(dir=output) as staging:
                pending = Path(staging) / path.name
                frame.to_parquet(pending, index=False)
                pending.replace(path)
        report["observations_file"] = str(path.relative_to(REAL_ROOT.parent.parent))
    else:
        report["observations_file"] = None
    report["quality_report_file"] = str((output / "quality.json").relative_to(REAL_ROOT.parent.parent))
    write_json(output / "quality.json", report)
    return report


def process_city(city, args, catalog=None, live_error=None):
    if catalog is not None:
        try:
            frame, total, sources, issues = live_observations(args, city, catalog)
            validate(frame)
        except Exception as error:
            live_error = f"Live processing failed ({type(error).__name__}): {error}"
        else:
            report = quality_report(frame, total, sources, issues, args.resolution, city)
            if getattr(args, "require_live", False) and len(report["hotspot_eligible_dates"]) < 3:
                return unavailable_report(city, "Fewer than three acquisitions met the study-grid coverage threshold.")
            report["study_bounds_wgs84"] = list(PILOT if args.pilot else city_bbox(city))
            report["minimum_lst_sample_coverage"] = args.min_coverage
            region = "shivajinagar" if args.pilot else city
            return publish(frame, report, REAL_ROOT / city / getattr(args, "release", f"{region}_{args.resolution}m"))

    if getattr(args, "require_live", False):
        return unavailable_report(city, live_error or "Live satellite catalog unavailable.")

    folder = PROCESSED_DIR / city
    output = REAL_ROOT / city / "legacy_validation"
    try:
        frame, total, sources, issues = legacy_observations(city)
        if not frame.empty:
            validate(frame)
    except Exception as error:
        has_bundle = any((folder / f"landsat_validation{suffix}").exists()
                         for suffix in (".geojson", "_meta.json"))
        issue = (f"Bundled validation rejected ({type(error).__name__}): {error}"
                 if has_bundle else "No bundled Landsat validation records.")
        report = unavailable_report(city, issue, invalid_bundle=has_bundle)
        output = REAL_ROOT / city / "availability"
        frame = pd.DataFrame()
    else:
        report = quality_report(frame, total, sources, issues, GRID_CELL_SIZE_M, city,
                                "real_legacy_validation")
    if live_error:
        report["live_error"] = live_error
    report["minimum_lst_sample_coverage"] = None
    return publish(frame, report, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--city", action="extend", nargs="+", choices=CITY_CONFIG)
    selection.add_argument("--all-cities", action="store_true", help="Select all Indian cities")
    parser.add_argument("--offline", "--legacy-validation", action="store_true", dest="offline",
                        help="Read bundled observations without contacting the catalog")
    parser.add_argument("--require-live", action="store_true",
                        help="Require at least three usable dates and disable legacy fallback")
    parser.add_argument("--pilot", action="store_true", help="Use a Shivajinagar bounding box")
    parser.add_argument("--resolution", type=int, choices=(100, 500), default=100)
    parser.add_argument("--start", type=date.fromisoformat, default=date(2026, 3, 1))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2026, 5, 31))
    parser.add_argument("--dates", type=int, default=3)
    parser.add_argument("--min-coverage", type=float, default=0.5)
    args = parser.parse_args()
    cities = INDIAN_CITIES if args.all_cities else tuple(dict.fromkeys(args.city or ("pune",)))
    if args.start > args.end or args.dates < 1 or not 0 < args.min_coverage <= 1:
        parser.error("Expected a valid date range, positive date count and coverage in (0, 1]")
    if args.pilot and (cities != ("pune",) or args.offline):
        parser.error("--pilot requires live Pune processing")
    if args.require_live and (args.offline or args.dates < 3):
        parser.error("--require-live requires live processing and at least three requested dates")

    catalog, live_error = None, None
    if not args.offline:
        try:
            catalog = open_catalog()
        except Exception as error:
            live_error = f"Catalog setup failed ({type(error).__name__}): {error}"
            print(live_error, flush=True)
            if args.require_live:
                parser.exit(1, "Live acquisition failed before processing any city.\n")
            print("Continuing with bundled records.", flush=True)

    reports = {}
    for city in cities:
        try:
            report = process_city(city, args, catalog, live_error)
        except Exception as error:
            report = unavailable_report(city, f"City processing failed ({type(error).__name__}): {error}",
                                        invalid_bundle=True)
        reports[city] = report
        print(f"{city}: {report['valid_grid_cells']}/{report['total_grid_cells']} cells, "
              f"{report['status']}", flush=True)

    if args.require_live:
        filename = "city_data_status_live_attempt.json"
    else:
        filename = "city_data_status.json" if args.all_cities else "city_data_status_selected.json"
    write_json(REAL_ROOT / filename, {
        "mode": "live_only" if args.require_live else "offline" if args.offline else "live_with_offline_fallback",
        "city_count": len(reports), "city_coverage_threshold_pct": CITY_COVERAGE_THRESHOLD_PCT,
        "minimum_hotspot_cells": MIN_HOTSPOT_CELLS, "cities": reports,
    })
    print(f"Status report: {REAL_ROOT / filename}")
    if args.require_live and not all(report["rows"] for report in reports.values()):
        parser.exit(1, "At least one city failed the live acquisition gate. See the status report.\n")
    if not any(report["rows"] for report in reports.values()):
        parser.exit(1, "No usable satellite observations in this run. See the status report.\n")


if __name__ == "__main__":
    main()
