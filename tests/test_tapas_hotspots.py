import json
import unittest

import geopandas as gpd
import numpy as np
from fastapi.testclient import TestClient
from shapely.geometry import box

from api.main import app
from models import tapas_hotspots as hot


class GiStarTests(unittest.TestCase):
    def test_known_reference(self):
        # 8 equally spaced cells with a step change. For cell 1 (0-based),
        # weighted sum = 120, k = 3, global mean = 30, population SD = 10.
        values = [40, 40, 40, 40, 20, 20, 20, 20]
        xy = np.column_stack([np.arange(8), np.zeros(8)])
        z, neighbours = hot.gi_star(values, xy, 1.01)
        expected = np.array([2 / np.sqrt(12 / 7), 3 / np.sqrt(15 / 7),
                             3 / np.sqrt(15 / 7), 1 / np.sqrt(15 / 7)])
        np.testing.assert_allclose(z, np.r_[expected, -expected[::-1]])
        np.testing.assert_array_equal(neighbours, [1, 2, 2, 2, 2, 2, 2, 1])

    def test_binary_distance_neighbours_and_self(self):
        xy = [[0, 0], [500, 500], [1000, 0]]
        weights = hot.distance_weights(xy, 750)
        np.testing.assert_array_equal(weights.toarray(), [[1, 1, 0], [1, 1, 1], [0, 1, 1]])

    def test_category_boundaries(self):
        self.assertEqual(hot.classify([
            2.576, 1.96, 1.645, 1.644999, 0, -1.644999, -1.645, -1.96, -2.576, np.nan
        ]).tolist(), [
            "very_hot_hotspot", "hot_hotspot", "moderate_hotspot",
            "not_significant", "not_significant", "not_significant",
            "moderate_coldspot", "cold_coldspot", "very_cold_coldspot", "not_evaluated",
        ])

    def test_benjamini_hochberg_reference(self):
        np.testing.assert_allclose(
            hot.adjust_bh([0.04, 0.01, np.nan, 0.03, 0.2]),
            [0.053333333333, 0.04, np.nan, 0.053333333333, 0.2],
        )
        self.assertTrue(np.isnan(hot.adjust_bh([np.nan])).all())

    def test_missing_rows_are_excluded_from_both_moments_and_weights(self):
        xy = np.column_stack([np.arange(7), np.zeros(7)])
        values = np.array([30, 34, np.nan, 40, 28, 35, 33])
        valid = np.isfinite(values)
        z, counts = hot.gi_star(values, xy, 1.01)
        reference, ref_counts = hot.gi_star(values[valid], xy[valid], 1.01)
        np.testing.assert_allclose(z[valid], reference)
        np.testing.assert_array_equal(counts[valid], ref_counts)
        self.assertTrue(np.isnan(z[2]))
        self.assertEqual(counts[2], 0)

    def test_isolated_and_all_connected_cells_are_undefined(self):
        z, counts = hot.gi_star([1, 2, 3], np.array([[0, 0], [1, 0], [50, 0]]), 2)
        self.assertEqual(counts.tolist(), [1, 1, 0])
        self.assertTrue(np.isnan(z[2]))
        z, _ = hot.gi_star([1, 2, 3], np.array([[0, 0], [1, 0], [50, 0]]), 100)
        self.assertTrue(np.isnan(z).all())

    def test_zero_variance(self):
        xy = np.column_stack([np.arange(10), np.zeros(10)])
        for value in (30.0, 0.1):
            z, _ = hot.gi_star([value] * len(xy), xy, 1.01)
            self.assertTrue(np.isnan(z).all())

    def test_clusters_use_polygon_contiguity_and_adjusted_hot_cells(self):
        geometries = [
            box(0, 0, 500, 500), box(500, 500, 1000, 1000),
            box(1000, 1000, 1500, 1500), box(1500, 1500, 2000, 2000),
            box(2000, 2000, 2500, 2500),
        ]
        frame = gpd.GeoDataFrame({
            "gi_z_score": [3, 4, 5, 3, -5], "fdr_significant": [True, True, False, True, True],
            hot.TARGET: [41, 43, 44, 42, 30],
        }, geometry=geometries, crs="EPSG:32643")
        ids, summaries = hot.identify_clusters(frame, "2026-04-14", "pune")
        self.assertEqual([row["cell_count"] for row in summaries], [2, 1])
        self.assertEqual(summaries[0]["area_km2"], 0.5)
        self.assertEqual(summaries[0]["mean_observed_lst_celsius"], 42)
        self.assertEqual(ids.isna().tolist(), [False, False, True, False, True])


class HotspotIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = json.loads(hot.HOTSPOT_STATUS.read_text())
        cls.client = TestClient(app)

    def test_multicity_artifacts_and_eligibility(self):
        phase1 = json.loads(hot.PHASE1_STATUS.read_text())["cities"]
        self.assertEqual(set(self.summary["cities"]), set(phase1))
        expected = {city for city, info in phase1.items() if info["hotspot_analysis_eligible"]}
        processed = {city for city, info in self.summary["cities"].items() if info["available"]}
        self.assertEqual(processed, expected)
        self.assertEqual(len(processed), 15)
        for city, stats in self.summary["cities"].items():
            output = hot.city_analysis_root(city, phase1[city]) / "hotspots"
            self.assertEqual(json.loads((output / "hotspot_stats.json").read_text()), stats)
            if city not in expected:
                self.assertTrue(stats["reason"])
                self.assertFalse(stats["date_stats"])
                continue
            data = gpd.read_parquet(output / "hotspots.parquet")
            self.assertEqual(len(data), sum(day["valid_cells"] for day in stats["date_stats"]))
            self.assertEqual(data.crs, hot.city_crs(city))
            self.assertTrue(data.city.eq(city).all())
            self.assertFalse(data.duplicated(["grid_id", "observation_date"]).any())
            self.assertEqual(
                int((data.fdr_significant & (data.gi_z_score > 0)).sum()),
                sum(cluster["cell_count"] for cluster in stats["clusters"]),
            )

    def test_legacy_dbscan_response_contract(self):
        response = self.client.get("/api/v1/hotspots", params={"city": "pune"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json()), {"city_stats", "clusters"})
        self.assertIn("mean_lst", response.json()["city_stats"])

    def test_gi_api_metadata_maps_and_date_filter(self):
        root = "/api/v1/hotspots"
        params = {"city": "pune", "observation_date": "2026-04-14"}
        status = self.client.get(f"{root}/gi-star/stats", params=params).json()
        self.assertTrue(status["available"])
        self.assertTrue(status["pixel_qa_verified"])
        self.assertTrue(any(source["id"].startswith("LC09_L2SP") for source in status["sources"]))
        self.assertEqual(len(status["analysis_dates"]), 5)
        self.assertIn(params["observation_date"], status["analysis_dates"])
        data = self.client.get(f"{root}/gi-star", params=params).json()
        self.assertEqual(data["type"], "FeatureCollection")
        self.assertEqual(len(data["features"]), 1978)
        fields = data["features"][0]["properties"]
        self.assertTrue({"gi_z_score", "nominal_p_value", "fdr_adjusted_p_value"} <= set(fields))
        missing = self.client.get(f"{root}/gi-star", params={**params, "observation_date": "2024-01-01"})
        self.assertFalse(missing.json()["available"])
        self.assertEqual(self.client.get(f"{root}/gi-star", params={"city": "unknown"}).status_code, 404)

    def test_insufficient_satellite_coverage_never_uses_demo(self):
        root = "/api/v1/hotspots"
        for city, expected_cells in (("mumbai", 33), ("guwahati", 0)):
            params = {"city": city}
            status = self.client.get(f"{root}/gi-star/stats", params=params).json()
            self.assertFalse(status["available"])
            self.assertIn("exploratory threshold", status["reason"])
            self.assertFalse(self.client.get(f"{root}/gi-star", params=params).json()["features"])
            observed = self.client.get(f"{root}/observed", params=params).json()
            self.assertEqual(len(observed["features"]), expected_cells)
            self.assertEqual(observed["available"], bool(expected_cells))


if __name__ == "__main__":
    unittest.main()
