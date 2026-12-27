# Kiln 1.6 K5 Simulator prototype

This is an internal iPhone Simulator source kit. It uses the shared flight model, static controller session and the verified Gate B memory-only Betaflight bridge. The training field is a native UIKit and SceneKit test scene. The seven visual gates are distance markers. Only the flat pad and ground affect motion. This is a single K5 with no desktop map assets, external controllers, sockets, pilot files or persistent configuration.

## What to use

Use the same Apple Silicon Mac and the existing offline Gate B build. Its directory must contain `iphonesimulator-core.a` and `iphonesimulator-core/bridge.o` from the same build. The optional macOS regression also requires the corresponding macOS pair. No firmware sources, controllers or archives are included. Preserve the verified archives and frozen references. Use a booted iPhone Simulator with no existing copy of this prototype. No development team, physical device or account is needed.

## Run

From the root of the extracted kit, set the absolute Gate B build path. Use the intended Simulator identifier from `xcrun simctl list devices booted` locally. Do not include identifiers in the report. Use new output directories for each attempt.

```bash
set -euo pipefail
shasum -a 256 -c SHA256SUMS
stage=/absolute/path/to/verified/GateB/build
export UDID=BOOTED_IPHONE_SIMULATOR_ID
work=$(mktemp -d "${TMPDIR:-/tmp}/kiln-k5.XXXXXXXX")
bash tests/flight/apple-preview.sh iphonesimulator "$stage" "$PWD/reference" "$work/replay"
bash tests/ios/simulator.sh "$stage" "$work/flight"
```

The replay runs six independent processes and requires exact equality with the three original Windows cases. Optionally check the other platform with `bash tests/flight/apple-preview.sh macosx "$stage" "$PWD/reference" "$work/mac"`. The app script checks the platform, parameter registry and network symbols, runs the interactive controller tests, builds a simulator-only app and uses a local ad hoc signature. It installs the new app only if its bundle identifier is absent. Leave it untouched during startup. It attempts one three-second flight, writes a JSON receipt and leaves the scene open.

## Acceptance

- Require `K5_PREVIEW PASS`, `PilotCheck PASS` and `K5_SIM_DEMO PASS`. Inspect app and test platform records. A static symbol check alone cannot demonstrate runtime socket absence.
- Confirm a landscape view, moving horizon, readable gates and controls. Verify actual graphics visually. The receipt checks flight state only. Capture the simulator screen after reset and during another demo.
- Wait for READY, tap ARM, then move the left stick vertically from the bottom for throttle. Throttle holds on release. Horizontal left is yaw. Right is roll and pitch. A raised throttle must prevent arming. Test DISARM and RESET. DEMO repeats the flight and STOP cancels it.
- Background and return. The app should reset safely, return to READY and permit a fresh arm. A frame gap over 100 ms resets the simulation. Interruptions or long stalls during the automated flight invalidate that run.
- Keep any build fixes in a disposable copy. Return the first build or runtime error, changed sources and concise results. Include the demo receipt, build diagnostics and cropped Simulator-only evidence. Exclude toolchains, dependency trees, app binaries, personal paths and device identifiers.

The Windows test used the real virtual controller through an eight-symbol import library. It matched position, orientation, speed and voltage at 60 and 120 Hz for a synthetic turn. The display demo also passed independently at 30, 60 and 120 Hz. Apple compilation, actual frame rate, touch handling and device performance require their own measurements.
