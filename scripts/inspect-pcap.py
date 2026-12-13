import argparse
import csv
import math
import re
from collections import Counter, defaultdict
from datetime import UTC, datetime
from itertools import islice
from pathlib import Path

from scapy.error import Scapy_Exception
from scapy.layers.l2 import Dot3, Ether
from scapy.utils import PcapReader
from timing_features import TIMING_FEATURES, timing_statistics
from protocol_features import PROTOCOL_FEATURES, protocol_bucket
from dns_target_features import DNS_TARGET_FEATURES, TargetWindow, outbound_observation


def load_labels(path):
    labels = {}
    previous_name = ""
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        match = re.search(r"(?:[0-9a-f]{2}:){5}[0-9a-f]{2}(?=\s|$)", line, re.I)
        if match is None:
            continue
        name = " ".join(line[:match.start()].split()) or previous_name
        if not name:
            raise ValueError("Device list has a MAC address without a device name")
        address = match.group().lower()
        if address in labels and labels[address] != name:
            raise ValueError(f"Conflicting device names for {address}")
        labels[address] = name
        previous_name = name
    if not labels:
        raise ValueError("Device list contains no MAC labels")
    return labels


def address_name(address, labels):
    if address == "ff:ff:ff:ff:ff:ff":
        return "Broadcast"
    if int(address[:2], 16) & 1:
        return "Multicast"
    return labels.get(address, "Unlisted")


