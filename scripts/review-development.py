"""Replay saved development predictions and diagnose Echo without fitting any parameters."""
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

from model_helpers import predict_labels
from open_set import class_probabilities, evaluate, select_threshold
from probability_calibration import calibration_metrics, chronological_mask, temperature_scale
from training_data import check_separation, load_config, load_split

ROOT = Path(__file__).resolve().parents[1]
ECHO = "Amazon Echo"


def read_report(name):
    return json.loads((ROOT / "reports" / f"{name}.json").read_text(encoding="utf-8-sig"))


def verify(condition, message):
    if not condition:
        raise ValueError(message)


def verified_file(path, expected):
    verify(hashlib.sha256(path.read_bytes()).hexdigest() == expected, f"Hash mismatch: {path.name}")
    return path


def review_closed_models():
    reference = {}
    checked = {}
    for source in sorted((ROOT / "configs").glob("*.json")):
        if "known_classes" not in json.loads(source.read_text()):
            continue
        cfg = load_config(source)
        name = cfg["experiment"]
        report = read_report(name)
        verify(report["config"] == cfg and not report["test_evaluated"], name)
        training, validation = [load_split(ROOT, cfg, role) for role in ("train", "validation")]
        check_separation(cfg, training, validation)
        for role, data in (("train", training), ("validation", validation)):
            verify(data[3] == report[role], f"{name}: {role} summary")
            earlier = reference.get(role)
            if earlier is not None:
                verify(data[2] == earlier[2] and np.array_equal(data[1], earlier[1]), "Different samples")
                width = min(data[0].shape[1], earlier[0].shape[1])
                verify(np.array_equal(data[0][:, :width], earlier[0][:, :width]), "Feature prefix mismatch")
            if earlier is None or data[0].shape[1] > earlier[0].shape[1]:
                reference[role] = data
        path = verified_file(ROOT / "models" / f"{name}.joblib", report["model_sha256"])
        bundle = joblib.load(path)
        verify(bundle["config"] == cfg and bundle["features"] == cfg["features"], "Bundle schema mismatch")
        x, y = validation[:2]
        encoder = bundle.get("label_encoder")
        predicted = predict_labels(bundle["model"], x, encoder)
        labels = cfg["known_classes"]
        verify(confusion_matrix(y, predicted, labels=labels).tolist() == report["confusion_matrix"], name)
        verify(classification_report(y, predicted, labels=labels, output_dict=True, zero_division=0)
               == report["validation_classification_report"], name)
        score = f1_score(y, predicted, average="macro")
        verify(score == report["validation_macro_f1"] and accuracy_score(y, predicted) == report["validation_accuracy"], name)
        if report.get("native_model"):
            native = type(bundle["model"])()
            native.load_model(verified_file(path.with_suffix(".ubj"), report["native_model"]["sha256"]))
            verify(np.array_equal(predict_labels(native, x, encoder), predicted), "Native predictions")
        checked[name] = score
    return checked


def echo_summary(x, fields, stamps, columns, raw, calibrated, threshold):
    top = calibrated.argmax(axis=1)
    predictions = np.asarray(columns)[top]
    scores = calibrated.max(axis=1)
    rejected = scores < threshold
    correct = predictions == ECHO
    result = {"rows": len(scores), "rejected": int(rejected.sum()),
              "raw_rejected_at_same_threshold": int((raw.max(axis=1) < threshold).sum())}
    for group, mask in (("rejected", rejected), ("accepted_correct", ~rejected & correct),
                        ("accepted_wrong", ~rejected & ~correct)):
        result[group + "_profile"] = {"count": int(mask.sum()), "argmax_counts": dict(Counter(predictions[mask].tolist()))}
        if not mask.any():
            continue
        profile = result[group + "_profile"]
        profile["median_max_score"] = float(np.median(scores[mask]))
        profile["median_echo_score"] = float(np.median(calibrated[mask, columns.index(ECHO)]))
        profile["median_top_two_margin"] = float(np.median(scores[mask] - np.sort(calibrated[mask], axis=1)[:, -2]))
        profile["feature_medians"] = dict(zip(fields, np.median(x[mask], axis=0).tolist()))
    result["hourly_utc"] = {hour: {"support": sum(s[:13] == hour for s in stamps),
                                  "rejected": sum(s[:13] == hour and bool(r) for s, r in zip(stamps, rejected))}
                            for hour in sorted(set(s[:13] for s in stamps))}
    return result


