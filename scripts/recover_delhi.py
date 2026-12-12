"""Validate and activate Delhi checkpoints using local files only."""

import argparse
from datetime import date
from hashlib import sha256
import json
from shutil import disk_usage

import geopandas as gpd
import pandas as pd

from pipeline import tapas_real as real
from pipeline.tapas_batch import ACTIVE, STATE, audit, publish_active, read

CITY = "new_delhi"
MIN_FREE_BYTES = 192 * 1024**2


def checkpoints(root):
    bounds = real.city_bbox(CITY)
    grid = real.build_grid(bounds, 500, CITY).set_index("grid_id")
    frames, sources, issues, accepted = [], {}, [], {}
    files = {path.parent for name in ("checkpoint.json", "observations.parquet")
             for path in root.glob(f"*/*/{name}")}
    for folder in sorted(files):
        day = folder.name
        try:
            date.fromisoformat(day)
            manifest = json.loads((folder / "checkpoint.json").read_text())
            path = folder / "observations.parquet"
            frame = gpd.read_parquet(path)
            real.validate(frame)
            reference = grid.loc[frame.grid_id].geometry.reset_index(drop=True)
            if (day in accepted or not frame.observation_date.eq(day).all()
                or not frame.city.eq(CITY).all()
                or not frame.data_classification.eq("real_satellite_qa").all()
                or not frame.geometry.reset_index(drop=True).geom_equals(reference).all()
                or not frame.lst_sample_coverage.between(.5, 1).all()
                or len(frame) < max(real.MIN_HOTSPOT_CELLS, .5 * len(grid))):
                raise ValueError("Date, geometry, uniqueness or thermal coverage gate failed")
            declared = {source["id"]: source for source in manifest["sources"]}
            optics = frame[list(real.OPTICAL)].notna().any(axis=1)
            if (not frame.optical_sample_coverage.dropna().between(0, 1).all()
                or frame.loc[optics, "sentinel_scene_id"].isna().any()
                or not frame.loc[optics, "optical_sample_coverage"].gt(0).all()):
                raise ValueError("Optical coverage or provenance gate failed")
            for scene in frame.landsat_scene_id.unique():
                source = declared[scene]
                assets = source["assets"]
                if (source["collection"] != "landsat-c2-l2" or source["acquired_at"][:10] != day
                    or not {"qa_pixel", "QA_PIXEL"}.intersection(assets)
                    or not {"lwir11", "ST_B10"}.intersection(assets)):
                    raise ValueError("Landsat thermal or QA asset metadata is missing")
            for mosaic in frame.sentinel_scene_id.dropna().unique():
                for scene in mosaic.split("|"):
                    item = declared[scene]
                    offset = date.fromisoformat(item["acquired_at"][:10]) - date.fromisoformat(day)
                    if (item["collection"] != "sentinel-2-l2a" or abs(offset.days) > 10
                        or "product-metadata" not in item["assets"]):
                        raise ValueError("Sentinel-2 date or calibration provenance failed")
            digest = sha256(path.read_bytes()).hexdigest()
        except (OSError, ValueError, KeyError, TypeError) as error:
            issues.append(f"Rejected {day}: {type(error).__name__}: {error}")
            continue
        frames.append(frame)
        sources.update(declared)
        issues.extend(manifest.get("issues", []))
        accepted[day] = {"rows": len(frame), "sha256": digest}
    return frames, list(sources.values()), issues, accepted, len(grid), bounds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--activate", action="store_true")
    args = parser.parse_args()
    root = real.REAL_ROOT / CITY
    frames, sources, issues, accepted, total, bounds = checkpoints(root / "acquisition_progress")
    print(json.dumps({"verified_dates": accepted, "issues": issues}, indent=2))
    if not args.activate:
        return
    if len(frames) < 3:
        parser.exit(1, "Activation requires at least three eligible saved dates.\n")
    if disk_usage(root).free < MIN_FREE_BYTES:
        parser.exit(1, "Recovery requires 192 MiB of free space for exports and a safety margin.\n")
    frame = gpd.GeoDataFrame(pd.concat(frames, ignore_index=True), crs=frames[0].crs)
    real.validate(frame)
    release_id = sha256("".join(day["sha256"] for day in accepted.values()).encode()).hexdigest()[:16]
    report = real.quality_report(frame, total, sources, issues, 500, CITY)
    report.update(study_bounds_wgs84=list(bounds), minimum_lst_sample_coverage=.5, recovered_checkpoints=accepted)
    if len(report["hotspot_eligible_dates"]) < 3:
        parser.exit(1, "Combined report did not pass the existing eligibility gate.\n")
    published = real.publish(frame, report, root / f"offline_{release_id}")
    verified = audit(published)
    real.write_json(real.REAL_ROOT.parent.parent / verified["quality_report_file"], verified)
    publish_active(verified)
    state = read(STATE)
    state["cities"][CITY] = {"state": "verified", "method": "offline_recovery", "report": read(ACTIVE)["cities"][CITY],
                             "previous_errors": state["cities"].get(CITY, {}).get("errors", [])}
    real.write_json(STATE, state)
    print(f"Activated {verified['rows']} verified Delhi observations.")


if __name__ == "__main__":
    main()
