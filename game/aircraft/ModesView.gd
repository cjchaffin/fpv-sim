extends RefCounted
## Per-aircraft virtual switch draft. Tuning owns saving and the host owns flight input.

const NAMES := ["angle", "horizon"]
const HINTS := ["Levels roll and pitch with centered sticks.", "Blends out leveling as you move the sticks."]
const COLORS := [Color("79efd4"), Color("dbbaff")]
const SLOTS := [0, 1500, 2000]
const LABELS := ["Off", "Mid   1300–1699", "High   1700–2100"]
const POSITIONS := [1000, 1500, 2000]
const KEYS := ["7     Low     1000", "8     Mid     1500", "9     High     2000"]

var available := false
var dirty := false
var preview := 1000
var ranges := {"angle":0, "horizon":0}
var _saved := {}


static func normalize(raw: Variant) -> Dictionary:
	var clean := {"angle":0, "horizon":0}
	if raw is Dictionary:
		for key in NAMES:
			var value = raw.get(key)
			# A JSON number may be a float. Never truncate a malformed value into a binding.
			if typeof(value) in [TYPE_INT, TYPE_FLOAT] and (value == 1500 or value == 2000):
				clean[key] = int(value)
		if clean.angle == clean.horizon:
			# Ambiguous assignments leave the pilot in Acro.
			clean.angle = 0
			clean.horizon = 0
	return clean


static func mode(data: Variant, position: Variant) -> String:
	if typeof(position) not in [TYPE_INT, TYPE_FLOAT] or not is_finite(position):
		return "acro"
	if position < 1300 or position > 2100 or position != int(position):
		return "acro"
	var target := 1500 if position < 1700 else 2000
	var clean := normalize(data)
	for key in NAMES:
		if clean[key] == target:
			return key
	return "acro"


func snapshot(fc, aircraft) -> void:
	available = fc is Dictionary and is_same(fc.get("active"), true) \
		and is_same(fc.get("modes_available"), true) and is_same(fc.get("port", 0), 0) \
		and is_same(fc.get("available", true), true) and aircraft is Dictionary \
		and aircraft.get("controller", "firmware") == "firmware"
	_saved = normalize(aircraft.get("mode_ranges") if available else null)
	ranges = _saved.duplicate()
	dirty = false
	preview = 1000


# Only an actual change to the draft returns true. Preview clicks cannot dirty an aircraft.
func press(id: String) -> bool:
	if not available:
		return false
	var parts := id.split("/")
	if parts.size() != 2:
		return false
	var key := parts[0]
	if key == "preview":
		if parts[1] in ["1000", "1500", "2000"]:
			preview = int(parts[1])
		return false
	if key not in NAMES or parts[1] not in ["0", "1500", "2000"]:
		return false
	var slot := int(parts[1])
	if ranges[key] == slot or (slot != 0 and slot in ranges.values()):
		return false
	ranges[key] = slot
	dirty = ranges != _saved
	return true


func _arm(d, x, y, wide) -> void:
	var sim = d.sim
	var rx = sim.rx
	var value := "F key"
	var hint := "Release flight keys before arming."
	var tint: Color = d.WHITE
	if sim.pilot.get("input") == "udp":
		var u = sim.udp
		if not sim.udp_ready():
			value = "Wi-Fi inactive"
			hint = "Check the Wi-Fi link and assigned channels."
			tint = d.AMBER
		elif u.has_aux_arm():
			value = "Switch ON" if u.arm_switch_on else ("Switch OFF" if u.arm_switch_safe else "Switch MID")
			hint = u.aux_label(u.arm_binding,true) + "    /    Return to OFF before arming."
			if not u.arm_switch_safe:tint = d.AMBER
		else:
			hint = "Lower throttle and center the other sticks before arming."
	elif sim.pilot.get("input") == "radio":
		if not rx.get("connected", false):
			value = "Disconnected"
			hint = "Reconnect the radio and rescan."
			tint = d.AMBER
		elif not sim.radio_active or not rx.get("calibrated", false) or rx.get("calibrating", false):
			value = "Radio inactive"
			hint = "Check calibration and select the radio."
			tint = d.AMBER
		elif not rx.bound:
			hint = "Lower throttle and center the other sticks before arming."
		elif rx.on or not rx.safe:
			value = "Switch ON" if rx.on else "Switch MID"
			hint = "Return the arm switch fully to OFF before rearming."
			tint = d.AMBER
		else:
			value = "Switch OFF"
			hint = "Lower throttle and center the other sticks before arming."
	var title := "AUX1    /    ARM    /    PROTECTED" if available else "ARM    /    PROTECTED"
	if sim.pilot.get("input")=="udp":title="WI-FI UDP    /    ARM    /    PROTECTED"
	d.marker(x, y+19, title)
	d.label(value, x, y+61, 28, tint, d.BOLD, 0, 198)
	d.label(hint, x+220, y+59, 19, d.MUTED, d.BODY, 0, wide-444)
	d.button(x+wide-196, y+12, 196, 49, "t/rx/setup", "Radio setup", false, dirty)


