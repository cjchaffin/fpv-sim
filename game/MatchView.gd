extends RefCounted

## Local draft for one aircraft. Main owns navigation, saving and rollback.
const Match := preload("res://aircraft/Match.gd")
const FIELDS := ["grams", "milliohm", "charge"]
const TITLES := ["All-up weight", "Pack resistance", "Starting charge"]
const UNITS := [" g", " mΩ", "%"]
const STEPS := [50, 5, 10]
const HINTS := ["250–1800 g   /   Include the battery", "3–100 mΩ   /   Whole pack with leads", "10–100%   /   Repeats on reset"]
const MINT := Color("81dfd6")

var aircraft_name := ""
var catalog_spec := {}
var current_spec := {}
var draft_spec := {}
var match_data := {}
var selected := 0
var _saved := {}
var _caption := ""
var dirty: bool:
	get: return match_data != _saved


func snapshot(aircraft: Dictionary) -> void:
	aircraft_name = aircraft.get("name", "") if typeof(aircraft.get("name")) == TYPE_STRING else ""
	if aircraft_name.is_empty():
		aircraft_name = "Selected aircraft"
	_caption = ""
	_saved = Match.normalize(aircraft.get("match_data"))
	match_data = _saved.duplicate()
	catalog_spec = Match.spec({"parts": aircraft.get("parts")})
	current_spec = Match.spec(aircraft)
	selected = 0
	_refresh()


func _fit_name(font: Font) -> String:
	# Leave the center free for save errors. Trim a long display name only
	# at a grapheme boundary, including when it contains joined emoji.
	if _caption.is_empty():
		var stops := TextServerManager.get_primary_interface().string_get_character_breaks(aircraft_name)
		_caption = aircraft_name
		for i in range(stops.size() - 2, -2, -1):
			if font.get_string_size(_caption, HORIZONTAL_ALIGNMENT_LEFT, -1, 18).x <= 338:
				break
			_caption = aircraft_name.left(stops[i]) + "…" if i >= 0 else "…"
	return _caption


func _refresh() -> void:
	draft_spec = Match.spec({"parts": catalog_spec.selection, "match_data": match_data})


static func amount(spec: Dictionary, i: int) -> float:
	# Strip floating point noise while retaining fractional catalog values.
	match i:
		0: return snappedf(spec.grams, 0.001)
		1: return snappedf(spec.resistance_ohm * 1000.0, 0.001)
		_: return roundf(spec.get("soc", 1.0) * 100.0)


static func _number(value: float) -> String:
	return str(roundi(value)) if is_equal_approx(value, roundf(value)) else "%.1f" % value


func _adjust(i: int, delta: int) -> void:
	selected = i
	var field: String = FIELDS[i]
	var bounds: Array = Match.LIMITS[field]
	var old := amount(draft_spec, i)
	# From a fractional catalog value, move to the next whole value in the
	# requested direction first. An unrelated control never rounds it.
	var start := floori(old) if delta > 0 else ceili(old)
	var next := clampi(start + delta, bounds[0], bounds[1])
	if next != old:
		match_data[field] = next
		_refresh()


func press(id: String) -> bool:
	if draft_spec.is_empty():
		return false
	if id == "reset-all":
		match_data.clear()
		_refresh()
		return true
	for i in FIELDS.size():
		var field: String = FIELDS[i]
		if id == "select-" + field:
			selected = i
			return true
		if id == "reset-" + field:
			selected = i
			match_data.erase(field)
			_refresh()
			return true
		for sign_key in ["-", "+"]:
			var sign_value := 1 if sign_key == "+" else -1
			if id == field + sign_key:
				_adjust(i, sign_value)
				return true
			if id == field + "-fast" + sign_key:
				_adjust(i, sign_value * STEPS[i])
				return true
	return false


func key(event: InputEvent) -> bool:
	if not event is InputEventKey or not event.pressed or event.echo or draft_spec.is_empty():
		return false
	if event.ctrl_pressed or event.alt_pressed or event.meta_pressed:
		return false
	match event.keycode:
		KEY_UP, KEY_DOWN:
			selected = posmod(selected + (1 if event.keycode == KEY_DOWN else -1), FIELDS.size())
		KEY_LEFT, KEY_RIGHT:
			var step: int = STEPS[selected] if event.shift_pressed else 1
			_adjust(selected, step if event.keycode == KEY_RIGHT else -step)
		KEY_BACKSPACE:
			return press("reset-" + FIELDS[selected])
		_:
			return false
	return true


func _value(d, x: float, y: float, i: int, spec: Dictionary, data: Dictionary, changed := false) -> void:
	var custom := data.has(FIELDS[i])
	var source := "PILOT INPUT" if custom else ("FULL PACK" if i == 2 else "ESTIMATE")
	var text: String = _number(amount(spec, i)) + UNITS[i]
	d.label(text, x, y + 1, 32, d.AMBER if changed else d.WHITE, d.BOLD, 1, 155)
	d.label(source, x, y + 28, 14, MINT if custom else d.MUTED, d.MONO, 1, 155)