def main():
    parser = argparse.ArgumentParser(description="Inspect MAC traffic in PCAP/PCAPNG files.")
    parser.add_argument("pcap", type=Path)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--limit", type=int, default=1000)
    scope.add_argument("--all", action="store_true", help="Read the entire capture")
    parser.add_argument("--csv", type=Path, help="Save address counts and UTC times")
    parser.add_argument("--features-csv", type=Path, help="Export labelled device/window features")
    parser.add_argument("--unlabelled", action="store_true", help="Export all observed unicast addresses without a device list")
    parser.add_argument("--timing", action="store_true", help="Add v4 within-window timing features")
    parser.add_argument("--protocols", action="store_true", help="Add v5 protocol fractions (requires --timing)")
    parser.add_argument("--dns-targets", action="store_true", help="Add v6 outbound DNS/target counts (requires --protocols)")
    parser.add_argument("--window-seconds", type=int, default=60)
    parser.add_argument("--device-list", type=Path, default=(
        Path(__file__).resolve().parents[1] / "data/metadata/List_Of_Devices.txt"
    ))
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be at least 1")
    if args.window_seconds < 1:
        parser.error("--window-seconds must be at least 1")
    if not args.pcap.is_file():
        parser.error(f"File not found: {args.pcap}")
    outputs = [path.resolve() for path in (args.csv, args.features_csv) if path]
    if any(path in {args.pcap.resolve(), args.device_list.resolve()} for path in outputs):
        parser.error("CSV output must not overwrite the capture or device list")
    if len(outputs) != len(set(outputs)):
        parser.error("Inventory and features must use different output files")
    if args.features_csv and not args.all:
        parser.error("Feature export requires --all to avoid sample-limited windows")
    if args.unlabelled and not args.features_csv:
        parser.error("--unlabelled requires --features-csv")
    if args.unlabelled and args.dns_targets:
        parser.error("--unlabelled does not support --dns-targets")
    if args.protocols and not (args.timing and args.features_csv):
        parser.error("--protocols requires --timing and --features-csv")
    if args.dns_targets and not args.protocols:
        parser.error("--dns-targets requires --protocols")

    sent = Counter()
    received = Counter()
    first_seen = {}
    last_seen = {}
    windows = defaultdict(Counter)
    window_bytes = defaultdict(Counter)
    directions = defaultdict(lambda: [0, 0, 0, 0])
    size_stats = {}
    timestamps = defaultdict(list)
    protocols = defaultdict(Counter)
    targets = defaultdict(TargetWindow)
    packets = 0
    without_ethernet = 0
    try:
        labels = {} if args.unlabelled else load_labels(args.device_list)
        with PcapReader(str(args.pcap)) as reader:
            reader_name = type(reader).__name__
            for packet in islice(reader, None if args.all else args.limit):
                packets += 1
                ethernet = packet.getlayer(Ether) or packet.getlayer(Dot3)
                if ethernet is None:
                    without_ethernet += 1
                    continue
                sent[ethernet.src] += 1
                received[ethernet.dst] += 1
                window = int(packet.time // args.window_seconds)
                bucket = protocol_bucket(ethernet) if args.protocols else None
                if args.dns_targets and ethernet.src in labels:
                    targets[ethernet.src, window].add(outbound_observation(ethernet))
                for address in {ethernet.src, ethernet.dst}:
                    first_seen[address] = min(first_seen.get(address, packet.time), packet.time)
                    last_seen[address] = max(last_seen.get(address, packet.time), packet.time)
                    windows[address][window] += 1
                    include = not (int(address[:2], 16) & 1) if args.unlabelled else address in labels
                    if args.features_csv and include:
                        if args.protocols:
                            protocols[address, window][bucket] += 1
                        if args.timing:
                            timestamps[address, window].append(packet.time)
                        size = len(packet.original)
                        window_bytes[address][window] += size
                        stats = size_stats.setdefault((address, window), [size, size, 0])
                        stats[0] = min(stats[0], size)
                        stats[1] = max(stats[1], size)
                        stats[2] += size * size
                        direction = directions[address, window]
                        if address == ethernet.src:
                            direction[0] += 1
                            direction[2] += size
                        if address == ethernet.dst:
                            direction[1] += 1
                            direction[3] += size
    except (OSError, ValueError, Scapy_Exception) as error:
        parser.error(f"Cannot read capture or device list: {error}")

    if args.unlabelled and packets > 0 and packets == without_ethernet:
        parser.error("Capture has no Ethernet frames for device analysis")

    addresses = sorted(set(sent) | set(received))
    print(f"Reader: {reader_name}")
    print(f"Packets read: {packets} (limit: {'all' if args.all else args.limit})")
    print(f"Without Ethernet: {without_ethernet}")
    print(f"Unique MAC addresses: {len(addresses)}")
    print(f"Matched device MACs: {sum(address in labels for address in addresses)}")
    span = 0
    if windows:
        span = max(max(counts) for counts in windows.values()) - min(min(counts) for counts in windows.values()) + 1
    print(f"Window seconds: {args.window_seconds}; capture span windows: {span}")
    print(f"{'Device / address type':<40} {'MAC address':<20} {'Sent':>10} {'Received':>10} {'Active':>8} {'>=10':>8} {'First seen (UTC)':<32} Last seen (UTC)")
    rows = []
    for address in addresses:
        name = address_name(address, labels)
        first = datetime.fromtimestamp(float(first_seen[address]), UTC).isoformat(timespec="microseconds")
        last = datetime.fromtimestamp(float(last_seen[address]), UTC).isoformat(timespec="microseconds")
        counts = windows[address].values()
        active = len(windows[address])
        qualified = [sum(count >= threshold for count in counts) for threshold in (5, 10, 20)]
        rows.append([name, address, sent[address], received[address], first, last,
                     args.window_seconds, span, active, *qualified])
        print(f"{name:<40} {address:<20} {sent[address]:>10} {received[address]:>10} {active:>8} {qualified[1]:>8} {first} {last}")
    if args.csv:
        try:
            args.csv.parent.mkdir(parents=True, exist_ok=True)
            with args.csv.open("w", newline="", encoding="utf-8") as output:
                writer = csv.writer(output)
                writer.writerow([
                    "device_or_address_type", "mac", "sent", "received",
                    "first_seen_utc", "last_seen_utc", "window_seconds", "capture_span_windows",
                    "active_windows", "windows_ge_5_packets", "windows_ge_10_packets", "windows_ge_20_packets",
                ])
                writer.writerows(rows)
        except OSError as error:
            parser.error(f"Cannot write CSV: {error}")
        print(f"CSV saved: {args.csv}")
    if args.features_csv:
        try:
            args.features_csv.parent.mkdir(parents=True, exist_ok=True)
            with args.features_csv.open("w", newline="", encoding="utf-8") as output:
                writer = csv.writer(output)
                writer.writerow([
                    "capture_id", "mac", "device_label", "window_start_utc", "window_seconds",
                    "packet_count", "captured_bytes", "mean_packet_bytes",
                    "sent_packets", "received_packets", "sent_bytes", "received_bytes",
                    "min_packet_bytes", "max_packet_bytes", "std_packet_bytes",
                ] + (list(TIMING_FEATURES) if args.timing else [])
                  + (list(PROTOCOL_FEATURES) if args.protocols else [])
                  + (list(DNS_TARGET_FEATURES) if args.dns_targets else []))
                for address in sorted(window_bytes):
                    for window, size in sorted(window_bytes[address].items()):
                        count = windows[address][window]
                        start = datetime.fromtimestamp(window * args.window_seconds, UTC).isoformat()
                        smallest, largest, sum_squares = size_stats[address, window]
                        deviation = math.sqrt(count * sum_squares - size * size) / count
                        writer.writerow([args.pcap.stem, address, labels.get(address, ""), start,
                                         args.window_seconds, count, size, size / count,
                                         *directions[address, window], smallest, largest, deviation,
                                         *(timing_statistics(timestamps[address, window]) if args.timing else []),
                                         *([protocols[address, window][field] / count for field in PROTOCOL_FEATURES]
                                           if args.protocols else []),
                                         *(targets[address, window].values() if args.dns_targets else [])])
        except OSError as error:
            parser.error(f"Cannot write features: {error}")
        print(f"Features saved: {args.features_csv}")


if __name__ == "__main__":
    main()
