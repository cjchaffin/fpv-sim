# Local flight recorder

This is the data layer for the [0.9 practice tools](Roadmap.md). The [recorder](../game/practice/Recording.gd) keeps up to two minutes of flight in memory. The [library](../game/practice/Library.gd) writes a file only when the pilot chooses Save. Neither script connects to a controller or starts a simulation.

## Timing and playback

Use the [flight core](../src/Kiln.cpp) telemetry `tick` as the clock. It advances once per simulated millisecond. It stops with the simulation and excludes discarded physics steps. The separate `elapsed` field only measures powered flight. Frame time and wall time can both drift away from the simulation.

Every stored row represents a new telemetry endpoint observed by the host. At 60 rendered frames per second this typically means 60 observations per second, even though the solver runs at 1,000 Hz. Intervening poses are estimates. A short contact or a very fast rotation between observations may not be visible.

All timeline values use **absolute simulation milliseconds**. The range runs from `start_tick` to `end_tick`. An older flight can have a nonzero first tick. Use `duration_ms` for the scrubber length and subtract `start_tick` to display the time from the start of the clip.

| Operation | Behavior |
| --- | --- |
| `begin(location, state, sticks, pad_id, view)` | Starts a fresh flight from one telemetry snapshot. Sticks, game pad ID and view are optional. Invalid inputs leave the existing history intact. |
| `capture(state, sticks, channels)` | Appends one newer tick. When omitted, channels default to sticks. A duplicate tick, a reset or invalid data returns false. The live cursor follows the newest accepted tick. |
| `sample(ms)` | Returns a fresh state dictionary without moving the playhead. Use this for a ghost. |
| `first_arm_tick()` | Returns the absolute millisecond tick of the first observed transition to powered flight for an eligible pad launch. Returns −1 when the start or transition cannot be established. Leaves both the cursor and the file untouched. |
| `seek(ms)` | Moves `cursor_ms` and returns the corresponding state. |
| `advance(dt_seconds, signed_speed)` | Advances by elapsed playback seconds at the supplied multiplier. Use 1 for normal speed, 0.25 for quarter speed, 0 for pause and −1 for rewind. Fractional milliseconds carry across frames. |

Seek and sample clamp to the retained range. An empty recording or invalid time returns an empty dictionary. Exact endpoints preserve the recorded values at the file's stored precision. Intermediate positions and continuous telemetry interpolate linearly. Aircraft and delayed camera attitudes each interpolate along the shortest quaternion arc. Inputs, arming, mode flags, peaks, counters, limits and delay settings hold their last observed values until the next endpoint.

The two-minute window applies even on long routes. For example, a continuous flight lasting 169.8 seconds retains observations from the last 120 seconds. Scrubbing, reverse playback and saving still work after the original launch expires. The retained first tick can fall slightly after the cutoff when the host does not observe every simulated millisecond.

## Host integration

In [Main.gd](../game/Main.gd), begin at tick zero after a successful free-flight reset with the selected launch pad and the camera configuration used by the pilot. Keep the current recording available through pause. Capture only after the current pose has passed the host's boundary check. Start a new recording when starting over or returning to launch. Discard a pre-reset observation if the aircraft has already returned to its pad. Keep demonstration, editor, playback and paused frames out of capture.

Use the zero-based location from [World.KEYS](../game/site/World.gd) and the full pad identifier from the loaded site. There are 39 named launches across six sites. **Estuary Quays is location 5.** Its codes preserve the four [inner pads](../tools/site/estuary.py) and the four [outer pads](../tools/site/delta.py), followed by four more launches on the 4 km chart. Display names can change independently of the stored codes.

| Code | Estuary pad ID | Launch |
| --- | --- | --- |
| 0 | Empty string | Custom practice start |
| 1 | `Estuary/foundry` | Foundry quay |
| 2 | `Estuary/loft` | Sail loft |
| 3 | `Estuary/beacon` | Beacon steps |
| 4 | `Estuary/sluice` | Sluice house |
| 5 | `Estuary/drydock` | Drydock |
| 6 | `Estuary/seagate` | Sea gate |
| 7 | `Estuary/eventpier` | Grandstand |
| 8 | `Estuary/headland` | Headland |
| 9 | `Estuary/airfield` | Airfield |
| 10 | `Estuary/railyard` | Terminus |
| 11 | `Estuary/gardens` | Gardens |
| 12 | `Estuary/highland` | Highland |

