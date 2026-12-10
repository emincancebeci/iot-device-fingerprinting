"""Compare a volume-normalized feature view with the saved calibration-v1 controls."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import joblib
import numpy as np

from model_helpers import make_estimator
from open_set import class_probabilities, evaluate, select_threshold
from probability_calibration import chronological_mask, fit_temperature, temperature_scale
from training_data import check_separation, load_config, load_split

ROOT = Path(__file__).resolve().parents[1]
ECHO = "Amazon Echo"
SCHEMA = "window-view-v7-direction-shares"
VOLUME = ("packet_count", "captured_bytes", "sent_packets", "received_packets",
          "sent_bytes", "received_bytes")


def volume_normalized(matrix, fields):
    retained = [name for name in fields if name not in VOLUME]
    ratios = []
    for sent, received in (("sent_packets", "received_packets"), ("sent_bytes", "received_bytes")):
        outgoing = matrix[:, fields.index(sent)]
        total = outgoing + matrix[:, fields.index(received)]
        ratios.append(np.divide(outgoing, total, out=np.zeros_like(total, dtype=float), where=total > 0))
    return np.column_stack([matrix[:, [fields.index(name) for name in retained]], *ratios]), [
        *retained, "sent_packet_direction_share", "sent_byte_direction_share"]


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def summarize(known, unknown, kp, up, columns, km, um, threshold, high, classes):
    predictions = np.asarray(columns)
    kpred = predictions[kp[km].argmax(axis=1)]
    kscores = kp[km].max(axis=1)
    labels = known[1][km]
    result = evaluate(labels, kpred, kscores, unknown[1][um], predictions[up[um].argmax(axis=1)],
                      up[um].max(axis=1), threshold, classes)
    echo = labels == ECHO
    for name, mask in (("echo", echo), ("above_training_echo_max", echo & high[km])):
        correct = kpred[mask] == ECHO
        accepted = kscores[mask] >= threshold
        result[name] = {"rows": int(mask.sum()), "correct_before": int(correct.sum()),
                        "correct_accepted": int((correct & accepted).sum()), "rejected": int((~accepted).sum())}
    return result


def directional_size_view(matrix, fields):
    normalized, names = volume_normalized(matrix, fields)
    pooled_sizes = {"mean_packet_bytes", "min_packet_bytes", "max_packet_bytes", "std_packet_bytes"}
    retained = [name for name in names if name not in pooled_sizes]
    means = []
    for direction in ("sent", "received"):
        counts = matrix[:, fields.index(f"{direction}_packets")]
        sizes = matrix[:, fields.index(f"{direction}_bytes")]
        means.append(np.divide(sizes, counts, out=np.zeros_like(counts, dtype=float), where=counts > 0))
    return np.column_stack([normalized[:, [names.index(name) for name in retained]], *means]), [
        *retained, "mean_sent_packet_bytes", "mean_received_packet_bytes"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directional-size", action="store_true", help="Run the separately versioned v2 experiment")
    args = parser.parse_args()
    def deny_test(event, args):
        if event == "open" and "16-09-25" in str(args[0]):
            raise PermissionError("Final test excluded")
    sys.addaudithook(deny_test)
    experiment = "echo-robustness-v2" if args.directional_size else "echo-robustness-v1"
    output = ROOT / "reports" / f"{experiment}.json"
    transform = directional_size_view if args.directional_size else volume_normalized
    schema = "window-view-v8-directional-size" if args.directional_size else SCHEMA
    candidate_mode = "directional_size" if args.directional_size else "direction_shares"
    reference = read_json(ROOT / "reports/calibration-v1.json")
    study = reference["study"]
    cfg = load_config(ROOT / study["sources"][0])
    fields, classes = cfg["features"], cfg["known_classes"]
    train = load_split(ROOT, cfg, "train", include_window_starts=True)
    known, unknown = [load_split(ROOT, cfg, "validation", class_group=group, include_window_starts=True)
                      for group in ("known_classes", "unknown_validation_classes")]
    check_separation(cfg, train, known)
    check_separation(cfg, train, unknown)
    fit = chronological_mask(train, study["fit_calibration_cutoff_utc"], classes)
    km = chronological_mask(known, study["selection_cutoff_utc"], classes)
    um = chronological_mask(unknown, study["selection_cutoff_utc"], cfg["unknown_validation_classes"])
    count_column = fields.index("packet_count")
    max_echo = float(train[0][train[1] == ECHO, count_column].max())
    high = known[0][:, count_column] > max_echo
    x_train, view_fields = transform(train[0], fields)
    x_known, _ = transform(known[0], fields)
    x_unknown, _ = transform(unknown[0], fields)
    report = {"experiment": experiment, "source_study": study,
              "source_artifacts": {name: data[3]["sha256"] for name, data in
                                   (("train", train), ("validation", known))},
              "candidate_schema": schema, "candidate_features": view_fields, "test_evaluated": False,
              "training_echo_max_packets": max_echo, "results": {}}
    for source, base in zip(study["sources"], reference["bases"], strict=True):
        config = load_config(ROOT / source)
        path = ROOT / base["model_path"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != base["model_sha256"]:
            raise ValueError("Reference bundle hash mismatch")
        bundle = joblib.load(path)
        if bundle["features"] != fields:
            raise ValueError("Reference feature mismatch")
        model, labels, weights, encoder = make_estimator(config, train[1][fit])
        model.fit(x_train[fit], labels, sample_weight=weights)
        cal, columns = class_probabilities(model, x_train[~fit], encoder, classes)
        temperature = fit_temperature(cal, train[1][~fit], columns)
        for mode, estimator, encoding, v_known, v_unknown, temp in (
            ("control", bundle["model"], bundle["label_encoder"], known[0], unknown[0], bundle["temperature"]),
            (candidate_mode, model, encoder, x_known, x_unknown, temperature),
        ):
            kp, columns = class_probabilities(estimator, v_known, encoding, classes)
            up, ucols = class_probabilities(estimator, v_unknown, encoding, classes)
            if columns != ucols or columns != base["probability_column_labels"]:
                raise ValueError("Unexpected probability columns")
            kp, up = temperature_scale(kp, temp), temperature_scale(up, temp)
            chosen, _ = select_threshold(
                kp[km].max(axis=1), up[um].max(axis=1), unknown[1][um],
                np.arange(101) / 100, study["maximum_selection_known_false_reject_rate"],
                known_labels=known[1][km],
                maximum_class_false_reject_rate=study["maximum_selection_class_false_reject_rate"])
            threshold = chosen["threshold"]
            entry = {"temperature": temp, "threshold": threshold}
            for phase, k, u in (("selection", km, um), ("audit", ~km, ~um)):
                entry[phase] = summarize(known, unknown, kp, up, columns, k, u, threshold, high, classes)
            if mode == "control":
                expected = next(row for row in reference["candidates"] if row["id"] == f"{base['experiment']}-temperature")
                for phase in ("selection", "audit"):
                    if {key: entry[phase][key] for key in expected[phase]} != expected[phase]:
                        raise ValueError("Saved control metrics differ")
            report["results"][f"{config['experiment']}-{mode}"] = entry
    serialized = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)
    if output.exists():
        if read_json(output) != report:
            raise ValueError("Reproduced metrics differ from the saved report")
    else:
        with output.open("x", encoding="utf-8") as stream:
            stream.write(serialized + "\n")
    print(output)


if __name__ == "__main__":
    main()
