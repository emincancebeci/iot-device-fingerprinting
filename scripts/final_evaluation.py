"""Score the frozen RF once on the independently validated final table."""
import argparse
import csv
import json
import platform
import runpy
from collections import Counter
from datetime import datetime, timedelta
from importlib.metadata import version

import numpy as np
from sklearn.metrics import classification_report, confusion_matrix

import final_data as files
from open_set import evaluate
from rehearse_evaluation import load_plan, model_latency, score


def select_windows(rows, decision, validation_end):
    return select_capture_windows(rows, decision, validation_end, files.DAY)


def select_capture_windows(rows, decision, validation_end, capture):
    rules = decision["data"]
    known, unknown = rules["known_classes"], rules["unknown_test_classes"]
    width = rules["window_seconds"]
    known_rows, unknown_rows = [], []
    groups = {label: known_rows for label in known} | {label: unknown_rows for label in unknown}
    discarded, counts = Counter(), Counter()
    keys, starts = set(), []
    for row in rows:
        stamp = datetime.fromisoformat(row["window_start_utc"])
        if (row["capture_id"] != capture or int(row["window_seconds"]) != width
                or stamp.utcoffset() != timedelta(0) or stamp.timestamp() % width or stamp < validation_end):
            raise ValueError("Unexpected capture, misaligned time or development overlap")
        key = row["mac"], stamp
        if key in keys:
            raise ValueError("Duplicate device/window")
        keys.add(key)
        starts.append(stamp)
    boundaries = {min(starts), max(starts)}
    for row, stamp in zip(rows, starts, strict=True):
        label = row["device_label"]
        if label not in groups:
            discarded["outside_test_classes"] += 1
        elif rules["drop_boundary_windows"] and stamp in boundaries:
            discarded["boundary"] += 1
        elif int(row["packet_count"]) < rules["minimum_packets"]:
            discarded["low_packet_count"] += 1
        else:
            groups[label].append(row)
            counts[label] += 1
    if set(counts) != set(groups):
        raise ValueError("Missing support for a frozen test class")

    def group(ordered):
        matrix = np.array([[float(row[key]) for key in decision["features"]] for row in ordered])
        if not np.isfinite(matrix).all() or (matrix < 0).any():
            raise ValueError("Invalid numeric features")
        return matrix, np.array([row["device_label"] for row in ordered])

    summary = {"class_counts": dict(counts),
               "discarded": dict(discarded), "first_window_utc": min(starts).isoformat(),
               "last_window_utc": max(starts).isoformat()}
    return group(known_rows), group(unknown_rows), summary


def measure(bundle, decision, known, unknown):
    x, labels = known
    u, devices = unknown
    classes = decision["data"]["known_classes"]
    predicted, scores = score(bundle, decision, x)
    other, other_scores = score(bundle, decision, u)
    metrics = evaluate(labels, predicted, scores, devices, other, other_scores, decision["threshold"], classes)
    before = classification_report(labels, predicted, labels=classes, output_dict=True, zero_division=0)
    metrics["known_before_rejection"] = before
    metrics["known_confusion_labels_before_rejection"] = classes
    metrics["known_confusion_matrix_before_rejection"] = confusion_matrix(labels, predicted, labels=classes).tolist()
    study = bundle["study"]
    budgets = {"global_limit": study["maximum_selection_known_false_reject_rate"],
               "class_limit": study["maximum_selection_class_false_reject_rate"]}
    budgets["global_passed"] = metrics["known_false_reject_rate"] <= budgets["global_limit"]
    budgets["failed_classes"] = [name for name, row in metrics["known_rejection_by_class"].items()
                                 if row["false_reject_rate"] > budgets["class_limit"]]
    latency = model_latency(bundle["model"], np.concatenate([x, u]), **decision["latency"])
    return {"metrics": metrics, "budgets": budgets, "model_latency": latency}


def load_frozen_bundle(decision):
    plan, provisional, report, _ = load_plan()
    saved, bundle = runpy.run_path(str(files.ROOT / "scripts/analyze-capture.py"))["load_candidate"]()
    if (saved != provisional or bundle["study"] != report["study"] or plan["latency"] != decision["latency"]
            or any(saved[k] != decision[k] for k in ("candidate", "features", "model_path", "model_sha256",
                   "probability_column_labels", "temperature", "method", "threshold", "reject_rule", "unknown_label"))
            or bundle["model"].classes_.tolist() != decision["probability_column_labels"]):
        raise ValueError("Model or rejection policy differs from the freeze")
    return bundle, report


def run():
    if files.RESULT.exists():
        raise FileExistsError("Final measurement already started or completed")
    decision = files.frozen_decision()
    commit = files.revision()
    bundle, report = load_frozen_bundle(decision)
    manifest = files.read_json(files.MANIFEST)
    if (manifest["capture"] != files.DAY or manifest["feature_schema"] != decision["feature_schema"]
            or manifest["freeze_sha256_lf"] != files.FREEZE_SHA256_LF or not manifest["baseline_columns_identical"]
            or manifest["device_list_sha256"] != decision["device_list_sha256"]
            or manifest["raw_sha256"] != files.digest(files.RAW)
            or manifest["features_sha256"] != files.digest(files.FEATURES)):
        raise ValueError("Final feature provenance mismatch")
    with files.FEATURES.open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != ["capture_id", "mac", "device_label", "window_start_utc", "window_seconds", *decision["features"]]:
            raise ValueError("Unexpected v5 column order")
        rows = list(reader)
    if len(rows) != manifest["feature_rows"]:
        raise ValueError("Unexpected row count")
    end = max(datetime.fromisoformat(part["last_window_utc"]) for part in report["data"].values())
    # The last development window was excluded by the boundary filter.
    end += timedelta(seconds=2 * decision["data"]["window_seconds"])
    known, unknown, summary = select_windows(rows, decision, end)
    result = {"experiment": decision["experiment"], "revision": commit, "test_evaluated": True,
              "capture": files.DAY, "freeze_sha256_lf": files.FREEZE_SHA256_LF,
              "manifest_sha256": files.digest(files.MANIFEST), "model_sha256": decision["model_sha256"],
              "candidate": decision["candidate"], "temperature": decision["temperature"],
              "feature_schema": decision["feature_schema"], "probability_column_labels": decision["probability_column_labels"],
              "data": summary, "pcap_to_csv_seconds": manifest["pcap_to_csv_seconds"],
              "environment": {"cpu": platform.processor(), "os": platform.platform(),
                              "python": platform.python_version(), "n_jobs": bundle["model"].n_jobs,
                              "versions": {key: version(key) for key in bundle["versions"]}}}
    with files.RESULT.open("x", encoding="utf-8", newline="\n") as output:
        result.update(measure(bundle, decision, known, unknown))
        json.dump(result, output, indent=2, allow_nan=False)
        output.write("\n")
    print(f"Final report saved to {files.RESULT.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true", required=True)
    parser.parse_args()
    run()
