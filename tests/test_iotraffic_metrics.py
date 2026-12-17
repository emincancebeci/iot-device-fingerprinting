import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from iotraffic_metrics import UNKNOWN_LABEL as U, device_counts, known_metrics, summarize, unknown_metrics


class MonthlyMetricsTest(unittest.TestCase):
    def test_missing_class_rejections_and_separate_unknown_populations(self):
        pair = ["S", "M"]
        plan = {"known": {"s": "S", "m": "M"}, "reference_unknown": {"h": "H"},
                "new_unknown": {"a": "A", "b": "B"}}

        def counts(label, raw, base, revised):
            return device_counts(label, np.array(raw), np.array(base), np.array(revised), pair)

        rows = {"S": counts("S", ["M", "S", "S"], ["M", "S", U], ["S", "S", U]),
                "M": counts("M", ["M"], ["M"], ["M"]),
                "H": counts("H", ["S", "M"], [U, "M"], [U, "S"]),
                "A": counts("A", ["M", "S"], [U, U], [U, U]),
                "B": counts("B", [], [], [])}
        result = summarize(rows, plan, ["M", "absent", "S"], pair, 0.05)
        self.assertEqual(result["missing_known"], ["absent"])
        self.assertAlmostEqual(result["known"]["before_rejection"]["observed_macro_f1"], (0.8 + 2/3) / 2)
        self.assertEqual(result["known"]["after_rejection"]["pair_swaps"], 1)
        self.assertAlmostEqual(result["known"]["with_history"]["fixed_macro_f1"], (0.8 + 1) / 3)
        self.assertEqual(result["history"], {"corrected": 1, "lost_correct": 0, "changed_outside_true_pair": 1})
        self.assertEqual(result["false_reject_rate"], 0.25)
        self.assertEqual(result["failed_classes"], ["S"])
        self.assertTrue(result["failed_global"])
        unknown = result["unknown"]
        self.assertEqual(unknown["reference_unknown"]["f1"], 0.5)
        self.assertEqual(unknown["new_unknown"]["f1"], 0.8)
        self.assertIsNone(unknown["new_unknown"]["recall_by_class"]["B"])
        self.assertEqual(unknown["all"]["fp"], 1)
        self.assertEqual(unknown["all"]["f1"], 0.75)

    def test_history_cannot_change_rejection_or_unrelated_classes(self):
        for label in [U, "outside"]:
            with self.assertRaises(ValueError):
                device_counts("S", np.array(["S"]), np.array([label]), np.array(["S"]), ["S", "M"])

    def test_absent_pair_and_unknown_group_are_not_perfect_or_zero_results(self):
        metrics = known_metrics({"E": {"E": 3}, "M": {}, "S": {}}, ["E", "M", "S"], ["S", "M"])
        self.assertIsNone(metrics["pair_swaps"])
        self.assertEqual(metrics["fixed_macro_f1"], 1 / 3)
        self.assertEqual(metrics["observed_macro_f1"], 1)
        self.assertIsNone(unknown_metrics({"H": {}}, 2)["f1"])
