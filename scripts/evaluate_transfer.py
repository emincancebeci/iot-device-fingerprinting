"""Select rejection rules on the early partition. Audit a committed decision separately."""
import argparse
import json
import subprocess
from collections import Counter

import numpy as np

from belkin_history import smooth
from final_data import revision
from iotraffic_metrics import known_metrics, unknown_metrics
from probability_calibration import calibration_metrics
from transfer_data import NAME, ROOT, SHA, digest, load_context, read_json, read_phase, variants
from transfer_rules import ECHO, UNKNOWN_LABEL, choose_threshold, echo_history, gate


SELECTION = ROOT / f"reports/{NAME}-selection.json"
AUDIT = ROOT / f"reports/{NAME}-audit.json"


def committed_decision():
    git = ["git", "-c", f"safe.directory={ROOT.as_posix()}", "-C", str(ROOT)]
    saved = subprocess.check_output([*git, "show", "HEAD:" + SELECTION.relative_to(ROOT).as_posix()])
    if SELECTION.read_bytes().replace(b"\r\n", b"\n") != saved:
        raise ValueError("Selection differs from the committed version")
    report = read_json(SELECTION)
    if report["plan_sha256_lf"] != SHA or report["phase"] != "selection":
        raise ValueError("Wrong selection plan")
    subprocess.run([*git, "diff", "--exit-code", "--quiet", report["revision"], "HEAD",
                    "--", "scripts", "configs"], check=True)
    return report["decision"]


def dense_counts(prediction, dense):
    selected = prediction[dense]
    return {"support": len(selected), "correct": int((selected == ECHO).sum()),
            "rejected": int((selected == UNKNOWN_LABEL).sum()),
            "wrong": int(((selected != UNKNOWN_LABEL) & (selected != ECHO)).sum())}


def score_rule(batches, values, columns, groups, threshold, plan, history):
    after, belkin, final, unknown = {}, {}, {}, {}
    corrected = lost = relabelled_unknown = 0
    pair = history["pair"]
    rule = plan["echo_check"]
    for label, (x, minutes, keys) in batches.items():
        scores, targeted = groups[label]
        cut = np.where(targeted, threshold, plan["control_threshold"])
        base, revised = smooth(values[label], columns, keys, cut, history, rejection_scores=scores)
        prediction = echo_history(minutes, x[:, 0], base, revised, rule)
        if not np.array_equal(base == UNKNOWN_LABEL, prediction == UNKNOWN_LABEL):
            raise ValueError("History changed rejection decisions")
        if label not in columns:
            unknown[label] = Counter(base.tolist())
            relabelled_unknown += int((revised != prediction).sum())
            continue
        after[label] = Counter(base.tolist())
        belkin[label] = Counter(revised.tolist())
        final[label] = Counter(prediction.tolist())
        corrected += int(((revised != label) & (prediction == label)).sum())
        lost += int(((revised == label) & (prediction != label)).sum())
        if label == ECHO:
            dense = x[:, 0] > rule["packets_gt"]
            echo = {"before": dense_counts(base, dense), "after": dense_counts(prediction, dense)}
    fp = sum(row[UNKNOWN_LABEL] for row in after.values())
    rates = {k: row[UNKNOWN_LABEL] / sum(row.values()) for k, row in after.items()}
    rate = fp / sum(sum(row.values()) for row in after.values())
    limit = plan["max_false_reject_global_and_per_observed_class"]
    stages = {}
    for stage, rows in (("accepted", after), ("belkin", belkin), ("both", final)):
        metrics = known_metrics(rows, columns, pair)
        stages[stage] = {k: metrics[k] for k in ("fixed_macro_f1", "observed_macro_f1", "pair_swaps")}
    return {"threshold": threshold, "known": stages, "false_reject_rate": rate,
            "class_rates": rates, "budget_passed": max(rate, *rates.values()) <= limit,
            "unknown": unknown_metrics(unknown, fp), "dense_echo": echo,
            "echo_rule": {"corrected": corrected, "lost_correct": lost,
                          "unknown_relabelled": relabelled_unknown}, "after_rejection": after | unknown}


def diagnostics(values, columns, pair):
    known = {k: v for k, v in values.items() if k in columns}
    labels = np.concatenate([np.repeat(k, len(v)) for k, v in known.items()])
    metrics = calibration_metrics(np.concatenate(list(known.values())), labels, columns)
    winners = {k: Counter(np.asarray(columns)[v.argmax(axis=1)].tolist()) for k, v in known.items()}
    return {"known_calibration": metrics, "before_rejection": known_metrics(winners, columns, pair)}


def choose_candidate(results, plan):
    ranking = {}
    thresholds = {}
    for family in plan["families"]:
        for variant in plan["variants"] + plan["pair_variants"]:
            name = f"{family}/{variant}"
            row = results[name]["tuned"]
            thresholds[name] = row["threshold"] if row else None
            if row:
                if not row["budget_passed"]:
                    raise ValueError("Selected threshold violated the rejection budget")
                ranking[name] = (row["unknown"]["macro_recall"], row["known"]["accepted"]["observed_macro_f1"],
                                 -row["false_reject_rate"])
    return {"winner": max(ranking, key=ranking.get) if ranking else None, "thresholds": thresholds}


def run(phase):
    output = {"selection": SELECTION, "audit": AUDIT}[phase]
    if output.exists():
        raise FileExistsError("Preserve recorded decisions and results")
    code = revision()
    decision = committed_decision() if phase == "audit" else None
    context = load_context()
    plan, _, _, _, source, history = context
    batches = read_phase(phase, context)
    results = {}
    for family in plan["families"]:
        print(phase, family, flush=True)
        for variant, temp, columns, values, auxiliary in variants(family, context, batches):
            name = f"{family}/{variant}"
            pair = history["pair"] if variant in plan["pair_variants"] else None
            groups = {k: gate(v, columns, pair, auxiliary[k] if auxiliary else None) for k, v in values.items()}
            threshold = (decision["thresholds"][name] if phase == "audit"
                         else choose_threshold(groups, columns, plan))
            row = {"temperature": temp, "columns": columns}
            if not pair:
                row.update(diagnostics(values, columns, history["pair"]))
                row["fixed"] = score_rule(batches, values, columns, groups, plan["control_threshold"], plan, history)
            row["tuned"] = None
            if threshold is not None:
                row["tuned"] = score_rule(batches, values, columns, groups, threshold, plan, history)
            results[name] = row
    if phase == "selection":
        decision = choose_candidate(results, plan)
    report = {"revision": code, "plan_sha256_lf": SHA, "phase": phase, "independent_test": False,
              "period_utc": plan["periods_utc"][phase], "decision": decision,
              "support": {label: len(x) for label, (x, _, _) in batches.items()},
              "missing_known": [k for k in source["known_classes"] if k not in batches],
              "results": results}
    if phase == "audit":
        report["selection_sha256"] = digest(SELECTION)
    payload = json.dumps(report, indent=2, allow_nan=False)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(payload + "\n")
    print(phase, decision["winner"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["selection", "audit"])
    run(parser.parse_args().phase)
