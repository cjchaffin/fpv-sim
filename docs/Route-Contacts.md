# Did the stock routes touch anything after takeoff?

**All eleven stock lines cleared their pads and finished without another solver hit in the native replay of 0.4.4-night candidate C.** In 204,450 simulated milliseconds, the solver recorded 5,263 contacts across 4,228 ticks. All were launch support. No contact reduced rotor RPM.

The [in-game impact counter](../src/Kiln.cpp) requires a normal approach speed above 1 m/s and a 220 ms cooldown. A gentle brush can leave that counter at zero. This [native test](../tests/flight/contacts.cpp) observes [the solver](../src/world/Collision.hpp) directly, counting every selected contact, including resting support and overlap correction.

## 0.4.4-night · candidate C · 26 December 2026 UTC

**Verified against all five packaged Windows benchmarks.** The native test ran on the expanded `kiln-044-c` project with the original 0.4.3 flight model and the virtual HD controller. It replayed 634 stick entries at 1 kHz. The two new references below come from a native replay with no endpoint feedback.

All 122 expanded inputs and 30 staged files matched the export manifest. All eleven `.site` files in `Kiln.pck` matched the expanded files byte for byte. These include the five flight meshes, five light volumes and Northbank ground mask. SHA-256 prefixes were `3376f0146b25d9ec` for the game pack, `dc6c0eda6d54c1b9` for the host and `20db87cb98a01b54` for the virtual controller.

Candidate C isolates keyboard events during automated tests. Compared with B (pack prefix `fd652f1d53a64513`), only four scripts changed in the expanded project. The packed route scripts, catalogue and site data were byte-identical. All eleven native replays gave identical results on B and C.

The first independently generated Violet mesh matched the initial import (SHA-256 prefix `9230d0e8a83d1a5a`). The revised street and bridge changed the mesh to `81529d97fc9a181b`, with 81,472 triangles in total. The revised local mesh matched the export. All 1,981,728 bytes of ordered collision vertices were unchanged. The updated cue “Exit under the skybridge” appears in the packed script and changed no stick events.

| Violet City line | Ticks | Inputs | Support hits | Ticks with hits | Last hit ms | Clear ms | Native endpoint X, Y, Z in m |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| [Prism pass](../game/lines/Approach.gd) | 15,300 | 10 | 479 | 385 | 427 | 488 | −0.08763422, 6.64904264, −143.02083874 |
| [Neon chute](../game/lines/VioletDive.gd) | 22,200 | 40 | 477 | 383 | 421 | 480 | 87.66095114, 12.77464846, 88.68570754 |

The release lead ran the Windows package at 1920 × 1080, High, capped at 165 fps on seed 198604. All eleven lines reached the expected tick, with zero recorded impacts, simulation drops or clock clamps. The [strict report check](../tests/flight/bench_report.py) passed on all five files. The 32,560 post-warmup frame intervals peaked at 7.370 ms. No audio skips were recorded in those sampled windows.

The largest distance between the native endpoint and a printed Windows position was **0.0393 mm** on Crane alley. The first nine printed positions, contact counts and timings exactly matched the 0.4.3 D rows below. Prism pass finished at `(-0.087634, 6.649043, -143.0208)` m, a difference of **0.0387 mm**. Neon chute finished at `(87.66095, 12.77465, 88.68571)` m, a difference of **0.0031 mm**. These differences include coordinate rounding. They measure agreement between simulated runs.

| Candidate C benchmark | SHA-256 prefix |
| --- | --- |
| `Northbank.json` | `2169e36271212e5f` |
| `Tideway.json` | `9374c19f1931ae76` |
| `Mesa.json` | `41ea1a79a79277ea` |
| `Meridian.json` | `34e3ab665a223fc6` |
| `Violet.json` | `16de44b507087d5f` |

### Violet clearance and repeatability

Prism pass starts on Prism Walk facing north. Neon chute starts 112 m above street level on Spire roof facing east. The skybridge cue begins at 10.8 s. The centre of mass passed under the deck from 11.65 to 11.99 s, with 6.44 m between it and the underside at midspan.

In an additional scratch check, a sphere swept along every 1 ms centre-of-mass segment from 1,000 ms onward cleared the solid geometry at a radius of 1.8 m on Prism pass and 2.5 m on Neon chute. This supplements the normal body and propeller sweeps, which start on the first tick.

