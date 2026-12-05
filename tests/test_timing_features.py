import csv
import json
import math
import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from scapy.layers.l2 import Ether
from scapy.utils import wrpcap

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from timing_features import TIMING_FEATURES, timing_statistics
from training_data import FEATURES, load_config


class TimingFeaturesTest(unittest.TestCase):
    def test_hand_calculated_gaps_sorted_and_duplicate_times(self):
        stamps = [Decimal("1000000002"), Decimal("1000000000"),
                  Decimal("1000000005"), Decimal("1000000002")]
        result = timing_statistics(stamps)
        for actual, expected in zip(result, [5, 0, 3, 5 / 3, math.sqrt(14) / 3]):
            self.assertAlmostEqual(actual, expected)
        self.assertEqual(timing_statistics([Decimal("60")]), [0] * 5)
        self.assertEqual(timing_statistics([Decimal("60")] * 3), [0] * 5)
        self.assertEqual(timing_statistics([Decimal("1700000000.000001"),
                                            Decimal("1700000000.000002")])[3], 0.000001)

    def test_raw_validation_boundaries_self_address_and_tampering(self):
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            capture, labels = folder / "known.pcap", folder / "labels.txt"
            output, inventory = folder / "features.csv", folder / "inventory.csv"
            address = "02:00:00:00:00:01"
            labels.write_text(f"A {address}\n", encoding="utf-8")
            packets = []
            for stamp in ["59.999999", "62", "60", "65", "62", "120"]:
                packet = Ether(src=address, dst=address) / b"abc"
                packet.time = Decimal(stamp)
                packets.append(packet)
            wrpcap(str(capture), packets)
            result = subprocess.run([sys.executable, str(root / "scripts/inspect-pcap.py"),
                                     str(capture), "--all", "--timing", "--device-list", str(labels),
                                     "--features-csv", str(output), "--csv", str(inventory)], capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            with output.open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual([int(row["packet_count"]) for row in rows], [1, 4, 1])
            self.assertEqual([float(row["active_duration_seconds"]) for row in rows], [0, 5, 0])
            self.assertAlmostEqual(float(rows[1]["std_iat_seconds"]), math.sqrt(14) / 3)
            check = [sys.executable, str(root / "scripts/validate-features.py"),
                     str(capture), str(output), str(inventory)]
            result = subprocess.run(check, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            for field in TIMING_FEATURES:
                original = rows[1][field]
                for value in ("nan", "999"):
                    rows[1][field] = value
                    with output.open("w", newline="") as stream:
                        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                        writer.writeheader()
                        writer.writerows(rows)
                    self.assertNotEqual(subprocess.run(check, capture_output=True).returncode, 0)
                rows[1][field] = original

    def test_schema_has_exact_allowlist(self):
        root = Path(__file__).resolve().parents[1]
        config = json.loads((root / "configs/baseline.json").read_text())
        config["feature_schema"] = "window-features-v4-timing"
        config["features"] = list(FEATURES + TIMING_FEATURES)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps(config))
            self.assertEqual(len(load_config(path)["features"]), 15)
            config["features"][-1] = "window_start_utc"
            path.write_text(json.dumps(config))
            with self.assertRaises(ValueError):
                load_config(path)
