"""NSGA-II tests with hypothetical planning inputs only."""

import unittest

import numpy as np
from fastapi.testclient import TestClient

from api.main import app
from models import tapas_optimizer as opt


def example():
    body = opt.example_request()
    body.update(population_size=20, generations=8)
    return body


class EvolutionTests(unittest.TestCase):
    def test_constraint_dominance_and_ranks(self):
        scores = np.array([[1, 5], [5, 1], [3, 3], [6, 6], [0, 0], [0, 0]])
        fronts = opt.non_dominated_sort(scores, np.array([0, 0, 0, 0, 2, 1]))
        self.assertEqual([front.tolist() for front in fronts], [[0, 1, 2], [3], [5], [4]])

    def test_crowding_distance(self):
        scores = np.array([[1, 5], [2, 4], [3, 1], [8, 0]])
        distance = opt.crowding_distance(scores)
        self.assertTrue(np.isinf(distance[[0, 3]]).all())
        self.assertAlmostEqual(distance[1], 2 / 7 + 4 / 5)
        self.assertAlmostEqual(distance[2], 6 / 7 + 4 / 5)
        np.testing.assert_array_equal(opt.crowding_distance(np.ones((3, 2))), [0, 0, 0])

    def test_duplicate_and_true_frontier_of_test_data(self):
        rows = np.array([[1., 4.], [1., 4.], [2., 2.], [3., 3.], [5., 1.]])
        unique = opt.unique_allocations(rows)
        np.testing.assert_array_equal(unique[opt.pareto_indices(unique)], [[1, 4], [2, 2], [5, 1]])

    def run_example(self, body, city="pune"):
        return opt.optimize(city, opt.OptimizationRequest.model_validate(body))

    def test_water_and_budget_scenarios(self):
        for limit, cap in (("installation_budget_inr", 18000), ("water_budget_l", 30)):
            with self.subTest(limit=limit):
                body = example()
                body["limits"].update({limit: cap, "roof_area_m2": 65, "ground_area_m2": 85,
                                       "maintenance_budget_inr_year": 2500})
                result = self.run_example(body)
                self.assertEqual(result["status"], "ok")
                points = []
                for solution in result["solutions"]:
                    area = solution["allocations_m2"]
                    self.assertTrue(solution["constraints_satisfied"])
                    self.assertGreaterEqual(min(solution["constraint_slack"].values()), -1e-5)
                    self.assertLessEqual(area["cool_roofs"] + area["green_roofs"], 65 + 1e-7)
                    self.assertLessEqual(area["tree_cover"] + area["water_cooling"], 85 + 1e-7)
                    self.assertLessEqual(solution["installation_cost_inr"], body["limits"]["installation_budget_inr"] + 1e-6)
                    self.assertLessEqual(solution["annual_maintenance_inr"], 2500 + 1e-6)
                    self.assertLessEqual(solution["water_demand_l"], body["limits"]["water_budget_l"] + 1e-6)
                    self.assertGreaterEqual(solution["treated_area_m2"], body["min_treated_area_m2"] - 1e-6)
                    if sum(value > 0 for value in area.values()) > 1:
                        self.assertIsNone(solution["conditional_surface_cooling_c"])
                    points.append([-solution["energy_reduction_w_m2"], solution["installation_cost_inr"],
                                   solution["annual_maintenance_inr"], solution["water_demand_l"]])
                self.assertEqual(len(opt.pareto_indices(np.array(points))), len(points))
                self.assertLessEqual(result["pareto_solution_count"], result["feasible_solution_count"])
                self.assertLessEqual(result["feasible_solution_count"], result["evaluated_solution_count"])

    def test_reproducibility(self):
        body = example()
        first, second = self.run_example(body), self.run_example(body)
        self.assertEqual(first["solutions"], second["solutions"])
        self.assertEqual(first["recommendations"], second["recommendations"])

    def test_explicit_shared_constraints_and_infeasible(self):
        body = example()
        body["interventions"]["cool_roofs"]["min_area_m2"] = 30
        body["interventions"]["green_roofs"]["min_area_m2"] = 30
        body["limits"]["roof_area_m2"] = 59
        self.assertEqual(self.run_example(body)["status"], "infeasible")
        body["limits"]["roof_area_m2"] = 80
        body["assume_disjoint_independent"] = False
        self.assertEqual(self.run_example(body)["status"], "infeasible")
        body["assume_disjoint_independent"] = True
        body["min_energy_reduction_w_m2"] = 10000
        self.assertEqual(self.run_example(body)["status"], "infeasible")

    def test_interactions_withheld_and_zero_intervention(self):
        body = example()
        body.update(assume_disjoint_independent=False, min_treated_area_m2=0)
        result = self.run_example(body)
        self.assertTrue(any(sol["treated_area_m2"] == 0 for sol in result["solutions"]))
        self.assertTrue(all(sum(q > 1e-8 for q in sol["allocations_m2"].values()) <= 1 for sol in result["solutions"]))
        lookup = {sol["solution_id"]: sol for sol in result["solutions"]}
        self.assertTrue(all(lookup[strategy["solution_id"]]["energy_reduction_w_m2"] > 0
                            for strategy in result["recommendations"].values()))
        body["limits"].update(installation_budget_inr=0, total_area_m2=0)
        result = self.run_example(body)
        self.assertEqual(result["pareto_solution_count"], 1)
        self.assertEqual(result["solutions"][0]["treated_area_m2"], 0)
        self.assertEqual(result["recommendations"], {})

    def test_representative_strategies(self):
        candidates = [
            {"solution_id": "zero", "treated_area_m2": 0, "energy_reduction_w_m2": 0,
             "installation_cost_inr": 0, "annual_maintenance_inr": 0, "water_demand_l": 0},
            {"solution_id": "A", "treated_area_m2": 20, "energy_reduction_w_m2": 5,
             "installation_cost_inr": 50, "annual_maintenance_inr": 10, "water_demand_l": 5},
            {"solution_id": "B", "treated_area_m2": 30, "energy_reduction_w_m2": 9,
             "installation_cost_inr": 100, "annual_maintenance_inr": 15, "water_demand_l": 0},
        ]
        chosen = opt.recommended(candidates)
        self.assertEqual(chosen["maximum_cooling"]["solution_id"], "B")
        self.assertEqual(chosen["lowest_cost"]["solution_id"], "A")
        self.assertEqual(chosen["water_efficient"]["solution_id"], "B")
        self.assertIn(chosen["balanced"]["solution_id"], ("A", "B"))


class OptimizerApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.root = "/api/v1/optimization"

    def test_multi_city_and_site_support_guard(self):
        body = example()
        for city in ("pune", "guwahati", "bengaluru"):
            response = self.client.post(self.root + f"/run?city={city}", json=body)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["city"], city)
            self.assertFalse(response.json()["location_bound"])
            self.assertEqual(response.json()["label"], opt.NOTICE)
        body.update(mode="data_supported")
        report = self.client.post(self.root + "/run?city=pune", json=body).json()
        self.assertEqual(report["status"], "verified_inputs_unavailable")
        self.assertFalse(report["solutions"])

    def test_validation_and_observed_context(self):
        self.assertEqual(self.client.get(self.root + "/config").status_code, 200)
        body = example()
        self.assertEqual(self.client.post(self.root + "/run?city=unknown", json=body).status_code, 404)
        self.assertEqual(self.client.post(self.root + "/run", json={**body, "population_size": 97}).status_code, 422)
        self.assertEqual(self.client.post(self.root + "/run", json={**body, "cluster_id": "unknown"}).status_code, 404)
        feature = self.client.get("/api/v1/hotspots/observed?city=pune").json()["features"][0]["properties"]
        report = self.client.post(self.root + "/run?city=pune", json={
            **body, "grid_id": feature["grid_id"], "observation_date": feature["observation_date"],
        }).json()
        self.assertIsNotNone(report["observed_context"]["observed_baseline_lst_celsius"])
        self.assertFalse(report["location_bound"])
        body["interventions"]["cool_roofs"]["physical"]["proposed_albedo"] = 0.01
        self.assertEqual(self.client.post(self.root + "/run", json=body).status_code, 422)


if __name__ == "__main__":
    unittest.main()
