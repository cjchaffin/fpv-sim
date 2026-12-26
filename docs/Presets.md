# Virtual Betaflight rate presets

Choose **Controller → Import settings** with Betaflight active and the App link closed. Check the displayed **PROFILE** number, then choose **Preview** beside a preset. These are original Kiln simulator starting points.

- **Cinematic** keeps small corrections gentle and slows full-stick pans.
- **Freestyle** gives the fastest full-stick rolls and flips while keeping the center softer than Race.
- **Race** gives the quickest response around center with less expo and a lower full-stick roll rate than Freestyle.

| Preset | Axis | Center sensitivity (°/s) | Maximum (°/s) | Expo |
| --- | --- | ---: | ---: | ---: |
| Cinematic | Roll and pitch | 80 | 380 | 38% |
| | Yaw | 60 | 280 | 32% |
| Freestyle | Roll and pitch | 140 | 820 | 30% |
| | Yaw | 120 | 580 | 24% |
| Race | Roll and pitch | 220 | 680 | 8% |
| | Yaw | 170 | 520 | 8% |

Center sensitivity sets the slope near neutral. The maximum sets the full-stick request. Expo shapes the response in between. An amber asterisk means a saved axis limit will reduce the requested maximum. The roll and pitch column shares one mark if either axis is limited. Read the separate limits below the list.

## Applying a preset

The [preset library](../game/aircraft/Presets.gd) uses the same [preview and copy workflow](Import.md) as a CLI file. Expect **11 to apply** with no translations or skips. The first command selects the active rate profile. The menu numbers 01–04 correspond to CLI indices 0–3. The second command selects Actual Rates. Nine more commands set center sensitivity, maximum and expo on all three axes. In the preview, center and maximum use tens of degrees per second. For example, `set roll_srate = 82` means 820°/s.

Choose **Discard preview** to leave the tune alone, or **Apply to copy** to create an independent aircraft. Check **Rates** on the new copy. The preset keeps the other rate profiles, axis limits, PID settings, battery warnings and OSD layout. Kiln Acro has separate settings.

To compare presets, select the same original aircraft before each preview, then fly the same maneuver with each duplicate. Try a small correction before a full roll. The requested rates describe what the virtual controller asks for. Aircraft dynamics and the saved tune affect the actual motion.

## Measured simulator response

The [headless check](../tests/flight/PresetsCheck.gd) used the 0.5 development host (`dc6c0eda6d54c1b9`) and virtual Betaflight (`20db87cb98a01b54`, both SHA-256 prefixes). A synthetic K5 began on PID profile 02 and rate profile 03 with Betaflight rates, roll P set to 42 and a 450°/s yaw limit. Each preset went to a separate copy. Each roll or yaw step started from a fresh reset at 40 m, with 600 ms disarmed, 120 ms armed at zero throttle, then 150 ms at 34% throttle and the specified stick position.

| Preset | 25% roll request | 25% roll response | Full roll request | Full yaw request |
| --- | ---: | ---: | ---: | ---: |
| Cinematic | 31.65°/s | 15.87°/s | 380°/s | 280°/s |
| Freestyle | 64.80°/s | 48.71°/s | 820°/s | 450°/s |
| Race | 81.46°/s | 65.33°/s | 680°/s | 450°/s |

The saved yaw limit capped both Freestyle and Race. All 280 checks passed, including command acceptance, saved field readback after reopening the copies, separation at quarter stick and unchanged source controller files. These measurements cover this synthetic setup only. Pilots still need to judge feel.

## Reproduce the check

From the repository root in Windows PowerShell, set `$work` to the local directory used for the [firmware build](Building.md). The command creates a fresh headless test project and synthetic home under that directory. It uses the built libraries and the current source files. It opens no listener and reads no pilot profile.

```powershell
@'
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
work = Path(sys.argv[1]).resolve(strict=True)
if work.is_relative_to(Path.cwd()) or work.drive.startswith("\\\\"):
    raise SystemExit("Use a local work directory outside the checkout")
root = Path(tempfile.mkdtemp(dir=work, prefix="presets-"))
project = root / "project"
for folder in ("bin", ".godot", "aircraft", "catalog"):
    (project / folder).mkdir(parents=True, exist_ok=True)
for name in ("kiln.dll", "bf_flight.dll"):
    shutil.copyfile(work / "sim-bf/bin" / name, project / "bin" / name)
for name in ("aircraft/Presets.gd", "aircraft/Match.gd", "Profiles.gd", "catalog/Catalog.gd",
             "catalog/PartsData.gd", "kiln.gdextension"):
    shutil.copyfile(Path("game") / name, project / name)
shutil.copyfile("tests/flight/PresetsCheck.gd", project / "PresetsCheck.gd")
(project / ".godot/extension_list.cfg").write_text("res://kiln.gdextension\n", encoding="ascii")
(project / "project.godot").write_text(
    'config_version=5\n[application]\nconfig/name="PresetFixture"\n'
    'config/use_custom_user_dir=true\nconfig/custom_user_dir_name="PresetFixture"\n', encoding="ascii")
env = {k:v for k,v in os.environ.items() if not k.upper().startswith(("KILN_", "GODOT_"))}
for name in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "HOME", "USERPROFILE"):
    (root / name).mkdir()
    env[name] = str(root / name)
env["KILN_PRESET_ROOT"] = str(root / "APPDATA/PresetFixture")
exe = work / "engine/Godot_v4.8-stable_win64_console.exe"
result = subprocess.run([exe, "--headless", "--quit-after", "4", "--audio-driver", "Dummy", "--path", project,
    "--log-file", root / "check.log", "--script", "res://PresetsCheck.gd"],
    cwd=project, env=env, capture_output=True, text=True, encoding="utf8", timeout=90)
print(result.stdout, result.stderr)
if result.returncode or "ERROR:" in result.stdout + result.stderr or "checks, PASS" not in result.stdout:
    raise SystemExit(1)
'@ | python -B - $work
if ($LASTEXITCODE) { throw 'Preset check failed' }
```
