"""Prepare only the new development captures in the thirteen-day experiment."""
import argparse
import hashlib

import final_data as files
from prepare_temporal import export_checked, verify_archive

ROOT = files.ROOT
NAME = "thirteen-day-v1"
PLAN = ROOT / f"configs/{NAME}.json"
PLAN_SHA256 = "81bd60d83ad8df8daa8568f18f0eb9ad9f2a8544fb5ef8af60d1b97e2998de6e"
DAYS = ("16-09-28", "16-09-29", "16-09-30", *(f"16-10-{i:02}" for i in range(1, 12)))


def load_plan():
    if hashlib.sha256(PLAN.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != PLAN_SHA256:
        raise ValueError("Changed development plan")
    plan = files.read_json(PLAN)
    if (plan["train"] != ["16-09-23", *DAYS[:-2]]
            or (plan["known_calibration"], plan["validation"]) != DAYS[-2:]
            or tuple(plan["archive_bytes"]) != DAYS):
        raise ValueError("Unexpected day roles")
    return plan


def paths(day):
    if day not in DAYS:
        raise ValueError("Only the new development days are permitted")
    return (ROOT / f"data/processed/{day}-{NAME}.csv",
            ROOT / f"reports/{NAME}-{day}-features.json")


def prepare(day, revision):
    features, manifest = paths(day)
    if features.exists() or manifest.exists():
        raise FileExistsError("Preserve previous development outputs")
    plan = load_plan()
    decision = files.frozen_decision()
    if files.digest(files.LABELS) != decision["device_list_sha256"]:
        raise ValueError("Device mapping has changed")
    url = plan["archive_base"] + day + ".tar.gz"
    entry = {"id": day, "expected_bytes": plan["archive_bytes"][day]}
    raw, archive_hash = verify_archive(entry, max_bytes=3_000_000_000)
    print(day, "extracting v5", flush=True)
    export_checked(raw, features, manifest, decision, revision, url, archive_hash)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("day", choices=DAYS)
    args = parser.parse_args()
    prepare(args.day, files.revision())
