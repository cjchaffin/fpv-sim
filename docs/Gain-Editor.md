# PID gains for a virtual aircraft

In the workbench, duplicate an aircraft to keep its original tune. Select the copy, open **Controller → PID gains** and check the profile number. This panel edits the selected aircraft’s active virtual Betaflight PID profile. Close the App link before editing. Kiln Acro uses separate controls.

The **Rates** tab sets how fast you ask the quad to rotate. The **PID gains** tab changes how the flight controller responds to that request. Each row controls one axis. Click the arrows to adjust a value. **Step size** switches between one and ten units per click. A short amber line marks each edited gain. **Revert** discards the draft. **Save settings** writes the changed values.

| Column | What it affects | Betaflight integer range |
| --- | --- | ---: |
| P | Response to the current rate error | 0–250 |
| I | Correction of accumulated error | 0–250 |
| D | Damping of changes in measured rate | 0–250 |
| F | Feedforward from stick movement | 0–1,000 |

**Check D Max when increasing D.** Betaflight can clear a D Max below the new base D. The panel highlights a reminder when a base D increases. D Max is outside the [supported setting list](Import.md). Inspect it in the [virtual Betaflight App](Virtual-Controller.md) after saving.

These ranges describe accepted simulator inputs. They do not establish suitable gains for an aircraft. The [editor](../game/aircraft/GainEditor.gd) rejects incomplete, invalid and offline snapshots. It creates only the changed P, I, D and F commands, leaving both profile selectors alone.

## Controlled comparison

On 26 December 2026, the [native check](../tests/flight/GainEditorCheck.gd) exercised the 0.5 gain editor and virtual Betaflight 2025.12.0 beta on three native builds. The stock K5 launched from a flat pad at 34% throttle, then received 50% roll input for 120 ms. The second flight changed only roll P from 45 to 25.

At the largest difference, 29 ms into the roll, both runs requested 177.187°/s. The first quad rolled at 248.610°/s and the second at 210.804°/s. All paired setpoints agreed within 0.000001°/s. There were no dropped ticks. The modified response repeated exactly after closing and reopening the controller. This one maneuver demonstrates that a saved gain affects the simulated response. It does not identify a preferred tune or validate physical flight behavior.

The test also saved and read back the lower and upper limits for all 12 fields in a separate PID profile without arming it. Switching back preserved the first profile. Each run used a fresh synthetic controller directory. The SHA-256 prefixes identify the native libraries loaded by the test.

| Native build | Kiln host | Virtual firmware | Result |
| --- | --- | --- | --- |
| 0.4.3 D | `1865781f06bcd5b5` | `20db87cb98a01b54` | 561 checks passed |
| 0.4.4-night | `dc6c0eda6d54c1b9` | `20db87cb98a01b54` | 561 checks passed |
| 0.5 development | `022d528e8aea7395` | `9455fc2c8090aeac` | 561 checks passed |

The 0.5 development build reproduced the same 37.806°/s peak difference at 29 ms. This fixture runs the draft and native controller directly. It leaves the integrated menu and aircraft save flow to separate checks. An attempted run on a used fixture exited before changing its controller image.

A separate headless layout check used the project fonts at five logical widths from 1,440 to 2,520 pixels. All 25 control targets were distinct. The unavailable panel had no targets.

## Reproduce the native check

From the repository root in PowerShell, set `$work` to the absolute local work directory used for a [firmware build](Building.md). This runs a headless script in a new scratch folder with the built host and controller. It never opens a network listener or scans for devices. The script refuses to reuse a controller directory.

```powershell
@'
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
work = Path(sys.argv[1]).resolve(strict=True)
if work.is_relative_to(Path.cwd()):
    raise SystemExit("Use a local work directory outside the checkout")
root = Path(tempfile.mkdtemp(dir=work, prefix="gains-"))
project = root / "project"
for folder in ("bin", ".godot", "aircraft", "catalog"):
    (project / folder).mkdir(parents=True, exist_ok=True)
for name in ("kiln.dll", "bf_flight.dll"):
    shutil.copyfile(work / "sim-bf/bin" / name, project / "bin" / name)
for name in ("aircraft/GainEditor.gd", "catalog/Catalog.gd", "catalog/PartsData.gd", "kiln.gdextension"):
    shutil.copyfile(Path("game") / name, project / name)
shutil.copyfile("tests/flight/GainEditorCheck.gd", project / "GainEditorCheck.gd")
(project / ".godot/extension_list.cfg").write_text("res://kiln.gdextension\n", encoding="ascii")
(project / "project.godot").write_text(
    'config_version=5\n[application]\nconfig/name="GainFixture"\n'
    'config/use_custom_user_dir=true\nconfig/custom_user_dir_name="GainFixture"\n', encoding="ascii")
env = os.environ.copy()
for name in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "HOME", "USERPROFILE"):
    (root / name).mkdir()
    env[name] = str(root / name)
env["KILN_GAIN_ROOT"] = str(root / "APPDATA/GainFixture")
exe = work / "engine/Godot_v4.8-stable_win64_console.exe"
result = subprocess.run([exe, "--headless", "--audio-driver", "Dummy", "--path", project,
    "--log-file", root / "check.log", "--script", "res://GainEditorCheck.gd"],
    cwd=project, env=env, capture_output=True, text=True, encoding="utf8", timeout=90)
print(result.stdout, result.stderr)
if result.returncode or "ERROR:" in result.stdout + result.stderr or "checks, PASS" not in result.stdout:
    raise SystemExit(1)
'@ | python -B - $work
if ($LASTEXITCODE) { throw 'PID check failed' }
```
