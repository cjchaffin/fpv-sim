# Five-inch radio input

## Turtle Mode

Use separate Arm and Turtle switches. On Wi-Fi UDP, move an unused switch and find its channel in Radio. Choose that channel in the Turtle row and verify the OFF and ON labels. Select Rev if reversed. On USB, calibrate first, keep Arm off, then use **Record low**, move only the Turtle switch and choose **Bind high**. USB profiles with a Turtle assignment use FPVR3. Keep a backup before trying an older build.

1. Disarm and let the inverted aircraft settle on the ground. Select Turtle using the assigned switch or **U** if unassigned.
2. Keep throttle low with the other sticks centered for 200 ms. Arm with the arm switch or **F** if unbound. Selecting Turtle alone never powers a motor.
3. Push full roll or pitch, or use **A/D** or **W/S**. Release after the flip. If one side is obstructed, disarm and try the other direction.
4. Disarm, turn Turtle off, center and arm again for normal flight. If the selector leaves ON before you disarm, reverse drive stops and you still need to disarm. Turning Turtle on during normal armed flight does not change motor direction.

The simulator drives one motor pair in reverse while its virtual flight controller stays disarmed. Reverse lift is estimated at 55% of forward lift. Releasing the stick cuts drive. Passing upright, raising throttle, losing support or reaching 1.5 seconds after the first stick demand ends the attempt. A lost link interrupts arming. Reconnect with Arm off and repeat the hold. DVR can record the recovery, but the retry input journal needs a new launch.

## Wi-Fi UDP switch assignments

In **Radio → Wi-Fi UDP**, CH1–4 provide roll, pitch, throttle and yaw. **Arm** and **Flight mode** each accept Auto, Keyboard or a channel from AUX1 / CH5 through AUX12 / CH16. **Rev** reverses the switch. A channel used by one control is skipped when cycling the other. The settings are saved per pilot.

Auto uses CH5 for arm and CH6 for mode when the stream supplies them. A four-channel stream can use **F** to arm and **7**, **8**, **9** for modes. Once Auto has seen a channel, its disappearance interrupts flight. An explicit assignment requires the channel at launch. To use keys regardless of channel count, select Keyboard for that control.

Hold the arm switch fully off with throttle low and sticks centered for at least 200 ms, then switch on. The middle position disarms. **F** always disarms and cannot arm with a bound switch. Set the low, middle and high mode positions in **Controller → Modes**, where the virtual controller receives the selection on AUX2 regardless of the mapped transmitter channel. Low is always Acro.

Flight freezes on a missing assigned channel or a gap longer than 250 ms. Restore the stream, resume and repeat the hold before arming. **Scan USB** switches back to a saved calibrated USB radio when available and otherwise leaves the keyboard selected for setup. The Wi-Fi assignment tests use simulated packets and local loopback only.

## Tango II Wi-Fi throttle

Select **Radio → Wi-Fi UDP**, port **11000**, with **Auto** or **TBS**. Wait for **Tango II / 34 B** and a rising packet count. The Tango II format uses a type and count followed by 16 little-endian words. The nominal 0–33151 scale comes from switch travel. Check the sticks separately.

1. Confirm that throttle alone moves **CH3** upward. The **T** bar shows raw channel movement. The percentage is the applied throttle. Check the channel assignment, direction and trims if the wrong axis moves or the other sticks stay off center.
2. Keep Arm OFF and center roll, pitch and yaw. Move throttle to its actual bottom stop. Hold still for at least 0.35 seconds and click **Record low**.
3. At full throttle click **Record high**. Return to the bottom and click **Confirm low**. Hold each stop still. Cancel or leave Radio to discard an incomplete capture.
4. Verify approximately 0% and 100% through the full travel. **Clear range** restores the nominal scale. Allow a fresh low hold with Arm OFF before arming. Never use a partial stop to compensate for a raised stick.

Only CH3 changes. Calibration requires endpoints in the lower and upper 15% of the nominal range, at least 75% travel and a repeated low within 160 counts. No trim or fixed offset is added. The normal 5% arm limit applies to the resulting throttle.

Preview 3 remembers confirmed endpoints in memory during a short interruption. A fresh Tango II frame from the same IP within 30 seconds of the last valid packet restores the range. A different sender or format, longer outage, binding change, listener restart or game exit clears it. The address is a hint, not a device identifier. If you change radios at the same address, click **Clear range** and recalibrate. Recheck low before a fresh hold with Arm OFF. Unfinished captures and arm requests never carry over.

### If the Wi-Fi link drops

Open **Radio → Wi-Fi UDP** and read **Last interruption**. The reason stays visible after a quick reconnect. A polling pause means the app did not service input in time. A backlog means it had more queued packets than it could safely drain. No stick packets means Kiln received no usable stick traffic from that sender during the gap. Invalid input includes the rejected channel when available. These observations alone cannot isolate the sender, network or PC as the cause. A switch warning means the assigned channel was missing from a received packet.

