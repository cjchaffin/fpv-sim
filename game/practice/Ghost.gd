extends Node3D
## A read-only reference for one recorded launch. No input, physics, file
## access or host callbacks beyond the optional collision visibility probe.

const Recording := preload("res://practice/Recording.gd")
const INK := preload("res://practice/Ghost.gdshader")
const START_RADIUS := .75
const CLOSE := .65
const FAR := 65.
const TRAIL_MS := 320
const TRAIL_STEP := 20
const TRAIL_METRES := 6.
const MAX_JUMP := 2.4

var error := ""
var status := "Off"
var armed_tick := -1
var reference_ms := -1
var display_ms := -1
var distance_m := -1.
var running := false
var pose := Transform3D.IDENTITY
var occlusion_probe := Callable()
var _tape: Recording
var _end := -1
var _start_position := Vector3.ZERO
var _source_start := 0
var _source_end := 0
var _source_count := 0
# Recording replaces the private view dictionary on each successful begin
# or stream load. Its identity distinguishes a rebase with identical metadata.
var _source_view := {}
var _live_view := {}
var _live_next := -1
var _retry_pending := false
var _retry_held := false
var _live_start := -1
var _source_offset := 0
var _last_tick := -1
var _stopped := false
var _frame: MeshInstance3D
var _trail: MeshInstance3D
var _material: ShaderMaterial
var _ribbon: ImmediateMesh
var _anchors := {}


func _init() -> void:
	top_level = true
	visible = false


func _hide(reason: String) -> bool:
	visible = false
	status = reason
	if _ribbon and _ribbon.get_surface_count():
		_ribbon.clear_surfaces()
	return false


func _stop(reason: String) -> bool:
	running = false
	_stopped = true
	distance_m = -1.
	_anchors.clear()
	return _hide(reason)


func reset() -> void:
	_live_view = {}
	_live_next = -1
	_retry_pending = false
	_retry_held = false
	_live_start = -1
	_source_offset = 0
	_last_tick = -1
	_stopped = false
	running = false
	error = ""
	reference_ms = -1
	display_ms = -1
	distance_m = -1.
	pose = Transform3D.IDENTITY
	_anchors.clear()
	_hide("Waiting for arm" if _tape else "Off")


func clear() -> void:
	_tape = null
	_source_view = {}
	armed_tick = -1
	_end = -1
	reset()


func _matches(location, pad_id) -> bool:
	return _tape != null and typeof(location) == TYPE_INT and location == _tape.location \
			and pad_id is String and not pad_id.is_empty() and pad_id == _tape.pad_id


func _unchanged() -> bool:
	return _tape != null and is_same(_source_view, _tape._view) and _source_count == _tape.count \
			and _source_start == _tape.start_tick and _source_end == _tape.end_tick \
			and armed_tick == _tape.first_arm_tick()


# Reading just the KVR1 armed flag avoids constructing a full dictionary
# for every millisecond of a two-minute tape. The final word holds flags.
static func _disarm(tape: Recording, onset: int, first: int, end: int) -> int:
	for index in range(first, end):
		var page: PackedByteArray = tape._pages[index >> Recording.PAGE_SHIFT]
		var flags := (index % Recording.PAGE_ROWS + 1) * Recording.ROW_BYTES - 4
		if (page.decode_u32(flags) & 1) == 0:
			var tick := tape._tick(index)
			if tick >= onset:
				return tick
	return -1


# The recorder alone determines the first observed arm. Scan subsequent
# endpoints once to prevent a skipped frame from crossing a recorded disarm.
func _find_arm() -> bool:
	armed_tick = _tape.first_arm_tick()
	if armed_tick < 0:
		error = "This recording has no armed flight."
		if _tape.start_tick != 0 or _tape.sample(0).armed:
			error = "The recording missed the first arm. Choose a complete launch."
		return false
	_start_position = _tape.sample(armed_tick).p
	var cutoff := _disarm(_tape, armed_tick, _tape._first, _tape._next)
	if cutoff >= 0:
		_end = cutoff - 1
	if armed_tick >= _end:
		error = "The recording ends at arming. Choose a longer flight."
		return false
	return true


