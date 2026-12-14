import json
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rehearse_evaluation as rehearsal


class RehearsalTest(unittest.TestCase):
    def test_pinned_proposal_matches_reports_and_rejects_drift_before_model_load(self):
        plan, decision, _, audit = rehearsal.load_plan()
        self.assertFalse(decision["audit_budgets_passed"])
        self.assertEqual(audit["known_rejection_by_class"]["Amazon Echo"]["false_rejections"], 222)
        for change in ({"threshold": 0.49}, {"frozen_for_final_test": True},
                       {"evidence_sha256_lf": dict.fromkeys(plan["evidence_sha256_lf"], "bad")}):
            with self.subTest(change=change), patch.object(Path, "read_text", return_value=json.dumps(plan | change)):
                with self.assertRaises(ValueError):
                    rehearsal.load_plan()

    def test_reserved_path_is_blocked(self):
        rehearsal.block_test("open", ("16-09-24-protocol-features.csv",))
        for path in ("16-09-25-protocol-features.csv", b"data/raw/16-09-25/sample.pcap"):
            with self.assertRaises(PermissionError):
                rehearsal.block_test("open", (path,))

    def test_temperature_and_model_column_order(self):
        model = Mock(classes_=np.array(["B", "A"]))
        model.predict_proba.return_value = [[0.8, 0.2]]
        bundle = {"model": model, "label_encoder": None, "config": {"known_classes": ["A", "B"]}}
        decision = {"temperature": 2, "probability_column_labels": ["B", "A"]}
        labels, scores = rehearsal.score(bundle, decision, np.zeros((1, 22)))
        self.assertEqual(labels.tolist(), ["B"])
        self.assertAlmostEqual(scores[0], 2 / 3)
        decision["probability_column_labels"].reverse()
        with self.assertRaisesRegex(ValueError, "column order"):
            rehearsal.score(bundle, decision, np.zeros((1, 22)))

    def test_latency_excludes_warmup_and_times_single_rows(self):
        model = Mock()
        matrix = np.arange(66).reshape(3, 22)
        with patch.object(rehearsal, "perf_counter_ns", side_effect=[0, 1_000_000, 9_000_000, 12_000_000]):
            result = rehearsal.model_latency(model, matrix, warmup=1, samples=2, seed=42)
        rows = [call.args[0] for call in model.predict_proba.call_args_list]
        self.assertEqual([row.shape for row in rows], [(1, 22)] * 3)
        self.assertEqual(sorted(row[0, 0] for row in rows), [0, 22, 44])
        self.assertEqual(result["median_ms"], 2)
        self.assertAlmostEqual(result["p95_ms"], 2.9)
        self.assertEqual(result["max_ms"], 3)
