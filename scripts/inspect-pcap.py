import argparse
from collections import Counter
from itertools import islice
from pathlib import Path

from scapy.error import Scapy_Exception
from scapy.layers.l2 import Ether
from scapy.utils import PcapReader


def main():
    parser = argparse.ArgumentParser(description="Inspect MAC traffic in a PCAP/PCAPNG sample.")
    parser.add_argument("pcap", type=Path)
    parser.add_argument("--limit", type=int, default=1000)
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
        parser.error(f"Cannot read capture: {error}")

    addresses = sorted(set(sent) | set(received))
    print(f"Reader: {reader_name}")
    print(f"Packets read: {packets} (limit: {args.limit})")
    print(f"Without Ethernet: {without_ethernet}")
    print(f"Unique MAC addresses: {len(addresses)}")
    print(f"{'MAC address':<20} {'Sent':>10} {'Received':>10}")
    for address in addresses:
        print(f"{address:<20} {sent[address]:>10} {received[address]:>10}")


if __name__ == "__main__":
    main()
