extends SceneTree
## Synthetic frame deltas through KilnCore. Each time unit is 1/6000 second,
## so both display periods and the independent 1 ms tick oracle are integral.
const Parts := preload("res://catalog/Catalog.gd")
const INTERVALS := {"1ms": [6], "60Hz": [100], "120Hz": [50], "mixed": [50,100,100,50]}
# End time (ms), armed, roll/pitch/yaw/throttle. All transitions on shared frames.
const TRACE := [
	[300, false, Vector4.ZERO],
	[400, true, Vector4.ZERO],
	[900, true, Vector4(0,0,0,.43)],
	[1200, true, Vector4(.1,.15,0,.31)],
	[1600, true, Vector4(0,0,.15,.26)],
	[1900, true, Vector4.ZERO],
	[2100, false, Vector4.ZERO],
]
var core: Object
var failures := 0


func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		if failures <= 6:
			printerr("CADENCE ", message)


func replay(label: String, intervals: Array) -> Array:
	core.reset_pad(Vector3(0,0.072,0), 0.0)
	var state: Dictionary = core.telemetry()
	check(state.firmware and not state.armed and state.tick == 0 and state.drops == 0
		and state.rpm == Vector4.ZERO and state.mah == 0.0 and state.elapsed == 0.0, label + " reset")
	var frames := 0
	var units := 0
	var armed := false
	var snapshots := []
	for phase in TRACE:
		while units < phase[0] * 6:
			var step: int = intervals[frames % intervals.size()]
			var dt := step / 6000.0
			var input: Dictionary = core.sample(dt, false, phase[2], armed != phase[1])
			armed = phase[1]
			check(input.ok and input.armed == armed, label + " interlock")
			core.tick(dt, input.sticks, input.armed, false)
			units += step
			frames += 1
			state = core.telemetry()
			check(state.tick == floori(units / 6.0) and state.drops == 0 and state.firmware,
				"%s frame %d tick %d drops %d" % [label, frames, state.tick, state.drops])
			if units % 300 == 0: # Every 50 ms, at a common frame boundary.
				snapshots.append(state)
		check(units == phase[0] * 6 and state.armed == armed, label + " phase boundary " + str(phase[0]))
		if phase[0] == 1200:
			print(label, " y=", state.p.y, " rates=", state.rates)
			check(state.p.y > 2 and state.mah > 0 and state.rates.length() > 1, label + " takeoff")
	check(snapshots.size() == 42, label + " checkpoint count")
	check(not state.armed and state.drive == Vector4.ZERO, label + " disarm")
	print(label, " frames=", frames, " ticks=", state.tick, " drops=", state.drops,
		" p=", state.p, " mAh=", state.mah, " armed=", state.armed)
	return snapshots


func _initialize() -> void:
	var expected := OS.get_environment("KILN_CADENCE_ROOT").simplify_path()
	var profile := ProjectSettings.globalize_path("user://cadence_fc")
	if DisplayServer.get_name() != "headless" or expected.get_file() != "Cadence" \
			or expected != OS.get_user_data_dir().simplify_path() or DirAccess.dir_exists_absolute(profile):
		printerr("Require headless and a fresh, isolated Cadence user folder")
		quit(2)
		return
	core = ClassDB.instantiate("KilnCore")
	core.clear_site()
	core.surface(PackedVector3Array([Vector3(-30,0,-30), Vector3(-30,0,30),
		Vector3(30,0,30), Vector3(30,0,-30)]), PackedInt32Array([0,1,2,0,2,3]), 6)
	check(core.bake() == 2, "Flat pad")
	var stock: Dictionary = Parts.spec({})
	core.configure(stock)
	var fc: Dictionary = core.controller("open", profile, int(stock.hd))
	if not fc.active or not fc.ok or fc.port != 0 or fc.clients != 0:
		printerr("Require isolated virtual firmware")
		quit(2)
		return
	print("Firmware ", fc.version)
	var reference := replay("1ms", INTERVALS["1ms"])
	for label in ["60Hz", "120Hz", "mixed"]:
		var samples := replay(label, INTERVALS[label])
		for index in mini(reference.size(), samples.size()):
			check(reference[index].recursive_equal(samples[index], 4),
				"%s telemetry at %d ms" % [label, (index + 1) * 50])
	core.reset(Vector3.UP, 0.0)
	for row in [[.100,100,0], [.1755,200,75], [.0005,201,75], [.016,217,75]]:
		core.tick(row[0], Vector4.ZERO, false, false)
		var state: Dictionary = core.telemetry()
		check(state.tick == row[1] and state.drops == row[2], "stall " + str(row))
		print("stall dt=", row[0], " ticks=", state.tick, " drops=", state.drops)
	core.reset(Vector3.UP, 0.0)
	var reset: Dictionary = core.telemetry()
	check(reset.tick == 0 and reset.drops == 0 and not reset.armed, "stall reset")
	core.controller("close", "", 0)
	print("CADENCE failures=", failures)
	quit(1 if failures else 0)
