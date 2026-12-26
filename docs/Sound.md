# Longshore · Estuary Quays at 4 km

Press **M → Estuary Quays → 5** to leave the airfield and fly the full length of the map. Stay low under the LONGSHORE sign. At Beacon lock, aim through the yellow hoops. At the far end, fly below the SUNWHEEL sign, then watch the bank and brake over the deck. **6** takes a separate lane back from the gardens on a fresh pack.

**Tab** halves the speed. **Enter** starts free flight from that guide’s launch pad with your own build disarmed. The [two passage guides](SoundCrossing.md) give exact turn times. The [latency lab](Latency.md) lets you compare positions in the final banking turns.

## Four starts beyond the harbour

| Pad | Heading | Way into the harbour | Try a detour |
| --- | --- | --- | --- |
| 09 · Airfield | North | Pass under the terminal roof onto the long runway toward Drydock. | Cross to the other runway and fly below the seaplane suspended at LIFT 09. |
| 10 · Terminus | East | Aim below the station clock, then take the bridge to Sea gate. | Trace the rail viaduct over the channel. Look for the engine sheds and turntable. |
| 11 · Gardens | South | Go under the petals of Orchid Gate on the road to Grandstand. | Weave through the glasshouse, then look for the observatory beyond the trees. |
| 12 · Highland | West | Line up with Ember Arch, then follow the ridge down to Headland. | Climb beside the cliff village and turn back over the high bridge. |

The [central quays](Estuary.md) keep pads 01–04 and the [2 km harbour](Outer-Harbour.md) keeps pads 05–08. Eight bridges cross the outer channel. Water has a solid surface. Flight resets if either horizontal coordinate exceeds 2,005 m or height exceeds 183 m. The decorative landscape beyond the boundary is outside the flight area.

## How we counted usable lines

| Part of the map | Distinct paths |
| --- | ---: |
| Central quays | 38 |
| Outer harbour | 129 |
| Airfield | 126 |
| Terminus | 130 |
| Gardens | 129 |
| Highland | 130 |
| **Total in 16 km²** | **682** |

Each path has at least 25 m of approach, 20 m of constrained flight and 25 m to recover. A swept sphere with at least 1 m radius must clear the route. A second probe must touch the structure above the line. The [density test](../tests/site/estuary_check.py) rejects overlapping parallel paths closer than 5 m, including reversed runs. Density rose from 38 lines per km² in the centre to 41.75 over the harbour and 42.625 across Longshore. The six guides combine multiple paths into recorded flights.

The [whole map check](../tests/site/longshore_check.py) passed 12,256 directional sweeps on each of seeds 198604 and 42. Both axes have paired lanes clear between −1,980 m and +1,980 m at 6.5 m height with 4.8 m radius. Deck, join and turn probes test the bridge connections. The map includes 2,564 water tiles. The stock scene has 1,024,202 faces, 923,493 solid triangles, 3,531 batches, 1,461 embedded probes and 12 starts. The scene hash begins `6128d1ecdcc2e5f5`.

## Reproduce the checks

Set `$work` to the local build workspace and `$stage` to the expanded, fully imported project in its `out` directory. Finish exporting before running the tests. The checkers use disposable profiles. Run from the checkout.

```powershell
python -B tests/site/longshore_check.py --packed "$stage\Estuary.site"
if ($LASTEXITCODE) { throw 'Stored map mismatch' }
python -B tests/site/longshore_check.py --seed 42
if ($LASTEXITCODE) { throw 'Alternate map failed' }
foreach ($route in 'estuary_circuit','estuary_sprint','estuary_reach','harbour_run','sound_crossing') {
    python -B "tests/site/$route.py" $work --project $stage
    if ($LASTEXITCODE) { throw $route }
}
```

