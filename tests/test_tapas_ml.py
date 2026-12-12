"""Phase 5 regression tests. Constructed values below are test fixtures only."""

import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from api.main import app
from models import tapas_reliability as reliability
from models import tapas_train as train
from pipeline.config import CITIES, city_features_file
from pipeline.tapas_real import load_training_data


def context():
    return pd.DataFrame({
        "city": ["a", "a", "a", "b", "b", "b"],
        "grid_id": ["one", "one", "two", "one", "two", "three"],
        "x": [10, 10, 5000, 10, 5000, 9000], "y": [30] * 6,
        "observation_date": ["2026-01-01", "2026-02-01", "2026-03-01",
                             "2026-01-01", "2026-02-01", "2026-03-01"],
    })


class ValidationTests(unittest.TestCase):
    def test_imputation_fitted_only_on_training_rows(self):
        X = pd.DataFrame({"ndvi_mean": [1, np.nan, 3, 200, 400, np.nan],
                          "frac_water": [np.nan, np.nan, np.nan, 0.1, 0.2, 0.3]})
        y = pd.Series([10., 12., 14., 16., 18., 20.])
        held_out = train.validation_splits(context(), "leave_one_city_out")[0]
        first = next(split for split in held_out if split[0].tolist() == [0, 1, 2])
        model = train.make_model("ridge", X.columns, {}, 2, 1)
        model.fit(X.iloc[first[0]], y.iloc[first[0]])
        imputer = model.named_steps["simpleimputer"]
        self.assertEqual(imputer.statistics_[0], 2.0)
        self.assertNotEqual(imputer.statistics_[0], X.ndvi_mean.median())
        self.assertEqual(imputer.transform(X.iloc[first[1]]).shape, (3, 2))
        booster = train.make_model("constrained", X.columns, {"ndvi_mean": -1}, 3, 1)
        booster.fit(X.iloc[first[0]], y.iloc[first[0]])
        self.assertTrue(np.isfinite(booster.predict(X.iloc[first[1]])).all())

    def test_spatial_split_cells_and_projected_blocks_do_not_cross(self):
        meta = context()
        groups = train.spatial_groups(meta, 2500)
        for left, right in train.validation_splits(meta, "spatial_block", 2500)[0]:
            self.assertFalse(set(groups.iloc[left]) & set(groups.iloc[right]))
            cells = list(zip(meta.city, meta.grid_id))
            self.assertFalse({cells[i] for i in left} & {cells[i] for i in right})

    def test_temporal_holdout_preserves_order_and_reports_missing_dates(self):
        meta = context()
        left, right = train.validation_splits(meta, "temporal_holdout")[0][0]
        self.assertLess(meta.observation_date.iloc[left].max(), meta.observation_date.iloc[right].min())
        self.assertEqual(set(right), {2, 5})
        self.assertFalse(train.validation_splits(meta.assign(observation_date=None), "temporal_holdout")[0])

    def test_whole_city_holdout(self):
        meta = context()
        folds, reason = train.validation_splits(meta, "leave_one_city_out")
        self.assertIsNone(reason)
        self.assertEqual(len(folds), 2)
        for left, right in folds:
            self.assertFalse(set(meta.city.iloc[left]) & set(meta.city.iloc[right]))

    def test_ordered_constraints_and_target_leakage(self):
        frame = pd.DataFrame({
            "ndvi_mean": [0.5], "frac_impervious": [0.2], "ndbi_mean": [0.1],
            "lst_mean": [35.4], "observed_lst_celsius": [37.1], "lst_anomaly_celsius": [3],
            "tier": ["critical"], "gi_z_score": [3.1], "centroid_lon": [71.5],
        })
        demo = train.safe_predictors(frame, "synthetic_demo")
        self.assertEqual(list(demo), ["frac_impervious", "ndvi_mean", "ndbi_mean"])
        self.assertEqual(train.monotonic_vector(demo.columns, train.MONOTONIC_DEFAULTS), (1, -1, 0))
        real = train.safe_predictors(frame, "real_data", {"ndvi_mean", "observed_lst_celsius"})
        self.assertEqual(list(real), ["ndvi_mean"])
        with self.assertRaises(ValueError):
            train.monotonic_vector(demo.columns, {"ndbi_mean": -1})
        with self.assertRaises(ValueError):
            train.training_data("observed_data", 10, 42)


class EligibilityTests(unittest.TestCase):
    def test_actual_legacy_and_synthetic_paths_fail_real_loader(self):
        city = "pune"
        declaration = json.loads((train.REAL_ROOT / city / "legacy_validation/active_city_before_phase9.json").read_text())
        with self.assertRaises(ValueError):
            train.real_city_data(city, declaration)
        with self.assertRaises(ValueError):
            train.real_city_data(city, {
                **declaration, "real_data_training_eligible": True, "pixel_qa_verified": True,
            })
        with self.assertRaises(ValueError):
            load_training_data(city_features_file(city))
        with TemporaryDirectory() as temporary:
            root = Path(temporary) / "data/real"
            source = root / city / "test_synthetic.parquet"
            source.parent.mkdir(parents=True)
            shutil.copyfile(city_features_file(city), source)
            with patch.object(train, "REAL_ROOT", root), self.assertRaises(ValueError):
                train.real_city_data(city, {
                    "observations_file": "data/real/pune/test_synthetic.parquet",
                    "real_data_training_eligible": True, "pixel_qa_verified": True,
                })

    def test_no_real_training_and_no_imputation_of_unverified_predictors(self):
        with patch.object(train, "data_status", return_value={}), patch.object(train, "make_model") as fit:
            result = train.train("real_data")
        self.assertFalse(result["available"])
        self.assertEqual(len(result["rejected_cities"]), 20)
        fit.assert_not_called()

    def test_calibration_readiness_and_overlap(self):
        args = ([1, 2, 3], [0, 2, 1], ["a", "a", "b"], ["c"], 0.1)
        self.assertFalse(reliability.calibrate_spatial(*args, mode="synthetic_demo")["available"])
        self.assertFalse(reliability.calibrate_spatial(*args, mode="real_data")["available"])
        with self.assertRaises(ValueError):
            reliability.calibrate_spatial(*args[:3], ["a"], 0.5, mode="real_data")
        calibrated = reliability.calibrate_spatial(*args[:4], 0.5, mode="real_data")
        self.assertEqual(calibrated["radius_celsius"], 2.0)


class MlApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.root = "/api/v1/ml"

    def read(self, endpoint, mode="observed_data", city="pune", **extra):
        response = self.client.get(f"{self.root}/{endpoint}", params={"mode": mode, "city": city, **extra})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_mode_separation_and_no_explanation_fallback(self):
        for mode in ("observed_data", "real_data"):
            self.assertFalse(self.read("drivers", mode, city="guwahati")["global_importance"])
            self.assertFalse(self.read("metrics", mode, city="guwahati")["evaluation"])
            self.assertIsNone(self.read("explain", mode, grid_id="cell_0000")["explanation"])
            self.assertFalse(self.read("status", mode)["prediction_uncertainty"]["available"])
        self.assertTrue(self.read("status")["observed_lst_available"])
        self.assertTrue(self.read("status")["statistical_hotspots_available"])

    def test_pune_real_model_has_disjoint_joint_holdout_and_observed_shap(self):
        mode = "real_data"
        metrics = self.read("metrics", mode)
        self.assertEqual(metrics["training_sample_count"], 9890)
        self.assertEqual(metrics["evaluation"]["joint_holdout"]["status"], "evaluated")
        self.assertTrue(all(fold["shared_grid_count"] == 0
                            for fold in metrics["evaluation"]["joint_holdout"]["folds"]))
        from api.routers.hotspots import get_observed_map
        from datetime import date

        day = metrics["observation_dates"][-1]
        feature = get_observed_map(date.fromisoformat(day), "pune")["features"][0]["properties"]
        result = self.read("explain", mode, grid_id=feature["grid_id"], observation_date=day)["explanation"]
        self.assertAlmostEqual(result["observed_lst"], feature["observed_lst_celsius"])
        self.assertAlmostEqual(result["observed_lst"] - result["predicted_lst"],
                               result["residual_observed_minus_predicted"])
        self.assertAlmostEqual(result["base_value"] + sum(row["shap"] for row in result["contributions"]),
                               result["predicted_lst"], places=4)

    def test_delhi_temporal_split_excludes_shared_optical_mosaics(self):
        _, _, meta, _ = train.real_city_data("new_delhi", train.data_status()["new_delhi"])
        splits, reason = train.validation_splits(meta, "temporal_holdout")
        self.assertIsNone(reason)
        training_rows, testing_rows = splits[0]
        earlier = meta.iloc[training_rows]
        later = meta.iloc[testing_rows]
        self.assertEqual(set(earlier.observation_date), {"2026-04-14", "2026-04-15"})
        self.assertEqual(set(later.observation_date), {"2026-04-23"})
        earlier_scenes = set(earlier.sentinel_scene_id.str.split("|").explode())
        later_scenes = set(later.sentinel_scene_id.str.split("|").explode())
        self.assertTrue(earlier_scenes.isdisjoint(later_scenes))

    def test_demo_metrics_shap_and_validation(self):
        mode = "synthetic_demo"
        status = self.read("status", mode)
        self.assertIn("synthetic data", status["mode_notice"])
        self.assertTrue(status["synthetic_demo_model_available"])
        self.assertTrue(status["real_model_available"])
        metrics = self.read("metrics", mode)
        self.assertEqual(metrics["evaluation"]["temporal_holdout"]["status"], "unavailable")
        self.assertEqual(set(metrics["evaluation"]["spatial_block"]["models"]), set(train.MODELS))
        for variant in ("constrained", "unconstrained"):
            drivers = self.read("drivers", mode, variant=variant)
            self.assertTrue(drivers["global_importance"])
            self.assertTrue(drivers["city_importance"])
            result = self.read("explain", mode, grid_id="cell_0000", variant=variant)["explanation"]
            self.assertEqual(result["variant"], variant)
            self.assertAlmostEqual(result["base_value"] + sum(row["shap"] for row in result["contributions"]),
                                   result["predicted_lst"], places=4)
            self.assertTrue(all("value" in row for row in result["contributions"]))
        self.assertIsNone(self.read("explain", mode, grid_id="unknown")["explanation"])

    def test_city_registry_and_request_validation(self):
        statuses = {city: self.read("status", city=city) for city in CITIES}
        self.assertEqual(len(statuses), 20)
        self.assertEqual(sum(item["observed_lst_available"] for item in statuses.values()), 19)
        self.assertEqual(sum(item["statistical_hotspots_available"] for item in statuses.values()), 15)
        self.assertEqual({city for city, item in statuses.items() if item["real_model_available"]}, {"pune", "new_delhi"})
        self.assertFalse(statuses["guwahati"]["observed_lst_available"])
        self.assertTrue(statuses["guwahati"]["synthetic_demo_model_available"])
        self.assertEqual(self.client.get(f"{self.root}/status?mode=auto").status_code, 422)
        self.assertEqual(self.client.get(f"{self.root}/status?city=unknown").status_code, 404)
        self.assertEqual(self.client.get(f"{self.root}/explain").status_code, 422)


if __name__ == "__main__":
    unittest.main()
