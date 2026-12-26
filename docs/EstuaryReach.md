# Beacon reach

Choose **Beacon reach** on Estuary Quays for two 860 m runs through Beacon lock. The K5 starts at **Beacon steps**, turns away from the lock to get a run-up and finishes in a hover over the same pad. The full flight covers 2.46 km in 109.2 seconds.

## Read the line

Lift, turn right to face north and follow the quay. At 14.7 seconds, start the next right turn through east. The quad keeps sliding north as the view swings back toward the lock. Roll level on the descent and aim under the **BEACON LOCK** sign.

Keep the far opening in view through the first two spans. Fly through the **lower half of both yellow hoops** at the same height, about 6.5 m above the lane. The centre span crosses the cut between them. The replay holds about 114 km/h southbound and 109 km/h northbound through the frames.

Fly seven seconds past the last frame before easing off. At 50.2 seconds snap right through west to look back up the lane. Let the aircraft finish its slide and drop back onto the same line heading north. After the second pass, fly beyond the launch pad. Turn left at 85.1 seconds and brake from 98 seconds to finish facing south over Beacon steps.

## Replay marks

Read each column from top to bottom. Times are the first millisecond at or beyond each plane. South increases world z. Both runs follow x = 200 m.

| Landmark | Southbound | Northbound |
| --- | ---: | ---: |
| Entry, 430 m from the cut | 20.435 s | 55.604 s |
| Sign span, 100 m out | 31.777 s | 67.344 s |
| Inner span, 55 m out | 33.196 s | 68.831 s |
| Near hoop, 24 m out | 34.174 s | 69.854 s |
| Centre span over the cut | 34.932 s | 70.647 s |
| Far hoop, 24 m beyond | 35.688 s | 71.440 s |
| Inner span, 55 m beyond | 36.666 s | 72.463 s |
| Exit span, 100 m beyond | 38.086 s | 73.950 s |
| Exit, 430 m from the cut | 49.413 s | 85.752 s |
| **Time for 860 m** | **28.978 s** | **30.148 s** |

The best place to inspect delay is the **south bank at 50.400 s**. The lens points almost west while the quad is still travelling south at 15.1 m/s along the lane. Compare the turn with the two straight passes under the centre span.

| Moment | Look back | Position change | Attitude change |
| --- | ---: | ---: | ---: |
| Southbound at 34.932 s | 35 ms | 1.110 m | 0.033° |
| South bank at 50.400 s | 15 ms | 0.233 m | 4.647° |
| South bank at 50.400 s | 35 ms | 0.544 m | 10.845° |
| South bank at 50.400 s | 120 ms | 1.882 m | 35.713° |
| Northbound at 70.647 s | 35 ms | 1.060 m | 0.016° |

These are distances between simulated body positions and the shortest rotations between body attitudes. The viewer rounds the readings.

## Reproduce the flight

The guide launches from `Estuary/beacon` using 1,494 original stick settings for roll, pitch, yaw and throttle. The clock advances in 1 ms steps. The stock HD K5 starts with a full pack, a 25° camera and still air. Flight dynamics determine every pose.

Set `$work` to the absolute local work directory containing the expanded Betaflight project. Run `python -B tests/site/estuary_reach.py "$work"` from the source tree. The default project is `sim-bf`. Use `--project` for another expanded import under that directory and `--godot` to select the Godot 4.8 executable. The check uses a temporary profile, dummy audio and the volatile virtual controller.

### Combined waterfront

On `15e621caaadecc05`, the check matched 64,406 frame poses and 14 sightlines. Both full crossings, three outer turns and three interrupted restarts passed. The return ended within 1 mm of the expected hover. See [flight contacts](Estuary-Contacts.md).

### Earlier isolated run

On 26 December 2026 the isolated headless check used the current Estuary loader, seed 198604 and the 0.7 C production libraries. SHA-256 prefixes identify the map (`647135aabd1b4729`), host (`26898d97a942491a`) and virtual Betaflight library (`6d6a2959312e55c3`).

- The three reversals reached z = −457.797 m at 17.741 s, +464.081 m at 52.515 s and −456.598 m at 88.419 s. The flight spent 57.561 s beyond the old ±255 m boundary over three intervals (8.075–26.887 s, 42.976–62.226 s and 79.068–98.567 s). Estuary's ±505 m boundary stayed clear without a warning.
- All 93 site probes and four pad checks passed against 51,932 solid triangles. Separate native instrumentation found 501 pad support contacts through 447 ms, zero rotor hits and no further contacts. Every 1 ms segment cleared a radius of 0.20 m from 800 ms and 5.30 m from 3 s through the finish.
- One second before each of the 14 openings, the stock lens had a clear 5 cm radius sightline to the flight line beneath the span or inside the hoop. The largest angle from the optical axis was 25.52°. This checks geometry only. Rendered visibility needs separate review.
- All 64,406 sampled frame poses matched a direct 109,200-step reference at 30, 60, 120, 144 and 165 Hz, in 47 ms blocks and with uneven 1–60 ms blocks. Three interrupted runs rejected stale clocks. All seven schedules finished in the same state, within 1 mm of (200, 6.5, −160) m and moving at 0.00375 m/s.
- In three disposable copies, the probe and pad checks still passed. The route check caught a missing overhead at launch, a restored ±255 m limit at 8.075 s and a narrow obstruction 5.15 m off the centreline at 46.084 s.
