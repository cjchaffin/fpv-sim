extends Node3D
## Lightweight 3D procedural renderer for Kiln FPV race gates (standard, dive,
## double/split-S, and flag/pylon) with live active/missed/editor highlighting.

const Course := preload("res://race/Course.gd")

const COLOR_ACTIVE := Color("a8ff3e")
const COLOR_NEXT := Color("62e8ec")
const COLOR_IDLE := Color("d6dde2")
const COLOR_MISSED := Color("ff5c28")
const COLOR_EDITOR := Color("ffd447")
const FRAME_THICK := 0.28

var _gate_nodes: Array[Node3D] = []
var _gate_mats: Array[StandardMaterial3D] = []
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


func rebuild(course) -> void:
	clear()
	if course == null or not course.is_valid():
		return
	for i in course.gates.size():
		var g: Dictionary = course.gates[i]
		var root := Node3D.new()
		root.name = "Gate_%02d" % (i + 1)
		root.transform = Course.gate_transform(g)
		var mat := StandardMaterial3D.new()
		mat.albedo_color = COLOR_IDLE
		mat.emission_enabled = true
		mat.emission = COLOR_IDLE * 0.45
		mat.roughness = 0.35
		_build_gate_geometry(root, g, mat)
		add_child(root)
		_gate_nodes.append(root)
		_gate_mats.append(mat)
	_closed = bool(course.closed)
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
		tag.position = Vector3(0.0, float(course.gates[0].get("height", 4.8)) * 0.5 + 1.1, 0.0)
		_gate_nodes[0].add_child(tag)
		_sf_label = tag
	update_highlight(0, -1, -1)


func _add_bar(parent: Node3D, size: Vector3, pos: Vector3, mat: Material, rot_z := 0.0) -> void:
	var inst := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	inst.mesh = box
	inst.material_override = mat
	inst.position = pos
	if absf(rot_z) > 1e-4:
		inst.rotation.z = rot_z
	parent.add_child(inst)


func _build_gate_geometry(root: Node3D, g: Dictionary, mat: Material) -> void:
	var w := float(g.get("width", 6.0))
	var h := float(g.get("height", 4.8))
	var hw := w * 0.5
	var hh := h * 0.5
	var gtype := str(g.get("type", "standard"))
	match gtype:
		"flag":
			# Tall race pylon with upper pennant banner
			var pole := MeshInstance3D.new()
			var cyl := CylinderMesh.new()
			cyl.top_radius = 0.14
			cyl.bottom_radius = 0.22
			cyl.height = h
			pole.mesh = cyl
			pole.material_override = mat
			root.add_child(pole)
			_add_bar(root, Vector3(w * 0.42, h * 0.34, 0.14), Vector3(w * 0.22, hh * 0.45, 0.0), mat)
		"dive":
			# Octagonal / diamond dive ring frame
			var segs := 8
			var r := minf(hw, hh)
			for s in segs:
				var a0 := TAU * float(s) / float(segs)
				var a1 := TAU * float(s + 1) / float(segs)
				var p0 := Vector3(cos(a0) * r, sin(a0) * r, 0.0)
				var p1 := Vector3(cos(a1) * r, sin(a1) * r, 0.0)
				var mid := (p0 + p1) * 0.5
				var length := p0.distance_to(p1) + FRAME_THICK * 0.5
				var ang := atan2(p1.y - p0.y, p1.x - p0.x)
				_add_bar(root, Vector3(length, FRAME_THICK, FRAME_THICK), mid, mat, ang)
		"double":
			# Stacked Split-S double gate with center crossbar
			_add_bar(root, Vector3(FRAME_THICK, h, FRAME_THICK), Vector3(-hw, 0.0, 0.0), mat)
			_add_bar(root, Vector3(FRAME_THICK, h, FRAME_THICK), Vector3(hw, 0.0, 0.0), mat)
			_add_bar(root, Vector3(w + FRAME_THICK, FRAME_THICK, FRAME_THICK), Vector3(0.0, hh, 0.0), mat)
			_add_bar(root, Vector3(w + FRAME_THICK, FRAME_THICK, FRAME_THICK), Vector3(0.0, 0.0, 0.0), mat)
			_add_bar(root, Vector3(w + FRAME_THICK, FRAME_THICK, FRAME_THICK), Vector3(0.0, -hh, 0.0), mat)
		_:
			# Standard rectangular LED FPV race gate
			_add_bar(root, Vector3(FRAME_THICK, h, FRAME_THICK), Vector3(-hw, 0.0, 0.0), mat)
			_add_bar(root, Vector3(FRAME_THICK, h, FRAME_THICK), Vector3(hw, 0.0, 0.0), mat)
			_add_bar(root, Vector3(w + FRAME_THICK, FRAME_THICK, FRAME_THICK), Vector3(0.0, hh, 0.0), mat)
			_add_bar(root, Vector3(w + FRAME_THICK, FRAME_THICK * 0.75, FRAME_THICK), Vector3(0.0, -hh, 0.0), mat)


func set_start_finish_caption(text: String) -> void:
	if _sf_label != null and is_instance_valid(_sf_label):
		_sf_label.text = text
		_sf_label.visible = _closed and not text.is_empty()


func update_highlight(active_index: int, missed_index := -1, editor_index := -1) -> void:
	var n := _gate_mats.size()
	if n == 0:
		return
	var upcoming := (active_index + 1) % n if active_index >= 0 else -1
	for i in n:
		var mat: StandardMaterial3D = _gate_mats[i]
		var col := COLOR_IDLE
		var emit := 0.35
		if editor_index >= 0:
			if i == editor_index:
				col = COLOR_EDITOR
				emit = 1.6
		elif i == missed_index:
			col = COLOR_MISSED
			emit = 1.8
		elif i == active_index:
			col = COLOR_ACTIVE
			emit = 1.6
		elif i == upcoming:
			col = COLOR_NEXT
			emit = 0.85
		mat.albedo_color = col
		mat.emission = col * emit