For a practice start, pass `""` after the host has validated the launch and reset the aircraft. Never substitute the last menu pad. A custom start can play back without a launch association. Disable pad-matched ghosts for it. Before creating a new spot from a replay, require the correct loaded map, project onto a supported surface and check clearance against the current collision mesh. Repeat those checks when reopening the spot.

The recorder checks finite telemetry within a 16,384 m radius. On Estuary it also tests each horizontal axis independently during capture and opening. The aircraft can reach ±2,000 m on both axes at once, with the host's additional 5 m return margin. Camera poses have a further 2 m allowance for the bounded camera offset. These checks cannot establish terrain clearance or launch safety.

```gdscript
var tape = preload("res://practice/Recording.gd").new()
var library = preload("res://practice/Library.gd").new()

func begin_recording(custom_start := false) -> bool:
    var pad_id = "" if custom_start else site.meta.pads[pad_index][0]
    return tape.begin(location, state, sampled.sticks, pad_id, {
        "tilt": aircraft.tilt, "fov": aircraft.fov,
        "camera_position": spec.camera_position, "hd": spec.hd,
    })

func record_step(channels: Vector4) -> bool:
    return tape.capture(state, sampled.sticks, channels)
```

Record `sampled.sticks` and the `channels` vector passed to the core separately. The latter can be neutral during a disarmed simulated Betaflight session. Both describe the host input before simulated radio delay. Always supply the core's observed `state.armed` flag. KVR1 treats a missing flag as false. The flag describes powered flight, which can differ from the pilot's requested switch position.

- For a replay, draw the aircraft from `p` and `q`. Use `camera_p` and `camera_q` with the saved camera offset, tilt, horizontal field of view and video mode to reconstruct the delayed view. The recording contains telemetry and poses. It omits video pixels, OSD glyphs, sound and transient link effects.
- For a ghost, require the same `location` and a matching nonempty `pad_id`. Align the first observed arm transition in each flight. Check the sampled time before calling `sample` so a clamped endpoint cannot leave a frozen ghost on screen.
- For a later re-entry feature, treat the returned pose as a candidate. The file omits solver internals, firmware state and input interlocks. Check the current scene and clearance before any transition and use the normal safe control handoff. Playback itself never writes state to the core or changes live arming.

### Launch alignment

`first_arm_tick()` requires at least two observations, a known nonempty launch ID, a disarmed first observation at tick zero and a subsequent powered observation. Starting already armed, starting at a custom spot or losing the reset tick makes the clip ineligible. A later re-arm cannot replace the first transition. The recorder derives this value during capture and full-file validation, so calling it takes constant time with respect to the flight length.

```gdscript
func ghost_pose(recorded, live) -> Dictionary:
    if recorded.location != live.location or recorded.pad_id != live.pad_id:
        return {}
    var former = recorded.first_arm_tick()
    var current = live.first_arm_tick()
    if former < 0 or current < 0:
        return {}
    var tick = former + live.end_tick - current
    if tick < recorded.start_tick or tick > recorded.end_tick:
        return {}
    return recorded.sample(tick)
```

## Local library

Call `list_recordings()` when the pilot opens or refreshes the library. Cache those rows for drawing. The scan reads checksums, and opening a recording validates every sample. Keep these operations on a paused screen. Require the host's `saves.allow_write` before calling Save or Delete. The library has no access to the host's profile policy.

- `save(tape)` returns a new slot numbered 1–24. A failed save returns −1 and leaves older recordings in place.
- `open(slot)` returns an independent recording at its first tick, or null. It never creates or repairs files.
- Each listing row includes `slot`, `bytes`, `available`, `deletable`, `recovered` and `status`. A readable header and matching checksum add `count`, `start_tick`, `end_tick`, `duration_ms`, `location`, `pad_id` and `view`. Handle a failed open even if a listing looked valid.
- `erase(slot, true)` deletes that slot only. Ask the pilot to confirm that exact slot first. Other values, paths and unconfirmed calls fail. The `error` property gives a short explanation of the last failed operation.

