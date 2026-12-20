"""Descriptive transfer check only. Never tune thresholds or select a panel model."""
import json
import runpy
from collections import Counter

import numpy as np

import yourthings_data as data
from evaluate_transfer import dense_counts
from final_data import ROOT, digest, revision
from iotraffic_metrics import known_metrics, unknown_metrics
from open_set import UNKNOWN_LABEL
from paired_rf import PairedRF
from rehearse_evaluation import model_latency, score
from transfer_data import checked_json
from transfer_rules import ECHO


OUTPUT = ROOT / f"reports/{data.NAME}.json"
RECEIPT_SHA = "90497ae93da4e615a8437d3526e55b98492a949771920e638aadd8385f348dcb"


def load_tables(plan, paired, coverage):
    info = checked_json(data.RECEIPT, RECEIPT_SHA)
    if (info["plan_sha256_lf"] != data.PLAN_SHA or info["parts_sha256"] != coverage["parts_sha256"]
            or info["features"] != paired["features"] or info["schema"] != paired["feature_schema"]
            or info["view"] != plan["view"] or digest(data.TABLE) != info["table_sha256"]):
        raise ValueError("Changed YourThings inputs")
    batches = {}
    with np.load(data.TABLE, allow_pickle=False) as table:
        for name, label in (plan["known_proxies"] | plan["unknown_proxies"]).items():
            x, minutes = table[name], table[name + "_minutes"]
            expected = coverage["candidates"][name][plan["view"]]
            if (x.shape != (expected["kept_minutes"], len(paired["features"]))
                    or len(x) != info["support"][name] or minutes.shape != (len(x),)
                    or minutes.min() < 0 or minutes.max() >= 1440 or (np.diff(minutes) <= 0).any()
                    or (label == ECHO and (x[:, 0] > paired["echo_check"]["packets_gt"]).sum() != expected["over_217"])):
                raise ValueError("Unexpected support or device minutes")
            batches[label] = x, minutes
    return batches


def summarize(raw, predicted, batches, paired):
    classes = paired["known_classes"]
    pair = paired["belkin_history"]["pair"]
    rows = {k: Counter(p.tolist()) for k, p in predicted.items()}
    known = {k: row for k, row in rows.items() if k in classes}
    unknown = {k: row for k, row in rows.items() if k not in classes}
    before = {k: Counter(raw[k].tolist()) for k in known}
    fp = sum(row[UNKNOWN_LABEL] for row in known.values())
    total = sum(row.total() for row in known.values())
    rates = {k: row[UNKNOWN_LABEL] / row.total() for k, row in known.items()}
    limit = paired["success"]["max_false_reject_global_and_per_class"]
    dense = batches[ECHO][0][:, 0] > paired["echo_check"]["packets_gt"]
    return {"known_rows": total, "false_reject_rate": fp / total, "class_rates": rates,
            "observed_budget_passed": max(fp / total, *rates.values()) <= limit,
            "before": known_metrics(before, classes, pair),
            "after": known_metrics(known, classes, pair), "unknown": unknown_metrics(unknown, fp),
            "dense_echo": dense_counts(predicted[ECHO], dense), "accepted_or_rejected": rows}


def compare(batches, plan, paired, rf, panel, decision):
    labels = {arm: {} for arm in plan["arms"]}
    raw = {arm: {} for arm in plan["arms"]}
    corrected = lost = targeted = 0
    threshold = plan["threshold"]
    for label, (x, minutes) in batches.items():
        result, mask = rf.predict(x, minutes)
        targeted += int(mask.sum())
        for arm, bundle, row in (("panel", panel, decision), ("rf13", rf.models["belkin_gate"], paired["belkin_gate"])):
            winner, confidence = score(bundle, row, x)
            raw[arm][label] = winner
            labels[arm][label] = np.where(confidence >= threshold, winner, UNKNOWN_LABEL)
        for arm, field in (("rf43", "control"), ("paired", "after_rejection"), ("paired_history", "with_history")):
            raw[arm][label] = result["before_rejection"]
            labels[arm][label] = result[field]
        base, revised = labels["paired"][label], labels["paired_history"][label]
        expected = np.where(mask, labels["rf13"][label], labels["rf43"][label]) == UNKNOWN_LABEL
        if not all(np.array_equal(p == UNKNOWN_LABEL, expected) for p in (base, revised)):
            raise ValueError("Unexpected gate or history rejection")
        corrected += int(((base != label) & (revised == label)).sum())
        lost += int(((base == label) & (revised != label)).sum())
    return {"results": {arm: summarize(raw[arm], rows, batches, paired) for arm, rows in labels.items()},
            "secondary_windows": targeted, "history": {"corrected": corrected, "lost_correct": lost}}


def run():
    if OUTPUT.exists():
        raise FileExistsError("Preserve the recorded comparison")
    commit = revision()
    plan, paired, coverage = data.inputs()
    batches = load_tables(plan, paired, coverage)
    decision = checked_json(ROOT / "reports/calibration-v1-decision.json", plan["panel_decision_sha256_lf"])
    saved, panel = runpy.run_path(str(ROOT / "scripts/analyze-capture.py"))["load_candidate"]()
    if (saved != decision or saved["features"] != paired["features"]
            or panel["config"]["known_classes"] != paired["known_classes"]
            or any(row["threshold"] != plan["threshold"] for row in (saved, paired["primary"], paired["belkin_gate"]))):
        raise ValueError("Inconsistent reference or thresholds")
    panel["model"].n_jobs = 1
    rf = PairedRF(paired)
    results = compare(batches, plan, paired, rf, panel, decision)
    matrix = np.concatenate([x for x, _ in batches.values()])
    options = {key: paired["latency"][key] for key in ("warmup", "samples", "seed")}
    models = {"panel": panel, "rf13": rf.models["belkin_gate"], "rf43": rf.models["primary"]}
    times = {key: model_latency(bundle["model"], matrix, **options) for key, bundle in models.items()}
    times["paired"] = rf.latency(matrix)
    report = {"experiment": data.NAME, "revision": commit, "plan_sha256_lf": data.PLAN_SHA,
              "receipt_sha256_lf": RECEIPT_SHA, "independent_test": False, "panel_changed": False,
              "support": {k: len(x) for k, (x, _) in batches.items()}, **results, "model_latency": times}
    with OUTPUT.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(OUTPUT)


if __name__ == "__main__":
    run()
