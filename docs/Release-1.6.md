# Kiln FPV 1.6.0 for Windows

**1.6.0** preserves the flight and input behavior of Preview 5. It adds [Turtle Mode](Radio.md#turtle-mode) with independent Arm and Turtle switches, in-app Tango II throttle calibration and recovery of a confirmed range after a brief Wi-Fi interruption. Close other builds and keep a copy of the pilot folder before switching versions. Earlier builds can drop newer settings.

Packets arriving just after an empty poll now wait for the next poll. A real backlog, a missing assigned channel or a gap over 250 ms still interrupts flight. The center hold counts time between fresh samples even when rendering runs faster than the radio.

## Pilot check

For Turtle Mode, use an unused AUX on the Radio page or **U** if unassigned. Disarm after landing inverted, select Turtle, center with low throttle and arm. Apply full roll or pitch, release, disarm, turn Turtle off and rearm normally. Check that moving the selector early never restores normal thrust. Reset for a fresh retry.

1. With older builds closed, start on Northbank. Fly, disarm, reset and rearm. Compare the same aircraft and wind with 1.5.1. Check a recording and pause or resume it.
2. Open Radio with a cold Wi-Fi link. Select Wi-Fi UDP and Auto on port 11000. Check for the Tango II 34-byte indicator and an increasing packet count. Repeat with TBS. See [throttle calibration](Radio.md#tango-ii-wi-fi-throttle). Record the raw CH3 number at each physical stop and the resulting percentages.
3. Verify Arm OFF and low throttle before a fresh arm edge. A raised throttle must block arming. A lost link freezes flight. Check **Last interruption** in Radio. If the same Tango II address reconnects within 30 seconds, check for the same confirmed range. Repeat the safe hold and explicitly rearm.
4. Check your saved aircraft, wind on Maps, charge hold in free flight, course export and both USB and Wi-Fi switch assignments. Flag any difference between a restart and a first launch.

## Preview 5 verification

The Windows package passed manifest, virtual firmware, save and restart checks for practice, controller and parts. Maps, lighting, delay, guided flight, video and flight controls passed. Three 1080p Northbank routes ran for 8,446 frames with zero simulation drops on the test PC.

Six input suites passed against the staged and installed resources and native libraries. A 93 Hz loopback accepted 5,580 synthetic Tango packets and rejected 17 malformed packets with zero link interruptions. Auto and TBS both recovered an inverted K5 with an explicit disarm before returning to flight. The reverse lift coefficient is estimated. The separate Tango II playtest had no noticeable interruptions. Packet continuity on the physical radio was not measured.

## Platform work

Windows receiver access, controller snapshots and dynamic library loading now sit behind shared interfaces. The Win64 K5 regression verified 12 traces across both host paths against the frozen reference. Gate C returned 12 matching traces from the original macOS ARM64 and iOS Simulator harness. The shared session still needs its own Apple run. A signed device, sustained rendering, touch and distribution require separate validation.

The community flight tracer, Hearth map and playable iOS prototype are separate projects.
