# Five-inch handling checks

**0.4.0 development build, 26 December 2026 UTC.** The stock model caught a descent 213 ms after the throttle came back. Adding 50 g at the center of mass delayed that catch by 31 ms and cost another 0.86 m of altitude on the same sticks. The larger battery cut modeled voltage sag by 0.30 V but added 40 g, and the catch took 20 ms longer than stock.

These are simulated responses to synthetic stick traces. Mass distribution, drag, motor response, propeller behavior and battery resistance include estimates. CJ has yet to confirm the handling, radio timing and camera response against a flown aircraft. The repeatability checks below establish what the model did under the specified conditions. They cannot establish real-world flight accuracy.

## Current host results

The [input file](../tests/flight/sticks.csv) contains two traces in normalized roll, pitch, yaw and throttle. Each begins with 300 ms centered and disarmed, followed by 100 ms at armed idle. Each process uses a fresh virtual HD controller, default Actual rates, an unobstructed flat pad, a full pack and still air. The Godot test passes sticks through the input interlock, KilnCore's 1 ms scheduler, Betaflight, the four motor drives and ground contacts. All build changes go through the [editable catalog](Catalog.md).

| Metric | 670 g stock | 720 g with point ballast | 710 g with larger pack |
|---|---:|---:|---:|
| Hover, interpolated stick | 25.37% | 26.46% | 26.22% |
| Vertical drift on rounded hover check | +0.004 m/s | +0.075 m/s | +0.046 m/s |
| Forward speed at chop | 9.296 m/s | 9.198 m/s | 9.206 m/s |
| Vertical speed at chop | −1.382 m/s | −2.251 m/s | −2.051 m/s |
| Forward coast in 800 ms | 7.164 m | 7.102 m | 7.101 m |
| Height lost in 800 ms | 3.490 m | 4.132 m | 3.986 m |
| Catch to first nonnegative vertical speed | 213 ms | 244 ms | 233 ms |
| Height lost from chop through arrest | 4.417 m | 5.276 m | 5.064 m |
| Punch voltage drop | 1.784 V | 1.789 V | 1.488 V |
| Mean net vertical acceleration during punch | 35.13 m/s² | 33.27 m/s² | 34.57 m/s² |
| Roll reversal to rate zero | 27 ms | 27 ms | 28 ms |

The 50 g diagnostic weight is located at the center of mass. Inertia, propellers, drag, pack and tune remain unchanged. The generic 6S 1550 mAh option replaces the generic 6S 1300 mAh pack. It adds 40 g, changes the pack dimensions and location, and reduces estimated pack resistance from 24 to 19.5 mΩ. All three cases use identical sticks.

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

## Controller step response

The separate native [firmware loop](../tests/flight/bf_loop.cpp) uses the C++ model defaults, a fresh analog layout and level initial conditions. Its mass is 670 g. Its inertia and center of mass differ from the workbench presets. Each axis receives full positive stick for 350 ms, full negative stick for 350 ms, then centered stick. Rise time measures the first tick above half the requested rate. Tracking error uses the final 160 ms of each full-stick interval.

| Axis | Requested rate | Half-rate time | Peak magnitude | RMS tracking error |
|---|---:|---:|---:|---:|
| Roll | 700°/s | 24 ms | 716.0°/s | 1.36°/s |
| Pitch | 700°/s | 26 ms | 731.2°/s | 2.96°/s |
| Yaw | 560°/s | 21 ms | 636.1°/s | 11.68°/s |

Yaw showed the largest overshoot, about 14%. The largest rate on an uncommanded axis was 4.19°/s across the three tests. A separate 30 s combined-axis trace remained armed, with 10.81°/s RMS tracking error, 20.83 V minimum modeled voltage and 158.2 mAh used. These times start at the simulated stick command and exclude hardware and screen latency.

## Simulated frame schedules

The [headless runner](../tests/flight/replay.gd) uses four regular schedules and one irregular schedule. The irregular one repeats 3, 7, 17, 5, 33, 13, 15, 41, 11, 54, 4 and 9 ms, clipping the last frame to the trace duration. Each process starts with a new controller directory. Each build has one reference process at 1 kHz, then two separate processes per schedule.

**Exact input timing.** Split each frame at the scripted stick changes. All 10,476 frame ends and all 270 segment ends matched the corresponding 1 kHz reference states across the three builds. The checks cover position, velocity, attitude, rates, motor command, RPM, voltage, current, charge, arm state and counters. All 280,500 scheduled ticks across 33 processes ran without drops. A separate deliberate 175 ms hitch advanced 100 ticks and reported 75 drops.

