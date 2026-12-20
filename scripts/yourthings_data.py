"""Build v5 windows for the fixed YourThings subset. No models are loaded here."""
import json
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

import paired_capture
import yourthings_coverage as source
from final_data import ROOT, digest, revision
from iotraffic_windows import Window
from transfer_data import checked_json


NAME = "yourthings-transfer-v1"
PLAN_SHA = "4979a089df5996308feb971e99a9a0cd1f9ea1b2553b09154c91387dbccb10fd"
TABLE = ROOT / f"data/processed/{NAME}.npz"
RECEIPT = ROOT / f"reports/{NAME}-features.json"


def inputs():
    plan = checked_json(ROOT / f"configs/{NAME}.json", PLAN_SHA)
    paired = paired_capture.load_plan()
    coverage = checked_json(ROOT / "reports/yourthings-2018-04-10-coverage.json", plan["coverage_sha256_lf"])
    labels = plan["known_proxies"] | plan["unknown_proxies"]
    if (plan["paired_plan_sha256_lf"] != paired_capture.SHA or plan["view"] != "untagged"
            or plan["date_utc"] != coverage["date_utc"] or tuple(labels) != source.NAMES
            or not set(plan["known_proxies"].values()) <= set(paired["known_classes"])
            or not set(plan["unknown_proxies"].values()) <= set(paired["unknown_classes"])):
        raise ValueError("Changed source or proxy mapping")
    return plan, paired, coverage


def device_map(inventory):
    mapped = {}
    for name in source.NAMES:
        if inventory.summary(name)["status"] != "unique_in_mapping":
            raise ValueError(f"Missing or ambiguous mapping for {name}")
        address, = inventory.addresses[name]
        mapped[address] = name
    return mapped


def collect(data, mapped, windows):
    # Only after the first pass has checked the PCAP framing and device mapping.
    pos = source.HEADER.size
    while pos < len(data):
        second, usec, size, _ = source.PACKET.unpack_from(data, pos)
        start = pos + source.PACKET.size
        pos = start + size
        if data[start + 12:start + 14] in (b"\x81\x00", b"\x88\xa8"):
            continue
        src, dst = mapped.get(data[start + 6:start + 12]), mapped.get(data[start:start + 6])
        if src is None and dst is None:
            continue
        minute, seconds = divmod(second - source.START, 60)
        tick = seconds * 1_000_000_000 + usec * 1000
        if src:
            windows[src][minute].add(tick, data[start:pos], True, src == dst)
        if dst and dst != src:
            windows[dst][minute].add(tick, data[start:pos], False, True)


def table(group, expected, minimum):
    if {m: len(win.times) for m, win in group.items()} != dict(expected):
        raise ValueError("Window counts differ from the original inventory")
    kept = [m for m in sorted(group)[1:-1] if len(group[m].times) >= minimum]
    if not kept:
        raise ValueError("No eligible minutes")
    return np.asarray([group[m].features() for m in kept]), np.asarray(kept, dtype=np.int64)


def prepare():
    if TABLE.exists() or RECEIPT.exists():
        raise FileExistsError("Preserve existing YourThings tables and provenance")
    commit = revision()
    plan, paired, coverage = inputs()
    inventory, actual = source.inventory_day(source.RAW)
    if actual != coverage or actual["outside_day"]:
        raise ValueError("YourThings coverage or recording changed")
    mapped = device_map(inventory)
    print("Verified capture and five unique device mappings", flush=True)
    windows = {name: defaultdict(Window) for name in source.NAMES}
    count, sha = source.read_parts(source.RAW, lambda data: collect(data, mapped, windows))
    if count != coverage["parts"] or sha != coverage["parts_sha256"]:
        raise ValueError("Capture changed between passes")
    arrays, support = {}, {}
    for address, name in mapped.items():
        expected = inventory.minutes[plan["view"]][address]
        x, minutes = table(windows[name], expected, paired["capture"]["minimum_packets"])
        arrays[name], arrays[name + "_minutes"] = x, minutes
        support[name] = len(x)
    with TemporaryDirectory(dir=TABLE.parent) as tmp:
        staged = Path(tmp) / TABLE.name
        np.savez(staged, **arrays)
        receipt = {"experiment": NAME, "revision": commit, "plan_sha256_lf": PLAN_SHA,
                   "parts_sha256": sha, "table_sha256": digest(staged), "support": support,
                   "schema": paired["feature_schema"], "features": paired["features"], "view": plan["view"]}
        staged.rename(TABLE)
    with RECEIPT.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(receipt, stream, indent=2)
        stream.write("\n")
    print(support)


if __name__ == "__main__":
    prepare()
