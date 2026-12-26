extends RefCounted
## A draft of the active virtual controller's OSD. Tuning owns the transaction.

const PROFILE_ONE := 1 << 11
const WIDTHS := {"vbat_pos": 6, "warnings_pos": 12}
const COLORS := {"vbat_pos": Color("86e0d0"), "warnings_pos": Color("ffb567")}

var available := false
var dirty := false
var hd := false
var selected := "vbat_pos"
var preview_rect := Rect2()
var dragging := false
var volts: int:
	get: return _draft.get("vbat_pos", 0)
var draft_xy: Vector2i:
	get: return position(volts)

var _saved := {}
var _draft := {}
var _cell := Vector2.ZERO
var _grip := Vector2i.ZERO


static func canvas(is_hd: bool) -> Vector2i:
	return Vector2i(53, 20) if is_hd else Vector2i(30, 16)


static func position(word: int) -> Vector2i:
	return Vector2i((word & 31) | ((word & 1024) >> 5), (word >> 5) & 31)


static func _place(word: int, xy: Vector2i, key: String, is_hd: bool) -> int:
	# Reserve one more cell on the right, including the PAL display offset.
	var last := canvas(is_hd) - Vector2i(WIDTHS[key] + 1, 1)
	var p := xy.clamp(Vector2i.ZERO, last)
	return (word & 0xf800) | (p.x & 31) | ((p.x & 32) << 5) | (p.y << 5)


static func _words(data, is_hd: bool) -> Dictionary:
	if not data is Dictionary:
		return {}
	# Native state uses 0/1, exported snapshots use bool, JSON numbers are floats.
	var mode = data.get("hd", is_hd)
	if typeof(mode) not in [TYPE_BOOL, TYPE_INT, TYPE_FLOAT] or float(mode) != float(is_hd):
		return {}
	var words := {}
	for key in WIDTHS:
		if not data.has(key):
			continue
		var word = data[key]
		if typeof(word) not in [TYPE_INT, TYPE_FLOAT] or not is_finite(word) \
				or word < 0 or word > 65535 or int(word) != word:
			return {}
		words[key] = int(word)
	return words


static func sanitize(data, is_hd: bool) -> Dictionary:
	var layout := _words(data, is_hd)
	if not layout.is_empty():
		for key in layout:
			layout[key] = _place(layout[key], position(layout[key]), key, is_hd)
		layout.hd = is_hd
	return layout


static func script_for(layout, is_hd: bool) -> String:
	if not layout is Dictionary or not layout.has("hd"):
		return ""
	var clean := sanitize(layout, is_hd)
	var lines := PackedStringArray()
	for key in WIDTHS:
		if clean.has(key):
			lines.append("set osd_%s = %d" % [key, clean[key]])
	return "\n".join(lines)


func _read(fc) -> Dictionary:
	if not fc is Dictionary or not is_same(fc.get("active"), true) or not is_same(fc.get("port"), 0):
		return {}
	return _words(fc, hd)


func snapshot(fc, is_hd: bool) -> void:
	hd = is_hd
	# Preserve App placements verbatim. Only the edited field gets a new margin.
	_saved = _read(fc)
	_draft = _saved.duplicate()
	available = not _draft.is_empty()
	selected = "vbat_pos" if _draft.has("vbat_pos") else "warnings_pos"
	dirty = false
	preview_rect = Rect2()
	release()


func matches(fc) -> bool:
	return available and _read(fc) == _draft


func script() -> String:
	var lines := PackedStringArray()
	for key in _saved:
		if _saved[key] != _draft[key]:
			lines.append("set osd_%s = %d" % [key, _draft[key]])
	return "\n".join(lines)


func _update(word: int) -> bool:
	if word == _draft[selected]:
		return false
	_draft[selected] = word
	dirty = _draft != _saved
	return true


func _move_to(xy: Vector2i) -> bool:
	return _update(_place(_draft[selected] | PROFILE_ONE, xy, selected, hd))


func _toggle(word: int) -> int:
	var xy := position(word)
	var next := word ^ PROFILE_ONE
	if not (next & PROFILE_ONE) and Rect2i(Vector2i.ZERO, canvas(hd)).has_point(xy):
		return next
	return _place(next, xy, selected, hd)


