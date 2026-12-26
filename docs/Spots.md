# Practice spots

A practice spot is a level, disarmed launch beneath a chosen moment in a paused flight or recording. The simulator keeps the map, position and heading. It discards roll, pitch, velocity, arm state and controller history. Returning starts a fresh attempt.

Choose a broad surface away from walls. A rooftop can work. A railing, a narrow gap in a bridge or a steep bank can fail even when the centre of the view looks clear. Move to a different position or recording time and try again.

The 4 km harbour keeps all eight previous Estuary starts and adds Airfield, Terminus, Gardens and Highland. Mark a launch anywhere the full support grid fits on clear, level ground. On Estuary the grid must stay inside ±2,000 m on both axes. The [flight reset boundary](../game/site/World.gd) at ±2,005 m leaves another 5 m for recovery.

**Estuary's water is off limits for practice launches.** The simulator treats water as solid and the host reports no material labels. On Estuary, marking or opening a spot rejects surfaces within 2 cm of Y = −2.40 m, including both endpoints. This height rule also excludes any other surface in that band. The quays at Y = 0 remain usable. An older water spot stays on disk until deleted.

The [spot bank](../game/practice/Spots.gd) holds 24 numbered starts. Saving picks an unused slot. Returning checks the current map again. A removed roof, moved deck or new obstacle can make an old spot unavailable. The saved record stays in place until the pilot confirms deletion.

## Host integration

Keep a bank in the host and mirror the hangar's write permission in `spots.writable`. Construct it with `Spots.new(saves.allow_write)` after loading the profile. The API accepts a site number or its exact packaged key. The numeric codes are fixed in order from 0 through 5 for Northbank, Tideway, Mesa, Meridian, Violet and Estuary.

| Call | Result |
| --- | --- |
| `spots.project(core, location, state)` | A preview with `location`, `key`, `p` and `yaw` or an empty dictionary. This call never writes. |
| `spots.save(core, location, state)` | Repeats the projection and saves a new slot. Returns 1–24 or −1. |
| `spots.list_spots()` | Rows with `slot`, `available`, `deletable`, `recovered` and `status`. Readable records include the preview fields. |
| `spots.open(slot, core, current_location)` | A fresh launch after checking the map and current collision geometry. An empty dictionary means the launch is unavailable. |
| `Spots.launch_position(spot, spec.cg)` | World-space centre of mass for the validated origin and current aircraft. Reject a non-finite result. |
| `spots.erase(slot, true)` | Deletes only that spot after the caller obtains confirmation for its slot. |

Read `spots.error` on failure. A read-only profile can preview and open a valid spot. The bank never opens a physical device, changes the active map, resets the aircraft or arms a controller.

Use `state.p` and `state.q` from the same tick. A recording supplies these through `sample(ms)`. Check its location against the loaded scene before projecting. To mark the delayed pose instead, pass a dictionary with `p` and `q` taken together from `camera_p` and `camera_q`. The flight heading increases clockwise from north (negative Z). It is stored in radians. At a vertical dive the projected right axis supplies the heading.

A listing only validates stored fields. Use the row's site code to load its scene, then call `open` on that scene before every launch. The [native host](../src/Kiln.cpp) exposes two collision trees. By default `project`, `save` and `open` use `core.sweep` on the installed map. A final argument of `true` selects `core.probe_site` for the interval after baking a pending map and before `finish_site`. Never launch from a discarded pending tree. The caller is responsible for pairing a site's actual geometry with its key.

```gdscript
func practice_reset(slot: int) -> bool:
    var spot = spots.open(slot, core, location)
    if spot.is_empty():
        return false
    var position = Spots.launch_position(spot, spec.cg)
    if not position.is_finite():
        return false
    core.reset_pad(position, spot.yaw)
    return true
```

