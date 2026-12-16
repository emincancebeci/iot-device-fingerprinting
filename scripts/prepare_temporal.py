"""Check a later UNSW archive and create independently verified v5 features."""
import argparse
import csv
import hashlib
import json
import runpy
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

import final_data as files

ROOT = files.ROOT
PLAN = ROOT / "configs/temporal-check-v1.json"
DAYS = ("16-09-26", "16-09-27")


def paths(day):
    if day not in DAYS:
        raise ValueError("Unexpected follow-up day")
    return (ROOT / f"data/processed/{day}-temporal-check-v1.csv",
            ROOT / f"reports/temporal-check-v1-{day}-features.json")


def verify_archive(entry, *, max_bytes=1_000_000_000):
    day = entry["id"]
    archive = ROOT / f"data/raw/{day}.tar.gz"
    raw = ROOT / f"data/raw/{day}/{day}.pcap"
    if archive.stat().st_size != entry["expected_bytes"]:
        raise ValueError("Unexpected archive size")
    with tarfile.open(archive, "r:gz") as package:
        member, = [m for m in package if m.isfile() and Path(m.name).name == raw.name]
        if not 0 < member.size < max_bytes:
            raise ValueError("Unexpected PCAP size")
        if not raw.exists():
            raw.parent.mkdir(exist_ok=True)
            with package.extractfile(member) as src, raw.open("xb") as dst:
                shutil.copyfileobj(src, dst)
        with package.extractfile(member) as src:
            if hashlib.file_digest(src, "sha256").hexdigest() != files.digest(raw):
                raise ValueError("Extracted file differs from archive")
    return raw, files.digest(archive)


def prepare(day):
    features, manifest = paths(day)
    if features.exists() or manifest.exists():
        raise FileExistsError("Preserve the existing follow-up files")
    revision = files.revision()
    plan = files.read_json(PLAN)
    decision = files.frozen_decision()
    if (plan["freeze_sha256_lf"] != files.FREEZE_SHA256_LF or
            files.digest(files.LABELS) != decision["device_list_sha256"]):
        raise ValueError("Decision or label mapping changed")
    entry, = [item for item in plan["archives"] if item["id"] == day]
    raw, archive_hash = verify_archive(entry)
    export_checked(raw, features, manifest, decision, revision, entry["url"], archive_hash)


def export_checked(raw, features, manifest, decision, revision, url, archive_hash):
    day = raw.stem
    with TemporaryDirectory() as folder:
        table, inventory = Path(folder) / "rows.csv", Path(folder) / "inventory.csv"
        subprocess.run([sys.executable, str(ROOT / "scripts/inspect-pcap.py"), str(raw), "--all",
                        "--timing", "--protocols", "--features-csv", str(table), "--csv", str(inventory)],
                       check=True, stdout=subprocess.DEVNULL)
        print(day, "validating raw frames", flush=True)
        validate = runpy.run_path(str(ROOT / "scripts/validate-features.py"))["validate"]
        result = validate(raw, table, inventory)
        if result["capture"] != day or result["feature_schema"] != decision["feature_schema"]:
            raise ValueError("Unexpected table or feature schema")
        with inventory.open(encoding="utf-8", newline="") as stream:
            devices = list(csv.DictReader(stream))
        result.update(revision=revision, source=url, archive_sha256=archive_hash,
                      raw_sha256=files.digest(raw), device_list_sha256=decision["device_list_sha256"],
                      first_packet_utc=min(row["first_seen_utc"] for row in devices),
                      last_packet_utc=max(row["last_seen_utc"] for row in devices))
        with features.open("xb") as dst:
            dst.write(table.read_bytes())
        with manifest.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(result, stream, indent=2)
            stream.write("\n")
    print(day, result["feature_rows"], "rows verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("day", choices=DAYS)
    prepare(parser.parse_args().day)
