# Northbank Works on iPhone · NB4 R1

R1 (1.0.5) supersedes the first NB4 export. The first hangar frame draws the transparent gate and ghost materials at zero opacity to avoid compiling them mid-race. This keeps the 250 ms input-loss response intact. The app identity and controls are unchanged from NB4.

NB4 is a private engineering candidate for ARM64 iPhones on iOS 17 or later. It keeps the flown K5 controller baseline `65009b2` and the NB1 Northbank conversion `232be5a`. The separate app identity `org.kiln.practice.northbank4` and display name **Kiln NB4** keep the existing installations and pilot data separate. Godot 4.8 can export the project from Windows. Completing the device build requires Apple silicon, Xcode and the iPhoneOS SDK. The Windows 1.6.0 release, shared solver, fleet, contacts, practice and timing sources are unchanged.

## Flight behavior

The hangar opens on Northbank Works. Pick a launch pad, then **Fly with radio** or **Touch**. The default is K5 Freestyle, Acro, calm air, normal battery drain and the flown NB1 camera. The radio page keeps the original shared Wi-Fi AETR path, Auto and TBS modes, Tango calibration and low-throttle arm interlock. Reconnecting requires an explicit Connect action. A stored Tango range applies only to the matching address after a disarmed sample at the saved low endpoint. Optional, distinct channel assignments provide a three-position flight mode and a Turtle switch.

- **Reset** returns the aircraft to the chosen position and heading. Disarm lets the aircraft coast and settle. Signal loss, an interrupted app or a sustained overrun clears flight authorization. Pause freezes the simulated flight, mutes the motors and requires a fresh arm edge on return to an armed position. Lower throttle and center both sticks before rearming.
- **Camera + OSD** provides the NB1 view at 12° tilt and 92° vertical FOV, the Windows per-aircraft view and fine adjustments. Adjusting FOV converts the current view to its horizontal equivalent. The OSD includes voltage, consumption, armed time, speed, altitude, mode and impact cues. Radio stick graphics are optional.
- **Aircraft** provides K3 Micro, K5 Freestyle, K5 Spec Racer and K7 LR Cruiser. Four local slots hold an aircraft, tune and camera. The editable settings are Actual center sensitivity, max rate, expo, P, I, D and feedforward per axis. The virtual controller reads them back after applying changes. Acro, Angle and Horizon are supported. Conditions adds wind direction, wind speed, turbulence and optional infinite battery in free flight.
- **Turtle** is available after disarming and settling inverted on a surface. Select recovery, arm at idle and use roll or pitch with throttle at zero. The reverse model runs with firmware disarmed. Disarm and deselect after recovery, then rearm. Throttle, loss of support, excess rotation, timeout or returning upright cuts reverse drive.
- **Practice** keeps the last two minutes of flight. Pause for **Replay / Retry**. Save a clip, change playback speed or move the timeline. Retry Here works in the current free flight through five minutes from reset, subject to the 48,000 input-batch limit. It replays stick inputs at 1 ms, validates pose, velocity and arm state, then pauses for deliberate resumption. Recovery mode, saved clips and racing disable retry. Use a named pad recording as a ghost. Mark Spot projects to a safe landing surface and rechecks clearance for each aircraft. Storage permits 24 clips and 24 spots.
- **Race** enables only the eight-gate, three-lap Northbank Apron Circuit. It selects Turbine Apron and normal battery drain. Wait for GO before arming. Gate one starts the lap clock. Total time includes the launch to the first crossing, as on Windows. The course uses the Windows gate model, including solid posts, dive angle and the outside of the flag. Records and race ghosts are per aircraft. The Windows recording window limits long ghost runs. Gate collision is removed when leaving the course.

## Native integration

[The staging tool](../tools/ios/shared.py) copies the Windows fleet, practice and race resources and extracts only the Northbank stock course. The app uses the original contact triangles, solver, virtual Betaflight and Windows motor sound model. [Pilot.cpp](../tests/ios/Pilot.cpp) advances one millisecond per tick, including ground effect, contact sweeps and pad rest. A 45 mm sphere sweeps to the lens at a 95 mm offset to keep the near plane clear of the surroundings. Camera correction does not alter flight state. Recovery uses the shared reverse rotor model. The audio player budgets for the output mixer's block interval plus two video frames.

Apple uses an in-memory firmware image. The host emits only bounded numeric settings through [VirtualTune.hpp](../tests/ios/VirtualTune.hpp) while disarmed. No user-entered command text, hardware interface or Configurator endpoint is exposed. The Windows tests use a separate disposable firmware profile. Saved settings never include live sticks, arming or an active radio session.

## Map provenance

Only Northbank Works is packed. The source seed is 198604. The original release pack SHA-256 is `69a0f68f3269de8cc3e23345062f515d974e0e921085138ce90595bb29395c72`. The three unmodified 1.6.0 resource digests are enforced by [the compiler](../tools/ios/northbank.py). The host reproduction matched all three before conversion.

