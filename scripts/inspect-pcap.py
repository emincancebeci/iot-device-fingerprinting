import argparse
import re
from collections import Counter
from itertools import islice
from pathlib import Path

from scapy.error import Scapy_Exception
from scapy.layers.l2 import Ether
from scapy.utils import PcapReader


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
    parser = argparse.ArgumentParser(description="Inspect MAC traffic in a PCAP/PCAPNG sample.")
    parser.add_argument("pcap", type=Path)
    parser.add_argument("--limit", type=int, default=1000)
    parser.add_argument("--device-list", type=Path, default=(
        Path(__file__).resolve().parents[1] / "data/metadata/List_Of_Devices.txt"
    ))
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be at least 1")
    if not args.pcap.is_file():
        parser.error(f"File not found: {args.pcap}")

    sent = Counter()
    received = Counter()
    packets = 0
    without_ethernet = 0
    try:
        labels = load_labels(args.device_list)
        with PcapReader(str(args.pcap)) as reader:
            reader_name = type(reader).__name__
            for packet in islice(reader, args.limit):
                packets += 1
                if Ether not in packet:
                    without_ethernet += 1
                    continue
                ethernet = packet[Ether]
                sent[ethernet.src] += 1
                received[ethernet.dst] += 1
    except (OSError, ValueError, Scapy_Exception) as error:
        parser.error(f"Cannot read capture or device list: {error}")

    addresses = sorted(set(sent) | set(received))
    print(f"Reader: {reader_name}")
    print(f"Packets read: {packets} (limit: {args.limit})")
    print(f"Without Ethernet: {without_ethernet}")
    print(f"Unique MAC addresses: {len(addresses)}")
    print(f"Matched device MACs: {sum(address in labels for address in addresses)}")
    print(f"{'Device / address type':<40} {'MAC address':<20} {'Sent':>10} {'Received':>10}")
    for address in addresses:
        name = address_name(address, labels)
        print(f"{name:<40} {address:<20} {sent[address]:>10} {received[address]:>10}")


if __name__ == "__main__":
    main()
