extends RefCounted
## Race loop state machine: 3-2-1 pad launch countdown, swept oriented gate
## trigger volumes (forward pass), missed-gate detection, live split & lap
## timing, and automatic PB + ghost persistence per (map, course, class).

const Course := preload("res://race/Course.gd")
const Recording := preload("res://practice/Recording.gd")

const RECORDS_FOLDER := "race-records-v1"
const RECORDS_FILE := "records.json"
const GHOSTS_SUBDIR := "ghosts"
const COUNTDOWN_SECONDS := 3.0
const GO_BANNER_SECONDS := 1.0
const MISSED_BANNER_SECONDS := 2.5
const DEFAULT_CLASS_ID := "freestyle5"

enum State { IDLE, COUNTDOWN, RACING, FINISHED }

var state: int = State.IDLE
var course
var aircraft_class := DEFAULT_CLASS_ID
var countdown_remaining := 0.0
var go_banner_remaining := 0.0
var race_elapsed_ms := 0.0
var lap_elapsed_ms := 0.0
var current_lap := 1
var next_gate := 0
var gates_passed := 0
var missed_gate := -1
var missed_count := 0
var missed_banner_remaining := 0.0
var last_split_ms := -1.0
var last_split_delta_ms := 0.0
var has_split_delta := false
var best_lap_ms := -1.0
var total_time_ms := -1.0
var is_new_pb := false
var gate_splits_ms: Array[float] = []
var lap_times_ms: Array[float] = []
var cleared_gates: Array[bool] = []
var pb_record := {}
var last_event := ""
var lap_started := false
var holeshot_ms := -1.0
var _lap_start_ms := 0.0
var _prev_pos := Vector3.ZERO
var _prev_ms := 0.0
var _has_prev := false


static func record_key(map_key: String, course_id: String, class_id := DEFAULT_CLASS_ID) -> String:
	var c_id := Course.sanitize_id(class_id)
	if c_id.is_empty():
		c_id = DEFAULT_CLASS_ID
	return "%s::%s::%s" % [Course.sanitize_id(map_key), Course.sanitize_id(course_id), c_id]


static func _ghost_filename(key: String) -> String:
	var h := HashingContext.new()
	h.start(HashingContext.HASH_SHA256)
	h.update(key.to_utf8_buffer())
	return h.finish().hex_encode().left(24) + ".kvr"


static func format_time_ms(ms: float) -> String:
	if ms < 0.0 or not is_finite(ms):
		return "--:--.--"
	var total_cs := int(roundi(ms / 10.0))
	var cs := total_cs % 100
	var total_s := total_cs / 100
	var secs := total_s % 60
	var mins := total_s / 60
	return "%02d:%02d.%02d" % [mins, secs, cs]


static func format_delta_ms(delta_ms: float) -> String:
	var sign_str := "+" if delta_ms >= 0.0 else "-"
	return "%s%.2fs" % [sign_str, absf(delta_ms) / 1000.0]


func reset() -> void:
	state = State.IDLE
	countdown_remaining = 0.0
	go_banner_remaining = 0.0
	race_elapsed_ms = 0.0
	lap_elapsed_ms = 0.0
	current_lap = 1
	next_gate = 0
	gates_passed = 0
	missed_gate = -1
	missed_count = 0
	missed_banner_remaining = 0.0
	last_split_ms = -1.0
	last_split_delta_ms = 0.0
	has_split_delta = false
	best_lap_ms = -1.0
	total_time_ms = -1.0
	is_new_pb = false
	gate_splits_ms.clear()
	lap_times_ms.clear()
	cleared_gates.clear()
	last_event = ""
	lap_started = false
	holeshot_ms = -1.0
	_lap_start_ms = 0.0
	_has_prev = false


func _reset_cleared_gates() -> void:
	cleared_gates.clear()
	if course != null and course.is_valid():
		cleared_gates.resize(course.gates.size())
		for i in cleared_gates.size():
			cleared_gates[i] = false


func is_gate_cleared(idx: int) -> bool:
	return idx >= 0 and idx < cleared_gates.size() and cleared_gates[idx]


