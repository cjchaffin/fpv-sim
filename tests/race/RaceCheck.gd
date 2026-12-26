extends SceneTree
## Headless verification suite for Kiln FPV 1.5b (Race Modes & Fly-to-Build).
## Run in an isolated scratch user:// directory so %APPDATA%\KilnFPV is never touched.

const World := preload("res://site/World.gd")
const Recording := preload("res://practice/Recording.gd")
const Course := preload("res://race/Course.gd")
const StockCourses := preload("res://race/StockCourses.gd")
const TrackBuilder := preload("res://race/TrackBuilder.gd")
const GateEditor := preload("res://race/GateEditor.gd")
const RaceLoop := preload("res://race/RaceLoop.gd")
const GateRenderer := preload("res://race/GateRenderer.gd")

const CAMERA := {"tilt": 25.0, "fov": 118.0, "hd": true, "camera_position": Vector3(0.0, 0.03, -0.08)}
const INPUT := Vector4(0.0, 0.2, 0.0, 0.5)

var checks := 0
var failed := 0


func check(ok: bool, detail: String) -> void:
	checks += 1
	if not ok:
		failed += 1
		if failed <= 25:
			printerr("RACE FAIL: ", detail)


func _make_state(ms: int, pos: Vector3, vel: Vector3, armed := true) -> Dictionary:
	return {
		"tick": ms, "p": pos, "q": Quaternion.IDENTITY, "v": vel,
		"camera_p": pos, "camera_q": Quaternion.IDENTITY,
		"camera_lag": 0, "control_lag": 0,
		"rates": Vector3.ZERO, "target": Vector3.ZERO,
		"motor": Vector4(0.3, 0.3, 0.3, 0.3), "rpm": Vector4(12000, 12000, 12000, 12000),
		"drive": Vector4(0.3, 0.3, 0.3, 0.3), "impact": 0.0, "peak": 0.0,
		"volts": 24.0, "amps": 18.0, "mah": 40.0, "soc": 0.9,
		"ground": pos.y, "hover": 0.22, "motor_limit": 100.0, "elapsed": ms * 0.001,
		"contacts": 0, "drops": 0, "armed": armed, "modes": 0, "firmware": true,
	}


func _test_stock_courses() -> void:
	var all := StockCourses.all()
	check(all.size() == 4, "4 stock courses loaded (got %d)" % all.size())
	var expected_maps := {"Northbank": false, "Tideway": false, "Violet": false, "Estuary": false}
	var seen_ids := {}
	var seen_types := {}
	var renderer := GateRenderer.new()
	root.add_child(renderer)
	for c in all:
		check(c.is_valid(), "stock course valid: " + c.id)
		check(not seen_ids.has(c.id), "unique stock id: " + c.id)
		seen_ids[c.id] = true
		expected_maps[c.map_key] = true
		check(c.pad_id in Recording.PADS[c.location], "stock pad valid: " + c.pad_id)
		check(c.gates.size() >= 8, "stock course has >= 8 gates: " + c.id)
		var lim := World.limit(c.location)
		for g in c.gates:
			var p: Vector3 = g.position
			check(absf(p.x) <= lim and absf(p.z) <= lim and p.y >= 2.0, "gate in bounds: " + c.id + "/" + g.id)
			var b := Course.gate_basis(g)
			check(absf(b.forward.length() - 1.0) < 0.001 and absf(b.right.dot(b.forward)) < 0.001, "orthonormal gate basis")
			seen_types[g.type] = true
		renderer.rebuild(c)
		check(renderer.get_child_count() == c.gates.size(), "renderer built %d gate nodes for %s" % [c.gates.size(), c.id])
		renderer.update_highlight(0, 1, -1)
	for m in expected_maps:
		check(expected_maps[m], "stock course present for map " + m)
	for t in Course.GATE_TYPES:
		check(seen_types.has(t), "stock courses cover gate type " + t)
	renderer.clear()
	renderer.queue_free()


