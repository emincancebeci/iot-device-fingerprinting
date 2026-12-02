import csv
import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from scapy.layers.l2 import Dot3, Ether
from scapy.utils import wrpcap


class WindowCountingTest(unittest.TestCase):
    def test_boundary_and_self_address_are_counted_once(self):
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as directory:
            capture = Path(directory) / "boundary.pcap"
            output = Path(directory) / "windows.csv"
            labels = Path(directory) / "labels.txt"
            a, b = "02:00:00:00:00:01", "02:00:00:00:00:02"
            labels.write_text(f"Device A\t{a}\nDevice B\t{b}\n", encoding="utf-8")
            packets = [Ether(src=a, dst=b)/b"one", Dot3(src=b, dst=a)/b"two"]
            packets += [Ether(src=a, dst=a)/b"self" for _ in range(4)]
            for packet, timestamp in zip(packets, ["59.999999", "60", "60.1", "60.2", "60.3", "60.4"]):
                packet.time = Decimal(timestamp)
            wrpcap(str(capture), packets)
            subprocess.run([
                sys.executable, str(root / "scripts/inspect-pcap.py"), str(capture),
                "--all", "--device-list", str(labels), "--csv", str(output),
            ], check=True, capture_output=True, text=True)
            with output.open(encoding="utf-8", newline="") as stream:
                rows = {row["mac"]: row for row in csv.DictReader(stream)}
            self.assertEqual(rows[a]["capture_span_windows"], "2")
            self.assertEqual(rows[a]["active_windows"], "2")
            self.assertEqual(rows[a]["windows_ge_5_packets"], "1")
            self.assertEqual(rows[a]["windows_ge_10_packets"], "0")
            self.assertEqual(rows[b]["active_windows"], "2")
            self.assertEqual(rows[b]["windows_ge_5_packets"], "0")


if __name__ == "__main__":
    unittest.main()
