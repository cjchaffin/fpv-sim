# Kiln FPV 0.6.0 · Lighting and visibility

[Windows game](../outputs/Play/0.6.0/Kiln.exe) · [Flight card](../outputs/Play/0.6.0/Flight%20card.txt) · [Checksums](../outputs/Play/0.6.0/Checksums.sha256) · [Screenshots](../outputs/Previews/0.6.0/)

[Lighting guide](Lighting.md) · [Surface details](Daylight.md) · [Fixed cameras](Sky-Review.md) · [Latency lab](Delay-Review.md)

Try **Settings → Daylight → High cloud**, then **Maps → Red Mesa → 1**. Follow the wash toward the railway and look for the open bay between two sets of braces. Repeat with **Blue hour**. **Late sun** gives a different challenge at Tideway, where the cranes reflect in the water during **Vesper loop**. Violet City keeps its night lighting. The three choices leave the air, aircraft and simulated time unchanged.

## Red Mesa in motion

The Windows candidate C used a stock K5, seed 198604 and virtual Betaflight to fly **Double arch** under cloud and at Blue hour. We recorded both the 16:9 HD and 4:3 analog displays at 1920 × 1080 High with a clear link. At 60 recorded frames per second, each flight covers 17.3 seconds in 1,038 frames and 830,400 stereo sample pairs. Every pair matched exactly on frame time, position, speed, angular speed and the four motor speeds. The uncompressed motor audio matched byte for byte. The check rejected a mismatched sky and reversed sensor labels.

- The first arch frames the trestle on approach. At 4.25 seconds the ridge of rock separates from the bright sky in both displays.
- At 7.0 seconds the crossbraces in the two bays beside the opening are visible. Near 9.0 seconds it is possible to pick out the gap without reading the sign. In the analog view at Blue hour, follow the open space between the upright posts. The darker steel is harder to distinguish against the red walls.
- The second arch is visible through the opening before the quad flies under the tracks. Both displays preserve the horizontal angle through the centerline. The analog picture shows more above and below it. On a widescreen monitor its sidebars count in the recorder's brightness sample. Avoid comparing raw black-pixel proportions across formats.

Use fresh test profiles with [the runner](Building.md). Substitute `blue` and new tags to check the second pair. Each capture writes about a thousand JPEGs and the uncompressed motor track to external work storage. The comparison requires Pillow to read the 16:9 images and check the sensor masks. The motion data covers the aircraft's translation and angular speed. Camera orientation and field of view require separate checks in the [location review](../game/LocationReview.gd) and [video tests](../game/SetupTest.gd).

```powershell
$exe = (Resolve-Path 'outputs/Play/0.6.0/Kiln.exe').Path
python -B tools/run.py $work redhd --exe $exe --clean-path --user redhdtest --size 1920x1080 --seconds 720 -- --film --location=Mesa --sky=cloud --sensor-hd
python -B tools/run.py $work redsd --exe $exe --clean-path --user redsdtest --size 1920x1080 --seconds 720 -- --film --location=Mesa --sky=cloud --sensor-sd
python -B tools/film.py $work redhd redsd --compare-sensors
```

## Real-time results

[Survey](Survey.md) on a Core i5-13600K and RTX 4070 Ti, Windows Vulkan, 1920 × 1080 High, cap 165, WASAPI, Late sun on the four daylight locations. Each area ran in its own process. Intervals include the warmed portion of all guided flights in that area. The percentiles use nearest rank. Launch time includes startup to the benchmark marker. Memory peaks are the largest samples in each process and need not coincide.

| Area | Startup s | Working set MiB | Private MiB | Intervals | p99 ms | Longest ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Northbank | 5.732 | 1,692.7 | 2,927.9 | 8,449 | 6.167 | 6.864 |
| Tideway | 4.968 | 1,568.9 | 2,786.3 | 6,765 | 6.158 | 6.556 |
| Red Mesa | 4.664 | 1,424.0 | 2,398.9 | 6,121 | 6.143 | 6.687 |
| Meridian | 5.036 | 1,582.2 | 2,541.8 | 5,248 | 6.202 | 7.483 |
| Violet City | 4.460 | 1,467.1 | 2,423.4 | 5,974 | 6.199 | 6.791 |

All eleven routes reported 165.0 fps to one decimal place with no impacts, simulation drops, clamped time or sampled audio skips. Their tick counts and printed endpoints matched 0.5.0. The median of 32,557 intervals was 6.060 ms. The pooled p99 was 6.169 ms and the longest interval was 7.483 ms. The slowest complete one-second window contained 164 frames. These are capped observations on one machine. Offline movie capture cannot establish real-time performance.

Tideway's peak private allocation rose by **209.6 MiB** from the [0.5.0 baseline](Controller-Release.md). The increase persisted on both routes. The peak sampled working set fell by 47.7 MiB. High and Ultra now include screen-space water reflections at the docks. Use Low to switch them off. The paired runs cannot isolate the cost of one effect. Elsewhere, differences in private memory ranged from −36.0 to +23.4 MiB. These measures exclude dedicated graphics memory. The largest gap between memory samples was 168.701 ms, so shorter peaks may have gone unobserved.

## Package history

The first export failed to restore the chosen light after JSON converted an integer to a float. The corrected loader accepts only integral choices in range. The next export's survey stopped after one Windows memory query put the current working set one page above the process peak. That incomplete run remains separate. The sampler now requests a fresh reading up to twice and rejects persistent inconsistencies.

Candidate C has game pack prefix `5952beef3604b110`, native host `3ba1613c4da2f199` and virtual firmware `6d6a2959312e55c3`. The export inventory covers 138 inputs and 30 staged files. A headless pass verified 356 lighting checks and six after reopening, the controller and map reloads, and 69,116 delay checks. Thirty-eight refused starts and one allowed run preserved 195 synthetic pilot files. No real radio or aircraft was connected.

The Windows stage passed the controller checks in 16:9 and 4:3, 41 settings checks with 65 more after restart, 245 map checks with three after restart, 22 video checks, 142 flight checks and 69,116 delay checks. The installed game passed all 31 checksum entries, controller save and reopen, core and delay tests, and a keyboard flight. Reset took 43.011 ms. Both steady audio windows and both paused screenshot readbacks recorded zero skips. Each display shape passed 449 graphical lighting checks plus six checks after reopening.
