"""Cross-check committed results without loading any capture or model."""
import hashlib
import json
import unittest
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / "configs/final-test-v1.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def macro_f1(rows, *, observed_only=False):
    values = []
    for i, row in enumerate(rows):
        if observed_only and not sum(row):
            continue
        denominator = sum(row) + sum(other[i] for other in rows)
        values.append(2 * row[i] / denominator if denominator else 0)
    return sum(values) / len(values)


class TransferReportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / "reports/rejection-transfer-v1-selection.json"
        cls.early = read(path)
        cls.late = read(ROOT / "reports/rejection-transfer-v1-audit.json")
        cls.source = read(ROOT / "reports/extended-development-v1.json")
        cls.selection_hash = hashlib.sha256(path.read_bytes()).hexdigest()

    def test_locked_decision_and_original_control_populations(self):
        self.assertEqual(self.late["selection_sha256"], self.selection_hash)
        self.assertEqual(self.early["decision"], self.late["decision"])
        self.assertEqual(self.early["period_utc"][1], self.late["period_utc"][0])
        for family, model in self.source["models"].items():
            for variant, reference in model["validation"].items():
                name = f"{family}/{variant}"
                a, b = [part["results"][name]["fixed"] for part in (self.early, self.late)]
                for label, expected in reference["counts_by_true_label"].items():
                    actual = Counter(a["after_rejection"][label]) + Counter(b["after_rejection"][label])
                    self.assertEqual(dict(actual), expected["after_rejection"])
                for key in ("correct", "wrong", "rejected"):
                    count = sum(m["dense_echo"]["before"][key] for m in (a, b))
                    self.assertEqual(count, reference["dense_echo"][key if key == "rejected" else key + "_accepted"])

    def test_known_and_unknown_scores_from_counts(self):
        classes = self.source["known_classes"]
        reject = "__unknown__"
        for part in (self.early, self.late):
            self.assertFalse(part["independent_test"])
            for key, t in self.early["decision"]["thresholds"].items():
                row = part["results"][key]["tuned"]
                if t is None:
                    self.assertIsNone(row)
                    continue
                self.assertEqual(t, row["threshold"])
                counts = row["after_rejection"]
                self.assertEqual({k: sum(v.values()) for k, v in counts.items()}, part["support"])
                matrix = [[counts.get(k, {}).get(col, 0) for col in classes + [reject]] for k in classes]
                metrics = row["known"]["accepted"]
                self.assertAlmostEqual(macro_f1(matrix, observed_only=True), metrics["observed_macro_f1"])
                self.assertAlmostEqual(macro_f1(matrix), metrics["fixed_macro_f1"])
                fp = sum(r[-1] for r in matrix)
                rates = [r[-1] / sum(r) for r in matrix if sum(r)]
                self.assertAlmostEqual(row["false_reject_rate"], fp / sum(map(sum, matrix)))
                self.assertEqual(row["budget_passed"], max(rates) <= .05)
                unknown = [v for k, v in counts.items() if k not in classes]
                tp = sum(v.get(reject, 0) for v in unknown)
                support = sum(sum(v.values()) for v in unknown)
                recall = sum(v.get(reject, 0) / sum(v.values()) for v in unknown) / len(unknown)
                self.assertAlmostEqual(row["unknown"]["macro_recall"], recall)
                self.assertAlmostEqual(row["unknown"]["f1"], 2 * tp / (support + fp + tp))
                self.assertEqual(row["dense_echo"]["before"]["rejected"], row["dense_echo"]["after"]["rejected"])


class ExtendedReportTest(unittest.TestCase):
    def test_control_and_extended_validation_counts(self):
        report = read(ROOT / "reports/extended-development-v1.json")
        self.assertFalse(report["independent_test"])
        self.assertEqual(sum(report["training"].values()), 426543)
        self.assertEqual(sum(report["calibration"].values()), 26202)
        self.assertEqual(sum(report["validation"].values()), 222619)
        classes = report["known_classes"]
        for model in report["models"].values():
            for row in model["validation"].values():
                counts = row["counts_by_true_label"]
                matrix = [[counts.get(label, {}).get("before_rejection", {}).get(col, 0)
                           for col in classes] for label in classes]
                self.assertAlmostEqual(macro_f1(matrix), row["known"]["before_rejection"]["fixed_macro_f1"])
                fp = sum(counts[k]["after_rejection"].get("__unknown__", 0) for k in counts if k in classes)
                tp = sum(counts[k]["after_rejection"].get("__unknown__", 0) for k in counts if k not in classes)
                self.assertAlmostEqual(fp / sum(map(sum, matrix)), row["false_reject_rate"])
                self.assertAlmostEqual(2 * tp / (31077 + tp + fp), row["unknown"]["f1"])
                echo = row["dense_echo"]
                self.assertEqual(echo["correct_accepted"] + echo["wrong_accepted"] + echo["rejected"], 202)


