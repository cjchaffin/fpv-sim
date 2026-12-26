# Estuary flight contacts

**0.8.0 B · 26 December 2026 UTC.** All 14 stock flights across six maps cleared their pads and finished without another solver contact. The exported game and the native replay agreed on every flight duration. The largest separation between the native finish and the game’s printed position was **0.061 mm** on Fan sprint.

## Launch support

The [native checker](../tests/flight/contacts.cpp) flew the stock K5 in still air with virtual Betaflight, advancing physics in 1 ms steps. Each flight followed its recorded stick inputs. The endpoints were used only to check the result.

Across 431,250 steps, the solver recorded 6,746 passes on 5,418 ticks. Every pass was launch support. Several corrections can occur in one tick. No propeller contact reduced RPM. A separate 0.70 m/s panel brush did reduce RPM, confirming that the checker detects contact below the game’s hard-impact threshold.

| Estuary line | Duration | Stick events | Support passes | Contact ticks | Last contact | Clear | Difference from game |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Quay circuit](../game/lines/EstuaryCircuit.gd) | 90,000 ms | 997 | 501 | 402 | 447 ms | 560 ms | 0.050083 mm |
| [Fan sprint](../game/lines/EstuarySprint.gd) | 27,600 ms | 35 | 481 | 386 | 427 ms | 493 ms | 0.060546 mm |
| [Beacon reach](../game/lines/EstuaryReach.gd) | 109,200 ms | 1,494 | 501 | 402 | 447 ms | 560 ms | 0.045856 mm |

All three first touched the surface at 38 ms while settling. Horizontal travel during support stayed below 0.321 mm. “Clear” marks the first step after throttle opened when the body was more than 10 mm above its starting height.

| Pad | Launch x, y, z (m) | Heading | Native finish x, y, z (m) |
| --- | --- | ---: | --- |
| `Estuary/foundry` | −200, 0.072, 160 | 0° | −200.0000187, 6.49747727, 159.9999535 |
| `Estuary/loft` | −160, 0.072, −200 | 90° | −159.9715484, 6.537909037, −199.9784364 |
| `Estuary/beacon` | 200, 0.072, −160 | 180° | 200.000214, 6.499593201, −159.9997563 |

The stock centre-of-mass offset put the simulated body at y = 0.077423 m. Replaying Estuary alone reproduced the same three finishes and support counts. Fan sprint’s printed finish was (−159.9715, 6.537909, −199.9784) m. Against the higher-precision embedded reference, its error was 0.000551 mm.

## Exported game timing

The [strict timing audit](../tests/flight/bench_report.py) passed all six reports. The game recorded 96 successful checks across those reports. The game ran at 1920 × 1080, high quality, 100% scale and a 165 FPS cap on a Core i5-13600K and RTX 4070 Ti. [FlightReview](../game/FlightReview.gd) warmed the view for 65 frames, restarted the flight and began recording at or just after tick 650. It measured elapsed time between process-frame callbacks. The native 1 ms step describes simulation time. The frame measurements do not isolate GPU time or input latency.

All 69,661 recorded intervals were under 8.33 ms. The pooled median was 6.060 ms and the 99th percentile was 6.195 ms. The longest interval was 7.721 ms on Tideway’s Vesper loop. Every flight reported zero simulation drops, audio skips, hard contacts and clamped replay time.

| Map | Lines | Intervals | P99 (ms) | Longest (ms) |
| --- | ---: | ---: | ---: | ---: |
| Northbank | 3 | 8,449 | 6.189 | 7.019 |
| Tideway | 2 | 6,766 | 6.193 | 7.721 |
| Mesa | 2 | 6,121 | 6.229 | 6.723 |
| Meridian | 2 | 5,248 | 6.189 | 7.538 |
| Violet | 2 | 5,974 | 6.200 | 6.934 |
| Estuary | 3 | 37,103 | 6.194 | 7.293 |

### Estuary segments

Each interval belongs to the segment containing its recorded end tick, including the upper boundary. The 14 rows account for all 37,103 Estuary intervals exactly once. P99 uses the nearest rank within each row. The longest Estuary interval ended at tick 58,141 during Quay circuit.

