# Practice controller parity

**0.9.0 development trial · 26 December 2026 UTC.** With the same sequence of all 17 guided flights, the two Practice controllers and the [0.8.2 B reference](Sound-Contacts.md) produced byte-identical controller inputs and outputs. One battery warning depended on the flight sequence across all three versions. All three runs recorded the same launch contacts and final positions. No airborne contact or contact-induced rotor slowdown occurred.

## Flight results

The [native checker](../tests/flight/contacts.cpp) flew the stock 670 g K5 on a full 6S battery in still air. It applied 9,226 recorded stick events at 1 ms simulation steps. Each flight held the sticks at zero for 400 steps. The arm request began on step 301. All 17 flights first reported armed on step 306. No client connected and neither Angle nor Horizon engaged.

| Map | Flights | Steps | Stick events | Support passes | Steps with contact |
| --- | ---: | ---: | ---: | ---: | ---: |
| Northbank | 3 | 53,150 | 471 | 1,437 | 1,154 |
| Tideway | 2 | 42,300 | 41 | 956 | 768 |
| Mesa | 2 | 38,400 | 32 | 958 | 770 |
| Meridian | 2 | 33,100 | 40 | 956 | 768 |
| Violet | 2 | 37,500 | 50 | 956 | 768 |
| Estuary | 6 | 737,500 | 8,592 | 2,986 | 2,396 |
| **Total** | **17** | **941,950** | **9,226** | **8,249** | **6,624** |

The solver can register several contacts in a single step. Of the 8,249 floor contacts, 8,244 had positive closing speed. Every contact preceded the first climb of more than 10 mm above the launch centre of mass after the initial hold. The largest horizontal displacement during contact was 0.321 mm. A separate propeller brush at 0.70 m/s produced two rotor slowdowns while the hard-impact count stayed at zero.

The same six **0.8.2 B** game reports supplied the comparison endpoints for all three runs. Harbour run finished furthest from a printed position, just under 0.063 mm away. The [driver](../tests/flight/contacts.py) still requires the report to be within 0.1 mm of the reference and the native finish within 0.2 mm of its target. Repeating all 17 flights with embedded targets and tracing disabled changed the reported error on six routes. Every simulated finish and every contact count remained identical. Durations remain capped at 180,000 ms and each map at 1,000,000 solid triangles.

These checks cover forward simulation from a reset demo session. They leave rewind reconstruction, saved profile recovery, rendered performance and packaged 0.9 acceptance to separate tests. The checker ran without the simulator host or physical hardware.

## Controller identity and lifetime

| Native input | Verified SHA-256 of `bf_flight.dll` |
| --- | --- |
| 0.8.2 B | `513e0892743b55c7568e1936870f519b09e3b48d8221ed4b897ef72fb5a9a68e` |
| 0.9.0 development comparison | `7af87ddb8869b09377ac1c173cb702e74ddf9003f0d33226881ce4d5d3df7703` |
| 0.9.0 trial default | `852049740fafd835b13843c73c119a1d51efedcb4f6fec20991b6573393199cf` |

The imported `Main.gd` build marker selects the Practice controller only with the complete Sound route set. Each earlier route set keeps its existing default. `--controller-sha256` selects a previously verified comparison for that generation. Supplying an arbitrary build’s own digest cannot authorize it.

Each audit uses one controller module on one thread, with a fresh `:demo:` open, reset and close for every flight. The virtual port must stay at zero. Earlier controllers remain resident until process exit. For Practice, the [controller owner](Controller-Module.md) checks the compiled digest, exports, ABI and `bf_can_reload() == 1`. After all sessions close, including on a route failure, release calls `bf_close` and `bf_shutdown` before unloading. A failed release fails the audit.

## Reproduce the comparison

Use an x64 MSVC developer shell with Python 3.10 or later. Set `$sound`, `$development` and `$trial` to separate, verified native test inputs with the corresponding controller above. The trial used the development import with only its virtual controller replaced in an isolated test copy. Keep this copy separate from playable builds. Set `$reports` to the directory of six historical `<Location>.json` reports and `$work` to an absolute scratch directory outside the checkout and imports. Each run needs a new subdirectory.