For free flight, use this call inside the normal [host reset sequence](../game/Main.gd). The [pad rest check](../src/flight/PadRest.hpp) can hold the aircraft after it settles on flat support. It does not guarantee a stationary pose on every supported slope or with a custom centre of mass. Keep the existing controller checks, mode reset, audio and video history reset, cleared stick and arm requests, fresh telemetry and low-throttle rearm procedure. Never launch directly from a list row. Never substitute a stock pad or a lower floor when revalidation fails.

## What the geometry check covers

1. Require a finite position and a near-unit quaternion. Use the current horizontal limits of ±255 m on the five smaller locations and ±2,000 m on Estuary. Leave 29 cm for the rotated support grid. The vertical range runs from −4 to 183 m.
2. Cast down at the selected X and Z. Take the first hit. Check a 40 cm square with 25 rays and check each motor centre for 212, 215, 225, 235 and 242 mm wheelbases. The fitted slope must stay within about 1.5° and each sample within 1.5 mm of that plane.
3. Place the launch origin 72 mm above the centre hit. Sweep the [body and propeller envelopes](../src/world/Collision.hpp) at the selected heading, including a 73 mm body radius and 5.2 inch propellers. Check at least 1.45 m of lift and the full descent path to the selected point. A wider 20 cm radius sweep rejects sidewalls and overhanging lips. Missing or invalid collision results fail the check.
4. Repeat the checks when the spot opens. A surface height change over 2 mm rejects the saved start. For a valid spot, rotate the aircraft's body-space centre of mass into the reset position so the body and props occupy the tested envelopes.

These are sampled support and collision tests for a level launch. They cannot guarantee clearance for subsequent maneuvers or an arbitrarily small gap between support rays. Airborne re-entry is separate work.

## Storage

`user://practice-spots-v1/spot-01` through `spot-24` each hold a 72-byte numeric record. It contains format and version fields, the site code, three position coordinates, heading and a SHA-256 checksum for accidental corruption. No name, timestamp, radio data, recording path or profile identifier is written.

The larger harbour preserves Estuary's site code 5 and the original KSP1 format. Older launches are read in place. Returning checks the present geometry before accepting them. No migration or automatic cleanup is needed.

Saving writes and verifies `pending.ksp` before renaming it to `launch.ksp`. A complete staged record can be read as **recovered** without changing any file. Incomplete or damaged slots remain occupied. Unknown slot contents and linked paths are protected. No automatic overwrite or deletion occurs.

## Reproduce the headless checks

From the checkout root in PowerShell, set `$work` to a local scratch root with the [Godot 4.8 engine](Building.md). Set `$native` to the expanded 0.8.2 project containing the native libraries and the five smaller sites. Point `$estuary` to the generated 4 km `Estuary.site` file. The following recipe creates an isolated temporary project with six collision files, two native binaries and the [aircraft catalogue](../game/catalog/Catalog.gd). The [fixture](../tests/practice/SpotsCheck.gd) refuses an existing spot bank. Its virtual Betaflight checks use the in-memory `:demo:` instance. No arm requests, service connections, profiles, radio scans or rendering are needed.

