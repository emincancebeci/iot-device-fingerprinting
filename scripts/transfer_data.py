"""Checked, phase-specific inputs for the rejection comparison."""
import hashlib
from datetime import UTC, datetime

import joblib
import numpy as np

import extended_data as extended
from final_data import ROOT, digest, read_json
from open_set import class_probabilities
from probability_calibration import temperature_scale


NAME = "rejection-transfer-v1"
PLAN = ROOT / f"configs/{NAME}.json"
SHA = "aba64f2150c335fcd5cc9ba6fb7d3925085a2210268503c9353c38de16859bb0"


def checked_json(path, sha):
    if hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != sha:
        raise ValueError(f"Changed input: {path.name}")
    return read_json(path)


def load_context():
    plan = checked_json(PLAN, SHA)
    base, archive, records, old = extended.inputs()
    report = checked_json(ROOT / plan["source"], plan["source_sha256_lf"])
    history = checked_json(ROOT / plan["history"], archive["history_plan_sha256"])
    early, late = plan["periods_utc"]["selection"], plan["periods_utc"]["audit"]
    config = old["sources"][0]
    if (early[1] != late[0] or [early[0], late[1]] != base["validation_utc"]
            or plan["feature_schema"] != base["feature_schema"] or report["plan_sha256_lf"] != extended.SHA
            or report["features"] != config["features"] or report["known_classes"] != config["known_classes"]
            or list(archive["reference_unknown"].values()) != base["unknown_validation_classes"]):
        raise ValueError("Unexpected development inputs")
    return plan, archive, records, old, report, history


def read_phase(phase, context):
    plan, archive, records, old, report, _ = context
    start, end = plan["periods_utc"][phase]
    first = plan["periods_utc"]["selection"][0]
    last = plan["periods_utc"]["audit"][1]
    batches = {}
    for device, label in (archive["known"] | archive["reference_unknown"]).items():
        record = records[device]
        days = sorted(record["days"].items())
        validation = [(d, s) for d, s in days if first <= d < last]
        if label != record["label"] or sum(s["kept"] for _, s in validation) != report["validation"][device]:
            raise ValueError("Changed device or window count")
        parts = [extended.table(d, device, stats, old["sources"][0])
                 for d, stats in validation if start <= d < end]
        if not any(len(x) for x, _ in parts):
            raise ValueError(f"Missing {device} in {phase}")
        x, minutes = extended.merge(parts)
        keys = [(device, datetime.fromtimestamp(int(t) * 60, UTC)) for t in minutes]
        batches[label] = x, minutes, keys
    return batches


def checked_model(row, report):
    path = ROOT / row["model_path"]
    if digest(path) != row["model_sha256"]:
        raise ValueError("Fitted model hash mismatch")
    bundle = joblib.load(path)
    if (bundle["features"] != report["features"] or bundle["config"]["features"] != report["features"]
            or bundle["config"]["known_classes"] != report["known_classes"]
            or any(bundle[k] != row[k] for k in ("temperature", "threshold", "probability_column_labels"))):
        raise ValueError("Unexpected model metadata")
    return bundle


def probabilities(row, report, batches):
    bundle = checked_model(row, report)
    raw = {}
    for label, (x, _, _) in batches.items():
        values, columns = class_probabilities(bundle["model"], x, bundle["label_encoder"], report["known_classes"])
        if columns != row["probability_column_labels"]:
            raise ValueError("Changed fitted class order")
        raw[label] = values
    return raw, columns


def variants(family, context, batches):
    plan, _, _, old, report, _ = context
    current = report["models"][family]
    previous, = [r for r in old["candidates"] if r["id"] == f"{family}-thirteen-day-v1-13d"]
    if previous["model_sha256"] != current["control_sha256"]:
        raise ValueError("Changed 13-day control")
    raw13, order13 = probabilities(previous, report, batches)
    raw43, order43 = probabilities(current, report, batches)
    for name in plan["variants"]:
        raw, columns = (raw13, order13) if name.startswith("13d") else (raw43, order43)
        temperature = 1.0 if name.endswith("_raw") else current["validation"][name]["temperature"]
        values = {label: temperature_scale(p, temperature) for label, p in raw.items()}
        if any(not np.array_equal(p.argmax(axis=1), values[k].argmax(axis=1)) for k, p in raw.items()):
            raise ValueError("Calibration changed the winning label")
        if name == "13d_original":
            auxiliary = {k: p.max(axis=1) for k, p in values.items()}
        yield name, temperature, columns, values, None
        if name == "43d":
            yield "43d_pair", temperature, columns, values, None
            yield "43d_pair_13d_gate", temperature, columns, values, auxiliary
