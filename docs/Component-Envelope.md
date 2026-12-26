# Flight margins for the expanded component catalog

The 0.7 catalog passed the independent 1 kHz model checks on **18,630 compatible builds**. All climbed with full power. A low motor limit can leave some combinations unable to support their weight. The bare solver also shows slow lateral movement on a flat pad while disarmed.

These results cover the simulated controller, electrical and flight models and shared collision code. They use full synthetic packs, still air and estimated components. They do not establish real aircraft performance, hardware ratings, pilot handling, Betaflight behavior or packaged game readiness.

## Reproduce

Use Python 3.10 or newer from an x64 MSVC developer prompt. Set `GODOT` to the portable Godot 4.8 Windows console executable beside its companion. Set `SCRATCH` to an absolute local working directory outside the checkout. From the project root run

```bat
python -B tests\flight\envelope.py --godot "%GODOT%" --scratch "%SCRATCH%"
```

The [runner](../tests/flight/envelope.py) uses a fresh subdirectory with a private engine copy, profile directories, tiny headless project, native sources and compiler outputs. It runs the [fixture exporter](../tests/flight/envelope.gd), checks the exact accepted and rejected sets against a separately enumerated matrix, then builds and runs [PropSupport](../tests/world/PropSupport.cpp) and the [flight harness](../tests/flight/envelope.cpp). It needs neither a firmware binary nor an editor import. See `support.log`, `legacy.log` and `expanded.log` in the printed directory. Within it the native commands are

```bat
PropSupport.exe
envelope.exe fixtures.txt.legacy --legacy
envelope.exe fixtures.txt
```

