extends Node3D
## 3D procedural renderer & collision geometry builder for Kiln FPV race gates
## (standard, flag, and dive) with solid frame hitboxes, front-vs-back entry
## cues, sharp-turn directional arrows, and cleared-gate lap states.

const Course := preload("res://race/Course.gd")

const COLOR_ACTIVE := Color("a8ff3e")
const COLOR_NEXT := Color("62e8ec")
const COLOR_IDLE := Color("d6dde2")
const COLOR_MISSED := Color("ff5c28")
const COLOR_EDITOR := Color("ffd447")
const COLOR_CLEARED := Color(0.28, 0.42, 0.40, 0.30)

const COLOR_ENTRY_ACTIVE := Color("caff6b")
const COLOR_ENTRY_NEXT := Color("7bf6ff")
const COLOR_ENTRY_IDLE := Color("58f0d8")
const COLOR_BACK := Color("c83424")
const COLOR_ARROW := Color("ffd447")

const FRAME_THICK := 0.28
const FLAG_POLE_DIAM := 0.36

const _BOX_CORNERS := [
	Vector3(-0.5, -0.5, -0.5),
	Vector3(0.5, -0.5, -0.5),
	Vector3(0.5, 0.5, -0.5),
	Vector3(-0.5, 0.5, -0.5),
	Vector3(-0.5, -0.5, 0.5),
	Vector3(0.5, -0.5, 0.5),
	Vector3(0.5, 0.5, 0.5),
	Vector3(-0.5, 0.5, 0.5),
]
# Outward-facing CCW triangles for a closed 3D box (12 triangles = 36 indices).
const _BOX_INDICES := [
	4, 5, 6, 4, 6, 7, # +Z
	1, 0, 3, 1, 3, 2, # -Z
	5, 1, 2, 5, 2, 6, # +X
	0, 4, 7, 0, 7, 3, # -X
	7, 6, 2, 7, 2, 3, # +Y
	0, 1, 5, 0, 5, 4, # -Y
]

var _gate_nodes: Array[Node3D] = []
var _gate_mats: Array[StandardMaterial3D] = []
var _entry_mats: Array[StandardMaterial3D] = []
var _back_mats: Array[StandardMaterial3D] = []
var _arrow_mats: Array[StandardMaterial3D] = []
var _turn_arrows: Array = []
var _gate_states: Array[String] = []
var _sf_label: Label3D
var _closed := false


func clear() -> void:
	for n in _gate_nodes:
		if is_instance_valid(n):
			if n.get_parent() == self:
				remove_child(n)
			n.queue_free()
	_gate_nodes.clear()
	_gate_mats.clear()
	_entry_mats.clear()
	_back_mats.clear()
	_arrow_mats.clear()
	_turn_arrows.clear()
	_gate_states.clear()
	_sf_label = null


