import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from timing_features import TIMING_FEATURES
from protocol_features import PROTOCOL_FEATURES
from dns_target_features import DNS_TARGET_FEATURES


FEATURES = (
    "packet_count", "captured_bytes", "mean_packet_bytes", "sent_packets", "received_packets",
    "sent_bytes", "received_bytes", "min_packet_bytes", "max_packet_bytes", "std_packet_bytes",
)

CAPTURES = {"train": "16-09-23", "validation": "16-09-24", "test": "16-09-25"}

SCHEMAS = {
    "window-features-v3-size": (FEATURES, "features", "window-feature-validation.json"),
    "window-features-v4-timing": (FEATURES + TIMING_FEATURES, "timing-features", "timing-feature-validation.json"),
    "window-features-v5-protocol": (FEATURES + TIMING_FEATURES + PROTOCOL_FEATURES,
                                    "protocol-features", "protocol-feature-validation.json"),
    "window-features-v6-dns-target": (FEATURES + TIMING_FEATURES + PROTOCOL_FEATURES + DNS_TARGET_FEATURES,
                                      "dns-target-features", "dns-target-feature-validation.json"),
}


def load_config(path):
    config = json.loads(path.read_text(encoding="utf-8"))
    groups = [config[key] for key in ("known_classes", "unknown_validation_classes", "unknown_test_classes")]
    combined = [name for group in groups for name in group]
    if len(combined) != len(set(combined)) or len(groups[0]) < 2:
        raise ValueError("Class groups must be unique and disjoint")
    if config["feature_schema"] not in SCHEMAS or tuple(config["features"]) != SCHEMAS[config["feature_schema"]][0]:
        raise ValueError("Only the fixed numeric feature allowlist is permitted")
    if config["captures"] != CAPTURES:
        raise ValueError("Capture roles differ from the fixed development protocol")
    if config["window_seconds"] != 60 or config["minimum_packets"] < 1:
        raise ValueError("Invalid window or packet configuration")
    return config


def load_split(root, config, role, *, class_group="known_classes", include_window_starts=False):
    if role not in {"train", "validation"}:
        raise ValueError("The baseline runner must not open the test capture")
    if config["captures"] != CAPTURES:
        raise ValueError("Capture roles differ from the fixed development protocol")
    if class_group not in {"known_classes", "unknown_validation_classes"} or (
        class_group == "unknown_validation_classes" and role != "validation"
    ):
        raise ValueError("Only known development data or unknown validation classes may be loaded")
    classes = config[class_group]
    capture = config["captures"][role]
    fields, suffix, manifest_name = SCHEMAS[config["feature_schema"]]
    path = root / "data/processed" / f"{capture}-{suffix}.csv"
    manifest = json.loads((root / "reports" / manifest_name).read_text(encoding="utf-8-sig"))
    entry = next(item for item in manifest if item["capture"] == capture)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != entry["features_sha256"] or entry["feature_schema"] != config["feature_schema"]:
        raise ValueError("Feature file differs from the independently validated version")
    with path.open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    bounds = min(row["window_start_utc"] for row in rows), max(row["window_start_utc"] for row in rows)
    selected, keys, discarded = [], set(), Counter()
    for row in rows:
        if row["capture_id"] != capture or int(row["window_seconds"]) != config["window_seconds"]:
            raise ValueError("Capture/window mismatch")
        start = datetime.fromisoformat(row["window_start_utc"])
        if start.utcoffset() is None or start.utcoffset().total_seconds() != 0 or start.timestamp() % config["window_seconds"]:
            raise ValueError("Window start must be aligned UTC")
        key = row["mac"], row["window_start_utc"]
        if key in keys:
            raise ValueError("Duplicate device/window")
        keys.add(key)
        if row["device_label"] not in classes:
            discarded["outside_known_classes" if class_group == "known_classes" else "outside_selected_classes"] += 1
        elif config["drop_boundary_windows"] and row["window_start_utc"] in bounds:
            discarded["boundary"] += 1
        elif int(row["packet_count"]) < config["minimum_packets"]:
            discarded["low_packet_count"] += 1
        else:
            selected.append(row)
    counts = Counter(row["device_label"] for row in selected)
    if set(counts) != set(classes):
        raise ValueError("Every selected class needs data in its development split")
    matrix = np.array([[float(row[field]) for field in fields] for row in selected])
    if not np.isfinite(matrix).all() or (matrix < 0).any():
        raise ValueError("Features must be finite and nonnegative")
    labels = np.array([row["device_label"] for row in selected])
    summary = {"capture": capture, "sha256": digest, "rows": len(selected), "class_counts": dict(counts),
               "discarded": dict(discarded), "first_window_utc": min(row["window_start_utc"] for row in selected),
               "last_window_utc": max(row["window_start_utc"] for row in selected)}
    if include_window_starts:
        summary["window_starts_utc"] = [row["window_start_utc"] for row in selected]
    return matrix, labels, {(row["mac"], row["window_start_utc"]) for row in selected}, summary


def check_separation(config, training, validation):
    if training[2] & validation[2]:
        raise ValueError("Train/validation device windows overlap")
    end = datetime.fromisoformat(training[3]["last_window_utc"]) + timedelta(seconds=config["window_seconds"])
    if end > datetime.fromisoformat(validation[3]["first_window_utc"]):
        raise ValueError("Validation must start after all training windows")
