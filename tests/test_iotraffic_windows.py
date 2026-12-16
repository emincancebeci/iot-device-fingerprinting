import csv
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scapy.layers.inet import IP, TCP, UDP
from scapy.layers.l2 import Ether
from scapy.utils import PcapNgWriter, wrpcap

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from iotraffic_windows import SCHEMAS, aggregate, export_month, load_plan, period_bounds


class TrafficWindowsTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.a, self.b = "02:00:00:00:00:01", "02:00:00:00:00:02"
        self.address = bytes.fromhex("020000000001")
        self.plan = load_plan()

    def test_excludes_other_months_and_matches_all_v5_features(self):
        start, end = period_bounds("2017-01")
        packets = []
        for i, offset in enumerate([-1, 0, 60.5, 64, 60, 61, 61, 120, 180, end - start, end - start + 20]):
            src, dst = [(self.a, self.b), (self.b, self.a), (self.a, self.a)][i % 3]
            p = Ether(src=src, dst=dst) / IP() / (UDP() if i % 2 else TCP())
            p.time = start + offset
            packets.append(p)
        capture = self.folder / "sample.pcap"
        wrpcap(str(capture), packets)
        months = aggregate(capture, self.address, self.plan["periods_utc"])
        path = self.folder / "table.npz"
        stats = export_month(months["2017-01"], path, self.plan)
        self.assertEqual((stats["packets"], stats["active"], stats["boundary"], stats["low_count"], stats["kept"]),
                         (8, 4, 2, 1, 1))
        self.assertEqual(len(months["2017-02"]), 1)
        device = self.folder / "labels.txt"
        device.write_text(f"Demo {self.a}\n", encoding="utf-8")
        csv_path = self.folder / "old.csv"
        subprocess.run([sys.executable, str(ROOT / "scripts/inspect-pcap.py"), str(capture), "--all",
                        "--device-list", str(device), "--features-csv", str(csv_path), "--timing", "--protocols"],
                       check=True, capture_output=True)
        with csv_path.open(newline="") as stream:
            row, = [r for r in csv.DictReader(stream) if r["packet_count"] == "5"]
        with np.load(path, allow_pickle=False) as data:
            self.assertEqual(data["minutes"].tolist(), [start // 60 + 1])
            features = [float(row[key]) for key in SCHEMAS[self.plan["feature_schema"]][0]]
            np.testing.assert_allclose(data["x"][0], features, atol=1e-12, rtol=0)
            self.assertEqual(data["x"][0, 3:5].tolist(), [4, 3])

    def test_pcapng_direction_and_target(self):
        capture = self.folder / "demo.pcapng"
        packet = Ether(src=self.b, dst=self.a) / IP() / TCP()
        packet.time = period_bounds("2017-02")[0]
        with PcapNgWriter(str(capture)) as output:
            output.write(packet)
        windows = aggregate(capture, self.address, self.plan["periods_utc"])["2017-02"]
        self.assertEqual(next(iter(windows.values())).features()[3:5], [0, 1])
        with self.assertRaises(ValueError):
            aggregate(capture, bytes(6), self.plan["periods_utc"])