To test whether a small late hit could slip through, a scratch run added one sloping triangle at the front-left propeller on the last tick of Prism pass. The final position shifted by only 0.0231 mm and the normal approach speed was 0.4041 m/s. Both were within the endpoint and impact limits. The contact check still failed at 15,300 ms with one airborne hit and a rotor slowdown. Removing the triangle restored a clean run on both flight models.

A second native pass used the battery correction under development for 0.5. The original and revised copies of [Flight.hpp](../src/flight/Flight.hpp) had SHA-256 prefixes `c8f170310746b629` and `5bbc1c7ba7984996`. A scratch observer compared 50 values per tick, including pose, velocity, specific force, battery, motor and contact data. All 204,450 pairs of samples matched byte for byte. Reversing the order of the eleven flights on both versions produced the same samples again. The first nine lines also matched all 166,950 samples of the earlier 0.4.3 D replay. These comparisons cover the stock demo commands only.

## 0.4.3 candidate D · 26 December 2026 UTC

All nine lines in this build finished without an airborne contact. Across 166,950 simulated milliseconds there were 4,307 support hits over 3,460 ticks and no rotor slowdown.

The 1 kHz replay used the expanded `kiln-043-d` project, seed 198604. The last column measures the distance between the native final position and the position printed by **the packaged Windows benchmark** at 1920 × 1080 on High with the 165 fps cap. The largest difference was **0.0393 mm** on Crane alley. This measures agreement between two simulator runs, including rounding in the printed coordinates. Physical flight accuracy remains unverified.

All 113 expanded inputs and 30 staged files matched the SHA-256 values in the export manifest. A byte comparison of all nine `.site` entries in `Kiln.pck` (SHA-256 prefix `d02a070bf66d8d08`) confirmed the package contains the exact four meshes used for replay, their four light volumes and the Northbank ground mask. Only the meshes affect the contact check.

The native replay compiled the solver from the checkout and loaded the virtual firmware directly. It checked the host DLL by hash. The recorded SHA-256 prefixes were `1865781f06bcd5b5` for the host and `20db87cb98a01b54` for the controller.

| Location and route | Ticks | Inputs | Raw hits | Ticks with hits | Last hit (ms) | Clear (ms) | Benchmark difference (mm) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Northbank [Turbine loop](../game/lines/TurbineRun.gd) | 15,200 | 19 | 482 | 387 | 427 | 499 | 0.0059 |
| Northbank [Tower dive](../game/lines/CoolingDive.gd) | 14,750 | 15 | 476 | 382 | 420 | 469 | 0.0078 |
| Northbank [Dispatch roll](../game/lines/DispatchRun.gd) | 23,200 | 437 | 479 | 385 | 424 | 495 | 0.0362 |
| Tideway [Crane alley](../game/lines/Approach.gd) | 15,300 | 10 | 479 | 385 | 427 | 488 | 0.0393 |
| Tideway [Vesper loop](../game/lines/DockRun.gd) | 27,000 | 31 | 477 | 383 | 421 | 477 | 0.0060 |
| Mesa [Double arch](../game/lines/Approach.gd) | 17,300 | 10 | 479 | 385 | 427 | 488 | 0.0028 |
| Mesa [Window loop](../game/lines/MesaRun.gd) | 21,100 | 22 | 479 | 385 | 427 | 488 | 0.0225 |
| Meridian [Art walk](../game/lines/Approach.gd) | 11,900 | 9 | 479 | 385 | 427 | 488 | 0.0007 |
| Meridian [Crown dive](../game/lines/CrownDive.gd) | 21,200 | 31 | 477 | 383 | 421 | 477 | 0.0042 |

Inputs count the stick changes used on each line, including the neutral starting entry. The first touch occurred at 38 ms on every line. The virtual arm request starts at 300 ms and takeoff power at 400 ms. A tick can contain up to five solver passes. Each launch hit had an upward normal with Y greater than 0.99999, a contact point within 2 mm of pad height and horizontal centre-of-mass travel below 1 mm. Peak approach speed was 0.3726 m/s. The largest measured horizontal travel while supported was 0.291 mm.

