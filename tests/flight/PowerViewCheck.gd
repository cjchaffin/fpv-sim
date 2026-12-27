extends SceneTree
## Native headless fixture with a private virtual Betaflight controller.
## See docs/Power-View.md. All commands and loads are synthetic.

const Power = preload("res://aircraft/PowerView.gd")
const MatchData = preload("res://aircraft/Match.gd")
const PROFILE := "user://power_fc"
const PHASES := [
	[false, 0., 100], [true, 0., 12], [true, .36, 70], [true, .70, 170],
	[true, .95, 140], [true, 0., 200], [false, 0., 100]
]
var core: Object
var checks := 0
var failures := 0


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		if failures < 10:
			printerr("POWER FAIL ", what)


func drafts(fc: Dictionary) -> void:
	var panel := Power.new()
	var aircraft := {"parts":{"battery":"p1550"}, "match_data":{"grams":733}}
	for invalid in [null, {}, {"active":false}, {"active":true,"port":0},
			fc.merged({"port":5761},true), fc.merged({"warn":true},true),
			fc.merged({"critical":99},true), fc.merged({"critical":355,"warn":350},true)]:
		panel.snapshot(invalid, aircraft)
		check(not panel.available and not panel.press("warn+") and panel.script().is_empty(), "inactive")
	panel.snapshot(fc, aircraft)
	check(panel.available and panel.matches(fc) and not panel.dirty, "valid controller")
	check(not panel.press("charge+") and not panel.press("other+"), "bounds and unknown actions")
	check(absf(panel.voltage_at(30.) - (25.2-.0195*.82*30.)) < .000001, "fractional catalog resistance")
	panel.press("milliohm-")
	check(panel.match_data.milliohm == 19 and panel.script().is_empty(), "round down")
	check(panel.press("catalog") and not panel.dirty, "restore catalog")
	panel.press("milliohm+")
	check(panel.match_data.milliohm == 20, "round up")
	panel.press("charge-")
	panel.press("warn+")
	check(panel.pack_dirty and panel.match_data.charge == 99, "draft only")
	check(aircraft.match_data == {"grams":733}, "aircraft untouched")
	panel.press("catalog")
	check(panel.match_data == aircraft.match_data and panel.dirty and not panel.pack_dirty, "mass and warning survive")
	check(panel.script() == "set vbat_warning_cell_voltage = %d" % (fc.warn+1), "warning only")
	panel.press("warn-")
	check(not panel.dirty and panel.script().is_empty(), "undo")
	for i in 250:
		panel.press("charge-")
		panel.press("milliohm+")
	check(panel.match_data == {"grams":733,"charge":10,"milliohm":250}, "pack limits")
	check(not panel.press("milliohm+") and not panel.press("charge-"), "upper resistance and lower charge")
	for i in 250:
		panel.press("milliohm-")
	check(panel.match_data.milliohm == 3 and not panel.press("milliohm-"), "lower resistance")
	panel.snapshot(fc, aircraft)
	for i in 500:
		panel.press("critical-")
		panel.press("warn-")
	check(panel.warn == 100 and panel.critical == 100 and not panel.press("critical+"), "ordered minimums")
	for i in 500:
		panel.press("warn+")
		panel.press("critical+")
	check(panel.warn == 500 and panel.critical == 500 and not panel.press("warn-"), "ordered maximums")
	var rejected: Dictionary = core.controller("apply", panel.script(), 0)
	check(not rejected.ok and rejected.warn == fc.warn and rejected.critical == fc.critical,
		"firmware protects its saved maximum")


func contains(cells: PackedByteArray, word: String) -> bool:
	# The raw OSD canvas can contain embedded zero glyphs.
	var pattern := word.to_ascii_buffer()
	var offset := cells.find(pattern[0])
	while offset >= 0:
		if cells.slice(offset, offset+pattern.size()) == pattern:
			return true
		offset = cells.find(pattern[0], offset+1)
	return false


func flight(panel, name: String, hold_charge := false) -> Dictionary:
	var spec := MatchData.spec({"parts":{}, "match_data":panel.match_data})
	if hold_charge:
		spec.infinite_battery = true
	core.configure(spec)
	core.reset(Vector3(0, .072+maxf(0.,spec.cg.y), 0), 0.)
	check(absf(core.telemetry().volts-panel.voltage_at(0.)) < .000001, "starting open circuit")
	var initial_soc: float = core.telemetry().soc
	var volts := []
	var states := []
	var warned := false
	var critical := false
	var cleared := true
	var elapsed := 0
	for phase in PHASES:
		for i in phase[2]:
			core.tick(.01, Vector4(0,0,0,phase[1]), phase[0], false)
			elapsed += 10
			if i % 5 == 4:
				var text: PackedByteArray = core.osd_cells()
				var low := contains(text, "LOW BATTERY")
				var land := contains(text, "LAND NOW")
				warned = warned or low
				critical = critical or land
				if elapsed >= 6000 and (low or land):
					cleared = false
		var s: Dictionary = core.telemetry()
		check(s.tick == elapsed and s.drops == 0 and s.armed == phase[0] and s.firmware, "schedule and arming")
		if hold_charge:
			check(s.mah == 0. and s.soc == initial_soc and s.amps > 0., "charge held with live current")
		volts.append(s.volts)
		states.append(core.firmware_state().battery)
	var end: Dictionary = core.telemetry()
	if not hold_charge:
		check(end.mah > 0. and end.soc < initial_soc, "native charge drains under load")
	check(is_equal_approx(end.soc, initial_soc - end.mah / spec.capacity_mah), "mAh agrees with remaining charge")
	check(states[0] == 0 and states[5] == 0 and states[6] == 0 and cleared, "low-load recovery")
	check(volts[4] < volts[3] and volts[5] > volts[4], "sag and recovery")
	print("%s. %.3f V idle, %.3f V at 70%%, %.3f V at 95%%, %.3f V at cut. States %s. Low %s, critical %s." %
		[name,volts[0],volts[3],volts[4],volts[5],states,warned,critical])
	return {"volts":volts, "states":states, "warned":warned, "critical":critical}


