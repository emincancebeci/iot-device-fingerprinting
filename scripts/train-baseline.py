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
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

from training_data import FEATURES, check_separation, load_config, load_split


def train(root, config_path):
    config = load_config(config_path)
    training = load_split(root, config, "train")
    validation = load_split(root, config, "validation")
    check_separation(config, training, validation)
    x_train, y_train = training[:2]
    x_val, y_val = validation[:2]
    model = RandomForestClassifier(**config["random_forest"])
    started = perf_counter()
    model.fit(x_train, y_train)
    fit_seconds = perf_counter() - started
    predictions = model.predict(x_val)
    reference = DummyClassifier(strategy="most_frequent").fit(x_train, y_train).predict(x_val)
    report = classification_report(y_val, predictions, labels=config["known_classes"], output_dict=True, zero_division=0)
    started = perf_counter()
    model.predict(x_val[:1])
    single_seconds = perf_counter() - started
    versions = {name: version(name) for name in ("scikit-learn", "numpy", "scipy", "joblib", "scapy")}
    bundle = {"model": model, "features": list(FEATURES), "config": config, "versions": versions}
    model_path = root / "models" / f"{config['experiment']}.joblib"
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, model_path)
    reloaded = joblib.load(model_path)
    if reloaded["features"] != list(FEATURES) or not np.array_equal(reloaded["model"].predict(x_val), predictions):
        raise ValueError("Saved model does not reproduce predictions")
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
