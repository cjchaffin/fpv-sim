# Outer harbour

From the hangar press **M → Estuary Quays → 4** to fly [Harbour run](HarbourRun.md). For a shorter introduction, choose **1** for the original [Quay circuit](EstuaryCircuit.md). Press **Tab** during a guide to study a turn at half speed. **Enter** starts your own aircraft disarmed on the guide’s launch pad.

## Four new starting points

The [central quays](Estuary.md) keep numbers 01–04. Each of the four new starts sits 900 m from the map centre along one axis. Follow the paired dashed lines to reach a central bridge, or turn off the approach to explore the yards and islands.

| Pad | Heading | First opening | A second line |
| --- | --- | --- | --- |
| 05 · Drydock | North | Stay under the suspended amber propeller and head for Beacon lock. | Turn east for a pass through the open ribs of the ship under construction. |
| 06 · Sea gate | East | Fly under the raised white arms toward Tide lift. | Trace a turquoise pipe to the pump hall and look for the return truss. |
| 07 · Grandstand | South | Skim under Ribbon span and head for Copper span. | Try the stadium rim, then turn toward the sailboats under the finish gantry. |
| 08 · Headland | West | Clear the red Storm Arch on the way to Fan bridge. | Turn south to follow the lamps into the sea caves. Look up for a vertical entrance. |

The four routes are options for free flight. The double stripe helps you line up without imposing a course. Water is solid. The reset boundary is 1,005 m east, west, north or south of the origin. The height limit is 183 m. The background coast lies outside the flight area.

## What fits inside the boundary

This is a single loaded 2 × 2 km site. The same collision tree serves the whole flight. Changing locations prepares and tests a new tree before the swap. This test measures one resident world. Streaming costs remain unknown.

| District | Distinct paths |
| --- | ---: |
| Central quays | 38 |
| Drydock and repair island | 30 |
| Sea gate and locks | 34 |
| Grandstand and race pier | 30 |
| Headland and stacks | 35 |
| **Total in 4 km²** | **167** |

The density rose from **38** to **41.75 paths per km²**. Each counted path has a clear approach and recovery of at least 25 m each, at least 20 m of constrained flight and a tested clearance radius of at least 1 m. A separate probe must touch the obstacle above the line. Reverse passes and overlapping parallel lines within 5 m count once. The 167 geometry checks describe available lines. Four guides have recorded stick inputs.

[The joined-site test](../tests/site/delta_check.py) checked 4,790 sweeps on each of two seeds, 198604 and 42. The four straight corridors each cleared a 4.8 m radius through 1,968 m in both directions. Short contact checks sampled each bridge seam. An independent check across every edge in the 536 water tiles found complete coverage of the channels and surrounding sea without overlapping tiles.

| Seed | Visible and collision triangles combined | Solid triangles | Draw batches |
| --- | ---: | ---: | ---: |
| 198604 | 386,643 | 306,246 | 1,105 |
| 42 | 383,975 | 305,850 | 1,105 |

The default packed site begins with SHA-256 `9d3ba95299feef24`. Its metadata, positions, normals, colours, UVs and indices matched the generated mesh byte for byte. Batching reduced 2,473 groups to 1,105 while preserving the original attributes and collision flags. The [2,048 m light field](Delta-Light.md) spans the outer structures with the original sample spacing. Repeated bakes matched `7f642ecb02a325a7`.

## Long flight and restart

[Harbour run](HarbourRun.md) travels 3,833.11 m in 171.5 seconds. On the stock 1,300 mAh K5 the simulated pack supplied 975.31 mAh and retained 24.98%. The lowest voltage was 21.43 V. The quad spent 92.405 s beyond the previous 505 m reset threshold. The return hover was 0.37 mm/s at the finish. These values describe the model in calm air.

An interruption near the pier revealed a leftover yaw value in the virtual controller. [The Acro correction](Acro-Reset.md) restored the motor commands without adding any boot ticks. Three forced restarts matched every observed telemetry field over the opening 2,200 ticks and again at 15 s. Seven frame schedules matched 101,149 poses. [The independent contact check](Harbour-Contacts.md) separates pad support from collisions and propeller strikes. The separate battery alert sampling phase and assisted-mode limitations remain documented.

In **Settings → Latency lab → Harbour run**, the camera freezes during the left turn at 76.5 s. At 35 ms the view has moved about 54 cm and rotated 10.8°. Select the delayed view and press **Tab** to alternate between images. The lab restores your delay settings when you leave.

## Packaged flight survey · 26 December 2026 UTC

The Windows 0.8.1 A package used pack `bbbb79ca2d6f7035`, host `7067ed8411fee139` and virtual controller `513e0892743b55c7`. All 148 export inputs, 30 staged files and 265 packed resources passed the audit. The installed copy passed the 31-file checksum check and the controller, drive, restart, parts, latency and Estuary startup checks. Tests used synthetic input and separate local profiles.

