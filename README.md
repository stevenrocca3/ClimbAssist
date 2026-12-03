# Team Name
The Climbers

# Members

| Name | Title | GitHub | LinkedIn |
|---|---|---|---|
| Steven Rocca    |  Product Owner | [@stevenrocca3](https://github.com/stevenrocca3) | [Steven Rocca](https://www.linkedin.com/in/steven-rocca3/)     |
| Denys Tsinyk    |   Scrum Master | [@denystsinyk](https://github.com/denystsinyk)   | [Denys Tsinyk](https://www.linkedin.com/in/denystsinyk/)       |
| Roger Torres    |    Developer   | [@rTorresro](https://github.com/rTorresro)       | [Roger Torres](https://www.linkedin.com/in/rogertorresro/)     |                        |                
| Jayson Dang     |    Developer   | [@Zaku-Seven](https://github.com/Zaku-Seven)     | [Jayson Dang](https://www.linkedin.com/in/jbdang/)             |
| Samuel Gombiner |    Developer   | [@sgombiner](https://github.com/sgombiner)       | [Samuel Gombiner](https://www.linkedin.com/in/sam-gombiner/)   |

# Project Purpose
Help PittRec Center climbers by analyzing pictures of the climbing wall courses to display the most effective algorithm for completion.

# Tech Stack

| Area | Technology | Current status |
|---|---|---|
| Web client | React, TypeScript, Vite | Photo upload, hold selection/markers, and numbered route instructions with alternatives |
| Application server | Python, FastAPI, Uvicorn | Health, hold detection, route generation/alternatives, and a standalone PostgreSQL connection check (`check_db.py`) |
| Image analysis | Local Roboflow Inference, OpenCV, NumPy, Pillow | AI hold/volume localization with OpenCV color estimation |
| Route solution engine | Python module, breadth-first search | Plans hand sequences within a documented 2D image-space reach model |
| Account management | PostgreSQL and authentication | Planned; the `account-management/` directory is currently a placeholder |

# Architecture

The Sprint 3 subsystem decomposition is shown below, updated to reflect the
implemented local hold-detection worker and route solver. The application
server coordinates image analysis and route solving; account data stored
in PostgreSQL remains part of the target architecture.

```mermaid
flowchart TB
    client["Web Client<br/>React + TypeScript + Vite<br/><br/>Photo upload, hold selection,<br/>markers, steps and alternatives"]
    server["Application Server<br/>Python + FastAPI<br/><br/>Health, hold detection,<br/>route validation and planning"]
    accounts["Account Management<br/><br/>Authentication, profiles,<br/>and preferences"]
    analysis["Image Analysis Adapter<br/>OpenCV color estimation<br/>Normalized bounding boxes"]
    worker["Local Roboflow Worker<br/>Python 3.12 · port 8765<br/>Pretrained hold/volume model"]
    config["Private root .env<br/>Roboflow API key"]
    solver["Route Solution Engine<br/><br/>Hold graph, reachability,<br/>and movement sequence"]
    database[("PostgreSQL<br/><br/>Accounts, profiles,<br/>and feedback")]

    client -->|"HTTP/JSON"| server
    server -->|"account data"| accounts
    server -->|"wall image"| analysis
    analysis -->|"Local HTTP /infer"| worker
    worker -->|"Hold and volume predictions"| analysis
    config -->|"Server-side configuration"| worker
    analysis -->|"detected holds"| server
    server -->|"detected holds"| solver
    accounts -.->|"persistent data"| database
    solver -->|"route solution"| server
    server -->|"solution"| client

    classDef implemented fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#0f172a
    classDef planned fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#0f172a
    classDef data fill:#e2e8f0,stroke:#64748b,stroke-width:2px,color:#0f172a
    class client,server,analysis,worker,config,solver implemented
    class accounts planned
    class database data
```

![Sprint 3 subsystem decomposition](docs/subsystem-decomposition.png)

![Deployment diagram](docs/deployment-diagram.png)

The static diagrams describe the original target architecture; the Mermaid diagram includes the current hold-detection worker.

# Prerequisites

- Python 3.12 (used by the local Roboflow worker and unified startup)
- `pip`
- Node.js and npm (developed with Node.js v22.23.4 and npm 10.9.9). The locked frontend tooling supports Node `^20.19.0 || >=22.12.0`.
- `curl` (for the health and upload checks)
- PostgreSQL 16 (tested with 16.15 in the server README), needed only for the database connection check

Installing the server requirements also installs Pillow, NumPy, OpenCV, and the upload parser used by hold detection.

# How to Run

## Quick start (macOS/Linux)

From the repository root, configure your private Roboflow API key once:

```bash
cp -n .env.example .env
chmod 600 .env
```

Edit the root `.env` file and set `ROBOFLOW_API_KEY` to your own key. Never commit the key; `.env` is ignored by Git. Then run:

```bash
bash start.sh
```

The script checks ports 8765, 8000 and 5173, creates missing Python environments, installs backend and frontend dependencies, starts the local Roboflow worker, waits for its health endpoint, starts FastAPI and Vite, and opens the browser at <http://127.0.0.1:5173/>. First launch may require internet access to install packages and fetch model weights. Inference runs locally. Press Ctrl+C in the startup terminal to stop all three services. If a port is occupied, stop the old service yourself and retry; the script never kills unrelated services.

The script uses Bash and Python 3.12 on macOS/Linux; Windows users should use WSL or start services manually with platform-appropriate commands. PostgreSQL is not needed for hold detection.

If a package download interrupts worker setup, run `bash start.sh` again after
the connection recovers. The worker launcher retries incomplete dependency
installs. A 503 from **Detect holds** means the detector is unavailable: your
uploaded photo stays selected, and you can retry or explicitly choose **Use
sample wall**. Detection errors never replace your photo with demo data.

## Manual startup

For debugging, start each service in a separate terminal. First configure the root `.env` as described above, then run the Roboflow worker from the repository root:

```bash
bash scripts/start_roboflow_worker.sh
```

Wait until the worker reports that port 8765 is ready. See [local Roboflow setup](docs/roboflow-local-detection.md) for details.

## Application server

Run these commands from the repository root.

```bash
cd application-server
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

On Windows PowerShell, use these commands from `application-server/` to create and activate the virtual environment. Then run the same `pip` and `uvicorn` commands.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

In a second terminal, run `curl http://localhost:8000/health`. The expected response is `{"status":"ok"}`.

For setup details and the PostgreSQL connection check, see the [Application Server README](application-server/README.md).

## Web client

Run these commands from the repository root in a separate terminal.

```bash
cd web-client
npm install
npm run dev -- --port 5173 --strictPort
```

Open <http://localhost:5173> and look for the ClimbAssist heading.

The API accepts browser requests from `http://localhost:5173` and `http://127.0.0.1:5173`. The command above keeps the client on port 5173 and reports an error if that port is occupied.

To check both components together, start the Roboflow worker, then the application server and web client, and open the same page. Upload a JPEG or PNG and press **Detect holds** to see outlined holds returned by the server.

For details on `VITE_API_URL` and other setup options, see the [Web Client README](web-client/README.md).

## API address and environment variables

The client uses `http://localhost:8000` by default. To use a different server address, set `VITE_API_URL` before starting the client from `web-client/`.

```bash
VITE_API_URL=http://localhost:8000 npm run dev -- --port 5173 --strictPort
```

In Windows PowerShell, use the equivalent commands.

```powershell
$env:VITE_API_URL = "http://localhost:8000"
npm run dev -- --port 5173 --strictPort
```

Restart the client after changing its API address. `DATABASE_URL` is required only when running `check_db.py`. Set it in the shell using the [database instructions](application-server/README.md#database).

## Check live detection

With the server running, run this command from the repository root to upload the included test image.

```bash
curl -F "file=@image-analysis/fixtures/representative-holds.png" http://localhost:8000/api/holds/detect
```

The response contains a `holds` array with each candidate's ID, color, and normalized bounding box. An image with no detected holds returns `{"holds":[]}`. In Windows PowerShell, use `curl.exe` for this upload command.

For manual startup, press Ctrl+C in each service terminal when finished testing.

## Hold selection

1. Open <http://localhost:5173> and upload a photo, then press **Detect holds**. To try the interface without the server, press **Use sample wall**.
2. Click or tap a hold to select all detected holds of that color. Selected holds have a check mark and a stronger outline.
3. Click individual holds to add or remove them. The selected-hold count updates below the photo. Keyboard users can Tab to a hold and press Enter or Space.
4. Press **Clear selection** to choose a different color group. Replacing the photo, detecting again, loading the sample wall, or starting over resets the selection.

## Start and finish holds

Once at least one hold is selected, three tap modes appear below the photo.

1. Press **Mark start** and tap one or two selected holds. Tap a start hold again to unmark it. A third start hold is ignored.
2. Press **Mark finish** and tap one selected hold. Tapping another selected hold moves the finish, and tapping the finish hold again clears it.
3. Press **Edit route** to go back to adding or removing holds.

START and FINISH labels appear on the marked holds, and the status line shows how many are marked. A hold cannot be both a start and the finish (marking a start hold as the finish moves it from start to finish), and only selected holds can be marked. Removing a marked hold from the selection drops its marker, and clearing the selection or changing the photo clears all markers.

## Suggested routes and movement instructions

1. With the server running, select holds and mark the start and finish as above.
   On **Use sample wall**, choose yellow holds, mark `h1` as start and `h6` as finish.
2. Press **Generate route**. It remains disabled until a start and finish exist.
3. Read the suggested hand placement and positioning tip. The current target is
   highlighted blue. Start holds are numbered 0, and later numbers show the order
   holds are used; a hold can have several numbers when it is used more than once.
4. Use **Next step**, **Previous step**, or **All steps** to inspect a movement.
5. Press **Try another move** at any step. Earlier movements are preserved; the
   solver searches for a different movement and a complete continuation to the
   finish. If none exists, the original route stays visible.

No-solution, invalid-input, timeout, and connection states are shown explicitly.
Changing the photo, selection, or markers clears the old sequence and cancels
pending planning. The sample image works without the server for selection;
generating routes still requires the API.

These instructions use a simple 2D model of planned hand placements from a still
photo. They do not track a person. Physical wall scale, feet, body measurements,
grip, balance, and real-world movement feasibility are not modeled. See the
[solver assumptions and API examples](route-solution-engine/README.md) and
[local validation results](docs/route-planning-validation.md). Refs #6, #7, #8, #9.

To check generation directly, run this from the repository root:

```bash
curl -H "Content-Type: application/json" \
  --data-binary @route-solution-engine/fixtures/reachable.json \
  http://localhost:8000/api/routes/solve
```

Use `curl.exe` in PowerShell. Change the fixture to `unreachable.json` to receive
`no_solution` with an empty movement list, or `two-start.json` for a two-start case.

The December 3 presentation script is in [docs/presentation-demo.md](docs/presentation-demo.md). It uses `image-analysis/fixtures/presentation-wall.png` for upload, detection, and color-group selection, and **Use sample wall** as the backup when the server is unavailable.

## Automated checks

Pull requests targeting `main` run the [CI workflow](.github/workflows/ci.yml).
It compiles the FastAPI server, tests health, hold detection and route planning,
runs client tests for hold validation, selection, start/finish marking, request cancellation and route
responses, and builds the React client.
A next check could exercise the complete upload and selection flow in a browser.

From `application-server/`, with the server dependencies already installed and
the virtual environment active:

```bash
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
```

From `web-client/`, run `npm ci`, `npm test`, and `npm run build` to check the client.

# What Works / What Doesn't

**Works**

| Feature | What it does | How to use it |
|---|---|---|
| Photo upload and preview | Accepts JPEG/PNG photos up to 10 MiB, checks the file type and size, and displays a preview. | Choose a file using **Wall photo**. Choose another file to replace it before detection. |
| Hold detection and outlines | Local Roboflow inference detects holds and volumes; OpenCV estimates colors, and the client draws labeled boxes. An empty result asks the climber to retake the photo. | Run `bash start.sh`, choose a photo, and press **Detect holds**. |
| Hold selection | Selects a color group, supports individual corrections and keyboard input, and displays the selected-hold count. | Click a hold to choose its color group, then click holds to add or remove them. See [Hold selection](#hold-selection). |
| Start and finish holds | Marks one or two start holds and one finish hold among the selected holds and labels them on the photo. | Select holds, then use **Mark start** and **Mark finish**. See [Start and finish holds](#start-and-finish-holds). |
| Suggested hand sequence | Searches for a complete sequence in the image-space reach model or reports no solution. | Mark start/finish and press **Generate route** with the server running. |
| Movement steps and alternatives | Numbers the photo, highlights the current target, names the hand/hold, and provides a generic positioning tip. | Use **Next step**, **Previous step**, **All steps**, or **Try another move**. |
| Sample wall | Loads a checked-in demo image and predefined hold boxes so selection can be tried with the client alone. | Press **Use sample wall**. A notice identifies the sample data. Detection errors keep your uploaded photo and never switch to the sample automatically. |
| Outdated-request cancellation | Prevents an old detection or sample response from overwriting the current photo, result, messages, or loading state. | Replace the photo while detection is pending. **Start over** clears the photo and results and cancels pending work. |
| Server health check | Reports whether the API responds with `{"status":"ok"}`. | With the server running, use `curl http://localhost:8000/health`. |
| PostgreSQL connection check | Runs a standalone database connectivity check and prints the result. | Follow the [database setup](application-server/README.md#database), set `DATABASE_URL`, and run `python check_db.py` from `application-server/`. |
| Automated checks | Runs server and client tests and builds the client in CI. | Follow [Automated checks](#automated-checks) locally, or inspect the checks on a PR targeting `main`. |

## Hold detection evaluation

Model: `climbing-holds-and-volumes-dricw/1`. Four manually labeled wall photographs, excluding transparent holds; confidence threshold 0.50 and class-aware one-to-one matching at IoU >= 0.50.

| Object type | Ground truth | Predicted | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|
| Holds | 88 | 77 | 96.1% | 84.1% | 89.7% |
| Volumes | 21 | 24 | 75.0% | 85.7% | 80.0% |
| Overall | 109 | 101 | 91.1% | 84.4% | 87.6% |

Hold recall exceeds the 75% target on this limited set. The original 20-image acceptance criterion remains unverified. Transparent holds and broader generalization are untested. OpenCV color estimates can confuse wall background with orange holds or gray volumes with blue holds. If the local worker is unavailable, the API returns HTTP 503 rather than falling back to OpenCV localization.

See the [Roboflow evaluation](docs/roboflow-evaluation.md) and [visual comparisons in PR #52](https://github.com/stevenrocca3/ClimbAssist/pull/52).

**Doesn't work yet**

- Physically calibrated reach, feet, and biomechanically validated movement guidance
- Account Management
- Deployment beyond local machines

# Build Plan
We plan to build ClimbAssist as a web app with a React and TypeScript frontend, so climbers can use it from their phone’s browser without installing anything. The backend will be in Python using FastAPI, with OpenCV for color estimation and local Roboflow inference for hold detection, and PostgreSQL to store accounts and climber profiles. **Hold detection update:** The pretrained local Roboflow model is now integrated (PR #51), with OpenCV retained for color estimation. The four-image benchmark achieved 84.1% hold recall; broader validation against the original NFR2 acceptance criterion remains outstanding.

# Repository Layout

- [`application-server/`](application-server/) - FastAPI health, detection, and route endpoints, plus the database connection check
- [`web-client/`](web-client/) - React/TypeScript photo upload, hold selection/markers, and step-by-step routes with Vite
- [`image-analysis/`](image-analysis/) - Roboflow adapter and OpenCV color estimation subsystem
- [`scripts/start_roboflow_worker.sh`](scripts/start_roboflow_worker.sh) - isolated local model worker setup
- [`scripts/run_roboflow_evaluation.sh`](scripts/run_roboflow_evaluation.sh) - hold detection benchmark
- [`start.sh`](start.sh) - unified local startup launcher
- [`docs/roboflow-local-detection.md`](docs/roboflow-local-detection.md) - detector configuration and setup
- [`route-solution-engine/`](route-solution-engine/) - deterministic hand-placement solver, fixtures, and HTTP timing script
- [`account-management/`](account-management/) - planned accounts and profiles subsystem
- [`user-stories.md`](user-stories.md) - product requirements and acceptance criteria

# GenAI Usage

GenAI was used in code generation for this project.
