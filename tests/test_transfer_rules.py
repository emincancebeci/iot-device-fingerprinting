import sys
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from belkin_history import smooth
from evaluate_transfer import choose_candidate, score_rule
from transfer_rules import ECHO, UNKNOWN_LABEL, choose_threshold, echo_history, gate


PLAN = {"grid_denominator": 100, "control_threshold": 0.5,
        "max_false_reject_global_and_per_observed_class": 0.05}


class TransferRulesTest(unittest.TestCase):
    def test_small_population_keeps_unknowns_out_of_known_f1(self):
        columns = [ECHO, "motion", "switch"]
        rule = {"pair": ["motion", "switch"], "window_seconds": 60, "history_including_current": 5}
        echo = {"previous_consecutive_minutes": 5, "minimum_accepted_echo_votes": 4, "packets_gt": 217}
        raw = np.array([[1., 0, 0]] * 5 + [[0, .7, .3], [.34, .33, .33]])
        values = {ECHO: raw, "HP": raw}
        keys = [(0, datetime(2016, 11, 18, tzinfo=UTC) + timedelta(minutes=i)) for i in range(7)]
        batches = {k: (np.full((7, 1), 218), np.arange(7), keys) for k in values}
        groups = {k: gate(v, columns) for k, v in values.items()}
        row = score_rule(batches, values, columns, groups, .5, dict(PLAN, echo_check=echo), rule)
        self.assertEqual(row["false_reject_rate"], 1 / 7)
        self.assertFalse(row["budget_passed"])
        self.assertEqual(row["unknown"]["f1"], 2 / 9)
        self.assertEqual(row["known"]["accepted"]["observed_macro_f1"], 10 / 12)
        self.assertEqual(row["known"]["both"]["observed_macro_f1"], 12 / 13)
        self.assertEqual(row["echo_rule"], {"corrected": 1, "lost_correct": 0, "unknown_relabelled": 1})

    def test_rank_is_determined_by_plan_order_after_ties(self):
        plan = {"families": ["rf"], "variants": ["a", "b"], "pair_variants": []}
        row = {"threshold": .5, "budget_passed": True, "unknown": {"macro_recall": .8},
               "known": {"accepted": {"observed_macro_f1": .9}}, "false_reject_rate": .04}
        results = {"rf/b": {"tuned": row}, "rf/a": {"tuned": row}}
        self.assertEqual(choose_candidate(results, plan)["winner"], "rf/a")
        results["rf/b"]["tuned"] = dict(row, false_reject_rate=.03)
        self.assertEqual(choose_candidate(results, plan)["winner"], "rf/b")

    def test_strict_boundary_class_budget_and_first_optimum(self):
        def group(scores):
            return np.array(scores), np.ones(len(scores), dtype=bool)

        groups = {"A": group([.3, .52] + [.95] * 18), "B": group([.85] * 100),
                  "HP": group([.51, .52]), "Plug": group([.31])}
        self.assertEqual(choose_threshold(groups, ["A", "B"], PLAN), .52)
        groups["HP"] = group([.4])
        self.assertEqual(choose_threshold(groups, ["A", "B"], PLAN), .41)
        groups["A"] = (np.array([.4]), np.array([False]))
        self.assertIsNone(choose_threshold(groups, ["A", "B"], PLAN))

    def test_auxiliary_gate_does_not_set_the_class_or_change_non_pair_scores(self):
        columns = ["other", "motion", "switch"]
        rule = {"pair": ["switch", "motion"], "window_seconds": 60, "history_including_current": 5}
        values = np.array([[0, .8, .2], [0, .7, .3], [.6, .3, .1]])
        scores, mask = gate(values, columns, rule["pair"], np.array([.4, .7, .1]))
        np.testing.assert_array_equal(scores, [.4, .7, .6])
        keys = [(0, datetime(2016, 11, 18, tzinfo=UTC) + timedelta(minutes=i)) for i in range(3)]
        base, revised = smooth(values, columns, keys, np.where(mask, .7, .5), rule, rejection_scores=scores)
        self.assertEqual(base.tolist(), [UNKNOWN_LABEL, "motion", "other"])
        np.testing.assert_array_equal(base, revised)

    def test_echo_never_uses_future_or_corrected_votes_or_overrides_rejection(self):
        rule = {"previous_consecutive_minutes": 5, "minimum_accepted_echo_votes": 4, "packets_gt": 217}
        raw = np.array([ECHO] * 4 + ["other"] * 3)
        def apply(minutes, packets, labels):
            return echo_history(np.array(minutes), np.array(packets), labels, labels, rule)

        result = apply(range(7), [218] * 7, raw)
        self.assertEqual(result.tolist(), [ECHO] * 4 + ["other", ECHO, "other"])
        self.assertEqual(apply([0, 1, 2, 3, 4, 6, 7], [218] * 7, raw)[5], "other")
        self.assertEqual(apply(range(7), [217] * 7, raw)[5], "other")
        raw[5] = UNKNOWN_LABEL
        self.assertEqual(apply(range(7), [218] * 7, raw)[5], UNKNOWN_LABEL)
