import unittest

from shapely.geometry import box, mapping

from models import tapas_cooling, tapas_inventory, tapas_optimizer


class InventoryTests(unittest.TestCase):
    def test_union_and_candidate_pools(self):
        def feature(surface, geometry):
            return {"properties": {"surface": surface}, "geometry": mapping(geometry)}

        boundary = box(0, 0, 10, 10)
        mapped, limits = tapas_inventory.measures([
            feature("building", box(0, 0, 5, 5)),
            feature("building", box(2, 0, 5, 5)),
            feature("park", boundary),
            feature("water", box(8, 8, 10, 10)),
            feature("pavement", box(5, 0, 7, 5)),
        ], boundary)
        self.assertEqual(mapped["building"], 25)
        self.assertIsNone(mapped["road"])
        self.assertEqual(limits, {"roof": 25, "park": 61, "pavement": 10})

    def test_pune_limits_cooling_and_shared_roof_allocation(self):
        grid = "pune-32643-500-774-4117"
        inventory = tapas_cooling.feasibility("pune", grid)["surface_inventory"]
        roof = inventory["candidate_limits_m2"]["roof"]
        scenario = tapas_cooling.CoolingRequest(
            grid_id=grid, mapped_limits=True, mode="assumption_based", analysis_area_m2=250000, period_hours=6,
            interventions=[{"type": "cool_roofs", "parameters": {
                "available_area_m2": 10000, "treated_fraction": 0.5, "existing_albedo": 0.2,
                "proposed_albedo": 0.6, "solar_w_m2": 600,
            }}],
        )
        result = tapas_cooling.simulate("pune", scenario)
        self.assertAlmostEqual(result["effects"][0]["treated_area_m2"], roof / 2)

        request = tapas_optimizer.example_request()
        request.update(grid_id=grid, mapped_limits=True, population_size=8, generations=2, reference_area_m2=250000)
        request["limits"].update(total_area_m2=2000, roof_area_m2=2000, installation_budget_inr=10000000,
                                 maintenance_budget_inr_year=10000000)
        for item in request["interventions"].values():
            item["max_area_m2"] = 2000
        result = tapas_optimizer.optimize("pune", tapas_optimizer.OptimizationRequest(**request))
        self.assertEqual(result["status"], "ok")
        for solution in result["solutions"]:
            areas = solution["allocations_m2"]
            self.assertLessEqual(areas["cool_roofs"] + areas["green_roofs"], roof + 1e-6)
            self.assertEqual(areas["reflective_pavements"], 0)
