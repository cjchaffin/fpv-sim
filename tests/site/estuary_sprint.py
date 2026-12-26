"""Check Fan sprint in an isolated copy of the virtual host and Estuary mesh.

Run with Python 3.10+ and an expanded Windows firmware project under work.
The test never loads the main game scene or opens a radio or pilot profile.
"""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[2]
FILES = (
    'kiln.gdextension', '.godot/extension_list.cfg', 'bin/kiln.dll', 'bin/bf_flight.dll',
    'catalog/PartsData.gd', 'catalog/Catalog.gd', 'lines/StickTape.gd',
    'lines/EstuarySprint.gd', 'Estuary.site',
)

CHECK = r'''
extends SceneTree
# This isolated check deliberately loads only the stock spec, virtual host,
# tape and collision data. The public map picker can be tested separately.
const Parts = preload("res://catalog/Catalog.gd")
const Line = preload("res://lines/EstuarySprint.gd")
const SPANS = [-100., -55., 0., 55., 100., 100., 55., 0., -55., -100.]
const TIMES = [3499, 4949, 6710, 8471, 9907, 15891, 17418, 19204, 20974, 22416]
const IRREGULAR = [47, 3, 28, 1, 10, 17, 60, 4, 21, 11]
var core = KilnCore.new()
var route = Line.new()
var start: Vector3
var yaw: float
var points = PackedVector3Array()
var frames = 0
var draws = 0
var cached = 0

func fail(message):
	printerr("Fan sprint failed at ", core.telemetry().tick, " ms, ", message)
	return false

func geometry():
	var f = FileAccess.open("res://Estuary.site", FileAccess.READ)
	if not f or f.get_buffer(4).get_string_from_ascii() != "KFP3": return false
	var meta_len = f.get_32()
	if meta_len < 2 or meta_len > 8388608 or meta_len+12 > f.get_length(): return false
	var meta = JSON.parse_string(f.get_buffer(meta_len).get_string_from_utf8())
	if not meta is Dictionary or not meta.get("pads") is Array: return false
	var pads = meta.pads.filter(func(p): return p[0] == Line.PAD)
	if pads.size() != 1: return false
	var pad = pads[0]
	start = Vector3(pad[2], pad[3], pad[4])
	yaw = deg_to_rad(pad[5])
	if start != Vector3(-160, .072, -200) or pad[5] != 90: return false
	core.begin_site()
	var batches = f.get_32()
	if batches == 0 or batches > 65536: return false
	for i in batches:
		var label_length = f.get_32()
		if label_length == 0 or label_length > 128: return false
		f.seek(f.get_position()+label_length)
		var n = f.get_32()
		var count = f.get_32()
		var solid = f.get_32()
		if n < 3 or count < 3 or solid > count or f.get_position()+48*n+4*count > f.get_length(): return false
		var pos = f.get_buffer(12*n).to_vector3_array()
		f.seek(f.get_position()+36*n)
		if not core.surface(pos, f.get_buffer(4*count).to_int32_array(), solid): return false
	if f.get_position() != f.get_length() or core.bake() < 1 or not core.finish_site(true): return false
	# Positive controls catch an empty tree or a missing overhead beam.
	for x in [-100., -55., 0., 55., 100.]:
		var a = Vector3(x, 6.5, -200)
		var roof = 14.15 if x == 0. else (13.495 if absf(x) == 55. else 15.415)
		if absf(a.y+12.*core.sweep(a, a+Vector3.UP*12., 0.)-roof) > .02: return false
		if absf(a.y-8.*core.sweep(a, a+Vector3.DOWN*8., 0.)) > .05: return false
	return true

func reference():
	core.reset(start, yaw)
	points.append(start)
	var event = 0
	var gate = 0
	var impact = 0.
	var travel = 0.
	var last_second = 0.
	var fastest = 0.
	for t in Line.DURATION_MS:
		if event+1 < Line.EVENTS.size() and Line.EVENTS[event+1][0] == t: event += 1
		var sticks = Line.EVENTS[event][1]
		if route.sticks(t) != sticks: return fail("hold boundary")
		var sample = core.sample(.001, false, sticks, t == 300)
		if not sample.ok or sample.armed != (t >= 300) or sample.sticks != sticks: return fail("arm or input")
		core.tick(.001, sample.sticks, sample.armed, false)
		var s = core.telemetry()
		if not s.firmware or s.tick != t+1 or s.contacts or s.drops or (t >= 400 and not s.armed):
			return fail("firmware, arming, time or contact")
		if not s.p.is_finite() or not s.q.is_finite() or not s.v.is_finite(): return fail("pose")
		var prev = points[t]
		# Let the feet clear the start, then sweep every millisecond.
		var r = 5.7 if t >= 2500 else .20
		if s.peak > .40 or (t >= 450 and s.impact > impact) or (t >= 600 and core.sweep(prev, s.p, r) >= 0):
			return fail("clearance at %s" % s.p)
		impact = s.impact
		points.append(s.p)
		var delta = prev.distance_to(s.p)
		travel += delta
		if t >= Line.DURATION_MS-1000: last_second += delta
		fastest = maxf(fastest, s.v.length())
		if t >= 2500 and (absf(s.p.z+200.) > .5 or absf(s.p.y-6.5) > .65):
			return fail("off centre")
		if s.tick == 12961 and (absf(s.p.x-163.02) > .1 or absf(s.v.x) > .05):
			return fail("east turnaround")
		if s.tick == 10900:
			var old = core.past_pose(35)
			var angle = rad_to_deg(old.basis.get_rotation_quaternion().angle_to(s.q))
			if old.origin != points[10865] or old.origin.distance_to(s.p) < .9 or angle < 10.: return fail("yaw preview")
			print("TURN ", s.tick, ", 35 ms ", old.origin.distance_to(s.p), " m, ", angle, " deg")
		if gate < SPANS.size():
			var direction = 1. if gate < 5 else -1.
			var x = SPANS[gate]
			if direction*(prev.x-x) < 0 and direction*(s.p.x-x) >= 0:
				var lens = s.q*Vector3.FORWARD.rotated(Vector3.RIGHT, deg_to_rad(25.))
				if absi(s.tick-TIMES[gate]) > 1 or direction*s.v.x < 26. or direction*lens.x < .89:
					return fail("span %d speed, view or time" % gate)
				print("PASSAGE ", s.tick, " ", s.p, " ", s.v.x, " m/s")
				gate += 1
	var end = core.telemetry()
	print("PATH ", travel, " m, peak ", fastest, " m/s, last second ", last_second, " m")
	print("FINISH ", end.p, " ", end.v.length(), " m/s")
	if gate != 10 or event != Line.EVENTS.size()-1: return fail("missed span or event")
	if end.p.distance_to(Vector3(-160, 6.5, -200)) > .1 or last_second > .04 or end.v.length() > .025:
		return fail("missed hover")
	if (end.q*Vector3.FORWARD).x < .999 or (end.q*Vector3.UP).y < .999: return fail("finish heading")
	return true

func state(s):
	return [s.p, s.q, s.v, s.rates, s.rpm, s.motor, s.volts, s.amps, s.mah, s.soc, s.peak, s.armed]

func playback(hz, expected):
	core.reset(start, yaw)
	var frame = 0
	var tick = 0
	var clock = 1.
	while tick < Line.DURATION_MS:
		frame += 1
		var stop = tick+47
		if hz > 0: stop = roundi(1000.*frame/hz)
		elif hz == -1: stop = tick+IRREGULAR[(frame-1)%IRREGULAR.size()]
		stop = mini(stop, Line.DURATION_MS)
		if not route.advance(core, tick, stop): return fail("playback")
		var s = core.telemetry()
		if s.tick != stop or s.p != points[stop] or s.contacts or s.drops or not s.firmware:
			return fail("schedule %d frame %d" % [hz, frame])
		clock += (stop-tick)*.001
		if hz == 165 and clock >= .0333:
			clock = fmod(clock, .0333)
			# Match the HD preview cadence. A second read must never redraw
			# unchanged cells or disturb the flight.
			var image = core.osd_delta(1280, 720, draws == 0)
			if image.is_empty(): cached += 1
			elif image.size() == 1280*720*4: draws += 1
			else: return fail("HD OSD size")
			if not core.osd_delta(1280, 720, false).is_empty(): return fail("unnecessary OSD redraw")
		tick = stop
	if state(core.telemetry()) != expected: return fail("different final state")
	frames += frame
	return true

func check():
	if Line.PAD != "Estuary/loft" or Line.DURATION_MS != 27600 or Line.EVENTS.hash() != 3710460867:
		return fail("stale pad, duration or tape")
	var last = -1
	if Line.title != "Fan sprint" or Line.cues.is_empty() or Line.cues[0][0] != 0:
		return fail("missing title or initial cue")
	for cue in Line.cues:
		if cue[0] <= last or cue[0] >= Line.DURATION_MS or cue[1].strip_edges().is_empty():
			return fail("cue order or text")
		last = cue[0]
	if not geometry(): return fail("Estuary launch or bridge collision data")
	var spec = Parts.spec({})
	core.configure(spec)
	start += Vector3.UP*maxf(0., spec.cg.y)
	var fc = core.controller("open", ":demo:", 1)
	if not fc.ok or not fc.active or fc.port: return fail("virtual HD firmware")
	if not reference(): return false
	var expected = state(core.telemetry())
	# Leave one restart mid-yaw and the other midway through a return under the deck.
	for stop in [10900, 19204]:
		core.reset(start, yaw)
		if not route.advance(core, 0, stop) or core.telemetry().p != points[stop]:
			return fail("interrupt point")
	for hz in [30, 60, 120, 144, 165, 0, -1]:
		if not playback(hz, expected): return false
	if draws == 0 or cached == 0: return fail("OSD delta coverage")
	print("OSD ", draws, " updated, ", cached, " unchanged")
	print("ESTUARY_SPRINT PASS 10 passages, ", frames, " scheduled samples, 2 interrupted runs")
	return true

func _initialize():
	var ok = check()
	core.controller("close", "", 0)
	quit(0 if ok else 1)
'''

