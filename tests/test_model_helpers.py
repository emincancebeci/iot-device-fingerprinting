import importlib.util
import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from model_helpers import make_estimator, predict_labels


class ModelHelpersTest(unittest.TestCase):
    def test_random_forest_keeps_string_labels(self):
        config = json.loads((ROOT / "configs/baseline.json").read_text())
        config["random_forest"].update(n_estimators=5, min_samples_leaf=1)
        labels = np.array(["left", "left", "right", "right"])
        matrix = np.array([[0], [1], [10], [11]])
        model, targets, weights, encoder = make_estimator(config, labels)
        self.assertIsNone(encoder)
        self.assertIsNone(weights)
        model.fit(matrix, targets, sample_weight=weights)
        np.testing.assert_array_equal(predict_labels(model, matrix, encoder), labels)

    def test_xgboost_encodes_and_restores_non_numeric_labels(self):
        config = json.loads((ROOT / "configs/xgboost-baseline.json").read_text())
        config["xgboost"].update(n_estimators=5, max_depth=2, min_child_weight=0, learning_rate=1)
        labels = np.array(["z", "z", "a", "a", "m", "m"])
        matrix = np.array([[0], [1], [10], [11], [20], [21]])
        model, targets, weights, encoder = make_estimator(config, labels)
        self.assertEqual(encoder.classes_.tolist(), ["a", "m", "z"])
        self.assertEqual(targets.tolist(), [2, 2, 0, 0, 1, 1])
        model.fit(matrix, targets, sample_weight=weights)
        np.testing.assert_array_equal(predict_labels(model, matrix, encoder), labels)
        self.assertAlmostEqual(float(weights.mean()), 1)

    def test_comparison_rejects_changed_data_and_features(self):
        spec = importlib.util.spec_from_file_location("comparison", ROOT / "scripts/compare-models.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        original = json.loads((ROOT / "reports/rf-baseline-v1.json").read_text(encoding="utf-8"))
        with TemporaryDirectory() as directory:
            left, right = Path(directory) / "rf.json", Path(directory) / "xgb.json"
            output = Path(directory) / "comparison.csv"
            left.write_text(json.dumps(original))
            changed = deepcopy(original)
            changed["train"]["sha256"] = "different"
            right.write_text(json.dumps(changed))
            with self.assertRaises(ValueError):
                module.compare(left, right, output)
            changed = deepcopy(original)
            changed["config"]["features"][0] = "mac"
            right.write_text(json.dumps(changed))
            with self.assertRaises(ValueError):
                module.compare(left, right, output)


if __name__ == "__main__":
    unittest.main()
