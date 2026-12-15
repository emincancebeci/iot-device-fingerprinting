"""Evaluate the same frozen RF on two subsequent captures, separately."""
import csv
import json
import platform
from datetime import datetime, timedelta
from importlib.metadata import version

import final_data as files
from final_evaluation import load_frozen_bundle, measure, select_capture_windows
from prepare_temporal import DAYS, PLAN, ROOT, paths
from rehearse_evaluation import score

OUTPUT = ROOT / "reports/temporal-check-v1.json"


def load_day(entry, decision, previous_end):
    day = entry["id"]
    table, manifest = paths(day)
    info = files.read_json(manifest)
    if (info["capture"] != day or info["source"] != entry["url"]
            or info["feature_schema"] != decision["feature_schema"]
            or info["device_list_sha256"] != decision["device_list_sha256"]
            or info["raw_sha256"] != files.digest(ROOT / f"data/raw/{day}/{day}.pcap")
            or info["features_sha256"] != files.digest(table)):
        raise ValueError("Follow-up provenance mismatch")
    first = datetime.fromisoformat(info["first_packet_utc"])
    last = datetime.fromisoformat(info["last_packet_utc"])
    if first < previous_end or first >= last:
        raise ValueError("Overlapping or invalid capture interval")
    with table.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["capture_id", "mac", "device_label", "window_start_utc", "window_seconds", *decision["features"]]:
            raise ValueError("Unexpected v5 header")
        rows = list(reader)
    if len(rows) != info["feature_rows"]:
        raise ValueError("Incomplete follow-up data")
    known, unknown, summary = select_capture_windows(rows, decision, previous_end, day)
    start = first.replace(second=0, microsecond=0)
    end = last.replace(second=0, microsecond=0)
    if summary["first_window_utc"] != start.isoformat() or summary["last_window_utc"] != end.isoformat():
        raise ValueError("Labelled boundaries differ from capture boundaries")
    return (known, unknown, summary), end + timedelta(minutes=1)


def echo_check(bundle, decision, known, limit):
    matrix, labels = known
    echo = matrix[labels == "Amazon Echo"]
    counts = echo[:, decision["features"].index("packet_count")]
    dense = echo[counts > limit]
    result = {"maximum_packets": int(counts.max()), "above_limit": len(dense)}
    if len(dense):
        predicted, confidence = score(bundle, decision, dense)
        accepted = confidence >= decision["threshold"]
        result.update(rejected=int(sum(~accepted)), correct_accepted=int(sum(accepted & (predicted == "Amazon Echo"))),
                      wrong_accepted=int(sum(accepted & (predicted != "Amazon Echo"))))
    return result


def run():
    if OUTPUT.exists():
        raise FileExistsError("Preserve the temporal evaluation")
    revision = files.revision()
    plan = files.read_json(PLAN)
    decision = files.frozen_decision()
    if (tuple(entry["id"] for entry in plan["archives"]) != DAYS or plan["allow_refit_or_tuning"]
            or plan["decision"] != files.FREEZE.relative_to(ROOT).as_posix()
            or plan["freeze_sha256_lf"] != files.FREEZE_SHA256_LF or not plan["require_all_frozen_classes"]):
        raise ValueError("Unexpected follow-up design")
    bundle, _ = load_frozen_bundle(decision)
    prior = files.read_json(files.RESULT)
    if prior["capture"] != files.DAY or prior["model_sha256"] != decision["model_sha256"]:
        raise ValueError("Expected the original frozen test report")
    last = prior["data"]["last_window_utc"]
    end = datetime.fromisoformat(last) + timedelta(minutes=1)
    batches = {}
    for entry in plan["archives"]:
        batches[entry["id"]], end = load_day(entry, decision, end)

    limit = plan["echo_high_volume_packet_count_gt"]
    report = {"experiment": plan["experiment"], "revision": revision, "model_sha256": decision["model_sha256"],
              "candidate": decision["candidate"], "temperature": decision["temperature"],
              "feature_schema": decision["feature_schema"], "probability_column_labels": decision["probability_column_labels"],
              "freeze_sha256_lf": files.FREEZE_SHA256_LF, "echo_packet_limit": limit,
              "environment": {"cpu": platform.processor(), "os": platform.platform(), "python": platform.python_version(),
                              "n_jobs": bundle["model"].n_jobs, "versions": {k: version(k) for k in bundle["versions"]}},
              "days": {}}
    with OUTPUT.open("x", encoding="utf-8", newline="\n") as stream:
        for day, (known, unknown, summary) in batches.items():
            result = measure(bundle, decision, known, unknown)
            result.update(data=summary, manifest_sha256=files.digest(paths(day)[1]),
                          echo=echo_check(bundle, decision, known, limit))
            report["days"][day] = result
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(f"Saved {OUTPUT.name}")


if __name__ == "__main__":
    run()
