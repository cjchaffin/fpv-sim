# Free flight on the launch pad

**0.7 integration check · 26 December 2026 UTC.** [PadCheck.gd](../tests/flight/PadCheck.gd) passed 463 checks in a private Windows import using Godot 4.8 headless. All 27 launch locations supported each of the four test aircraft. Both controllers armed and lifted off after a one-minute wait. Repeating the minute run in a fresh profile reproduced all eight battery readings and climb heights. This covers the integrated host and game scripts before export. It does not measure real aircraft, radio hardware, rendering or frame times.

**0.8 integration check · 26 December 2026 UTC.** With Estuary included, the expanded import for 0.8.0 A passed 512 checks with 124 launches across 31 pads and 14 restarted lines. The same eight one-minute takeoff tests passed. The subsequent B export changed only the weather shader at source. See the [connected flight review](Connected-World.md) for that package’s results.

**0.8.1 integration check · 26 December 2026 UTC.** The expanded Windows export passed 548 checks. Four builds held on each of 35 launch pads, including all eight Estuary starts. The eight minute-long takeoff trials and 15 delayed guide restarts passed with the revised stock Acro controller. See the [harbour review](Outer-Harbour.md).

**0.8.2 B · 26 December 2026 UTC.** The expanded Windows export passed 588 checks. The four aircraft covered all 39 starts, including Airfield, Terminus, Gardens and Highland. The minute-long takeoff trials and all 17 delayed guide restarts passed. The test used the headless import with Independent Acro and virtual Betaflight in succession. See [Longshore](Sound.md) for the separate flight results.

## What happens before takeoff

On the Northbank apron, [Main.gd](../game/Main.gd) rebuilt a synthetic aircraft and started free flight. From 2 s through 60 s, the reported position and attitude matched the settled pose at every 10 ms reading. Linear velocity, body rates and motor output stayed at zero. The simulation clock and battery model continued. The test then pressed F, waited 100 ms, held Space for 400 ms and measured height gained since the end of the wait.

| Aircraft | Mass | Used at 60 s | Virtual Betaflight rise | Kiln Acro rise |
| --- | ---: | ---: | ---: | ---: |
| Stock K5 | 670 g | 5.295 mAh | 0.674 m | 0.624 m |
| Loaded Light X 215, 5.1 in | 863 g | 5.527 mAh | 0.533 m | 0.509 m |
| Loaded Light X 215, 4S, 5.0 in | 818.7 g | 8.292 mAh | 0.360 m | 0.341 m |
| Loaded Braced X 235, 4S, 5.2 in | 890.6 g | 8.292 mAh | 0.308 m | 0.296 m |

These are synthetic keyboard commands through the game input path. Each flight had to gain over 0.1 m without a recorded crash or dropped step. After disarm, touchdown used ordinary contact physics. Only another explicit pad reset could start a new hold. See [the native tests](Pad-Rest.md) for initial settling distances.

## Cases that distinguish a hold from a freeze

- [World.gd](../game/site/World.gd) loaded five seed 198604 sites and checked 334 geometry probes. The 108 separate pad checks used Kiln Acro and the authored position and heading. The test compared 1.5 s and 2 s, allowing less than 3.5 mm horizontal travel from spawn. A central obstruction at 6.4 mm and a ceiling at 1.6026 m each blocked the 1.45 m lift sweep in a synthetic scene.
- All three nonzero wind presets kept both controllers out of the hold. On synthetic surfaces, ordinary reset and pad reset produced identical samples every 100 ms over 2 s with steady wind alone, gusts alone, a 0.1% slope, a 1 m drop or a 6 cm wide support. Flat still air agreed through the first 400 ms and diverged after settling. Rejecting a candidate site preserved the hold. Installing a replacement cleared it. Removing the floor caused downward motion on the next 1 ms step.
- [FlightDemo.gd](../game/FlightDemo.gd) started each of the eleven stock lines in the temporary Acro controller. A deliberate 1.5 s disarmed wait checked for an accidental hold. Each replay then restarted, completed without recorded impacts or lost steps and restored the loaded aircraft. In a separate fixture, forcing ordinary resets for free flight and pad resets for delayed replays triggered exactly 127 failures across 108 pad and aircraft combinations, eight waits and eleven replays.

