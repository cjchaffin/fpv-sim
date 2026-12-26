# Harbour flight contacts

**0.8.1 A · 26 December 2026 UTC.** All 15 packaged flights across six maps passed the [strict audit](../tests/flight/bench_report.py). Native replay matched the game’s recorded duration on every flight. The largest distance from a printed finish was **0.063 mm** on [Harbour run](../game/lines/HarbourRun.gd). The stock K5 had **zero contacts after takeoff** in the native solver and no loss of propeller RPM from contact.

Across 97,859 warm frame intervals, only one exceeded 8.33 ms. Quay circuit recorded 11.855 ms at Fan bridge. Harbour run peaked at 6.741 ms. The game recorded no simulation drops, hard impacts, clamped replay time or sampled audio skips.

## Stage and map

All 148 export input hashes and all 30 staged file hashes matched the `kiln-081-a` record. Both staged DLLs matched their import copies. A read-only check of `Kiln.pck` verified all 265 member checksums and resolved 117 import and remap targets. All 13 site files, 13 shaders and the extension descriptor matched the expanded inputs byte for byte. The 12 compiled stick tables supplied the same timestamps and signed stick values as the source for all 5,258 played events, including 2,098 on Harbour run.

The packed Estuary map has eight pads, 386,643 triangles and 306,246 solid triangles in 1,105 batches. Ten material keys occur in the mesh. For example, the 81 `clad` batches contain 5,448 triangles, including 4,488 solid. [World.gd](../game/site/World.gd) selects the worn corrugated iron textures and enables the [sheet metal shader](../game/site/Weather.gdshader) on Estuary cladding. The texture references resolved in the archive. These file checks establish what the stage contains. Visual quality requires a rendered inspection.

## Contact results

The [driver](../tests/flight/contacts.py) used the expanded stage inputs and the six game reports. It checked the route set, duration and endpoint of each flight before running the solver. All 602,750 steps completed. The 7,247 solver passes on 5,820 contact steps were launch support. Running Estuary alone reproduced all four results. Switching from embedded references to recorded game positions changed only the comparison distances. For example, Fan sprint ended 0.000551 mm from its embedded reference and 0.060546 mm from the game’s rounded position.

The [native checker](../tests/flight/contacts.cpp) follows the recorded sticks through virtual Betaflight in still air on a full pack. It advances the [flight model](../src/flight/Flight.hpp) and [collision solver](../src/world/Collision.hpp) in 1 ms steps. Each process loads one verified controller library and keeps it resident through exit. Each flight opens a fresh virtual HD demo, checks that its port is zero before and after reset, and closes the demo when the flight ends.

| Estuary flight | Duration | Stick events | Floor passes | Contact steps | Last contact | Clear | From game finish |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Quay circuit | 90,000 ms | 997 | 501 | 402 | 447 ms | 560 ms | 0.050083 mm |
| Fan sprint | 27,600 ms | 35 | 481 | 386 | 427 ms | 493 ms | 0.060546 mm |
| Beacon reach | 109,200 ms | 1,494 | 501 | 402 | 447 ms | 560 ms | 0.045856 mm |
| Harbour run | 171,500 ms | 2,098 | 501 | 402 | 447 ms | 560 ms | 0.062972 mm |

Drydock starts at `(200, 0.072, 900)` m with heading 0°. The simulated centre of mass starts at height 0.077423 m. The first floor contact was at 38 ms. Horizontal movement during support stayed below 0.321 mm. The native finish was `(199.9999729, 6.500175036, 900.0002568)` m against the game’s recorded finish `(200, 6.500175, 900.0002)` m.

The solver can correct several contacts in one step. “Clear” marks the first step after throttle opens when the centre of mass is more than 10 mm above its launch height. Every contact had to be on the launch surface and precede that step. A separate 0.70 m/s panel brush caused two RPM reductions and stopped the front-right rotor, demonstrating detection below the hard-impact threshold.

## Measured frame intervals

