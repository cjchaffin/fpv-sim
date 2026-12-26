extends SceneTree
## Synthetic telemetry and a headless drawing surface. No game host needed.

const Tape := preload("res://practice/Recording.gd")
const Ghost := preload("res://practice/Ghost.gd")
const EYE := Vector3(0., 1., 3.)
var checks := 0
var failed := 0
var wall := -1.


func check(ok: bool, detail: String) -> void:
	checks += 1
	if not ok:
		failed += 1
		if failed <= 12:
			printerr("GHOST FAIL ", detail)


func sweep(_a: Vector3, _b: Vector3, _r: float):
	return wall


func state(tick: int, armed: bool, p := Vector3.ZERO) -> Dictionary:
	return {"tick": tick, "armed": armed, "p": p, "q": Quaternion.IDENTITY}


func source() -> Tape:
	var t := Tape.new()
	t.begin(0, state(0, false), Vector4.ZERO, "apron")
	t.capture(state(95, false), Vector4.ZERO)
	for tick in range(150, 1175, 25):
		var elapsed := (tick - 150) * .001
		var s := state(tick, true, Vector3(4, .05, -2) * elapsed)
		s.q = Quaternion(Vector3.UP, elapsed)
		s.elapsed = elapsed + .001
		s.camera_p = s.p - Vector3.RIGHT
		s.camera_lag = 120
		t.capture(s, Vector4.ZERO)
	t.capture(state(1175, false, Vector3(4, .05, -2)), Vector4.ZERO)
	t.capture(state(1200, true), Vector4.ZERO)
	t.capture(state(1250, true), Vector4.ZERO)
	t.seek(931.25)
	return t


func select_tests(g: Ghost) -> void:
	var t := source()
	for bad in [null, {}, Tape.new(), "apron"]:
		check(not g.select(bad, 0, "apron") and not g.visible, "recording required")
	for pair in [[1, "apron"], [0, "roof"], [0, ""], [0, null], ["0", "apron"]]:
		check(not g.select(t, pair[0], pair[1]) and not g.error.is_empty(), "unmatched launch")
	var absent := Tape.new()
	absent.begin(0, state(0, false))
	absent.capture(state(20, true), Vector4.ZERO)
	check(not g.select(absent, 0, ""), "blank pad cannot match")
	absent.begin(0, state(0, false), Vector4.ZERO, "apron")
	absent.capture(state(900, false), Vector4.ZERO)
	check(not g.select(absent, 0, "apron") and "no armed" in g.error, "unarmed recording")
	absent.capture(state(910, true), Vector4.ZERO)
	check(not g.select(absent, 0, "apron"), "no usable flight after first arm")
	for first in [true, false]:
		var trimmed := Tape.new()
		trimmed.begin(0, state(0, false), Vector4.ZERO, "apron")
		var earliest := state(200, first)
		earliest.elapsed = .075
		trimmed.capture(earliest, Vector4.ZERO)
		trimmed.capture(state(210, true), Vector4.ZERO)
		trimmed.capture(state(120200, true), Vector4.ZERO)
		check(trimmed.start_tick == 200 and not g.select(trimmed, 0, "apron") and "missed" in g.error,
				"armed or previously powered tail")
	var idle := Tape.new()
	idle.begin(0, state(50, false), Vector4.ZERO, "apron")
	idle.capture(state(95, true), Vector4.ZERO)
	idle.capture(state(600, true), Vector4.ZERO)
	check(idle.first_arm_tick() == -1 and not g.select(idle, 0, "apron"), "trimmed idle cannot prove onset")
	var powered := Tape.new()
	powered.begin(0, state(0, true), Vector4.ZERO, "apron")
	powered.capture(state(10, false), Vector4.ZERO)
	powered.capture(state(20, true), Vector4.ZERO)
	powered.capture(state(30, true), Vector4.ZERO)
	check(not g.select(powered, 0, "apron"), "already armed at reset, even with a later rising edge")
	check(g.select(t, 0, "apron") and g.armed_tick == 150 and not g.visible, "first observed arm")
	check(not g.step(state(10, true, Vector3(2, 0, 0)), 0, "apron", EYE) and not g.running, "different position")
	g.reset()
	check(not g.step(state(10, true), 0, "field", EYE) and not g.running, "pad changed during flight")
	g.reset()
	check(not g.step(state(10, true), 1, "apron", EYE), "map changed during flight")
	g.reset()
	t.capture(state(1275, true), Vector4.ZERO)
	check(not g.step(state(10, true), 0, "apron", EYE) and g.status == "Recording changed", "altered source")