func press(id: String) -> bool:
	if not available:
		return false
	release()
	match id:
		"vbat", "warnings", "volts", "alerts":
			var key := "vbat_pos" if id in ["vbat", "volts"] else "warnings_pos"
			if not _draft.has(key):
				return false
			selected = key
			if id == "volts" or id == "alerts":
				# A second toggle also restores an imported edge position exactly.
				return _update(_saved[key] if _draft[key] == _toggle(_saved[key]) else _toggle(_draft[key]))
		"x-", "x+", "y-", "y+":
			var step := Vector2i.RIGHT if id[0] == "x" else Vector2i.DOWN
			var xy := position(_draft[selected])
			if id == "x+" and xy.x >= canvas(hd).x - WIDTHS[selected] - 1:
				return false
			return _move_to(xy + (step if id[1] == "+" else -step))
		"reset":
			return _update(_saved[selected])
	return false


func release() -> void:
	dragging = false
	_grip = Vector2i.ZERO


func _item_rect(key: String, word: int = -1) -> Rect2:
	var origin := preview_rect.position + Vector2(position(_draft[key] if word == -1 else word)) * _cell
	return Rect2(origin, _cell * Vector2(WIDTHS[key], 1)).intersection(preview_rect)


func _under_pointer(pos: Vector2) -> String:
	var other := "warnings_pos" if selected == "vbat_pos" else "vbat_pos"
	for key in [selected, other]:
		if _draft.get(key, 0) & PROFILE_ONE and _item_rect(key).has_point(pos):
			return key
	return ""


func move(pos: Vector2, first := false) -> bool:
	if first:
		release()
	if not available or not pos.is_finite() or not preview_rect.has_area() \
			or (not dragging and not preview_rect.has_point(pos)):
		return false
	var relative := (pos - preview_rect.position) / _cell
	var xy := Vector2i(relative.clamp(Vector2.ZERO, Vector2(canvas(hd))))
	if first:
		dragging = true
		# Grab anywhere on an outline without snapping its left edge to the pointer.
		var key := _under_pointer(pos)
		if not key.is_empty():
			selected = key
			_grip = xy - position(_draft[key])
	if xy - _grip == position(_draft[selected]) and _draft[selected] & PROFILE_ONE:
		return false
	return _move_to(xy - _grip)


func _preview(d, frame: Rect2, texture) -> void:
	var size := canvas(hd)
	# Match libfpv's HD safe area and PAL origin. Clip the PAL hit area to
	# the picture without compressing its 30-column pitch.
	var inset := Vector2(.03, .035) if hd else Vector2(9. / 720., 0)
	var span := frame.size * (Vector2(.94, .93) if hd else Vector2.ONE)
	_cell = span / Vector2(size)
	preview_rect = Rect2(frame.position + frame.size * inset, span).intersection(frame)
	var start := preview_rect.position
	var end := preview_rect.end
	d.draw_rect(frame, Color("171f23"))
	d.draw_rect(preview_rect, Color("243137"))
	for i in range(1, size.x):
		var x := start.x + i * _cell.x
		d.line(x, start.y, x, end.y, Color("ffffff22" if i % 5 == 0 else "ffffff0f"))
	for j in range(1, size.y):
		var y := start.y + j * _cell.y
		d.line(start.x, y, end.x, y, Color("ffffff22" if j % 5 == 0 else "ffffff0f"))
	if texture:
		d.draw_texture_rect(texture, frame, false, Color(1, 1, 1, .55 if dirty else 1.))
	var hover = d.hit(start.x, start.y, preview_rect.size.x, preview_rect.size.y, "t/pos")
	d.draw_rect(preview_rect, d.LIME if hover else d.LINE, false, 1.5)
	if hover and not dragging and _under_pointer(d.pointer).is_empty():
		var xy := Vector2i((d.pointer - start) / _cell)
		var ghost := _item_rect(selected, _place(0, xy, selected, hd))
		d.draw_rect(ghost, Color(COLORS[selected], .23))
	for key in _draft:
		if not (_draft[key] & PROFILE_ONE):
			continue
		var rect := _item_rect(key)
		if not rect.has_area():
			continue
		var tone: Color = COLORS[key]
		if selected == key:
			d.draw_rect(rect, Color(tone, .24 if dragging else .13))
		d.draw_rect(rect, tone, false, 2.5 if selected == key else 1.3)