The three loads use the [original equipment choices](Validation.md#flight-envelope-across-the-catalog). Standard retains the default equipment. Light uses analog video, the F4, nano receiver and no guards. Loaded adds the full action camera, long antenna, GNSS, heavy guards and 100 g of ballast. Each crosses five frames, seven motors, nine props, seven packs and five ESCs. The exporter bypasses linked part edits while crossing these axes so a rejected build cannot silently turn into a different one.

| Coverage | Count |
| --- | ---: |
| Raw combinations over three loads | 33,075 |
| Rejected with a reason | 14,445 |
| Standard / light / loaded accepted | 6,086 / 6,458 / 6,086 |
| 4S / 6S accepted | 3,654 / 14,976 |
| 5.0 / 5.1 / 5.2 inch accepted | 8,964 / 8,592 / 1,074 |
| 6S XING2 and 5140 combinations using the fitted response | 288 |

The original **2,592** rows were byte-identical to the earlier catalog export. The legacy run retains the original release-height check at exactly one second and the hard-drop speed limit on ticks 2,001 through 3,000 for 236 builds. All reported ranges matched the original run, including 2.551737 mm/s RMS across the 236,000 hard-drop samples.

## Drive and flight

The model begins each test with a fresh pack. The hover test primes the motors and requests zero rates for one second. The punch uses 200 ms at full throttle and 300 ms at minimum armed throttle. Body spin begins at (+450, +900, −750) °/s. The controller arrests the rates without commanding a level attitude.

| Metric | Expanded range |
| --- | ---: |
| Mass | 472.0–1,073.4 g |
| Hover command / mean primed drive including idle | 14.72–57.04% / 19.41–59.41% |
| Primed RPM | 8,861–16,169 |
| Vertical velocity after one second at estimated hover | −0.001274 to +0.007910 m/s |
| Climb after 200 ms at full throttle | 2.101–14.674 m/s |
| Peak pack current / instantaneous resistive drop | 111.55–245.71 A / 1.646–6.246 V |
| Minimum loaded bus voltage divided by cell count | 3.145–3.878 V |
| Charge used over the 500 ms step | 3.029–9.901 mAh |
| Last tick above 10°/s after spin / final rate at 1.2 s | 156–972 ms / 0.268–3.149°/s |
| Isolated front-right strike loss / recovery to 90% RPM | 99.15–100% / 51–86 ms |

Phase current stayed inside the configured drive limits and the largest absolute bus residual was below 0.1 µV. Both prop directions were tested per build for **37,260** panel contacts. The other three rotors retained exactly their pre-contact RPM. Recovery used constant commands and a restrained frame away from the panel.

**Optional 50% drive.** An additional cold start applies the same 0.5 normalized motor command to all four rotors for 500 ms with the frame restrained in free air. Final thrust divided by weight ranged from 0.7313 to 5.8552. **250 of 3,654 builds on 4S** were below unity. All 14,976 on 6S were at or above unity. The lowest ratio was `loaded/brace235/m1680/bi40/p4s1500/sixty`. This isolates available thrust at a low cap. It does not include maneuvering authority, a partially depleted pack or a firmware mixer.

## Why the hull changes

The original 73 mm body sphere centered 8 mm above the motor plane reaches 65 mm below it. A 5.1 inch rotor sphere reaches 64.77 mm. The 5.2 inch option reaches 66.04 mm and would put the level craft on four prop tips. For prop diameters over 5.1 inches only, [Collision.hpp](../src/world/Collision.hpp) sweeps a second body sphere with the same radius, lowered by the extra rotor radius. On 5.2 inches that is 1.27 mm. The resulting depth of **66.27 mm** restores a 0.23 mm margin below the tips. Side reach stays 73 mm, upper reach stays 81 mm and initial pad clearance is 5.73 mm for positive vertical CG.

The focused suite passed 502 assertions on 235 and 242 mm wheelbases with 5.0, 5.1 and 5.2 inch props. It probes the first level support and IMU impulse, both side walls, the roof, a finite shelf corner, each tilted motor corner and individual rim strikes with each spin direction. An additional one-off comparison ran the old and new solver on the same original contacts. All 3,305,184 calls matched bit-for-bit for impact speed, corrected position, velocity, angular velocity, specific force and rotor RPM.

## Drops and disarmed pad

The expanded run reports early excursions and checks every sample on ticks 3,001 through 4,000 for positive contact, total speed below 9.80665 mm/s and angular speed below 5°/s. This extra observation time allows the model to roll after impact. The original matrix still has its own strict timing test.

| Drop from 0.38 m CG height | From rest | Initial downward speed 12 m/s |
| --- | ---: | ---: |
| Builds | 18,630 | 1,694, every eleventh starting with the first |
| Impact speed | 2.411–2.474 m/s | 12.099–12.165 m/s |
| Last excursion from contact or motion limits | 2,180 ms | 2,260 ms |
| Final second samples | 18,630,000 | 1,694,000 |
| Peak final second speed | 7.182 mm/s | 7.150 mm/s |
| Peak final second angular speed | 3.840°/s | 3.933°/s |

At exactly one second two ordinary drops exceeded the motion limits. Continuous sampling found 144 builds with an excursion at or after that point. Nine hard-drop builds exceeded the earlier speed gate for 102 individual ticks between 2 and 3 seconds. The last was `loaded/brace235/m1680/hqv2/p1800/sixty`. Those nine remained in contact throughout that window. All 20,324,000 final-second samples passed. Hard-drop final-second RMS speed was 2.585581 mm/s.

A controlled replay of `loaded/brace235/m1950/bi40/p1800/mini52` explains one roll. The CG sits 2.498 mm forward of the center, so the level body contact gives a pitch impulse. A 12.15091 m/s hit at 25 ms produced −215.54°/s about body X. The craft tilted past 90° at 635 ms. At 2,001 ms it was tilted 168.21° and moving at 13.77 mm/s under 0.99986 g of specific force. At 4 s it was moving at 2.06 mm/s. Repeating the same drop with only `cg.z` set to zero gave the same impact speed and zero pitch or overturning.

**Launch is separate.** The cold disarmed pad test starts at 72 mm plus any positive CG height. Over 55,890,000 ticks, motor commands, duty, thrust and RPM stayed at zero. All builds maintained contact over ticks 1,001–3,000. Maximum height span in that window was 0.006876 mm, tilt reached 1.1383° and instantaneous speed reached 13.653 mm/s. The last speed or rate excursion occurred at 2,724 ms. Maximum lateral displacement was 3.547 mm over three seconds, including up to 1.271 mm from seconds one to three.

The bare solver still creeps sideways. Three extended disarmed probes report horizontal displacement from spawn at 60 seconds.

| Load / frame / motor / prop / pack / ESC | Offset |
| --- | ---: |
| `standard/yard225/m1850/tri43/p1300/fifty` | 11.0382 mm |
| `loaded/light215/m1850/tri43/rl3/compact` | 31.8759 mm |
| `loaded/light215/m2020/hqv2/p4s1500/mini45` | 39.6043 mm |

These probes call the physics model and collision solver directly. See the [stationary hold](Pad-Rest.md) and [game-level pad checks](Pad-Review.md) for the free-flight behavior.

## Reproduction fingerprints

Godot 4.8 stable `6b1d9928d`, x64 MSVC C++17, `/O2 /MT /W4 /WX /fp:precise`. SHA-256 prefixes identify this isolated run.

| Input or result | SHA-256 prefix |
| --- | --- |
| `Catalog.gd` / `PartsData.gd` | `7C2E5DDC364A77D2` / `6D3747115CC7DF55` |
| `Flight.hpp` / original `Collision.hpp` | `5BBC1C7BA7984996` / `C43C13B8E60E09E5` |
| Revised `Collision.hpp` | `C49BFB9926931586` |
| Accepted fixtures | `2B7B4EB6A076360C` |
| Legacy fixtures | `A7D0B8B45E6BE231` |
| Rejected fixtures and reasons | `88680B759F6C9A34` |
| `support.log` / `legacy.log` / `expanded.log` | `86576C5DB23AEF84` / `CCED1A09995C9B36` / `F762377AE44DE431` |
