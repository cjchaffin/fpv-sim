extends SceneTree

## Isolated headless fixture. See docs/Setup-Preview.md for the two-script check.
## If Studio.gd is available, also exercise the actual model and camera.

const View := preload("res://aircraft/SetupView.gd")
const CORNERS := [Vector3(1, 0, 1), Vector3(1, 0, -1), Vector3(-1, 0, 1), Vector3(-1, 0, -1)]
var checks := 0
var failed := 0


class Source extends RefCounted:
	var frame := {}
	func telemetry() -> Dictionary:
		return frame


class Host extends Node:
	var core := Source.new()
	var state := {"q": Quaternion(Vector3.DOWN, PI / 4)}
	var spec := {"wheelbase_m": 0.225, "motor_positions": [], "tilt": 32}
	var aircraft := {"accent": 2}
	var fc := {"active": true, "props_out": false}


class Deck extends RefCounted:
	const WHITE := Color.WHITE
	const MUTED := Color.GRAY
	const AMBER := Color.ORANGE
	const LIME := Color.LIME
	const MONO := "mono"
	const BODY := "body"
	const BOLD := "bold"
	var targets := {}
	var labels := {}
	var sweeps := []
	var picture := Rect2()

	func marker(_x, _y, text, _color = LIME):
		labels[text] = true
	func button(x, y, w, h, id, _text, _active = false, disabled = false):
		if not disabled:
			targets[id] = Rect2(x, y, w, h)
	func stepper(x, y, w, id, text):
		targets[id + "-"] = Rect2(x, y - 21, 42, 42)
		targets[id + "+"] = Rect2(x + w - 42, y - 21, 42, 42)
		labels[text] = true
	func label(text, _x, _y, _px, _color, _font, _align = 0, _width = 0):
		labels[text] = true
	func draw_arc(_p, _r, start, end, _n, _tone, _w, _aa):
		sweeps.append(end > start)
	func draw_texture_rect(_texture, rect, _fit):
		picture = rect
	func line(_x, _y, _ex, _ey): pass
	func tile(_x, _y, _w, _h, _color): pass
	func surface(_rect, _tone, _radius): pass
	func draw_line(_p, _q, _tone, _w, _aa): pass
	func draw_polyline(_pts, _tone, _w, _aa): pass
	func draw_circle(_p, _r, _tone, _fill, _w, _aa): pass
	func draw_colored_polygon(_pts, _tone): pass


func expect(ok: bool, description: String) -> void:
	checks += 1
	if not ok:
		failed += 1
		if failed <= 10:
			print("SETUP_VIEW_FAIL ", description)


func rotations() -> void:
	var right := View.rotation(Vector3(90, 0, 0))
	var down := View.rotation(Vector3(0, 90, 0))
	var turn := View.rotation(Vector3(0, 0, 90))
	expect((right * Vector3.RIGHT).is_equal_approx(Vector3.DOWN), "right roll lowers right arm")
	expect((down * Vector3.FORWARD).is_equal_approx(Vector3.DOWN), "positive pitch lowers nose")
	expect((turn * Vector3.FORWARD).is_equal_approx(Vector3.RIGHT), "positive yaw turns right")
	for roll in range(-180, 180, 30):
		for pitch in range(-180, 180, 30):
			for yaw in range(-180, 180, 30):
				var q := Quaternion(Vector3.DOWN, deg_to_rad(yaw)) * Quaternion(Vector3.LEFT, deg_to_rad(pitch)) \
						* Quaternion(Vector3.FORWARD, deg_to_rad(roll))
				var pose := View.rotation(Vector3(roll, pitch, yaw))
				expect(absf(q.dot(pose)) > 0.999999, "yaw, pitch, roll order")
				var read := View.pilot_angles(q)
				expect(read.is_finite() and absf(View.rotation(read).dot(q)) > 0.999999, "Euler equivalent")


func layout(view, width: float, spins: Array) -> void:
	var deck := Deck.new()
	view.draw(deck, 514, 265, width)
	var area := Rect2(514, 265, width, 490)
	expect(deck.targets.size() == (9 if view.has_pose else 8), "available actions")
	for id in deck.targets:
		var rect: Rect2 = deck.targets[id]
		expect(id.begins_with("t/setup/") and area.encloses(rect), "scoped and inside panel")
		for other in deck.targets:
			if id < other:
				expect(not rect.intersects(deck.targets[other]), "distinct targets")
	expect(deck.sweeps == spins, "rotation arrows from above")
	for tag in ["RR", "FR", "RL", "FL", "M1", "M2", "M3", "M4"]:
		expect(deck.labels.has(tag), "motor order " + tag)
	if not view.following:
		expect(deck.labels.has("PREVIEW ONLY"), "independent preview label")
	if view.studio:
		expect(area.encloses(deck.picture) and deck.picture.size == Vector2(570, 380), "uncropped viewport")


