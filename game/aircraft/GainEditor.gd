extends RefCounted
## One draft for the active virtual Betaflight profile. No controller I/O.

const AXES = ["roll", "pitch", "yaw"]
const LIMITS = {"p":250, "i":250, "d":250, "f":1000}
const HEADINGS = ["P   /   Proportional", "I   /   Integral", "D   /   Derivative", "F   /   Feedforward"]
const COLORS = [Color("fff0cf"), Color("dbbaff"), Color("ff995c")]

var available := false
var dirty := false
var profile := -1
var step := 1
var _saved := {}
var _draft := {}


static func _read(fc) -> Dictionary:
	if not fc is Dictionary or not is_same(fc.get("active"), true) or not is_same(fc.get("port"), 0):
		return {}
	var index = fc.get("pid_profile")
	if typeof(index) != TYPE_INT or index < 0 or index > 3:
		return {}
	var values := {}
	for kind in LIMITS:
		var triplet = fc.get(kind)
		if not triplet is Vector3i and not (triplet is Array and triplet.size() == 3):
			return {}
		for i in AXES.size():
			var value = triplet[i]
			if typeof(value) != TYPE_INT or value < 0 or value > LIMITS[kind]:
				return {}
			values[kind+"_"+AXES[i]] = value
	return values


func snapshot(fc) -> void:
	_saved = _read(fc)
	_draft = _saved.duplicate()
	available = not _saved.is_empty()
	profile = fc.pid_profile if available else -1
	dirty = false
	step = 1


func matches(fc) -> bool:
	return available and _read(fc) == _draft and fc.pid_profile == profile


func press(id: String) -> bool:
	if not available:
		return false
	if id == "step":
		step = 10 if step == 1 else 1
		return false
	if not (id.ends_with("+") or id.ends_with("-")):
		return false
	var key := id.left(-1)
	if not _draft.has(key):
		return false
	var delta := step if id.ends_with("+") else -step
	var next := clampi(_draft[key]+delta, 0, LIMITS[key[0]])
	if next == _draft[key]:
		return false
	_draft[key] = next
	dirty = _draft != _saved
	return true


func script() -> String:
	var lines := PackedStringArray()
	for key in _saved:
		if _draft[key] != _saved[key]:
			lines.append("set %s = %d" % [key, _draft[key]])
	return "\n".join(lines)


func draw(d, x, y, wide) -> void:
	if not available:
		d.marker(x, y+22, "PID GAINS    /    UNAVAILABLE")
		d.label("Close the App link and open an active virtual Betaflight profile.", x, y+85, 22, d.WHITE, d.BODY, 0, wide)
		return
	d.marker(x, y+25, "PID GAINS    /    PROFILE %02d    /    SIMULATION ONLY" % (profile+1))
	d.button(x+wide-164, y, 164, 44, "t/gain/step", "Step size    ×%d" % step)
	var span: float = (wide-118.)/4.
	var kinds := LIMITS.keys()
	for j in kinds.size():
		d.label(HEADINGS[j], x+118+span*(j+.5), y+85, 18, d.MUTED, d.BOLD, 1, span-12)
	var raised_d := false
	for i in AXES.size():
		var row = y+132+i*68
		d.tile(x, row-5, 9, 9, COLORS[i])
		d.label(AXES[i].capitalize(), x+22, row+8, 22, d.WHITE, d.BOLD)
		d.line(x, row+34, x+wide, row+34)
		for j in kinds.size():
			var key: String = kinds[j]+"_"+AXES[i]
			var left = x+124+span*j
			d.stepper(left, row, span-12, "t/gain/"+key, str(_draft[key]))
			if _draft[key] != _saved[key]:
				d.tile(left+span*.5-21, row+16, 30, 3, d.AMBER)
			if kinds[j] == "d" and _draft[key] > _saved[key]:
				raised_d = true
	d.label("P responds to rate error. The I term corrects drift. D damps sudden rate changes.", x, y+351, 20, d.WHITE, d.BODY, 0, wide)
	d.label("Feedforward follows stick movement. Edit the target speeds on the Rates tab.", x, y+385, 20, d.MUTED, d.BODY, 0, wide)
	d.label("Betaflight can clear D Max when base D exceeds it. Check both in the App.", x, y+445, 20, d.AMBER if raised_d else d.MUTED, d.BOLD, 0, wide)