“Clear” is the first sample more than 10 mm above the reset height after takeoff power starts. The last hit always preceded that sample. No later body or rotor contact occurred, including in the gap before the clear marker.

### Measured runs and earlier candidate

The release lead reported one **99.202 ms frame interval and 29 audio skips** in the first Northbank pass on D. The four strict reruns below completed all nine lines at the expected tick with zero reported impacts, simulation drops, clock clamps or audio skips. Their longest interval was 10.857 ms across 26,586 recorded intervals. The cause of the earlier hitch remains unconfirmed.

| Benchmark file | SHA-256 prefix |
| --- | --- |
| `Northbank.json` | `db29d240085ff205` |
| `Tideway.json` | `2b4d9271daea9d0b` |
| `Mesa.json` | `c91a86fb389a9b9f` |
| `Meridian.json` | `7381f7f2e2f03f37` |

Candidate C (`Kiln.pck` prefix `9b560ca0f6efd14e`) and D have different game packs. Their nine measured endpoints, native contact counts, support timings and rotor responses matched. A second native run on D against the embedded references gave identical contact diagnostics. Only Crane alley’s printed X position differed from its embedded target, by 0.00001 m. The maximum difference against embedded targets was 0.0391 mm.

In the **low-speed control**, a vertical panel starts 0.3 mm from the spinning front-right propeller. Approaching it at 0.7 m/s produced five raw hits in one millisecond. Two reduced rotor speed, together taking it from 10,800 RPM to zero. The in-game impact threshold would count zero. The check fails if it misses that light contact or its rotor response.

## Reproduce

Use Python 3.10+ and an x64 Visual Studio developer PowerShell with `cl` on PATH. Start at the checkout root and set `$work` to the absolute local build directory. Pass the expanded Godot project from [build.py](../tools/build.py) under `work/out`. The packaged game under `work/stage` lacks the source tapes and expanded geometry. See [Building.md](Building.md) for the toolchain.

```powershell
python -B tests/flight/contacts.py --project "$work\out\kiln-044-c" --location Violet --scratch "$work\contacts-violet"
python -B tests/flight/contacts.py --project "$work\out\kiln-044-c" --location all --scratch "$work\contacts-five"
python -B tests/flight/contacts.py --project "$work\out\kiln-043-d" --location all --scratch "$work\contacts-all"
python -B tests/flight/contacts.py --project "$work\out\kiln-043-d" --location Mesa --scratch "$work\contacts-mesa"
python -B tests/flight/contacts.py --project "$work\out\kiln-041-c" --scratch "$work\contacts-041-c"
```

For the measured comparison, place the five 0.4.4-night reports in `$work\measureN2` or the four 0.4.3 D reports in `$work\measureD2`. Use the command for the corresponding build.

```powershell
python -B tests/flight/contacts.py --project "$work\out\kiln-044-c" --location all --benchmark "$work\measureN2" --scratch "$work\contacts-044-c-measured"
python -B tests/flight/contacts.py --project "$work\out\kiln-043-d" --location all --benchmark "$work\measureD2" --scratch "$work\contacts-043-d-measured"
```

Use a fresh absolute scratch directory outside the checkout and expanded project each time. The [driver](../tests/flight/contacts.py) copies the verified controller, model headers and native test there. It instruments only the scratch solver and compiles once with MSVC C++17. The native run opens the in-memory HD `:demo:` controller and checks that its port stays closed. It needs no game launch, graphics device, pilot profile, physical receiver or network connection.

