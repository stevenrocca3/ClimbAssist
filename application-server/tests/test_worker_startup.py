import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


@unittest.skipUnless(shutil.which("bash"), "The worker launcher requires Bash")
class WorkerStartupTest(unittest.TestCase):
    def test_failed_install_is_retried_and_only_success_is_cached(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scripts = root / "scripts"
            scripts.mkdir()
            source = Path(__file__).resolve().parents[2] / "scripts/start_roboflow_worker.sh"
            shutil.copy2(source, scripts / source.name)
            requirements = scripts / "requirements-roboflow-worker.txt"
            requirements.write_text("example-package==1\n")
            python = root / ".venv-roboflow/bin/python"
            python.parent.mkdir(parents=True)
            # A fake interpreter records installer/worker invocations. No
            # packages, credentials, network, or actual model are used here.
            python.write_text('''#!/usr/bin/env bash
if [[ "$1" == "-m" && "$2" == "pip" ]]; then
  echo install >> "$WORKER_TEST_LOG"
  exit "${WORKER_TEST_FAIL:-0}"
fi
echo worker >> "$WORKER_TEST_LOG"
''')
            python.chmod(0o755)
            log = root / "calls.txt"
            marker = root / ".venv-roboflow/.requirements-installed"
            env = {**os.environ, "WORKER_TEST_LOG": str(log), "WORKER_TEST_FAIL": "1"}
            env.pop("ROBOFLOW_WORKER_PYTHON", None)

            def run():
                return subprocess.run(["bash", str(scripts / source.name)], env=env, capture_output=True, text=True, timeout=5)

            self.assertEqual(run().returncode, 1)
            self.assertFalse(marker.exists())
            self.assertEqual(log.read_text().splitlines(), ["install"])
            env["WORKER_TEST_FAIL"] = "0"
            self.assertEqual(run().returncode, 0)
            self.assertEqual(marker.read_text(), requirements.read_text())
            self.assertEqual(run().returncode, 0)
            self.assertEqual(log.read_text().splitlines(), ["install", "install", "worker", "worker"])
            requirements.write_text("example-package==2\n")
            self.assertEqual(run().returncode, 0)
            self.assertEqual(log.read_text().splitlines()[-2:], ["install", "worker"])
