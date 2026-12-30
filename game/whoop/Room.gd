extends CanvasLayer
## Assisted and manual arcade flight. No profile, radio or firmware access.

const Court = preload("res://whoop/Court.gd")
# Fictional game values. Radius includes the duct envelope.
const CRAFT = [
	{"size":65, "radius":0.049, "speed":3.4, "response":5.5, "bounce":0.28},
	{"size":75, "radius":0.057, "speed":4.3, "response":3.8, "bounce":0.20},
]
const START = Vector3(-1.4, 1.1, 3.6)
var body := CharacterBody3D.new()
var shell := SphereShape3D.new()
var camera := Camera3D.new()
var court := Court.new()
var indoor: Node3D
var house := false
var hud := Label.new()
var help := Label.new()
var sticks := preload("res://whoop/Sticks.gd").new()
const VirtualInput = preload("res://whoop/VirtualInput.gd")
var virtual_input: VirtualInput
var manual := false
var manual_best := [0.0, 0.0]
var held := {}
var craft := 0
var gate := 0
var yaw := 0.0
var elapsed := 0.0
var best := [0.0, 0.0]
var running := false
var paused := false
var contacts := 0

func offer_indoor(site, index: int):
	var candidate := preload("res://whoop/Indoor.gd").new()
	if candidate.prepare(site, index):
		indoor = candidate
	else:
		candidate.free()

func _exit_tree():
	# The inactive scene is detached so its contacts and lighting stay out.
	if indoor:
		var inactive := court if house else indoor
		inactive.free()

func _ready():
	var screen := SubViewportContainer.new()
	add_child(screen)
	screen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	screen.stretch = true
	var world := SubViewport.new()
	world.own_world_3d = true
	screen.add_child(world)
	world.add_child(court)
	world.add_child(body)
	var shape := CollisionShape3D.new()
	shape.shape = shell
	body.add_child(shape)
	body.add_child(camera)
	camera.near = 0.01
	camera.fov = 78
	camera.current = true
	_label(hud, Control.PRESET_TOP_WIDE, 24)
	add_child(sticks)
	sticks.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	sticks.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_label(help, Control.PRESET_BOTTOM_WIDE, 21)
	var dot := Label.new()
	_label(dot, Control.PRESET_CENTER, 25)
	dot.text = "+"
	reset_run()

func _label(label: Label, preset: int, pixels: int):
	add_child(label)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", pixels)
	label.add_theme_color_override("font_color", Color("fff1dd"))
	label.add_theme_constant_override("outline_size", 6)
	label.add_theme_color_override("font_outline_color", Color("14232c"))
	label.set_anchors_and_offsets_preset(preset)
	if preset == Control.PRESET_BOTTOM_WIDE:
		label.grow_vertical = Control.GROW_DIRECTION_BEGIN
	elif preset == Control.PRESET_CENTER:
		label.grow_horizontal = Control.GROW_DIRECTION_BOTH
		label.grow_vertical = Control.GROW_DIRECTION_BOTH

func use_virtual_input(read: Callable):
	virtual_input = VirtualInput.new(read) if not read.is_null() else null
	reset_run()

func reset_run():
	if virtual_input:
		virtual_input.reset()
	held.clear()
	sticks.clear()
	sticks.visible = manual or virtual_input != null
	var controls := "W/S Pitch   A/D Roll   Q/E Yaw   Space/Ctrl Lift   M Assist" if manual else "WASD Move   Q/E Turn   Space/Ctrl Up/Down   M Manual FPV"
	if virtual_input:
		controls = "Virtual input   B Keyboard   M Change mode"
	else:
		controls += "     Shift Slow"
	help.text = controls + "     1/2 Size     R Retry     P Pause     Esc Exit"
	if indoor:
		help.text += "   H Gates" if house else "   H Hearth"
	paused = false
	running = false
	yaw = 0.0
	elapsed = 0.0
	contacts = 0
	gate = 0
	shell.radius = CRAFT[craft].radius
	body.position = START
	body.velocity = Vector3.ZERO
	camera.rotation = Vector3.ZERO
	if house:
		body.position = indoor.start
		yaw = indoor.heading
		camera.rotation.y = yaw
	else:
		court.highlight(gate)
	update_hud()

func freeze():
	if virtual_input:
		virtual_input.reset()
	held.clear()
	sticks.clear()
	paused = true
	update_hud()

func _notification(what):
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and is_node_ready():
		freeze()

# Standalone scratch launch. Inside Kiln, Main forwards events after its fixture guard.
func _input(event):
	if get_tree().current_scene == self and handle(event):
		get_tree().quit()

func handle(event: InputEvent) -> bool:
	if manual and not virtual_input and not paused and event is InputEventMouse:
		sticks.pointer(event)
		return false
	if not event is InputEventKey or event.echo:
		return false
	if not event.pressed:
		held.erase(event.keycode)
		return false
	match event.keycode:
		KEY_ESCAPE:
			return true
		KEY_P:
			if paused:
				paused = false
				update_hud()
			else:
				freeze()
		KEY_H:
			if indoor:
				var world := body.get_parent()
				world.remove_child(indoor if house else court)
				house = not house
				world.add_child(indoor if house else court)
				reset_run()
		KEY_B:
			if virtual_input:
				use_virtual_input(Callable())
		KEY_M:
			manual = not manual
			reset_run()
		KEY_1, KEY_2, KEY_R:
			if event.keycode != KEY_R:
				craft = event.keycode - KEY_1
			reset_run()
		KEY_W, KEY_S, KEY_D, KEY_A, KEY_E, KEY_Q, KEY_SPACE, KEY_CTRL, KEY_SHIFT:
			if not paused and not virtual_input:
				held[event.keycode] = true
	return false

