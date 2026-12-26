extends RefCounted

## Virtual Betaflight settings draft and an arithmetic-only preview.
## This view has no simulator, arming, controller or hardware handle.

const PREFIX := "t/motor/"
const CORNERS := ["Rear right", "Front right", "Rear left", "Front left"]
const CAPS := [50, 75, 90, 100]
const CHANNELS := ["m1", "m2", "m3", "m4"]
const SAMPLE := Color("81dfd6")

var limit := 100:
	set(value): limit = clampi(value, 50, 100)
var props_out := false
var command := 0:
	set(value): command = clampi(value, 0, 100)
var selected := -1 # All motors, or one zero-based mixer slot.
var _saved_limit := 100
var _saved_out := false
var _available := false
var dirty: bool:
	get: return _available and (limit != _saved_limit or props_out != _saved_out)


static func _readable(fc: Dictionary) -> bool:
	return typeof(fc.get("active")) == TYPE_BOOL and fc.active and typeof(fc.get("props_out")) == TYPE_BOOL


func snapshot(fc: Dictionary, aircraft: Dictionary) -> void:
	_available = _readable(fc)
	props_out = _available and fc.props_out
	_saved_out = props_out
	var raw = aircraft.get("motor_limit", 100)
	limit = 100
	# Mirror Profiles.motor_limit on read. The setter clamps only live edits.
	if typeof(raw) in [TYPE_INT, TYPE_FLOAT] and is_finite(raw) and raw >= 50 and raw <= 100 and raw == int(raw):
		limit = int(raw)
	_saved_limit = limit
	close()


func close() -> void:
	command = 0
	selected = -1


func script() -> String:
	# The host owns the per-aircraft scale. Only the rotation setting is CLI.
	if not _available or props_out == _saved_out:
		return ""
	return "set yaw_motors_reversed = " + ("ON" if props_out else "OFF")


func matches(fc: Dictionary) -> bool:
	return _available and _readable(fc) and fc.props_out == props_out


func press(id: String) -> bool:
	match id:
		"all": selected = -1
		"m1", "m2", "m3", "m4": selected = CHANNELS.find(id)
		"command-": command -= 5
		"command+": command += 5
		"zero": command = 0
		"half": command = 50
		"full": command = 100
		_:
			if not _available:
				return false
			match id:
				"props-in": props_out = false
				"props-out": props_out = true
				"limit-": limit -= 1
				"limit+": limit += 1
				"limit50", "limit75", "limit90", "limit100": limit = id.substr(5).to_int()
				_: return false
	return true


func output(index: int) -> float:
	if index < 0 or index >= 4 or (selected != -1 and selected != index):
		return 0.0
	return command * limit / 100.0


static func station(i: int) -> Vector2:
	# Model::motorLocation uses +X to the right and +Z toward the tail.
	return Vector2(1 if i < 2 else -1, 1 if i % 2 == 0 else -1)


func clockwise(i: int) -> bool:
	return (i == 0 or i == 3) != props_out


func _ring(d, p: Vector2, cw: bool, tone: Color) -> void:
	var spin := 1.0 if cw else -1.0
	var start := -PI / 2.0
	var end := start + spin * TAU * 0.87
	d.draw_arc(p, 40.0, start, end, 50, tone, 2.2, true)
	var head := p + Vector2.from_angle(end) * 40.0
	var tangent := Vector2.from_angle(end + spin * PI / 2.0)
	var edge := tangent.orthogonal() * 5.0
	d.draw_colored_polygon(PackedVector2Array([head + tangent * 7, head - tangent * 5 + edge,
			head - tangent * 5 - edge]), tone)


