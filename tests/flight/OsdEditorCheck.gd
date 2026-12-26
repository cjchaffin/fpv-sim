extends SceneTree
## Synthetic state and project fonts only. See docs/Osd-Editor.md.

const Editor := preload("res://aircraft/OsdEditor.gd")
var checks := 0
var failed := 0


class Picture extends RefCounted:
	var width := 0
	func get_width() -> int: return width


class Deck extends RefCounted:
	const WHITE := Color.WHITE
	const MUTED := Color.GRAY
	const LIME := Color.LIME
	const LINE := Color.DIM_GRAY
	const AMBER := Color.ORANGE
	var BODY := FontFile.new()
	var BOLD := FontFile.new()
	var MONO := FontFile.new()
	var sim := {"tuning": {"texture": Picture.new(), "pack_voltage": 23.71}}
	var targets := {}
	var labels := {}
	var issues := []
	var picture := Rect2()
	var pointer := Vector2(-1, -1)
	var fills := []

	func hit(x, y, w, h, id):
		var target := Rect2(x, y, w, h)
		for key in targets:
			if id == key or target.intersects(targets[key]):
				issues.append("target collision %s / %s" % [id, key])
		targets[id] = target
		return target.has_point(pointer)

	func label(text, x, y, px, _tone, font, align = 0, limit = 0.):
		var width: float = font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
		while limit > 0 and width > limit and px > 13:
			px -= 1
			width = font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
		var box := Rect2(x - width * align * .5, y - px * .74, width, px * .9)
		if limit > 0 and width > limit + 1:
			issues.append("text overflow " + text)
		for key in labels:
			if box.intersects(labels[key]):
				issues.append("text collision %s / %s" % [text, key])
		labels[text] = box

	func marker(x, y, text):
		label(text, x + 17, y, 15, LIME, MONO)

	func button(x, y, w, h, id, text, active = false, disabled = false):
		if not disabled:
			hit(x, y, w, h, id)
		label(text, x + w * .5, y + h * .5 + 7, 21, LIME if active else WHITE, BOLD, 1, w - 20)

	func stepper(x, y, w, id, text):
		hit(x, y - 21, 42, 42, id + "-")
		hit(x + w - 42, y - 21, 42, 42, id + "+")
		label(text, x + w * .5, y + 7, 21, WHITE, BOLD, 1, w - 95)

	func draw_texture_rect(_texture, rect, _fit, _tint): picture = rect
	func line(_x, _y, _ex, _ey, _tone): pass
	func tile(_x, _y, _w, _h, _tone): pass
	func surface(_rect, _tone, _radius): pass
	func draw_rect(rect, _tone, fill = true, _width = 1.):
		if fill:
			fills.append(rect)


func check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failed += 1
		if failed <= 12:
			printerr("OSD FAIL ", message)


func render(d: Deck, editor, width: float) -> void:
	d.labels.clear()
	d.targets.clear()
	d.issues.clear()
	d.fills.clear()
	d.picture = Rect2()
	editor.draw(d, 514, 265, width)
	var bounds := Rect2(513, 264, width + 2, 501)
	for box in d.labels.values() + d.targets.values():
		check(bounds.encloses(box), "control outside panel " + str(box))
	check(d.issues.is_empty(), str(d.issues))


