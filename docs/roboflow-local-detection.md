# Roboflow as default local hold detector

Model: climbing-holds-and-volumes-dricw/1.
POST /api/holds/detect now calls a localhost model worker. OpenCV no longer
locates holds but still estimates the color of each detected box.
The existing six-field hold JSON schema and frontend remain unchanged.
Volumes are selectable by default; the previous OpenCV detector remains
as reference code but is never an automatic fallback.

## Run locally

Use the [root README](../README.md#how-to-run) to configure `.env` and start
all three services with `bash start.sh`. The worker loads the key from the
root `.env`. A key already exported in the shell takes precedence. The worker
processes uploaded photos locally.

To start the services in separate terminals instead, create `.env` and set
`ROBOFLOW_API_KEY` as described in the root README. From the repository root
in terminal A, run:

    bash scripts/start_roboflow_worker.sh

Wait for `curl http://127.0.0.1:8765/health` to return the model name before
starting the server. The launcher creates a dedicated Python 3.12 environment
for Roboflow Inference 1.9.1. To reuse one, set `ROBOFLOW_WORKER_PYTHON` to the
absolute path to its Python executable. Set `INFERENCE_HOME` to reuse a model cache.

Terminal B:

    cd application-server
    python3.12 -m venv .venv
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

## Evaluation

See the [evaluation](roboflow-evaluation.md) for the labeled-photo method and
the [prediction comparisons](pr-assets/roboflow-eval/) for the four images.

The Roboflow worker must run in a separate virtual environment because the
backend and model have incompatible Pillow/NumPy dependency versions.
Do not commit secrets, weights, caches, or generated evaluation results.
Verify licensing before commercial distribution.

GenAI disclosure: Generative AI assisted with code implementation, testing, and documentation. The developer directed model selection, dataset preparation, manual annotation, performance evaluation, integration, and debugging. AI usage is documented in accordance with CS 1530 requirements.