At 1920 × 1080 High on the RTX 4070 Ti, all 15 guides ran at the 165 fps cap. The 97,859 warm intervals measured 6.060 ms median, 6.081 ms p95, 6.169 ms p99 and 11.855 ms maximum. 1 exceeded 8.33 ms and 0 exceeded 16.67 ms. No dropped steps, replay clamps, impacts or sampled audio skips. The CPU was an i5-13600K. Audio ran through WASAPI at 48 kHz. Time is measured between process callbacks after warm-up. Load time and memory are host observations at the [survey](Survey.md) sampling interval. They include the application and resources for each run. The largest memory sampling gap for Estuary was 91.615 ms. Shorter transients may be missed.

| Location | Load s | Peak working MiB | Peak private MiB | Intervals | p99 ms | Longest ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Northbank | 5.920 | 1,721.7 | 2,959.9 | 8,448 | 6.174 | 6.630 |
| Tideway | 5.122 | 1,562.7 | 2,786.3 | 6,766 | 6.157 | 7.583 |
| Mesa | 4.886 | 1,406.2 | 2,373.5 | 6,121 | 6.167 | 6.536 |
| Meridian | 4.989 | 1,563.3 | 2,519.1 | 5,249 | 6.165 | 6.934 |
| Violet | 4.518 | 1,464.5 | 2,425.3 | 5,975 | 6.166 | 6.523 |
| Estuary | 5.354 | 1,601.2 | 2,767.3 | 65,300 | 6.169 | 11.855 |

The strict checker accepted all six reports and 102 in-game checks. Each of the 15 measured endpoints matched the native reference within 0.063 mm. The native replay used one resident controller module for 602,750 ticks. All 7,247 contact passes were launch support. No propeller speed reductions or subsequent contacts occurred.

### Time across the joins

Each interval is assigned to the section containing its final simulation tick. The final column includes all outliers. The survey digest starts with `2ad22976d84d9ae7` and the Estuary benchmark digest starts with `35bb3960f6db0f6f`.

| Guide | Section | Ends at s | Intervals | p99 ms | Longest ms |
| --- | --- | ---: | ---: | ---: | ---: |
| Circuit | Copper span | 23.300 | 3,737 | 6.174 | 6.567 |
| Circuit | Fan bridge | 43.800 | 3,383 | 6.171 | 11.855 |
| Circuit | Beacon lock | 64.300 | 3,383 | 6.133 | 6.450 |
| Circuit | Tide lift | 84.800 | 3,383 | 6.158 | 6.418 |
| Circuit | Return | 90.000 | 859 | 6.197 | 6.387 |
| Sprint | Outbound | 9.600 | 1,477 | 6.160 | 6.457 |
| Sprint | Reversal | 15.600 | 990 | 6.170 | 6.263 |
| Sprint | Inbound | 22.100 | 1,072 | 6.183 | 6.266 |
| Sprint | Return | 27.600 | 909 | 6.167 | 6.465 |
| Reach | North turn | 20.435 | 3,264 | 6.171 | 6.459 |
| Reach | Southbound | 49.413 | 4,782 | 6.164 | 6.439 |
| Reach | South turn | 55.604 | 1,022 | 6.226 | 6.620 |
| Reach | Northbound | 85.752 | 4,975 | 6.162 | 6.469 |
| Reach | Return | 109.200 | 3,870 | 6.181 | 6.730 |
| Harbour | Northbound | 74.543 | 12,193 | 6.178 | 6.741 |
| Harbour | Pier turn | 83.218 | 1,432 | 6.208 | 6.478 |
| Harbour | Southbound | 155.046 | 11,852 | 6.165 | 6.669 |
| Harbour | Return | 171.500 | 2,717 | 6.208 | 6.551 |

The single 11.855 ms interval ended at 30.628 s on Quay circuit in the Fan bridge section. Its neighbours were 6.067 ms before and 2.462, 3.852 and 6.053 ms after. The clock lost no simulation time. This one sample cannot identify the cause. Harbour run added 28,194 intervals and peaked at 6.741 ms. The four flights remained inside one loaded area, including both turns beyond 900 m.

### Scale decision

**Proceed to a 4 × 4 km trial.** Against the [1 km run](Connected-World.md), the same three Estuary guides took 0.481 s longer to load as a group. Their steady working-set peak rose by 0.91 MiB and private memory peak fell by 52.54 MiB. Matched p99 frame intervals changed by −0.046, −0.013 and −0.015 ms on the circuit, sprint and reach. Sampling, caches and startup work can all affect a single pair of runs.

The wider harbour retained flight density, approach markings and geometry at the joins. Keep the four flights as controls. For the next footprint, fly both long directions with fresh packs, watch for a repeat near Fan bridge, and compare load, memory and distinct paths again. A larger map also needs to stay easy to navigate using the launch chooser.

### Reproduce the comparison

Use the matching Windows builds with the [survey tools](Survey.md). Give each survey a fresh name in local scratch and use the same display and quality settings. The common comparison keeps Harbour run out of the steady memory comparison.

```powershell
python -B tools/survey.py run "$work" quays --exe "$quays\Kiln.exe" --seconds 540
python -B tools/survey.py run "$work" harbour --exe "$harbour\Kiln.exe" --seconds 540
python -B tools/survey.py compare "$work\quays" "$work\harbour" --common
python -B tests/flight/bench_report.py "$work\harbour\work\Estuary" --strict
```
