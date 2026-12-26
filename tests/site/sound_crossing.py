"""Replay both Sound passages using the 4 km Estuary import.

Supply the absolute, isolated work directory used by tools/build.py. The
headless check uses one volatile virtual controller and a fresh stock K5 pack
per passage. Only the isolated script runs, with no scene, editor or live inputs.
"""
import argparse
import hashlib
import math
import os
import re
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]

CHECK = r'''extends SceneTree

const World = preload("res://site/World.gd")
const Boundary = preload("res://site/Boundary.gd")
const Parts = preload("res://catalog/Catalog.gd")
const FlightDemo = preload("res://FlightDemo.gd")
const North = preload("res://lines/SoundNorth.gd")
const South = preload("res://lines/SoundSouth.gd")
const UNEVEN = [47, 3, 28, 1, 10, 17, 60, 4, 21, 11]
const EARLY = 2200

# Each opening records world z, first completed tick across that plane,
# expected forward speed, and the height of the underside on the centreline.
# Splits match departure, first_half, second_half and arrival in the survey.
const NORTH = {
	"pad": "Estuary/airfield", "title": "North passage", "fingerprint": 1812513579,
	"start": Vector3(200., .072, 1900.), "yaw": 0., "direction": -1.,
	"splits": [18406, 79639, 133572, 169800],
	"edges": [39896, 119477], "outside_ms": 90219,
	"openings": [
		[1580., 16919, 26.9, 15.19], [1540., 18406, 26.9, 15.765], [1500., 19893, 26.9, 15.19],
		[782., 48902, 25.5, 15.5], [750., 50156, 25.5, 15.5], [718., 51411, 25.5, 15.5],
		[100., 76166, 28.8, 15.415], [55., 77729, 28.8, 13.495], [24., 78805, 28.8, 22.655],
		[0., 79639, 28.8, 14.15], [-24., 80472, 28.8, 22.655],
		[-55., 81548, 28.8, 13.495], [-100., 83111, 28.8, 15.415],
		[-720., 107956, 25.2, 15.49], [-738., 108670, 25.2, 15.], [-756., 109385, 25.2, 15.49],
		[-1336., 132652, 26.1, 16.], [-1360., 133572, 26.1, 16.], [-1384., 134492, 26.1, 16.],
	],
	"arrival": 155138, "turn": 157300, "apex": 159221,
	"far": Vector3(195.5398, 10.8443, -1940.2106), "high": 11.369,
	# History rows give age in milliseconds, angular change in degrees and distance in metres.
	"history": [[15, 4.49743, .17952], [35, 10.46560, .41963], [120, 34.73492, 1.44869]],
	"centre": [35, .00274, 1.00793],
	"distance": 3899.16, "used": 986.683, "min_v": 21.37038,
	"finish": "(200.0001526, 6.4993014, -1900.0001221)",
}
const SOUTH = {
	"pad": "Estuary/gardens", "title": "South passage", "fingerprint": 163379175,
	"start": Vector3(-200., .072, -1900.), "yaw": 180., "direction": 1.,
	"splits": [21013, 80296, 134721, 169400],
	"edges": [40873, 120114], "outside_ms": 90159,
	"openings": [
		[-1522., 19743, 25.2, 15.5], [-1490., 21013, 25.2, 15.5], [-1458., 22283, 25.2, 15.5],
		[-764., 50032, 27.4, 15.], [-748., 50615, 27.4, 15.], [-732., 51199, 27.4, 15.],
		[-100., 76405, 25.7, 15.415], [-55., 78156, 25.7, 13.495], [0., 80296, 25.7, 14.15],
		[55., 82436, 25.7, 13.495], [100., 84187, 25.7, 15.415],
		[739., 109959, 26.6, 14.03], [746., 110223, 26.6, 14.25], [753., 110486, 26.6, 14.03],
		[1380., 134721, 28.2, 15.27],
	],
	"arrival": 155970, "turn": 158400, "apex": 159701,
	"far": Vector3(-201.4764, 8.6266, 1930.7271), "high": 8.747,
	"history": [[15, 3.25267, .12361], [35, 7.59430, .29000], [120, 25.07447, 1.01601]],
	"centre": [35, .01084, .89943],
	"distance": 3872.71, "used": 975.300, "min_v": 21.29085,
	"finish": "(-200.0004578, 6.5002089, 1899.9997559)",
}

var core = KilnCore.new()
var route
var plan
var duration
var points = PackedVector3Array()
var poses: Array[Quaternion] = []
var startup = []
var frames = 0


func fail(reason):
	printerr(plan.title, " failed at ", core.telemetry().tick, " ms, ", reason)
	return false


func structure():
	var x = plan.start.x
	if core.sweep(Vector3(x, 6.5, -984.), Vector3(x, 6.5, 984.), 5.30) >= 0.:
		return fail("central line blocked")
	for direction in [-1., 1.]:
		var a = Vector3(x, 6.5, direction * 970.)
		var b = Vector3(x, 6.5, direction * 1980.)
		if core.sweep(a, b, 5.5) >= 0.:return fail("outer line blocked at x=%d" % x)
	for row in plan.openings:
		var c = Vector3(x, 6.5, row[0])
		var top = core.sweep(c, c + Vector3.UP * 28., 0.)
		var bottom = core.sweep(c, c + Vector3.DOWN * 9., 0.)
		var sill = 1.145 if absf(c.z) == 24. else 0.
		if top < 0. or absf(c.y + 28. * top - row[3]) > .035:
			return fail("wrong overhead at z=%d" % c.z)
		if bottom < 0. or absf(c.y - 9. * bottom - sill) > .035:
			return fail("wrong floor or hoop sill at z=%d" % c.z)
	return true


func crossing(row, before, s, lens):
	var d = plan.direction
	var z = row[0]
	if d * (before.z - z) >= 0. or d * (s.p.z - z) < 0.:
		return fail("missed plane at z=%d" % z)
	if absf(s.p.x - plan.start.x) > .02 or absf(s.p.y - 6.5) > .04:
		return fail("off centre at z=%d" % z)
	if absf(d * s.v.z - row[2]) > .06 or d * lens.z < .93:
		return fail("wrong speed or heading at z=%d" % z)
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
	# Sample the public software-input path at 1 kHz with no display grouping.
	var gates = {}
	var ahead = {}
	var x = plan.start.x
	var direction = plan.direction
	for row in plan.openings:
		gates[row[1]] = row
		ahead[row[1] - 1000] = Vector3(x, 6.5, row[0])
	for i in 3:
		if plan.splits[i] not in gates:return fail("missing survey crossing")
	var event = 0
	var passed = 0
	var old_edges = []
	var outside = Boundary.outside(plan.start, 1005.)
	var old_ticks = 0
	var impact = 0.
	var travel = 0.
	var drift = 0.
	var reach = 0.
	var high = 0.
	var min_alignment = 1.
	var used = 0.
	var low = 26.
	var initial = core.telemetry()
	if initial.tick != 0 or initial.armed or initial.soc != 1. or initial.mah != 0.:
		return fail("each leg requires a fresh pack at rest")
	for t in duration:
		if event + 1 < route.EVENTS.size() and route.EVENTS[event + 1][0] == t:
			event += 1
		var sticks = route.EVENTS[event][1]
		if t == route.EVENTS[event][0] or t % 100 == 0:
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
			return fail("sound boundary or warning")
		var old = Boundary.outside(s.p, 1005.)
		if old != outside:old_edges.append(s.tick)
		outside = old
		if old:old_ticks += 1
		var before = points[t]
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
		if t >= duration - 1000:drift += before.distance_to(s.p)
		reach = maxf(reach, direction * s.p.z)
		high = maxf(high, s.p.y)
		var lens = s.camera_q * axis
		if lens.y < -.49 or lens.y > .57:return fail("camera pitch")
		if s.tick in ahead:
			var eye = s.camera_p + s.camera_q * offset
			var target = ahead[s.tick]
			min_alignment = minf(min_alignment, lens.dot(eye.direction_to(target)))
			if min_alignment < .93 or core.sweep(eye, target, .05) >= 0.:
				return fail("obscured opening")
		if s.tick >= 9300 and s.tick <= plan.arrival:
			var along = direction * s.v.z
			if absf(s.p.x - x) > .02 or absf(s.p.y - 6.5) > .05 or along < 12.:
				return fail("interrupted straight")
			if s.tick <= 151000 and (along < 24. or along > 29.):
				return fail("unexpected cruise speed")
		if s.tick in gates:
			if not crossing(gates[s.tick], before, s, lens):return false
			passed += 1
		if s.tick == plan.arrival:
			if direction * before.z >= 1900. or direction * s.p.z < 1900.:
				return fail("missed the 3.8 km mark")
		if s.tick == plan.apex:
			if s.p.distance_to(plan.far) > .035 or absf(s.v.z) > .02 or s.v.x < 4.4:
				return fail("missed banked reversal")
		if s.tick == plan.turn:
			if lens.x > -.85 or direction * s.v.z < 7.5:return fail("wrong view at yaw catch")
			for view in plan.history:
				if not history(s.tick, view[0], view[1], view[2]):return false
		if s.tick == plan.splits[1]:
			var view = plan.centre
			if not history(s.tick, view[0], view[1], view[2]):return false
	if old_edges != plan.edges or old_ticks != plan.outside_ms:
		return fail("old 1,005 m boundary transitions %s" % [old_edges])
	if absf(reach - absf(plan.far.z)) > .03 or absf(high - plan.high) > .02:
		return fail("wrong outer reach or climb")
	if event + 1 != route.EVENTS.size() or passed != plan.openings.size() or absf(travel - plan.distance) > .15:
		return fail("incomplete tape or path")
	var end = core.telemetry()
	var home = Vector3(x, 6.5, -plan.start.z)
	if end.p.distance_to(home) > .002 or end.v.length() > .005 or drift > .012:
		return fail("missed the hover or moved too far in the last second")
	if direction * (end.q * Vector3.FORWARD).z > -.999:
		return fail("not facing back along the lane")
	if absf(used - plan.used) > .05 or absf(low - plan.min_v) > .005:
		return fail("stock energy budget changed")
	var final_m = "(%.7f, %.7f, %.7f)" % [end.p.x, end.p.y, end.p.z]
	if final_m != plan.finish:return fail("benchmark endpoint %s" % final_m)
	print(plan.title, " ", travel, " m, z ", plan.far.z, ", ", old_ticks, " ms outside the old boundary")
	print("SIGHTLINES ", passed, ", worst angle ", rad_to_deg(acos(min_alignment)), " deg")
	print("FINISH ", final_m, " speed ", end.v.length(), " m/s, ", used, " mAh, ", low, " V minimum, drift ", drift)
	return true


func endpoint(s):
	return [s.p, s.q, s.v, s.rates, s.rpm, s.drive, s.motor, s.volts, s.amps, s.mah, s.soc, s.peak, s.armed]


func compare(start, yaw, expected, fps):
	core.reset(start, yaw)
	var tick = 0
	var frame = 0
	while tick < duration:
		var step = 47 if fps == 0 else UNEVEN[frame % UNEVEN.size()]
		frame += 1
		var stop = mini(duration, roundi(1000. * frame / fps) if fps > 0 else tick + step)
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
	demo.index = 4 if plan.direction < 0. else 5
	demo.run = route
	demo.pad_id = site.meta.pads.find(pad)
	demo.closed = false
	demo.restart()
	# Try a straight, a fast yaw, and the settled hover before a final full replay.
	for at in [plan.splits[1], plan.turn, duration - 400]:
		demo.advance_to(at)
		if not demo.problem.is_empty() or sim.state.p != points[at] or sim.state.q != poses[at]:
			return fail("wrong pose before restart at %d" % at)
		if route.advance(core, 0, at + 1) or core.telemetry().tick != at:
			return fail("accepted a stale playback clock")
		var at_rest = core.telemetry()
		demo.play_pause()
		demo.process(.075)
		demo.advance_to(at + 10)
		if not demo.paused or demo.tick != at or core.telemetry() != at_rest:
			return fail("pause advanced the virtual controller")
		demo.play_pause()
		demo.slow = true
		demo.process(.038)
		demo.slow = false
		if demo.tick != at + 19 or sim.state.p != points[at + 19] or sim.state.q != poses[at + 19]:
			return fail("half-speed resume")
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
	demo.advance_to(duration)
	if not demo.problem.is_empty() or not demo.frozen or demo.tick != duration or endpoint(sim.state) != expected:
		return fail("changed return hover after restart")
	demo.play_pause()
	if demo.frozen or demo.tick != 0 or sim.state.armed or sim.state.soc != 1.:
		return fail("replay failed to return to a fresh pack")
	return true


func run_leg(site, spec, fc, line, data):
	route = line
	plan = data
	duration = plan.splits[-1]
	if route.PAD != plan.pad or route.title != plan.title or route.DURATION_MS != duration:
		return fail("wrong route, pad or duration")
	if route.EVENTS.hash() != plan.fingerprint or route.sticks(-1) != Vector4.ZERO or route.sticks(duration) != Vector4.ZERO:
		return fail("changed or unbounded input")
	if route.cues.is_empty() or route.cues[0][0] != 0:return fail("missing launch cue")
	var last = -1
	for cue in route.cues:
		if cue[0] <= last or cue[0] >= duration or cue[1].strip_edges().is_empty() or cue[1].length() > 34:
			return fail("invalid guidance")
		last = cue[0]
	if last > duration - 1500 or not route.cues[-1][1].to_lower().contains("return"):
		return fail("missing or late return cue")
	var pads = site.meta.pads.filter(func(row):return row[0] == plan.pad)
	if pads.size() != 1 or World.for_pad(plan.pad) != 5:return fail("launch identifier")
	var pad = pads[0]
	if World.point(pad, 2) != plan.start or pad[5] != plan.yaw:
		return fail("spawn or heading")
	if not structure():return false
	var start = plan.start + Vector3.UP * maxf(0., spec.cg.y)
	var yaw = deg_to_rad(pad[5])
	core.reset(start, yaw)
	points.resize(duration + 1)
	poses.resize(duration + 1)
	points[0] = start
	startup.clear()
	var axis = Vector3.FORWARD.rotated(Vector3.RIGHT, deg_to_rad(spec.tilt))
	if not reference(axis, spec.camera_position, World.limit(5)):return false
	var expected = endpoint(core.telemetry())
	for fps in [30, 60, 120, 144, 165, 0, -1]:
		if not compare(start, yaw, expected, fps):return false
	print("SCHEDULES ", frames, " cumulative frames matched")
	return interruptions(site, pad, spec, fc, expected)


func check(site):
	plan = NORTH
	if World.limit(5) != 2005. or World.map_width(5) != 4000. or Boundary.LIMIT != 255.:
		return fail("wrong map bounds")
	if not site.build(core, false, 5) or not site.failures.is_empty() or site.meta.seed != 198604:
		return fail("site, seed, pads or probes")
	var spec = Parts.spec({})
	if spec.cells != 6 or spec.capacity_mah != 1300 or not spec.hd or spec.tilt != 25. or spec.fov != 118.:
		return fail("stock pack or lens")
	core.configure(spec)
	var fc = core.controller("open", ":demo:", 1)
	if not fc.ok or not fc.active or fc.port:return fail("volatile HD firmware")
	if not run_leg(site, spec, fc, North.new(), NORTH):return false
	return run_leg(site, spec, fc, South.new(), SOUTH)


func _initialize():
	var site = World.new()
	var ok = check(site)
	core.controller("close", "", 0)
	site.free()
	if ok:print("SOUND_CROSSING PASS 2 passages, 6 interruptions, ", frames, " frames")
	quit(0 if ok else 1)
'''


