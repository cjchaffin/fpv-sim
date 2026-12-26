# Controlled K5 flights for 0.5

**Synthetic flight tests, 26 December 2026 UTC.** With the same virtual Betaflight stick sequence, the stock K5 arrested a descent in **179 ms** after throttle returned. Changing just the flying mass from 670 to 750 g added **24 ms** and **0.162 m** of height loss. Starting the stock aircraft at half charge added **31 ms**. These are measurements of [the solver](../src/flight/Flight.hpp) under fixed conditions. No aircraft log, physical radio, game build or pilot profile was used.

## Controlled changes

The [stock K5 fixture](../tests/flight/contacts.py) contains the assembled center of mass, body moments, drag and powertrain. It uses a 225 mm frame, 1850 KV motors, 5.1 × 4.3 three-blade propellers and a 6S 1300 mAh pack. The test crosses all eight combinations of three [aircraft inputs](Aircraft-Match.md).

- Flying mass is 670 or 750 g. At 750 g each principal body moment scales by 750/670. Geometry, center of mass, rotor inertia and drag stay fixed. This differs from adding ideal point ballast at the center.
- Initial charge is 100% or 50%. Reset restores 1300 or 650 mAh of available charge. Drawn mAh starts at zero in both cases.
- Resistance is 24 or 50 mΩ for the **whole pack and leads**. The [pack model](Pack-Solver.md) adjusts the instantaneous resistance with charge and tracks polarization separately.

