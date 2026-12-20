import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import numpy as np
from sklearn.metrics import f1_score, precision_recall_fscore_support

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import evaluate_yourthings as study
from open_set import UNKNOWN_LABEL as REJECT
from transfer_rules import ECHO


class YourThingsEvaluationTest(unittest.TestCase):
    def setUp(self):
        self.plan, self.paired, _ = study.data.inputs()
        switch, motion = self.paired["belkin_history"]["pair"]
        plug, = self.plan["unknown_proxies"].values()
        self.labels = {ECHO: np.array([ECHO, REJECT]), switch: np.array([switch, motion]),
                       motion: np.array([motion, motion]), plug: np.array([REJECT, REJECT, switch])}
        self.raw = {k: np.repeat(k, len(v)) for k, v in self.labels.items()}
        self.raw[plug] = np.repeat(switch, 3)
        self.batches = {k: (np.full((len(v), 22), 217), np.arange(len(v))) for k, v in self.labels.items()}
        self.batches[ECHO][0][1, 0] = 218

    def test_counts_use_known_rows_only_for_f1_and_all_rows_for_unknown(self):
        result = study.summarize(self.raw, self.labels, self.batches, self.paired)
        self.assertEqual(result["before"]["observed_macro_f1"], 1)
        self.assertAlmostEqual(result["after"]["observed_macro_f1"], 32 / 45)
        self.assertEqual(result["after"]["pair_swaps"], 1)
        self.assertEqual(result["false_reject_rate"], 1 / 6)
        self.assertFalse(result["observed_budget_passed"])
        self.assertEqual(result["dense_echo"], {"support": 1, "correct": 0, "wrong": 0, "rejected": 1})
        unknown = result["unknown"]
        self.assertEqual([unknown[k] for k in ("tp", "fp", "fn")], [2, 1, 1])
        self.assertEqual(unknown["f1"], 2 / 3)

    def test_disagreeing_gate_or_changed_history_rejection_stops_comparison(self):
        rf = Mock(models={"belkin_gate": {}})
        accepted = np.array([ECHO, ECHO])
        for after in (accepted, self.labels[ECHO]):
            rf.predict.return_value = ({"before_rejection": accepted, "control": accepted,
                                        "after_rejection": after, "with_history": accepted},
                                       np.array([False, True]))
            with patch.object(study, "score", return_value=(accepted, np.array([.5, .49]))):
                with self.assertRaisesRegex(ValueError, "gate or history"):
                    study.compare(self.batches, self.plan, self.paired, rf, {}, {})

    def test_existing_result_never_opens_tables_or_models(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "result.json"
            path.write_bytes(b"preserve")
            with patch.object(study, "OUTPUT", path), self.assertRaises(FileExistsError):
                study.run()
            self.assertEqual(path.read_bytes(), b"preserve")

    def test_published_counts_reproduce_metrics_without_private_data(self):
        report = json.loads(study.OUTPUT.read_bytes())
        self.assertFalse(report["independent_test"] or report["panel_changed"])
        self.assertEqual(report["receipt_sha256_lf"], study.RECEIPT_SHA)
        receipt = study.checked_json(study.data.RECEIPT, study.RECEIPT_SHA)
        self.assertEqual(receipt["plan_sha256_lf"], study.data.PLAN_SHA)
        known = list(self.plan["known_proxies"].values())
        plug, = self.plan["unknown_proxies"].values()
        switch, motion = self.paired["belkin_history"]["pair"]
        for arm in self.plan["arms"]:
            row = report["results"][arm]
            counts = row["accepted_or_rejected"]
            self.assertEqual({k: sum(v.values()) for k, v in counts.items()}, report["support"])
            labels, predictions = zip(*[(k, p) for k in known for p, n in counts[k].items() for _ in range(n)])
            self.assertEqual(len(labels), 4021)
            self.assertEqual(sum(counts[plug].values()), 447)
            f1 = f1_score(labels, predictions, average="macro", labels=known, zero_division=0)
            self.assertAlmostEqual(f1, row["after"]["observed_macro_f1"])
            swaps = counts[switch].get(motion, 0) + counts[motion].get(switch, 0)
            self.assertEqual(swaps, row["after"]["pair_swaps"])
            self.assertEqual(predictions.count(REJECT) / len(labels), row["false_reject_rate"])
            truth = [False] * len(labels) + [True] * 447
            rejected = [p == REJECT for p in predictions]
            rejected.extend(p == REJECT for p, n in counts[plug].items() for _ in range(n))
            metrics = precision_recall_fscore_support(truth, rejected, average="binary", zero_division=0)
            for key, value in zip(("precision", "recall", "f1"), metrics[:3], strict=True):
                self.assertAlmostEqual(row["unknown"][key], value)
