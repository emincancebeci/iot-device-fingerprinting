import sys
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_temporal as follow
import final_evaluation as final


class TemporalTest(unittest.TestCase):
    def test_day_and_development_guards(self):
        for name in ("16-09-23", "16-09-24", "16-09-25", "16-09-28"):
            with self.assertRaises(ValueError):
                follow.paths(name)
        decision = follow.files.frozen_decision()
        start = datetime(2016, 9, 25, 14, tzinfo=UTC)
        groups = decision["data"]
        labels = groups["known_classes"] + groups["unknown_test_classes"] + groups["unknown_validation_classes"]
        rows = [{"capture_id": "16-09-26", "mac": label, "device_label": label, "window_seconds": 60,
                 "window_start_utc": start.replace(minute=minute).isoformat(), **dict.fromkeys(decision["features"], 5)}
                for label in labels for minute in range(3)]
        known, unknown, summary = final.select_capture_windows(rows, decision, start, "16-09-26")
        self.assertEqual(known[0].shape, (8, 22))
        self.assertEqual(unknown[1].tolist(), groups["unknown_test_classes"])
        self.assertEqual(summary["discarded"], {"boundary": 20, "outside_test_classes": 6})
        with self.assertRaises(ValueError):
            final.select_windows(rows, decision, start)
        with self.assertRaises(ValueError):
            final.select_capture_windows(rows, decision, start.replace(minute=1), "16-09-26")
        with self.assertRaises(ValueError):
            final.select_capture_windows(rows, decision, start, "16-09-27")

    def test_dense_echo_is_strict_and_threshold_equality_is_accepted(self):
        decision = follow.files.frozen_decision()
        x = np.zeros((5, 22))
        x[:, 0] = [217, 218, 219, 220, 999]
        labels = np.array(["Amazon Echo"] * 4 + ["Dropcam"])
        predictions = np.array(["Amazon Echo", "Dropcam", "Dropcam"])
        with patch.object(follow, "score", return_value=(predictions, np.array([0.5, 0.6, 0.4]))) as scorer:
            result = follow.echo_check(None, decision, (x, labels), 217)
            self.assertEqual(result, {"maximum_packets": 220, "above_limit": 3, "rejected": 1,
                                      "correct_accepted": 1, "wrong_accepted": 1})
            np.testing.assert_array_equal(scorer.call_args.args[2][:, 0], [218, 219, 220])
        self.assertEqual(follow.echo_check(None, decision, (x, labels), 220),
                         {"maximum_packets": 220, "above_limit": 0})
