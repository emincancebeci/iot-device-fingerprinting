"""Compare 13 and 43 training days on the same later development windows."""
import json
import platform
import sys
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import joblib
import numpy as np

from evaluate_iotraffic import HISTORY, load_model, predict
from extended_data import NAME, ROOT, SHA, baseline_plan, inputs, load_batches
from final_data import digest, read_json, revision
from iotraffic_metrics import device_counts, summarize
from model_helpers import make_estimator
from open_set import UNKNOWN_LABEL, class_probabilities
from probability_calibration import fit_temperature
from rehearse_evaluation import model_latency
from train_thirteen import block_reserved, store_bundle


RESULT = ROOT / f"reports/{NAME}.json"
MODELS = ROOT / "models"


def calibrate(bundle, calibration):
    x, y = calibration
    classes = bundle["config"]["known_classes"]
    raw, columns = class_probabilities(bundle["model"], x, bundle["label_encoder"], classes)
    if columns != bundle.get("probability_column_labels", columns):
        raise ValueError("Changed probability column order")
    return dict(bundle, temperature=fit_temperature(raw, y, columns), probability_column_labels=columns), raw


def train(folder, family, plan, source, training, calibration, versions, *, experiment=NAME):
    x, y = training
    if set(y) != set(source["known_classes"]):
        raise ValueError("Expected all eight known classes and no unknown rows")
    name = f"{family}-{experiment}"
    captures = {"train": baseline_plan()["train"], **{k: v for k, v in plan.items() if k.endswith("_utc")}}
    config = dict(source, experiment=name, captures=captures)
    model, target, weights, encoder = make_estimator(config, y)
    start = perf_counter()
    model.fit(x, target, sample_weight=weights)
    elapsed = perf_counter() - start
    bundle, raw = calibrate({"model": model, "label_encoder": encoder, "config": config,
                             "features": source["features"], "study": plan, "versions": versions,
                             "threshold": plan["threshold"]}, calibration)
    info = store_bundle(folder, bundle, calibration, raw)
    info.update(fit_seconds=elapsed, threshold=bundle["threshold"])
    return info


def assess(bundle, validation, plan, archive, history):
    counts = {}
    labels = archive["known"] | archive["reference_unknown"]
    for device, label in labels.items():
        x, minutes = validation[device]
        raw, base, revised = predict(bundle, x, minutes, device, history)
        counts[label] = device_counts(label, raw, base, revised, history["pair"])
        if device == "AmazonEcho":
            dense = base[x[:, 0] > plan["echo_packets_gt"]]
            echo = {"support": len(dense), "correct_accepted": int((dense == label).sum()),
                    "rejected": int((dense == UNKNOWN_LABEL).sum()),
                    "wrong_accepted": int(((dense != label) & (dense != UNKNOWN_LABEL)).sum())}
    result = summarize(counts, archive, bundle["config"]["known_classes"], history["pair"],
                       plan["max_false_rejection_global_and_per_class"])
    result["unknown"] = result["unknown"]["all"]
    result["dense_echo"] = echo
    result["temperature"] = bundle["temperature"]
    result["threshold"] = bundle["threshold"]
    return result


def evaluate(folder, family, info, config, context, batches, history):
    plan, archive, _, old = context
    _, calibration, validation = batches
    reference, = [row for row in old["candidates"] if row["id"] == f"{family}-thirteen-day-v1-13d"]
    original = load_model(reference, archive, config)
    adjusted, _ = calibrate(original, calibration)
    path = folder / Path(info["model_path"]).name
    if digest(path) != info["model_sha256"]:
        raise ValueError("Changed fitted model")
    extended = joblib.load(path)
    scores = {}
    for key, bundle in (("13d_original", original), ("13d_recalibrated", adjusted), ("43d", extended)):
        print("Validating", family, key, flush=True)
        scores[key] = assess(bundle, validation, plan, archive, history)
        if key != "13d_recalibrated":
            matrix = np.concatenate([x for x, _ in validation.values()])
            scores[key]["model_latency"] = model_latency(bundle["model"], matrix, warmup=10, samples=200, seed=42)
    return dict(info, control_sha256=reference["model_sha256"], validation=scores)


def run():
    code = revision()
    context = inputs()
    plan, archive, records, old = context
    if RESULT.exists() or any(MODELS.glob(f"*-{NAME}.*")):
        raise FileExistsError("Preserve existing experiment outputs")
    if digest(HISTORY) != archive["history_plan_sha256"]:
        raise ValueError("Changed history rule")
    history = read_json(HISTORY)
    batches = load_batches(plan, archive, records, old)
    training, calibration, validation = batches
    versions = {package: version(package) for package in old["versions"]}
    result = {"experiment": NAME, "revision": code, "plan_sha256_lf": SHA, "versions": versions,
              "cpu": platform.processor(), "python": platform.python_version(), "independent_test": False,
              "features": old["sources"][0]["features"], "known_classes": old["sources"][0]["known_classes"],
              "training": Counter(training[1].tolist()), "calibration": Counter(calibration[1].tolist()),
              "validation": {key: len(x) for key, (x, _) in validation.items()}, "models": {}}
    with TemporaryDirectory(dir=MODELS) as tmp:
        folder = Path(tmp)
        families = dict(zip(plan["models"], old["sources"], strict=True))
        for family, config in families.items():
            print("Fitting", family, len(training[1]), flush=True)
            result["models"][family] = train(folder, family, plan, config, training, calibration, versions)
        for family, config in families.items():
            info = result["models"][family]
            result["models"][family] = evaluate(folder, family, info, config, context, batches, history)
        payload = json.dumps(result, allow_nan=False, indent=2) + "\n"
        for path in folder.iterdir():
            (MODELS / path.name).hardlink_to(path)
        with RESULT.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)


if __name__ == "__main__":
    sys.addaudithook(block_reserved)
    run()
