"""Fly Quay circuit through the expanded Estuary firmware build.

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
const Parts = preload("res://catalog/Catalog.gd")
const Route = preload("res://lines/EstuaryCircuit.gd")
const DURATION = 90000
const INPUT_HASH = 3892075100
const TIMES = [
	6307, 8554, 11305, 14055, 16305,
	26802, 29051, 31801, 34551, 36801,
	47298, 49547, 52297, 55047, 57297,
	67794, 70043, 72793, 75543, 77793,
]
const OFFSETS = [-100., -55., 0., 55., 100.]
const DIRECTIONS = [Vector3.FORWARD, Vector3.RIGHT, Vector3.BACK, Vector3.LEFT]
const HOOPS = {51097: -24., 53497: 24.}
const BENDS = [21553, 42049, 62546, 83048]
const UNEVEN = [7, 18, 31, 11, 3, 47, 19, 12, 21]
const HOME = Vector3(-200., 6.5, 160.)

var core = KilnCore.new()
var route = Route.new()
var trace = PackedVector3Array()
var poses: Array[Quaternion] = []
var frames = 0


func fail(reason):
	printerr("Quay circuit failed at ", core.telemetry().tick, " ms, ", reason)
	return false


func gate(i, before, state, lens):
	var side = floori(i / 5.)
	var forward = DIRECTIONS[side]
	var right = DIRECTIONS[(side + 1) % 4]
	var centre = Vector3.UP * 6.5 - right * 200. + forward * OFFSETS[i % 5]
	if (before - centre).dot(forward) >= 0. or (state.p - centre).dot(forward) < 0.:
		return fail("wrong crossing time or direction at opening %d" % (i + 1))
	if state.p.distance_to(centre) > .05 or absf(state.v.dot(forward) - 20.) > .12:
		return fail("off the line or pace at opening %d" % (i + 1))
	if lens.dot(forward) < .9998:
		return fail("camera lost the next frame")
	# Missing structures cannot pass simply by leaving the whole lane empty.
	if core.sweep(centre, centre + Vector3.UP * 4.8, 0.) >= 0.:
		return fail("overhead obstruction")
	if core.sweep(centre, centre + Vector3.UP * 14.5, 0.) < 0.:
		return fail("no overhead structure at opening %d" % (i + 1))
	return true


func hoop(z, before, state):
	# The two Beacon lock rings flank the central span. The line passes
	# through the lower half of each, above a solid sill and below the rim.
	var line = Vector3(200., 6.5, z)
	if before.z >= z or state.p.z < z or state.p.distance_to(line) > .05:
		return fail("missed Beacon lock hoop at z=%d" % z)
	if core.sweep(line, Vector3(200., .5, z), 0.) < 0. or core.sweep(line, Vector3(200., 25., z), 0.) < 0.:
		return fail("missing Beacon lock rim")
	return true


func bend(i, state):
	var forward = DIRECTIONS[i]
	var right = DIRECTIONS[(i + 1) % 4]
	var centre = (forward - right) * (165. + 35. / sqrt(2.)) + Vector3.UP * 6.5
	var tangent = (forward + right).normalized()
	if state.p.distance_to(centre) > .4 or state.v.normalized().dot(tangent) < .998:
		return fail("missed right turn %d" % (i + 1))
	if (state.q * Vector3.UP).dot((right - forward).normalized()) < .25:
		return fail("missing inward bank")
	return true


func reference(axis):
	# No use of StickTape.advance or the game's playback scheduler here.
	var index = 0
	var opening = 0
	var impact = 0.
	var distance = 0.
	for t in DURATION:
		if index + 1 < route.EVENTS.size() and route.EVENTS[index + 1][0] == t:
			index += 1
		var sticks = route.EVENTS[index][1]
		var d = core.sample(.001, false, sticks, t == 300)
		if not d.ok or d.sticks != sticks or route.sticks(t) != sticks or d.armed != (t >= 300):
			return fail("software input or arm")
		core.tick(.001, d.sticks, d.armed, false)
		var s = core.telemetry()
		if not s.firmware or s.tick != t + 1 or s.drops or s.contacts or (t >= 400 and not s.armed):
			return fail("firmware, clock or collision")
		if not s.p.is_finite() or not s.v.is_finite() or not s.q.is_finite():
			return fail("nonfinite pose")
		if s.control_lag or s.camera_lag or s.camera_q != s.q or s.camera_p != s.p:
			return fail("delayed demonstration")
		if s.peak > .4 or (t >= 475 and s.impact > impact):
			return fail("contact after launch support")
		impact = s.impact
		var radius = 4.8 if t >= 3000 else .20
		if t >= 800 and core.sweep(trace[t], s.p, radius) >= 0.:
			return fail("lost clearance at %s" % s.p)
		# Signed distance to the square with corners at (+/-165, +/-165).
		var dx = absf(s.p.x) - 165.
		var dz = absf(s.p.z) - 165.
		var r = Vector2(maxf(dx, 0.), maxf(dz, 0.)).length() + minf(maxf(dx, dz), 0.)
		if absf(r - 35.) > .30 or (t >= 4500 and absf(s.p.y - 6.5) > .06):
			return fail("outside the rounded course")
		var lens = s.camera_q * axis
		if lens.y < -.39 or lens.y > .60:
			return fail("excessive camera pitch")
		if opening < TIMES.size() and s.tick == TIMES[opening]:
			if not gate(opening, trace[t], s, lens):return false
			opening += 1
		if s.tick in HOOPS and not hoop(HOOPS[s.tick], trace[t], s):return false
		if s.tick in BENDS and not bend(BENDS.find(s.tick), s):return false
		var delta = s.p - trace[t]
		distance += Vector2(delta.x, delta.z).length()
		trace[s.tick] = s.p
		poses[s.tick] = s.q
	var end = core.telemetry()
	if index + 1 != route.EVENTS.size() or opening != 20 or absf(distance - (1320. + TAU * 35.)) > 3.:
		return fail("incomplete circuit")
	if end.p.distance_to(HOME) > .01 or end.v.length() > .01 or (end.q * Vector3.FORWARD).z > -.999:
		return fail("missed north-facing stop over Foundry quay")
	print("REFERENCE ", DURATION, " ms, ", distance, " horizontal m, end ", end.p, " v ", end.v)
	return true


func endpoint(s):
	return [s.p, s.q, s.v, s.rates, s.rpm, s.motor, s.volts, s.amps, s.mah, s.soc, s.peak, s.armed]


func play(start, expected, fps):
	core.reset(start, 0.)
	var t = 0
	var frame = 0
	while t < DURATION:
		frame += 1
		var step = 47 if fps == 0 else UNEVEN[(frame - 1) % UNEVEN.size()]
		var stop = mini(DURATION, roundi(1000. * frame / fps) if fps > 0 else t + step)
		if not route.advance(core, t, stop):return fail("interrupted playback")
		var s = core.telemetry()
		if s.tick != stop or s.p != trace[stop] or s.q != poses[stop] or s.drops or s.contacts:
			return fail("different pose at %s" % stop)
		t = stop
		frames += 1
	if endpoint(core.telemetry()) != expected:return fail("different final state")
	return true


func check(site):
	if route.PAD != "Estuary/foundry" or route.title != "Quay circuit" or route.DURATION_MS != DURATION:
		return fail("wrong route")
	if route.EVENTS.hash() != INPUT_HASH or route.sticks(-1) != Vector4.ZERO or route.sticks(DURATION) != Vector4.ZERO:
		return fail("changed or unbounded tape")
	if route.cues.size() != 32 or route.cues[0][0] != 0:return fail("no launch cue")
	var last = -1
	for cue in route.cues:
		if cue[0] <= last or cue[0] >= DURATION or cue[1].strip_edges().is_empty() or cue[1].length() > 34:
			return fail("invalid guidance")
		last = cue[0]
	if not site.build(core, false, World.for_pad(route.PAD)) or not site.failures.is_empty():
		return fail("site load or probes")
	var pad = site.meta.pads[0]
	var spec = Parts.spec({})
	if site.meta.seed != 198604 or pad[0] != route.PAD or pad[5] != 0 or spec.tilt != 25.:
		return fail("wrong seed, pad, yaw or camera tilt")
	var start = World.point(pad, 2) + Vector3.UP * maxf(0., spec.cg.y)
	core.configure(spec)
	var fc = core.controller("open", ":demo:", 1)
	if not fc.ok or not fc.active or fc.port:return fail("virtual HD firmware unavailable")
	core.reset(start, 0.)
	trace.resize(DURATION + 1)
	poses.resize(DURATION + 1)
	trace[0] = start
	if not reference(Vector3.FORWARD.rotated(Vector3.RIGHT, deg_to_rad(spec.tilt))):return false
	var expected = endpoint(core.telemetry())
	for at in [21557, 72793]:
		core.reset(start, 0.)
		if not route.advance(core, 0, at) or core.telemetry().p != trace[at]:
			return fail("interrupted run")
		if route.advance(core, 0, at + 1) or core.telemetry().tick != at:
			return fail("accepted a stale clock")
	for fps in [30, 60, 120, 144, 0, -1]:
		if not play(start, expected, fps):return false
	return true


func _initialize():
	var site = World.new()
	var ok = check(site)
	core.controller("close", "", 0)
	site.free()
	if ok:print("ESTUARY_CIRCUIT PASS 20 spans, 2 hoops, 4 bends, 2 restarts, ", frames, " frame checks")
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
    for name in ("lines/EstuaryCircuit.gd", "lines/StickTape.gd", "catalog/Catalog.gd", "catalog/PartsData.gd"):
        path = project / name
        if not path.is_file() or path.read_text("utf8") != (ROOT / "game" / name).read_text("utf8"):
            cli.error(f"Refresh {name} in the import before testing")
    for name in ("Estuary.site", "bin/kiln.dll", "bin/bf_flight.dll"):
        with (project / name).open("rb") as src:
            digest = hashlib.sha256()
            for chunk in iter(lambda: src.read(1024 * 1024), b""):
                digest.update(chunk)
        print(name, digest.hexdigest()[:16])
    with tempfile.TemporaryDirectory(dir=work, prefix="estuary-circuit-") as temp:
        folder = Path(temp)
        runner = folder / "CircuitCheck.gd"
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
        if result.returncode or "ERROR:" in result.stdout or "ESTUARY_CIRCUIT PASS" not in result.stdout:
            raise SystemExit("Quay circuit regression failed")


if __name__ == "__main__":
    main()
