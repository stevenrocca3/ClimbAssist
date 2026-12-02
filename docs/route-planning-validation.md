# Route planning review and local validation

Refs #6, #7, #8, #9.

Validated on December 2, 2026, on `feature/route-solution`, based on main
`1d46524` (including the Roboflow detector and unified startup). The results
below are local checks; the pull request records the GitHub CI result separately.

## Review order

1. [Solver](../route-solution-engine/solver.py): the planned hand placements,
   reach rules, breadth-first search, and alternative continuation.
2. [HTTP validation](../application-server/app/routes.py): selected boxes,
   marker membership, request limits, and replay of submitted sequences.
3. [Client controls](../web-client/src/RoutePlanner.tsx) and
   [response validation](../web-client/src/routes.ts): generation, navigation,
   alternatives, errors, and cancellation. [App](../web-client/src/App.tsx)
   integrates the photo numbering, target highlight, and input resets.
4. [Server tests](../application-server/tests/test_routes.py),
   [client tests](../web-client/src/routes.test.ts), and the
   [model assumptions](../route-solution-engine/README.md#search-and-reach-assumptions).

This is a still-photo planner. It produces hand movements that satisfy the
documented discrete rules, including generic positioning guidance. Physical
climbing feasibility, feet, personalized reach, wall scale/angle, and grip are
not validated. These limitations must remain visible when assessing the original
movement-generation/guidance stories. Accounts are outside this change.

## Automated checks

Local environment: Python 3.12.3, FastAPI 0.128.8, Pydantic 2.14.3,
Node 22.23.5, Vite 8.3.7, and headless Chromium through Playwright 1.63.0.
No application dependency was added; the existing server test requirements and
an already installed browser test tool were used.

From `application-server/`, with the virtual environment active:

```bash
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests -v
python -m compileall -q app ../route-solution-engine
```

Result: **26 server tests passed**, including the existing health/detection and
Roboflow adapter tests.
Route cases cover reachable and unreachable fixtures, two-start assignment,
determinism, invalid/off-route/duplicate markers, invalid boxes, incomplete and
tampered sequences, no partial results, search limits, complete alternatives,
prefix preservation, returning to a branch configuration after a different move,
and submitting the real Roboflow adapter's normalized output to the route endpoint
using controlled model predictions.

From `web-client/`:

```bash
npm test
npm run build
npm run lint
```

Result: **all 3 test files passed (29 individual cases)**; build and lint passed.
New cases reject incomplete/off-route/inconsistent route responses, verify
movement numbering, and check that an alternative preserves earlier moves and
changes the requested one. Existing selection, marker, and cancellation tests passed.

## Browser checks

The complete application was run locally with real FastAPI solve/alternative
requests. Browser checks passed for:

- Photo upload → Roboflow adapter → color selection → markers → complete route
  → hand instructions, using controlled localhost worker predictions for the
  checked-in synthetic presentation image.
- The sample wall and a two-start configuration; generation disabled until
  start and finish exist; numbered holds, current-target highlight, next/back,
  direct step selection, and disabled navigation at either end.
- No horizontal page overflow at 320, 375, and 1280 pixel widths.
- Explicit no-solution results with no partial instructions.
- A complete alternative, and preservation of the original route when no
  alternative exists or the alternative request fails.
- Readable HTTP 422 errors and an eight-second browser request timeout.
- Ignoring delayed generation results after clearing selection or starting over.

The browser driver and logs were temporary local review tools, not committed
test infrastructure. Error, timeout, and delayed-response checks used controlled
network responses; successful generation and alternatives used the real server.
The actual Roboflow model was not rerun: this environment had no configured key
or model environment. The controlled worker exercises the existing HTTP adapter,
box normalization, and color estimation without claiming model inference evidence.

## HTTP timing evidence

With the server running, from the repository root:

```bash
python3 route-solution-engine/benchmark.py --runs 10
```

The timer surrounds the HTTP request and complete JSON response, including
transfer and server validation, rather than only the internal search timer.

| Input | Requests | Result | Median HTTP time | Maximum HTTP time |
|---|---:|---|---:|---:|
| Reachable fixture | 10 | solved | 2.086 ms | 43.002 ms |
| Unreachable fixture | 10 | no_solution | 1.505 ms | 2.386 ms |
| Two-start fixture | 10 | solved | 1.498 ms | 1.967 ms |
| Sample wall's six yellow holds, h1 → h6 | 10 | solved | 2.172 ms | 14.581 ms |

All **40 local requests** completed below the issue's **10-second target**.
This includes the first measured request, without discarding it as a warm-up.
These measurements establish behavior for these inputs on the local machine;
they do not establish performance over every network or under concurrent load.

## Try it manually

1. Start the server and client using the [root README](../README.md#how-to-run).
2. Press **Use sample wall**, tap yellow `h1`, mark `h1` as the start, and mark
   `h6` as the finish. **Generate route** should show a complete hand sequence.
3. Step forward/back and open **All steps**. Try an alternative at a chosen step.
4. Choose **Edit route**, remove `h2`, `h3`, `h4`, and `h5`, leaving only `h1`
   and `h6`. Generating should report no complete sequence under the distance model.
5. Clear selection, change the photo, or press **Start over**. Old instructions
   and pending requests should disappear.
