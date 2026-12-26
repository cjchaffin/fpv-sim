extends RefCounted
## Disarmed, mapped-stick overlay for the virtual controller. The host owns
## the arm gate and persistence. No keyboard polling, profile I/O or RC output.

enum Phase { IDLE, ENTERING, MENU, COMMIT, RELEASE }
const ENTER_TIME := .80
const RELEASE_TIME := .20
const CONFIRM_TIME := .65
# Match the 0.05f threshold used by the native arm gate.
const LOW := Vector4(0, 0, 0, .05).w
const AXES := ["roll", "pitch", "yaw"]
const ROWS := {
	"home": ["rates", "gains", "battery", "save", "close"],
	"rates": ["axis", "rc_rate", "srate", "expo", "back"],
	"gains": ["axis", "p", "i", "d", "f", "back"],
	"battery": ["warn", "critical", "back"],
}
const TITLES := {
	"home":"Flight tuning", "rates":"Rates", "gains":"PID gains", "battery":"Cell voltage",
	"axis":"Axis", "rc_rate":"RC rate", "srate":"Super rate", "expo":"Expo",
	"p":"P    Proportional", "i":"I     Integral", "d":"D    Derivative", "f":"F    Feedforward",
	"warn":"Warning", "critical":"Critical", "back":"Back", "save":"Review and save", "close":"Close",
}
const CELL := {"warn":"vbat_warning_cell_voltage", "critical":"vbat_min_cell_voltage"}
const MAXIMUM := {"rc_rate":255, "srate":100, "expo":100, "p":250, "i":250, "d":250, "f":1000}

var _phase := Phase.IDLE
var active: bool:
	get: return _phase != Phase.IDLE
var releasing: bool:
	get: return _phase == Phase.RELEASE
var pending := ""
var _saved := {}
var _draft := {}
var _radio := true
var _page := "home"
var _row := 0
var _axis := 0
var _progress := 0.
var _center := 0.
var _wait := false
var _held := ""
var _repeat := 0.
var _message := ""


static func hint(radio: bool) -> String:
	return "Tune   /   Mid throttle + yaw left + pitch up" if radio else "Hold Space + Q + W for tuning"


static func _valid(v, low: int, high: int) -> bool:
	return typeof(v) == TYPE_INT and v >= low and v <= high


static func _max_value(key: String, family: int) -> int:
	return 200 if family == 3 and key in ["rc_rate", "srate"] else MAXIMUM[key]


static func _read(fc: Dictionary) -> Dictionary:
	if not is_same(fc.get("active"), true) or not is_same(fc.get("port"), 0) \
			or not is_same(fc.get("clients"), 0):
		return {}
	if not _valid(fc.get("type"), 0, 4) or not _valid(fc.get("rate_profile"), 0, 3) \
			or not _valid(fc.get("pid_profile"), 0, 3) or not _valid(fc.get("critical"), 100, 500) \
			or not _valid(fc.get("warn"), fc.critical, 500):
		return {}
	var data := {"type":fc.type, "pid_profile":fc.pid_profile, "rate_profile":fc.rate_profile,
			"warn":fc.warn, "critical":fc.critical}
	for key in MAXIMUM:
		# Other families have their own scaling and cannot be saved by this CLI.
		if key in ["rc_rate", "srate", "expo"] and fc.type not in [0, 3]:
			continue
		var values = fc.get(key)
		if not values is Vector3i and not (values is Array and values.size() == 3):
			return {}
		var triplet := Vector3i.ZERO
		for i in 3:
			if not _valid(values[i], 1 if key == "rc_rate" else 0, _max_value(key, fc.type)):
				return {}
			triplet[i] = values[i]
		data[key] = triplet
	return data


func matches(fc: Dictionary) -> bool:
	return not _draft.is_empty() and _read(fc) == _draft


func _label(key: String) -> String:
	if _draft.type == 3:
		if key == "rc_rate": return "Center sensitivity"
		if key == "srate": return "Max rate"
	return TITLES[key]


func _value(key: String, v: int) -> String:
	if key in CELL: return "%.2f V" % (v*.01)
	if key == "expo": return "%d %%" % v
	if key in ["rc_rate", "srate"]:
		return "%d °/s" % (v*10) if _draft.type == 3 else "%.2f" % (v*.01)
	return str(v)


