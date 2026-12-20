"""Read one IoTraffic device at a time. Keep only planned UTC months."""
import hashlib
import json
import math
import runpy
from array import array
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scapy.utils import RawPcapReader

from protocol_features import PROTOCOL_FEATURES
from training_data import SCHEMAS
from unpack_iotraffic import NAME, PLAN_SHA, RAW, ROOT, digest, load_plan, member_name


OUTPUT = ROOT / "data/processed" / NAME
BUCKET = runpy.run_path(str(ROOT / "scripts/validate-features.py"))["raw_protocol_bucket"]
NS = 1_000_000_000


class Window:
    def __init__(self):
        self.times = array("Q")
        self.sizes = Counter()
        self.protocols = Counter()
        self.sent = self.received = self.sent_bytes = self.received_bytes = 0

    def add(self, tick, frame, sent, received):
        size = len(frame)
        self.times.append(tick)
        self.sizes[size] += 1
        self.protocols[BUCKET(frame)] += 1
        if sent:
            self.sent += 1
            self.sent_bytes += size
        if received:
            self.received += 1
            self.received_bytes += size

    def features(self):
        n = len(self.times)
        size = sum(k * v for k, v in self.sizes.items())
        squares = sum(k * k * v for k, v in self.sizes.items())
        ordered = sorted(self.times)
        gaps = [(right - left) / NS for left, right in zip(ordered, ordered[1:])] or [0.0]
        mean = math.fsum(gaps) / len(gaps)
        std = math.sqrt(math.fsum((gap - mean) ** 2 for gap in gaps) / len(gaps))
        return [n, size, size / n, self.sent, self.received, self.sent_bytes, self.received_bytes,
                min(self.sizes), max(self.sizes), math.sqrt(n * squares - size * size) / n,
                (ordered[-1] - ordered[0]) / NS, min(gaps), max(gaps), mean, std,
                *(self.protocols[field] / n for field in PROTOCOL_FEATURES)]


def period_bounds(month):
    year, number = map(int, month.split("-"))
    start = datetime(year, number, 1, tzinfo=UTC)
    end = datetime(year + number // 12, number % 12 + 1, 1, tzinfo=UTC)
    return int(start.timestamp()), int(end.timestamp())


def aggregate(path, address, periods):
    return aggregate_ranges(path, address, {month: period_bounds(month) for month in periods})


def aggregate_ranges(path, address, bounds, *, strict=False):
    windows = {month: defaultdict(Window) for month in bounds}
    with RawPcapReader(str(path)) as reader:
        for frame, info in reader:
            if hasattr(info, "sec"):
                seconds = info.sec
                ns = info.usec * (1 if reader.nano else 1000)
            else:
                seconds, fraction = divmod((info.tshigh << 32) | info.tslow, info.tsresol)
                ns = (fraction * NS) // info.tsresol
            for month, (start, end) in bounds.items():
                if start <= seconds < end:
                    break
            else:
                if strict:
                    raise ValueError("Packet outside declared capture period")
                continue
            if getattr(info, "linktype", getattr(reader, "linktype", None)) != 1 or len(frame) < 14:
                raise ValueError("Expected Ethernet frames")
            sent, received = frame[6:12] == address, frame[:6] == address
            if not (sent or received):
                raise ValueError("PCAP contains frames unrelated to its stated device")
            windows[month][seconds // 60].add((seconds % 60) * NS + ns, frame, sent, received)
    return windows


def export_month(windows, path, plan):
    minutes = sorted(windows)
    inner = minutes[1:-1]
    kept = [t for t in inner if len(windows[t].times) >= plan["minimum_packets"]]
    width = len(SCHEMAS[plan["feature_schema"]][0])
    matrix = np.array([windows[t].features() for t in kept], dtype=float).reshape(-1, width)
    np.savez(path, x=matrix, minutes=np.asarray(kept, dtype=np.int64))
    return {"packets": sum(len(w.times) for w in windows.values()), "active": len(minutes),
            "boundary": len(minutes) - len(inner), "low_count": len(inner) - len(kept),
            "kept": len(kept), "sha256": digest(path)}


def prepare():
    plan = load_plan()
    if OUTPUT.exists():
        raise FileExistsError("Preserve the prepared months")
    receipt = json.loads((RAW / "manifest.json").read_text(encoding="utf-8"))
    if receipt["archive_sha256"] != plan["archive"]["sha256"]:
        raise ValueError("Unexpected archive")
    evidence = {"plan_sha256": PLAN_SHA, "devices": {}}
    with TemporaryDirectory(dir=OUTPUT.parent) as tmp:
        stage = Path(tmp) / "months"
        stage.mkdir()
        for device, expected in plan["device_id_sha256"].items():
            source = receipt["files"][device]
            path = RAW / Path(source["file"]).name
            name, address = member_name(path.name)
            if name != device or hashlib.sha256(address).hexdigest() != expected or digest(path) != source["sha256"]:
                raise ValueError(f"Device or capture digest mismatch for {device}")
            print("Reading", device, flush=True)
            windows = aggregate(path, address, plan["periods_utc"])
            evidence["devices"][device] = {
                "pcap_sha256": source["sha256"],
                "months": {m: export_month(w, stage / f"{device}-{m}.npz", plan) for m, w in windows.items()}}
            del windows
        (stage / "manifest.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        stage.rename(OUTPUT)


if __name__ == "__main__":
    prepare()