The native driver applies these factors directly in double precision. Its two extra drag cases change only the sideways body drag area by ±25%. They are sensitivity tests. No additional drag input is required in the simulator. The [aircraft matching tests](Aircraft-Match.md#save-behavior-and-reproduction) cover the separate menu data and save path.

## Flight results

Each maneuver starts level at 20 m in still air with zero body rates. All ten aircraft start with the **same** stock hover RPM (10,799 per rotor), motor command, duty and thrust history. Priming at each variant’s own hover would give heavier aircraft extra stored rotor energy. The clock advances in 1 ms steps without contacts, radio latency or render timing.

- **Punch** starts stationary. Command full throttle for 200 ms, then zero for 300 ms while armed. Climb is upward speed at 200 ms. Minimum voltage is the lowest loaded pack voltage during the full step.
- **Catch** starts moving right at 18 m/s with zero vertical speed. Cut throttle for 800 ms, then hold 70% for 750 ms. Coast is the lateral distance at the end of the cut. Arrest counts from the throttle change to the first nonnegative vertical speed. Loss includes the cut and recovery to the lowest sampled height.
- **Roll** starts stationary. At 33% throttle, hold +60% roll for 150 ms, −60% for 150 ms, then center for 350 ms. Reversal counts from the stick change to the first nonpositive body roll rate. The stock Betaflight target crossed at 4 ms and the body crossed at 21 ms. The interval between the two was 17 ms. One-tick differences have limited resolution.

### Virtual Betaflight

The optional run feeds pre-step simulated sensors and synthetic sticks to the pinned controller in memory-only HD demo mode. It requests arming after 300 disarmed ticks, allows 120 ticks for arming, then supplies 350 ticks of fixed level hover sensors at 25.4% throttle. The body and pack do not advance during this preconditioning. During flight, the firmware controls all four motor commands. No listener or Configurator session opens.

| Change from stock | Climb m/s | Min V | Coast m | Arrest ms | Loss m | Reversal ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stock | 10.185 | 21.404 | 13.288 | 179 | 3.010 | 21 |
| 750 g | 9.020 | 21.387 | 13.396 | 203 | 3.172 | 22 |
| 50% charge | 8.579 | 18.371 | 13.293 | 210 | 3.147 | 22 |
| 50 mΩ | 8.488 | 16.859 | 13.288 | 196 | 3.060 | 21 |
| 750 g, 50% | 7.554 | 18.362 | 13.401 | 241 | 3.327 | 23 |
| 750 g, 50 mΩ | 7.468 | 16.843 | 13.396 | 223 | 3.234 | 22 |
| 50%, 50 mΩ | 6.863 | 14.268 | 13.293 | 234 | 3.223 | 22 |
| 750 g, 50%, 50 mΩ | 5.993 | 14.262 | 13.401 | 269 | 3.419 | 23 |
| Side drag −25% | 10.185 | 21.404 | 13.527 | 178 | 3.000 | 21 |
| Side drag +25% | 10.185 | 21.404 | 13.060 | 180 | 3.020 | 21 |

### Independent Acro

The local rate controller receives the same timed sticks. From stock to the three changes combined, climb fell from 10.483 to 6.173 m/s, arrest took 170 versus 258 ms, and loss rose from 3.003 to 3.400 m. With one input changed at a time, arrest took 193 ms at 750 g, 201 ms at half charge and 187 ms at 50 mΩ. The runner prints the full table for each controller.

### Direct motor commands

A separate static test holds the body level and stationary and lets the battery and rotors evolve. All four motors receive 1.0 for 200 ms, then 0.055 for 300 ms. Drop is initial open-circuit voltage minus the minimum loaded voltage in the first 200 ms. Rebound compares the last sample with the voltage at 200 ms.

| Pack | Peak thrust N | Initial V | Min V | Drop V | Rebound V |
| --- | ---: | ---: | ---: | ---: | ---: |
| 100%, 24 mΩ | 55.786 | 25.200 | 20.974 | 4.226 | 2.919 |
| 100%, 50 mΩ | 46.712 | 25.200 | 16.596 | 8.604 | 5.128 |
| 50%, 24 mΩ | 46.888 | 22.680 | 18.151 | 4.529 | 2.675 |
| 50%, 50 mΩ | 39.104 | 22.680 | 14.189 | 8.491 | 4.675 |

Static thrust was identical across masses with the same pack. A separate 1 ms pulse at 18 m/s sideways commands 0.15 at the two right motors and 0.90 at the two left motors. All three angular responses scaled with inverse body inertia to within 0.01%. Subtracting the low-drag body force from the high-drag result isolated −1.1907 N, consistent with the 0.006 m² difference in drag area at 1.225 kg/m³.

## Regression checks

The [runner](../tests/flight/match.py) checks the effect of each single change across every pair in the eight-case grid. Higher mass, lower charge or higher resistance must reduce climb, delay arrest and increase height loss. More side drag must shorten the coast and reduce lateral speed. The printed measurements are observations. The checks use these relationships, force and charge balance, valid motor ranges, command timing, recovery and repeatability.

The extra cold starts cover all eight corners of 250–1,800 g, 10–100% charge and 3–100 mΩ, plus a 670 g, 95%, 85 mΩ regression case. They command 180 ms of armed idle then 50 ms of full throttle in Independent Acro. At tick 186 of the regression case the old solver missed voltage balance by **12.353 V**. The correction reduced that error to **3.34 × 10⁻⁸ V**. All 80 standard traces were unchanged by the correction. The corner checks cover this short transient only.

### Firmware compatibility

The same x64 MSVC test ran with each approved virtual controller on 26 December 2026 UTC. Both produced the flight table above. Each run reset the model and controller between trials and reversed the order for the second pass.

| Virtual controller | SHA-256 of `bf_flight.dll` | Trials | Paired ticks |
| --- | --- | ---: | ---: |
| 0.4.3 | `20db87cb98a01b542a92a85f00adb362fd6c4d6d41898956addaadf33e283cb5` | 89 × 2 | 61,080 |
| 0.5 development | `6d6a2959312e55c36ee9ba12334acc606d3ca0b4002c55730e844772fcf6bda1` | 89 × 2 | 61,080 |
| Firmware omitted | — | 59 × 2 | 34,080 |

Across the two firmware builds, all **178 raw CSV files** and **60 normalized flight exports** matched byte for byte when comparing the same pass and trial. The firmware-free run also matched the corresponding 118 raw files and 30 normalized exports. Maximum voltage balance error was 9.93 × 10⁻⁸ V with either controller and 9.91 × 10⁻⁸ V without firmware, against a 10⁻⁶ V limit.

Within each firmware run, reversing the order changed one raw telemetry channel. After a previous roll, 2,053 stock samples reported a roll target of approximately −1.26 × 10⁻⁴⁴ °/s instead of zero. This affected 500 punch samples, 1,550 catch samples and three roll samples. The runner counts and retains these subnormal 32-bit setpoints. All physical samples and motor commands matched exactly. Any difference in physical motion, motor command or normal-range target fails the check.

## Reproduce

Use an x64 MSVC developer prompt and Python 3.10 or later. Set `FPV` to the checkout and `WORK` to your absolute local scratch root outside the checkout. Choose new output directories for every run. The first command needs no firmware. For either optional run, set the corresponding variable (`BF_043_DLL` or `BF_05_DLL`) to the full local path of the approved DLL in the table.

```bat
python -B "%FPV%\tests\flight\match.py" --scratch "%WORK%\match-01"
python -B "%FPV%\tests\flight\match.py" --scratch "%WORK%\match-02" --firmware "%BF_043_DLL%"
python -B "%FPV%\tests\flight\match.py" --scratch "%WORK%\match-03" --firmware "%BF_05_DLL%"
```

The 0.5 runner accepted the two DLLs above. [Release handling](Handling-Release.md) adds the current approved controller. It checks the selected file before copying, checks the copy against that selection, and verifies the digest again just before launching the test. Swapping in the other approved DLL also fails. A local rebuild can produce a different digest. The firmware-free command remains available in that case.

The run stores source and input hashes and metrics in `results.json`, raw traces under `first` and `repeat`, and 14-channel CSVs under `normalized`. The `sha256` entry for `bf_flight.dll` identifies the selected build. SHA-256 prefixes on these runs were `5bbc1c7ba7984996` for [Flight.hpp](../src/flight/Flight.hpp) and `e50075127f97193c` for the K5 fixture. The older header used for the voltage comparison began `c8f170310746b629`.

All 60 normalized flight exports passed [trace comparison](Trace-Comparison.md) format and timing checks. For catch timing use the inclusive window 800–1550 ms. For reversal use 150–300 ms. The different setups above intentionally change conditions. For real validation, [match the conditions](Match-Conditions.md) including the lateral entry velocity, verify the command sequence and reserve an independent maneuver for evaluation. No real-world accuracy follows from these synthetic results.
