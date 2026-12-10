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
