import sys
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import thirteen_data as data


class ThirteenDataTest(unittest.TestCase):
    def setUp(self):
        self.plan = data.load_plan()
        self.config = data.sources(self.plan)[0]
        self.start = datetime(2016, 10, 10, 13, tzinfo=UTC)

    def rows(self, day):
        labels = sum((self.config[key] for key in
                      ("known_classes", "unknown_validation_classes", "unknown_test_classes")), [])
        return [dict(capture_id=day, mac=label, device_label=label, window_seconds=60,
                     window_start_utc=(self.start + timedelta(minutes=i)).isoformat(),
                     **dict.fromkeys(self.config["features"], 5 if i != 2 else 4))
                for label in labels for i in range(6)]

    def test_reserved_days_fail_before_opening_a_table(self):
        self.assertEqual(len(set(self.plan["train"])), 13)
        for day in self.plan["excluded"] + self.plan["reserved_test"] + ["16-10-13"]:
            with self.assertRaises(ValueError):
                data.verified_rows(day, self.plan, self.config)

    def test_known_training_and_calibration_exclude_both_unknown_groups(self):
        for day in [*self.plan["train"], self.plan["known_calibration"]]:
            groups, summary, _ = data.partition(self.rows(day), day, self.config, self.start)
            matrix, labels = groups["known"]
            self.assertEqual(matrix.shape, (24, 22))
            self.assertEqual(set(labels), set(self.config["known_classes"]))
            self.assertEqual(summary["discarded"], {"boundary": 16, "low_packet_count": 8, "outside_classes": 24})

    def test_midpoint_belongs_to_audit_and_only_validation_unknowns_enter(self):
        day = self.plan["validation"]
        groups, summary, end = data.partition(self.rows(day), day, self.config, self.start)
        self.assertEqual(end, self.start + timedelta(minutes=6))
        self.assertEqual(summary["cutoff_utc"], (self.start + timedelta(minutes=3)).isoformat())
        self.assertEqual(groups["selection"][0].shape, (10, 22))
        self.assertEqual(groups["audit"][0].shape, (20, 22))
        for _, labels in groups.values():
            self.assertEqual(set(labels), set(self.config["known_classes"] + self.config["unknown_validation_classes"]))

    def test_only_the_shared_dropped_minute_may_overlap(self):
        day = self.plan["validation"]
        rows = self.rows(day)
        _, info, _ = data.partition(rows, day, self.config, self.start + timedelta(minutes=1))
        self.assertTrue(info["shared_boundary_minute"])
        with self.assertRaises(ValueError):
            data.partition(rows, day, self.config, self.start + timedelta(minutes=2))

    def test_absences_reported_without_substituting_test_classes(self):
        day = self.plan["validation"]
        absent = ["TP-Link Smart plug", "Withings Smart Baby Monitor"]
        rows = [row for row in self.rows(day) if row["device_label"] not in absent]
        groups, info, _ = data.partition(rows, day, self.config, self.start)
        self.assertEqual(info["missing_classes"]["audit"], absent)
        self.assertEqual(len(set(groups["audit"][1])), 8)
        early_day = "16-10-06"
        with self.assertRaises(ValueError):
            data.partition([dict(row, capture_id=early_day) for row in rows], early_day, self.config, self.start)

    def test_duplicate_missing_class_and_invalid_feature_fail(self):
        day = self.plan["validation"]
        rows = self.rows(day)
        bad = dict(rows[1], mean_packet_bytes="nan")
        for broken in (rows + rows[:1], rows[6:], [rows[0], bad, *rows[2:]], [dict(rows[0], capture_id="16-10-12"), *rows[1:]]):
            with self.assertRaises(ValueError):
                data.partition(broken, day, self.config, self.start)