- `--location` accepts `Northbank`, `Tideway`, `Mesa`, `Meridian`, `Violet` or `all`. Names are case sensitive. Omitting it selects the three Northbank lines, including on the original 0.4.1 project. The five-map project requires all eleven lines for `all`. The original nine are accepted only with the pinned older approach tape and both Violet assets absent.
- `--benchmark` accepts a completed `benchmark.json` for one location. For `all`, give it a directory containing `Northbank.json`, `Tideway.json`, `Mesa.json`, `Meridian.json` and, for the five-map project, `Violet.json`. The driver checks the location, seed, failures, exact route set, ticks, interruption counters and endpoints. The old Northbank format has no location field. Each measured endpoint must be within 0.1 mm of the embedded reference. The native run compares directly with that measured endpoint, allowing 0.2 mm for printed precision. Without this argument it compares with the embedded endpoints only.
- `--fixture` accepts `stock-1000-exact/fixture.txt` from the [host replay](Validation.md#reproduction). It must match the embedded stock fixture byte for byte.
- `--controller-sha256` selects a [verified comparison build](Practice-Parity.md) by its full digest. Each project generation has its own list. A local rebuild with another digest needs separate verification before inclusion.

## Inputs and limits

The 670 g stock 6S model uses the 22 physical fields exported by [replay.gd](../tests/flight/replay.gd). The checkout and expanded project must match the pinned [catalogue](../game/catalog/Catalog.gd), [parts](../game/catalog/PartsData.gd), [StickTape](../game/lines/StickTape.gd) and selected route scripts after line ending normalization. The only compatibility exception is the pinned 0.4.3 approach file. Adding Prism pass changed the introduction and cue table while preserving all shared stick holds. Each route starts at its own recorded pad, including height and yaw, with the stock centre-of-mass offset. Art walk ends at 11.9 s, before the shared approach tape’s tenth input at 14.6 s.

The driver follows [World.gd](../game/site/World.gd) for ordered collision geometry. It checks every selected pad, mesh bounds and indices, then hashes the little-endian float32 XYZ coordinates of the solid triangles. The digest excludes materials, lighting and decorative geometry.

| Site | Solid triangles | SHA-256 of ordered vertices |
|---|---:|---|
| Northbank | 425,480 | `e689e17d15ffe70feebe7ac30e00b6ce4dc6af5cc1975c0c18c95ec7f518d82c` |
| Tideway | 45,152 | `a7640bb4a54c5f49968df7bc316ad064fd90549e3289ae50a321a27d69d7b708` |
| Mesa | 166,937 | `ccc27429ef78707884b7005843159762e950d6b51c7e46d583ce3940d2cd79b5` |
| Meridian | 131,328 | `32b78658d0be7f2f6e36e163e955b56366d57be9c67cf9b89da1f43542fdf5d8` |
| Violet | 55,048 | `0648b9e77d5a247115b4094a51ff0516c88c741368b19eb4e2902c17306ff84b` |

In separate scratch checks, changing only a material key passed. Flipping one bit in a solid vertex, changing a pad heading, truncating or extending the mesh, editing a route tape, supplying the wrong controller or stock fixture, and changing benchmark routes or counters each failed as expected. The five-map audit rejected 21 deliberately faulty inputs, including a missing Violet mesh, a mixed-generation tape and a missing Neon chute benchmark row.

The native loop sends timed sticks and idealized sensor feedback through the controller using [Firmware.inc](../src/Firmware.inc) conventions, steps the [model](../src/flight/Flight.hpp) and resolves swept contacts at 1 kHz. The endpoint is used only for comparison. Input interlocks, display performance, physical blade clearance and real-world handling need separate evidence.

## Northbank 0.4.1 record

A separate check of `kiln-041-c` with the default location and an archived 0.4.1 benchmark reproduced the three Northbank rows. It recorded 1,437 support hits over 53,150 ticks and a maximum endpoint difference of 0.0362 mm. All three Northbank pads used zero yaw and a launch height of 0.077423 m after applying the centre-of-mass offset.

| Pad | Start X, Z (m) | Benchmark endpoint X, Y, Z (m) |
|---|---|---|
| apron | 0, 66 | 0.233452, 4.414067, −82.95831 |
| cooling | −44, −99 | −44.10868, 5.459273, −204.483 |
| dispatch | 158, 178 | 169.0001, 2.448043, 137.9735 |

| Reference input | SHA-256 |
|---|---|
| Stock fixture | `e50075127f97193c62d1383bf3d0e66023fb199520b7a93220ecf7e04f94a44e` |
| Controller DLL | `20db87cb98a01b542a92a85f00adb362fd6c4d6d41898956addaadf33e283cb5` |
| Original 0.4.1 benchmark from the earlier study | `e91d0a431d0921b14736e1afe8dd0052285621051fdcb88b0a687698c0b21845` |
| 0.4.1 benchmark used in the compatibility check | `f3f3d3fe7462cee374f4539544a55db681e796cd14cdc482a16b74e398754791` |
