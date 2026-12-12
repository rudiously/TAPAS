import unittest

import numpy as np
from fastapi.testclient import TestClient

from api.main import app
from models.tapas_persistence import permutation_significance


class PersistenceTests(unittest.TestCase):
    def test_seeded_permutation_is_reproducible(self):
        axis = np.arange(8) * 500
        coordinates = np.column_stack([grid.ravel() for grid in np.meshgrid(axis, axis)])
        values = coordinates[:, 0].astype(float)
        first = permutation_significance(values, coordinates, 750, 199, 42)
        second = permutation_significance(values, coordinates, 750, 199, 42)
        for actual, expected in zip(first, second):
            np.testing.assert_array_equal(actual, expected)
        self.assertFalse((first[0] & first[1]).any())

    def test_uniform_temperatures_are_not_significant(self):
        axis = np.arange(5) * 500
        coordinates = np.column_stack([axis, np.zeros(len(axis))])
        hot, cold = permutation_significance(np.ones(len(axis)), coordinates, 750, 19, 42)
        self.assertFalse(hot.any() or cold.any())

    def test_missing_results_have_explicit_availability(self):
        response = TestClient(app).get("/api/v1/hotspots/persistence", params={"city": "guwahati"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["available"])
        self.assertEqual(response.json()["features"], [])