```powershell
$pin = '7af87ddb8869b09377ac1c173cb702e74ddf9003f0d33226881ce4d5d3df7703'
python -B tests/flight/contacts.py --project "$sound" --scratch "$work\sound" --location all --benchmark "$reports" --trace
python -B tests/flight/contacts.py --project "$development" --scratch "$work\development" --location all --benchmark "$reports" --trace --controller-sha256 $pin
python -B tests/flight/contacts.py --project "$trial" --scratch "$work\trial" --location all --benchmark "$reports" --trace
python -B -c "import filecmp,sys; sys.exit(0 if all(filecmp.cmp(sys.argv[1],p,shallow=False) for p in sys.argv[2:]) else 1)" "$work\sound\controller.bin" "$work\development\controller.bin" "$work\trial\controller.bin"
```

Check that each audit passes and the final comparison exits with zero. Omit `--benchmark` to use the embedded reference positions. Omit `--trace` to skip the binary capture. Keep all scratch files local.

### Trace format

For `--location all` on these imports, each `controller.bin` contains 941,950 consecutive 188-byte records in the printed route order, for 177,086,600 bytes in total. Each successful `bf_step` contributes the complete [Win64 input and output structures](../firmware/bf_flight.h) before the next physics update. Offsets below are in bytes and exclude the upper bound.

| Range | Content |
| --- | --- |
| 0–120 | `bf_input` with sticks, arm request, rates, attitude, acceleration, position, velocity, rotor RPM, battery readings and cell count |
| 120–188 | `bf_output` with motor commands, setpoints, filtered rates, arm and failsafe state, prop direction, client count, arming inhibits, modes and battery state |

Both structures start zero-initialized. The 30 input and 17 output scalars each occupy four bytes. Compile-time size checks exclude extra padding. The comparison kept every bit, including signed zero and fields unused by the solver. No field differed between versions in the same sequence.

| Bytes in step order | SHA-256 |
| --- | --- |
| All pairs | `b0e37b6d72525e8a80ef93131bda6874e0e1561fc432b6bfe65e8c46e1c38067` |
| Input slices concatenated | `e3ea43111cbffb8a032b03f5504bac4bffe66766cc62fccad76f4d1f2f2b5875` |
| Output slices concatenated | `a4766bbcdc2653eeb5586b1d7d53573f48ff5c7f2951dce03930340c64d5bc94` |

## Battery warning and flight order

On `Mesa/chimney`, the normal six-map order reported a low-battery warning on steps 14,879–15,078 inclusive. It then returned to OK. Starting with Mesa or reversing the six maps eliminated that 200 ms warning. This variation also occurred with the earlier 0.8.2 controller.

Only `bf_output.battery_state` changed in that comparison. This 32-bit integer occupies offsets 184–187. Its first byte differed in 200 records, with 1 for warning and 0 for OK. At step 14,879 both sequences gave the controller 20.872 V under load, 24.694 V open circuit and 183.915 A. The recorded voltage and current, motor commands, arming and simulated motion were identical throughout. The [firmware adapter](../firmware/bf_access.c) reads this integer from `getVoltageState()`. The comparison keeps the difference visible. It does not establish why the warning depends on the sequence or what a pilot sees on the OSD.

To reproduce with one controller, repeat the trial command in a fresh scratch directory using `--location Mesa`. Compare its 38,400 records with the 38,400 records starting at zero-based index 95,450 in the full run. The first 17,300 belong to `Mesa/wash`. The next 21,100 belong to `Mesa/chimney`.

A separate test gave each flight a fresh process with its own verified controller. The checker used the same C++ source, assigning one entry per temporary site name in the generated route plan and copying the corresponding collision data and recorded event rows unchanged. All 51 independent starts matched between versions for the same route. Each controller also ran the chimney route eight times in a row in one process, opening and resetting a demo session each time. All 24 traces matched the individual fresh flight, with no warning. The flight results table counts a single complete 17-flight run.

