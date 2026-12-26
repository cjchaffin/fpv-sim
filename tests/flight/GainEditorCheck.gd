extends SceneTree
## Native virtual firmware only. See docs/Gain-Editor.md for isolated headless staging.

const Gains := preload("res://aircraft/GainEditor.gd")
const Catalog := preload("res://catalog/Catalog.gd")
var failures := 0
var checks := 0
var core: Object


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		if failures < 10:
			printerr("GAIN FAIL ", what)


func drafts(fc: Dictionary) -> void:
	var g := Gains.new()
	for bad in [null, {}, {"active":false}, {"active":true, "port":0, "pid_profile":1}]:
		g.snapshot(bad)
		check(not g.available and not g.press("p_roll+") and g.script().is_empty(), "offline")
	for patch in [{"port":5761}, {"active":false}, {"pid_profile":4}, {"pid_profile":-1},
			{"p":Vector3i(251,1,1)}, {"i":[1,-1,1]}, {"f":[1,1001,1]}, {"d":[1,2]},
			{"p":[1,"2",3]}, {"f":[true,0,0]}, {"i":null}]:
		g.snapshot(fc.merged(patch, true))
		check(not g.available and not g.matches(fc), "invalid settings " + str(patch))
	var fixture := fc.duplicate(true)
	fixture.p = [45,47,45]
	g.snapshot(fixture)
	fixture.p[0] = 250
	check(g.available and not g.matches(fixture), "draft copied by value")
	for id in ["", "p_roll", "d_max_roll+", "p_throttle+", "i_pitch++", "p_roll+\nset f_yaw = 0+"]:
		check(not g.press(id) and not g.dirty, "malformed ID")
	check(g.press("p_roll+") and g.script() == "set p_roll = 46", "canonical difference")
	check(g.press("p_roll-") and not g.dirty and g.script().is_empty(), "back to saved value")
	check(not g.press("step") and g.step == 10 and not g.dirty, "coarse step")
	check(g.press("p_roll-") and g.script() == "set p_roll = 35", "coarse decrement")
	g.snapshot(fc)
	check(g.step == 1 and not g.dirty and g.matches(fc), "revert")
	check(not g.matches(fc.merged({"pid_profile":(fc.pid_profile+1)%4}, true)), "stale profile")


func exercise_limits(original: Dictionary) -> void:
	# Use a second virtual PID profile for extreme values. Never arm with it.
	var other := (int(original.pid_profile)+1)%4
	var fc: Dictionary = core.controller("apply", "profile %d" % other, 0)
	check(fc.ok and fc.pid_profile == other, "select spare profile")
	if not fc.ok or fc.pid_profile != other:
		return
	var g := Gains.new()
	for sign in ["+", "-"]:
		g.snapshot(fc)
		g.press("step")
		for kind in ["p", "i", "d", "f"]:
			for axis in ["roll", "pitch", "yaw"]:
				var id: String = kind+"_"+axis+sign
				for n in 100:
					g.press(id)
				check(not g.press(id), "saturated control " + id)
		fc = core.controller("apply", g.script(), 0)
		check(fc.ok and g.matches(fc), "read all fields back")
		var high: bool = sign == "+"
		for key in ["p", "i", "d", "f"]:
			var limit := 1000 if key == "f" else 250
			check(fc[key] == Vector3i.ONE*(limit if high else 0), "firmware limit " + key)
	g.snapshot(original)
	fc = core.controller("apply", "profile %d" % original.pid_profile, 0)
	check(fc.ok and g.matches(fc), "original gains preserved")


func response(spec: Dictionary) -> Array:
	core.reset(Vector3(0, .072+maxf(0, spec.cg.y), 0), 0.)
	for i in 60:
		core.tick(.01, Vector4.ZERO, false, false)
	for i in 12:
		core.tick(.01, Vector4.ZERO, true, false)
	for i in 80:
		core.tick(.01, Vector4(0,0,0,.34), true, false)
	var launch: Dictionary = core.telemetry()
	check(launch.firmware and launch.armed and launch.p.y > .5, "airborne before roll")
	var trace := []
	for i in 120:
		core.tick(.001, Vector4(.5,0,0,.34), true, false)
		var s: Dictionary = core.telemetry()
		check(s.tick == 1521+i and not s.drops and s.armed and s.firmware, "1 ms flight sample")
		trace.append(Vector2(s.target.x, s.rates.x))
	core.reset(Vector3.ZERO, 0.)
	return trace


func run(profile: String) -> void:
	var spec := Catalog.spec({})
	core.clear_site()
	core.surface(PackedVector3Array([Vector3(-150,0,-150),Vector3(-150,0,150),
		Vector3(150,0,150),Vector3(150,0,-150)]), PackedInt32Array([0,1,2,0,2,3]), 6)
	check(core.bake() == 2, "flat pad")
	core.configure(spec)
	var fc: Dictionary = core.controller("open", profile, 1)
	if not fc.ok or not fc.active or fc.port != 0 or fc.clients != 0:
		check(false, "virtual firmware required without any client")
		return
	drafts(fc)
	var original := fc.duplicate(true)
	var baseline := response(spec)
	var g := Gains.new()
	g.snapshot(fc)
	g.press("step")
	g.press("p_roll-")
	g.press("p_roll-")
	check(g.script() == "set p_roll = %d" % (original.p.x-20), "single gain command")
	fc = core.controller("apply", g.script(), 0)
	check(fc.ok and g.matches(fc), "gain apply")
	var modified := response(spec)
	core.controller("close", "", 0)
	fc = core.controller("open", profile, 1)
	check(fc.ok and g.matches(fc) and fc.port == 0 and fc.clients == 0, "controller restart")
	for key in ["rate_profile","rc_rate","srate","expo","limit","type","warn","vbat_pos"]:
		check(original[key] == fc[key], "preserve " + key)
	check(response(spec) == modified, "repeat response after reopening")
	var peak := 0.
	var tick := 0
	for i in modified.size():
		# The first receiver update can carry a tiny filtered zero.
		check(absf(modified[i].x-baseline[i].x) < .000001, "unchanged setpoint")
		var difference := absf(modified[i].y-baseline[i].y)
		if difference > peak:
			peak = difference
			tick = i
	check(peak > 1. and baseline.back().x > 100., "gain affects controlled response")
	print("Roll P %d to %d. At %d ms, target %.3f, actual %.3f and %.3f deg/s. Peak difference %.3f deg/s." %
		[original.p.x, fc.p.x, tick+1, baseline[tick].x, baseline[tick].y, modified[tick].y, peak])
	exercise_limits(fc)


func _initialize() -> void:
	var expected := OS.get_environment("KILN_GAIN_ROOT").replace("\\", "/").simplify_path()
	var profile := ProjectSettings.globalize_path("user://synthetic_fc")
	if DisplayServer.get_name() != "headless" or not ClassDB.class_exists("KilnCore") \
			or expected.get_file() != "GainFixture" or expected != OS.get_user_data_dir().simplify_path() \
			or DirAccess.dir_exists_absolute(profile) or FileAccess.file_exists(profile):
		printerr("Stage a fresh isolated GainFixture. See docs/Gain-Editor.md.")
		quit(2)
		return
	core = ClassDB.instantiate("KilnCore")
	run(profile)
	core.controller("close", "", 0)
	print("GAIN_EDITOR ", checks, " checks, ", "PASS" if not failures else "FAIL")
	quit(1 if failures else 0)
