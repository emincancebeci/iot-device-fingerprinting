"""Fixed two-model inference. Each call receives one anonymous capture stream."""
from datetime import UTC, datetime
from time import perf_counter_ns

import numpy as np

from belkin_history import smooth
from open_set import UNKNOWN_LABEL, class_probabilities
from probability_calibration import temperature_scale
from transfer_data import checked_model
from transfer_rules import echo_history, gate


class PairedRF:
    def __init__(self, plan):
        self.plan = plan
        self.models = {role: checked_model(plan[role], plan) for role in ("primary", "belkin_gate")}
        for bundle in self.models.values():
            bundle["model"].n_jobs = 1

    def calibrated(self, role, x):
        row = self.plan[role]
        model = self.models[role]
        raw, columns = class_probabilities(model["model"], x, model["label_encoder"], self.plan["known_classes"])
        if columns != row["probability_column_labels"]:
            raise ValueError("Changed fitted class order")
        scaled = temperature_scale(raw, row["temperature"])
        if not np.array_equal(raw.argmax(axis=1), scaled.argmax(axis=1)):
            raise ValueError("Calibration changed the winning label")
        return scaled

    def predict(self, x, minutes):
        plan = self.plan
        if (not len(minutes) or x.shape != (len(minutes), len(plan["features"]))
                or minutes.ndim != 1 or minutes.dtype.kind != "i" or (np.diff(minutes) <= 0).any()
                or not np.isfinite(x).all() or (x < 0).any() or (x[:, 0] < plan["capture"]["minimum_packets"]).any()
                or not np.allclose(x[:, -7:].sum(axis=1), 1, rtol=0, atol=1e-12)):
            raise ValueError("Expected ordered v5 device minutes")
        history = plan["belkin_history"]
        columns = plan["primary"]["probability_column_labels"]
        values = self.calibrated("primary", x)
        winners = np.asarray(columns)[values.argmax(axis=1)]
        scores, targeted = gate(values, columns, history["pair"])
        threshold = plan["primary"]["threshold"]
        control = np.where(scores >= threshold, winners, UNKNOWN_LABEL)
        if targeted.any():
            scores[targeted] = self.calibrated("belkin_gate", x[targeted]).max(axis=1)
        cut = np.where(targeted, plan["belkin_gate"]["threshold"], threshold)
        keys = [(0, datetime.fromtimestamp(int(t) * 60, UTC)) for t in minutes]
        accepted, revised = smooth(values, columns, keys, cut, history, rejection_scores=scores)
        final = echo_history(minutes, x[:, 0], accepted, revised, plan["echo_check"])
        if not np.array_equal(accepted == UNKNOWN_LABEL, final == UNKNOWN_LABEL):
            raise ValueError("History changed the rejection mask")
        return {"before_rejection": winners, "control": control, "after_rejection": accepted,
                "with_history": final}, targeted

    def latency(self, x):
        config = self.plan["latency"]
        count = config["warmup"] + config["samples"]
        indices = np.random.default_rng(config["seed"]).choice(len(x), count, replace=False)
        columns = self.plan["primary"]["probability_column_labels"]
        pair = self.plan["belkin_history"]["pair"]
        primary = self.models["primary"]["model"]
        auxiliary = self.models["belkin_gate"]["model"]
        calls, times = 0, []
        for i, index in enumerate(indices):
            row = x[index:index + 1]
            start = perf_counter_ns()
            p = primary.predict_proba(row)
            elapsed = perf_counter_ns() - start
            use_gate = columns[p[0].argmax()] in pair
            if use_gate:
                start = perf_counter_ns()
                auxiliary.predict_proba(row)
                elapsed += perf_counter_ns() - start
            if i >= config["warmup"]:
                calls += int(use_gate)
                times.append(elapsed / 1e6)
        return {"samples": len(times), "secondary_calls": calls,
                "median_ms": float(np.median(times)), "p95_ms": float(np.percentile(times, 95))}
