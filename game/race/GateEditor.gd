extends RefCounted
## Review & Nudge Mode: step gate-by-gate (mirroring Kiln's G cue-stepping flow),
## nudge position/height/yaw/pitch, swap gate types, add/delete gates, and undo.

const World := preload("res://site/World.gd")
const Course := preload("res://race/Course.gd")

const MAX_HISTORY := 32

var course
var selected := 0
var dirty := false
var status := ""
var _history: Array = []


func open(target_course) -> bool:
	if target_course == null or not target_course.is_valid():
		status = "No valid course to edit."
		return false
	course = target_course.duplicate_course()
	selected = 0
	dirty = false
	_history.clear()
	status = "Gate 01 / %02d" % course.gates.size()
	return true


func has_course() -> bool:
	return course != null and course.is_valid()


func current_gate() -> Dictionary:
	if not has_course() or selected < 0 or selected >= course.gates.size():
		return {}
	return course.gates[selected]


func _push_undo() -> void:
	if not has_course():
		return
	var snap: Array[Dictionary] = []
	for g in course.gates:
		snap.append(g.duplicate(true))
	_history.append({"gates": snap, "selected": selected})
	if _history.size() > MAX_HISTORY:
		_history.pop_front()


func undo() -> bool:
	if _history.is_empty() or not has_course():
		return false
	var prev: Dictionary = _history.pop_back()
	course.gates = prev.gates
	selected = clampi(int(prev.selected), 0, course.gates.size() - 1)
	dirty = true
	status = "Undid edit (Gate %02d / %02d)" % [selected + 1, course.gates.size()]
	return true


func step(delta := 1) -> int:
	if not has_course():
		return -1
	selected = posmod(selected + delta, course.gates.size())
	status = "Gate %02d / %02d  ·  %s" % [selected + 1, course.gates.size(), Course.gate_label(course.gates[selected].type)]
	return selected


func select(index: int) -> int:
	if not has_course():
		return -1
	selected = clampi(index, 0, course.gates.size() - 1)
	status = "Gate %02d / %02d" % [selected + 1, course.gates.size()]
	return selected


func nudge_position(dx: float, dz: float, local_axes := true) -> bool:
	if not has_course():
		return false
	_push_undo()
	var g: Dictionary = course.gates[selected]
	var delta_vec := Vector3(dx, 0.0, dz)
	if local_axes:
		var b := Course.gate_basis(g)
		var horiz_fwd := Vector3(b.forward.x, 0.0, b.forward.z)
		if horiz_fwd.length_squared() < 1e-4:
			horiz_fwd = Vector3.FORWARD
		else:
			horiz_fwd = horiz_fwd.normalized()
		delta_vec = b.right * dx + horiz_fwd * dz
	var limit := World.limit(course.location) - 2.0
	var p: Vector3 = g.position + delta_vec
	g.position = Vector3(clampf(p.x, -limit, limit), p.y, clampf(p.z, -limit, limit))
	dirty = true
	status = "Moved Gate %02d to (%.1f, %.1f, %.1f)" % [selected + 1, g.position.x, g.position.y, g.position.z]
	return true


func nudge_height(dy: float) -> bool:
	if not has_course():
		return false
	_push_undo()
	var g: Dictionary = course.gates[selected]
	var p: Vector3 = g.position
	g.position = Vector3(p.x, clampf(p.y + dy, 1.5, 400.0), p.z)
	dirty = true
	status = "Gate %02d height %.1f m" % [selected + 1, g.position.y]
	return true


func nudge_yaw(delta_deg: float) -> bool:
	if not has_course():
		return false
	_push_undo()
	var g: Dictionary = course.gates[selected]
	g.yaw = Course.normalize_yaw_deg(float(g.yaw) + delta_deg)
	dirty = true
	status = "Gate %02d yaw %.0f°" % [selected + 1, g.yaw]
	return true


