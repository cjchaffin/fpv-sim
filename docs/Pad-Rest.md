# Waiting on a launch pad

**0.7 · 26 December 2026 UTC.** A disarmed aircraft can creep a few centimetres while the contact solver counters gravity. [PadRest](../src/flight/PadRest.hpp) holds the settled pose only after a quiet wait on level ground. It is off by default. The tests below cover the native implementation. The [game-level review](Pad-Review.md) covers all 27 launch locations and the transition into flight on both controllers.

## One-minute waits

The [MSVC test](../tests/flight/PadRest.cpp) ran each aircraft twice in still air on a level slab, once with ordinary contact resolution and once with rest enabled. Values are horizontal distances from the starting point after 60,000 one-millisecond steps. Each pair used the same [collision model](../src/world/Collision.hpp), including the extra lower hull for 5.2-inch props.

| Virtual build | Mass | Ordinary solver | Rest enabled | Movement from 1 to 60 s |
| --- | ---: | ---: | ---: | ---: |
| Stock K5, 5.1 in | 670 g | 11.038 mm | 0.292 mm | 0 mm |
| Loaded Light X 215, 5.1 in | 863 g | 31.876 mm | 0.510 mm | 0 mm |
| Loaded Light X 215, 4S, 5.0 in | 818.7 g | 39.604 mm | 1.960 mm | 0 mm |
| Loaded Braced 235, 4S, 5.2 in | 890.6 g | 30.349 mm | 0.508 mm | 0 mm |

All four settled at 500 ms. Position and attitude at capture matched the ordinary solver exactly. The initial roll onto the supports remains visible. Voltage, current, used capacity and state of charge matched at every tick. The stationary accelerometer measured one gravity in body coordinates.

## Integration

[KilnCore](../src/Kiln.cpp) keeps one `kiln::PadRest` per simulation, outside the flight model. The `reset_pad` entry point opts in for free flight from an authored pad. Demonstrations, analysis, arbitrary starting poses and drops use `reset`. Reconfiguration and site replacement cancel the hold.

```cpp
#include "flight/PadRest.hpp"
// KilnCore member
kiln::PadRest rest;

// Alongside craft.reset(), before the first flight tick
rest.reset(onLaunchPad);

// Non-stationary 1 ms loop in KilnCore::tick, after controller processing
air.heightAboveSurface = site.height(s.position, .65);
rest.beforeStep(craft, air, arm || rc.armed);
craft.step(rc, air, bf_active ? &drives : nullptr);
if (!bf_active) requested = view(s.targetDps);
const double contact = site.resolve(craft, start, before);
rest.afterStep(craft, site, contact);
history.record(s);
```

Retain the host’s original pre-step pose, firmware call, time, impact reporting and audio logic. Pass the arm request even while the firmware is still deciding whether to arm. The first request ends eligibility until reset. Never enable the hold on a later landing, interruption or disarm.

* The initial body must be cold, upright and at the authored 72 mm start plus the existing vertical centre-of-gravity correction. Wind and gusts always bypass rest.
* After 250 ms of normal physics, require 250 successive supported ticks within 0.35 mm of a reference pose, 0.025 mm vertically and about 0.115° of rotation. Capture also requires speed at most 7 mm/s, rotation at most 0.07 rad/s and normal approach speed at most 17 mm/s. Give up after three seconds.
* Each held step still computes gravity and resolves contact. Five vertical rays check the original horizontal plane under the centre and four hubs. A changed pose, a moving rotor, a normal impact of at least 35 mm/s, a position correction of 12 µm or more, lost support or any failed check releases the aircraft without undoing that step. Controller rate history follows the stationary gyro so an immediate arm has no artificial derivative spike.
* In three alternating 18,000-tick trials at Northbank’s apron, the median native step took 4.87 µs without rest and 6.53 µs with rest. This includes the collision pass and height query. It excludes firmware, audio and rendering. Once ineligible, the guard makes no additional world queries.

## Pad clearance

The revised lower hull extends 1.27 mm farther down for 5.2-inch props. In [World.gd](../game/site/World.gd), compute the largest prop radius before the body check. Extend only the start of the existing 1.45 m vertical sweep. The two body-centre paths overlap and have the same radius, so their union needs one cast.

```gdscript
var extra = maxf(0.0, radius - 5.1 * 0.0127)
if core.probe_site(body - Vector3.UP * extra, body + lift, 0.073) >= 0:
    return false
```

The old start missed a 6.4 mm centre bump. Lowering both ends missed a ceiling that overlapped the original top by 0.4 mm. The extended sweep caught both. All 27 authored starts have horizontal support, with origin heights of 71.9986 to 72.0005 mm. Sweeping the enlarged body path and the four rotor paths at each of five wheelbases left at least 5.728 mm of spare radius, exceeding the draft catalogue’s maximum horizontal CG shift of 5.145 mm. No pad elevation change is needed. Sloped starts keep the ordinary solver.

## Verification

Run from an x64 MSVC developer PowerShell with `$root` set to the source checkout and `$scratch` set to an empty absolute directory outside it. Use the revised hull for the default test.

```powershell
Set-Location -LiteralPath $scratch
$env:TEMP = $scratch
$env:TMP = $scratch
cl /nologo /std:c++17 /O2 /fp:precise /W4 /WX /EHsc /MT /utf-8 /I"$root\src" "$root\tests\flight\PadRest.cpp" /Fe:PadRest.exe
if ($LASTEXITCODE -eq 0) { .\PadRest.exe }
```

The revised hull (`c49bfb9926931586`) passed 1,730,324 checks. A separate compile against the original hull (`c43c13b8e60e09e5`) passed 1,489,747 using `PadRest.exe --legacy-hull`. The latter requires the unstable 5.2-inch fixture to remain fully simulated. Both use [Flight.hpp](../src/flight/Flight.hpp) `5bbc1c7ba7984996`. These are SHA-256 prefixes. Tests compare wake steps with an unguarded copy of the same state, including a side obstacle, arm at the capture boundary, missing floor, gusts, slopes and drops.

Additional isolated native checks used the proposed catalogue and the [stock route audit](Controller-Flights.md).

* With the revised hull, all 18,630 numeric configurations in fixture set `2b7b4eb6a076360c` settled within 500–1,166 ms and stayed held to 1.5 s. The original hull left all 1,074 combinations with 5.2-inch props awake. The four tabulated builds also passed two-second waits on each of the 27 launch pads.
* Both collision revisions and both pinned virtual controllers (`20db87cb98a01b54`, `6d6a2959312e55c3`) reproduced all eleven guided flights, even when deliberately opting in. Fifty native values per tick matched the reference byte for byte across 204,450 ticks in each pass. The guided arm request at 300 ms ends eligibility before capture.
* With the revised hull, both controllers flew all four builds after waits of 499, 500 and 60,000 ms. All 24 synthetic flights released immediately on request. Firmware armed within seven simulation ticks. The test used 100 ms at zero throttle followed by 400 ms at 60% throttle. All climbed, including after a full minute of rest.

These checks used synthetic commands and virtual firmware only. The hold is a launch aid for a stationary contact approximation. It does not model real landing gear, surface friction or measured hardware behavior.
