#!/usr/bin/env python3
"""Run pretrained Roboflow inference locally as a loopback HTTP worker."""
import io
import json
import os
import tempfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from PIL import Image, ImageOps

MODEL = "climbing-holds-and-volumes-dricw/1"
MAX_BYTES = 10 * 1024 * 1024


def as_dict(value):
    if isinstance(value, dict): return value
    if hasattr(value, "model_dump"): return value.model_dump(by_alias=True)
    if hasattr(value, "dict"): return value.dict(by_alias=True)
    raise ValueError("Unsupported model response")


def read_predictions(response):
    if isinstance(response, (list, tuple)):
        if not response: return []
        response = response[0]
    preds = as_dict(response).get("predictions")
    if not isinstance(preds, list): raise ValueError("No predictions")
    result = []
    for prediction in preds:
        p = as_dict(prediction)
        result.append({"class_name": str(p.get("class_name", p.get("class", p.get("class_id", "")))),
                       "class_id": p.get("class_id"),
                       "confidence": float(p["confidence"]),
                       "x": float(p["x"]), "y": float(p["y"]),
                       "width": float(p["width"]), "height": float(p["height"])})
    return result


def make_handler(model):
    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, obj):
            data = json.dumps(obj, allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/health":
                return self.reply(200, {"status": "ok", "local": True, "model": MODEL})
            return self.reply(404, {"error": "Not found"})

        def do_POST(self):
            if self.path != "/infer": return self.reply(404, {"error": "Not found"})
            length = self.headers.get("Content-Length", "")
            if not length.isdecimal() or not 0 < int(length) <= MAX_BYTES:
                return self.reply(413, {"error": "Invalid image size"})
            body = self.rfile.read(int(length))
            try:
                with Image.open(io.BytesIO(body)) as src:
                    img = ImageOps.exif_transpose(src).convert("RGB")
                with tempfile.TemporaryDirectory() as tmp:
                    photo = Path(tmp) / "wall.jpg"
                    img.save(photo, "JPEG", quality=96)
                    preds = read_predictions(model.infer(str(photo)))
            except (OSError, ValueError):
                return self.reply(422, {"error": "Invalid image"})
            except Exception as exc:
                print("Local model failed:", type(exc).__name__, flush=True)
                return self.reply(503, {"error": "Inference error"})
            return self.reply(200, {"predictions": preds})

        def log_message(self, msg, *args):
            pass
    return Handler


def main():
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=False, interpolate=False)
    if not os.getenv("ROBOFLOW_API_KEY", "").strip():
        raise SystemExit("Missing ROBOFLOW_API_KEY. Copy .env.example to .env at the repository root and enter your key, or export ROBOFLOW_API_KEY.")
    if os.getenv("CLIMBASSIST_ROBOFLOW_OFFLINE", "0") == "1":
        os.environ["OFFLINE_MODE"] = "true"
    from inference import get_model
    model = get_model(model_id=MODEL, api_key=os.getenv("ROBOFLOW_API_KEY"))
    port = int(os.getenv("CLIMBASSIST_ROBOFLOW_PORT", "8765"))
    server = HTTPServer(("127.0.0.1", port), make_handler(model))
    print("Local Roboflow worker ready on port", port, flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()


if __name__ == "__main__":
    main()
