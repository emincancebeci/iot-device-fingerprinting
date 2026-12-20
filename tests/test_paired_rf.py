import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from open_set import UNKNOWN_LABEL
from paired_capture import load_plan
from paired_rf import PairedRF
from transfer_data import ROOT, checked_json


class PairedRFTest(unittest.TestCase):
    def setUp(self):
        self.plan = load_plan()
        self.columns = self.plan["primary"]["probability_column_labels"]
        self.primary, self.secondary = [Mock(classes_=np.array(self.columns)) for _ in range(2)]
        bundles = [{"model": m, "label_encoder": None} for m in (self.primary, self.secondary)]
        with patch("paired_rf.checked_model", side_effect=bundles):
            self.rf = PairedRF(self.plan)
        self.x = np.zeros((7, 22))
        self.x[:, 0] = 218
        self.x[:, -1] = 1

    def test_plan_matches_original_models_and_recorded_threshold(self):
        audit = checked_json(ROOT / "reports/rejection-transfer-v1-audit.json", self.plan["audit_sha256_lf"])
        for role, name in (("primary", "rf/43d"), ("belkin_gate", "rf/13d_original")):
            row = self.plan[role]
            self.assertEqual(row["probability_column_labels"], audit["results"][name]["columns"])
            self.assertEqual(row["temperature"], audit["results"][name]["temperature"])
        self.assertEqual(self.plan["belkin_gate"]["threshold"], audit["decision"]["thresholds"][self.plan["rule"]])

    def test_secondary_only_for_predicted_pair_and_cannot_assign_label(self):
        self.primary.predict_proba.return_value = np.eye(8)[[3, 1, 2]]
        self.secondary.predict_proba.return_value = np.array([np.eye(8)[0], np.full(8, .125)])
        predictions, mask = self.rf.predict(self.x[:3], np.arange(3))
        self.assertEqual(mask.tolist(), [False, True, True])
        self.assertEqual(self.secondary.predict_proba.call_args.args[0].shape, (2, 22))
        self.assertEqual(predictions["control"].tolist(), self.columns[3:4] + self.columns[1:3])
        self.assertEqual(predictions["after_rejection"].tolist(), ["Dropcam", self.columns[1], UNKNOWN_LABEL])

    def test_equal_threshold_and_history_reset_between_recordings(self):
        self.plan["primary"]["temperature"] = 1
        self.primary.predict_proba.return_value = np.eye(8)[[0] * 5 + [3]]
        history, _ = self.rf.predict(self.x[:6], np.arange(6))
        self.assertEqual(history["with_history"][-1], "Amazon Echo")
        self.primary.predict_proba.return_value = np.array([[0, 0, 0, .5, .3, .2, 0, 0]])
        separate, _ = self.rf.predict(self.x[:1], np.array([6]))
        self.assertEqual(separate["with_history"].tolist(), ["Dropcam"])
        self.secondary.predict_proba.assert_not_called()

    def test_changed_columns_and_invalid_minutes_fail(self):
        self.primary.classes_ = self.primary.classes_[::-1]
        self.primary.predict_proba.return_value = np.eye(8)[:2]
        with self.assertRaisesRegex(ValueError, "order"):
            self.rf.predict(self.x[:2], np.arange(2))
        for t in ([1, 1], [1, 0]):
            with self.assertRaisesRegex(ValueError, "ordered"):
                self.rf.predict(self.x[:2], np.array(t))

    def test_latency_sums_only_the_required_model_calls_after_warmup(self):
        self.plan["latency"].update(warmup=1, samples=2)
        self.primary.predict_proba.side_effect = [np.eye(8)[[i]] for i in (0, 1, 3)]
        with patch("paired_rf.perf_counter_ns", side_effect=[v * 10**6 for v in [0, 80, 90, 91, 110, 113, 130, 132]]):
            result = self.rf.latency(self.x)
        self.assertEqual(result["median_ms"], 3)
        self.assertAlmostEqual(result["p95_ms"], 3.9)
        self.assertEqual(result["secondary_calls"], 1)
