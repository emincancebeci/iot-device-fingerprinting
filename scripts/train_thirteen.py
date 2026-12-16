"""Fit the 1-day controls and 13-day candidates, then audit the fixed selection."""
import json
import platform
import shutil
import sys
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import joblib
import numpy as np

import final_data as files
from model_helpers import make_estimator, predict_labels
from open_set import class_probabilities
from prepare_thirteen import NAME, PLAN_SHA256, ROOT
from probability_calibration import calibration_metrics, fit_temperature, temperature_scale
from rehearse_evaluation import model_latency
from thirteen_data import load_data
from thirteen_metrics import assess, choose_candidate, choose_threshold, score


def block_reserved(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)):
        if any(day in str(args[0]) for day in ("16-09-24", "16-09-25", "16-09-26", "16-09-27", "16-10-12")):
            raise PermissionError("Reserved capture is outside the development plan")


def store_bundle(folder, bundle, calibration, expected):
    path = folder / (bundle["config"]["experiment"] + ".joblib")
    joblib.dump(bundle, path, compress=3)
    saved = joblib.load(path)
    matrix = calibration[0]
    known = saved["config"]["known_classes"]
    probabilities, columns = class_probabilities(saved["model"], matrix, saved["label_encoder"], known)
    if columns != bundle["probability_column_labels"] or not np.array_equal(probabilities, expected):
        raise ValueError("Saved model changed probabilities or their labels")
    predicted = np.array(columns)[probabilities.argmax(axis=1)]
    if not np.array_equal(predict_labels(saved["model"], matrix, saved["label_encoder"]), predicted):
        raise ValueError("Saved predictions disagree with probability column order")
    info = {"model_path": "models/" + path.name, "model_sha256": files.digest(path),
            "probability_column_labels": columns, "temperature": saved["temperature"]}
    if saved["label_encoder"] is not None:
        native = path.with_suffix(".ubj")
        saved["model"].save_model(native)
        restored = type(saved["model"])()
        restored.load_model(native)
        restored.set_params(n_jobs=1)
        raw, decoded = class_probabilities(restored, matrix, saved["label_encoder"], known)
        if decoded != columns or not np.array_equal(raw, expected):
            raise ValueError("Native XGBoost reload changed class probabilities")
        info.update(native_path="models/" + native.name, native_sha256=files.digest(native),
                    label_encoding=saved["label_encoder"].classes_.tolist())
    return info


def fit_one(folder, plan, source, training, calibration, selection, versions):
    days = len(training)
    family = "xgb" if source.get("model_type") == "xgboost" else "rf"
    name = f"{family}-{NAME}-{days}d"
    config = dict(source, experiment=name, captures={key: plan[key] for key in ("known_calibration", "validation")})
    config["captures"]["train"] = plan["train"][:days]
    matrix, labels = (np.concatenate(part) for part in zip(*training, strict=True))
    if set(labels) != set(config["known_classes"]) or not set(calibration[1]).issubset(set(labels)):
        raise ValueError("Training and calibration require known classes")
    model, target, weights, encoder = make_estimator(config, labels)
    start = perf_counter()
    model.fit(matrix, target, sample_weight=weights)
    seconds = perf_counter() - start
    raw, columns = class_probabilities(model, calibration[0], encoder, config["known_classes"])
    temperature = fit_temperature(raw, calibration[1], columns)
    bundle = {"model": model, "label_encoder": encoder, "features": config["features"],
              "probability_column_labels": columns, "temperature": temperature,
              "config": config, "study": plan, "versions": versions}
    scored = score(bundle, selection)
    threshold = choose_threshold(plan, selection[1], scored)
    bundle["threshold"] = threshold
    info = store_bundle(folder, bundle, calibration, raw)
    diagnostics = {name: calibration_metrics(temperature_scale(raw, value), calibration[1], columns)
                   for name, value in (("raw", 1), ("calibrated", temperature))}
    return {"id": name, "training_days": days, "training_rows": len(labels), "fit_seconds": seconds,
            "calibration": diagnostics, "threshold": threshold, **info,
            "selection": assess(plan, config, selection, scored, threshold)}


def audit_one(folder, candidate, plan, audit):
    path = folder / Path(candidate["model_path"]).name
    if files.digest(path) != candidate["model_sha256"]:
        raise ValueError("Model file changed before audit")
    bundle = joblib.load(path)
    scored = score(bundle, audit)
    candidate["audit"] = assess(plan, bundle["config"], audit, scored, candidate["threshold"])
    candidate["audit_fixed"] = assess(plan, bundle["config"], audit, scored, plan["fixed_threshold_control"])
    candidate["model_latency"] = model_latency(bundle["model"], audit[0], warmup=10, samples=200, seed=42)


def run():
    report = ROOT / f"reports/{NAME}.json"
    if report.exists() or any((ROOT / "models").glob(f"*-{NAME}-*")):
        raise FileExistsError("Preserve existing model and report files")
    revision = files.revision()
    plan, configs, training, calibration, validation, metadata = load_data()
    versions = {p: version(p) for p in ("numpy", "scipy", "scikit-learn", "joblib", "xgboost", "scapy")}
    result = {"experiment": NAME, "revision": revision, "plan_sha256_lf": PLAN_SHA256,
              "python": platform.python_version(), "versions": versions, "cpu": platform.processor(),
              "data": metadata, "sources": configs, "test_evaluated": False, "frozen_for_final_test": False,
              "candidates": []}
    for day, (matrix, labels) in zip([*plan["train"], plan["known_calibration"]], [*training, calibration], strict=True):
        summary = metadata[day]
        packets = matrix[labels == "Amazon Echo", configs[0]["features"].index("packet_count")]
        summary["echo_above_limit"] = int((packets > plan["echo_packet_count_gt"]).sum())
        summary["echo_maximum_packets"] = int(packets.max())
    with TemporaryDirectory(dir=ROOT / "models") as tmp:
        folder = Path(tmp)
        for days in plan["training_prefix_lengths"]:
            for config in configs:
                candidate = fit_one(folder, plan, config, training[:days], calibration, validation["selection"], versions)
                result["candidates"].append(candidate)
                print("Fitted", candidate["id"], "on", candidate["training_rows"], "windows", flush=True)
        result["selection_winner"] = choose_candidate(plan, result["candidates"])
        print("Selection closed:", result["selection_winner"], flush=True)
        for candidate in result["candidates"]:
            audit_one(folder, candidate, plan, validation["audit"])
            print("Audited", candidate["id"], flush=True)
        payload = json.dumps(result, indent=2, allow_nan=False) + "\n"
        for path in folder.iterdir():
            target = ROOT / "models" / path.name
            with path.open("rb") as source, target.open("xb") as dest:
                shutil.copyfileobj(source, dest)
        with report.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)


if __name__ == "__main__":
    sys.addaudithook(block_reserved)
    run()
