# Motor limits and assisted flight

**0.5 development check, 26 December 2026 UTC.** The [headless flight test](../tests/flight/FlightModesCheck.gd) exercised the 670 g K5 with the virtual HD Betaflight controller on Godot 4.8. The revised host passed 267,248 checks over 54,300 simulated milliseconds, including 47 resets. The original host failed six checks around a single issue at battery depletion.

## What the limit changed

The aircraft rested on a flat pad for 300 ms at neutral, armed for 100 ms at idle and then flew at full throttle for 500 ms. Each row shows the highest drive across the four motors as a fraction of full output and the centre-of-mass response at the end of the pulse, starting from a full 6S pack in still air.

| Saved limit | Peak drive | Height above pad (m) | Climb rate (m/s) | Pack voltage (V) |
| ---: | ---: | ---: | ---: | ---: |
| 50% | 0.50 | 1.9187 | 7.7492 | 24.6179 |
| 75% | 0.75 | 4.0454 | 16.1482 | 23.6596 |
| 100% | 1.00 | 5.8131 | 23.1158 | 22.2894 |

These rows use Acro. The order of climb rate, height, rotor speed and voltage sag held in Angle and Horizon too. All nine combinations reproduced their endpoints after resetting the same virtual controller.

The [host](../src/Firmware.inc) scales the four mixed motor outputs. In Acro the first nonzero commands at 100% were `(0.062, 0.058, 0.061, 0.055)`. At 50% every command halved before flight feedback could change the mix. This catches an implementation that only clips high values. The observed `drive` is the host command and `motor` is the input used by the physical model. RPM responds over time. Disarming cut commands in one physics tick and allowed the rotors to coast.

## What the switch changed

After the same neutral and arming sequence the quad lifted for 500 ms at 55% throttle. The pilot input was +0.58 roll for 210 ms at 35% throttle. The roll stick then centred for 820 ms at the same throttle. The test measures the angle between body up and world up using the orientation quaternion. It reads the firmware mode bits independently.

| Mode | Tilt at release | Tilt after 170 ms | Tilt after 820 ms | Tilt after 820 ms when switched from Acro at release |
| --- | ---: | ---: | ---: | ---: |
| Acro | 44.335° | 47.751° | 47.945° | 47.945° |
| Angle | 19.843° | 3.945° | 0.082° | 0.347° |
| Horizon | 39.654° | 28.117° | 4.592° | 14.943° |

For the first three columns each mode was selected before arming. In the last column the flight was identical through the last roll input, with **44.335° of tilt** at the switch. The raw roll target read 227.817°/s on the held stick and returned near zero in all three cases. The attitude and actual body rates show the subsequent correction. A zero raw stick target alone cannot establish that the aircraft levelled.

The fixture checked both [AUX 2 assignments](../game/aircraft/ModesView.gd), including the 1299/1300, 1699/1700 and 2100/2101 boundaries. The low position selected Acro. The two assigned positions exchanged Angle and Horizon between aircraft. The host accepted 0, 1 and 2, released the override with −1 and rejected out-of-range selectors. The input gate accepted the arm edge on tick 301. The firmware armed and reported the requested level mode on tick 306. The first nonzero drive arrived on tick 327. All six directed switches between modes were exercised while armed. The low two firmware bits settled within 2 ms on these switches. The test allows up to 20 ms for a receiver update. Selecting a mode alone never armed the aircraft. On normal disarm the drive stopped in one tick, with the assist bits clearing within 4 ms.

## Saves and interruptions

[Profiles](../game/Profiles.gd) created a stock aircraft and two independent copies in a fresh directory. The test saved, reloaded and opened each aircraft through its own virtual controller directory. The 100% stock entry omitted both optional fields. A clean-copy preview reset the cap and bindings, and cancelling restored the original. The three controller EEPROM images had the same contents after the flights. A legacy uncapped flight matched explicit 100% Acro after switching aircraft.

The test routed synthetic stick values through the same input interlock used by the keyboard. A 251 ms gap, a non-finite axis, an out-of-range throttle and an explicit interrupt each stopped motor commands on the next 1 ms tick. A new 200 ms centred hold and a fresh arm edge were required. Disarming with 120 ms of simulated control lag also cleared previously queued full throttle. Changing the cap while armed was a direct host stress test. The normal interface edits a disarmed aircraft.

### Depletion