static func gate_collider_boxes(g: Dictionary, outside_sign := 1.0) -> Array[Dictionary]:
	var w := float(g.get("width", 6.0))
	var h := float(g.get("height", 4.8))
	var d := float(g.get("depth", 2.4))
	var hw := w * 0.5
	var hh := h * 0.5
	var gtype := Course.normalize_gate_type(str(g.get("type", "standard")))
	if gtype.is_empty():
		gtype = "standard"
	var boxes: Array[Dictionary] = []
	match gtype:
		"flag":
			var side := 1.0 if outside_sign >= 0.0 else -1.0
			# Vertical flagpole / mast
			boxes.append({
				"transform": Transform3D(Basis.IDENTITY, Vector3.ZERO),
				"size": Vector3(FLAG_POLE_DIAM, h, FLAG_POLE_DIAM),
			})
			# Ground base plinth
			boxes.append({
				"transform": Transform3D(Basis.IDENTITY, Vector3(0.0, -hh, 0.0)),
				"size": Vector3(0.76, 0.28, 0.76),
			})
			# Short upper top arm (high above pass corridor, outside airspace remains clear)
			boxes.append({
				"transform": Transform3D(Basis.IDENTITY, Vector3(side * 0.55, hh - 0.12, 0.0)),
				"size": Vector3(1.10, 0.18, 0.18),
			})
		"dive":
			# All 4 perimeter frame rails around the unobstructed vertical dive opening
			boxes.append({
				"transform": Transform3D(Basis.IDENTITY, Vector3(-hw, 0.0, 0.0)),
				"size": Vector3(FRAME_THICK, h, FRAME_THICK),
			})
			boxes.append({
				"transform": Transform3D(Basis.IDENTITY, Vector3(hw, 0.0, 0.0)),
				"size": Vector3(FRAME_THICK, h, FRAME_THICK),
			})
			boxes.append({
				"transform": Transform3D(Basis.IDENTITY, Vector3(0.0, hh, 0.0)),
				"size": Vector3(w + FRAME_THICK, FRAME_THICK, FRAME_THICK),
			})
			boxes.append({
				"transform": Transform3D(Basis.IDENTITY, Vector3(0.0, -hh, 0.0)),
				"size": Vector3(w + FRAME_THICK, FRAME_THICK, FRAME_THICK),
			})
			# Four outer corner support struts extending away from entry face
			var strut_len := clampf(d * 0.45, 0.85, 1.35)
			for sx in [-1.0, 1.0]:
				for sy in [-1.0, 1.0]:
					boxes.append({
						"transform": Transform3D(Basis.IDENTITY, Vector3(sx * hw, sy * hh, -strut_len * 0.5)),
						"size": Vector3(FRAME_THICK * 0.9, FRAME_THICK * 0.9, strut_len),
					})
		_:
			# Standard rectangular FPV race gate: left post, right post, top/bottom crossbars, base feet
			boxes.append({
				"transform": Transform3D(Basis.IDENTITY, Vector3(-hw, 0.0, 0.0)),
				"size": Vector3(FRAME_THICK, h, FRAME_THICK),
			})
			boxes.append({
				"transform": Transform3D(Basis.IDENTITY, Vector3(hw, 0.0, 0.0)),
				"size": Vector3(FRAME_THICK, h, FRAME_THICK),
			})
			boxes.append({
				"transform": Transform3D(Basis.IDENTITY, Vector3(0.0, hh, 0.0)),
				"size": Vector3(w + FRAME_THICK, FRAME_THICK, FRAME_THICK),
			})
			boxes.append({
				"transform": Transform3D(Basis.IDENTITY, Vector3(0.0, -hh, 0.0)),
				"size": Vector3(w + FRAME_THICK, FRAME_THICK * 0.75, FRAME_THICK),
			})
			boxes.append({
				"transform": Transform3D(Basis.IDENTITY, Vector3(-hw, -hh, 0.0)),
				"size": Vector3(FRAME_THICK * 2.2, FRAME_THICK * 0.85, FRAME_THICK * 2.8),
			})
			boxes.append({
				"transform": Transform3D(Basis.IDENTITY, Vector3(hw, -hh, 0.0)),
				"size": Vector3(FRAME_THICK * 2.2, FRAME_THICK * 0.85, FRAME_THICK * 2.8),
			})
	return boxes


static func _append_box_tris(verts: PackedVector3Array, indices: PackedInt32Array, world_xform: Transform3D, size: Vector3) -> void:
	var base := verts.size()
	for c in _BOX_CORNERS:
		verts.append(world_xform * (c * size))
	for idx in _BOX_INDICES:
		indices.append(base + idx)


static func build_gate_collision_surface(g: Dictionary, outside_sign := 1.0) -> Dictionary:
	var verts := PackedVector3Array()
	var indices := PackedInt32Array()
	var gate_xform := Course.gate_transform(g)
	var boxes := gate_collider_boxes(g, outside_sign)
	for b in boxes:
		var world_xform: Transform3D = gate_xform * b.transform
		_append_box_tris(verts, indices, world_xform, b.size)
	return {"pos": verts, "idx": indices}


