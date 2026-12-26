# Flight tuning in the goggles

With a **virtual Betaflight** aircraft selected, close the Betaflight App link and launch into free flight. Stay disarmed. Hold **mid throttle, yaw left and pitch forward** with roll centered for **0.8 seconds**. On the keyboard hold **Space + Q + W** together. When the menu opens, lower throttle and center the other axes. Keyboard pilots can release all three keys.

Kiln draws this menu over the flight view. It uses your mapped stick positions. The menu is separate from Betaflight's own on-screen menus and only edits the current simulator aircraft. To preserve a baseline, duplicate the aircraft in the workbench before launching.

| Action | Mapped stick | Keyboard |
| --- | --- | --- |
| Move through rows or scroll the review | Pitch forward or back | W or S |
| Open a row | Roll right | D |
| Choose roll, pitch or yaw on the **Axis** row | Roll left or right | A or D |
| Adjust a number | Roll left or right, hold to repeat | A or D, hold to repeat |
| Go back | Yaw left | Q |
| Confirm the action on the review screen | Hold yaw right for 0.65 s | Hold E for 0.65 s |

Move one axis at a time and return through center between taps. Keep throttle low. When a page changes, hold the controls centered and low for 0.2 seconds. The highlight marks the selected row. A short bar marks a changed value.

**To save**, go back to **Flight tuning**, choose **Review and save** and check the old and new values. Scroll down for changes beyond the first six. Hold yaw right or **E** until the bar fills. To keep editing, use yaw left or **Q** instead.

**To cancel**, select **Discard and close** and confirm. With no changes, **Close** exits immediately. After either exit, leave the arm switch off and hold low throttle with the other axes centered for 0.2 seconds. Wait for the normal arm prompt and use a fresh arm action.

## What changes

- **Rates** edits the active rate profile. Actual displays center sensitivity and maximum rate in degrees per second, in steps of 10. Betaflight displays RC rate and Super rate in hundredths. Both show expo as a percentage. Other rate families need the App.
- **PID gains** edits the current PID profile's P, I, D and feedforward terms. Raising base D can clear a lower D Max. Check both in the App after saving. See [PID gains](Gain-Editor.md).
- **Cell voltage** edits the warning and critical thresholds in steps of 0.01 V per cell. These apply across profiles on this aircraft. The warning must stay at or above critical. The controller checks critical against its stored maximum at save time.

Only changed values generate [supported CLI commands](Import.md). The menu never changes the active profile numbers. If a save cannot be verified, check the aircraft's **Controller** page before editing again.

## Interlocks

The host passes the [menu](../game/aircraft/StickMenu.gd) mapped roll, pitch, yaw and throttle before forwarding flight input. Capture starts on the first matching sample. Throughout capture, including the final release sample, the host resets the arm gate and withholds the gesture from the virtual controller. This avoids passing a menu gesture through to the native stick handlers.

An arm request, focus loss, loss of input, changed input source, active App link or changed profile cancels the draft. A disconnection cannot complete a confirmation or count toward the neutral hold. The save request is valid for one synchronous host response. The host checks the controller's reply against the draft before acknowledging it.

## Reproduce the checks

Run the following from the checkout in PowerShell. Set `$work` to the absolute local work folder containing the [Godot console and simulator build](Building.md). The script stages a small project and fresh profile under that folder. Set `native = False` to run just the synthetic and font checks without the simulator DLLs.

```powershell
@'
from pathlib import Path
import os, shutil, subprocess, sys, tempfile
native = True
work = Path(sys.argv[1]).resolve(strict=True)
if work.is_relative_to(Path.cwd()):
    raise SystemExit("Use a local work folder outside the checkout")
scratch = work / "goggles"
scratch.mkdir(exist_ok=True)
root = Path(tempfile.mkdtemp(dir=scratch, prefix="stick-menu-"))
project = root / "project"
for folder in ["aircraft", "fonts", "bin", ".godot"]:
    (project / folder).mkdir(parents=True)
for name in ["aircraft/StickMenu.gd", "fonts/Barlow-Medium.ttf", "fonts/Barlow-SemiBold.ttf",
             "fonts/IBMPlexMono-Medium.ttf"]:
    shutil.copyfile(Path("game") / name, project / name)
shutil.copyfile("tests/flight/StickMenuCheck.gd", project / "StickMenuCheck.gd")
if native:
    for name in ["kiln.dll", "bf_flight.dll"]:
        shutil.copyfile(work / "sim-bf/bin" / name, project / "bin" / name)
    shutil.copyfile("game/kiln.gdextension", project / "kiln.gdextension")
    (project / ".godot/extension_list.cfg").write_text("res://kiln.gdextension\n", encoding="ascii")
(project / "project.godot").write_text(
    'config_version=5\n[application]\nconfig/name="StickMenuFixture"\n'
    'config/use_custom_user_dir=true\nconfig/custom_user_dir_name="StickMenuFixture"\n', encoding="ascii")
env = os.environ.copy()
for key in ["APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "USERPROFILE", "HOME"]:
    (root / key).mkdir()
    env[key] = str(root / key)
env["KILN_STICK_ROOT"] = str(root / "APPDATA/StickMenuFixture")
args = [work / "engine/Godot_v4.8-stable_win64_console.exe", "--headless", "--audio-driver", "Dummy",
        "--path", project, "--log-file", root / "menu.log", "--script", "res://StickMenuCheck.gd"]
if native:
    args.extend(["--", "--native"])
test = subprocess.run(args, env=env, cwd=project, capture_output=True, text=True, encoding="utf8", timeout=60)
print(test.stdout, test.stderr)
if test.returncode or "ERROR:" in test.stdout+test.stderr or "checks, PASS" not in test.stdout:
    raise SystemExit(1)
'@ | python -B - $work
if ($LASTEXITCODE) { throw 'Stick menu checks failed' }
```

On 26 December 2026 UTC, the [headless test](../tests/flight/StickMenuCheck.gd) passed 464 synthetic checks and 518 checks with the virtual controller enabled. The project fonts were measured in 56 panel layouts.

The native pass used host SHA-256 prefix `dc6c0eda6d54c1b9` and firmware `20db87cb98a01b54`. It reopened the saved controller, checked all 23 fields in an alternate profile and verified the original rate and PID values. A second attempt to use an existing fixture left its files unchanged. Synthetic keyboard samples confirmed that the native arm gate needed a fresh center hold and a new key edge after leaving the menu. No flight ticks ran. Full flight integration and rendered legibility need separate checks.
