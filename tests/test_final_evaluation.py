import csv
import json
import sys
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import final_data as files
import final_evaluation as evaluation


START = datetime(2016, 9, 24, 14, tzinfo=UTC)


def row(decision, label, minute, packets):
    return {"capture_id": files.DAY, "mac": label, "device_label": label,
            "window_start_utc": (START + timedelta(minutes=minute)).isoformat(), "window_seconds": 60,
            **dict.fromkeys(decision["features"], 0), "packet_count": packets}


class SyntheticRF:
    n_jobs = 1

    def __init__(self, columns):
        self.classes_ = np.array(columns)

    def predict_proba(self, matrix):
        return np.array([np.full(8, 1 / 8) if count in (5, 13) else np.eye(8)[(int(count) - 5) % 8]
                         for count in matrix[:, 0]])


class FinalEvaluationTest(unittest.TestCase):
    def test_fixed_groups_boundaries_and_csv_order(self):
        decision = files.frozen_decision()
        data = decision["data"]
        labels = data["known_classes"][::-1] + data["unknown_test_classes"]
        rows = [row(decision, name, 1, 5 + i) for i, name in enumerate(labels)]
        rows += [row(decision, labels[0], i, count) for i, count in [(0, 9), (2, 4), (3, 5)]]
        rows += [row(decision, name, 1, 8) for name in data["unknown_validation_classes"]]
        known, unknown, summary = evaluation.select_windows(rows, decision, START)
        self.assertEqual(known[0].shape, (8, 22))
        self.assertEqual(known[1].tolist(), labels[:8])
        self.assertEqual(unknown[1].tolist(), labels[8:])
        self.assertEqual(summary["discarded"], {"boundary": 2, "low_packet_count": 1, "outside_test_classes": 2})
        for bad in (rows[1:], rows + [rows[0]], rows + [row(decision, "extra", -1, 5)],
                    [dict(rows[0], capture_id="16-09-24"), *rows[1:]]):
            with self.assertRaises(ValueError):
                evaluation.select_windows(bad, decision, START)

    def test_one_shot_report_counts_false_rejection_and_false_acceptance(self):
        decision = files.frozen_decision()
        _, saved, report, _ = evaluation.load_plan()
        columns = decision["probability_column_labels"]
        bundle = {"model": SyntheticRF(columns), "label_encoder": None, "study": report["study"],
                  "config": decision["data"], "versions": {}}
        labels = columns + decision["data"]["unknown_test_classes"]
        rows = [row(decision, label, minute, 5 + i) for minute in range(23) for i, label in enumerate(labels)]
        with TemporaryDirectory() as directory:
            raw, features, manifest, result = [Path(directory) / name for name in
                                              ("input", "features.csv", "manifest.json", "result.json")]
            raw.write_bytes(b"fixture")
            with features.open("w", newline="") as output:
                writer = csv.DictWriter(output, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            entry = {"capture": files.DAY, "feature_schema": decision["feature_schema"], "feature_rows": len(rows),
                     "freeze_sha256_lf": files.FREEZE_SHA256_LF, "baseline_columns_identical": True,
                     "device_list_sha256": decision["device_list_sha256"], "raw_sha256": files.digest(raw),
                     "features_sha256": files.digest(features), "pcap_to_csv_seconds": 5}
            with (patch.multiple(files, RAW=raw, FEATURES=features, MANIFEST=manifest, RESULT=result),
                  patch.object(files, "revision", return_value="synthetic"),
                  patch.object(evaluation.runpy, "run_path", return_value={"load_candidate": lambda: (saved, bundle)})):
                manifest.write_text(json.dumps(entry | {"features_sha256": "wrong"}))
                with self.assertRaisesRegex(ValueError, "provenance"):
                    evaluation.run()
                self.assertFalse(result.exists())
                manifest.write_text(json.dumps(entry))
                evaluation.run()
                actual = files.read_json(result)
                self.assertEqual(actual["metrics"]["known_macro_f1_before_rejection"], 1)
                self.assertEqual(actual["metrics"]["known_macro_f1_after_rejection"], 7 / 8)
                self.assertEqual(actual["metrics"]["unknown_true_positives"], 21)
                self.assertEqual(actual["metrics"]["known_false_rejections"], 21)
                self.assertEqual(actual["metrics"]["unknown_false_negatives"], 21)
                self.assertEqual(actual["metrics"]["unknown_f1"], 0.5)
                self.assertEqual(actual["budgets"]["failed_classes"], [columns[0]])
                self.assertFalse(actual["budgets"]["global_passed"])
                self.assertEqual(actual["model_latency"]["samples"], 200)
                with self.assertRaises(FileExistsError):
                    evaluation.run()
                self.assertEqual(files.read_json(result), actual)
