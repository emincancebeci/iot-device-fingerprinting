import hashlib
import json
import sys
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from belkin_history import smooth


class BelkinHistoryTest(unittest.TestCase):
    def apply(self, rows):
        start = datetime(2016, 10, 10, 13, tzinfo=UTC)
        keys = [(device, start + timedelta(minutes=minute)) for device, minute, _ in rows]
        values = [probabilities for _, _, probabilities in rows]
        plan = {"pair": ["B", "A"], "window_seconds": 60, "history_including_current": 5}
        return smooth(values, ["A", "C", "B"], keys, 0.5, plan)

    def test_causal_order_and_distinct_devices(self):
        rows = [(1, 1, [0.4, 0, 0.6]), (2, 0, [0, 0, 1]), (1, 0, [0.8, 0, 0.2])]
        raw, changed = self.apply(rows)
        self.assertEqual(raw.tolist(), ["B", "B", "A"])
        self.assertEqual(changed.tolist(), ["A", "B", "A"])
        _, extended = self.apply(rows + [(1, 2, [0, 0, 1])])
        np.testing.assert_array_equal(extended[:3], changed)
        with self.assertRaises(ValueError):
            self.apply(rows + rows[:1])

    def test_gap_rejection_or_third_label_resets_history(self):
        for middle, expected in [([0.35, 0.3, 0.35], "__unknown__"), ([0, 1, 0], "C")]:
            rows = [(1, 0, [1, 0, 0]), (1, 1, middle), (1, 2, [0.3, 0.2, 0.5]), (1, 4, [0.51, 0, 0.49])]
            self.assertEqual(self.apply(rows)[1].tolist(), ["A", expected, "B", "A"])

    def test_five_including_current_and_tie_keeps_current(self):
        rows = [(1, 0, [1, 0, 0])] + [(1, i, [0.45, 0, 0.55]) for i in range(1, 6)]
        self.assertEqual(self.apply(rows)[1].tolist(), ["A"] * 5 + ["B"])
        self.assertEqual(self.apply([(1, 0, [1, 0, 0]), (1, 1, [0, 0, 1])])[1].tolist(), ["A", "B"])

    def test_saved_baselines_swaps_and_rejections(self):
        study = json.loads((ROOT / "reports/belkin-history-v1.json").read_text(encoding="utf-8"))
        original = (ROOT / "reports/thirteen-day-v1.json").read_bytes()
        self.assertEqual(hashlib.sha256(original).hexdigest(), study["source_sha256"])
        sources = {candidate["id"]: candidate for candidate in json.loads(original)["candidates"]}
        self.assertEqual(study["plan"]["validation_capture"], "16-10-11")
        self.assertFalse(study["plan"]["test_evaluated"])
        pair = [study["labels"].index(label) for label in study["plan"]["pair"]]
        for model, results in study["models"].items():
            for split in ("selection", "audit"):
                row = results[split]
                before = row["before"]["system_confusion_matrix"]
                after = row["after"]["system_confusion_matrix"]
                self.assertEqual(before, sources[model][split]["system_confusion_matrix"])
                self.assertEqual(row["changed"], row["corrected"] + row["lost_correct"]
                                 + row["changed_outside_true_pair"])
                self.assertEqual(row["before"]["accepted_pair_swaps"] - row["after"]["accepted_pair_swaps"],
                                 row["corrected"] - row["lost_correct"])
                for a, b in zip(before, after, strict=True):
                    self.assertEqual(sum(a), sum(b))
                    for i in range(len(a)):
                        if i not in pair:
                            self.assertEqual(a[i], b[i])
