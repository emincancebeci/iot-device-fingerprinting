"""Run provisional device/window inference on a local Ethernet capture."""
import argparse
import csv
import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import joblib
import numpy as np

from open_set import class_probabilities
from probability_calibration import temperature_scale
from training_data import CAPTURES, SCHEMAS

ROOT = Path(__file__).resolve().parents[1]
DECISION = ROOT / "reports/calibration-v1-decision.json"


def check_capture(capture):
    path = capture.resolve(strict=True)
    if CAPTURES["test"] in str(capture) or CAPTURES["test"] in str(path):
        raise ValueError("The reserved test capture is excluded from development analysis")
    if not path.is_file():
        raise ValueError("Expected a capture file")
    return path


def load_candidate():
    decision = json.loads(DECISION.read_text(encoding="utf-8"))
    schema = decision["feature_schema"]
    if schema != "window-features-v5-protocol" or tuple(decision["features"]) != SCHEMAS[schema][0]:
        raise ValueError("Unsupported feature schema")
    if decision["method"] != "temperature" or not 0 <= decision["threshold"] <= 1:
        raise ValueError("Unsupported rejection policy")
    contents = (ROOT / decision["model_path"]).read_bytes()
    if hashlib.sha256(contents).hexdigest() != decision["model_sha256"]:
        raise ValueError("Local model differs from the saved candidate")
    bundle = joblib.load(io.BytesIO(contents))
    config = bundle["config"]
    if (bundle["features"] != decision["features"] or config["feature_schema"] != schema
            or bundle["temperature"] != decision["temperature"]
            or bundle["probability_column_labels"] != decision["probability_column_labels"]):
        raise ValueError("Local model and decision metadata disagree")
    return decision, bundle


def score_windows(rows, decision, bundle):
    if not rows:
        return []
    config = bundle["config"]
    boundary = {min(row["window_start_utc"] for row in rows), max(row["window_start_utc"] for row in rows)}
    results, eligible, features = [], [], []
    for row in rows:
        result = {"mac": row["mac"], "window_start_utc": row["window_start_utc"],
                  "packet_count": int(row["packet_count"]), "status": None,
                  "label": None, "confidence": None}
        results.append(result)
        if config["drop_boundary_windows"] and result["window_start_utc"] in boundary:
            result["status"] = "boundary_window"
        elif result["packet_count"] < config["minimum_packets"]:
            result["status"] = "insufficient_data"
        else:
            eligible.append(result)
            features.append([float(row[field]) for field in decision["features"]])
    if not eligible:
        return results
    probabilities, columns = class_probabilities(
        bundle["model"], np.asarray(features), bundle["label_encoder"], config["known_classes"])
    if columns != decision["probability_column_labels"]:
        raise ValueError("Model probability columns differ from the saved decision")
    scaled = temperature_scale(probabilities, decision["temperature"])
    for result, index, confidence in zip(eligible, probabilities.argmax(axis=1), scaled.max(axis=1), strict=True):
        accepted = confidence >= decision["threshold"]
        result.update(status="known" if accepted else "unknown_candidate",
                      label=columns[index] if accepted else None, confidence=float(confidence))
    return results


def analyze(capture, decision, bundle):
    with TemporaryDirectory() as directory:
        features = Path(directory) / "features.csv"
        subprocess.run([sys.executable, str(ROOT / "scripts/inspect-pcap.py"), str(capture),
                        "--all", "--unlabelled", "--timing", "--protocols",
                        "--window-seconds", str(bundle["config"]["window_seconds"]),
                        "--features-csv", str(features)], stdout=subprocess.DEVNULL, check=True)
        with features.open(encoding="utf-8", newline="") as stream:
            windows = score_windows(list(csv.DictReader(stream)), decision, bundle)
    return {"candidate": decision["candidate"], "feature_schema": decision["feature_schema"],
            "decision_status": decision["status"], "threshold": decision["threshold"],
            "audit_budgets_passed": decision["audit_budgets_passed"],
            "frozen_for_final_test": decision["frozen_for_final_test"], "windows": windows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--output", type=Path, help="New JSON file; defaults to stdout")
    args = parser.parse_args()
    try:
        capture = check_capture(args.capture)
        if args.output and args.output.exists():
            raise FileExistsError("Output file already exists")
        result = json.dumps(analyze(capture, *load_candidate()), indent=2, allow_nan=False)
        if args.output:
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(result + "\n")
        else:
            print(result)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(2, f"Capture analysis failed: {error}\n")


if __name__ == "__main__":
    main()
