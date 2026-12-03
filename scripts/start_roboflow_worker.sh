#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="${ROBOFLOW_WORKER_PYTHON:-$ROOT/.venv-roboflow/bin/python}"
REQUIREMENTS="$ROOT/scripts/requirements-roboflow-worker.txt"
if [[ -n "${ROBOFLOW_WORKER_PYTHON:-}" ]]; then
  if [[ ! -x "$PYTHON" ]]; then echo "Invalid ROBOFLOW_WORKER_PYTHON" >&2; exit 2; fi
else
  if [[ ! -x "$PYTHON" ]]; then
    python3.12 -m venv "$ROOT/.venv-roboflow"
  fi
  # Creating a venv does not mean pip finished. Only mark a successful install,
  # and retry after failures or a change to the pinned worker requirements.
  INSTALLED="$ROOT/.venv-roboflow/.requirements-installed"
  if ! cmp -s "$REQUIREMENTS" "$INSTALLED"; then
    echo "Installing Roboflow worker dependencies..."
    "$PYTHON" -m pip install -r "$REQUIREMENTS"
    cp "$REQUIREMENTS" "$INSTALLED"
  fi
fi
exec "$PYTHON" "$ROOT/scripts/roboflow_local_worker.py"
