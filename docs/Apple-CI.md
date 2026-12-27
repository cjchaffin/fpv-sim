# Apple ARM64 replay checks

[Apple parity gates](../.github/workflows/apple-gates.yml) runs two independent parity jobs and separate device and app builds on GitHub-hosted Apple silicon. One uses the macOS SDK. The other boots an available iPhone Simulator and uses a separate Simulator SDK build. The job log records the Xcode and SDK versions, booted runtime and Mach-O platforms.

Pushes to `ios/k5-simulator`, `ci/apple-gates` or `main` trigger on changes to the workflow, Apple, flight and input tests, shared source, input backend or firmware. Select the topic branch for manual dispatch.

## What a pass means

- **A** checks the ABI 1 layout and 2,000 generated input records. The full firmware-free fixture runs after B using output already verified against the frozen Windows SHA-256. The negative tests reject six corruptions. This ordering avoids shipping the raw Windows recordings.
- **B** runs the actual Betaflight controller in two fresh processes. Both 2,000-tick streams must match each other and the Windows digest. Eight additional verified runs report median and nearest-rank P95 wall time including launch, setup and descriptor checks. Simulator timings include the launch through simctl.
- **C** links the same SDK's firmware with the checked-out flight model. It runs the RC5 launch, axis pulses and wind/recovery cases in two fresh processes each. Every 3,000-tick stream must match the corresponding Windows digest. The verifier checks tick order, arming intervals, failsafes and clients. A single changed byte fails parity, even if the numerical difference would fall within a tolerance.

- **D** repeats C through the shared ControllerSession and StaticControllerModule. Each cold trace must also survive a warm reset, a low-throttle arming sequence, another reset and terminal shutdown. The FlightOnly adapter satisfies the test API only. The app calls the genuine memory-only firmware subset directly.

The harness checks for transport imports, a Mach-O parameter registry and strong EEPROM and locking symbols. Each replay also inspects its own descriptors for IPv4 and IPv6 sockets at ticks 0, 1000 and 1850. Sampling cannot exclude transient sockets between checkpoints.

## Reproduction

On an Apple silicon Mac with Xcode, an available iOS Simulator runtime, Git, CMake and Python 3, run from the repository root.

```sh
bash tests/ios/ci.sh macosx
bash tests/ios/ci.sh iphonesimulator
```

Each invocation fetches the six public Git revisions in [Build-Firmware.ps1](../firmware/Build-Firmware.ps1) into a fresh temporary directory, then configures CMake with disconnected FetchContent. Only disposable copies receive the Apple bridge and firmware patches. No signing credentials, external AI service, physical radio or private files are required.

The expected digests in [vectors.py](../tests/ios/vectors.py) come from the frozen Windows ABI 1 and RC5 recordings. Investigate mismatches with the original Windows references before revising any baseline. CI reports hashes and status and leaves generated recordings on the ephemeral runner. It cannot locate the first differing byte without those reference files.

These are synthetic flight-core checks. They do not validate a signed iPhone build, sustained device performance, the game renderer, touch or radio input.


## K5 Northbank Works

The NB1 branch uses the [Northbank device kit and verification guide](iOS-Northbank.md). The pre-exported kit skips the editor, map generation, and Simulator. The full-checkout commands below can use a verified bake through an absolute KILN_NORTHBANK_ASSETS directory containing Northbank.nbk and NorthbankBuild.gd. A fresh source bake must reproduce the three frozen 1.6.0 input digests.

Run in an isolated macOS account with a disposable iPhone Simulator, Xcode, SCons prerequisites and the tools above. Use a fresh directory for each build. The export script downloads the official Godot 4.8 editor and template archive and verifies both SHA-256 values. It also builds a separate input-only macOS test host for the real UDP backend and interlock. No radio or network code is linked into the firmware by these tests.

```sh
device=$(mktemp -d)
sim=$(mktemp -d)
bash tests/ios/native.sh iphoneos "$device"
bash tests/ios/export.sh "$device" iphoneos
bash tests/ios/native.sh iphonesimulator "$sim"
bash tests/ios/export.sh "$sim"
bash tests/ios/demo.sh "$sim"
```