func timing(g: Ghost) -> void:
	var tape := source()
	check(g.select(tape, 0, "apron"), "select")
	check(not g.step(state(390, false), 0, "apron", EYE) and not g.running, "wait for live arm")
	check(g.step(state(400, true), 0, "apron", EYE) and g.display_ms == 150, "alignment")
	check(g.step(state(900, true), 0, "apron", EYE), "ongoing")
	var expected := tape.sample(650)
	check(g.reference_ms == 650 and g.pose.origin.is_equal_approx(expected.p), "position")
	check(g.pose.basis.is_equal_approx(Basis(expected.q)), "attitude")
	check(is_equal_approx(g.distance_m, expected.p.length()), "separation")
	check(g._frame.transform.origin.is_equal_approx(expected.p) and
			g._frame.transform.basis.orthonormalized().is_equal_approx(Basis(expected.q)), "render transform")
	check(tape.cursor_ms == 931.25, "ghost leaves playback cursor unchanged")
	check(not g.step(state(901, false), 0, "apron", EYE) and not g.running and not g.visible, "live disarm")
	check(not g.step(state(950, true), 0, "apron", EYE), "no rearm without retry")
	check(not g.step(state(0, false), 0, "apron", EYE) and g.status == "Waiting for arm", "reset tick")
	check(g.step(state(100, true), 0, "apron", EYE), "next launch")
	check(not g.step(state(1150, true), 0, "apron", EYE) and g.status == "Finished", "skip across source disarm")
	check(not g.step(state(1160, true), 0, "apron", EYE), "second source flight ignored")
	g.reset()
	var delayed := state(400, true)
	delayed.camera_lag = 35
	delayed.camera_p = Vector3(.1, .1, .1)
	check(not g.step(delayed, 0, "apron", EYE) and g.running, "wait for camera")
	delayed.tick = 900
	check(g.step(delayed, 0, "apron", EYE), "delayed feed")
	check(g.display_ms == 615 and g.pose.origin.is_equal_approx(tape.sample(615).p), "one camera delay")
	check(is_equal_approx(g.distance_m, delayed.camera_p.distance_to(g.pose.origin)), "delayed separation")
	check(g.restart(400, 900) and g.step(state(900, true, Vector3.UP * 20), 0, "apron", EYE)
			and g.reference_ms == 650, "absolute retry")
	check(g.restart(400, 0, 900) and g.step(state(0, true, Vector3.UP * 20), 0, "apron", EYE)
			and g.reference_ms == 650, "rebased midair retry")
	check(g.step(state(20, true), 0, "apron", EYE) and g.reference_ms == 670, "retry continues")
	check(not g.step(state(19, true), 0, "apron", EYE) and g.status == "Reset required", "backwards tick")
	for bad in [[-1, 0, 500], [1, 0, 0], [0, -1, 0], [0, 0, 5555], [0, 0, -2], ["0", 0, 1]]:
		check(not g.restart(bad[0], bad[1], bad[2]) and not g.visible, "invalid retry")
	for bad in [null, {}, state(-1, true), state(4, true, Vector3.INF), state(4, true).merged({"camera_lag": 121})]:
		g.reset()
		check(not g.step(bad, 0, "apron", EYE) and not g.running, "invalid telemetry")