func words(d: Deck) -> void:
	var editor := Editor.new()
	var fc := {"active": true, "port": 0, "hd": 1, "vbat_pos": 2081, "warnings_pos": 2404}
	for patch in [{"active": false}, {"port": 5761}, {"hd": 0}, {"hd": 2}, {"hd": "1"},
			{"vbat_pos": -1}, {"vbat_pos": 65536}, {"warnings_pos": null}, {"warnings_pos": INF},
			{"warnings_pos": 1.1}, {"warnings_pos": true}, {"warnings_pos": "2081"}]:
		editor.snapshot(fc.merged(patch, true), true)
		render(d, editor, 859.)
		check(not editor.available and d.targets.is_empty(), "unsafe snapshot " + str(patch))
		check(not editor.press("volts") and not editor.matches(fc) and editor.script().is_empty(), "closed")
	editor.snapshot(fc, true)
	check(editor.matches(fc) and not editor.dirty, "clean readback")
	check(not editor.matches(fc.merged({"hd": 0}, true)), "wrong video mode")
	for id in ["", "volts+", "x++", "x-\nset p_pitch = 0", "warn+", "layout/vbat"]:
		check(not editor.press(id) and not editor.dirty, "unknown actions ignored")
	check(editor.press("volts") and editor.script() == "set osd_vbat_pos = 33", "hide voltage only")
	check(editor.press("volts") and not editor.dirty, "toggle back")
	check(editor.press("x+") and editor.press("alerts"), "two elements changed")
	check(editor.script() == "set osd_vbat_pos = 2082\nset osd_warnings_pos = 356", "canonical diff")
	check(editor.matches(fc.merged({"vbat_pos": 2082, "warnings_pos": 356}, true)), "applied readback")
	check(editor.press("reset") and editor.script() == "set osd_vbat_pos = 2082", "per-item restore")
	fc.erase("warnings_pos")
	editor.snapshot(fc, true)
	render(d, editor, 1019.)
	check(not d.targets.has("t/layout/alerts") and not editor.press("alerts"), "missing element")
	check(editor.press("y+") and editor.script() == "set osd_vbat_pos = 2113", "legacy voltage")
	check(Editor.script_for(fc, false).is_empty(), "no cross-canvas restore")
	check(Editor.script_for({"vbat_pos": 2081}, true).is_empty(), "untagged restore")
	check(Editor.script_for({"hd": true, "vbat_pos": "2081\nexit"}, true).is_empty(), "invalid restore")
	check(Editor.position(3301) == Vector2i(37, 7), "extra HD column bit")


func imported(d: Deck, hd: bool) -> void:
	var editor := Editor.new()
	var size := Editor.canvas(hd)
	for xy in [Vector2i(1, 2), Vector2i(size.x - 6, 0), size - Vector2i.ONE]:
		for flags in range(0, 65536, 2048):
			var word: int = flags | (xy.y << 5) | (xy.x & 31) | ((xy.x & 32) << 5)
			var fc := {"active": true, "port": 0, "hd": hd, "vbat_pos": word, "warnings_pos": 2404}
			editor.snapshot(fc, hd)
			check(editor.draft_xy == xy and not editor.dirty, "imported anchor")
			check(editor.press("volts") and (editor.volts & 0xf800) == (flags ^ 2048), "visibility flags")
			check(editor.press("volts") and editor.matches(fc) and not editor.dirty, "exact reversal")
			check(editor.press("alerts") and editor.script() == "set osd_warnings_pos = 356", "unrelated edit")
	var edge := 0xf800 | ((size.x - 6) & 31) | (((size.x - 6) & 32) << 5)
	var original := {"active": true, "port": 0, "hd": hd, "vbat_pos": edge}
	editor.snapshot(original, hd)
	original.vbat_pos = 2081
	check(editor.volts == edge and not editor.matches(original), "snapshot by value")
	render(d, editor, 1019.)
	var grip := editor.preview_rect.end - Vector2(34, editor.preview_rect.size.y - 5)
	check(not editor.move(grip, true) and not editor.move(grip + Vector2(.1, 0)), "grip on imported edge")
	check(not editor.press("x+") and editor.script().is_empty(), "no backward nudge")
	check(editor.press("x-") and (editor.volts & 0xf800) == 0xf800, "preserve profiles and type")
	check(editor.draft_xy == Vector2i(size.x - 7, 0), "moved inside edge")


