#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="${ROBOFLOW_WORKER_PYTHON:-$ROOT/.venv-roboflow/bin/python}"
if [[ ! -x "$PYTHON" ]]; then
  if [[ -n "${ROBOFLOW_WORKER_PYTHON:-}" ]]; then echo "Invalid ROBOFLOW_WORKER_PYTHON" >&2; exit 2; fi
  python3.12 -m venv "$ROOT/.venv-roboflow"
  "$PYTHON" -m pip install -r "$ROOT/scripts/requirements-roboflow-worker.txt"
fi
exec "$PYTHON" "$ROOT/scripts/roboflow_local_worker.py"
