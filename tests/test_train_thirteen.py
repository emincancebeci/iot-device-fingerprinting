import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import train_thirteen as runner
from thirteen_data import load_plan, sources


class ThirteenTrainingTest(unittest.TestCase):
    def test_reserved_names_are_blocked(self):
        for day in ("16-09-24", "16-09-25", "16-09-26", "16-09-27", "16-10-12"):
            with self.assertRaises(PermissionError):
                runner.block_reserved("open", (f"data/raw/{day}/{day}.pcap",))

    def test_both_families_roundtrip_and_second_write_is_refused(self):
        plan = load_plan()
        configs = sources(plan)
        configs[0]["random_forest"]["n_estimators"] = 3
        configs[1]["xgboost"]["n_estimators"] = 3
        classes = configs[0]["known_classes"]
        x = np.repeat(np.arange(8) + 5, 4).reshape(-1, 1) * np.ones((1, 22))
        training = x, np.repeat(classes, 4)
        calibration = x[8:], training[1][8:]
        validation = (np.vstack([x, x[:4]]), np.append(training[1], ["HP Printer"] * 4))
        batches = {"selection": validation, "audit": validation}
        meta = {day: {} for day in plan["archive_bytes"] | {"16-09-23": 0}}
        data = plan, configs, [training] * 13, calibration, batches, meta
        with TemporaryDirectory() as tmp, patch.object(runner, "ROOT", Path(tmp)), \
                patch.object(runner, "load_data", return_value=data) as load, \
                patch.object(runner.files, "revision", return_value="synthetic"), \
                patch.object(runner, "model_latency", return_value={"samples": 200}):
            (Path(tmp) / "reports").mkdir()
            models = Path(tmp) / "models"
            models.mkdir()
            runner.run()
            report = json.loads((Path(tmp) / "reports/thirteen-day-v1.json").read_text())
            self.assertFalse(report["test_evaluated"])
            self.assertEqual([row["training_rows"] for row in report["candidates"]], [32, 32, 416, 416])
            self.assertEqual(len(list(models.glob("*.joblib"))), 4)
            self.assertEqual(len(list(models.glob("*.ubj"))), 2)
            for row in report["candidates"]:
                self.assertEqual(row["probability_column_labels"], sorted(classes))
                self.assertEqual(row["audit_fixed"]["threshold"], 0.5)
                self.assertEqual(row["audit"]["threshold"], row["selection"]["threshold"])
            with self.assertRaises(FileExistsError):
                runner.run()
            load.assert_called_once()
