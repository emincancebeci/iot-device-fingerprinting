import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scapy.layers.l2 import Ether
from scapy.utils import wrpcap

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import final_data


class FinalDataTest(unittest.TestCase):
    def test_modified_freeze_and_existing_output_stop_before_data_access(self):
        frozen = final_data.frozen_decision()
        self.assertTrue(frozen["frozen_for_final_test"])
        with TemporaryDirectory() as directory:
            path = Path(directory) / "decision.json"
            path.write_text('{"threshold": 0.49}')
            with patch.object(final_data, "FREEZE", path), self.assertRaisesRegex(ValueError, "Frozen input"):
                final_data.frozen_decision()
            with patch.object(final_data, "RESULT", path), self.assertRaises(FileExistsError):
                final_data.prepare()
            self.assertEqual(path.read_text(), '{"threshold": 0.49}')

    def test_synthetic_capture_preserves_baseline_and_checks_new_columns(self):
        with TemporaryDirectory() as directory:
            capture, labels, inventory, v3, v5 = [Path(directory) / name for name in
                                                ("sample.pcap", "labels.txt", "devices.csv", "v3.csv", "v5.csv")]
            mac = "02:00:00:00:00:01"
            labels.write_text(f"A {mac}\n")
            packets = [Ether(src=mac, dst="ff:ff:ff:ff:ff:ff") / b"data" for _ in range(3)]
            for packet, stamp in zip(packets, [1, 4, 60]):
                packet.time = stamp
            wrpcap(str(capture), packets)
            subprocess.run([sys.executable, str(ROOT / "scripts/inspect-pcap.py"), str(capture), "--all",
                            "--device-list", str(labels), "--csv", str(inventory), "--features-csv", str(v3)],
                           stdout=subprocess.DEVNULL, check=True)
            manifest = final_data.extract_checked(capture, labels, inventory, v3, v5)
            self.assertEqual(manifest["feature_rows"], 2)
            self.assertEqual(manifest["features_sha256"], final_data.digest(v5))
            self.assertEqual(manifest["feature_schema"], "window-features-v5-protocol")
            v3.write_text(v3.read_text().replace(",A,", ",B,"))
            with self.assertRaisesRegex(ValueError, "prefix"):
                final_data.compare_baseline(v3, v5)
