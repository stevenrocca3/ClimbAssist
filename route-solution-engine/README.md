# Route Solution Engine

Plans a complete sequence of suggested hand placements from selected holds in
a still photo. The FastAPI server calls the Python module directly; there is
no separate service to start. No video or live movement tracking is involved.

Refs #6, #7, #8, #9. These implementations use the assumptions below; physical
reachability and personalized movement guidance remain unvalidated.

## Data flow

```mermaid
flowchart LR
    client[Selected holds and start/finish markers] --> server[FastAPI validation]
    server --> solver[Breadth-first search]
    solver --> server
    server --> display[Numbered photo and hand instructions]
```

## Search and reach assumptions

- The state is the two **planned** hand placements: `(left_hold_id, right_hold_id)`.
- One start hold places both hands there. Two starts assign the leftmost center
  to the left hand and the other to the right hand; equal x centers use ID order.
- A movement changes exactly one hand. Matching hands on a hold is allowed.
  Horizontal hand crossing is excluded: the left hand's x cannot exceed the right's.
- Distances use bounding-box centers in normalized image coordinates. Both
  the moving hand's travel and the new gap between hands must be at most
  `max_reach` (default `0.45`). Width and height are normalized independently;
  this is not a distance in meters, and image aspect ratio affects the model.
- A move cannot pass over another selected hold near the middle of its path,
  unless the supporting hand is already on that hold. The rule checks holds
  projected 10–90% along the path, within a quarter of the move length or 0.12
  normalized units of the path, whichever is smaller. Holds off that path can
  remain unused.
- All starts, finish, and moves must use the submitted selected holds. The
  finish must differ from the starts. Success means either hand reaches it;
  matching both hands on the finish is not required.
- Breadth-first search finds the fewest hand moves within this discrete model.
  It can move sideways/downward and revisit a hold with a different hand.
  Sorting targets by `(y, x, id)` and trying left before right makes ties deterministic.
- There are at most `n²` states; search takes `O(n³)` time and `O(n²)` memory.
  Requests allow 2–80 holds, a two-second search budget, and at most 200 output
  movements. Reaching a limit returns `limit_reached`, not a claim of impossibility.
- Output is a **hand-movement sequence validated against these discrete rules**,
  with a limb, source/target hold, and generic positioning tip for every move.
  It is not a biomechanically validated climbing plan. Feet, wall dimensions,
  hold grip/size, wall angle, body size, balance, and individual ability are not modeled.

## API

Start the application server using its [README](../application-server/README.md).
From the repository root:

```bash
curl -H "Content-Type: application/json" \
  --data-binary @route-solution-engine/fixtures/reachable.json \
  http://localhost:8000/api/routes/solve
```

In PowerShell use `curl.exe`. Substitute `unreachable.json` or `two-start.json`
to check the other deterministic cases. Requests contain `holds` (only the
selected route's boxes), `start_ids` (one/two distinct IDs), `finish_id`, and
optional `max_reach` (`0.05`–`1.5`). Unknown fields, duplicate IDs, invalid boxes,
and off-route markers return HTTP 422. Open <http://localhost:8000/docs> to inspect
the exact request/response schemas.

Successful requests return HTTP 200 with `status`, `message`, `initial_hands`,
`moves`, `elapsed_ms`, `explored_states`, and `model`. `no_solution` means search
exhausted the valid configurations, or the two starts already exceed the gap
limit. Failure results contain an empty `moves` list, never a partial route.

`POST /api/routes/alternative` takes the same fields plus:

```json
{
  "moves": [{ "limb": "right_hand", "to_hold_id": "finish" }],
  "step_index": 0
}
```

This snippet illustrates the extra fields, not a standalone request. Submit the
complete existing sequence as `{limb, to_hold_id}` placements and a zero-based
step index. The server replays the whole sequence to validate it, preserves all
earlier moves, excludes the original limb/target at that step, and searches for
a complete continuation to the same finish. Later moves can change. `no_alternative`
leaves the existing sequence intact in the client. Network errors and search
limits also preserve it. The API does not store routes or require an account.

## Verify and time it

The server's test discovery includes the solver fixtures and API tests:

```bash
cd application-server
source .venv/bin/activate
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
```

With the API running, run this from the repository root:

```bash
python3 route-solution-engine/benchmark.py --runs 10
```

This checks complete HTTP responses against the issue's ten-second target,
including JSON transfer/validation, rather than only measuring the search.
It uses the Python standard library. See the [validation record](../docs/route-planning-validation.md)
for the measured local results and browser checks. Local timings do not establish
performance over every network or physical feasibility of the suggested moves.
