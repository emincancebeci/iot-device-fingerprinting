"""Apply the two fixed 13-day models and the original Belkin rule to separate UTC months."""
import json
import platform
from datetime import UTC, datetime
from importlib.metadata import version

import joblib
import numpy as np

from belkin_history import smooth
from final_data import read_json, revision
from iotraffic_metrics import device_counts, summarize
from iotraffic_windows import OUTPUT, period_bounds
from open_set import UNKNOWN_LABEL, class_probabilities
from probability_calibration import temperature_scale
from rehearse_evaluation import model_latency
from training_data import SCHEMAS
from unpack_iotraffic import NAME, PLAN_SHA, RAW, ROOT, digest, load_plan


RESULT = ROOT / f"reports/{NAME}.json"
HISTORY = ROOT / "configs/belkin-history-v1.json"


def load_table(plan, device, month, stats):
    if month not in plan["periods_utc"] or device not in plan["device_id_sha256"]:
        raise ValueError("Unplanned device or month")
    path = OUTPUT / f"{device}-{month}.npz"
    if digest(path) != stats["sha256"]:
        raise ValueError("Changed feature table")
    with np.load(path, allow_pickle=False) as data:
        x, minutes = data["x"], data["minutes"]
    start, end = period_bounds(month)
    n = stats["kept"]
    if (minutes.dtype != np.int64 or minutes.shape != (n,) or np.any(np.diff(minutes) <= 0)
            or np.any(minutes < start // 60) or np.any(minutes >= end // 60)
            or n + stats["boundary"] + stats["low_count"] != stats["active"]
            or stats["boundary"] != min(2, stats["active"])):
        raise ValueError("Invalid device minutes or filter counts")
    if (x.shape != (n, len(SCHEMAS[plan["feature_schema"]][0])) or not np.isfinite(x).all()
            or (x < 0).any() or (x[:, 0] < plan["minimum_packets"]).any()
            or x[:, 0].sum() > stats["packets"] or (x[:, 3:5].sum(axis=1) < x[:, 0]).any()
            or (x[:, 3:5] > x[:, :1]).any()
            or not np.allclose(x[:, -7:].sum(axis=1), 1, atol=1e-12, rtol=0)):
        raise ValueError("Invalid v5 feature matrix")
    return x, minutes


def verify_data(plan):
    receipt = read_json(RAW / "manifest.json")
    data = read_json(OUTPUT / "manifest.json")
    if (data["plan_sha256"] != PLAN_SHA or receipt["archive_sha256"] != plan["archive"]["sha256"]
            or set(data["devices"]) != set(plan["device_id_sha256"])):
        raise ValueError("Unexpected data provenance")
    for device, record in data["devices"].items():
        if (record["pcap_sha256"] != receipt["files"][device]["sha256"]
                or set(record["months"]) != set(plan["periods_utc"])):
            raise ValueError("Unexpected device file or month")
        for month, stats in record["months"].items():
            x, minutes = load_table(plan, device, month, stats)
            stats.update(days_with_kept_windows=len(np.unique(minutes // 1440)),
                         sent_packets=int(x[:, 3].sum()), received_packets=int(x[:, 4].sum()))
    return data["devices"]


def load_model(row, plan, config):
    path = ROOT / row["model_path"]
    if digest(path) != row["model_sha256"]:
        raise ValueError("Unexpected fitted model")
    bundle = joblib.load(path)
    saved = bundle["config"]
    if (row["training_days"] != 13 or saved["experiment"] != row["id"]
            or saved["feature_schema"] != plan["feature_schema"]
            or tuple(bundle["features"]) != SCHEMAS[plan["feature_schema"]][0]
            or config["features"] != bundle["features"] or bundle["model"].n_features_in_ != len(bundle["features"])
            or saved["features"] != bundle["features"] or saved["known_classes"] != config["known_classes"]
            or row["threshold"] != plan["fixed_threshold"]
            or any(bundle[k] != row[k] for k in ("temperature", "threshold", "probability_column_labels"))):
        raise ValueError("Changed model configuration or calibration")
    return bundle


def predict(bundle, x, minutes, device, history):
    if not len(minutes):
        empty = np.array([], dtype=str)
        return empty, empty, empty
    raw, columns = class_probabilities(bundle["model"], x, bundle["label_encoder"],
                                       bundle["config"]["known_classes"])
    if columns != bundle["probability_column_labels"]:
        raise ValueError("Changed class order")
    calibrated = temperature_scale(raw, bundle["temperature"])
    if not np.array_equal(raw.argmax(axis=1), calibrated.argmax(axis=1)):
        raise ValueError("Changed winner after calibration")
    keys = [(device, datetime.fromtimestamp(int(t) * 60, UTC)) for t in minutes]
    base, revised = smooth(calibrated, columns, keys, bundle["threshold"], history)
    return np.asarray(columns)[raw.argmax(axis=1)], base, revised


def evaluate_month(month, data, plan, history, bundle):
    labels = plan["known"] | plan["reference_unknown"] | plan["new_unknown"]
    counts, matrices = {}, []
    for device, label in labels.items():
        x, minutes = load_table(plan, device, month, data[device]["months"][month])
        raw, base, revised = predict(bundle, x, minutes, device, history)
        counts[label] = device_counts(label, raw, base, revised, history["pair"])
        matrices.append(x)
        if device == "AmazonEcho":
            dense = base[x[:, 0] > plan["echo_packets_gt"]]
            echo = {"support": len(dense), "correct_accepted": int((dense == label).sum()),
                    "rejected": int((dense == UNKNOWN_LABEL).sum()),
                    "wrong_accepted": int(((dense != label) & (dense != UNKNOWN_LABEL)).sum())}
    result = summarize(counts, plan, bundle["config"]["known_classes"], history["pair"],
                       bundle["study"]["max_false_rejection_global_and_per_class"])
    result["history"]["unchanged_rejection_mask"] = True
    result["dense_echo"] = echo
    result["model_latency"] = model_latency(bundle["model"], np.concatenate(matrices),
                                            warmup=10, samples=200, seed=42)
    return result


def run():
    if RESULT.exists():
        raise FileExistsError("Preserve the existing monthly evaluation")
    plan = load_plan()
    if digest(HISTORY) != plan["history_plan_sha256"]:
        raise ValueError("Changed Belkin rule")
    history = read_json(HISTORY)
    source = ROOT / history["source"]
    if digest(source) != plan["model_report_sha256"] or history["models"] != plan["models"]:
        raise ValueError("Changed 13-day experiment")
    training = read_json(source)
    config = training["sources"][0]
    code = revision()
    data = verify_data(plan)
    result = {"experiment": NAME, "revision": code, "plan_sha256_lf": PLAN_SHA,
              "refit_or_tuning": False, "echo_packets_gt": plan["echo_packets_gt"],
              "archive_sha256": plan["archive"]["sha256"], "model_report_sha256": digest(source),
              "history_plan_sha256": digest(HISTORY), "features": config["features"],
              "known_classes": config["known_classes"], "devices": data, "models": {},
              "python": platform.python_version(), "cpu": platform.processor(), "os": platform.platform(),
              "versions": {p: version(p) for p in training["versions"]}}
    for name in plan["models"]:
        row, = [c for c in training["candidates"] if c["id"] == name]
        bundle = load_model(row, plan, config)
        info = {key: row[key] for key in ("model_path", "model_sha256", "probability_column_labels",
                                         "temperature", "threshold")}
        info["months"] = {}
        for month in plan["periods_utc"]:
            print("Evaluating", name, month, flush=True)
            info["months"][month] = evaluate_month(month, data, plan, history, bundle)
        result["models"][name] = info
    content = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)
    with RESULT.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(content + "\n")


if __name__ == "__main__":
    run()