The library uses `user://recordings-v1/slot-01` through `slot-24`. A fresh directory reserves each slot. A save writes and verifies `pending.kvr` before promoting it to `flight.kvr`. A complete pending file can still open as **recovered** if promotion was interrupted. Incomplete and damaged slots remain visible for explicit deletion. Unknown slot contents, linked paths and inaccessible files are protected. No automatic deletion or overwrite occurs. The library assumes one local writer.

A library holds up to **128 MiB** across the 24 slots, including damaged files and staged copies. The rolling history retains at most **120,001 endpoints** in 512-row pages. Each record has a fixed 56-byte header, 240 bytes per endpoint and a 32-byte SHA-256 checksum for accidental corruption. At 165 observations per second a full two-minute recording uses 4,752,328 bytes. At 1,000 observations per second the maximum is 28,800,328 bytes.

The KVR1 schema retains its original numeric fields and version. Existing pad codes and the custom-start code stay unchanged. Older readers can reject the four newer codes. The file omits free-form strings, pilot and aircraft names, device IDs, machine paths, calendar timestamps, raw radio data and controller settings. Keep the files local. The checksum provides no authentication or encryption.

## Reproduce the checks

In PowerShell from the source root, set `$work` to the absolute path of a local scratch directory outside the checkout with the [Godot 4.8 engine](Building.md) under `engine`. The [synthetic fixture](../tests/practice/RecordingCheck.gd) refuses an existing recording folder. It briefly creates an oversized file to check the storage limit. Keep at least 512 MiB free for the engine copy and test data.

```powershell
@'
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
work = Path(sys.argv[1]).resolve(strict=True)
if work.is_relative_to(Path.cwd()):
    raise SystemExit("Use local scratch outside the checkout")
root = Path(tempfile.mkdtemp(dir=work, prefix="recorder-check-"))
project = root / "project"
(project / "practice").mkdir(parents=True)
(root / "engine").mkdir()
for name in ("Recording.gd", "Library.gd"):
    shutil.copyfile(Path("game/practice") / name, project / "practice" / name)
shutil.copyfile("tests/practice/RecordingCheck.gd", project / "RecordingCheck.gd")
(project / "project.godot").write_text(
    'config_version=5\n[application]\nconfig/name="KilnDvrFixture"\n'
    'config/use_custom_user_dir=true\nconfig/custom_user_dir_name="KilnDvrFixture"\n', encoding="ascii")
env = os.environ.copy()
for key in ("APPDATA", "LOCALAPPDATA", "HOME", "USERPROFILE", "TEMP", "TMP"):
    (root / key).mkdir()
    env[key] = str(root / key)
env["KILN_RECORDING_ROOT"] = str(Path(env["APPDATA"]) / "KilnDvrFixture")
for suffix in ("", "_console"):
    exe = Path("engine") / ("Godot_v4.8-stable_win64" + suffix + ".exe")
    shutil.copyfile(work / exe, root / exe)
r = subprocess.run([root / exe, "--headless", "--audio-driver", "Dummy", "--path", project,
    "--log-file", root / "checks.log", "--script", "res://RecordingCheck.gd"],
    env=env, cwd=project, capture_output=True, text=True, encoding="utf8", timeout=90)
print(r.stdout, r.stderr)
if r.returncode or "failed=0" not in r.stdout or "ERROR:" in r.stderr:
    raise SystemExit(1)
'@ | python -B - "$work"
```

The fixture covers ten capture cadences from 15 to 1,000 Hz, forward and reverse speeds, exact discrete events, delayed camera interpolation, random access after trimming, malformed data, save interruption, storage limits and confirmed deletion. It checks all 39 launch identifiers and saves, lists and opens Estuary's 12 pad codes plus a custom start. It verifies a known checksum from the previous writer, the 4 km chart's corners and return margin, and a re-arm after launch has expired.

The two synthetic 3.8 km passages observe 169.8 seconds at 165 Hz and 169.4 seconds at 60 Hz. The timing summaries measure local headless elapsed time. They exclude native flight, graphics, pilot data and live control transfer.
