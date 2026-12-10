import runpy
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(str(ROOT / "scripts/evaluate-echo-robustness.py"))


class EchoRobustnessTest(unittest.TestCase):
    def test_direction_shares_for_integer_counts_and_zero_denominators(self):
        fields = [*MODULE["VOLUME"], "retained"]
        source = np.array([[5, 100, 2, 3, 25, 75, 9], [0, 0, 0, 0, 0, 0, 8]])
        matrix, names = MODULE["volume_normalized"](source, fields)
        self.assertEqual(names, ["retained", "sent_packet_direction_share", "sent_byte_direction_share"])
        np.testing.assert_allclose(matrix, [[9, 0.4, 0.25], [8, 0, 0]])

    def test_directional_size_replaces_pooled_sizes_and_handles_empty_direction(self):
        fields = [*MODULE["VOLUME"], "mean_packet_bytes", "min_packet_bytes",
                  "max_packet_bytes", "std_packet_bytes", "ipv4_tcp_fraction"]
        source = np.array([[5, 100, 2, 3, 40, 60, 20, 20, 20, 0, 1],
                           [2, 100, 0, 2, 0, 100, 50, 50, 50, 0, 1]])
        matrix, names = MODULE["directional_size_view"](source, fields)
        self.assertEqual(names, ["ipv4_tcp_fraction", "sent_packet_direction_share",
                                 "sent_byte_direction_share", "mean_sent_packet_bytes",
                                 "mean_received_packet_bytes"])
        np.testing.assert_allclose(matrix, [[1, 0.4, 0.4, 20, 20], [1, 0, 0, 0, 50]])