func begin(target_course, class_id := DEFAULT_CLASS_ID, skip_countdown := false) -> bool:
	reset()
	if target_course == null or not target_course.is_valid():
		return false
	course = target_course
	_reset_cleared_gates()
	aircraft_class = Course.sanitize_id(class_id)
	if aircraft_class.is_empty():
		aircraft_class = DEFAULT_CLASS_ID
	pb_record = load_pb(course.map_key, course.id, aircraft_class)
	if skip_countdown:
		state = State.RACING
		go_banner_remaining = GO_BANNER_SECONDS
		last_event = "GO!"
	else:
		state = State.COUNTDOWN
		countdown_remaining = COUNTDOWN_SECONDS
		last_event = "3"
	return true


func countdown_label() -> String:
	if state == State.COUNTDOWN:
		return str(maxi(1, ceili(countdown_remaining)))
	if state == State.RACING and go_banner_remaining > 0.0:
		return "GO!"
	return ""


func step(dt: float, pos: Vector3, vel: Vector3, armed: bool, tape = null, allow_write := true) -> Dictionary:
	var events := {"passed": -1, "missed": -1, "lap_completed": -1, "finished": false, "new_pb": false}
	if state == State.IDLE or state == State.FINISHED or course == null or not pos.is_finite():
		return events
	var step_dt := maxf(0.0, dt)
	if state == State.COUNTDOWN:
		countdown_remaining -= step_dt
		if countdown_remaining <= 0.0:
			countdown_remaining = 0.0
			state = State.RACING
			go_banner_remaining = GO_BANNER_SECONDS
			_prev_pos = pos
			_prev_ms = 0.0
			_has_prev = true
			last_event = "GO!"
		else:
			last_event = countdown_label()
		return events

	# State.RACING
	if go_banner_remaining > 0.0:
		go_banner_remaining = maxf(0.0, go_banner_remaining - step_dt)
	if missed_banner_remaining > 0.0:
		missed_banner_remaining = maxf(0.0, missed_banner_remaining - step_dt)

	var prev_ms := race_elapsed_ms
	race_elapsed_ms += step_dt * 1000.0
	# Closed-loop laps are timed from the first Start/Finish crossing, not from GO!.
	if not course.closed or lap_started:
		lap_elapsed_ms += step_dt * 1000.0

	if not _has_prev:
		_prev_pos = pos
		_prev_ms = prev_ms
		_has_prev = true
		return events

	var target: Dictionary = course.gates[next_gate]
	var target_out_sign := Course.flag_outside_sign(course.gates, next_gate, course.closed) if str(target.get("type", "")) == "flag" else 0.0
	var hit := check_gate_crossing(target, _prev_pos, pos, vel, target_out_sign)
	if hit.crossed and hit.forward and hit.inside:
		var cross_ms := lerpf(_prev_ms, race_elapsed_ms, hit.t)
		events.passed = next_gate
		gates_passed += 1
		gate_splits_ms.append(cross_ms)
		last_split_ms = cross_ms
		missed_gate = -1
		missed_banner_remaining = 0.0
		# Split delta vs PB at the same overall gate index.
		var pb_splits = pb_record.get("gate_splits_ms", [])
		if pb_splits is Array and gates_passed - 1 < pb_splits.size():
			last_split_delta_ms = cross_ms - float(pb_splits[gates_passed - 1])
			has_split_delta = true
		else:
			has_split_delta = false
		last_event = "GATE %02d" % (next_gate + 1)

		if course.closed:
			_advance_closed(cross_ms, tape, allow_write, events)
		else:
			_advance_open(cross_ms, tape, allow_write, events)
	else:
		# Missed-gate detection:
		# 1) Flew forward across the target gate's plane outside its aperture (within reasonable proximity)
		# 2) Or flew forward through the subsequent gate while skipping the active target gate.
		var missed_now := false
		if hit.crossed and hit.forward and not hit.inside and hit.plane_dist <= maxf(float(target.width), float(target.height)) * 4.0:
			missed_now = true
		elif course.gates.size() > 1:
			var upcoming_idx: int = (next_gate + 1) % course.gates.size()
			var upcoming_gate: Dictionary = course.gates[upcoming_idx]
			var up_out_sign := Course.flag_outside_sign(course.gates, upcoming_idx, course.closed) if str(upcoming_gate.get("type", "")) == "flag" else 0.0
			var upcoming_hit := check_gate_crossing(upcoming_gate, _prev_pos, pos, vel, up_out_sign)
			if upcoming_hit.crossed and upcoming_hit.forward and upcoming_hit.inside:
				missed_now = true
		if missed_now and missed_gate != next_gate:
			missed_gate = next_gate
			missed_count += 1
			missed_banner_remaining = MISSED_BANNER_SECONDS
			events.missed = next_gate
			last_event = "MISSED GATE %02d" % (next_gate + 1)

	_prev_pos = pos
	_prev_ms = race_elapsed_ms
	return events