| Comparison schedule | SHA-256 of all trace bytes in that order |
| --- | --- |
| Six maps in reverse, routes still in their original order within each map | `070a375f708028b45e409e5186ff7fb46ab1fb53e36340411524730f6b7bec3f` |
| Mesa alone, both routes in one process | `a199fa376989fdf5b8e2384e9cdad060e655846826d4cb7ce32de20f1e2d0ddb` |
| One process per flight, concatenated in the original order | `d72a3e8ccbd013786146b7f12002a1f12cb696b46baae597d6ca36089e97c2bb` |
| Mesa chimney, eight successive starts in one process | `d9774c8c7ce3afbf3022febff87aaadc272da1bcf192e697b5267803ac515a35` |

## Failure checks

Isolated tests rejected 42 invalid driver cases across the original and revised checkers, including mismatched controller selections, changed report counters, positions and route order. The report test accepted a 0.099 mm offset and rejected 0.101 mm.

Seven native failures were also reproduced. Missing and substituted controllers failed before acquisition. An unavailable trace destination, incorrect route count, wrong route identity and 0.201 mm endpoint error each failed after acquisition and completed terminal cleanup exactly once. A 0.199 mm offset passed. Altering only the target left the controller bytes unchanged through the last simulated step.

## 0.9.0 A package inspection

**26 December 2026 UTC.** The packaged Practice resources, controller identity and flight inputs passed static inspection. The three-controller comparisons above were separate development runs.

| Item | SHA-256 |
| --- | --- |
| Export record | `d2e9e426af005cdb12a854413a4f630767b93d4c8c2d65e10468801ffd33fa9c` |
| Game pack | `b539061e5ac2e49985794eddc8058ac3ea87c79ab4f18538e1e4489e087e5174` |
| Win64 host | `96a38a0ac4c44e77c03ccac7113cee72d6acb2cc37895273fb13394405f45aef` |
| Virtual controller | `852049740fafd835b13843c73c119a1d51efedcb4f6fec20991b6573393199cf` |

All 159 export inputs and 30 staged files matched the export record. The pack contained 286 entries with distinct names, valid bounds, no overlapping file data and matching content checksums. All 141 resource IDs and 172 literal script load references resolved. The main scene referred to `Main.gd`. The pack included 48 textures and five fonts.

The script check decoded 297,620 tokens from 73 compiled scripts. It matched identifiers, typed literals and operators by line against the export inputs. All 22,770 recorded line starts matched their source rows and indentation. Nine deliberate changes to local test inputs, including a different retry method, a changed resource path and an integer changed to a float, each failed the comparison. Of the 73 inputs, 72 matched the checkout byte for byte. The generated `BuildInfo.gd` contained the staged Betaflight App archive’s SHA-256 in place of the checkout placeholder.

### Practice and controller

All eight Practice scripts matched their export inputs across 24,145 tokens. The load references from `Main.gd` reached the Practice interface, recording, library, saved spots, retry, ghost and isolated test scripts, plus the ghost shader. The shader matched the export input byte for byte. Both the Practice launch path and the retry path contained `reset_practice`.

The Win64 host exported `kiln_init` and contained one controller identity record. Its filename, digest and list of 18 expected exports agreed with the staged virtual controller, including `bf_can_reload` and `bf_shutdown`. This verifies the binding data. The static inspection did not exercise an in-game retry.

### Flight inputs

The six site files, 15 guide source files and two catalogue files matched the development trial byte for byte. All six ordered collision meshes matched the reference hashes, covering 1,747,438 solid triangles. All 17 pad positions and headings matched. The compiled schedules supplied the same 9,226 timed stick events, including 1,968 for North passage and 2,000 for South passage. Each crossing retained all 44 cues. The 42 compressed Estuary lighting planes decoded to the earlier reference digest.

## 0.9.0 A game reports and native replay