func launches(g: Ghost) -> void:
	var starts := {
		"Estuary/airfield": Vector3(200, .072, 1900),
		"Estuary/railyard": Vector3(-1900, .072, 200),
		"Estuary/gardens": Vector3(-200, .072, -1900),
		"Estuary/highland": Vector3(1900, .072, -200),
	}
	var count := 0
	for site in Tape.PADS.size():
		for key in Tape.PADS[site]:
			count += 1
			var p: Vector3 = starts.get(key, Vector3(0, .072, 0))
			var t := Tape.new()
			t.begin(site, state(0, false, p), Vector4.ZERO, key)
			t.capture(state(90, true, p), Vector4.ZERO)
			t.capture(state(290, true, p + Vector3.RIGHT * 2.), Vector4.ZERO)
			var live := Tape.new()
			live.begin(site, state(0, false, p), Vector4.ZERO, key)
			live.capture(state(75, true, p), Vector4.ZERO)
			var now := state(175, true, p + Vector3.LEFT)
			live.capture(now, Vector4.ZERO)
			var eye := p + EYE
			check(not g.select(t, site, key, t), "live source alias " + key)
			check(g.select(t, site, key, live) and g.armed_tick == t.first_arm_tick(), "launch " + key)
			t.seek(150.5)
			live.seek(50.25)
			check(g.step(now, site, key, eye, true, live) and g.reference_ms == 190
					and g.pose.origin.distance_to(p + Vector3.RIGHT) < .0002, "aligned at " + key)
			var frozen := g.pose
			check(g.step(now, site, key, eye, true, live) and g.pose == frozen and g.reference_ms == 190,
					"paused tick " + key)
			check(t.cursor_ms == 150.5 and live.cursor_ms == 50.25, "independent playheads " + key)
			var other: String = Tape.PADS[site][1] if key == Tape.PADS[site][0] else Tape.PADS[site][0]
			check(not g.step(now, site, other, eye, true, live) and g.status == "Different launch",
					"same map different pad " + key)
	check(count == 39, "all recording pad identities")
	print("GHOST pad identities=", count)


