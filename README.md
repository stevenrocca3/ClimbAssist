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
uses ports 5173, 8000, and 8765. PostgreSQL is optional and only used for the standalone
[database check](application-server/README.md#database).

# Try a Route

1. Choose a JPEG or PNG under **Wall photo** and press **Detect holds**.
2. Tap a hold to select its color group. Use **Show all holds** if you want to
   add holds outside that group.
3. Press **Continue to start** and mark one or two holds. Press **Continue to
   finish** and mark a different hold.
4. Press **Generate route**. Use **Back**, **Next step**, or **All steps** to
   follow the highlighted holds. **Try another move** asks for an alternative.

The [demo guide](docs/presentation-demo.md) has a tested wall photo and a
sample-wall backup. **Use sample wall** loads predefined holds. The API
still needs to be running to generate a route.

For a quick check after startup, run `curl http://127.0.0.1:8000/health` and
look for `{"status":"ok"}`. Then try the [sample wall walkthrough](docs/presentation-demo.md#backup)
to see a suggested route in the browser.

# Tech Stack

| Area | Tools |
|---|---|
| Web client | React, TypeScript, Vite |
| Application server | Python, FastAPI, Uvicorn |
| Hold detection | Local Roboflow Inference, OpenCV, NumPy, Pillow |
| Route planning | Python, breadth-first search |
| Optional database check | PostgreSQL, SQLAlchemy, psycopg |

# Team Contributions

| Member | Contributions |
|---|---|
| Steven Rocca | CI and health regression test, PostgreSQL connection check, marker documentation ([#29], [#26], [#50]). |
| Denys Tsinyk | Hold selection and manual corrections, route solver and step viewer, detection error handling ([#34], [#54], [#55]). |
| Roger Torres | Cancellation of stale detection requests, readable hold labels, start and finish marking ([#33], [#47], [#48]). |
| Jayson Dang | Photo upload, hold box validation, overlay cleanup and demo preparation ([#30], [#31], [#49]). |
| Samuel Gombiner | Hold detection, local Roboflow integration and evaluation, unified startup ([#32], [#51], [#52], [#53]). |

[#26]: https://github.com/stevenrocca3/ClimbAssist/pull/26
[#29]: https://github.com/stevenrocca3/ClimbAssist/pull/29
[#30]: https://github.com/stevenrocca3/ClimbAssist/pull/30
[#31]: https://github.com/stevenrocca3/ClimbAssist/pull/31
[#32]: https://github.com/stevenrocca3/ClimbAssist/pull/32
[#33]: https://github.com/stevenrocca3/ClimbAssist/pull/33
[#34]: https://github.com/stevenrocca3/ClimbAssist/pull/34
[#47]: https://github.com/stevenrocca3/ClimbAssist/pull/47
[#48]: https://github.com/stevenrocca3/ClimbAssist/pull/48
[#49]: https://github.com/stevenrocca3/ClimbAssist/pull/49
[#50]: https://github.com/stevenrocca3/ClimbAssist/pull/50
[#51]: https://github.com/stevenrocca3/ClimbAssist/pull/51
[#52]: https://github.com/stevenrocca3/ClimbAssist/pull/52
[#53]: https://github.com/stevenrocca3/ClimbAssist/pull/53
[#54]: https://github.com/stevenrocca3/ClimbAssist/pull/54
[#55]: https://github.com/stevenrocca3/ClimbAssist/pull/55

# Current Limits

- Detection measured **84.1% hold recall on four labeled photos**. The original
  20-photo target still needs verification. See the [evaluation](docs/roboflow-evaluation.md).
- Route suggestions use a 2D reach estimate from the photo. The [solver guide](route-solution-engine/README.md)
  explains the reach and hold-order rules. Foot placement and individual reach
  are outside the model.
- Accounts, profiles, feedback, and deployment beyond local machines remain planned.

# Checks

[GitHub Actions](.github/workflows/ci.yml) runs server and client tests and
builds the web client on PRs to `main`.

- Server: from `application-server/` with the virtual environment active,
  run `python -m pip install -r requirements-test.txt`, then
  `python -m unittest discover -s tests -v`.
- Client: from `web-client/`, run `npm test` and `npm run build` after setup.

For manual startup, see the [server](application-server/README.md),
[web client](web-client/README.md), and [detector](docs/roboflow-local-detection.md)
guides.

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

# Build Plan
We plan to build ClimbAssist as a web app with a React and TypeScript frontend, so climbers can use it from their phone’s browser without installing anything. The backend will be in Python using FastAPI, with OpenCV for color estimation and local Roboflow inference for hold detection, and PostgreSQL to store accounts and climber profiles. **Hold detection update:** The pretrained local Roboflow model is now integrated (PR #51), with OpenCV retained for color estimation. The four-image benchmark achieved 84.1% hold recall; broader validation against the original NFR2 acceptance criterion remains outstanding.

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
