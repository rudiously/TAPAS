"""Acquire and validate sequential TAPAS city releases with resumable checkpoints."""

import argparse
from contextlib import contextmanager
from datetime import date
import json
from pathlib import Path
import signal
import time
from uuid import uuid4

import geopandas as gpd

from pipeline import tapas_real as real

STATE = real.REAL_ROOT / "batch_status.json"
ACTIVE = real.REAL_ROOT / "city_data_status.json"


class AcquisitionDeadline(BaseException):
    """Escape per-scene exception handlers when a city exceeds its time budget."""


@contextmanager
def acquisition_deadline(seconds):
    def expire(_signum, _frame):
        raise AcquisitionDeadline(f"City processing exceeded {seconds} seconds")

    previous = signal.signal(signal.SIGALRM, expire)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)


def read(path):
    return json.loads(path.read_text()) if path.is_file() else {"cities": {}}


def audit(report):
    root = real.REAL_ROOT.resolve()
    path = (root.parent.parent / report["observations_file"]).resolve()
    if not path.is_relative_to(root / report["city"]):
        raise ValueError("Observation file must belong to the declared city")
    frame = gpd.read_parquet(path)
    real.validate(frame)
    if (report.get("grid_resolution_m") != 500
        or not frame.city.eq(report["city"]).all()
        or not frame.data_classification.eq("real_satellite_qa").all()
        or not frame.lst_sample_coverage.between(.5, 1).all()
        or len(frame) != report["rows"]
        or frame.grid_id.nunique() != report["valid_grid_cells"]
        or sorted(frame.observation_date.unique()) != report["acquisition_dates"]
        or len(report["hotspot_eligible_dates"]) < 3
        or any(frame.observation_date.eq(day).sum() < max(30, .5 * report["total_grid_cells"])
               for day in report["hotspot_eligible_dates"])
        or not frame.groupby("grid_id").geometry.apply(lambda rows: rows.to_wkb().nunique()).eq(1).all()):
        raise ValueError("Release failed city, coverage, geometry or QA validation")
    sources = {source["id"]: source for source in report["sources"]}
    offsets = {}
    for day, rows in frame.groupby("observation_date"):
        for scene in rows.landsat_scene_id.unique():
            source = sources[scene]
            if source["collection"] != "landsat-c2-l2" or source["acquired_at"][:10] != day:
                raise ValueError("Invalid Landsat scene provenance")
        offsets[day] = {}
        for mosaic in rows.sentinel_scene_id.dropna().unique():
            for scene in mosaic.split("|"):
                source = sources[scene]
                offset = (date.fromisoformat(source["acquired_at"][:10]) - date.fromisoformat(day)).days
                if source["collection"] != "sentinel-2-l2a" or abs(offset) > 10 or "product-metadata" not in source["assets"]:
                    raise ValueError("Invalid Sentinel mosaic provenance")
                offsets[day][scene] = offset
    verified = [key for key in real.OPTICAL if frame[key].notna().any()]
    scenes = sorted({scene for group in offsets.values() for scene in group})
    eligible = bool(scenes and len(verified) >= 2 and frame[verified].notna().sum(axis=1).ge(2).sum() >= 30)
    return {
        **report, "duplicate_grid_dates": int(frame.duplicated(["city", "grid_id", "observation_date"]).sum()),
        "thermal_sample_coverage": coverage(frame.lst_sample_coverage),
        "optical_sample_coverage": coverage(frame.optical_sample_coverage),
        "sentinel_date_offsets_days": offsets,
        "verified_predictor_sources": {
            feature: {"verified": True, "source": "Planetary Computer Sentinel-2 L2A BOA and SCL",
                      "scene_ids": scenes} for feature in verified
        },
        "real_data_training_eligible": eligible,
        "real_data_training_blocker": None if eligible else "At least 30 rows with two verified optical predictors are required.",
        "known_limitations": report["known_limitations"] + [
            "Optical coverage is reported separately over observed grid cells. Tile gaps may remain.",
            "ST_QA and cloud proximity uncertainty are not used to filter this release.",
        ],
    }


