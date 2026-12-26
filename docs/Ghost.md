# Previous flight reference

Choose a saved flight from the same map and the same launch pad. A cyan quad follows its first powered run, with a short path behind it. The bright chevron points along the nose. Four open propeller rings distinguish it from the live aircraft. A close pass fades away to keep the pilot's view clear. The analog display gets a slightly larger, brighter shape.

The two flights align at their **first observed armed ticks**. Time spent waiting on the pad does not affect the comparison. The ghost ends at the first recorded disarm or the end of the recording. Disarming the current aircraft also stops it. A normal reset waits for a fresh arm.

A comparison needs a disarmed observation at tick zero, a later observed arm and time to fly before the first disarm. A recording that has lost its first observation is ineligible even if the remaining prelude appears idle. A start that is already armed, a custom practice spot, a different pad or a different map is also ineligible. A normal comparison requires the aircraft to be within 75 cm of the recorded position at first arm.

## Host integration

Create one [Ghost](../game/practice/Ghost.gd) under the persistent flight scene. Open a separate [recording](Recorder.md) from the local library while paused. Keep it independent of the current capture buffer. Both recordings retain their own playheads. The caller supplies the exact nonempty pad ID recorded in the active map's metadata.

```gdscript
var ghost = preload("res://practice/Ghost.gd").new()

func attach_reference():
    add_child(ghost)
    ghost.occlusion_probe = Callable(core, "sweep")

func choose_reference(saved, live) -> bool:
    return ghost.select(saved, location, site.meta.pads[pad_index][0], live)

func draw_reference(live) -> bool:
    var pad = site.meta.pads[pad_index][0]
    return ghost.step(state, location, pad, camera.global_position, spec.hd, live)
```

Capture the current simulation endpoint in `live` and place the flight camera before `draw_reference`. The current tick and armed state must match the last live observation, and the two positions must be within 0.5 mm. Supply a camera position from the same view. During pause, suspend updates. Repeating a tick does not advance the comparison. Seeking either recording does not move the ghost.

| Call | Meaning |
| --- | --- |
| `select(saved, location, pad_id, live = null)` | Validate launch identity and scan the first powered segment. Reject the live tape itself. |
| `step(state, location, pad_id, eye, hd = true, live_tape = null)` | Return visibility. With a live tape, use both recorders' `first_arm_tick()` values and detect skipped disarms. |
| `reset()` | Keep the selection, clear timing and wait for a new launch. |
| `restart(original_armed_tick, new_live_tick, retry_tick = -1)` | Resume an already validated retry at its original progress. |
| `clear()` | Release the reference and hide its meshes. |

Both live arguments are optional for callers that already deliver each live observation. Without the live tape, the first powered state passed to `step` supplies the current onset and the caller must deliver any intervening disarm. Once a live tape is bound, continue passing it until a reset or explicit retry. Reusing the reference as the live tape fails closed. A supplied live tape can start a normal comparison only when its own first arm is eligible.

### Retry and pause

For a retry that preserves simulation time, call `ghost.restart(original_armed_tick, state.tick)`. For a rebased clock, supply the original retry point in the third argument. If the original aircraft armed at 400 ms and the host replays to 900 ms, `ghost.restart(400, 0, 900)` resumes 500 ms into the reference run on the new clock.

The host must verify the same attempt, launch identity and successful simulation replay before calling `restart`. A midair retry bypasses the pad proximity test. The first step can bind the new live branch. If the first post-replay observation is disarmed, the ghost stays hidden and holds the original progress until fresh arm. Once resumed, another disarm ends comparison. Pass the original coordinates in time for each subsequent retry. A retry before the first arm or beyond the first continuous reference flight fails.

A backwards tick requires a reset or retry, except for the normal disarmed reset to tick zero. A live tape that restarts without a reset or retry also stops playback. Appending to or replacing the selected reference invalidates it even when the replacement has identical launch labels, sample count and endpoints. Select the saved flight again to recover. Check `error` after a failed selection or retry and `status` for the current display state.

### Display and timing

