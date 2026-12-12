"""Promote the audited Pune release while preserving the previous registry entries."""

import json

from models.tapas_hotspots import DEFAULT_RADIUS_M, HOTSPOT_STATUS, PHASE1_STATUS, process_city
from pipeline.tapas_real import OPTICAL, REAL_ROOT, load_training_data, write_json


def main():
    attempt = json.loads((REAL_ROOT / "city_data_status_live_attempt.json").read_text())
    pune = attempt["cities"]["pune"]
    _, _, frame = load_training_data(REAL_ROOT.parent.parent / pune["observations_file"])
    dates = sorted(frame.observation_date.unique())
    optical = frame[list(OPTICAL)]
    if (len(frame) != 9890 or frame.grid_id.nunique() != 1978 or len(dates) != 5
        or dates != pune["acquisition_dates"] or optical.isna().any().any()
        or set(pune["available_real_predictors"]) != set(OPTICAL)
        or not frame.city.eq("pune").all() or not pune["pixel_qa_verified"]
        or not frame.lst_sample_coverage.ge(0.5).all()
        or not frame.groupby("grid_id").observation_date.nunique().eq(5).all()
        or not frame.groupby("grid_id").geometry.apply(lambda rows: rows.to_wkb().nunique()).eq(1).all()):
        raise ValueError("The observation file does not match the audited Phase 9 release")

    sources = {source["id"]: source for source in pune["sources"]}
    scene_ids = sorted(frame.sentinel_scene_id.unique())
    for scene in scene_ids:
        if sources[scene]["collection"] != "sentinel-2-l2a" or "product-metadata" not in sources[scene]["assets"]:
            raise ValueError("Missing Sentinel-2 calibration provenance")
    pune["verified_predictor_sources"] = {
        feature: {"verified": True, "source": "Planetary Computer Sentinel-2 L2A BOA and SCL",
                  "scene_ids": scene_ids}
        for feature in OPTICAL
    }

    active = json.loads(PHASE1_STATUS.read_text())
    summary = json.loads(HOTSPOT_STATUS.read_text())
    legacy = REAL_ROOT / "pune" / "legacy_validation"
    for name, record in (
        ("active_city_before_phase9.json", active["cities"]["pune"]),
        ("hotspot_status_before_phase9.json", summary["cities"]["pune"]),
    ):
        if not (legacy / name).exists():
            write_json(legacy / name, record)
    hotspots = process_city(pune, DEFAULT_RADIUS_M)
    if hotspots["analysis_dates"] != dates:
        raise ValueError(hotspots["reason"] or "Unexpected Pune hotspot dates")
    active["cities"]["pune"] = pune
    summary["cities"]["pune"] = hotspots
    write_json(PHASE1_STATUS, active)
    write_json(HOTSPOT_STATUS, summary)


if __name__ == "__main__":
    main()
