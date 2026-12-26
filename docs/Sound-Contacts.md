# Sound crossing contact checks

**0.8.2 experimental 4 × 4 km map · 26 December 2026 UTC.** All 17 recordings passed the native replay against the six maps. Every contact occurred during launch support. The solver detected no airborne contacts and no change in rotor speed from contact.

The 0.8.2 A test fixture combines the frozen Estuary map and two new recordings with the verified controller, catalogue and earlier recordings from 0.8.1 A. Virtual Betaflight flew a stock 670 g K5 on a full pack in still air. The solver advanced the recorded stick commands at 1 ms intervals and used the expected endpoint only to score each finish. Each process loaded the controller once and opened, reset and closed a separate virtual session for each route.

## Two long crossings

| Flight | Launch x, y, z (m) | Heading | Duration | Events | Last support | Clear |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [North passage](../game/lines/SoundNorth.gd) | 200, 0.072, 1900 | 0° | 169,800 ms | 1,968 | 447 ms | 560 ms |
| [South passage](../game/lines/SoundSouth.gd) | −200, 0.072, −1900 | 180° | 169,400 ms | 2,000 | 447 ms | 560 ms |

On both flights, the K5 first touched the deck at 38 ms. It made 501 support contacts over 402 simulation steps on each deck. “Clear” marks the first step after throttle opens when the centre of mass rises more than 10 mm above its starting height. The checker requires every contact to precede that step. A separate test brushed the front-right propeller against a panel at 0.70 m/s. The observer detected two drops in rotor speed even though the hard-impact counter stayed at zero.

## Flight path and clearance

The packed site contains 1,024,202 triangles in 3,531 batches, including 923,493 solid triangles. A separate geometry check reproduced all 1,461 authored probe results in both directions and passed 264 support and launch checks across 12 pads.

The two crossings stayed within 28 mm of their straight lines at x = ±200 m and y = 6.5 m between z = −1,770 m and z = 1,770 m. North passage uses extra space during the climbing turn near the far quay. Its centre moved up to 7.31 m from the nominal line, inside the open end of the course.

From 10 s to each finish, a sphere swept along the centre of mass cleared all solid triangles at a radius of 5.320 m northbound and 6.469 m southbound. Increasing either radius by 1 mm produced a hit. The northbound limit occurred at the second hoop, near z = −23.38 m. The northbound turn beyond z = −1,770 m cleared 6.464 m.

The [game’s segment boundaries](../game/FlightReview.gd) match the first native crossing of each landmark. Times below count simulation steps from reset.

| Flight | Departure | Map centre | Opposite landmark | Finish |
| --- | ---: | ---: | ---: | ---: |
| North | 18,406 | 79,639 | 133,572 | 169,800 |
| South | 21,013 | 80,296 | 134,721 | 169,400 |

At their closest approach to the [flight boundary](../game/site/Boundary.gd), the northbound and southbound flights had 64.79 m and 74.27 m of horizontal clearance respectively. Both stayed outside the 64 m warning zone.

## Precision at the far pads

At 1,900 m, adjacent 32-bit floating-point coordinates differ by 0.1220703125 mm. The [native checker](../tests/flight/contacts.cpp) keeps the finish in double precision and prints enough digits to preserve it. The [driver](../tests/flight/contacts.py) allows a report to differ by at most 0.1 mm from its reference. Native replay permits at most 0.2 mm between the finish and the comparison point.

| Flight | Native finish x, y, z (m) | Seven-place position x, y, z (m) | Difference |
| --- | --- | --- | ---: |
| North | `(200.00015674667097, 6.4993015238430463, -1900.0001727722422)` | `(200.0001526, 6.4993014, -1900.0001221)` | 0.050842 mm |
| South | `(-200.00046518697198, 6.5002090726035275, 1899.9997922086641)` | `(-200.0004578, 6.5002089, 1899.9997559)` | 0.037053 mm |

Converting the native finish to a float32 vector and formatting it to seven decimal places reproduced the positions above. The default vector text rounded the last coordinate to ±1,900 m, increasing the differences to 0.178105 mm northbound and 0.210687 mm southbound. Both failed the report check. The six Estuary rows passed a repeat against a synthetic report using the seven-place positions for the two new flights. Packaged game measurements and frame timings are pending.

