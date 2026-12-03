# December 3 live demo

Start ClimbAssist before presenting and open <http://127.0.0.1:5173/>.
Follow the [README setup](../README.md#how-to-run) if this is your first run.

## Live route

1. Upload [yellow-blue-holds-raw.png](pr-assets/roboflow-eval/holds-raw/yellow-blue-holds-raw.png)
   and press **Detect holds**. Roboflow returns hold boxes, and the app draws
   them on the photo.
2. Tap the lower-right yellow hold (30 in the rehearsal) to select the yellow route.
3. Press **Continue to start** and tap that same hold. Press **Continue to finish**
   and tap the top yellow hold (1 in the rehearsal).
4. Press **Generate route**. The first suggested move is to hold 29. Press
   **Next step** to move the highlight, or use **All steps** to jump to a move.

Rehearse with the final build and check the hold IDs before presenting.

## Backup

If live detection is unavailable, choose **Use sample wall**. Select the yellow
group, mark **h1** as the start and **h6** as the finish, and generate the route.
The fallback uses predefined holds and still needs the API for route generation.
