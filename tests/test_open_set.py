import csv
import hashlib
import json
import runpy
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from sklearn.preprocessing import LabelEncoder

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from open_set import class_scores, evaluate, rejection_metrics, select_threshold
from training_data import SCHEMAS, load_config, load_split


class ProbabilityModel:
    def __init__(self, classes, probabilities):
        self.classes_ = np.asarray(classes)
        self.probabilities = np.asarray(probabilities)

    def predict_proba(self, matrix):
        return self.probabilities


class OpenSetTest(unittest.TestCase):
    def test_probability_columns_follow_model_and_encoder_not_config_order(self):
        matrix = np.zeros((2, 1))
        probabilities = [[0.8, 0.2], [0.5, 0.5]]
        for model, encoder in ((ProbabilityModel(["B", "A"], probabilities), None),
                               (ProbabilityModel([1, 0], probabilities), LabelEncoder().fit(["A", "B"]))):
            predictions, scores, columns = class_scores(model, matrix, encoder, ["A", "B"])
            self.assertEqual(predictions.tolist(), ["B", "B"])
            self.assertEqual(scores.tolist(), [0.8, 0.5])
            self.assertEqual(columns, ["B", "A"])
        for invalid in ([[0.8, 0.8], [0.5, 0.5]], [[float("nan"), 0], [0, 1]], [[-0.1, 1.1], [0, 1]]):
            with self.assertRaises(ValueError):
                class_scores(ProbabilityModel(["A", "B"], invalid), matrix, None, ["A", "B"])

    def test_hand_calculated_budget_and_strict_threshold(self):
        row, curve = select_threshold([0.2, 0.8, 0.9, 1], [0.1, 0.7, 0.85, 1],
                                      ["U", "U", "V", "V"], [0, 0.2, 0.3, 0.8, 0.9, 1], 0.25)
        self.assertEqual(row["threshold"], 0.8)
        self.assertEqual(row["known_false_rejections"], 1)
        self.assertEqual(row["unknown_true_positives"], 2)
        self.assertEqual(row["unknown_macro_recall"], 0.5)
        self.assertAlmostEqual(row["unknown_precision"], 2 / 3)
        self.assertAlmostEqual(row["unknown_f1"], 4 / 7)
        self.assertEqual(curve[1]["known_false_rejections"], 0)
        tied, _ = select_threshold([1, 1], [0.2, 0.2], ["U", "V"], [0.5, 0.4, 0.3], 0)
        self.assertEqual(tied["threshold"], 0.3)
        overconfident, _ = select_threshold([1, 1], [1, 1], ["U", "V"], [0, 1], 0)
        self.assertEqual(overconfident["threshold"], 0)
        self.assertEqual(overconfident["unknown_recall"], 0)

    def test_post_rejection_metrics_keep_all_known_and_unknown_samples(self):
        result = evaluate(["A", "B"], ["A", "B"], [0.9, 0.4], ["U", "V"], ["A", "B"],
                          [0.3, 0.8], 0.5, ["A", "B"])
        self.assertEqual(result["known_macro_f1_before_rejection"], 1)
        self.assertEqual(result["known_macro_f1_after_rejection"], 0.5)
        self.assertEqual(result["known_false_reject_rate"], 0.5)
        self.assertEqual(result["unknown_precision"], 0.5)
        self.assertEqual(result["unknown_recall"], 0.5)
        self.assertEqual(result["unknown_f1"], 0.5)
        self.assertEqual(result["system_macro_f1"], 0.5)
        self.assertEqual(result["system_confusion_matrix"], [[1, 0, 0], [0, 0, 1], [0, 1, 1]])
        self.assertEqual(result["known_rejection_by_class"]["B"]["false_reject_rate"], 1)
        for invalid in ([], [float("nan")], [1.1], [-0.1]):
            with self.assertRaises(ValueError):
                rejection_metrics(invalid, [0.3], ["U"], 0.5)

    def test_unknown_loader_only_allows_validation_group_and_excludes_test_classes(self):
        config = load_config(ROOT / "configs/rf-protocol-v1.json")
        config.update(known_classes=["A", "B"], unknown_validation_classes=["U", "V"], unknown_test_classes=["T", "W"])
        fields = SCHEMAS[config["feature_schema"]][0]
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            path = folder / "data/processed/16-09-24-protocol-features.csv"
            path.parent.mkdir(parents=True)
            (folder / "reports").mkdir()
            rows = [{"capture_id": "16-09-24", "mac": label, "device_label": label,
                     "window_start_utc": f"2016-09-23T14:0{minute}:00+00:00", "window_seconds": 60,
                     **dict.fromkeys(fields, 5)} for minute in range(3) for label in ("A", "B", "U", "V", "T", "W")]
            with path.open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            manifest = [{"capture": "16-09-24", "feature_schema": config["feature_schema"],
                         "features_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}]
            (folder / "reports/protocol-feature-validation.json").write_text(json.dumps(manifest))
            known = load_split(folder, config, "validation")
            unknown = load_split(folder, config, "validation", class_group="unknown_validation_classes", include_window_starts=True)
            self.assertEqual(unknown[0].shape, (2, 22))
            self.assertEqual(set(unknown[1]), {"U", "V"})
            self.assertFalse(known[2] & unknown[2])
            self.assertNotIn("window_starts_utc", known[3])
            self.assertEqual(unknown[3]["window_starts_utc"], ["2016-09-23T14:01:00+00:00"] * 2)
            for role, group in (("test", "known_classes"), ("test", "unknown_validation_classes"),
                                ("train", "unknown_validation_classes"), ("validation", "unknown_test_classes")):
                with self.assertRaises(ValueError):
                    load_split(folder, config, role, class_group=group)

    def test_runner_refuses_existing_results(self):
        run = runpy.run_path(str(ROOT / "scripts/evaluate-open-set.py"))["run"]
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "reports").mkdir()
            study = folder / "study.json"
            study.write_text(json.dumps({"experiment": "open-set-v1"}))
            report = folder / "reports/open-set-v1.json"
            report.write_text("preserve me")
            with self.assertRaises(FileExistsError):
                run(folder, study)
            self.assertEqual(report.read_text(), "preserve me")
