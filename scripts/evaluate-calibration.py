import argparse
import csv
import hashlib
import json
import platform
import sys
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np

from model_helpers import make_estimator, predict_labels
from open_set import UNKNOWN_LABEL, class_probabilities, evaluate, select_threshold
from probability_calibration import calibration_metrics, chronological_mask, fit_temperature, temperature_scale
from training_data import SCHEMAS, check_separation, load_config, load_split


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(root, study_path):
    study = json.loads(study_path.read_text(encoding="utf-8"))
    name = study["experiment"]
    destinations = [root / f"reports/{name}{suffix}" for suffix in (".json", "-decision.json", "-thresholds.csv")]
    model_paths = [root / f"models/{family}-{name}.joblib" for family in ("rf", "xgb")]
    native_path = root / f"models/xgb-{name}.ubj"
    if any(path.exists() for path in destinations + model_paths + [native_path]):
        raise FileExistsError("Calibration experiment artifacts exist; use a new experiment version")
    if study["methods"] != ["raw", "temperature"] or study["feature_schema"] != "window-features-v5-protocol" or study["threshold_grid_denominator"] != 100:
        raise ValueError("Unsupported calibration study design")

    def block_test(event, args):
        if event == "open" and isinstance(args[0], (str, bytes)) and "16-09-25" in str(args[0]):
            raise PermissionError("Final test files remain closed during calibration development")

    sys.addaudithook(block_test)
    preserved = list((root / "configs").glob("*.json")) + list((root / "reports").glob("*.json"))
    preserved += list((root / "reports").glob("*.csv")) + list((root / "models").glob("*.joblib")) + list((root / "models").glob("*.ubj"))
    preserved += [root / f"data/processed/{capture}-{suffix}.csv" for fields, suffix, manifest in SCHEMAS.values()
                  for capture in ("16-09-23", "16-09-24")]
    preserved = [path for path in preserved if "16-09-25" not in path.name]
    before = {path.relative_to(root).as_posix(): digest(path) for path in preserved}
    configurations = [load_config(root / source) for source in study["sources"]]
    if [config.get("model_type", "random_forest") for config in configurations] != ["random_forest", "xgboost"]:
        raise ValueError("The fixed study requires one RF and one XGBoost source in that order")
    reference = configurations[0]
    for config in configurations:
        for field in ("features", "feature_schema", "captures", "known_classes", "unknown_validation_classes",
                      "unknown_test_classes", "window_seconds", "minimum_packets", "drop_boundary_windows"):
            if config[field] != reference[field]:
                raise ValueError(f"Model development data rules differ: {field}")
        if config["feature_schema"] != study["feature_schema"] or config["captures"] != {
            "train": "16-09-23", "validation": "16-09-24", "test": "16-09-25"
        }:
            raise ValueError("Incorrect fixed capture roles or feature schema")
    training = load_split(root, reference, "train", include_window_starts=True)
    known = load_split(root, reference, "validation", include_window_starts=True)
    unknown = load_split(root, reference, "validation", class_group="unknown_validation_classes", include_window_starts=True)
    check_separation(reference, training, known)
    if known[2] & unknown[2]:
        raise ValueError("Known and unknown validation keys overlap")
    fit = chronological_mask(training, study["fit_calibration_cutoff_utc"], reference["known_classes"])
    known_selection = chronological_mask(known, study["selection_cutoff_utc"], reference["known_classes"])
    unknown_selection = chronological_mask(unknown, study["selection_cutoff_utc"], reference["unknown_validation_classes"])
    versions = {package: version(package) for package in ("numpy", "scipy", "scikit-learn", "joblib", "xgboost", "scapy")}
    result = {"experiment": name, "study": study, "study_sha256": digest(study_path),
              "python": platform.python_version(), "versions": versions, "data": {}, "bases": [], "candidates": [],
              "test_evaluated": False, "test_access_blocked": True,
              "audit_limitation": "Both validation halves were used in previous development; later-half metrics are descriptive, not independent final-test evidence."}
    for key, data, mask in (("training", training, fit), ("known_validation", known, known_selection),
                            ("unknown_validation", unknown, unknown_selection)):
        summary = {field: value for field, value in data[3].items() if field != "window_starts_utc"}
        summary["earlier_class_counts"] = dict(Counter(data[1][mask].tolist()))
        summary["later_class_counts"] = dict(Counter(data[1][~mask].tolist()))
        result["data"][key] = summary
    pending, curves = [], []
    for source, path in zip(configurations, model_paths):
        config = dict(source, experiment=path.stem)
        model, labels, weights, encoder = make_estimator(config, training[1][fit])
        started = perf_counter()
        model.fit(training[0][fit], labels, sample_weight=weights)
        fit_seconds = perf_counter() - started
        calibration_probabilities, columns = class_probabilities(model, training[0][~fit], encoder, config["known_classes"])
        temperature = fit_temperature(calibration_probabilities, training[1][~fit], columns)
        known_probabilities, known_columns = class_probabilities(model, known[0], encoder, config["known_classes"])
        unknown_probabilities, unknown_columns = class_probabilities(model, unknown[0], encoder, config["known_classes"])
        if columns != known_columns or columns != unknown_columns:
            raise ValueError("Probability-column mapping changed between partitions")
        predictions = np.asarray(columns)[known_probabilities.argmax(axis=1)]
        unknown_predictions = np.asarray(columns)[unknown_probabilities.argmax(axis=1)]
        if not np.array_equal(predictions, predict_labels(model, known[0], encoder)):
            raise ValueError("Probability-column mapping does not reproduce predictions")
        bundle = {"model": model, "label_encoder": encoder, "features": config["features"], "config": config,
                  "study": study, "temperature": temperature, "probability_column_labels": columns, "versions": versions}
        joblib.dump(bundle, path)
        reloaded = joblib.load(path)
        restored_probabilities, restored_columns = class_probabilities(reloaded["model"], known[0], reloaded["label_encoder"], config["known_classes"])
        if restored_columns != columns or not np.array_equal(restored_probabilities, known_probabilities) or not np.array_equal(
            temperature_scale(restored_probabilities, reloaded["temperature"]), temperature_scale(known_probabilities, temperature)
        ):
            raise ValueError("Saved model/calibrator does not reproduce scores")
        native = None
        if encoder is not None:
            model.save_model(native_path)
            restored = type(model)()
            restored.load_model(native_path)
            if not np.array_equal(predict_labels(restored, known[0], encoder), predictions):
                raise ValueError("Native model class mapping does not reproduce predictions")
            native = {"path": native_path.relative_to(root).as_posix(), "sha256": digest(native_path), "reload_verified": True}
        base = {"experiment": config["experiment"], "config": config, "model_path": path.relative_to(root).as_posix(),
                "model_sha256": digest(path), "temperature": temperature, "fit_seconds": fit_seconds,
                "probability_column_labels": columns, "label_encoding": encoder.classes_.tolist() if encoder is not None else None,
                "model_reload_verified": True, "native_model": native,
                "calibration_tail": {method: calibration_metrics(temperature_scale(calibration_probabilities, value), training[1][~fit], columns)
                                     for method, value in (("raw", 1), ("temperature", temperature))}}
        result["bases"].append(base)
        for method in study["methods"]:
            value = 1.0 if method == "raw" else temperature
            calibrated_known = temperature_scale(known_probabilities, value)
            calibrated_unknown = temperature_scale(unknown_probabilities, value)
            if not np.array_equal(calibrated_known.argmax(axis=1), known_probabilities.argmax(axis=1)) or not np.array_equal(
                calibrated_unknown.argmax(axis=1), unknown_probabilities.argmax(axis=1)
            ):
                raise ValueError("Temperature must preserve class decisions before rejection")
            scores, unknown_scores = calibrated_known.max(axis=1), calibrated_unknown.max(axis=1)
            selected, curve = select_threshold(scores[known_selection], unknown_scores[unknown_selection], unknown[1][unknown_selection],
                                              np.arange(101) / 100, study["maximum_selection_known_false_reject_rate"],
                                              known_labels=known[1][known_selection],
                                              maximum_class_false_reject_rate=study["maximum_selection_class_false_reject_rate"])
            threshold = selected["threshold"]
            candidate = {"id": f"{config['experiment']}-{method}", "base_experiment": config["experiment"],
                         "method": method, "temperature": value, "threshold": threshold,
                         "selection": evaluate(known[1][known_selection], predictions[known_selection], scores[known_selection],
                                               unknown[1][unknown_selection], unknown_predictions[unknown_selection], unknown_scores[unknown_selection],
                                               threshold, config["known_classes"]),
                         "known_probability_diagnostics": {"selection": calibration_metrics(calibrated_known[known_selection], known[1][known_selection], columns)}}
            result["candidates"].append(candidate)
            pending.append((candidate, calibrated_known, calibrated_unknown, predictions, unknown_predictions, columns))
            curves.extend({"candidate": candidate["id"], **{key: value for key, value in row.items() if key != "unknown_by_class"}}
                          for row in curve)
    winner = max(result["candidates"], key=lambda candidate: (candidate["selection"]["unknown_macro_recall"],
                 candidate["selection"]["known_macro_f1_after_rejection"], -candidate["selection"]["known_false_reject_rate"]))
    result["selected_candidate"] = winner["id"]
    for candidate, probabilities, unknown_probabilities, predictions, unknown_predictions, columns in pending:
        candidate["audit"] = evaluate(known[1][~known_selection], predictions[~known_selection], probabilities[~known_selection].max(axis=1),
                                      unknown[1][~unknown_selection], unknown_predictions[~unknown_selection], unknown_probabilities[~unknown_selection].max(axis=1),
                                      candidate["threshold"], reference["known_classes"])
        candidate["known_probability_diagnostics"]["audit"] = calibration_metrics(probabilities[~known_selection], known[1][~known_selection], columns)
        candidate["audit_budgets_passed"] = (candidate["audit"]["known_false_reject_rate"] <= study["maximum_selection_known_false_reject_rate"] and
            max(row["false_reject_rate"] for row in candidate["audit"]["known_rejection_by_class"].values()) <= study["maximum_selection_class_false_reject_rate"])
    if before != {path.relative_to(root).as_posix(): digest(path) for path in preserved}:
        raise ValueError("A preserved experiment artifact changed")
    result["preserved_sha256_unchanged"] = before
    selected_base = next(base for base in result["bases"] if base["experiment"] == winner["base_experiment"])
    decision = {"experiment": name, "status": "provisional_validation_selected", "frozen_for_final_test": False,
                "candidate": winner["id"], "model_path": selected_base["model_path"], "model_sha256": selected_base["model_sha256"],
                "features": reference["features"], "feature_schema": reference["feature_schema"], "probability_column_labels": selected_base["probability_column_labels"],
                "method": winner["method"], "temperature": winner["temperature"], "threshold": winner["threshold"],
                "reject_rule": "max(transformed_class_probabilities) < threshold", "unknown_label": UNKNOWN_LABEL,
                "audit_budgets_passed": winner["audit_budgets_passed"], "test_evaluated": False}
    for path, value in zip(destinations[:2], (result, decision)):
        with path.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(value, indent=2, ensure_ascii=False) + "\n")
    with destinations[2].open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(curves[0]))
        writer.writeheader()
        writer.writerows(curves)
    print(f"Selected on earlier validation only: {winner['id']}, threshold={winner['threshold']:.2f}")
    for candidate in result["candidates"]:
        audit = candidate["audit"]
        print(f"{candidate['id']}: unknown macro recall={audit['unknown_macro_recall']:.4f}, known false rejection={audit['known_false_reject_rate']:.4f}, class budgets passed={candidate['audit_budgets_passed']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("configs/calibration-v1.json"))
    args = parser.parse_args()
    run(Path(__file__).resolve().parents[1], args.config.resolve())