func select(tape, location, pad_id, live = null) -> bool:
	clear()
	if not tape is Recording or tape.count < 2:
		error = "Choose a saved flight."
		return false
	if live != null and (not live is Recording or is_same(tape, live)
			or typeof(location) != TYPE_INT or not pad_id is String
			or (live.count > 0 and (live.location != location or live.pad_id != pad_id))):
		error = "Choose a separate recording of the same launch."
		return false
	_tape = tape
	if not _matches(location, pad_id):
		_tape = null
		error = "Use the same map and launch pad as the recording."
		return false
	_source_start = tape.start_tick
	_source_end = tape.end_tick
	_source_count = tape.count
	_end = _source_end
	if not _find_arm():
		_tape = null
		armed_tick = -1
		return false
	_source_view = tape._view
	_setup()
	reset()
	return true


# A retry may preserve the original clock or rebase it at zero. Pass the
# original retry point as the third argument when the new clock is rebased.
func restart(original_armed_tick, new_live_tick, retry_tick = -1) -> bool:
	reset()
	if not _tape or typeof(original_armed_tick) != TYPE_INT or typeof(new_live_tick) != TYPE_INT \
			or typeof(retry_tick) != TYPE_INT or original_armed_tick < 0 or new_live_tick < 0 \
			or new_live_tick > Recording.MAX_TICK or retry_tick < -1 or retry_tick > Recording.MAX_TICK:
		error = "Choose a valid retry point."
		return _stop("Unavailable")
	if not _unchanged():
		error = "Choose the reference again."
		return _stop("Recording changed")
	var original: int = new_live_tick if retry_tick == -1 else retry_tick
	if original < original_armed_tick or original - original_armed_tick > _end - armed_tick:
		error = "Retry outside the reference flight."
		return _stop("Unavailable")
	_source_offset = original - original_armed_tick
	_live_start = new_live_tick
	_last_tick = new_live_tick
	reference_ms = armed_tick + _source_offset
	running = true
	_retry_pending = true
	status = "Retry"
	return true


func _blocked(eye: Vector3, target: Vector3) -> bool:
	if occlusion_probe.is_null():
		return false
	if not occlusion_probe.is_valid():
		return true
	var hit = occlusion_probe.call(eye, target, 0.)
	return typeof(hit) not in [TYPE_INT, TYPE_FLOAT] or hit != -1