**All 17 guided flights passed.** The six 0.9.0 A game reports recorded 114 successful checks and passed the [strict timing audit](../tests/flight/bench_report.py). The recorded tick counts and printed finishes matched the earlier 0.8.2 B reports on every flight. The largest difference between a printed A finish and its native replay was 0.062972 mm on Harbour run.

The native checker used A’s packaged virtual controller, verified guide inputs and collision meshes. It reproduced the complete 177,086,600-byte development trace in the same flight order. All 8,249 support passes occurred during launch across 6,624 of the 941,950 simulation steps. The native runs completed controller shutdown. The game reported no hard impacts, lost simulation steps or clamped time over the full routes. No audio skips occurred in the sampled windows.

Replaying Estuary alone reproduced every controller byte for all six flights. The game printed North passage at `(200.0001526, 6.4993014, -1900.0001221)` and South passage at `(-200.0004578, 6.5002089, 1899.9997559)`. Replaying Mesa alone again changed only the battery warning on `Mesa/chimney` steps 14,879–15,078. The timing reports do not contain a per-step record of the warning. These results cover guided flights and leave interactive retry and pilot recordings to separate checks.

### Warm frame intervals

The survey used a Core i5-13600K and RTX 4070 Ti at 1920 × 1080, High quality, full render scale, a 165 FPS cap and WASAPI audio. Violet used night lighting. The other five maps used sun. [FlightReview](../game/FlightReview.gd) warmed each view for 65 frames and restarted the route. Sampling began at simulation ticks 650–655. The intervals measure elapsed time between game process-frame callbacks. The 1 ms native step is a unit of simulated time. The survey excludes cold starts and measures neither GPU time nor input latency directly.

Across 153,616 intervals, the median was 6.060 ms, P95 was 6.083 ms and P99 was 6.184 ms. Nine intervals exceeded 8.33 ms. The longest lasted 12.019 ms on South passage. None exceeded 16.67 ms. The slowest fully sampled one-second window contained 163 frame ends on Beacon reach.

| Map | Flights | Intervals | P99 (ms) | Longest (ms) | Above 8.33 ms | Largest finish difference (mm) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Northbank | 3 | 8,449 | 6.179 | 9.390 | 1 | 0.036216 |
| Tideway | 2 | 6,766 | 6.169 | 6.535 | 0 | 0.039259 |
| Mesa | 2 | 6,121 | 6.211 | 6.707 | 0 | 0.022546 |
| Meridian | 2 | 5,248 | 6.192 | 6.897 | 0 | 0.004216 |
| Violet | 2 | 5,974 | 6.188 | 6.575 | 0 | 0.038741 |
| Estuary | 6 | 121,058 | 6.184 | 12.019 | 8 | 0.062972 |

### Intervals above 8.33 ms

Elapsed time starts at the first sampled frame on each flight. Two intervals on Beacon reach were consecutive. The reports do not identify the cause of the longer intervals.

| Flight | End tick | Elapsed in sample (s) | Interval (ms) | Following three intervals (ms) |
| --- | ---: | ---: | ---: | --- |
| Tower dive | 6,230 | 5.578682 | 9.390 | 3.965, 4.719, 6.208 |
| Beacon reach | 63,834 | 63.185935 | 9.290 | 11.469, 6.597, 5.513 |
| Beacon reach | 63,843 | 63.197404 | 11.469 | 6.597, 5.513, 3.546 |
| Beacon reach | 99,070 | 98.421224 | 8.560 | 3.593, 5.955, 6.178 |
| Harbour run | 52,840 | 52.191086 | 8.391 | 6.143, 4.222, 5.449 |
| North passage | 158,309 | 157.659535 | 8.639 | 6.890, 5.067, 4.521 |
| South passage | 27,512 | 26.863916 | 10.125 | 5.928, 4.661, 5.396 |
| South passage | 110,659 | 110.013160 | 12.019 | 5.835, 3.558, 2.814 |
| South passage | 160,218 | 159.569156 | 9.296 | 4.448, 4.376, 6.070 |

