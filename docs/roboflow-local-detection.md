# Roboflow as default local hold detector

Model: climbing-holds-and-volumes-dricw/1.
POST /api/holds/detect now calls a localhost model worker. OpenCV no longer
locates holds but still estimates the color of each detected box.
The existing six-field hold JSON schema and frontend remain unchanged.
Volumes are selectable by default; the previous OpenCV detector remains
as reference code but is never an automatic fallback.

## Run locally

Install or reuse a Python 3.12 environment for Roboflow Inference 1.9.1.
Run from repository root (terminal A):

    bash scripts/start_roboflow_worker.sh

To reuse the verified standalone environment and cached model, first set:

    export ROBOFLOW_WORKER_PYTHON="$HOME/Downloads/ClimbAssist_Roboflow_Local_Test/.venv/bin/python"
    export INFERENCE_HOME="$HOME/Downloads/ClimbAssist_Roboflow_Local_Test/.model-cache"

During the first weight download, set a rotated ROBOFLOW_API_KEY privately.
Never use the key previously exposed in chat. No photo is sent to Roboflow Cloud.
Model startup may take time; keep the worker running.

Terminal B:

    cd application-server
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload --port 8000

Terminal C:

    cd web-client
    npm ci
    npm run dev

Verify localhost worker /health and POST /api/holds/detect with JPEG/PNG.
Worker unavailable: HTTP 503; no silent OpenCV fallback.
Optional environment settings: CLIMBASSIST_ROBOFLOW_CONFIDENCE (default .5),
CLIMBASSIST_ROBOFLOW_INCLUDE_VOLUMES (default 1),
CLIMBASSIST_ROBOFLOW_TIMEOUT (default 20),
CLIMBASSIST_ROBOFLOW_OFFLINE=1 after weights are cached.

## Review before merge

Run backend unittest discovery and frontend build/lint and test full upload,
hold selection, retake and volumes in the browser on a developer Mac.
Four manually labeled images (88 holds and 21 volumes) are available in the
previously supplied evaluation ZIP; the clear-hold image was excluded.
Run matched IoU>=0.50 ground-truth evaluation separately before claiming
precision/recall. Do not treat prediction counts as detection accuracy.

The Roboflow worker must run in a separate virtual environment because the
backend and model have incompatible Pillow/NumPy dependency versions.
Do not commit secrets, weights, caches, or generated evaluation results.
Verify licensing before commercial distribution.

GenAI disclosure: ChatGPT drafted the adapter, worker, tests and documentation.
Human verification and appendix disclosure are required for CS 1530.
