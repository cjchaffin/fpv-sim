# Did the three stock routes touch anything after launch?

**No solver contacts occurred after takeoff in the three native replays of candidate `kiln-041-c`.** All 1,437 solver passes with a hit were launch support. Across 53,150 simulated milliseconds, no contact reduced rotor speed and the final positions were within 0.037 mm of the recorded benchmark positions.

The game counts an impact only when normal approach speed exceeds 1 m/s and a 220 ms cooldown has expired. See [Kiln.cpp](../src/Kiln.cpp). A zero in that counter alone cannot rule out a gentle brush. This separate check observes [Collision.hpp](../src/world/Collision.hpp) inside every solver pass, including light touches, resting support and overlap corrections.

## Results on 26 December 2026 UTC

| Stock stick trace | Ticks | Raw hit passes | Ticks with hits | Last support (ms) | Clear (ms) | Later hits | Endpoint difference (mm) |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Turbine loop](../game/lines/TurbineRun.gd) | 15,200 | 482 | 387 | 427 | 499 | 0 | 0.0059 |
| [Tower dive](../game/lines/CoolingDive.gd) | 14,750 | 476 | 382 | 420 | 469 | 0 | 0.0078 |
| [Dispatch roll](../game/lines/DispatchRun.gd) | 23,200 | 479 | 385 | 424 | 495 | 0 | 0.0362 |

All three first touched the launch surface at 38 ms. The arm request begins at 300 ms and takeoff power at 400 ms. Peak normal approach speed was 0.3726 m/s. The craft center traveled at most 0.291 mm horizontally from its starting point while supported. A single tick can involve up to five solver passes.

“Clear” marks the first sample more than 10 mm above the initial reset height after takeoff power. This gives the quad room to leave its initial settling motion. Every earlier hit had an upward normal with Y greater than 0.99999, a contact point within 2 mm of pad height and horizontal craft-center travel below 1 mm. The solver recorded no hits between last support and the clear marker either.

**Negative control.** A separate panel test puts the front-right rim 0.3 mm from a vertical face and advances one millisecond at 0.7 m/s. It returned five hit passes. Two reduced front-right RPM, together taking it from 10,800 to zero. The impact threshold would count zero. The check fails if this contact or its rotor response disappears.

## Reproduce

Use Python 3.10+ in a Windows x64 Visual Studio developer PowerShell with `cl` on PATH. Start at the checkout root. Set `$work` to the absolute local build work directory. [Building.md](Building.md) describes the toolchain. Pass the expanded Godot import project created by [build.py](../tools/build.py) under `work/out`. The playable package under `work/stage` lacks the expanded source tapes and mesh.

```powershell
python -B tests/flight/contacts.py --project "$work\out\kiln-041-c" --scratch "$work\contacts-041-c"
```

Choose a fresh absolute scratch directory outside the checkout and the expanded project for each run. The [driver](../tests/flight/contacts.py) copies the verified controller, model headers and [native test](../tests/flight/contacts.cpp) there. It adds two observation points only in the scratch copy of the solver and compiles with MSVC C++17. The harness uses `:demo:` in memory, checks that the virtual controller port stays closed and never opens a pilot profile. It requires no game launch, GPU, physical receiver or network access.

Optional arguments support additional checks.

- `--benchmark` points to a completed `benchmark.json`. The script checks the seed, all three route IDs, ticks, counters and endpoints against the reference. It accepts 0.1 mm of numerical variation in those printed coordinates. The native replay independently needs to finish within 0.2 mm of each reference position to allow for the displayed decimal precision.
- `--fixture` points to `stock-1000-exact/fixture.txt` from the [host replay](Validation.md#reproduction) with its native comparison enabled. The supplied bytes must match the embedded stock fixture.
- `--controller-sha256` accepts the expected SHA-256 from a separately trusted controller rebuild. This selects an alternate binary and the report labels it accordingly. Use the default for the original 0.4.1c controller.

## Reference and limits

The 670 g stock 6S airframe uses the 22 physical fields exported by [replay.gd](../tests/flight/replay.gd) in its `fixture()` order during the 0.4 stock study. Both the checkout and expanded import must match the recorded SHA-256 values for [Catalog.gd](../game/catalog/Catalog.gd), [PartsData.gd](../game/catalog/PartsData.gd), [StickTape.gd](../game/lines/StickTape.gd) and the three event scripts, allowing for line endings. The driver extracts the actual stick events. It never feeds the expected endpoints into vehicle motion.

Each start uses zero yaw and a pad Y of 0.072 m plus the float32 center of mass offset, giving 0.077423 m. Recorded world coordinates are in metres.

| Pad | Start X, Z | Recorded endpoint X, Y, Z |
|---|---|---|
| apron | 0, 66 | 0.233452, 4.414067, −82.95831 |
| cooling | −44, −99 | −44.10868, 5.459273, −204.483 |
| dispatch | 158, 178 | 169.0001, 2.448043, 137.9735 |

The geometry check follows [World.gd](../game/site/World.gd) for Northbank seed 198604. It hashes the ordered little-endian float32 XYZ coordinates of the 425,480 solid triangles and verifies all three pads. Camera markers, materials, lighting and decorative faces are excluded. A changed material key passed. A single flipped bit in a solid coordinate, an edited tape, an incorrect controller digest and a shifted benchmark endpoint were each rejected.

| Reference input | SHA-256 |
|---|---|
| Ordered solid triangles | `e689e17d15ffe70feebe7ac30e00b6ce4dc6af5cc1975c0c18c95ec7f518d82c` |
| Stock fixture | `e50075127f97193c62d1383bf3d0e66023fb199520b7a93220ecf7e04f94a44e` |
| Controller DLL | `20db87cb98a01b542a92a85f00adb362fd6c4d6d41898956addaadf33e283cb5` |
| Original benchmark file, for provenance only | `e91d0a431d0921b14736e1afe8dd0052285621051fdcb88b0a687698c0b21845` |

The native loop submits the scheduled arm request and normalized sticks directly to the virtual controller. It follows [Firmware.inc](../src/Firmware.inc) for idealized sensor feedback, then steps the [model](../src/flight/Flight.hpp) and resolves swept contacts at 1 kHz. This isolates route contact behavior. Input interlocks, render timing, physical blade clearance and real-world handling need separate evidence.
