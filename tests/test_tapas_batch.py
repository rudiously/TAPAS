import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pandas as pd

from pipeline import tapas_real
from pipeline.tapas_batch import audit, read, ACTIVE


class BatchTests(unittest.TestCase):
    def test_mosaic_counts_complementary_pixels_without_filling_gaps(self):
        frame = pd.DataFrame(index=[0, 1])
        labels = np.array([[1, 1, 2, 2]])
        scenes = [SimpleNamespace(id="west"), SimpleNamespace(id="east")]
        features = [{"frac_vegetation": np.array([[1., np.nan, np.nan, np.nan]])},
                    {"frac_vegetation": np.array([[0., 0., 1., np.nan]])}]
        with patch.object(tapas_real, "read_band"), patch.object(tapas_real, "sentinel_reflectance"), patch.object(
            tapas_real, "optical_features", side_effect=features
        ):
            used = tapas_real.add_sentinel(frame, (None, labels, None), 2, scenes, [])
        self.assertEqual(used, scenes)
        self.assertEqual(frame.optical_sample_coverage.tolist(), [1.0, 0.5])
        self.assertEqual(frame.frac_vegetation.tolist(), [0.5, 1.0])
        self.assertEqual(frame.sentinel_scene_id.tolist(), ["west|east", "west|east"])

    def test_pune_existing_release_meets_batch_quality_gates(self):
        report = audit(read(ACTIVE)["cities"]["pune"])
        self.assertEqual(report["rows"], 9890)
        self.assertEqual(report["duplicate_grid_dates"], 0)
        self.assertTrue(report["real_data_training_eligible"])
        self.assertEqual(len(report["sentinel_date_offsets_days"]), 5)