static func build_collision_surfaces(course) -> Array:
	var surfaces: Array = []
	if course == null or not course.is_valid():
		return surfaces
	for i in course.gates.size():
		var g: Dictionary = course.gates[i]
		var out_sign := 1.0
		if str(g.get("type", "")) == "flag":
			var s := Course.flag_outside_sign(course.gates, i, course.closed)
			out_sign = s if absf(s) >= 0.5 else 1.0
		surfaces.append(build_gate_collision_surface(g, out_sign))
	return surfaces


func rebuild(course) -> void:
	clear()
	if course == null or not course.is_valid():
		return
	_closed = bool(course.closed)
	for i in course.gates.size():
		var g: Dictionary = course.gates[i]
		var root := Node3D.new()
		root.name = "Gate_%02d" % (i + 1)
		var gate_xform := Course.gate_transform(g)
		root.transform = gate_xform

		var mat := _make_material(COLOR_IDLE, 0.35)
		var mat_entry := _make_material(COLOR_ENTRY_IDLE, 1.35)
		var mat_back := _make_material(COLOR_BACK, 0.50)
		var mat_arrow := _make_material(COLOR_ARROW, 1.60)

		var out_sign := 1.0
		if str(g.get("type", "")) == "flag":
			var s := Course.flag_outside_sign(course.gates, i, _closed)
			out_sign = s if absf(s) >= 0.5 else 1.0

		_build_gate_geometry(root, g, mat, mat_entry, mat_back, out_sign)
		_build_gate_colliders(root, g, out_sign)

		var turn_info := Course.gate_turn_info(course.gates, i, _closed)
		var arrow_node: Node3D = null
		if turn_info.sharp:
			arrow_node = _build_turn_arrow(root, g, gate_xform, turn_info, mat_arrow)

		add_child(root)
		_gate_nodes.append(root)
		_gate_mats.append(mat)
		_entry_mats.append(mat_entry)
		_back_mats.append(mat_back)
		_arrow_mats.append(mat_arrow)
		_turn_arrows.append(arrow_node)
		_gate_states.append("idle")

	_sf_label = null
	if _closed and not _gate_nodes.is_empty():
		var tag := Label3D.new()
		tag.name = "StartFinish"
		tag.text = "START / FINISH"
		tag.font_size = 64
		tag.pixel_size = 0.012
		tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		tag.modulate = COLOR_ACTIVE
		tag.outline_size = 10
		var y_off := 2.35 if _turn_arrows[0] != null else 1.15
		tag.position = Vector3(0.0, float(course.gates[0].get("height", 4.8)) * 0.5 + y_off, 0.0)
		_gate_nodes[0].add_child(tag)
		_sf_label = tag
	update_highlight(0, -1, -1)


static func _make_material(col: Color, emit_scale: float) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = col
	mat.emission_enabled = true
	mat.emission = Color(col.r, col.g, col.b) * emit_scale
	mat.roughness = 0.35
	return mat


func _add_bar(parent: Node3D, size: Vector3, pos: Vector3, mat: Material, rot := Vector3.ZERO) -> MeshInstance3D:
	var inst := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	inst.mesh = box
	inst.material_override = mat
	inst.position = pos
	if rot.length_squared() > 1e-8:
		inst.rotation = rot
	parent.add_child(inst)
	return inst


func _build_gate_colliders(root: Node3D, g: Dictionary, outside_sign: float) -> void:
	var body := StaticBody3D.new()
	body.name = "FrameCollision"
	var boxes := gate_collider_boxes(g, outside_sign)
	for idx in boxes.size():
		var b: Dictionary = boxes[idx]
		var shape_node := CollisionShape3D.new()
		shape_node.name = "Collider_%02d" % idx
		var box_shape := BoxShape3D.new()
		box_shape.size = b.size
		shape_node.shape = box_shape
		shape_node.transform = b.transform
		body.add_child(shape_node)
	root.add_child(body)