class IoTrafficReportTest(unittest.TestCase):
    def test_monthly_populations_decisions_and_scores(self):
        path = ROOT / "configs/iotraffic-2017-v1.json"
        plan = read(path)
        report = read(ROOT / "reports/iotraffic-2017-v1.json")
        self.assertEqual(report["plan_sha256_lf"], hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest())
        self.assertEqual(list(report["models"]), plan["models"])
        classes = report["known_classes"]
        labels = plan["known"] | plan["reference_unknown"] | plan["new_unknown"]
        reject = "__unknown__"
        switch, motion = read(ROOT / "configs/belkin-history-v1.json")["pair"]
        for name, model in report["models"].items():
            self.assertEqual(list(model["months"]), ["2017-01", "2017-02"])
            for month, m in model["months"].items():
                with self.subTest(model=name, month=month):
                    rows = m["counts_by_true_label"]
                    for device, label in labels.items():
                        stats = report["devices"][device]["months"][month]
                        for phase in m["known"]:
                            self.assertEqual(sum(rows[label][phase].values()), stats["kept"])
                        base, revised = rows[label]["after_rejection"], rows[label]["with_history"]
                        for col in [*classes, reject]:
                            if col not in (switch, motion):
                                self.assertEqual(base.get(col, 0), revised.get(col, 0))
                    for phase, metrics in m["known"].items():
                        matrix = [[rows.get(label, {}).get(phase, {}).get(col, 0) for col in [*classes, reject]]
                                  for label in classes]
                        self.assertAlmostEqual(macro_f1(matrix), metrics["fixed_macro_f1"])
                        self.assertAlmostEqual(macro_f1(matrix, observed_only=True), metrics["observed_macro_f1"])
                        a, b = classes.index(switch), classes.index(motion)
                        swaps = matrix[a][b] + matrix[b][a] if sum(matrix[a]) and sum(matrix[b]) else None
                        self.assertEqual(metrics["pair_swaps"], swaps)
                    self.assertEqual(rows["Canary Camera"]["after_rejection"], {})
                    self.assertEqual(rows["Awair Air Quality"]["after_rejection"], {})
                    known = [rows[label]["after_rejection"] for label in plan["known"].values()]
                    fp = sum(row.get(reject, 0) for row in known)
                    self.assertAlmostEqual(m["false_reject_rate"], fp / sum(sum(r.values()) for r in known))
                    for group, metrics in m["unknown"].items():
                        names = set(rows) - set(classes) if group == "all" else plan[group].values()
                        unknown = [rows[label]["after_rejection"] for label in names]
                        tp = sum(row.get(reject, 0) for row in unknown)
                        n = sum(sum(row.values()) for row in unknown)
                        self.assertEqual((metrics["tp"], metrics["fp"], metrics["fn"]), (tp, fp, n - tp))
                        self.assertAlmostEqual(metrics["precision"], tp / (tp + fp))
                        self.assertAlmostEqual(metrics["recall"], tp / n)
                        self.assertAlmostEqual(metrics["f1"], 2 * tp / (n + tp + fp))


class ThirteenDayReportTest(unittest.TestCase):
    def test_development_only_and_verified_manifest_counts(self):
        plan = read(ROOT / "configs/thirteen-day-v1.json")
        result = read(ROOT / "reports/thirteen-day-v1.json")
        self.assertFalse(result["test_evaluated"])
        self.assertFalse(result["frozen_for_final_test"])
        days = [*plan["train"], plan["known_calibration"], plan["validation"]]
        self.assertEqual(list(result["data"]), days)
        self.assertFalse(set(days).intersection(plan["excluded"] + plan["reserved_test"]))
        for day, data in result["data"].items():
            name = "protocol-feature-validation" if day == "16-09-23" else f"thirteen-day-v1-{day}-features"
            manifest = ROOT / f"reports/{name}.json"
            contents = manifest.read_bytes()
            if day == "16-09-23":
                # The 13-day report hashed the original Windows export before Git normalized it.
                contents = contents.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            self.assertEqual(hashlib.sha256(contents).hexdigest(), data["manifest_sha256"])
            kept = sum(sum(counts.values()) for counts in data["counts"].values())
            self.assertEqual(kept + sum(data["discarded"].values()), data["feature_rows"])
        self.assertEqual([c["training_days"] for c in result["candidates"]], [1, 1, 13, 13])
        for candidate in result["candidates"]:
            active = plan["train"][:candidate["training_days"]]
            self.assertEqual(candidate["training_rows"],
                             sum(sum(result["data"][d]["counts"]["known"].values()) for d in active))

    def test_fixed_and_observed_f1_and_unknown_metrics(self):
        result = read(ROOT / "reports/thirteen-day-v1.json")
        for row in result["candidates"]:
            self.assertEqual(row["audit"]["threshold"], row["selection"]["threshold"])
            self.assertEqual(row["audit_fixed"]["threshold"], 0.5)
            for split in ("selection", "audit", "audit_fixed"):
                with self.subTest(model=row["id"], split=split):
                    m = row[split]
                    before = m["known_confusion_matrix_before_rejection"]
                    system = m["system_confusion_matrix"]
                    self.assertEqual(list(map(sum, before)), list(map(sum, system[:-1])))
                    self.assertEqual(sum(not sum(r) for r in before), 1)
                    for stage, matrix in (("before", before), ("after", system[:-1])):
                        self.assertAlmostEqual(macro_f1(matrix), m[f"known_macro_f1_{stage}_rejection"])
                        self.assertAlmostEqual(macro_f1(matrix, observed_only=True), m[f"observed_macro_f1_{stage}"])
                    tp, fn = system[-1][-1], sum(system[-1][:-1])
                    fp = sum(r[-1] for r in system[:-1])
                    self.assertAlmostEqual(fp / sum(map(sum, before)), m["known_false_reject_rate"])
                    self.assertAlmostEqual(tp / (tp + fp) if tp + fp else 0, m["unknown_precision"])
                    self.assertAlmostEqual(tp / (tp + fn), m["unknown_recall"])
                    self.assertAlmostEqual(2 * tp / (2 * tp + fp + fn), m["unknown_f1"])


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
