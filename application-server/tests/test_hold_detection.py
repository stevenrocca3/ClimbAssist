import io
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image
import numpy as np

from app.main import app
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "image-analysis"))
from hold_detector import _classify_color, detect_holds


def png_bytes(width=400, height=300, hold=False):
    image = Image.new("RGB", (width, height), (100, 100, 100))
    if hold:
        from PIL import ImageDraw

        ImageDraw.Draw(image).ellipse((80, 60, 180, 160), fill=(40, 90, 220))
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def jpeg_bytes():
    output = io.BytesIO()
    Image.new("RGB", (200, 200), (100, 100, 100)).save(output, format="JPEG")
    return output.getvalue()


class HoldDetectionEndpointTest(unittest.TestCase):
    def test_legacy_detector_remains_for_reference(self):
        self.assertEqual(detect_holds(png_bytes()), [])

    def test_uploaded_hold_uses_roboflow(self):
        expected = [{"id": "hold-1", "color": "blue", "x": 0.2, "y": 0.2,
                     "width": 0.2, "height": 0.3}]
        with patch("app.main.detect_roboflow_holds", return_value=expected) as detector:
            with TestClient(app) as client:
                response = client.post("/api/holds/detect",
                    files={"file": ("wall.png", png_bytes(hold=True), "image/png")})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"holds": expected})
        detector.assert_called_once()

    def test_empty_detection_result(self):
        with patch("app.main.detect_roboflow_holds", return_value=[]):
            with TestClient(app) as client:
                response = client.post("/api/holds/detect",
                    files={"file": ("wall.png", png_bytes(), "image/png")})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"holds": []})

    def test_jpeg_upload_is_supported(self):
        with patch("app.main.detect_roboflow_holds", return_value=[]):
            with TestClient(app) as client:
                response = client.post("/api/holds/detect",
                    files={"file": ("wall.jpg", jpeg_bytes(), "image/jpeg")})
        self.assertEqual(response.status_code, 200)

    def test_worker_down_returns_503(self):
        from roboflow_hold_detector import DetectorUnavailableError
        with patch("app.main.detect_roboflow_holds",
                   side_effect=DetectorUnavailableError("Local worker unavailable")):
            with TestClient(app) as client:
                response = client.post("/api/holds/detect",
                    files={"file": ("wall.png", png_bytes(), "image/png")})
        self.assertEqual(response.status_code, 503)

    def test_unsupported_format_returns_415(self):
        with TestClient(app) as client:
            response = client.post("/api/holds/detect",
                files={"file": ("wall.gif", b"GIF89a", "image/gif")})
        self.assertEqual(response.status_code, 415)

    def test_invalid_image_data_returns_422(self):
        with TestClient(app) as client:
            response = client.post("/api/holds/detect",
                files={"file": ("wall.png", b"not an image", "image/png")})
        self.assertEqual(response.status_code, 422)

    def test_oversized_file_returns_413(self):
        with TestClient(app) as client:
            response = client.post("/api/holds/detect",
                files={"file": ("large.png", b"0" * (10 * 1024 * 1024 + 1), "image/png")})
        self.assertEqual(response.status_code, 413)