func _build_gate_geometry(root: Node3D, g: Dictionary, mat: Material, mat_entry: Material, mat_back: Material, outside_sign: float) -> void:
	var w := float(g.get("width", 6.0))
	var h := float(g.get("height", 4.8))
	var d := float(g.get("depth", 2.4))
	var hw := w * 0.5
	var hh := h * 0.5
	var gtype := Course.normalize_gate_type(str(g.get("type", "standard")))
	if gtype.is_empty():
		gtype = "standard"
	match gtype:
		"flag":
			var side := 1.0 if outside_sign >= 0.0 else -1.0
			# Vertical tapered race pylon / mast
			var pole := MeshInstance3D.new()
			var cyl := CylinderMesh.new()
			cyl.top_radius = 0.15
			cyl.bottom_radius = 0.21
			cyl.height = h
			pole.mesh = cyl
			pole.material_override = mat
			root.add_child(pole)
			# Ground base plinth & top arm (matching solid colliders)
			_add_bar(root, Vector3(0.76, 0.28, 0.76), Vector3(0.0, -hh, 0.0), mat)
			_add_bar(root, Vector3(1.10, 0.18, 0.18), Vector3(side * 0.55, hh - 0.12, 0.0), mat)
			# High-visibility pennant banner extending toward the outside cut line
			_add_bar(root, Vector3(1.15, h * 0.34, 0.07), Vector3(side * 0.62, hh * 0.54, 0.0), mat_entry)
			# Luminous outside pass-side edge strip + outward chevron cue
			var out_cue := Node3D.new()
			out_cue.name = "OutsideCue"
			_add_bar(out_cue, Vector3(0.10, h * 0.88, 0.14), Vector3(side * 0.22, 0.0, 0.0), mat_entry)
			_add_bar(out_cue, Vector3(0.62, 0.15, 0.14), Vector3(side * 0.52, hh * 0.16, 0.0), mat_entry, Vector3(0.0, 0.0, -side * deg_to_rad(35.0)))
			_add_bar(out_cue, Vector3(0.62, 0.15, 0.14), Vector3(side * 0.52, hh * 0.16 - 0.34, 0.0), mat_entry, Vector3(0.0, 0.0, side * deg_to_rad(35.0)))
			root.add_child(out_cue)
			# Muted / warning inside-apex strip on opposite face of mast
			var in_cue := Node3D.new()
			in_cue.name = "InsideCue"
			_add_bar(in_cue, Vector3(0.10, h * 0.88, 0.14), Vector3(-side * 0.22, 0.0, 0.0), mat_back)
			root.add_child(in_cue)
		"dive":
			# 4 perimeter rails + 4 corner support struts (exact match to colliders)
			_add_bar(root, Vector3(FRAME_THICK, h, FRAME_THICK), Vector3(-hw, 0.0, 0.0), mat)
			_add_bar(root, Vector3(FRAME_THICK, h, FRAME_THICK), Vector3(hw, 0.0, 0.0), mat)
			_add_bar(root, Vector3(w + FRAME_THICK, FRAME_THICK, FRAME_THICK), Vector3(0.0, hh, 0.0), mat)
			_add_bar(root, Vector3(w + FRAME_THICK, FRAME_THICK, FRAME_THICK), Vector3(0.0, -hh, 0.0), mat)
			var strut_len := clampf(d * 0.45, 0.85, 1.35)
			for sx in [-1.0, 1.0]:
				for sy in [-1.0, 1.0]:
					_add_bar(root, Vector3(FRAME_THICK * 0.9, FRAME_THICK * 0.9, strut_len), Vector3(sx * hw, sy * hh, -strut_len * 0.5), mat)
			_build_directional_cues(root, w, h, true, mat_entry, mat_back)
		_:
			# Standard rectangular LED FPV race gate + base feet (exact match to colliders)
			_add_bar(root, Vector3(FRAME_THICK, h, FRAME_THICK), Vector3(-hw, 0.0, 0.0), mat)
			_add_bar(root, Vector3(FRAME_THICK, h, FRAME_THICK), Vector3(hw, 0.0, 0.0), mat)
			_add_bar(root, Vector3(w + FRAME_THICK, FRAME_THICK, FRAME_THICK), Vector3(0.0, hh, 0.0), mat)
			_add_bar(root, Vector3(w + FRAME_THICK, FRAME_THICK * 0.75, FRAME_THICK), Vector3(0.0, -hh, 0.0), mat)
			_add_bar(root, Vector3(FRAME_THICK * 2.2, FRAME_THICK * 0.85, FRAME_THICK * 2.8), Vector3(-hw, -hh, 0.0), mat)
			_add_bar(root, Vector3(FRAME_THICK * 2.2, FRAME_THICK * 0.85, FRAME_THICK * 2.8), Vector3(hw, -hh, 0.0), mat)
			_build_directional_cues(root, w, h, false, mat_entry, mat_back)