func low_pack() -> void:
	# Identical commands outlast a 10%-charged, 300 mAh synthetic pack.
	var spec := MatchData.spec({"parts":{}, "match_data":{"charge":10}})
	spec.capacity_mah = 300
	for option in [true, false, "true", 1]:
		spec.infinite_battery = option
		core.configure(spec)
		core.reset(Vector3(0, .072+maxf(0.,spec.cg.y), 0), 0.)
		var start: float = core.telemetry().soc
		check(is_equal_approx(start, .1), "partial starting charge")
		for i in 100:
			core.tick(.01, Vector4.ZERO, false, false)
		for i in 12:
			core.tick(.01, Vector4.ZERO, true, false)
		for i in 1000:
			core.tick(.01, Vector4(0,0,0,1), true, false)
		var s: Dictionary = core.telemetry()
		if is_same(option, true):
			check(s.armed and s.amps > 1. and s.soc == start and s.mah == 0., "testing beyond depletion")
		else:
			check(not s.armed and s.soc == 0. and is_equal_approx(s.mah, 30.), "empty interlock for %s" % var_to_str(option))


func run(path: String) -> void:
	core.clear_site()
	core.surface(PackedVector3Array([Vector3(-250,0,-250),Vector3(-250,0,250),
		Vector3(250,0,250),Vector3(250,0,-250)]), PackedInt32Array([0,1,2,0,2,3]), 6)
	check(core.bake() == 2, "flat pad")
	var fc: Dictionary = core.controller("open", path, 1)
	if not fc.ok or not fc.active or fc.port != 0 or fc.clients != 0:
		check(false, "isolated virtual Betaflight required")
		return
	drafts(fc)
	var panel := Power.new()
	panel.snapshot(fc, {"parts":{}})
	for i in 20:
		panel.press("charge-")
	for i in 31:
		panel.press("milliohm+")
	check(panel.match_data == {"charge":80,"milliohm":55} and panel.script().is_empty(), "pack only")
	var original := flight(panel, "55 mOhm, default alerts")
	for i in 25:
		panel.press("warn+")
	for i in 10:
		panel.press("critical+")
	check(panel.script() == "set vbat_warning_cell_voltage = 375\nset vbat_min_cell_voltage = 340", "alert pair")
	fc = core.controller("apply", panel.script(), 0)
	check(fc.ok and panel.matches(fc), "alert apply")
	var changed := flight(panel, "55 mOhm, edited alerts")
	check(changed.volts == original.volts, "threshold edits preserve bus trajectory")
	check(original.states[3] == 0 and changed.states[3] == 1 and changed.states[4] == 2, "alert states")
	check(changed.warned and changed.critical, "both OSD messages visible")
	var held := flight(panel, "55 mOhm, fixed starting charge", true)
	check(held.warned or held.critical, "live sag still triggers OSD alerts")
	check(flight(panel, "55 mOhm, drain restored") == changed, "normal trajectory after testing")
	core.controller("close", "", 0)
	fc = core.controller("open", path, 1)
	check(fc.ok and panel.matches(fc) and fc.clients == 0, "reopen saved thresholds")
	check(flight(panel, "55 mOhm, reopened") == changed, "repeat after restart")
	panel.press("catalog")
	for i in 20:
		panel.press("charge-")
	var stock := flight(panel, "24 mOhm, edited alerts")
	check(stock.volts[4] > changed.volts[4]+1. and stock.states[4] == 1 and not stock.critical,
		"lower resistance at the same input")
	low_pack()


func _initialize() -> void:
	var expected := OS.get_environment("KILN_POWER_ROOT").replace("\\","/").simplify_path()
	var path := ProjectSettings.globalize_path(PROFILE)
	if DisplayServer.get_name() != "headless" or not ClassDB.class_exists("KilnCore") \
			or expected.get_file() != "PowerFixture" or expected != OS.get_user_data_dir().simplify_path() \
			or DirAccess.dir_exists_absolute(path) or FileAccess.file_exists(path):
		printerr("Stage a fresh isolated PowerFixture. See docs/Power-View.md.")
		quit(2)
		return
	core = ClassDB.instantiate("KilnCore")
	run(path)
	core.controller("close", "", 0)
	print("POWER_VIEW ", checks, " checks, ", "PASS" if not failures else "FAIL")
	quit(1 if failures else 0)