All 102 checks passed across the six game reports. The game used a Core i5-13600K and RTX 4070 Ti at 1920 × 1080, High quality, 100% scale, WASAPI audio and a 165 FPS cap. Violet ran at night. The other five maps used sun. [FlightReview](../game/FlightReview.gd) warmed each view for 65 frames, restarted the route and began sampling at ticks 650–656. The intervals measure elapsed time between process-frame callbacks. The 1 ms physics step measures simulation time. These results do not isolate GPU time, input latency or cold starts.

The pooled median was 6.060 ms, P95 was 6.081 ms and P99 was 6.169 ms. The lowest count in a fully sampled one-second window was 164 frame ends on each flight. No interval exceeded 16.67 ms.

| Map | Flights | Intervals | P99 (ms) | Longest (ms) | Largest finish difference (mm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Northbank | 3 | 8,448 | 6.174 | 6.630 | 0.036216 |
| Tideway | 2 | 6,766 | 6.157 | 7.583 | 0.039259 |
| Mesa | 2 | 6,121 | 6.167 | 6.536 | 0.022546 |
| Meridian | 2 | 5,249 | 6.165 | 6.934 | 0.004216 |
| Violet | 2 | 5,975 | 6.166 | 6.523 | 0.038741 |
| Estuary | 4 | 65,300 | 6.169 | 11.855 | 0.062972 |

The 11.855 ms interval ended at tick 30,628 on Quay circuit, 29.984614 seconds into the sample. The next intervals were 2.462, 3.852 and 6.053 ms. The reports do not establish the cause. The next longest interval across all maps was 7.583 ms on Tideway’s Vesper loop.

### Estuary segments

Each interval belongs to the segment containing its recorded end tick, including the upper boundary. These 18 rows account for all 65,300 Estuary intervals exactly once. Percentiles use the nearest rank within each group. Harbour run contributed 28,194 intervals with P99 of 6.177 ms.

| Flight | Segment | Through tick | Intervals | P99 (ms) | Longest (ms) | Peak end tick |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Quay circuit | `copper_span` | 23,300 | 3,737 | 6.174 | 6.567 | 15,151 |
| Quay circuit | `fan_bridge` | 43,800 | 3,383 | 6.171 | 11.855 | 30,628 |
| Quay circuit | `beacon_lock` | 64,300 | 3,383 | 6.133 | 6.450 | 61,631 |
| Quay circuit | `tide_lift` | 84,800 | 3,383 | 6.158 | 6.418 | 70,552 |
| Quay circuit | `return` | 90,000 | 859 | 6.197 | 6.387 | 85,502 |
| Fan sprint | `outbound` | 9,600 | 1,477 | 6.160 | 6.457 | 6,152 |
| Fan sprint | `reversal` | 15,600 | 990 | 6.170 | 6.263 | 15,242 |
| Fan sprint | `inbound` | 22,100 | 1,072 | 6.183 | 6.266 | 15,872 |
| Fan sprint | `return` | 27,600 | 909 | 6.167 | 6.465 | 25,132 |
| Beacon reach | `north_turn` | 20,435 | 3,264 | 6.171 | 6.459 | 18,806 |
| Beacon reach | `southbound` | 49,413 | 4,782 | 6.164 | 6.439 | 23,023 |
| Beacon reach | `south_turn` | 55,604 | 1,022 | 6.226 | 6.620 | 54,723 |
| Beacon reach | `northbound` | 85,752 | 4,975 | 6.162 | 6.469 | 58,353 |
| Beacon reach | `return` | 109,200 | 3,870 | 6.181 | 6.730 | 95,913 |
| Harbour run | `northbound` | 74,543 | 12,193 | 6.178 | 6.741 | 70,225 |
| Harbour run | `pier_turn` | 83,218 | 1,432 | 6.208 | 6.478 | 82,127 |
| Harbour run | `southbound` | 155,046 | 11,852 | 6.165 | 6.669 | 98,325 |
| Harbour run | `return` | 171,500 | 2,717 | 6.208 | 6.551 | 168,366 |

## Earlier controller comparison

The driver chooses the route list from the imported map and verifies the required recordings. The [earlier Estuary](Estuary-Contacts.md) has 78,924 solid triangles and three flights. Harbour has 306,246 solid triangles and four flights. The driver checks the complete packed Estuary file, then independently hashes the ordered collision vertices. A missing Harbour recording on the larger layout stops the audit. A Harbour recording or registry entry on the earlier layout also stops it.

| Native comparison | Flights | Physics steps | Stick events | Floor passes | Steps with contact |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.8.0 B inputs | 14 | 431,250 | 3,160 | 6,746 | 5,418 |
| Harbour C, per controller | 15 | 602,750 | 5,258 | 7,247 | 5,820 |
| Harbour C, Estuary alone | 4 | 398,300 | 4,624 | 1,984 | 1,592 |

The earlier design C comparison used embedded references in place of game reports. With the 0.8.0 controller held constant, all 14 existing flights retained their printed finishes and contact statistics on the new layout. On Harbour C the original, preview and candidate controllers agreed on the same outputs for all 15 flights. Separate Estuary runs reproduced all three earlier flights on 0.8.0 B and all four on Harbour C. The default Northbank run reproduced its three flights. Each run used a fresh process.

In earlier isolated tests, the driver rejected 78 invalid input cases, including mixed site and recording generations, swapped controllers and synthetic reports with the wrong routes. Ten further cases against the compiled checker rejected missing, renamed, reordered and extra routes, invalid durations, premature input, repeated event times and an incorrect finish. The route duration limit remains 180,000 ms. For measured runs, the game’s endpoint must be within 0.1 mm of its embedded reference. The native finish must be within 0.2 mm of the game’s printed endpoint.

## Reproduction

| File | SHA-256 |
| --- | --- |
| 0.8.1 A export record | `590b07ff26641da90c58ceb942d52b9f45782c18691b8fc17826982dabfa6410` |
| 0.8.1 A game pack | `bbbb79ca2d6f7035ecb58353b4c7b3c4363635d0ee1c8ea593f4d21e5bd954cc` |
| Host library | `7067ed8411fee139e77cc9bcbd64407d933799c7fd9fa87c3691d879023f1c03` |
| Estuary site, design C | `9d3ba95299feef240afe753055a94ab2e83c5465189ac562fa068c875a7bfe71` |
| Ordered solid vertices, little-endian float32 XYZ | `8ee54179dd841bfcb8498f36956c0f67254ab40740d0c09cb8e694761515e254` |
| Harbour run script, UTF-8 with LF | `82c7c376f23b798178470bc08e6b52e972655618949d9bcc156083f73426c4e2` |
| 0.8.1 virtual controller | `513e0892743b55c7568e1936870f519b09e3b48d8221ed4b897ef72fb5a9a68e` |
| Preview virtual controller | `98c848f66e927094cab1fc2e722b052698b17d6d3aaf945f0d6d28dceec67415` |
| 0.8.0 virtual controller | `6d6a2959312e55c36ee9ba12334acc606d3ca0b4002c55730e844772fcf6bda1` |

Run from an x64 MSVC developer shell at the source root. Set `$harbour` to the expanded 0.8.1 A import, `$reports` to a directory with one game report per map named `<Location>.json`, and `$work` to local scratch outside the checkout and import. Each destination must be new.

```powershell
$maps = 'Northbank', 'Tideway', 'Mesa', 'Meridian', 'Violet', 'Estuary'
$files = foreach ($map in $maps) { Join-Path $reports "$map.json" }
python -B tests/flight/bench_report.py --strict @files
python -B tests/flight/contacts.py --project "$harbour" --location all --scratch "$work\harbour-reference"
python -B tests/flight/contacts.py --project "$harbour" --location all --benchmark "$reports" --scratch "$work\harbour-all"
python -B tests/flight/contacts.py --project "$harbour" --location Estuary --benchmark "$reports\Estuary.json" --scratch "$work\harbour-estuary"
```

For a controller comparison, point `--project` at a separate copy of the Harbour inputs already containing the verified comparison DLL. Pass its full SHA-256 from the table with `--controller-sha256`. The driver checks that file before launching the native process. It never replaces a running library.
