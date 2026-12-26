# Five-inch radio input

## Pilot setup

Use the transmitter's USB joystick mode. Choose the device whose bars follow the sticks. The simulator reads Windows joystick data only. It has no hardware write path. If both a numbered USB entry and a DirectInput entry represent the same radio, try USB first. DirectInput exposes up to eight axes and 128 buttons when the game supplies its native window.

1. Open **Radio** and click **Start calibration** or **Recalibrate**. Center both sticks, including throttle, with the arm switch off. Hold still for two seconds until the bar fills.
2. Follow the prompts. Hold full throttle up, then full throttle down for two seconds each. Leave it low.
3. Hold yaw right and left, pitch forward and back, then roll right and left. Move one axis at a time. Each steady hold advances automatically. The last one saves and selects the radio.
4. Check the normalized channels. Full forward gives positive pitch. A right bank gives positive roll. Right yaw gives positive yaw. The throttle goes from zero to one without a detent in the middle. Reverse a mistaken assignment by calibrating again.
5. Optional switch assignment starts with an OFF reference. Move one unused channel to ON and bind, then return to OFF. A three-position switch needs its end stops for OFF and ON.
6. Hold throttle at the bottom with roll, pitch and yaw centered for 200 ms. Then press the arm key or move the assigned switch to ON. A switch left on during reset blocks arming. The arm key can always disarm.

Click **Reset calibration** to return to the center step. **Cancel** restores the last saved setup. Leaving Radio, losing focus, changing devices or selecting the keyboard also discards an unfinished calibration. If a short-range stick reaches its physical stop but the timer stays at two seconds, press **Enter** to capture that position manually.

After a disconnect, pause, focus change, aircraft reset or device change, repeat the centering and arm sequence. A disconnect requires a rescan. Changed slots or a changed transmitter channel layout may require recalibration. Treat the live display as the final check.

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
| `save()`, `load(text)` | One ASCII FPVR1 line without a newline, including device key, four channel triples plus indices, deadband, arm binding and FNV-1a checksum. Keep a separate entry per device in local pilot data. Invalid input leaves the last good calibration intact. |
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

After importing the firmware build with `tools/build.py $work --firmware --world`, run the [isolated integration suite](../tests/radio/integration.py).

```powershell
python -B .\tests\radio\integration.py $work
```

Each run builds a private extension and profile under `$work\radio\qa-*`. The test copy substitutes two synthetic WinMM devices and a monotonic 100 Hz sample clock, disables DirectInput and starts the pilot screens headlessly. The production extension has no fixture command. The suite exercises actual key events, menu actions, settings serialization and both flight controllers. It checks every launch pad, rejected captures, the complete nine-step calibration, arm binding and rearming, exact-device selection, unplugging before and during flight, guarded reset and resume, focus loss, silent rearm holds, consecutive disarm input, power cut and throttle recovery. On 2026-12-26 UTC all 178 checks passed in Godot 4.8 with the eight-pad 0.3.0 source. This covers game state transitions and controller output. Display layout, USB behavior and physical hand feel still need separate checks.

WinMM uses slot, product information, available axes and OS ranges. Identical devices in the same slot can be indistinguishable. DirectInput uses local instance and product GUIDs and is available only if the host supplies an active window. Both APIs can apply Windows calibration before these samples arrive. A successful OS poll cannot detect a transmitter internally repeating stale values. Recheck physical direction and ranges after changing a USB port or transmitter model memory.

Microsoft documents the [six-axis WinMM query](https://learn.microsoft.com/en-us/windows/win32/api/joystickapi/nf-joystickapi-joygetposex), [local DirectInput instance GUID](https://learn.microsoft.com/en-us/previous-versions/windows/desktop/ee416610%28v%3Dvs.85%29), [DirectInput state format](https://learn.microsoft.com/en-us/previous-versions/windows/desktop/ee417897%28v%3Dvs.85%29) and [foreground input loss](https://learn.microsoft.com/en-us/previous-versions/windows/desktop/ee416310%28v%3Dvs.85%29). The house handoff informed the calibration sequence and simulated checks. No House build code, assets, pilot saves or device configuration were imported.