func draw(d, x, y, wide) -> void:
	_arm(d, x, y, wide)
	d.line(x, y+86, x+wide, y+86)
	if not available:
		d.marker(x, y+129, "FLIGHT MODES    /    UNAVAILABLE", d.AMBER)
		d.label("Close the App link and open a virtual Betaflight controller with mode support.",
			x, y+187, 22, d.WHITE, d.BODY, 0, wide)
		return
	d.marker(x, y+123, "VIRTUAL AUX2    /    FLIGHT MODE" if d.sim.pilot.get("input")=="udp" else "AUX2    /    VIRTUAL MODE SWITCH")
	d.label("Low stays Acro. Choose Off to free a position.", x+wide, y+124, 19, d.MUTED, d.BODY, 2, wide-375)
	var controls: float = wide*.59
	var start = x+wide-controls
	var off: float = controls*.18
	var span: float = (controls-off-24.)*.5
	for i in NAMES.size():
		var key: String = NAMES[i]
		var row = y+148+i*74
		d.tile(x, row+10, 9, 9, COLORS[i])
		d.label(key.capitalize(), x+21, row+23, 24, d.WHITE, d.BOLD)
		d.label(HINTS[i], x+21, row+51, 18, d.MUTED, d.BODY, 0, start-x-40)
		for j in SLOTS.size():
			var selected: bool = ranges[key] == SLOTS[j]
			var taken: bool = j > 0 and not selected and SLOTS[j] in ranges.values()
			var left = start if j == 0 else start+off+12+(span+12)*(j-1)
			d.button(left, row+3, off if j == 0 else span, 51, "t/mode/%s/%d" % [key, SLOTS[j]], LABELS[j], selected, taken)

	d.line(x, y+299, x+wide, y+299)
	d.marker(x, y+338, "PREVIEW ONLY    /    QUAD DISARMED")
	d.label("AUX2    %d    /    %s" % [preview, mode(ranges, preview).to_upper()],
		x+wide, y+338, 18, d.LIME, d.MONO, 2)
	var cell: float = (wide+12.)/3.
	for i in POSITIONS.size():
		var at = x+i*cell
		var pos: int = POSITIONS[i]
		d.button(at, y+359, cell-12, 50, "t/mode/preview/%d" % pos, KEYS[i], preview == pos)
		d.label(mode(ranges, pos).capitalize(), at+(cell-12)*.5, y+437, 19, d.LIME if preview == pos else d.MUTED, d.BOLD, 1)
	var guidance := "Use keys 7, 8 and 9 in flight, even with a radio. Changing modes cannot arm the quad."
	if d.sim.pilot.get("input")=="udp" and d.sim.udp.mode_required():
		guidance = "Wi-Fi input    /    "+d.sim.udp.aux_label(d.sim.udp.mode_binding,false)+"    /    Switch position selects the flight mode."
	elif d.sim.pilot.get("input")=="radio" and d.sim.rx.get("mode_bound",false):
		guidance = "USB switch    /    %s    /    %d µs    /    Switch position selects the flight mode." % [d.sim.rx.mode_mapping, d.sim.rx.mode_us]
	d.label(guidance,
		x, y+474, 18, d.MUTED, d.BODY, 0, wide)
