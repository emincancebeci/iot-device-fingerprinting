"""Summarize per-device predictions without retaining months of packet data."""
from collections import Counter
from statistics import mean

import numpy as np

from open_set import UNKNOWN_LABEL


def device_counts(label, winners, accepted, revised, pair):
    changed = accepted != revised
    if (not np.array_equal(accepted == UNKNOWN_LABEL, revised == UNKNOWN_LABEL)
            or not np.isin(accepted[changed], pair).all() or not np.isin(revised[changed], pair).all()):
        raise ValueError("History must only switch accepted Belkin decisions")
    return {
        "before_rejection": dict(Counter(winners.tolist())),
        "after_rejection": dict(Counter(accepted.tolist())),
        "with_history": dict(Counter(revised.tolist())),
        "corrected": int((changed & (revised == label)).sum()),
        "lost_correct": int((changed & (accepted == label)).sum()),
        "changed_outside_true_pair": 0 if label in pair else int(changed.sum()),
    }


def known_metrics(rows, classes, pair):
    f1 = {}
    for label in classes:
        row = rows.get(label, {})
        support = sum(row.values())
        if support:
            predicted = sum(counts.get(label, 0) for counts in rows.values())
            f1[label] = 2 * row.get(label, 0) / (support + predicted)
    switch, motion = pair
    a = rows[switch].get(motion, 0) if switch in f1 else None
    b = rows[motion].get(switch, 0) if motion in f1 else None
    return {"fixed_macro_f1": sum(f1.values()) / len(classes), "observed_macro_f1": mean(f1.values()),
            "per_class_f1": f1, "switch_as_motion": a, "motion_as_switch": b,
            "pair_swaps": a + b if a is not None and b is not None else None}


def unknown_metrics(rows, false_positive):
    recall = {label: row.get(UNKNOWN_LABEL, 0) / sum(row.values()) if row else None
              for label, row in rows.items()}
    count = sum(sum(row.values()) for row in rows.values())
    tp = sum(row.get(UNKNOWN_LABEL, 0) for row in rows.values())
    return {"rows": count, "tp": tp, "fp": false_positive, "fn": count - tp,
            "precision": (tp / (tp + false_positive) if tp + false_positive else 0.0) if count else None,
            "recall": tp / count if count else None,
            "f1": 2 * tp / (count + tp + false_positive) if count else None,
            "macro_recall": mean(v for v in recall.values() if v is not None) if count else None,
            "recall_by_class": recall}


def summarize(counts, plan, classes, pair, limit):
    known = {label: counts[label] for label in plan["known"].values()}
    rows = {label: row["after_rejection"] for label, row in known.items()}
    support = {label: sum(row.values()) for label, row in rows.items()}
    total = sum(support.values())
    if not total:
        raise ValueError("No known windows in this month")
    rejected = {label: row.get(UNKNOWN_LABEL, 0) for label, row in rows.items()}
    fp = sum(rejected.values())
    rates = {label: rejected[label] / n for label, n in support.items() if n}
    groups = {group: {label: counts[label]["after_rejection"] for label in plan[group].values()}
              for group in ("reference_unknown", "new_unknown")}
    groups["all"] = groups["reference_unknown"] | groups["new_unknown"]
    return {
        "known_rows": total, "known_support": support,
        "missing_known": [label for label in classes if not support.get(label)],
        "false_rejections": fp, "false_reject_rate": fp / total, "false_reject_by_class": rates,
        "rejection_limit": limit, "failed_global": fp / total > limit,
        "failed_classes": [label for label, rate in rates.items() if rate > limit],
        "unknown": {group: unknown_metrics(data, fp) for group, data in groups.items()},
        "known": {phase: known_metrics({label: row[phase] for label, row in known.items()}, classes, pair)
                  for phase in ("before_rejection", "after_rejection", "with_history")},
        "history": {key: sum(row[key] for row in counts.values())
                    for key in ("corrected", "lost_correct", "changed_outside_true_pair")},
        "counts_by_true_label": counts,
    }
