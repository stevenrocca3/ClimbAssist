# Application Server

The application server is the Python FastAPI backend. It accepts requests from the web client and coordinates image analysis, route solving, and account data stored in PostgreSQL.

Status: includes `GET /health`, `POST /api/holds/detect`, `POST /api/routes/solve`, and `POST /api/routes/alternative`.

Requires Python 3.11 or newer (the pinned SQLAlchemy version needs it).

## Run locally

From the `application-server/` folder:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Then check it: `curl http://localhost:8000/health`

Detect holds in an uploaded JPEG or PNG:

```
curl -F "file=@../image-analysis/fixtures/representative-holds.png" \
  http://localhost:8000/api/holds/detect
```

Live detection requires the [local Roboflow worker](../docs/roboflow-local-detection.md).
Route planning can use selected sample holds with only the application server running.

## Route planning

Send only the selected holds and their start/finish markers to `/api/routes/solve`.
The server validates them and returns a complete suggested hand sequence or an
explicit no-solution result. `/api/routes/alternative` validates an existing
sequence and searches for a different move with a complete continuation.

The [Route Solution Engine README](../route-solution-engine/README.md) documents
the request format, deterministic fixtures, limits, and image-space assumptions.
The model does not validate real-world climbing feasibility. Neither route
endpoint needs PostgreSQL or an account.

## Database

The server uses PostgreSQL 16 (tested with 16.15), run locally.

Create a local database and user for ClimbAssist (use your own password):

```
sudo -u postgres psql -c "CREATE USER climbassist WITH PASSWORD 'change-me';"
sudo -u postgres createdb -O climbassist climbassist
```

On macOS with Homebrew, run `createuser` / `createdb` / `psql` without `sudo -u postgres`.

Set `DATABASE_URL` in your shell (example only, fake credentials):

```
export DATABASE_URL="postgresql+psycopg://climbassist:change-me@localhost:5432/climbassist"
```

Check the connection from the `application-server/` folder:

```
python check_db.py
```

It prints `database connection OK`, or prints the error and exits with a non-zero status.
