# FPV Sim · build ledger

## Current playable · Kiln FPV 1.6.0

Press **G** in the hangar to watch a stock line, then use **←** and **→** to jump between cues or hold **Shift** with an arrow to step a tenth of a second. Press **J** during a flight to review, retry or follow your own ghost. If Kiln asks about unsaved changes when you quit, **Esc** keeps the session open.

[First flight lesson](../docs/First-Flight.md) · [Handling checks](../docs/Handling-Release.md) · [Live recording](../docs/Live-Recording.md) · [Practice guide](../docs/Practice.md) · [Earlier 0.9.0 game](Play/0.9.0/Kiln.exe)

**Local installation only** · [Run Win64](Play/1.6.0/Kiln.exe) · [Pilot card](Play/1.6.0/Flight%20card.txt) · [Checksums](Play/1.6.0/Checksums.sha256)

### 2026-12-27 04:09 UTC · 1.6.0 · Windows release

The [Windows release](../docs/Release-1.6.md) carries forward Preview 5 with the final version label. It includes the open-prop fleet, racing, wind, Wi-Fi input, Tango II throttle calibration and Turtle Mode. See the [radio guide](../docs/Radio.md) for the separate Arm and Turtle switch sequence. The [iOS prototype](../docs/Roadmap-1.5.md#ios-flight-feasibility) is a separate milestone.

### 2026-12-26 17:10 UTC · 1.0.0 · Release installed and checked

**Play** · Start [Kiln 1.0.0](Play/1.0.0/Kiln.exe). This release adds the hangar **Watch a line** guide with cue stepping, a quit prompt that protects unsaved changes, and the first-flight lesson. Earlier packages remain in place.

**Package** · The clean `release100` build was promoted to `outputs/Play/1.0.0` and 31 files were verified. `Kiln.exe` is 104,544,768 bytes, built 26 December 2026 at 10:44 CT, SHA-256 `582330ed96d4981bc408e6db5cf2c46033c5e46c43254f229a6ab1ee1711f9eb`. `Kiln.pck` is `56a5b88fd8dcb858`, host `b657b582503616af` and virtual firmware `9d0dfd22ec2c9821`.

**Verified** · Rendered Harbour endurance passed: 171,500 ms, 3,833.108 m, 28,298 frames, 164.997 fps, p99 7.337 ms, maximum 9.940 ms, 7 intervals over 8.33 ms, 0 drops and 0 audio skips. Rendered Quay ghost passed: reference p99 6.916 ms and maximum 7.431 ms; chase p99 7.137 ms and maximum 9.599 ms; ghost in frustum for 2,101 of 2,476 frames; 0 drops and 0 skips. ExitReview passed 11 exits and 11 restarts. The staged executable passed video/sensor (26 checks), practice save 77 and restart 18, controller save 91 and restart 7, parts save 79 and restart 24, maps 955, delay 69,244 and lighting 982. The installed copy passed the headless smoke check (`KILN_CHECK PASS`, perimeter 45 checks, 0 failures), the rendered 1080p video/WASAPI check (26 checks) and practice save 77 and restart 18.

**Survey** · At 1920 × 1080 High with WASAPI and a 165 fps cap, 150,508 warm intervals across the six areas had a median of 6.063 ms, p95 7.369 ms, p99 8.592 ms and a peak of 18.385 ms. 2,176 intervals were over 8.33 ms and 1 over 16.67 ms, almost all on the long Estuary routes. No dropped simulation ticks, clamped time, contacts or sampled audio skips.

| Area | Load, ms | Frames | P99, ms | Maximum, ms | Over 8.33 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Northbank | 5,624.7 | 8,449 | 6.161 | 7.402 | 0 |
| Tideway | 4,989.2 | 6,766 | 6.306 | 11.392 | 2 |
| Mesa | 5,010.7 | 6,123 | 6.253 | 7.721 | 0 |
| Meridian | 5,389.3 | 5,248 | 6.349 | 7.735 | 0 |
| Violet | 5,058.0 | 5,974 | 6.513 | 7.878 | 0 |
| Estuary | 6,719.7 | 117,948 | 8.822 | 18.385 | 2,174 |

**Open** · The staged `--test-lines` run was started headless and printed no `KILN_LINES` completion, so the runner failed it. It was not repeated at 1920 × 1080, which is how [the release checks](../docs/Release.md) run it. Controller and keyboard tests use synthetic input. Physical Tango 2 USB input and real five-inch flight feel remain unverified.

## Earlier playable · Kiln FPV 0.9.0

Press **J** during a flight, drag back along the throttle trace and choose **Retry here**. Press **Esc** when it pauses, center the controls and wait for the arm prompt to take over. **Mark spot** creates a new ground start below the selected moment. Save a flight from a named pad and choose **Use ghost**, then reset to chase it. Recordings stay on this PC.

[Practice guide](../docs/Practice.md) · [Windows report](../docs/Practice-Release.md) · [Six previews](Previews/0.9.0/) · [Four-kilometre crossings](Footage/Longshore-0.8.2.mp4) · [Earlier 0.8.2 game](Play/0.8.2/Kiln.exe)

**Local installation only** · [Run Win64](Play/0.9.0/Kiln.exe) · [Pilot card](Play/0.9.0/Flight%20card.txt) · [Checksums](Play/0.9.0/Checksums.sha256)

### 2026-12-26 13:51 UTC · 0.9.0 · Practice installed and checked

**Play** · Start [Kiln 0.9.0](Play/0.9.0/Kiln.exe) and press **J** after a flight. Review up to two minutes, retry an earlier input, mark a surface for a fresh launch or follow your own ghost. [Six views](Previews/0.9.0/) are from candidate A. The only game source change in installed B was the rendered exit handler. Earlier packages remain in place. [Practice controls and limits](../docs/Practice.md).

**Shutdown** · The first package stalled twice after reporting a successful video check. Candidate B synchronizes pending rendering and waits until a low-priority task can run. This addresses a possible worker shutdown race. The exact waiting engine call in A was not identified. The [regression](../docs/Shutdown-Review.md) passed 34 video runs, 10 other rendered exercises, 24 headless starts in groups of four and four exit and reopen pairs. One additional profile with a long path produced a shader-cache error and was repeated with a shorter path. The ordinary launcher now requires fresh output, the expected test result and a normal exit.

**Verified B** · The host `96a38a0ac4c44e77`, virtual controller `852049740fafd835`, pack `d59a1b1003ee9827` and export `fb21d68fc88302c6` matched the audit. All 159 inputs, 30 staged files and 286 packed entries matched. The installed copy passed its [Windows checks](../docs/Practice-Release.md). At 1920 × 1080 High with WASAPI and a 165 fps cap, 153,614 warm intervals across the six areas had a median of 6.060 ms, p95 6.083 ms, p99 6.183 ms and a peak of 14.784 ms. No dropped simulation ticks, clamped time or sampled audio skips. All 17 native flights matched within 0.063 mm over 941,950 steps. The earlier warning timing difference remains documented in [Battery replay](../docs/Battery-Replay.md).

**Status** · Controller and keyboard tests use synthetic input. No pilot files, attached equipment or real aircraft measurements were used. Local activity, GitHub reports and the proposal inbox were checked. The contributor tracer remains separate. Next are guided first flights, clearer warnings on exit, release input and recovery tests, and another clean source build.

## Earlier playable · Kiln FPV 0.8.2

Press **M → Estuary Quays → 5** to fly North passage from Airfield, or **6** for South passage from Gardens. **Tab** changes playback speed and **Enter** hands you a fresh aircraft at the start, disarmed. **1–4** revisit the earlier flights. Choose Terminus for the station or Highland for cliffside flying.

[Longshore map and timings](../docs/Sound.md) · [Both crossings](../docs/SoundCrossing.md) · [15 previews](Previews/0.8.2/) · [Harbour film](Footage/Harbour-Run-0.8.1.mp4) · [Earlier 2 km game](Play/0.8.1/Kiln.exe)

**Local installation only** · [Run Win64](Play/0.8.2/Kiln.exe) · [Pilot card](Play/0.8.2/Flight%20card.txt) · [Checksums](Play/0.8.2/Checksums.sha256)

### 2026-12-26 13:10 UTC · 0.9.0 A · Flight survey passed, repeatable exit failure

**Hold A** · The sensor exercise again completed 26 assertions and all eight images, then stalled after printing success. It reached the runner timeout on the third fresh profile after two normal exits. That instance had no other tests running. A matching symptom in the first run showed the main engine thread waiting, the virtual controller unloaded and the worker threads asleep. [Godot's low-priority queue issue](https://github.com/godotengine/godot/issues/126038) is a possible explanation. The production hangar and a sensor test that returns there just before exiting both need review. [0.8.2](Play/0.8.2/Kiln.exe) remains installed.

**Results** · All 114 checks across 17 guide flights passed at 1920 × 1080 High, 165 fps cap. 153,616 warm intervals, median 6.060 ms, p95 6.083 ms, p99 6.184 ms, maximum 12.019 ms. 9 above 8.33 ms, 0 above 16.67 ms. No measured audio skips, dropped ticks, impacts or clamped replay time. The 941,950-step native replay passed. Flight QA reproduced the controller input and output bytes across all 17. The expanded project passed the complete practice suite, including 267,059 retry assertions. The stricter test launcher accepted 21 pairs of completed logs, refused an incomplete video log and rejected a real headless map-only exit in place of a requested pilot test. Rerunning on the same tag protected the previous logs.

**Next** · The lead is repeating the unmodified case and comparing shutdown changes. Optics QA is independently reviewing the final rendered frame and engine queue. Flight QA is checking measured package results. Local and public reports were reviewed and the private proposal inbox was empty. Retest a new candidate before installation.

### 2026-12-26 12:47 UTC · 0.9.0 A · Practice staged, shutdown retest open

**Candidate A** · [Practice](../docs/Practice.md) adds two minutes of local playback, retry at recorded command boundaries, 24 launch spots and a previous-flight ghost. [Six previews](Previews/0.9.0/) show the exported menus and a 1.27 m chase. Pack `b539061e5ac2e499`, host `96a38a0ac4c44e77`, controller `852049740fafd835` and record `d2e9e426af005cdb` matched 159 export inputs, 30 staged files and 286 archive members. Independent Flight QA matched the 73 compiled scripts to their inputs, checked the controller exports and found all nine practice resources reachable.

**Tested** · The export passed 77 practice checks and 18 on reopen, including restoring the current flight after deleting the saved copy. The controller passed 91 and 7, parts 79 and 24, settings 41 and 65, the delay lab 69,185, the Northbank exercise 142 and the map tour 553. Isolation refused 46 unsafe starts while retaining all 235 synthetic files. Source tests passed 119,004 menu checks and 851 cross-sensor checks. The video clock and receiver origin now follow the restored moment. Mock radio integration passed 390 checks, App access passed 136 with a simulated link and map transitions passed 217. Two older test fixtures needed updates to send a tagged click and use the Battery tab.

**Observed exception** · One video process printed all 26 passes then remained in an engine wait after the virtual controller had already unloaded. The lead stopped only the stalled test process. Two further runs exited normally, one with verbose Vulkan loader notices. Shutdown repetition remains a gate before promotion. A [5 Hz voltage check](../docs/Battery-Replay.md) can observe a five-millisecond dip in Mesa depending on prior guide order. Motion, charge and all controller fields match for a fixed schedule. Keep that scheduling behavior and compare warnings from fresh controller starts.

**Next** · Measure all 17 guides in a quiet graphics slot, compare the recorded endpoints with native simulation and exercise normal shutdown repeatedly. Independent package QA is paused for the timing window. Local reports and the public project feed were checked. The open contributor conversation has no new branch to integrate. The current playable remains 0.8.2.

### 2026-12-26 12:29 UTC · 0.9 · Practice flight, recovery and camera checks

**Watch [Longshore in both directions](Footage/Longshore-0.8.2.mp4)** · North passage in sun and South passage at blue hour from the installed 0.8.2 game. The combined 1080p60 film decoded to 20,352 frames and 16,281,600 stereo sample pairs in 339.2 seconds. The local copy matched SHA-256 `f35b33c5d89b69fe`. The [0.8.2 source](https://github.com/cjchaffin/fpv-sim/tree/agent/longshore-082) also passed a clean checkout with 60 tests and 25 notices.

**Practice development build** · The new flight library can save a clip, reopen it after a restart, mark a launch point, select a ghost and return to an earlier control sample. On host `96a38a0a` and virtual controller `85204974`, a clean profile passed 69 live checks and 18 after closing and reopening the game. The chase put the ghost 1.27 m ahead in the rendered 16:9, 4:3 and 21:9 views. A retry keeps the pilot's simulated receiver at the launch point. A second reset retains the last actual flight. The [map check](../docs/Practice-Maps.md) covered an unavailable map and the [input check](../docs/Practice-Input.md) covered both virtual controllers.

**Recovery** · Testing found that a blocked save in the 0.9 prototype could overwrite an externally replaced tune on close. The rebuilt controller checks the original file and the host checks the tune and both display banks. Repeating the interrupted saves, including a replacement with the same byte length, passed 428 profile checks and 26 cold resets. Separate 256-cycle tests showed no handle or private memory growth after warm-up. These were synthetic local files. Simultaneous writers are unsupported.

**Open checks** · The standard 17-guide sequence matched all 177,086,600 virtual controller input and output bytes against 0.8.2. Reordering warm guide resets changed a 200 ms battery warning on Mesa without changing flight, charge or motor values. Flight QA and firmware review are isolating that observation. Camera return across sensors and clean build instructions are under independent review. The next gate is the full staged game, including performance and recovery. The installed playable remains 0.8.2.

The public dashboard and local reports were reconciled. No new contributor PR or outstanding proposal appeared at this check. Nathan's live trail is still a separate contribution.

### 2026-12-26 12:02 UTC · 0.8.2 · Longshore delivered, 4 km selected for 1.0

**Kiln 0.8.2 B** adds four districts to Estuary Quays. Across the simulator, the flight chooser offers 39 starts and 17 guided flights in six locations. The 4 km square holds 682 tested lines, or 42.625 per square kilometre. The northern and southern passages cross 3.8 km in opposite directions on fresh stock packs. They finished with 24.10% and 24.98% remaining. All 200,058 frame comparisons across seven clocks matched. The [crossing guide](../docs/SoundCrossing.md) includes the signs, timed splits and approach views.

**Verification** · Repeated checks of the export and the installation matched all 150 inputs, 30 output files, 269 pack entries, 25 notices and 31 installed checksums. The package uses pack `89e5f91e066012ab`, host `c1cddc08cd308799` and virtual controller `513e0892743b55c7`. All 17 native replays reached their reported finish within 0.063 mm over 941,950 simulation steps. No contact occurred after lifting away from the pad. The installed copy passed the 91 setup and seven reopen checks, 79 parts checks and 24 on restart, 69,185 delay checks, a flight and reset with zero WASAPI skips at 48 kHz, all 1,461 Estuary probes and 12 starts. Tests used synthetic inputs and disposable profiles.

**[Performance](../docs/Sound.md)** · All 17 guides measured 165.0 fps at 1920 × 1080 High on this PC. The 153,616 warm process intervals measured 6.060 ms median, 6.082 ms p95, 6.184 ms p99 and 10.639 ms maximum. Five exceeded 8.33 ms. The longest came at 34.569 s on Harbour run. None exceeded 16.67 ms. No simulation drops, clamped time, impacts or sampled skips. The 4 km map took 6.493 s to load. Peak working set was 1,957.0 MiB and private memory 3,458.6 MiB.

**Size decision** · Keep this 4 km square for 1.0. The four flights shared with 0.8.1 used an additional 355.8 MiB working and 691.3 MiB private memory at their observed peaks. On this hardware their p99 frame intervals grew by at most 0.040 ms. The [8 km assessment](../docs/Endurance.md) found too little margin on the stock pack and the wider map would need streamed content. No 8 km map was built. Earlier games are retained.

**Next** · Record both passages from the installation, integrate the local practice tools and test recovery on synthetic profiles. The current public tracer discussion is with Nathan on [issue 4](https://github.com/cjchaffin/fpv-sim/issues/4). PRs 3 and 6 remain open. The original shared contributor base is still available. The two public dashboard checks remain visible. No outstanding idea was waiting. Physical pilot comparison is still open.

## Earlier playable · Kiln FPV 0.8.1

Press **M → Estuary Quays → 4** for the entire harbour in 171.5 seconds. **Tab** changes speed and **Enter** lets you try the same launch, disarmed. The four new pads are Drydock, Sea gate, Grandstand and Headland. Choose **1**, **2** or **3** for one of the three earlier guides.

[Flight locations](../docs/Locations.md) · [Outer harbour and measurements](../docs/Outer-Harbour.md) · [Harbour run](../docs/HarbourRun.md) · [1080p screenshots](Previews/0.8.1/) · [Previous 1 km release](Play/0.8.0/Kiln.exe)

**Local installation only** · [Run Win64](Play/0.8.1/Kiln.exe) · [Pilot card](Play/0.8.1/Flight%20card.txt) · [Checksums](Play/0.8.1/Checksums.sha256)

### 2026-12-26 11:42 UTC · 0.8.2 B · Packaged flight and visual checks

The next playable is still under test. The compressed game pack is 504,660,416 bytes and fits the existing 512 MiB limit. Godot and an independent reader both recovered all 301,989,888 lighting samples exactly. The pack matched 150 export inputs and 30 staged outputs. All 269 internal entries passed. The module metadata still says five locations. The actual selector, menus, data, light fields and collision checks cover six. Update the nonvisual description with the next source change.

The first standalone replay overlapped the clean import. The test correctly failed on an unavailable sky dependency. After export, all six route checkers passed. The 4 km pair alone matched 200,058 scheduled frames. All 17 native flights ran with launch support only. Godot passed 588 launch checks, 107,376 layout assertions, 260 swap checks including the added Estuary case, 42 guarded starts, 667 rendered map checks and 69,185 latency assertions. The [15 selected previews](Previews/0.8.2) show the new districts, guide prompts and latency comparison. We reviewed 27 district viewpoints in two light settings. The performance survey and installation remain open.

The endurance comparison reproduced 283 simulator trials twice. At 14 m/s, a stock 7.8 km flight left 20.35% after settling, dropping to 19.79% with five extra seconds of hover. The faster 26 m/s trial ran out before arrival. Holding at 4 km is the leading option pending the memory and performance results. The next work on retry and ghost timing stays separate from the export. No open pull request changed in this review.

### 2026-12-26 11:31 UTC · 0.8.2 · Longshore flight checks and export budget

**Playable** · [0.8.1](Play/0.8.1/Kiln.exe) is unchanged. [Harbour run](Footage/Harbour-Run-0.8.1.mp4) contains all 10,290 1080p60 frames of the 171.5 s flight and 48 kHz stereo motor sound. We verified playback and timing. The [source topic](https://github.com/cjchaffin/fpv-sim/tree/agent/harbour-081) passed an independent clean checkout. PRs 3 and 6 remain open. The tracer author has the extended guide for testing, and the original contributor base remains available.

**4 × 4 km trial** · Airfield, Gardens, Terminus and Highland connect to the harbour. The two required seeds each passed 12,256 sweeps across 682 distinct lines. The launch set has 39 pads across six maps. The two new routes contain 339,200 milliseconds of stick input. Both reached the far end with at least 24% remaining. Dispatch repeated the seven playback schedules on two hosts and verified all 34 sightlines and six interruptions. Independent flight QA reports no airborne strikes or prop corrections across all 17 routes. We still need to see the final signs and transitions, time each route in the exported game and compare load time and memory against the 2 km build.

**Packaging decision** · The raw export exceeded the existing 512 MiB single-file limit at 743,385,024 bytes. Kept that guard. Each of 42 light planes now compresses separately, preserving every sample. A local round trip reduced 301,989,904 bytes to 63,264,674. Candidate B must also reproduce the decoded field inside the engine and pass the full installation tests. The original bake remains available for independent comparison.

**After Longshore** · Review the cost and realistic in-game range before deciding on a wider area. Recorder, saved starts, ghost and restart work is isolated until the map build has its own public source snapshot. No physical controller or pilot profile involved.

### 2026-12-26 10:59 UTC · 0.8.1 · Harbour run delivered and measured

**Kiln 0.8.1 A** joins four new approaches to Estuary Quays, with 35 starts and 15 guides across the simulator. The [harbour](../docs/Outer-Harbour.md) holds 167 separately checked flight paths in 4 km², up from 38 per km² on the first map. The 2,048 m light field, the continuous double stripe and the lowered area label passed the second visual pass. Maps, kits and the pilot menus passed 483 + 3, 272 and 98,464 rendered or layout checks respectively. The controller, daylight and delay checks passed on the package. All 148 inputs and 30 files were verified. Pack `bbbb79ca2d6f7035` uses host `7067ed8411fee139` and controller `513e0892743b55c7`.

At 1920 × 1080 High on the RTX 4070 Ti, all 15 guides ran at the 165 fps cap. The 97,859 warm intervals measured 6.060 ms median, 6.081 ms p95, 6.169 ms p99 and 11.855 ms maximum. 1 exceeded 8.33 ms and 0 exceeded 16.67 ms. No dropped steps, replay clamps, impacts or sampled audio skips. The one outlier came at 30.628 s in Fan bridge. The long Harbour guide peaked at 6.741 ms. Estuary loaded in 5.354 s. Its observed process peaks were 1,601.2 MiB working and 2,767.3 MiB private. The comparison used all fourteen matched flights. The new crossing was measured separately.

A fresh local installation passed checksums on 31 files, both runtime audits, all eight Estuary starts, 91 controller setup and 7 reopen checks, 79 parts checks and 24 on restart, 69,163 delay checks and a WASAPI takeoff and reset at 48 kHz without skips. The [previews](Previews/0.8.1/) include ten packaged frames and four labelled design views from the final imported site. Earlier editions are retained.

The [native audit](../docs/Harbour-Contacts.md) counted 7,247 pad supports in 602,750 simulation ticks with no later contact or prop strikes. Three forced flight resets during Harbour run recovered every opening sample. The virtual Acro change leaves assisted-mode rewind and the battery indication phase to the separate 0.9 controller work.

**Practice** · The two separate drafts passed 647 recording checks and 1,134 saved-start checks. All eight harbour pads are recognized. No pilot profile was read. They remain in isolation until the world scale decision. Nathan's tracer is still separate. The public board retains its two dashboard checks. #3 and #6 remain open. No new ideas were waiting.

**Next** · Test two full crossings on separate packs. Compare the four Estuary controls against a larger area and keep monitoring fan bridge. Check the budget for lighting, memory and workload before deciding on that scale. Real handling comparisons still need pilot measurements.

## Earlier playable · Kiln FPV 0.8.0

Press **M**, choose **Estuary Quays** and press **1** for Quay circuit. **2** is a fast return through Fan bridge. **3** flies Beacon reach to both ends of the waterfront. Use **Tab** for half speed and **Enter** to try the same launch with your own aircraft, disarmed.

[Flight locations](../docs/Locations.md) · [All 38 paths](../docs/Estuary.md) · [Validation](../docs/Connected-World.md) · [Screenshots](Previews/0.8.0/) · [Previous Workbench build](Play/0.7.0/Kiln.exe)

**Local installation only** · [Run Win64](Play/0.8.0/Kiln.exe) · [Pilot card](Play/0.8.0/Flight%20card.txt) · [Checksums](Play/0.8.0/Checksums.sha256)

### 2026-12-26 10:33 UTC · Three Estuary flights filmed and reset drift isolated

[Watch all three Estuary lines](Footage/Estuary-0.8.0.mp4) in sun, cloud and blue hour. The installed 0.8.0 package generated 13,608 frames at 1920 × 1080, 60 fps and 48 kHz stereo. The 226.8 s movie passed full video and audio decode. I reviewed samples through the bridges, turns and largest changes in frame luminance and verified the copy by SHA-256, starting `85852ab400adef0a`. Source and docs are on [agent/connected-080](https://github.com/cjchaffin/fpv-sim/tree/5139f42cd4052e8c0235359b2e3b0f341a04c98c). A fresh clone passed the flight report checks. The executable remains local.

The **0.8.1 development import** now joins Drydock, Sea gate, the Grandstand and Headland to the four central quays. The second design pass had 302,294 solid triangles. All 391 launch and route probes and eight pad checks passed, followed by 405 headless map checks. The two lighting passes exposed small mooring, structural and sign issues. A trim pass and a menu footer and notice correction are in progress. The 51 survey checks passed in isolation. Full-scale timing and memory comparisons await the staged game.

Interrupting the new Harbour run at 76.5 s exposed 14.26 m of drift by the finish. A stale yaw feedforward sum changed one motor at tick 1,888. [Reinitialising the stick filters](../docs/Acro-Reset.md) during existing virtual startup restored physical flight and targets on 2,935,947 simulated ticks across 15 lines. All 27 interrupted Harbour checks repeated, including 101,149 frame pose samples in the separate schedule test. The 200 ms battery alert sampling phase and previously observed assisted-mode retry differences are separate limitations. Preserve the tested controller shutdown and cold replay work for 0.9.

The lead checked the local reports and public dashboard. Two public reporting tests remain green. No new contribution was open beyond the existing reviews on #3 and #6. The tracer assignment remains separate. No proposals were waiting. Next, freeze geometry, verify the rebuilt controller, inspect all four flights and measure the new footprint against the installed 1 km baseline.

### 2026-12-26 10:13 UTC · Estuary Quays package installed

**0.8.0 candidate B** · Installed alongside all previous builds. [Measured flights and the scale decision](../docs/Connected-World.md) cover the six Windows runs and each of Estuary’s 14 timed sections. No live pilot data or physical devices were used.

- Six areas, 31 launches and 14 stock guides. The three Estuary recordings ran through the actual virtual controller with 119,255 frame comparisons. [Native contact checks](../docs/Estuary-Contacts.md) found 6,746 launch support passes over 431,250 ticks. No airborne impacts or propeller braking. A synthetic one-minute pad check on the A import passed 512 assertions. The only source change to B was the weather shader to improve the overhead chart near Foundry quay.
- At High, 1920 × 1080, the i5-13600K and RTX 4070 Ti held the 165 fps limit on every flight. Median, p95, p99 and maximum warm frame intervals were 6.060, 6.084, 6.195 and 7.721 ms. No dropped steps, clamps or sampled audio skips across 69,661 intervals. Estuary loaded in 4.873 s and peaked at 1,601 MiB working set and 2,823.5 MiB private.
- Pack `f65964f12e4a5bc9`, host `eb96cc6c3917dc84`, virtual firmware `6d6a2959312e55c3`. Audited 147 inputs, 30 staged files, 263 packed entries and 31 installed checksums. In B, 379 displayed map checks plus 3 reopen checks, 69,152 delay checks, 1,111 displayed light checks plus 17 restarts, 92,900 layout assertions and 42 isolated startup guards passed. The installed program passed the controller and Workbench save and restart tests, with 91 + 7 and 79 + 24 checks respectively. The keyboard fixture took off, pitched and reset in 42.437 ms with no sampled WASAPI skips. The installed Estuary check verified all 93 probes and 4 pads.
- GitHub still has the two earlier reviews open. The latency change is merged. Nathan is working separately on live trails against the virtual controller topic. The public activity channel retains its two dashboard checks. Local handoffs and active expansion roles are recorded here. No private reports were published.
- **Next** · Four district prototypes and the wider light field are underway. Keep the fixed 1 km flight, add a longer return, measure the combined 2 km square and decide on the next scale from those results. The larger map is experimental. Rewind and DVR integration await that review. Matched real flight data remains outstanding.

## Earlier playable · Kiln FPV 0.7.0

Press **B** for Workbench and select **Frame**. Press **P**, choose **Dash X 212**, then **Tab** to compare. Press **Ctrl+D** to fit the parts to a copy. Press **C** in Workbench to compare the two aircraft.

[Workbench guide](../docs/Workbench.md) · [Validation](../docs/Workshop-Release.md) · [Screenshots](Previews/0.7.0/) · [Previous daylight build](Play/0.6.0/Kiln.exe)

**Local installation only** · [Run Win64](Play/0.7.0/Kiln.exe) · [Pilot card](Play/0.7.0/Flight%20card.txt) · [Checksums](Play/0.7.0/Checksums.sha256)

### 2026-12-26 09:52 UTC · Estuary joins six packaged locations

**Installed build** · 0.7.0 remains current. Source topic `agent/workbench-070` at `0e06f025` passed a separate signed-out checkout test. The dashboard feed has two earlier reporting tests. GitHub still shows #3 and #6 open. The first latency PR is merged. Nathan confirmed his follow-up live trail work against the virtual controller branch. No new submission at this check.

**Flight area** · The team combined four waterfronts in a single kilometre square. The final 15e621ca mesh contains 78,924 contact triangles. Nine seeds passed 19,944 line sweeps and 1,008 additional waterfront clearances. The 38 counted lines exclude reverse passes. Two coastal regression runs kept all original collision surfaces. Repeated light bakes match and the five earlier maps retain their original light fields. Reviewed late sun, cloud and blue hour at flight height and above the water.

**0.8.0 A** · Staged package `ce654cc4233d6d64`, host `eb96cc6c3917dc84`, virtual firmware `6d6a2959312e55c3`. The combined development import passed three Estuary playback fixtures with 119,255 scheduled samples. Beacon reach went 57.561 seconds outside the old horizontal bounds. The independent native replay passed 14 flights and 431,250 one-millisecond ticks without post-launch contact or rotor reduction. The development pilot layout passed 92,900 assertions.

**Next** · Finish packaged controls, picture, pilot and route checks. Measure the loop and crossings with the same 1080p timing and memory survey used for 0.7. Test a larger region only after reviewing the results. The practice team has isolated controller ownership and audit prototypes. Rewind is still a host integration task. Real-aircraft reference data is still absent.

### 2026-12-26 09:28 UTC · Workbench package installed

**0.7.0 candidate C** is installed. See the [Workbench report](../docs/Workshop-Release.md) for the component tests, measured flights and known limits. Pack hash prefix `0315fbd3656f748a`. All earlier builds remain available locally.

- The Workbench now has 68 options in 16 slots, including 21 new modeled components. Preview a complete compatible change, review weight and power consequences, and try it on a copy. The simulator remembers two video kits and each lens view. All 2,592 earlier build specifications matched. 18,630 compatible combinations climbed at full throttle. Some 4S combinations have insufficient margin at a 50% motor limit.
- The 606.1 g 4S build held still from 2 to 60 seconds, then gained 1.607 m in 400 ms at 70% throttle. Its original controller file stayed unchanged. The installed game passed all 31 checksums. The installed copy passed the flight, controller, parts, restart and delay checks. Keyboard reset took 42.979 ms. The Windows audio test recorded no skips during steady flight or either paused readback.
- Candidate A exposed an obsolete video test assumption. Candidate B sometimes stalled on test exit. C opens the latency lab without three hidden cameras and waits for the mixer queue to release. Six fresh alternating aspect-ratio runs passed and exited normally. The earlier stall's exact cause remains uncertain.
- Five maps and 11 routes matched the 0.6 ticks and printed positions. All 32,558 warm intervals were at most 7.016 ms, with zero simulation drops, clamped time, impacts or sampled audio skips. At 1920 × 1080 High with the 165 fps cap, Tideway showed the largest increase in peak private memory at 42.5 MiB. Violet took 173 ms longer to load on this run.
- The isolated Estuary map, two new flight tapes, extended benchmark parser and sky bake are ready for integration. No expansion decision before the return and fast crossing tests. A separate opt-in controller prototype repeated the same outputs and released its handles. Its game integration remains open. Nathan's tracer base is unchanged. Public reports still cover the two dashboard tests. The team is checking a full crossing beyond the old 255 m boundary and preparing the audit for the new controller interface.

## Earlier playable · Kiln FPV 0.6.0

Choose **Settings → Daylight → Blue hour**. Open the map with **M**, switch to **Red Mesa** with **Tab**, and press **1** for Double arch. For the night comparison choose **Violet City**, return to **Settings → Latency lab → Neon chute** and select **15 ms**.

[Lighting](../docs/Lighting.md) · [Test report](../docs/Environment-Release.md) · [Screenshots](Previews/0.6.0/) · [Previous controller build](Play/0.5.0/Kiln.exe)

**Local installation only** · [Run Win64](Play/0.6.0/Kiln.exe) · [Pilot card](Play/0.6.0/Flight%20card.txt) · [Checksums](Play/0.6.0/Checksums.sha256)

### 2026-12-26 08:57 UTC · Workbench and launch integration

**Candidate work for 0.7.0.** Reviewed all 68 options at four menu sizes. The Workbench now shows each modeled component, its source class, related changes and any Match values a change would clear. Tab compares both versions. Apply to copy keeps the original aircraft and tune. Each aircraft recalls its last HD and analog accessories and separate lens settings. The 0.6.0 folder remains the current playable while export checks run.

**What ran.** Host 26898D97A942491A with virtual controller 6D6A2959312E55C3. The integrated 15-fixture panel runner passed 580,010 assertions, the menu regression passed 83,084 and radio integration passed 390. Save recovery passed 223 checks, including reopening the previous controller after blocking a layout write. Two historical writers produced full 32-aircraft test hangars. The 0.7 reader preserved untouched generations and all 96 source markers. A late failed replacement can leave a staging file. Reopening ignores it and a successful retry replaces it.

**Flight.** Checked 18,630 compatible assemblies, 2,592 legacy fixtures and the 5.2-inch rotor support hull. Corrected the lower pad sweep and opted into a stationary hold for level, still-air pad launches. Excluded demos and arbitrary poses. An integrated 606.1 g 4S copy on the new hull held its settled position through one minute and climbed 1.607 m after arming and a 400 ms 70% pulse. The voltage display now waits for a fresh reading after controller calibration. Both the first run and restart showed 16.8 V before arming. This is synthetic evidence.

**Parallel work.** The public daylight topic is available at f19514b5 and the contributor review has the follow-up on the selected delay outline. The two dashboard reports still cover reporting infrastructure. The next Estuary gate needs real flight and timing evidence. A separate rewind study found exact replay on fresh controller images, but repeatedly unloading the existing library leaks memory and handles. No experimental reload ships in this candidate. Check shutdown, ownership and divergence before enabling retries.

### 2026-12-26 08:35 UTC · Daylight package installed

**0.6.0 candidate C** is installed. The [environment report](../docs/Environment-Release.md) includes the [reproducible benchmarks](../docs/Survey.md), capture procedure and performance trade-offs. The pack hash begins with `5952beef3604b110`. Earlier local packages remain intact.

- The Windows stage passed 245 map, 142 flight, 69,116 delay and 22 video checks plus controller and settings reopen tests. The installed copy passed all 31 checksums, flight and delay checks, 91 controller checks and seven after restarting. Each display shape passed 449 light checks plus six on reopen. The installed keyboard reset took 43.011 ms. Audio skips stayed at zero during the two steady windows and two paused screenshot readbacks.
- All eleven routes matched the prior ticks and printed endpoints with no simulation drops, clamps, impacts or sampled audio skips. 1920 × 1080 High, 165 fps cap. The longest warmed frame took 7.483 ms. Peak private bytes at Tideway rose by 209.6 MiB. In four Red Mesa clips the 1,038 frames per run matched on ten telemetry fields with identical stereo motor tracks. The 15 ms amber pose on Neon chute now has a dark outline.
- The independent review confirmed the raw measurements. A strict comparison now rejects reports missing the sky on versions from 0.6 and rejects partial flight footage. The public reporting channel contained the two existing dashboard checks. No change to the tracer contributor's starting branch.
- Next integrate the 0.7 part preview, saved video kits and pad stability. The kilometre map, flight recorder and rewind are separate prototypes. Cold assisted replay matched the test inputs, but repeated switches on an existing controller image can differ. Keep that work isolated.

## Earlier playable · Kiln FPV 0.5.0

Open **Controller → Presets & CLI → Cinematic → Apply to copy**. Assign Angle to Mid in Modes, save and switch between Acro and Angle with **7** and **8**. In Workbench press **M** to compare aircraft weight and pack settings. With the aircraft disarmed, hold **Space + Q + W** for 0.8 s to tune in goggles.

[Controller guide](../docs/Controller.md) · [What changed and how it ran](../docs/Controller-Release.md) · [Eleven guided flights](../docs/Controller-Flights.md) · [Previous night build](Play/0.4.4-night/Kiln.exe)

**Local installation only** · [Run Win64](Play/0.5.0/Kiln.exe) · [Pilot card](Play/0.5.0/Flight%20card.txt) · [Checksums](Play/0.5.0/Checksums.sha256)

### 2026-12-26 08:23 UTC · Inspecting daylight at flight speed

0.6.0 candidate C has pack `5952beef3604b110`, the same host and virtual firmware as 0.5, and 138 exported inputs. [Neon chute](../docs/Delay-Review.md) has a high-contrast silhouette at the contributor's 15 ms test point. The source 4:3 run and headless package each passed 69,116 delay checks. The packaged controller, lighting preference and location all reopened in fresh processes. The isolation test protected 195 synthetic files. The pilot script passed 59,931 checks.

The [motion check](../docs/Sky-Review.md) compares the Red Mesa arch and trestle on matched HD and analog trajectories. The revised memory sampler has 14 passing tests, including the inconsistent counters that stopped candidate B. Compare C to the original 0.5.0 baseline before delivery. The 0.7 airframe and 0.9 rewind work remains in isolation. Randomized virtual switch transitions still need investigation before releasing a replay feature. No hardware or real flight data was used.

### 2026-12-26 08:11 UTC · Daylight review and flight rehearsal

[0.5.0](Play/0.5.0/Kiln.exe) is the installed release. Its [source at 66d5dec](https://github.com/cjchaffin/fpv-sim/tree/agent/virtual-controller-050) passed a fresh signed-out checkout, 47 flight report tests and the source audit. [The contributor review](https://github.com/cjchaffin/fpv-sim/pull/6#issuecomment-8088159903) confirmed the Neon chute freeze, bridge exit and original settings on return. [A follow-up contribution](https://github.com/cjchaffin/fpv-sim/issues/4#issuecomment-8088227418) will use the virtual controller branch for local live tracers. The lead owns the hotkeys and integration.

- The [daylight comparison](../docs/Sky-Review.md) covers 136 stills including revised glass, garage markings and water. Actual guided inputs provided another 31 HD and analog pairs. An audio test now saves the frame after pausing. Both readbacks and the two steady windows reported zero skips on the development host.
- Windows 0.6.0 A `1a0b93dfefdeff7f` passed its location, delay and controller tests but failed to restore Blue hour. JSON had returned the stored setting as a float. The corrected reader passed 356 lighting checks and six after reopen before building B `ac7a16d885cc3b06`.
- The B survey recorded five flights on two maps with zero simulated drops or skipped buffers. The memory audit stopped at Tideway. The current working set at 1.256 s exceeded the reported process peak by one 4,096-byte page. Keep that run as incomplete. Recheck the Windows counters at acquisition and repeat every area. No 0.6 candidate has been installed.
- The 0.7 parts and 0.9 practice drafts remain isolated. The 5.2-inch hull adjustment passed the extended matrix. Check long waits on a launch surface and flag insufficient thrust on low motor settings. The DVR retry refused an assisted-flight mismatch as intended. Verify the remaining virtual reset state before integrating it.

### 2026-12-26 07:45 UTC · Controller and aircraft build installed

The verified Windows package is **0.5.0**, candidate B. Its game pack starts with `abcc98d0900062d2`, host `3ba1613c4da2f199` and virtual controller `6d6a2959312e55c3`. The [release checks](../docs/Controller-Release.md) include timings, memory, known limitations and repeat instructions. All earlier packages remain available.

- All nine controller areas passed their integrated checks. The installed game passed 31 checksum entries, 91 write and seven reopen assertions, the 69,096-check delay suite and a keyboard flight. The packaged official App served 409 matching resources over loopback. A fresh process reopened both OSD banks and a changed tune. The browser UI remains untested in this pass.
- The [independent audit](../docs/Controller-Flights.md) matched all eleven stock lines and checked 44 transitions to and from assisted aircraft. At 1920 × 1080 High, all eleven runs reported 165.0 fps. The slowest warmed frame was 7.815 ms across 32,559 intervals. The five-map survey showed zero impacts, drops, clamps or sampled audio skips.
- The separate installed keyboard check measured a 42.341 ms reset. Steady audio had no skips. Synchronous screenshot output after reset coincided with 153 skips. Isolate capture overhead from flight in the next instrumentation pass. Controller and flight inputs were synthetic. Matched pilot data is still outstanding.
- [Violet City](https://github.com/cjchaffin/fpv-sim/pull/6) remains open for review. The public dashboard reports are unchanged. The connected map and two stock demonstrations passed isolated checks. Their render review and memory survey remain open. Next compare the 0.6 lighting and material changes on the same five locations. Larger aircraft and practice tools remain in separate development.

## Earlier playable · Kiln FPV 0.4.4-night

Close any open copy of Kiln first. Press **M → Violet City → 1** for the avenue or **2** for the rooftop dive. **Tab** switches to half speed. **Enter** puts you on the starting pad, disarmed. From the hangar try **Settings → Latency lab → Neon chute** at 35 ms. See the [flight guide](../docs/Locations.md) and [37.5-second local movie](Footage/Violet-City-0.4.4-night.mp4).

**Local installation only** · [Run Win64](Play/0.4.4-night/Kiln.exe) · [Pilot card](Play/0.4.4-night/Flight%20card.txt) · [Checksums](Play/0.4.4-night/Checksums.sha256)

### 2026-12-26 07:29 UTC · First integrated controller and aircraft checks

[The Violet City review](https://github.com/cjchaffin/fpv-sim/pull/6) uses the four-map latency source as its base. A separate reviewer verified the route and site hashes and the timing report. The original [night package](Play/0.4.4-night/Kiln.exe) remains the current installation.

- The first Windows 0.5.0 candidate `kiln-050-a` used PCK `0db03cb922c95ac8`, host `3ba1613c4da2f199` and virtual Betaflight `6d6a2959312e55c3`. The new native interface passed all 16 call checks. The package passed 245 rendered and 224 headless map checks, three restarts per mode, 142 replay checks, 22 video checks and the 69,095-check lab on both drivers. All 34 refused starts and the valid geometry run left 175 synthetic files unchanged.
- All nine [in-game controller areas](../docs/Controller.md) have integrated tests. Both 16∶9 and 4∶3 runs passed 91 controller assertions and seven restart assertions. The pilot fixture caught stale prompts and one calibration shortcut regression. The corrected input and display paths passed 390 synthetic receiver checks, 391 old-profile checks and 59,899 pilot assertions. Dashboard fixtures passed 20 tests with no window interaction.
- The empty-pack fix clears the gate, drive and powered state in the first millisecond. Assist flags took at most four milliseconds to clear. The original stock tapes matched across all eleven lines with the updated virtual firmware. No real transmitter or aircraft was used. A matched pilot dataset remains unavailable.
- Candidate B refines the controls guide and the all-location lab fixture. Check it with graphics and audio, verify the installed package and survey process memory. The daylight materials, expanded parts, connected geometry and recorder remain separate drafts.

### 2026-12-26 07:15 UTC · Violet City installed and verified

The local [0.4.4-night](Play/0.4.4-night/Kiln.exe) package has five maps, 27 launches and eleven guided flights. Earlier versions remain available. See [release evidence](../docs/Night-Flights.md), [contact audit](../docs/Route-Contacts.md) and [city design](../docs/Violet.md).

- Candidate C passed the inventory and installed checksum checks. All 122 export inputs and 30 staged outputs matched. The PCK starts with `3376f0146b25d9ec`. All eleven packed site files matched the expanded project. A notice line-ending mismatch was resolved by using the original export checkout. The game was verified again after installation.
- There were 245 rendered checks, 224 headless checks and three restart checks. The lab passed 69,095 checks per run including widescreen and 4∶3. A cold video interruption in B prompted isolation of automatic test input in C. The lab released its audio stream. A separate synchronous screenshot caused a buffer skip burst. See the report for limitations.
- Every line reported 165.0 fps on High at 1920 × 1080. The slowest of 32,560 warmed frame intervals was 7.370 ms. No simulation drops, clamps, impacts or sampled audio skips were recorded on those runs. The independent replay covered 204,450 ticks, with all 5,263 contacts confined to launch. The [local flight movie](Footage/Violet-City-0.4.4-night.mp4) passed decode checks for both routes at 60 fps.
- Work on the next controller build continues separately. The first integrated synthetic aircraft saved and restored its settings. At zero charge the motors stop but the arm request and mode can still appear active. Correct the host and prompt, verify a fresh rearm and recheck the pilot guidance. Physical comparison remains open. No real pilot measurements were used.
- The public dashboard has two verified reporting tests and the four-map latency source. Parallel drafts for daylight surfaces, part choices, a one-kilometre estuary and recording are isolated from this release. Performance instrumentation will compare later builds on the same routes.

## Earlier playable · Kiln FPV 0.4.3-latency

[Latency lab](../docs/Latency.md) · [Launch pads](../docs/Locations.md) · [Dashboard](Open%20Dashboard.cmd)

**Local installation only** · [Run Win64](Play/0.4.3-latency/Kiln.exe) · [Pilot card](Play/0.4.3-latency/Flight%20card.txt) · [Checksums](Play/0.4.3-latency/Checksums.sha256)

### 2026-12-26 06:50 UTC · Violet City packaging and virtual controller work

The five-map candidate `kiln-044-b` has the revised road material, a lit bridge underside and the cue “Exit under the skybridge.” Its 81,472 triangles include the same 55,048 ordered solids as the first candidate. This build is still under review. Keep using the [four-map latency build](Play/0.4.3-latency/Kiln.exe) until the next installation.

- Packaging checked 122 inputs, 30 stage files, 217 resources, 412 companion members and 25 notices. The pack hash starts with `fd652f1d53a64513`. The [contact audit](../docs/Route-Contacts.md) confirmed all 11 packaged site entries, 204,450 simulated milliseconds and zero flight or rotor contacts after launch. The dive passed 8,332 samples and both restart tests. A second independent switch fixture passed 223 checks including deliberate failures.
- The headless package passed 224 location checks and three restart checks. A fresh pilot also passed 69,095 latency assertions. The lab now waits for the audio mixer to release its stream after the last flight. The clean verbose shutdown needs confirmation with graphics enabled. Thirty refused test starts and a successful geometry check left 155 synthetic pilot files untouched.
- The nine [simulated Betaflight](../docs/Roadmap.md#05--simulated-betaflight-screens) areas each have an owner. Early checks cover orientation, gain response, live channel display and voltage alerts. Most checks used earlier native hosts. Verify the full integration and save recovery on the next native build. The assisted flight modes must leave arming and existing aircraft settings intact.
- The release specialist is reviewing a separate request concerning distribution of the earlier latency package. This checkpoint covers local builds and the source review. Both public dashboard reporting fixtures remain verified.

### 2026-12-26 06:39 UTC · Four-map latency build verified and night flight tests underway

The [latency lab](../docs/Latency.md) from [PR 5](https://github.com/cjchaffin/fpv-sim/pull/5) is installed alongside 0.4.3. On Northbank choose **Settings → Latency lab → Tower dive**, select **55 ms** and **Delayed FPV**, then press **Tab**. The Windows executable and pilot card use the label `0.4.3-latency`. The PCK hash starts with `a1cf7bff`. The [four-map compatibility branch](https://github.com/cjchaffin/fpv-sim/tree/agent/latency-four-maps) at `4a52384` has the lab changes before the package label and pilot card edits. [PR 3](https://github.com/cjchaffin/fpv-sim/pull/3) remains open. Both public reporting tests are verified.

- The release specialist recorded 69,064 lab checks per run on three Vulkan passes and two installed headless passes. Map checks passed 166 + 3, as did 142 Northbank checks, settings, video and package audits. The lead checked 31 installed file hashes. The stable audio windows had zero skips, but the final screenshot had 105. Two shutdowns reported two remaining Godot objects each. Three verbose reruns were clean. See the [local handoff](Packages/0.4.3-latency/Build-Status.md) for details. No hardware or live pilot data was used.
- The separate night build adds Violet City in response to [issue 4](https://github.com/cjchaffin/fpv-sim/issues/4). All eleven stock flights passed the initial import. Map and paired camera checks passed 245 assertions at 1080p, 12 video checks and 58,840 menu assertions in the integration fixtures. Initial raw collision testing found no hits after liftoff over 204,450 ticks. After visual review the bridge cue, luminous edge and road material changed. Recheck the release candidate and performance before delivery.
- The 0.5 controller work has separate setup, gain editor and receiver prototypes. Exercise their real controls in a combined build and recheck profile recovery. Keep the original four-map releases available.

## Earlier playable · Kiln FPV 0.4.3

[Flight locations](../docs/Locations.md) · [Nine-flight report](../docs/Nine-Flights.md) · [Build from source](../docs/Building.md) · [Dashboard](Open%20Dashboard.cmd)

**Local installation only** · [Run Win64](Play/0.4.3/Kiln.exe) · [Pilot card](Play/0.4.3/Flight%20card.txt) · [Checksums](Play/0.4.3/Checksums.sha256)

### 2026-12-26 06:25 UTC · Violet City, latency integration and the 0.5 controller milestone

**0.4.3 remains the local playable.** GitHub’s [PR 5](https://github.com/cjchaffin/fpv-sim/pull/5) merged at `a44a747`. Its specialist verified dynamic replay selection and retention of custom delay values on all four maps. The new feature still needs integration into a local Windows build. [PR 3](https://github.com/cjchaffin/fpv-sim/pull/3) stays open. The four-map source is on [its own branch](https://github.com/cjchaffin/fpv-sim/tree/agent/nine-flights-043) at `3450d66`. A signed-out clone passed 37 offline flight tests and audited the installed package. Both public reporting tests remain verified.

- The contributor's [night map request](https://github.com/cjchaffin/fpv-sim/issues/4) is in progress as **Violet City**. Geometry, flight, menu and rendering work have separate owners. The roof prototype clears the intended descent on an isolated test surface. Test the actual buildings, replays, delay lab, transitions and all 27 pads before delivery.
- **0.5 BF** on the dashboard tracks the nine [simulated Betaflight screens](../docs/Roadmap.md#05--simulated-betaflight-screens) independently. This is part of 0.5. Preserve the App, per-aircraft virtual controller, visible save and discard, and explicit hardware limits. Verify effects in simulation before delivery.
- The aircraft match loader passed 2,366 save and restore checks. The center diagnostic passed the native radio suite. Cold and throttle-step testing identified a battery voltage error near current limiting. The bounded fallback passed 80,262 synthetic trials across nine command histories, with no residual over 1 µV in the checked windows. UI wiring, packaging, controlled flight and real data limits still need review.

### 2026-12-26 06:13 UTC · Kiln 0.4.3 installed and verified

**Nine flights on four maps.** Try M → Meridian Plaza → 2 for Crown dive. B toggles signal breakup for that replay and Enter places the selected aircraft on West crown, disarmed. Keep one copy open at a time. All five earlier versions remain available locally.

- The staged game `kiln-043-d` passed 166 map checks and three restart checks headless and at 1440 × 1080, 1920 × 1080 and 2520 × 1080 with Vulkan. The [visual review](../docs/PilotReview.md) confirmed ring and propeller clearance. All 142 Northbank checks, 41 write, 65 reload and 12 video assertions and the scripted drive passed. The installed copy passed the package and dependency audits, virtual controller smoke, 166 map and three restart checks. Reset took 38.485 ms. The PCK hash starts with `d02a070bf66d8d08`.
- The [timing report](../docs/Nine-Flights.md) records a 99.202 ms hitch and 29 buffer skips on the first Northbank pass. Across the complete repeat, all nine flights averaged 165 fps at 1080p High with no skips, drops or clamped time. [Independent solver replay](../docs/Route-Contacts.md) found no post-launch contact over 166,950 simulated ticks. No live pilot data or physical hardware was used.
- The version checklist and dashboard passed 14 offline checks. Both public reporting checks remain verified. [PR 3](https://github.com/cjchaffin/fpv-sim/pull/3) covers Northbank. The [PR 5](https://github.com/cjchaffin/fpv-sim/pull/5) specialist is separately testing replay selection and custom delay retention. The latency lab is outside this package. Next, review the four-map source separately and start 0.5 with repeatable aircraft and radio tests. Real flight comparisons await matched data.

## Earlier playable · Kiln FPV 0.4.2-maps

[Flight locations](../docs/Locations.md) · [Build from source](../docs/Building.md) · [Dashboard](Open%20Dashboard.cmd)

**Local installation only** · [Run Win64](Play/0.4.2-maps/Kiln.exe) · [Pilot card](Play/0.4.2-maps/Flight%20card.txt) · [Checksums](Play/0.4.2-maps/Checksums.sha256)

### 2026-12-26 06:01 UTC · Nine-flight verification and guided playback

**0.4.2-maps remains installed.** The nine-flight candidate `kiln-043-c` passed the controller smoke, dependency scan, 113-input and 30-file export audit, 133 Northbank checks and 154 map checks plus three after restart. The map checks passed headless and in Vulkan at 1440×1080, 1920×1080 and 2520×1080. A long isolated user path produced a shader cache error on restart. Short test user names passed a clean rerun. See [contact results](../docs/Route-Contacts.md) and [pilot review](../docs/PilotReview.md).

- At 1080p High, the nine lines averaged 165 fps each. No frame of the 26,585 measured intervals exceeded 9.088 ms. The native solver reproduced all nine endpoints within 0.04 mm with no post-launch contacts. No pilot data, hardware or stream from a real aircraft was used.
- The simulated signal broke up over the rings on Crown dive. In the next candidate, guides start with a clear link and **B** toggles breakup for the replay. Free flight retains its own setting. We moved the ultrawide aircraft preview clear of the divider. The menu fixture passed 47,692 checks. Repeat the package audit, rendered flights and benchmarks on `kiln-043-d` before promotion.
- The Roadmap tab passed 14 offline dashboard tests. Both remote reporting tests remain verified. [PR 3](https://github.com/cjchaffin/fpv-sim/pull/3) covers Northbank only. [PR 5](https://github.com/cjchaffin/fpv-sim/pull/5) targets the earlier three-flight game. A static review found route mismatches, conflicting menu changes and fixture changes needed for the four-map code. Neither review has been merged. Keep the map release separate.

### 2026-12-26 05:43 UTC · Version roadmap and nine routes

**0.4.2-maps remains the installed build.** The six original stages are complete. The [version roadmap](../docs/Roadmap.md) tracks further work in order, beginning with 0.4.3. The team dashboard now has data for all eight milestones. A dedicated view is in development. Two public reporting checks remain verified. The public Northbank branch at `aaa809b` rebuilt successfully from an anonymous checkout and a verified dependency cache. The source review for the four-map update is separate.

- Candidate `kiln-043-a` passed four packaged site loads. Tests then exposed a missing material, a stale saved pad and an obstruction near a rotor. Candidate `kiln-043-b` added stricter resource and launch checks, including an asymmetric 22.5° heading. All 161 switch assertions and 97 independent profile checks passed. All 23 pads passed static checks. The radio fixture needed to restore its synthetic pilot after the startup order changed. It passed 373 checks, plus 124 offline controller checks, 413 recovery notice and 391 upgrade checks.
- The new lines are Vesper loop, Window loop and Crown dive. All 25 advanced gates passed. At five schedules, 26,009 sampled positions matched the 1 ms reference. The first raw contact audit found only launch support in 166,950 simulated ticks across all nine flights. A first-frame check in a separate display stub ran before the hangar camera update. The normal six-frame check passed. The headless game import passed 154 map checks and three after restart.
- Next, verify the new `kiln-043-c` export including headless menu testing, repeat contact checks, inspect the rendered routes and verify performance with the game closed. Complete the dashboard and source reviews. Retain all previous installations. Once 0.4.3 is ready, begin 0.5 flight realism and radio refinement. Measurements from an actual aircraft and transmitter are still pending.

### 2026-12-26 05:22 UTC · Four flight locations

The local Windows package `maps-042-c` adds Tideway Docks, Red Mesa and Meridian Plaza. Each is a separate 500 m square. **M** opens Maps, **Tab** changes location and **1** runs a demonstration. Northbank still has all three original lines. Keep older copies closed. The prior four packages remain intact.

- The frozen game pack starts with SHA-256 `43071f9b5ba99b3b`. The map team reported 297 probes, 23 pads, 101 location checks, three restart checks and 133 original route checks. Lead verification from the delivered directory matched 32 files and 197 packed resources. The strict Windows dependency scan and firmware smoke test passed. Repeated the 101 location and three restart checks in Vulkan at 1920 × 1080, including 12 new launches and resets. An independent replay of the three new approaches found no airborne contacts over 44,500 ticks.
- A keyboard hint overlaps the coordinates on the three new maps in some layouts. **M** still returns to the hangar. The focus notice can persist briefly after a quick resume. Source changes after the frozen build address both issues and clarify read-only recovery. Verify these in a later package. Water remains a solid contact surface.
- Reviewed Northbank source `aaa809b` is on [PR 3](https://github.com/cjchaffin/fpv-sim/pull/3), with a matching local branch and successful signed-out clone. Public main remains at `1f2a560`. The two reporting tests are unchanged. Rebuild the signed-out copy and keep the map update separate from the Northbank review.
- Next, test location changes that encounter an invalid site or a failed save. Verify each additional freestyle line on the actual controller model before adding it to the map. Recheck both controller modes, menu clearance, map transitions, storage and all six current recordings on the next Win64 export. No pilot profiles or real aircraft were used.

## Earlier playable · Kiln FPV 0.4.1

[Build from source](../docs/Building.md) · [Flight report](../docs/Release.md) · [Dashboard](Open%20Dashboard.cmd)

**Local installation only** · [Run Win64](Play/0.4.1/Kiln.exe) · [Pilot card](Play/0.4.1/Flight%20card.txt) · [Three flights](Footage/Northbank-0.4.1.mp4) · [Screenshots](Previews/0.4.1/) · [Checksums](Play/0.4.1/Checksums.sha256)

### 2026-12-26 05:15 UTC · Northbank 0.4.1 delivered

Stages 0 through 5 are complete for the first five-inch Windows release. Close earlier versions before launching. From the hangar use **M** and press **1**, **2** or **3**. Try Dispatch roll, press **Tab** for half speed, then **Enter** to start from the pad with your own quad. [The pilot guide](../docs/Northbank.md) covers all 11 launch points. The dashboard now opens the current game folder. Public checkouts contain source and docs only.

- Delivered `kiln-041-c` as 0.4.1 with pack digest prefix `cc9fd6037f2143b9`. Retained 0.2.0, 0.3.0 and 0.4.0. Rechecked all 32 files and the installed executable with disposable pilot data and a Windows-only search path. The native controller, 205 site probes, 11 pads and audio flight passed. Windowed reset took 50.6 ms. The staged copy passed 133 line checks, 106 setup and restart checks and 12 video checks. The official App saved roll, warning voltage and profile visibility. Wait for **OSD settings saved**.
- The three replays had no airborne contacts across 53,150 native ticks. At 1080p High, the default cap held 165 fps on each route. No timed frame exceeded 16.67 ms across 15 samples covering Low, High and Ultra. Screenshot writes still stall the automated drive. The 53.15 s local flight reel decoded to 3,189 frames. See the [full report and commands](../docs/Release.md), [catalog](../docs/Catalog.md), [provenance](../docs/Provenance.md) and [known issues](../docs/Known-Issues.md).
- The first App layout test disconnected before the last write. A complete save and restart passed. The final candidate also fixes backup replacement after a failed rename, tall-window telemetry overlap and embedded host build paths. The packaged pilot card explains USB rescan and calibration. Physical Tango 2 behavior, measured latency and actual quad handling remain unverified. A focus-loss message can briefly persist after a quick resume.
- Next, review the 0.4.1 source against public base `1f2a560` on its own pull request. The two independent dashboard reporting checks passed. Keep the dashboard branch separate. Tideway Docks, Meridian Plaza and Red Mesa are under test for 0.4.2-maps. A later source change corrects the resume and radio messages. Those changes are outside this package. Test the four-location UI, check the map export independently and retain both releases.

## Earlier playable · Kiln FPV 0.4.0

[Run Win64](Play/0.4.0/Kiln.exe) · [Pilot card](Play/0.4.0/Flight%20card.txt) · [Checksums](Play/0.4.0/Checksums.sha256) · [Launch guide](../docs/Northbank.md) · [Dashboard](Open%20Dashboard.cmd)

### 2026-12-26 04:52 UTC · Route readability and save recovery

0.4.0 remains the playable. The first 0.4.1 export passed 133 route checks, 41 setup checks plus 65 on restart and 12 video checks. Native menu tours ran at 1920×1080, 1440×1080 and 2520×1080. The verified site has 760,726 triangles, including 425,480 solid. The four regenerated scenery products matched byte for byte. The terrain join in Tower dive fell from 32.2 to 3.56 brightness levels out of 255 in the sampled image. The verbose line test reported loader notices and no retained mixer objects.

- The integrated host passed 373 radio, 124 offline controller and 220 save recovery checks. The staged executable refused 23 unsafe test starts and accepted a correctly isolated one. None of the 120 synthetic files changed. Input replay passed 280,500 scheduled ticks and 25,500 more after warm resets. The holdout tool detected injected timing and voltage offsets in synthetic data.
- The public 0.4.0 checkout rebuilt using both cached dependencies and fresh downloads. See [Building](../docs/Building.md). Public main was at 1f2a560. Both dashboard reports were tested. Keep future reviewed changes on a topic branch for pull request review.
- The 4:3 HD stick displays covered two telemetry values. A blocked final Windows rename could replace the older backup. The first candidate also retained four build path strings in native diagnostics. A second candidate will include fixes for all three, clearer import status and measurement of replay clock clamps. Verify upgrade and recovery, repeat the packaged tests, exercise the official App, inspect moving footage and record benchmark timings before promotion.

### 2026-12-26 04:42 UTC · Actual Rates labels

0.4.1 source only. The hangar and controller screen now identify Kiln Acro and its Actual Rates profile. The two controllers store settings separately. Flight math and saves are unchanged. Headless Godot 4.8 matched 3,003 graph samples to the Betaflight formula with synthetic settings. Check both controller labels in the next staged Windows build.

### 2026-12-26 04:30 UTC · Third playable on Windows

Delivered kiln-040-b as 0.4.0. The game pack SHA-256 begins `4c4c85043a822061`. Earlier Windows folders remain intact. Close older versions first because all three share the same pilot directory. The new build blocks a second writer. For a first route, open the launch map with M and watch Dispatch roll. Enter starts your own aircraft on the pad, disarmed.

- Packaged Windows flight, WASAPI, pause, rearm, disconnect protection and reset passed. Reset took 49 ms in the windowed test. Zero skips during the timed lift and steady post-reset windows. Saving screenshots synchronously stalls the test loop and produced 161 generator skips outside the steady sample. The separate 126-check line test passed with no contacts or dropped steps on all three routes. Godot reported two retained objects at exit in this capture run. Investigate before final sign-off.
- Packaged settings passed 41 checks and 65 more on restart. Twelve video checks passed. The complete menu tour ran at 1920×1080. A 32-file audit verified 25 notices, 186 packed resources, 412 companion members and the export record. A fresh clean-path firmware test in the delivered directory passed with a 48 ms reset. Test profiles were synthetic.
- This is an intermediate Stage 5 build. Remaining work includes official browser App changes against the new package, verifying first-flight hints and vertical visibility, movies, repeated timings and a clean public checkout. No physical transmitter, real aircraft or measured glass-to-glass latency has been tested. The two remote dashboard changes were verified as tested. Public main at preflight was 85a678c.

## Earlier playable · Kiln FPV 0.3.0

[Run Win64](Play/0.3.0/Kiln.exe) · [Pilot card](Play/0.3.0/Flight%20card.txt) · [Checksums](Play/0.3.0/Checksums.sha256) · [Dashboard](Open%20Dashboard.cmd)

### 2026-12-26 04:27 UTC · Packaged route benchmark and recovery

0.3.0 remains current. The first 0.4.0 candidate passed 126 packaged route and map checks. At 1920×1080 High, uncapped on the RTX 4070 Ti, the three routes averaged 255.4, 292.1 and 265.2 fps. Worst frame 11.202 ms and worst 99th percentile 6.040 ms. No skips or dropped physics steps during the sampled windows. The earlier Dispatch stall did not recur. A repeat site generation matched the geometry, surface, canopy and lighting files byte for byte.

- Fixed the loss of controller settings on failed duplication and protected missing tunes. 196 checks passed across save and import recovery, including a failed write followed by Back. The first combined radio and map runs passed 371 and 198 assertions. Multiple F presses in one simulation update now veto arming. [Handling comparisons](../docs/Validation.md) cover 280,500 scheduled ticks and 25,500 warm ticks. [Pilot routes](../docs/Northbank.md) cover all eleven starts with 1,020 static checks across three seeds.
- Replaced the first candidate before delivery to include additional runtime notices, earlier audio shutdown on reset and explicit Save, Revert and Discard preview decisions. The local App test must now use the actual button and change three fields. The movie recorder now reads the motor state once per physics tick. These changes are in the second candidate, kiln-040-b.
- Next verify that export in isolated Windows sessions, check three moving flights and native audio, repeat packaged timings and the official App restart, then promote a clean build. Complete the online contributor test from the public checkout. Both cross-checkout dashboard reports are tested. Main remained at 85a678c during review. No new remote work to merge.

### 2026-12-26 04:09 UTC · Three flights and save recovery

0.3.0 remains current. The 0.4.0 development host now has three pilot demonstrations. The third passes through D02, climbs out at D05, rolls and returns through a trailer. The 122 map and flight checks passed on the RTX 4070 Ti at 1920×1080 with the new 20DB87CB virtual controller. No contacts or dropped ticks. At handoff the 683 g test aircraft was disarmed at the selected pad and retained its settings. The site has 760,254 triangles with 425,480 solid. All 205 probes and 11 pad checks passed.

- Early uncapped High 1080p test across those three flights had 99th percentile frame times of 5.889, 5.486 and 6.490 ms. Dispatch had one 66.06 ms frame and 13 audio buffer skips near 2.4 s. Repeat on the exported game with no other rendering jobs. Check the moving picture and sound separately.
- A fault-injection audit found 26 failures among 139 assertions in a synthetic pilot folder. Blocking a new controller file could keep a failed duplicate selected. A missing saved tune could silently default to stock. Overlarge output and newer backups also need protection. Integrating copy staging, rollback, recovery warnings and retention checks before making the new build available.
- Reviewed Workshop at four aspect ratios with the previous theme. The separate menu presentation changes now in progress need a fresh visual and packaged pass. Other work includes map edge guidance, distribution inventory and contributor bootstrap verification. Public access at 85a678c was confirmed with a signed-out client. The contributor pipe bridge exercise passed 12 sweeps with Python alone. Dashboard reports show both reporting changes tested. No new outside branches to integrate at this check.
- Next rerun the failure fixtures, compare the regenerated site, inspect motion, recheck the updated menus, verify packaged radio, controller and App behavior, and make a new local release. Preserve previous packages.

### 2026-12-26 03:52 UTC · 0.4.0 integration and community access

0.3.0 remains the last verified local release. Stage 5 is active. The 0.4.0 features below are in development.

- Integrated [the team dashboard](https://github.com/cjchaffin/fpv-sim/pull/1) at 708c340. The repository became public at the owner's request. GitHub reported public access and the new contributor instructions, issue templates and review guidance at 85a678c. Six local dashboard tests passed. Public sync covers reviewed project source and documentation. Playables, personal files, dashboard activity on this PC and the ideas inbox stay local.
- An independent build from an archive of 268057c with pinned local dependencies reproduced all ten recorded smoke checks for 0.3.0. The generated DLLs, PCK and App ZIP differed at the byte level. See [building](../docs/Building.md). A fresh online download and the latest version still need separate verification.
- Matched firmware 4113CCDA makes the stock demos repeat after both cold and warm starts. The 10 cm dive discrepancy is resolved in development. The map and stock flights passed 103 interactive GPU checks. Repeated with real virtual controller and synthetic input in a second headless fixture. All 139 transitions and 231 radio scenarios passed, including loss and restart. Physical stick travel and flight feel remain open.
- Added the pump works, switchyard, Dispatch, an overhead map with 11 pads, equipment, roads, wooded margins, glass and baked sky visibility. The first woodland pass blocked the firebreak. The corrected generation passed 203 site probes and all 11 pads. Latest render had 736,222 triangles with 415,128 solid. Scenery regression and pilot review are active.
- New sound synthesis passed 44 native checks. A 4 m/s test strike stopped the right front prop from approximately 10,800 RPM while leaving the other three unchanged. A level landing left all four unchanged. Test physical coefficients remain estimates. Investigating small resting vibrations. Four synthetic 12-way startup races each selected a single writer. Verify the actual package and refusal screen.
- Initial uncapped, 1080p High route in the development host before these world changes had 99th percentile times of 6.343 ms for the turbine loop and 4.706 ms for the tower dive. No dropped ticks. Rerun with the final site in a packaged process. Next integrate the pilot controls review, verify both live lines and radio transitions again, inspect moving footage and package the next Windows build. See the board for assignments.

### 2026-12-26 03:26 UTC · 0.3.0 released locally

Stages 0–4 delivered on this PC. The first playable remains available below. Stage 5 is active. Close one version before starting another. The builds share the same local pilot data.

- Source inventory for candidate kiln-030-a includes the private main calibration merge 108c061, aperture and aircraft fit fixes, full-hangar recovery, duplicate validation, updated import diagnostics, the matching controller DLL beginning D957ADEE, cooling tower and nine pads. Verified all 28 files after promotion. The output executable passed the firmware check and the 1920×1080 Vulkan/WASAPI keyboard drive with an unrelated working directory and Windows-only PATH. Reset 37.9 ms. In the steady one-second interval, 165 frames, zero lost ticks and zero audio skips. Synchronous PNGs stall audio and are excluded from the planned benchmark.
- The packaged official App edited a disposable SimITL controller. Saved 820°/s roll, 3.62 V warning and OSD battery visibility in profile 3. Closed the local link and reopened the same profile in a new process. All 13 checks passed in both staged and promoted executables. Roll command 819.999°/s, glyphs changed from 25.2 to 23.5 V with load. No serial access.
- Staged settings test passed 27 GPU and 65 restart checks. A 710 g 1550 mAh copy, 670 g 1300 mAh source, camera memory and 760/710°/s commands stayed separate. Battery voltage stayed at HD column 38 row 6 and PAL column 12 row 10, zero-based. Invalid, truncated and future-version fixtures protected. Video passed 12 checks. Auto calibration passed 2,095,685 native assertions and 211 combined synthetic integration checks. A live six-axis USB interface was visible. Physical Tango 2 behavior and aircraft feel remain unverified.
- The loadout study compares 229,500 fixed ticks with explicit input schedules and 25,500 repeat ticks. From an identical controlled coast entry, recovery took 178 / 187 / 193 ms on the 670 / 710 / 720 g builds. In the separate flight with matching takeoff sticks and differing entry speeds the corresponding times were 213 / 233 / 245 ms. See [validation](../docs/Validation.md). A longer tower dive shows a 10 cm endpoint difference on a fresh versus warm run. This is under investigation. No physical measurements claimed.
- Next integrate the southwest switchyard, central pump works and southeast dispatch hall. Build the map selector and two real controller demonstrations, improve surface wear and lighting, rerun collision and long-route GPU tests, rebuild independently and verify a fresh release. Specialist assignments are on the board. The lead handles integration and all GPU tests.

**Agent dashboard · 2026-12-26 03:26 UTC** — With 0.3.0 current, checked the Windows Agents overview and expanded assignments against local reports and an independent clone posting to private dashboard-live. Simulated offline mode retained the last GitHub snapshot. No simulator changes or flight tests for this feature. The lead passes [reporting instructions](../docs/Team-Reporting.md) to each independent worker. Other computers require authenticated reporting for unpushed work. No private local feed or inbox uploaded.

**Automatic agent reporting · 2026-12-26 03:34 UTC** — Current playable 0.3.0 unchanged. Lead integration action for the next checkpoint is [PR #1](https://github.com/cjchaffin/fpv-sim/pull/1) at 708c340. Matching dashboard sources are present in this checkout. Reconcile those named files before integrating, preserve concurrent simulator work and ensure the startup instructions reach main. Pass [the monitor guide](../docs/Team-Reporting.md) to already-running agents, confirm assignments in Agents and follow up directly on missing updates. Older checkouts can use the private dashboard-live helper immediately. Never merge dashboard-live.

Verified a separate clone automatically published one assigned documentation edit to the private feed. A subsequent Tested report superseded that monitor. The local scope test counted a tests edit and excluded a simultaneous docs edit. Five offline checks passed with `python -B tests/test_team.py`. GitHub polling found PR #1. No simulator or hardware runs. No remote monitoring of unpushed edits until that checkout runs the helper.

## First playable · Kiln FPV 0.2.0

[Run Win64](Play/0.2.0/Kiln.exe) · [Pilot card](Play/0.2.0/Flight%20card.txt) · [Checksums](Play/0.2.0/Checksums.sha256)

2026-12-26 02:49 UTC. Stages 0–2 delivered locally. Stage 3 active, parts of 4–5 already in test. Preserve 0.2.0. First release includes virtual Betaflight 2025.12.0 beta via patched SimITL, separate Acro option, keyboard and calibratable Windows joystick, editable aircraft, 6 pads and initial Northbank. No physical calibration verified. The official App UI, in-game config import, video effects, final site and full benchmark remain ahead.

The shipped binary set matched the staged 0.2.0 candidate. Win64 headless firmware-required test passed, including 2,401 opaque OSD pixels. Scripted keyboard drive on RTX 4070 Ti at 1920×1080 passed launch, pitch, pause, low-throttle interlock, rearm, disarm, USB-loss reset guard and 37.6 ms reset. During a one-second interval, 165 frames, zero lost simulation ticks and zero steady WASAPI skips. The synchronous PNG captures stalled audio. This was a smoke test, not a performance benchmark. The game output bus was muted for automation. The output executable ran separately at 1600×900 from an unrelated directory with only Windows on PATH and isolated APPDATA. Nine rendered views were captured. The pre-release controller and map changes are in tools/site, game, src and firmware. Hash records identify packages in this initially uncommitted tree.

Worker review corrected a reset bypass when disconnected, rejected calibration selecting an old radio, and an ignored rotation-only prop strike. Portable unit and integration suites passed. An earlier background test with the entire swapchain off the desktop reported excessive audio starvation. Keep the swapchain present for timing runs. Owner assignments now include aircraft and foliage with radio, catalog and western terminal with flight, controller adapter and eastern district with firmware. Lead owns the App proof, UX, release engineering, combined simulation, world and QA.

### 02:57 UTC · Stage 3 integration

App proof passed against a fresh Godot headless session with a matched native pair. Built [Betaflight App 2026.12.2](https://github.com/betaflight/betaflight-app/tree/9ed9a74d7091c3e2293f3f89437ae9cf1c62e28a) unmodified and opened its local web UI against the game's disarmed virtual FC. The App recognized SimITL 2025.12.0. Actual roll changed from 700 to 760°/s, battery voltage became visible in profiles 1 and 2 (2081 to 6177), warning 350 to 358 cV. Closed the browser connection and listener. All three edits survived closing and reopening the EEPROM. Pointer simulation did not complete a grid drag, so a coordinate move still needs repeatable package proof. No hardware touched. First HTTP test inside sandbox timed out, then loopback-only test outside sandbox worked and shut down.

Regression found and fixed before shipping. Adding preview to the adapter changed numbered DLL exports. A stale development extension paired with that new DLL crashed on open. Always rebuild and ship both libraries together. The matching pair passed 10 fresh processes and the firmware build now generates named imports for the next link. Fixed 0–3 ms receiver packet phase on reset, residual in-process controller history remains under review. Western terminal rendered and passed combined sweeps. Next integrate in-game settings, package a local optional App, video and per-layout tests. Dynamic specialist now owns LocalApp.gd, companion tools and validation. Other owners unchanged.

### 03:13 UTC · 0.3.0 development, 0.2.0 remains playable

- Private source synchronization enabled at CJ’s request. [First checkpoint](https://github.com/cjchaffin/fpv-sim/commit/88e0ac039fdf1bff5c1617739ac2f8b31be7382a) matched local and remote main. Connector verified access. Contributor guide added. Excluded packages, personal files, local prompt and test outputs. Another contributor owns hold-to-calibrate work on agent/stick-hold. Review before merging and rerun the input harness.
- Packaged tune-alpha3 failed to mount the upstream App because Vue compiles the root template at runtime. tune-alpha4 pins the ZIP digest at export and permits page-local template compilation. Installed Godot runs the web UI itself. Served the unmodified App with a fresh profile and Windows-only PATH. The App detected SIMULATOR, SimITL 2025.12.0 and API 1.47.0. Saved 820°/s roll, 362 cV warning and profile 3 visibility. Closed both ports. Verified after a separate process opened the same virtual EEPROM, 819.999°/s commanded and live 25.2 to 23.5 V glyphs under load.
- In-game import to a clone, two OSD positions, actual voltage sag, distinct 710 and 760°/s commands, fallback parsing and recovery passed 22 GPU and 41 restart checks. Video tested at 1600×900. Verified 1200×900 PAL active area, separate clean, good and severe-loss renders, HD and PAL 28/8 ms optional history delays, 12 assertions. History unit test 6,672 assertions. Timings and signal loss are estimates. Graphics are simulations of link behavior. No physical goggle or Tango 2 calibration claimed.
- Eastern mill added and reviewed, all 94 site probes and 8 pads passed together. Independent eight-pad integration 178 checks. Next integrate the northern tower, update matched controller DLLs after repeatability testing, verify the workbench comparison, integrate the contributor’s radio changes and package the next playable. Keep 0.2.0 intact throughout.

**Project dashboard · 2026-12-26 03:15 UTC** — [Open dashboard](Open%20Dashboard.cmd) on CJ’s PC. Board based on the 03:13 entry, playable 0.2.0 unchanged. Verified Kanban and stage Gantt rendering, local idea entry, restart and coordinator response with isolated data. No simulator tests or packaging for this change. Local lead checks the private inbox and updates Board.json at checkpoints per AGENTS.md. No remote notifications or calendar estimates.

**Live dashboard · 2026-12-26 03:19 UTC** — Playable remains 0.2.0. Verified one-second polling in an isolated Windows test with source change, agent blocker, test update, checkpoint rollover and idea persistence. No flight tests or package changes. Local agents report task changes per AGENTS.md. The lead relays separate checkout results and reconciles reports at the next checkpoint.

## 2026-12-26 UTC · Baseline history

CJ started full implementation. No previous build or commits in this repository. README.md and four planning files were present and untracked. Original plans and the separate house handoff are preserved. All current changes are local. New simulator identity **Kiln FPV**. Map **Northbank Works**. Use the simulator's own user directory and an isolated test directory.

- Baseline verified on Windows build 26300, i5-13600K, GeForce RTX 4070 Ti 12282 MiB, NVIDIA 621.47, about 395 GB free on C. UE 5.8.0 CL 55116800, MSVC 14.44.35207 toolset folder, Windows SDK 10.0.19041.0, Python 3.13.15 and .NET SDK 10.0.300.
- Lead owns engine, world, collisions, user experience, builds and integration. Firmware worker owns firmware/ and standalone proof. Dynamics worker owns src/flight and tests/flight. Radio worker owns src/radio and tests/radio. No shared project descriptors delegated.
- Next verify Windows Godot export and real firmware before committing to the renderer. Keep flight functional with a selectable independent Acro backend. No physical radio test or real-world measurements yet.
- Local scratch for this run is the active visualization root’s work directory. Resolve a new root next session. Do not ship or reference scratch at runtime.

### 02:29 UTC · native host proof

Godot 4.8 stable (6b1d9928d) Windows release template with godot-cpp 10.0.1 and static MSVC CRT exported and ran in scratch. Exit 0. The package reported 205.138 deg/s after 130 ticks with +0.5 roll at 32% throttle using the independent controller. APPDATA pointed to isolated scratch and the engine reported the expected KilnFPV directory. This boot proof is not playable. Selected Godot for the first game. Firmware integration remains under test. Next connect world mesh, swept contact and visible flight. Radio worker follows with the aircraft model and dynamics worker with the component catalog.

### 02:34 UTC · packaged firmware closed loop

Scratch proof-bf-a Win64, isolated APPDATA and headless release executable, exit 0 and KILN_CHECK PASS. Betaflight 2025.12.0 beta through patched SimITL was the real controller with our own physics, one swept plane and 1 ms steps. At 34% throttle for 0.8 s after arming, altitude reached 1.694 m. Half roll requested 177.19 deg/s and reached 169.66 deg/s at 120 ms, then held a bank. Firmware reset 36.9 ms. Independent controller also passed. Standalone tests passed for contact (thin surface both sides, graze, gap, drop), synthetic radio and sound. No licensed physical measurements inferred. Next verify actual Configurator, render Northbank, test safety flows and ship an intermediate playable. No pilot measurements yet.

## 2026-12-26 03:14 UTC · Radio calibration · 0.3.0 development

`agent/stick-hold` from `88e0ac0` adds two-second automatic holds for center and eight end stops, a countdown, mouse reset and cancellation. Only the last hold commits the profile. Enter still captures short-range sticks. Independent review found that extra auxiliary axes could mask a low throttle. Known mappings now guard the center step and a newly discovered off-center throttle prompts for center again.

In isolated Windows scratch, MSVC x64 passed 2,095,685 native assertions including seven hold schedules at 20–1,000 Hz. Godot 4.8 headless passed the firmware-required flight check and 194 checks in `tests/radio/integration.py` with synthetic joystick and mouse events. Physical Tango 2 travel and feel remain unverified. The integration lead owns the combined rerun, visual check and next package. The local 0.2.0 playable is unchanged.