func _row(d, i: int, y: float, height: float, area: float, control: float) -> void:
	var field: String = FIELDS[i]
	var focus := i == selected
	var hot: bool = d.hit(66, y, control - 82, height, "match/select-" + field)
	if focus or hot:
		d.surface(Rect2(66, y + 3, area, height - 6), Color("fff2df16" if focus else "fff2df0c"), 18)
	var cy := y + height * 0.5
	if focus:
		d.tile(68, cy - 23, 4, 46, d.AMBER)
	d.label(TITLES[i], 90, cy + 1, 27, d.WHITE, d.BOLD)
	d.label(HINTS[i], 90, cy + 28, 17, d.MUTED, d.BODY, 0, (control - 66) * 0.31 - 28)
	var span := control - 66
	_value(d, 66 + span * 0.413, cy, i, catalog_spec, {})
	_value(d, 66 + span * 0.634, cy, i, current_spec, _saved)
	_value(d, 66 + span * 0.851, cy, i, draft_spec, match_data, match_data.get(field) != _saved.get(field))
	var value := amount(draft_spec, i)
	var bounds: Array = Match.LIMITS[field]
	for j in 4:
		var positive := j >= 2
		var large := j == 0 or j == 3
		var action := "match/" + field + ("-fast" if large else "") + ("+" if positive else "-")
		var text := ("+" if positive else "−") + str(STEPS[i] if large else 1)
		var blocked: bool = value >= bounds[1] if positive else value <= bounds[0]
		d.button(control + j * 80, cy - 23, 71, 46, action, text, false, blocked)
	d.button(control + 329, cy - 23, 112, 46, "match/reset-" + field, "Reset", false, not match_data.has(field))


func _impact(d, y: float, height: float, width: float) -> void:
	var scale: float = draft_spec.grams / catalog_spec.grams
	var drop: float = draft_spec.resistance_ohm * 20.0
	var available: float = draft_spec.capacity_mah * draft_spec.get("soc", 1.0)
	var titles := ["BODY INERTIA", "RESISTANCE EXAMPLE", "AVAILABLE AT RESET"]
	var values := ["%.3f× catalog" % scale, "%.2f V at 20 A" % drop, _number(available) + " mAh"]
	var notes := [
		"Mass scales body moments. Balance stays fixed.",
		"Current × resistance. Actual sag varies with load.",
		"%d%% of the %d mAh pack at each reset." % [roundi(amount(draft_spec, 2)), roundi(draft_spec.capacity_mah)]
	]
	var cell := width / 3.0
	d.surface(Rect2(66, y, width, height), Color("19171a94"), 20)
	for i in 3:
		var x := 66 + cell * i
		if i > 0:
			d.line(x, y + 22, x, y + height - 22)
		d.marker(x + 26, y + height * 0.25, titles[i], MINT)
		d.label(values[i], x + 26, y + height * 0.56, 32, d.WHITE, d.BOLD, 0, cell - 52)
		d.label(notes[i], x + 26, y + height * 0.82, 18, d.MUTED, d.BODY, 0, cell - 52)


func draw(d) -> void:
	if draft_spec.is_empty():
		return
	var writable: bool = d.sim.saves.allow_write
	var width: float = d.w - 132
	var edge: float = d.w - 66
	var control := edge - 456
	var span := control - 66
	var row_height := clampf(102.0 + (d.h - 900.0) * 0.21, 102.0, 172.0)
	d.title("WORKBENCH    /    FIVE-INCH", "MATCH AIRCRAFT")
	d.label("SELECTED AIRCRAFT", edge, 145, 15, d.MUTED, d.MONO, 2)
	d.label(_fit_name(d.BOLD), edge, 189, 31, d.WHITE, d.BOLD, 2, 338)
	d.label("FLIGHT INPUT", 90, 263, 15, d.MUTED, d.MONO)
	for i in 3:
		var col: float = 66 + span * [0.413, 0.634, 0.851][i]
		d.label(["CATALOG", "CURRENT", "DRAFT"][i], col, 263, 15, d.AMBER if i == 2 and dirty else d.MUTED, d.MONO, 1)
	d.label("ADJUST DRAFT", control + 155, 263, 15, d.MUTED, d.MONO, 1)
	d.label("DEFAULT", control + 385, 263, 15, d.MUTED, d.MONO, 1)
	for i in 3:
		var y := 282.0 + row_height * i
		d.line(66, y, edge, y)
		_row(d, i, y, row_height, width, control)
	var impact_y := 302.0 + row_height * 3
	_impact(d, impact_y, d.h - 149 - impact_y, width)
	var footer: float = d.h - 107
	var status := "UNSAVED DRAFT" if dirty else "COMPARE ONE CHANGE"
	d.marker(66, footer + 14, status if writable else "READ ONLY", d.AMBER if dirty or not writable else d.LIME)
	var hint := "Keep the same pad, tune and wind. Duplicate first to keep a baseline."
	if not writable:
		hint = "Preview changes here. Your saved aircraft will stay unchanged."
	d.label(hint, 66, footer + 46, 19, d.MUTED, d.BODY, 0, width - 620)
	d.button(edge - 570, footer, 169, 54, "match/reset-all", "Reset all", false, match_data.is_empty())
	d.button(edge - 380, footer, 158, 54, "match/cancel", "Cancel", false)
	d.button(edge - 208, footer, 208, 54, "match/save", "Save match", true, not dirty or not writable)
	d.label("↑ ↓  Select row     /     ← →  Fine     /     Shift + ← →  Coarse     /     Backspace  Reset row",
			66, d.h - 17, 15, d.MUTED, d.MONO, 0, width)
