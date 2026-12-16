"""Explore a single causal post-processing rule on the 11 October validation only."""
import json
from datetime import UTC, datetime

import joblib
import numpy as np
from sklearn.metrics import confusion_matrix, f1_score

import final_data as files
from belkin_history import smooth
from open_set import UNKNOWN_LABEL, class_probabilities
from probability_calibration import temperature_scale
from thirteen_data import ROOT, load_plan, partition, sources, verified_rows

PLAN = ROOT / "configs/belkin-history-v1.json"
OUTPUT = ROOT / "reports/belkin-history-v1.json"


def summarize(truth, predictions, classes, pair):
    known = truth != UNKNOWN_LABEL
    observed = [name for name in classes if name in truth]
    swaps = [int(((truth == left) & (predictions == right)).sum())
             for left, right in (pair, pair[::-1])]
    return {
        "accepted_pair_swaps": sum(swaps),
        "switch_as_motion": swaps[0],
        "motion_as_switch": swaps[1],
        "known_macro_f1_after": float(f1_score(truth[known], predictions[known], labels=classes,
                                               average="macro", zero_division=0)),
        "observed_macro_f1_after": float(f1_score(truth[known], predictions[known], labels=observed,
                                                  average="macro", zero_division=0)),
        "system_confusion_matrix": confusion_matrix(truth, predictions, labels=classes + [UNKNOWN_LABEL]).tolist(),
    }


def compare(batch, bundle, config, plan, row, split):
    matrix, labels, keys = batch
    classes = config["known_classes"]
    raw, columns = class_probabilities(bundle["model"], matrix, bundle["label_encoder"], classes)
    if columns != row["probability_column_labels"]:
        raise ValueError("Changed class mapping")
    probabilities = temperature_scale(raw, row["temperature"])
    base, revised = smooth(probabilities, columns, keys, row["threshold"], plan)
    truth = np.where(np.isin(labels, classes), labels, UNKNOWN_LABEL)
    pair = plan["pair"]
    before = summarize(truth, base, classes, pair)
    after = summarize(truth, revised, classes, pair)
    if (before["system_confusion_matrix"] != row[split]["system_confusion_matrix"]
            or row[split]["system_confusion_labels"] != classes + [UNKNOWN_LABEL]
            or not np.array_equal(base == UNKNOWN_LABEL, revised == UNKNOWN_LABEL)):
        raise ValueError("Original matrix or rejected set changed")
    changed = base != revised
    profile = {}
    for label in pair:
        mask = truth == label
        packets = matrix[mask, config["features"].index("packet_count")]
        score = probabilities.max(axis=1)
        other = pair[1] if label == pair[0] else pair[0]
        profile[label] = {"support": int(mask.sum()), "median_packets": float(np.median(packets))}
        for name, prediction in (("correct", label), ("swapped", other)):
            subset = score[mask & (base == prediction)]
            profile[label][name + "_median_confidence"] = float(np.median(subset)) if len(subset) else None
    return {"before": before, "after": after, "profile": profile,
            "changed": int(changed.sum()), "corrected": int((changed & (revised == truth)).sum()),
            "lost_correct": int((changed & (base == truth)).sum()),
            "changed_outside_true_pair": int((changed & ~np.isin(truth, pair)).sum()),
            "unchanged_rejection_mask": True}


def run():
    if OUTPUT.exists():
        raise FileExistsError("Preserve previous Belkin results")
    revision = files.revision()
    if files.digest(PLAN) != "b522e0edaf5ff2761bfe0670e04f8de7ea02be3f2e50707833374bcb08de2ec3":
        raise ValueError("Changed post-processing plan")
    plan = files.read_json(PLAN)
    source = ROOT / plan["source"]
    if files.digest(source) != "a1240f74874c29577549f275a25995c6873975c7471e8b6e95d61483fb4e7719":
        raise ValueError("Expected the original development report")
    report = files.read_json(source)
    study = load_plan()
    config = sources(study)[0]
    day = plan["validation_capture"]
    if day != study["validation"]:
        raise ValueError("Only the original development validation day is permitted")
    rows, info = verified_rows(day, study, config)
    batches, summary, _ = partition(rows, day, config, datetime.min.replace(tzinfo=UTC), include_keys=True)
    if {**info, **summary} != report["data"][day]:
        raise ValueError("Window population differs from the original experiment")
    result = {"revision": revision, "plan": plan, "source_sha256": files.digest(source),
              "labels": config["known_classes"] + [UNKNOWN_LABEL], "models": {}}
    for name in plan["models"]:
        row, = [c for c in report["candidates"] if c["id"] == name]
        path = ROOT / row["model_path"]
        if files.digest(path) != row["model_sha256"]:
            raise ValueError("Unexpected fitted model")
        bundle = joblib.load(path)
        result["models"][name] = {split: compare(batch, bundle, config, plan, row, split)
                                  for split, batch in batches.items()}
    with OUTPUT.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    run()
