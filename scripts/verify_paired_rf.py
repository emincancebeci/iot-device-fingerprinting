"""Replay only the two existing development partitions against the archived counts."""
import json
from collections import Counter

import numpy as np

from evaluate_transfer import dense_counts
from iotraffic_metrics import known_metrics
from paired_capture import ECHO, load_plan
from paired_rf import PairedRF
from transfer_data import ROOT, checked_json, load_context, read_phase


def verify(model, batches, results):
    plan = model.plan
    primary = results["rf/43d"]
    paired = results[plan["rule"]]["tuned"]
    checks = {"control": primary["fixed"], "after_rejection": paired}
    known = {"before_rejection": {}, "with_history": {}}
    calls = total = 0
    for label, (x, minutes, _) in batches.items():
        predicted, mask = model.predict(x, minutes)
        calls += int(mask.sum())
        total += len(x)
        for stage, reference in checks.items():
            if Counter(predicted[stage].tolist()) != reference["after_rejection"][label]:
                raise ValueError(f"Changed counts for {label} at {stage}")
        if label in plan["known_classes"]:
            for stage, rows in known.items():
                rows[label] = Counter(predicted[stage].tolist())
        if label == ECHO:
            dense = x[:, 0] > plan["echo_check"]["packets_gt"]
            for key, stage in (("before", "after_rejection"), ("after", "with_history")):
                if dense_counts(predicted[stage], dense) != paired["dense_echo"][key]:
                    raise ValueError("Changed dense Echo counts")
    for stage, expected in (("before_rejection", primary["before_rejection"]),
                            ("with_history", paired["known"]["both"])):
        actual = known_metrics(known[stage], plan["primary"]["probability_column_labels"],
                               plan["belkin_history"]["pair"])
        if any(actual[key] != value for key, value in expected.items()):
            raise ValueError(f"Changed known metrics at {stage}")
    return {"windows": total, "secondary_calls": calls}


def replay():
    plan = load_plan()
    reports = ROOT / "reports"
    audit = checked_json(reports / "rejection-transfer-v1-audit.json", plan["audit_sha256_lf"])
    selection = checked_json(reports / "rejection-transfer-v1-selection.json", audit["selection_sha256"])
    context = load_context()
    model = PairedRF(plan)
    result = {"development_replay_only": True}
    for name, report in (("selection", selection), ("audit", audit)):
        batches = read_phase(name, context)
        result[name] = verify(model, batches, report["results"])
    result["audit_latency"] = model.latency(np.concatenate([x for x, _, _ in batches.values()]))
    return result


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