func _test_course_json_and_store() -> void:
	var stock = StockCourses.by_id("kiln.stock.northbank.apron-circuit.v1")
	check(stock != null, "lookup stock course by id")
	var json_text: String = stock.to_json()
	var parsed = Course.from_json(json_text, true)
	check(parsed.is_valid(), "JSON round-trip valid")
	check(parsed.id == stock.id and parsed.name == stock.name and parsed.gates.size() == stock.gates.size(), "JSON round-trip metadata")
	check(parsed.gates[3].position.distance_to(stock.gates[3].position) < 0.01, "JSON round-trip gate position")
	check(absf(parsed.gates[3].pitch - stock.gates[3].pitch) < 0.05, "JSON round-trip dive pitch")

	# Aliases split_s -> double, pylon -> flag
	check(Course.normalize_gate_type("split_s") == "double", "alias split_s -> double")
	check(Course.normalize_gate_type("pylon") == "flag", "alias pylon -> flag")

	# Invalid schema rejection
	var bad_ver: Dictionary = stock.to_dict()
	bad_ver["schema_version"] = 99
	check(not Course.from_dict(bad_ver).is_valid(), "reject unsupported schema_version")

	var bad_pad: Dictionary = stock.to_dict()
	bad_pad["pad_id"] = "Violet/prism"
	check(not Course.from_dict(bad_pad).is_valid(), "reject cross-map pad_id")

	var bad_gates: Dictionary = stock.to_dict()
	bad_gates["gates"] = [bad_gates["gates"][0]]
	check(not Course.from_dict(bad_gates).is_valid(), "reject < 2 gates")

	var bad_oob: Dictionary = stock.to_dict()
	bad_oob["gates"][0]["position"] = [9999.0, 5.0, 0.0]
	check(not Course.from_dict(bad_oob).is_valid(), "reject out-of-bounds gate")

	# Save / load / list / delete custom course JSON in isolated user://
	var custom = stock.duplicate_course()
	custom.id = Course.make_custom_id("Unit Test Circuit", "Northbank")
	custom.name = "Unit Test Circuit"
	custom.stock = false
	var save_res := Course.save_custom(custom)
	check(save_res.ok, "save_custom succeeded")
	var loaded = Course.load_custom(custom.id)
	check(loaded.is_valid() and loaded.name == "Unit Test Circuit" and not loaded.stock, "load_custom round-trip")
	var listed := Course.list_custom(0)
	check(listed.size() >= 1, "list_custom finds saved course on Northbank")
	check(Course.list_custom(4).is_empty(), "list_custom filters by location")
	check(Course.delete_custom(custom.id), "delete_custom removes saved course")
	check(not Course.load_custom(custom.id).is_valid(), "deleted course no longer loads")