func step(state, location, pad_id, eye, hd := true, live_tape = null) -> bool:
	if not _tape:
		return _hide("Off")
	if not _unchanged():
		return _stop("Recording changed")
	if not _matches(location, pad_id):
		return _stop("Different launch")
	if not state is Dictionary or typeof(state.get("tick")) != TYPE_INT or state.tick < 0 \
			or state.tick > Recording.MAX_TICK or not state.get("armed") is bool \
			or not state.get("p") is Vector3 or not state.p.is_finite() or not eye is Vector3 or not eye.is_finite():
		return _stop("Invalid flight")
	var lag = state.get("camera_lag", 0)
	if typeof(lag) != TYPE_INT or lag < 0 or lag > 120:
		return _stop("Invalid camera")
	if state.tick < _last_tick:
		if state.tick == 0 and not state.armed:
			reset()
		else:
			return _stop("Reset required")
	if _stopped:
		return false
	if live_tape != null:
		if not live_tape is Recording or is_same(live_tape, _tape) or live_tape.count == 0 \
				or live_tape.location != location or live_tape.pad_id != pad_id:
			return _stop("Different launch")
		if not _live_view.is_empty() and not is_same(_live_view, live_tape._view):
			return _stop("Reset required")
		var observed: Dictionary = live_tape.sample(state.tick)
		if live_tape.end_tick != state.tick or observed.armed != state.armed \
				or observed.p.distance_to(state.p) > .0005:
			return _stop("Invalid flight")
		_live_view = live_tape._view
	elif not _live_view.is_empty():
		return _stop("Reset required")
	_last_tick = state.tick
	if _retry_pending:
		if not state.armed:
			_retry_held = true
			return _hide("Waiting for arm")
		if _retry_held:
			_live_start = state.tick
		_retry_pending = false
	if not state.armed:
		return _stop("Disarmed") if running else _hide("Waiting for arm")
	if not running:
		_live_start = live_tape.first_arm_tick() if live_tape != null else state.tick
		if _live_start <= 0 or _live_start > state.tick:
			return _stop("Missing launch")
		var start: Vector3 = live_tape.sample(_live_start).p if live_tape != null else state.p
		if start.distance_to(_start_position) > START_RADIUS:
			return _stop("Different start")
		running = true
	if live_tape != null:
		# A caller can skip drawing for several captured frames. A disarm
		# between them must still terminate the first run, even after rearm.
		if _live_next >= 0 and _live_next < live_tape._first:
			return _stop("Missing launch")
		if _disarm(live_tape, _live_start, maxi(_live_next, live_tape._first), live_tape._next - 1) >= 0:
			return _stop("Disarmed")
		_live_next = live_tape._next
	reference_ms = armed_tick + _source_offset + state.tick - _live_start
	display_ms = reference_ms - lag
	if display_ms < armed_tick:
		return _hide("Waiting for camera")
	if display_ms > _end:
		return _stop("Finished")
	var sample := _tape.sample(display_ms)
	if sample.is_empty() or not sample.armed:
		return _stop("Finished")
	pose = Transform3D(Basis(sample.q.normalized()), sample.p)
	var live = state.get("camera_p", state.p) if lag else state.p
	if not live is Vector3 or not live.is_finite():
		return _stop("Invalid camera")
	distance_m = live.distance_to(pose.origin)
	var separation: float = eye.distance_to(pose.origin)
	if separation <= CLOSE or separation >= FAR:
		return _hide("Close pass" if separation <= CLOSE else "Out of range")
	if _blocked(eye, pose.origin):
		return _hide("Occluded")
	_draw_reference(eye, separation, hd)
	status = "Flying"
	visible = true
	return true


func _setup() -> void:
	if _frame:
		return
	_material = ShaderMaterial.new()
	_material.shader = INK
	_frame = MeshInstance3D.new()
	_frame.name = "Reference quad"
	_frame.mesh = _quad_mesh()
	_ribbon = ImmediateMesh.new()
	_trail = MeshInstance3D.new()
	_trail.name = "Reference path"
	_trail.mesh = _ribbon
	for item in [_frame, _trail]:
		item.material_override = _material
		item.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		item.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		add_child(item)


static func _face(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, ink: Color) -> void:
	st.set_color(ink)
	for p in [a, b, c, a, c, d]:
		st.add_vertex(p)


static func _beam(st: SurfaceTool, a: Vector3, b: Vector3, radius: float, ink: Color) -> void:
	var axis := (b - a).normalized()
	var right := axis.cross(Vector3.RIGHT if absf(axis.y) > .9 else Vector3.UP).normalized()
	var up := right.cross(axis)
	var ring := PackedVector3Array()
	for i in 6:
		var angle := i * TAU / 6.
		ring.append(radius * (right * cos(angle) + up * sin(angle)))
	for i in 6:
		var u := ring[i]
		var v := ring[(i + 1) % 6]
		_face(st, a + u, a + v, b + v, b + u, ink)


