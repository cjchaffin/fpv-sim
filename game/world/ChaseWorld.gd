extends Node3D
## Procedural 3D moving chase target layer.
## Renders spline-driven cars, trucks, boats, and lead wings without mutating
## KilnCore's static site BVH. Disabled (hidden, zero work) when chase == 0.

const ChasePaths := preload("res://world/ChasePaths.gd")

var location: int = 0
var speed_preset: int = 0
var sim_time: float = 0.0
var _defs: Array = []
var _nodes: Array[Node3D] = []
var _poses: Array[Dictionary] = []

func configure(loc: int, preset: int) -> void:
	var loc_changed: bool = (loc != location) or _defs.is_empty()
	location = loc
	speed_preset = ChasePaths.clamp_speed(preset)
	if loc_changed:
		_rebuild_meshes()
	visible = speed_preset > 0
	if speed_preset > 0:
		_evaluate_all()
	else:
		_poses.clear()

func reset_clock() -> void:
	sim_time = 0.0
	if speed_preset > 0:
		_evaluate_all()

func sync(t: float) -> void:
	sim_time = maxf(0.0, t)
	if speed_preset > 0:
		_evaluate_all()

func step(dt: float) -> void:
	if speed_preset <= 0:
		return
	sim_time += maxf(0.0, dt)
	_evaluate_all()

func active_poses() -> Array[Dictionary]:
	return _poses

func nearest_target(craft_pos: Vector3, craft_forward: Vector3 = Vector3.FORWARD) -> Dictionary:
	if speed_preset <= 0 or _poses.is_empty():
		return {"active": false}
	var best_idx: int = -1
	var best_dist: float = INF
	for i in range(_poses.size()):
		var p: Vector3 = _poses[i]["position"]
		var d: float = craft_pos.distance_to(p)
		if d < best_dist:
			best_dist = d
			best_idx = i
	if best_idx < 0:
		return {"active": false}
	var pose: Dictionary = _poses[best_idx]
	var to_target: Vector3 = (pose["position"] as Vector3) - craft_pos
	var flat_to: Vector2 = Vector2(to_target.x, to_target.z)
	var flat_fwd: Vector2 = Vector2(craft_forward.x, craft_forward.z)
	var bearing_deg: float = 0.0
	if flat_to.length_squared() > 1e-6 and flat_fwd.length_squared() > 1e-6:
		flat_to = flat_to.normalized()
		flat_fwd = flat_fwd.normalized()
		var cross_y: float = flat_fwd.x * flat_to.y - flat_fwd.y * flat_to.x
		var dot_v: float = clampf(flat_fwd.dot(flat_to), -1.0, 1.0)
		bearing_deg = rad_to_deg(atan2(cross_y, dot_v))
	return {
		"active": true,
		"id": pose["id"],
		"name": pose["name"],
		"kind": pose["kind"],
		"position": pose["position"],
		"velocity": pose["velocity"],
		"distance": best_dist,
		"bearing_deg": bearing_deg,
		"speed": pose["speed"],
		"phase": pose["phase"],
	}

func check_proximity(craft_pos: Vector3, craft_radius: float = 0.25) -> Dictionary:
	if speed_preset <= 0 or _poses.is_empty():
		return {"hit": false, "clearance": INF, "target_id": ""}
	var best_clear: float = INF
	var hit_any: bool = false
	var best_id: String = ""
	for pose in _poses:
		var res: Dictionary = ChasePaths.proximity_to_obb(craft_pos, pose, craft_radius)
		var c: float = float(res["clearance"])
		if c < best_clear:
			best_clear = c
			best_id = str(pose["id"])
		if bool(res["hit"]):
			hit_any = true
	return {"hit": hit_any, "clearance": best_clear, "target_id": best_id}

func _evaluate_all() -> void:
	_poses.clear()
	for i in range(_defs.size()):
		var pose: Dictionary = ChasePaths.evaluate(_defs[i], sim_time, speed_preset)
		_poses.append(pose)
		if i < _nodes.size():
			var node: Node3D = _nodes[i]
			var half: Vector3 = pose["bounds_half"]
			var kind: String = str(pose["kind"])
			var lift_y: float = half.y if kind in ["car", "truck"] else (0.45 if kind == "boat" else 0.0)
			var base_pos: Vector3 = (pose["position"] as Vector3) + Vector3(0.0, lift_y, 0.0)
			node.transform = Transform3D(pose["basis"], base_pos)

func _rebuild_meshes() -> void:
	for node in _nodes:
		if is_instance_valid(node):
			node.queue_free()
	_nodes.clear()
	_defs = ChasePaths.targets_for_location(location)
	for def in _defs:
		var root: Node3D = _build_target_node(def)
		add_child(root)
		_nodes.append(root)

static func _mat(albedo: Color, rough: float = 0.45, metal: float = 0.15, emit: Color = Color(0, 0, 0, 0), emit_energy: float = 0.0) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = albedo
	m.roughness = rough
	m.metallic = metal
	if emit_energy > 0.0:
		m.emission_enabled = true
		m.emission = emit
		m.emission_energy_multiplier = emit_energy
	return m

static func _box(parent: Node3D, pos: Vector3, size: Vector3, mat: Material) -> void:
	var inst: MeshInstance3D = MeshInstance3D.new()
	var mesh: BoxMesh = BoxMesh.new()
	mesh.size = size
	inst.mesh = mesh
	inst.material_override = mat
	inst.position = pos
	parent.add_child(inst)

