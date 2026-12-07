import argparse
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from datetime import datetime
from fractions import Fraction
from pathlib import Path

from scapy.utils import RawPcapReader
from timing_features import TIMING_FEATURES
from protocol_features import PROTOCOL_FEATURES
from dns_target_features import DNS_TARGET_FEATURES
from raw_dns_targets import raw_outbound_observation


def raw_protocol_bucket(data):
    kind, offset = int.from_bytes(data[12:14]), 14
    if kind <= 1500:
        if data[offset:offset + 6] != b"\xaa\xaa\x03\x00\x00\x00" or len(data) < offset + 8:
            return "other_l2_fraction"
        kind = int.from_bytes(data[offset + 6:offset + 8])
        offset += 8
    while kind in (0x8100, 0x88A8):
        if len(data) < offset + 4:
            return "other_l2_fraction"
        kind = int.from_bytes(data[offset + 2:offset + 4])
        offset += 4
    if kind == 0x0806:
        return "arp_fraction"
    if kind == 0x86DD:
        return "ipv6_fraction"
    if kind == 0x0800 and len(data) >= offset + 20:
        header_size = (data[offset] & 15) * 4
        total_size = int.from_bytes(data[offset + 2:offset + 4])
        if data[offset] >> 4 == 4 and header_size >= 20 and len(data) >= offset + header_size and total_size >= header_size:
            return {6: "ipv4_tcp_fraction", 17: "ipv4_udp_fraction", 1: "ipv4_icmp_fraction"}.get(
                data[offset + 9], "ipv4_other_fraction")
    return "other_l2_fraction"


