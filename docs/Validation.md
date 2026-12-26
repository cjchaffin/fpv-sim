# Five-inch firmware replay

On 26 December 2026 UTC, three virtual aircraft flew the same scripted sticks through the Godot input interlock, KilnCore's 1 ms scheduler, Betaflight, the four motor drives and ground contacts. The heavier builds needed more throttle and took longer to stop descending. The larger pack sagged less under load. These tests exercise modeled behavior. CJ's aircraft, radio latency and flight recordings remain unmeasured.

## Results from the host

The [recorded input file](../tests/flight/sticks.csv) contains two synthetic traces in normalized roll, pitch, yaw and throttle. Each begins with 300 ms centred and disarmed, followed by 100 ms at armed idle. Each run uses a fresh virtual HD controller, default Actual rates, an unobstructed flat pad, a full pack and still air. All changes go through the [editable catalog](Catalog.md).

| Metric | 670 g stock | 720 g with point ballast | 710 g with larger pack |
|---|---:|---:|---:|
| Hover, interpolated stick | 25.37% | 26.46% | 26.22% |
| Vertical drift on rounded hover check | +0.005 m/s | +0.075 m/s | +0.046 m/s |
| Forward speed at chop | 9.311 m/s | 9.222 m/s | 9.201 m/s |
| Vertical speed at chop | −1.393 m/s | −2.269 m/s | −2.047 m/s |
| Forward coast in 800 ms | 7.176 m | 7.120 m | 7.097 m |
| Height lost in 800 ms | 3.497 m | 4.145 m | 3.983 m |
| Catch to first nonnegative vertical speed | 213 ms | 245 ms | 233 ms |
| Height lost from chop through arrest | 4.425 m | 5.292 m | 5.061 m |
| Punch voltage drop | 1.783 V | 1.792 V | 1.489 V |
| Mean net vertical acceleration during punch | 35.13 m/s² | 33.27 m/s² | 34.56 m/s² |
| Roll reversal to rate zero | 27 ms | 27 ms | 28 ms |

The 50 g diagnostic weight is located at the centre of mass. Inertia, propellers, drag, pack and tune remain unchanged. The 1550 mAh option adds 40 g, changes the pack dimensions and location, and reduces estimated pack resistance from 24 to 19.5 mΩ. The expected signs are higher hover demand and slower recovery for added mass, little change in reversal with point ballast, and less voltage drop for the larger battery.

The hover fixture starts 20 m above the ground, arrests the initial drop with 320 ms of 44% throttle and holds each of seven candidate commands for five seconds. The last second's vertical displacement gives a zero crossing by linear interpolation. A separate flight checks that result rounded to 0.1 percentage point. This is an approximate early-pack hover. Firmware throttle here includes its receiver and idle conventions. The independent controller in [Flight.md](Flight.md) scales idle separately.

The coast flight accelerates forward, levels, drops to minimum armed throttle for 800 ms and catches at 70%. The power flight independently steps from 25.5% to 82% for 250 ms. Voltage drop and net acceleration use the start and end of that punch. Reversal changes roll from +85% to −85% with 35% throttle. Timing resolves whole milliseconds. Reversal differences near one tick carry little weight.

## Why the heavier craft coasted a shorter distance

The shared launch sticks yielded different entry speeds. A second experiment isolates the speed effect. [bf_loop.cpp](../tests/flight/bf_loop.cpp) takes the exact catalog fields exported by the headless runner. Its controlled mode holds the virtual sensors level for 350 ms at 25.4% throttle after arming. It then sets the same initial state for all aircraft at 20 m, 18 m/s forward, zero vertical speed, level attitude, zero angular rates, a full pack, 25 °C motors and 10,799 RPM. The virtual controller stays active throughout the chop and catch. This artificial test stand bypasses the game launch and input interlock.

| Controlled entry | Coast in 800 ms | Drop in 800 ms | Catch | Total drop |
|---|---:|---:|---:|---:|
| Stock | 13.527 m | 2.373 m | 178 ms | 3.003 m |
| Point ballast | 13.583 m | 2.418 m | 193 ms | 3.106 m |
| Larger pack | 13.555 m | 2.411 m | 187 ms | 3.080 m |

With matching speed and rotor state, point ballast extended the coast by 5.6 cm. The same drag force removes less speed per second from a heavier aircraft. The extra mass also reduced the acceleration available to recover. The larger pack changed both drag and electrical performance. This illustrates why a pilot comparison should record the entry conditions alongside the sticks.

## Simulated frame schedules

The [headless runner](../tests/flight/replay.gd) uses fractional frame intervals at 30, 60, 120 and 144 Hz. In exact mode, it splits a frame when a stick transition falls inside it. Across all three builds, all 216 segment endpoints matched the 1 kHz reference, including position, quaternion, rates, RPM, voltage and charge. Zero scheduled ticks were dropped in 27 processes covering 229,500 replay ticks. A separate deliberate 175 ms hitch advanced 100 ticks and reported 75 drops. The longest reset in the recorded run took 89.736 ms.

Sampling only once at the start of each frame changes when the input reaches the quad. The table shows the largest **final position difference** over the three builds compared with exact inputs. The alignment of individual stick changes with the frame boundary matters. The 60 and 120 Hz schedules happened to place several transitions on the same millisecond.

| Simulated schedule | 5.5 s coast flight | 3 s power flight |
|---|---:|---:|
| 30 Hz | 0.484 m | 0.683 m |
| 60 Hz | 0.645 m | 0.083 m |
| 120 Hz | 0.645 m | 0.083 m |
| 144 Hz | 0.076 m | 0.148 m |

Each schedule starts a fresh process to separate frame grouping from the firmware's persistent virtual clock. A same-process reset cleared the exposed pose, speed, RPM, pack, contacts, elapsed time and counters. Repeating the coast after a power flight still changed the endpoint by 0.120 m stock, 0.025 m with ballast and 0.083 m with the larger pack. Earlier firmware also shifted receiver timing by up to 3 ms. The tested bridge aligns that receiver phase. Residual variation remains a limitation for deterministic replays. These schedules do not measure achieved GPU frame times, external radio sample timing or screen latency.

## Reproduction

The recorded pair was kiln.dll SHA-256 prefix 1EF7A3A4E8F84125 with bf_flight.dll 8402AC92003AAB3D, Betaflight 2025.12.0 beta / SimITL / libfpv 1.13.3. Godot 4.8 stable Win64 console, MSVC 19.44 x64. Use a matched pair of host and controller binaries and its matching import library. Older builds import firmware by ordinal. Replacing one DLL alone after an export order change caused a reproducible startup crash during development.

From an x64 Visual Studio developer prompt, set FPV to the repository, GODOT to the Godot console executable, BIN to a directory with the matching DLLs and BF_LIB to the matching bf_flight.lib. Change to a local scratch subdirectory under the active session work directory. Choose a new replay output subdirectory each run.

```bat
set TEMP=%CD%
set TMP=%CD%
cl /std:c++17 /O2 /MT /W4 /WX /EHsc /utf-8 /permissive- "%FPV%\tests\flight\bf_loop.cpp" "%BF_LIB%"
python -B "%FPV%\tests\flight\replay.py" --godot "%GODOT%" --bin "%BIN%" --scratch "%CD%\replay-01" --native "%CD%\bf_loop.exe"
```

The [orchestrator](../tests/flight/replay.py) stages an isolated project, redirects runtime data and temporary files, checks every logged reference stick and tick, verifies all exact snapshots, and retains per-run logs, samples.csv and results.json under scratch. Omitting the native argument skips the controlled-speed test. No listener, real controller or physical flight device is used.
