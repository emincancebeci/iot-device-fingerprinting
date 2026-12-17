import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from scapy.layers.l2 import Ether
from scapy.utils import wrpcap

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import prepare_extended as prep
import extended_data as extended
import train_extended as experiment


class DevelopmentTablesTest(unittest.TestCase):
    def test_roles_and_held_out_months(self):
        plan = extended.read_json(extended.PLAN)
        for day, role in [("2016-10-15", 0), ("2016-11-13", 0), ("2016-11-14", 1),
                          ("2016-11-17", 1), ("2016-11-18", 2), ("2016-12-31", 2)]:
            self.assertEqual(extended.role_for(day, plan), extended.ROLES[role])
        for day in ["2016-09-25", "2016-10-12", "2016-10-14", "2017-01-01", "2017-03-01"]:
            with self.assertRaises(ValueError):
                extended.role_for(day, plan)

    def test_unknown_rows_only_load_in_validation(self):
        plan = extended.read_json(extended.PLAN)
        split = {"known": {"Device": "Known"}, "reference_unknown": {"Printer": "Unknown"}}
        records = {name: {"label": label, "days": dict.fromkeys(["2016-10-15", "2016-11-14", "2016-11-18"])}
                   for name, label in {"Device": "Known", "Printer": "Unknown"}.items()}
        old = {"sources": [{"known_classes": ["Known"]}]}
        with patch.object(extended, "original_training", return_value=[]), \
                patch.object(extended, "table", return_value=(np.ones((1, 22)), np.array([0]))) as table:
            train, cal, valid = extended.load_batches(plan, split, records, old)
        self.assertEqual(table.call_count, 4)
        self.assertEqual(train[1].tolist(), ["Known"])
        self.assertEqual(cal[1].tolist(), ["Known"])
        self.assertEqual(set(valid), {"Device", "Printer"})

    def test_both_model_formats_and_unknown_calibration_guard(self):
        plan = extended.read_json(extended.PLAN)
        configs = extended.read_json(prep.ROOT / "reports/thirteen-day-v1.json")["sources"]
        labels = np.repeat(configs[0]["known_classes"], 4)
        x = np.random.default_rng(42).normal(size=(len(labels), 22))
        with TemporaryDirectory() as tmp:
            for family, config in zip(plan["models"], configs, strict=True):
                config[config.get("model_type", "random_forest")]["n_estimators"] = 2
                info = experiment.train(Path(tmp), family, plan, config, (x, labels), (x, labels), {})
                bundle = experiment.joblib.load(Path(tmp) / Path(info["model_path"]).name)
                self.assertEqual(set(info["probability_column_labels"]), set(labels))
                self.assertEqual(bundle["threshold"], 0.5)
                with self.assertRaises(ValueError):
                    experiment.calibrate(bundle, (x, np.repeat("HP Printer", len(x))))

    def test_cutoffs_daily_boundaries_and_two_directions(self):
        plan = prep.load_plan()
        start, end = prep.bounds(plan)
        self.assertEqual(end - start, 78 * 86400)
        with self.assertRaises(ValueError):
            prep.bounds(dict(plan, development_reserved_utc=["2016-10-12", "2017-01-01"]))
        a, b = "02:00:00:00:00:01", "02:00:00:00:00:02"
        frames = []
        for day in [start, end - 86400]:
            for offset in [0, 60, 61, 62, 63, 64, 120, 180]:
                p = Ether(src=a, dst=b) if offset % 2 else Ether(src=b, dst=a)
                p.time = day + offset
                frames.append(p)
        for stamp in [start - 1, end]:
            p = Ether(src=a, dst=b)
            p.time = stamp
            frames.append(p)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.pcap"
            wrpcap(str(path), frames)
            windows = prep.aggregate_ranges(path, bytes.fromhex(a.replace(":", "")), {"dev": (start, end)})
            days = prep.export_days(windows["dev"], "sample", path.parent, plan)
            self.assertEqual(list(days), ["2016-10-15", "2016-12-31"])
            for record in days.values():
                keys = ["packets", "boundary", "low_count", "kept", "sent", "received"]
                self.assertEqual([record[k] for k in keys], [8, 2, 1, 1, 2, 3])
