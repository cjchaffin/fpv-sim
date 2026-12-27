extends SceneTree
## Headless integration through the native switch gate, flight model and collisions.
## All channels are synthetic. Keep the default controller and a flat pad.

enum { OFF, MID, ON }
const ROLL := Vector4(1, 0, 0, 0)
var core: Object
var stamp := 0
var checks := 0
var failures := 0


func expect(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		if failures <= 10:
			printerr("TURTLE_FLIGHT_FAIL ", message)


func frame(arm: int, turtle: int, sticks := Vector4.ZERO, connected := true) -> Dictionary:
	stamp += 10
	core.turtle_switch(turtle == ON, turtle == OFF)
	var input: Dictionary = core.sample_udp(.01, sticks, false, true, arm == ON, arm == OFF,
		stamp if connected else -1)
	core.tick(.01, input.sticks, input.armed, false)
	return input


func hold(count: int, arm: int, turtle: int, sticks := Vector4.ZERO) -> Dictionary:
	var result: Dictionary
	for i in count:
		result = frame(arm, turtle, sticks)
	return result


func blocked(count: int, arm: int, turtle: int, message: String) -> void:
	for i in count:
		var input := frame(arm, turtle)
		var s: Dictionary = core.telemetry()
		expect(not input.armed and not s.armed and not s.turtle_armed, message)


func reset_pad() -> void:
	core.reset_pad(Vector3(0, .072, 0), 0.)
	expect(hold(30, OFF, OFF).ready, "low hold before normal arm")


func invert() -> void:
	# Take off, roll through half a turn, brake rotation and fall onto the pad.
	reset_pad()
	expect(frame(ON, OFF).armed, "normal arm for takeoff")
	hold(12, ON, OFF, Vector4(0, 0, 0, .60))
	hold(27, ON, OFF, Vector4(1, 0, 0, .13))
	hold(10, ON, OFF)
	hold(220, OFF, OFF)
	var s: Dictionary = core.telemetry()
	expect(not s.armed and s.contacts > 0 and s.p.y < .10 and (s.q * Vector3.UP).y < -.95
		and s.v.length() < .04 and s.rates.length() < 10, "inverted at rest on pad")


func select_and_arm() -> void:
	hold(35, OFF, ON)
	expect(core.telemetry().turtle, "selected while inverted")
	expect(frame(ON, ON).armed, "fresh arm edge authorizes recovery")
	hold(10, ON, ON)
	var s: Dictionary = core.telemetry()
	expect(s.turtle_armed and not s.armed and not s.turtle_cut, "reverse arm only")
	expect(s.motor == Vector4.ZERO and s.drive == Vector4.ZERO, "center commands zero output")


func check_switches() -> void:
	reset_pad()
	blocked(35, OFF, ON, "upright selected")
	blocked(30, ON, ON, "upright arm rejected")
	invert()
	blocked(35, ON, ON, "simultaneous mode and arm high")
	blocked(35, MID, ON, "middle arm is unsafe")
	blocked(10, ON, ON, "middle to high cannot arm")
	blocked(10, OFF, ON, "short low dwell")
	blocked(10, ON, ON, "early edge rejected")
	select_and_arm()
	hold(4, ON, ON, ROLL)
	expect(core.telemetry().motor.length() > 0, "reverse running before loss")
	expect(not frame(ON, ON, ROLL, false).armed, "loss disarms")
	expect(core.telemetry().motor == Vector4.ZERO, "loss stops drive immediately")
	blocked(35, ON, ON, "high reconnect cannot rearm")
	blocked(35, OFF, MID, "middle mode is unsafe")
	blocked(10, ON, ON, "mode restored with arm held")
	invert()
	select_and_arm()
	frame(ON, MID, ROLL)
	var interrupted: Dictionary = core.telemetry()
	expect(interrupted.turtle_armed and interrupted.turtle_cut and interrupted.motor == Vector4.ZERO,
		"middle mode locks out drive until disarm")
	for i in 30:
		frame(ON, OFF, ROLL)
		var s: Dictionary = core.telemetry()
		expect(not s.armed and s.turtle_cut and s.motor == Vector4.ZERO, "mode change cuts drive")
	frame(OFF, OFF)
	expect(not core.telemetry().turtle_armed, "explicit arm off ends lockout")


func check_throttle() -> void:
	invert()
	blocked(35, OFF, ON, "waiting with mode selected")
	var raised := Vector4(0, 0, 0, .1)
	expect(not frame(ON, ON, raised).armed, "raised throttle vetoes arm edge")
	blocked(35, ON, ON, "lowering throttle while held cannot arm")
	select_and_arm()
	frame(ON, ON, Vector4(1, 0, 0, .1))
	var s: Dictionary = core.telemetry()
	expect(s.turtle_cut and not s.armed and s.motor == Vector4.ZERO, "throttle cuts recovery")


func check_recovery() -> void:
	invert()
	select_and_arm()
	var driven := false
	var cut_ms := 0
	for i in 160:
		var input := frame(ON, ON, ROLL)
		var s: Dictionary = core.telemetry()
		expect(not s.armed and s.drive == Vector4.ZERO, "normal drive remains disabled")
		if s.turtle_cut:
			expect(not s.armed and s.motor == Vector4.ZERO, "cutoff stops reverse")
			cut_ms = (i + 1) * 10
			break
		if input.armed and s.turtle_armed and s.motor.length() > 0 and s.rpm.length() > 0:
			driven = true
	expect(driven and cut_ms > 0 and cut_ms <= 1500, "motor response followed by cutoff within 1.5 s")
	print("TURTLE_CUT_MS ", cut_ms)
	for i in 200:
		frame(ON, ON, ROLL)
		var s: Dictionary = core.telemetry()
		expect(not s.armed and s.motor == Vector4.ZERO, "holding arm after cutoff")
	var landed: Dictionary = core.telemetry()
	expect((landed.q * Vector3.UP).y > .9 and landed.p.y < .1, "recovered upright on pad")
	blocked(30, OFF, ON, "disarm before clearing mode")
	expect(hold(35, OFF, OFF).ready, "safe mode and arm hold permit normal flight")
	expect(frame(ON, OFF).armed, "fresh edge rearms normally")
	var s: Dictionary = core.telemetry()
	expect(s.armed and not s.turtle and not s.turtle_armed, "normal propulsion restored")


func _initialize() -> void:
	if DisplayServer.get_name() != "headless":
		quit(2)
		return
	core = ClassDB.instantiate("KilnCore")
	core.surface(PackedVector3Array([Vector3(-30,0,-30), Vector3(-30,0,30),
		Vector3(30,0,30), Vector3(30,0,-30)]), PackedInt32Array([0,1,2,0,2,3]), 6)
	expect(core.bake() == 2, "flat pad")
	core.configure({})
	check_switches()
	check_throttle()
	check_recovery()
	print("TURTLE_FLIGHT ", "PASS " if failures == 0 else "FAIL ", checks)
	quit(0 if failures == 0 else 1)