func _finish_race(cross_ms: float, tape, allow_write: bool, events: Dictionary) -> void:
	state = State.FINISHED
	total_time_ms = cross_ms
	events.finished = true
	last_event = "FINISH %s" % format_time_ms(total_time_ms)
	if allow_write:
		var saved := maybe_save_pb(tape)
		events.new_pb = saved
		is_new_pb = saved


func _record_lap(cross_ms: float) -> float:
	var lap_ms := cross_ms - _lap_start_ms
	lap_times_ms.append(lap_ms)
	if best_lap_ms < 0.0 or lap_ms < best_lap_ms:
		best_lap_ms = lap_ms
	return lap_ms


# Closed loop (MultiGP / Velocidrone): Gate 0 is Start/Finish.
# The first forward crossing of Gate 0 starts Lap 1 (holeshot). After gates
# 1..N-1, next_gate wraps back to Gate 0. Crossing Gate 0 again closes the lap.
func _advance_closed(cross_ms: float, tape, allow_write: bool, events: Dictionary) -> void:
	if next_gate == 0 and not lap_started:
		holeshot_ms = cross_ms
		lap_started = true
		_lap_start_ms = cross_ms
		lap_elapsed_ms = maxf(0.0, race_elapsed_ms - cross_ms)
		_reset_cleared_gates()
		next_gate = 1
		last_event = "LAP 1 / %d" % course.laps
		return
	if next_gate == 0 and lap_started:
		_record_lap(cross_ms)
		events.lap_completed = current_lap
		if current_lap >= course.laps:
			if 0 < cleared_gates.size():
				cleared_gates[0] = true
			_finish_race(cross_ms, tape, allow_write, events)
		else:
			current_lap += 1
			_lap_start_ms = cross_ms
			lap_elapsed_ms = maxf(0.0, race_elapsed_ms - cross_ms)
			_reset_cleared_gates()
			next_gate = 1
			last_event = "LAP %d / %d" % [current_lap, course.laps]
		return
	if next_gate >= 0 and next_gate < cleared_gates.size():
		cleared_gates[next_gate] = true
	var next_idx := next_gate + 1
	if next_idx >= course.gates.size():
		next_gate = 0
	else:
		next_gate = next_idx


# Open / point-to-point: Gate 0 through Gate N-1. The last gate ends the lap.
func _advance_open(cross_ms: float, tape, allow_write: bool, events: Dictionary) -> void:
	var next_idx := next_gate + 1
	if next_idx >= course.gates.size():
		var prev_lap_total := 0.0
		for lt in lap_times_ms:
			prev_lap_total += lt
		var lap_ms := cross_ms - prev_lap_total
		lap_times_ms.append(lap_ms)
		if best_lap_ms < 0.0 or lap_ms < best_lap_ms:
			best_lap_ms = lap_ms
		events.lap_completed = current_lap
		if current_lap >= course.laps:
			if next_gate >= 0 and next_gate < cleared_gates.size():
				cleared_gates[next_gate] = true
			_finish_race(cross_ms, tape, allow_write, events)
		else:
			current_lap += 1
			_reset_cleared_gates()
			next_gate = 0
			lap_elapsed_ms = maxf(0.0, race_elapsed_ms - cross_ms)
			last_event = "LAP %d / %d" % [current_lap, course.laps]
	else:
		if next_gate >= 0 and next_gate < cleared_gates.size():
			cleared_gates[next_gate] = true
		next_gate = next_idx