static func _quad_mesh() -> ArrayMesh:
	# Four open prop rings and a swept arrow mark the reference even when
	# the pilot sees only a few pixels of it in the analog feed.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var deep := Color("064d62e0").srgb_to_linear()
	var mint := Color("6bffe4de").srgb_to_linear()
	var aqua := Color("13d4dfbf").srgb_to_linear()
	var ice := Color("defff7ef").srgb_to_linear()
	for x in [-1., 1.]:
		for z in [-1., 1.]:
			var hub := Vector3(x * .096, 0, z * .094)
			var rim := mint if z < 0. else aqua
			_beam(st, Vector3.ZERO, hub, .013, deep)
			_beam(st, Vector3.UP * .011, hub + Vector3.UP * .011, .0065, rim)
			_beam(st, hub - Vector3.UP * .015, hub + Vector3.UP * .016, .017, rim)
			for i in 20:
				var a := Vector3.RIGHT.rotated(Vector3.UP, i * TAU / 20.)
				var b := Vector3.RIGHT.rotated(Vector3.UP, (i + 1) * TAU / 20.)
				var top := hub + Vector3.UP * .014
				var outer_a := top + a * .071
				var outer_b := top + b * .071
				_face(st, outer_a, outer_b, top + b * .060, top + a * .060, rim)
				_face(st, outer_a, outer_b, outer_b - Vector3.UP * .012, outer_a - Vector3.UP * .012,
						ice if z < 0. and a.z < -.35 else rim)
	# Narrow centre stack, split tail lights and a forward-pointing chevron.
	_beam(st, Vector3(0, 0, .067), Vector3(0, 0, -.070), .032, deep)
	for side in [-1., 1.]:
		var back := Vector3(.030 * side, .028, .063)
		var nose := Vector3(.030 * side, .028, -.046)
		_beam(st, back, nose, .0055, aqua)
		_beam(st, nose, Vector3(0, .036, -.112), .011, ice)
		_beam(st, Vector3(.040 * side, .012, .070), Vector3(.015 * side, .032, .070), .009, mint)
		_beam(st, Vector3(.013 * side, .02, -.045), Vector3(0., .078, -.075), .007, ice)
	st.index()
	return st.commit()


func _draw_reference(eye: Vector3, separation: float, hd: bool) -> void:
	# A bounded size boost keeps the arms legible at distance. The unscaled
	# pose remains available for comparisons in metres.
	var emphasis := (1. + .85 * smoothstep(5., 33., separation)) * (1. if hd else 1.16)
	_frame.transform = pose.scaled_local(Vector3.ONE * emphasis)
	var near := smoothstep(CLOSE, 1.65, separation)
	var far := 1. - smoothstep(38., FAR, separation)
	var finish := smoothstep(0., 155., float(_end - display_ms + 1))
	_material.set_shader_parameter("opacity", near * far * finish * (.82 if hd else .93))
	_material.set_shader_parameter("analog", not hd)
	_draw_trail(eye, hd)


func _draw_trail(eye: Vector3, hd: bool) -> void:
	_ribbon.clear_surfaces()
	var points := PackedVector3Array([pose.origin])
	var weights := PackedFloat32Array([1.])
	# Anchor to a uniform source clock for consistent spacing across frame rates.
	var stamp := display_ms - posmod(display_ms - armed_tick, TRAIL_STEP)
	if stamp == display_ms:
		stamp -= TRAIL_STEP
	for key in _anchors.keys():
		if key < display_ms - TRAIL_MS or key > display_ms:
			_anchors.erase(key)
	var metres := 0.
	while stamp >= armed_tick and display_ms - stamp <= TRAIL_MS:
		if not _anchors.has(stamp):
			_anchors[stamp] = _tape.sample(stamp).p
		var point: Vector3 = _anchors[stamp]
		var gap := points[-1].distance_to(point)
		if gap > MAX_JUMP or metres + gap > TRAIL_METRES:
			break
		if gap > .008:
			if point.distance_to(eye) < CLOSE or _blocked(eye, point):
				break
			metres += gap
			var age := float(display_ms - stamp) / TRAIL_MS
			points.append(point)
			weights.append((1. - age) * (1. - metres / TRAIL_METRES))
		stamp -= TRAIL_STEP
	if points.size() < 2:
		return
	weights[-1] = 0.
	var previous := Vector3.ZERO
	_ribbon.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i in points.size():
		var point := points[i]
		var direction := points[mini(i + 1, points.size() - 1)] - points[maxi(0, i - 1)]
		var across := direction.cross(eye - point).normalized()
		if across.is_zero_approx():
			across = previous if previous != Vector3.ZERO else pose.basis.x
		if across.dot(previous) < 0.:
			across = -across
		previous = across
		var width := clampf(eye.distance_to(point) * .002, .016, .065) * (1. if hd else 1.35)
		var edge := across * width * (.2 + .8 * weights[i])
		_ribbon.surface_set_color(Color(.045, .91, .82, weights[i] * .59))
		_ribbon.surface_add_vertex(point + edge)
		_ribbon.surface_add_vertex(point - edge)
	_ribbon.surface_end()
