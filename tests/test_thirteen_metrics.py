import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from prepare_thirteen import load_plan
from thirteen_metrics import assess, choose_candidate, choose_threshold, score


class ThirteenMetricsTest(unittest.TestCase):
    def setUp(self):
        self.plan = load_plan()
        self.config = {"known_classes": ["Amazon Echo", "B", "absent"],
                       "unknown_validation_classes": ["U", "V"], "features": ["packet_count"]}

    def test_support_and_false_rejection_with_known_misclassification(self):
        labels = np.array(["Amazon Echo"] * 4 + ["B", "U", "U"])
        matrix = np.array([[217], [218], [219], [220], [7], [9], [8]])
        prediction = np.array(["Amazon Echo", "Amazon Echo", "B", "B", "B", "B", "B"])
        scores = labels != "U", prediction, np.array([0.9, 0.5, 0.4, 0.8, 0.9, 0.45, 0.5])
        result = assess(self.plan, self.config, (matrix, labels), scores, 0.5)
        self.assertAlmostEqual(result["observed_macro_f1_before"], (4/6 + 2/4) / 2)
        self.assertAlmostEqual(result["known_macro_f1_before_rejection"], (4/6 + 2/4) / 3)
        self.assertEqual(result["unknown_f1"], 0.5)
        self.assertEqual(result["known_false_reject_rate"], 0.2)
        self.assertEqual(result["failed_observed_classes"], ["Amazon Echo"])
        self.assertEqual(result["missing_unknown"], ["V"])
        self.assertIsNone(result["known_rejection_by_class"]["absent"]["false_reject_rate"])
        self.assertEqual(result["dense_echo"], {"support": 3, "correct_accepted": 1,
                                                "wrong_accepted": 1, "rejected": 1})

    def test_real_column_order_and_prohibited_unknown(self):
        model = Mock(classes_=np.array(["B", "absent", "Amazon Echo"]))
        model.predict_proba.return_value = np.array([[0.1, 0.2, 0.7], [0.6, 0.2, 0.2]])
        bundle = {"config": self.config, "model": model, "label_encoder": None,
                  "probability_column_labels": model.classes_.tolist(), "temperature": 1.0}
        x = np.ones((2, 1))
        labels = np.array(["B", "U"])
        self.assertEqual(score(bundle, (x, labels))[1].tolist(), ["Amazon Echo", "B"])
        with self.assertRaises(ValueError):
            score(bundle, (x, np.array(["B", "Triby Speaker"])))
        bundle["probability_column_labels"] = self.config["known_classes"]
        with self.assertRaises(ValueError):
            score(bundle, (x, labels))

    def test_class_limit_is_binding_and_audit_cannot_select(self):
        labels = np.array(["B"] * 20 + ["Amazon Echo", "U", "U"])
        scored = labels != "U", None, np.array([0.9] * 20 + [0.50, 0.49, 0.50])
        self.assertEqual(choose_threshold(self.plan, labels, scored), 0.50)
        selection = {"known_macro_f1_before_rejection": 0.85, "known_macro_f1_after_rejection": 0.84,
                     "unknown_macro_recall": 0.5, "known_false_reject_rate": 0.01, "observed_limits_passed": True}
        good = {"id": "a", "training_days": 13, "selection": selection}
        control = dict(good, id="control", training_days=1)
        poor = dict(good, id="b", selection=dict(selection, known_macro_f1_before_rejection=0.84),
                    audit=dict(selection, unknown_macro_recall=1.0))
        self.assertIsNone(choose_candidate(self.plan, [poor, control]))
        self.assertEqual(choose_candidate(self.plan, [poor, control, good]), "a")
