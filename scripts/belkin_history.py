"""Causal post-processing of accepted decisions without changing rejection."""
from collections import deque
from datetime import timedelta

import numpy as np

from open_set import UNKNOWN_LABEL


def smooth(probabilities, columns, keys, threshold, plan):
    values = np.asarray(probabilities, dtype=float)
    if (values.shape != (len(keys), len(columns)) or len(set(columns)) != len(columns)
            or len(set(keys)) != len(keys) or not np.isfinite(values).all()
            or (values < 0).any() or not np.allclose(values.sum(axis=1), 1, rtol=0, atol=1e-6)):
        raise ValueError("Expected unique device minutes with normalized class probabilities")
    pair = plan["pair"]
    left, right = (columns.index(label) for label in pair)
    step = timedelta(seconds=plan["window_seconds"])
    original = np.where(values.max(axis=1) >= threshold,
                        np.asarray(columns)[values.argmax(axis=1)], UNKNOWN_LABEL)
    revised = original.copy()
    history = deque(maxlen=plan["history_including_current"])
    previous = None
    for i in sorted(range(len(keys)), key=keys.__getitem__):
        device, stamp = keys[i]
        if previous != (device, stamp - step):
            history.clear()
        previous = keys[i]
        if original[i] not in pair:
            history.clear()
            continue
        history.append(values[i, left] - values[i, right])
        margin = sum(history)
        if abs(margin) > 1e-12:
            revised[i] = pair[0] if margin > 0 else pair[1]
    return original, revised
