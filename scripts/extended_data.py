"""Read only the frozen 13 training days and the later development partitions."""
import hashlib
from datetime import UTC, date, datetime

import numpy as np

from final_data import digest, read_json
from prepare_extended import COVERAGE, DATA, NAME, PLAN_SHA, ROOT, load_plan
from thirteen_data import load_plan as baseline_plan, partition, sources, verified_rows


PLAN = ROOT / f"configs/{NAME}.json"
SHA = "77b3fbd0388b570d8ff3b63593866e744991333fdb32e9cbdb19d2bb45c4e6b0"
ROLES = ("additional_train_utc", "known_calibration_utc", "validation_utc")


def inputs():
    if hashlib.sha256(PLAN.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != SHA:
        raise ValueError("Changed extended development plan")
    plan, archive = read_json(PLAN), load_plan()
    manifest = DATA / "manifest.json"
    coverage = read_json(COVERAGE)
    source = ROOT / "reports/thirteen-day-v1.json"
    if (digest(COVERAGE) != plan["coverage_sha256"] or digest(manifest) != coverage["manifest_sha256"]
            or coverage["plan_sha256_lf"] != PLAN_SHA or digest(source) != archive["model_report_sha256"]):
        raise ValueError("Unexpected input provenance")
    old = read_json(source)
    config = sources(baseline_plan())
    if (config != old["sources"] or plan["unknown_validation_classes"] != config[0]["unknown_validation_classes"]
            or plan["feature_schema"] != config[0]["feature_schema"]):
        raise ValueError("Unexpected feature or class mapping")
    archive["new_unknown"] = {}
    return plan, archive, read_json(manifest), old


def role_for(day, plan):
    matches = [role for role in ROLES if plan[role][0] <= day < plan[role][1]]
    if len(matches) != 1 or not "2016-10-15" <= day < "2017-01-01":
        raise ValueError("Day outside development or overlapping roles")
    return matches[0]


def table(day, device, stats, config):
    path = DATA / f"{device}-{day}.npz"
    if digest(path) != stats["sha256"]:
        raise ValueError("Changed development features")
    with np.load(path, allow_pickle=False) as data:
        x, t = data["x"], data["minutes"]
    first = (date.fromisoformat(day) - date(1970, 1, 1)).days * 1440
    if (x.shape != (stats["kept"], len(config["features"])) or t.shape != (len(x),)
            or t.dtype != np.int64 or np.any(np.diff(t) <= 0) or np.any(t // 1440 != first // 1440)
            or not np.isfinite(x).all() or (x < 0).any() or (x[:, 0] < config["minimum_packets"]).any()
            or not np.allclose(x[:, -7:].sum(axis=1), 1, rtol=0, atol=1e-12)):
        raise ValueError("Unexpected device day or v5 features")
    return x, t


def original_training(plan, config, old):
    base = baseline_plan()
    if len(base["train"]) != plan["training_base_days"]:
        raise ValueError("Changed original training dates")
    end = datetime.min.replace(tzinfo=UTC)
    for day in base["train"]:
        rows, info = verified_rows(day, base, config)
        batches, summary, end = partition(rows, day, config, end)
        expected = old["data"][day]
        if day == "16-09-23":
            data = (ROOT / "reports/protocol-feature-validation.json").read_bytes()
            info["manifest_sha256"] = hashlib.sha256(data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")).hexdigest()
        if any(expected[k] != v for k, v in (info | summary).items()):
            raise ValueError("Original training inputs differ")
        yield batches["known"]


def load_batches(plan, archive, records, old):
    config = old["sources"][0]
    train = list(original_training(plan, config, old))
    calibration, validation = [], {}
    for device, label in (archive["known"] | archive["reference_unknown"]).items():
        if label != records[device]["label"]:
            raise ValueError("Unexpected device label")
        held = []
        for day, stats in sorted(records[device]["days"].items()):
            role = role_for(day, plan)
            if role != "validation_utc" and label not in config["known_classes"]:
                continue
            x, minutes = table(day, device, stats, config)
            if role == "validation_utc":
                held.append((x, minutes))
            else:
                target = train if role == "additional_train_utc" else calibration
                target.append((x, np.repeat(label, len(x))))
        if not held or not any(len(x) for x, _ in held):
            raise ValueError(f"No validation rows for {device}")
        validation[device] = merge(held)
    return merge(train), merge(calibration), validation


def merge(parts):
    return tuple(np.concatenate(column) for column in zip(*parts, strict=True))