| Line | Segment | Through tick | Intervals | P99 (ms) | Longest (ms) | Peak end tick |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Quay circuit | `copper_span` | 23,300 | 3,736 | 6.233 | 6.699 | 2,825 |
| Quay circuit | `fan_bridge` | 43,800 | 3,383 | 6.207 | 6.675 | 28,295 |
| Quay circuit | `beacon_lock` | 64,300 | 3,383 | 6.169 | 7.293 | 58,141 |
| Quay circuit | `tide_lift` | 84,800 | 3,383 | 6.206 | 6.544 | 69,685 |
| Quay circuit | `return` | 90,000 | 859 | 6.195 | 6.593 | 87,865 |
| Fan sprint | `outbound` | 9,600 | 1,476 | 6.170 | 6.524 | 722 |
| Fan sprint | `reversal` | 15,600 | 990 | 6.244 | 6.652 | 13,611 |
| Fan sprint | `inbound` | 22,100 | 1,072 | 6.165 | 6.574 | 19,102 |
| Fan sprint | `return` | 27,600 | 909 | 6.176 | 6.399 | 24,132 |
| Beacon reach | `north_turn` | 20,435 | 3,264 | 6.220 | 6.983 | 7,794 |
| Beacon reach | `southbound` | 49,413 | 4,781 | 6.189 | 6.860 | 45,245 |
| Beacon reach | `south_turn` | 55,604 | 1,022 | 6.158 | 6.362 | 54,650 |
| Beacon reach | `northbound` | 85,752 | 4,975 | 6.194 | 6.708 | 85,138 |
| Beacon reach | `return` | 109,200 | 3,870 | 6.152 | 6.626 | 86,107 |

## Package verification

All 147 listed export inputs and 30 staged files matched the B record. All 263 pack entries passed their internal digest checks. The 13 packed site files matched the expanded files byte for byte across 301,394,005 bytes. All six ordered collision streams matched the pinned digests for 902,869 solid triangles.

The only source change from candidate A to B was [Weather.gdshader](../game/site/Weather.gdshader), which adjusts overhead map contrast. All 62 compiled scripts and their remaps were identical across both packs. A separate comparison matched 60,226 tokens in the 12 flight-line scripts, the demo player, the map and the benchmark script against their expanded sources.

| Verified input | SHA-256 prefix |
| --- | --- |
| Export record and game pack | `96c5530a3c88cd5f` and `f65964f12e4a5bc9` |
| Host and virtual firmware | `eb96cc6c3917dc84` and `6d6a2959312e55c3` |
| Estuary.site, seed 198604 and 78,924 ordered solid triangles | `15e621caaadecc05` and `a115902fc277197f` |
| Circuit, sprint and reach scripts | `50d229a4f5f8f1df`, `5dd8ab25c101c49d`, `c65d063235abd7f6` |
| Flight and collision headers before instrumentation | `5bbc1c7ba7984996` and `c49bfb9926931586` |
| Estuary benchmark report | `fbe6720292803ec6` |

## Regression history

| Inputs | Comparison | Lines | 1 ms ticks | Stick events | Support passes | Contact ticks |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 0.4.3 D | Earlier native reference | 9 | 166,950 | 584 | 4,307 | 3,460 |
| 0.4.4-night C | Earlier native reference | 11 | 204,450 | 634 | 5,263 | 4,228 |
| 0.7.0 B | Five earlier game reports | 11 | 204,450 | 634 | 5,263 | 4,228 |
| Early Estuary prototype | Two new lines on the 51,932-solid mesh | 13 | 322,050 | 1,666 | 6,245 | 5,016 |
| 0.8.0 B | Six game reports and native reference | 14 | 431,250 | 3,160 | 6,746 | 5,418 |

The first four rows are historical. See the [archived route checks](Route-Contacts.md) for earlier controllers and geometry. The 0.7.0 B survey measured 32,558 intervals on the first five maps, with a maximum of 7.033 ms on Prism pass. The current Estuary result uses the larger mesh and includes Beacon reach. Both full native runs on candidate B reproduced candidate A’s printed finishes and contact statistics.

## Reproduce

Use an x64 MSVC developer shell at the source root. Set `$six` to the expanded B import and `$work` to local scratch outside the checkout. Each destination must be new. Set `$reports` to a directory containing the six game reports named for their map keys.

```powershell
$maps = 'Northbank', 'Tideway', 'Mesa', 'Meridian', 'Violet', 'Estuary'
$files = foreach ($map in $maps) { Join-Path $reports "$map.json" }
python -B tests/flight/bench_report.py --strict @files
python -B tests/flight/contacts.py --project "$six" --location all --scratch "$work\reference"
python -B tests/flight/contacts.py --project "$six" --location all --benchmark "$reports" --scratch "$work\measured"
python -B tests/flight/contacts.py --project "$six" --location Estuary --benchmark "$reports\Estuary.json" --scratch "$work\estuary"
```

The [driver](../tests/flight/contacts.py) checks the controller, stock fixture, catalogue pair, tapes, pad definitions and ordered collision geometry. A measured run requires the complete selected report set. The recorded endpoint must be within 0.1 mm of the embedded reference. The native finish must be within 0.2 mm of the comparison point. The compiled route plan checks site, order, name and duration, with a 180,000 ms upper limit. For older 0.5 imports, use the [explicit controller pin](Controller-Flights.md).
