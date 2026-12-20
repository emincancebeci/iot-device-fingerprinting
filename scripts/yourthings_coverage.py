"""Inventory the April 10 YourThings capture without scoring or retaining identifiers."""
import csv
import hashlib
import json
import mmap
import re
from collections import Counter, defaultdict
from datetime import UTC, datetime
from ipaddress import IPv4Address
from pathlib import Path
from struct import Struct


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/yourthings-2018-04-10"
MAPPING_SHA = "5c390f9337872b5b7d59b32ff698c0b9fcc0842a15aafd37c36aa1e2e816fc30"
START = int(datetime(2018, 4, 10, tzinfo=UTC).timestamp())
NAMES = ("AmazonEchoGen1", "BelkinWeMoMotionSensor", "BelkinWeMoSwitch",
         "SamsungSmartThingsHub", "TP-LinkWiFiPlug")
HEADER = Struct("<IHHIIII")
PACKET = Struct("<IIII")


def load_mapping(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != MAPPING_SHA:
        raise ValueError("Changed YourThings mapping")
    rows = list(csv.reader(raw.decode("utf-8-sig").splitlines()))
    mapping = {IPv4Address(ip).packed: label for label, ip in rows}
    if len(mapping) != len(rows) or not set(NAMES).issubset(mapping.values()):
        raise ValueError("Incomplete or ambiguous device list")
    return mapping


class Inventory:
    def __init__(self, mapping):
        self.mapping = mapping
        self.addresses = defaultdict(set)
        self.labels = defaultdict(set)
        self.minutes = {"untagged": defaultdict(Counter), "tagged": defaultdict(Counter)}
        self.packets = Counter()
        self.outside = 0

    def read(self, data):
        if len(data) < HEADER.size or HEADER.unpack_from(data) != (0xa1b2c3d4, 2, 4, 0, 0, 65535, 1):
            raise ValueError("Expected YourThings Ethernet PCAP")
        pos = HEADER.size
        while pos < len(data):
            if pos + PACKET.size > len(data):
                raise ValueError("Incomplete packet header")
            second, usec, size, wire = PACKET.unpack_from(data, pos)
            start = pos + PACKET.size
            pos = start + size
            if pos > len(data) or usec >= 1000000 or not 14 <= size == wire <= 65535:
                raise ValueError("Invalid or truncated Ethernet frame")
            if not START <= second < START + 86400:
                self.outside += 1
                continue
            dst, src = data[start:start + 6], data[start + 6:start + 12]
            offset = start + 12
            while data[offset:offset + 2] in (b"\x81\x00", b"\x88\xa8"):
                offset += 4
                if offset + 2 > pos:
                    raise ValueError("Incomplete VLAN header")
            view = "untagged" if offset == start + 12 else "tagged"
            self.packets[view] += 1
            counts = self.minutes[view]
            minute = (second - START) // 60
            counts[src][minute] += 1
            if src != dst:
                counts[dst][minute] += 1
            if data[offset:offset + 2] == b"\x08\x00" and offset + 22 <= pos:
                for loc, mac in ((offset + 14, src), (offset + 18, dst)):
                    label = self.mapping.get(data[loc:loc + 4])
                    if label:
                        self.addresses[label].add(mac)
                        self.labels[mac].add(label)

    def summary(self, name):
        matches = self.addresses[name]
        if not matches:
            return {"status": "unobserved"}
        if len(matches) != 1 or len(self.labels[next(iter(matches))]) != 1:
            return {"status": "ambiguous"}
        mac, = matches
        result = {"status": "unique_in_mapping"}
        for view, by_device in self.minutes.items():
            counts = by_device[mac]
            kept = [counts[m] for m in sorted(counts)[1:-1] if counts[m] >= 5]
            result[view] = {"packets": sum(counts.values()), "kept_minutes": len(kept)}
            if name == "AmazonEchoGen1":
                result[view]["over_217"] = sum(n > 217 for n in kept)
        return result


def read_parts(folder, visit):
    parts = sorted((folder / "10").iterdir())
    if not parts:
        raise ValueError("No capture parts")
    content = hashlib.sha256()
    for path in parts:
        if not re.fullmatch(r"eth1-20180410\.\d{4}\.\d{10}", path.name) or not path.is_file():
            raise ValueError("Unexpected capture part")
        with path.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as data:
            content.update(path.name.encode("ascii") + b"\0" + hashlib.sha256(data).digest())
            visit(data)
    return len(parts), content.hexdigest()


def inventory_day(folder):
    inventory = Inventory(load_mapping(folder / "device_mapping.csv"))
    count, digest = read_parts(folder, inventory.read)
    return inventory, {"date_utc": "2018-04-10", "purpose": "coverage_only", "parts": count,
            "parts_sha256": digest, "mapping_sha256": MAPPING_SHA,
            "packets": inventory.packets, "outside_day": inventory.outside,
            "candidates": {name: inventory.summary(name) for name in NAMES},
            "model_evaluated": False}


def inspect_day(folder):
    return inventory_day(folder)[1]


if __name__ == "__main__":
    print(json.dumps(inspect_day(RAW), indent=2))
