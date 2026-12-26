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

**1.0.0 is released.** The plan for the next releases, **1.5** (multi-class open-prop fleet, race modes with the Fly-to-Build track creator, moving chase targets and wind, and multiplayer groundwork), **2.0** (live multiplayer) and **2.5** (whoops and indoor flight), is in the [1.5–2.5 roadmap](Roadmap-1.5.md).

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