func _changes() -> Array:
	# Build review rows and commands from exactly the same closed key set.
	var changes := []
	for key in MAXIMUM:
		if not _draft.has(key): continue
		for i in 3:
			var before: int = _saved[key][i]
			var after: int = _draft[key][i]
			if before == after: continue
			var axis: String = AXES[i]
			var name: String = key+"_"+axis if key.length() == 1 else axis+"_"+key
			changes.append([name, axis.capitalize()+"   /   "+_label(key), key, before, after])
	for key in CELL:
		if _saved[key] != _draft[key]:
			changes.append([CELL[key], _label(key), key, _saved[key], _draft[key]])
	return changes


func _lock() -> void:
	_wait = true
	_center = 0.
	_progress = 0.
	_held = ""


func cancel(reason := "Tuning canceled") -> void:
	if not active: return
	if releasing:
		_center = 0.
		return
	_phase = Phase.RELEASE
	_saved.clear()
	_draft.clear()
	pending = ""
	_message = reason
	_lock()


func complete(ok: bool, reason := "") -> void:
	# Only the synchronous response to this draft can finish a save.
	if _phase != Phase.COMMIT: return
	if reason.is_empty():
		reason = "Controller saved" if ok else "Save unverified. Check Controller."
	cancel(reason)


func _show(page: String) -> void:
	_row = ROWS.home.find(_page) if page == "home" else 0
	_row = maxi(0, _row)
	_page = page
	_lock()


func _adjust(key: String, direction: int) -> void:
	if key == "axis":
		_axis = posmod(_axis+direction, 3)
	elif key == "warn":
		_draft.warn = clampi(_draft.warn+direction, _draft.critical, 500)
	elif key == "critical":
		_draft.critical = clampi(_draft.critical+direction, 100, _draft.warn)
	elif key in MAXIMUM:
		_draft[key][_axis] = clampi(_draft[key][_axis]+direction, 1 if key == "rc_rate" else 0,
				_max_value(key, _draft.type))


func _press(cmd: String) -> void:
	var review := _page in ["save", "close"]
	if cmd == "up" or cmd == "down":
		var dy := 1 if cmd == "down" else -1
		if review: _row = clampi(_row+dy, 0, maxi(0, _changes().size()-6))
		else: _row = posmod(_row+dy, ROWS[_page].size())
		return
	if cmd == "back":
		if _page != "home": _show("home")
		elif _draft == _saved: cancel("No changes")
		else: _show("close")
		return
	if review: return
	var key: String = ROWS[_page][_row]
	if key in ["rates", "gains", "battery", "save", "close", "back"]:
		if cmd == "left": return
		if key == "rates" and not _draft.has("rc_rate"): return
		if key == "save" and _draft == _saved: return
		if key == "close" and _draft == _saved:
			cancel("No changes")
			return
		_show("home" if key == "back" else key)
	elif cmd in ["left", "right"]:
		_adjust(key, 1 if cmd == "right" else -1)


func _confirm(dt: float) -> void:
	_progress += dt
	if _progress < CONFIRM_TIME: return
	if _page == "close":
		cancel("Changes discarded")
		return
	var script := PackedStringArray()
	for change in _changes():
		script.append("set %s = %d" % [change[0], change[4]])
	pending = "\n".join(script)
	_phase = Phase.COMMIT


func _navigate(dt: float, s: Vector4) -> void:
	if s.w > LOW:
		_lock()
		return
	var threshold := .62 if _radio else .30
	var cmd := ""
	if absf(s.x) >= threshold: cmd = "right" if s.x > 0 else "left"
	elif absf(s.y) >= threshold: cmd = "up" if s.y > 0 else "down"
	elif absf(s.z) >= threshold: cmd = "select" if s.z > 0 else "back"
	var moving := int(absf(s.x) > .18) + int(absf(s.y) > .18) + int(absf(s.z) > .18)
	if moving > 1:
		_lock()
		return
	if not _held.is_empty() and cmd != _held:
		# Require a return through neutral between taps. Releasing a key
		# decays over several frames, so allow the next tap as soon as it
		# settles. Entry, page changes and release still require a full hold.
		_progress = 0.
		_held = "" if moving == 0 else "neutral"
		return
	if cmd.is_empty(): return
	var fresh := _held.is_empty()
	_held = cmd
	if _page in ["save", "close"] and cmd == "select":
		_confirm(dt)
		return
	if fresh:
		_repeat = .48
		_press(cmd)
	elif cmd in ["left", "right"] and _page in ["rates", "gains", "battery"]:
		var key: String = ROWS[_page][_row]
		if key in MAXIMUM or key in CELL:
			_repeat -= dt
			if _repeat <= 0.:
				_adjust(key, 1 if cmd == "right" else -1)
				_repeat = .09


