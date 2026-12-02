#!/usr/bin/env python3
"""Evaluate a LOCAL Roboflow worker against manual YOLO hold/volume annotations.

Usage:
 python scripts/evaluate_roboflow.py --images /path/to/evaluation/hold-detection
Outputs per-image and aggregate metrics to eval-results/. No Roboflow cloud calls.
"""
import argparse
import csv
import json
import math
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, ProxyHandler, build_opener
from urllib.error import URLError
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CLASSES = {0: "hold", 1: "volume"}


def yolo_truth(path):
    boxes = []
    for line_no, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 5:
            raise ValueError(f"{path}:{line_no} expected class x y width height")
        cls = int(parts[0])
        x, y, width, height = map(float, parts[1:])
        box = (x - width / 2, y - height / 2,
               x + width / 2, y + height / 2)
        if (cls not in CLASSES or width <= 0 or height <= 0
                or not all(math.isfinite(v) and 0 <= v <= 1 for v in box)):
            raise ValueError(f"{path}:{line_no} invalid YOLO box")
        boxes.append((cls, box))
    return boxes


def predicted_class(pred):
    label = str(pred.get("class_name", pred.get("class", ""))).lower().strip()
    if label in ("hold", "holds", "0"):
        return 0
    if label in ("volume", "volumes", "1"):
        return 1
    try:
        cid = int(pred.get("class_id"))
    except (ValueError, TypeError):
        return None
    return cid if cid in CLASSES else None


def prediction_boxes(payload, width, height, confidence):
    raw = payload.get("predictions")
    if not isinstance(raw, list):
        raise ValueError("Worker response must contain predictions list")
    boxes = []
    for pred in raw:
        if not isinstance(pred, dict):
            continue
        cls = predicted_class(pred)
        if cls is None:
            continue
        try:
            score = float(pred["confidence"])
            x, y, w, h = (float(pred[k]) for k in ("x", "y", "width", "height"))
        except (KeyError, ValueError, TypeError):
            continue
        if (not all(math.isfinite(v) for v in (score, x, y, w, h))
                or score < confidence or w <= 0 or h <= 0):
            continue
        box = (max(0, (x - w / 2) / width),
               max(0, (y - h / 2) / height),
               min(1, (x + w / 2) / width),
               min(1, (y + h / 2) / height))
        if box[0] < box[2] and box[1] < box[3]:
            boxes.append((cls, box, score))
    return boxes


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = ((a[2] - a[0]) * (a[3] - a[1])
             + (b[2] - b[0]) * (b[3] - b[1]) - inter)
    return inter / union if union > 0 else 0


def score(truth, predicted, cls, threshold=0.5):
    gt = [box for c, box in truth if c == cls]
    preds = sorted(((box, conf) for c, box, conf in predicted if c == cls),
                   key=lambda item: item[1], reverse=True)
    matches = set()
    tp = 0
    for box, _ in preds:
        best_index = None
        best_iou = threshold
        for idx, target in enumerate(gt):
            if idx in matches:
                continue
            overlap = iou(box, target)
            if overlap >= best_iou:
                best_iou = overlap
                best_index = idx
        if best_index is not None:
            matches.add(best_index)
            tp += 1
    fp = len(preds) - tp
    fn = len(gt) - tp
    return {
        "ground_truth": len(gt), "predicted": len(preds),
        "tp": tp, "fp": fp, "fn": fn,
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "recall": tp / (tp + fn) if tp + fn else 0.0,
        "f1": 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0,
    }


