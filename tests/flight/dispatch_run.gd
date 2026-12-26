extends SceneTree
## Run with dispatch_run.py. The test uses the live KilnCore flight and collision APIs.
const Parts = preload("res://catalog/Catalog.gd")
const Line = preload("res://lines/DispatchRun.gd")
const Hall = preload("res://lines/TurbineRun.gd")
const Dive = preload("res://lines/CoolingDive.gd")
# Name, crossing axis, direction, gate centre, maximum centre error in metres.
const GATES = [
	["D02", 2, -1, Vector3(158, 2.4, 156), .50],
	["Under sorter", 2, -1, Vector3(158, 2.4, 149), .45],
	["East aisle", 0, 1, Vector3(174, 2.4, 138), .60],
	["Above sorter", 2, 1, Vector3(189, 8.2, 149), .60],
	["D05 upper", 2, 1, Vector3(189, 8.2, 156), .45],
	["Clear of awning", 2, 1, Vector3(189, 8.2, 165), .50],
	["West court", 0, -1, Vector3(179, 2.45, 179), .75],
	["Trailer entry", 2, -1, Vector3(169, 2.45, 169.6), .30],
	["Trailer exit", 2, -1, Vector3(169, 2.45, 157.4), .30],
	["D03 chutes", 2, -1, Vector3(169, 2.45, 149), .40],
]
var core
var pads := {}
var reference := []
var failures := 0
var spec := Parts.spec({})

func failed(reason: String) -> bool:
	failures += 1
	printerr("FAIL ", reason)
	return false

func load_world() -> bool:
	var f := FileAccess.open("res://Northbank.site", FileAccess.READ)
	if not f or f.get_buffer(4).get_string_from_ascii() != "KFP3":
		return failed("Northbank site header")
	var meta: Dictionary = JSON.parse_string(f.get_buffer(f.get_32()).get_string_from_utf8())
	for pad in meta.pads:
		pads[pad[0]] = pad
	core.clear_site()
	for i in f.get_32():
		f.get_buffer(f.get_32())
		var n := f.get_32()
		var count := f.get_32()
		var solid := f.get_32()
		var points := f.get_buffer(n*12).to_vector3_array()
		f.seek(f.get_position()+n*36)
		var indices := f.get_buffer(count*4).to_int32_array()
		if solid:
			core.surface(points, indices, solid)
	f.close()
	var solids: int = core.bake()
	print("Site ", solids, " solid triangles, ", pads.size(), " pads")
	if solids < 40000 or not pads.has(Line.PAD):
		return failed("Dispatch geometry or pad missing")
	return true

func begin(line) -> bool:
	if not pads.has(line.PAD):
		return failed("Missing launch pad "+line.PAD)
	core.controller("close", "", 0)
	core.configure(spec)
	var fc: Dictionary = core.controller("open", ":demo:", 1)
	if not fc.active or not fc.ok or fc.port != 0 or fc.clients != 0:
		return failed("Isolated virtual controller")
	restart(line)
	return true

func restart(line):
	var pad: Array = pads[line.PAD]
	core.reset(Vector3(pad[2], pad[3]+maxf(0.,spec.cg.y), pad[4]), deg_to_rad(pad[5]))

func snapshot(s: Dictionary) -> Array:
	return [s.p, s.q, s.v, s.rates, s.rpm, s.motor, s.volts, s.amps, s.mah, s.soc]

