# Stock flight demonstrations with the 0.5 controller

**26 December 2026 UTC · 0.5.0 candidate B passed.** All eleven stock K5 demonstrations flew the same trajectories as [0.4.4-night C](Route-Contacts.md). The [assisted flight settings](Flight-Modes.md) apply to the pilot’s aircraft. [The demo player](../game/FlightDemo.gd) opens a temporary virtual controller in Acro, with a full battery and a 100% motor limit.

## Windows builds under comparison

| Build | Game pack | Host | Virtual Betaflight |
| --- | --- | --- | --- |
| 0.4.4-night C | `3376f0146b25d9ec` | `dc6c0eda6d54c1b9` | `20db87cb98a01b54` |
| 0.5.0 B | `abcc98d0900062d2` | `3ba1613c4da2f199` | `6d6a2959312e55c3` |

The table gives SHA-256 prefixes. All 134 expanded inputs and 30 staged files matched the B export manifest (`ebf357a0056517e7`). The 11 packed site files matched all 269,005,719 bytes of the expanded copies. The two packs had identical site data, compiled route scripts, demo player, aircraft catalogue and associated remaps.

## Packaged flight results

The release lead ran the Windows package at 1920 × 1080 on High, capped at 165 fps. All five reports passed [strict review](../tests/flight/bench_report.py). All eleven flights matched the tick counts and printed final positions of 0.4.4-night C. The largest distance between a printed and a native endpoint was **0.03926 mm** on Crane alley. This includes rounding of the reported coordinates.

| Report | SHA-256 prefix | Warm frame intervals | Longest (ms) | Largest endpoint gap (mm) |
| --- | --- | ---: | ---: | ---: |
| Northbank | `b2e818f0ddf653af` | 8,449 | 6.662 | 0.03622 |
| Tideway | `4129114777baa9eb` | 6,766 | 6.528 | 0.03926 |
| Mesa | `8e6d0ff994094df3` | 6,122 | 6.885 | 0.02255 |
| Meridian | `e222ce278374ce37` | 5,248 | 7.815 | 0.00422 |
| Violet | `57d7292004efa0cd` | 5,974 | 6.537 | 0.03874 |

Each line averaged 165.0 fps. The longest of 32,559 measured process-frame intervals was **7.815 ms** on Art walk. The reports recorded zero impacts, simulation drops, clock clamps or sampled audio skips. The timings cover this PC after warmup. They exclude startup and do not measure input latency.

## Native solver and headless playback

* The [MSVC contact test](../tests/flight/contacts.py) replayed 634 stick entries across five sites at 1 kHz on seed 198604. The solver selected 5,263 contacts on 4,228 ticks. Every hit was launch support. No rotor slowed on contact and no hit occurred after leaving the pad.
* A temporary observer captured 50 double-precision values per tick including pose, angular velocity, specific force, motor commands, RPM, thrust, battery and contact counters. All 10,222,500 values matched byte for byte across 204,450 ticks. Reversing the order of the eleven flights reproduced the same data on both versions. Each run used the headers belonging to that controller and flight model.
* A separate Godot 4.8 headless fixture loaded each version’s actual Windows host and virtual firmware, baked the five meshes and ran the stock route scripts. All 36 common telemetry values matched byte for byte on every tick. Every run armed at 306 ms. Another 10,069 endpoints with uneven updates from 1 to 99 ms agreed with the corresponding 1 ms samples. The 0.5 controller reported a 100% limit throughout. Both assist flags and both delay values stayed at zero. Stock-only runs created no controller saves.

### Entering a demonstration from an assisted aircraft

A headless fixture mounted B’s verified `Kiln.pck` and loaded its matching host and firmware. It used the packaged [input, aircraft setup and launch code](../game/Main.gd), [profile storage](../game/Profiles.gd) and demo player with disposable local profiles. The synthetic K5 had a mass of 750 g, pack resistance of 50 mΩ, 50% initial charge, a 50% motor limit, 120 ms of input delay and 55 ms of video delay.

The fixture armed in Angle or Horizon, disarmed and opened a demo with a numbered key. Every line ran from both modes, with both ways out, for 44 visits. These included pause, resume, restart from the end and a second pass with uneven timing and half speed.

* **Enter** started a fresh flight on the demonstration’s pad with the pilot’s settings restored, motors off, Acro selected and no pending arm request.
* **Esc** returned to the map without changing the launch count or saved hangar.
* Reopening the synthetic hangar confirmed the aircraft limits, switch assignments, delays and match inputs. The controller image remained byte-identical on both paths.

The only difference from clean telemetry after custom flights was in the reported rate targets, at most 2.53 × 10⁻⁴⁴ °/s, below the smallest normal 32-bit float. Motor commands, motion, battery readings and contact counters stayed identical. The fixture substituted rendering, audio and screen transitions. All pilot inputs were synthetic. Physical aircraft accuracy remains unverified.

## Repeat the native contact check

From an x64 MSVC developer PowerShell at the repository root, set `$work` to an absolute local work directory containing the expanded export under `out`. Use an unused scratch path outside the checkout and the expanded project.

```powershell
$pin = '6d6a2959312e55c36ee9ba12334acc606d3ca0b4002c55730e844772fcf6bda1'
python -B tests/flight/contacts.py --project "$work\out\kiln-050-b" --location all --controller-sha256 $pin --scratch "$work\contacts-050-b"
```

To compare against a recorded survey, collect each site’s `benchmark.json` in one local directory using the report names above, for example `Northbank.json` and `Mesa.json`. Set `$reports` to that directory. The [checker](../tests/flight/contacts.cpp) uses the endpoints for comparison only.

```powershell
python -B tests/flight/contacts.py --project "$work\out\kiln-050-b" --location all --controller-sha256 $pin --scratch "$work\contacts-050-b-measured" --benchmark "$reports"
python -B tests/flight/bench_report.py --strict "$reports\Northbank.json" "$reports\Tideway.json" "$reports\Mesa.json" "$reports\Meridian.json" "$reports\Violet.json"
```

Use the 0.4.4 source and its own expanded project for the baseline. Its controller pin is `20db87cb98a01b542a92a85f00adb362fd6c4d6d41898956addaadf33e283cb5`. Keep the two scratch directories separate. The command checks the native contact history and reference endpoints. The per-tick observer and Godot fixtures ran separately in isolated scratch directories.