def coverage(series):
    valid = series.dropna()
    return {"rows": len(valid), "minimum": float(valid.min()), "mean": float(valid.mean())} if len(valid) else {"rows": 0}


def publish_active(report):
    from models.tapas_hotspots import DEFAULT_RADIUS_M, HOTSPOT_STATUS, process_city
    from models.tapas_persistence import publish_persistence

    active = read(ACTIVE)
    if active["cities"].get(report["city"], {}).get("observations_file") == report["observations_file"]:
        return
    report = {**report, "analysis_release": Path(report["observations_file"]).parent.name}
    publish_persistence(report, permutations=999, seed=42)
    result = process_city(report, DEFAULT_RADIUS_M)
    if not result["available"]:
        raise ValueError(result["reason"])
    city = report["city"]
    summary = read(HOTSPOT_STATUS)
    summary["cities"][city] = result
    summary["processed_city_count"] = sum(item["available"] for item in summary["cities"].values())
    active["cities"][city] = report
    real.write_json(ACTIVE, active)
    real.write_json(HOTSPOT_STATUS, summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cities", nargs="+", choices=real.INDIAN_CITIES, default=real.INDIAN_CITIES)
    parser.add_argument("--start", type=date.fromisoformat, default=date(2026, 3, 1))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2026, 5, 31))
    parser.add_argument("--dates", type=int, choices=range(3, 6), default=5)
    parser.add_argument("--attempts", type=int, choices=range(1, 5), default=2)
    parser.add_argument("--city-timeout", type=int, default=900, help="Seconds allowed per acquisition attempt (macOS/Linux).")
    parser.add_argument("--retry-failed", action="store_true")
    parser.add_argument("--activate", action="store_true")
    args = parser.parse_args()
    if args.city_timeout < 1:
        parser.error("City timeout must be positive")
    if args.start > args.end:
        parser.error("Start date must precede end date")
    args.resolution, args.pilot, args.require_live, args.min_coverage = 500, False, True, .5
    state = read(STATE)
    catalog = None
    for city in dict.fromkeys(args.cities):
        active = read(ACTIVE)["cities"].get(city, {})
        previous = state["cities"].get(city, {})
        if active.get("pixel_qa_verified"):
            audit(active)
            print(f"{city}: verified active release retained", flush=True)
            continue
        if previous.get("state") == "failed" and not args.retry_failed:
            continue
        errors = []
        for attempt in range(args.attempts):
            candidate = previous.get("report")
            state["cities"][city] = {"state": "running", "attempt": attempt + 1, "errors": errors, "report": candidate}
            real.write_json(STATE, state)
            try:
                if not candidate:
                    args.release = f"phase10_{uuid4().hex}"
                    args.checkpoint = real.REAL_ROOT / city / "acquisition_progress" / f"{args.start}_{args.end}"
                    with acquisition_deadline(args.city_timeout):
                        catalog = catalog or real.open_catalog()
                        candidate = real.process_city(city, args, catalog)
                    if not candidate.get("observations_file"):
                        raise ValueError("; ".join(candidate["known_limitations"]))
                report = audit(candidate)
                real.write_json(real.REAL_ROOT.parent.parent / report["quality_report_file"], report)
                previous = {"state": "verified", "report": report}
                state["cities"][city] = previous
                real.write_json(STATE, state)
                if args.activate:
                    publish_active(report)
                print(f"{city}: verified {report['rows']} rows", flush=True)
                break
            except (Exception, AcquisitionDeadline) as error:
                errors.append(f"{type(error).__name__}: {real.diagnostic(error)}")
                state["cities"][city] = {"state": "failed", "errors": errors, "report": previous.get("report")}
                real.write_json(STATE, state)
                print(f"{city}: {errors[-1]}", flush=True)
                if attempt + 1 < args.attempts:
                    time.sleep(2 ** attempt)
    if any(state["cities"].get(city, {}).get("state") == "failed" for city in args.cities):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
