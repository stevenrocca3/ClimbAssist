"""Local Roboflow hold/volume model adapter. Never sends photos to cloud."""
import io
import json
import math
import os
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, ProxyHandler
from urllib.error import HTTPError, URLError

import cv2
import numpy as np
from PIL import Image, ImageOps


class DetectorUnavailableError(RuntimeError):
    pass


def kind(pred):
    name = str(pred.get("class_name", pred.get("class", ""))).strip().lower()
    if name in ("0", "hold", "holds"): return "hold"
    if name in ("1", "volume", "volumes"): return "volume"
    if str(pred.get("class_id")) == "0": return "hold"
    if str(pred.get("class_id")) == "1": return "volume"
    return None


def color(rgb, box):
    x1, y1, x2, y2 = box
    crop = rgb[y1:y2, x1:x2]
    if crop.size == 0: return "unknown"
    h, w = crop.shape[:2]
    mx, my = int(w * 0.18), int(h * 0.18)
    if 2 * mx < w and 2 * my < h: crop = crop[my:h-my, mx:w-mx]
    hsv = cv2.cvtColor(crop, cv2.COLOR_RGB2HSV)
    saturated = (hsv[:, :, 1] >= 55) & (hsv[:, :, 2] >= 35)
    if np.count_nonzero(saturated) >= max(3, int(saturated.size * .18)):
        hue = int(np.bincount(hsv[:, :, 0][saturated], minlength=180).argmax())
        if hue < 8 or hue >= 174: return "red"
        if hue < 21: return "orange"
        if hue < 37: return "yellow"
        if hue < 82: return "green"
        if hue < 101: return "cyan"
        if hue < 135: return "blue"
        if hue < 162: return "purple"
        return "pink"
    value = float(np.median(hsv[:, :, 2]))
    return "black" if value < 55 else "white" if value > 205 else "gray"


def convert_predictions(predictions, rgb, confidence=0.5, include_volumes=True):
    height, width = rgb.shape[:2]
    if height <= 0 or width <= 0: raise ValueError("Invalid image dimensions")
    boxes = []
    for pred in predictions:
        if not isinstance(pred, dict): continue
        label = kind(pred)
        if label is None or (label == "volume" and not include_volumes): continue
        try:
            score = float(pred["confidence"])
            x, y, w, h = (float(pred[k]) for k in ("x", "y", "width", "height"))
        except (KeyError, TypeError, ValueError):
            continue
        if not all(map(math.isfinite, (score, x, y, w, h))) or score < confidence or w <= 0 or h <= 0: continue
        x1 = max(0, min(width, round(x-w/2)))
        y1 = max(0, min(height, round(y-h/2)))
        x2 = max(0, min(width, round(x+w/2)))
        y2 = max(0, min(height, round(y+h/2)))
        if x1 < x2 and y1 < y2:
            boxes.append((y1, x1, (x1, y1, x2, y2)))
    boxes.sort()
    holds = []
    for index, (_, __, (x1, y1, x2, y2)) in enumerate(boxes, 1):
        holds.append({"id": f"hold-{index}", "color": color(rgb, (x1, y1, x2, y2)),
                      "x": x1/width, "y": y1/height,
                      "width": (x2-x1)/width, "height": (y2-y1)/height})
    return holds


def detect_holds(data):
    with Image.open(io.BytesIO(data)) as image:
        rgb = np.asarray(ImageOps.exif_transpose(image).convert("RGB"))
    url = os.getenv("CLIMBASSIST_ROBOFLOW_WORKER_URL", "http://127.0.0.1:8765/infer")
    parsed = urlsplit(url)
    if parsed.scheme != "http" or parsed.hostname not in ("localhost", "127.0.0.1") or parsed.path != "/infer" or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise DetectorUnavailableError("Worker URL must be localhost /infer")
    try:
        timeout = float(os.getenv("CLIMBASSIST_ROBOFLOW_TIMEOUT", "20"))
        threshold = float(os.getenv("CLIMBASSIST_ROBOFLOW_CONFIDENCE", ".5"))
    except ValueError as exc:
        raise DetectorUnavailableError("Invalid detector settings") from exc
    if not 0 < timeout <= 120 or not 0 <= threshold <= 1:
        raise DetectorUnavailableError("Invalid detector timeout or confidence")
    req = Request(url, data=data, method="POST", headers={"Content-Type": "application/octet-stream"})
    try:
        with build_opener(ProxyHandler({})).open(req, timeout=timeout) as reply:
            result = json.loads(reply.read())
    except (HTTPError, URLError, OSError, TimeoutError, ValueError) as exc:
        raise DetectorUnavailableError("Local Roboflow worker unavailable") from exc
    if not isinstance(result, dict) or not isinstance(result.get("predictions"), list):
        raise DetectorUnavailableError("Local Roboflow worker returned invalid JSON")
    volumes = os.getenv("CLIMBASSIST_ROBOFLOW_INCLUDE_VOLUMES", "1").lower() in ("1", "true", "yes")
    return convert_predictions(result["predictions"], rgb, threshold, volumes)