func _build_directional_cues(root: Node3D, w: float, h: float, include_bottom: bool, mat_entry: Material, mat_back: Material) -> void:
	var hw := w * 0.5
	var hh := h * 0.5
	# Entry side (local +Z, facing approaching pilot): bright luminous trim + inward chevrons
	var entry := Node3D.new()
	entry.name = "EntryCue"
	var z_front := FRAME_THICK * 0.56
	var z_chev := FRAME_THICK * 0.68
	var strip_t := 0.10
	_add_bar(entry, Vector3(FRAME_THICK * 0.85, h * 0.92, strip_t), Vector3(-hw, 0.0, z_front), mat_entry)
	_add_bar(entry, Vector3(FRAME_THICK * 0.85, h * 0.92, strip_t), Vector3(hw, 0.0, z_front), mat_entry)
	_add_bar(entry, Vector3(w * 0.94, FRAME_THICK * 0.85, strip_t), Vector3(0.0, hh, z_front), mat_entry)
	if include_bottom:
		_add_bar(entry, Vector3(w * 0.94, FRAME_THICK * 0.85, strip_t), Vector3(0.0, -hh, z_front), mat_entry)
	# Left post inward chevron (>)
	var chev_len := 0.62
	var chev_ang := deg_to_rad(36.0)
	_add_bar(entry, Vector3(chev_len, 0.14, 0.10), Vector3(-hw + 0.12, 0.19, z_chev), mat_entry, Vector3(0.0, 0.0, -chev_ang))
	_add_bar(entry, Vector3(chev_len, 0.14, 0.10), Vector3(-hw + 0.12, -0.19, z_chev), mat_entry, Vector3(0.0, 0.0, chev_ang))
	# Right post inward chevron (<)
	_add_bar(entry, Vector3(chev_len, 0.14, 0.10), Vector3(hw - 0.12, 0.19, z_chev), mat_entry, Vector3(0.0, 0.0, chev_ang))
	_add_bar(entry, Vector3(chev_len, 0.14, 0.10), Vector3(hw - 0.12, -0.19, z_chev), mat_entry, Vector3(0.0, 0.0, -chev_ang))
	# Top crossbar downward chevron (v)
	_add_bar(entry, Vector3(chev_len, 0.14, 0.10), Vector3(-0.22, hh - 0.08, z_chev), mat_entry, Vector3(0.0, 0.0, -chev_ang))
	_add_bar(entry, Vector3(chev_len, 0.14, 0.10), Vector3(0.22, hh - 0.08, z_chev), mat_entry, Vector3(0.0, 0.0, chev_ang))
	if include_bottom:
		# Bottom rail upward chevron (^)
		_add_bar(entry, Vector3(chev_len, 0.14, 0.10), Vector3(-0.22, -hh + 0.08, z_chev), mat_entry, Vector3(0.0, 0.0, chev_ang))
		_add_bar(entry, Vector3(chev_len, 0.14, 0.10), Vector3(0.22, -hh + 0.08, z_chev), mat_entry, Vector3(0.0, 0.0, -chev_ang))
	root.add_child(entry)

	# Back / wrong-way side (local -Z, facing exit / wrong-way approach): dark crimson warning strips
	var back := Node3D.new()
	back.name = "BackCue"
	var z_back := -FRAME_THICK * 0.56
	_add_bar(back, Vector3(FRAME_THICK * 0.92, h * 0.94, strip_t), Vector3(-hw, 0.0, z_back), mat_back)
	_add_bar(back, Vector3(FRAME_THICK * 0.92, h * 0.94, strip_t), Vector3(hw, 0.0, z_back), mat_back)
	_add_bar(back, Vector3(w * 0.96, FRAME_THICK * 0.92, strip_t), Vector3(0.0, hh, z_back), mat_back)
	if include_bottom:
		_add_bar(back, Vector3(w * 0.96, FRAME_THICK * 0.92, strip_t), Vector3(0.0, -hh, z_back), mat_back)
	# Subtle wrong-way X-marker on top crossbar back face
	_add_bar(back, Vector3(0.75, 0.14, 0.09), Vector3(0.0, hh, z_back - 0.05), mat_back, Vector3(0.0, 0.0, deg_to_rad(32.0)))
	_add_bar(back, Vector3(0.75, 0.14, 0.09), Vector3(0.0, hh, z_back - 0.05), mat_back, Vector3(0.0, 0.0, -deg_to_rad(32.0)))
	root.add_child(back)


