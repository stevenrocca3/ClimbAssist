import io
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "image-analysis"))
from roboflow_hold_detector import DetectorUnavailableError, kind, convert_predictions, detect_holds


class RoboflowAdapterTest(unittest.TestCase):
    def test_classes(self):
        self.assertEqual(kind({"class_id": 0}), "hold")
        self.assertEqual(kind({"class_name": "volume"}), "volume")

    def test_box_conversion(self):
        rgb = np.zeros((100, 200, 3), dtype=np.uint8)
        records = convert_predictions([
            {"class_id": 0, "confidence": .95, "x": 100, "y": 50, "width": 80, "height": 40},
            {"class_id": 1, "confidence": .95, "x": 30, "y": 30, "width": 20, "height": 20}
        ], rgb, include_volumes=False)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["x"], .3)
        self.assertEqual(records[0]["y"], .3)
        self.assertEqual(records[0]["width"], .4)
        self.assertEqual(records[0]["height"], .4)

    def test_cloud_url_rejected(self):
        raw = io.BytesIO()
        Image.new("RGB", (10, 10)).save(raw, "PNG")
        with patch.dict("os.environ", {"CLIMBASSIST_ROBOFLOW_WORKER_URL":
                                      "https://serverless.roboflow.com/infer"}):
            with self.assertRaises(DetectorUnavailableError):
                detect_holds(raw.getvalue())
