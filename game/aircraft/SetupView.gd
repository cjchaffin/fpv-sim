extends RefCounted

## Read-only controller setup. The aircraft in this viewport has its own pose.

const AXES := ["roll", "pitch", "yaw"]
const COLORS := [Color("ffbf78"), Color("c9acff"), Color("81dfd6")]
const CORNERS := ["RR", "FR", "RL", "FL"]
const SIGNS := [Vector3(1, 0, 1), Vector3(1, 0, -1), Vector3(-1, 0, 1), Vector3(-1, 0, -1)]
const HEIGHT := 0.394 # Orthographic vertical extent in metres.
const PANEL_HEIGHT := 380.0
const ELEVATION := 0.76
const PREFIX := "t/setup/"

var sim
var studio
var following := true
var has_pose := false
var top := false
var props_out := false
var spin_known := false
var angles := Vector3.ZERO # Right roll, nose-down pitch, right yaw in degrees.
var attitude := Quaternion.IDENTITY
var _sample_time := 0.0
var _elevation := ELEVATION


static func rotation(pilot: Vector3) -> Quaternion:
	var euler := Vector3(-pilot.y, -pilot.z, -pilot.x) * (PI / 180.0)
	return Basis.from_euler(euler, EULER_ORDER_YXZ).get_rotation_quaternion()


static func pilot_angles(q: Quaternion) -> Vector3:
	var euler := Basis(q).get_euler(EULER_ORDER_YXZ)
	return Vector3(-euler.z, -euler.x, -euler.y) * (180.0 / PI)


func open(host) -> void:
	close()
	sim = host
	following = true
	top = false
	_elevation = ELEVATION
	_sample()
	# Reuse the workbench's lighting and geometry in a separate world.
	# The headless math fixture has no scene, imported assets or renderer.
	if sim is Node and sim.is_inside_tree():
		studio = load("res://Studio.gd").new()
		sim.add_child(studio)
		studio.size = Vector2i(1140, 760)
		studio.cam.projection = Camera3D.PROJECTION_ORTHOGONAL
		studio.cam.keep_aspect = Camera3D.KEEP_HEIGHT
		studio.cam.size = HEIGHT
		_rebuild()
		_update_camera()


func close() -> void:
	if is_instance_valid(studio):
		studio.render_target_update_mode = SubViewport.UPDATE_DISABLED
		studio.queue_free()
	studio = null
	sim = null


func _rebuild() -> void:
	var model: Dictionary = sim.spec.duplicate()
	model.props_out = props_out
	studio.refresh(model, sim.aircraft.accent)
	studio.quad.quaternion = attitude
	studio.render_target_update_mode = SubViewport.UPDATE_ONCE


func _update_camera() -> void:
	if not studio:
		return
	var basis := Basis(Vector3.RIGHT, -_elevation)
	studio.cam.transform = Transform3D(basis, basis.z * 0.8)
	studio.render_target_update_mode = SubViewport.UPDATE_ONCE


func _pose(q: Quaternion) -> void:
	attitude = q
	if studio and not studio.quad.quaternion.is_equal_approx(attitude):
		studio.quad.quaternion = attitude
		studio.render_target_update_mode = SubViewport.UPDATE_ONCE


func _sample() -> void:
	_sample_time = 0.0
	var flip = sim.fc.get("props_out") if sim.fc.get("active", false) else sim.spec.get("props_out", false)
	spin_known = typeof(flip) == TYPE_BOOL
	var reversed: bool = spin_known and flip
	if reversed != props_out:
		props_out = reversed
		if studio:
			_rebuild()
	var frame: Dictionary = sim.core.telemetry() if sim.core else {}
	var q = frame.get("q", sim.state.get("q"))
	has_pose = q is Quaternion and q.is_finite() and is_finite(q.length_squared()) and q.length_squared() > 0.000001
	if following:
		# Keep the quaternion itself even where the Euler readout is ambiguous.
		_pose(q.normalized() if has_pose else Quaternion.IDENTITY)
		angles = pilot_angles(attitude)