## Earlier layouts and test controls

The packed Estuary file selects the route list. The original Estuary has three recordings, [Harbour](Harbour-Contacts.md) has four and Sound has six. The two passages follow `Estuary/drydock`, northbound then southbound. Missing, extra and swapped recordings are rejected. The driver retains all earlier stock fixture, controller, script and geometry hashes.

| Native inputs | Flights | Physics steps | Stick events | Support passes | Contact steps |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.8.1 A | 15 | 602,750 | 5,258 | 7,247 | 5,820 |
| 0.8.2 A source inputs | 17 | 941,950 | 9,226 | 8,249 | 6,624 |
| Sound, Estuary alone | 6 | 737,500 | 8,592 | 2,986 | 2,396 |

The first 15 routes produced identical contact data and endpoints with the Harbour and Sound maps. Running Estuary separately reproduced its six rows. In isolated tests, 21 valid selections passed and 110 invalid cases failed, including mixed maps and recordings, a different launch heading, a mismatched mesh hash, a shifted endpoint, a simulation interruption and reordered report rows.

## Verified inputs

| File or data | SHA-256 |
| --- | --- |
| Sound Estuary file | `6128d1ecdcc2e5f56fde755cac88c5fae6808b5dfb13a909239b37685186f639` |
| Ordered little-endian solid vertices | `65ef609cdf947aae7c30d0f395470c133f6f0f725b230a35aff8ba70da001873` |
| North passage recording | `c49925faad0d822b345b6640731d9b2af835ebfab8a51da5b64c4215d13b138e` |
| South passage recording | `bdb7a0fcf9d307b4427e614ac389219b8874c48720a7128411da27ae1a641e01` |
| 0.8.1 A host, identity only | `7067ed8411fee139e77cc9bcbd64407d933799c7fd9fa87c3691d879023f1c03` |
| Virtual Betaflight | `513e0892743b55c7568e1936870f519b09e3b48d8221ed4b897ef72fb5a9a68e` |

## Reproduce

Use an x64 MSVC developer shell at the source root. These commands reproduce the contact and endpoint checks. The pad, clearance and invalid-input checks used separate diagnostic runs. Set `$sound` and `$harbour` to the respective expanded imports and `$work` to local scratch outside both imports and the checkout. Use a fresh destination for each invocation.

```powershell
python -B tests/flight/contacts.py --project "$harbour" --location all --scratch "$work\harbour-reference"
python -B tests/flight/contacts.py --project "$sound" --location all --scratch "$work\sound-reference"
python -B tests/flight/contacts.py --project "$sound" --location Estuary --scratch "$work\sound-estuary"
```

For a measured comparison, pass `--benchmark` a directory containing one `<Location>.json` file per map or a single Estuary report for the Estuary-only run. Use the original route order and preserve the endpoint precision.

## 0.8.2 B package inspection

The earlier sections record the A source checks. The B flight measurements below complete the comparison. For B, all 150 export inputs and all 30 staged files matched the release record. The staged host and virtual controller matched their expanded copies. Each of the six maps retained its expected solid triangle count, vertex order and guide launch positions.

All 269 members of `Kiln.pck` passed their file checksums. The 119 import and remap targets and 132 resource identifiers resolved. All 13 site files, 13 shaders and the extension descriptor matched their expanded inputs byte for byte. The 14 compiled stick tables contained 9,197 event rows. Including the shared approach used on multiple maps, all 9,226 played events matched the source times and signed stick values. The two new guides each retained all 44 cue times and messages.

### Estuary lighting and materials

The [KL03 format](../tools/lightpack.py) compresses each lighting plane separately. An independent decoder read the archive entry in order and compared the bytes directly with the original KL02 bake. All 40 planes at 2,048 × 2,048 and both floor layers at 8,192 × 8,192 matched. Both streams ended at the expected byte. The stored file shrank from 301,989,904 to 63,264,674 bytes, a 79.05% reduction. This measures file size only.

