# Kiln FPV 0.7.0 · Workbench

[Windows game](../outputs/Play/0.7.0/Kiln.exe) · [Pilot card](../outputs/Play/0.7.0/Flight%20card.txt) · [Checksums](../outputs/Play/0.7.0/Checksums.sha256) · [Screenshots](../outputs/Previews/0.7.0/)

From Free flight press **B**, select **Frame** and press **P**. Preview **Dash X 212**. On the factory K5 the change also selects the 20 mm F7 mini controller, 52 A mini ESC and 5.0 × 3.8 three-blade props. Press **Tab** to compare and **Ctrl+D** to apply to a copy. Press **C** to compare the two aircraft.

## What changes in flight

The [Workbench](Workbench.md) has 68 options across 16 slots. The 21 [added components](Component-Expansion.md) are simulator estimates. Kiln uses the selected mass distribution, wheelbase, propulsion, cell count, resistance, load and video chain. It can remember two [video kits](Video-Kits.md) and each lens's view on each aircraft. Component delay requires **Use parts** in the Latency lab.

The factory K5, all 47 prior choices and 2,592 legacy combinations retained their original specifications. The new hull supports 5.2-inch props on a braced or extended frame. A settled aircraft waits on a level pad without creeping. Wind, a disturbed support or the first arm request ends the hold. After a reset the firmware takes a moment to update the voltage display. Kiln waits 125 simulated milliseconds before showing it.

| Test | Evidence |
| --- | --- |
| [Native envelope](Component-Envelope.md) | 18,630 compatible builds climbed at full power. The 14,445 rejected combinations stayed out of the maneuver matrix. |
| [4S margin](Component-Envelope.md) | 250 of 3,654 4S combinations produced less than their weight after 500 ms at 50% drive. The Workbench flags low motor limits. |
| [Held launch](Pad-Review.md) | Four builds × 27 launch points. Both controllers lifted all four builds on Northbank after a minute. The battery clock stayed live. |
| [Panel tests](../tests/flight/panels.py) | 15 fixtures and 580,010 assertions. These included 56 synthetic catalog flights, 2,137 paired edits and 2,496 video switches. |
| [Menus](../tests/pilot/check.py) | 83,084 checks. Every part was selected across four window shapes. |
| [Older saves](Parts-Upgrade.md) | Two full 32-aircraft hangars from the 0.5 and 0.6 writers. An unchanged save preserved the primary and backup. All 96 synthetic controller markers survived. |
| Recovery and radio | 223 recovery checks and 390 synthetic radio checks. An obstructed layout write now reopens the original controller. A failed final save can leave a temporary staging file. On reopen the committed generations take priority. |

## Package checks

Candidate A exposed a test dependency. The fixture enabled latency by changing a flag directly, then expected choosing the already fitted HD camera to reconfigure the video queue. A no-op part edit leaves the controller alone. Candidate B selects **Use parts** through the Latency lab and retains the 28 ms HD and 8 ms analog assertions. Some video tests stalled on exit after reporting success. Candidate C looks up the active routes without allocating hidden map cameras, prevents extra test frames during shutdown and confirms that the mixer queue has retired. The test reports success after the controller closes. These changes removed unnecessary work. The original stall was intermittent, so the exact cause remains uncertain.

The [parts test](../game/PartsTest.gd) applies the Dash changes to a copy, rejects a failed storage transaction, configures both video kits, switches to 4S and then selects the 5.2-inch two-blade props. Kiln pairs those props with the 235 mm frame. The resulting 606.1 g build reports 16.8 V at rest. Position and attitude hold between seconds 2 and 60. The test arms at idle for 100 ms and commands 70% throttle for 400 ms. It gains 1.607 m and reaches 8.86 m/s vertically in still air. The original controller file retains its SHA-256.

Use a new temporary work folder outside the checkout and a [built virtual simulator](Building.md). The paired invocations share a deliberately isolated test aircraft. Pick a new pair of tags on each run.

```powershell
$exe = (Resolve-Path 'outputs/Play/0.7.0/Kiln.exe').Path
python -B tools/run.py $work partswrite --exe $exe --clean-path --user partstest --size 1920x1080 --seconds 120 -- --test-parts
python -B tools/run.py $work partsread --exe $exe --clean-path --user partstest --headless --seconds 120 -- --test-parts --restore-parts
```


## Release evidence

The installed copy comes from candidate C. The PCK starts with `0315fbd3656f748a`, the Windows host with `26898d97a942491a` and the virtual controller with `6d6a2959312e55c3` (SHA-256). All 31 checksums matched. Earlier builds remain in separate local folders.

- The stage passed 245 rendered map checks and three on restart, 142 flight checks, 69,116 delay checks, 449 lighting checks plus six on restart, and 79 parts checks plus 24 on restart. Both display shapes passed the 91 controller checks plus seven on restart. All 42 guarded test starts preserved 215 synthetic pilot files.
- Six additional Vulkan video runs used separate disposable profiles, alternating 1920 × 1080 and 1440 × 1080. Each passed all 26 video checks and exited normally in 7.45–7.88 s. The HD feed measured 28 ms and the analog feed 8 ms. Both open the delay lab without allocating map cameras.
- The installed copy passed the flight, controller, parts, restart and delay checks. Keyboard reset took 42.979 ms. The Windows audio test recorded no skips during steady flight or either paused readback.

### Flight survey

The [survey tool](Survey.md) ran the stock K5 on five maps at 1920 × 1080 High with a 165 fps cap and the default skies. This is one machine, an RTX 4070 Ti with a Core i5-13600K. Warm samples exclude launch and the first 650 ms of each flight. They do not measure end-to-end display latency.

| Map | Load (s) | Peak working set (MiB) | Peak private (MiB) | Samples | p99 (ms) | Max (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Northbank | 5.699 | 1,733.3 | 2,968.2 | 8,449 | 6.198 | 6.611 |
| Tideway | 4.879 | 1,600.1 | 2,828.8 | 6,766 | 6.157 | 6.676 |
| Red Mesa | 4.441 | 1,411.6 | 2,380.3 | 6,121 | 6.209 | 7.016 |
| Meridian | 4.957 | 1,537.0 | 2,505.0 | 5,248 | 6.171 | 6.455 |
| Violet | 4.634 | 1,419.8 | 2,381.6 | 5,974 | 6.174 | 6.617 |

Five maps and 11 routes matched the 0.6 ticks and printed positions. All 32,558 warm intervals were at most 7.016 ms, with zero simulation drops, clamped time, impacts or sampled audio skips. At 1920 × 1080 High with the 165 fps cap, Tideway showed the largest increase in peak private memory at 42.5 MiB. Violet took 173 ms longer to load on this run.

All tests used the virtual controller and synthetic controls. There were no physical controller sessions or measurements from a real aircraft.