def check_endpoints(report):
    # Compare the host's seven-place metre strings to the independent native
    # contact run. Default Vector3 formatting loses too much at 1,900 m.
    native = (
        (200.00015674667097, 6.4993015238430463, -1900.0001727722422),
        (-200.00046518697198, 6.5002090726035275, 1899.9997922086641),
    )
    finished = re.findall(r"^FINISH \(([^)]+)\) speed ", report, re.M)
    if len(finished) != len(native):
        raise SystemExit("Missing a passage endpoint")
    for text, target in zip(finished, native):
        position = tuple(map(float, text.split(",")))
        if len(position) != 3 or not math.dist(position, target) <= .0001:
            raise SystemExit(f"Native endpoint differs from {text}")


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
    for name in ("FlightDemo.gd", "lines/SoundNorth.gd", "lines/SoundSouth.gd", "lines/StickTape.gd",
                 "catalog/Catalog.gd", "catalog/PartsData.gd", "site/Boundary.gd", "site/World.gd"):
        path = project / name
        source = ROOT / "game" / name
        if not source.is_file() or not path.is_file() or path.read_text("utf8") != source.read_text("utf8"):
            cli.error(f"Refresh {name} in the import before testing")
    for name in ("Estuary.site", "bin/kiln.dll", "bin/bf_flight.dll"):
        with (project / name).open("rb") as src:
            digest = hashlib.sha256()
            for chunk in iter(lambda: src.read(1024 * 1024), b""):
                digest.update(chunk)
        print(name, digest.hexdigest(), flush=True)
    # Pin inputs separately from route names and cue text. Only the event rows
    # and their terminating line feeds enter this signature.
    for name, expected in (
        ("SoundNorth.gd", "105fd6051954f22becf7334a3429f32ef004ffee908a548c26d01518d24e5b27"),
        ("SoundSouth.gd", "ce103c63ea50530410b3a3e45b7a6300749cfae9fb26e3ee24e8d3c3b2687dc9"),
    ):
        text = (project / "lines" / name).read_text("utf8")
        rows = text.partition("const EVENTS := [")[2].partition("\n]")[0].splitlines()
        events = "".join(row + "\n" for row in rows if row.startswith("\t[") and "Vector4" in row)
        if hashlib.sha256(events.encode("utf8")).hexdigest() != expected:
            cli.error(f"Unexpected stick tape in {name}")
    with tempfile.TemporaryDirectory(dir=work, prefix="sound-crossing-") as temp:
        folder = Path(temp)
        runner = folder / "SoundCheck.gd"
        runner.write_text(CHECK, encoding="utf8")
        env = dict(os.environ, TEMP=temp, TMP=temp, APPDATA=temp, LOCALAPPDATA=temp,
                   HOME=temp, USERPROFILE=temp)
        for name in list(env):
            if name.startswith("KILN_"):
                env.pop(name)
        result = subprocess.run(
            [engine, "--headless", "--audio-driver", "Dummy", "--path", project,
             "--log-file", folder / "check.log", "--script", runner],
            cwd=folder, env=env, timeout=360, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf8", errors="replace")
        print(result.stdout)
        if result.returncode or "ERROR:" in result.stdout or "SOUND_CROSSING PASS" not in result.stdout:
            raise SystemExit("Sound crossing regression failed")
        check_endpoints(result.stdout)


if __name__ == "__main__":
    main()
