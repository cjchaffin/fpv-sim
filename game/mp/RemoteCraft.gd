extends Node3D
## Single remote aircraft rendered in Godot using Kiln's Quad.gd geometry,
## spinning props, optional callsign pill, optional 3D flight trail, and a
## jitter-buffered snapshot interpolator with bounded dead-reckoning.

const Snapshot := preload("res://mp/Snapshot.gd")
const Fleet := preload("res://catalog/Fleet.gd")
const Catalog := preload("res://catalog/Catalog.gd")
const Quad := preload("res://aircraft/Quad.gd")

const MAX_BUFFER := 64
const DEFAULT_JITTER_BUFFER_MS := 50.0
const DEFAULT_MAX_EXTRAP_MS := 150.0
const DEFAULT_STALE_TIMEOUT_MS := 3000.0
const TRAIL_MAX_POINTS := 40
const TRAIL_MIN_STEP_M := 0.15
const TRAIL_HALF_WIDTH_M := 0.045

var peer_id: int = 0
var callsign: String = ""
var class_id: String = "freestyle5"
var accent_color: Color = Color("d4fc54")
var jitter_buffer_ms: float = DEFAULT_JITTER_BUFFER_MS
var max_extrap_ms: float = DEFAULT_MAX_EXTRAP_MS
var is_ghost: bool = false
var pose: Transform3D = Transform3D.IDENTITY
var last_state: Dictionary = {}
var last_recv_ms: float = -1.0
var last_seq: int = -1
var extrapolated_ms: float = 0.0
var is_extrapolating: bool = false

var _quad: Node3D
var _label: Label3D
var _trail_mesh: ImmediateMesh
var _trail_node: MeshInstance3D
var _trail_mat: StandardMaterial3D
var _trail_points: Array[Vector3] = []
var _buffer: Array[Dictionary] = []
var _show_label: bool = true
var _show_trail: bool = true
var _built_class: String = ""


func _init() -> void:
	top_level = true
	visible = false


func configure(
	p_peer_id: int,
	p_callsign: String = "",
	p_class_id: String = "freestyle5",
	p_accent: Color = Color("d4fc54"),
	show_label: bool = true,
	show_trail: bool = true
) -> void:
	peer_id = p_peer_id
	callsign = p_callsign.strip_edges().left(24)
	if callsign.is_empty():
		callsign = "PILOT %02d" % p_peer_id
	class_id = Fleet.normalize_class(p_class_id)
	accent_color = Color(p_accent.r, p_accent.g, p_accent.b, 1.0)
	_show_label = show_label
	_show_trail = show_trail
	name = "RemoteCraft_%d" % peer_id
	_ensure_visuals()
	_rebuild_quad(class_id)
	_sync_label()


func _ensure_visuals() -> void:
	if _quad == null:
		_quad = Quad.new()
		_quad.name = "QuadModel"
		add_child(_quad)
	if _label == null:
		_label = Label3D.new()
		_label.name = "CallsignPill"
		_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		_label.no_depth_test = false
		_label.fixed_size = false
		_label.pixel_size = 0.0065
		_label.font_size = 36
		_label.outline_size = 10
		_label.outline_modulate = Color(0.04, 0.06, 0.08, 0.92)
		_label.position = Vector3(0.0, 0.42, 0.0)
		add_child(_label)
	if _trail_node == null:
		_trail_mesh = ImmediateMesh.new()
		_trail_mat = StandardMaterial3D.new()
		_trail_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_trail_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_trail_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		_trail_mat.vertex_color_use_as_albedo = true
		_trail_node = MeshInstance3D.new()
		_trail_node.name = "FlightTrail"
		_trail_node.top_level = true
		_trail_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_trail_node.mesh = _trail_mesh
		_trail_node.material_override = _trail_mat
		add_child(_trail_node)


func _rebuild_quad(target_class: String) -> void:
	var cid: String = Fleet.normalize_class(target_class)
	if _built_class == cid and _quad != null:
		return
	var parts_dict: Dictionary = Fleet.parts(cid)
	var spec: Dictionary = Catalog.spec(parts_dict)
	spec["accent"] = accent_color
	var info: Dictionary = Fleet.info(cid)
	spec["tilt"] = float(info.get("tilt", 25.0))
	_quad.build(spec)
	_built_class = cid
	class_id = cid


func _sync_label() -> void:
	if _label == null:
		return
	_label.visible = _show_label
	_label.text = "%s  ·  %s" % [callsign, Fleet.short_label(class_id)]
	_label.modulate = accent_color


func set_label_visible(enabled: bool) -> void:
	_show_label = enabled
	if _label != null:
		_label.visible = enabled


func set_trail_visible(enabled: bool) -> void:
	_show_trail = enabled
	if _trail_node != null:
		_trail_node.visible = enabled
	if not enabled:
		clear_trail()


func clear_trail() -> void:
	_trail_points.clear()
	if _trail_mesh != null:
		_trail_mesh.clear_surfaces()


func clear_buffer() -> void:
	_buffer.clear()
	last_seq = -1
	extrapolated_ms = 0.0
	is_extrapolating = false
	clear_trail()


func buffer_size() -> int:
	return _buffer.size()


