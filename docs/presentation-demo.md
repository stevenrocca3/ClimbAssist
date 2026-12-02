# December 3 upload-to-selection demo

Refs #42

Use this script for the live demo. The photo, the detection result, and the
backup were checked against the current server and client.

## Photo

Upload [`image-analysis/fixtures/presentation-wall.png`](../image-analysis/fixtures/presentation-wall.png).

It is a neutral wall with six saturated holds: three yellow, two blue, and one
red. `POST /api/holds/detect` returns the same six holds on repeated uploads:

| ID | Color | Where it sits |
|---|---|---|
| hold-1 | blue | upper right |
| hold-2 | yellow | upper left |
| hold-3 | red | middle left |
| hold-4 | yellow | center |
| hold-5 | blue | lower right |
| hold-6 | yellow | lower left |

Do not upload `web-client/public/fixtures/sample-wall.png` for the live
detection. The detector labels that route orange, while the backup below uses
the checked-in yellow labels.

## Before the presentation

From the repository root, in two terminals:

```bash
cd application-server
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

```bash
cd web-client
npm ci
npm run dev -- --port 5173 --strictPort
```

Verify the server before opening the page:

```bash
curl http://localhost:8000/health
curl -F "file=@image-analysis/fixtures/presentation-wall.png" \
  http://localhost:8000/api/holds/detect
```

Health returns `{"status":"ok"}`. Detection returns six holds, with `hold-2`,
`hold-4`, and `hold-6` colored yellow.

## Live steps

1. Open <http://localhost:5173>.
2. Choose `presentation-wall.png` under **Wall photo**. The preview appears and no holds are outlined yet.
3. Press **Detect holds**. Six labeled boxes appear on the photo, and the status reads **0 of 6 holds selected**.
4. Click the upper-left yellow hold (`hold-2`). All three yellow holds are selected and the status reads **3 of 6 holds selected**.
5. Click `hold-2` again. That hold is removed and the other two yellow holds stay selected: **2 of 6 holds selected**.
6. Press **Clear selection**, then click the upper-right blue hold (`hold-1`). Both blue holds are selected: **2 of 6 holds selected**.

## Backup

If the server is down, or detection does not return those six holds, stay on
<http://localhost:5173> and press **Use sample wall**. The client does not need
the API for this path.

1. The notice says the boxes are demo data, not detected from a photo.
2. Ten holds are outlined on the checked-in sample wall.
3. Click yellow hold `h1`. The page shows **6 of 10 holds selected**.
4. Press **Clear selection**, then click blue hold `d1`. Both blue holds are selected: **2 of 10 holds selected**.

Pressing **Detect holds** while the server cannot be reached also falls back to
this sample wall and says the server could not be reached. Prefer the **Use
sample wall** button during the presentation so the notice matches this script.
