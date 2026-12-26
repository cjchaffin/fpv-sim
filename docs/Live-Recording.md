# Live recording endurance

[The Windows runner](../tests/practice/live_flight.py) checks free flight on the 4 km Estuary map. It uses a disposable copy of an already imported project with the stock K5 and virtual Betaflight. The [external Godot driver](../tests/practice/LiveFlight.gd) stays out of the game and its command line.

## Run locally

Use absolute paths for `$work` and `$expanded`. The former is a local directory named `work` with `engine/Godot_v4.8-stable_win64.exe`. The latter points to a trusted, expanded build under a local `work` directory. Both must be outside the checkout. The expanded project must already include the native host, virtual firmware, imported assets, map and lighting. No editor, build or network step is required.

```powershell
python -B tests/practice/live_flight.py $work --project $expanded
python -B tests/practice/live_flight.py $work --project $expanded --ghost
```

Each invocation keeps its own project and engine copy, synthetic profile, logs, recorded flight and measurements in a new folder printed at startup. Allow about 0.75 GB per invocation for 090-B. The runner redirects the child environment, including application data and temporary files, and sets `KILN_SHOTS`. A one-use permit binds the case and display mode to this run. The driver checks project and profile paths, requires a fresh profile and verifies Kiln automation mode with keyboard input, a virtual controller and no App connection. Use only the Python entry point.

The default run is headless at below-normal priority with Dummy audio and a 100-second timeout. Its presentation schedule advances by the integer milliseconds of a synthetic 165 Hz clock. It runs faster than real time and yields periodically. Dummy mixer skips have no performance interpretation here.

## Flight and persistence checks

The driver requests the Estuary scene through the built-in isolated map or benchmark setup. As the site enters the tree it consumes that request before the separate review driver would start. It calls `Main.launch` and disables automatic input and process callbacks so one driver owns the clock. The flight uses the production sampler, stick menu gate, controller, physics, telemetry, retry journal, `practice.capture` and `render_flight`. The renderer updates the pilot camera, ghost, link, OSD and sound once per presentation frame.

* **Harbour run** starts at `Estuary/drydock` and flies all 171,500 ms of the [original stick sequence](../game/lines/HarbourRun.gd). The arm request is at 300 ms. Blocks end at stick changes, frame boundaries, selected telemetry checkpoints or 20 ms, whichever comes first. At every boundary the driver checks the tick, firmware, arm state, motion, battery, contacts, simulation drops, journal count and recording window. The route must cover more than 3.8 km, reach both ends of the harbour and finish within 1 cm of the reference hover.
* At 120,000 ms tick zero and the original launch must still be available. One millisecond later tick zero must have expired and first-arm eligibility must be gone. The saved window spans ticks 51,500 through 171,500. A checkpoint at 51,500 makes the leading boundary exact. The trimmed clip must be ineligible for a ghost.
* The driver pauses, saves through the practice controls, reopens library slot 1 into a separate object and scrubs it. Checks include both clamps, a fractional position between consecutive millisecond samples, held controls and reverse seeks to original telemetry. Python independently checks the saved KVR1 header, SHA-256 digest, size, launch, monotonic gaps, firmware and arm flags, controls, counters and final position.
* **Ghost** flies the first 18 seconds of [Quay circuit](../game/lines/EstuaryCircuit.gd) from `Estuary/foundry`. It saves and reopens that flight, selects it as the reference, resets and chases for 15 seconds with the same arm request and a 300 ms delay on later stick changes. The live tape and reference must remain distinct. The ghost must be visible with its origin inside the camera frustum for over half of the chase frames and reach more than 4 m separation. This tests visibility state and projection. Pixel coverage and legibility require separate visual inspection.

The driver supplies normalized synthetic sticks directly in place of keyboard shaping. It never supplies poses, touches a receiver, runs the guided demo or simulates physical input latency. Splitting delayed frames at command boundaries preserves every millisecond of the route. The ordinary interactive frame-interruption pause and unsplit long-frame drop behavior are outside this test.

## Rendered survey for the lead

Only the lead should use the following options in a clear GPU survey window.

```powershell
python -B tests/practice/live_flight.py $work --project $expanded --rendered
python -B tests/practice/live_flight.py $work --project $expanded --rendered --ghost
```

