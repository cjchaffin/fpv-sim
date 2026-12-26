extends SceneTree

## Standalone, synthetic workbench tests. See docs/Aircraft-Matching.md.
const View := preload("res://MatchView.gd")
const Match := preload("res://aircraft/Match.gd")
const Parts := preload("res://catalog/Catalog.gd")
const INPUT := {"grams": 730, "milliohm": 31, "charge": 65}
const SIZES := [Vector2(1600, 900), Vector2(2100, 900), Vector2(1600, 1000), Vector2(1600, 1200)]
var checks := 0
var failures := 0


class Recorder extends RefCounted:
	const WHITE := Color.WHITE
	const AMBER := Color.ORANGE
	const MUTED := Color.GRAY
	const LIME := Color.BEIGE
	const BODY := "body"
	const MONO := "mono"
	var BOLD := ThemeDB.fallback_font
	var w: float
	var h: float
	var sim := {"saves": {"allow_write": true}}
	var targets := {}
	var enabled := {}
	var labels := []
	var surfaces := []

	func title(kicker, text):
		labels.append(kicker)
		labels.append(text)
	func surface(rect, _color, _radius):
		surfaces.append(rect)
	func hit(x, y, width, height, id):
		targets[id] = Rect2(x, y, width, height)
		enabled[id] = true
		return false
	func button(x, y, width, height, id, text, _primary = false, disabled = false):
		hit(x, y, width, height, id)
		enabled[id] = not disabled
		labels.append(text)
	func label(text, _x, _y, _px, _color, _font, _align = 0, _width = 0):
		labels.append(text)
	func marker(_x, _y, text, _color = LIME):
		labels.append(text)
	func line(_x, _y, _ex, _ey): pass
	func tile(_x, _y, _w, _h, _tone): pass