def evaluate(dataset, output, worker_url, confidence, min_iou):
    parsed = urlsplit(worker_url)
    if (parsed.scheme != "http"
            or parsed.hostname not in ("localhost", "127.0.0.1")
            or parsed.path != "/infer" or parsed.username or parsed.password
            or parsed.query or parsed.fragment):
        raise ValueError("Evaluation only permits a localhost /infer worker")

    photos = sorted(dataset.glob("*.webp"))
    if len(photos) != 4:
        raise ValueError(f"Expected four annotated .webp images in {dataset}; found {len(photos)}")
    session = build_opener(ProxyHandler({}))
    rows = []
    all_outputs = []
    for photo in photos:
        labels = photo.with_suffix(".txt")
        if not labels.is_file():
            raise FileNotFoundError(labels)
        with Image.open(photo) as im:
            width, height = im.size
        truth = yolo_truth(labels)
        started = time.perf_counter()
        request = Request(worker_url, data=photo.read_bytes(),
                          headers={"Content-Type": "application/octet-stream"},
                          method="POST")
        with session.open(request, timeout=120) as response:
            payload = json.loads(response.read())
        elapsed_ms = round(1000 * (time.perf_counter() - started), 2)
        predictions = prediction_boxes(payload, width, height, confidence)
        for cls, name in CLASSES.items():
            rows.append({
                "image": photo.name, "class": name, "elapsed_ms": elapsed_ms,
                **score(truth, predictions, cls, min_iou),
            })
        all_outputs.append({"image": photo.name, "predictions": payload})
        print(f"{photo.name}: {len(predictions)} predictions, {elapsed_ms:.1f} ms")

    for cls, name in CLASSES.items():
        group = [row for row in rows if row["class"] == name]
        tp = sum(row["tp"] for row in group)
        fp = sum(row["fp"] for row in group)
        fn = sum(row["fn"] for row in group)
        rows.append({
            "image": "TOTAL", "class": name, "elapsed_ms": "",
            "ground_truth": tp + fn, "predicted": tp + fp, "tp": tp,
            "fp": fp, "fn": fn,
            "precision": tp / (tp + fp) if tp + fp else 0,
            "recall": tp / (tp + fn) if tp + fn else 0,
            "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0,
        })

    output.mkdir(parents=True, exist_ok=True)
    fields = ["image", "class", "ground_truth", "predicted",
              "tp", "fp", "fn", "precision", "recall", "f1", "elapsed_ms"]
    with (output / "metrics.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    (output / "raw_predictions.json").write_text(
        json.dumps(all_outputs, indent=2) + "\n")
    report = [
        "# Local Roboflow evaluation", "",
        "Model: climbing-holds-and-volumes-dricw/1",
        f"Images: {len(photos)} (transparent holds excluded)",
        f"Confidence >= {confidence:.2f}; IoU >= {min_iou:.2f}, one-to-one matching",
        "",
        "| Class | Ground truth | Predicted | TP | FP | FN | Precision | Recall | F1 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in CLASSES.values():
        r = next(row for row in rows if row["image"] == "TOTAL" and row["class"] == name)
        report.append(
            f"| {name} | {r['ground_truth']} | {r['predicted']} | "
            f"{r['tp']} | {r['fp']} | {r['fn']} | "
            f"{r['precision']:.1%} | {r['recall']:.1%} | {r['f1']:.1%} |"
        )
    report.extend(["", "Scores apply to these four manually labeled images only.",
                   "Do not generalize to transparent holds or the full dataset.",
                   "See metrics.csv and raw_predictions.json for details.", ""])
    (output / "summary.md").write_text("\n".join(report))
    print("\n".join(report))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--images", type=Path, required=True,
                        help="Directory containing four matching .webp/.txt pairs")
    parser.add_argument("--output", type=Path, default=ROOT / "eval-results")
    parser.add_argument("--url", default="http://127.0.0.1:8765/infer")
    parser.add_argument("--confidence", type=float, default=0.5)
    parser.add_argument("--iou", type=float, default=0.5)
    args = parser.parse_args()
    if not 0 <= args.confidence <= 1 or not 0 < args.iou <= 1:
        parser.error("Invalid thresholds")
    try:
        evaluate(args.images, args.output, args.url, args.confidence, args.iou)
    except (OSError, URLError, ValueError, KeyError) as exc:
        parser.exit(1, f"Evaluation failed: {exc}\n")


if __name__ == "__main__":
    main()