func _test_fly_to_build_spline() -> void:
	# Build a real Recording with:
	# 1) 120 m north straightaway (tests start gate + straightaway interval fill)
	# 2) Tight 120-degree right hairpin turn (tests turn apex detection + velocity-perpendicular yaw)
	# 3) Steep -42 deg dive (tests altitude transition -> dive gate)
	# 4) Live mid-flight gate drop via drop_gate_live()
	var builder := TrackBuilder.new()
	check(builder.begin_recording(0, "apron"), "begin_recording valid")
	var tape := Recording.new()
	var p := Vector3(0.0, 4.0, 66.0)
	check(tape.begin(0, _make_state(0, p, Vector3.ZERO, false), Vector4.ZERO, "apron", CAMERA), "tape.begin")

	var ms := 50
	var dropped_pos := Vector3.ZERO
	# Segment 1: straight north (-Z) at 20 m/s for 6.0 s = 120 m
	for i in range(1, 121):
		p = Vector3(0.0, 5.0, 66.0 - float(i) * 1.0)
		var v := Vector3(0.0, 0.0, -20.0)
		var s := _make_state(ms, p, v, true)
		tape.capture(s, INPUT)
		if i == 50:
			var drop := builder.drop_gate_live(s, "double")
			check(not drop.is_empty() and drop.type == "double", "live gate drop recorded")
			dropped_pos = drop.position
		ms += 50

	# Segment 2: sharp right turn arc (radius 10 m, 120 deg -> curvature 0.10 rad/m > SHARP_CURVATURE)
	var center := Vector3(10.0, 5.0, -54.0)
	for i in range(1, 41):
		var ang := PI + (float(i) / 40.0) * deg_to_rad(120.0)
		p = Vector3(center.x + cos(ang) * 10.0, 5.0 + float(i) * 0.45, center.z + sin(ang) * 10.0)
		var tangent := Vector3(-sin(ang), 0.25, cos(ang)).normalized() * 18.0
		tape.capture(_make_state(ms, p, tangent, true), INPUT)
		ms += 50

	# Segment 3: steep -42 deg dive for 2.5 s
	var dive_dir := Vector3(0.5, -0.9, 0.5).normalized()
	for i in range(1, 51):
		p += dive_dir * 0.9
		p.y = maxf(p.y, 3.0)
		tape.capture(_make_state(ms, p, dive_dir * 18.0, true), INPUT)
		ms += 50

	var course = builder.stop_and_generate(tape, {"name": "Auto Generated Line"})
	check(course.is_valid(), "Fly-to-Build generated valid course: " + course.error)
	check(course.gates.size() >= 4, "Fly-to-Build placed >= 4 gates (got %d)" % course.gates.size())

	# Check live-dropped gate was preserved near dropped_pos with type double
	var found_live := false
	var found_dive := false
	var found_apex := false
	for g in course.gates:
		if g.position.distance_to(dropped_pos) < 1.0 and g.type == "double":
			found_live = true
		if g.type == "dive" and g.pitch < -20.0:
			found_dive = true
		if g.type == "flag" or g.label.begins_with("Apex"):
			found_apex = true
	check(found_live, "live-dropped gate preserved in generated course")
	check(found_dive, "steep dive auto-generated dive gate with negative pitch")
	check(found_apex, "sharp turn auto-generated apex/flag gate")

	# Check first gate is oriented perpendicular to north velocity (-Z -> yaw ~ 0 deg)
	var b0 := Course.gate_basis(course.gates[0])
	check(b0.forward.dot(Vector3(0.0, 0.0, -1.0)) > 0.95, "start gate oriented perpendicular to velocity")


func _test_review_and_nudge() -> void:
	var stock = StockCourses.by_id("kiln.stock.northbank.apron-circuit.v1")
	var ed := GateEditor.new()
	check(ed.open(stock), "editor open stock copy")
	var orig_count: int = ed.course.gates.size()
	var p0: Vector3 = ed.current_gate().position
	var yaw0: float = ed.current_gate().yaw

	# Stepping (G / Shift+G)
	check(ed.step(1) == 1, "step forward to gate 1")
	check(ed.step(-1) == 0, "step backward to gate 0")
	check(ed.step(-1) == orig_count - 1, "step backward wraps to last gate")
	ed.select(0)

	# Nudge position, height, yaw, pitch
	check(ed.nudge_position(2.0, 3.0, true), "nudge_position")
	check(ed.current_gate().position.distance_to(p0) > 3.0, "position changed")
	var y_before: float = ed.current_gate().position.y
	check(ed.nudge_height(2.5), "nudge_height")
	check(absf(ed.current_gate().position.y - (y_before + 2.5)) < 0.001, "height changed +2.5m")
	check(ed.nudge_yaw(45.0), "nudge_yaw")
	check(absf(ed.current_gate().yaw - Course.normalize_yaw_deg(yaw0 + 45.0)) < 0.01, "yaw changed +45deg")
	check(ed.nudge_pitch(-30.0), "nudge_pitch")
	check(absf(ed.current_gate().pitch + 30.0) < 0.01, "pitch changed -30deg")

	# Swap gate types
	var t1 := ed.cycle_type(1)
	check(t1 == "dive" and ed.current_gate().pitch <= -10.0, "cycle_type -> dive")
	var t2 := ed.cycle_type(1)
	check(t2 == "double", "cycle_type -> double")
	var t3 := ed.cycle_type(1)
	check(t3 == "flag", "cycle_type -> flag")

	# Add & Delete gate + Undo
	var added_idx := ed.add_gate_after(0)
	check(added_idx == 1 and ed.course.gates.size() == orig_count + 1, "add_gate_after inserted gate")
	check(ed.delete_gate(1) and ed.course.gates.size() == orig_count, "delete_gate removed gate")
	check(ed.undo() and ed.course.gates.size() == orig_count + 1, "undo restored deleted gate")

	# Camera preview transform
	var cam := ed.preview_camera_transform()
	check(cam.origin.is_finite() and cam.basis.is_finite(), "preview_camera_transform finite")

	# Cannot delete below MIN_GATES
	while ed.course.gates.size() > Course.MIN_GATES:
		ed.delete_gate(0)
	check(not ed.delete_gate(0), "refuses deleting below MIN_GATES")


