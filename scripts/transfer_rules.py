"""Threshold selection and a causal Echo check on development windows."""
import numpy as np

from open_set import UNKNOWN_LABEL


ECHO = "Amazon Echo"


def gate(probabilities, columns, pair=None, auxiliary=None):
    scores = probabilities.max(axis=1)
    if pair is None:
        return scores, np.ones(len(scores), dtype=bool)
    predicted = np.asarray(columns)[probabilities.argmax(axis=1)]
    targeted = np.isin(predicted, pair)
    if auxiliary is not None:
        if auxiliary.shape != scores.shape:
            raise ValueError("Unaligned auxiliary scores")
        scores = np.where(targeted, auxiliary, scores)
    return scores, targeted


def choose_threshold(groups, known, plan):
    steps = plan["grid_denominator"]
    grid = np.arange(steps + 1) / steps
    limit = plan["max_false_reject_global_and_per_observed_class"]
    feasible = np.ones(len(grid), dtype=bool)
    total = 0
    rejected = np.zeros(len(grid), dtype=int)
    recalls = []
    for label, (scores, targeted) in groups.items():
        if (not len(scores) or scores.shape != targeted.shape or targeted.dtype != bool
                or not np.isfinite(scores).all() or (scores < 0).any() or (scores > 1).any()):
            raise ValueError("Invalid group scores")
        fixed = int((scores[~targeted] < plan["control_threshold"]).sum())
        counts = fixed + np.searchsorted(np.sort(scores[targeted]), grid, side="left")
        if label in known:
            total += len(scores)
            rejected += counts
            feasible &= counts / len(scores) <= limit
        else:
            recalls.append(counts / len(scores))
    if not total or not recalls:
        raise ValueError("Need known and unknown windows")
    feasible &= rejected / total <= limit
    if not feasible.any():
        return None
    objective = np.mean(recalls, axis=0)
    return float(grid[np.argmax(np.where(feasible, objective, -1))])


def echo_history(minutes, packets, original, revised, rule):
    if (minutes.shape != packets.shape or original.shape != minutes.shape or revised.shape != minutes.shape
            or (np.diff(minutes) <= 0).any()):
        raise ValueError("Expected one ordered device stream")
    width = rule["previous_consecutive_minutes"]
    votes = np.cumsum(np.r_[0, original == ECHO])
    eligible = np.zeros(len(minutes), dtype=bool)
    eligible[width:] = ((minutes[width:] - minutes[:-width] == width)
                        & (votes[width:-1] - votes[:-width - 1] >= rule["minimum_accepted_echo_votes"]))
    eligible &= (packets > rule["packets_gt"]) & (original != UNKNOWN_LABEL)
    return np.where(eligible, ECHO, revised)