func fly(record: bool) -> bool:
	var sticks: Array[Vector4] = Line.samples()
	if (sticks.size() != Line.DURATION_MS or Line.sticks(-1) != Vector4.ZERO
			or Line.sticks(sticks.size()) != Vector4.ZERO):
		return failed("Recording duration")
	var previous: Vector3 = core.telemetry().p
	var gate := 0
	var roll_degrees := 0.
	var up_y := 1.
	var clip_speed := 0.
	var apex := 0.
	for t in sticks.size():
		var cmd := sticks[t]
		if (not cmd.is_finite() or cmd != cmd.clamp(Vector4(-1,-1,-1,0),Vector4.ONE)
				or Line.arm_edge(t) != (t == 300) or (record and cmd != Line.sticks(t))):
			return failed("Invalid stick sample at %d" % t)
		var d: Dictionary = core.sample(.001, false, cmd, Line.arm_edge(t))
		core.tick(.001, d.sticks, d.armed, false)
		var s: Dictionary = core.telemetry()
		if (not d.ok or not s.firmware or (t>=400 and not s.armed) or s.tick != t+1
				or not s.p.is_finite() or not s.v.is_finite() or s.contacts or s.drops):
			return failed("Flight interrupted at %d ms" % t)
		if record:
			reference.append(snapshot(s))
		elif reference[t] != snapshot(s):
			return failed("Warm trajectory diverged at %d ms" % t)
		if t >= 1000 and core.sweep(previous, s.p, 1.0) >= 0:
			return failed("Less than one metre centre clearance at %d ms" % t)
		if gate < GATES.size():
			var row: Array = GATES[gate]
			var axis: int = row[1]
			var dir: int = row[2]
			var centre: Vector3 = row[3]
			if dir*(previous[axis]-centre[axis]) < 0 and dir*(s.p[axis]-centre[axis]) >= 0:
				if s.p.distance_to(centre) > row[4]:
					return failed("Gate missed at "+row[0])
				if record:
					print(row[0], " at ", s.tick, " ms, ", s.p, " speed ", s.v.length())
				gate += 1
		if t >= 13200 and t < 13950:
			roll_degrees += .001*s.rates.x
			up_y = minf(up_y, (s.q*Vector3.UP).y)
			clip_speed = maxf(clip_speed, s.rates.x)
		apex = maxf(apex,s.p.y)
		previous = s.p
	var end: Dictionary = core.telemetry()
	var heading: Vector3 = end.q*Vector3.FORWARD
	if gate != GATES.size() or roll_degrees < 345 or roll_degrees > 380 or up_y > -.98 or clip_speed < 500.:
		return failed("Incomplete route or roll")
	if (end.p.distance_to(Vector3(169,2.45,138))>.40 or end.v.length()>.3
			or end.rates.length()>5. or (end.q*Vector3.UP).y<.98
			or heading.dot(Vector3(10,0,-12).normalized())<.96):
		return failed("Recovery outside the cross aisle")
	if record:
		print("Roll ",roll_degrees," degrees, peak ",clip_speed," dps, up Y ",up_y," apex ",apex)
		print("Finish ",end.p," speed ",end.v.length()," rates ",end.rates)
	return true

func grouped(fps: int) -> bool:
	restart(Line)
	var frame := 0
	var t := 0
	var times := [3,0,7,17,5,179,13,15,41,11,238,4,9]
	if Line.advance(core,1,2) or Line.advance(core,-1,1) or Line.advance(core,0,-1):
		return failed("Invalid replay interval allowed")
	while t < Line.DURATION_MS:
		frame += 1
		var stop: int = floori(frame*1000./fps) if fps else t+times[frame%times.size()]
		if not Line.advance(core,t,stop):
			return failed("Scheduled flight interruption at %d ms" % t)
		t = mini(Line.DURATION_MS,stop)
		if t > 0 and reference[t-1] != snapshot(core.telemetry()):
			return failed("Scheduled trajectory mismatch at %d ms" % t)
	print(str(fps)+" Hz" if fps else "Irregular", " matched ",frame," frames")
	return true

func run() -> bool:
	if not load_world() or not begin(Line) or not fly(true):
		return false
	restart(Line)
	if not fly(false):
		return false
	for fps in [30,60,120,144,0]:
		if not grouped(fps):
			return false
	for line in [Hall,Dive]:
		if not begin(line) or not line.advance(core,0,line.DURATION_MS):
			return failed("Preceding demo "+line.PAD)
		if not begin(Line) or not fly(false):
			return false
		print("All ",Line.DURATION_MS," states matched after ",line.PAD)
	return failures == 0

func _initialize():
	core = ClassDB.instantiate("KilnCore")
	var ok := run()
	core.controller("close","",0)
	if ok:
		print("DISPATCH PASS")
	quit(0 if ok else 1)