func _test_race_loop_and_pb_ghost() -> void:
	# Small 2-gate, 2-lap course for deterministic timing & PB/ghost checks
	var c = Course.from_dict({
		"schema_version": 1,
		"id": "custom.northbank.loop-test.v1",
		"name": "Loop Test",
		"map": "Northbank",
		"location": 0,
		"pad_id": "apron",
		"laps": 2,
		"closed": true,
		"gates": [
			Course.make_gate(0, Vector3(0.0, 5.0, 40.0), 0.0, "standard"),
			Course.make_gate(1, Vector3(0.0, 5.0, 10.0), 0.0, "flag"),
		],
	})
	check(c.is_valid(), "2-gate test course valid")

	var lp := RaceLoop.new()
	check(lp.begin(c, "freestyle5", false), "race begin with countdown")
	check(lp.state == RaceLoop.State.COUNTDOWN and lp.countdown_label() == "3", "countdown starts at 3")
	lp.step(1.1, Vector3(0.0, 5.0, 60.0), Vector3.ZERO, false)
	check(lp.countdown_label() == "2", "countdown reaches 2")
	lp.step(1.0, Vector3(0.0, 5.0, 60.0), Vector3.ZERO, false)
	check(lp.countdown_label() == "1", "countdown reaches 1")
	lp.step(1.0, Vector3(0.0, 5.0, 60.0), Vector3.ZERO, false)
	check(lp.state == RaceLoop.State.RACING and lp.countdown_label() == "GO!", "countdown transitions to RACING + GO!")

	# Reverse pass should NOT trigger gate 0
	lp.step(0.1, Vector3(0.0, 5.0, 38.0), Vector3(0.0, 0.0, 10.0), true)
	var rev := lp.step(0.1, Vector3(0.0, 5.0, 42.0), Vector3(0.0, 0.0, 10.0), true)
	check(rev.passed == -1, "reverse pass rejected")

	# Outside-aperture forward pass triggers MISSED GATE
	lp.step(0.1, Vector3(12.0, 5.0, 42.0), Vector3(0.0, 0.0, -10.0), true)
	var miss := lp.step(0.1, Vector3(12.0, 5.0, 38.0), Vector3(0.0, 0.0, -10.0), true)
	check(miss.missed == 0 and lp.missed_gate == 0 and lp.missed_count == 1, "missed-gate detected on outside pass")

	# Build a valid ghost Recording for PB save
	var tape := Recording.new()
	tape.begin(0, _make_state(0, Vector3(0.0, 5.0, 66.0), Vector3.ZERO, false), Vector4.ZERO, "apron", CAMERA)
	tape.capture(_make_state(500, Vector3(0.0, 5.0, 40.0), Vector3(0.0, 0.0, -20.0), true), INPUT)
	tape.capture(_make_state(1000, Vector3(0.0, 5.0, 10.0), Vector3(0.0, 0.0, -20.0), true), INPUT)

	# Closed loop: GO! -> Gate 0 starts Lap 1 (holeshot) -> Gate 1 -> Gate 0 closes Lap 1
	# -> Gate 1 -> Gate 0 closes Lap 2 and finishes.
	check(not lp.lap_started and lp.next_gate == 0, "closed loop waits for Start/Finish before Lap 1")
	check(lp.target_gate_label() == "START / FINISH", "Gate 0 is labelled START / FINISH at launch")
	lp.step(0.5, Vector3(0.0, 5.0, 42.0), Vector3(0.0, 0.0, -10.0), true, tape)
	var p1 := lp.step(0.5, Vector3(0.0, 5.0, 38.0), Vector3(0.0, 0.0, -10.0), true, tape)
	check(p1.passed == 0 and lp.missed_gate == -1, "passing gate 0 clears missed state")
	check(lp.lap_started and lp.holeshot_ms > 0.0 and p1.lap_completed == -1, "first Gate 0 crossing starts Lap 1 and records holeshot")
	check(lp.lap_times_ms.is_empty() and lp.current_lap == 1 and lp.next_gate == 1, "Lap 1 is not completed by the holeshot")
	check(absf(lp.holeshot_ms - lp.last_split_ms) < 0.01, "holeshot time matches the first Start/Finish split")
	lp.step(0.5, Vector3(0.0, 5.0, 12.0), Vector3(0.0, 0.0, -10.0), true, tape)
	var p2 := lp.step(0.5, Vector3(0.0, 5.0, 8.0), Vector3(0.0, 0.0, -10.0), true, tape)
	check(p2.passed == 1 and p2.lap_completed == -1 and lp.next_gate == 0 and lp.current_lap == 1, "Gate 1 wraps back to Start/Finish without closing the lap")
	check(lp.target_gate_label() == "START / FINISH", "return to Gate 0 before the final lap is START / FINISH")

	# Crossing Gate 0 closes Lap 1 and starts Lap 2
	lp.step(0.5, Vector3(0.0, 5.0, 42.0), Vector3(0.0, 0.0, -10.0), true, tape)
	var lap1 := lp.step(0.5, Vector3(0.0, 5.0, 38.0), Vector3(0.0, 0.0, -10.0), true, tape)
	check(lap1.passed == 0 and lap1.lap_completed == 1 and not lap1.finished, "Gate 0 closes Lap 1")
	check(lp.current_lap == 2 and lp.next_gate == 1 and lp.lap_times_ms.size() == 1, "Lap 2 starts at the same Start/Finish crossing")
	check(lp.target_gate_label() == "GATE 02", "next target after closing a lap is Gate 1")
	lp.step(0.5, Vector3(0.0, 5.0, 12.0), Vector3(0.0, 0.0, -10.0), true, tape)
	var mid := lp.step(0.5, Vector3(0.0, 5.0, 8.0), Vector3(0.0, 0.0, -10.0), true, tape)
	check(mid.passed == 1 and mid.lap_completed == -1 and lp.next_gate == 0 and lp.state == RaceLoop.State.RACING, "final-lap Gate 1 does not finish the race")
	check(lp.target_gate_label() == "FINISH", "final return to Gate 0 is labelled FINISH")

	# Crossing Gate 0 on the final lap finishes and saves PB + ghost
	lp.step(0.5, Vector3(0.0, 5.0, 42.0), Vector3(0.0, 0.0, -10.0), true, tape)
	var fin := lp.step(0.5, Vector3(0.0, 5.0, 38.0), Vector3(0.0, 0.0, -10.0), true, tape)
	check(fin.finished and fin.new_pb and fin.lap_completed == 2 and lp.state == RaceLoop.State.FINISHED, "final Gate 0 crossing finishes the race and saves first PB")
	check(lp.lap_times_ms.size() == 2 and lp.best_lap_ms > 0.0 and lp.total_time_ms > 0.0, "lap & total times recorded")
	check(absf(lp.total_time_ms - (lp.holeshot_ms + lp.lap_times_ms[0] + lp.lap_times_ms[1])) < 0.05, "total time is holeshot plus both laps")

	# Verify PB + Ghost loaded back cleanly for freestyle5
	var pb := RaceLoop.load_pb("Northbank", c.id, "freestyle5")
	check(not pb.is_empty() and absf(float(pb.total_time_ms) - lp.total_time_ms) < 1.0, "PB persisted for freestyle5")
	var ghost_tape = RaceLoop.load_pb_ghost("Northbank", c.id, "freestyle5")
	check(ghost_tape != null and ghost_tape.count == 3, "PB ghost KVR persisted & verified")

	# Verify class isolation: racer5 has no PB yet
	check(RaceLoop.load_pb("Northbank", c.id, "racer5").is_empty(), "PB isolated per aircraft_class (racer5 empty)")

	# Run a faster race on freestyle5 -> verifies negative split delta & PB overwrite
	var fast := RaceLoop.new()
	fast.begin(c, "freestyle5", true)
	fast.step(0.1, Vector3(0.0, 5.0, 42.0), Vector3(0.0, 0.0, -25.0), true, tape)
	fast.step(0.1, Vector3(0.0, 5.0, 38.0), Vector3(0.0, 0.0, -25.0), true, tape)
	check(fast.has_split_delta and fast.last_split_delta_ms < 0.0, "faster run produces negative split delta vs PB")
	check(fast.lap_started and fast.lap_times_ms.is_empty(), "faster run holeshot does not close a lap")
	fast.step(0.1, Vector3(0.0, 5.0, 12.0), Vector3(0.0, 0.0, -25.0), true, tape)
	fast.step(0.1, Vector3(0.0, 5.0, 8.0), Vector3(0.0, 0.0, -25.0), true, tape)
	fast.step(0.1, Vector3(0.0, 5.0, 42.0), Vector3(0.0, 0.0, -25.0), true, tape)
	var fast_lap := fast.step(0.1, Vector3(0.0, 5.0, 38.0), Vector3(0.0, 0.0, -25.0), true, tape)
	check(fast_lap.lap_completed == 1 and not fast_lap.finished, "faster run closes Lap 1 on Start/Finish")
	fast.step(0.1, Vector3(0.0, 5.0, 12.0), Vector3(0.0, 0.0, -25.0), true, tape)
	fast.step(0.1, Vector3(0.0, 5.0, 8.0), Vector3(0.0, 0.0, -25.0), true, tape)
	fast.step(0.1, Vector3(0.0, 5.0, 42.0), Vector3(0.0, 0.0, -25.0), true, tape)
	var fast_fin := fast.step(0.1, Vector3(0.0, 5.0, 38.0), Vector3(0.0, 0.0, -25.0), true, tape)
	check(fast_fin.finished and fast_fin.new_pb, "faster run updates PB")

	# Run a slower race -> must NOT overwrite PB
	var slow := RaceLoop.new()
	slow.begin(c, "freestyle5", true)
	# Holeshot, then two full laps, each closed by returning through Gate 0.
	for _pass in 5:
		slow.step(1.0, Vector3(0.0, 5.0, 42.0), Vector3(0.0, 0.0, -5.0), true, tape)
		slow.step(1.0, Vector3(0.0, 5.0, 38.0), Vector3(0.0, 0.0, -5.0), true, tape)
		slow.step(1.0, Vector3(0.0, 5.0, 12.0), Vector3(0.0, 0.0, -5.0), true, tape)
		slow.step(1.0, Vector3(0.0, 5.0, 8.0), Vector3(0.0, 0.0, -5.0), true, tape)
	slow.step(1.0, Vector3(0.0, 5.0, 42.0), Vector3(0.0, 0.0, -5.0), true, tape)
	slow.step(1.0, Vector3(0.0, 5.0, 38.0), Vector3(0.0, 0.0, -5.0), true, tape)
	check(slow.state == RaceLoop.State.FINISHED and not slow.is_new_pb, "slower run does not overwrite PB")

	# Open / point-to-point still finishes on the last gate.
	var open_course = Course.from_dict({
		"schema_version": 1,
		"id": "custom.northbank.sprint-test.v1",
		"name": "Sprint Test",
		"map": "Northbank",
		"location": 0,
		"pad_id": "apron",
		"laps": 1,
		"closed": false,
		"gates": [
			Course.make_gate(0, Vector3(0.0, 5.0, 40.0), 0.0, "standard"),
			Course.make_gate(1, Vector3(0.0, 5.0, 10.0), 0.0, "standard"),
		],
	})
	check(open_course.is_valid() and not open_course.closed, "open point-to-point course valid")
	var sprint := RaceLoop.new()
	sprint.begin(open_course, "freestyle5", true)
	sprint.step(0.2, Vector3(0.0, 5.0, 42.0), Vector3(0.0, 0.0, -20.0), true)
	var open_start := sprint.step(0.2, Vector3(0.0, 5.0, 38.0), Vector3(0.0, 0.0, -20.0), true)
	check(open_start.passed == 0 and sprint.next_gate == 1 and not open_start.finished, "open course advances from Gate 0")
	sprint.step(0.2, Vector3(0.0, 5.0, 12.0), Vector3(0.0, 0.0, -20.0), true)
	var open_fin := sprint.step(0.2, Vector3(0.0, 5.0, 8.0), Vector3(0.0, 0.0, -20.0), true)
	check(open_fin.finished and sprint.state == RaceLoop.State.FINISHED, "open course finishes on the last gate")



