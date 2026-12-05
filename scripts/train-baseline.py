import argparse
import hashlib
import json
import platform
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

from training_data import FEATURES, check_separation, load_config, load_split
from model_helpers import make_estimator, predict_labels


def train(root, config_path):
    config = load_config(config_path)
    training = load_split(root, config, "train")
    validation = load_split(root, config, "validation")
    check_separation(config, training, validation)
    x_train, y_train = training[:2]
    x_val, y_val = validation[:2]
    model, targets, weights, encoder = make_estimator(config, y_train)
    started = perf_counter()
    model.fit(x_train, targets, sample_weight=weights)
    fit_seconds = perf_counter() - started
    predictions = predict_labels(model, x_val, encoder)
    reference = DummyClassifier(strategy="most_frequent").fit(x_train, y_train).predict(x_val)
    report = classification_report(y_val, predictions, labels=config["known_classes"], output_dict=True, zero_division=0)
    started = perf_counter()
    model.predict(x_val[:1])
    single_seconds = perf_counter() - started
    versions = {name: version(name) for name in ("scikit-learn", "numpy", "scipy", "joblib", "scapy")}
    if config.get("model_type") == "xgboost":
        versions["xgboost"] = version("xgboost")
    bundle = {"model": model, "features": list(FEATURES), "config": config,
              "versions": versions, "label_encoder": encoder}
    model_path = root / "models" / f"{config['experiment']}.joblib"
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, model_path)
    reloaded = joblib.load(model_path)
    if reloaded["features"] != list(FEATURES) or not np.array_equal(
        predict_labels(reloaded["model"], x_val, reloaded["label_encoder"]), predictions
    ):
        raise ValueError("Saved model does not reproduce predictions")
    native = None
    if encoder is not None:
        native_path = model_path.with_suffix(".ubj")
        model.save_model(native_path)
        restored = type(model)()
        restored.load_model(native_path)
        if not np.array_equal(predict_labels(restored, x_val, encoder), predictions):
            raise ValueError("Native model does not reproduce predictions")
        native = {"sha256": hashlib.sha256(native_path.read_bytes()).hexdigest(), "reload_verified": True}
    result = {
        "experiment": config["experiment"], "config": config,
        "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
        "python": platform.python_version(), "versions": versions,
        "train": training[3], "validation": validation[3], "test_evaluated": False,
        "validation_accuracy": accuracy_score(y_val, predictions),
        "validation_macro_f1": f1_score(y_val, predictions, average="macro"),
        "majority_reference_macro_f1": f1_score(y_val, reference, average="macro"),
        "validation_classification_report": report,
        "confusion_labels": config["known_classes"],
        "confusion_matrix": confusion_matrix(y_val, predictions, labels=config["known_classes"]).tolist(),
        "prediction_counts": dict(Counter(predictions.tolist())),
        "fit_seconds": fit_seconds, "single_window_predict_seconds": single_seconds,
        "model_sha256": hashlib.sha256(model_path.read_bytes()).hexdigest(), "model_reload_verified": True,
        "native_model": native,
        "label_encoding": encoder.classes_.tolist() if encoder is not None else None,
    }
    destination = root / "reports" / f"{config['experiment']}.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Train: {len(y_train)}, validation: {len(y_val)}")
    print(f"Validation Macro-F1: {result['validation_macro_f1']:.4f}; majority reference: {result['majority_reference_macro_f1']:.4f}")
    print(f"Report: {destination}; test capture was not opened.")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("configs/baseline.json"))
    args = parser.parse_args()
    train(Path(__file__).resolve().parents[1], args.config)