func _build_turn_arrow(root: Node3D, g: Dictionary, gate_xform: Transform3D, turn_info: Dictionary, mat_arrow: Material) -> Node3D:
	var h := float(g.get("height", 4.8))
	var hh := h * 0.5
	var gtype := Course.normalize_gate_type(str(g.get("type", "standard")))
	var next_dir: Vector3 = turn_info.next_dir
	var arrow_fwd := Vector3(next_dir.x, clampf(next_dir.y, -0.45, 0.45), next_dir.z)
	if arrow_fwd.length_squared() < 1e-4:
		arrow_fwd = Vector3.FORWARD
	else:
		arrow_fwd = arrow_fwd.normalized()
	var up_ref := Vector3.UP if absf(arrow_fwd.dot(Vector3.UP)) < 0.95 else Vector3.RIGHT
	var arrow_right := arrow_fwd.cross(up_ref).normalized()
	var arrow_up := arrow_right.cross(arrow_fwd).normalized()
	var world_basis := Basis(arrow_right, arrow_up, -arrow_fwd).orthonormalized()

	var arrow := Node3D.new()
	arrow.name = "TurnArrow"
	arrow.position = Vector3(0.0, hh + (0.95 if gtype == "flag" else 1.15), 0.0)
	arrow.basis = (gate_xform.basis.inverse() * world_basis).orthonormalized()
	arrow.set_meta("turn_deg", float(turn_info.turn_deg))
	arrow.set_meta("next_dir", arrow_fwd)

	# 3D directional arrow pointing along local -Z toward the next gate
	_add_bar(arrow, Vector3(0.28, 0.24, 1.85), Vector3(0.0, 0.0, 0.22), mat_arrow)
	var wing_ang := deg_to_rad(38.0)
	# Front arrowhead wings
	_add_bar(arrow, Vector3(0.26, 0.26, 1.15), Vector3(-0.34, 0.0, -0.58), mat_arrow, Vector3(0.0, -wing_ang, 0.0))
	_add_bar(arrow, Vector3(0.26, 0.26, 1.15), Vector3(0.34, 0.0, -0.58), mat_arrow, Vector3(0.0, wing_ang, 0.0))
	# Secondary trailing chevron for high-speed silhouette readability
	_add_bar(arrow, Vector3(0.22, 0.22, 0.92), Vector3(-0.28, 0.0, 0.26), mat_arrow, Vector3(0.0, -wing_ang, 0.0))
	_add_bar(arrow, Vector3(0.22, 0.22, 0.92), Vector3(0.28, 0.0, 0.26), mat_arrow, Vector3(0.0, wing_ang, 0.0))

	root.add_child(arrow)
	return arrow


func set_start_finish_caption(text: String) -> void:
	if _sf_label != null and is_instance_valid(_sf_label):
		_sf_label.text = text
		_sf_label.visible = _closed and not text.is_empty()


