import csv
import hashlib
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from training_data import FEATURES, check_separation, load_config, load_split


class TrainingDataTest(unittest.TestCase):
    def test_metadata_is_excluded_and_boundaries_are_removed(self):
        source = Path(__file__).resolve().parents[1] / "configs/baseline.json"
        config = load_config(source)
        config["known_classes"] = ["A", "B"]
        with TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "data/processed/16-09-23-features.csv"
            path.parent.mkdir(parents=True)
            (root / "reports").mkdir()
            rows = []
            for minute in range(3):
                for name in ("A", "B", "excluded"):
                    rows.append({"capture_id": "16-09-23", "mac": name,
                                 "device_label": name, "window_start_utc": f"2016-09-22T14:0{minute}:00+00:00",
                                 "window_seconds": 60, **dict.fromkeys(FEATURES, 5)})
            def write():
                with path.open("w", newline="") as output:
                    writer = csv.DictWriter(output, fieldnames=list(rows[0]))
                    writer.writeheader()
                    writer.writerows(rows)
                manifest = [{"capture": "16-09-23", "feature_schema": config["feature_schema"],
                             "features_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}]
                (root / "reports/window-feature-validation.json").write_text(json.dumps(manifest))
            write()
            matrix, labels, keys, summary = load_split(root, config, "train")
            self.assertEqual(matrix.shape, (2, 10))
            self.assertEqual(set(labels), {"A", "B"})
            self.assertEqual(summary["discarded"]["boundary"], 4)
            self.assertEqual(summary["discarded"]["outside_known_classes"], 3)
            with self.assertRaises(ValueError):
                load_split(root, config, "test")
            with self.assertRaises(ValueError):
                check_separation(config, (matrix, labels, keys, summary), (matrix, labels, keys, summary))
            rows.append(dict(rows[0]))
            write()
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                load_split(root, config, "train")

    def test_feature_allowlist_rejects_identity(self):
        root = Path(__file__).resolve().parents[1]
        config = json.loads((root / "configs/baseline.json").read_text())
        config["features"][0] = "mac"
        with TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text(json.dumps(config))
            with self.assertRaises(ValueError):
                load_config(path)

    def test_swapped_test_capture_is_rejected_before_reading_any_files(self):
        root = Path(__file__).resolve().parents[1]
        config = load_config(root / "configs/baseline.json")
        config["captures"].update(validation="16-09-25", test="16-09-24")
        with TemporaryDirectory() as directory:
            path = Path(directory) / "swapped.json"
            path.write_text(json.dumps(config))
            with self.assertRaisesRegex(ValueError, "Capture roles"):
                load_config(path)
            with self.assertRaisesRegex(ValueError, "Capture roles"):
                load_split(Path(directory), config, "validation")


if __name__ == "__main__":
    unittest.main()
