import argparse
import contextlib
import csv
import hashlib
import io
import json
import runpy
import sys
from pathlib import Path

import numpy as np

from training_data import SCHEMAS, load_config, load_split


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description="Run an additive feature experiment without opening final test files")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--protocols", action="store_true", help="Compare v5 protocols against the preserved v4 timing run")
    mode.add_argument("--dns-targets", action="store_true", help="Compare v6 DNS/targets against the preserved v5 protocol run")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    family = "dns-target" if args.dns_targets else ("protocol" if args.protocols else "timing")
    schema = {"timing": "window-features-v4-timing", "protocol": "window-features-v5-protocol",
              "dns-target": "window-features-v6-dns-target"}[family]
    fields, suffix, manifest_name = SCHEMAS[schema]
    previous_suffix = "timing-features" if args.protocols else "features"
    sources = ("rf-timing-v1.json", "xgb-timing-v1.json") if args.protocols else ("baseline.json", "xgboost-baseline.json")
    references = ("rf-timing-v1", "xgb-timing-v1") if args.protocols else ("rf-baseline-v1", "xgb-baseline-v1")
    if args.dns_targets:
        previous_suffix = "protocol-features"
        sources = ("rf-protocol-v1.json", "xgb-protocol-v1.json")
        references = ("rf-protocol-v1", "xgb-protocol-v1")
    destinations = [root / "reports" / manifest_name, root / f"reports/{family}-model-comparison.csv",
                    root / f"reports/{family}-ablation-v1.json"]
    destinations += [root / f"data/processed/{capture}-{suffix}.csv" for capture in ("16-09-23", "16-09-24")]
    destinations += [root / f"{folder}/{model}-{family}-v1.{extension}"
                     for folder, extension in (("models", "joblib"), ("reports", "json")) for model in ("rf", "xgb")]
    destinations.append(root / f"models/xgb-{family}-v1.ubj")
    if any(path.exists() for path in destinations):
        raise FileExistsError("Experiment outputs already exist; use a new version rather than overwrite results")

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
    previous_families = ("timing", "protocol") if args.dns_targets else (("timing",) if args.protocols else ())
    for previous in previous_families:
        protected += [root / name for name in (
            f"configs/rf-{previous}-v1.json", f"configs/xgb-{previous}-v1.json", f"reports/{previous}-feature-validation.json",
            f"reports/rf-{previous}-v1.json", f"reports/xgb-{previous}-v1.json", f"reports/{previous}-model-comparison.csv",
            f"reports/{previous}-ablation-v1.json", f"data/processed/16-09-23-{previous}-features.csv",
            f"data/processed/16-09-24-{previous}-features.csv", f"models/rf-{previous}-v1.joblib",
            f"models/xgb-{previous}-v1.joblib", f"models/xgb-{previous}-v1.ubj",
        )]
    before = {str(path.relative_to(root)): digest(path) for path in protected}
    configurations = []
    for source, name in zip(sources, (f"rf-{family}-v1", f"xgb-{family}-v1")):
        config = load_config(root / "configs" / source)
        config.update(experiment=name, feature_schema=schema, features=list(fields))
        destination = root / "configs" / f"{name}.json"
        if destination.exists():
            if load_config(destination) != config:
                raise ValueError("Existing experiment configuration differs from the fixed design")
        else:
            with destination.open("x", encoding="utf-8") as stream:
                stream.write(json.dumps(config, indent=2) + "\n")
        configurations.append(destination)

    manifest = []
    for capture in ("16-09-23", "16-09-24"):
        raw = root / f"data/raw/{capture}/{capture}.pcap"
        output = root / f"data/processed/{capture}-{suffix}.csv"
        if output.exists():
            raise FileExistsError(output)
        sys.argv = ["inspect-pcap.py", str(raw), "--all", "--timing", "--features-csv", str(output)]
        if args.protocols or args.dns_targets:
            sys.argv.append("--protocols")
        if args.dns_targets:
            sys.argv.append("--dns-targets")
        print(f"Extracting {capture} {family} features...", flush=True)
        with contextlib.redirect_stdout(io.StringIO()):
            runpy.run_path(str(root / "scripts/inspect-pcap.py"), run_name="__main__")
        print(f"Independently validating {capture} raw timestamps...", flush=True)
        entry = validator(raw, output, root / f"reports/{capture}-devices.csv")
        with (root / f"data/processed/{capture}-{previous_suffix}.csv").open(newline="") as stream:
            baseline_rows = list(csv.DictReader(stream))
        with output.open(newline="") as stream:
            timing_rows = list(csv.DictReader(stream))
        if baseline_rows != [{field: row[field] for field in baseline_rows[0]} for row in timing_rows]:
            raise ValueError("Baseline columns or row order changed")
        entry.update(raw_sha256=digest(raw), baseline_columns_identical=True)
        manifest.append(entry)
        print(f"Validated {entry['feature_rows']} rows", flush=True)
    manifest_path = root / "reports" / manifest_name
    with manifest_path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(manifest, indent=2) + "\n")

    results = []
    for config_path, baseline_name in zip(configurations, sources):
        config = load_config(config_path)
        baseline = load_config(root / "configs" / baseline_name)
        for role in ("train", "validation"):
            old, new = load_split(root, baseline, role), load_split(root, config, role)
            if old[2] != new[2] or not np.array_equal(old[1], new[1]) or not np.array_equal(old[0], new[0][:, :len(baseline["features"])]):
                raise ValueError("Selected samples or baseline features changed")
        results.append(train(root, config_path))
    compare(root / f"reports/rf-{family}-v1.json", root / f"reports/xgb-{family}-v1.json",
            root / f"reports/{family}-model-comparison.csv")
    if before != {str(path.relative_to(root)): digest(path) for path in protected}:
        raise ValueError("A protected baseline artifact changed")
    comparison = {"baseline_sha256_unchanged": before, "test_access_blocked": True, "models": []}
    for result, name in zip(results, references):
        baseline = json.loads((root / "reports" / f"{name}.json").read_text())
        classes = result["config"]["known_classes"]
        comparison["models"].append({
            "experiment": result["experiment"], "reference_experiment": name,
            "reference_macro_f1": baseline["validation_macro_f1"],
            "validation_macro_f1": result["validation_macro_f1"],
            "delta_percentage_points": 100 * (result["validation_macro_f1"] - baseline["validation_macro_f1"]),
            "class_f1": {label: {"reference": baseline["validation_classification_report"][label]["f1-score"],
                                  "current": result["validation_classification_report"][label]["f1-score"]} for label in classes},
        })
    (root / f"reports/{family}-ablation-v1.json").write_text(json.dumps(comparison, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
