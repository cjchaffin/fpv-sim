extends SceneTree
## Synthetic hangar and virtual firmware only. See docs/Presets.md.

const Presets := preload("res://aircraft/Presets.gd")
const Profiles := preload("res://Profiles.gd")
const Catalog := preload("res://catalog/Catalog.gd")
const EXPECTED = {
	"cinematic": [Vector3i(8,8,6), Vector3i(38,38,28), Vector3i(38,38,32)],
	"freestyle": [Vector3i(14,14,12), Vector3i(82,82,58), Vector3i(30,30,24)],
	"race": [Vector3i(22,22,17), Vector3i(68,68,52), Vector3i(8,8,8)],
}
const RATES = ["rate_profile", "type", "rc_rate", "srate", "expo", "limit"]
const KEEP = ["pid_profile", "p", "i", "d", "f", "warn", "critical", "vbat_pos", "warnings_pos", "hd", "props_out"]
var core: Object
var saves := Profiles.new()
var checks := 0
var failures := 0


func check(ok: bool, message: String) -> bool:
	checks += 1
	if not ok:
		failures += 1
		printerr("PRESETS FAIL ", message)
	return ok


func selections(fc: Dictionary) -> void:
	for bad in ["", "unknown", "race/1", "Race", "race\nset p_pitch = 1"]:
		check(Presets.title(bad).is_empty() and Presets.script(bad, fc).is_empty(), "unknown preset")
	for bad in [null, -1, 4, 1.0, true, "1", "0\nprofile 2"]:
		check(Presets.script("race", fc.merged({"rate_profile":bad}, true)).is_empty(), "bad index")
	for bad in [{}, {"active":true,"port":0}, fc.merged({"active":false}, true),
			fc.merged({"active":1}, true), fc.merged({"port":5761}, true), fc.merged({"port":false}, true)]:
		check(Presets.script("race", bad).is_empty(), "inactive or linked")
	for id in EXPECTED:
		check(Presets.title(id) == id.capitalize(), "title")
		for index in 4:
			var commands := Presets.script(id, fc.merged({"rate_profile":index}, true))
			check(commands.begins_with("rateprofile %d\nset rates_type = ACTUAL\n" % index), "active profile")
			check(commands.split("\n").size() == 11, "exact command count")


func images(folder: String) -> Dictionary:
	var result := {}
	for name in DirAccess.get_files_at(folder):
		result[name] = FileAccess.get_sha256(folder.path_join(name))
	return result


func same(a: Dictionary, b: Dictionary, keys: Array, message: String) -> void:
	for key in keys:
		check(a.has(key) and a[key] == b.get(key), message+" "+key)


func response(stick: Vector4, axis: int) -> Vector2:
	core.reset(Vector3(0, 40, 0), 0.)
	for i in 60:
		core.tick(.01, Vector4.ZERO, false, false)
	for i in 12:
		core.tick(.01, Vector4.ZERO, true, false)
	for i in 15:
		core.tick(.01, stick, true, false)
	var t: Dictionary = core.telemetry()
	check(t.firmware and t.armed and t.tick == 870 and t.drops == 0, "virtual rate sample")
	core.reset(Vector3.ZERO, 0.)
	return Vector2(t.target[axis], t.rates[axis])