The replay checks covered 38,569 frame samples on Quay circuit, 16,280 on Fan sprint, 64,406 on Beacon reach, 101,149 on Harbour run and 200,058 on the two passages combined. The passages also passed six interruptions and 34 approach sightlines. Both turns stayed clear of the boundary warning. At its widest point the north turn had 64.79 m of space to the reset plane. That is 0.79 m more than the maximum warning distance, which varies with closing speed. Allow more room in free flight with a different tune.

The [contact check](Sound-Contacts.md) replays the exported commands at 1 kHz. [Lighting](Sound-Light.md) covers lossless per-plane storage. [Pad review](Pad-Review.md) covers the separate disarmed wait and launch tests. [Survey](Survey.md) defines process timing and memory measurements.

## Evaluating 8 km

The entire 4 km square stays resident in one scene. A larger world would need a different loading strategy. At the same line density, 64 km² would require about 2,728 tested paths. Preserving the current light spacing would take 1,152 MiB of raw R8 samples with two 16,384² floor planes. At the current solid density, roughly 3.69 million collision triangles would exceed the native verification budget of one million. These are estimates. No 8 km scene was rendered.

The [synthetic endurance study](Endurance.md) adds a flight constraint. A 7.8 km crossing at 14 m/s left 20.35% on a full stock K5 pack after braking and three seconds of hover. Another five seconds brought that to 19.79%. At 26 m/s the stock quad ran out before the far end. A single tested custom build returned with at least 15% after 15.6 km, but its operating points fell below the measured range of its motor fit. We recommend keeping 4 km for the Windows release. Revisit 8 km after testing streamed collision and lighting, intermediate launch pads and routes that allow a margin for manoeuvres.

## Windows flight survey · 26 December 2026 UTC

The 0.8.2 B export used pack `89e5f91e066012ab`, host `c1cddc08cd308799` and virtual controller `513e0892743b55c7`. All 150 inputs, 30 staged files and 269 internal resources matched. The installed package verified all 31 entries on its checksum list. Each test used a private temporary profile.

All 17 guided flights reached the 165 fps cap at 1920 × 1080 High on an i5-13600K and RTX 4070 Ti with 48 kHz WASAPI audio. Across 153,616 warm intervals, the median was 6.060 ms, p95 was 6.082 ms, p99 was 6.184 ms and the maximum was 10.639 ms. There were no dropped simulation ticks, impacts, clamped playback time or sampled audio skips. This measures time between process callbacks on one machine. It does not measure display latency or guarantee the same rate on other systems.

| Location | Load s | Peak working MiB | Peak private MiB | Intervals | p99 ms | Longest ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Northbank | 6.106 | 1,726.0 | 2,954.6 | 8,449 | 6.190 | 10.522 |
| Tideway | 5.075 | 1,586.6 | 2,811.3 | 6,765 | 6.170 | 6.627 |
| Mesa | 4.665 | 1,404.5 | 2,367.0 | 6,121 | 6.222 | 6.635 |
| Meridian | 5.247 | 1,568.4 | 2,523.8 | 5,248 | 6.192 | 7.608 |
| Violet | 4.692 | 1,439.9 | 2,393.6 | 5,974 | 6.199 | 6.674 |
| Estuary | 6.493 | 1,957.0 | 3,458.6 | 121,059 | 6.182 | 10.639 |

The memory peaks cover each entire process, including startup. The longest gap in memory sampling on Estuary was 69.833 ms. Shorter spikes may go unobserved. The 114 game checks and six strict report checks passed. All 17 flight times agreed with the native replay. Its maximum departure from the reported endpoint was 0.063 mm on Harbour run. The two long passages use seven decimal places in their position reports to preserve the available resolution at 1,900 m.

### Where the longer intervals occurred

Five intervals exceeded 8.33 ms. They ended at 5.073 s on the Northbank apron (10.522 ms), 14.485 s on Beacon reach (8.382 ms), 34.569 s and 90.509 s on Harbour run (10.639 and 8.406 ms), and 63.004 s on South passage (9.283 ms). None exceeded 16.67 ms. Fan bridge, the previous outlier, peaked at 6.668 ms on this run. No single sample establishes a cause.

