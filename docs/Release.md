# Kiln FPV 0.4.1 · Northbank flight report

**Windows x64 · 26 December 2026 UTC · Stage 5**

[Build from source](Building.md) · [Flight card](../tools/Flight%20card.txt) · [Eleven launch points](Northbank.md) · [Known limits](Known-Issues.md)

## Three flights to try

Open the map with **M**. Choose a demo by number. Watch the sticks on a second pass at half speed with **Tab**. **Enter** gives you a fresh, disarmed start on that pad, in your selected aircraft.

| Key | Pad | Line | What to look for |
| --- | --- | --- | --- |
| 1 | 01 | Turbine loop · 15.20 s | Stay under the crane and the pipe rack before pulling back. Watch how much speed carries through the loop. |
| 2 | 09 | Tower dive · 14.75 s | Aim between the striped edges. Catch the descent before the basin and level off before the trees. |
| 3 | 11 | Dispatch roll · 23.20 s | Fly in at D02, leave through the high break at D05 and roll above the apron. Re-enter through the trailer at D03. |

The stock 670 g K5 runs through the virtual Betaflight controller on each demo. The playback drives the sticks every millisecond. It uses the world and collision model from free flight. Your saved tune stays separate.

For pilot feedback, the most useful comparisons are the height needed to catch Tower dive, throttle feel just above hover and the difference in carry when swapping the 1300 mAh pack for the 1550. Use a copy of the K5 for the heavier pack. See [the handling results](Validation.md) for the measured differences inside the model.

## Release identity

The tested export is `kiln-041-c`. Its game pack SHA-256 is `cc9fd6037f2143b9527894cb4dc755935614daf297f6e29788e38dce31d3dbce`. The host digest begins `30844c02ef82f50c` and the controller begins `20db87cb98a01b54`. The game and recordings stay local. A new build may produce different bytes.

This candidate pairs Godot 4.8, libfpv 1.13.3, Betaflight 2025.12.0 beta through SimITL, and Betaflight App 2026.12.2. The [dependency record](Provenance.md) and [parts catalog](Catalog.md) distinguish third-party inputs, manufacturer data and modeled behavior.

## Packaged checks

| Area | Evidence |
| --- | --- |
| Flight and world | Both controller smoke tests passed. The headless reset took 40.5 ms. Seed 198604 produced 584 batches, 760,726 faces and 425,480 solid triangles. The engine checked 205 probes and 11 starts with zero failures. All four generated site files matched on repeat generation. |
| Routes | 133 packaged checks covered a complete stock run of each line, navigation, restarts, disarmed start with a different aircraft and boundary recovery. No physics ticks dropped. The HUD impact count filters small contacts and repeated impacts. |
| Windows and audio | A 1080p WASAPI flight exercised lift, pause, rearm and reset. Reset took 43.0 ms. Timed steady windows had zero skips. Synchronous PNG capture stalled the drive harness, which reported 153 generator skips across the whole session. Timing runs disable screenshot capture during flight. |
| Hangar | 41 setup checks and 65 after a process restart passed. An exclusive writer prevented a competing instance from changing any of three protected synthetic files. Test switches refused 23 unsafe starts. One isolated world run succeeded. All 120 sentinel files retained their contents and timestamps. |
| Display | Twelve signal and framing checks passed. Pilot review included 1080p, ultrawide and 4:3. The first candidate put stick panels over the current and timer in a tall HD window. Rechecks at 1440×1080 and 1728×1080 showed clear space after the fix. |
| Firmware App | The official App connected to the loopback simulator. A restart passed 13 checks after changing roll from 700 to 820°/s, the cell warning from 3.50 to 3.62 V and voltage visibility on profile 3. The measured full command was 819.999°/s. Pack voltage fell from 25.2 to 23.48 V under simulated load. |
| Distribution | The staged audit matched 101 inputs, 30 staged files, 25 notices, 186 packed resources and 412 App archive members. The [runtime check](RuntimeCheck.md) found 44 Windows dependency names, 15 imported controller functions, no delay imports and no matching developer paths. |

Disconnecting the App before its final OSD write left the old layout on restart. Wait for **OSD settings saved**. The [virtual controller guide](Virtual-Controller.md) describes the complete sequence.

