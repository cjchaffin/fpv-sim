# Kiln FPV · version roadmap

Open the [live dashboard](../outputs/Open%20Dashboard.cmd) on Windows for the current version checklist. Its [data](../outputs/Board.json) and the [build ledger](../outputs/Build-Status.md) describe the latest verified status. The ledger’s **Current playable** entry identifies the installed package. Only a delivered version has passed the release check. A successful test of a feature or candidate is an intermediate result.

The [six original stages](../outputs/Build-Plan.md) reached a complete Windows release at 0.4.1. Those stages remain visible as the baseline. Further releases follow this order. Patch versions identify individual builds within a milestone.

| Version | What the pilot gets | Evidence to collect |
| --- | --- | --- |
| 0.4.2-maps | Four separate flight areas and 23 starts | Switch areas, lift off and reset at the new pads, then recover the last selection after a restart. |
| 0.4.3 | Nine guided demonstrations, safer map changes and clearer controls | Replay through virtual Betaflight, check actual contacts, verify launch clearance and inspect the package at several aspect ratios. |
| 0.5 | Flight realism, aircraft matching and radio refinement | Repeat controlled maneuvers with the same battery, input and camera setup. Compare simulation traces with matched measurements where available. Test the radio interlock, calibration and recovery. |
| 0.6 | New lighting, materials and environmental detail | Compare the same routes through open sky, shadow and interior transitions. Check visibility at speed, frame times and memory. |
| 0.7 | Expanded aircraft customization and component records | Confirm sources, dimensions, physical consequences and compatibility. Upgrade saved aircraft and verify the source tune survives edits to a copy. |
| 0.8 | A connected world starting at 1 × 1 km | Fly across joins, measure frame times, loading and density of usable flight lines, then decide whether to expand. |
| 0.9 | Local DVR, rewind, saved spots and ghosts | Compare playback to the recorded flight. Check seeking, time alignment, storage, re-entry and safe control transfer. |
| 1.0 | A polished, validated Windows simulator | Repeat the acceptance flights, input checks, performance survey and recovery tests on the release package. Report hardware and data limits explicitly. |

## Flight evidence

A component estimate is useful for a trial. It stays labelled as an estimate. Record measured aircraft setup, mass, motor and prop combination, battery state, controller configuration, sample timing and the test conditions separately. Reserve a different maneuver to test a fitted model. Keep real traces, equipment identifiers, pilot files and videos local. [Flight evidence](Flight.md) and [trace comparison](Trace-Comparison.md) describe the starting point.

When pilot data is missing, use repeatable synthetic commands and measured component references to test the model, collect sensitivity results and check for regressions. Leave the real-aircraft comparison open until the data supports it.

## Connected-world checkpoints

Start at **1 × 1 km**. Record a fixed route, a fast crossing in both directions and a return trip after leaving the start area. Check collision availability, visible gaps, frame-time spikes and memory. Count distinct flyable lines with an approach, obstacle, exit and recovery. Report both total lines and lines per square kilometre. Keep a fixed comparison route and add new coverage at each scale.

Repeat at **2 × 2 km** only after evaluating the first area. Assess **4 × 4 km** with the same criteria. Evaluate **8 × 8 km** against the measured trade-offs before committing to that footprint. The four existing 500 m maps are separate areas. Their combined area does not establish streaming performance.
