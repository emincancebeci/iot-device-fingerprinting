import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import numpy as np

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