### Estuary by segment

Each interval counts once in the segment containing its end tick. The 26 segments account for all 121,058 Estuary intervals. Each segment includes its final tick. Percentiles use nearest rank within each group.

| Flight | Segment | Through tick | Intervals | P99 (ms) | Longest (ms) | Peak end tick |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Quay circuit | `copper_span` | 23,300 | 3,737 | 6.209 | 6.635 | 15,619 |
| Quay circuit | `fan_bridge` | 43,800 | 3,383 | 6.169 | 6.644 | 23,854 |
| Quay circuit | `beacon_lock` | 64,300 | 3,383 | 6.188 | 6.671 | 57,415 |
| Quay circuit | `tide_lift` | 84,800 | 3,383 | 6.197 | 6.631 | 68,541 |
| Quay circuit | `return` | 90,000 | 859 | 6.145 | 6.384 | 85,915 |
| Fan sprint | `outbound` | 9,600 | 1,476 | 6.167 | 6.701 | 2,753 |
| Fan sprint | `reversal` | 15,600 | 990 | 6.142 | 6.644 | 10,686 |
| Fan sprint | `inbound` | 22,100 | 1,073 | 6.223 | 6.282 | 20,673 |
| Fan sprint | `return` | 27,600 | 909 | 6.160 | 6.445 | 23,642 |
| Beacon reach | `north_turn` | 20,435 | 3,264 | 6.180 | 6.572 | 1,632 |
| Beacon reach | `southbound` | 49,413 | 4,782 | 6.172 | 6.740 | 49,385 |
| Beacon reach | `south_turn` | 55,604 | 1,022 | 6.211 | 6.407 | 50,846 |
| Beacon reach | `northbound` | 85,752 | 4,974 | 6.201 | 11.469 | 63,843 |
| Beacon reach | `return` | 109,200 | 3,870 | 6.184 | 8.560 | 99,070 |
| Harbour run | `northbound` | 74,543 | 12,193 | 6.193 | 8.391 | 52,840 |
| Harbour run | `pier_turn` | 83,218 | 1,431 | 6.175 | 6.609 | 82,910 |
| Harbour run | `southbound` | 155,046 | 11,853 | 6.185 | 6.903 | 87,958 |
| Harbour run | `return` | 171,500 | 2,716 | 6.186 | 6.600 | 170,828 |
| North passage | `departure` | 18,406 | 2,929 | 6.164 | 7.484 | 16,954 |
| North passage | `first_half` | 79,639 | 10,105 | 6.179 | 7.322 | 68,203 |
| North passage | `second_half` | 133,572 | 8,900 | 6.173 | 6.547 | 85,165 |
| North passage | `arrival` | 169,800 | 5,979 | 6.173 | 8.639 | 158,309 |
| South passage | `departure` | 21,013 | 3,359 | 6.157 | 6.582 | 9,494 |
| South passage | `first_half` | 80,296 | 9,783 | 6.193 | 10.125 | 27,512 |
| South passage | `second_half` | 134,721 | 8,981 | 6.189 | 12.019 | 110,659 |
| South passage | `arrival` | 169,400 | 5,724 | 6.167 | 9.296 | 160,218 |

### Repeat the A audit

Seven deliberate faults in isolated copies each failed strict review. The checks caught a missing route, a missing frame interval, sampling before warmup, an audio skip, a dropped simulation step, a changed segment boundary and a mismatched version label.

With a verified expanded import in `$candidate`, use the six 0.9.0 A reports together in `$reports`. Name each file after its map key in the table above, with a `.json` extension. Use an unused directory under `$work` for each native run.

```powershell
python -B tests/flight/bench_report.py --strict "$reports\Northbank.json" "$reports\Tideway.json" "$reports\Mesa.json" "$reports\Meridian.json" "$reports\Violet.json" "$reports\Estuary.json"
python -B tests/flight/contacts.py --project "$candidate" --scratch "$work\practice-a" --location all --benchmark "$reports" --trace
python -B tests/flight/contacts.py --project "$candidate" --scratch "$work\practice-a-estuary" --location Estuary --benchmark "$reports\Estuary.json" --trace
python -B tests/flight/contacts.py --project "$candidate" --scratch "$work\practice-a-mesa" --location Mesa --benchmark "$reports\Mesa.json" --trace
```