func branches(g: Ghost) -> void:
	var t := source()
	var live := Tape.new()
	live.begin(0, state(0, false), Vector4.ZERO, "apron")
	live.capture(state(50, true), Vector4.ZERO)
	check(g.select(t, 0, "apron", live), "separate tapes")
	check(g.step(state(50, true), 0, "apron", EYE, true, live), "live match")
	live.begin(0, state(0, false), Vector4.ZERO, "apron")
	live.capture(state(50, true), Vector4.ZERO)
	check(not g.step(state(50, true), 0, "apron", EYE, true, live)
			and g.status == "Reset required", "same-length live rebase")
	g.reset()
	check(g.step(state(50, true), 0, "apron", EYE, true, live), "live before skipped disarm")
	live.capture(state(51, false), Vector4.ZERO)
	live.capture(state(52, true), Vector4.ZERO)
	check(not g.step(state(52, true), 0, "apron", EYE, true, live)
			and g.status == "Disarmed", "skipped live disarm")
	g.reset()
	check(not g.step(state(52, true), 0, "apron", EYE, true, live)
			and g.status == "Disarmed", "late first draw cannot bind second arm")
	g.reset()
	check(not g.step(state(50, true), 0, "apron", EYE, true, live), "stale live state")
	g.reset()
	check(not g.step(state(52, true, Vector3.UP), 0, "apron", EYE, true, live), "wrong live position")
	var wrong := Tape.new()
	wrong.begin(0, state(0, false), Vector4.ZERO, "field")
	check(not g.select(t, 0, "apron", wrong), "same-site wrong live pad")
	check(not g.select(t, "0", "apron", live) and not g.select(t, 0, [], live),
			"malformed launch with live recording")
	check(g.select(t, 0, "apron"), "restore after mismatch")
	check(g.restart(50, 0, 250), "branch clock")
	var branch := Tape.new()
	branch.begin(0, state(0, false, Vector3.UP * 3), Vector4.ZERO, "apron")
	for tick in [0, 10, 70]:
		var off := state(tick, false, Vector3.UP * 3)
		if tick:
			branch.capture(off, Vector4.ZERO)
		check(not g.step(off, 0, "apron", EYE, true, branch) and g.reference_ms == 350
				and not g.visible, "fresh arm gate")
	for tick in [85, 185]:
		var flight := state(tick, true, Vector3.UP * 3)
		branch.capture(flight, Vector4.ZERO)
		check(g.step(flight, 0, "apron", EYE, true, branch)
				and g.reference_ms == 350 + tick - 85, "resume from selected progress")
	var disarm := state(186, false)
	branch.capture(disarm, Vector4.ZERO)
	check(not g.step(disarm, 0, "apron", EYE, true, branch) and g.status == "Disarmed", "branch disarm")
	check(g.restart(50, 450) and g.step(state(450, true), 0, "apron", EYE)
			and g.reference_ms == 550, "absolute recovery after branch")
	check(not g.step(state(1250, true), 0, "apron", EYE, true, t), "live cannot alias selected source")
	g.reset()
	check(not g.step(state(0, true), 0, "apron", EYE), "unannounced tick zero arm")
	var same := source()
	check(g.select(same, 0, "apron"), "mutation setup")
	same.begin(0, state(0, false), Vector4.ZERO, "apron")
	for i in range(t._first+1, t._next):
		var frame := t._frame(i)
		frame.p += Vector3.RIGHT
		same.capture(frame, Vector4.ZERO)
	check(same.count == t.count and same.end_tick == t.end_tick and same.first_arm_tick() == t.first_arm_tick(),
			"source fixture preserved size and timing")
	check(not g.step(state(50, true), 0, "apron", EYE) and g.status == "Recording changed",
			"same-size source replaced")
	check(not g.restart(50, 250) and not g.visible, "retry rejects changed recording")


func pages(g: Ghost) -> void:
	# KVR1 flags at the last, first and second row of adjacent pages.
	for gap in [Tape.PAGE_ROWS - 1, Tape.PAGE_ROWS, Tape.PAGE_ROWS + 1]:
		var t := Tape.new()
		t.begin(0, state(0, false), Vector4.ZERO, "apron")
		for tick in range(1, gap + 4):
			var frame := state(tick, tick != gap)
			frame.firmware = true
			frame.modes = 3
			t.capture(frame, Vector4.ZERO)
		check(g.select(t, 0, "apron") and g.armed_tick == 1, "page selection")
		check(g.step(state(1, true), 0, "apron", EYE)
				and g.step(state(gap - 1, true), 0, "apron", EYE), "before page disarm")
		check(not g.step(state(gap + 2, true), 0, "apron", EYE) and g.status == "Finished",
				"disarm with other flag bits set")
		check(not g.restart(1, 0, gap), "retry at disarm blocked")
		check(g.restart(1, 0, gap - 1) and g.step(state(0, true), 0, "apron", EYE),
				"retry before disarm allowed")


