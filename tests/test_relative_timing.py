import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import relative_timing as study


class RelativeTimingTest(unittest.TestCase):
    def test_directional_denominators_and_zero_gap(self):
        x = np.zeros((2, 22))
        x[0, :15] = [5, 500, 100, 4, 2, 440, 160, 60, 180, 40, 8, 1, 4, 2, 1]
        x[1, 3:7] = [0, 5, 0, 500]
        x[:, 15] = 1
        z = study.transform(x)
        self.assertEqual(z.shape, (2, 18))
        np.testing.assert_allclose(z[0, :11], [100, 60, 180, 40, 4/6, 440/600, 110, 80, .5, 2, .5])
        np.testing.assert_array_equal(z[1, 4:11], [0, 0, 0, 100, 0, 0, 0])
        np.testing.assert_array_equal(z[:, -7:], x[:, -7:])

    def test_uniform_time_rescaling_and_extra_metadata(self):
        matrix = np.arange(1, 23, dtype=float)[None, :]
        faster = matrix.copy()
        faster[:, 10:15] /= 16
        np.testing.assert_array_equal(study.transform(matrix), study.transform(faster))
        with self.assertRaises(ValueError):
            study.transform(np.ones((1, 23)))

    def test_global_budget_cannot_hide_a_class_failure(self):
        plan = study.checked_json(study.ROOT / f"configs/{study.NAME}.json", study.SHA)
        metrics = {"observed_macro_f1": .9, "pair_swaps": 3}
        old = dict(belkin_correct=5, before=metrics, after=metrics, unknown={"f1": .8},
                   dense={"Amazon Echo": {"support": 3, "correct": 1}})
        new = dict(old, belkin_correct=6, false_rejection=.01, class_rates={"Dropcam": .05})
        self.assertTrue(all(study.checks(old, new, plan).values()))
        new["class_rates"]["Dropcam"] = .051
        self.assertFalse(study.checks(old, new, plan)["false_reject_budget_met"])
