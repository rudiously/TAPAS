"""Deterministic test fixtures. Values in this file are test data, not verified inputs."""

from datetime import date
import unittest
from unittest.mock import patch

import geopandas as gpd
import pandas as pd
from fastapi.testclient import TestClient
from pandas.testing import assert_frame_equal
from pydantic import ValidationError
from shapely.geometry import box

from api.main import app
from models import simulate as demo
from models import tapas_cooling as cooling
from pipeline.feature_transforms import compute_derived_features


ROOF = {
    "available_area_m2": 200, "treated_fraction": 0.5, "solar_w_m2": 600,
    "existing_albedo": 0.2, "proposed_albedo": 0.6,
    "installation_cost_inr_m2": 500, "maintenance_cost_inr_m2_year": 50,
}
TREE = {
    "available_area_m2": 200, "treated_fraction": 0.5, "solar_w_m2": 600,
    "existing_albedo": 0.2, "shade_fraction": 0.5, "maturity_fraction": 0.75,
    "evaporation_mm": 1, "water_efficiency": 0.8, "available_water_l": 100,
}


def intervention(name, parameters):
    return {"type": name, "parameters": parameters}


def hypothetical(*items, **overrides):
    return {
        "mode": "assumption_based", "analysis_area_m2": 1000,
        "period_hours": 6, "heat_transfer_w_m2_k": 20,
        "interventions": list(items), **overrides,
    }


class LegacySimulatorTests(unittest.TestCase):
    def setUp(self):
        self.features = compute_derived_features(pd.DataFrame({
            "grid_id": ["fixture_cell"], "tier": ["high"], "frac_vegetation": [0.2],
            "frac_impervious": [0.5], "frac_bare_soil": [0.2], "frac_water": [0.1],
            "ndvi_mean": [-0.6], "ndbi_mean": [-0.95], "tree_canopy_frac": [0.9],
            "dist_to_water": [100.0], "water_area_frac": [0.1],
            "park_area_frac": [0.1], "building_density": [50], "building_height_mean": [10],
            "road_density": [100], "solar_radiation": [600.0],
        }))

    def test_derived_features_and_conservation(self):
        result = demo.apply_intervention(self.features, "tree_cover", 1)
        row = result.iloc[0]
        self.assertAlmostEqual(row.frac_vegetation, 0.5)
        self.assertAlmostEqual(row.frac_impervious, 0.4)
        self.assertAlmostEqual(row.veg_imperv_ratio, 0.5 / 0.41)
        self.assertAlmostEqual(row.green_deficit, 0.4)
        self.assertAlmostEqual(row.cooling_potential, 300)
        self.assertAlmostEqual(row[demo.LAND_COVER].sum(), 1)
        self.assertTrue((row[demo.LAND_COVER] >= 0).all())

    def test_feature_specific_ranges(self):
        row = demo.apply_intervention(self.features, "tree_cover", 1).iloc[0]
        self.assertAlmostEqual(row.ndvi_mean, -0.45)
        self.assertEqual(row.tree_canopy_frac, 1)
        roof = demo.apply_intervention(self.features, "cool_roofs", 1).iloc[0]
        self.assertEqual(roof.ndbi_mean, -1)
        self.assertEqual(roof.solar_radiation, 510)
        self.assertEqual(roof.cooling_potential, 408)
        water = demo.apply_intervention(self.features, "water_bodies", 1).iloc[0]
        self.assertEqual(water.dist_to_water, 0)
        self.assertAlmostEqual(water.frac_water, 0.15)
        self.assertAlmostEqual(water[demo.LAND_COVER].sum(), 1)
        oversummed = self.features.assign(frac_bare_soil=0.5)
        converted = demo.apply_intervention(oversummed, "water_bodies", 1).iloc[0]
        self.assertAlmostEqual(converted[demo.LAND_COVER].sum(), 1)

    def test_unavailable_surface_and_empty_targets(self):
        for name in ("tree_cover", "cool_roofs", "green_roofs", "albedo_improvement", "water_bodies"):
            blocked = self.features.assign(frac_bare_soil=0.0, frac_impervious=0.0)
            assert_frame_equal(demo.apply_intervention(blocked, name, 1), blocked)
        assert_frame_equal(demo.apply_intervention(self.features, "tree_cover", 1, []), self.features)
        assert_frame_equal(demo.apply_intervention(self.features, "tree_cover", 0), self.features)

    def test_invalid_legacy_intensity_and_grid(self):
        for value in (float("nan"), True, -0.5, 1.1):
            with self.assertRaises(ValueError):
                demo.apply_intervention(self.features, "tree_cover", value)
        with self.assertRaisesRegex(ValueError, "Unknown target"):
            demo.apply_intervention(self.features, "tree_cover", 0, ["irrelevant"])


