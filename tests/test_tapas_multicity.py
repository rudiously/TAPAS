import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import geopandas as gpd

from pipeline import tapas_real as real


class MultiCityTests(unittest.TestCase):
    def test_indian_registry_and_local_crs(self):
        self.assertEqual(len(real.INDIAN_CITIES), 20)
        self.assertNotIn("phoenix", real.INDIAN_CITIES)
        self.assertEqual(real.city_crs("phoenix"), "EPSG:32612")
        self.assertNotEqual(real.city_crs("pune"), real.city_crs("kolkata"))
        for resolution in (100, 500):
            bbox = (88.36, 22.56, 88.37, 22.57)
            grid = real.build_grid(bbox, resolution, "kolkata")
            self.assertEqual(grid.crs.to_epsg(), 32645)
            self.assertTrue(grid.grid_id.str.startswith(f"kolkata-32645-{resolution}-").all())
            self.assertTrue((grid.geometry.area == resolution ** 2).all())

    def test_distinct_legacy_cities_cannot_be_training_inputs(self):
        for city in ("pune", "kolkata"):
            frame, total, sources, issues = real.legacy_observations(city)
            real.validate(frame)
            self.assertEqual(set(frame.city), {city})
            report = real.quality_report(frame, total, sources, issues, 500, city)
            self.assertEqual(report["status"], "legacy_satellite_qa_unverified")
            self.assertEqual(report["hotspot_scope"], "exploratory_legacy_only")
            self.assertFalse(report["pixel_qa_verified"])
            self.assertFalse(report["real_data_training_eligible"])
            self.assertEqual(report["available_real_predictors"], [])

    def test_sparse_and_empty_bundles_retain_scene_metadata(self):
        for city, valid in (("mumbai", 33), ("guwahati", 0)):
            frame, total, sources, issues = real.legacy_observations(city)
            report = real.quality_report(frame, total, sources, issues, 500, city,
                                         "real_legacy_validation")
            self.assertEqual(report["valid_grid_cells"], valid)
            self.assertAlmostEqual(report["observation_coverage_pct"], 100 * valid / total)
            self.assertEqual(report["acquisition_dates"], [sources[0]["acquired_at"][:10]])
            self.assertEqual(report["status"], "insufficient_observation_coverage")
            self.assertFalse(report["hotspot_analysis_eligible"])
            self.assertEqual(report["observed_lst_celsius"] is None, valid == 0)

    def test_offline_batch_does_not_call_catalog_and_isolates_failure(self):
        process = real.process_city

        def process_with_failure(city, *args):
            if city == "pune":
                raise OSError("simulated city failure")
            return process(city, *args)

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "data" / "real"
            with (
                patch.object(real, "REAL_ROOT", root),
                patch.object(real, "process_city", side_effect=process_with_failure),
                patch.object(real, "open_catalog") as catalog,
                patch("sys.argv", ["tapas_real", "--city", "pune", "kolkata", "--offline"]),
            ):
                real.main()
                catalog.assert_not_called()
            reports = json.loads((root / "city_data_status_selected.json").read_text())["cities"]
            self.assertEqual(reports["pune"]["status"], "data_unavailable")
            self.assertIn("simulated city failure", reports["pune"]["known_limitations"][0])
            path = Path(temp) / reports["kolkata"]["observations_file"]
            frame = gpd.read_parquet(path)
            real.validate(frame)
            self.assertEqual(len(frame), reports["kolkata"]["valid_grid_cells"])

    def test_phoenix_offline_identified_as_demo_only(self):
        self.assertFalse((real.PROCESSED_DIR / "phoenix" / "landsat_validation.geojson").exists())
        report = real.unavailable_report("phoenix", "No bundled Landsat validation records.")
        self.assertEqual(report["status"], "synthetic_demo_only")
        self.assertIsNone(report["observation_coverage_pct"])
        self.assertFalse(report["real_data_training_eligible"])


if __name__ == "__main__":
    unittest.main()