func step(dt: float) -> void:
	if not sim or not is_finite(dt) or dt < 0.0:
		return
	_sample_time += dt
	if _sample_time >= 1.0 / 30.0:
		_sample()
	var desired := PI / 2.0 if top else ELEVATION
	if _elevation != desired:
		_elevation = move_toward(_elevation, desired, dt * 4.0)
		_update_camera()


func press(id: String) -> void:
	if not sim:
		return
	match id:
		"follow":
			following = true
			_sample()
		"top":
			top = not top
		"level":
			following = false
			angles = Vector3.ZERO
			_pose(Quaternion.IDENTITY)
		_:
			if not (id.ends_with("+") or id.ends_with("-")):
				return
			var axis := AXES.find(id.left(-1))
			if axis < 0:
				return
			following = false
			var delta := 15.0 if id.ends_with("+") else -15.0
			angles[axis] = wrapf(angles[axis] + delta, -180.0, 180.0)
			_pose(rotation(angles))


func _project(world: Vector3) -> Vector2:
	# Screen projection for the orthographic camera above and behind the pad.
	var p := Vector2(world.x, world.z * sin(_elevation) - world.y * cos(_elevation))
	return p * (PANEL_HEIGHT / HEIGHT)


func _guide(d, panel: Rect2) -> void:
	var center := panel.get_center()
	d.surface(panel, Color("16171cba"), 19)
	for radius in [0.083, 0.131, 0.178]:
		var points := PackedVector2Array()
		for i in 97:
			var a := TAU * i / 96.0
			points.append(center + _project(Vector3(cos(a), 0, sin(a)) * radius))
		d.draw_polyline(points, Color("fff3dd23"), 1.0, true)
	for i in 24:
		var a := TAU * i / 24.0
		var v := _project(Vector3(cos(a), 0, sin(a)))
		var p := center + v * 0.178
		var end := p + v * (0.01 if i % 6 == 0 else 0.005)
		d.draw_line(p, end, Color("fff3dd6a"), 1.4, true)
	if studio:
		var size := Vector2(1.5, 1.0) * PANEL_HEIGHT
		d.draw_texture_rect(studio.get_texture(), Rect2(center - size * 0.5, size), false)


func _motors() -> Array:
	var hubs := []
	var span: float = sim.spec.wheelbase_m / sqrt(8.0)
	for i in 4:
		var point: Vector3 = sim.spec.motor_positions[i] if sim.spec.has("motor_positions") else SIGNS[i] * span
		hubs.append(_project(attitude * point))
	return hubs


func _callouts(d, panel: Rect2) -> void:
	var center := panel.get_center()
	var hubs := _motors()
	# Sort labels on each side independently so a roll cannot stack two IDs.
	var order := [0, 1, 2, 3]
	# Give practically coincident hubs a stable order when viewed edge-on.
	order.sort_custom(func(a, b):
		var ax := roundi(hubs[a].x)
		var bx := roundi(hubs[b].x)
		return a < b if ax == bx else ax < bx)
	for side in 2:
		var pair := order.slice(side * 2, side * 2 + 2)
		if hubs[pair[0]].y > hubs[pair[1]].y:
			pair.reverse()
		var sign_x := side * 2 - 1
		for row in 2:
			var i: int = pair[row]
			var hub: Vector2 = center + hubs[i]
			var offset := minf(panel.size.x * 0.5 - 58.0, 287.0)
			var badge := center + Vector2(sign_x * offset, (row * 2 - 1) * 85.0)
			var tone: Color = d.AMBER if SIGNS[i].z < 0.0 else d.MUTED
			var elbow := Vector2(badge.x - sign_x * 61, badge.y)
			d.draw_polyline(PackedVector2Array([hub, elbow, badge - Vector2(sign_x * 35, 0)]),
					Color(tone, 0.67), 1.3, true)
			d.draw_circle(hub, 4.0, Color("211d1b"), true, -1.0, true)
			d.draw_circle(hub, 2.5, tone, true, -1.0, true)
			d.label("M%d" % (i + 1), badge.x - 14, badge.y + 6, 19, tone, d.MONO, 1)
			d.label(CORNERS[i], badge.x + 17, badge.y + 5, 15, d.MUTED, d.MONO, 1)
	var nose := _project(attitude * Vector3.FORWARD)
	if nose.length() > 150.0:
		var point := center + nose * 0.171
		var unit := nose.normalized()
		var edge := unit.orthogonal() * 8
		d.draw_colored_polygon(PackedVector2Array([point + unit * 10, point - unit * 7 + edge,
				point - unit * 3, point - unit * 7 - edge]), d.AMBER)


