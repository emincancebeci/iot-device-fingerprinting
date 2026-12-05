import argparse
import csv
import json
from pathlib import Path


def compare(first, second, output):
    reports = [json.loads(path.read_text(encoding="utf-8")) for path in (first, second)]
    left, right = reports
    if left["python"] != right["python"]:
        raise ValueError("Different Python versions")
    for field in ("feature_schema", "window_seconds", "minimum_packets", "drop_boundary_windows",
                  "captures", "known_classes", "unknown_validation_classes", "unknown_test_classes", "features"):
        if left["config"][field] != right["config"][field]:
            raise ValueError(f"Different experimental settings: {field}")
    for role in ("train", "validation"):
        if left[role] != right[role]:
            raise ValueError(f"Different {role} data or filtering")
    if any(report["test_evaluated"] for report in reports):
        raise ValueError("This comparison is validation-only")
    for name, value in left["versions"].items():
        if right["versions"].get(name) != value:
            raise ValueError(f"Different package version: {name}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["experiment", "validation_macro_f1", "validation_accuracy", "weighted_f1", "fit_seconds"])
        for report in reports:
            writer.writerow([report["experiment"], report["validation_macro_f1"], report["validation_accuracy"],
                             report["validation_classification_report"]["weighted avg"]["f1-score"], report["fit_seconds"]])
    print(f"Matched data and settings; validation Macro-F1 delta: {right['validation_macro_f1'] - left['validation_macro_f1']:+.6f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--csv", type=Path, required=True)
    args = parser.parse_args()
    if args.csv.resolve() in {args.first.resolve(), args.second.resolve()}:
        parser.error("Output must not overwrite input reports")
    compare(args.first, args.second, args.csv)