Separate tests covered 391 upgrade checks, 220 recovery checks, 373 input checks, 124 offline controller checks, 222 map transition checks and 28,780 menu assertions using a synthetic core. Upgrade tests used synthetic earlier manifests. No pilot files, physical receivers or real flight controllers entered these tests. [Handling evidence](Validation.md) includes 280,500 scheduled ticks and a separate warm-reset comparison. Agreement across replay schedules demonstrates repeatability. Matching a physical quad needs measurements.

The versioned directory held 32 files, with 31 entries in its checksum list. A second audit matched the staged inputs and outputs. A run from that directory with developer tools removed from the search path passed the firmware, world and 1080p drive checks. Reset took 113.1 ms in the headless check and 50.6 ms in the flight window while encoding the review video. The drive sample reported 165 frames in 1.000017 s, zero dropped ticks and zero skips in the steady segments. The screenshot harness reported 181 generator skips over the whole process.

## Moving view and sound

The 53.15 s local flight reel contains 912 frames of Turbine loop, 885 of Tower dive and 1,392 of Dispatch roll. These are actual packaged High frames at 1920 × 1080 with guides, HD signal effects and stock telemetry. The renderer advances by simulation time for recording. This keeps the picture and 48 kHz stereo motor audio together during slow capture. The final H.264 and AAC file decoded to 3,189 frames at 60 fps and 2,551,808 stereo sample pairs, including eight samples of codec padding. The decoded peak was −2.3 dBFS.

All source frames passed the timestamp, audio length, brightness and motion continuity checks in [film.py](../tools/film.py). Visual review sampled turns and consecutive frames around the largest brightness changes. The loop swings from sky to the inverted roof, Tower dive emerges between supports, and Dispatch crosses the broken window. These transitions accounted for the largest changes in sampled mean brightness, respectively 4.03, 4.68 and 3.00 percentage points. No unexplained pop or sustained smear appeared in the inspected sequences. The tower is dark between the rim and the marked lane. Blocky edges in the sorting hall coincide with modeled HD interference. Disable signal effects to compare.

The impact counter omits light brushes. A [separate native replay](Route-Contacts.md) checked the raw collision solver for the three tapes. All support contacts occurred on the pad in the first 427 ms. No further contact or rotor strike occurred in 53,150 simulated ticks. A deliberate 0.7 m/s panel strike stopped a rotor without increasing the displayed counter. These results apply to the stock tapes and stock site.

## Frame times at 1920 × 1080

The default High preset averaged **165.0 fps** on every line at the 165 fps limit. Uncapped High averaged 246–291 fps across the two passes. The slowest interval in any of the five runs was 13.524 ms. Across 63,852 intervals, 24 took longer than 8.33 ms and none exceeded 16.67 ms. Full replays recorded no dropped physics steps or discarded demo time. The sampled windows recorded no WASAPI generator skips.

Runs used a Core i5-13600K, RTX 4070 Ti, driver 621.47, Windows build 26300, Vulkan, WASAPI, VSync disabled, native window and full 3D scale. The harness left a narrow strip of the window on screen to avoid desktop throttling. Low uses a 92 m shadow range and disables ambient occlusion and multisampling. High uses 156 m, ambient occlusion and 2× MSAA. Ultra uses 230 m, ambient occlusion and 4× MSAA. All rows except High · 165 are uncapped.