static func _build_target_node(def: Dictionary) -> Node3D:
	var root: Node3D = Node3D.new()
	root.name = str(def["id"])
	var kind: String = str(def["kind"])
	var body_col: Color = def["color"]
	var acc_col: Color = def["accent"]
	var neon: bool = bool(def.get("neon", false))

	var body_mat: StandardMaterial3D = _mat(body_col, 0.32, 0.35)
	var acc_mat: StandardMaterial3D = _mat(acc_col, 0.35, 0.25, acc_col if neon else Color(0, 0, 0), 1.6 if neon else 0.0)
	var dark_mat: StandardMaterial3D = _mat(Color("1c2026"), 0.72, 0.1)
	var glass_mat: StandardMaterial3D = _mat(Color("9ad1e6"), 0.18, 0.55)
	var head_mat: StandardMaterial3D = _mat(Color("fff8e7"), 0.2, 0.0, Color("fff4d6"), 2.4)
	var tail_mat: StandardMaterial3D = _mat(Color("ff3b30"), 0.2, 0.0, Color("ff2d20"), 2.2)

	if kind == "car":
		_box(root, Vector3(0.0, -0.15, 0.0), Vector3(1.98, 0.62, 4.55), body_mat)
		_box(root, Vector3(0.0, 0.34, 0.22), Vector3(1.62, 0.50, 2.20), glass_mat)
		_box(root, Vector3(0.0, 0.62, 0.28), Vector3(1.56, 0.08, 1.85), body_mat)
		_box(root, Vector3(0.0, 0.36, 2.05), Vector3(1.92, 0.09, 0.34), acc_mat)
		_box(root, Vector3(0.0, -0.14, -2.28), Vector3(1.55, 0.16, 0.08), head_mat)
		_box(root, Vector3(0.0, -0.06, 2.28), Vector3(1.68, 0.14, 0.08), tail_mat)
		for sx in [-0.96, 0.96]:
			for sz in [-1.42, 1.42]:
				_box(root, Vector3(sx, -0.44, sz), Vector3(0.28, 0.62, 0.62), dark_mat)
		if neon:
			_box(root, Vector3(0.0, -0.52, 0.0), Vector3(1.86, 0.06, 3.90), acc_mat)
	elif kind == "truck":
		_box(root, Vector3(0.0, -0.18, 0.0), Vector3(2.26, 0.78, 5.20), body_mat)
		_box(root, Vector3(0.0, 0.52, -0.35), Vector3(1.94, 0.76, 1.90), glass_mat)
		_box(root, Vector3(0.0, 0.96, -0.35), Vector3(1.98, 0.12, 1.85), body_mat)
		_box(root, Vector3(0.0, 1.08, -0.85), Vector3(1.35, 0.14, 0.18), acc_mat)
		_box(root, Vector3(0.0, -0.10, -2.62), Vector3(1.80, 0.20, 0.08), head_mat)
		_box(root, Vector3(0.0, -0.04, 2.62), Vector3(1.88, 0.18, 0.08), tail_mat)
		for sx in [-1.10, 1.10]:
			for sz in [-1.68, 1.68]:
				_box(root, Vector3(sx, -0.56, sz), Vector3(0.36, 0.88, 0.88), dark_mat)
	elif kind == "boat":
		_box(root, Vector3(0.0, -0.20, 0.20), Vector3(3.20, 1.05, 8.20), body_mat)
		_box(root, Vector3(0.0, -0.18, -4.30), Vector3(2.10, 0.95, 1.80), body_mat)
		_box(root, Vector3(0.0, 0.72, -0.45), Vector3(2.10, 1.10, 2.95), acc_mat)
		_box(root, Vector3(0.0, 0.90, -1.94), Vector3(1.85, 0.45, 0.08), glass_mat)
		_box(root, Vector3(0.0, 1.55, 0.45), Vector3(0.60, 0.80, 0.60), dark_mat)
		var port_mat: StandardMaterial3D = _mat(Color("ff3b30"), 0.2, 0.0, Color("ff3b30"), 2.4)
		var stbd_mat: StandardMaterial3D = _mat(Color("22dd88"), 0.2, 0.0, Color("22dd88"), 2.4)
		_box(root, Vector3(-1.45, 0.48, -1.95), Vector3(0.18, 0.18, 0.18), port_mat)
		_box(root, Vector3(1.45, 0.48, -1.95), Vector3(0.18, 0.18, 0.18), stbd_mat)
		_box(root, Vector3(0.0, 2.02, 0.45), Vector3(0.20, 0.20, 0.20), head_mat)
	else:
		# Swept FPV chase wing
		_box(root, Vector3(0.0, 0.0, 0.0), Vector3(0.36, 0.24, 1.45), body_mat)
		_box(root, Vector3(0.0, 0.02, 0.18), Vector3(2.35, 0.08, 0.62), body_mat)
		_box(root, Vector3(-1.16, 0.16, 0.26), Vector3(0.06, 0.34, 0.48), acc_mat)
		_box(root, Vector3(1.16, 0.16, 0.26), Vector3(0.06, 0.34, 0.48), acc_mat)
		_box(root, Vector3(0.0, 0.02, -0.74), Vector3(0.24, 0.16, 0.08), head_mat)
		_box(root, Vector3(0.0, 0.04, 0.74), Vector3(0.28, 0.12, 0.08), tail_mat)
	return root
