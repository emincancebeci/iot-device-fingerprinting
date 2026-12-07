from datetime import datetime

import numpy as np
from scipy.optimize import minimize_scalar


def checked_probabilities(probabilities):
    values = np.asarray(probabilities, dtype=float)
    if values.ndim != 2 or not len(values) or values.shape[1] < 2 or not np.isfinite(values).all() or (
        (values < 0).any() or (values > 1).any()
    ) or not np.allclose(values.sum(axis=1), 1, rtol=0, atol=1e-6):
        raise ValueError("Expected finite normalized class probability rows")
    return values


def temperature_scale(probabilities, temperature):
    values = checked_probabilities(probabilities)
    if not np.isfinite(temperature) or temperature <= 0:
        raise ValueError("Temperature must be finite and positive")
    if temperature == 1:
        return values.copy()
    logits = np.log(np.clip(values, 1e-12, 1)) / temperature
    logits -= logits.max(axis=1, keepdims=True)
    result = np.exp(logits)
    return result / result.sum(axis=1, keepdims=True)


def calibration_metrics(probabilities, labels, columns):
    values = checked_probabilities(probabilities)
    if len(set(columns)) != len(columns) or values.shape[1] != len(columns) or len(labels) != len(values):
        raise ValueError("Labels and probability columns must be aligned")
    lookup = {label: index for index, label in enumerate(columns)}
    if not set(labels).issubset(lookup):
        raise ValueError("Calibration can only use known classes")
    targets = np.array([lookup[label] for label in labels])
    correct = values.argmax(axis=1) == targets
    confidence = values.max(axis=1)
    bins = np.minimum((confidence * 10).astype(int), 9)
    ece = sum(float((bins == index).mean()) * abs(float(confidence[bins == index].mean()) - float(correct[bins == index].mean()))
              for index in range(10) if (bins == index).any())
    return {"rows": len(values), "nll": float(-np.log(np.clip(values[np.arange(len(values)), targets], 1e-12, 1)).mean()),
            "multiclass_brier": float(((values - np.eye(len(columns))[targets]) ** 2).sum(axis=1).mean()),
            "confidence_ece_10": ece, "accuracy": float(correct.mean())}


def fit_temperature(probabilities, labels, columns):
    baseline = calibration_metrics(probabilities, labels, columns)["nll"]
    objective = lambda log_temperature: calibration_metrics(
        temperature_scale(probabilities, float(np.exp(log_temperature))), labels, columns)["nll"]
    result = minimize_scalar(objective, bounds=(-3, 3), method="bounded", options={"xatol": 1e-6})
    if not result.success:
        raise ValueError("Temperature optimization failed")
    temperature = float(np.exp(result.x)) if result.fun < baseline else 1.0
    return temperature


def chronological_mask(data, cutoff, classes):
    boundary = datetime.fromisoformat(cutoff)
    if boundary.utcoffset() is None or boundary.utcoffset().total_seconds() != 0:
        raise ValueError("Chronological cutoff must be UTC")
    mask = np.array([datetime.fromisoformat(stamp) < boundary for stamp in data[3]["window_starts_utc"]])
    for part in (mask, ~mask):
        if set(data[1][part]) != set(classes):
            raise ValueError("Every class needs support on both sides of the chronological split")
    return mask
