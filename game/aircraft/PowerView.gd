extends RefCounted
## Draft only. Tuning owns the controller transaction and the aircraft save.

const MatchData = preload("res://aircraft/Match.gd")
const Parts = preload("res://catalog/Catalog.gd")
const LOAD_AMPS := 30.
const HEALTHY := Color("81dfd6")
const LOW := Color("ffbf78")
const CRITICAL := Color("ff857f")

var available := false
var dirty := false
var pack_dirty := false
var match_data := {}
var warn := 0
var critical := 0
var _saved := {}
var _warn := 0
var _critical := 0
var _cells := 0
var _capacity := 0.
var _catalog_milliohm := 0.


static func _valid(fc) -> bool:
	return fc is Dictionary and is_same(fc.get("active"), true) and is_same(fc.get("port"), 0) \
		and typeof(fc.get("warn")) == TYPE_INT and typeof(fc.get("critical")) == TYPE_INT \
		and fc.critical >= 100 and fc.critical <= fc.warn and fc.warn <= 500


func snapshot(fc, aircraft) -> void:
	available = _valid(fc) and aircraft is Dictionary and aircraft.get("parts") is Dictionary
	dirty = false
	pack_dirty = false
	_saved = MatchData.normalize(aircraft.get("match_data")) if available else {}
	match_data = _saved.duplicate()
	_warn = fc.warn if available else 0
	_critical = fc.critical if available else 0
	warn = _warn
	critical = _critical
	if available:
		var catalog := Parts.spec(aircraft.parts)
		_cells = catalog.cells
		_capacity = catalog.capacity_mah
		_catalog_milliohm = catalog.resistance_ohm * 1000.


func matches(fc) -> bool:
	return available and _valid(fc) and fc.warn == warn and fc.critical == critical


func script() -> String:
	var lines := PackedStringArray()
	if warn != _warn:
		lines.append("set vbat_warning_cell_voltage = %d" % warn)
	if critical != _critical:
		lines.append("set vbat_min_cell_voltage = %d" % critical)
	return "\n".join(lines)


func press(id: String) -> bool:
	if not available:
		return false
	var direction := 1 if id.ends_with("+") else -1
	match id:
		"catalog":
			if not match_data.has("milliohm") and not match_data.has("charge"):
				return false
			match_data.erase("milliohm")
			match_data.erase("charge")
		"milliohm+", "milliohm-", "charge+", "charge-":
			var key := id.left(-1)
			var fallback := _catalog_milliohm if key == "milliohm" else 100.
			var old: float = match_data.get(key, fallback)
			# A catalog estimate can be fractional, such as 19.5 mΩ.
			var value := floori(old)+1 if direction > 0 else ceili(old)-1
			var limits: Array = MatchData.LIMITS[key]
			if value < limits[0] or value > limits[1]:
				return false
			if value == fallback and not _saved.has(key):
				match_data.erase(key)
			else:
				match_data[key] = value
		"warn+", "warn-":
			if warn+direction < critical or warn+direction > 500:
				return false
			warn += direction
		"critical+", "critical-":
			# The adapter checks the active firmware's saved maximum at apply.
			if critical+direction < 100 or critical+direction > warn:
				return false
			critical += direction
		_:
			return false
	pack_dirty = match_data != _saved
	dirty = pack_dirty or warn != _warn or critical != _critical
	return true


func voltage_at(amps: float) -> float:
	# Flight.hpp openCircuit and initial bus resistance, before polarization.
	if not available:
		return 0.
	var soc: float = match_data.get("charge", 100) * .01
	var cell := 3.60+(soc-.10)*.45 if soc < .80 else 3.915+(soc-.80)*1.425
	var ohm: float = match_data.get("milliohm", _catalog_milliohm) * .001
	return _cells*cell - amps*ohm*(.82+.30*(1.-soc)*(1.-soc))