func target_gate_label() -> String:
	if course == null:
		return ""
	if course.closed and next_gate == 0:
		if lap_started and current_lap >= course.laps:
			return "FINISH"
		return "START / FINISH"
	if not course.closed and next_gate == course.gates.size() - 1:
		return "FINISH"
	return "GATE %02d" % (next_gate + 1)


static func check_gate_crossing(gate: Dictionary, prev_pos: Vector3, curr_pos: Vector3, vel := Vector3.ZERO, outside_sign := 0.0) -> Dictionary:
	var result := {"crossed": false, "forward": false, "inside": false, "t": 0.0, "plane_dist": INF}
	var b := Course.gate_basis(gate)
	var center: Vector3 = gate.position
	var fwd: Vector3 = b.forward
	var d0 := (prev_pos - center).dot(fwd)
	var d1 := (curr_pos - center).dot(fwd)
	if (d0 < 0.0 and d1 >= 0.0) or (d0 > 0.0 and d1 <= 0.0):
		var denom := d1 - d0
		if absf(denom) < 1e-6:
			return result
		var t := clampf(-d0 / denom, 0.0, 1.0)
		var cross_p := prev_pos.lerp(curr_pos, t)
		var seg := curr_pos - prev_pos
		var forward_dir := d0 < 0.0 and d1 >= 0.0 and seg.dot(fwd) > 0.0
		if vel.length_squared() > 0.25 and vel.dot(fwd) <= 0.0:
			forward_dir = false
		var rel := cross_p - center
		var lx := rel.dot(b.right)
		var ly := rel.dot(b.up)
		var half_w := float(gate.get("width", 6.0)) * 0.5
		var half_h := float(gate.get("height", 4.8)) * 0.5
		var gtype := str(gate.get("type", "standard"))
		var inside := false
		if gtype == "flag":
			var eff_sign := outside_sign
			if absf(eff_sign) < 0.5:
				eff_sign = float(gate.get("pass_side", 0.0))
			var in_y := ly >= -half_h and ly <= half_h * 1.25
			if absf(eff_sign) >= 0.5:
				var out_x := lx * (1.0 if eff_sign > 0.0 else -1.0)
				# Pilot must round the outside edge of the inside-apex pylon; cutting inside is rejected.
				inside = out_x >= 0.15 and out_x <= maxf(float(gate.get("width", 5.0)) * 1.5, half_w * 2.5) and in_y
			else:
				# Collinear fallback when no turn direction is defined.
				inside = absf(lx) <= half_w * 1.5 and in_y
		else:
			inside = absf(lx) <= half_w and absf(ly) <= half_h
		result.crossed = true
		result.forward = forward_dir
		result.inside = inside
		result.t = t
		result.plane_dist = Vector2(lx, ly).length()
	return result


static func _records_dir(create: bool) -> DirAccess:
	var user := DirAccess.open("user://")
	if not user or user.is_link(RECORDS_FOLDER) or user.file_exists(RECORDS_FOLDER):
		return null
	if not user.dir_exists(RECORDS_FOLDER):
		if not create or user.make_dir(RECORDS_FOLDER) != OK:
			return null
	return DirAccess.open("user://" + RECORDS_FOLDER)


static func _load_all_records() -> Dictionary:
	var dir := _records_dir(false)
	if not dir or dir.is_link(RECORDS_FILE) or not dir.file_exists(RECORDS_FILE):
		return {"schema_version": 1, "records": {}}
	var f := FileAccess.open(dir.get_current_dir().path_join(RECORDS_FILE), FileAccess.READ)
	if not f:
		return {"schema_version": 1, "records": {}}
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if parsed is Dictionary and parsed.get("records") is Dictionary:
		return parsed
	return {"schema_version": 1, "records": {}}


