extends SceneTree

const Scene = preload("res://whoop/Room.tscn")
const LEVEL := Vector4(0, 0, 0, 0.5)
var room
var frame := 0
var snapshot := {}
var failures := 0
var checks := 0

func check(ok: bool, message: String):
	checks += 1
	if not ok:
		failures += 1
		printerr("VIRTUAL_FAIL ", message)

func sample() -> Dictionary:
	return snapshot

func send(axes: Vector4, count := 1):
	for tick in count:
		frame += 1
		snapshot = {"frame":frame, "ok":true, "sticks":axes}
		room._physics_process(1.0 / 60)

func press(code: int):
	var key := InputEventKey.new()
	key.keycode = code
	key.pressed = true
	room.handle(key)

func _initialize():
	run.call_deferred()

func sequence_checks():
	var move := Vector4(1, 0, 0, 0.5)
	for rejected in [
		{"frame":4, "ok":false},
		{"frame":4, "ok":true, "sticks":Vector4(NAN, 0, 0, 0)},
		{"frame":4, "ok":true, "sticks":Vector4(2, 0, 0, 0)},
		{"frame":20, "ok":false},
	]:
		room.use_virtual_input(sample)
		frame = 0
		send(Vector4.ZERO)
		send(LEVEL)
		send(move)
		var clock: float = room.elapsed
		var pose: Transform3D = room.camera.global_transform
		snapshot = rejected
		room._physics_process(1.0 / 60)
		check(clock > 0 and room.paused, "failed sample pauses after frame 3")
		press(KEY_P)
		# Try to replay frames 4 through 6 as a complete restart gesture.
		send(Vector4.ZERO)
		send(LEVEL)
		send(move)
		check(room.paused and room.elapsed == clock and room.camera.global_transform == pose,
			"replay blocked after %s" % str(rejected))
		if room.paused:
			press(KEY_P)
		frame = maxi(frame, rejected.frame)
		send(Vector4.ZERO)
		send(LEVEL)
		send(move)
		check(not room.paused and room.elapsed > clock, "fresh sequence resumes")

	room.use_virtual_input(sample)
	frame = 0
	for invalid in [null, "20", 20.0, true, -1]:
		snapshot = {"frame":invalid, "ok":true, "sticks":LEVEL}
		room._physics_process(1.0 / 60)
		check(room.paused, "invalid frame rejected")
		press(KEY_P)
	send(Vector4.ZERO)
	send(LEVEL)
	send(move)
	check(not room.paused and room.running, "invalid IDs leave valid frames 1 to 3 usable")
	frame = 0

func run():
	room = Scene.instantiate()
	root.add_child(room)
	room.set_physics_process(false)
	await physics_frame
	await physics_frame
	press(KEY_M)
	sequence_checks()
	room.use_virtual_input(sample)
	send(Vector4(1,0,0,1), 10)
	send(Vector4.ZERO, 60)
	send(Vector4(0,0,0,0.3), 10)
	check(room.body.position == room.START and room.elapsed == 0, "idle and lift ramp")
	send(LEVEL)
	send(Vector4(0.001,0,0,0.501), 30)
	check(not room.running, "neutral noise")
	send(Vector4(0,0,0,1), 10)
	check(room.body.position.y > room.START.y and room.running, "lift starts clock")
	send(Vector4.ZERO, 30)
	check(room.body.velocity.y < 0, "zero after launch descends")
	send(Vector4(1,0,0,0.5), 5)
	check(room.camera.basis.y.x > 0.1, "roll")
	send(Vector4(0,1,0,0.5), 5)
	check(room.camera.basis.z.y > 0.1, "pitch")
	send(Vector4(0,0,1,0.5), 8)
	check(room.yaw < 0, "yaw")
	var pose: Transform3D = room.camera.global_transform
	var elapsed: float = room.elapsed
	room._physics_process(1.0 / 60)
	check(room.paused, "repeated frame pauses")
	press(KEY_P)
	send(Vector4(1,0,0,1), 12)
	check(room.elapsed == elapsed and room.camera.global_transform == pose, "stale resume blocked")
	send(Vector4.ZERO)
	send(LEVEL, 10)
	check(room.elapsed == elapsed and room.camera.global_transform == pose, "neutral alone cannot resume drift")
	send(Vector4(0,0,-1,0.5), 4)
	check(room.elapsed > elapsed, "fresh resume")
	room.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	elapsed = room.elapsed
	press(KEY_P)
	send(LEVEL, 5)
	check(room.elapsed == elapsed, "focus requires idle again")
	snapshot = {"ok":false}
	room._physics_process(1.0 / 60)
	check(room.paused, "loss freezes")
	for bad in [Vector4(NAN,0,0,0), Vector4(0,0,0,-1), Vector4(2,0,0,1)]:
		press(KEY_P)
		send(bad)
		check(room.paused and room.elapsed == elapsed, "bad sample rejected")
	press(KEY_R)
	send(Vector4.ZERO)
	send(LEVEL)
	# Replay the room's fixed 65 mm manual lap entirely through the adapter.
	for leg in [[1,0,3],[0,0,24],[-1,0,3],[0,1,6],[0,0,215],[0,-1,6],
			[1,0,6],[0,0,72],[-1,0,6]]:
		send(Vector4(leg[0],leg[1],0,0.52), leg[2])
	send(Vector4(0,0,1,0.5), 72)
	send(Vector4(0,1,0,0.5), 6)
	send(LEVEL, 260)
	check(room.craft == 0 and room.manual_best[0] > 0 and not room.running, "65 mm virtual lap")
	press(KEY_B)
	press(KEY_W)
	room._physics_process(1.0 / 60)
	check(room.virtual_input == null and room.running, "keyboard fallback")
	print("VIRTUAL checks=",checks," failures=",failures," lap=",room.manual_best[0])
	quit(int(failures > 0))
