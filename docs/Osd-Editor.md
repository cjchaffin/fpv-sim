# Arrange the virtual Betaflight display

Open the aircraft's **Flight Controller** screen with the App link closed. On the **OSD** page, select **Pack voltage** or **Warnings**. Click an empty cell to place the selected item, drag either outline, or use the Column and Row arrows to move one cell at a time. Dragging keeps the cell you grabbed under the pointer.

The teal outline shows the space for voltage. Amber marks the warning area even when no warning is active. A message appears if the two areas overlap. Select either item in the side panel to separate them. Check the other firmware labels by eye. The editor only detects overlap between these two items.

- **On** and **Off** control visibility in OSD profile 1. Moving a hidden item turns it on. Changing position moves the item's shared anchor across OSD profiles. The visibility flags for profiles 2 and 3 stay intact.
- **Revert selected item** cancels one item's changes. **Revert** cancels the whole draft.
- **Save settings** applies the draft to the active virtual controller. Until then, the dimmed live display still shows the controller's saved positions. Pack voltage comes from live telemetry. The grid alone appears while a matching video frame is unavailable.

The Betaflight App can select a different OSD profile. If a visible item is missing in flight, check the active profile and the pilot's OSD setting. Warning text also depends on what the firmware is reporting. See [the virtual link guide](Virtual-Controller.md) for App edits.

## Placement and storage

Columns and rows on screen start at 1. New placements leave one cell of clearance at the right edge after six voltage cells or twelve warning cells. The warning outline is a placement guide. Unusually long messages can extend past it.

| Video mode | Grid | Last voltage column | Last warning column | Last row |
| --- | --- | --- | --- | --- |
| HD | 53 × 20 | 47 | 41 | 20 |
| PAL | 30 × 16 | 24 | 18 | 16 |

The HD grid leaves 3% at each side and 3.5% above and below. The PAL grid starts 9/720 of the frame width to the right. Its cell spacing stays fixed and its clickable area ends at the picture edge.

The [controller adapter](../firmware/bf_flight.cpp) keeps the active layout in the controller image and swaps the full layout banks on a video mode change. Each aircraft has independent HD and PAL placements. Both modes share the same tune. The editor takes a fresh snapshot from the open controller. An untouched [imported position](Import.md#osd-positions) keeps its original value even at the edge.

The [editor](../game/aircraft/OsdEditor.gd) emits only the changed `osd_vbat_pos` and `osd_warnings_pos` words. The [packed coordinates](https://github.com/AJ92/betaflight/blob/7bd98d801061575fa24cdb1fb1e468a0294eceda/src/main/osd/osd.h#L56-L83) use zero-based X and Y, with the sixth X bit at bit 10. The profile and type bits survive movement. The optional `sanitize` and `script_for` helpers support a bounded, explicitly tagged layout for the same video mode. Normal mode changes use the controller's own banks.

## Isolated check

From the checkout root, set `$work` to a local scratch directory outside the checkout containing the [Godot 4.8 engine](Building.md) under `engine`. This PowerShell example stages a fresh, headless, script-only project. It uses the project fonts, synthetic controller words and a simulated drawing surface. It checks layout and input behavior without starting a game, native controller, GPU session or network listener.

```powershell
@'
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
work = Path(sys.argv[1]).resolve(strict=True)
if work.is_relative_to(Path.cwd()):
    raise SystemExit("Use local scratch outside the checkout")
root = Path(tempfile.mkdtemp(dir=work, prefix="osd-check-"))
for folder in ("aircraft", "fonts", "engine"):
    (root / folder).mkdir()
for name in ("aircraft/OsdEditor.gd", "fonts/Barlow-Medium.ttf",
             "fonts/Barlow-SemiBold.ttf", "fonts/IBMPlexMono-Medium.ttf"):
    shutil.copyfile(Path("game") / name, root / name)
shutil.copyfile("tests/flight/OsdEditorCheck.gd", root / "OsdEditorCheck.gd")
(root / "project.godot").write_text('config_version=5\n[application]\nconfig/name="KilnOSDFixture"\n', encoding="ascii")
env = os.environ.copy()
for key in ("APPDATA", "LOCALAPPDATA", "HOME", "USERPROFILE", "TEMP", "TMP"):
    (root / key).mkdir()
    env[key] = str(root / key)
for suffix in ("", "_console"):
    exe = Path("engine") / ("Godot_v4.8-stable_win64" + suffix + ".exe")
    shutil.copyfile(work / exe, root / exe)
result = subprocess.run([root / exe, "--headless", "--audio-driver", "Dummy", "--path", root,
    "--log-file", root / "osd.log", "--script", "res://OsdEditorCheck.gd"], env=env,
    cwd=root, capture_output=True, text=True, encoding="utf8", timeout=30)
print(result.stdout, result.stderr)
if result.returncode or "failed=0" not in result.stdout or "ERROR:" in result.stderr:
    raise SystemExit(1)
'@ | python -B - "$work"
```

The [fixture](../tests/flight/OsdEditorCheck.gd) checks both grids across five panel widths from 859 to 1,939 logical pixels, all 32 combinations of the five profile and type bits, drag offsets, visibility, overlap, readback and malformed inputs. The separate [firmware proof](Firmware-Proof.md) covers native rendering and layout persistence.
