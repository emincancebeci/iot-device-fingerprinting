"""Prepare a separate, independently checked v5 table for the frozen test."""
import argparse
import csv
import hashlib
import json
import runpy
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from training_data import CAPTURES, load_config

ROOT = Path(__file__).resolve().parents[1]
DAY = CAPTURES["test"]
RAW = ROOT / f"data/raw/{DAY}/{DAY}.pcap"
LABELS = ROOT / "data/metadata/List_Of_Devices.txt"
FEATURES = ROOT / f"data/processed/{DAY}-final-test-v1-protocol-features.csv"
MANIFEST = ROOT / "reports/final-test-v1-features.json"
RESULT = ROOT / "reports/final-test-v1.json"
FREEZE = ROOT / "configs/final-test-v1.json"
FREEZE_SHA256_LF = "4277b1bbdd9202ed06a973440808d49b3c443c5e1fa18778e61917b8fb5b3d77"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def revision():
    git = ["git", "-c", f"safe.directory={ROOT.as_posix()}", "-C", str(ROOT)]
    if subprocess.check_output([*git, "status", "--porcelain", "--", "scripts", "configs", "docs/experiment-protocol.md",
                                "reports/final-test-v1-features.json", "reports/final-test-v1.json"]):
        raise ValueError("Commit the evaluation code, decision and any prepared manifest before proceeding")
    return subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()


def frozen_decision():
    def check(path, expected):
        if hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != expected:
            raise ValueError(f"Frozen input changed: {path.name}")

    check(FREEZE, FREEZE_SHA256_LF)
    decision = read_json(FREEZE)
    check(ROOT / "configs/final-evaluation-v1.json", decision["plan_sha256_lf"])
    check(ROOT / "docs/experiment-protocol.md", decision["protocol_sha256_lf"])
    config = load_config(ROOT / "configs/rf-protocol-v1.json")
    if (not decision["frozen_for_final_test"] or decision["features"] != config["features"]
            or any(config[key] != value for key, value in decision["data"].items())):
        raise ValueError("Inconsistent final decision")
    return decision


def compare_baseline(baseline, features):
    with baseline.open(encoding="utf-8", newline="") as old, features.open(encoding="utf-8", newline="") as new:
        for previous, current in zip(csv.reader(old), csv.reader(new), strict=True):
            if previous != current[:len(previous)]:
                raise ValueError("Feature prefix differs from the original v3 table")


def extract_checked(capture, labels, inventory, baseline, output):
    start = perf_counter()
    subprocess.run([sys.executable, str(ROOT / "scripts/inspect-pcap.py"), str(capture), "--all",
                    "--timing", "--protocols", "--device-list", str(labels), "--features-csv", str(output)],
                   check=True, stdout=subprocess.DEVNULL)
    extraction_seconds = perf_counter() - start
    print("Extraction complete. Checking against raw headers and v3 rows.", flush=True)
    validate = runpy.run_path(str(ROOT / "scripts/validate-features.py"))["validate"]
    manifest = validate(capture, output, inventory)
    compare_baseline(baseline, output)
    return dict(manifest, pcap_to_csv_seconds=extraction_seconds, baseline_columns_identical=True)


def prepare():
    if any(path.exists() for path in (RESULT, MANIFEST, FEATURES)):
        raise FileExistsError("Final evaluation artifacts already exist")
    decision = frozen_decision()
    commit = revision()
    baseline = ROOT / f"data/processed/{DAY}-features.csv"
    inventory = ROOT / f"reports/{DAY}-devices.csv"
    record = next(row for row in read_json(ROOT / "reports/window-feature-validation.json") if row["capture"] == DAY)
    if digest(LABELS) != decision["device_list_sha256"] or digest(baseline) != record["features_sha256"]:
        raise ValueError("Device list or v3 features changed")
    raw_sha256 = digest(RAW)
    with TemporaryDirectory() as directory:
        output = Path(directory) / "features.csv"
        manifest = extract_checked(RAW, LABELS, inventory, baseline, output)
        if (manifest["feature_schema"] != decision["feature_schema"] or digest(RAW) != raw_sha256
                or any(manifest[key] != record[key] for key in ("capture", "raw_packets", "feature_rows"))):
            raise ValueError("Independent validation differs from the expected capture or schema")
        manifest.update(revision=commit, freeze_sha256_lf=FREEZE_SHA256_LF, raw_sha256=raw_sha256,
                        device_list_sha256=digest(LABELS), inventory_sha256=digest(inventory),
                        baseline_sha256=record["features_sha256"])
        with FEATURES.open("xb") as target:
            target.write(output.read_bytes())
        with MANIFEST.open("x", encoding="utf-8", newline="\n") as target:
            json.dump(manifest, target, indent=2, allow_nan=False)
            target.write("\n")
    print(f"Verified {manifest['feature_rows']} rows. No model was run.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true", required=True)
    parser.parse_args()
    prepare()
