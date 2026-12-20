"""Check coverage of a new labelled collection without loading a classifier."""
import hashlib
import json
import re
from datetime import UTC, date, datetime

import numpy as np

from iotraffic_windows import SCHEMAS, aggregate_ranges
from unpack_iotraffic import ROOT, digest


NAME = "paired-rf-validation-v1"
PLAN = ROOT / f"configs/{NAME}.json"
SHA = "e1c3feb1cb39996665d8d0ec648fa16101a857f8a218a4ac4b13409cdb52a0ea"
RAW = ROOT / "data/raw" / NAME
ECHO = "Amazon Echo"


def load_plan():
    raw = PLAN.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("Changed paired RF plan")
    plan = json.loads(raw)
    if tuple(plan["features"]) != SCHEMAS[plan["feature_schema"]][0]:
        raise ValueError("Unexpected numeric feature order")
    return plan


def recordings(folder, manifest, plan):
    start, end = (date.fromisoformat(d) for d in manifest["period_utc"])
    if not date.fromisoformat(plan["capture"]["earliest_utc"]) <= start < end:
        raise ValueError("Ineligible capture period")
    if not manifest["source"].strip() or not manifest["recordings"]:
        raise ValueError("Missing source or recordings")
    bounds = tuple(int(datetime.combine(d, datetime.min.time(), UTC).timestamp()) for d in (start, end))
    labels = plan["known_classes"] + plan["unknown_classes"]
    seen, assigned, entries = set(), {}, []
    for item in manifest["recordings"]:
        label, filename = item["label"], item["file"]
        if label not in labels or not re.fullmatch(r"[a-zA-Z0-9_-]+\.pcap(ng)?", filename):
            raise ValueError("Unexpected label or recording name")
        path = folder / filename
        address = bytes.fromhex(item["mac"].replace(":", ""))
        if len(address) != 6 or assigned.setdefault(address, label) != label:
            raise ValueError("Invalid or conflicting device label")
        sha = item["sha256"]
        if path.resolve().parent != folder.resolve() or sha in seen or digest(path) != sha:
            raise ValueError("Untrusted, duplicate or changed recording")
        seen.add(sha)
        entries.append((label, path, address))
    minutes = {}
    for label, path, address in entries:
        windows = aggregate_ranges(path, address, {"capture": bounds}, strict=True)["capture"]
        times = [t for t in sorted(windows)[1:-1]
                 if len(windows[t].times) >= plan["capture"]["minimum_packets"]]
        previous = minutes.setdefault(address, set())
        if not previous.isdisjoint(times):
            raise ValueError("Repeated device minute")
        previous.update(times)
        x = np.asarray([windows[t].features() for t in times], dtype=float).reshape(-1, len(plan["features"]))
        yield label, x, np.asarray(times, dtype=np.int64)


def coverage(plan, streams):
    support = dict.fromkeys(plan["known_classes"] + plan["unknown_classes"], 0)
    dense = 0
    for label, x, _ in streams:
        support[label] += len(x)
        if label == ECHO:
            dense += int((x[:, 0] > plan["echo_check"]["packets_gt"]).sum())
    rules = plan["capture"]
    gaps = {k: rules["minimum_windows_per_class"] - n for k, n in support.items()
            if n < rules["minimum_windows_per_class"]}
    missing = max(0, rules["minimum_dense_echo"] - dense)
    return {"support": support, "dense_echo": dense, "missing_windows": gaps,
            "missing_dense_echo": missing, "sufficient": not gaps and not missing}


def main():
    plan = load_plan()
    path = RAW / "manifest.json"
    if not path.is_file():
        raise SystemExit(f"Missing labelled collection: {path}")
    raw = path.read_bytes()
    result = coverage(plan, recordings(RAW, json.loads(raw), plan))
    print(json.dumps(dict(result, manifest_sha256=hashlib.sha256(raw).hexdigest()), indent=2))
    return 0 if result["sufficient"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
