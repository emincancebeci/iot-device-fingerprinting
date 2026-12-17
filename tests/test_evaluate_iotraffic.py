import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import evaluate_iotraffic as monthly


class FakeModel:
    classes_ = np.array(["motion", "other", "switch"])

    def predict_proba(self, x):
        if x.shape[1] != 22:
            raise AssertionError("Unexpected metadata in model input")
        return np.array([[0.1, 0, 0.9], [0.5, 0.2, 0.3], [0.3, 0.3, 0.4]])[x[:, 0].astype(int) - 5]


class MonthlyEvaluationTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.enterContext(patch.object(monthly, "OUTPUT", self.folder))
        self.plan = monthly.load_plan()
        self.path = self.folder / "AmazonEcho-2017-01.npz"
        self.minutes = monthly.period_bounds("2017-01")[0] // 60 + np.arange(3)
        self.x = np.zeros((3, 22))
        self.x[:, 0] = [5, 6, 7]
        self.x[:, 3] = self.x[:, 0]
        self.x[:, -1] = 1
        self.stats = dict(kept=3, boundary=2, low_count=1, active=6, packets=30)

    def table(self):
        np.savez(self.path, x=self.x, minutes=self.minutes)
        self.stats["sha256"] = monthly.digest(self.path)
        return monthly.load_table(self.plan, "AmazonEcho", "2017-01", self.stats)

    def test_month_filter_digest_and_feature_width_guards(self):
        x, minutes = self.table()
        np.testing.assert_array_equal(minutes, self.minutes)
        np.testing.assert_array_equal(x, self.x)
        for device, month in [("AmazonEcho", "2017-03"), ("TribySpeaker", "2017-01")]:
            with self.assertRaisesRegex(ValueError, "Unplanned"):
                monthly.load_table(self.plan, device, month, self.stats)
        self.path.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Changed"):
            monthly.load_table(self.plan, "AmazonEcho", "2017-01", self.stats)
        self.minutes[-1] = monthly.period_bounds("2017-02")[0] // 60
        with self.assertRaisesRegex(ValueError, "minutes"):
            self.table()
        self.minutes[-1] = self.minutes[1] + 1
        self.x = self.x[:, :-1]
        with self.assertRaisesRegex(ValueError, "matrix"):
            self.table()

    def test_actual_columns_tie_at_threshold_history_and_rejection(self):
        bundle = {"model": FakeModel(), "label_encoder": None, "temperature": 1, "threshold": 0.5,
                  "config": {"known_classes": ["switch", "motion", "other"]},
                  "probability_column_labels": FakeModel.classes_.tolist()}
        history = dict(monthly.read_json(monthly.HISTORY), pair=["switch", "motion"])
        winners, base, revised = monthly.predict(bundle, self.x, self.minutes, "unit", history)
        self.assertEqual(winners.tolist(), ["switch", "motion", "switch"])
        self.assertEqual(base.tolist(), ["switch", "motion", monthly.UNKNOWN_LABEL])
        self.assertEqual(revised.tolist(), ["switch", "switch", monthly.UNKNOWN_LABEL])
        bundle["probability_column_labels"] = bundle["config"]["known_classes"]
        with self.assertRaisesRegex(ValueError, "order"):
            monthly.predict(bundle, self.x, self.minutes, "unit", history)

    def test_existing_report_is_preserved(self):
        self.path.write_bytes(b"preserve")
        with patch.object(monthly, "RESULT", self.path), self.assertRaises(FileExistsError):
            monthly.run()
        self.assertEqual(self.path.read_bytes(), b"preserve")

    def test_month_rollup_excludes_absent_devices_and_keeps_rejections(self):
        bundle = {"model": FakeModel(), "label_encoder": None, "temperature": 1, "threshold": 0.5,
                  "config": {"known_classes": ["switch", "motion", "other"]},
                  "study": {"max_false_rejection_global_and_per_class": 0.05},
                  "probability_column_labels": FakeModel.classes_.tolist()}
        history = dict(monthly.read_json(monthly.HISTORY), pair=["switch", "motion"])
        plan = {"known": {"AmazonEcho": "other", "A": "motion", "B": "switch"},
                "reference_unknown": {"C": "old"}, "new_unknown": {"D": "new"}, "echo_packets_gt": 6}
        data = {k: {"months": {"2017-01": {}}} for k in ["AmazonEcho", "A", "B", "C", "D"]}

        def table(plan, device, month, stats):
            if device == "A":
                return self.x[:0], self.minutes[:0]
            return np.tile(self.x, (20, 1)), np.arange(60)

        with patch.object(monthly, "load_table", side_effect=table):
            result = monthly.evaluate_month("2017-01", data, plan, history, bundle)
        self.assertEqual(result["missing_known"], ["motion"])
        self.assertEqual(result["known_rows"], 120)
        self.assertEqual(result["false_rejections"], 40)
        self.assertEqual(result["unknown"]["all"]["tp"], 40)
        self.assertEqual(result["dense_echo"]["rejected"], 20)
        self.assertTrue(result["history"]["unchanged_rejection_mask"])
        self.assertEqual(result["model_latency"]["samples"], 200)
