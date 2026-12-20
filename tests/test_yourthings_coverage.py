import sys
import unittest
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from yourthings_coverage import HEADER, PACKET, START, Inventory
import yourthings_data as transfer


PCAP = HEADER.pack(0xa1b2c3d4, 2, 4, 0, 0, 65535, 1)
DEVICE, OTHER = bytes.fromhex("020000000001"), bytes.fromhex("020000000002")
SOURCE, TARGET = bytes([192, 0, 2, 1]), bytes([192, 0, 2, 2])
ECHO = "AmazonEchoGen1"


def packet(minute, *, vlan=False, src=DEVICE, dst=OTHER):
    tag = bytes.fromhex("81000001") if vlan else b""
    ip = b"\x45" + bytes(11) + SOURCE + TARGET
    frame = dst + src + tag + b"\x08\x00" + ip
    return PACKET.pack(START + minute * 60, 0, len(frame), len(frame)) + frame


class YourThingsTest(unittest.TestCase):
    def test_views_never_added_and_boundaries_dropped_once_per_day(self):
        data = Inventory({SOURCE: ECHO})
        for minute, n in enumerate((5, 4, 5, 217, 218, 5)):
            data.read(PCAP + (packet(minute) + packet(minute, vlan=True)) * n)
        row = data.summary(ECHO)
        self.assertEqual(row["untagged"], {"packets": 454, "kept_minutes": 3, "over_217": 1})
        self.assertEqual(row["tagged"], row["untagged"])

    def test_one_packet_per_device_and_only_inside_utc_day(self):
        data = Inventory({SOURCE: ECHO})
        data.read(PCAP + packet(-1) + packet(0, dst=DEVICE) + packet(1439) + packet(1440))
        self.assertEqual(data.summary(ECHO)["untagged"]["packets"], 2)
        self.assertEqual(data.outside, 2)
        self.assertEqual(data.summary("absent"), {"status": "unobserved"})

    def test_ambiguous_mappings_have_no_window_counts(self):
        shared = Inventory({SOURCE: ECHO, TARGET: "other"})
        shared.read(PCAP + packet(0, dst=DEVICE))
        changed = Inventory({SOURCE: ECHO})
        changed.read(PCAP + packet(1) + packet(2, src=OTHER))
        for data in (shared, changed):
            self.assertEqual(data.summary(ECHO), {"status": "ambiguous"})

    def test_reject_incomplete_input(self):
        for data in (PCAP[:-1], PCAP + packet(0)[:-1], PCAP + packet(1)[:8]):
            with self.assertRaises(ValueError):
                Inventory({SOURCE: ECHO}).read(data)

    def test_untagged_v5_keeps_one_copy_across_parts_and_counts_self_once(self):
        windows = {ECHO: defaultdict(transfer.Window)}
        inventory = Inventory({SOURCE: ECHO})
        for part in (packet(0) + packet(1) * 3,
                     packet(1, dst=DEVICE) * 2 + packet(1, vlan=True) * 9 + packet(2)):
            inventory.read(PCAP + part)
            transfer.collect(PCAP + part, {DEVICE: ECHO}, windows)
        group = windows[ECHO]
        x, minutes = transfer.table(group, inventory.minutes["untagged"][DEVICE], 5)
        self.assertEqual(x.shape, (1, 22))
        self.assertEqual(minutes.tolist(), [1])
        self.assertEqual(x[0, :7].tolist(), [5, 170, 34, 5, 2, 170, 68])
        with self.assertRaises(ValueError):
            transfer.table(group, {1: 14}, 5)

    def test_two_distinct_devices_both_receive_the_same_frame(self):
        windows = {k: defaultdict(transfer.Window) for k in (ECHO, "other")}
        transfer.collect(PCAP + packet(0), {DEVICE: ECHO, OTHER: "other"}, windows)
        self.assertEqual(windows[ECHO][0].features()[3:5], [1, 0])
        self.assertEqual(windows["other"][0].features()[3:5], [0, 1])

    def test_experiment_uses_the_original_coverage_and_frozen_features(self):
        plan, paired, coverage = transfer.inputs()
        self.assertEqual(plan["view"], "untagged")
        self.assertEqual(len(paired["features"]), 22)
        self.assertEqual(sum(r["untagged"]["kept_minutes"] for r in coverage["candidates"].values()), 4468)