func run() -> void:
	core.configure(Catalog.spec({}))
	var source: String = saves.directory()
	var stock: Dictionary = core.controller("open", source, 1)
	if not check(stock.ok and stock.active and stock.port == 0 and stock.clients == 0, "offline controller"):
		return
	selections(stock)
	# Start with a different family, unequal PID and rate selectors and a custom axis limit.
	var seed := "profile 1\nset p_roll = 42\nrateprofile 2\nset rates_type = BETAFLIGHT\n" \
		+ "set roll_rc_rate = 216\nset yaw_rate_limit = 450\nset vbat_warning_cell_voltage = 354"
	var original: Dictionary = core.controller("apply", seed, 0)
	if not check(original.ok and original.type == 0 and original.rate_profile == 2 and original.pid_profile == 1, "source setup"):
		return
	saves.active().firmware_seen = true
	if not check(saves.store(), "synthetic hangar"):
		return
	core.controller("close", "", 0)
	var before := images(source)
	if not check(before.has("controller.eeprom") and before["controller.eeprom"] != "", "source image"):
		return
	var quarter := {}
	var copies := {}
	for id in EXPECTED:
		saves.index = 0
		saves.global_settings.active = saves.active().id
		var fc: Dictionary = core.controller("open", source, 1)
		var commands := Presets.script(id, fc)
		var preview: Dictionary = core.controller("preview", commands, 0)
		if not check(preview.ok and preview.report.begins_with("11 to apply, 0 to translate, 0 skipped, 0 hardware-specific\n"), id+" preview"):
			return
		same(preview, original, RATES+KEEP, "preview changed")
		core.controller("close", "", 0)
		check(images(source) == before, "preview preserved source files")
		if not check(saves.begin_copy() and source != saves.directory(), "separate copy"):
			return
		var copy: String = saves.directory()
		check(images(copy) == before, "copied images")
		fc = core.controller("open", copy, 1)
		if not check(fc.ok and fc.active and fc.port == 0 and fc.clients == 0, "open copy"):
			return
		fc = core.controller("apply", commands, 0)
		if not check(fc.ok and fc.report.begins_with("11 applied, 0 translated, 0 skipped, 0 hardware-specific\n"), id+" apply"):
			return
		if not check(saves.commit_copy(), "save copy"):
			return
		core.controller("close", "", 0)
		var loaded: Dictionary = core.controller("open", copy, 1)
		if not check(loaded.ok and loaded.type == 3 and loaded.rate_profile == 2, "saved Actual Rates"):
			return
		same(loaded, fc, RATES+KEEP, "restart changed")
		same(loaded, original, KEEP+["limit"], "preset changed")
		check([loaded.rc_rate, loaded.srate, loaded.expo] == EXPECTED[id], id+" all nine fields")
		quarter[id] = response(Vector4(.25, 0, 0, .34), 0)
		var full := response(Vector4(1, 0, 0, .34), 0)
		var yaw := response(Vector4(0, 0, 1, .34), 2)
		check(absf(full.x-loaded.srate.x*10.) < .1, id+" full roll")
		check(absf(yaw.x-minf(450., loaded.srate.z*10.)) < .1, id+" saved yaw cap")
		print("%s   roll request / response at 25%% %s and 100%% %s, full yaw %.3f deg/s" %
			[id, quarter[id], full, yaw.x])
		var other: Dictionary = core.controller("apply", "rateprofile 0", 0)
		check(other.ok, "select untouched profile")
		same(other, stock, RATES, "other profile changed")
		var restored: Dictionary = core.controller("apply", "rateprofile 2", 0)
		check(restored.ok, "restore selected profile")
		same(restored, loaded, RATES, "profile round trip")
		core.controller("close", "", 0)
		copies[id] = images(copy)
		check(images(source) == before, "original files after copy")
	for i in 2:
		check(quarter.cinematic[i] > 0. and quarter.cinematic[i]+10. < quarter.freestyle[i]
			and quarter.freestyle[i]+10. < quarter.race[i], "quarter-stick separation")
	if not check(saves.restore() and saves.airframes.size() == 4, "original plus three independent copies"):
		return
	for i in EXPECTED.size():
		var id: String = EXPECTED.keys()[i]
		check(images(saves.directory(i+1)) == copies[id], id+" retained after later copies")


func _initialize() -> void:
	var expected := OS.get_environment("KILN_PRESET_ROOT").replace("\\", "/").simplify_path()
	if DisplayServer.get_name() != "headless" or not ClassDB.class_exists("KilnCore") \
			or expected.get_file() != "PresetFixture" or expected != OS.get_user_data_dir().simplify_path() \
			or not DirAccess.get_files_at("user://").is_empty() or DirAccess.dir_exists_absolute("user://aircraft"):
		printerr("Stage a fresh isolated PresetFixture. See docs/Presets.md.")
		quit(2)
		return
	core = ClassDB.instantiate("KilnCore")
	run()
	core.controller("close", "", 0)
	print("PRESETS ", checks, " checks, ", "PASS" if not failures else "FAIL")
	quit(1 if failures else 0)
