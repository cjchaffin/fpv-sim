"""Fly Beacon reach through the expanded Estuary firmware build.

Supply the absolute, isolated work directory used by tools/build.py. The
headless check uses a volatile virtual controller and the stock K5.
"""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]

CHECK = r'''extends SceneTree

const World = preload("res://site/World.gd")
const Boundary = preload("res://site/Boundary.gd")
const Parts = preload("res://catalog/Catalog.gd")
const Route = preload("res://lines/EstuaryReach.gd")
const DURATION = 109200
const START = Vector3(200., .072, -160.)
const HOME = Vector3(200., 6.5, -160.)
const CATCH = 50400
# The same nine z planes, read southbound then in reverse order northbound.
const PLANES = [-430., -100., -55., -24., 0., 24., 55., 100., 430.]
const CROSSINGS = [
	20435, 31777, 33196, 34174, 34932, 35688, 36666, 38086, 49413,
	55604, 67344, 68831, 69854, 70647, 71440, 72463, 73950, 85752,
]
const TURNS = {
	17741: Vector3(199.972, 8.788, -457.797),
	52515: Vector3(199.962, 8.884, 464.081),
	88419: Vector3(199.994, 7.224, -456.598),
}
const OLD_EDGES = [8075, 26887, 42976, 62226, 79068, 98567]
const UNEVEN = [47, 3, 28, 1, 10, 17, 60, 4, 21, 11]

var core = KilnCore.new()
var route = Route.new()
var points = PackedVector3Array()
var poses: Array[Quaternion] = []
var frames = 0


func fail(reason):
	printerr("Beacon reach failed at ", core.telemetry().tick, " ms, ", reason)
	return false


func check_structure():
	# Require five actual spans and both rims. An empty lane must fail.
	for z in [-100., -55., -24., 0., 24., 55., 100.]:
		var centre = Vector3(200., 6.5, z)
		var above = core.sweep(centre, centre + Vector3.UP * 20., 0.)
		var below = core.sweep(centre, centre + Vector3.DOWN * 8., 0.)
		var height = {100.: 15.415, 55.: 13.495, 24.: 22.655, 0.: 14.15}[absf(z)]
		if above < 0. or absf(centre.y + 20. * above - height) > .03:
			return fail("missing overhead at z=%d" % z)
		if below < 0. or (absf(z) == 24. and absf(centre.y - 8. * below - 1.145) > .04):
			return fail("missing deck or hoop sill at z=%d" % z)
	return true


func plane(i):
	return PLANES[i] if i < PLANES.size() else PLANES[CROSSINGS.size() - 1 - i]


func crossing(i, before, s, lens):
	var south = i < PLANES.size()
	var sign_z = 1. if south else -1.
	var z = plane(i)
	if sign_z * (before.z - z) >= 0. or sign_z * (s.p.z - z) < 0.:
		return fail("missed plane at z=%d" % z)
	if absf(z) <= 100.:
		var speed = 31.7 if south else 30.28
		if absf(sign_z * s.v.z - speed) > .08 or sign_z * lens.z < .89:
			return fail("missed crossing speed or camera alignment")
		if absf(s.p.x - 200.) > .02 or absf(s.p.y - 6.5) > .04:
			return fail("off centre through the lock")
	return true


func history(t, ms, angle, distance):
	# Match the delay viewer's shortest turn between body attitudes.
	var a = core.past_pose(0)
	var b = core.past_pose(ms)
	if a.origin != points[t] or b.origin != points[t - ms]:
		return fail("incorrect past position")
	var q = a.basis.get_rotation_quaternion().inverse() * b.basis.get_rotation_quaternion()
	var degrees = rad_to_deg(2. * atan2(Vector3(q.x, q.y, q.z).length(), absf(q.w)))
	if absf(degrees - angle) > .02 or absf(a.origin.distance_to(b.origin) - distance) > .002:
		return fail("incorrect %d ms delay example" % ms)
	return true


func reference(axis, camera_offset, limit):
	# Step the holds directly. The comparison clock below uses route.advance.
	var approach = {}
	for i in CROSSINGS.size():
		var z = plane(i)
		if absf(z) <= 100.:
			approach[CROSSINGS[i] - 1000] = Vector3(200., 6.5, z)
	var event = 0
	var gate = 0
	var old_edges = []
	var outside = false
	var old_ticks = 0
	var impact = 0.
	var travel = 0.
	var finish = 0.
	var north = START.z
	var south = START.z
	var min_alignment = 1.
	for t in DURATION:
		if event + 1 < Route.EVENTS.size() and Route.EVENTS[event + 1][0] == t:
			event += 1
		var sticks = Route.EVENTS[event][1]
		var sample = core.sample(.001, false, sticks, t == 300)
		if not sample.ok or sample.sticks != sticks or route.sticks(t) != sticks or sample.armed != (t >= 300):
			return fail("arm or software input")
		core.tick(.001, sample.sticks, sample.armed, false)
		var s = core.telemetry()
		if not s.firmware or s.tick != t + 1 or s.contacts or s.drops or (t >= 400 and not s.armed):
			return fail("firmware, clock or collision")
		if not s.p.is_finite() or not s.v.is_finite() or not s.q.is_finite():
			return fail("nonfinite pose")
		if s.camera_lag or s.control_lag or s.camera_p != s.p or s.camera_q != s.q:
			return fail("delayed guide")
		if Boundary.outside(s.p, limit) or not Boundary.cue(s.p, s.v, limit).is_empty():
			return fail("Estuary limit or warning")
		var old = Boundary.outside(s.p)
		if old != outside:old_edges.append(s.tick)
		outside = old
		if old:old_ticks += 1
		var before = points[t]
		var radius = 5.3 if t >= 3000 else .20
		if s.peak > .40 or (t >= 450 and s.impact > impact) or (t >= 800 and core.sweep(before, s.p, radius) >= 0.):
			return fail("clearance at %s" % s.p)
		impact = s.impact
		points[s.tick] = s.p
		poses[s.tick] = s.q
		travel += before.distance_to(s.p)
		if t >= DURATION - 1000:finish += before.distance_to(s.p)
		north = minf(north, s.p.z)
		south = maxf(south, s.p.z)
		var lens = s.camera_q * axis
		if lens.y < -.54 or lens.y > .59:return fail("excessive camera pitch")
		if s.tick in approach:
			# Use the stock lens offset, as in Main.pilot_view. A clear ray and
			# conservative cone test are independent of the rendered overlay.
			var eye = s.camera_p + s.camera_q * camera_offset
			var target = approach[s.tick]
			min_alignment = minf(min_alignment, lens.dot(eye.direction_to(target)))
			if min_alignment < .89 or core.sweep(eye, target, .05) >= 0.:
				return fail("no view of the opening one second ahead")
		var run_south = s.tick >= CROSSINGS[0] and s.tick <= CROSSINGS[8]
		var run_north = s.tick >= CROSSINGS[9] and s.tick <= CROSSINGS[17]
		if run_south or run_north:
			if absf(s.p.x - 200.) > .1 or absf(s.p.y - 6.5) > .1 or (s.v.z if run_south else -s.v.z) < 15.:
				return fail("incomplete 860 m crossing")
		if gate < CROSSINGS.size() and s.tick == CROSSINGS[gate]:
			if not crossing(gate, before, s, lens):return false
			gate += 1
		if s.tick in TURNS:
			if s.p.distance_to(TURNS[s.tick]) > .04 or absf(s.v.z) > .02 or absf(s.v.x) < 4.:
				return fail("missed a banked reversal")
		# Look across the lane while still moving toward the end of the quay.
		if s.tick == 16000 and (lens.x < .95 or s.v.z > -12.):return fail("first right turn")
		if s.tick == CATCH:
			if lens.x > -.97 or s.v.z < 14.:return fail("south bank")
			if not history(s.tick, 15, 4.647, .23283):return false
			if not history(s.tick, 35, 10.845, .54437):return false
			if not history(s.tick, 120, 35.713, 1.88165):return false
		if s.tick == 86680 and (lens.x > -.95 or s.v.z > -12.):return fail("left turn home")
		if s.tick == 34932 and not history(s.tick, 35, .0327, 1.10985):return false
		if s.tick == 70647 and not history(s.tick, 35, .0160, 1.05983):return false
	if old_edges != OLD_EDGES or old_ticks != 57561:
		return fail("old 255 m boundary transitions %s" % [old_edges])
	if absf(north + 457.797) > .03 or absf(south - 464.081) > .03:
		return fail("wrong outer reach")
	if event + 1 != Route.EVENTS.size() or gate != CROSSINGS.size() or absf(travel - 2456.65) > .15:
		return fail("incomplete tape or path")
	var end = core.telemetry()
	if end.p.distance_to(HOME) > .01 or end.v.length() > .01 or finish > .015 or (end.q * Vector3.FORWARD).z < .999:
		return fail("missed the south-facing hover")
	print("REACH ", travel, " m, z ", north, " to ", south, ", ", old_ticks, " ms outside old limits")
	print("SIGHTLINES ", approach.size(), ", worst centre angle ", rad_to_deg(acos(min_alignment)), " deg")
	print("FINISH ", end.p, " speed ", end.v.length(), " m/s, ", end.mah, " mAh")
	return true


func endpoint(s):
	return [s.p, s.q, s.v, s.rates, s.rpm, s.motor, s.volts, s.amps, s.mah, s.soc, s.peak, s.armed]


func compare(start, yaw, expected, fps):
	core.reset(start, yaw)
	var tick = 0
	var frame = 0
	while tick < DURATION:
		var step = 47 if fps == 0 else UNEVEN[frame % UNEVEN.size()]
		frame += 1
		var stop = mini(DURATION, roundi(1000. * frame / fps) if fps > 0 else tick + step)
		if not route.advance(core, tick, stop):return fail("playback interrupted")
		var s = core.telemetry()
		if s.tick != stop or s.drops or s.contacts or s.p != points[stop] or s.q != poses[stop]:
			return fail("frame mismatch at %d" % stop)
		tick = stop
	frames += frame
	if endpoint(core.telemetry()) != expected:return fail("changed final state")
	return true


func check(site):
	if Route.PAD != "Estuary/beacon" or Route.title != "Beacon reach" or Route.DURATION_MS != DURATION:
		return fail("wrong route")
	if Route.EVENTS.hash() != 280074627 or route.sticks(-1) != Vector4.ZERO or route.sticks(DURATION) != Vector4.ZERO:
		return fail("changed or unbounded input")
	if Route.cues.size() != 41 or Route.cues[0][0] != 0:return fail("launch cue")
	var last = -1
	for cue in Route.cues:
		if cue[0] <= last or cue[0] >= DURATION or cue[1].strip_edges().is_empty() or cue[1].length() > 34:
			return fail("invalid guidance")
		last = cue[0]
	var index = World.for_pad(Route.PAD)
	if index != 5 or World.limit(index) != 1005. or World.map_width(index) != 2000. or Boundary.LIMIT != 255.:
		return fail("unexpected map or boundaries")
	if not site.build(core, false, index) or not site.failures.is_empty() or site.meta.pads.size() < 3:
		return fail("site, pads or probes")
	if not check_structure():return false
	var pad = site.meta.pads[2]
	var spec = Parts.spec({})
	if site.meta.seed != 198604 or pad[0] != Route.PAD or World.point(pad, 2) != START or pad[5] != 180 or spec.tilt != 25. or spec.fov != 118.:
		return fail("seed, third pad or lens")
	var start = START + Vector3.UP * maxf(0., spec.cg.y)
	var yaw = deg_to_rad(pad[5])
	core.configure(spec)
	var fc = core.controller("open", ":demo:", 1)
	if not fc.ok or not fc.active or fc.port:return fail("volatile HD firmware")
	core.reset(start, yaw)
	points.resize(DURATION + 1)
	poses.resize(DURATION + 1)
	points[0] = start
	var axis = Vector3.FORWARD.rotated(Vector3.RIGHT, deg_to_rad(spec.tilt))
	if not reference(axis, spec.camera_position, World.limit(index)):return false
	var expected = endpoint(core.telemetry())
	for at in [15026, CATCH, 85752]:
		core.reset(start, yaw)
		if not route.advance(core, 0, at) or core.telemetry().p != points[at]:
			return fail("partial run")
		if route.advance(core, 0, at + 1) or core.telemetry().tick != at:
			return fail("stale tick accepted")
	for fps in [30, 60, 120, 144, 165, 0, -1]:
		if not compare(start, yaw, expected, fps):return false
	return true


func _initialize():
	var site = World.new()
	var ok = check(site)
	core.controller("close", "", 0)
	site.free()
	if ok:print("ESTUARY_REACH PASS 2 full crossings, 3 reversals, 3 restarts, ", frames, " frames")
	quit(0 if ok else 1)
'''


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work", type=Path, help="Absolute work folder outside the source tree")
    cli.add_argument("--project", type=Path, help="Expanded import under work (default sim-bf)")
    cli.add_argument("--godot", type=Path, help="Godot 4.8 executable under work/engine by default")
    args = cli.parse_args()
    work = args.work.resolve()
    project = (args.project or work / "sim-bf").resolve()
    engine = (args.godot or work / "engine/Godot_v4.8-stable_win64_console.exe").resolve()
    if not args.work.is_absolute() or work.is_relative_to(ROOT) or not work.is_dir():
        cli.error("Use an absolute work directory outside the source tree")
    if project == work or not project.is_relative_to(work) or project.is_relative_to(ROOT):
        cli.error("The expanded import must be under work and outside the checkout")
    if not engine.is_file():
        cli.error("Specify the Godot 4.8 executable with --godot")
    for name in ("Estuary.site", ".godot/extension_list.cfg", "bin/kiln.dll", "bin/bf_flight.dll"):
        if not (project / name).is_file():
            cli.error(f"Expected {name} in the expanded virtual firmware import")
    for name in ("lines/EstuaryReach.gd", "lines/StickTape.gd", "catalog/Catalog.gd", "catalog/PartsData.gd",
                 "site/Boundary.gd", "site/World.gd"):
        path = project / name
        source = ROOT / "game" / name
        if not source.is_file() or not path.is_file() or path.read_text("utf8") != source.read_text("utf8"):
            cli.error(f"Refresh {name} in the import before testing")
    for name in ("Estuary.site", "bin/kiln.dll", "bin/bf_flight.dll"):
        with (project / name).open("rb") as src:
            digest = hashlib.sha256()
            for chunk in iter(lambda: src.read(1024 * 1024), b""):
                digest.update(chunk)
        print(name, digest.hexdigest()[:16])
    with tempfile.TemporaryDirectory(dir=work, prefix="estuary-reach-") as temp:
        folder = Path(temp)
        runner = folder / "ReachCheck.gd"
        runner.write_text(CHECK, encoding="utf8")
        env = dict(os.environ, TEMP=temp, TMP=temp, APPDATA=temp, LOCALAPPDATA=temp,
                   HOME=temp, USERPROFILE=temp)
        env.pop("KILN_SHOTS", None)
        result = subprocess.run(
            [engine, "--headless", "--audio-driver", "Dummy", "--path", project,
             "--log-file", folder / "check.log", "--script", runner],
            cwd=folder, env=env, timeout=180, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf8", errors="replace")
        print(result.stdout)
        if result.returncode or "ERROR:" in result.stdout or "ESTUARY_REACH PASS" not in result.stdout:
            raise SystemExit("Beacon reach regression failed")


if __name__ == "__main__":
    main()
