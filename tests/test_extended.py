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