class PhysicsScenarioTests(unittest.TestCase):
    def run_assumptions(self, *items, **overrides):
        return cooling.simulate("pune", cooling.CoolingRequest.model_validate(hypothetical(*items, **overrides)))

    def test_albedo_energy_area_cost_and_sensitivity(self):
        report = self.run_assumptions(intervention("cool_roofs", ROOF),
                                      low_heat_transfer_w_m2_k=15, high_heat_transfer_w_m2_k=30)
        effect = report["effects"][0]
        self.assertAlmostEqual(effect["delta_absorbed_shortwave_w_m2"], -24)
        self.assertAlmostEqual(effect["conditional_surface_temperature_change_c"], -1.2)
        self.assertAlmostEqual(effect["sensitivity"]["low_cooling_c"], 0.8)
        self.assertAlmostEqual(effect["sensitivity"]["high_cooling_c"], 1.6)
        self.assertEqual(effect["treated_area_m2"], 100)
        self.assertEqual(effect["installation_cost_inr"], 50000)
        self.assertEqual(effect["maintenance_cost_inr_year"], 5000)
        self.assertEqual(report["label"], cooling.ASSUMPTION_NOTICE)
        self.assertIsNone(effect["estimated_post_intervention_lst_celsius"])
        self.assertIsNone(report["spatial_results"])
        self.assertFalse(report["location_bound"])

    def test_tree_shading_et_water_and_maturity(self):
        effect = self.run_assumptions(intervention("tree_cover", TREE))["effects"][0]
        self.assertAlmostEqual(effect["delta_absorbed_shortwave_w_m2"], -18)
        self.assertAlmostEqual(effect["delta_latent_heat_w_m2"], 2.45e6 * 0.75 * 0.1 / 21600)
        self.assertEqual(effect["water_demand_l_per_period"], 93.75)
        self.assertEqual(effect["effective_canopy_area_m2"], 75)

    def test_water_servicing_budget(self):
        values = {
            "available_area_m2": 100, "treated_fraction": 1, "evaporation_mm": 1,
            "water_efficiency": 1, "available_water_l": 100, "maintenance_water_l": 20,
        }
        effect = self.run_assumptions(intervention("water_cooling", values))["effects"][0]
        self.assertEqual(effect["water_demand_l_per_period"], 120)
        self.assertEqual(effect["feasibility_status"], "infeasible")
        self.assertIsNone(effect["delta_latent_heat_w_m2"])

    def test_no_coefficient_no_temperature_and_zero_intervention(self):
        effect = self.run_assumptions(intervention("cool_roofs", ROOF), heat_transfer_w_m2_k=None)["effects"][0]
        self.assertAlmostEqual(effect["delta_surface_energy_w_m2"], -24)
        self.assertIsNone(effect["conditional_surface_temperature_change_c"])
        effect = self.run_assumptions(intervention("tree_cover", {"treated_fraction": 0}))["effects"][0]
        self.assertEqual(effect["treated_area_m2"], 0)
        self.assertEqual(effect["conditional_surface_temperature_change_c"], 0)

    def test_invalid_inputs_and_missing_water(self):
        for params in (
            {**ROOF, "treated_fraction": 1.1}, {**ROOF, "solar_w_m2": float("inf")},
            {**ROOF, "proposed_albedo": 0.1}, {**ROOF, "treated_fraction": True},
            {**ROOF, "unsupported": 1},
        ):
            with self.assertRaises(ValidationError):
                cooling.CoolingRequest.model_validate(hypothetical(intervention("cool_roofs", params)))
        missing = {key: value for key, value in TREE.items() if key != "available_water_l"}
        result = self.run_assumptions(intervention("tree_cover", missing))
        self.assertEqual(result["missing_required_inputs"], ["available_water_l"])
        outside = self.run_assumptions(intervention("cool_roofs", {**ROOF, "available_area_m2": 1001}))
        self.assertEqual(outside["feasibility_status"], "infeasible")
        self.assertIsNone(outside["effects"][0]["treated_area_m2"])

    def test_combination_shared_surface_and_disjoint_surface(self):
        green = {key: TREE[key] for key in ("available_area_m2", "treated_fraction", "available_water_l",
                                           "evaporation_mm", "water_efficiency")}
        green["available_water_l"] = 130
        roof_pair = self.run_assumptions(intervention("cool_roofs", ROOF), intervention("green_roofs", green))
        self.assertEqual(roof_pair["portfolio"]["feasibility_status"], "allocation_unresolved")
        self.assertIsNone(roof_pair["portfolio"]["treated_area_m2"])
        self.assertIsNone(roof_pair["portfolio"]["conditional_surface_temperature_change_c"])
        disjoint = self.run_assumptions(intervention("cool_roofs", ROOF), intervention("tree_cover", TREE))
        self.assertEqual(disjoint["portfolio"]["treated_area_m2"], 200)
        self.assertIsNone(disjoint["portfolio"]["conditional_surface_temperature_change_c"])
        self.assertTrue(all(effect["delta_surface_energy_w_m2"] is not None for effect in disjoint["effects"]))
        competing_water = self.run_assumptions(intervention("tree_cover", TREE), intervention("green_roofs", green))
        self.assertIn("shared water budget", competing_water["portfolio"]["constraints"][0])

    def test_verified_predictor_path_against_test_fixture(self):
        frame = gpd.GeoDataFrame({
            "grid_id": ["test"], cooling.TARGET: [40],
            "data_classification": ["real_satellite_qa"], "available_roof_area_m2": [200],
            "roof_albedo": [0.2], "incoming_solar_w_m2": [600], "predictor_period_hours": [6],
        }, geometry=[box(0, 0, 20, 50)], crs="EPSG:32643")
        sources = {key: {"verified": True, "source": "deterministic test fixture"}
                   for key in ("available_roof_area_m2", "roof_albedo", "incoming_solar_w_m2", "predictor_period_hours")}
        info = {"pixel_qa_verified": True, "verified_predictor_sources": sources}
        request = cooling.CoolingRequest(mode="data_supported", grid_id="test", period_hours=6,
                                         heat_transfer_w_m2_k=20, interventions=[
            intervention("cool_roofs", {"treated_fraction": 0.5, "proposed_albedo": 0.6})
        ])
        with patch.object(cooling, "location_context", return_value=({}, frame, info)):
            report = cooling.simulate("pune", request)
            self.assertTrue(report["location_bound"])
            self.assertAlmostEqual(report["effects"][0]["estimated_post_intervention_lst_celsius"], 38.8)
            self.assertEqual(report["spatial_results"]["type"], "FeatureCollection")
        sources["roof_albedo"]["verified"] = False
        with patch.object(cooling, "location_context", return_value=({}, frame, info)):
            report = cooling.simulate("pune", request)
            self.assertIn("roof_albedo", report["missing_required_inputs"])
            self.assertFalse(report["location_bound"])


class CoolingApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.base = "/api/v1/scenarios"

    def test_catalogue_and_multicity(self):
        catalogue = self.client.get(self.base + "/interventions").json()
        self.assertEqual(set(catalogue["interventions"]), set(cooling.CATALOGUE))
        statuses = {}
        for city in cooling.CITIES:
            response = self.client.get(self.base + "/feasibility", params={"city": city})
            self.assertEqual(response.status_code, 200)
            statuses[city] = response.json()
            self.assertEqual(statuses[city]["city"], city)
        self.assertEqual(sum(status["hotspot_available"] for status in statuses.values()), 15)
        self.assertEqual(len(statuses["guwahati"]["grid_ids"]), 0)
        self.assertEqual(len(statuses["mumbai"]["grid_ids"]), 33)
        standalone = self.client.post(self.base + "/tapas/simulate?city=guwahati",
                                      json=hypothetical(intervention("cool_roofs", ROOF))).json()
        self.assertEqual(standalone["feasibility_status"], "conditional")
        self.assertFalse(standalone["location_bound"])

    def test_cluster_baseline_and_block_unsupported_prediction(self):
        city = "kolkata"
        inventory = self.client.get(self.base + "/feasibility", params={"city": city}).json()
        cluster = inventory["clusters"][0]
        params = {"city": city, "cluster_id": cluster["cluster_id"]}
        target = self.client.get(self.base + "/feasibility", params=params).json()
        self.assertAlmostEqual(target["observed_baseline_lst_celsius"], cluster["mean_observed_lst_celsius"])
        report = self.client.post(self.base + f"/tapas/simulate?city={city}", json=hypothetical(
            intervention("cool_roofs", ROOF), cluster_id=cluster["cluster_id"]
        )).json()
        self.assertTrue(report["observed_context"]["observed_baseline_lst_celsius"] > 0)
        self.assertFalse(report["location_bound"])
        self.assertIsNone(report["effects"][0]["estimated_post_intervention_lst_celsius"])
        payload = {"mode": "data_supported", "period_hours": 6, "cluster_id": cluster["cluster_id"],
                   "interventions": [intervention("cool_roofs", {"proposed_albedo": 0.65, "treated_fraction": 0.5})]}
        report = self.client.post(self.base + f"/tapas/simulate?city={city}", json=payload).json()
        self.assertEqual(report["feasibility_status"], "verified_inputs_unavailable")
        self.assertIn("qa_verified_observation", report["missing_required_inputs"])
        self.assertFalse(report["effects"])
        self.assertIsNone(report["spatial_results"])

    def test_validation_and_legacy_contract(self):
        self.assertEqual(self.client.get(self.base + "/feasibility?city=unknown").status_code, 404)
        self.assertEqual(self.client.get(self.base + "/feasibility?city=pune&cluster_id=unknown").status_code, 404)
        self.assertEqual(self.client.get(self.base + "/feasibility?city=pune&grid_id=invalid").status_code, 404)
        invalid = hypothetical(intervention("cool_roofs", ROOF), grid_id="a", cluster_id="b")
        self.assertEqual(self.client.post(self.base + "/tapas/simulate", json=invalid).status_code, 422)
        legacy = self.client.post(self.base + "/simulate?city=pune",
                                  json={"interventions": [{"type": "tree_cover", "intensity": 0}]})
        self.assertEqual(legacy.status_code, 200)
        self.assertEqual(set(legacy.json()), {"summary", "cell_results"})
        self.assertEqual(legacy.json()["summary"]["cells_modified"], 0)


if __name__ == "__main__":
    unittest.main()