def review_rejection(name, cfg):
    report = read_report(name)
    decision = read_report(name + "-decision")
    known, unknown = [load_split(ROOT, cfg, "validation", class_group=group, include_window_starts=True)
                      for group in ("known_classes", "unknown_validation_classes")]
    study = report["study"]
    with (ROOT / "reports" / f"{name}-thresholds.csv").open(newline="") as stream:
        curve_rows = list(csv.DictReader(stream))
    verify(len(curve_rows) == 101 * len(report["candidates"]), "Unexpected curve size")
    km = chronological_mask(known, study["selection_cutoff_utc"], cfg["known_classes"])
    um = chronological_mask(unknown, study["selection_cutoff_utc"], cfg["unknown_validation_classes"])
    diagnostic = {}
    for candidate in report["candidates"]:
        base = next((b for b in report.get("bases", []) if b["experiment"] == candidate.get("base_experiment")), candidate)
        path = verified_file(ROOT / "models" / (base["experiment"] + ".joblib"), base["model_sha256"])
        bundle = joblib.load(path)
        verify(bundle["features"] == cfg["features"], "Unexpected feature order")
        p, columns = class_probabilities(bundle["model"], known[0], bundle["label_encoder"], cfg["known_classes"])
        u, ucols = class_probabilities(bundle["model"], unknown[0], bundle["label_encoder"], cfg["known_classes"])
        verify(columns == ucols == base["probability_column_labels"], "Unexpected probability columns")
        pk = temperature_scale(p, candidate.get("temperature", 1))
        pu = temperature_scale(u, candidate.get("temperature", 1))
        extra = {}
        if "maximum_selection_class_false_reject_rate" in study:
            extra = dict(known_labels=known[1][km], maximum_class_false_reject_rate=study["maximum_selection_class_false_reject_rate"])
        selected, curve = select_threshold(pk[km].max(axis=1), pu[um].max(axis=1), unknown[1][um],
                                       np.arange(101) / 100, study["maximum_selection_known_false_reject_rate"], **extra)
        ident = candidate.get("id") or candidate["experiment"]
        saved = [r for r in curve_rows if (r.get("candidate") or r.get("experiment")) == ident]
        verify(len(saved) == len(curve), ident)
        for actual_row, saved_row in zip(curve, saved):
            verify(all(float(saved_row[key]) == value for key, value in actual_row.items()
                       if key != "unknown_by_class"), "Threshold curve mismatch")
        threshold = selected["threshold"]
        predicted = np.asarray(columns)[p.argmax(axis=1)]
        for phase, k, v in (("selection", km, um), ("audit", ~km, ~um)):
            actual = evaluate(known[1][k], predicted[k], pk[k].max(axis=1), unknown[1][v],
                              np.asarray(columns)[u[v].argmax(axis=1)], pu[v].max(axis=1), threshold, cfg["known_classes"])
            verify(actual == candidate[phase], f"{name}: {phase} results differ")
            if "known_probability_diagnostics" in candidate:
                verify(calibration_metrics(pk[k], known[1][k], columns) == candidate["known_probability_diagnostics"][phase], "Calibration metrics differ")
            if candidate.get("id") == decision.get("candidate") and "candidate" in decision:
                verify(threshold == decision["threshold"] and columns == decision["probability_column_labels"]
                       and candidate["temperature"] == decision["temperature"] and base["model_sha256"] == decision["model_sha256"], "Decision mismatch")
                mask = k & (known[1] == ECHO)
                diagnostic[phase] = echo_summary(known[0][mask], cfg["features"], np.asarray(known[3]["window_starts_utc"])[mask].tolist(),
                                                 columns, p[mask], pk[mask], threshold)
    winner = max(report["candidates"], key=lambda c: (c["selection"]["unknown_macro_recall"],
                 c["selection"]["known_macro_f1_after_rejection"], -c["selection"]["known_false_reject_rate"]))
    verify((winner.get("id") or winner["experiment"]) == (decision.get("candidate") or decision["model_experiment"])
           and winner["selection"]["threshold"] == decision["threshold"], "Selected decision mismatch")
    return diagnostic


def main():
    def deny_test(event, args):
        if event == "open" and "16-09-25" in str(args[0]):
            raise PermissionError("Final test excluded")
    sys.addaudithook(deny_test)
    checked = review_closed_models()
    cfg = load_config(ROOT / "configs/rf-protocol-v1.json")
    review_rejection("open-set-v1", cfg)
    echo = review_rejection("calibration-v1", cfg)
    result = {"validation_macro_f1_replayed": checked, "open_set_candidates_replayed": 2,
              "calibration_candidates_replayed": 4, "echo": echo, "test_evaluated": False}
    path = ROOT / "reports/echo-review-v1.json"
    if path.exists():
        verify(read_report("echo-review-v1") == result, "Replay differs from the saved diagnostic")
    else:
        with path.open("x", encoding="utf-8") as output:
            json.dump(result, output, indent=2, allow_nan=False)
    print(f"Verified {len(checked)} closed models, both rejection studies and Echo profiles.")


if __name__ == "__main__":
    main()