func projection(view) -> void:
	if not view.studio:
		return
	var overlays: Array = view._motors()
	for i in 4:
		var point: Vector3 = view.studio.quad._rotors[i].global_position
		var projected: Vector2 = view.studio.cam.unproject_position(point)
		var expected: Vector2 = (overlays[i] + Vector2(285, 190)) * 2
		expect(projected.distance_to(expected) < 0.01, "camera projection " + str(i))


func preview(host, view) -> void:
	var live := Quaternion(Vector3.FORWARD, PI / 6)
	var source: Dictionary = host.state.duplicate(true)
	var spec: Dictionary = host.spec.duplicate(true)
	view.open(host)
	expect(is_instance_valid(view.studio) == host.is_inside_tree(), "separate viewport for active scene")
	expect(view.following and view.has_pose and view.attitude == source.q, "state fallback")
	projection(view)
	var props_in := [true, false, false, true]
	layout(view, 1019, props_in)
	host.core.frame = {"q": live * 2.0, "camera_q": Quaternion.IDENTITY}
	view.step(0.1)
	expect(view.angles.is_equal_approx(Vector3(30, 0, 0)), "normalized body attitude over camera")
	view.press("level")
	expect(not view.following and view.attitude == Quaternion.IDENTITY, "level preview")
	var hubs: Array = view._motors()
	for i in 4:
		expect(hubs[i].x * CORNERS[i].x > 0 and hubs[i].y * CORNERS[i].z > 0, "rear view hub " + str(i))
	view.press("roll+")
	view.press("pitch-")
	view.press("yaw+")
	view.press("bad+")
	# Camera movement and telemetry updates cannot disturb the independent preview.
	host.core.frame.q = Quaternion.IDENTITY
	view.press("top")
	view.step(0.1)
	projection(view)
	view.step(0.2)
	expect(view.angles == Vector3(15, -15, 15), "all three preview axes")
	expect(is_equal_approx(view._elevation, PI / 2), "top view")
	expect(view.attitude == View.rotation(view.angles), "preview drives model pose")
	layout(view, 1519, props_in)
	host.fc.props_out = true
	view.step(0.1)
	layout(view, 1019, [false, true, true, false])
	expect(view.angles == Vector3(15, -15, 15), "spin change keeps pose")
	if view.studio:
		expect(view.studio.quad.quaternion.is_equal_approx(view.attitude), "actual quad transform")
		expect(view.studio.quad._rotation_dir == -1.0, "rotor geometry reversed")
		projection(view)
	view.press("top")
	view.press("follow")
	expect(view.following and view.attitude == Quaternion.IDENTITY, "follow current pose")
	host.fc.erase("props_out")
	for invalid in [null, 42, Quaternion(0, 0, 0, 0), Quaternion(0, 0, INF, 1), Quaternion(0, NAN, 0, 1)]:
		host.core.frame.q = invalid
		view.step(0.1)
		expect(not view.has_pose and view.attitude == Quaternion.IDENTITY, "invalid attitude")
	layout(view, 1019, [])
	host.core.frame.q = live
	host.fc.active = false
	view.step(0.1)
	expect(view.has_pose and view.attitude.is_equal_approx(live), "follow after invalid pose")
	layout(view, 1019, props_in)
	for axis in ["roll", "pitch", "yaw"]:
		for i in 24:
			view.press(axis + "+")
		expect(absf(view.attitude.dot(live)) > 0.999999, "full rotation " + axis)
	expect(host.state == source and host.spec == spec and host.core.frame.q == live, "simulation unchanged")
	view.close()
	view.close()
	view.press("level")
	view.step(0.1)
	expect(view.sim == null and view.studio == null, "closed view is idle")
	view.open(host)
	expect(view.following and not view.top and view.attitude.is_equal_approx(live), "clean reopen")
	view.close()


func run() -> void:
	rotations()
	var host := Host.new()
	for corner in CORNERS:
		host.spec.motor_positions.append(corner * (host.spec.wheelbase_m / sqrt(8.0)))
	var model := ResourceLoader.exists("res://Studio.gd")
	if model:
		root.add_child(host)
	preview(host, View.new())
	await process_frame
	expect(host.get_child_count() == 0, "studio released")
	host.free()
	print("SETUP_VIEW ", "PASS " if failed == 0 else "FAIL ", checks, " checks, model=", model)
	quit(int(failed > 0))


func _initialize() -> void:
	if DisplayServer.get_name() != "headless":
		print("SETUP_VIEW_FAIL Run the isolated headless fixture.")
		quit(8)
		return
	run.call_deferred()