func visual(g: Ghost) -> void:
	var tape := source()
	check(g.select(tape, 0, "apron"), "visual setup")
	check(g.get_child_count() == 2 and g._frame is MeshInstance3D and g._trail is MeshInstance3D, "two renderers")
	for mesh in g.get_children():
		check(mesh.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF and
				mesh.gi_mode == GeometryInstance3D.GI_MODE_DISABLED, "no shadow or GI")
	check("depth_draw_never" in Ghost.INK.code and "depth_test_disabled" not in Ghost.INK.code, "normal depth test")
	var bounds := g._frame.mesh.get_aabb()
	check(bounds.size.x > .30 and bounds.size.z > .30 and bounds.size.y > .08, "three-dimensional shape")
	check(not g.step(state(400, true), 0, "apron", Vector3.ZERO) and g.running, "close-pass suppression")
	check(not g.step(state(420, true), 0, "apron", EYE * 30.) and g.running, "distance cutoff")
	g.occlusion_probe = sweep
	wall = .4
	check(not g.step(state(500, true), 0, "apron", EYE) and g.status == "Occluded", "occlusion")
	wall = NAN
	check(not g.step(state(600, true), 0, "apron", EYE), "invalid visibility probe")
	wall = -1.
	check(g.step(state(800, true), 0, "apron", EYE, true) and g.visible, "reappears after wall")
	check(g._ribbon.get_surface_count() == 1 and g._anchors.size() <= 16, "bounded trail")
	var path := g._ribbon.surface_get_arrays(0)
	var vertices: PackedVector3Array = path[Mesh.ARRAY_VERTEX]
	var colors: PackedColorArray = path[Mesh.ARRAY_COLOR]
	check(vertices.size() == 34 and colors.size() == 34, "fixed-time trail")
	check(colors[0].a > colors[16].a and colors[16].a > colors[-1].a and colors[-1].a == 0., "fade")
	check(((vertices[0] + vertices[1]) * .5).is_equal_approx(g.pose.origin), "head at centre of gravity")
	check(((vertices[-2] + vertices[-1]) * .5).is_equal_approx(tape.sample(230).p), "trail duration")
	var scale_hd := g._frame.transform.basis.get_scale()
	check(g.step(state(800, true), 0, "apron", EYE, false)
			and g._frame.transform.basis.get_scale().x > scale_hd.x, "analog visibility")
	g.reset()
	for ms in range(400, 801, 5):
		g.step(state(ms, true), 0, "apron", EYE, true)
	check(g._ribbon.surface_get_arrays(0)[Mesh.ARRAY_VERTEX] == vertices, "independent of update cadence")
	check(not g.step(state(800, true), 0, "apron", g.pose.origin) and g._ribbon.get_surface_count() == 0,
			"trail cleared at close pass")
	g.clear()
	check(not g.running and not g.visible and g.armed_tick < 0 and not g.restart(0, 0), "release")


func limits(g: Ghost) -> void:
	var t := Tape.new()
	t.begin(0, state(0, false), Vector4.ZERO, "apron")
	for i in range(1, 31):
		t.capture(state(20 * i, true, Vector3.RIGHT * (i - 1)), Vector4.ZERO)
	t.capture(state(620, true, Vector3.LEFT * 20.), Vector4.ZERO)
	t.capture(state(640, true, Vector3.LEFT * 20.), Vector4.ZERO)
	t.capture(state(1000, true, Vector3.LEFT * 20.), Vector4.ZERO)
	check(g.select(t, 0, "apron"), "fast clip")
	check(g.step(state(20, true), 0, "apron", EYE) and g._ribbon.get_surface_count() == 0, "no pre-arm trail")
	check(g.step(state(600, true), 0, "apron", EYE), "fast pass")
	var vertices: PackedVector3Array = g._ribbon.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var tail := (vertices[-2] + vertices[-1]) * .5
	check(is_equal_approx(g.pose.origin.distance_to(tail), Ghost.TRAIL_METRES), "trail length cap")
	check(g.step(state(620, true), 0, "apron", EYE) and g._ribbon.get_surface_count() == 0, "teleport break")
	check(g.step(state(640, true), 0, "apron", EYE) and g._ribbon.get_surface_count() == 0, "stationary point")
	check(not g.step(state(1001, true), 0, "apron", EYE) and g.status == "Finished", "last recorded tick")
	check(t.cursor_ms == 1000, "unchanged capture")


func _initialize() -> void:
	var ghost := Ghost.new()
	root.add_child(ghost)
	select_tests(ghost)
	timing(ghost)
	launches(ghost)
	branches(ghost)
	pages(ghost)
	visual(ghost)
	limits(ghost)
	ghost.free()
	print("GHOST checks=", checks, " failed=", failed)
	quit(0 if failed == 0 else 1)