## Independent replay comparison

A separate host trace sampled all eleven tapes at 1 ms intervals in [route order](../tests/flight/contacts.py). All 204,450 samples across 36 common telemetry fields matched the [0.4.4 C and 0.5.0 B comparison](Controller-Flights.md). The combined binary64 stream had SHA-256 `4bccb6ea9588ac61c5be2ba79b1c9c346bea071ce8e82e7523c93ba34c1fb66c`. Each line armed at 306 ms. Repeating with varying 1–99 ms updates matched all 10,069 corresponding endpoints. The standalone pad check below exercises the replay player and does not generate that trace.

The tested SHA-256 prefixes were `26898d97a942491a` for the host, `6d6a2959312e55c3` for virtual firmware, `305107cad6e69bf7` for Main and `0673ad3081499119` for World. Site prefixes in Northbank, Tideway, Mesa, Meridian and Violet order were `aae8b497e3236587`, `264a84c49123299f`, `e56630ff43a40856`, `eaa184a17b2aafb3` and `81529d97fc9a181b`.

## Repeat on a Windows import

Use an isolated, already imported game with the matching virtual DLLs, scripts, fonts, imported resources and all six site files. Keep the test outside the checkout and use a fresh local directory for every run. The fixture keeps Main outside the scene tree, stubs the display and audio, sets the page directly and supplies synthetic key events. It requires a headless engine and an empty `KilnPadQA` profile beneath the test process’s AppData. With an occupied synthetic profile or an intentionally mismatched profile path the fixture exited with code 2, leaving the test files unchanged. Keep real pilot storage and physical devices out of the test.

Save the following as `review.py` in local scratch. Run `python -B review.py <Godot-console.exe> <import-directory> <PadCheck.gd> <new-run-directory> minute` using the script under `tests/flight`. Omit `minute` for three-second waits. Look for `PAD_CHECK PASS`, zero errors, 156 starts and 17 lines on 0.8.2. The earlier 0.8.1 check covers 140 starts and 15 lines.

```python
import os, shutil, subprocess, sys
from pathlib import Path

engine, source, test, run = (Path(p).resolve() for p in sys.argv[1:5])
if source == run or source in run.parents:
    raise ValueError("Choose a new directory outside the imported game")
run.mkdir()
copy = run / "game"
shutil.copytree(source, copy, ignore=shutil.ignore_patterns("editor", "logs"))
shutil.copyfile(test, copy / "PadCheck.gd")
(copy / "project.godot").write_text(
    'config_version=5\n[application]\nconfig/name="KilnPadQA"\n'
    'config/use_custom_user_dir=true\nconfig/custom_user_dir_name="KilnPadQA"\n',
    encoding="ascii")
(copy / ".godot" / "extension_list.cfg").write_text("res://kiln.gdextension\n", encoding="ascii")
env = os.environ.copy()
for key in ("APPDATA", "LOCALAPPDATA", "USERPROFILE", "HOME", "TEMP", "TMP"):
    (run / key).mkdir()
    env[key] = str(run / key)
env["KILN_PAD_ROOT"] = str(run / "APPDATA" / "KilnPadQA")
for key in ("SDL_JOYSTICK_HIDAPI", "SDL_JOYSTICK_WGI", "SDL_JOYSTICK_RAWINPUT",
            "SDL_DIRECTINPUT_ENABLED", "SDL_XINPUT_ENABLED"):
    env[key] = "0"
cmd = [engine, "--headless", "--audio-driver", "Dummy", "--path", copy, "--log-file",
       run / "check.log", "--quit-after", "2", "--script", "res://PadCheck.gd", "--", *sys.argv[5:]]
result = subprocess.run(cmd, env=env, cwd=copy, capture_output=True, timeout=180)
log = (result.stdout + result.stderr).decode("utf8", errors="replace")
print(log)
if result.returncode or "PAD_CHECK PASS" not in log or "ERROR" in log or "FAIL" in log:
    sys.exit(1)
```
