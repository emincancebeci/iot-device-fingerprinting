import runpy
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scapy.layers.inet import IP, UDP
from scapy.layers.l2 import Ether
from scapy.utils import wrpcap

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(str(ROOT / "scripts/analyze-capture.py"))
from training_data import SCHEMAS


class FixtureModel:
    classes_ = np.array(["B", "A", "C"])

    def predict_proba(self, matrix):
        np.testing.assert_array_equal(matrix[:, 0], [5, 6])
        assert matrix.shape == (2, 22)
        return np.array([[0.5, 0.3, 0.2], [0.3, 0.4, 0.3]])


class CaptureAnalysisTest(unittest.TestCase):
    def test_unlabelled_raw_ip_reports_unsupported_capture_instead_of_empty_results(self):
        with TemporaryDirectory() as directory:
            capture = Path(directory) / "raw-ip.pcap"
            features = Path(directory) / "features.csv"
            wrpcap(str(capture), [IP(src="192.0.2.1", dst="192.0.2.2") / UDP()])
            result = subprocess.run([
                sys.executable, str(ROOT / "scripts/inspect-pcap.py"), str(capture),
                "--all", "--unlabelled", "--timing", "--protocols", "--features-csv", str(features),
            ], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2, result.stdout)
            self.assertIn("no Ethernet frames", result.stderr)
            self.assertFalse(features.exists())

    def test_unlabelled_pcap_decisions_do_not_score_boundary_or_low_count(self):
        schema = "window-features-v5-protocol"
        decision = {"features": SCHEMAS[schema][0], "feature_schema": schema, "candidate": "fixture",
                    "status": "provisional_validation_selected", "temperature": 1, "threshold": 0.5,
                    "probability_column_labels": ["B", "A", "C"], "audit_budgets_passed": False,
                    "frozen_for_final_test": False}
        bundle = {"config": {"known_classes": ["A", "B", "C"], "drop_boundary_windows": True,
                             "minimum_packets": 5, "window_seconds": 60},
                  "model": FixtureModel(), "label_encoder": None}
        with TemporaryDirectory() as directory:
            capture = Path(directory) / "fixture.pcap"
            packets = []
            for minute, count in enumerate([5, 5, 6, 4, 5]):
                for offset in range(count):
                    packet = Ether(src="02:00:00:00:00:01", dst="ff:ff:ff:ff:ff:ff") / b"sample"
                    packet.time = minute * 60 + offset
                    packets.append(packet)
            wrpcap(str(capture), packets)
            report = MODULE["analyze"](capture, decision, bundle)
        windows = report["windows"]
        self.assertEqual([row["status"] for row in windows],
                         ["boundary_window", "known", "unknown_candidate", "insufficient_data", "boundary_window"])
        self.assertEqual([row["label"] for row in windows], [None, "B", None, None, None])
        self.assertEqual([row["confidence"] for row in windows], [None, 0.5, 0.4, None, None])
        self.assertEqual({row["mac"] for row in windows}, {"02:00:00:00:00:01"})
        self.assertFalse(report["frozen_for_final_test"])

    def test_reserved_capture_is_not_opened(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "16-09-25.pcap"
            path.touch()
            with self.assertRaisesRegex(ValueError, "reserved test"):
                MODULE["check_capture"](path)