func clockwise(i: int) -> bool:
	return (i == 0 or i == 3) != props_out


func _mixer(d, x: float, y: float, width: float) -> void:
	var center := Vector2(x + width * 0.5, y + 383)
	d.marker(x, y + 265, "QUAD X   /   ABOVE")
	var mode := "PROPS OUT" if props_out else "PROPS IN"
	d.label(mode if spin_known else "UNKNOWN", x + width, y + 265, 15, d.MUTED, d.MONO, 2)
	d.label("NOSE", center.x, y + 304, 14, d.AMBER, d.MONO, 1)
	for i in 4:
		var sign_x: int = int(SIGNS[i].x)
		var p := center + Vector2(sign_x * 61, SIGNS[i].z * 54)
		var tone: Color = d.AMBER if SIGNS[i].z < 0.0 else d.MUTED
		d.draw_line(center, p.move_toward(center, 24.0), Color("ffe2c85a"), 6.0, true)
		d.draw_circle(p, 20.0, Color("16171cba"), true, -1.0, true)
		d.label("M%d" % (i + 1), p.x, p.y + 6, 17, tone, d.MONO, 1)
		if spin_known:
			# Positive angles sweep clockwise on a screen with +Y downward.
			var spin := 1.0 if clockwise(i) else -1.0
			var start := -PI / 2.0
			var end := start + spin * TAU * 0.84
			d.draw_arc(p, 25.0, start, end, 34, tone, 1.8, true)
			var head := p + Vector2.from_angle(end) * 25.0
			var tangent := Vector2.from_angle(end + spin * PI / 2.0)
			var edge := tangent.orthogonal() * 4.2
			d.draw_colored_polygon(PackedVector2Array([head + tangent * 5, head - tangent * 4 + edge,
					head - tangent * 4 - edge]), tone)
			d.label("CW" if clockwise(i) else "CCW", p.x + sign_x * 55, p.y + 5, 15, d.MUTED, d.MONO, 1)
	d.draw_colored_polygon(PackedVector2Array([center + Vector2(0, -23), center + Vector2(13, 14),
			center + Vector2(0, 8), center + Vector2(-13, 14)]), d.AMBER)


func draw(d, x: float, y: float, wide: float) -> void:
	if not sim:
		return
	var controls := clampf(wide * 0.375, 365, 470)
	var left := wide - controls - 34
	var right := x + wide - controls
	var status := "SIM ATTITUDE" if has_pose else "NO SIM POSE"
	d.marker(x, y + 27, status if following else "PREVIEW ONLY", d.LIME if following and has_pose else d.AMBER)
	d.button(x + left - 350, y, 132, 42, PREFIX + "follow", "Follow sim", following and has_pose, not has_pose)
	d.button(x + left - 208, y, 85, 42, PREFIX + "level", "Level")
	d.button(x + left - 113, y, 113, 42, PREFIX + "top", "3D view" if top else "Top view")
	var panel := Rect2(x, y + 57, left, PANEL_HEIGHT)
	_guide(d, panel)
	_callouts(d, panel)
	d.label("The arrows rotate the preview only. Follow sim restores the aircraft view.",
			x, y + 474, 18, d.MUTED, d.BODY, 0, left)
	d.marker(right, y + 27, "ATTITUDE    /    15° STEPS")
	for i in 3:
		var row := y + 78 + 63 * i
		d.tile(right, row - 5, 8, 8, COLORS[i])
		d.label(AXES[i].capitalize(), right + 20, row + 7, 21, d.WHITE, d.BOLD)
		d.label(["Right +", "Down +", "Right +"][i], right + 86, row + 6, 17, d.MUTED, d.BODY, 0, controls - 275)
		var value := snappedf(angles[i], 0.1)
		d.stepper(right + controls - 180, row, 180, PREFIX + AXES[i], "%.1f°" % (value if value else 0.0))
	d.line(right, y + 237, right + controls, y + 237)
	_mixer(d, right, y, controls)