def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('work', type=Path, help='Absolute local scratch folder outside the checkout')
    parser.add_argument('--project', type=Path, help='Expanded firmware project under work')
    parser.add_argument('--godot', type=Path, help='Godot 4.8 console executable')
    args = parser.parse_args()
    work = args.work.resolve()
    project = (args.project or work / 'sim-bf').resolve()
    godot = (args.godot or work / 'engine/Godot_v4.8-stable_win64_console.exe').resolve()
    if not args.work.is_absolute() or not work.is_dir() or work.is_relative_to(ROOT):
        parser.error('Use an absolute work directory outside the source tree')
    if project == work or not project.is_relative_to(work) or project.is_relative_to(ROOT):
        parser.error('Use an expanded project under work and outside the source tree')
    if not godot.is_file():
        parser.error('Godot missing, specify a 4.8 executable with --godot')
    for name in FILES:
        if not (project / name).is_file():
            parser.error(f'Missing {name} in the expanded project')
    tape = Path('lines/EstuarySprint.gd')
    if (project / tape).read_text('utf8') != (ROOT / 'game' / tape).read_text('utf8'):
        parser.error('Refresh EstuarySprint.gd before checking the imported tape')

    with tempfile.TemporaryDirectory(dir=work, prefix='estuary-sprint-') as temp:
        folder = Path(temp)
        for name in FILES:
            dest = folder / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(project / name, dest)
            if name.endswith(('.site', '.dll')) or name == tape.as_posix():
                print(name, hashlib.sha256(dest.read_bytes()).hexdigest()[:16])
        (folder / 'project.godot').write_text(
            'config_version=5\n[application]\nconfig/name="EstuarySprintFixture"\n',
            encoding='utf8')
        script = folder / 'SprintCheck.gd'
        script.write_text(CHECK, encoding='utf8')
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('KILN_', 'GODOT_'))}
        env.update(TEMP=temp, TMP=temp, APPDATA=temp, LOCALAPPDATA=temp,
                   USERPROFILE=temp, HOME=temp)
        result = subprocess.run(
            [godot, '--headless', '--audio-driver', 'Dummy', '--path', folder,
             '--log-file', folder / 'check.log', '--script', script],
            cwd=folder, env=env, timeout=120, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, encoding='utf8', errors='replace',
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        print(result.stdout)
        if result.returncode or 'ERROR:' in result.stdout or 'ESTUARY_SPRINT PASS' not in result.stdout:
            raise SystemExit('Fan sprint check failed')


if __name__ == '__main__':
    main()
