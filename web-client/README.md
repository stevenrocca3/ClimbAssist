# Web Client

The web client is the React and TypeScript frontend climbers use in a phone browser. It sends a wall photo to the application server, outlines the holds the server finds, and lets the climber select holds for a route.

Status: upload, preview, hold outlines, hold selection, start/finish markers,
suggested hand sequences, step navigation, and alternatives are implemented.
If detection is unavailable, the page keeps the uploaded photo and shows a
retryable error. **Use sample wall** explicitly loads the demo. An empty `holds`
array asks the climber to retake the photo. Route generation
and alternatives require the application server, including when using sample holds.

Developed with Node.js v22.23.4 and npm 10.9.9.

## Run locally

From the `web-client/` folder:

```
npm install
npm test
npm run dev
```

The dev server uses port 5173 by default. The page posts the photo to `/api/holds/detect` at `VITE_API_URL`, or `http://localhost:8000` when that variable is unset. To use live detection, start the application server using its [README](../application-server/README.md).

## Select holds

1. Open `http://localhost:5173`. Upload a JPEG or PNG and press **Detect holds**, or press **Use sample wall** to try selection without the backend.
2. Click a hold to select its color group. Click more holds to add or remove them individually. Selected holds show a check mark, a stronger outline, and their count below the photo.
3. Press **Clear selection** to choose a different color group. Replacing the photo, detecting again, loading the sample wall, or starting over clears the selection.

Holds are keyboard-accessible toggle buttons. Tab to a hold and press Enter or Space to select it.

## Mark start and finish holds

After selecting holds, press **Mark start** and tap one or two selected holds, then press **Mark finish** and tap one selected hold. Tap a marked hold again to unmark it, and press **Edit route** to return to adding or removing holds. Marked holds show START or FINISH labels, and the status line counts them. A hold cannot be both (marking a start hold as the finish moves it to finish), removing a hold from the selection drops its marker, and clearing the selection or changing the photo clears all markers.

## Generate and follow a route

1. Select the holds, choose **Mark start**, and tap one or two selected holds.
2. Choose **Mark finish** and tap a different selected hold.
3. Press **Generate route**. The button stays disabled until both marker types exist.
4. Start holds are numbered 0; other numbers show when a hold is used in the
   sequence. Repeated numbers on a hold represent repeated visits. The current
   target has a blue highlight.
5. Use **Next step**, **Previous step**, or **All steps** to choose a move. Each
   move names the hand and target and includes a generic positioning tip.
6. Press **Try another move** to request a different move at the current step.
   Earlier steps stay the same; later steps may change to reach the finish.
   If no alternative exists, the original route stays visible.

Changing the selected holds, markers, photo, or detection clears the previous
sequence and cancels pending planning. The client shows explicit no-solution,
validation, timeout, and connection states. These are suggested placements in a
2D distance model, not live tracking or a biomechanically validated plan. See the
[solver assumptions](../route-solution-engine/README.md#search-and-reach-assumptions).

## Checks

`npm test` checks normalized hold bounds, selection/markers, request cancellation,
and route-response completeness and numbering. Run `npm run build` for the
TypeScript/Vite build and `npm run lint` for lint checks.