| Resource | SHA-256 |
| --- | --- |
| Northbank.site | `aae8b497e3236587aad1b475b3b2d4d684f06dc44fec4ff998c6276fe2a5f1cf` |
| Northbank-ground.site | `0b21ef0e7a1d21d6f7bd8c87e7d474c0b3fb9693de75456e1e2c6172686b156e` |
| Northbank-light.site | `2f284b5c21d8981941736eaa5a9e79310a501553851d6f605a8643e14e5c8b27` |
| Ordered contact XYZ | `e689e17d15ffe70feebe7ac30e00b6ce4dc6af5cc1975c0c18c95ec7f518d82c` |

[The independent audit](../tests/ios/northbank/audit.py) reads the two binary formats separately. It compares every near-detail face including winding, normal, scaled UVs, vertex tint, surface class and multiplicity. It compares the ordered contact bytes separately. Both formats contain the original launch, label, view, probe and lighting metadata. The active scene checks 205 probes and validates every start before opening the virtual controller. A missing or corrupted asset leaves flight disabled.

| Coverage | NB1 and NB4 |
| --- | ---: |
| Full-detail render triangles | 760,726 |
| Ordered solid triangles | 425,480 |
| Signs / starts / review cameras | 116 / 11 / 47 |
| Source / mobile batches | 584 / 198 |
| Bit-identical vertices welded | 283,881 |
| Triangle reduction at distant tube detail | 27,196 |

The scene uses the original albedos, masks, Barlow signs and industrial sky. Textures use a 16-layer mipmapped 512-pixel array. Static daylight uses an offline late-sun shadow atlas, vertex sky visibility and the original ground/contact fields. Mobile lighting, glass, distant foliage and reflections are approximations. Distant tube rings may change the visible silhouette by at most 6 cm. The collision mesh always stays at full detail. The 60 Hz target uses a 1.28 megapixel 3D budget with a native-resolution HUD. Eighteen misses above 18.8 ms in a 120-frame window lower the 3D scale within bounds. Flight ticks remain independent of display scale.

## Reproduce the bake

Run tools with a disposable home, profile, tool caches and temporary directory in the assigned external work folder. Keep that directory outside the checkout. Use Python with NumPy and Godot 4.8 stable. Compile `tools/site/Skylight.cpp` and `tools/ios/sun.cpp` as C++17 in that folder. The reference host used MSVC `/O2 /EHsc /MT`. In this example `ROOT` is the checkout, `W` is the external work folder and `GODOT` is the editor executable.

```sh
mkdir "$W/bake"
python3 -B "$ROOT/tools/site/generate.py" "$W/bake/Northbank.site"
"$W/skylight" "$W/bake/Northbank.site" "$W/bake/Northbank-light.site"
"$GODOT" --headless --path "$W/bake" --script "$ROOT/tools/ios/textures.gd" -- "$ROOT" "$W/bake"
python3 -B "$ROOT/tools/ios/northbank.py" "$W/bake" "$W/sun"
python3 -B "$ROOT/tests/ios/northbank/audit.py" "$W/bake/Northbank.site" "$W/bake/Northbank.nbk"
```

Preserve the digest guard if another toolchain differs. The approved pre-exported kit avoids any need to regenerate the map on the Mac.

## Device project and private handoff

Use [the full export path](../tests/ios/export.sh) with `KILN_NORTHBANK_ASSETS` set to the verified bake. For cross-export, copy only `tests/ios/app` files, `game/input/UdpJoystick.gd`, `game/site/Boundary.gd`, `game/fonts/BarlowCondensed-Bold.ttf`, `NorthbankBuild.gd` and `Northbank.nbk` into a new external project. Run `python3 -B tools/ios/shared.py "$PROJECT"` on that project directory to stage the additional resources. Set `custom_template/release` in the staged preset to the absolute path of the official 4.8 iOS template. Import the project, then export the iOS Release project to a fresh `out/Kiln.ipa` path. A non-Mac editor leaves `out/Kiln.xcodeproj` and the pack. A build on a Mac uses `native.sh`, `xcode.sh` and `embed.sh` to finish the device app.

To prepare an offline kit, use `prepare.py` to create an empty Apple build stage and `stage_core.py` with `iphoneos` to populate it. Run `tests/ios/pinned.py` for the exact godot-cpp URL and revision in `extension.sh` with destination `$STAGE/cpp`. Put the official `ios.zip` and `scons-4.9.1-py3-none-any.whl` in the external `$APPLE` directory. The kit tools validate their hashes. Run from the checkout root with `OUT` pointing at the clean exported project directory, `FW_NOTICES` at the 1.6.0 firmware license directory, and `KITS` at a new external path.

```sh
python3 -B tools/ios/dependencies.py "$STAGE" "$APPLE/inputs"
python3 -B tools/ios/handoff.py --xcode "$OUT" --apple "$APPLE" --bake "$W/bake" \
    --notices "$FW_NOTICES" --out "$KITS"
python3 -B tests/ios/northbank/kit_check.py "$KITS/Kiln-Northbank-NB4-R1-offline"
```