## USB pilot setup

Connect the Tango 2 with a USB data cable and select joystick mode. Click **Rescan**, then **Next device** if needed until four axes follow the sticks. The simulator reads Windows joystick data only. It has no hardware write path. If both a numbered USB entry and a DirectInput entry represent the same radio, try USB first. DirectInput exposes up to eight axes and 128 buttons when the game supplies its native window.

1. Open **Radio** and click **Start calibration** or **Recalibrate**. Center both sticks, including throttle, with the arm switch off. Hold still for two seconds until the bar fills.
2. Follow the prompts. Hold full throttle up, then full throttle down for two seconds each. Leave it low.
3. Hold yaw right and left, pitch forward and back, then roll right and left. Move one axis at a time. Each steady hold advances automatically. The last one saves and selects the radio.
4. Check the normalized channels. Full forward gives positive pitch. A right bank gives positive roll. Right yaw gives positive yaw. The throttle goes from zero to one without a detent in the middle. Reverse a mistaken assignment by calibrating again.
5. A successful calibration clears both USB switch bindings. To assign arm again, click **Record off**, move one unused channel to ON, click **Bind on**, then return to OFF. A two-position switch is simplest. On a three-position switch the middle position disarms but does not count as OFF when rearming.
6. Hold throttle at the bottom with roll, pitch and yaw centered for 200 ms. With no switch assigned, press **F** to arm or disarm. With a switch assigned, hold it at OFF during centering and move it to ON to arm. **F** still disarms and takes priority over a simultaneous switch movement. Return the switch all the way to OFF before rearming.
7. For USB flight modes, keep arm OFF and the sticks centered with throttle low. Select **Record low**, move only the intended switch, then **Bind high**. The order defines direction. Check for 1000, 1500 and 2000 µs in the preview. Buttons skip the middle. Pick the middle and high positions in **Controller → Modes** for each aircraft. **Clear** under Flight mode restores keys **7**, **8**, **9** while preserving ARM. Losing focus or leaving setup cancels an incomplete assignment.

An unassigned mode uses the existing FPVR1 calibration format. Assigning a USB mode switch saves FPVR2. Older versions cannot load that calibration. Clear the mode switch in this version before going back, or restore a backup. Verification uses mock joystick inputs only.

Click **Reset calibration** to return to the center step. **Cancel** restores the last saved setup. Leaving Radio, losing focus, changing devices or selecting the keyboard also discards an unfinished calibration. If a short-range stick reaches its physical stop but the timer stays at two seconds, press **Enter** to capture that position manually.

With calibration saved, lower throttle, switch arm fully off and release the other sticks. Select **Check center**. The two-second test measures roll, pitch and yaw noise before the existing deadband. The displayed suggestion leaves your settings alone until you press **Apply**. **Done** keeps the existing value. A held stick, excessive drift, a missing sample, loss of focus or a disconnected device cancels the test. **Enter** cannot start a new calibration while this check or its result is on screen.

Use **Controller → Receiver** to inspect the raw axes and the normalized stick signals side by side. The 1000–2000 values express the simulator's normalized channels on a familiar scale. See the [receiver guide](Receiver-View.md) for channel order. The selector on **Controller → Modes** previews the virtual positions. A bound mode switch takes precedence over keys **7**, **8** and **9** in flight.

After a disconnect, pause, focus change, aircraft reset or device change, repeat the centering and arm sequence. If a selected radio disconnects while paused, **Reset** and **Resume** keep the flight frozen. Reconnect, open **Radio setup** and click **Rescan**, or select **Use keyboard**. Opening setup resets that flight. Kiln remembers one calibration across all aircraft. Calibrating a different device replaces it. Changed slots or a changed transmitter channel layout may require recalibration. Check the live channels before returning to flight.

On the Northbank map, press **1** for Turbine loop, **2** for Tower dive or **3** for Dispatch roll. On the [other maps](Locations.md), **1** plays an approach and **2** plays a freestyle line. Each demonstration uses the stock virtual controller. **Esc** returns to the map. **Enter** launches your own aircraft from that line's pad. The saved binding still applies, so a switch left ON during playback must return to OFF before the aircraft can arm.

### Controller edits

**Radio** sets up your transmitter. **Controller** edits the selected virtual aircraft. Betaflight and Kiln Acro keep separate rates. The OSD editor, text import and App require Betaflight. After changing rates or the voltage display, choose **Save settings** or **Revert** before changing tabs, opening the App, switching controller modes or dropping a file. An accepted [import preview](Import.md) stays open until you choose **Apply to copy** or **Discard preview**. Save any edits before closing the simulator.

