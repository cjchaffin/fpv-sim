# Virtual flight mode verification

Use the [Modes screen](Modes-View.md) to assign Acro, Angle or Horizon to the virtual switch. Fly the same short bank and release the stick to feel the difference. With the stock Air Mode setting, the goggles display **AIR** in Acro.

| Selection | Default goggles label | What happens when you center roll and pitch |
| --- | --- | --- |
| Acro | AIR | Stops the rotation and retains the bank. |
| Angle | ANGL | Commands a return to level. |
| Horizon | HOR | Blends rate control with self-leveling. The mix depends on stick input, attitude and tune. |

These labels come from the firmware’s fly-mode element. They can be hidden by a custom layout or superseded by a higher-priority condition such as failsafe. Leveling does not hold altitude or stop horizontal drift.

## How the switch works

The game resolves its virtual switch to one selection per simulated millisecond. The [adapter](../firmware/bf_flight.cpp) accepts that selection for **one tick**. It leaves the receiver channels, mode mask and saved activation ranges untouched. This keeps a pilot’s unrelated AUX2 assignments out of the virtual switch path.

The [simulator build](../firmware/BfTargets.cmake) substitutes only the Angle and Horizon requests inside the pinned firmware’s RX mode evaluation. [The selector](../firmware/bf_access.c) requires the firmware to be armed and out of failsafe. Betaflight still evaluates sensor availability, failsafe and any higher-priority modes. It runs the actual leveling controller and mixer. The switch cannot arm the craft or modify the low-throttle rearm sequence.

For host integration, use [bf_step_mode](../firmware/bf_flight.h) with `BF_MODE_ACRO` (0), `BF_MODE_ANGLE` (1) or `BF_MODE_HORIZON` (2). Read `out.modes & 3` for the resulting level-mode flags. The stock virtual receiver runs at 250 Hz. A changed request can take several 1 ms ticks to appear in those flags. Motor output and the on-screen labels follow their own update schedules.

- Use `bf_step` for the normal receiver behavior, including when the feature is disabled. A disarmed input to the new function follows the same normal path.
- Demos and the open Configurator link reject the new function with `BF_BUSY`. Invalid selections or nonbinary arm values return `BF_INVALID`. Rejected calls clear the output structure.
- The C structure sizes and ABI number 1 remain unchanged. The new header defines `BF_HAS_VIRTUAL_MODES`. Build the host against its matching import library. The [Windows package audit](../tests/RuntimeCheck.py) requires matching named imports and exports, either the prior 15 calls or the new 16.

## Measured response

On 26 December 2026 UTC, the [MSVC flight check](../firmware/tests/controller.cpp) exercised both directions of roll and pitch on a symmetric 670 g [simulation model](../src/flight/Flight.hpp). After stationary arming, it started with hover rotor speeds at 50 m and flew at 25.4% throttle without contact or wind. It applied a 39% stick step at 300 ms, held for 250 ms and measured the aircraft 1.25 s after releasing the stick. Each range covers four flights.

| Mode | Peak rate along commanded axis | Peak tilt from level | Final tilt |
| --- | ---: | ---: | ---: |
| Acro | 167.0–177.8°/s | 30.13–30.17° | 29.95–29.97° |
| Angle | 75.1–75.5°/s | 10.83–10.87° | 0.04–0.05° |
| Horizon | 143.9–153.7°/s | 21.92–21.93° | 0.53° |

These are synthetic body rates and attitudes with the default test airframe. A specific aircraft’s center of gravity, inertia, parts and tune can change its response. The test covers the firmware and flight model. In-game switch bindings, profile restoration, rendered controls and physical radio feel need separate evidence.

The [switch regression](../firmware/tests/modes.py) recorded **1–4 ms** for 24 armed transitions across four receiver phases. It checked high-throttle refusal, the required return to OFF, release to ordinary receiver behavior, reset, demo and Configurator rejection, and native PAL and HD fly-mode labels. A separate 860°/s roll tune and both OSD banks retained their file contents and timestamps across an Angle flight, a Horizon flight and an ordinary flight. The full build verification passed 15 upstream tests with 329 checks and 479 MSVC checks over 52,674 ticks.

The tested DLL’s SHA-256 starts with `6d6a2959312e55c3`. A fresh 1,400-tick Acro trace matched the prior `20db87cb98a01b54` DLL byte for byte. After warm reset, the test detected 1,835 centered rate targets with a floating-point residual. The largest was approximately 1.26 × 10⁻⁴⁴ °/s. Motor outputs, filtered gyro readings, flags and nonzero targets matched exactly.

## Repeat the checks

Use the [local firmware build procedure](Firmware-Proof.md) in a fresh unsynced work folder. The following assumes `$fw` contains the pinned sources and portable tools. The verification creates disposable profiles and opens only temporary loopback endpoints.

```powershell
.\firmware\Build-Firmware.ps1 -WorkDir $fw -Jobs 2 -Verify
python -B firmware/tests/imports/check.py --dll "$fw\b\bf_flight.dll" --scratch $fw
```

For a separate cold replay comparison, set `$previous` to a trusted prior local virtual-controller DLL. The fixture uses its memory-only demo.

```powershell
python -B firmware/tests/modes.py --dll "$fw\b\bf_flight.dll" --work $fw --baseline $previous
```