Estuary uses ten material keys. Its 81 `clad` batches include 5,448 triangles, of which 4,488 are solid. [World.gd](../game/site/World.gd) binds the corrugated iron texture set and enables the [sheet metal shading](../game/site/Weather.gdshader) for these batches. All 48 archived textures matched their source dimensions. The file audit does not assess how they look in flight.

| B artifact | SHA-256 |
| --- | --- |
| Export record | `5d763b31d739657fe856f6e35ccccb4d649ab076978cbaf92fe43397e3906725` |
| Kiln.pck | `89e5f91e066012ab5f2333f4cdd7efdeac2a49f3db928d6c819c045bc7841a1b` |
| Host | `c1cddc08cd308799feaf62028b3b8e7e79e3cee51d4731f4fffb4e8616602b1e` |
| Virtual Betaflight | `513e0892743b55c7568e1936870f519b09e3b48d8221ed4b897ef72fb5a9a68e` |
| Packed Estuary lighting | `6c0739d6883a3df9194957d9624df27d2e8c387277682abf7d63116a30570936` |
| Decoded KL02 and original CPU bake | `9b0d14c90a7c4d268957a4f6e3bc2cb5594ada810dc3dd61a0c9019a0fccbbd8` |

## 0.8.2 B game reports and native replay

All 114 in-game checks passed. The six reports cleared the [strict report audit](../tests/flight/bench_report.py). Native replay matched all 17 durations. The largest distance from a recorded game finish was 0.062972 mm on Harbour run. The 941,950 physics steps reproduced the A contact totals, with all 8,249 passes across 6,624 steps confined to launch support. The game logged no hard impacts, simulation drops, clamped time or sampled audio skips.

Replaying Estuary separately gave the same six results. The game recorded North passage at `(200.0001526, 6.4993014, -1900.0001221)` and South passage at `(-200.0004578, 6.5002089, 1899.9997559)`. Both positions match the seven-place predictions above.

### Warm frame intervals

The game used a Core i5-13600K and RTX 4070 Ti at 1920 × 1080 with High quality, 100% render scale, a 165 FPS cap and WASAPI audio. Violet used night lighting. The other five maps used sun. [FlightReview](../game/FlightReview.gd) warmed each view for 65 frames, restarted the route and began sampling at ticks 650–656. The intervals below measure elapsed time between process-frame callbacks. The separate 1 ms physics step measures simulated time. These results exclude cold starts and do not measure input latency or GPU time directly.

Across 153,616 intervals, the median was 6.060 ms, P95 was 6.082 ms and P99 was 6.184 ms. The slowest fully sampled one-second window contained 163 frame ends. Five intervals exceeded 8.33 ms. The longest was 10.639 ms on Harbour run. None exceeded 16.67 ms.

| Map | Flights | Intervals | P99 (ms) | Longest (ms) | Above 8.33 ms | Largest finish difference (mm) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Northbank | 3 | 8,449 | 6.190 | 10.522 | 1 | 0.036216 |
| Tideway | 2 | 6,765 | 6.170 | 6.627 | 0 | 0.039259 |
| Mesa | 2 | 6,121 | 6.222 | 6.635 | 0 | 0.022546 |
| Meridian | 2 | 5,248 | 6.192 | 7.608 | 0 | 0.004216 |
| Violet | 2 | 5,974 | 6.199 | 6.674 | 0 | 0.038741 |
| Estuary | 6 | 121,059 | 6.182 | 10.639 | 4 | 0.062972 |

### Intervals above 8.33 ms

| Flight | End tick | Elapsed in sample (s) | Interval (ms) | Following three intervals (ms) |
| --- | ---: | ---: | ---: | --- |
| Turbine loop | 5,073 | 4.428180 | 10.522 | 1.936, 5.732, 6.191 |
| Beacon reach | 14,485 | 13.837322 | 8.382 | 3.732, 6.077, 6.044 |
| Harbour run | 34,569 | 33.922457 | 10.639 | 5.882, 4.662, 3.303 |
| Harbour run | 90,509 | 89.860708 | 8.406 | 3.388, 3.633, 5.459 |
| South passage | 63,004 | 62.354632 | 9.283 | 4.405, 4.447, 6.064 |