The section containing each final simulation tick receives the whole interval. These 26 rows account for all 121,059 Estuary intervals. The survey digest begins `7c7744ce42a3b2c1` and the Estuary report begins `b164f6df54ca4ef9`.

| Guide | Section | Ends at s | Intervals | p99 ms | Longest ms |
| --- | --- | ---: | ---: | ---: | ---: |
| Circuit | Copper span | 23.300 | 3,737 | 6.201 | 6.706 |
| Circuit | Fan bridge | 43.800 | 3,383 | 6.195 | 6.668 |
| Circuit | Beacon lock | 64.300 | 3,383 | 6.195 | 6.596 |
| Circuit | Tide lift | 84.800 | 3,383 | 6.202 | 6.596 |
| Circuit | Return | 90.000 | 859 | 6.213 | 6.402 |
| Sprint | Outbound | 9.600 | 1,476 | 6.184 | 6.437 |
| Sprint | Reversal | 15.600 | 990 | 6.201 | 6.490 |
| Sprint | Inbound | 22.100 | 1,073 | 6.173 | 6.484 |
| Sprint | Return | 27.600 | 909 | 6.181 | 6.485 |
| Reach | North turn | 20.435 | 3,264 | 6.189 | 8.382 |
| Reach | Southbound | 49.413 | 4,782 | 6.203 | 6.845 |
| Reach | South turn | 55.604 | 1,022 | 6.124 | 6.423 |
| Reach | Northbound | 85.752 | 4,975 | 6.185 | 6.567 |
| Reach | Return | 109.200 | 3,870 | 6.170 | 7.695 |
| Harbour | Northbound | 74.543 | 12,193 | 6.180 | 10.639 |
| Harbour | Pier turn | 83.218 | 1,431 | 6.216 | 6.450 |
| Harbour | Southbound | 155.046 | 11,853 | 6.180 | 8.406 |
| Harbour | Return | 171.500 | 2,716 | 6.175 | 6.486 |
| North | Departure | 18.406 | 2,929 | 6.148 | 6.642 |
| North | First half | 79.639 | 10,105 | 6.173 | 7.847 |
| North | Second half | 133.572 | 8,900 | 6.191 | 6.729 |
| North | Arrival | 169.800 | 5,979 | 6.168 | 6.611 |
| South | Departure | 21.013 | 3,359 | 6.158 | 6.554 |
| South | First half | 80.296 | 9,783 | 6.193 | 9.283 |
| South | Second half | 134.721 | 8,981 | 6.202 | 6.871 |
| South | Arrival | 169.400 | 5,724 | 6.161 | 7.191 |

### Release decision

**Keep the 4 km square for 1.0.** In the four Estuary flights shared with [0.8.1](Outer-Harbour.md), p99 increased by 0.040, 0.012, 0.010 and 0.003 ms in guide order. The larger footprint retained its line density and the new crossings finished with more than 24% of the simulated stock pack. The cost is most visible when loading the map. Load time increased by 1.139 s. On the four shared flights, the observed steady working set grew by 355.8 MiB and private memory by 691.3 MiB. Caches and other startup work can affect a single comparison. The 8 km option would need evidence of adequate range, collision coverage and memory use before another expansion.

To repeat the comparison on the matching Windows builds, use new survey names in the local workspace. Keep the display, cap, audio and graphics settings fixed. The common comparison excludes the two new passages from the matched sample.

```powershell
python -B tools/survey.py run "$work" harbour --exe "$harbour\Kiln.exe" --seconds 540
python -B tools/survey.py run "$work" longshore --exe "$longshore\Kiln.exe" --seconds 1020
python -B tools/survey.py compare "$work\harbour" "$work\longshore" --common
python -B tests/flight/bench_report.py "$work\longshore\work\Estuary" --strict
```