func step(dt: float, sticks: Vector4, fc: Dictionary, enabled: bool, arm_requested: bool, radio: bool) -> bool:
	# Consume from the first matching frame, including the final release
	# frame. Main keeps the native arm gate reset throughout the capture.
	if not active and (not enabled or arm_requested): return false
	var valid := is_finite(dt) and dt >= 0. and dt <= .25 and sticks.is_finite() \
			and sticks.w >= 0. and sticks.w <= 1.
	var peak := maxf(absf(sticks.x), maxf(absf(sticks.y), absf(sticks.z)))
	if not enabled or arm_requested or not valid or peak > 1.:
		if active:
			cancel("Arm off to continue" if arm_requested else "Tuning interrupted")
		return active
	var delta := minf(dt, .05)
	if active and not releasing and (radio != _radio or _read(fc) != _saved):
		cancel("Controller or input changed")
		return true
	if releasing or (_phase == Phase.MENU and _wait):
		if releasing and _radio != radio:
			_radio = radio
			_center = 0.
		if peak <= .055 and sticks.w <= LOW: _center += delta
		else: _center = 0.
		if _center >= RELEASE_TIME-1e-7:
			if releasing: _phase = Phase.IDLE
			_wait = false
		return true
	if _phase == Phase.COMMIT:
		cancel("Save unverified. Check Controller.")
		return true
	if not active or _phase == Phase.ENTERING:
		var mid := sticks.w >= .30 and sticks.w <= .70 if radio else sticks.w >= .18 and sticks.w <= .86
		var chord := mid and absf(sticks.x) <= .18 and sticks.z <= (-.65 if radio else -.38) \
				and sticks.y >= (.65 if radio else .30)
		if not chord:
			cancel("Tuning canceled")
			return active
		if not active:
			_saved = _read(fc)
			if _saved.is_empty(): return false
			_draft = _saved.duplicate()
			_radio = radio
			_phase = Phase.ENTERING
			_page = "home"
			_axis = 0
			_progress = 0.
	if _phase == Phase.ENTERING:
		_progress += delta
		if _progress >= ENTER_TIME-1e-7:
			_phase = Phase.MENU
			_show("home")
	elif delta > 0.:
		_navigate(delta, sticks)
	return true


func _detail(key: String, count: int) -> String:
	match key:
		"rates":
			if not _draft.has("rc_rate"): return "Use the App"
			return "Actual" if _draft.type == 3 else "Betaflight"
		"gains": return "Profile %02d" % (_draft.pid_profile+1)
		"battery": return "Warn at "+_value("warn", _draft.warn)
		"axis": return AXES[_axis].capitalize()
		"save": return "%d change%s" % [count, "" if count == 1 else "s"]
		"back", "close": return ""
	if key in CELL: return _value(key, _draft[key])
	return _value(key, _draft[key][_axis])


func _rows(d, x: float, y: float, width: float, count: int) -> void:
	for i in range(ROWS[_page].size()):
		var key: String = ROWS[_page][i]
		var top := y+i*55.
		var selected := i == _row
		var edit := key in MAXIMUM or key in CELL or key == "axis"
		var disabled := (key == "save" and count == 0) or (key == "rates" and not _draft.has("rc_rate"))
		var color: Color = d.INK if selected else d.WHITE
		var tint: Color = d.INK if selected else d.MUTED
		if selected: d.surface(Rect2(x, top, width, 51), d.LIME, 10)
		if disabled:
			color.a = .56
			tint.a = .56
		var label := "Discard and close" if key == "close" and count else _label(key)
		d.label(label, x+20, top+34, 24, color, d.BOLD, 0, width-316)
		var changed := false
		if key in MAXIMUM: changed = _draft[key][_axis] != _saved[key][_axis]
		if key in CELL: changed = _draft[key] != _saved[key]
		if changed: d.tile(x+5, top+13, 5, 24, Color("ad4b16") if selected else d.AMBER)
		if edit: d.chevron(x+width-222, top+26, -1, tint)
		if not disabled: d.chevron(x+width-22, top+26, 1, tint)
		d.label(_detail(key, count), x+width-122, top+33, 21, tint, d.MONO, 1, 180)


