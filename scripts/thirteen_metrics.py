"""Selection and diagnostics for the fixed validation split."""
import numpy as np
from sklearn.metrics import confusion_matrix, f1_score

from open_set import UNKNOWN_LABEL, class_probabilities, evaluate, select_threshold
from probability_calibration import temperature_scale


def score(bundle, batch):
    matrix, labels = batch
    config = bundle["config"]
    known = np.isin(labels, config["known_classes"])
    if (not known.any() or known.all()
            or not set(labels[~known]).issubset(config["unknown_validation_classes"])):
        raise ValueError("Expected known and validation-only unknown classes")
    raw, columns = class_probabilities(bundle["model"], matrix, bundle["label_encoder"], config["known_classes"])
    if columns != bundle["probability_column_labels"]:
        raise ValueError("Probability column order changed")
    scaled = temperature_scale(raw, bundle["temperature"])
    if not np.array_equal(scaled.argmax(axis=1), raw.argmax(axis=1)):
        raise ValueError("Temperature changed the winning class")
    return known, np.asarray(columns)[scaled.argmax(axis=1)], scaled.max(axis=1)


def choose_threshold(plan, labels, scored):
    known, _, confidence = scored
    steps = plan["threshold_grid_denominator"]
    limit = plan["max_false_rejection_global_and_per_class"]
    choice, _ = select_threshold(confidence[known], confidence[~known], labels[~known],
                                 np.arange(steps + 1) / steps, limit, known_labels=labels[known],
                                 maximum_class_false_reject_rate=limit)
    return choice["threshold"]


def assess(plan, config, batch, scored, threshold):
    matrix, labels = batch
    known, prediction, confidence = scored
    classes = config["known_classes"]
    truth, before = labels[known], prediction[known]
    metrics = evaluate(truth, before, confidence[known], labels[~known], prediction[~known],
                       confidence[~known], threshold, classes)
    observed = [name for name in classes if name in truth]
    after = np.where(confidence[known] < threshold, UNKNOWN_LABEL, before)
    rates = metrics["known_rejection_by_class"]
    limit = plan["max_false_rejection_global_and_per_class"]
    failures = [name for name in observed if rates[name]["false_reject_rate"] > limit]
    dense = (labels == "Amazon Echo") & (matrix[:, config["features"].index("packet_count")]
                                         > plan["echo_packet_count_gt"])
    accepted = confidence >= threshold
    metrics.update(
        known_confusion_labels_before_rejection=classes,
        known_confusion_matrix_before_rejection=confusion_matrix(truth, before, labels=classes).tolist(),
        observed_macro_f1_before=float(f1_score(truth, before, labels=observed, average="macro")),
        observed_macro_f1_after=float(f1_score(truth, after, labels=observed, average="macro")),
        missing_known=[name for name in classes if name not in observed],
        missing_unknown=[name for name in config["unknown_validation_classes"] if name not in labels],
        failed_observed_classes=failures,
        observed_limits_passed=not failures and metrics["known_false_reject_rate"] <= limit,
        dense_echo={"support": int(dense.sum()), "rejected": int((dense & ~accepted).sum()),
                    "correct_accepted": int((dense & accepted & (prediction == labels)).sum()),
                    "wrong_accepted": int((dense & accepted & (prediction != labels)).sum())})
    return metrics


def choose_candidate(plan, candidates):
    eligible = [row for row in candidates if row["training_days"] == plan["selection_eligible_days"]
                and row["selection"][plan["primary_metric"]] >= plan["minimum_known_macro_f1"]
                and row["selection"]["observed_limits_passed"]]
    if not eligible:
        return None
    return max(eligible, key=lambda row: (row["selection"]["unknown_macro_recall"],
                                         row["selection"]["known_macro_f1_after_rejection"],
                                         -row["selection"]["known_false_reject_rate"]))["id"]
