# Battery and voltage

Duplicate an aircraft to keep a baseline. Select the copy, open **Controller** and choose the battery panel. Close the Betaflight App link before editing. Compare the no-load and 30 A voltage estimates as you change the pack.

| Control | Effect in the simulator |
| --- | --- |
| Start charge | Sets the available fraction of the selected pack at each flight reset. At 80%, a 1,300 mAh pack starts with 1,040 mAh available. The supported range is 10–100%. |
| Resistance | Sets the effective resistance of the entire pack and leads in whole milliohms, from 3 to 100 mΩ. Keep the catalog value if you only have a single-cell reading. |
| Reset pack | Restores full charge and the catalog resistance, including fractional estimates such as 19.5 mΩ. Keeps any entered all-up mass and both voltage alerts. |
| Warning | Sets the virtual Betaflight low-battery threshold per cell, in steps of 0.01 V. |
| Critical | Sets the more urgent threshold. It must be at or below Warning and strictly below the cell maximum saved in this controller. |

**Save settings** applies the draft. **Revert** restores the previous values. The pack fields belong to the [aircraft model](Aircraft-Match.md). The two alert settings belong to its [virtual controller](Virtual-Controller.md). The editor uses the [import filter](Import.md) range of 100–500 centivolts. The controller checks its actual stored maximum on save. An invalid pair is rejected together. Sensor calibration for physical hardware is unavailable.

## Read the estimate

The [panel](../game/aircraft/PowerView.gd) uses the [pack model](Pack-Solver.md) at reset. It compares open circuit with a fixed 30 A load before polarization builds up. For example, at 80% charge and 55 mΩ, the six-cell estimate falls from 23.49 V to 22.12 V under 30 A. The bars compare the estimated voltage with the draft thresholds. In flight, motor demand varies, battery charge falls, and Betaflight filters the voltage before showing or clearing an alert. The preview does not predict an exact warning time.

## Repeatable load check

On 26 December 2026, the [headless test](../tests/flight/PowerViewCheck.gd) ran the 0.5 panel on two native builds. Each run used a fresh synthetic profile. The SHA-256 prefixes below identify the exact libraries loaded. The 0.5 build receipt also matched the corrected [pack solver](Pack-Solver.md).

| Native build | Kiln host | Virtual firmware | Result |
| --- | --- | --- | --- |
| 0.4.4-night | `dc6c0eda6d54c1b9` | `20db87cb98a01b54` | 75 checks passed |
| 0.5 development | `022d528e8aea7395` | `9455fc2c8090aeac` | 75 checks passed |

The two builds produced the same displayed voltages and controller states in the table below. This fixture exercises the draft, native model and virtual firmware directly. The integrated menu and aircraft save flow need separate checks. No physical battery, radio or pilot data was used.

All four runs started the same K5 at 80% charge. They used a flat pad, 1 s disarmed, 120 ms armed at idle, 700 ms at 36% throttle, 1.7 s at 70%, 1.4 s at 95%, 2 s with throttle cut and 1 s disarmed. Values below are terminal voltages and controller states at phase ends.

| Pack | Warning / critical per cell | Disarmed | 70% throttle | 95% throttle | After cut |
| --- | --- | ---: | --- | --- | --- |
| 55 mΩ | 3.50 / 3.30 V | 23.471 V | 21.147 V · clear | 19.100 V · critical | 23.355 V · clear |
| 55 mΩ | 3.75 / 3.40 V | 23.471 V | 21.147 V · warning | 19.100 V · critical | 23.355 V · clear |
| 55 mΩ, controller reopened | 3.75 / 3.40 V | 23.471 V | 21.147 V · warning | 19.100 V · critical | 23.355 V · clear |
| 24 mΩ | 3.75 / 3.40 V | 23.482 V | 22.344 V · warning | 21.165 V · warning | 23.352 V · clear |

The higher warning threshold changed the indication at 70% throttle while all phase-end voltages stayed identical. The raw firmware display contained **LOW BATTERY** and **LAND NOW** with the 55 mΩ pack. Both messages cleared after easing off. The 24 mΩ run never displayed **LAND NOW**. Each native build completed 31,680 ticks with no dropped ticks. A separate font and target check found no overlapping controls at six logical widths between 1,280 and 2,520 pixels.

## Reproduce

From the checkout root in PowerShell, set `$work` to the absolute local work directory used for a [firmware build](Building.md). This creates a new isolated project and controller for each run. The test reads the raw OSD canvas without opening a display, listener or device.

```powershell
@'
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
work = Path(sys.argv[1]).resolve(strict=True)
if work.is_relative_to(Path.cwd()):
    raise SystemExit("Use a local work directory outside the checkout")
root = Path(tempfile.mkdtemp(dir=work, prefix="power-"))
project = root / "project"
for folder in ("bin", ".godot", "aircraft", "catalog"):
    (project / folder).mkdir(parents=True, exist_ok=True)
for name in ("kiln.dll", "bf_flight.dll"):
    shutil.copyfile(work / "sim-bf/bin" / name, project / "bin" / name)
for name in ("aircraft/PowerView.gd", "aircraft/Match.gd", "catalog/Catalog.gd",
             "catalog/PartsData.gd", "kiln.gdextension"):
    shutil.copyfile(Path("game") / name, project / name)
shutil.copyfile("tests/flight/PowerViewCheck.gd", project / "PowerViewCheck.gd")
(project / ".godot/extension_list.cfg").write_text("res://kiln.gdextension\n", encoding="ascii")
(project / "project.godot").write_text(
    'config_version=5\n[application]\nconfig/name="PowerFixture"\n'
    'config/use_custom_user_dir=true\nconfig/custom_user_dir_name="PowerFixture"\n', encoding="ascii")
env = os.environ.copy()
for name in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "HOME", "USERPROFILE"):
    (root / name).mkdir()
    env[name] = str(root / name)
env["KILN_POWER_ROOT"] = str(root / "APPDATA/PowerFixture")
exe = work / "engine/Godot_v4.8-stable_win64_console.exe"
result = subprocess.run([exe, "--headless", "--audio-driver", "Dummy", "--path", project,
    "--log-file", root / "check.log", "--script", "res://PowerViewCheck.gd"],
    cwd=project, env=env, capture_output=True, text=True, encoding="utf8", timeout=90)
print(result.stdout, result.stderr)
if result.returncode or "ERROR:" in result.stdout + result.stderr or "checks, PASS" not in result.stdout:
    raise SystemExit(1)
'@ | python -B - $work
if ($LASTEXITCODE) { throw 'Battery check failed' }
```
