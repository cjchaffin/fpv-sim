# Northbank Works on native K5 · NB1

NB1 is a private engineering candidate for iPhoneOS 17 on ARM64. Godot 4.8 exports the project on Windows. Completing the unsigned device build requires Apple silicon, Xcode and the iPhoneOS SDK. This branch leaves the Windows 1.6.0 package, desktop source and shared flight code unchanged. It uses the K5 baseline at `65009b2dce798205468b2624da43949f5022b351`. The separate `org.kiln.practice.northbank` identity protects the original app and profile.

## Flight behavior

The app opens on the K5 radio screen. The arrows cycle through the 11 Northbank starts only while paused and disarmed. Reset returns to the chosen position and heading. The existing shared Wi-Fi path retains AETR, Auto and TBS modes, binding, calibration and the arm interlock. With throttle low, the switch must be OFF before READY and a fresh ON edge. Pause, signal loss, reset and a sustained overrun clear the active arm state. The existing Touch Debug entry exercises the two-stick path. No direct-link or USB work is included.

`KilnPilot` installs the ordered solid faces once. Each 1 ms step feeds the virtual Betaflight core, advances the unchanged K5 model with ground effect and runs the shared swept contacts and pad rest logic. The HUD shows impact speed. A boundary violation returns to the selected start. The default 95 mm camera offset, 12 degree tilt and 92 degree vertical field of view remain. A 45 mm sphere sweeps from the body to the lens to keep the near plane inside the hall during ceiling strikes. Camera correction does not change the simulated state.

## Map provenance

Only Northbank Works is packed. The source seed is 198604. The original release pack SHA-256 is `69a0f68f3269de8cc3e23345062f515d974e0e921085138ce90595bb29395c72`. The three unmodified 1.6.0 resource digests are enforced by [the compiler](../tools/ios/northbank.py). The host reproduction matched all three before conversion.

| Resource | SHA-256 |
| --- | --- |
| Northbank.site | `aae8b497e3236587aad1b475b3b2d4d684f06dc44fec4ff998c6276fe2a5f1cf` |
| Northbank-ground.site | `0b21ef0e7a1d21d6f7bd8c87e7d474c0b3fb9693de75456e1e2c6172686b156e` |
| Northbank-light.site | `2f284b5c21d8981941736eaa5a9e79310a501553851d6f605a8643e14e5c8b27` |
| Ordered contact XYZ | `e689e17d15ffe70feebe7ac30e00b6ce4dc6af5cc1975c0c18c95ec7f518d82c` |

[The independent audit](../tests/ios/northbank/audit.py) reads the two binary formats separately. It compares every near-detail face including winding, normal, scaled UVs, vertex tint, surface class and multiplicity. It compares the ordered contact bytes separately. Both formats contain the original launch, label, view, probe and lighting metadata. The active scene checks 205 probes and validates every start before opening the virtual controller. A missing or corrupted asset leaves flight disabled.

| Coverage | NB1 |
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

Use [the full export path](../tests/ios/export.sh) with `KILN_NORTHBANK_ASSETS` set to the verified bake. For cross-export, copy only `tests/ios/app` files, `game/input/UdpJoystick.gd`, `game/site/Boundary.gd`, `game/fonts/BarlowCondensed-Bold.ttf`, `NorthbankBuild.gd` and `Northbank.nbk` into a new external project. Set `custom_template/release` in the staged preset to the absolute path of the official 4.8 iOS template. Import the project, then export the iOS Release project to a fresh `out/Kiln.ipa` path. A non-Mac editor leaves `out/Kiln.xcodeproj` and the pack. A build on a Mac uses `native.sh`, `xcode.sh` and `embed.sh` to finish the device app.

To prepare an offline kit, use `prepare.py` to create an empty Apple build stage and `stage_core.py` with `iphoneos` to populate it. Run `tests/ios/pinned.py` for the exact godot-cpp URL and revision in `extension.sh` with destination `$STAGE/cpp`. Put the official `ios.zip` and `scons-4.9.1-py3-none-any.whl` in the external `$APPLE` directory. The kit tools validate their hashes. Run from the checkout root with `OUT` pointing at the clean exported project directory, `FW_NOTICES` at the 1.6.0 firmware license directory, and `KITS` at a new external path.

```sh
python3 -B tools/ios/dependencies.py "$STAGE" "$APPLE/inputs"
python3 -B tools/ios/handoff.py --xcode "$OUT" --apple "$APPLE" --bake "$W/bake" \
    --notices "$FW_NOTICES" --out "$KITS"
python3 -B tests/ios/northbank/kit_check.py "$KITS/Kiln-Northbank-NB1-offline"
```

Use the [offline kit instructions](../tools/ios/kit/README.md) for the private build. The separate compact fallback restores pinned public inputs. Both kits use the same game pack. Generated kits, binaries and local logs stay out of source control. The verifier checks the embedded pack and Mach-O structure. A trusted builder is still required. No signing, installation, hardware session or publication is part of this milestone.

## Host regression tests

[windows.py](../tests/ios/northbank/windows.py) links the test extension against a hash-checked copy of the 1.6.0 virtual BF DLL. It expects the Windows godot-cpp template release library in `$W/cpp` from the same pin, 4.8 API and RefCounted/OS profile as the Apple build. Use `--compile` with the copied DLL and `--stage` with a fresh work folder. Keep all controller and pilot data isolated. Only synthetic input and loopback are used.

For a packaged test, place the export's Kiln.pck and the test-only Pilot.dll and bf_flight.dll together in a separate scratch directory. Pass its path and PCK to the Windows Godot host via `--path` and `--main-pack`. Keep the test scripts external. Never add the Windows DLLs or QA recordings to the Apple export.

- A fresh `KILN_DEMO=1` launch checks arm and climb. A subsequent `KILN_CHECK=1` launch checks touch and synthetic radio behavior. Clear both flags for the remaining tests.
- Run `tapes.py` with a new external directory. Its `flights.gd` compares the original three input tapes against the [recorded Windows endpoints](Route-Contacts.md) at 30, 60 and 120 Hz. It checks the 100 ms state samples, all pads and the turbine hall rebound. Its `benchmark.gd` measures actual rendered frame intervals while playing the tapes at 60 Hz.
- Use Vulkan Mobile with a fresh `KILN_SHOTS` directory for `views.gd` and `benchmark.gd`. The remaining tests live in [northbank](../tests/ios/northbank). `acceptance.gd` exercises safe rectangles, adaptive scale, focus, overrun and boundary recovery. `invalid_asset.gd` tests damaged disposable copies with the matching `KILN_EXPECT_ERROR`.
- Set `KILN_TBS=1` and `KILN_SECONDS=600` for `soak.gd`. For a continuous single-battery test, run `endurance.gd` separately with `KILN_REALTIME=1` and `KILN_SECONDS=305`. It flies a synthetic figure eight using only loopback sticks and checks the switch-off and rearm sequence. Accelerated headless runs provide no frame-rate evidence.

The Windows host cannot establish iPhone frame pacing, thermals, OS network permission behavior or signed-device operation. Keep those separate from the host evidence.