func nudge_pitch(delta_deg: float) -> bool:
	if not has_course():
		return false
	_push_undo()
	var g: Dictionary = course.gates[selected]
	g.pitch = clampf(float(g.pitch) + delta_deg, -85.0, 85.0)
	dirty = true
	status = "Gate %02d pitch %.0f°" % [selected + 1, g.pitch]
	return true


func set_type(type_id: String) -> bool:
	if not has_course():
		return false
	var norm := Course.normalize_gate_type(type_id)
	if norm.is_empty():
		return false
	_push_undo()
	var g: Dictionary = course.gates[selected]
	g.type = norm
	var dims: Dictionary = Course.DEFAULT_DIMS[norm]
	g.width = float(dims.width)
	g.height = float(dims.height)
	g.depth = float(dims.depth)
	if norm == "dive" and absf(float(g.pitch)) < 10.0:
		g.pitch = -40.0
	elif norm != "dive":
		g.pitch = 0.0
	dirty = true
	status = "Gate %02d type: %s" % [selected + 1, Course.gate_label(norm)]
	return true


func cycle_type(dir := 1) -> String:
	if not has_course():
		return ""
	var cur := str(course.gates[selected].type)
	var idx := Course.GATE_TYPES.find(cur)
	if idx < 0:
		idx = 0
	var next_type: String = Course.GATE_TYPES[posmod(idx + dir, Course.GATE_TYPES.size())]
	set_type(next_type)
	return next_type


func add_gate_after(index := -1) -> int:
	if not has_course() or course.gates.size() >= Course.MAX_GATES:
		status = "Maximum gate count reached."
		return -1
	_push_undo()
	var at := selected if index < 0 else clampi(index, 0, course.gates.size() - 1)
	var cur: Dictionary = course.gates[at]
	var pos: Vector3
	var yaw: float = float(cur.yaw)
	if at + 1 < course.gates.size():
		var nxt: Dictionary = course.gates[at + 1]
		pos = (cur.position + nxt.position) * 0.5
		var seg: Vector3 = nxt.position - cur.position
		if Vector2(seg.x, seg.z).length() > 0.5:
			yaw = Course.normalize_yaw_deg(rad_to_deg(atan2(seg.x, -seg.z)))
	else:
		var b := Course.gate_basis(cur)
		pos = cur.position + b.forward * 20.0
	var limit := World.limit(course.location) - 2.0
	pos = Vector3(clampf(pos.x, -limit, limit), clampf(pos.y, 2.0, 400.0), clampf(pos.z, -limit, limit))
	var inserted := Course.make_gate(at + 1, pos, yaw, "standard", 0.0, "Gate %02d" % (at + 2))
	course.gates.insert(at + 1, inserted)
	_renumber_ids()
	selected = at + 1
	dirty = true
	status = "Added Gate %02d (%d total)" % [selected + 1, course.gates.size()]
	return selected


func delete_gate(index := -1) -> bool:
	if not has_course() or course.gates.size() <= Course.MIN_GATES:
		status = "Course needs at least %d gates." % Course.MIN_GATES
		return false
	_push_undo()
	var at := selected if index < 0 else clampi(index, 0, course.gates.size() - 1)
	course.gates.remove_at(at)
	_renumber_ids()
	selected = clampi(at, 0, course.gates.size() - 1)
	dirty = true
	status = "Deleted gate (%d remaining)" % course.gates.size()
	return true


func _renumber_ids() -> void:
	for i in course.gates.size():
		course.gates[i].id = "g%02d" % (i + 1)


func preview_camera_transform(distance := 16.0, lift := 4.5) -> Transform3D:
	var g := current_gate()
	if g.is_empty():
		return Transform3D.IDENTITY
	var b := Course.gate_basis(g)
	var eye: Vector3 = g.position - b.forward * distance + Vector3.UP * lift + b.right * 3.0
	return Transform3D(Basis.IDENTITY, eye).looking_at(g.position, Vector3.UP) if eye.distance_to(g.position) > 0.1 else Transform3D(Basis.IDENTITY, eye)