```powershell
@'
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
work, native, estuary = (Path(value).resolve(strict=True) for value in sys.argv[1:])
if work.is_relative_to(Path.cwd()):
    raise SystemExit("Use local scratch outside the checkout")
root = Path(tempfile.mkdtemp(dir=work, prefix="spots-check-"))
project = root / "project"
for name in ("practice", "catalog", ".godot", "bin"):
    (project / name).mkdir(parents=True)
(root / "engine").mkdir()
for name in ("Catalog.gd", "PartsData.gd"):
    shutil.copyfile("game/catalog/" + name, project / "catalog" / name)
shutil.copyfile("game/practice/Spots.gd", project / "practice/Spots.gd")
shutil.copyfile("tests/practice/SpotsCheck.gd", project / "SpotsCheck.gd")
for name in ("kiln.gdextension", "bin/kiln.dll", "bin/bf_flight.dll",
             "Northbank.site", "Tideway.site", "Mesa.site", "Meridian.site", "Violet.site"):
    shutil.copyfile(native / name, project / name)
shutil.copyfile(estuary, project / "Estuary.site")
(project / ".godot/extension_list.cfg").write_text("res://kiln.gdextension\n", encoding="ascii")
(project / "project.godot").write_text(
    'config_version=5\n[application]\nconfig/name="KilnSpotFixture"\n'
    'config/use_custom_user_dir=true\nconfig/custom_user_dir_name="KilnSpotFixture"\n', encoding="ascii")
env = os.environ.copy()
for key in ("APPDATA", "LOCALAPPDATA", "HOME", "USERPROFILE", "TEMP", "TMP"):
    (root / key).mkdir()
    env[key] = str(root / key)
env["KILN_SPOTS_ROOT"] = str(Path(env["APPDATA"]) / "KilnSpotFixture")
for suffix in ("", "_console"):
    exe = Path("engine") / ("Godot_v4.8-stable_win64" + suffix + ".exe")
    shutil.copyfile(work / exe, root / exe)
r = subprocess.run([root / exe, "--headless", "--audio-driver", "Dummy", "--path", project,
    "--log-file", root / "checks.log", "--script", "res://SpotsCheck.gd"],
    env=env, cwd=project, capture_output=True, text=True, encoding="utf8", timeout=90)
print(r.stdout, r.stderr)
if r.returncode or "stock pads=39" not in r.stdout or "failed=0" not in r.stdout or "ERROR:" in r.stderr:
    raise SystemExit(1)
'@ | python -B - "$work" "$native" "$estuary"
```

### Longshore checks · 26 December 2026 UTC

The 4 km site `6128d1ecdcc2e5f5` supplied 3,531 material batches and 923,493 collision triangles. Godot 4.8 headless, Kiln `20bf6397ecab025d` and virtual controller `513e0892743b55c7` passed 1,664 checks. These are SHA-256 prefixes. The test covers both collision trees and all 39 pads across six maps.

Each pad gets three disarmed reset, save and reopen checks. The 212 mm Dash is a compatible 596 g catalogue assembly with a 4S battery and full action camera. The 215 and 242 mm variants use synthetic parameters. A 4 mm step underneath a Dash motor misses the adjacent 215 mm support ray. Omitting the 212 mm check let that fixture through. The bank now tests all five wheelbases.

On Estuary, the Dash returned to four quays 1,940 m from the origin along one axis and the five elevated spots below. At 45° heading the rotated centre of mass put the frame over each saved origin. At one and two seconds the disarmed pose matched exactly, with zero velocity and rotation rates. These heights include the 72 mm launch offset.

| District | X (m) | Z (m) | Launch Y (m) |
| --- | ---: | ---: | ---: |
| Airfield | −958 | 1,224 | 31.482 |
| Terminus | −1,530 | 200 | 71.872 |
| Gardens | −190 | −1,490 | 73.872 |
| Highland | 1,554 | −200 | 42.252 |
| High yard | −1,270 | −1,572 | 140.152 |

**Long idle limitation.** In a separate 60-second check at High yard, all 289 floor probes returned the same 140.080 m height. Two compatible Dash assemblies with fore/aft centres of mass of −9.347 mm and +5.089 mm remained still from the first second through the last. A synthetic 242 mm aircraft with an off-axis centre of mass of (3, 9, −11) mm moved about 9 cm horizontally in one minute. This deliberately exaggerated offset is outside the tested catalogue configurations. A stored spot preserves the starting pose. The solver still determines where an aircraft comes to rest.

The checks also cover water on all four sides, the reserved reset margin, uneven roofs, overhangs, motor clearance, moved geometry, malformed records, interrupted writes, read-only access and confirmed deletion. Independent KSP1 fixtures verify that old Foundry and Sea gate records open unchanged and a new outer quay writes exactly the original 72-byte format.