For the [local Betaflight App](Virtual-Controller.md), save and disconnect in the App, then choose **Close link** in Kiln. Check the aircraft name and active PID and rate profiles before flying.

## Native interface

Include [Radio.hpp](../src/radio/Radio.hpp) in a C++17 translation unit. [Input.hpp](../src/radio/Input.hpp) has the portable, independently tested mapping, calibration, profile and arming logic. The Windows adapter uses SDK headers and MSVC autolinks winmm, dinput8, dxguid and user32. No runtime SDK, joystick middleware, physical serial endpoint or device driver installer is part of this module.

```cpp
fpv::radio::Radio rx;
fpv::radio::Interlock gate;
rx.refresh();                      // or refresh(native_hwnd) for optional DirectInput
if (!line.empty()) rx.load(line);  // exact match only, report false and stay in setup

// On each setup frame, poll once on the owning thread.
if (!focused || cancelPressed) rx.cancel();
else if (rx.poll()) {
    if (startPressed || resetPressed) rx.startCalibration();
    else if (confirmPressed ? rx.capture() : rx.advanceHold()) storeProfile(rx.save());
}

// During flight, use fresh monotonic elapsed seconds with no catch-up loop.
fpv::radio::Sticks s;
if (!focused || paused || !rx.poll() || !rx.read(s)) {
    gate.reset();
    pauseFlight();
} else {
    const bool armed = gate.update(s, elapsedSeconds, armPressedEdge);
    sendToFlight(s.roll, s.pitch, s.yaw, s.throttle, armed);
}
```

The example uses placeholder host functions. Sample once per new input update and hold the channels for flight substeps. Never replay one arm event across several physics ticks. Reset the gate on every pause, loss of focus, calibration, disconnect, reset, profile change or device change. Maintain the pause until explicitly resumed. A key event is the press edge with key repeat disabled. `gate.ready()` reports eligibility, `gate.armed()` the flight state, and `gate.status()` the reason for a hold.

| Calls | Contract |
| --- | --- |
| `refresh()`, `refresh(void* native_hwnd)`, `cycle(±1)`, `poll()` | Return online status. A failed hardware poll invalidates the active selection until explicit reselection. Poll one active device on one thread. |
| `count()`, `selected()`, `name()`, `connected()` | Number of candidates, zero-based index or −1, UTF-8 display name, current connection. Enumeration alone never authorizes flight. |
| `raw().has(i)`, `raw().axes[i]`, `raw().buttons[i]`, `raw().timestamp` | Slots X Y Z R U V S1 S2, normalized to ±1 over the OS range. Button indices are zero-based internally. Time is monotonic host receipt time in seconds. |
| `startCalibration()`, `calibrating()`, `cancel()` | Start or restart at center. While active, even the center step suspends the saved mapping. Cancel discards only the draft. |
| `advanceHold()`, `heldSeconds()`, `holdSeconds` | Call once after a fresh poll on the focused setup screen. Display elapsed time against the two-second target. |
| `step()`, `prompt()`, `capture()`, `status()` | Steps 0 through 8. Both timed and manual capture return true only on the final successful commit. Intermediate advancement changes the step. Errors keep the previous saved profile. |
| `read(s)`, `calibrated()`, `mapping()` | Only the selected calibrated input can produce live sticks. Failed reads clear all output. Use the mapping string to explain the chosen axes, direction and arm channel. |
| `save()`, `load(text)` | One ASCII line without a newline, including device key, four channel triples plus indices, deadband, arm binding and FNV-1a checksum. FPVR2 adds a mode binding to FPVR1. The hangar stores a single shared preset. Invalid input leaves the last good calibration intact. |
| `markModeLow()`, `bindMode()`, `cancelMode()`, `clearMode()` | Record two fresh positions of one unused control. Cancel discards the pending low position. Clear restores keyboard modes without changing the arm binding. |
| `deadband()`, `setDeadband(fraction)` | Default 0.025 of each angular half-travel, allowed 0 to 0.20. Save the resulting profile. No throttle deadband or rate expo is applied here. |
| `markArmOff()`, `bindArm()`, `clearArm()` | A new calibration records the initial switch reference. A loaded profile needs an explicit OFF reference for rebinding. Bind rejects multiple changed buttons or unused axes. Save after edits. |

The center sample must be within ±0.40 of the OS midpoint. Both end stops must be on opposite sides and at least 0.36 away from the captured center. Stationary captures average up to 24 samples from the last 40 ms. Angular channels have independent side gains and a rescaled deadband. Flight values receive no temporal filtering. The arm interlock requires throttle ≤5%, each angular channel within ±5.5%, and counts at most 50 ms per new sample. It clears on a sample gap over 250 ms. A stamped sample cannot build up readiness by being replayed.