Use the [kit instructions](../tools/ios/kit/README.md) for the private build. The compact ZIP restores pinned public inputs and fits a 100 MB upload limit. The offline kit includes those inputs. Both kits use the same game pack. Generated kits, binaries and local logs stay out of source control. The verifier checks the embedded pack and Mach-O structure. A trusted builder is still required. No signing, installation, hardware session or publication is part of this milestone.

## Host regression tests

[windows.py](../tests/ios/northbank/windows.py) links the test extension against a hash-checked copy of the 1.6.0 virtual BF DLL. It expects the Windows godot-cpp template release library in `$W/cpp` from the same pin, 4.8 API and RefCounted/OS profile as the Apple build. Use `--compile` with the copied DLL and `--stage` with a fresh work folder. Set `KILN_NB4_PROFILE` to a fresh absolute scratch directory for each Windows process. Without a profile the read-only Windows demo cannot apply settings. Point the user profile, app data and temporary paths at isolated scratch directories. Only synthetic input and loopback are used.

For a second check of the mobile settings, use [memory_host.py](../tests/ios/northbank/memory_host.py) on Windows with an extracted offline kit, the same Godot bindings in `$W/cpp` and the three portable tools from the pinned Windows firmware recipe. Keep the extracted MinGW, CMake and Ninja in a separate local tools directory under the work folder. Use a new short output path there. No download is part of this test.

```sh
python3 -B tests/ios/northbank/memory_host.py "$W" --kit "$KITS/Kiln-Northbank-NB4-R1-offline" --tools "$W/coretools" --output "$W/memtest"
```

Run the same external tests against the three files in the new host folder. This variant uses the Apple build's memory-backed bridge, the socket-free virtual UART and Pilot.cpp with BF_STATIC. Only the Windows link and a small C wrapper passing 23 integers between compilers differ at the bridge. No Windows configuration directory is needed by this variant. This checks behavior on Win64. Apple-specific compiler, ABI, signing and graphics results require the Apple build.

For a packaged test, place the export's Kiln.pck and the test-only Pilot.dll and bf_flight.dll together in a separate scratch directory. Pass its path and PCK to the Windows Godot host via `--path` and `--main-pack`. Keep the test scripts external. Never add the Windows DLLs or QA recordings to the Apple export.

- A fresh `KILN_DEMO=1` launch checks arm and climb. A subsequent `KILN_CHECK=1` launch checks touch and synthetic radio behavior. Clear both flags for the remaining tests.
- Run `tapes.py` with a new external directory. Its `flights.gd` compares the original three input tapes against the [recorded Windows endpoints](Route-Contacts.md) at 30, 60 and 120 Hz. It checks the 100 ms state samples, all pads and the turbine hall rebound. Its `benchmark.gd` measures actual rendered frame intervals while playing the tapes at 60 Hz.
- Use Vulkan Mobile with a fresh `KILN_SHOTS` directory for `views.gd` and `benchmark.gd`. The remaining tests live in [northbank](../tests/ios/northbank). `acceptance.gd` exercises safe rectangles, adaptive scale, focus, overrun and boundary recovery. `invalid_asset.gd` tests damaged disposable copies with the matching `KILN_EXPECT_ERROR`.
- Set `KILN_TBS=1` and `KILN_SECONDS=600` for `soak.gd`. For a continuous single-battery test, run `endurance.gd` separately with `KILN_REALTIME=1` and `KILN_SECONDS=305`. It flies a synthetic figure eight using only loopback sticks and checks switch-off, reset and rearm. With `KILN_RETRY=1` and `KILN_SECONDS=135`, omit `KILN_REALTIME` to check retry after the two-minute recording buffer rolls over. Accelerated headless runs provide no frame-rate evidence.

- `nb4_checks.gd` exercises the hangar, all 44 aircraft and pad combinations, all twelve aircraft and mode combinations, tune readback, motor samples, practice, synthetic crossings, race restart and application interruption.
- `nb4_taps.gd` requires a windowed renderer. It injects twenty screen presses through the normal input dispatcher. `nb4_radio.gd` uses loopback TBS to exercise switch mapping, calibration, a flight into an actual inverted landing, reverse assist and cutoff.
- `nb4_circuit.gd` uses the loopback radio and position feedback to fly three laps without setting poses or motor outputs. Repeat with `NB4_AIRCRAFT` equal to 0, 1, 2 and 3 and a clean profile each time. The test checks total time, holeshot, laps, solid hits, misses, records and ghost restart. Its lap times are synthetic test data. To test first-use rendering, set `KILN_REALTIME=1` and run in a window with Vulkan Mobile and a fresh cache. The test waits for the normal hangar presentation, uses actual frame intervals and prints timing separately from race results. It fails on an unexpected reset and also checks the ghost body and trail come into view after Race Again.
- `nb4_profile.gd` uses phases `create`, `read`, `recover` and `default` via `NB4_PHASE`. Keep the same disposable app profile but a fresh firmware directory between processes. Before recover, truncate the test profile's hangar-v1.json, retaining its backup. Before default, supply a version 1 dictionary containing invalid channel and aircraft values.

The Windows host cannot establish iPhone frame pacing, thermals, OS network permission behavior or signed-device operation. Keep those separate from the host evidence.
