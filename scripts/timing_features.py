import math


TIMING_FEATURES = (
    "active_duration_seconds", "min_iat_seconds", "max_iat_seconds",
    "mean_iat_seconds", "std_iat_seconds",
)


def timing_statistics(timestamps):
    ordered = sorted(timestamps)
    if len(ordered) < 2:
        return [0.0] * len(TIMING_FEATURES)
    gaps = [float(right - left) for left, right in zip(ordered, ordered[1:])]
    mean = math.fsum(gaps) / len(gaps)
    deviation = math.sqrt(math.fsum((gap - mean) ** 2 for gap in gaps) / len(gaps))
    return [float(ordered[-1] - ordered[0]), min(gaps), max(gaps), mean, deviation]
