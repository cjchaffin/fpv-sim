extends SceneTree

const Scene = preload("res://whoop/Room.tscn")
var room
var failures := 0
var checks := 0

func check(ok: bool, description: String):
	checks += 1
	if not ok:
		failures += 1
		printerr("WHOOP_FAIL ", description)

func key(code: int, down := true):
	var event := InputEventKey.new()
	event.keycode = code
	event.pressed = down
	room.handle(event)

func step(count: int):
	for i in count:
		room._physics_process(1.0 / 60)

func travel(target: Vector3):
	# Synthetic keyboard taps only, braking before each turn.
	for tick in 600:
		var delta: Vector3 = target - room.body.position - room.body.velocity * 0.2
		key(KEY_D, delta.x > 0.06)
		key(KEY_A, delta.x < -0.06)
		key(KEY_SPACE, delta.y > 0.06)
		key(KEY_CTRL, delta.y < -0.06)
		key(KEY_W, delta.z < -0.06)
		key(KEY_S, delta.z > 0.06)
		step(1)
		if not room.running or (target.distance_to(room.body.position) < 0.13 and room.body.velocity.length() < 0.2):
			return
	check(false, "waypoint %s stopped at %s" % [target, room.body.position])

func _initialize():
	run.call_deferred()

func drag(side: int, offset: Vector2):
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.pressed = true
	press.position = room.sticks.center(side)
	root.push_input(press, true)
	var move := InputEventMouseMotion.new()
	move.position = press.position + offset * room.sticks.RADIUS
	move.button_mask = MOUSE_BUTTON_MASK_LEFT
	root.push_input(move, true)

func release():
	var up := InputEventMouseButton.new()
	up.button_index = MOUSE_BUTTON_LEFT
	root.push_input(up, true)

func tap(code: int, frames: int):
	key(code)
	step(frames)
	key(code, false)

func manual_lap(index: int):
	# Fixed game input trace, with a half turn between outbound and return legs.
	var assist_time: float = room.best[index]
	drag(0, Vector2(0, -0.04))
	tap(KEY_D, 3)
	step([24, 18][index])
	tap(KEY_A, 3)
	tap(KEY_W, 6)
	step([215, 168][index])
	tap(KEY_S, 6)
	tap(KEY_D, 6)
	step([72, 56][index])
	tap(KEY_A, 6)
	release()
	tap(KEY_E, 72)
	tap(KEY_W, 6)
	step(260)
	check(not room.running and room.manual_best[index] > 0 and room.best[index] == assist_time,
		"manual lap %d gate %d position %s" % [index, room.gate, room.body.position])

func manual_run(index: int):
	key(KEY_1 + index)
	check(room.manual and room.sticks.visible and room.sticks.size.x > 500, "manual pads visible")
	drag(1, Vector2(0.5, 0))
	step(10)
	var bank: Basis = room.camera.basis
	check(bank.y.x > 0.15 and room.body.velocity.x > 0, "right pad rolls view and drifts")
	release()
	step(10)
	check(room.camera.basis.is_equal_approx(bank), "released bank held")
	drag(0, Vector2(0.4, -0.6))
	step(8)
	check(room.yaw < 0 and room.body.velocity.y > 0, "left pad yaw and lift")
	room.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	var frozen_view: Transform3D = room.camera.global_transform
	var clock: float = room.elapsed
	step(10)
	check(room.paused and room.sticks.active == -1 and clock == room.elapsed, "focus clears capture and clock stops")
	key(KEY_P)
	step(1)
	check(room.camera.global_transform.basis.is_equal_approx(frozen_view.basis), "no stale yaw after resume")
	release()
	key(KEY_R)
	check(room.camera.basis == Basis.IDENTITY and room.body.velocity == Vector3.ZERO, "manual reset")
	key(KEY_W)
	step(8)
	key(KEY_W, false)
	step(80)
	check(room.gate == 1 and room.camera.basis.z.y > 0.3, "manual pitch through first gate")
	key(KEY_D)
	step(160)
	check(room.camera.basis.is_finite() and is_equal_approx(room.camera.basis.determinant(), 1.0), "full rotation stays normalized")
	key(KEY_R)

func run():
	room = Scene.instantiate()
	root.add_child(room)
	room.set_physics_process(false)
	await physics_frame
	await physics_frame
	check(room.camera.is_current() and room.camera.get_viewport().size.x > 100, "live FPV viewport")
	current_scene = room
	var event := InputEventKey.new()
	event.keycode = KEY_E
	event.pressed = true
	root.push_input(event)
	step(30)
	check(room.yaw < -1.0, "standalone shortcut and yaw")
	event.pressed = false
	root.push_input(event)
	check(room.held.is_empty(), "standalone key release")
	for index in 2:
		key(KEY_1 + index)
		check(is_equal_approx(room.shell.radius, room.CRAFT[index].radius) and room.craft == index, "size selection")
		step(60)
		check(room.body.position == room.START and not room.running, "initial hover")
		key(KEY_W)
		step(60)
		check(room.gate == 1, "forward key clears mint gate")
		room.freeze()
		var at: Vector3 = room.body.position
		step(10)
		check(room.body.position == at and room.held.is_empty(), "focus pause")
		key(KEY_P)
		key(KEY_R)
		key(KEY_A)
		step(120)
		check(room.contacts > 0 and room.body.position.x > -4.0, "duct wall rebound")
		key(KEY_A, false)
		key(KEY_D)
		step(30)
		check(room.body.position.x > -3.4, "wall recovery")
		key(KEY_R)
		check(room.contacts == 0 and room.held.is_empty() and room.elapsed == 0, "clean retry")
		travel(Vector3(-1.4, 1.1, 0.7))
		travel(Vector3(-0.9, 1.55, -3.2))
		travel(Vector3(1.4, 1.15, -3.2))
		travel(Vector3(1.4, 1.15, -0.6))
		travel(Vector3(1.0, 0.8, 2.6))
		check(room.best[index] > 0 and not room.running and room.gate == 0, "four-gate lap")
		if index == 0:
			check(room.best[1] == 0.0, "separate records")
	check(not room.court.crossed(0, Vector3(-1.4,1.1,1), room.START, 0.049), "wrong direction")
	check(not room.court.crossed(0, Vector3(0,1,3), Vector3(0,1,1), 0.049), "outside gate")
	key(KEY_M)
	for index in 2:
		manual_run(index)
		check(room.manual_best[index] == 0 and room.best[index] > 0, "assist times isolated")
		manual_lap(index)
	drag(1, Vector2(0, -1))
	step(5)
	key(KEY_M)
	check(not room.manual and not room.sticks.visible and room.sticks.active == -1 and not room.running, "assist restored")
	release()
	print("WHOOP checks=", checks, " failures=", failures, " times=", room.best)
	quit(int(failures > 0))