func axis(positive: int, negative: int) -> float:
	return float(held.has(positive)) - float(held.has(negative))

func manual_motion(dt: float, channels: Vector4, model: Dictionary):
	# Rotate the view about its own axes. Releasing a stick stops rotation
	# without levelling the horizon. Lift and drift are fictional arcade effects.
	var rotation_step := Vector3(-channels.y, -channels.z, -channels.x) * dt * 2.6
	camera.basis = (camera.basis * Basis.from_euler(rotation_step)).orthonormalized()
	yaw = atan2(camera.basis.z.x, camera.basis.z.z)
	var push := camera.basis.y * (2.0 * channels.w) - Vector3.UP
	var drift: Vector3 = push * model.speed * 2.0
	body.velocity = body.velocity.lerp(drift.limit_length(model.speed), 1.0 - exp(-dt * model.response * 0.38))

func _physics_process(dt: float):
	if paused:
		return
	var channels := Vector4(axis(KEY_D, KEY_A), axis(KEY_W, KEY_S), axis(KEY_E, KEY_Q),
		0.5 + axis(KEY_SPACE, KEY_CTRL) * 0.5)
	if virtual_input:
		if not virtual_input.poll():
			freeze()
			return
		if virtual_input.phase != VirtualInput.Phase.READY:
			update_hud()
			return
		channels = virtual_input.channels
	if manual or virtual_input:
		channels = sticks.sample(channels)
	if not running and channels == sticks.NEUTRAL:
		return
	running = true
	elapsed += dt
	var model: Dictionary = CRAFT[craft]
	var scale := 0.36 if held.has(KEY_SHIFT) else 1.0
	if manual:
		manual_motion(dt, sticks.NEUTRAL.lerp(channels, scale), model)
	else:
		yaw = wrapf(yaw - channels.z * scale * dt * 2.6, -PI, PI)
		var local := Vector3(channels.x, channels.w * 2 - 1, -channels.y).limit_length() * scale
		local.y *= 0.52
		var desired: Vector3 = local.rotated(Vector3.UP, yaw) * model.speed
		var blend := 1.0 - exp(-dt * model.response)
		body.velocity = body.velocity.lerp(desired, blend)
		camera.rotation.y = yaw
		camera.rotation.x = lerpf(camera.rotation.x, local.z * 0.14, blend)
		camera.rotation.z = lerpf(camera.rotation.z, -local.x * 0.28, blend)
	var before := body.position
	var hit := body.move_and_collide(body.velocity * dt, false, 0.0005)
	if hit:
		var normal := hit.get_normal()
		var impact := body.velocity.dot(normal)
		if impact < -0.5:
			contacts += 1
		if impact < 0:
			body.velocity -= normal * impact * (1.0 + model.bounce)
	if not house and court.crossed(gate, before, body.position, shell.radius):
		gate += 1
		if gate == Court.GATES.size():
			var records := manual_best if manual else best
			if records[craft] == 0.0 or elapsed < records[craft]:
				records[craft] = elapsed
			reset_run()
			return
		court.highlight(gate)
	update_hud()

func status_cue() -> String:
	if paused:
		return "PAUSED   P to resume"
	if virtual_input:
		match virtual_input.phase:
			VirtualInput.Phase.IDLE: return "Center axes + zero lift"
			VirtualInput.Phase.CENTER: return "Center lift"
			VirtualInput.Phase.MOVE: return "Move to start or resume"
	if house:
		return "Free flight"
	if not running:
		return "Fly through mint gates"
	var target: Vector3 = Court.GATES[gate] - body.position
	if (gate < 2 and target.z >= 0) or (gate >= 2 and target.z <= 0):
		return "Loop back to entry"
	var angle := wrapf(atan2(-target.x, -target.z) - yaw, -PI, PI)
	var cue := "LEFT" if angle > 0.35 else ("RIGHT" if angle < -0.35 else "AHEAD")
	if target.y > 0.35:
		cue += " + UP"
	elif target.y < -0.35:
		cue += " + DOWN"
	return cue

func update_hud():
	var mode := "Virtual manual FPV" if manual else "Virtual assist"
	if house:
		hud.text = "HEARTH  /  %s     %d mm     %s     %s     %.2fs     Bumps %d" % [
			indoor.pad_name, CRAFT[craft].size, mode, status_cue(), elapsed, contacts]
		return
	var time: float = manual_best[craft] if manual else best[craft]
	var record := "%.2fs" % time if time else "—"
	hud.text = "WHOOP  /  %d mm   ·   %s      %02d / %02d   %s      %.2fs     Best %s     Bumps %d" % [
		CRAFT[craft].size, mode, gate + 1, Court.GATES.size(), status_cue(), elapsed, record, contacts]