const RaceController := preload("res://race/RaceController.gd")


class MouseWorld:
	const NAMES := ["Northbank Works", "Tideway Docks", "Red Mesa", "Meridian Plaza", "Violet City", "Estuary Quays"]


class MouseDeck extends RefCounted:
	var pointer := Vector2(-1, -1)
	var targets: Array = []
	var w := 1920.0
	var h := 1080.0
	var sim
	var LIME := Color("fff1dd")
	var WHITE := Color("fffaf6")
	var MUTED := Color("e4dbd6")
	var HEAD = null
	var MONO = null
	var BOLD = null
	var BODY = null

	func tile(_x, _y, _wi, _he, _c = Color.BLACK) -> void:
		pass

	func marker(_x, _y, _text, _color = Color.WHITE) -> void:
		pass

	func label(_value, _x, _y, _px = 21, _color = Color.WHITE, _font = null, _align = 0, _limit = 0.0) -> void:
		pass

	func surface(_rect, _c, _radius) -> void:
		pass

	func hit(x, y, wi, he, id) -> bool:
		var rect := Rect2(x, y, wi, he)
		targets.append([rect, id])
		return rect.has_point(pointer)

	func button(x, y, wi, he, id, _text, _em = false, disabled = false) -> void:
		if not disabled:
			hit(x, y, wi, he, id)

	func activate(p: Vector2) -> void:
		for i in range(targets.size() - 1, -1, -1):
			if targets[i][0].has_point(p):
				sim.action(targets[i][1])
				return

	func queue_redraw() -> void:
		pass

	func center_of(id: String) -> Vector2:
		for t in targets:
			if t[1] == id:
				return t[0].get_center()
		return Vector2(-1, -1)


