import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scapy.layers.l2 import Ether
from scapy.utils import wrpcap

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import prepare_extended as prep


class DevelopmentTablesTest(unittest.TestCase):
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