func _diagram(d, x: float, y: float, width: float) -> void:
	d.marker(x, y + 26, "QUAD X   /   TOP VIEW")
	d.button(x + width - 113, y, 113, 42, PREFIX + "all", "All four", selected == -1)
	var center := Vector2(x + width * 0.5, y + 177)
	d.surface(Rect2(x, y + 55, width, 245), Color("16171cba"), 19)
	d.label("NOSE", center.x, y + 93, 15, d.AMBER, d.MONO, 1)
	for i in 4:
		var slot := station(i)
		var p := center + slot * Vector2(74, 61)
		var id: String = PREFIX + CHANNELS[i]
		var active := selected == -1 or selected == i
		var hover: bool = d.hit(p.x - 43, p.y - 43, 86, 86, id)
		var tone: Color = d.AMBER if slot.y < 0.0 else d.MUTED
		if not active:
			tone = Color(tone, 0.57)
		d.draw_line(center, p.move_toward(center, 42), Color(tone, 0.5 if active else 0.18), 9.0, true)
		d.draw_circle(p, 32.0, d.LIME if selected == i else Color("ffffff32" if hover else "ffffff13"), true, -1.0, true)
		if hover:
			d.draw_circle(p, 34.0, d.WHITE, false, 1.6, true)
		d.label("M%d" % (i + 1), p.x, p.y + 8, 24, d.INK if selected == i else d.WHITE, d.BOLD, 1)
		if _available:
			_ring(d, p, clockwise(i), tone)
			d.label("CW" if clockwise(i) else "CCW", p.x + slot.x * 76, p.y + 6, 16, tone, d.MONO, 1)
	d.draw_colored_polygon(PackedVector2Array([center + Vector2(0, -26), center + Vector2(16, 16),
			center + Vector2(0, 9), center + Vector2(-16, 16)]), d.AMBER)
	d.label("Spin direction", x, y + 339, 22, d.WHITE, d.BOLD)
	var source := "DRAFT" if props_out != _saved_out else "BETAFLIGHT"
	d.label(source if _available else "UNAVAILABLE", x + width, y + 338, 15, d.MUTED, d.MONO, 2)
	var half := (width - 10) * 0.5
	d.button(x, y + 356, half, 45, PREFIX + "props-in", "Props in", _available and not props_out, not _available)
	d.button(x + half + 10, y + 356, half, 45, PREFIX + "props-out", "Props out", props_out, not _available)
	d.label("Select a motor to preview one channel.", x, y + 436, 18, d.MUTED, d.BODY, 0, width)
	d.label("ESC protocol and hardware controls unavailable.", x, y + 471, 18, d.MUTED, d.BODY, 0, width)


func _bar(d, x: float, y: float, width: float, i: int) -> void:
	var amount := output(i)
	var active := selected == -1 or selected == i
	var tone: Color = d.WHITE if active else Color(d.MUTED, 0.57)
	var bar := width - 249.0
	d.label("M%d" % (i + 1), x, y + 6, 17, SAMPLE if active else tone, d.MONO)
	d.label(CORNERS[i], x + 41, y + 6, 18, tone, d.BOLD)
	d.tile(x + 151, y - 5, bar, 10, Color("ffffff25"))
	if amount > 0.0:
		d.tile(x + 151, y - 5, bar * amount * 0.01, 10, SAMPLE)
	var tick := x + 151 + bar * limit * 0.01
	d.line(tick, y - 10, tick, y + 10, d.AMBER, 2)
	d.label("%.2f%%" % amount, x + width, y + 6, 17, tone, d.MONO, 2)


func draw(d, x: float, y: float, wide: float) -> void:
	var left := clampf(wide * 0.39, 390, 515)
	_diagram(d, x, y, left)
	var right := x + left + 35
	var width := wide - left - 35
	d.marker(right, y + 26, "MOTOR OUTPUT CAP")
	if _available:
		d.stepper(right + width - 190, y + 21, 190, PREFIX + "limit", "%d %%" % limit)
	else:
		d.label("%d %%" % limit, right + width, y + 26, 21, d.MUTED, d.MONO, 2)
	var cell := (width - 30) / 4.0
	for i in CAPS.size():
		var cap: int = CAPS[i]
		d.button(right + (cell + 10) * i, y + 55, cell, 42, PREFIX + "limit" + str(cap),
				"%d %%" % cap, limit == cap, not _available)
	d.label("Saved per aircraft. Scales each virtual Betaflight output.",
			right, y + 124, 18, d.MUTED, d.BODY, 0, width)
	d.line(right, y + 145, right + width, y + 145)
	d.marker(right, y + 184, "ARITHMETIC PREVIEW", SAMPLE)
	d.label("Command", right + width - 208, y + 184, 18, d.MUTED, d.BODY, 2)
	d.stepper(right + width - 190, y + 178, 190, PREFIX + "command", "%d %%" % command)
	cell = (width - 20) / 3.0
	for i in 3:
		d.button(right + (cell + 10) * i, y + 211, cell, 42, PREFIX + ["zero", "half", "full"][i],
				["Zero   0%", "Half   50%", "Full   100%"][i], command == i * 50)
	d.label("ALL FOUR" if selected == -1 else "M%d ONLY" % (selected + 1), right, y + 283, 15, SAMPLE, d.MONO)
	d.label("CAP   %d%%" % limit, right + width - 97, y + 283, 15, d.AMBER, d.MONO, 2)
	d.label("OUTPUT", right + width, y + 283, 15, d.MUTED, d.MONO, 2)
	for i in 4:
		_bar(d, right, y + 309 + 38 * i, width, i)
	d.label("No arming or motor commands.", right, y + 471, 18, d.MUTED, d.BODY, 0, width - 245)
	var formula := "%d%% × %d%% = %.2f%%" % [command, limit, output(maxi(0, selected))]
	d.label(formula, right + width, y + 471, 17, SAMPLE, d.MONO, 2, 230)
