import json
import math
import runpy
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from open_set import select_threshold
from probability_calibration import calibration_metrics, chronological_mask, fit_temperature, temperature_scale


class ProbabilityCalibrationTest(unittest.TestCase):
    def test_temperature_hand_example_identity_and_class_order(self):
        probabilities = np.array([[0.8, 0.2], [0, 1]])
        self.assertTrue(np.array_equal(temperature_scale(probabilities, 1), probabilities))
        transformed = temperature_scale(probabilities, 2)
        np.testing.assert_allclose(transformed[0], [2/3, 1/3])
        np.testing.assert_allclose(transformed.sum(axis=1), [1, 1])
        np.testing.assert_array_equal(transformed.argmax(axis=1), probabilities.argmax(axis=1))
        for invalid in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                temperature_scale(probabilities, invalid)

    def test_known_calibration_metrics_are_hand_verifiable(self):
        probabilities = [[0.8, 0.2], [0.4, 0.6]]
        result = calibration_metrics(probabilities, ["A", "B"], ["A", "B"])
        self.assertAlmostEqual(result["nll"], -(math.log(0.8) + math.log(0.6)) / 2)
        self.assertAlmostEqual(result["multiclass_brier"], 0.2)
        self.assertAlmostEqual(result["confidence_ece_10"], 0.3)
        self.assertEqual(result["accuracy"], 1)
        self.assertEqual(result, calibration_metrics(probabilities, ["B", "A"], ["B", "A"]))
        with self.assertRaises(ValueError):
            calibration_metrics(probabilities, ["A", "unknown"], ["A", "B"])
        for invalid in ([[0.8, 0.8]], [[float("nan"), 0]], [[-0.1, 1.1]], []):
            with self.assertRaises(ValueError):
                temperature_scale(invalid, 2)

    def test_fit_uses_known_likelihood_not_unknown_rejection(self):
        probabilities = np.tile([0.99, 0.01], (4, 1))
        labels, columns = ["A", "A", "A", "B"], ["A", "B"]
        temperature = fit_temperature(probabilities, labels, columns)
        self.assertGreater(temperature, 1)
        transformed = temperature_scale(probabilities, temperature)
        np.testing.assert_allclose(transformed[0], [0.75, 0.25], atol=1e-5)
        self.assertLess(calibration_metrics(transformed, labels, columns)["nll"],
                        calibration_metrics(probabilities, labels, columns)["nll"])
        with self.assertRaises(ValueError):
            fit_temperature(probabilities, ["A", "A", "A", "unknown"], columns)

    def test_chronological_boundary_and_class_coverage(self):
        data = (np.zeros((4, 2)), np.array(["A", "B", "A", "B"]), set(),
                {"window_starts_utc": ["2016-09-23T07:59:00+00:00"] * 2 + ["2016-09-23T08:00:00+00:00"] * 2})
        mask = chronological_mask(data, "2016-09-23T08:00:00+00:00", ["A", "B"])
        self.assertEqual(mask.tolist(), [True, True, False, False])
        for cutoff in ("2016-09-23T08:00:00", "2016-09-23T07:00:00+00:00"):
            with self.assertRaises(ValueError):
                chronological_mask(data, cutoff, ["A", "B"])

    def test_classwise_budget_prevents_hiding_a_rejected_class(self):
        arguments = ([0.2, 0.9, 0.9, 0.9], [0.25], ["U"], [0, 0.2, 0.3], 0.25)
        global_only, _ = select_threshold(*arguments)
        per_class, curve = select_threshold(*arguments, known_labels=["A", "B", "B", "B"],
                                            maximum_class_false_reject_rate=0.05)
        self.assertEqual(global_only["threshold"], 0.3)
        self.assertEqual(per_class["threshold"], 0)
        self.assertEqual(curve[-1]["maximum_known_class_false_reject_rate"], 1)
        self.assertEqual(curve[1]["maximum_known_class_false_reject_rate"], 0)

    def test_runner_refuses_existing_model_before_training(self):
        run = runpy.run_path(str(ROOT / "scripts/evaluate-calibration.py"))["run"]
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "models").mkdir()
            model = folder / "models/rf-calibration-v1.joblib"
            model.write_text("preserve me")
            study = folder / "study.json"
            study.write_text(json.dumps({"experiment": "calibration-v1"}))
            with self.assertRaises(FileExistsError):
                run(folder, study)
            self.assertEqual(model.read_text(), "preserve me")