Windows startup requests `SW_HIDE` and an off-screen position. The driver requires 1920 × 1080, native scale, High, VSync off, a 165 FPS cap and muted WASAPI. It allows 90 setup frames before timing. Drawable size is read before and after the runs. No image readback or screenshot occurs in a timed section. The process timeout is 270 seconds per invocation.

`trace.json` records elapsed microseconds between process-frame callbacks and the corresponding simulation end ticks. The first interval starts after setup. The final callback that drains the last submitted frame is reported separately as `drain_us`. Save, reopen, reset and scrubbing stay outside those intervals. The ghost recording and chase have separate timing rows. These are application frame intervals, with the desktop compositor and display scanout outside the measurement.

`summary.json` is written only after successful process exit, ordered markers, clean engine and console logs, the rendered shutdown barrier where applicable and independent file checks. It records the input hashes, nearest-rank P50/P95/P99, maximum, mean frame rate, intervals strictly over 8.33, 16.67, 100 and 250 ms, simulation drops, audio skips and rejected buffers. A functional pass can still include stalls or audio skips. Review those counters separately before making performance claims.

## Headless evidence

The expanded 090-B candidate used host `96a38a0ac4c44e77`, virtual firmware `852049740fafd835` and Estuary `6128d1ecdcc2e5f5`. Both commands passed with Godot 4.8 stable.

| Observation | Harbour | Quay reference | Ghost chase |
| --- | ---: | ---: | ---: |
| Simulated milliseconds | 171,500 | 18,000 | 15,000 |
| Distance, m | 3,833.108 | 296.283 | 230.648 |
| Journal commands | 30,083 | 3,129 | 2,605 |
| Retained DVR samples | 21,083 | 3,130 | 2,606 |
| Evicted samples | 9,001 | 0 | 0 |
| Contacts and simulation drops | 0 | 0 | 0 |

The 5,060,008-byte Harbour clip had 1,511 control changes, a maximum gap of 7 ms and SHA-256 prefix `e62e61cccdf0f2eb`. The chase had 2,219 in-frustum frames out of 2,475 and a peak visible gap of 6.034 m. A separate development check fed uneven synthetic intervals up to 280.5 ms. Both endpoints matched the fixed-schedule runs and the maximum saved gap was 20 ms. These results establish headless behavior only. The rendered 1.0.0 measurements are below.

## Rendered 1.0.0 evidence

The clean 1.0.0 Windows build ran both rendered commands on 26 December 2026. Each run used 1920 × 1080, High, VSync off, a 165 FPS cap and muted WASAPI, with host `b657b582503616af`, virtual firmware `9d0dfd22ec2c9821` and Estuary `6128d1ecdcc2e5f5`.

| Observation | Harbour | Quay reference | Ghost chase |
| --- | ---: | ---: | ---: |
| Simulated milliseconds | 171,500 | 18,000 | 15,000 |
| Distance, m | 3,833.108 | 296.283 | 230.648 |
| Timed frames | 28,298 | 2,971 | 2,476 |
| Mean frame rate | 164.997 | 165.052 | 165.055 |
| P50 interval, ms | 6.059 | 6.059 | 6.059 |
| P95 interval, ms | 6.228 | 6.320 | 6.606 |
| P99 interval, ms | 7.337 | 6.916 | 7.137 |
| Maximum interval, ms | 9.940 | 7.431 | 9.599 |
| Intervals over 8.33 ms | 7 | 0 | 1 |
| Intervals over 16.67 ms | 0 | 0 | 0 |
| Contacts, simulation drops, audio skips, rejected buffers | 0 | 0 | 0 |
| Journal commands | 30,046 | 3,128 | 2,610 |
| Retained DVR samples | 21,060 | 3,129 | 2,611 |
| Evicted samples | 8,987 | 0 | 0 |

Both runs printed `Live recording PASS`. The 5,054,488-byte Harbour clip had 1,511 control changes, a maximum gap of 10 ms and SHA-256 prefix `027e3918e7846815`. The 751,048-byte Quay clip had 186 control changes, a maximum gap of 8 ms and SHA-256 prefix `541c4bcae0438344`. The ghost was in the camera frustum for 2,101 of 2,476 chase frames, with a peak visible gap of 6.074 m. The Harbour run kept its rolling two-minute window across the full 171.5-second flight with no simulation drops or WASAPI skips. These are application frame intervals on one PC; the desktop compositor, display scanout and physical input latency are outside the measurement.
