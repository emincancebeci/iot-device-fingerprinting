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

from scapy.layers.dns import DNS, DNSQR
from scapy.layers.inet import IP, TCP, UDP
from scapy.layers.inet6 import IPv6
from scapy.layers.l2 import ARP, Dot1Q, Dot3, Ether, LLC, SNAP
from scapy.utils import wrpcap

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from dns_target_features import DNS_TARGET_FEATURES, TargetWindow, outbound_observation, query_names
from raw_dns_targets import raw_outbound_observation, raw_query_names
from training_data import SCHEMAS, load_config, load_split

A, B = "02:00:00:00:00:01", "02:00:00:00:00:02"


def frame(payload, source=A, destination=B):
    return Ether(src=source, dst=destination) / payload


class DnsTargetFeaturesTest(unittest.TestCase):
    def test_dns_questions_normalization_multiple_and_invalid(self):
        multiple = bytes(DNS(qd=[DNSQR(qname="A.example"), DNSQR(qname="b.example")]))
        first = bytes(DNSQR(qname="A.example"))
        compressed = bytes(DNS(qdcount=2, qd=[])) + first + b"\xc0\x0c\x00\x01\x00\x01"
        cases = [(multiple, {b"a.example", b"b.example"}),
                 (bytes(DNS(qd=DNSQR(qname="."))), {b""}),
                 (bytes(DNS(qd=DNSQR(qname="A.EXAMPLE."))), {b"a.example"}),
                 (compressed, None), (multiple[:-1], None),
                 (bytes(DNS(qr=1)), None), (bytes(DNS(opcode=2)), None),
                 (bytes(DNS(tc=1)), None), (bytes(DNS(qd=[])), None),
                 (bytes(DNS(qdcount=2)), None), (b"short", None)]
        for data, expected in cases:
            with self.subTest(data=data):
                self.assertEqual(query_names(data), expected)
                self.assertEqual(raw_query_names(data), expected)

    def test_transport_scope_fragments_truncation_and_encapsulation(self):
        query = DNS(qd=DNSQR(qname="one.example"))
        cases = [(frame(IP(dst="192.0.2.8")/UDP(dport=53)/query), True, (17, 53), {b"one.example"}),
                 (frame(IP()/TCP(dport=53)/bytes(query)), True, (6, 53), None),
                 (frame(IP()/UDP(dport=5353)/query), True, (17, 5353), None),
                 (frame(IP(flags="MF")/UDP(dport=53)/query), True, None, None),
                 (frame(IP(frag=1, proto=17)/b"fragment"), True, None, None),
                 (frame(IP(len=1000)/UDP(dport=53)/query), True, None, None),
                 (frame(IP()/UDP(dport=53, len=7)/query), True, None, None),
                 (frame(IP()/TCP(dport=443, dataofs=4)), True, None, None),
                 (frame(IP()/IP()/UDP(dport=53)/query), True, None, None),
                 (frame(IPv6()/UDP(dport=53)/query), False, None, None),
                 (frame(Dot1Q(vlan=7)/IP()/UDP(dport=53)/query), True, (17, 53), {b"one.example"}),
                 (Dot3(src=A, dst=B)/LLC()/SNAP()/IP()/UDP(dport=53)/query, True, (17, 53), {b"one.example"})]
        for packet, has_ip, port, names in cases:
            data = bytes(packet)
            observations = [outbound_observation(Ether(data)), raw_outbound_observation(data)]
            with self.subTest(summary=packet.summary()):
                for destination, actual_port, actual_names in observations:
                    self.assertEqual(destination is not None, has_ip)
                    self.assertEqual(actual_port, port)
                    self.assertEqual(actual_names, names)

    def test_window_cardinality_is_not_identity_and_udp_tcp_ports_are_distinct(self):
        state = TargetWindow()
        state.add(("192.0.2.1", (6, 443), None))
        state.add(("192.0.2.1", (17, 443), {b"a.example", b"b.example"}))
        state.add(("192.0.2.2", (17, 443), {b"a.example"}))
        self.assertEqual(state.values(), [2, 2, 2, 2])
        self.assertEqual(TargetWindow().values(), [0, 0, 0, 0])

    def test_export_directions_boundaries_self_mac_and_raw_tampering(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            capture, labels = folder / "known.pcap", folder / "labels.txt"
            output, inventory = folder / "features.csv", folder / "inventory.csv"
            labels.write_text(f"A {A}\nB {B}\n")
            packets = [
                frame(IP(dst="192.0.2.1")/UDP(dport=53)/DNS(qd=DNSQR(qname="A.Example"))),
                frame(IP(dst="192.0.2.1")/UDP(dport=53)/DNS(qd=DNSQR(qname="a.example."))),
                frame(IP(dst="192.0.2.2")/TCP(dport=443)),
                frame(IP(dst="192.0.2.3")/UDP(dport=53)/DNS(qr=1)),
                frame(IP(dst="192.0.2.4")/UDP(dport=53)/DNS(qd=DNSQR(qname="incoming.example")), B, A),
                frame(IP(dst="192.0.2.1")/UDP(dport=53)/DNS(qd=DNSQR(qname="b.example")), A, A),
                frame(IP(dst="192.0.2.1")/UDP(dport=53)/DNS(qd=DNSQR(qname="a.example"))),
            ]
            for packet, stamp in zip(packets, [0, 1, 2, 3, 4, 5, 60]):
                packet.time = stamp
            wrpcap(str(capture), packets)
            command = [sys.executable, str(ROOT / "scripts/inspect-pcap.py"), str(capture), "--all", "--timing",
                       "--protocols", "--dns-targets", "--device-list", str(labels),
                       "--features-csv", str(output), "--csv", str(inventory)]
            result = subprocess.run(command, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            with output.open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            for row, expected in zip(rows, ([3, 2, 3, 2], [1, 1, 1, 1], [1, 1, 1, 1], [0, 0, 0, 0])):
                self.assertEqual([int(row[field]) for field in DNS_TARGET_FEATURES], expected)
            check = [sys.executable, str(ROOT / "scripts/validate-features.py"), str(capture), str(output), str(inventory)]
            result = subprocess.run(check, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["feature_schema"], "window-features-v6-dns-target")
            for field in DNS_TARGET_FEATURES:
                original = rows[0][field]
                for value in (str(int(original) + 1), "nan", "-1"):
                    rows[0][field] = value
                    with output.open("w", newline="") as stream:
                        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                        writer.writeheader()
                        writer.writerows(rows)
                    self.assertNotEqual(subprocess.run(check, capture_output=True).returncode, 0)
                rows[0][field] = original

    def test_schema_loader_and_runner_preserve_guards(self):
        config = load_config(ROOT / "configs/rf-protocol-v1.json")
        fields = SCHEMAS["window-features-v6-dns-target"][0]
        config.update(feature_schema="window-features-v6-dns-target", features=list(fields), known_classes=["A", "B"])
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "reports").mkdir()
            path = folder / "data/processed/16-09-23-dns-target-features.csv"
            path.parent.mkdir(parents=True)
            rows = [{"capture_id": "16-09-23", "mac": label, "device_label": label,
                     "window_start_utc": f"2016-09-22T14:0{minute}:00+00:00", "window_seconds": 60,
                     **dict.fromkeys(fields, 0), "packet_count": 5, "ipv4_tcp_fraction": 1}
                    for minute in range(3) for label in ("A", "B")]
            with path.open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            manifest = [{"capture": "16-09-23", "feature_schema": config["feature_schema"],
                         "features_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}]
            (folder / "reports/dns-target-feature-validation.json").write_text(json.dumps(manifest))
            config_path = folder / "config.json"
            config_path.write_text(json.dumps(config))
            self.assertEqual(load_split(folder, load_config(config_path), "train")[0].shape, (2, 26))
            with self.assertRaises(ValueError):
                load_split(folder, config, "test")
            config["features"][-1] = "device_label"
            config_path.write_text(json.dumps(config))
            with self.assertRaises(ValueError):
                load_config(config_path)
            main = runpy.run_path(str(ROOT / "scripts/run-timing-experiment.py"))["main"]
            with patch.dict(main.__globals__, {"__file__": str(folder / "scripts/runner.py")}), patch.object(sys, "argv", ["runner", "--dns-targets"]):
                with self.assertRaises(FileExistsError):
                    main()
            self.assertTrue(path.is_file())