**One sample per frame.** Hold the frame-start stick values until the next frame. The table shows the largest final position difference over the three builds compared with the exact input schedule.

This test isolates the effect of holding a command. In live play [Main.gd](../game/Main.gd) polls the controls and advances the just-elapsed frame with that sample. The [fixture](../tests/flight/replay.gd) projects its sample forward for the scheduled frame. Their phases can differ by a frame, about 33 ms at 30 Hz. A simulated reversal time measures the model's response once the command arrives. Input-to-display latency needs a separate device test.

| Simulated schedule | 5.5 s coast flight | 3 s power flight |
|---|---:|---:|
| 30 Hz | 0.491 m | 0.683 m |
| 60 Hz | 0.654 m | 0.084 m |
| 120 Hz | 0.654 m | 0.084 m |
| 144 Hz | 0.069 m | 0.146 m |
| Irregular, 3–54 ms | 3.425 m | 0.186 m |

The irregular schedule exposed a sensitivity to when the pilot's command reaches the model. The intended 235 ms pitch-forward pulse lasted 248 ms, while the opposing 235 ms pulse lasted 212 ms. The stock quad finished 2.879 m farther forward and 1.855 m lower, with about 6.5° nose down. The 60 and 120 Hz schedules placed every change on the same simulation tick for these traces. A faster frame rate alone does not guarantee a smaller endpoint error for a particular sequence.

To isolate input timing, [Python](../tests/flight/replay.py) independently calculated the first frame boundary available for each input and wrote the resulting durations to new traces. Replaying those commands at 1 kHz reproduced **all 10,476 held-input frame states** over another 127,500 ticks. Timing alone explains the observed differences within this test. The irregular pattern is a stress case. No real device, achieved GPU frame rate or end-to-end display latency was measured.

The runner logs each segment's first accepted tick and stick values. Extending the irregular pitch command by 1 ms in a disposable test file produced identical sampled motion in that trial. The direct input check caught the timing change. A separate injected voltage mismatch failed the frame comparison at 33 ms.

**Warm resets.** Each reference process repeated both traces with resets between flights. Both repeated flights matched their first runs at every one of 25,500 additional ticks before text conversion. Final position error was zero for all six repeats.

**Repeatability.** Two full runs, before and after adding the direct input check, produced byte-identical data in all 18 exact frame logs and three reference stick logs. The slowest reset of the controller and craft took 155.153 ms in the earlier pass and 135.984 ms in the final pass. Reset duration varies with host load.

## 0.4.1 release check

The Windows export used host SHA-256 prefix `30844C02EF82F50C`, firmware `20DB87CB98A01B54` and parts data `64A8126E53FE25A4`. Repeating the 33 processes with the exported modules passed 280,500 scheduled ticks, 10,476 exact and 10,476 held-input frame states, plus 25,500 warm reset ticks. The longest reset in this run was 109.591 ms. The same stick input yielded 213 ms to arrest the stock descent, 244 ms with point ballast and 233 ms with the larger pack.

The expanded CSV export includes the three virtual controller setpoints and mechanical RPM at all four motors. The [comparison procedure](Trace-Comparison.md) defines the clock offset, independent evaluation window and handling of missing samples. Sixteen unit tests and two simulator windows spanning 1,052 timestamp pairs exercised the code, including a deliberately delayed signal and a voltage offset. No physical Blackbox recording was used.

## Historical comparison

