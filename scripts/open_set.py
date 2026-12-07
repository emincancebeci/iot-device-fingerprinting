import numpy as np
from sklearn.metrics import classification_report, confusion_matrix, f1_score


UNKNOWN_LABEL = "__unknown__"


def class_probabilities(model, matrix, encoder, expected_labels):
    classes = np.asarray(model.classes_)
    if encoder is not None:
        codes = classes.astype(int)
        if not np.array_equal(codes, classes):
            raise ValueError("Model class codes must be integers")
        classes = encoder.inverse_transform(codes)
    if len(set(classes)) != len(classes) or set(classes) != set(expected_labels) or UNKNOWN_LABEL in classes:
        raise ValueError("Model probability columns do not match the known labels")
    probabilities = np.asarray(model.predict_proba(matrix), dtype=float)
    if probabilities.shape != (len(matrix), len(classes)) or not np.isfinite(probabilities).all() or (
        (probabilities < 0).any() or (probabilities > 1).any()
    ) or not np.allclose(probabilities.sum(axis=1), 1, rtol=0, atol=1e-6):
        raise ValueError("Invalid class probabilities")
    return probabilities, classes.tolist()


def class_scores(model, matrix, encoder, expected_labels):
    probabilities, classes = class_probabilities(model, matrix, encoder, expected_labels)
    return np.asarray(classes)[probabilities.argmax(axis=1)], probabilities.max(axis=1), classes


def checked_scores(values):
    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or not len(values) or not np.isfinite(values).all() or (values < 0).any() or (values > 1).any():
        raise ValueError("Scores must be a nonempty finite vector in [0, 1]")
    return values


def rejection_metrics(known_scores, unknown_scores, unknown_labels, threshold):
    known, unknown = checked_scores(known_scores), checked_scores(unknown_scores)
    labels = np.asarray(unknown_labels)
    if labels.shape != unknown.shape or not np.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("Invalid unknown labels or rejection threshold")
    false_positive, true_positive = int((known < threshold).sum()), int((unknown < threshold).sum())
    false_negative = len(unknown) - true_positive
    precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
    recall = true_positive / len(unknown)
    by_class = {str(label): {"support": int((labels == label).sum()),
                            "rejected": int(((unknown < threshold) & (labels == label)).sum()),
                            "recall": float((unknown[labels == label] < threshold).mean())}
                for label in np.unique(labels)}
    return {"threshold": float(threshold), "known_rows": len(known), "unknown_rows": len(unknown),
            "known_false_rejections": false_positive, "known_false_reject_rate": false_positive / len(known),
            "unknown_true_positives": true_positive, "unknown_false_negatives": false_negative,
            "unknown_precision": precision, "unknown_recall": recall,
            "unknown_f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
            "unknown_macro_recall": float(np.mean([entry["recall"] for entry in by_class.values()])),
            "unknown_false_accept_rate": false_negative / len(unknown), "unknown_by_class": by_class}


def select_threshold(known_scores, unknown_scores, unknown_labels, thresholds, maximum_false_reject_rate,
                     *, known_labels=None, maximum_class_false_reject_rate=None):
    if not 0 <= maximum_false_reject_rate <= 1:
        raise ValueError("Invalid known false-rejection limit")
    curve = [rejection_metrics(known_scores, unknown_scores, unknown_labels, float(value)) for value in thresholds]
    if maximum_class_false_reject_rate is not None:
        labels = np.asarray(known_labels)
        if labels.shape != np.asarray(known_scores).shape or not 0 <= maximum_class_false_reject_rate <= 1:
            raise ValueError("Invalid known labels or classwise false-rejection limit")
        for row in curve:
            row["maximum_known_class_false_reject_rate"] = max(
                float((np.asarray(known_scores)[labels == label] < row["threshold"]).mean()) for label in np.unique(labels))
    feasible = [row for row in curve if row["known_false_reject_rate"] <= maximum_false_reject_rate]
    if maximum_class_false_reject_rate is not None:
        feasible = [row for row in feasible if row["maximum_known_class_false_reject_rate"] <= maximum_class_false_reject_rate]
    if not feasible:
        raise ValueError("No threshold satisfies the known false-rejection limit")
    return max(feasible, key=lambda row: (row["unknown_macro_recall"], -row["threshold"])), curve


def evaluate(known_labels, known_predictions, known_scores, unknown_labels, unknown_predictions, unknown_scores, threshold, known_classes):
    known_labels, known_predictions = np.asarray(known_labels), np.asarray(known_predictions)
    if known_labels.shape != np.asarray(known_scores).shape or known_predictions.shape != known_labels.shape:
        raise ValueError("Known labels/predictions/scores must be aligned")
    if np.asarray(unknown_predictions).shape != np.asarray(unknown_scores).shape or not set(
        np.concatenate([known_predictions, unknown_predictions])
    ).issubset(known_classes):
        raise ValueError("Predictions must be aligned known-class labels")
    result = rejection_metrics(known_scores, unknown_scores, unknown_labels, threshold)
    rejected = np.asarray(known_scores) < threshold
    known_after = np.where(rejected, UNKNOWN_LABEL, known_predictions)
    truth = np.concatenate([known_labels, np.repeat(UNKNOWN_LABEL, len(unknown_scores))])
    predictions = np.concatenate([known_after, np.where(np.asarray(unknown_scores) < threshold, UNKNOWN_LABEL, unknown_predictions)])
    system_classes = list(known_classes) + [UNKNOWN_LABEL]
    result.update(
        known_macro_f1_before_rejection=float(f1_score(known_labels, known_predictions, labels=known_classes, average="macro", zero_division=0)),
        known_macro_f1_after_rejection=float(f1_score(known_labels, known_after, labels=known_classes, average="macro", zero_division=0)),
        known_per_class=classification_report(known_labels, known_after, labels=known_classes, output_dict=True, zero_division=0),
        known_rejection_by_class={label: {"support": int((known_labels == label).sum()),
                                         "false_rejections": int((rejected & (known_labels == label)).sum()),
                                         "false_reject_rate": float(rejected[known_labels == label].mean()) if (known_labels == label).any() else None}
                                  for label in known_classes},
        system_macro_f1=float(f1_score(truth, predictions, labels=system_classes, average="macro", zero_division=0)),
        system_confusion_labels=system_classes,
        system_confusion_matrix=confusion_matrix(truth, predictions, labels=system_classes).tolist(),
    )
    return result