static func _save_all_records(payload: Dictionary) -> bool:
	var dir := _records_dir(true)
	if not dir:
		return false
	var stage := RECORDS_FILE + ".tmp"
	if dir.is_link(RECORDS_FILE) or dir.is_link(stage):
		return false
	var base := dir.get_current_dir()
	var f := FileAccess.open(base.path_join(stage), FileAccess.WRITE)
	if not f:
		return false
	f.store_string(JSON.stringify(payload, "\t"))
	f.close()
	if dir.file_exists(RECORDS_FILE):
		dir.remove(RECORDS_FILE)
	if dir.rename(stage, RECORDS_FILE) != OK:
		dir.remove(stage)
		return false
	return true


static func load_pb(map_key: String, course_id: String, class_id := DEFAULT_CLASS_ID) -> Dictionary:
	var all := _load_all_records()
	var key := record_key(map_key, course_id, class_id)
	var rec = all.records.get(key)
	return rec.duplicate(true) if rec is Dictionary else {}


static func load_pb_ghost(map_key: String, course_id: String, class_id := DEFAULT_CLASS_ID):
	var rec := load_pb(map_key, course_id, class_id)
	var ghost_name := str(rec.get("ghost_file", ""))
	if ghost_name.is_empty():
		return null
	var dir := _records_dir(false)
	if not dir or not dir.dir_exists(GHOSTS_SUBDIR):
		return null
	var gdir := DirAccess.open(dir.get_current_dir().path_join(GHOSTS_SUBDIR))
	if not gdir or gdir.is_link(ghost_name) or not gdir.file_exists(ghost_name):
		return null
	var f := FileAccess.open(gdir.get_current_dir().path_join(ghost_name), FileAccess.READ)
	if not f:
		return null
	var tape := Recording.new()
	var meta := Recording._read_stream(f, tape)
	f.close()
	return tape if not meta.is_empty() else null


func maybe_save_pb(tape = null) -> bool:
	if state != State.FINISHED or course == null or total_time_ms <= 0.0:
		return false
	var existing_total := float(pb_record.get("total_time_ms", -1.0))
	if existing_total > 0.0 and total_time_ms >= existing_total:
		return false
	var key := record_key(course.map_key, course.id, aircraft_class)
	var ghost_name := ""
	if tape is Recording and tape.count >= 2:
		ghost_name = _save_ghost_tape(key, tape)
	var entry := {
		"map": course.map_key,
		"course_id": course.id,
		"course_name": course.name,
		"aircraft_class": aircraft_class,
		"total_time_ms": snappedf(total_time_ms, 0.1),
		"best_lap_ms": snappedf(best_lap_ms, 0.1),
		"laps": course.laps,
		"lap_times_ms": lap_times_ms.duplicate(),
		"gate_splits_ms": gate_splits_ms.duplicate(),
		"ghost_file": ghost_name,
		"updated_utc": Time.get_datetime_string_from_system(true) + "Z",
	}
	var all := _load_all_records()
	all.records[key] = entry
	if not _save_all_records(all):
		return false
	pb_record = entry
	return true


static func _save_ghost_tape(key: String, tape: Recording) -> String:
	var dir := _records_dir(true)
	if not dir:
		return ""
	if not dir.dir_exists(GHOSTS_SUBDIR) and dir.make_dir(GHOSTS_SUBDIR) != OK:
		return ""
	var gdir := DirAccess.open(dir.get_current_dir().path_join(GHOSTS_SUBDIR))
	if not gdir:
		return ""
	var fname := _ghost_filename(key)
	var stage := fname + ".tmp"
	if gdir.is_link(fname) or gdir.is_link(stage):
		return ""
	var base := gdir.get_current_dir()
	var f := FileAccess.open(base.path_join(stage), FileAccess.WRITE)
	if not f:
		return ""
	var ok := tape._write_stream(f)
	f.close()
	if not ok:
		gdir.remove(stage)
		return ""
	if gdir.file_exists(fname):
		gdir.remove(fname)
	if gdir.rename(stage, fname) != OK:
		gdir.remove(stage)
		return ""
	return fname
