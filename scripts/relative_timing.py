"""One RF fit on a relative-timing view of the existing development windows."""
import json
import sys
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

import extended_data as base
from final_data import ROOT, revision
from iotraffic_metrics import known_metrics, unknown_metrics
from open_set import UNKNOWN_LABEL
from rehearse_evaluation import model_latency, score
from train_extended import MODELS, train
from train_thirteen import block_reserved
from training_data import SCHEMAS
from transfer_data import checked_json, checked_model


NAME = "relative-timing-v1"
SHA = "aed12f935b738f66a24232b69833347ec8fe4ca49dace01f86382046052510bc"
REPORT = ROOT / f"reports/{NAME}.json"
MODEL = MODELS / f"rf-{NAME}.joblib"


def ratio(numerator, denominator):
    return np.divide(numerator, denominator, out=np.zeros_like(numerator, dtype=float), where=denominator > 0)


def transform(matrix):
    x = np.asarray(matrix, dtype=float)
    if x.ndim != 2 or x.shape[1] != 22 or not np.isfinite(x).all() or (x < 0).any():
        raise ValueError("Expected finite nonnegative v5 rows")
    sent, received, up, down = x[:, 3:7].T
    mean = x[:, 13]
    return np.column_stack((x[:, 2], x[:, 7:10], ratio(sent, sent + received), ratio(up, up + down),
                            ratio(up, sent), ratio(down, received), ratio(x[:, 11], mean),
                            ratio(x[:, 12], mean), ratio(x[:, 14], mean), x[:, 15:]))


def assess(bundle, batches, labels, pair, hub_cut, plan, *, relative):
    classes = bundle["config"]["known_classes"]
    before, after, unknown, dense = {}, {}, {}, {}
    matrices = []
    for device, label in labels.items():
        raw, _ = batches[device]
        x = transform(raw) if relative else raw
        matrices.append(x)
        winners, scores = score(bundle, bundle, x)
        accepted = np.where(scores >= plan["threshold"], winners, UNKNOWN_LABEL)
        if label not in classes:
            unknown[label] = Counter(accepted.tolist())
            continue
        before[label] = Counter(winners.tolist())
        after[label] = Counter(accepted.tolist())
        if label in (plan["busy_hub"], "Amazon Echo"):
            limit = hub_cut if label == plan["busy_hub"] else plan["dense_echo_packets_gt"]
            subset = accepted[raw[:, 0] > limit]
            dense[label] = {"support": len(subset), "correct": int((subset == label).sum()),
                            "rejected": int((subset == UNKNOWN_LABEL).sum())}
    total = sum(row.total() for row in after.values())
    fp = sum(row[UNKNOWN_LABEL] for row in after.values())
    rates = {k: row[UNKNOWN_LABEL] / row.total() for k, row in after.items()}
    return {"before": known_metrics(before, classes, pair), "after": known_metrics(after, classes, pair),
            "belkin_correct": sum(after[k][k] for k in pair), "dense": dense,
            "false_rejection": fp / total, "class_rates": rates, "unknown": unknown_metrics(unknown, fp),
            "counts": after | unknown,
            "model_latency": model_latency(bundle["model"], np.concatenate(matrices), warmup=10, samples=200, seed=42)}


def checks(old, new, plan):
    return {
        "more_correct_belkin_accepts": new["belkin_correct"] > old["belkin_correct"],
        "no_increase_in_belkin_swaps": new["after"]["pair_swaps"] <= old["after"]["pair_swaps"],
        "no_loss_of_correct_busy_hub_or_dense_echo_accepts": all(
            0 < row["support"] == new["dense"][label]["support"]
            and new["dense"][label]["correct"] >= row["correct"] for label, row in old["dense"].items()),
        "no_loss_of_observed_macro_f1_before_or_after_rejection": all(
            new[k]["observed_macro_f1"] >= old[k]["observed_macro_f1"] for k in ("before", "after")),
        "no_loss_of_unknown_f1": new["unknown"]["f1"] >= old["unknown"]["f1"],
        "false_reject_budget_met": max(new["false_rejection"], *new["class_rates"].values())
        <= plan["false_reject_limit_global_and_observed_class"],
    }


def run():
    if MODEL.exists() or REPORT.exists():
        raise FileExistsError("Preserve the recorded experiment")
    commit = revision()
    plan = checked_json(ROOT / f"configs/{NAME}.json", SHA)
    ref = checked_json(ROOT / "reports/extended-development-v1.json", plan["control_report_sha256_lf"])
    original, archive, records, old = base.inputs()
    source = old["sources"][0]
    if (plan["base_plan_sha256_lf"] != base.SHA or ref["plan_sha256_lf"] != base.SHA
            or tuple(source["features"]) != SCHEMAS["window-features-v5-protocol"][0]
            or source["features"] != ref["features"] or original["threshold"] != plan["threshold"]):
        raise ValueError("Changed baseline or feature order")
    pair = checked_json(ROOT / "configs/belkin-history-v1.json", archive["history_plan_sha256"])["pair"]
    training, calibration, validation = base.load_batches(original, archive, records, old)
    if (Counter(training[1]) != ref["training"] or Counter(calibration[1]) != ref["calibration"]
            or {k: len(x) for k, (x, _) in validation.items()} != ref["validation"]):
        raise ValueError("Control counts changed")
    hub = training[0][training[1] == plan["busy_hub"], 0]
    cut = float(np.quantile(hub, plan["busy_hub_packets_strictly_above_training_quantile"]))
    config = dict(source, feature_schema=plan["feature_schema"], features=plan["features"])
    study = {k: v for k, v in original.items() if k.endswith("_utc")} | plan
    versions = {p: version(p) for p in ref["versions"]}
    with TemporaryDirectory(dir=MODELS) as folder:
        print("Fitting one RF", len(training[1]), "training rows, hub cutoff", cut, flush=True)
        info = train(Path(folder), "rf", study, config, (transform(training[0]), training[1]),
                     (transform(calibration[0]), calibration[1]), versions, experiment=NAME)
        labels = archive["known"] | archive["reference_unknown"]
        print("Checking saved control and candidate", flush=True)
        control = checked_model(ref["models"]["rf"], ref)
        baseline = assess(control, validation, labels, pair, cut, plan, relative=False)
        saved = ref["models"]["rf"]["validation"]["43d"]["counts_by_true_label"]
        if baseline["counts"] != {k: row["after_rejection"] for k, row in saved.items()}:
            raise ValueError("Control confusion counts changed")
        del control
        staged = Path(folder) / MODEL.name
        candidate = checked_model(dict(info, model_path=str(staged)), config)
        result = assess(candidate, validation, labels, pair, cut, plan, relative=True)
        passed = checks(baseline, result, plan)
        if list(passed) != plan["development_gain_requires"]:
            raise ValueError("Changed decision criteria")
        report = {"experiment": NAME, "revision": commit, "plan_sha256_lf": SHA, "versions": versions,
                  "training": ref["training"], "calibration": ref["calibration"], "validation": ref["validation"],
                  "model": info, "control_sha256": ref["models"]["rf"]["model_sha256"],
                  "hub_packets_gt": cut, "hub_training_max": int(hub.max()), "control": baseline,
                  "candidate": result, "checks": passed, "development_gain": all(passed.values()),
                  "independent_test": False, "select_for_panel": False}
        payload = json.dumps(report, allow_nan=False, indent=2)
        MODEL.hardlink_to(staged)
        with REPORT.open("x", encoding="utf-8", newline="\n") as f:
            f.write(payload + "\n")
        print(passed)


if __name__ == "__main__":
    sys.addaudithook(block_reserved)
    run()
