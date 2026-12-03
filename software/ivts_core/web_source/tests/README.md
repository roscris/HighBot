# Frontend browser regression tests

From `web_source`, run `npm test`. Its pretest step rebuilds the standalone console,
then Playwright validates the React iframe and the generated single-file HTML.
On Windows the tests use the installed Google Chrome. To use Edge in PowerShell:

```powershell
$env:IVTS_BROWSER_CHANNEL = 'msedge'
npm test
```

On other platforms install Chromium with `npx playwright install chromium`, then run the same command.
The runner starts Vite on `127.0.0.1:4175` and opens the actual React iframe console.

`mock-ros.mjs` injects ROS topic and connection doubles before application scripts execute,
replaces WebSocket with a constructor that throws, and intercepts all HTTP requests except
the local Vite server. The tests never connect to a real controller or camera and cannot
verify physical actuator behavior. Coordinator status uses schema 1 and a periodic
heartbeat, matching the frontend's state freshness checks.

Coverage includes all three workspaces, unavailable browser storage, cancelling and
validating input, dialog keyboard and focus behavior, pump hold/release/window blur,
workspace changes, coordinator heartbeat loss, disconnect/reconnect, debug mode isolation,
and 390/768/1440 px layouts with active calibration and long dialogs.
Dynamic health status is checked through both language directions; the generated
standalone console is also checked with its built-in offline simulator.

`debug-calibration.spec.mjs` additionally drives the real built-in simulator from
both starting ends: enable actuators, confirm the physical reference, load both
ends, jog and teach all four slots, save calibration, start titration, pause,
resume, stop, and interrupt a stage reset with global stop. It records actual
simulated ROS publications and checks session/load tokens and taught coordinates.
These workflows do not inject coordinator status or modify the simulator state.
Canvas coordinates, bottle centers, and rendered-frame changes verify motion,
alignment, dispensing animation, and stopped positions.

Failure screenshots and traces are written to `.cache/playwright-results/`.

`debug-calibration.spec.mjs` uses the built-in simulator itself, rather than injecting
coordinator status. It drives both left-start and right-start calibration through two
loads, four taught positions, titration, pause/resume, stop, and an interrupted reset.
It checks actual rendered coordinates as well as command tokens and saved positions.
Step screenshots are retained in `.cache/ui-preview-debug/`.
Desktop operations and mobile maintenance previews are saved to `.cache/ui-preview/`.
Calibration and run checkpoints are saved to `.cache/ui-preview-debug/`.
