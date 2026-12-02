#!/usr/bin/env bash
# Launch ClimbAssist locally; only stop processes started by this script.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
for cmd in python3.12 node npm curl; do
  command -v "$cmd" >/dev/null || { echo "Required command missing: $cmd" >&2; exit 1; }
done
if [[ ! -f .env && -z "${ROBOFLOW_API_KEY:-}" ]]; then
  echo "Copy .env.example to .env and enter ROBOFLOW_API_KEY before starting." >&2
  exit 1
fi
# Fixed ports match the API's CORS configuration. Never kill unrelated services.
python3.12 - <<'PY'
import socket
for port in (8765, 8000, 5173):
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            raise SystemExit(f"Port {port} is occupied. Stop the existing service and retry.")
PY

BACKEND="$ROOT/application-server/.venv/bin/python"
if [[ ! -x "$BACKEND" ]]; then
  python3.12 -m venv "$ROOT/application-server/.venv"
fi
"$BACKEND" -m pip install -r application-server/requirements.txt
(cd web-client && npm ci)

# Use separate process groups, so shutdown also reaches npm and its children.
# Python's standard library provides portable process management on macOS/Linux.
exec python3.12 - <<'PY'
import json
import os
import signal
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

root = Path.cwd()
processes = []
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def start(name, command, cwd, env=None):
    print(f"Starting {name}...", flush=True)
    proc = subprocess.Popen(command, cwd=cwd, env=env, start_new_session=True)
    processes.append((name, proc))
    return proc

def wait_ready(name, proc, url, timeout, expected_model=None):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"{name} exited with code {proc.returncode}")
        try:
            with opener.open(url, timeout=2) as response:
                if response.status == 200:
                    if expected_model and json.load(response).get("model") != expected_model:
                        raise RuntimeError("Unexpected Roboflow model on port 8765")
                    print(f"{name} ready.", flush=True)
                    return
        except (OSError, ValueError):
            pass
        time.sleep(1)
    raise RuntimeError(f"{name} did not become ready: {url}")

def stop(signum, frame):
    raise KeyboardInterrupt

signal.signal(signal.SIGTERM, stop)
exit_code = 0
try:
    worker_env = os.environ.copy()
    worker_env["CLIMBASSIST_ROBOFLOW_PORT"] = "8765"
    worker = start("Roboflow", ["bash", str(root / "scripts/start_roboflow_worker.sh")], root, worker_env)
    wait_ready("Roboflow", worker, "http://127.0.0.1:8765/health", 900, "climbing-holds-and-volumes-dricw/1")
    backend_env = os.environ.copy()
    backend_env["CLIMBASSIST_ROBOFLOW_WORKER_URL"] = "http://127.0.0.1:8765/infer"
    backend = start("FastAPI", [str(root / "application-server/.venv/bin/python"), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"], root / "application-server", backend_env)
    wait_ready("FastAPI", backend, "http://127.0.0.1:8000/health", 60)
    frontend_env = os.environ.copy()
    frontend_env.pop("ROBOFLOW_API_KEY", None)
    frontend_env["VITE_API_URL"] = "http://127.0.0.1:8000"
    frontend = start("React", ["npm", "run", "dev", "--", "--host", "127.0.0.1", "--port", "5173", "--strictPort"], root / "web-client", frontend_env)
    url = "http://127.0.0.1:5173/"
    wait_ready("React", frontend, url, 60)
    print(f"ClimbAssist ready: {url} (Ctrl+C to stop all services)", flush=True)
    try:
        webbrowser.open(url)
    except Exception:
        pass
    while True:
        for name, proc in processes:
            if proc.poll() is not None:
                raise RuntimeError(f"{name} stopped unexpectedly (exit {proc.returncode})")
        time.sleep(1)
except KeyboardInterrupt:
    print("\nStopping ClimbAssist...", flush=True)
except Exception as exc:
    print(f"Startup failed: {exc}", file=sys.stderr)
    exit_code = 1
finally:
    for _, proc in reversed(processes):
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    deadline = time.monotonic() + 5
    for _, proc in reversed(processes):
        try:
            proc.wait(timeout=max(0.1, deadline-time.monotonic()))
        except subprocess.TimeoutExpired:
            pass
    for _, proc in reversed(processes):
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()
sys.exit(exit_code)
PY