func gate_visual_state(index: int) -> String:
	if index < 0 or index >= _gate_states.size():
		return ""
	return _gate_states[index]


func gate_material(index: int) -> StandardMaterial3D:
	if index < 0 or index >= _gate_mats.size():
		return null
	return _gate_mats[index]


func has_turn_arrow(index: int) -> bool:
	return index >= 0 and index < _turn_arrows.size() and _turn_arrows[index] != null and is_instance_valid(_turn_arrows[index])


func turn_arrow_world_dir(index: int) -> Vector3:
	if not has_turn_arrow(index):
		return Vector3.ZERO
	var arrow: Node3D = _turn_arrows[index]
	var parent_node: Node3D = _gate_nodes[index]
	return (parent_node.transform.basis * arrow.basis * Vector3(0.0, 0.0, -1.0)).normalized()


func _apply_mat(mat: StandardMaterial3D, col: Color, emit_col: Color, emit_scale: float, transparent: bool) -> void:
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA if transparent else BaseMaterial3D.TRANSPARENCY_DISABLED
	mat.albedo_color = col
	mat.emission = Color(emit_col.r, emit_col.g, emit_col.b) * emit_scale


func update_highlight(active_index: int, missed_index := -1, editor_index := -1, cleared_gates: Array = []) -> void:
	var n := _gate_mats.size()
	if n == 0:
		return
	var upcoming := (active_index + 1) % n if active_index >= 0 else -1
	for i in n:
		var mat: StandardMaterial3D = _gate_mats[i]
		var emat: StandardMaterial3D = _entry_mats[i]
		var bmat: StandardMaterial3D = _back_mats[i]
		var amat: StandardMaterial3D = _arrow_mats[i]
		var is_cleared := i < cleared_gates.size() and bool(cleared_gates[i])

		var state_name := "idle"
		var col := COLOR_IDLE
		var emit := 0.35
		var entry_col := COLOR_ENTRY_IDLE
		var entry_emit := 1.25
		var back_col := COLOR_BACK
		var back_emit := 0.50
		var arrow_col := COLOR_ARROW
		var arrow_emit := 1.55
		var cleared_mode := false

		if editor_index >= 0:
			if i == editor_index:
				state_name = "editor"
				col = COLOR_EDITOR
				emit = 1.6
				entry_col = COLOR_EDITOR
				entry_emit = 1.9
				arrow_emit = 2.0
		elif i == missed_index:
			state_name = "missed"
			col = COLOR_MISSED
			emit = 1.8
			entry_col = COLOR_MISSED
			entry_emit = 2.0
			arrow_col = COLOR_MISSED
			arrow_emit = 1.9
		elif i == active_index:
			state_name = "active"
			col = COLOR_ACTIVE
			emit = 1.6
			entry_col = COLOR_ENTRY_ACTIVE
			entry_emit = 2.2
			arrow_col = COLOR_ARROW
			arrow_emit = 2.1
		elif is_cleared:
			state_name = "cleared"
			cleared_mode = true
			col = COLOR_CLEARED
			emit = 0.12
			entry_col = Color(0.30, 0.46, 0.44, 0.25)
			entry_emit = 0.10
			back_col = Color(0.35, 0.24, 0.24, 0.22)
			back_emit = 0.08
			arrow_col = Color(0.55, 0.48, 0.25, 0.25)
			arrow_emit = 0.12
		elif i == upcoming:
			state_name = "next"
			col = COLOR_NEXT
			emit = 0.85
			entry_col = COLOR_ENTRY_NEXT
			entry_emit = 1.65
			arrow_emit = 1.65

		_gate_states[i] = state_name
		_apply_mat(mat, col, col, emit, cleared_mode)
		_apply_mat(emat, entry_col, entry_col, entry_emit, cleared_mode)
		_apply_mat(bmat, back_col, back_col, back_emit, cleared_mode)
		_apply_mat(amat, arrow_col, arrow_col, arrow_emit, cleared_mode)
