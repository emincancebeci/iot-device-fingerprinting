import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from scapy.layers.l2 import Ether
from scapy.utils import wrpcap

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import paired_capture as capture


class PairedCaptureTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.plan = capture.load_plan()
        self.manifest = {"period_utc": ["2020-01-01", "2020-01-02"],
                         "source": "synthetic", "recordings": []}

    def add_capture(self, name, offset=0):
        mac = "02:00:00:00:00:01"
        frame = Ether(src=mac, dst="02:00:00:00:00:02") / b"example"
        packets = []
        for minute, count in enumerate((5, 4, 5, 5)):
            for i in range(count):
                packet = frame.copy()
                packet.time = 1577836800 + minute * 60 + offset + i
                packets.append(packet)
        path = self.folder / name
        wrpcap(str(path), packets)
        self.manifest["recordings"].append({"file": name, "label": capture.ECHO,
                                            "mac": mac, "sha256": capture.digest(path)})

    def read(self):
        return list(capture.recordings(self.folder, self.manifest, self.plan))

    def test_boundaries_minimum_and_feature_order(self):
        self.add_capture("sample.pcap")
        (label, x, minutes), = self.read()
        self.assertEqual((label, x.shape, minutes.tolist()), (capture.ECHO, (1, 22), [26297282]))
        self.assertEqual(x[0, :5].tolist(), [5, 105, 21, 5, 0])

    def test_reserved_dates_and_mismatched_hash_stop_before_reading_packets(self):
        self.add_capture("sample.pcap")
        with patch.object(capture, "aggregate_ranges") as reader:
            for day in ("2016-09-25", "2016-10-12", "2017-01-01", "2017-03-01", "2017-04-30"):
                self.manifest["period_utc"][0] = day
                with self.assertRaisesRegex(ValueError, "period"):
                    self.read()
            self.manifest["period_utc"][0] = "2020-01-01"
            self.manifest["recordings"][0]["sha256"] = "changed"
            with self.assertRaisesRegex(ValueError, "changed"):
                self.read()
            reader.assert_not_called()

    def test_packet_outside_period_is_not_silently_skipped(self):
        self.add_capture("early.pcap", -1)
        with self.assertRaisesRegex(ValueError, "outside"):
            self.read()

    def test_same_device_minute_cannot_inflate_support(self):
        self.add_capture("one.pcap")
        self.add_capture("two.pcap", 1)
        with self.assertRaisesRegex(ValueError, "Repeated"):
            self.read()

    def test_coverage_requires_all_classes_and_strictly_dense_echo(self):
        x = np.zeros((100, 22))
        x[:20, 0] = 218
        streams = [(k, x, np.arange(100)) for k in self.plan["known_classes"] + self.plan["unknown_classes"]]
        self.assertTrue(capture.coverage(self.plan, streams)["sufficient"])
        x[19, 0] = 217
        self.assertFalse(capture.coverage(self.plan, streams)["sufficient"])
        x[19, 0] = 218
        result = capture.coverage(self.plan, [s for s in streams if "Withings" not in s[0]])
        self.assertFalse(result["sufficient"])
        self.assertEqual(result["missing_windows"], {"Withings Smart Baby Monitor": 100})