## 0.9.0 B exit change

**Static inspection · 26 December 2026 UTC.** All 159 inputs and 30 staged files matched B’s export record. Only [Main.gd](../game/Main.gd) changed among the inputs and only `Kiln.pck` changed among the outputs. The Win64 host and virtual controller retained their A digests.

Of 286 verified archive members, 283 were byte-identical to A, including every guide, map, Practice script and shader. The compiled main script retained all 9,599 earlier tokens and added 99 in `_exit_tree`. The new routine skips headless sessions. Otherwise it requests a rendering sync and waits for a worker queue marker. The other two changed members were the resource ID cache and the compiled main scene. Their changes were confined to the matching `Main.gd` ID and the scene’s single node ID.

| Item | SHA-256 |
| --- | --- |
| B export record | `fb21d68fc88302c6d797e1a1a62798b6f8663f2a01aa5d1f73d591c3ad50d522` |
| B game pack | `d59a1b1003ee9827acdd8dd3c70f8eca361e4314ca5ec926363a21853065dd6f` |

Static equivalence covers the flight inputs and controller. It does not measure exit behaviour or transfer A’s timings to B.

## 0.9.0 B game reports and native replay

**All 17 flights and 114 in-game checks passed.** The six B reports passed the strict audit. Every duration and printed finish matched A. The largest distance from a B game finish to the independent native finish was 0.062972 mm on Harbour run. The installed copy matched all 31 listed checksums, including the flight card. Its 30 staged files matched B’s export record.

Three native runs used B’s verified controller and expanded inputs. The full itinerary, Estuary alone and Mesa alone each matched the corresponding A trace byte for byte and completed controller shutdown. The full replay reproduced 941,950 steps, 9,226 stick events and 8,249 launch-support passes across 6,624 steps, with no airborne contacts or rotor strikes. Mesa alone again differed from the complete sequence only in the 200 battery warning records on `Mesa/chimney`.

### B frame intervals

The survey used the same six maps, lighting and hardware settings as A, at 1920 × 1080 High with a 165 FPS cap. Warm sampling began at ticks 650–656. There were no hard impacts, simulation drops or clamped replay time on the full routes, and no sampled audio skips. These reports measure frame intervals during guided flights. They do not establish whether the game exited cleanly or how long shutdown took.

Across 153,614 intervals the median was 6.060 ms, P95 was 6.083 ms and P99 was 6.183 ms. Six intervals exceeded 8.33 ms. None exceeded 16.67 ms. The longest was 14.784 ms on South passage. The slowest complete one-second windows on Harbour run and South passage each contained 163 frame ends.

| Map | Flights | Intervals | P99 (ms) | Longest (ms) | Above 8.33 ms | Largest finish difference (mm) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Northbank | 3 | 8,448 | 6.182 | 7.783 | 0 | 0.036216 |
| Tideway | 2 | 6,765 | 6.154 | 6.506 | 0 | 0.039259 |
| Mesa | 2 | 6,121 | 6.218 | 6.641 | 0 | 0.022546 |
| Meridian | 2 | 5,248 | 6.185 | 6.693 | 0 | 0.004216 |
| Violet | 2 | 5,974 | 6.201 | 6.773 | 0 | 0.038741 |
| Estuary | 6 | 121,058 | 6.182 | 14.784 | 6 | 0.062972 |

### B intervals above 8.33 ms

All six occurred on Estuary. Elapsed time starts at the first sampled frame of each flight.