class MouseSim extends RefCounted:
	var deck
	var page := "home"
	var location := 0
	var aircraft := {}
	var shade := ColorRect.new()
	var glyphs := TextureRect.new()
	var World = MouseWorld
	var launched := false
	var site = null
	var practice = null
	var camera = null
	var race

	func action(id: String) -> void:
		if race and race.panel != "":
			race.press(id)

	func launch() -> void:
		launched = true
		page = "flight"

	func pause_flight() -> void:
		page = "pause"


func _mouse_motion(pos: Vector2) -> InputEventMouseMotion:
	var ev := InputEventMouseMotion.new()
	ev.position = pos
	return ev


func _mouse_button(pos: Vector2, pressed: bool, button := MOUSE_BUTTON_LEFT) -> InputEventMouseButton:
	var ev := InputEventMouseButton.new()
	ev.position = pos
	ev.pressed = pressed
	ev.button_index = button
	return ev


func _paint_race(ctrl, deck) -> void:
	deck.targets.clear()
	ctrl.draw(deck)


func _click_race(ctrl, deck, id: String) -> bool:
	_paint_race(ctrl, deck)
	var pos: Vector2 = deck.center_of(id)
	if pos.x < 0.0:
		return false
	ctrl.input(_mouse_motion(pos))
	ctrl.input(_mouse_button(pos, true))
	ctrl.input(_mouse_button(pos, false))
	return true


