# Evaluate local Roboflow against four hand-labeled images

The four photos and matching YOLO labels live in the previously supplied
ClimbAssist_Roboflow_Default_PR_Ready.zip under
ClimbAssist_Roboflow_Default_PR_Package/payload/evaluation/hold-detection/.

They are not committed to GitHub; copy or unzip them on your Mac. The model
weights and ROBOFLOW_API_KEY also are NOT stored in GitHub. The model already
ran successfully on the developer's M2 Pro and was cached by the standalone
ClimbAssist_Roboflow_Local_Test tool.

## Preparation

Open terminal A from the ClimbAssist repository root:

    export ROBOFLOW_WORKER_PYTHON="$HOME/Downloads/ClimbAssist_Roboflow_Local_Test/.venv/bin/python"
    export INFERENCE_HOME="$HOME/Downloads/ClimbAssist_Roboflow_Local_Test/.model-cache"
    bash scripts/start_roboflow_worker.sh

Adjust the paths if you moved the standalone test folder. If the weights
weren't cached, setup may need a freshly rotated ROBOFLOW_API_KEY.

Confirm worker health from another terminal:

    curl http://127.0.0.1:8765/health

Terminal B, repository root:

    python3 -m pip install Pillow
    python3 scripts/evaluate_roboflow.py \
      --images "$HOME/Downloads/ClimbAssist_Roboflow_Default_PR_Package/payload/evaluation/hold-detection"

The report will be saved under gitignored eval-results/summary.md,
metrics.csv, and raw_predictions.json.

The evaluator uses the local worker; it does NOT require inference-sdk,
hosted APIs, model retraining, or an API key in the evaluator environment.
This runs one prediction request per photo over 127.0.0.1.

Method: compare model class 0 (hold) and class 1 (volume) against normalized
YOLO bounding boxes; greedy confidence-ordered one-to-one matching, IoU>=0.5,
confidence>=0.5. The ground truth has 88 holds and 21 volumes (109 objects).
The transparent-hold image was intentionally excluded.

These four images were chosen for development, not independent validation.
Results are illustrative, not generalized model accuracy.

If model loading fails, do not commit weights or credentials to this repo.
