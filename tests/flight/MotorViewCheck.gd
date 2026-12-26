extends SceneTree

## Arithmetic and draft isolation only. No native host or controller required.
const Motors := preload("res://aircraft/MotorView.gd")
const NORMAL := {"active": true, "props_out": false}
const REVERSED := {"active": true, "props_out": true}
const SLOTS := ["all", "m1", "m2", "m3", "m4"]
var checked := 0
var failures := 0


class Recorder extends RefCounted:
	const WHITE := Color.WHITE
	const MUTED := Color.GRAY
	const AMBER := Color.ORANGE
	const LIME := Color.BEIGE
	const INK := Color.BLACK
	const MONO := "mono"
	const BOLD := "bold"
	const BODY := "body"
	var targets := {}
	var labels := []
	var spins := []
	var fills := []

	func hit(x, y, w, h, id):
		targets[id] = Rect2(x, y, w, h)
		return id == "t/motor/m2"
	func button(x, y, w, h, id, text, _active = false, disabled = false):
		labels.append(text)
		if not disabled:
			hit(x, y, w, h, id)
	func stepper(x, y, w, id, text):
		labels.append(text)
		hit(x, y - 21, 42, 42, id + "-")
		hit(x + w - 42, y - 21, 42, 42, id + "+")
	func marker(_x, _y, text, _color = LIME):
		labels.append(text)
	func label(text, _x, _y, _size, _color, _font, _align = 0, _limit = 0):
		labels.append(text)
	func tile(_x, _y, w, _h, tone):
		if tone == Motors.SAMPLE:
			fills.append(w)
	func draw_arc(_center, _radius, start, end, _n, _tone, _width, _aa):
		spins.append(end > start)
	func line(_x, _y, _xx, _yy, _tone = WHITE, _width = 1): pass
	func surface(_r, _color, _radius): pass
	func draw_line(_p, _q, _c, _w, _aa): pass
	func draw_circle(_p, _r, _c, _fill, _w, _aa): pass
	func draw_colored_polygon(_pts, _color): pass


func expect(ok: bool, reason: String) -> void:
	checked += 1
	if not ok:
		failures += 1
		if failures <= 10:
			print("MOTOR_VIEW_FAIL ", reason)


func drafts() -> void:
	var v := Motors.new()
	for raw in [null, true, "75", [], {}, NAN, INF, -INF, 50.5]:
		v.snapshot(NORMAL, {"motor_limit": raw})
		expect(v.limit == 100 and not v.dirty, "invalid limit")
	for raw in [0, 49, 50, 73.0, 99, 100, 185]:
		v.snapshot(NORMAL, {"motor_limit": raw})
		var expected := int(raw) if raw >= 50 and raw <= 100 else 100
		expect(v.limit == expected and v.matches(NORMAL) and not v.dirty and v.script().is_empty(), "saved limit bounds")
	for invalid in [{}, {"active": false, "props_out": true}, {"active": true},
			{"active": 1, "props_out": true}, {"active": true, "props_out": 0}]:
		v.snapshot(invalid, {})
		expect(not v.press("props-out") and not v.press("limit-"), "offline edit refused")
		expect(not v.dirty and v.script().is_empty() and not v.matches(invalid), "offline readback")
	var aircraft := {"motor_limit": 75}
	var fc := NORMAL.duplicate()
	v.snapshot(fc, aircraft)
	for unknown in ["", "limit", "limit-1", "limit101", "m0", "m5", "arm", "protocol",
			"props-out\nresource MOTOR 1 B00", "t/motor/props-in"]:
		expect(not v.press(unknown) and not v.dirty and v.script().is_empty(), "strict action IDs")
	expect(v.press("props-out") and v.dirty and not v.matches(NORMAL), "pending reverse")
	expect(v.matches(REVERSED) and v.script() == "set yaw_motors_reversed = ON", "props out command")
	v.press("limit-")
	v.press("half")
	v.press("m2")
	expect(v.limit == 74 and v.output(1) == 37 and v.dirty, "mixed draft")
	v.close()
	expect(v.command == 0 and v.selected == -1 and v.dirty and v.limit == 74, "close clears preview only")
	v.press("props-in")
	expect(v.dirty and v.script() == "" and v.matches(NORMAL), "cap stays out of CLI")
	v.press("limit+")
	expect(not v.dirty, "manually revert both")
	v.snapshot(REVERSED, {})
	expect(v.limit == 100 and not v.dirty and v.matches(REVERSED), "stock default")
	v.press("props-in")
	expect(v.script() == "set yaw_motors_reversed = OFF" and not v.matches(REVERSED), "props in command")
	expect(not v.matches({"active": false, "props_out": false}), "offline mismatch")
	v.press("full")
	v.press("m4")
	v.snapshot(fc, aircraft)
	expect(v.selected == -1 and v.command == 0 and v.limit == 75 and not v.dirty, "new snapshot resets sample")
	expect(fc == NORMAL and aircraft == {"motor_limit": 75}, "source objects untouched")
	for cap in [100, 90, 75, 50]:
		expect(v.press("limit" + str(cap)) and v.limit == cap, "cap shortcuts")
	v.press("limit-")
	v.press("command-")
	expect(v.limit == 50 and v.command == 0, "lower limits")
	v.press("limit100")
	v.press("full")
	v.press("limit+")
	v.press("command+")
	expect(v.limit == 100 and v.command == 100, "upper limits")