func _row(d, x: float, y: float, width: float, key: String) -> void:
	var battery := key == "vbat_pos"
	var title := "Pack voltage" if battery else "Warnings"
	if not _draft.has(key):
		d.label(title + " unavailable", x + 14, y + 43, 19, d.MUTED, d.BODY, 0, width - 28)
		return
	var visible := bool(_draft[key] & PROFILE_ONE)
	var main := Rect2(x, y, width - 94, 73)
	var id := "t/layout/vbat" if battery else "t/layout/warnings"
	var hover = d.hit(x, y, main.size.x, main.size.y, id)
	var tone: Color = COLORS[key]
	d.surface(main, Color(tone, .21 if selected == key else (.13 if hover else .055)), 14)
	d.tile(x + 12, y + 16, 4, 41, tone if selected == key else d.LINE)
	d.label(title, x + 28, y + 30, 22, d.WHITE, d.BOLD, 0, main.size.x - 36)
	var detail := "Shown on alert" if visible else "Alerts hidden"
	if battery:
		var volts_now: float = d.sim.tuning.pack_voltage
		detail = "%.2f V" % volts_now if volts_now > 0 else "— V"
	d.label(detail, x + 28, y + 55, 17, tone, d.MONO, 0, main.size.x - 36)
	d.button(x + width - 84, y + 11, 84, 51, "t/volts" if battery else "t/layout/alerts",
			"On" if visible else "Off", visible)


func draw(d, x: float, y: float, wide: float) -> void:
	if not available:
		d.marker(x, y + 22, "OSD    /    UNAVAILABLE")
		d.label("Close the App link and open an active virtual controller.", x, y + 85, 22, d.WHITE, d.BODY, 0, wide)
		return
	var size := canvas(hd)
	var aspect := 16. / 9. if hd else 4. / 3.
	var span := minf(wide - 28 - clampf(wide * .33, 304., 510.), 396. * aspect)
	var rail := x + span + 28
	var width := minf(wide - span - 28, 540.)
	var texture = d.sim.tuning.texture
	if texture and texture.get_width() != (1280 if hd else 960):
		texture = null
	d.marker(x, y + 18, "%s    /    %d × %d    /    %s" % [
			"HD" if hd else "PAL", size.x, size.y, "LIVE OSD" if texture else "GRID"])
	_preview(d, Rect2(x, y + 43, span, span / aspect), texture)
	d.marker(rail, y + 18, "OSD PROFILE 1")
	_row(d, rail, y + 43, width, "vbat_pos")
	_row(d, rail, y + 125, width, "warnings_pos")
	var xy := position(_draft[selected]) + Vector2i.ONE
	d.label("Column %d    /    Row %d" % [xy.x, xy.y], rail, y + 241, 21, COLORS[selected], d.BOLD, 0, width)
	var half := (width - 16.) / 2.
	d.stepper(rail, y + 289, half, "t/layout/x", "Column")
	d.stepper(rail + half + 16, y + 289, half, "t/layout/y", "Row")
	d.button(rail, y + 333, width, 48, "t/layout/reset", "Revert selected item", false,
			_draft[selected] == _saved[selected])
	var note := "Save to update the live display." if dirty else "Each video mode has its own layout."
	var caution := false
	if not (_draft[selected] & PROFILE_ONE):
		note = "Moving this item turns it on."
	elif volts & PROFILE_ONE and _draft.get("warnings_pos", 0) & PROFILE_ONE \
			and _item_rect("vbat_pos").intersects(_item_rect("warnings_pos")):
		note = "Warnings overlap pack voltage."
		caution = true
	d.label(note, rail, y + 422, 18, d.AMBER if caution else d.MUTED, d.BODY, 0, width)
	d.label("Drag an outline or select an item and click a cell. Use the arrows for one-cell adjustments.",
			x, y + 478, 19, d.MUTED, d.BODY, 0, wide)