func _review(d, x: float, y: float, width: float, changes: Array) -> void:
	for i in mini(6, changes.size()-_row):
		var item: Array = changes[_row+i]
		var baseline := y+34.+i*55.
		d.label(item[1], x+8, baseline, 22, d.WHITE, d.BOLD, 0, width-335)
		d.label(_value(item[2], item[3]), x+width-193, baseline, 20, d.MUTED, d.MONO, 2, 135)
		d.chevron(x+width-164, baseline-7, 1, d.MUTED)
		d.label(_value(item[2], item[4]), x+width-8, baseline, 22, d.AMBER, d.MONO, 2, 130)
		d.line(x, baseline+16, x+width, baseline+16)


func _guide(review: bool, changes: Array) -> String:
	if _wait: return "Lower throttle and center the sticks to continue."
	if review:
		for item in changes:
			if item[2] == "d" and item[4] > item[3]:
				return "Raising D can clear a lower D Max. Check it in the App."
		return "Review the old and new values for this virtual controller."
	match _page:
		"rates": return "Actual values use degrees per second." if _draft.type == 3 else "RC and Super rates use hundredths."
		"gains": return "Raising D can clear a lower D Max in Betaflight."
		"battery": return "Keep critical below the controller’s saved maximum."
	return "Edits stay here until you confirm a save."


func draw(d) -> void:
	if not active: return
	var width := minf(744., d.w-80.)
	var x: float = (d.w-width)*.5
	if _phase in [Phase.ENTERING, Phase.RELEASE]:
		var top: float = d.h*.64
		d.surface(Rect2(x, top, width, 125), Color("161313f7"), 18)
		d.label(_message if releasing else "Hold to open flight tuning", x+28, top+43,
				28, d.WHITE, d.BOLD, 0, width-56)
		var low := "Arm off. Center sticks and lower throttle." if _radio else "Release the flight keys and F."
		d.label(low if releasing else hint(_radio), x+28, top+80, 21, d.MUTED, d.BODY, 0, width-56)
		var amount := _center/RELEASE_TIME if releasing else _progress/ENTER_TIME
		d.tile(x+28, top+99, width-56, 5, d.LINE)
		d.tile(x+28, top+99, (width-56)*minf(amount, 1.), 5, d.AMBER)
		return
	var y: float = (d.h-638.)*.5
	var review := _page in ["save", "close"]
	var changes := _changes()
	var title: String = TITLES[_page]
	if review: title = "Save changes?" if _page == "save" else "Discard changes?"
	d.tile(0, 0, d.w, d.h, Color("0a080764"))
	d.surface(Rect2(x, y, width, 638), Color("191514fa"), 22)
	x += 30.
	width -= 60.
	d.marker(x, y+39, "VIRTUAL BETAFLIGHT     /     DISARMED", d.AMBER)
	d.label("RATES %02d   PID %02d" % [_draft.rate_profile+1, _draft.pid_profile+1],
			x+width, y+39, 17, d.MUTED, d.MONO, 2)
	d.label(title, x, y+98, 45, d.WHITE, d.TITLE, 0, width-190)
	if review:
		var offset := "%d - %d  /  %d" % [_row+1, mini(_row+6, changes.size()), changes.size()]
		d.label(offset, x+width, y+95, 18, d.MUTED, d.MONO, 2)
		_review(d, x, y+120, width, changes)
	else:
		if not changes.is_empty():
			d.label("%d UNSAVED" % changes.size(), x+width, y+95, 18, d.AMBER, d.MONO, 2)
		_rows(d, x, y+120, width, changes.size())
	d.label(_guide(review, changes), x, y+487, 21, d.MUTED, d.BODY, 0, width)
	d.line(x, y+510, x+width, y+510)
	if review:
		var verb := "save" if _page == "save" else "discard"
		var stick := "yaw right" if _radio else "E"
		d.label("Hold "+stick+" to "+verb, x, y+556, 27, d.AMBER, d.BOLD)
		d.tile(x, y+574, width, 5, d.LINE)
		d.tile(x, y+574, width*minf(1., _progress/CONFIRM_TIME), 5, d.AMBER)
		d.label("Pitch to scroll     /     Yaw left to go back" if _radio else "W S to scroll     /     Q to go back",
				x, y+611, 19, d.WHITE, d.BODY)
	else:
		d.label("Pitch moves     /     Roll right opens     /     Roll adjusts" if _radio else "W S move     /     D opens     /     A D adjust",
				x, y+557, 24, d.WHITE, d.BOLD)
		d.label("Yaw left to go back     /     Keep throttle low" if _radio else "Q to go back     /     Keep Space released",
				x, y+601, 20, d.MUTED, d.BODY)
