# Kiln FPV · version roadmap

Open the [live dashboard](../outputs/Open%20Dashboard.cmd) on Windows for the current version checklist. Its [data](../outputs/Board.json) and the [build ledger](../outputs/Build-Status.md) describe the latest verified status. The ledger’s **Current playable** entry identifies the installed package. Only a delivered version has passed the release check. A successful test of a feature or candidate is an intermediate result.

The [six original stages](../outputs/Build-Plan.md) reached a complete Windows release at 0.4.1. Those stages remain visible as the baseline. Further releases follow this order. Patch versions identify individual builds within a milestone.

| Version | What the pilot gets | Evidence to collect |
| --- | --- | --- |
| 0.4.2-maps | Four separate flight areas and 23 starts | Switch areas, lift off and reset at the new pads, then recover the last selection after a restart. |
| 0.4.3 | Nine guided demonstrations, safer map changes and clearer controls | Replay through virtual Betaflight, check actual contacts, verify launch clearance and inspect the package at several aspect ratios. |
| 0.4.3-latency | [Latency lab](Latency.md) across the four maps | Compare two views of one flight. Keep the map, pilot and saved delays unchanged when inspecting a recording. |
| 0.4.4-night | [Violet City](https://github.com/cjchaffin/fpv-sim/issues/4), an original night district with four launch pads | Verify the avenue and rooftop lines, lighting in both video formats, collisions, restart, timings and all eleven delay examples. |
| 0.5 | Flight realism, aircraft matching and radio refinement | Repeat controlled maneuvers with the same battery, input and camera setup. Compare simulation traces with matched measurements where available. Test the radio interlock, calibration and recovery. |
| 0.5 BF | [Full simulated Betaflight screens](#05--simulated-betaflight-screens) inside Kiln | Test each of the nine areas below with the virtual controller, save a separate aircraft, restart and check the result in flight. |
| 0.6 | New lighting, materials and environmental detail | Compare the same routes through open sky, shadow and interior transitions. Check visibility at speed, frame times and memory. |
| 0.7 | Expanded aircraft customization and component records | Confirm sources, dimensions, physical consequences and compatibility. Upgrade saved aircraft and verify the source tune survives edits to a copy. |
| 0.8 | [Estuary Quays at 1 km](Connected-World.md), [the 2 km harbour](Outer-Harbour.md) and [Longshore at 4 km](Sound.md) | Fly across joins, measure frame times, loading and density of usable flight lines, then decide whether to expand. |
| 0.9 | [Local DVR, rewind, saved spots and ghosts](Practice.md) | Compare playback to the recorded flight. Check seeking, time alignment, storage, re-entry and safe control transfer. See the [Windows checks](Practice-Release.md). |
| 1.0 (released) | A polished, validated Windows simulator | Repeat the acceptance flights, input checks, performance survey and recovery tests on the release package. Report hardware and data limits explicitly. |

**1.5.0 is released.** The current release and the upcoming releases are summarized below. The detailed 1.5–2.5 feature plan is in the [1.5–2.5 roadmap](Roadmap-1.5.md).

## Upcoming releases

| Release | Status | Focus |
| --- | --- | --- |
| [1.5.0](#150--shipped) | Shipped | Fleet, race modes, wind, multiplayer prep and Wi-Fi UDP input |
| [1.5.1](#151--pilot-testing) | Pilot testing | Flight, race and UX polish |
| [1.6](#16--windows-preview) | Windows preview | Shared platform interfaces, Tango II calibration and Apple replay checks |
| [2.0](#20--planned) | Planned | Desktop multiplayer, shared parts catalog and separate single-player iOS beta |
| [2.1](#21--planned) | Planned | Shared updates, mobile performance and flight parity |
| [2.5](#25--planned) | Planned | Whoops and indoor flight |
| [3.0](#30--planned) | Planned | Moving chase targets |

### 1.5.0 · Shipped

- **Multi-Class Open-Prop Fleet:** 3″ Micro, 5″ Freestyle, 5″ Racer and 7″ Cruiser, each with a matched virtual Betaflight profile. The 5″ K5 Freestyle baseline is unchanged.
- **Race Modes & Fly-to-Build Track Creator:** Looped racetracks, ghost and personal-best timing, DVR spline auto-gates with review and nudge, and shareable course JSON.
- **Wind & Turbulence:** Per-map wind speed, heading and turbulence, off by default.
- **Multiplayer 2.0 Prep:** N-drone remote renderer, network-ready snapshot schema, and Ghost/Course/Tune pack export and import.
- **Wireless Wi-Fi UDP Joystick Input:** ELRS 3.4+ and TBS Tango 2 / Crossfire / Tracer, with automatic discovery.

### 1.5.1 · Pilot testing

[Five-minute pilot check and profile compatibility](Release-1.5.1.md)

- **Solid Race Gates:** Physical collision hitboxes on race gate posts, crossbars and flag poles.
- **Clearer Race Cues:** Unmistakable directional entry cues on gates, sharp-turn next-gate cues, cleared-gate dimming with a start/finish lap reset, inside-apex flags, and removal of the double split-S gate.
- **Wind on the Maps Screen:** Wind, wind heading and turbulence controls move to the Maps screen.
- **No-Drain Battery Testing:** An optional Settings toggle for battery testing without drain, with live voltage sag. Real battery drain stays on by default.
- **Workbench & Radio Setup:** A unified Workbench Aircraft and Presets menu, Betaflight-style Radio Setup AUX switch mapping, and a class-by-class build and connector realism pass.
- Stock course exports have separate identities. Repeated exports preserve edits and reopening a saved course restores its page.

### 1.6 · Windows preview

The [Windows preview](Release-1.6.md) separates controller loading, receiver selection and profile validation from Windows services. Preview 2 adds Tango II Wi-Fi throttle calibration. The original closed-loop K5 harness matched the frozen Windows traces on macOS ARM64 and the iOS Simulator. The new controller session still needs Apple validation. Signed device replay and an internal single-aircraft [iOS prototype](Roadmap-1.5.md#ios-flight-feasibility) remain separate milestones.

The [community 3D flight tracer](https://github.com/cjchaffin/fpv-sim/issues/4) can join the next suitable build after review. Its timing is independent of 1.6.

### 2.0 · Planned

- **Desktop** gets live lobbies, synchronized racing and tandem freestyle using the 1.5 remote-drone renderer.
- **Both platforms** share a class-based modular parts catalog and target compatible builds, tunes, courses and ghosts.
- **iOS** targets a single-player beta with touch controls, Wi-Fi UDP input and mobile graphics. Live multiplayer is excluded. The beta can ship independently once flight and distribution checks pass. Desktop can ship first.

### 2.1 · Planned

Run shared feature and replay tests on both platforms. Prioritize mobile input latency, sustained performance and closing measured handling gaps. Continue the [shared development policy](Roadmap-1.5.md#shared-development-and-release-policy) through 2.5 and later.

### 2.5 · Planned

- **65/75 mm Whoops:** Ducted aero, wall-bounce and turtle-mode physics knobs. A community contribution is in progress.
- **Indoor Maps:** Purpose-built maps for whoop-scale flight.

### 3.0 · Planned

- **Moving Chase Targets:** Road-aware, collision-aware moving vehicles to chase, deferred from 1.5.

## 0.5 · Simulated Betaflight screens

**0.5 BF** is the controller milestone within 0.5. The dashboard tracks each screen separately. Keep the [official App](Virtual-Controller.md), virtual firmware and per-aircraft tune storage. The simulator must show which settings have an effect and identify equipment-only settings as unavailable. All development checks use synthetic controls and loopback only.

| Area | What a pilot can check | Acceptance test |
| --- | --- | --- |
| Setup and 3D orientation | Move the simulated aircraft and inspect its attitude in three dimensions. | Compare level, bank, pitch, yaw and reset against the simulation quaternion. |
| PID tuning and rates | Edit the active PID and rate profiles, inspect rate curves and recover the saved values. | Compare a controlled step response, rate endpoints and persisted profile selection after restart. |
| Receiver | Read live roll, pitch, yaw, throttle and assigned auxiliary inputs. | Sweep synthetic channels through both endpoints, center and disconnect. |
| Modes and switches | Bind and inspect supported mode ranges and switch positions. | Prove entry and exit for each supported mode, including the low-throttle rearm interlock. |
| Motors and ESC | View the simulated mixer, motor order, output and supported motor limits. | Check all four outputs under the same command, with hardware operations unavailable. |
| Drag-and-drop OSD | Place supported elements on the live goggles preview. | Save and restore HD and analog layouts independently and verify them in flight. |
| Battery and voltage | Set modeled pack conditions and the controller warning threshold. | Compare bus voltage, low-voltage indication and recovery under a repeatable load. |
| In-goggles menu | Navigate the simulated Betaflight menu with the sticks while disarmed. | Verify entry, navigation, save, cancel, disconnect and safe control handoff. |
| Presets and CLI import | Preview a preset or supported text settings, then apply to an aircraft copy. | Report skipped and equipment-only lines, preserve the original and reload the copy. |

Existing rate controls, voltage placement, warning settings and [text import](Import.md) provide a starting point. Each full screen requires its own end-to-end evidence before delivery.

## Flight evidence

A component estimate is useful for a trial. It stays labelled as an estimate. Record measured aircraft setup, mass, motor and prop combination, battery state, controller configuration, sample timing and the test conditions separately. Reserve a different maneuver to test a fitted model. Keep real traces, equipment identifiers, pilot files and videos local. [Flight evidence](Flight.md) and [trace comparison](Trace-Comparison.md) describe the starting point.

When pilot data is missing, use repeatable synthetic commands and measured component references to test the model, collect sensitivity results and check for regressions. Leave the real-aircraft comparison open until the data supports it.

## Connected-world checkpoints

Start at **1 × 1 km**. Record a fixed route, a fast crossing in both directions and a return trip after leaving the start area. Check collision availability, visible gaps, frame-time spikes and memory. Count distinct flyable lines with an approach, obstacle, exit and recovery. Report both total lines and lines per square kilometre. Keep a fixed comparison route and add new coverage at each scale.

Repeat at **2 × 2 km** only after evaluating the first area. Assess **4 × 4 km** with the same criteria. Evaluate **8 × 8 km** against the measured trade-offs before committing to that footprint. The five 500 m maps are separate areas. Their combined area does not establish streaming performance.
