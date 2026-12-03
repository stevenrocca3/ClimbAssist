# Team Name
The Climbers

# Team

| Member | Role | Contributions |
|---|---|---|
| [Steven Rocca](https://github.com/stevenrocca3) | Product Owner | CI, database check, marker documentation |
| [Denys Tsinyk](https://github.com/denystsinyk) | Scrum Master | Hold selection, route solver, route viewer, detection errors |
| [Roger Torres](https://github.com/rTorresro) | Developer | Request cancellation, hold labels, start and finish markers |
| [Jayson Dang](https://github.com/Zaku-Seven) | Developer | Photo upload, hold box validation, overlay cleanup, demo prep |
| [Samuel Gombiner](https://github.com/sgombiner) | Developer | Hold detection, Roboflow integration and evaluation, app startup |

# Project Purpose
Help PittRec Center climbers by analyzing pictures of the climbing wall courses to display the most effective algorithm for completion.

ClimbAssist detects holds in a wall photo and suggests a sequence of hand
placements for a selected route. The photo is processed locally.

# How to Run

You need Git, Bash, Python 3.12 (`python3.12` with `venv`), Node.js 22.12 or
newer with npm, curl, and a Roboflow API key. Run these steps on macOS or
Linux. On Windows, use WSL and install the prerequisites inside WSL.

1. Clone the repo and create your local configuration.

   ```bash
   git clone https://github.com/stevenrocca3/ClimbAssist.git
   cd ClimbAssist
   cp .env.example .env
   chmod 600 .env
   ```

2. Open `.env` and enter your Roboflow API key after `ROBOFLOW_API_KEY=`.
   The worker uses it to load the model. Git ignores `.env`.
3. Start the worker, API, and web client.

   ```bash
   bash start.sh
   ```

4. Open <http://127.0.0.1:5173/> when the terminal says ClimbAssist is ready.
   Press **Ctrl+C** in that terminal to stop all three services.

Allow several minutes, several GB of free disk space, and an internet connection
for the first launch while packages and model files download. If a download is
interrupted, run `bash start.sh` again once the connection is back. The app
uses ports 5173, 8000, and 8765. PostgreSQL is optional and only used for the
standalone [database check](application-server/README.md#database).

Use the [demo guide](docs/presentation-demo.md) to try a route.

# Tech Stack

| Area | Tools |
|---|---|
| Web client | React, TypeScript, Vite |
| Application server | Python, FastAPI, Uvicorn |
| Hold detection | Local Roboflow Inference, OpenCV, NumPy, Pillow |
| Route planning | Python, breadth-first search |
| Optional database check | PostgreSQL, SQLAlchemy, psycopg |

# Current Limits

- Detection measured **84.1% hold recall on four labeled photos**. The original
  20-photo target still needs verification. See the [evaluation](docs/roboflow-evaluation.md).
- Route suggestions use a 2D reach estimate from the photo. The [solver guide](route-solution-engine/README.md)
  explains the reach and hold-order rules. Foot placement and individual reach
  are outside the model.
- Accounts, profiles, feedback, and deployment beyond local machines remain planned.

# Architecture

The application server coordinates hold detection and route planning. Account
management and PostgreSQL storage are part of the planned architecture.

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

# Repository Layout

- [`application-server/`](application-server/) — FastAPI endpoints and tests
- [`web-client/`](web-client/) — React interface and sample wall
- [`image-analysis/`](image-analysis/) — hold detection adapter and fixtures
- [`route-solution-engine/`](route-solution-engine/) — solver and route fixtures
- [`account-management/`](account-management/) — planned accounts and profiles
- [`scripts/`](scripts/) — local detector startup and evaluation tools
- [`docs/`](docs/) — demo, evaluation, and architecture
- [`user-stories.md`](user-stories.md) — requirements and acceptance criteria

# GenAI Usage

GenAI was used in code generation for this project.