| Preset | Line | Frames | FPS | Median ms | p95 ms | p99 ms | Max ms | >8.33 ms | Lowest 1 s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| High A | Turbine | 3741 | 257.1 | 3.949 | 5.038 | 6.098 | 7.408 | 0 | 226 |
| High A | Tower | 3890 | 275.9 | 3.679 | 4.865 | 6.080 | 9.623 | 2 | 234 |
| High A | Dispatch | 5552 | 246.2 | 4.000 | 5.359 | 6.415 | 8.087 | 0 | 206 |
| High · 165 | Turbine | 2401 | 165.0 | 6.060 | 6.171 | 6.692 | 10.268 | 3 | 164 |
| High · 165 | Tower | 2327 | 165.0 | 6.060 | 6.163 | 6.801 | 12.324 | 2 | 163 |
| High · 165 | Dispatch | 3721 | 165.0 | 6.060 | 6.186 | 7.105 | 13.524 | 4 | 163 |
| Low | Turbine | 4391 | 301.8 | 3.315 | 4.235 | 5.231 | 10.627 | 1 | 258 |
| Low | Tower | 4937 | 350.1 | 2.810 | 3.869 | 4.951 | 7.713 | 0 | 267 |
| Low | Dispatch | 6549 | 290.4 | 3.377 | 4.583 | 5.651 | 8.824 | 1 | 227 |
| Ultra | Turbine | 3488 | 239.7 | 4.170 | 5.610 | 6.873 | 9.603 | 4 | 192 |
| Ultra | Tower | 3788 | 268.7 | 3.827 | 4.889 | 5.897 | 7.071 | 0 | 231 |
| Ultra | Dispatch | 5640 | 250.1 | 3.951 | 5.205 | 6.241 | 12.774 | 3 | 208 |
| High B | Turbine | 3751 | 257.8 | 3.953 | 5.100 | 6.025 | 9.356 | 2 | 217 |
| High B | Tower | 4103 | 291.0 | 3.501 | 4.500 | 5.376 | 8.798 | 1 | 243 |
| High B | Dispatch | 5573 | 247.1 | 3.981 | 5.183 | 6.238 | 8.961 | 1 | 211 |

Each preset ran in its own process. [FlightReview](../game/FlightReview.gd) warmed the view for 65 frames before restarting the stock line, then sampled process callbacks from the first tick at or after 650 ms until the end. [The independent checker](../tests/flight/bench_report.py) recalculates nearest-rank percentiles and the lowest number of frame completions in any full one-second window from the recorded intervals. A and B repeat High before and after the other presets. Variation between passes makes small differences between presets inconclusive.

These results cover one PC and warmed game-loop intervals. Shader startup, actual monitor presentation, physical stick latency and headset delay need separate measurements. The fixed-step demo path samples controls differently from a live transmitter. See [the input scheduling caveat](Validation.md).

## Reproducing the Windows checks

After following [Building](Building.md), use the absolute external `$work` directory and a new staged executable. Use unused tags in a fresh work area on later runs. These examples run from the checkout. The harness redirects Windows pilot data, launches the game with a Windows-only search path and writes local logs. Close other game instances before GPU or audio timing.

```powershell
$stage = Join-Path $work 'stage\proof01'
$exe = Join-Path $stage 'Kiln.exe'
python -B tests/RuntimeCheck.py --stage "$stage" --strict-paths
python -B tests/PackageAudit.py --stage "$stage" --record "$work\out\proof01.json"
python -B tools/run.py "$work" smoke --user smoke --exe "$exe" --clean-path --headless --checks --require-bf
python -B tools/run.py "$work" site --user site --exe "$exe" --clean-path --headless
python -B tools/run.py "$work" lines --user lines --exe "$exe" --clean-path --size 1920x1080 --test-lines --seconds 160
python -B tools/run.py "$work" drive --user drive --exe "$exe" --clean-path --size 1920x1080 --drive --real-audio
python -B tools/run.py "$work" save --user pair --exe "$exe" --clean-path --settings-write
python -B tools/run.py "$work" read --user pair --exe "$exe" --clean-path --headless --settings-read
python -B tools/run.py "$work" video --user video --exe "$exe" --clean-path --size 1920x1080 --video
python -B tools/run.py "$work" high --user high --exe "$exe" --clean-path --size 1920x1080 --real-audio --seconds 120 --benchmark --uncapped
python -B tests/flight/bench_report.py "$work\high" --strict
```

For the default cap, omit `--uncapped`. For the other presets add `--low` or `--ultra` and change both tag and user. The runtime checker pins specific reviewed archive and embedded digest pairs. A newly compiled App can legitimately need another pair reviewed before that check passes.

To record the same three flights, set `$ffmpeg` to an existing local FFmpeg executable with libx264 and AAC support. Reserve space for the individual frames. The encoder uses the simulator's own audio.

```powershell
python -B tools/run.py "$work" loop --user loop --exe "$exe" --clean-path --size 1920x1080 --seconds 720 --film
python -B tools/run.py "$work" dive --user dive --exe "$exe" --clean-path --size 1920x1080 --seconds 720 --film --tower
python -B tools/run.py "$work" roll --user roll --exe "$exe" --clean-path --size 1920x1080 --seconds 720 --film --dispatch
python -B tools/film.py "$work" loop dive roll --ffmpeg "$ffmpeg" --output review
```