func exercise(d: Deck, hd: bool) -> void:
	var editor := Editor.new()
	var fc := {"active": true, "port": 0, "hd": int(hd), "vbat_pos": 2081, "warnings_pos": 0xf964}
	var cols := 53 if hd else 30
	var rows := 20 if hd else 16
	d.sim.tuning.texture.width = 1280 if hd else 960
	for width in [859., 1019., 1219., 1519., 1939.]:
		editor.snapshot(fc, hd)
		render(d, editor, width)
		var grid: Rect2 = d.targets["t/pos"]
		var picture := d.picture
		var inset := Vector2(.03, .035) if hd else Vector2(9. / 720., 0)
		var pitch := picture.size * (Vector2(.94, .93) if hd else Vector2.ONE) / Vector2(cols, rows)
		check(picture.has_area() and picture.encloses(grid) and grid == editor.preview_rect, "safe grid")
		check((grid.position - picture.position).is_equal_approx(picture.size * inset), "offset")
		check(d.targets.size() == 9 and d.targets.has("t/volts") and d.labels.has("23.71 V"), "controls")
		d.pointer = grid.end - Vector2.ONE
		render(d, editor, width)
		var ghost: Rect2 = d.fills[2]
		check(ghost.size.is_equal_approx(pitch * Vector2(6, 1)), "hover width")
		check(ghost.position.is_equal_approx(grid.position + pitch * Vector2(cols - 7, rows - 1)), "hover margin")
		d.pointer = Vector2(-1, -1)
		check(not editor.move(grid.position - Vector2.ONE, true) and not editor.dragging, "outside")
		check(not editor.move(Vector2.INF) and not editor.dirty, "invalid point")
		check(not editor.move(grid.position + pitch * Vector2(10.5, 11.5), true), "grab warnings")
		check(editor.dragging and editor.selected == "warnings_pos" and not editor.dirty, "grip")
		check(editor.move(grid.position + pitch * Vector2(12.5, 12.5)), "drag two across and one down")
		check(editor.script() == "set osd_warnings_pos = %d" % (0xf964 + 34), "preserved grip and flags")
		check(editor.move(grid.end + Vector2(100, 80)), "drag beyond lower corner")
		var right := 0xf800 | ((cols - 13) & 31) | (((cols - 13) & 32) << 5) | ((rows - 1) << 5)
		check(editor.matches(fc.merged({"warnings_pos": right}, true)), "warning margin")
		check(not editor.press("x+") and not editor.press("y+") and not editor.dragging, "end stops")
		check(editor.press("reset") and not editor.dirty, "restore")
		check(not editor.press("vbat") and editor.move(grid.end - Vector2.ONE), "click voltage")
		render(d, editor, width)
		check(d.labels.has("Column %d    /    Row %d" % [cols - 6, rows]), "last column and row")
		check(d.targets.has("t/layout/reset") and editor.draft_xy == Vector2i(cols - 7, rows - 1), "voltage margin")
		check(editor.move(grid.position, true) and editor.draft_xy == Vector2i.ZERO, "origin")
		editor.release()
		check(not editor.move(grid.end + Vector2.ONE) and not editor.dragging, "released")
		editor.press("alerts")
		render(d, editor, width)
		check(d.labels.has("Moving this item turns it on."), "hidden item notice")
		check(editor.move(grid.position), "place hidden warning")
		render(d, editor, width)
		check(d.labels.has("Warnings overlap pack voltage."), "overlap notice")
	var saved := Editor.sanitize({"vbat_pos": 65535, "warnings_pos": 65535}, hd)
	check(Editor.position(saved.vbat_pos) == Vector2i(cols - 7, rows - 1), "sanitize voltage")
	check(Editor.position(saved.warnings_pos) == Vector2i(cols - 13, rows - 1), "sanitize warnings")
	check(Editor.sanitize(JSON.parse_string(JSON.stringify(saved)), hd) == saved, "tagged JSON round trip")
	check(Editor.script_for(saved, hd) == "set osd_vbat_pos = %d\nset osd_warnings_pos = %d" %
			[saved.vbat_pos, saved.warnings_pos], "explicit restore")
	d.sim.tuning.texture.width = 960 if hd else 1280
	render(d, editor, 1019.)
	check(not d.picture.has_area(), "ignore old mode texture")


func _initialize() -> void:
	var deck := Deck.new()
	check(deck.BODY.load_dynamic_font("res://fonts/Barlow-Medium.ttf") == OK, "body font")
	check(deck.BOLD.load_dynamic_font("res://fonts/Barlow-SemiBold.ttf") == OK, "bold font")
	check(deck.MONO.load_dynamic_font("res://fonts/IBMPlexMono-Medium.ttf") == OK, "mono font")
	words(deck)
	for hd in [false, true]:
		imported(deck, hd)
		exercise(deck, hd)
	print("OSD_EDITOR checks=", checks, " failed=", failed)
	quit(0 if failed == 0 else 1)
