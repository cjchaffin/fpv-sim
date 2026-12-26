# Harbour run

Select **Estuary Quays** and press **4** for a return trip from **Drydock** to **Event pier**. The K5 flies 3.83 km in 2 minutes 51.5 seconds. It finishes hovering above the same launch, facing north.

## Fly the line

**Follow the suspended propeller.** Lift off, pitch north and aim beneath the **DRYDOCK** sign. Keep the hanging prop above you through the overhaul cradle. Ease back to about 88 km/h on the long approach to Beacon lock.

**Save the burst for the lock.** Build to 102 km/h under the **BEACON LOCK** sign, aim low in the first yellow hoop and hold height across the cut. The second hoop is directly behind the centre span. Once clear, keep going north along the quay until you see the split timing tower.

**Turn beyond the pier.** Take the low opening beneath **SPLIT**. The upper gap leads through the broadcast suite. Clear the tower before you slow down. At 76.5 seconds the camera swings west while the K5 is still sliding north. Let the quad climb into the bank, level out and take the tower gap in reverse.

**Come home past the pad.** Fly back through the hoops and under the propeller. Cross the launch point heading south, turn left through east and brake over the last 30 metres. End with the dry dock straight ahead.

## Replay marks

The route follows x = 200 m at a cruise height of 6.5 m. **Read down for the northbound trip and up for the return.** Each row marks one place on the route. Negative z is north of Beacon lock.

| Landmark | World z (m) | Northbound | Southbound |
| --- | ---: | ---: | ---: |
| Drydock launch | +900 | 0.000 s | 155.046 s |
| South end of the cradle | +782 | 8.654 s | 149.972 s |
| Suspended propeller | +750 | 9.885 s | 148.699 s |
| North end of the cradle | +718 | 11.116 s | 147.427 s |
| South sign at Beacon lock | +100 | 35.611 s | 122.559 s |
| South inner span | +55 | 37.196 s | 120.952 s |
| South hoop | +24 | 38.287 s | 119.844 s |
| Centre span | 0 | 39.132 s | 118.987 s |
| North hoop | −24 | 39.977 s | 118.130 s |
| North inner span | −55 | 41.068 s | 117.023 s |
| North sign at Beacon lock | −100 | 42.653 s | 115.416 s |
| South frame at Event pier | −720 | 67.224 s | 90.602 s |
| Split timing tower | −738 | 67.916 s | 89.902 s |
| North frame at Event pier | −756 | 68.609 s | 89.201 s |
| Pier turn line | −900 | 74.543 s | 83.218 s |

The first 1.8 km took 74.543 seconds including takeoff. The return between the same two planes took 71.828 seconds. The first recorded position north of the pad is at 1.633 s. Its northernmost point is z = −951.641 m at 78.889 s. On the return it reaches z = +953.520 m at 160.277 s.

## Delay lab

Pause at **76.500 s** for the pier turn. At a 35 ms delay the quad has moved just 0.536 m, but the view has turned 10.80°. At the northbound centre span it moves almost twice as far in the same interval with almost no change in angle.

| Replay moment | Look back | Position change | Attitude change |
| --- | ---: | ---: | ---: |
| Centre span at 39.132 s | 35 ms | 0.995 m | 0.002° |
| Pier turn at 76.500 s | 15 ms | 0.229 m | 4.629° |
| Pier turn at 76.500 s | 35 ms | 0.536 m | 10.802° |
| Pier turn at 76.500 s | 120 ms | 1.849 m | 36.876° |
| Centre span at 118.987 s | 35 ms | 0.980 m | 0.010° |
| Dry dock turn at 158.600 s | 35 ms | 0.343 m | 7.100° |

Distances use simulated body positions. Angles measure the shortest rotation between the two attitudes. The viewer rounds these values.

## Reproduce the flight

The guide starts from `Estuary/drydock` with a full stock 1,300 mAh pack, the HD K5, a 25° camera and still air. It uses 2,098 original stick settings for roll, pitch, yaw and throttle. The virtual Betaflight controller and flight model advance at 1 ms intervals throughout. All positions come from the simulated flight.

From the checkout, run `python -B tests/site/harbour_run.py "$work"`, where `$work` is the absolute local work directory outside the checkout. The default import is `sim-bf`. Use `--project` for a different expanded import under that directory and `--godot` to select the Godot 4.8 executable. The test uses temporary data, dummy audio and a volatile virtual controller.

The test loads the map and checks for collisions along every 1 ms segment. It checks the stock battery at every tick, verifies all 26 openings, compares seven playback clocks and restarts the normal demo during both turns. After each interruption it compares every telemetry field through the first 2,200 milliseconds and again at 15 seconds. Sound and drawing are inactive.

### Combined harbour check

On 26 December 2026, Godot 4.8 ran the 171,500-step flight in an isolated headless project on seed 198604. SHA-256 prefixes identify the frozen Estuary design C (`9d3ba95299feef24`), stock host (`eb96cc6c3917dc84`) and virtual Betaflight build for 0.8.1 (`513e0892743b55c7`).

- All 391 site probes and eight pad checks passed against 306,246 solid triangles. Both outer lanes cleared a radius of 5.50 m from 560 m to 984 m on either side of the cut. Along the actual flight, each segment cleared 0.20 m from 800 ms and 5.30 m from 3 s. The smallest radius after 3 s was about 5.32 m, at the first yellow hoop.
- Independent native instrumentation counted 501 pad support contacts ending at 447 ms. There were zero rotor hits and no contacts after launch. One second before each opening, a 5 cm radius sightline from the stock lens to the lane was clear. The largest angle to the lane was 19.15°. Rendered visibility needs separate review.
- The flight spent 92.405 s outside the former ±505 m boundary. It crossed those planes at 19.458, 58.803, 99.111 and 138.861 s. The expanded ±1,005 m boundary produced no warnings.
- At the finish the quad was within 1 mm of the target and moving at 0.00037 m/s. The pack delivered 975.31 mAh, leaving 24.98% in reserve. The lowest simulated voltage under load was 21.43 V.
- All 101,149 frame poses matched the direct reference at 30, 60, 120, 144 and 165 Hz, in 47 ms blocks and with uneven 1–60 ms blocks. All seven final states matched. Three interrupted runs rejected stale clocks.

The base map checks still passed in four disposable copies with deliberately introduced faults. The route test caught missing collision on the first cradle beam before launch, an undercharged pack at 1 ms, a side obstruction at 26.086 s and an obsolete north-edge warning at 58.803 s.

### Restart regression

Stopping at 76.400 s on the original virtual firmware (`6d6a2959312e55c3`) could change the second motor command at 1.174 s after restart. A stop at 76.500 s changed the first motor at 1.888 s. Small motor differences accumulated over the long flight. In the second case, the quad finished 14.26 m from the expected position.

The same recording passed with the 0.8.1 virtual firmware and the game's ordinary restart command. Every telemetry field matched at all 2,200 startup ticks and at 15 seconds after interruptions at 76.400, 76.500 and 158.600 s. A separate check compared all fields at 13 points after each of 27 restarts, including both turns and a restart from the end of the flight. All matched.
