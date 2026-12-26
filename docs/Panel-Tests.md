# Controller and aircraft regression checks

Run the [headless suite](../tests/flight/panels.py) from the checkout on Windows. Use Python 3.10 or newer and the absolute local `work` directory from [Building](Building.md). The suite needs the two Godot 4.8 executables in `engine` and a matched, trusted pair of `kiln.dll` and `bf_flight.dll` in `sim-bf/bin`. Finish any native build before starting.

```powershell
python -B tests/flight/panels.py $work
```

List names or repeat `--only` to rerun selected checks. The profile test always starts with a new save, then checks it in a second process.

```powershell
python -B tests/flight/panels.py --list
python -B tests/flight/panels.py $work --only profiles --only sticks --only flight
```

## Reading a run

The first line gives the new `panels-*` directory inside `work`. The runner records the native pair’s SHA-256 digests when required. Compare them with the build under test. The digests identify the copied files and do not establish that a DLL is trusted.

Each fixture gets a minimal project, isolated settings and synthetic data. The runner starts the console engine with a headless display and dummy audio. It copies the required source files directly, without launching the game, running an editor import or baking scenery. The setup test loads the real Studio and Quad scripts. A temporary FontFile resource wraps the bundled font bytes so the mesh labels work without an editor cache.

Look for **PANELS PASS** and the expected fixture count. A subset reports only its own count. A failure returns a nonzero exit code and the other independent fixtures continue. Inspect `<fixture>/check.log` for combined console output and `<fixture>/check-engine.log` for the engine log. The profile fixture uses `save` and `read` in place of `check`. Each process has a 120-second timeout. Keep these generated projects, profiles and logs local.

## Verified coverage

On 26 December 2026 UTC, two complete runs on host `3ba1613c4da2f199` and virtual controller `6d6a2959312e55c3` passed **362,428 checks each** across 12 fixtures in 13 processes. The three-fixture command above passed 270,144 checks in a separate directory.

| Fixture | Checks | Scope |
| --- | ---: | --- |
| [setup](Setup-Preview.md) | 3,772 | Body orientation, model transforms, motor projections and viewport teardown. Requires `model=true`. |
| [gain](Gain-Editor.md) | 561 | Virtual controller gain changes, roll response and reopening the tune. |
| [receiver](Receiver-View.md) | 6,267 | Synthetic channel positions, mapped values, stale input and disconnect. |
| [modes](Modes-View.md) | 17,842 | Virtual switch ranges, invalid assignments, preview and layout. |
| [motors](Motor-View.md) | 54,447 | Mixer arithmetic preview, motor order, rotation and draft controls. |
| [osd](Osd-Editor.md) | 2,399 | HD and analog grid placement, visibility, dragging and overlap with synthetic inputs. |
| [battery](Power-View.md) | 75 | Modeled pack changes and virtual firmware warnings under load. |
| [sticks](Stick-Menu.md) | 518 | Disarmed menu controls, interruption, input release and native save and reopen. |
| [presets](Presets.md) | 280 | Preset rates, independent virtual controllers and profile preservation. |
| [match](Aircraft-Matching.md) | 6,641 | Aircraft matching controls, range checks and panel layout. |
| [profiles](Aircraft-Match.md) | 2,378 | Matching data validation, save, recovery and restart. The two processes passed 2,357 and 21 checks. |
| [flight](Flight-Modes.md) | 267,248 | Motor limits, assisted modes, input gates, depleted battery and reset over 54,300 simulated milliseconds. |

Only **gain**, **battery**, **sticks**, **presets** and **flight** load the extension and virtual firmware. Each must produce a controller image in its own new profile. The stick menu runs with its native checks enabled. The flight fixture recorded 47 resets and a maximum switch response of 2 ms in this run.

## Failure checks and limits

A Godot process can return zero after a script error. The runner also checks console diagnostics and requires one complete success summary with a positive count for each phase. In a disposable copy it rejected 11 deliberately broken fixtures, including an error printed after a success message, a disabled native stick test, a math-only setup run, duplicate and empty reports, and a missing flight script. The unaffected matching view still ran.

If **flight** reports a nonzero motor command or an armed gate after depletion, check which host was copied. The [earlier host](Flight-Modes.md#depletion) failed six checks there. With the revised pair, the test exhausted the pack on tick 6,255. One tick later the drive, motor and arm signals cleared. The assist bits cleared after three ticks.

These checks use scripted controls and local files. They do not exercise a physical controller, real flight data, the Betaflight App link, GPU output or the packaged game’s menu navigation. Verify the integrated screens, profile changes and in-flight results separately against the [0.5 acceptance criteria](Roadmap.md#05--simulated-betaflight-screens).
