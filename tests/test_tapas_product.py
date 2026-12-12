"""Integration coverage for the assembled TAPAS workflows."""

import csv
from io import StringIO
from pathlib import Path
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.main import app
from api.routers import planning
from models.tapas_optimizer import example_request


class ProductWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.base = "/api/v1"

    def get(self, path, city=None, **params):
        if city:
            params["city"] = city
        response = self.client.get(self.base + path, params=params)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def post(self, path, body, city=None, **params):
        if city:
            params["city"] = city
        response = self.client.post(self.base + path, json=body, params=params)
        self.assertEqual(response.status_code, 200, response.text)
        return response

    def workflow(self, city, cluster=False):
        observed = self.get("/hotspots/observed", city)
        stats = self.get("/hotspots/gi-star/stats", city)
        area = {}
        if cluster:
            self.assertTrue(observed["features"])
            self.assertTrue(stats["available"])
            selected = stats["clusters"][0]
            area = {"cluster_id": selected["cluster_id"], "observation_date": selected["observation_date"]}
            self.assertTrue(self.get("/hotspots/gi-star", city, observation_date=area["observation_date"])["features"])
        recommendations = self.get("/scenarios/feasibility", city, **area)
        self.assertEqual(recommendations["city"], city)
        if cluster:
            self.assertGreater(recommendations["observed_baseline_lst_celsius"], 0)
        drivers = self.get("/ml/status", city, mode="real_data")
        self.assertEqual(drivers["real_model_available"], city in {"pune", "new_delhi"})
        scenario = {"mode": "assumption_based", "analysis_area_m2": 1000, "period_hours": 6,
                    "interventions": [{"type": "cool_roofs", "parameters": {
                        "available_area_m2": 200, "treated_fraction": .5, "solar_w_m2": 600,
                        "existing_albedo": .2, "proposed_albedo": .6}}], **area}
        scenario_result = self.post("/scenarios/tapas/simulate", scenario, city).json()
        self.assertAlmostEqual(scenario_result["effects"][0]["delta_surface_energy_w_m2"], -24)
        optimization = {**example_request(), **area, "population_size": 8, "generations": 2}
        result = self.post("/optimization/run", optimization, city).json()
        self.assertEqual(result["status"], "ok")
        solution_id = result["solutions"][0]["solution_id"]
        payload = {"city": city, "area": area, "scenario": {"city": city, "inputs": scenario},
                   "optimization": {"city": city, "inputs": optimization, "solution_id": solution_id}}
        report = self.post("/reports/generate", payload).json()
        self.assertEqual(report["optimization"]["solution"], result["solutions"][0])
        self.assertEqual(report["scenario"]["effects"], scenario_result["effects"])
        self.assertIsNone(report["synthetic_demo"])
        return observed, stats, payload, report

    def test_pune_full_workflow_json_csv_and_geojson(self):
        _, stats, payload, report = self.workflow("pune", cluster=True)
        self.assertEqual(report["area"]["cluster_id"], payload["area"]["cluster_id"])
        day = next(row for row in stats["date_stats"] if row["observation_date"] == payload["area"]["observation_date"])
        self.assertAlmostEqual(report["observations"]["mean_lst_c"], day["mean_observed_lst_celsius"])
        geo = self.client.get(report["hotspots"]["geojson"]).json()
        self.assertTrue(geo["features"])
        response = self.post("/reports/generate", payload, format="csv")
        self.assertTrue(response.headers["content-type"].startswith("text/csv"))
        allocations = list(csv.DictReader(StringIO(response.text)))
        self.assertEqual({row["intervention"]: float(row["allocated_area_m2"]) for row in allocations},
                         report["optimization"]["solution"]["allocations_m2"])
        self.assertTrue(all(row["source_scene_ids"].startswith(("LC08", "LC09")) for row in allocations))
        self.assertIn("constraints_json", allocations[0])

    def test_selected_grid_report_exposes_observation_and_adjusted_significance(self):
        props = self.get("/hotspots/gi-star", "pune")["features"][0]["properties"]
        report = self.post("/reports/generate", {"city": "pune", "area": {
            "grid_id": props["grid_id"], "observation_date": props["observation_date"],
        }}).json()
        self.assertAlmostEqual(report["area"]["observed_baseline_lst_celsius"], props["observed_lst_celsius"])
        self.assertEqual(report["hotspots"]["grid"]["fdr_significant"], props["fdr_significant"])
        if props["fdr_adjusted_p_value"] is not None:
            self.assertAlmostEqual(report["hotspots"]["grid"]["fdr_adjusted_p_value"], props["fdr_adjusted_p_value"])

    def test_new_delhi_cluster_to_optimization(self):
        _, _, payload, report = self.workflow("new_delhi", cluster=True)
        self.assertEqual(report["hotspots"]["cluster"]["cluster_id"], payload["area"]["cluster_id"])

    def test_mumbai_sparse_to_standalone(self):
        observed, spot, _, report = self.workflow("mumbai")
        self.assertEqual(len(observed["features"]), 33)
        self.assertFalse(spot["available"])
        self.assertIsNone(report["hotspots"]["hot_cells"])
        self.assertEqual(report["observations"]["availability"]["hotspots"], "Insufficient data")

    def test_guwahati_no_observation_to_standalone_report(self):
        observed, spot, _, report = self.workflow("guwahati")
        self.assertFalse(observed["available"])
        self.assertFalse(spot["available"])
        self.assertIsNone(report["observations"]["mean_lst_c"])
        self.assertIsNone(report["hotspots"]["geojson"])
        self.assertTrue(any("predictors" in item for item in report["limitations"]))

    def test_reject_invalid_area_and_cross_city_record(self):
        _, _, payload, _ = self.workflow("pune", cluster=True)
        payload["scenario"]["city"] = "mumbai"
        response = self.client.post(self.base + "/reports/generate", json=payload)
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.post(self.base + "/reports/generate", json={
            "city": "pune", "area": {"cluster_id": "new-delhi-invalid"},
        }).status_code, 404)

    def test_overview_reliability_and_legacy_contract(self):
        pane = self.get("/overview", "pune", mode="observed_data")
        self.assertEqual(pane["platform"]["supported_cities"], 20)
        self.assertEqual(pane["platform"]["satellite_observations"], 75242)
        self.assertEqual(pane["verified_coverage"], {
            "qa_verified_cities": 2, "qa_verified_observations": 42442, "real_model_cities": 2,
        })
        other = self.get("/overview", "guwahati", mode="observed_data")
        self.assertEqual(other["selected_city"]["city"], "guwahati")
        self.assertIsNone(other["selected_city"]["hot_cells"])
        self.assertIsNone(other["selected_city"]["mean_lst_c"])
        cities = self.get("/reliability/cities")["cities"]
        self.assertEqual(len(cities), 20)
        self.assertEqual({row["city"] for row in cities if row["real_model_available"]}, {"pune", "new_delhi"})
        demo = self.get("/overview", "pune")
        self.assertEqual(demo["mode"], "synthetic_demo")
        self.assertIsNone(demo["max_potential_cooling_c"])
        self.assertIn("tier_distribution", demo)

    def test_missing_artifacts_are_unavailable(self):
        with patch.object(planning, "PHASE1_STATUS", Path("/nonexistent/observations")), patch.object(
                planning, "HOTSPOT_STATUS", Path("/nonexistent/hotspots")):
            result = self.get("/overview", "pune", mode="observed_data")
        self.assertIsNone(result["platform"]["satellite_observations"])
        self.assertIsNone(result["selected_city"]["observation_coverage_pct"])

    def test_synthetic_demo_requires_opt_in(self):
        result = self.post("/reports/generate", {"city": "pune", "include_synthetic_demo": True}).json()
        self.assertEqual(result["synthetic_demo"]["mode"], "synthetic_demo")
        self.assertIn("synthetic data", result["synthetic_demo"]["mode_notice"])


if __name__ == "__main__":
    unittest.main()
