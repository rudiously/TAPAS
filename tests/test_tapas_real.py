import json
import unittest

import numpy as np

from pipeline import tapas_real as real


class RealDataTests(unittest.TestCase):
    def setUp(self):
        self.grid = real.build_grid(real.PILOT)
        self.frame = self.grid.iloc[:2].copy()
        self.frame[real.TARGET] = [41.0, 42.0]
        self.frame["observation_date"] = "2026-04-14"
        self.frame["landsat_scene_id"] = "test-scene"
        self.frame["valid_lst_samples"] = 9
        self.frame["lst_sample_coverage"] = 0.9
        self.frame["data_classification"] = "real_satellite_qa"
        real.fill_unavailable(self.frame)

    def test_landsat_conversion(self):
        actual = real.landsat_celsius(np.array([45000]), np.array([64]))
        np.testing.assert_allclose(actual, [29.6609])

    def test_cloud_and_invalid_pixels(self):
        dn = np.array([45000] * 8 + [0, 61441, np.nan])
        qa = np.array([0, 1, 2, 4, 8, 16, 32, np.nan, 0, 0, 0])
        result = real.landsat_celsius(dn, qa)
        self.assertTrue(np.isfinite(result[0]))
        self.assertTrue(np.isnan(result[1:]).all())

    def test_metric_grid_stable_at_both_resolutions(self):
        for resolution in (100, 500):
            grid = real.build_grid(real.PILOT, resolution)
            self.assertEqual(grid.crs, real.CRS)
            self.assertTrue(grid.grid_id.is_unique)
            np.testing.assert_allclose(grid.geometry.area, resolution ** 2)
            self.assertEqual(grid.grid_id.tolist(), real.build_grid(real.PILOT, resolution).grid_id.tolist())

    def test_optical_feature_ranges_and_cloud_mask(self):
        bands = [np.array([x, x, x]) for x in (0.05, 0.15, 0.10, 0.30, 0.20, 0.10)]
        features = real.optical_features(bands, np.array([4, 6, 9]))
        np.testing.assert_allclose(features["ndvi_mean"], [0.5, 0.5, np.nan])
        np.testing.assert_allclose(features["frac_water"], [0, 1, np.nan])
        for name, values in features.items():
            low, high = real.PREDICTOR_RANGES[name]
            self.assertTrue(((values[:2] >= low) & (values[:2] <= high)).all())
            self.assertTrue(np.isnan(values[2]))
        self.frame["ndvi_mean"] = 1.01
        with self.assertRaisesRegex(ValueError, "Out-of-range"):
            real.validate(self.frame)

    def test_missing_values_and_coverage(self):
        values, counts, coverage = real.aggregate(
            np.array([[12.0, np.nan, np.nan, 500.0]]), np.array([[1, 1, 2, 0]]), 2
        )
        np.testing.assert_allclose(values, [12.0, np.nan])
        np.testing.assert_array_equal(counts, [1, 0])
        np.testing.assert_allclose(coverage, [0.5, 0])
        real.validate(self.frame)
        with self.assertRaisesRegex(ValueError, "real predictor"):
            real.validate(self.frame, require_training=True)
        self.frame.loc[self.frame.index[0], "ndvi_mean"] = 0.4
        real.validate(self.frame, require_training=True)

    def test_schema(self):
        real.validate(self.frame)
        with self.assertRaisesRegex(ValueError, "Missing columns"):
            real.validate(self.frame.drop(columns=real.TARGET))

    def test_duplicate_grid_date(self):
        duplicate = self.frame.iloc[[0, 0]].copy()
        with self.assertRaisesRegex(ValueError, "Duplicate grid-date"):
            real.validate(duplicate)
        duplicate["observation_date"] = ["2026-04-14", "2026-04-30"]
        real.validate(duplicate)

    def test_synthetic_training_rejected(self):
        path = real.PROCESSED_DIR / "pune" / "features.parquet"
        with self.assertRaises(ValueError):
            real.load_training_data(path)
        self.frame["data_classification"] = "synthetic"
        with self.assertRaisesRegex(ValueError, "synthetic"):
            real.validate(self.frame, require_training=True)

    def test_bundled_observation_provenance_and_quality(self):
        frame, total, sources, issues = real.legacy_observations()
        real.validate(frame)
        with self.assertRaisesRegex(ValueError, "QA-masked"):
            real.validate(frame, require_training=True)
        quality = real.quality_report(frame, total, sources, issues, 500)
        meta = json.loads((real.PROCESSED_DIR / "pune" / "landsat_validation_meta.json").read_text())
        self.assertEqual(quality["valid_grid_cells"], meta["cells_covered"])
        self.assertEqual(quality["sources"][0]["id"], meta["scene_id"])
        self.assertTrue(frame[list(real.PREDICTOR_RANGES)].isna().all().all())
        json.dumps(quality, allow_nan=False)


if __name__ == "__main__":
    unittest.main()
