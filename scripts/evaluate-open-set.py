import argparse
import csv
import hashlib
import json
import platform
import sys
from collections import Counter
from datetime import datetime
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import f1_score

from model_helpers import predict_labels
from open_set import UNKNOWN_LABEL, class_scores, evaluate, select_threshold
from training_data import SCHEMAS, load_config, load_split


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def run(root, study_path):
    study = read_json(study_path)
    experiment = study["experiment"]
    outputs = [root / f"reports/{experiment}{suffix}" for suffix in (".json", "-decision.json", "-thresholds.csv")]
    if any(path.exists() for path in outputs):
        raise FileExistsError("Open-set results already exist; use a new experiment version")
    if study["validation_capture"] != "16-09-24" or study["calibration"] != "none" or study["reject_rule"] != "score < threshold":
        raise ValueError("Unsupported open-set experiment design")
    if study["score"] != "max_class_probability_uncalibrated" or study["threshold_grid_denominator"] != 100:
        raise ValueError("Unsupported score or threshold grid")
    cutoff = datetime.fromisoformat(study["selection_cutoff_utc"])
    if cutoff.utcoffset() is None or cutoff.utcoffset().total_seconds() != 0:
        raise ValueError("Selection cutoff must be UTC")

    def block_test(event, args):
        if event == "open" and isinstance(args[0], (str, bytes)) and "16-09-25" in str(args[0]):
            raise PermissionError("Final test files remain closed during threshold development")

    sys.addaudithook(block_test)
    protected = [path for path in (root / "configs").glob("*.json")]
    old_configs = [load_config(path) for path in protected if "features" in read_json(path)]
    protected += [root / f"reports/{config['experiment']}.json" for config in old_configs]
    protected += [root / f"models/{config['experiment']}.joblib" for config in old_configs]
    protected += [root / f"models/{config['experiment']}.ubj" for config in old_configs if config.get("model_type") == "xgboost"]
    protected += [root / "reports" / manifest for fields, suffix, manifest in SCHEMAS.values()]
    protected += [root / f"data/processed/{capture}-{suffix}.csv"
                  for fields, suffix, manifest in SCHEMAS.values() for capture in ("16-09-23", "16-09-24")]
    protected += [root / f"reports/{family}-{suffix}" for family in ("timing", "protocol", "dns-target")
                  for suffix in ("model-comparison.csv", "ablation-v1.json")]
    protected.append(root / "reports/baseline-model-comparison.csv")
    before = {path.relative_to(root).as_posix(): digest(path) for path in protected}
    versions = {name: version(name) for name in ("numpy", "scikit-learn", "joblib", "xgboost", "scipy", "scapy")}
    candidates, curves, reference_config, reference_data = [], [], None, None
    for source in study["candidates"]:
        config_path = root / source
        config = load_config(config_path)
        if config["feature_schema"] != study["feature_schema"] or config["captures"] != {
            "train": "16-09-23", "validation": "16-09-24", "test": "16-09-25"
        }:
            raise ValueError("Candidate feature schema or capture roles differ from the fixed design")
        if reference_config is not None:
            for field in ("feature_schema", "features", "window_seconds", "minimum_packets", "drop_boundary_windows",
                          "captures", "known_classes", "unknown_validation_classes", "unknown_test_classes"):
                if config[field] != reference_config[field]:
                    raise ValueError(f"Candidate experiment settings differ: {field}")
        reference_config = config
        known = load_split(root, config, "validation", include_window_starts=True)
        unknown = load_split(root, config, "validation", class_group="unknown_validation_classes", include_window_starts=True)
        if known[2] & unknown[2]:
            raise ValueError("Known/unknown validation windows overlap")
        if reference_data is not None and (known[2] != reference_data[0] or unknown[2] != reference_data[1]):
            raise ValueError("Models must score the same known/unknown samples")
        reference_data = known[2], unknown[2]
        report = read_json(root / f"reports/{config['experiment']}.json")
        model_path = root / f"models/{config['experiment']}.joblib"
        if digest(model_path) != report["model_sha256"] or report["config"] != config or report["python"] != platform.python_version():
            raise ValueError("Saved model provenance differs from its report/config/runtime")
        if any(versions[name] != value for name, value in report["versions"].items()):
            raise ValueError("Model package versions differ from the recorded run")
        bundle = joblib.load(model_path)
        if bundle["features"] != config["features"] or bundle["config"] != config:
            raise ValueError("Model bundle feature order/config differs")
        model, encoder = bundle["model"], bundle["label_encoder"]
        predictions, scores, columns = class_scores(model, known[0], encoder, config["known_classes"])
        unknown_predictions, unknown_scores, unknown_columns = class_scores(model, unknown[0], encoder, config["known_classes"])
        if columns != unknown_columns or not np.array_equal(predictions, predict_labels(model, known[0], encoder)):
            raise ValueError("Probability-column mapping does not reproduce model predictions")
        if not np.isclose(f1_score(known[1], predictions, average="macro"), report["validation_macro_f1"], rtol=0, atol=1e-12):
            raise ValueError("Known validation score differs from the preserved result")
        summaries, masks = {}, []
        for name, data, classes in (("known", known, config["known_classes"]),
                                    ("unknown", unknown, config["unknown_validation_classes"])):
            summary = dict(data[3])
            stamps = summary.pop("window_starts_utc")
            mask = np.array([datetime.fromisoformat(stamp) < cutoff for stamp in stamps])
            for part in (mask, ~mask):
                if set(data[1][part]) != set(classes):
                    raise ValueError("Every class needs support in both chronological validation portions")
            masks.append(mask)
            summaries[name] = summary
            summaries[name]["selection_class_counts"] = dict(Counter(data[1][mask].tolist()))
            summaries[name]["audit_class_counts"] = dict(Counter(data[1][~mask].tolist()))
        known_selection, unknown_selection = masks
        selected, curve = select_threshold(scores[known_selection], unknown_scores[unknown_selection],
                                            unknown[1][unknown_selection], np.arange(101) / 100,
                                            study["maximum_selection_known_false_reject_rate"])
        threshold = selected["threshold"]
        def metrics(known_mask, unknown_mask):
            return evaluate(known[1][known_mask], predictions[known_mask], scores[known_mask],
                            unknown[1][unknown_mask], unknown_predictions[unknown_mask], unknown_scores[unknown_mask],
                            threshold, config["known_classes"])
        selection = metrics(known_selection, unknown_selection)
        candidates.append({"experiment": config["experiment"], "model_sha256": report["model_sha256"],
                           "known_full_validation_macro_f1_before_rejection": report["validation_macro_f1"],
                           "config": config, "probability_column_labels": columns, "data": summaries,
                           "selection": selection,
                           "_masks": (known_selection, unknown_selection), "_scores": (scores, unknown_scores),
                           "_labels": (known[1], predictions, unknown[1], unknown_predictions)})
        curves.extend({"experiment": config["experiment"], **{key: value for key, value in row.items() if key != "unknown_by_class"}}
                      for row in curve)
    winner_index = max(range(len(candidates)), key=lambda index: (
        candidates[index]["selection"]["unknown_macro_recall"],
        candidates[index]["selection"]["known_macro_f1_after_rejection"],
        -candidates[index]["selection"]["known_false_reject_rate"]))
    winner_name = candidates[winner_index]["experiment"]
    for candidate in candidates:
        known_mask, unknown_mask = candidate.pop("_masks")
        scores, unknown_scores = candidate.pop("_scores")
        labels, predictions, unknown_labels, unknown_predictions = candidate.pop("_labels")
        candidate["audit"] = evaluate(labels[~known_mask], predictions[~known_mask], scores[~known_mask],
                                      unknown_labels[~unknown_mask], unknown_predictions[~unknown_mask], unknown_scores[~unknown_mask],
                                      candidate["selection"]["threshold"], candidate["config"]["known_classes"])
        candidate["audit_known_false_reject_limit_exceeded"] = (
            candidate["audit"]["known_false_reject_rate"] > study["maximum_selection_known_false_reject_rate"])
    if before != {path.relative_to(root).as_posix(): digest(path) for path in protected}:
        raise ValueError("A preserved experiment artifact changed")
    winner = candidates[winner_index]
    decision = {"experiment": experiment, "status": "provisional_validation_selected", "frozen_for_final_test": False,
                "model_experiment": winner_name, "model_path": f"models/{winner_name}.joblib",
                "model_sha256": winner["model_sha256"], "feature_schema": study["feature_schema"],
                "features": winner["config"]["features"], "probability_column_labels": winner["probability_column_labels"],
                "threshold": winner["selection"]["threshold"], "score": study["score"], "reject_rule": study["reject_rule"],
                "unknown_label": UNKNOWN_LABEL, "calibration": "none", "test_evaluated": False}
    result = {"experiment": experiment, "study": study, "study_sha256": digest(study_path),
              "python": platform.python_version(), "versions": versions, "candidates": candidates,
              "selected_experiment": winner_name, "test_evaluated": False, "test_access_blocked": True,
              "preserved_sha256_unchanged": before,
              "audit_limitation": "Later validation windows were excluded from threshold/model selection in this run, but used in prior feature development; not an independent final test."}
    outputs[0].write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    outputs[1].write_text(json.dumps(decision, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with outputs[2].open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(curves[0]))
        writer.writeheader()
        writer.writerows(curves)
    print(f"Selected on first-half validation: {winner_name}, threshold={decision['threshold']:.2f}")
    for candidate in candidates:
        audit = candidate["audit"]
        print(f"{candidate['experiment']}: later-half unknown macro recall={audit['unknown_macro_recall']:.4f}, known false rejection={audit['known_false_reject_rate']:.4f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("configs/open-set-v1.json"))
    args = parser.parse_args()
    run(Path(__file__).resolve().parents[1], args.config.resolve())
