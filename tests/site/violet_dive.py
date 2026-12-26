"""Check Violet City's Neon chute in an isolated, expanded Godot firmware build.

Pass the absolute local work folder from tools/build.py. The existing freestyle
test supplies an independent 1 ms reference, collision sweeps and five playback
schedules. This adds Violet's timed crossings, camera attitudes and restarts.
"""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[2]

# Put both scripts side by side outside the project. They use the real imported
# World, catalogue, tape, virtual controller and collision data from res://.
CHECK = r'''extends "freestyle.gd"
const Dive = preload("res://lines/VioletDive.gd")
const LINE = {
	"source": Dive, "pad": "Violet/spire", "stamp": 3473775068,
	"since": 1600, "radius": 5.30, "near_ms": 14132, "inverted": 5100,
	"gates": {
		5100: Vector3(87.85, 121.80, -63.99),
		7900: Vector3(87.79, 77.02, -64.73),
		10020: Vector3(87.71, 18.88, -65.70),
		11292: Vector3(87.88, 6.53, -51.08),
		11821: Vector3(87.93, 6.56, -41.99),
		14132: Vector3(87.94, 6.62, 0.00),
		14875: Vector3(87.95, 6.62, 14.01),
		15818: Vector3(87.96, 6.68, 32.02),
		16752: Vector3(87.97, 6.73, 50.01),
		17778: Vector3(88.00, 11.06, 68.27),
		19600: Vector3(87.75, 12.24, 86.17),
		22200: Vector3(87.66, 12.77, 88.69),
	}
}

# Actual first southbound sample through each opening, then roof height.
const CROSSINGS = {
	11821: [-42., 13.], 14132: [0., 12.], 14875: [14., 13.5],
	15818: [32., 13.5], 16752: [50., 13.5],
}


func check_crossing(t, before, state, lens):
	var plane = CROSSINGS[t][0]
	var height = CROSSINGS[t][1]
	if before.z >= plane or state.p.z < plane or state.v.z < 17.:
		return fail("wrong crossing direction or time")
	if absf(state.p.x - 88.) > .12 or absf(state.p.y - 6.6) > .25 or lens.z < .999:
		return fail("off the street line")
	# A missing structure is a failure even if the route flies through empty air.
	var ceiling = Vector3(state.p.x, height, plane)
	if core.sweep(state.p, ceiling - Vector3.UP * .02, 0.) >= 0.:
		return fail("early obstruction above street")
	if core.sweep(state.p, ceiling + Vector3.UP * .02, 0.) < 0.:
		return fail("missing bridge, rail or fin crossbar")
	return true


func check_guide(site):
	var route = Dive.new()
	var end = endpoint(core.telemetry())
	if route.title != "Neon chute" or route.cues.is_empty() or route.cues[0][0] != 0:
		return fail("wrong guide")
	var prev = -1
	for cue in route.cues:
		if cue[0] <= prev or cue[0] >= route.DURATION_MS or cue[1].strip_edges().is_empty():
			return fail("invalid cue")
		prev = cue[0]
	if route.sticks(-1) != Vector4.ZERO or route.sticks(route.DURATION_MS) != Vector4.ZERO:
		return fail("sticks leak beyond the tape")
	var spec = Parts.spec({})
	var pad = site.meta.pads[1]
	if site.meta.seed != 198604 or pad[0] != route.PAD or spec.tilt != 25.:
		return fail("wrong seed, second pad or lens")
	var start = World.point(pad, 2) + Vector3.UP * maxf(0., spec.cg.y)
	var yaw = deg_to_rad(pad[5])
	var axis = Vector3.FORWARD.rotated(Vector3.RIGHT, deg_to_rad(spec.tilt))
	# Restart during the catch and again while inverted above the street.
	for at in [10263, 17778]:
		core.reset(start, yaw)
		if not route.advance(core, 0, at):
			return fail("interrupted run")
		if route.advance(core, 0, at + 1) or core.telemetry().tick != at:
			return fail("accepted a stale playback clock")
	core.reset(start, yaw)
	var first = 0
	for t in LINE.gates:
		if not route.advance(core, first, t - 1):
			return fail("restart failed")
		var before = core.telemetry().p
		if not route.advance(core, t - 1, t):
			return fail("gate step failed")
		var state = core.telemetry()
		if state.camera_lag or state.control_lag or state.camera_q != state.q or state.camera_p != state.p:
			return fail("demo camera or controls out of sync")
		var lens = state.camera_q * axis
		if state.p.distance_to(LINE.gates[t]) > .05:
			return fail("missed gate after restart")
		if t in CROSSINGS and not check_crossing(t, before, state, lens):
			return false
		if t in [5100, 17778] and (state.q * Vector3.UP).y > -.94:
			return fail("missed half-roll or reversal")
		if t in [7900, 10020] and (lens.y > -.985 or state.v.y > -24.):
			return fail("lost the street in the dive")
		if t == 11292 and absf(state.v.y) > .03:
			return fail("missed the catch")
		if t == 19600 and lens.z > -.999:
			return fail("did not turn back toward the spires")
		first = t
	var final = core.telemetry()
	if final.v.length() > .03 or (final.q * Vector3.UP).y < .999 or endpoint(final) != end:
		return fail("restart changed the hover")
	return true


func _initialize():
	var site = World.new()
	var ok = check_line(site, LINE) and check_guide(site)
	core.controller("close", "", 0)
	site.free()
	if ok:
		print("VIOLET_DIVE PASS ", frames, " frame checks, 5 crossings, 2 restarts")
	quit(0 if ok else 1)
'''


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('work', type=Path, help='Absolute work directory outside the checkout')
    cli.add_argument('--project', type=Path, help='Expanded import under work (default sim-bf)')
    cli.add_argument('--godot', type=Path, help='Godot 4.8 executable (default console under work/engine)')
    args = cli.parse_args()
    work = args.work.resolve()
    project = (args.project or work / 'sim-bf').resolve()
    engine = (args.godot or work / 'engine/Godot_v4.8-stable_win64_console.exe').resolve()
    if not args.work.is_absolute() or work.is_relative_to(ROOT) or not work.is_dir():
        cli.error('Use an absolute work directory outside the source tree')
    if project == work or not project.is_relative_to(work) or project.is_relative_to(ROOT):
        cli.error('The imported project must be under work and outside the checkout')
    if not engine.is_file():
        cli.error('Godot missing, specify the 4.8 executable with --godot')
    for name in ('Violet.site', '.godot/extension_list.cfg', 'bin/kiln.dll', 'bin/bf_flight.dll'):
        if not (project / name).is_file():
            cli.error(f'Expected {name} in the expanded virtual firmware import')
    for name in ('lines/VioletDive.gd', 'lines/StickTape.gd', 'catalog/Catalog.gd', 'catalog/PartsData.gd'):
        path = project / name
        if not path.is_file() or path.read_text('utf8') != (ROOT / 'game' / name).read_text('utf8'):
            cli.error(f'Refresh {name} in the import before testing')
    for name in ('Violet.site', 'bin/kiln.dll', 'bin/bf_flight.dll'):
        print(name, hashlib.sha256((project / name).read_bytes()).hexdigest()[:16])
    with tempfile.TemporaryDirectory(dir=work, prefix='violet-dive-') as temp:
        folder = Path(temp)
        runner = folder / 'VioletCheck.gd'
        runner.write_text(CHECK, encoding='utf8')
        shutil.copyfile(Path(__file__).with_name('freestyle.gd'), folder / 'freestyle.gd')
        env = dict(os.environ, TEMP=temp, TMP=temp, APPDATA=temp, LOCALAPPDATA=temp,
                   HOME=temp, USERPROFILE=temp)
        env.pop('KILN_SHOTS', None)
        result = subprocess.run(
            [engine, '--headless', '--audio-driver', 'Dummy', '--path', project,
             '--log-file', folder / 'check.log', '--script', runner],
            cwd=folder, env=env, timeout=120, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf8', errors='replace')
        print(result.stdout)
        if result.returncode or 'ERROR:' in result.stdout or 'VIOLET_DIVE PASS' not in result.stdout:
            raise SystemExit('Neon chute regression failed')


if __name__ == '__main__':
    main()