- **E** builds independent ARM64 libraries and GDExtensions. The device job embeds its native library in the unsigned mobile-renderer app, verifies the app and framework are ARM64 iOS Mach-O files, checks that neither has a signature command, and checks the game pack. The Simulator app embeds an ad hoc signed framework. The placeholder team string satisfies the project generator only. Xcode signing is disabled.
- **F** uses Northbank's real solid faces and eleven starts. K5 retains a 12 degree camera tilt. The lens draws inward near obstacles. Device export uses the mobile renderer. The Simulator path selects GL Compatibility and retains the conditional ARM64 Simulator engine rebuild in [engine.sh](../tests/ios/engine.sh). The pilot steps real Betaflight and the flight model once per millisecond. Interactive gaps above 100 ms while armed interrupt the flight.
- **G** opens the K5 radio screen. Arrows change the starting pad only while paused and disarmed. Touch Debug keeps the two-stick path. Reset, pause and loss of focus clear the arm state. Resuming requires an explicit arm action.
- **H** uses synthetic loopback traffic. The app retains K5's Tango II input, calibration, selected sender checks, switch binding, timeout and held-high reconnect interlocks. The contact tests use the separate Northbank test host.
- **I** uses the Simulator app sandbox. Only the launch counter persists. The automation checks a real armed climb above one metre, backgrounds through Settings, checks safe resume and terminates and relaunches to verify the counter. The scripted flight freezes the view at 1.6 s and resets the controller. The second launch leaves the app at the manual menu. Inspect the screenshot and JSON in `$sim/evidence`. Batch times are measured in microseconds and exclude rendering. No flight state or pilot profile is restored.

### Local launch after the demo

The ad hoc Simulator bundle stays at `$sim/out/bin/Kiln.app` on the building Mac. Only JSON and screenshots are eligible for CI upload. Use the same disposable Simulator and a clean shell without injected demo flags. The second launch exercises the scene through synthetic touch events before returning to the menu.

```sh
udid=$(cat "$sim/udid")
open -a Simulator --args -CurrentDeviceUDID "$udid"
xcrun simctl terminate "$udid" org.kiln.practice.northbank
env -u SIMCTL_CHILD_KILN_DEMO -u SIMCTL_CHILD_KILN_CHECK xcrun simctl launch "$udid" org.kiln.practice.northbank
```

In Touch Debug, tap Fly, wait half a second with both sticks released, then tap Arm. Start at the **bottom** of the left circle and slide up gradually. Touching its center gives half throttle. Release to cut throttle. Tap Disarm or Reset to return to the pad. After leaving the app, verify that it stays paused and requires an explicit arm.

### Local-only iPhone handoff

Keep `$device/out/Kiln.xcodeproj`, `$device/out/bin/Kiln.app` and `$device/iphoneos` together on a private build Mac. The Mach-O target must be IOS for both executables. The Simulator app is incompatible. The generated project uses a placeholder team. The post-build step in `embed.sh` adds Pilot to the assembled app, so a fresh Xcode build alone does not preserve it.

An unsigned build cannot be installed on an iPhone as delivered. For a separately approved development build the signing owner must choose their own development team, app identifier and provisioning in a private workspace, include the matching Pilot framework with Embed & Sign, and verify the nested signature, app signature and entitlements. Keep identifiers, profiles, keys, device data and the signed app out of source control and public Actions. No credentials are read by these scripts. No device install, store upload or distribution is authorized by the test plan.

## Distribution review

Keep these builds internal. The [firmware notices](../firmware/licenses/NOTICE.txt) identify the GPLv3-or-later components and pinned revisions. Treat the combined flight implementation as GPL-covered for planning. Before conveying a build, establish compatible rights for the host and all bundled assets, retain copyright, license and modification notices, and provide corresponding source for that exact build including patches, build and installation scripts and any required installation information. Review [GPLv3 sections 5, 6, 10 and 12](https://www.gnu.org/licenses/gpl-3.0.en.html) for the chosen delivery channel. Preserve [Godot and third-party notices](https://godotengine.org/license/) and the godot-cpp license.

The [Apple Developer Program License Agreement](https://developer.apple.com/support/terms/apple-developer-program-license-agreement/) requires FOSS compliance and consistency with signing and content protection. Review any restrictions on redistribution, modification and installation against the GPL before TestFlight or App Store distribution. A passing link establishes no distribution rights. No submission, release binary, credential or provisioning profile is part of this check.

## First signed-device session

1. After separate authorization, embed the device framework in an isolated development build with an approved identifier. Verify install, cold launch, landscape insets, pause, lock and safe resume. Keep firmware virtual.
2. Record device, OS, initial battery and ambient temperature. Fly the same script at each refresh rate. Compare traces to the reference and record missed steps, frame intervals, memory, power and thermal state during a sustained session.
3. Measure physical two-finger latency, cancellation and gesture interruptions. Verify no spontaneous re-arm after reset, sleep or relaunch.
4. Only in a separately authorized RF session with an integrated input UI, validate local-network permission, actual ELRS and TBS calibration, interference, dropouts and held-high reconnect. Never connect the simulator to physical flight hardware.
