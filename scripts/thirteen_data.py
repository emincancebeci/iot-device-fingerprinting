"""Chronological, labelled development windows for the 13-day comparison."""
import csv
from collections import Counter
from datetime import UTC, datetime, timedelta

import numpy as np

import final_data as files
from prepare_thirteen import DAYS, ROOT, load_plan, paths
from training_data import load_config


def sources(plan):
    configs = [load_config(ROOT / path) for path in plan["sources"]]
    frozen = files.frozen_decision()
    for config in configs:
        if (config["features"] != frozen["features"] or config["feature_schema"] != plan["feature_schema"]
                or any(config[key] != value for key, value in frozen["data"].items())):
            raise ValueError("The training inputs and filters must match the v5 reference")
    return configs


def verified_rows(day, plan, config):
    if day == "16-09-23":
        table = ROOT / "data/processed/16-09-23-protocol-features.csv"
        manifest = ROOT / "reports/protocol-feature-validation.json"
        info, = [entry for entry in files.read_json(manifest) if entry["capture"] == day]
    else:
        table, manifest = paths(day)
        info = files.read_json(manifest)
        if (info["source"] != plan["archive_base"] + day + ".tar.gz"
                or info["device_list_sha256"] != files.digest(files.LABELS)):
            raise ValueError("Unexpected source or device mapping")
    if (info["capture"] != day or info["feature_schema"] != plan["feature_schema"]
            or info["features_sha256"] != files.digest(table)):
        raise ValueError("Feature provenance mismatch")
    with table.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        header = ["capture_id", "mac", "device_label", "window_start_utc", "window_seconds", *config["features"]]
        if reader.fieldnames != header:
            raise ValueError("Unexpected v5 schema or column order")
        rows = list(reader)
    if not rows or len(rows) != info["feature_rows"]:
        raise ValueError("Incomplete development capture")
    provenance = {key: info[key] for key in ("features_sha256", "raw_sha256", "raw_packets", "feature_rows")}
    return rows, dict(provenance, manifest_sha256=files.digest(manifest))


def partition(rows, day, config, previous_end, *, include_keys=False):
    if day not in ("16-09-23", *DAYS):
        raise ValueError("Capture outside the development set")
    validation = day == DAYS[-1]
    known = set(config["known_classes"])
    unknown = set(config["unknown_validation_classes"]) if validation else set()
    width = config["window_seconds"]
    starts, keys = [], set()
    for row in rows:
        stamp = datetime.fromisoformat(row["window_start_utc"])
        if (row["capture_id"] != day or int(row["window_seconds"]) != width
                or stamp.utcoffset() != timedelta(0) or stamp.timestamp() % width
                or (row["mac"], stamp) in keys):
            raise ValueError("Invalid day, duplicate, misaligned or overlapping window")
        keys.add((row["mac"], stamp))
        starts.append(stamp)
    first, last = min(starts), max(starts)
    # Adjacent captures can share one partial minute, dropped on both sides.
    if first + timedelta(seconds=width) < previous_end:
        raise ValueError("Capture overlap beyond the discarded boundary minute")
    end = last + timedelta(seconds=width)
    midpoint = first + ((end - first) // timedelta(seconds=2 * width)) * timedelta(seconds=width)
    groups = {"selection": [], "audit": []} if validation else {"known": []}
    dropped = Counter()
    for row, stamp in zip(rows, starts, strict=True):
        label = row["device_label"]
        if label not in known and label not in unknown:
            dropped["outside_classes"] += 1
        elif stamp in (first, last):
            dropped["boundary"] += 1
        elif int(row["packet_count"]) < config["minimum_packets"]:
            dropped["low_packet_count"] += 1
        else:
            split = ("selection" if stamp < midpoint else "audit") if validation else "known"
            groups[split].append(row)
    summary = {"first_window_utc": first.isoformat(), "last_window_utc": last.isoformat(),
               "shared_boundary_minute": first < previous_end,
               "discarded": dict(dropped), "counts": {}, "missing_classes": {}}
    if validation:
        summary["cutoff_utc"] = midpoint.isoformat()
    batches = {}
    for split, selected in groups.items():
        labels = np.array([row["device_label"] for row in selected])
        missing = (known | unknown) - set(labels)
        permitted = {"Withings Smart Baby Monitor", "TP-Link Smart plug"} if day >= "16-10-08" else set()
        if missing - permitted:
            raise ValueError(f"Unexpected missing classes on {day} {split}: {missing}")
        summary["missing_classes"][split] = sorted(missing)
        matrix = np.array([[float(row[name]) for name in config["features"]] for row in selected])
        if not np.isfinite(matrix).all() or (matrix < 0).any():
            raise ValueError("Numeric features must be finite and nonnegative")
        summary["counts"][split] = dict(Counter(labels.tolist()))
        batches[split] = matrix, labels
        if include_keys:
            window_keys = [(row["mac"], datetime.fromisoformat(row["window_start_utc"])) for row in selected]
            batches[split] = matrix, labels, window_keys
    return batches, summary, end


def load_data():
    plan = load_plan()
    configs = sources(plan)
    training, summaries = [], {}
    end = datetime.min.replace(tzinfo=UTC)
    for day in [*plan["train"], plan["known_calibration"], plan["validation"]]:
        rows, info = verified_rows(day, plan, configs[0])
        batches, summary, end = partition(rows, day, configs[0], end)
        summaries[day] = {**info, **summary}
        if day in plan["train"]:
            training.append(batches["known"])
        elif day == plan["known_calibration"]:
            calibration = batches["known"]
        else:
            validation = batches
    return plan, configs, training, calibration, validation, summaries