| Flight | End tick | Elapsed in sample (s) | Interval (ms) | Following three intervals (ms) |
| --- | ---: | ---: | ---: | --- |
| Harbour run | 10,190 | 9.540933 | 8.524 | 4.673, 4.973, 6.066 |
| Harbour run | 10,226 | 9.577251 | 8.449 | 5.356, 4.407, 6.004 |
| Harbour run | 65,168 | 64.522712 | 12.391 | 4.750, 3.728, 4.225 |
| Harbour run | 87,651 | 87.003636 | 10.491 | 4.860, 3.302, 5.564 |
| South passage | 22,335 | 21.691370 | 14.784 | 4.358, 4.334, 3.975 |
| South passage | 22,410 | 21.762817 | 10.858 | 3.716, 3.625, 6.053 |

### B Estuary segments

All 26 segment boundaries matched A. The 121,058 B intervals are grouped by end tick. Each group includes the upper tick. The table uses nearest-rank percentiles.

<details>
<summary>View the 26 measured segments</summary>

| Flight | Segment | Through tick | Intervals | P99 (ms) | Longest (ms) | Peak end tick |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Quay circuit | `copper_span` | 23,300 | 3,737 | 6.222 | 6.762 | 3,850 |
| Quay circuit | `fan_bridge` | 43,800 | 3,383 | 6.195 | 6.552 | 36,750 |
| Quay circuit | `beacon_lock` | 64,300 | 3,383 | 6.193 | 7.269 | 62,705 |
| Quay circuit | `tide_lift` | 84,800 | 3,383 | 6.173 | 6.962 | 74,626 |
| Quay circuit | `return` | 90,000 | 859 | 6.196 | 6.633 | 88,412 |
| Fan sprint | `outbound` | 9,600 | 1,476 | 6.158 | 6.331 | 1,014 |
| Fan sprint | `reversal` | 15,600 | 991 | 6.156 | 6.469 | 14,764 |
| Fan sprint | `inbound` | 22,100 | 1,072 | 6.207 | 6.531 | 16,533 |
| Fan sprint | `return` | 27,600 | 909 | 6.209 | 6.377 | 26,914 |
| Beacon reach | `north_turn` | 20,435 | 3,264 | 6.167 | 6.568 | 1,451 |
| Beacon reach | `southbound` | 49,413 | 4,782 | 6.194 | 6.549 | 23,491 |
| Beacon reach | `south_turn` | 55,604 | 1,022 | 6.137 | 6.317 | 51,312 |
| Beacon reach | `northbound` | 85,752 | 4,975 | 6.200 | 6.800 | 71,540 |
| Beacon reach | `return` | 109,200 | 3,870 | 6.172 | 6.511 | 87,721 |
| Harbour run | `northbound` | 74,543 | 12,193 | 6.170 | 12.391 | 65,168 |
| Harbour run | `pier_turn` | 83,218 | 1,431 | 6.175 | 6.557 | 79,876 |
| Harbour run | `southbound` | 155,046 | 11,853 | 6.180 | 10.491 | 87,651 |
| Harbour run | `return` | 171,500 | 2,716 | 6.201 | 6.483 | 165,346 |
| North passage | `departure` | 18,406 | 2,929 | 6.150 | 6.685 | 4,367 |
| North passage | `first_half` | 79,639 | 10,105 | 6.169 | 7.497 | 29,582 |
| North passage | `second_half` | 133,572 | 8,900 | 6.181 | 6.648 | 82,383 |
| North passage | `arrival` | 169,800 | 5,979 | 6.166 | 8.271 | 139,862 |
| South passage | `departure` | 21,013 | 3,360 | 6.182 | 7.993 | 20,650 |
| South passage | `first_half` | 80,296 | 9,782 | 6.187 | 14.784 | 22,335 |
| South passage | `second_half` | 134,721 | 8,981 | 6.210 | 7.772 | 132,932 |
| South passage | `arrival` | 169,400 | 5,723 | 6.186 | 7.389 | 158,499 |

</details>

To reproduce B, use the [A audit commands](#repeat-the-a-audit) with the B import and its six reports. Give each run a fresh scratch directory. Keep A’s results for direct comparison of the three corresponding `controller.bin` files.