Automatic endpoint detection requires an absolute reading of at least 0.72 on the Windows ±1 scale. Manual capture retains the minimum travel rule above. Each hold restarts on a change over 0.05 from the initial sample, a button change, an invalid pose, a repeated or reversed timestamp or a gap over 250 ms. The setup screen checks known stick axes at center. On a new device, an extra centered auxiliary axis can mask a low throttle. Moving that throttle brings back the center prompt automatically.

## Evidence and boundaries

Run from the repository with the current thread's absolute, non-synced scratch path in `$work`. The script builds and runs entirely inside the supplied directory.

```powershell
& .\tests\radio\Run.ps1 -WorkDir (Join-Path $work 'radio\release') -Probe
```

On 2026-12-26 UTC, MSVC 14.44 x64, Windows SDK 10.0.19041 and C++17 passed the [test suite](../tests/radio/RadioChecks.cpp) with warnings treated as errors. The run covered all 26,880 assignments of four distinct axes among eight with both directions per axis, including 5,760 six-axis cases. It also covered 44 interlock schedules from 20 to 1,000 Hz, noisy samples, ambiguous captures, corrupt saves, button inversion, a three-way switch, stale input, disconnect and synthetic WinMM and DirectInput packets. The read-only WinMM probe reported zero eligible joystick candidates in that process. No physical Tango 2, real switch, USB latency or hotplug behavior has been confirmed. These tests exercise the module independently of the game UI.

### Integrated controls and pilot screens

The timed wizard regression covers all nine holds at seven input rates from 20 to 1,000 Hz. The headless suite clicks the drawn start, reset and cancel targets, runs a complete calibration with stick input alone, verifies the saved profile, and exercises interrupted holds, short travel, off-center throttle and loss of focus or device. The inputs and mouse events are synthetic.

After importing the firmware build with `python -B tools/build.py $work --firmware --world`, run the [integrated controls](../tests/radio/integration.py), [map transitions](../tests/radio/MapTransitions.py) and [offline controller](../tests/radio/ControllerAccess.py) suites.

```powershell
python -B .\tests\radio\integration.py $work
python -B .\tests\radio\MapTransitions.py $work
python -B .\tests\radio\ControllerAccess.py $work
```

Each command builds a private extension and profile under `$work\radio`, refreshes imported assets in the copy and starts the pilot screens headlessly. The fixture uses two synthetic WinMM devices and a 100 Hz sample clock with DirectInput disabled. The production extension has no fixture command. The commands above open no controller or companion listeners.

The controls suite checks every launch pad on both flight controllers, all nine calibration holds, receiver selection, switch binding, focus loss, power cut and recovery. A test receiver can disappear between two polls within one frame. The suite checks both the pause buttons and the keyboard shortcuts with the radio already missing and when it disappears between the status check and the input sample.

The map suite checks pad headings, stock replay completion, launch with the pilot's receiver, emergency disarm and closing the game during playback. It compares saved preferences and controller files before and after the handoff. Display layout, USB behavior and physical hand feel need separate checks.

The offline controller suite uses the real button hit regions, virtual Betaflight settings and disposable aircraft files. The fixture simulates the two endpoints and records browser requests. It checks pending edits, import review, busy ports, browser fallback, profile changes and reopening an aircraft. A live browser and MSP connection require a separate integration run.

On 2026-12-26 UTC, the 11-pad development build passed 373 integrated controls checks, 206 offline map checks and 124 offline controller checks in Godot 4.8. The 0.4.1 map suite with `--link` passed 222 checks including the real loopback endpoints. Two or three deliberate **F** presses between samples could disarm or block a switch rise without arming a stopped aircraft. A held key's OS repeat counted as no additional press. All three demonstrations completed with zero dropped steps. The map tests simulated receiver loss at five different reads during the transition to free flight. A duplicate aircraft kept its new PID and rate profile selections across a restart, while the original kept its prior tune.

WinMM uses slot, product information, available axes and OS ranges. Identical devices in the same slot can be indistinguishable. DirectInput uses local instance and product GUIDs and is available only if the host supplies an active window. Both APIs can apply Windows calibration before these samples arrive. A successful OS poll cannot detect a transmitter internally repeating stale values. Recheck physical direction and ranges after changing a USB port or transmitter model memory.

Microsoft documents the [six-axis WinMM query](https://learn.microsoft.com/en-us/windows/win32/api/joystickapi/nf-joystickapi-joygetposex), [local DirectInput instance GUID](https://learn.microsoft.com/en-us/previous-versions/windows/desktop/ee416610%28v%3Dvs.85%29), [DirectInput state format](https://learn.microsoft.com/en-us/previous-versions/windows/desktop/ee417897%28v%3Dvs.85%29) and [foreground input loss](https://learn.microsoft.com/en-us/previous-versions/windows/desktop/ee416310%28v%3Dvs.85%29). The house handoff informed the calibration sequence and simulated checks. No House build code, assets, pilot saves or device configuration were imported.
