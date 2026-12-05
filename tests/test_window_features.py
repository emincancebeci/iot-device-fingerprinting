import csv
import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from scapy.layers.l2 import Dot3, Ether
from scapy.utils import RawPcapReader, wrpcap


class WindowFeaturesTest(unittest.TestCase):
    def test_exact_counts_captured_sizes_and_window_boundaries(self):
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as directory:
            capture = Path(directory) / "known.pcap"
            labels = Path(directory) / "labels.txt"
            output = Path(directory) / "features.csv"
            inventory = Path(directory) / "inventory.csv"
            a, b, other = "02:00:00:00:00:01", "02:00:00:00:00:02", "02:00:00:00:00:03"
            labels.write_text(f"A\t{a}\nB\t{b}\n", encoding="utf-8")
            packets = [
                Ether(src=a, dst=b)/b"abc", Dot3(src=b, dst=a)/b"abcde",
                Ether(src=a, dst=a)/b"xy", Ether(src=other, dst="ff:ff:ff:ff:ff:ff")/b"x",
                Ether(src=b, dst=other)/b"abc", Ether(src=b, dst="ff:ff:ff:ff:ff:ff")/b"abc",
            ]
            for packet, timestamp in zip(packets, ["59.999999", "60", "60.1", "30", "120", "121"]):
                packet.time = Decimal(timestamp)
            packets[0].wirelen = 999
            wrpcap(str(capture), packets)
            with RawPcapReader(str(capture)) as reader:
                self.assertEqual(next(reader)[1].wirelen, 999)
            command = [sys.executable, str(root / "scripts/inspect-pcap.py"), str(capture),
                       "--device-list", str(labels), "--features-csv", str(output), "--csv", str(inventory)]
            result = subprocess.run(command + ["--all"], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            with output.open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 5)
            indexed = {(row["mac"], row["window_start_utc"]): row for row in rows}
            equal = indexed[b, "1970-01-01T00:02:00+00:00"]
            self.assertEqual((equal["packet_count"], equal["min_packet_bytes"], equal["max_packet_bytes"]), ("2", "17", "17"))
            self.assertEqual(float(equal["std_packet_bytes"]), 0)
            early = indexed[a, "1970-01-01T00:00:00+00:00"]
            later = indexed[a, "1970-01-01T00:01:00+00:00"]
            self.assertEqual((int(early["packet_count"]), int(early["captured_bytes"])), (1, 17))
            self.assertEqual(float(early["mean_packet_bytes"]), 17)
            self.assertEqual((early["min_packet_bytes"], early["max_packet_bytes"], float(early["std_packet_bytes"])), ("17", "17", 0))
            self.assertEqual((int(later["packet_count"]), int(later["captured_bytes"])), (2, 35))
            self.assertEqual(float(later["mean_packet_bytes"]), 17.5)
            self.assertEqual((later["min_packet_bytes"], later["max_packet_bytes"]), ("16", "19"))
            self.assertAlmostEqual(float(later["std_packet_bytes"]), 1.5)
            self.assertEqual(indexed[b, "1970-01-01T00:01:00+00:00"]["captured_bytes"], "19")
            fields = ("sent_packets", "received_packets", "sent_bytes", "received_bytes")
            self.assertEqual(tuple(int(early[field]) for field in fields), (1, 0, 17, 0))
            self.assertEqual(tuple(int(later[field]) for field in fields), (1, 2, 16, 35))
            early_b = indexed[b, "1970-01-01T00:00:00+00:00"]
            later_b = indexed[b, "1970-01-01T00:01:00+00:00"]
            self.assertEqual(tuple(int(early_b[field]) for field in fields), (0, 1, 0, 17))
            self.assertEqual(tuple(int(later_b[field]) for field in fields), (1, 0, 19, 0))
            check = [sys.executable, str(root / "scripts/validate-features.py"),
                     str(capture), str(output), str(inventory)]
            self.assertEqual(subprocess.run(check, capture_output=True).returncode, 0)
            for value in ("0", "nan", "inf"):
                later["std_packet_bytes"] = value
                with output.open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                    writer.writeheader()
                    writer.writerows(rows)
                self.assertNotEqual(subprocess.run(check, capture_output=True).returncode, 0)
            later["std_packet_bytes"] = "1.5"
            early["sent_packets"], early["received_packets"] = "0", "1"
            early["sent_bytes"], early["received_bytes"] = "0", "17"
            with output.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            self.assertNotEqual(subprocess.run(check, capture_output=True).returncode, 0)
            early["sent_packets"], early["received_packets"] = "1", "0"
            early["sent_bytes"], early["received_bytes"] = "17", "0"
            rows[0]["captured_bytes"] = str(int(rows[0]["captured_bytes"]) + 1)
            rows[0]["mean_packet_bytes"] = str(int(rows[0]["captured_bytes"]) / int(rows[0]["packet_count"]))
            with output.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            self.assertNotEqual(subprocess.run(check, capture_output=True).returncode, 0)
            for extra in ([], ["--all", "--csv", str(output)], ["--all", "--features-csv", str(capture)]):
                invalid = subprocess.run(command + extra, capture_output=True, text=True)
                self.assertEqual(invalid.returncode, 2)


if __name__ == "__main__":
    unittest.main()