def validate(capture, features, inventory):
    with inventory.open(encoding="utf-8", newline="") as source:
        devices = {row["mac"]: row for row in csv.DictReader(source)
                   if row["device_or_address_type"] not in {"Broadcast", "Multicast", "Unlisted"}}
    actual = {}
    size_statistics = {}
    timing_actual = {}
    protocol_actual = {}
    target_actual = {}
    with features.open(encoding="utf-8", newline="") as source:
        rows = csv.DictReader(source)
        timing = set(TIMING_FEATURES).issubset(rows.fieldnames)
        if set(TIMING_FEATURES) & set(rows.fieldnames) and not timing:
            raise ValueError("Incomplete timing schema")
        protocols = set(PROTOCOL_FEATURES).issubset(rows.fieldnames)
        if (set(PROTOCOL_FEATURES) & set(rows.fieldnames) and not protocols) or (protocols and not timing):
            raise ValueError("Incomplete protocol schema")
        dns_targets = set(DNS_TARGET_FEATURES).issubset(rows.fieldnames)
        if (set(DNS_TARGET_FEATURES) & set(rows.fieldnames) and not dns_targets) or (dns_targets and not protocols):
            raise ValueError("Incomplete DNS/target schema")
        for row in rows:
            mac = row["mac"]
            width = int(row["window_seconds"])
            if mac not in devices or width != int(devices[mac]["window_seconds"]):
                raise ValueError("Unexpected device or window duration")
            start = datetime.fromisoformat(row["window_start_utc"])
            if start.utcoffset() is None or start.utcoffset().total_seconds() != 0:
                raise ValueError("Window timestamp must be UTC")
            seconds = int(start.timestamp())
            if seconds % width or start.microsecond:
                raise ValueError("Misaligned window")
            key = (mac, seconds // width)
            count, size = int(row["packet_count"]), int(row["captured_bytes"])
            if key in actual or count <= 0 or size <= 0:
                raise ValueError("Duplicate window or invalid features")
            if row["capture_id"] != capture.stem or row["device_label"] != devices[mac]["device_or_address_type"]:
                raise ValueError("Capture or label mismatch")
            if not math.isclose(float(row["mean_packet_bytes"]), size / count, rel_tol=0, abs_tol=1e-9):
                raise ValueError("Incorrect mean packet size")
            directional = [int(row[field]) for field in (
                "sent_packets", "received_packets", "sent_bytes", "received_bytes",
            )]
            if any(value < 0 for value in directional):
                raise ValueError("Negative direction features")
            actual[key] = [count, size, *directional]
            minimum, maximum = int(row["min_packet_bytes"]), int(row["max_packet_bytes"])
            deviation = float(row["std_packet_bytes"])
            if not (0 < minimum <= size / count <= maximum) or not math.isfinite(deviation) or deviation < 0:
                raise ValueError("Invalid packet size statistics")
            size_statistics[key] = (minimum, maximum, deviation)
            if timing:
                timing_actual[key] = [float(row[field]) for field in TIMING_FEATURES]
            if protocols:
                values = [float(row[field]) for field in PROTOCOL_FEATURES]
                if not all(math.isfinite(value) and 0 <= value <= 1 for value in values) or not math.isclose(math.fsum(values), 1, abs_tol=1e-12):
                    raise ValueError("Protocol fractions must be finite, in [0, 1], and sum to one")
                protocol_actual[key] = values
            if dns_targets:
                values = [int(row[field]) for field in DNS_TARGET_FEATURES]
                if any(value < 0 for value in values) or any(value > directional[0] for value in values[:3]):
                    raise ValueError("Invalid outbound DNS/target counts")
                target_actual[key] = values

    expected = defaultdict(lambda: [0, 0, 0, 0, 0, 0])
    histograms = defaultdict(Counter)
    timestamp_counts = defaultdict(Counter)
    protocol_counts = defaultdict(Counter)
    target_expected = defaultdict(lambda: [set(), set(), 0, set()])
    packets = 0
    with RawPcapReader(str(capture)) as reader:
        for data, metadata in reader:
            packets += 1
            linktype = getattr(metadata, "linktype", getattr(reader, "linktype", None))
            if linktype != 1 or len(data) < 14:
                raise ValueError("Validation expects complete Ethernet headers")
            destination, source = data[:6].hex(":"), data[6:12].hex(":")
            bucket = raw_protocol_bucket(data) if protocols else None
            observation = raw_outbound_observation(data) if dns_targets and source in devices else None
            for mac in {destination, source} & devices.keys():
                width = int(devices[mac]["window_seconds"])
                if hasattr(metadata, "sec"):
                    window = metadata.sec // width
                    stamp = Fraction(metadata.sec) + Fraction(metadata.usec, 10**9 if reader.nano else 10**6)
                else:
                    ticks = (metadata.tshigh << 32) | metadata.tslow
                    window = ticks // (metadata.tsresol * width)
                    stamp = Fraction(ticks, metadata.tsresol)
                if timing:
                    timestamp_counts[mac, window][stamp] += 1
                if protocols:
                    protocol_counts[mac, window][bucket] += 1
                expected[mac, window][0] += 1
                expected[mac, window][1] += len(data)
                histograms[mac, window][len(data)] += 1
                if mac == source:
                    expected[mac, window][2] += 1
                    expected[mac, window][4] += len(data)
                    if observation is not None:
                        destination_ip, port, names = observation
                        state = target_expected[mac, window]
                        if destination_ip is not None:
                            state[0].add(destination_ip)
                        if port is not None:
                            state[1].add(port)
                        if names is not None:
                            state[2] += 1
                            state[3].update(names)
                if mac == destination:
                    expected[mac, window][3] += 1
                    expected[mac, window][5] += len(data)
    if actual != dict(expected):
        raise ValueError("Features differ from raw packet/window aggregation")
    for key, values in target_actual.items():
        ips, ports, queries, names = target_expected[key]
        if values != [len(ips), len(ports), queries, len(names)]:
            raise ValueError("DNS/target counts differ from independent raw headers/questions")
    for key, counts in protocol_counts.items():
        if not all(math.isclose(value, counts[field] / expected[key][0], rel_tol=0, abs_tol=1e-12)
                   for field, value in zip(PROTOCOL_FEATURES, protocol_actual[key])):
            raise ValueError("Protocol fractions differ from raw Ethernet/IP headers")
    for key, histogram in histograms.items():
        count, size = expected[key][:2]
        mean = size / count
        variance = math.fsum(frequency * (length - mean) ** 2 for length, frequency in histogram.items()) / count
        minimum, maximum, deviation = size_statistics[key]
        if (minimum, maximum) != (min(histogram), max(histogram)):
            raise ValueError("Packet size extrema differ from raw frames")
        if not math.isclose(deviation, math.sqrt(variance), rel_tol=1e-12, abs_tol=1e-9):
            raise ValueError("Packet size deviation differs from raw frames")
    active = Counter(mac for mac, window in actual)
    for key, counts in timestamp_counts.items():
        ordered = sorted(counts)
        gaps = Counter({Fraction(0): sum(counts.values()) - len(counts)})
        gaps.update(right - left for left, right in zip(ordered, ordered[1:]))
        gaps += Counter()
        total = sum(gaps.values())
        mean = sum(gap * frequency for gap, frequency in gaps.items()) / total if total else Fraction(0)
        variance = sum(frequency * (gap - mean) ** 2 for gap, frequency in gaps.items()) / total if total else 0
        expected_timing = [ordered[-1] - ordered[0], min(gaps) if gaps else 0,
                           max(gaps) if gaps else 0, mean, math.sqrt(variance)]
        if not all(math.isclose(value, float(expected), rel_tol=1e-12, abs_tol=1e-9)
                   for value, expected in zip(timing_actual[key], expected_timing)):
            raise ValueError("Timing statistics differ from raw timestamp histograms")
    if active != Counter({mac: int(row["active_windows"]) for mac, row in devices.items()}):
        raise ValueError("Active windows differ from inventory")
    for mac, row in devices.items():
        sent = sum(values[2] for (address, window), values in actual.items() if address == mac)
        received = sum(values[3] for (address, window), values in actual.items() if address == mac)
        if sent != int(row["sent"]) or received != int(row["received"]):
            raise ValueError("Direction totals differ from inventory")
    return {"capture": capture.stem, "raw_packets": packets, "labelled_macs": len(devices),
            "feature_schema": "window-features-v6-dns-target" if dns_targets else (
                "window-features-v5-protocol" if protocols else (
                    "window-features-v4-timing" if timing else "window-features-v3-size")),
            "feature_rows": len(actual), "features_sha256": hashlib.sha256(features.read_bytes()).hexdigest(),
            "checks": "raw-header counts/bytes in both directions, size histograms for min/max/population std, means, labels, UTC alignment, uniqueness, inventory coverage and direction totals" +
                      ("; independent rational timestamp/gap histograms for all timing columns" if timing else "") +
                      ("; independent raw Ethernet/VLAN/LLC-SNAP/IPv4 protocol counts and fraction normalization" if protocols else "") +
                      ("; independent outbound IPv4 destinations, TCP/UDP port sets, complete uncompressed UDP/53 query questions" if dns_targets else "")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("capture", type=Path)
    parser.add_argument("features", type=Path)
    parser.add_argument("inventory", type=Path)
    args = parser.parse_args()
    print(json.dumps(validate(args.capture, args.features, args.inventory)))