func arithmetic() -> void:
	var v := Motors.new()
	for fc in [NORMAL, REVERSED]:
		v.snapshot(fc, {"motor_limit": 80})
		v.press("limit50")
		for cap in range(50, 101):
			if cap > 50:
				v.press("limit+")
			v.press("zero")
			for sample in range(0, 101, 5):
				if sample > 0:
					v.press("command+")
				for selected in range(-1, 4):
					v.press(SLOTS[selected + 1])
					expect(v.dirty == (cap != 80) and v.matches(fc) and v.script().is_empty(), "preview isolated")
					for i in 4:
						var hundredths := cap * sample if selected in [-1, i] else 0
						expect(roundi(v.output(i) * 100) == hundredths, "per-channel scaling")
		expect(v.output(-1) == 0.0 and v.output(4) == 0.0, "no extra channels")


func layout() -> void:
	var v := Motors.new()
	for width in [1019.0, 1519.0]:
		for fc in [NORMAL, REVERSED, {}]:
			v.snapshot(fc, {"motor_limit": 75})
			v.press("half")
			v.press("m2")
			var d := Recorder.new()
			v.draw(d, 514, 265, width)
			var area := Rect2(514, 265, width, 490)
			expect(d.targets.size() == (10 if fc.is_empty() else 18), "control count")
			for id in d.targets:
				var rect: Rect2 = d.targets[id]
				expect(id.begins_with("t/motor/") and area.encloses(rect), "scoped hit region")
				for other in d.targets:
					if id < other:
						expect(not rect.intersects(d.targets[other]), "separate controls")
			var rr: Vector2 = d.targets["t/motor/m1"].get_center()
			var fr: Vector2 = d.targets["t/motor/m2"].get_center()
			var rl: Vector2 = d.targets["t/motor/m3"].get_center()
			var fl: Vector2 = d.targets["t/motor/m4"].get_center()
			expect(rr.x == fr.x and rl.x == fl.x and rr.x > rl.x, "M1 M2 on right")
			expect(rr.y == rl.y and fr.y == fl.y and rr.y > fr.y, "M1 M3 at rear")
			var expected := [] if fc.is_empty() else ([false, true, true, false] if fc.props_out else [true, false, false, true])
			expect(d.spins == expected, "above-view spin arrows")
			expect("ARITHMETIC PREVIEW" in d.labels and "M2 ONLY" in d.labels, "preview scope visible")
			expect(d.labels.count("37.50%") == 1 and d.labels.count("0.00%") == 3 and d.fills.size() == 1,
					"preview values and bars agree")
			expect("50% × 75% = 37.50%" in d.labels, "readable command scale")
			expect(not v.dirty, "drawing and preview never change settings")


func _initialize() -> void:
	if DisplayServer.get_name() != "headless":
		print("MOTOR_VIEW_FAIL Use an isolated headless project.")
		quit(8)
		return
	drafts()
	arithmetic()
	layout()
	print("MOTOR_VIEW ", "PASS " if failures == 0 else "FAIL ", checked, " checks, ", failures, " failed")
	quit(int(failures > 0))