func _test_race_menu_mouse() -> void:
	var deck := MouseDeck.new()
	var sim := MouseSim.new()
	sim.deck = deck
	deck.sim = sim
	var ctrl = RaceController.new()
	ctrl.sim = sim
	ctrl._sync_default_course()
	sim.race = ctrl
	ctrl.panel = "hub"
	ctrl._sync_default_course()
	check(ctrl.selected_course != null, "mouse fixture has a selected course")

	_paint_race(ctrl, deck)
	var start_pos: Vector2 = deck.center_of("race/start")
	check(start_pos.x >= 0.0, "hub draws race/start hit target")
	check(deck.center_of("race/edit").x >= 0.0, "hub draws race/edit hit target")
	check(deck.center_of("race/export").x >= 0.0, "hub draws race/export hit target")
	check(deck.center_of("race/close").x >= 0.0, "hub draws race/close hit target")
	check(deck.center_of("race/build_start").x >= 0.0, "hub draws race/build_start hit target")

	var hover := Vector2(start_pos.x + 3.0, start_pos.y + 2.0)
	ctrl.input(_mouse_motion(hover))
	check(deck.pointer == hover, "mouse motion forwards to deck.pointer")

	deck.pointer = Vector2(-1, -1)
	ctrl.input(_mouse_button(start_pos, false))
	check(deck.pointer == start_pos, "left-button release updates deck.pointer")
	check(ctrl.panel == "hub" and ctrl.mode == "off", "left-button release does not activate a race button")

	ctrl.input(_mouse_button(start_pos, true, MOUSE_BUTTON_RIGHT))
	check(ctrl.panel == "hub" and ctrl.mode == "off", "right click does not activate a race button")

	check(_click_race(ctrl, deck, "race/export"), "click race/export hits its target")
	check(ctrl.message.begins_with("Saved JSON:"), "clicking race/export saves the selected course (" + ctrl.message + ")")
	check(ctrl.panel == "hub", "export leaves the race hub open")

	check(_click_race(ctrl, deck, "race/edit"), "click race/edit hits its target")
	check(ctrl.panel == "editor", "clicking race/edit opens Review & Nudge")

	_paint_race(ctrl, deck)
	check(deck.center_of("race/ed/close").x >= 0.0, "editor draws race/ed/close hit target")
	check(_click_race(ctrl, deck, "race/ed/close"), "click race/ed/close hits its target")
	check(ctrl.panel == "hub", "clicking race/ed/close returns to the hub")

	check(_click_race(ctrl, deck, "race/start"), "click race/start hits its target")
	check(ctrl.mode == "race" and ctrl.panel == "" and sim.launched, "clicking race/start starts the race")

	ctrl.panel = "hub"
	ctrl.mode = "off"
	sim.page = "home"
	sim.launched = false
	check(_click_race(ctrl, deck, "race/close"), "click race/close hits its target")
	check(ctrl.panel == "", "clicking race/close closes the race menu")

	var esc := InputEventKey.new()
	esc.pressed = true
	esc.keycode = KEY_ESCAPE
	ctrl.panel = "hub"
	ctrl.input(esc)
	check(ctrl.panel == "", "Escape still closes the race menu after the mouse fix")

	sim.shade.free()
	sim.glyphs.free()


func _initialize() -> void:
	_test_stock_courses()
	_test_course_json_and_store()
	_test_fly_to_build_spline()
	_test_review_and_nudge()
	_test_race_loop_and_pb_ghost()
	_test_race_menu_mouse()
	print("RACE_CHECK checks=%d failed=%d" % [checks, failed])
	quit(0 if failed == 0 else 1)
