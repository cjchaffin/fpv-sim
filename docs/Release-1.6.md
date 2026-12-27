# Kiln FPV 1.6 Windows preview

**1.6.0-preview5** adds [Turtle Mode](Radio.md#turtle-mode) with independent Arm and Turtle switches. It includes Preview 4's correction for a Wi-Fi frame arriving just after an empty poll. Keep a copy of the pilot folder before switching versions. Earlier builds can drop newer settings.

## Pilot check

For Turtle Mode, use an unused AUX on the Radio page or **U** if unassigned. Disarm after landing inverted, select Turtle, center with low throttle and arm. Apply full roll or pitch, release, disarm, turn Turtle off and rearm normally. Check that moving the selector early never restores normal thrust. Reset for a fresh retry.

1. With older builds closed, start on Northbank. Fly, disarm, reset and rearm. Compare the same aircraft and wind with 1.5.1. Check a recording and pause or resume it.
2. Open Radio with a cold Wi-Fi link. Select Wi-Fi UDP and Auto on port 11000. Check for the Tango II 34-byte indicator and an increasing packet count. Repeat with TBS. See [throttle calibration](Radio.md#tango-ii-wi-fi-throttle). Record the raw CH3 number at each physical stop and the resulting percentages.
3. Verify Arm OFF and low throttle before a fresh arm edge. A raised throttle must block arming. A lost link freezes flight. Check **Last interruption** in Radio. If the same Tango II address reconnects within 30 seconds, check for the same confirmed range. Repeat the safe hold and explicitly rearm.
4. Check your saved aircraft, wind on Maps, charge hold in free flight, course export and both USB and Wi-Fi switch assignments. Flag any difference between a restart and a first launch.

## Preview 2 automated baseline

The Windows package passed manifest, virtual firmware, save and restart checks for practice, controller and parts. The staged candidate passed maps, lighting, delay, guided flight, video, muted audio and flight controls. On the test PC the three Northbank routes held the 165 FPS cap at 1080p High across 8,449 frames with zero simulation drops. Timing varies by hardware.

The matching Godot runner loaded the packaged resources and native libraries for 3,778 synthetic Tango interlock checks and 388 UDP checks. The rendered setup test used a synthetic stream. Actual discovery, physical endpoint measurements and packaged flight with the radio remain pilot checks.

## Platform work

Windows receiver access, controller snapshots and dynamic library loading now sit behind shared interfaces. The Win64 K5 regression verified 12 traces across both host paths against the frozen reference. Gate C returned 12 matching traces from the original macOS ARM64 and iOS Simulator harness. The shared session still needs its own Apple run. A signed device, sustained rendering, touch and distribution require separate validation.

The community flight tracer and Hearth map remain outside this candidate.