func _voltage_row(d, x, y, wide, title: String, volts: float) -> void:
	var cell := volts / _cells
	var state := "Above warning"
	var tint := HEALTHY
	if cell <= critical*.01:
		state = "Critical range"
		tint = CRITICAL
	elif cell <= warn*.01:
		state = "Warning range"
		tint = LOW
	var width = wide-485
	var scale := maxf(4.3, warn*.01)
	d.label(title, x, y+7, 20, d.WHITE, d.BOLD)
	d.tile(x+123, y-5, width, 10, Color("ffffff21"))
	d.tile(x+123, y-5, width*cell/scale, 10, tint)
	for limit in [critical, warn]:
		var at = x+123+width*limit*.01/scale
		d.line(at, y-10, at, y+10, d.INK, 4.)
		d.line(at, y-10, at, y+10, CRITICAL if limit == critical else LOW, 2.)
	d.label("%.2f V" % volts, x+wide-248, y+7, 20, d.WHITE, d.MONO, 2)
	d.label("%.2f V/cell" % cell, x+wide-127, y+7, 17, d.MUTED, d.BODY, 2)
	d.label(state, x+wide, y+7, 17, tint, d.BOLD, 2, 120)


func draw(d, x, y, wide) -> void:
	if not available:
		d.marker(x, y+22, "BATTERY    /    UNAVAILABLE")
		d.label("Close the App link and open an active virtual Betaflight profile.", x, y+85, 22, d.WHITE, d.BODY, 0, wide)
		return
	var half: float = wide*.5-28.
	var right = x+wide-half
	var charge: int = match_data.get("charge", 100)
	var resistance: float = match_data.get("milliohm", _catalog_milliohm)
	var defaults := not match_data.has("charge") and not match_data.has("milliohm")
	d.marker(x, y+26, "%dS  /  %d mAh" % [_cells, roundi(_capacity)])
	d.button(x+half-152, y, 152, 44, "t/power/catalog", "Reset pack", false, defaults)
	d.line(x+wide*.5, y, x+wide*.5, y+236)
	d.marker(right, y+26, "BETAFLIGHT    /    PER CELL")
	var controls := minf(226., half*.5)
	d.label("Start charge", x, y+98, 22, d.WHITE, d.BOLD)
	d.stepper(x+half-controls, y+91, controls, "t/power/charge", "%d %%" % charge)
	d.label("%.0f mAh available at each reset" % (_capacity*charge*.01), x, y+133, 18, d.MUTED, d.BODY, 0, half)
	d.label("Resistance", x, y+191, 22, d.WHITE, d.BOLD)
	d.stepper(x+half-controls, y+184, controls, "t/power/milliohm", "%s mΩ" % str(snappedf(resistance,.1)))
	var source := "Entered" if match_data.has("milliohm") else "Catalog"
	d.label(source+" estimate for the whole pack and leads", x, y+226, 18, d.MUTED, d.BODY, 0, half)
	d.label("Warning", right, y+98, 22, d.WHITE, d.BOLD)
	d.stepper(x+wide-controls, y+91, controls, "t/power/warn", "%.2f V" % (warn*.01))
	d.label("%.2f V pack   /   Low battery" % (_cells*warn*.01), right, y+133, 18, LOW, d.BODY, 0, half)
	d.label("Critical", right, y+191, 22, d.WHITE, d.BOLD)
	d.stepper(x+wide-controls, y+184, controls, "t/power/critical", "%.2f V" % (critical*.01))
	d.label("%.2f V pack   /   Keep below the saved cell maximum" % (_cells*critical*.01), right, y+226, 18, CRITICAL, d.BODY, 0, half)
	d.line(x, y+260, x+wide, y+260)
	var rest := voltage_at(0.)
	var load := voltage_at(LOAD_AMPS)
	d.marker(x, y+300, "ESTIMATED VOLTAGE AT RESET")
	d.label("%.2f V DROP AT %d A" % [rest-load, int(LOAD_AMPS)], x+wide, y+300, 16, d.MUTED, d.MONO, 2)
	_voltage_row(d, x, y+352, wide, "No load", rest)
	_voltage_row(d, x, y+405, wide, "At %d A" % int(LOAD_AMPS), load)
	d.label("The controller filters voltage in flight. Hardware sensor calibration is unavailable.", x, y+465, 18, d.MUTED, d.BODY, 0, wide)
