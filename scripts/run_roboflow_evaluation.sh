#!/usr/bin/env bash
# ClimbAssist: run the four-image evaluation against the LOCAL Roboflow worker.
# Uses the already-installed standalone Roboflow venv/cache, never the hosted image API.
set -eo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

TEST_DIR="$HOME/Downloads/ClimbAssist_Roboflow_Local_Test"
NEW_ZIP="$HOME/Downloads/ClimbAssist_Annotated_Evaluation_4_Images.zip"
NEW_DATASET="$HOME/Downloads/ClimbAssist_Annotated_Evaluation_4_Images"
OLD_ZIP="$HOME/Downloads/ClimbAssist_Roboflow_Default_PR_Ready.zip"
OLD_DATASET="$HOME/Downloads/ClimbAssist_Roboflow_Default_PR_Package/payload/evaluation/hold-detection"
export ROBOFLOW_WORKER_PYTHON="$TEST_DIR/.venv/bin/python"
export INFERENCE_HOME="$TEST_DIR/.model-cache"

if [[ ! -x "$ROBOFLOW_WORKER_PYTHON" ]]; then
  echo "Missing installed local Roboflow environment: $ROBOFLOW_WORKER_PYTHON" >&2
  echo "Keep the previously working ClimbAssist_Roboflow_Local_Test folder in Downloads." >&2
  exit 2
fi

# Prefer the four newly provided annotated images, then the previous dataset.
if [[ -n "$CLIMBASSIST_EVAL_IMAGES_DIR" ]]; then
  DATASET="$CLIMBASSIST_EVAL_IMAGES_DIR"
elif [[ -d "$NEW_DATASET" ]]; then
  DATASET="$NEW_DATASET"
elif [[ -f "$NEW_ZIP" ]]; then
  echo "Extracting four newly annotated images into Downloads..."
  unzip -oq "$NEW_ZIP" -d "$HOME/Downloads"
  DATASET="$NEW_DATASET"
elif [[ -d "$OLD_DATASET" ]]; then
  DATASET="$OLD_DATASET"
elif [[ -f "$OLD_ZIP" ]]; then
  echo "Extracting the previous four-image evaluation set into Downloads..."
  unzip -oq "$OLD_ZIP" -d "$HOME/Downloads"
  DATASET="$OLD_DATASET"
else
  echo "Missing evaluation data. Download ClimbAssist_Annotated_Evaluation_4_Images.zip from this chat into Downloads." >&2
  echo "Alternatively, specify CLIMBASSIST_EVAL_IMAGES_DIR=/path/to/four/image-label/pairs" >&2
  exit 2
fi

for stem in mixed_wall gray_volumes blue_yellow green_yellow; do
  if [[ ! -f "$DATASET/$stem.webp" || ! -f "$DATASET/$stem.txt" ]]; then
    echo "Missing image/annotation pair: $DATASET/$stem.{webp,txt}" >&2
    exit 2
  fi
done
echo "Using annotated evaluation images in: $DATASET"

# Earlier strict-offline test did not populate Roboflow's offline registry.
# Inference still happens locally; the API key authenticates model metadata.
unset OFFLINE_MODE OFFLINE_MODE_WARM_UP
export CLIMBASSIST_ROBOFLOW_OFFLINE=0
# The worker loads the root .env automatically. Preserve the interactive
# option for developers who have not configured a local .env file.
if [[ -z "${ROBOFLOW_API_KEY:-}" && ! -f "$ROOT/.env" ]]; then
  read -r -s -p "Roboflow key (hidden): " ROBOFLOW_API_KEY
  echo
  export ROBOFLOW_API_KEY
fi

mkdir -p eval-results
WORKER_PID=""
cleanup() {
  if [[ -n "$WORKER_PID" ]]; then
    kill "$WORKER_PID" >/dev/null 2>&1 || true
    wait "$WORKER_PID" >/dev/null 2>&1 || true
  fi
}
trap cleanup EXIT

if curl -fsS --max-time 2 "http://127.0.0.1:8765/health" >/dev/null 2>&1; then
  echo "Using the already-running local Roboflow worker."
else
  echo "Starting local Roboflow worker (log: eval-results/roboflow-worker.log)..."
  bash scripts/start_roboflow_worker.sh > eval-results/roboflow-worker.log 2>&1 &
  WORKER_PID=$!
  READY=0
  for i in $(seq 1 90); do
    if curl -fsS --max-time 2 "http://127.0.0.1:8765/health" >/dev/null 2>&1; then
      READY=1
      break
    fi
    if ! kill -0 "$WORKER_PID" >/dev/null 2>&1; then
      break
    fi
    sleep 1
  done
  if [[ "$READY" != "1" ]]; then
    echo "Roboflow model worker could not start. Recent log:" >&2
    tail -n 35 eval-results/roboflow-worker.log >&2
    exit 1
  fi
fi

echo "Evaluating local predictions against four manual YOLO annotations..."
"$ROBOFLOW_WORKER_PYTHON" scripts/evaluate_roboflow.py --images "$DATASET"
echo ""
echo "Saved: eval-results/summary.md, eval-results/metrics.csv, eval-results/raw_predictions.json"
