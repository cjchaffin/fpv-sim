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


## K5 practice prototype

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
- **F** uses a flat launch surface and visual gates without collision geometry. The FPV camera follows K5 attitude with a 12 degree uptilt. The project specifies the mobile renderer. Simulator export selects GL Compatibility because [Godot 4.8 disables Metal and Vulkan for Simulator](https://github.com/godotengine/godot/blob/6b1d9928daae3867beddb1110a99468b4b09cf34/platform/ios/detect.py). The meshes use basic materials. The [official 4.8 template issue](https://github.com/godotengine/godot/issues/126450) can leave the Simulator library without ARM64 code. The export checks for ARM64 main and builds only the replacement Simulator engine from the exact Godot release commit when needed. The engine accumulates elapsed microseconds and runs one Betaflight step and one flight step per millisecond in batches on the main thread. It cannot guarantee real-time scheduling. Interactive gaps over 100 ms while armed interrupt the flight.
- **G** starts paused. Choose Touch Debug, tap Fly, wait for 300 idle ticks and tap Arm with both sticks released. Left controls yaw and throttle, right controls roll and pitch. Start throttle at the bottom of the left circle. Releasing it cuts throttle. Cancel, reset, pause and loss of focus clear both fingers and disarm. Disarm and pause also return the K5 to the pad. Resume requires a fresh arm action. Use Reset after a crash.
- **H** uses only synthetic loopback traffic in the separate input suite. It exercises ELRS and TBS, nominal and calibrated Tango ranges, stale packets, sender changes, link loss and held-high reconnect. The actual app also includes the same receiver and interlock. The in-scene check uses an ephemeral loopback listener and synthetic Tango frames only. It requires calibrated takeoff, steering, loss, held-high reconnect rejection and successful fresh re-arm.
- **I** uses the Simulator app sandbox. Only the launch counter persists. The automation checks a real armed climb above one metre, backgrounds through Settings, checks safe resume and terminates and relaunches to verify the counter. The scripted flight freezes the view at 1.6 s and resets the controller. The second launch leaves the app at the manual menu. Inspect the screenshot and JSON in `$sim/evidence`. Batch times are measured in microseconds and exclude rendering. No flight state or pilot profile is restored.

### Local launch after the demo

The ad hoc Simulator bundle stays at `$sim/out/bin/Kiln.app` on the building Mac. Only JSON and screenshots are eligible for CI upload. Use the same disposable Simulator and a clean shell without injected demo flags. The second launch exercises the scene through synthetic touch events before returning to the menu.

```sh
udid=$(cat "$sim/udid")
open -a Simulator --args -CurrentDeviceUDID "$udid"
xcrun simctl terminate "$udid" org.kiln.practice
env -u SIMCTL_CHILD_KILN_DEMO -u SIMCTL_CHILD_KILN_CHECK xcrun simctl launch "$udid" org.kiln.practice
```

For a touch smoke test choose Touch Debug. Tap Fly, wait half a second with both sticks released, then tap Arm. Start at the **bottom** of the left circle and slide up gradually. Touching its center gives half throttle. Release to cut throttle. Tap Disarm or Reset to return to the pad. After leaving the app, verify that it stays paused and requires an explicit arm.

### Transmitter-first operation

The menu starts disconnected. No discovery scan runs. During a future authorized radio session, enter a single transmitter IPv4 address on the same private /24 as the phone. Select Auto or TBS and tap Connect. The app binds UDP 11000, sends the existing joystick activation request to that address on TCP 80 at /udpcontrol, and accepts flight input only from that selected IP. Source IP filtering is not authentication. Use a trusted isolated network.

- Only explicitly selected local unicast is supported. [Apple TN3179](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy) describes the local network authorization prompt and separate multicast entitlement for broadcast and multicast. Neither entitlement nor broadcast discovery is requested here. The app checks the final usage description during packaging. If a permission prompt interrupts the connection, grant access and tap Connect again. The app retries while listening. A sender that only broadcasts may not work. Real Tango delivery to the phone is unverified.
- AETR maps roll, pitch, throttle and yaw to channels 1 through 4. Arm defaults to CH5. Tap the arm mapping to cycle AUX channels and inversion. Center the axes and keep the switch off. With a supported raw Tango stream, hold low and tap Cal Low, hold high and tap Cal High, then return low and confirm. No fixed trim is assumed. Confirmed endpoints are session-only. Reconnect grace is limited to the same sender and format.
- Tap Fly with the switch off and throttle fully down. Wait for Ready and then switch on. The app enforces the stricter native 3 percent limit even though the desktop gate allows 5 percent. Switch off or tap Stop to disarm. Signal loss, focus changes and stalls interrupt flight. A held-high switch cannot automatically re-arm. Backgrounding drops the connection and requires a fresh Connect.
- Contact with any physical transmitter, install, RF testing, thermal measurements and signing are outside the synthetic test run. The Godot app owns the network path. Betaflight is still the memory-only controller.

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
