# Kiln FPV 0.5.0 · controller and aircraft checks

[Local Windows game](../outputs/Play/0.5.0/Kiln.exe) · [Flight card](../outputs/Play/0.5.0/Flight%20card.txt) · [Checksums](../outputs/Play/0.5.0/Checksums.sha256) · [Controller guide](Controller.md) · [Aircraft matching](Aircraft-Matching.md)

Start with **Controller → Presets & CLI → Cinematic → Apply to copy**. Assign Angle to Mid under **Modes**, save, then try keys **7** and **8** in flight. See [Setup](../outputs/Previews/0.5.0/setup.png), [Modes](../outputs/Previews/0.5.0/modes.png), [OSD](../outputs/Previews/0.5.0/osd-live.png) and [disarmed tuning](../outputs/Previews/0.5.0/stick-menu.png) on the development machine.

## What changed

The controller now has nine tested areas, including the disarmed menu in goggles. Each aircraft can keep separate model inputs, controller settings, motor limits and virtual switch assignments. Kiln Acro still has its own rate settings. The official companion App remains optional. Use only the local simulation link.

At zero charge, an early development host stopped the motor model while the input gate and firmware kept requesting drive. The revised host disarms before processing another input, including within a long render frame. In all 18 tested mode, cap and input-delay combinations, drive and arm cleared on the next 1 ms tick. Assist flags cleared within 4 ms. The flight prompt now explains how to reset. See the [depletion and switch results](Flight-Modes.md).

The stock aircraft took 179 ms to arrest a controlled descent in a synthetic test. Changing only its mass from 670 g to 750 g increased that to 203 ms. Starting the stock aircraft at 50% charge increased it to 210 ms. [The experiment](Matched-Flights.md) specifies the controls and pack model. **Real flight matching remains open.** These are simulation results. The inputs do not include a pilot’s measured transmitter response, real equipment latency or recorded maneuvers.

## Windows candidate B

The independent [flight audit](Controller-Flights.md) identifies the pack, libraries and the previous build. The release audit checked 134 inputs, 30 staged outputs, 241 packed resources, 25 notices, 412 App members and 16 native firmware calls. The installed folder passed all 31 checksum entries. The game pack SHA-256 starts with `abcc98d0900062d2`. Earlier Windows packages were retained.

- The aircraft and controller test ran at 1920 × 1080 and 1440 × 1080, then in headless mode. Each run passed 91 checks followed by seven after restart. The separate CLI and OSD tests passed 41 write and 65 read checks. A copied tune requested 760°/s. The source still requested 710°/s.
- Twelve [isolated fixtures](Panel-Tests.md) passed 362,428 assertions. The two-receiver simulation passed 390 checks, including center noise, interrupted calibration, stale input, arming and recovery. The older profile fixture passed 391 checks. Both OSD banks and the original aircraft files survived.
- The packaged firmware passed 479 native checks over 52,674 ticks. The loopback client saved settings and reopened 910°/s plus both video layouts in a fresh process. The headless companion host returned 409 identical web resources. An older static test expected a different script policy. It now checks the exact existing Vue runtime exception and four additional restrictions. No host behavior changed. The browser interface was not operated in these tests.
- The package passed 245 rendered and 224 headless location checks, three restart checks in each mode, 142 flight checks, 22 video checks and 69,096 latency lab checks per run. Thirty-four refused automated starts and one valid run preserved 175 synthetic files. Launching a second game on a locked test profile showed the warning. Three files and their modification times survived.
- All 44 transitions from a limited, assisted pilot aircraft to a stock demo and back preserved the tune, switch, pack, and delay settings. Rare changes in the raw rotation target after a warm reset were below normal floating-point range. Motor and pose traces matched. See the [route comparison](Controller-Flights.md).

## Matched route baseline

Core i5-13600K, RTX 4070 Ti, Windows Vulkan, 1920 × 1080 High, cap 165, WASAPI. Each map was started in a separate process with a fresh test profile. Start time is the observed process-to-benchmark interval. Memory is the largest sampled working set and private byte count for that process. The [survey](Survey.md) sampled at a nominal 50 ms. The longest observed sample gap was 170 ms. Brief memory spikes may be missed.

Frame columns in milliseconds pool the warmed intervals across all routes on that map. The p95 and p99 columns use nearest rank. Timing covers flight after the warmup. It excludes map changes, captures and loading.

| Area | Start s | Working set MiB | Private MiB | Intervals | Median | p95 | p99 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Northbank | 6.388 | 1747.6 | 2963.9 | 8,449 | 6.060 | 6.082 | 6.185 | 6.662 |
| Tideway | 5.583 | 1616.5 | 2576.7 | 6,766 | 6.060 | 6.083 | 6.178 | 6.528 |
| Mesa | 4.764 | 1439.0 | 2398.8 | 6,122 | 6.060 | 6.084 | 6.208 | 6.885 |
| Meridian | 5.161 | 1596.6 | 2560.0 | 5,248 | 6.060 | 6.087 | 6.207 | 7.815 |
| Violet | 4.647 | 1454.8 | 2400.0 | 5,974 | 6.060 | 6.085 | 6.177 | 6.537 |

All eleven routes reported 165.0 fps. None of the 32,559 sampled intervals exceeded 8.33 ms. There were zero dropped steps, clamps, impacts and sampled audio skips. In a separate keyboard drive the aircraft reset in 42.932 ms. The two steady audio windows had zero skips. A synchronous reset screenshot was followed by 157 skipped audio buffers. Capturing to disk can interrupt audio even when the warmed route measurements are clean.

## Repeat locally

From the project root, use the external work folder from [Building](Building.md) and a new tag per run. The two controller commands share only their disposable user folder. The second refuses to run without the first run’s receipt.

```powershell
$exe = (Resolve-Path 'outputs/Play/0.5.0/Kiln.exe').Path
python -B tools/run.py $work ctl-write --exe $exe --clean-path --size 1920x1080 --user ctl-qa -- --test-controller
python -B tools/run.py $work ctl-read --exe $exe --clean-path --headless --user ctl-qa -- --test-controller --restore-controller
python -B tests/flight/panels.py $work
python -B tests/radio/integration.py $work
python -B tests/profiles/upgrade.py $work
python -B tools/survey.py run $work ctl-routes --exe $exe
```