The earlier 0.3.0 development reference used host SHA-256 prefix `B1B72D4033D270F4` and controller `3D5DDD4F61765777`. Its stock coast was 7.176 m, height lost through arrest was 4.425 m and arrest time was 213 ms. The 50 g ballast case arrested in 245 ms. Its four regular schedules matched all 216 exact segment endpoints in 27 processes. The local 0.3.0 release manifest lists a different pair, `B58CFEB670BE3D3E` and `D957ADEE02CA828D`. The measurements above for 0.4.0 use the development binaries identified under [Reproduction](#reproduction).

Before the [firmware reset fixes](Firmware-Proof.md), receiver timing shifted by up to 3 ms between runs. After receiver alignment, the coast following a power flight still finished 0.120 m away on stock, 0.025 m with ballast and 0.083 m with the larger pack. A low-throttle PID attenuation flag persisted across virtual reboots. The current warm reset test guards against a recurrence on both traces.

## Flight envelope across the catalog

The [fixture exporter](../tests/flight/envelope.gd) evaluated the real workbench calculations for three frames, four motors, six propellers, four packs and three ESCs. That gives 864 combinations. Each ran with three equipment selections, for **2,592 distinct builds**. Standard uses the remaining defaults. Light uses the analog camera and link, F4, nano receiver and no guards. Loaded adds the full action camera, long antenna, GNSS, heavy guards and 100 g of ideal ballast.

The [native test](../tests/flight/envelope.cpp) feeds those physical fields to the model at 1 kHz. It checks the independent rate controller, drive model and host collision solver. It runs separate fixtures for hover, a throttle step, recovery from a spin, landing and rotor contact. These are deterministic simulations, without a firmware process or real sensors. All 2,592 builds and the [2,242 native flight checks](../tests/flight/flight_tests.cpp) passed again on the 0.4.0 source.

| Metric across all 2,592 builds | Observed range |
| --- | ---: |
| Mass | 521.0–1,020.2 g |
| Independent Acro hover command | 16.62–36.14% |
| Primed hover speed | 9,559–15,770 RPM |
| Vertical speed after one second at estimated hover | −0.000895 to +0.006529 m/s |
| Net climb speed after a 200 ms full step from hover | 5.175–13.992 m/s |
| Peak instantaneous resistive drop | 1.948–5.025 V |
| Rebound 300 ms after the cut, relative to the last powered tick | 1.607–3.202 V |
| Charge drawn in 200 ms at full throttle plus 300 ms at minimum armed throttle | 5.523–9.447 mAh |
| Last millisecond above 10°/s after the spin upset | 166–644 ms |
| Angular speed 1.2 s after the upset | 0.305–1.047°/s |
| RPM removed by a 4 m/s edge strike | 99.50–100% |
| Restrained recovery to 90% RPM after edge release | 51–71 ms |

The punch begins on a full pack at 25 °C. At every loaded tick, the solver's terminal voltage plus the resistive drop matched the available voltage after polarization to within 0.1 µV. This is a numerical consistency check. Peak pack current reached 123–245 A across the fixtures. These short modeled transients depend on estimated resistances and drive limits. They provide no battery safety rating or calibration against hardware.

The spin starts with body rates of +450, +900 and −750°/s about X, Y and Z. The sticks request zero rates and hover throttle. The acceptance criterion is a stable rate arrest, with no requirement to level the craft. The floor test releases an unpowered model from a 0.38 m center height. The initial impacts ranged from 2.420 to 2.464 m/s. At one second every build was below 7 mm/s and 3.88°/s. Small ground-contact oscillations remain.

A second floor test took every eleventh fixture, starting with the first, for 236 profiles. It gave each craft a 12 m/s initial downward velocity from the same height. The original 15 µm separation after contact exceeded the 4.90 µm a stationary body drops in one gravity step. The host now uses 1 µm for upward supports with normal Y above 0.82 and normal speed below 0.85 m/s. It retains 15 µm for harder or steeper contacts. Peak initial impact speeds stayed within 12.109–12.164 m/s. Over the 236,000 samples from seconds two to three, RMS speed fell from 8.704 to 2.552 mm/s, and the largest measured rotation rate from 15.79 to 3.88°/s.

The vertical panel hits only the front-right rotor. Each fixture runs both prop directions, giving 5,184 contacts. The other three rotors retained exactly their pre-contact RPM at the instant of collision. Recovery then holds the frame still in free air with unchanged drive commands. That isolates motor spool time from controller compensation and any further collisions. The [model notes](Flight.md) describe the shared friction budget and the limits of the blade approximation.

### Earlier route checks after the propeller changes

The improved ground support changed the launch slightly. The previous dive came inside the 0.64 m clearance check at tick 13,916. A 3% right yaw command from 400 through 499 ms brought the exit back toward the center of the opening. The [updated stick sequence](../game/lines/CoolingDive.gd) passed a separate 1.20 m swept-radius check on every tick from one second onward.

The stock aircraft flew both scripted lines from both starting orders with host SHA-256 prefix `DA807F66C1C45C86` and controller `4113CCDA4C46E277`. Northbank seed 198604 contained 415,128 collision triangles. All 203 probes, 11 pads and 388 curved route segments passed. The cooling dive peaked at 134.377 m, reached 31.252 m/s downward and cleared the floor at a minimum center height of 4.106 m after the dive began. The turbine line peaked at 15.436 m. Repeated positions matched at every tick and under simulated 30, 60, 120, 144 Hz and irregular schedules. These headless runs verify the simulation timing and routes. Measuring real display latency requires a separate test.

## Confirming handling on the next build

1. Run the automated checks below with the new matched binaries and a fresh scratch folder. Save their hashes, the input and catalog hashes, and the result summary. Compare hover, entry speed, height loss, sag and arrest time with this page before attributing a change to a tune.
2. In the simulator, start with a disposable stock K5 and two independent copies. Set one copy to **50 g at CG**. On the other, change only the generic pack from **6S · 1300 mAh** to **6S · 1550 mAh**. Keep the same firmware rates, wind off, camera tilt, field of view, input and latency settings. Reset to a full pack before each pass.
3. In open space, compare the amount of throttle needed for level flight, the drop and catch after a short cut, and the stop after a roll reversal. Repeat the same route in a different build order. Record the entry speed and vertical motion, build order, stick timing and any frame hitches alongside pilot impressions. A difference in entry speed can reverse the apparent coast result.
4. Track pilot feedback separately from the scripted checks. If a real-flight recording with matching equipment and rates becomes available, align the stick and gyro timestamps and compare delays and overshoot before changing physical parameters.

## Reproduction

The 0.4.0 development measurements used the following SHA-256 prefixes on Win64 with Godot 4.8 stable, MSVC 19.44 x64 and Betaflight 2025.12.0 beta / SimITL / libfpv 1.13.3.

| File | SHA-256 prefix |
|---|---|
| `kiln.dll` | `86198FCB1374E349` |
| `bf_flight.dll` | `20DB87CB98A01B54` |
| `bf_flight.lib` | `45479E0488CA9DD9` |
| `Catalog.gd` | `0E1209B609A6971A` |
| `PartsData.gd` | `854DC343DCFD47C5` |
| `sticks.csv` | `8F9DB3A82A5B46AC` |

Use a matched pair of host and controller binaries and the corresponding import library. Older builds import firmware by ordinal. Replacing one DLL alone after an export order change caused a reproducible startup crash during development.

From an x64 Visual Studio developer prompt, set FPV to the repository, GODOT to the Godot console executable, BIN to a directory with the matching DLLs and BF_LIB to the matching bf_flight.lib. Change to a local scratch subdirectory under the active session work directory. Choose new replay and axis output subdirectories each run.

```bat
set TEMP=%CD%
set TMP=%CD%
cl /std:c++17 /O2 /MT /W4 /WX /EHsc /utf-8 /permissive- "%FPV%\tests\flight\bf_loop.cpp" "%BF_LIB%"
python -B "%FPV%\tests\flight\replay.py" --godot "%GODOT%" --bin "%BIN%" --scratch "%CD%\replay-01" --native "%CD%\bf_loop.exe"
"%CD%\replay-01\bin\bf_loop.exe" "%CD%\axis-01"
```

The [orchestrator](../tests/flight/replay.py) stages an isolated project, redirects runtime data and temporary files, checks every logged reference stick and tick, and verifies all exact and held-input frame states. It retains per-run logs, `samples.csv`, `frames.ndjson`, reconstructed `held-*.csv` traces and `results.json` under scratch. A complete run should show 10,476 matches per input mode, 25,500 warm matches and 33 processes totaling 280,500 scheduled ticks. The last command runs the separate rate and combined-axis checks with a new controller directory. No listener, real controller or physical flight device is used.

To run the catalog envelope separately, use a new scratch directory and the same x64 developer prompt variables. Run the setup below from scratch. `GODOT` points to the portable Win64 Godot 4.8 console executable. This test does not require the native extension or controller DLL.

```bat
set TEMP=%CD%
set TMP=%CD%
mkdir catalog
mkdir profile
set APPDATA=%CD%\profile
set LOCALAPPDATA=%CD%\profile
copy "%FPV%\game\catalog\Catalog.gd" catalog
copy "%FPV%\game\catalog\PartsData.gd" catalog
>project.godot echo config_version=5
"%GODOT%" --headless --path "%CD%" --log-file "%CD%\fixtures.log" --quit-after 2 --script "%FPV%\tests\flight\envelope.gd" -- "%CD%\fixtures.txt"
cl /std:c++17 /O2 /MT /W4 /WX /EHsc /utf-8 /permissive- /I"%FPV%\src" "%FPV%\tests\flight\envelope.cpp"
envelope.exe fixtures.txt
cl /std:c++17 /O2 /MT /W4 /WX /EHsc /utf-8 /permissive- "%FPV%\tests\flight\flight_tests.cpp"
flight_tests.exe
```