- `armed_tick` is the reference recording's first observed armed tick. `reference_ms` is the aligned simulation time. `display_ms` subtracts the current video delay once. The ghost samples recorded body position and attitude there, independent of the reference recording's own camera delay.
- `running` stays true during a blocked view, close pass or pending retry. `pose` holds the unscaled displayed transform. `distance_m` measures straight-line separation from the live displayed aircraft centre, with −1 when unavailable. It cannot determine lap order.
- The ghost reads KVR1 pages to locate the first disarm without allocating a full frame per tick. The low bit in the last 32-bit word of each row is the powered flag. It also tracks the identity of the recording's private view dictionary, replaced on successful capture initialization or stream load. Keep those two assumptions synchronized with the recorder if its storage changes. `first_arm_tick()` remains the authority on eligibility.

The [shader](../game/practice/Ghost.gdshader) retains scene depth testing. Both surfaces are visual meshes with shadows and global illumination disabled. No collisions, lights, input handlers or physics bodies are added. The optional installed-site sweep suppresses a blocked reference and clips its path at an obstructed sample. Use it for additional visibility checks on the actual collision tree.

The path samples the recording every 20 ms for up to 320 ms or six metres. It breaks at a jump over 2.4 m between samples. Close and distant cutoffs are 0.65 m and 65 m from the eye. The reference grows modestly at distance to help identification. Its display size is stylized and cannot be used to judge physical clearance.

## Headless check

From the source root in PowerShell, set `$work` to a local scratch root outside the checkout with the [Godot 4.8 engine](Building.md) under `engine`.

```powershell
@'
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
work = Path(sys.argv[1]).resolve(strict=True)
if work.is_relative_to(Path.cwd()):
    raise SystemExit("Use local scratch outside the checkout")
root = Path(tempfile.mkdtemp(dir=work, prefix="ghost-check-"))
project = root / "project"
(project / "practice").mkdir(parents=True)
(root / "engine").mkdir()
for name in ("Recording.gd", "Ghost.gd", "Ghost.gdshader"):
    shutil.copyfile(Path("game/practice") / name, project / "practice" / name)
shutil.copyfile("tests/practice/GhostCheck.gd", project / "GhostCheck.gd")
(project / "project.godot").write_text('config_version=5\n[application]\nconfig/name="GhostFixture"\n', encoding="ascii")
env = os.environ.copy()
for key in ("APPDATA", "LOCALAPPDATA", "HOME", "USERPROFILE", "TEMP", "TMP"):
    (root / key).mkdir()
    env[key] = str(root / key)
for suffix in ("", "_console"):
    exe = Path("engine") / ("Godot_v4.8-stable_win64" + suffix + ".exe")
    shutil.copyfile(work / exe, root / exe)
r = subprocess.run([root / exe, "--headless", "--audio-driver", "Dummy", "--path", project,
    "--log-file", root / "checks.log", "--quit-after", "4", "--script", "res://GhostCheck.gd"],
    env=env, cwd=project, capture_output=True, text=True, encoding="utf8", timeout=30)
print(r.stdout, r.stderr)
if r.returncode or "failed=0" not in r.stdout or "ERROR:" in r.stderr:
    raise SystemExit(1)
'@ | python -B - "$work"
```

### Headless results · 26 December 2026 UTC

Godot 4.8 passed 358 checks with recorder `d0b3a9b5af4cedfa` using synthetic telemetry. The [fixture](../tests/practice/GhostCheck.gd) exercises all 39 pad identities. The new Airfield, Terminus, Gardens and Highland cases use their Longshore coordinates, including each ±1,900 m axis. It checks lost reset observations, already powered starts, source replacement, same-site mismatches, playhead seeks, paused ticks, skipped disarms at page boundaries, retry handoff, rebased clocks, delayed cameras, generated geometry, trail limits and simulated obstructions.

A separate 120,001-row stress run covered the full two-minute window at 1 ms spacing. Reading the disarm flags took about 11 ms during selection, down from about 520 ms when decoding every complete frame on this machine. The two playheads are never advanced by the ghost. Actual HD and analog legibility, depth occlusion and frame times require a rendered flight check.
