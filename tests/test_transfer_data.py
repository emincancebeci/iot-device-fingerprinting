import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import transfer_data as data


class TransferDataTest(unittest.TestCase):
    def test_selection_never_loads_later_or_reserved_features(self):
        plan = data.checked_json(data.PLAN, data.SHA)
        archive = {"known": {"device": "A"}, "reference_unknown": {}}
        days = {day: {"kept": 1} for day in ("2016-10-12", "2016-11-17", "2016-11-18", "2016-11-22",
                                             "2016-11-23", "2016-12-31", "2017-01-01", "2017-04-01")}
        records = {"device": {"label": "A", "days": days}}
        context = plan, archive, records, {"sources": [{}]}, {"validation": {"device": 4}}, {}
        for phase, expected in [("selection", ["2016-11-18", "2016-11-22"]),
                                ("audit", ["2016-11-23", "2016-12-31"])]:
            with patch.object(data.extended, "table", return_value=(np.ones((1, 22)), np.array([1]))) as read:
                data.read_phase(phase, context)
            self.assertEqual([call.args[0] for call in read.call_args_list], expected)

    def test_model_hash_checked_before_loading(self):
        with patch.object(data.joblib, "load") as load, self.assertRaises(ValueError):
            data.probabilities({"model_path": str(data.PLAN), "model_sha256": "changed"}, {}, {})
        load.assert_not_called()
