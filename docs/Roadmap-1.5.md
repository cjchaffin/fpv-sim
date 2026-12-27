# Kiln FPV Roadmap — Desktop and iOS

This roadmap builds on the verified **1.0.0** baseline while preserving Kiln's core architectural split:

- **Flight & Physics Core (`src/flight/Flight.hpp`, `kiln.dll`, `bf_flight.dll`):** Deterministic 1 kHz SI rigid-body plant and virtual Betaflight 2025.12.0 beta (SimITL). Protected by deterministic replay and handling regression checks so flight feel never drifts accidentally.
- **Game & Feature Layer (`game/` in Godot):** Maps, visuals, race courses, wind and turbulence, UI, DVR/ghosts, Latency Lab, and Nathan's (`pinkastronaut00`) 3D flight tracers.

---

## Release 1.5.0 — Fleet, Race Modes, Dynamic World & Multiplayer Prep · Shipped

### 1. Multi-Class Open-Prop Fleet
Built on the existing `Flight::Config` SI plant and `PartsData.gd` catalog (leaving the 5" K5 Freestyle baseline unchanged):

- **3" Sub-250g Micro:** 4S pack, low rotational inertia, tight-gap freestyle handling.
- **5" Freestyle:** Existing K5 baseline (unchanged reference).
- **5" Spec Racer:** Ultralight Dash frame, high-KV 6S setup, aggressive pitch/throttle response.
- **7" Long-Range Cruiser:** Higher mass and inertia, high-capacity 6S/Li-Ion pack tuned for the 4 × 4 km Estuary map.
- **Class-Matched Betaflight Profiles:** Each class ships with a matched default virtual Betaflight PID/rate profile so it flies properly out of the box without manual retuning.
- *(Ducted whoops are intentionally deferred to **2.5** so ducted aero, wall-bounce restitution, and indoor maps land together.)*

### 2. Race Modes & "Fly-to-Build" Track Creator
- **Fly-to-Build Track Recording:** Reuses Kiln's existing 3D DVR path recording. Start a track recording, fly the desired line through any map (turns, gaps, dives, straightaways), and stop—or drop gates live mid-flight with a button/switch.
- **Automatic Gate Generation:** Places gates along the recorded flight spline, automatically oriented perpendicular to the flight velocity vector at turn apexes, altitude transitions, and straightaway intervals.
- **Review & Nudge Mode:** Step gate-by-gate (mirroring the existing `G` cue-stepping flow) to nudge position/height/yaw, swap gate types (standard gate, dive gate, double/split-S, flag/pylon), or add/delete individual gates.
- **Shareable Course JSON:** Saves built-in and custom tracks in a simple, versioned JSON format so pilots can trade tracks without touching C++.
- **Race Loop & Timing:** 3-2-1 pad launch countdown, gate trigger volumes, missed-gate detection, live split & lap timer HUD, and automatic personal-best + ghost saving per map, course, and drone class.
- **Stock Courses:** Ship starter courses on Northbank, Tideway, Violet, and Estuary.

### 3. Dynamic World: Wind & Turbulence
- **Wind & Turbulence Controls:** Wire per-map wind presets and a Hangar wind/turbulence toggle into the `Environment.wind` and `Environment.turbulence` hooks already present in `src/flight/Flight.hpp` (default **off** so baseline benchmarks and handling tests remain identical).

### 4. Multiplayer 2.0 Foundation (Zero Netcode Yet)
Eliminates architectural rewrites before live multiplayer starts in 2.0:

- **Multi-Drone Remote Renderer:** Generalize ghost rendering into an *N*-drone remote aircraft layer supporting smooth pose interpolation, prop spin, callsign tags, and 3D flight tracers. Immediately unlocks **multi-ghost racing** in 1.5 and renders live players in 2.0.
- **Network-Ready Snapshot Schema:** Compact ~30–60 Hz state packet (`position`, `quaternion`, `velocity`, `motors`, `timestamp`) plus one-file **Ghost + Course + Tune pack** export/import for asynchronous head-to-head racing between pilots.
- **Versioned IDs:** Stable map, course, and aircraft-class identifiers for 2.0 lobby matching and rule verification.

### 5. Wireless Wi-Fi UDP Joystick Input
- **ELRS 3.4+ Wi-Fi UDP Joystick:** Receive stick and switch channels streamed over Wi-Fi UDP from ELRS 3.4+ transmitters and modules in Wi-Fi joystick mode, so pilots can fly the sim wirelessly on desktop without a USB cable.
- **TBS Tango 2 / Crossfire / Tracer Wi-Fi UDP:** Support the TBS Wi-Fi UDP joystick stream from the Tango 2 and Crossfire / Tracer transmitters alongside ELRS, with the same channel mapping, calibration, and disconnect handling as existing radio input.
- **Shared Platform-Agnostic UDP Input Backend:** Implement both protocols behind one UDP input backend in the input/game layer (`game/`), so the same code can be reused by a future iOS port.
- **Flight Core Untouched:** UDP input only feeds normalized stick channels into the existing input path. The deterministic 1 kHz flight core (`src/flight/Flight.hpp`) stays unchanged, and baseline handling regressions must remain identical.

---

## Release 1.5.1 — Flight, Race & UX Polish · Included in 1.6

- **Solid Race Gates:** Physical collision hitboxes on race gate posts, crossbars and flag poles.
- **Clearer Race Cues:** Directional entry cues on gates, sharp-turn next-gate cues, cleared-gate dimming with a start/finish lap reset, inside-apex flags, and removal of the double split-S gate.
- **Wind on the Maps Screen:** Wind, wind heading and turbulence controls move to the Maps screen.
- **No-Drain Battery Testing:** An optional Settings toggle for battery testing without drain, with live voltage sag. Real battery drain stays on by default.
- **Workbench & Radio Setup:** A unified Workbench Aircraft and Presets menu, Betaflight-style Radio Setup AUX switch mapping, and a class-by-class build and connector realism pass.
- Course exports preserve existing edits, and saved course navigation remembers the selected page.

---

## Release 1.6.0 — Turtle Mode and platform preparation · Windows release

The [Windows release](Release-1.6.md) adds Turtle Mode, in-app Tango II throttle calibration and Wi-Fi recovery. It separates input, storage and controller loading from the shared flight loop. Gate C returned 12 exact traces from macOS ARM64 and the iOS Simulator using the original closed-loop harness. The [iOS prototype](#ios-flight-feasibility) now targets an interactive K5 flight in the Simulator. Check the shared controller session on each new baseline and measure a signed device separately.

### Regression checks

1. Freeze the 1.5.1 K5 reference and its three closed-loop replay cases. Repeat each in a fresh process and retain the existing comparison criteria.
2. Start with controller loading. Keep the Win64 DLL path working and test the same lifecycle with a statically linked test provider. Preserve the 1 kHz step, reset behavior and failure reporting. Inventory input and profile dependencies in parallel.
3. Compare two runs per case on each Apple target. Report the first divergent tick and signal for any mismatch. Track physical device evidence separately.
4. Verify the Windows package against the reference, save and restart tests, radio recovery and Northbank frame times. Keep 1.5.1 available for comparison. The first Apple scene targets K5 launch, flight, disarm and reset with touch and synthetic input.

### Optional community flight tracer

Review the [contributor handoff](https://github.com/cjchaffin/fpv-sim/issues/4) when both scripts are available. Check capture, pause, replay, history gaps, disarm, map changes, Fly-to-Build keys and frame times. Include it in the next suitable build after those checks pass. No separate patch release is scheduled.

## Release 2.0 — Desktop multiplayer and single-player iOS beta · Planned

| Scope | Target |
| --- | --- |
| Shared | Mix and match parts within each aircraft class. Preserve aircraft tuning, maps, wind, practice, solo racing, the track creator, ghost racing and replays. |
| Desktop | Build live lobbies on the 1.5 snapshot schema and remote-drone renderer. Support synchronized starts, live splits and leaderboards, tandem freestyle and optional class, wind and course rules. Retain USB input and the external Betaflight App. |
| iOS | Ship a single-player beta independently, with touch controls, the shared Wi-Fi UDP joystick input for ELRS and TBS, and mobile graphics settings. Defer USB input and the external desktop App. |

Exclude live multiplayer, lobby discovery and matchmaking from the iOS build. Keep local ghost racing and Wi-Fi joystick input independent of online services. Any future iOS multiplayer work needs a separate scope decision. Desktop 2.0 can ship while iOS validation continues.

## Release 2.1 — Flight parity and mobile performance · Planned

Use shared updates to close measured handling and feature gaps. Measure sustained frame pacing, input latency, memory and thermal behavior on supported iOS devices. Reduce rendering cost before changing the flight model.

---

## Release 2.5 — Whoops & Indoor Flight · Planned
- **65 mm / 75 mm Ducted Whoops** with 1S/2S sag modeling and matched micro Betaflight PIDs. A community contribution is in progress.
- **Two Small Physics Additions to `Flight::Config` & `Collision.hpp`:**
  - Ducted horizontal drag and ground/ceiling-suction aero terms.
  - Per-craft collision bounce restitution and turtle-mode / non-fatal wall-contact behavior.
- **Dedicated Indoor Maps:** Purpose-built tight-space house and warehouse maps designed around whoop scale.

---

## Release 3.0 — Moving Chase Targets · Planned
- **Road-Aware Moving Chase Targets:** Moving vehicles to chase (cars on street maps, boats on water maps) that follow real roads, lanes, and waterways.
- **Collision-Aware Vehicle Pathfinding:** Per-map routes with ground snapping and obstacle clearance, so chase vehicles stay on drivable surfaces and never pass through buildings or walls.
- Deferred from 1.5: the early spline-loop prototype ignored roads and clipped through walls, and proper road-aware, collision-aware pathfinding needs a dedicated design pass.

---

## iOS flight feasibility

1. **Establish a reference.** Run the same aircraft, tune, starting conditions and synthetic stick sequence through desktop virtual Betaflight. Record motor commands, body rates, attitude and position for hover, throttle changes, rolls, recovery and reset.
2. **Try the real controller first.** Investigate an ARM64 build of the [virtual firmware](../firmware/README.md) behind Kiln's controller interface. Start with one aircraft and a simple scene. Keep the 1 kHz physics step independent of the display refresh rate. Use virtual sensors and loopback input only.
3. **Measure on Apple hardware.** Define acceptable errors and timing budgets before comparing replay results. Test sustained flight, touch input, Wi-Fi signal loss and suspend/resume. Record device, duration, missed steps and deviations. A desktop trace alone establishes only the baseline.
4. **Decide what can ship.** Review [component licenses](../firmware/licenses/NOTICE.txt), source obligations and [Apple's distribution terms](https://developer.apple.com/support/terms/apple-developer-program-license-agreement/) separately from technical feasibility. If the existing controller cannot be used, evaluate an independently implemented Kiln controller against the same reference. Identify approximations and unsupported tuning features explicitly.

## Shared development and release policy

- Maintain one codebase and integration branch. Share simulation, aircraft, tuning, maps and race rules. Isolate device input, rendering settings, storage and optional services behind platform interfaces.
- Version aircraft, tune, course and ghost formats together. Test round trips in both directions and report unsupported content before loading or overwriting a file.
- For each shared change, run common regressions and platform-specific checks. Track unsupported features and measured differences in the release notes. Keep release dates and packaging independent.
- Carry this policy into 2.5 indoor flight and later content. Review platform exceptions at each milestone without making desktop delivery wait for mobile-only work.

---

## Contributing & Review Policy

- Community pull requests against any roadmap item (1.5, 2.0 or 2.5) are welcome. Open an issue first if you want to confirm scope before building.
- External contributions are reviewed by the maintainers and tested against Kiln's verification suite before they are merged to `main`.
- Flight-core changes (`src/flight/`) require deterministic regression verification, so the established flight feel cannot drift by accident.
- The maintainers may also contribute roadmap items directly.
