import csv
import hashlib
import json
import runpy
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scapy.layers.inet import ICMP, IP, TCP, UDP
from scapy.layers.inet6 import IPv6
from scapy.layers.l2 import ARP, Dot1AD, Dot1Q, Dot3, Ether, LLC, SNAP
from scapy.utils import wrpcap

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from protocol_features import PROTOCOL_FEATURES, protocol_bucket
from training_data import FEATURES, load_config, load_split
from timing_features import TIMING_FEATURES

raw_bucket = runpy.run_path(str(ROOT / "scripts/validate-features.py"))["raw_protocol_bucket"]


class ProtocolFeaturesTest(unittest.TestCase):
    def test_encapsulation_fragments_and_outer_not_tunnel_protocol(self):
        cases = [
            (Ether()/IP()/TCP(), "ipv4_tcp_fraction"),
            (Ether()/IP()/UDP(), "ipv4_udp_fraction"),
            (Ether()/IP()/ICMP(), "ipv4_icmp_fraction"),
            (Ether()/IP(proto=99)/b"data", "ipv4_other_fraction"),
            (Ether()/IP()/IP()/TCP(), "ipv4_other_fraction"),
            (Ether()/ARP(), "arp_fraction"),
            (Ether()/IPv6()/TCP(), "ipv6_fraction"),
            (Ether(type=0x88B5)/b"data", "other_l2_fraction"),
            (Ether()/Dot1Q(vlan=3)/IP()/UDP(), "ipv4_udp_fraction"),
            (Ether()/Dot1AD(vlan=3)/Dot1Q(vlan=7)/IP()/TCP(), "ipv4_tcp_fraction"),
            (Dot3()/LLC()/SNAP()/IP()/ICMP(), "ipv4_icmp_fraction"),
            (Dot3()/LLC(dsap=66, ssap=66)/b"data", "other_l2_fraction"),
            (Ether()/IP(proto=17, frag=1)/b"fragment", "ipv4_udp_fraction"),
            (Ether()/IP(ihl=4)/b"data", "other_l2_fraction"),
            (Ether()/IP(version=5)/b"data", "other_l2_fraction"),
            (Ether(type=0x800)/b"short", "other_l2_fraction"),
        ]
        for packet, expected in cases:
            packet.src, packet.dst = "02:00:00:00:00:01", "02:00:00:00:00:02"
            if ARP in packet:
                packet[ARP].hwsrc = packet.src
            data = bytes(packet)
            decoded = Ether(data)
            with self.subTest(expected=expected, summary=decoded.summary()):
                self.assertEqual(protocol_bucket(decoded), expected)
                self.assertEqual(raw_bucket(data), expected)

    def test_export_exact_fractions_and_independent_validation(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            a, b = "02:00:00:00:00:01", "02:00:00:00:00:02"
            labels, capture = folder / "labels.txt", folder / "known.pcap"
            output, inventory = folder / "features.csv", folder / "inventory.csv"
            labels.write_text(f"A {a}\n", encoding="utf-8")
            packets = [Ether(src=a, dst=b)/payload for payload in (
                IP()/TCP(), IP()/UDP(), IP()/ICMP(), IP(proto=99)/b"data", ARP(), IPv6(), b"data")]
            packets.append(Ether(src=a, dst=a)/IP()/UDP())
            packets.append(Ether(src=a, dst=b)/ARP())
            for index, packet in enumerate(packets):
                packet.time = index if index < 8 else 60
            wrpcap(str(capture), packets)
            result = subprocess.run([sys.executable, str(ROOT / "scripts/inspect-pcap.py"), str(capture),
                                     "--all", "--timing", "--protocols", "--device-list", str(labels),
                                     "--features-csv", str(output), "--csv", str(inventory)], capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            with output.open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual([int(row["packet_count"]) for row in rows], [8, 1])
            self.assertEqual(int(rows[0]["received_packets"]), 1)
            self.assertEqual([float(rows[0][field]) for field in PROTOCOL_FEATURES], [1/8, 2/8, 1/8, 1/8, 1/8, 1/8, 1/8])
            self.assertEqual(float(rows[1]["arp_fraction"]), 1)
            check = [sys.executable, str(ROOT / "scripts/validate-features.py"), str(capture), str(output), str(inventory)]
            valid = subprocess.run(check, capture_output=True)
            self.assertEqual(valid.returncode, 0, valid.stderr)
            self.assertEqual(json.loads(valid.stdout)["feature_schema"], "window-features-v5-protocol")
            original = dict(rows[0])
            for change in ({"ipv4_tcp_fraction": "0.25", "ipv4_udp_fraction": "0.125"},
                           {"arp_fraction": "nan"}, {"ipv6_fraction": "1.1"}):
                rows[0] = original | change
                with output.open("w", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                    writer.writeheader()
                    writer.writerows(rows)
                self.assertNotEqual(subprocess.run(check, capture_output=True).returncode, 0)

    def test_loader_uses_22_features_and_excludes_metadata(self):
        config = load_config(ROOT / "configs/rf-timing-v1.json")
        config.update(feature_schema="window-features-v5-protocol", known_classes=["A", "B"],
                      features=list(FEATURES + TIMING_FEATURES + PROTOCOL_FEATURES))
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            path = folder / "data/processed/16-09-23-protocol-features.csv"
            path.parent.mkdir(parents=True)
            (folder / "reports").mkdir()
            rows = [{"capture_id": "16-09-23", "mac": name, "device_label": name,
                     "window_start_utc": f"2016-09-22T14:0{minute}:00+00:00", "window_seconds": 60,
                     **dict.fromkeys(FEATURES, 5), **dict.fromkeys(TIMING_FEATURES + PROTOCOL_FEATURES, 0),
                     "ipv4_tcp_fraction": 1} for minute in range(3) for name in ("A", "B")]
            with path.open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            manifest = [{"capture": "16-09-23", "feature_schema": config["feature_schema"],
                         "features_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}]
            (folder / "reports/protocol-feature-validation.json").write_text(json.dumps(manifest))
            config_path = folder / "config.json"
            config_path.write_text(json.dumps(config))
            self.assertEqual(load_split(folder, load_config(config_path), "train")[0].shape, (2, 22))
            with self.assertRaises(ValueError):
                load_split(folder, config, "test")
            config["features"][-1] = "mac"
            config_path.write_text(json.dumps(config))
            with self.assertRaises(ValueError):
                load_config(config_path)

    def test_runner_refuses_existing_outputs_before_any_changes(self):
        main = runpy.run_path(str(ROOT / "scripts/run-timing-experiment.py"))["main"]
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "reports").mkdir()
            output = folder / "reports/protocol-model-comparison.csv"
            output.write_text("preserve me")
            with patch.dict(main.__globals__, {"__file__": str(folder / "scripts/runner.py")}), patch.object(sys, "argv", ["runner", "--protocols"]):
                with self.assertRaises(FileExistsError):
                    main()
            self.assertEqual(output.read_text(), "preserve me")
