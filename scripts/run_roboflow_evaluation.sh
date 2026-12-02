#!/usr/bin/env bash
# ClimbAssist: run the four-image evaluation against the LOCAL Roboflow worker.
# Uses the already-installed standalone Roboflow venv/cache, never the hosted image API.
set -eo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

TEST_DIR="$HOME/Downloads/ClimbAssist_Roboflow_Local_Test"
ZIP="$HOME/Downloads/ClimbAssist_Roboflow_Default_PR_Ready.zip"
DATASET="$HOME/Downloads/ClimbAssist_Roboflow_Default_PR_Package/payload/evaluation/hold-detection"
export ROBOFLOW_WORKER_PYTHON="$TEST_DIR/.venv/bin/python"
export INFERENCE_HOME="$TEST_DIR/.model-cache"

if [[ ! -x "$ROBOFLOW_WORKER_PYTHON" ]]; then
  echo "Missing installed local Roboflow environment: $ROBOFLOW_WORKER_PYTHON" >&2
  echo "Keep the previously working ClimbAssist_Roboflow_Local_Test folder in Downloads." >&2
  exit 2
fi

if [[ ! -d "$DATASET" ]]; then
  if [[ ! -f "$ZIP" ]]; then
    echo "Missing evaluation ZIP: $ZIP" >&2
    echo "Download ClimbAssist_Roboflow_Default_PR_Ready.zip from this chat to Downloads." >&2
    exit 2
  fi
  echo "Extracting four hand-labeled images into Downloads..."
  unzip -oq "$ZIP" -d "$HOME/Downloads"
fi

if [[ ! -f "$DATASET/green_yellow.txt" || ! -f "$DATASET/mixed_wall.webp" ]]; then
  echo "Evaluation images/labels not found in $DATASET" >&2
  exit 2
fi

# Earlier strict-offline test did not populate Roboflow's offline registry.
# Inference still happens locally; the API key authenticates model metadata.
unset OFFLINE_MODE OFFLINE_MODE_WARM_UP
export CLIMBASSIST_ROBOFLOW_OFFLINE=0
if [[ -z "$ROBOFLOW_API_KEY" ]]; then
  read -r -s -p "Paste your ROTATED Roboflow key (hidden): " ROBOFLOW_API_KEY
  echo
  if [[ -z "$ROBOFLOW_API_KEY" ]]; then
    echo "ROBOFLOW_API_KEY is required to load this model online." >&2
    exit 2
  fi
fi
export ROBOFLOW_API_KEY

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