The initial pair had SHA-256 prefixes `fa88534d1fa5eac2` for the host and `6d6a2959312e55c3` for the virtual controller. With 10% initial charge, Angle and a 100% limit, full throttle depleted the 130 mAh available in the 1,300 mAh pack at tick 6,255. On the next step `motor` fell to zero and telemetry reported disarmed. The gate still reported armed, `drive` remained nonzero and the Angle bit persisted throughout a 500 ms observation. The input status also failed to tell the pilot to reset.

With host `3ba1613c4da2f199` and the same virtual controller, all four signals for arm and motor power cleared **1 ms after the last charge was spent**. The Angle bit cleared after 3 ms. A 40 ms frame starting four ticks before depletion also stopped the mixer and cleared the assist before the next input sample. The unpowered aircraft refused another arm edge. Reset restored the starting charge and required a new centred hold and arm command.

A separate scratch run repeated depletion for 50%, 75% and 100% in Acro, Angle and Horizon with both 0 and 120 ms input lag. Across the 18 cases (321,212 simulated ticks), the gate and motor cutoff took one tick and the assisted bits cleared in 1–4 ms. The 100% Angle case depleted at 148.94 m. The lower-cap vertical flights ran beyond the game's usual height limit on the isolated test pad.

## Reproduce

Use the [Windows build instructions](Building.md) to prepare a matching virtual controller and extension in a separate local work directory. Start in the checkout root with PowerShell, Python 3.10+ and the Godot 4.8 console executable. Set `$work` to the absolute local work directory and `$godot` to the absolute executable path. Choose a new output directory on each run.

```powershell
@'
from pathlib import Path
import os
import shutil
import subprocess
import sys

work, godot, native = map(Path, sys.argv[1:])
repo = Path.cwd().resolve()
if not work.is_absolute() or work.resolve().is_relative_to(repo) or work.exists():
    sys.exit("Pick a fresh absolute directory outside the checkout.")
work.mkdir(parents=True)
stage = work / "project"
files = ["game/kiln.gdextension", "game/Profiles.gd", "game/aircraft/Match.gd",
         "game/aircraft/ModesView.gd", "game/catalog/Catalog.gd",
         "game/catalog/PartsData.gd", "game/catalog/Kit.gd", "tests/flight/FlightModesCheck.gd"]
for name in files:
    dst = stage / name.removeprefix("game/")
    dst.parent.mkdir(exist_ok=True, parents=True)
    shutil.copyfile(repo / name, dst)
(stage / "bin").mkdir()
for name in ("kiln.dll", "bf_flight.dll"):
    shutil.copyfile(native / name, stage / "bin" / name)
(stage / ".godot").mkdir()
(stage / ".godot/extension_list.cfg").write_text("res://kiln.gdextension\n", encoding="ascii")
(stage / "project.godot").write_text(
    'config_version=5\n[application]\nconfig/name="KilnFlightModes"\n'
    'config/use_custom_user_dir=true\nconfig/custom_user_dir_name="KilnFlightModes"\n',
    encoding="ascii")
env = os.environ.copy()
for key in ("APPDATA", "LOCALAPPDATA", "USERPROFILE", "TEMP", "TMP", "HOME"):
    (work / key).mkdir()
    env[key] = str(work / key)
env["KILN_MODES_ROOT"] = str(work / "APPDATA/KilnFlightModes")
run = subprocess.run([godot.resolve(), "--headless", "--audio-driver", "Dummy",
                      "--path", stage, "--log-file", work / "engine.log",
                      "--quit-after", "2", "--script", "res://tests/flight/FlightModesCheck.gd"],
                     cwd=stage, env=env, capture_output=True, timeout=120,
                     creationflags=subprocess.CREATE_NO_WINDOW)
output = (run.stdout + run.stderr).decode("utf-8", errors="replace")
print(output)
if run.returncode or "FLIGHT_MODES PASS" not in output or "ERROR:" in output:
    sys.exit("Flight mode check failed.")
'@ | python -B - "$work\flight-modes-01" "$godot" "$work\sim-bf\bin"
```

A clean run prints `FLIGHT_MODES PASS`. This uses synthetic keyboard samples and a two-triangle floor. It exercises the saved aircraft model, native host and virtual firmware without a renderer, physical receiver or App connection. It does not test menu clicks, actual radio packet loss, pilot hardware or real-world thrust. All speeds and recovery times above are simulator observations.
