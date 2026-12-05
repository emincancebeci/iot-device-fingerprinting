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


def validate(capture, features, inventory):
    with inventory.open(encoding="utf-8", newline="") as source:
        devices = {row["mac"]: row for row in csv.DictReader(source)
                   if row["device_or_address_type"] not in {"Broadcast", "Multicast", "Unlisted"}}
    actual = {}
    size_statistics = {}
    timing_actual = {}
    with features.open(encoding="utf-8", newline="") as source:
        rows = csv.DictReader(source)
        timing = set(TIMING_FEATURES).issubset(rows.fieldnames)
        if set(TIMING_FEATURES) & set(rows.fieldnames) and not timing:
            raise ValueError("Incomplete timing schema")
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

    expected = defaultdict(lambda: [0, 0, 0, 0, 0, 0])
    histograms = defaultdict(Counter)
    timestamp_counts = defaultdict(Counter)
    packets = 0
    with RawPcapReader(str(capture)) as reader:
        for data, metadata in reader:
            packets += 1
            linktype = getattr(metadata, "linktype", getattr(reader, "linktype", None))
            if linktype != 1 or len(data) < 14:
                raise ValueError("Validation expects complete Ethernet headers")
            destination, source = data[:6].hex(":"), data[6:12].hex(":")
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
                expected[mac, window][0] += 1
                expected[mac, window][1] += len(data)
                histograms[mac, window][len(data)] += 1
                if mac == source:
                    expected[mac, window][2] += 1
                    expected[mac, window][4] += len(data)
                if mac == destination:
                    expected[mac, window][3] += 1
                    expected[mac, window][5] += len(data)
    if actual != dict(expected):
        raise ValueError("Features differ from raw packet/window aggregation")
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
            "feature_schema": "window-features-v4-timing" if timing else "window-features-v3-size",
            "feature_rows": len(actual), "features_sha256": hashlib.sha256(features.read_bytes()).hexdigest(),
            "checks": "raw-header counts/bytes in both directions, size histograms for min/max/population std, means, labels, UTC alignment, uniqueness, inventory coverage and direction totals" +
                      ("; independent rational timestamp/gap histograms for all timing columns" if timing else "")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("capture", type=Path)
    parser.add_argument("features", type=Path)
    parser.add_argument("inventory", type=Path)
    args = parser.parse_args()
    print(json.dumps(validate(args.capture, args.features, args.inventory)))
