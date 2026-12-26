"""Fly Harbour run through the expanded Estuary firmware build.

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
const FlightDemo = preload("res://FlightDemo.gd")
const Route = preload("res://lines/HarbourRun.gd")
const DURATION = 171500
const START = Vector3(200., .072, 900.)
const HOME = Vector3(200., 6.5, 900.)
const CATCH = 76500
const OLD_EDGES = [19458, 58803, 99111, 138861]
const UNEVEN = [47, 3, 28, 1, 10, 17, 60, 4, 21, 11]
# World z, northbound tick, southbound tick, measured underside at x = 200.
# The hoops have a raised sill beneath the flight line.
const OPENINGS = [
	[782., 8654, 149972, 15.5],
	[750., 9885, 148699, 15.5],
	[718., 11116, 147427, 15.5],
	[100., 35611, 122559, 15.415],
	[55., 37196, 120952, 13.495],
	[24., 38287, 119844, 22.655],
	[0., 39132, 118987, 14.15],
	[-24., 39977, 118130, 22.655],
	[-55., 41068, 117023, 13.495],
	[-100., 42653, 115416, 15.415],
	[-720., 67224, 90602, 15.49],
	[-738., 67916, 89902, 15.],
	[-756., 68609, 89201, 15.49],
]
const TURNS = {
	78889: Vector3(199.986, 11.365, -951.641),
	160277: Vector3(199.964, 8.746, 953.520),
}

var core = KilnCore.new()
var route = Route.new()
var points = PackedVector3Array()
var poses: Array[Quaternion] = []
var frames = 0
# Interruptions during either turn can change a later motor command if the
# virtual controller keeps history. Check the first affected milliseconds.
const CUTS = [76400, CATCH, 158600]
const EARLY = 2200
var startup = []


func fail(reason):
	printerr("Harbour run failed at ", core.telemetry().tick, " ms, ", reason)
	return false


func structure():
	# Check beyond the turnaround too, on both newly added straight lanes.
	for direction in [-1., 1.]:
		var start = Vector3(200., 6.5, 560. * direction)
		var finish = Vector3(200., 6.5, 984. * direction)
		if core.sweep(start, finish, 5.5) >= 0.:
			return fail("blocked outer lane toward z=%d" % finish.z)
	for row in OPENINGS:
		var c = Vector3(200., 6.5, row[0])
		var top = core.sweep(c, c + Vector3.UP * 26., 0.)
		var floor_hit = core.sweep(c, c + Vector3.DOWN * 9., 0.)
		var sill = 1.145 if absf(c.z) == 24. else 0.
		if top < 0. or absf(c.y + 26. * top - row[3]) > .035:
			return fail("wrong overhead at z=%d" % c.z)
		if floor_hit < 0. or absf(c.y - 9. * floor_hit - sill) > .035:
			return fail("missing deck or hoop sill at z=%d" % c.z)
	return true


func crossing(z, before, s, lens):
	var north = s.tick <= 74543
	var sign_z = -1. if north else 1.
	if sign_z * (before.z - z) >= 0. or sign_z * (s.p.z - z) < 0.:
		return fail("missed plane at z=%d" % z)
	if absf(z) == 900.:
		if sign_z * s.v.z < 17.:return fail("outer plane too slow")
		return true
	var speed = 28.4 if north else 28.
	if z > 600.:speed = 26. if north else 25.15
	if z < -600.:speed = 26. if north else 25.7
	if absf(sign_z * s.v.z - speed) > .06 or sign_z * lens.z < .93:
		return fail("crossing speed or lens alignment")
	if absf(s.p.x - 200.) > .02 or absf(s.p.y - 6.5) > .04:
		return fail("off centre at z=%d" % z)
	return true


func history(t, ms, angle, distance):
	var a = core.past_pose(0)
	var b = core.past_pose(ms)
	if a.origin != points[t] or b.origin != points[t - ms]:
		return fail("incorrect past position")
	var q = a.basis.get_rotation_quaternion().inverse() * b.basis.get_rotation_quaternion()
	var degrees = rad_to_deg(2. * atan2(Vector3(q.x, q.y, q.z).length(), absf(q.w)))
	if absf(degrees - angle) > .02 or absf(a.origin.distance_to(b.origin) - distance) > .002:
		return fail("incorrect %d ms delay example" % ms)
	return true


func reference(axis, offset, limit):
	# Use the stock software input and virtual controller for every 1 ms step.
	# The other clocks below use the game's advance() method independently.
	var gates = {74543: -900., 83218: -900., 155046: 900.}
	var ahead = {}
	for row in OPENINGS:
		for at in [row[1], row[2]]:
			gates[at] = row[0]
			ahead[at - 1000] = Vector3(200., 6.5, row[0])
	var event = 0
	var passed = 0
	var old_edges = []
	var outside = Boundary.outside(START, 505.)
	var old_ticks = 0
	var impact = 0.
	var travel = 0.
	var drift = 0.
	var north = START.z
	var south = START.z
	var min_alignment = 1.
	var used = 0.
	var low = 26.
	for t in DURATION:
		if event + 1 < Route.EVENTS.size() and Route.EVENTS[event + 1][0] == t:
			event += 1
		var sticks = Route.EVENTS[event][1]
		if t == Route.EVENTS[event][0] or t % 100 == 0:
			if route.sticks(t) != sticks:return fail("stick lookup")
		var sample = core.sample(.001, false, sticks, t == 300)
		if not sample.ok or sample.sticks != sticks or sample.armed != (t >= 300):
			return fail("software input or arming")
		core.tick(.001, sample.sticks, sample.armed, false)
		var s = core.telemetry()
		if not s.firmware or s.tick != t + 1 or s.contacts or s.drops or (t >= 400 and not s.armed):
			return fail("firmware, clock or collision")
		if not s.p.is_finite() or not s.v.is_finite() or not s.q.is_finite():
			return fail("nonfinite pose")
		if s.camera_lag or s.control_lag or s.camera_p != s.p or s.camera_q != s.q:
			return fail("unexpected delay")
		if not is_finite(s.mah) or not is_finite(s.volts) or not is_finite(s.soc):
			return fail("nonfinite battery reading")
		if s.mah < used or s.volts < 21. or s.soc < .20 or absf(s.soc + s.mah / 1300. - 1.) > .00001:
			return fail("stock pack reserve, voltage or charge continuity")
		used = s.mah
		low = minf(low, s.volts)
		if Boundary.outside(s.p, limit) or not Boundary.cue(s.p, s.v, limit).is_empty():
			return fail("harbour boundary or warning")
		var old = Boundary.outside(s.p, 505.)
		if old != outside:old_edges.append(s.tick)
		outside = old
		if old:old_ticks += 1
		var before = points[t]
		if s.tick == 1633 and (before.z < 900. or s.p.z >= 900.):
			return fail("did not leave the launch plane on time")
		if s.peak > .40 or (t >= 450 and s.impact > impact):
			return fail("contact after launch")
		var radius = 5.30 if t >= 3000 else .20
		if t >= 800 and core.sweep(before, s.p, radius) >= 0.:
			return fail("clearance at %s" % s.p)
		impact = s.impact
		if s.tick <= EARLY or s.tick == 15000:startup.append(s)
		points[s.tick] = s.p
		poses[s.tick] = s.q
		travel += before.distance_to(s.p)
		if t >= DURATION - 1000:drift += before.distance_to(s.p)
		north = minf(north, s.p.z)
		south = maxf(south, s.p.z)
		var lens = s.camera_q * axis
		if lens.y < -.51 or lens.y > .57:return fail("camera pitch")
		if s.tick in ahead:
			# The flight line should be visible one second before each opening.
			var eye = s.camera_p + s.camera_q * offset
			var target = ahead[s.tick]
			min_alignment = minf(min_alignment, lens.dot(eye.direction_to(target)))
			if min_alignment < .93 or core.sweep(eye, target, .05) >= 0.:
				return fail("obscured opening")
		var outbound = s.tick >= 4000 and s.tick <= 74543
		var returning = s.tick >= 83218 and s.tick <= 155046
		if outbound or returning:
			var along = -s.v.z if outbound else s.v.z
			if absf(s.p.x - 200.) > .1 or absf(s.p.y - 6.5) > .1 or along < 11.:
				return fail("interrupted straight")
			if absf(s.p.z) <= 835. and (along < 24. or along > 29.):
				return fail("unexpected cruise speed")
		if s.tick in gates:
			if not crossing(gates[s.tick], before, s, lens):return false
			passed += 1
		if s.tick in TURNS:
			if s.p.distance_to(TURNS[s.tick]) > .035 or absf(s.v.z) > .02 or absf(s.v.x) < 5.:
				return fail("missed banked reversal")
		if s.tick == CATCH:
			if lens.x > -.97 or s.v.z > -14.:return fail("pier turn")
			if not history(s.tick, 15, 4.629, .22932):return false
			if not history(s.tick, 35, 10.802, .53598):return false
			if not history(s.tick, 120, 36.876, 1.84894):return false
		if s.tick == 158600:
			if lens.x < .90 or s.v.z < 9.:return fail("dry dock turn")
			if not history(s.tick, 35, 7.100, .34340):return false
		if s.tick == 39132 and not history(s.tick, 35, .0021, .99463):return false
		if s.tick == 118987 and not history(s.tick, 35, .0101, .98003):return false
	if old_edges != OLD_EDGES or old_ticks != 92405:
		return fail("old 505 m boundary transitions %s" % [old_edges])
	if absf(north + 951.641) > .03 or absf(south - 953.520) > .03:
		return fail("wrong outer reach")
	if event + 1 != Route.EVENTS.size() or passed != 29 or absf(travel - 3833.11) > .15:
		return fail("incomplete tape or path")
	var end = core.telemetry()
	if end.p.distance_to(HOME) > .01 or end.v.length() > .01 or drift > .015 or (end.q * Vector3.FORWARD).z > -.999:
		return fail("missed the north-facing hover")
	if absf(used - 975.312) > .05 or absf(low - 21.431) > .005:
		return fail("stock energy budget changed")
	print("HARBOUR ", travel, " m, z ", north, " to ", south, ", ", old_ticks, " ms beyond 505 m")
	print("SIGHTLINES ", ahead.size(), ", worst angle ", rad_to_deg(acos(min_alignment)), " deg")
	print("FINISH ", end.p, " speed ", end.v.length(), " m/s, ", used, " mAh, ", low, " V minimum")
	return true


func endpoint(s):
	return [s.p, s.q, s.v, s.rates, s.rpm, s.drive, s.motor, s.volts, s.amps, s.mah, s.soc, s.peak, s.armed]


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


# Run the game's restart and advance paths with only sound and drawing inert.
class Silent:
	func reset(_host):pass
	func queue_redraw():pass


class Viewer:
	var core
	var spec
	var site
	var fc
	var page = "demo"
	var feed = Silent.new()
	var deck = Silent.new()
	var glyphs = {"texture": null}
	var state
	var sampled
	var osd_clock
	var pending_hold
	var arm_edge
	var arm_repeated
	var flight_clock
	var last_us

	func _stop_sound():pass
	func _start_sound():pass
	func pilot_view():pass
	func render_flight(_duration, _start, _finish):pass


func interruptions(site, pad, spec, fc, expected):
	var sim = Viewer.new()
	sim.core = core
	sim.site = site
	sim.spec = spec
	sim.fc = fc
	var demo = FlightDemo.new()
	demo.attach(sim)
	demo.index = 3
	demo.run = route
	demo.pad_id = site.meta.pads.find(pad)
	demo.closed = false
	demo.restart()
	for at in CUTS:
		demo.advance_to(at)
		if not demo.problem.is_empty() or sim.state.p != points[at] or sim.state.q != poses[at]:
			return fail("wrong pose before restart at %d" % at)
		if route.advance(core, 0, at + 1) or core.telemetry().tick != at:
			return fail("accepted a stale playback clock")
		demo.restart()
		if demo.tick != 0 or sim.state.tick != 0 or sim.state.armed:
			return fail("incorrect restart at %d" % at)
		var first = {}
		for sample in startup:
			var ms = sample.tick
			demo.advance_to(ms)
			if not demo.problem.is_empty() or demo.tick != ms or sim.state.tick != ms:
				return fail("interrupted startup after restart at %d" % at)
			for key in sample:
				if not first.has(key) and sample[key] != sim.state[key]:
					first[key] = ms
			if ms == 1174 or ms == 1888:
				if sim.state.drive != sample.drive:
					printerr("Restart at ", at, " drive at ", ms, " ms ", sample.drive, " vs ", sim.state.drive)
		if not first.is_empty():
			printerr("Restart at ", at, " first change by field ", first)
			return fail("restart history changed")
	demo.advance_to(DURATION)
	if not demo.problem.is_empty() or demo.tick != DURATION or endpoint(sim.state) != expected:
		return fail("changed return hover after restart")
	return true


func check(site):
	if Route.PAD != "Estuary/drydock" or Route.title != "Harbour run" or Route.DURATION_MS != DURATION:
		return fail("wrong route")
	if Route.EVENTS.hash() != 2475047804 or route.sticks(-1) != Vector4.ZERO or route.sticks(DURATION) != Vector4.ZERO:
		return fail("changed or unbounded input")
	if Route.cues.size() != 51 or Route.cues[0][0] != 0:return fail("launch cue")
	var last = -1
	for cue in Route.cues:
		if cue[0] <= last or cue[0] >= DURATION or cue[1].strip_edges().is_empty() or cue[1].length() > 34:
			return fail("invalid guidance")
		last = cue[0]
	var index = World.for_pad(Route.PAD)
	if index != 5 or World.limit(index) != 1005. or World.map_width(index) != 2000. or Boundary.LIMIT != 255.:
		return fail("unexpected map or boundaries")
	if not site.build(core, false, index) or not site.failures.is_empty():
		return fail("site, pads or probes")
	if not structure():return false
	var pads = site.meta.pads.filter(func(row):return row[0] == Route.PAD)
	if pads.size() != 1:return fail("dry dock launch")
	var pad = pads[0]
	var spec = Parts.spec({})
	if site.meta.seed != 198604 or World.point(pad, 2) != START or pad[5] != 0:
		return fail("seed, pad or launch orientation")
	if spec.cells != 6 or spec.capacity_mah != 1300 or not spec.hd or spec.tilt != 25. or spec.fov != 118.:
		return fail("stock pack or lens")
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
	for fps in [30, 60, 120, 144, 165, 0, -1]:
		if not compare(start, yaw, expected, fps):return false
	print("SCHEDULES ", frames, " frames matched")
	return interruptions(site, pad, spec, fc, expected)


func _initialize():
	var site = World.new()
	var ok = check(site)
	core.controller("close", "", 0)
	site.free()
	if ok:print("HARBOUR_RUN PASS 2 full crossings, 2 reversals, 3 restarts, ", frames, " frames")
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
    for name in ("FlightDemo.gd", "lines/HarbourRun.gd", "lines/StickTape.gd", "catalog/Catalog.gd", "catalog/PartsData.gd",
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
    with tempfile.TemporaryDirectory(dir=work, prefix="harbour-run-") as temp:
        folder = Path(temp)
        runner = folder / "HarbourCheck.gd"
        runner.write_text(CHECK, encoding="utf8")
        env = dict(os.environ, TEMP=temp, TMP=temp, APPDATA=temp, LOCALAPPDATA=temp,
                   HOME=temp, USERPROFILE=temp)
        env.pop("KILN_SHOTS", None)
        result = subprocess.run(
            [engine, "--headless", "--audio-driver", "Dummy", "--path", project,
             "--log-file", folder / "check.log", "--script", runner],
            cwd=folder, env=env, timeout=240, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf8", errors="replace")
        print(result.stdout)
        if result.returncode or "ERROR:" in result.stdout or "HARBOUR_RUN PASS" not in result.stdout:
            raise SystemExit("Harbour run regression failed")


if __name__ == "__main__":
    main()