Elapsed times start at the first sampled frame on each flight. The reports do not establish the cause of these intervals.

### Estuary by segment

Each interval belongs to the segment containing its recorded end tick, including the indicated upper limit. These 26 rows account for all 121,059 intervals on Estuary. Percentiles use nearest rank within each group.

| Flight | Segment | Through tick | Intervals | P99 (ms) | Longest (ms) | Peak end tick |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Quay circuit | `copper_span` | 23,300 | 3,737 | 6.201 | 6.706 | 15,122 |
| Quay circuit | `fan_bridge` | 43,800 | 3,383 | 6.195 | 6.668 | 28,424 |
| Quay circuit | `beacon_lock` | 64,300 | 3,383 | 6.195 | 6.596 | 55,324 |
| Quay circuit | `tide_lift` | 84,800 | 3,383 | 6.202 | 6.596 | 69,844 |
| Quay circuit | `return` | 90,000 | 859 | 6.213 | 6.402 | 85,951 |
| Fan sprint | `outbound` | 9,600 | 1,476 | 6.184 | 6.437 | 1,408 |
| Fan sprint | `reversal` | 15,600 | 990 | 6.201 | 6.490 | 13,977 |
| Fan sprint | `inbound` | 22,100 | 1,073 | 6.173 | 6.484 | 18,019 |
| Fan sprint | `return` | 27,600 | 909 | 6.181 | 6.485 | 27,030 |
| Beacon reach | `north_turn` | 20,435 | 3,264 | 6.189 | 8.382 | 14,485 |
| Beacon reach | `southbound` | 49,413 | 4,782 | 6.203 | 6.845 | 25,757 |
| Beacon reach | `south_turn` | 55,604 | 1,022 | 6.124 | 6.423 | 51,094 |
| Beacon reach | `northbound` | 85,752 | 4,975 | 6.185 | 6.567 | 84,084 |
| Beacon reach | `return` | 109,200 | 3,870 | 6.170 | 7.695 | 88,981 |
| Harbour run | `northbound` | 74,543 | 12,193 | 6.180 | 10.639 | 34,569 |
| Harbour run | `pier_turn` | 83,218 | 1,431 | 6.216 | 6.450 | 81,298 |
| Harbour run | `southbound` | 155,046 | 11,853 | 6.180 | 8.406 | 90,509 |
| Harbour run | `return` | 171,500 | 2,716 | 6.175 | 6.486 | 165,838 |
| North passage | `departure` | 18,406 | 2,929 | 6.148 | 6.642 | 16,735 |
| North passage | `first_half` | 79,639 | 10,105 | 6.173 | 7.847 | 38,910 |
| North passage | `second_half` | 133,572 | 8,900 | 6.191 | 6.729 | 122,882 |
| North passage | `arrival` | 169,800 | 5,979 | 6.168 | 6.611 | 163,108 |
| South passage | `departure` | 21,013 | 3,359 | 6.158 | 6.554 | 13,482 |
| South passage | `first_half` | 80,296 | 9,783 | 6.193 | 9.283 | 63,004 |
| South passage | `second_half` | 134,721 | 8,981 | 6.202 | 6.871 | 122,283 |
| South passage | `arrival` | 169,400 | 5,724 | 6.161 | 7.191 | 158,490 |

### Reproduce the packaged comparison

Use the B import as `$sound` and a directory with the six original game reports as `$reports`. Run the following commands in the x64 MSVC shell described above.

```powershell
$maps = 'Northbank', 'Tideway', 'Mesa', 'Meridian', 'Violet', 'Estuary'
$files = foreach ($map in $maps) { Join-Path $reports "$map.json" }
python -B tests/flight/bench_report.py --strict @files
python -B tests/flight/contacts.py --project "$sound" --location all --benchmark "$reports" --scratch "$work\sound-b-all"
python -B tests/flight/contacts.py --project "$sound" --location Estuary --benchmark "$reports\Estuary.json" --scratch "$work\sound-b-estuary"
```
