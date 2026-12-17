"""Measure coverage on the reserved UTC development interval, one device at a time."""
import hashlib
import json
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from final_data import read_json
from iotraffic_windows import aggregate_ranges, export_month
from unpack_iotraffic import PLAN_SHA, RAW, ROOT, digest, load_plan, member_name


NAME = "extended-development-v1"
DATA = ROOT / "data/processed" / NAME
COVERAGE = ROOT / f"reports/{NAME}-coverage.json"


def bounds(plan):
    start, end = plan["development_reserved_utc"]
    if (start, end) != ("2016-10-15", "2017-01-01"):
        raise ValueError("Unexpected development period")
    return tuple(int(datetime.fromisoformat(day).replace(tzinfo=UTC).timestamp()) for day in (start, end))


def export_days(windows, device, folder, plan):
    by_day = defaultdict(dict)
    for minute, window in windows.items():
        day = datetime.fromtimestamp(minute * 60, UTC).date().isoformat()
        by_day[day][minute] = window
    result = {}
    for day, group in sorted(by_day.items()):
        path = folder / f"{device}-{day}.npz"
        stats = export_month(group, path, plan)
        with np.load(path, allow_pickle=False) as data:
            x = data["x"]
        stats["sent"] = int(x[:, 3].sum())
        stats["received"] = int(x[:, 4].sum())
        stats["dense"] = int((x[:, 0] > plan["echo_packets_gt"]).sum())
        result[day] = stats
    return result


def prepare():
    if COVERAGE.exists() or DATA.exists():
        raise FileExistsError("Preserve development tables and coverage")
    plan = load_plan()
    interval = bounds(plan)
    receipt = read_json(RAW / "manifest.json")
    if receipt["archive_sha256"] != plan["archive"]["sha256"]:
        raise ValueError("Unexpected archive")
    records, summary = {}, {}
    with TemporaryDirectory(dir=DATA.parent) as tmp:
        stage = Path(tmp) / "days"
        stage.mkdir()
        for device, label in (plan["known"] | plan["reference_unknown"]).items():
            entry = receipt["files"][device]
            path = RAW / entry["file"]
            name, addr = member_name(path.name)
            if (path.parent != RAW or name != device or digest(path) != entry["sha256"]
                    or hashlib.sha256(addr).hexdigest() != plan["device_id_sha256"][device]):
                raise ValueError("Unexpected capture or device")
            print("Reading", device, flush=True)
            windows = aggregate_ranges(path, addr, {NAME: interval})[NAME]
            days = export_days(windows, device, stage, plan)
            del windows
            records[device] = {"label": label, "sha256": entry["sha256"], "days": days}
            usable = [day for day, d in days.items() if d["kept"]]
            summary[device] = {"days": len(usable), "both_directions": sum(
                bool(d["sent"] and d["received"]) for d in days.values()),
                "kept": sum(d["kept"] for d in days.values()),
                "dense": sum(d["dense"] for d in days.values()),
                "first_last": [usable[0], usable[-1]] if usable else [],
                "daily_kept": {k: d["kept"] for k, d in days.items()}}
            print(device, len(usable), summary[device]["kept"], summary[device]["dense"], flush=True)
        manifest = stage / "manifest.json"
        manifest.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8", newline="\n")
        report = {"experiment": NAME, "plan_sha256_lf": PLAN_SHA, "manifest_sha256": digest(manifest),
                  "development_utc": plan["development_reserved_utc"], "devices": summary}
        stage.rename(DATA)
        with COVERAGE.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(report, stream, indent=2)
            stream.write("\n")


if __name__ == "__main__":
    prepare()
