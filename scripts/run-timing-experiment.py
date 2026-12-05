import contextlib
import csv
import hashlib
import io
import json
import runpy
import sys
from pathlib import Path

import numpy as np

from timing_features import TIMING_FEATURES
from training_data import FEATURES, load_config, load_split


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    root = Path(__file__).resolve().parents[1]

    def block_test(event, args):
        if event == "open" and isinstance(args[0], (str, bytes)) and "16-09-25" in str(args[0]):
            raise PermissionError("Final test files must remain closed during development")

    sys.addaudithook(block_test)
    validator = runpy.run_path(str(root / "scripts/validate-features.py"))["validate"]
    train = runpy.run_path(str(root / "scripts/train-baseline.py"))["train"]
    compare = runpy.run_path(str(root / "scripts/compare-models.py"))["compare"]
    protected = [root / name for name in (
        "configs/baseline.json", "configs/xgboost-baseline.json", "reports/window-feature-validation.json",
        "reports/rf-baseline-v1.json", "reports/xgb-baseline-v1.json", "reports/baseline-model-comparison.csv",
        "data/processed/16-09-23-features.csv", "data/processed/16-09-24-features.csv",
        "models/rf-baseline-v1.joblib", "models/xgb-baseline-v1.joblib", "models/xgb-baseline-v1.ubj",
    )]
    before = {str(path.relative_to(root)): digest(path) for path in protected}
    configurations = []
    for source, name in (("baseline.json", "rf-timing-v1"), ("xgboost-baseline.json", "xgb-timing-v1")):
        config = load_config(root / "configs" / source)
        config.update(experiment=name, feature_schema="window-features-v4-timing", features=list(FEATURES + TIMING_FEATURES))
        destination = root / "configs" / f"{name}.json"
        with destination.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(config, indent=2) + "\n")
        configurations.append(destination)

    manifest = []
    for capture in ("16-09-23", "16-09-24"):
        raw = root / f"data/raw/{capture}/{capture}.pcap"
        output = root / f"data/processed/{capture}-timing-features.csv"
        if output.exists():
            raise FileExistsError(output)
        sys.argv = ["inspect-pcap.py", str(raw), "--all", "--timing", "--features-csv", str(output)]
        print(f"Extracting {capture} timing features...", flush=True)
        with contextlib.redirect_stdout(io.StringIO()):
            runpy.run_path(str(root / "scripts/inspect-pcap.py"), run_name="__main__")
        print(f"Independently validating {capture} raw timestamps...", flush=True)
        entry = validator(raw, output, root / f"reports/{capture}-devices.csv")
        with (root / f"data/processed/{capture}-features.csv").open(newline="") as stream:
            baseline_rows = list(csv.DictReader(stream))
        with output.open(newline="") as stream:
            timing_rows = list(csv.DictReader(stream))
        if baseline_rows != [{field: row[field] for field in baseline_rows[0]} for row in timing_rows]:
            raise ValueError("Baseline columns or row order changed")
        entry.update(raw_sha256=digest(raw), baseline_columns_identical=True)
        manifest.append(entry)
        print(f"Validated {entry['feature_rows']} rows", flush=True)
    manifest_path = root / "reports/timing-feature-validation.json"
    with manifest_path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(manifest, indent=2) + "\n")

    results = []
    for config_path, baseline_name in zip(configurations, ("baseline.json", "xgboost-baseline.json")):
        config = load_config(config_path)
        baseline = load_config(root / "configs" / baseline_name)
        for role in ("train", "validation"):
            old, new = load_split(root, baseline, role), load_split(root, config, role)
            if old[2] != new[2] or not np.array_equal(old[1], new[1]) or not np.array_equal(old[0], new[0][:, :10]):
                raise ValueError("Selected samples or baseline features changed")
        results.append(train(root, config_path))
    compare(root / "reports/rf-timing-v1.json", root / "reports/xgb-timing-v1.json",
            root / "reports/timing-model-comparison.csv")
    if before != {str(path.relative_to(root)): digest(path) for path in protected}:
        raise ValueError("A protected baseline artifact changed")
    comparison = {"baseline_sha256_unchanged": before, "test_access_blocked": True, "models": []}
    for result, name in zip(results, ("rf-baseline-v1", "xgb-baseline-v1")):
        baseline = json.loads((root / "reports" / f"{name}.json").read_text())
        classes = ["Belkin Wemo switch", "Belkin wemo motion sensor"]
        comparison["models"].append({
            "experiment": result["experiment"], "baseline_macro_f1": baseline["validation_macro_f1"],
            "timing_macro_f1": result["validation_macro_f1"],
            "delta_percentage_points": 100 * (result["validation_macro_f1"] - baseline["validation_macro_f1"]),
            "belkin_f1": {label: {"baseline": baseline["validation_classification_report"][label]["f1-score"],
                                     "timing": result["validation_classification_report"][label]["f1-score"]} for label in classes},
        })
    (root / "reports/timing-ablation-v1.json").write_text(json.dumps(comparison, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