func push_snapshot(snap: Dictionary, recv_time_ms: float = -1.0) -> bool:
	var check: Dictionary = Snapshot.validate(snap)
	if not bool(check["ok"]):
		return false
	var clean: Dictionary = check["snapshot"]
	var s_peer: int = int(clean["peer_id"])
	if peer_id != 0 and s_peer != peer_id:
		return false
	if peer_id == 0:
		configure(s_peer, callsign, String(clean["class_id"]), accent_color, _show_label, _show_trail)

	var s_class: String = String(clean["class_id"])
	if s_class != _built_class:
		_rebuild_quad(s_class)
		_sync_label()

	var sim_ms: int = int(clean["sim_ms"])
	var seq: int = int(clean["seq"])

	# Deduplicate identical timestamp or strictly stale seq for identical timestamp.
	var inserted: bool = false
	for i in range(_buffer.size() - 1, -1, -1):
		var existing_ms: int = int(_buffer[i]["sim_ms"])
		if existing_ms == sim_ms:
			if seq >= int(_buffer[i]["seq"]):
				_buffer[i] = clean
			inserted = true
			break
		if existing_ms < sim_ms:
			_buffer.insert(i + 1, clean)
			inserted = true
			break
	if not inserted:
		_buffer.insert(0, clean)

	while _buffer.size() > MAX_BUFFER:
		_buffer.remove_at(0)

	if seq > last_seq:
		last_seq = seq
	last_recv_ms = recv_time_ms if recv_time_ms >= 0.0 else float(sim_ms)
	return true


func is_stale(now_ms: float, timeout_ms: float = DEFAULT_STALE_TIMEOUT_MS) -> bool:
	if is_ghost or last_recv_ms < 0.0:
		return false
	return (now_ms - last_recv_ms) > timeout_ms


func evaluate(render_ms: float) -> Dictionary:
	if _buffer.is_empty():
		return {}
	var playout_ms: float = render_ms - jitter_buffer_ms
	var oldest: Dictionary = _buffer[0]
	var newest: Dictionary = _buffer[_buffer.size() - 1]

	if playout_ms <= float(oldest["sim_ms"]):
		var out_old: Dictionary = oldest.duplicate(true)
		out_old["extrapolated_ms"] = 0.0
		return out_old

	if playout_ms >= float(newest["sim_ms"]):
		return Snapshot.extrapolate(newest, playout_ms, max_extrap_ms)

	# Find bracketing pair [a, b] where a.sim_ms <= playout_ms <= b.sim_ms.
	for i in range(_buffer.size() - 1):
		var a: Dictionary = _buffer[i]
		var b: Dictionary = _buffer[i + 1]
		if playout_ms >= float(a["sim_ms"]) and playout_ms <= float(b["sim_ms"]):
			return Snapshot.interpolate(a, b, playout_ms)

	var fallback: Dictionary = newest.duplicate(true)
	fallback["extrapolated_ms"] = 0.0
	return fallback


func step(render_ms: float, dt: float) -> Dictionary:
	var state: Dictionary = evaluate(render_ms)
	if state.is_empty():
		visible = false
		return {}

	visible = true
	var pos: Vector3 = state["position"]
	var quat: Quaternion = (state["orientation"] as Quaternion).normalized()
	pose = Transform3D(Basis(quat), pos)
	transform = pose

	extrapolated_ms = float(state.get("extrapolated_ms", 0.0))
	is_extrapolating = extrapolated_ms > 0.001
	last_state = state

	if _quad != null and dt > 0.0:
		var rpm: Vector4 = state["motor_rpm"]
		_quad.spin(rpm, dt)

	if _show_trail and bool(state.get("armed", false)):
		_append_trail_point(pos)

	# Prune snapshots well behind the playout window (keep at least 2 for bracketing).
	var prune_before: float = (render_ms - jitter_buffer_ms) - 500.0
	while _buffer.size() > 2 and float(_buffer[1]["sim_ms"]) < prune_before:
		_buffer.remove_at(0)

	return state


func _append_trail_point(pos: Vector3) -> void:
	if _trail_points.is_empty() or _trail_points[_trail_points.size() - 1].distance_to(pos) >= TRAIL_MIN_STEP_M:
		_trail_points.append(pos)
		while _trail_points.size() > TRAIL_MAX_POINTS:
			_trail_points.remove_at(0)
		_rebuild_trail_mesh()


func _rebuild_trail_mesh() -> void:
	if _trail_mesh == null:
		return
	_trail_mesh.clear_surfaces()
	var n: int = _trail_points.size()
	if n < 2:
		return
	_trail_mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i in n:
		var t: float = float(i) / float(n - 1)
		var p: Vector3 = _trail_points[i]
		var dir: Vector3
		if i == 0:
			dir = (_trail_points[1] - p).normalized()
		elif i == n - 1:
			dir = (p - _trail_points[n - 2]).normalized()
		else:
			dir = (_trail_points[i + 1] - _trail_points[i - 1]).normalized()
		var side: Vector3 = dir.cross(Vector3.UP)
		if side.length_squared() < 0.001:
			side = dir.cross(Vector3.RIGHT)
		side = side.normalized() * (TRAIL_HALF_WIDTH_M * (0.35 + 0.65 * t))
		var col: Color = Color(accent_color.r, accent_color.g, accent_color.b, 0.55 * t)
		_trail_mesh.surface_set_color(col)
		_trail_mesh.surface_add_vertex(p - side)
		_trail_mesh.surface_set_color(col)
		_trail_mesh.surface_add_vertex(p + side)
	_trail_mesh.surface_end()
