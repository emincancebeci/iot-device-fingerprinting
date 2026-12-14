"""Verify the proposed RF decision and replay the later validation half only."""
import argparse
import hashlib
import json
import platform
import runpy
import sys
from importlib.metadata import version
from pathlib import Path
from time import perf_counter_ns

import numpy as np

from open_set import class_probabilities, evaluate
from probability_calibration import chronological_mask, temperature_scale
from training_data import CAPTURES, load_config, load_split

ROOT = Path(__file__).resolve().parents[1]


def block_test(event, args):
    if event == "open" and CAPTURES["test"] in str(args[0]):
        raise PermissionError("Final test files are excluded from rehearsal")


def load_plan():
    plan = json.loads((ROOT / "configs/final-evaluation-v1.json").read_text(encoding="utf-8"))
    if plan["status"] != "proposed" or plan["frozen_for_final_test"] or plan["test_evaluated"]:
        raise ValueError("Expected an unfrozen evaluation proposal")
    evidence = {}
    for name in ("configs/rf-protocol-v1.json", "configs/calibration-v1.json",
                 "reports/calibration-v1-decision.json", "reports/calibration-v1.json"):
        contents = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(contents).hexdigest() != plan["evidence_sha256_lf"][name]:
            raise ValueError(f"Evidence changed: {name}")
        evidence[name] = json.loads(contents)
    decision = evidence["reports/calibration-v1-decision.json"]
    report = evidence["reports/calibration-v1.json"]
    for key in ("candidate", "model_path", "model_sha256", "feature_schema", "method", "temperature",
                "threshold", "reject_rule", "frozen_for_final_test", "test_evaluated"):
        if plan[key] != decision[key]:
            raise ValueError(f"Plan differs from saved decision: {key}")
    if (report["selected_candidate"] != decision["candidate"] or report["test_evaluated"]
            or report["study"] != evidence["configs/calibration-v1.json"]):
        raise ValueError("Unexpected calibration selection or data split")
    candidate = next(c for c in report["candidates"] if c["id"] == decision["candidate"])
    if any(candidate[k] != decision[k] for k in ("method", "temperature", "threshold", "audit_budgets_passed")):
        raise ValueError("Calibration report and decision disagree")
    return plan, decision, report, candidate["audit"]


def score(bundle, decision, matrix):
    raw, columns = class_probabilities(bundle["model"], matrix, bundle["label_encoder"],
                                       bundle["config"]["known_classes"])
    if columns != decision["probability_column_labels"]:
        raise ValueError("Unexpected probability column order")
    scaled = temperature_scale(raw, decision["temperature"])
    top = raw.argmax(axis=1)
    if not np.array_equal(top, scaled.argmax(axis=1)):
        raise ValueError("Calibration changed the leading class")
    return np.asarray(columns)[top], scaled.max(axis=1)


def model_latency(model, matrix, *, warmup, samples, seed):
    indices = np.random.default_rng(seed).choice(len(matrix), warmup + samples, replace=False)
    for i in indices[:warmup]:
        model.predict_proba(matrix[i:i + 1])
    elapsed = []
    for i in indices[warmup:]:
        row = matrix[i:i + 1]
        start = perf_counter_ns()
        model.predict_proba(row)
        elapsed.append(perf_counter_ns() - start)
    median, p95, maximum = np.percentile(elapsed, [50, 95, 100]) / 1_000_000
    return {"operation": "predict_proba", "batch_size": 1, "warmup": warmup, "samples": samples,
            "seed": seed, "median_ms": float(median), "p95_ms": float(p95), "max_ms": float(maximum)}


def rehearse():
    plan, decision, report, expected = load_plan()
    config = load_config(ROOT / "configs/rf-protocol-v1.json")
    load_candidate = runpy.run_path(str(ROOT / "scripts/analyze-capture.py"))["load_candidate"]
    saved, bundle = load_candidate()
    if (saved != decision or bundle["config"] != dict(config, experiment=Path(plan["model_path"]).stem)
            or bundle["study"] != report["study"] or decision["features"] != config["features"]):
        raise ValueError("Model bundle differs from the recorded experiment")

    def validation_half(group, source):
        split = load_split(ROOT, config, "validation", class_group=group, include_window_starts=True)
        if split[3]["sha256"] != report["data"][source]["sha256"]:
            raise ValueError("Validation CSV differs from calibration study")
        early = chronological_mask(split, report["study"]["selection_cutoff_utc"], config[group])
        return split[0][~early], split[1][~early]

    known, labels = validation_half("known_classes", "known_validation")
    unknown, devices = validation_half("unknown_validation_classes", "unknown_validation")
    known_predictions, known_scores = score(bundle, decision, known)
    unknown_predictions, unknown_scores = score(bundle, decision, unknown)
    metrics = evaluate(labels, known_predictions, known_scores, devices, unknown_predictions,
                       unknown_scores, decision["threshold"], config["known_classes"])
    if metrics != expected:
        raise ValueError("Validation replay differs from the saved audit")
    study = report["study"]
    budgets = {"global_passed": metrics["known_false_reject_rate"] <= study["maximum_selection_known_false_reject_rate"],
               "failed_classes": [name for name, row in metrics["known_rejection_by_class"].items()
                                  if row["false_reject_rate"] > study["maximum_selection_class_false_reject_rate"]]}
    latency = model_latency(bundle["model"], np.concatenate([known, unknown]), **plan["latency"])
    return {"phase": "validation_audit_rehearsal", "capture": CAPTURES["validation"],
            "decision": decision, "metrics": metrics, "budgets": budgets, "model_latency": latency,
            "environment": {"cpu": platform.processor(), "os": platform.platform(),
                            "python": platform.python_version(), "n_jobs": bundle["model"].n_jobs,
                            "versions": {key: version(key) for key in bundle["versions"]}}}


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    sys.addaudithook(block_test)
    print(json.dumps(rehearse(), indent=2, allow_nan=False))