func expect(ok: bool, reason: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		if failures <= 10:
			print("MATCH_VIEW_FAIL ", reason)


func fields() -> void:
	var v := View.new()
	expect(not v.press("grams+"), "closed draft")
	for slot in Parts.slots():
		for part in Parts.options(slot):
			var aircraft := {"name": "Isolated", "parts": Parts.change({}, slot, part.id)}
			var before := aircraft.duplicate(true)
			var stock := Parts.spec(aircraft.parts)
			v.snapshot(aircraft)
			expect(v.catalog_spec == stock and v.current_spec == stock and v.draft_spec == stock, "stock " + part.id)
			expect(not v.dirty and v.match_data.is_empty(), "no invented data")
			for i in 3:
				var field: String = View.FIELDS[i]
				var sign_key := "-" if i == 2 else "+"
				var old := View.amount(stock, i)
				expect(v.press(field + sign_key) and v.dirty, "edit " + field)
				expect(v.match_data.size() == 1 and typeof(v.match_data[field]) == TYPE_INT, "whole input")
				var expected := ceili(old) - 1 if i == 2 else floori(old) + 1
				expect(v.match_data[field] == expected, "next whole value")
				expect(v.draft_spec == Match.spec({"parts": aircraft.parts, "match_data": v.match_data}), "fresh spec")
				expect(v.current_spec == stock and v.catalog_spec == stock, "stable comparison")
				expect(v.press("reset-" + field) and not v.dirty and v.draft_spec == stock, "restore exact catalog")
			expect(aircraft == before, "source unchanged")
	v.snapshot({"parts": {"battery": "p1550"}})
	v.press("grams-fast+")
	expect(v.match_data == {"grams": 760} and v.draft_spec.resistance_ohm == 0.0195, "keep fractional default")
	v.press("milliohm-")
	expect(v.match_data.milliohm == 19, "first downward step")
	v.press("reset-milliohm")
	v.press("milliohm+")
	expect(v.match_data.milliohm == 20, "first upward step")
	v.press("reset-all")
	for id in ["save", "cancel", "back", "grams", "grams++", "fast+", "reset", "reset-nope", "match/charge-"]:
		expect(not v.press(id) and not v.dirty, "navigation and unknown IDs left to host")
	v.press("charge+")
	expect(not v.dirty and v.match_data == {}, "unchanged full pack")
	v.snapshot({"match_data": {"grams": -4, "charge": 75, "milliohm": "24"}})
	expect(v.match_data == {"charge": 75} and not v.dirty, "partial profile recovery")
	v.press("grams+")
	v.press("grams-")
	expect(v.dirty and v.match_data == {"grams": 670, "charge": 75}, "explicit catalog weight is pilot input")
	v.press("reset-grams")
	expect(not v.dirty and v.match_data == {"charge": 75}, "restore weight provenance")


func limits() -> void:
	var v := View.new()
	for i in 3:
		var field: String = View.FIELDS[i]
		var bounds: Array = Match.LIMITS[field]
		var input := INPUT.duplicate()
		input[field] = bounds[0]
		var source := {"match_data": input, "parts": Parts.defaults()}
		var unchanged := source.duplicate(true)
		v.snapshot(source)
		v.press(field + "-fast-")
		expect(not v.dirty and v.match_data == input, "lower bound")
		for n in range(bounds[0] + 1, bounds[1] + 1):
			v.press(field + "+")
			expect(v.match_data[field] == n and View.amount(v.draft_spec, i) == n, "range " + field)
		v.press(field + "-fast+")
		expect(v.match_data[field] == bounds[1], "upper bound")
		v.press(field + "-fast-")
		expect(v.match_data[field] == bounds[1] - View.STEPS[i], "coarse control")
		v.press("reset-" + field)
		var retained := input.duplicate()
		retained.erase(field)
		expect(v.dirty and v.match_data == retained, "one field reset")
		v.press("reset-all")
		expect(v.match_data.is_empty() and v.dirty and v.draft_spec == v.catalog_spec, "reset saved inputs")
		expect(source == unchanged and v.current_spec == Match.spec(source), "original still present")
		v.snapshot(source)
		expect(v.match_data == input and not v.dirty, "cancel by reopening")
		source.match_data.clear()
		source.parts.clear()
		expect(v.match_data == unchanged.match_data and v.current_spec == Match.spec(unchanged), "no source aliases")
	v.snapshot({"match_data": {"grams": "600", "charge": 65.0, "milliohm": 18.25, "pin": "unused"}})
	expect(v.match_data == {"charge": 65} and not v.dirty, "match normalization")
	v.press("charge+")
	v.press("charge-")
	expect(not v.dirty, "return to saved value")
	v.snapshot({})
	expect(not v.dirty and v.match_data.is_empty() and v.selected == 0, "another aircraft")


func stroke(v, code: Key, shift := false) -> bool:
	var event := InputEventKey.new()
	event.keycode = code
	event.pressed = true
	event.shift_pressed = shift
	return v.key(event)


func keyboard() -> void:
	var v := View.new()
	v.snapshot({"match_data": INPUT})
	expect(stroke(v, KEY_UP) and v.selected == 2, "wrap to charge")
	expect(stroke(v, KEY_LEFT, true) and v.match_data.charge == 55, "charge coarse")
	expect(stroke(v, KEY_DOWN) and v.selected == 0, "wrap to grams")
	expect(stroke(v, KEY_RIGHT, true) and v.match_data.grams == 780, "grams coarse")
	expect(stroke(v, KEY_LEFT) and v.match_data.grams == 779, "grams fine")
	expect(v.press("select-milliohm") and v.selected == 1, "click focus")
	expect(stroke(v, KEY_RIGHT, true) and v.match_data.milliohm == 36, "resistance coarse")
	expect(stroke(v, KEY_BACKSPACE) and v.match_data == {"grams": 779, "charge": 55}, "reset current field")
	for code in [KEY_ENTER, KEY_KP_ENTER, KEY_ESCAPE, KEY_F11]:
		expect(not stroke(v, code), "host key")
	var event := InputEventKey.new()
	event.keycode = KEY_RIGHT
	expect(not v.key(event) and not v.key(InputEventMouseButton.new()), "no edits on release or mouse")
	event.pressed = true
	for flag in ["echo", "alt_pressed", "ctrl_pressed", "meta_pressed"]:
		event.set(flag, true)
		expect(not v.key(event), "ignore " + flag)
		event.set(flag, false)
	expect(v.match_data == {"grams": 779, "charge": 55}, "unhandled keys cannot edit")


func layout() -> void:
	var v := View.new()
	var unit := "👩‍🔧"
	var full_name := unit.repeat(23)
	v.snapshot({"name": full_name})
	var font := ThemeDB.fallback_font
	var short := v._fit_name(font)
	expect(font.get_string_size(short, HORIZONTAL_ALIGNMENT_LEFT, -1, 18).x <= 338, "name fits beside notification")
	expect(short.trim_suffix("…").replace(unit, "").is_empty() and v.aircraft_name == full_name, "preserve graphemes")
	v.snapshot({"name": "K5"})
	expect(v._fit_name(font) == "K5", "new name on aircraft change")
	for size in SIZES:
		for mode in ["stock", "draft", "reset", "read-only"]:
			var d := Recorder.new()
			d.w = size.x
			d.h = size.y
			d.sim.saves.allow_write = mode != "read-only"
			var source := {"name": "⚙".repeat(23), "parts": {}, "match_data": INPUT if mode == "reset" else {}}
			var before := source.duplicate(true)
			v.snapshot(source)
			if mode in ["draft", "read-only"]:
				v.press("grams-fast+")
				v.press("milliohm+")
				v.press("charge-fast-")
			elif mode == "reset":
				v.press("reset-all")
			var data := v.match_data.duplicate()
			v.draw(d)
			expect(data == v.match_data and before == source, "read-only draw")
			expect(d.targets.size() == 21, "all action rectangles")
			expect(d.enabled["match/cancel"], "cancel always available")
			expect(d.enabled["match/save"] == (mode in ["draft", "reset"]), "write guard")
			expect(d.enabled["match/reset-all"] == not data.is_empty(), "catalog state")
			expect(d.labels.count("PILOT INPUT") == (0 if mode == "stock" else 3), "input labels")
			expect(d.labels.has("CATALOG") and d.labels.has("CURRENT") and d.labels.has("DRAFT"), "three columns")
			if mode == "draft":
				expect("720 g" in d.labels and "25 mΩ" in d.labels and "90%" in d.labels, "display units")
				expect("1170 mAh" in d.labels and "0.50 V at 20 A" in d.labels, "illustrative results")
			if mode == "read-only":
				expect("READ ONLY" in d.labels, "read-only notice")
			var body := Rect2(0, 222, size.x, size.y - 222)
			for tile in d.surfaces:
				expect(body.encloses(tile), "card visible")
			for id in d.targets:
				var target: Rect2 = d.targets[id]
				expect(body.encloses(target) and id.begins_with("match/"), "visible action")
				for other in d.targets:
					if id < other:
						expect(not target.intersects(d.targets[other]), "distinct targets")


func _initialize() -> void:
	if DisplayServer.get_name() != "headless":
		print("MATCH_VIEW_FAIL Use an isolated headless project.")
		quit(8)
		return
	fields()
	limits()
	keyboard()
	layout()
	print("MATCH_VIEW ", "PASS " if failures == 0 else "FAIL ", checks, " checks, ", failures, " failed")
	quit(int(failures > 0))
