"""Cross-check committed results without loading any capture or model."""
import hashlib
import json
import unittest
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / "configs/final-test-v1.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def macro_f1(rows):
    return sum(2 * row[i] / (sum(row) + sum(other[i] for other in rows))
               for i, row in enumerate(rows)) / len(rows)


class EvaluationReportsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.decision = read(FREEZE)
        cls.final = read(ROOT / "reports/final-test-v1.json")
        cls.later = read(ROOT / "reports/temporal-check-v1.json")
        cls.days = {cls.final["capture"]: cls.final, **cls.later["days"]}

    def test_same_decision_disjoint_days_and_verified_totals(self):
        for report in (self.final, self.later):
            for key in ("model_sha256", "feature_schema", "temperature", "probability_column_labels"):
                self.assertEqual(report[key], self.decision[key])
            self.assertEqual(report["freeze_sha256_lf"], hashlib.sha256(FREEZE.read_bytes()).hexdigest())
        self.assertEqual(list(self.days), ["16-09-25", "16-09-26", "16-09-27"])
        previous = None
        for day, result in self.days.items():
            with self.subTest(day=day):
                name = "final-test-v1" if day == "16-09-25" else f"temporal-check-v1-{day}"
                manifest = ROOT / f"reports/{name}-features.json"
                self.assertEqual(hashlib.sha256(manifest.read_bytes()).hexdigest(), result["manifest_sha256"])
                info, data = read(manifest), result["data"]
                self.assertEqual(info["capture"], day)
                self.assertEqual(info["device_list_sha256"], self.decision["device_list_sha256"])
                total = sum(data["class_counts"].values()) + sum(data["discarded"].values())
                self.assertEqual(total, info["feature_rows"])
                start = datetime.fromisoformat(data["first_window_utc"])
                if previous is not None:
                    self.assertEqual(start, previous + timedelta(minutes=1))
                previous = datetime.fromisoformat(data["last_window_utc"])
                self.assertEqual(previous - start, timedelta(minutes=1439))

    def test_scores_from_integer_confusion_counts(self):
        labels = self.decision["data"]["known_classes"]
        other = self.decision["data"]["unknown_test_classes"]
        for day, result in self.days.items():
            with self.subTest(day=day):
                metrics = result["metrics"]
                counts = result["data"]["class_counts"]
                self.assertEqual(metrics["threshold"], self.decision["threshold"])
                self.assertEqual(metrics["known_confusion_labels_before_rejection"], labels)
                self.assertEqual(metrics["system_confusion_labels"], labels + [self.decision["unknown_label"]])
                before = metrics["known_confusion_matrix_before_rejection"]
                system = metrics["system_confusion_matrix"]
                support = [counts[label] for label in labels]
                self.assertEqual(list(map(sum, before)), support)
                self.assertEqual(list(map(sum, system)), support + [sum(counts[label] for label in other)])
                tp = system[-1][-1]
                fp = sum(row[-1] for row in system[:-1])
                fn = sum(system[-1][:-1])
                self.assertEqual(metrics["known_false_rejections"], fp)
                self.assertAlmostEqual(metrics["known_false_reject_rate"], fp / sum(support))
                self.assertAlmostEqual(metrics["unknown_precision"], tp / (tp + fp))
                self.assertAlmostEqual(metrics["unknown_recall"], tp / (tp + fn))
                self.assertAlmostEqual(metrics["unknown_f1"], 2 * tp / (2 * tp + fp + fn))
                self.assertAlmostEqual(metrics["known_macro_f1_before_rejection"], macro_f1(before))
                self.assertAlmostEqual(metrics["known_macro_f1_after_rejection"], macro_f1(system[:-1]))
                self.assertAlmostEqual(metrics["system_macro_f1"], macro_f1(system))
                failed = [label for label, row in zip(labels, system[:-1], strict=True)
                          if row[-1] / sum(row) > 0.05]
                self.assertCountEqual(result["budgets"]["failed_classes"], failed)
                self.assertEqual(result["budgets"]["global_passed"], fp / sum(support) <= 0.05)
