extends SceneTree

## Synthetic fixture only. Run through matching.py with a fresh user folder.

const Profiles := preload("res://Profiles.gd")
const Match := preload("res://aircraft/Match.gd")
const Parts := preload("res://catalog/Catalog.gd")
const FIRST := {"grams": 730, "milliohm": 31, "charge": 65}
const SECOND := {"grams": 590, "charge": 90}
const SWITCHES := {"angle": 1500, "horizon": 2000}
const OFF := {"angle": 0, "horizon": 0}
var checks := 0
var failures := 0


func expect(ok: bool, label: String) -> bool:
	checks += 1
	if not ok:
		failures += 1
		print("MATCH_FAIL ", label)
	return ok


func write_file(path: String, text: String) -> void:
	var f := FileAccess.open(path, FileAccess.WRITE)
	if not expect(f != null, "write fixture " + path):
		return
	f.store_string(text)
	f.close()


func validation() -> void:
	for raw in [null, 0, 450.0, "bad", true, [], [FIRST], Vector3.ZERO, {}, {"extra": 25}]:
		expect(Match.normalize(raw).is_empty(), "invalid dictionary")
	for key in Match.LIMITS:
		var low: int = Match.LIMITS[key][0]
		var high: int = Match.LIMITS[key][1]
		var expected := FIRST.duplicate()
		expected.erase(key)
		var mixed := FIRST.duplicate()
		mixed["extra"] = 456
		for bad in [null, false, true, "", str(low), [], {}, NAN, INF, -INF, -1e40, 1e40,
				low - 1, high + 1, low + 0.01, high - 0.001]:
			mixed[key] = bad
			expect(Match.normalize(mixed) == expected, "bad " + key + " isolated")
		for n in range(low, high + 1):
			mixed[key] = float(n)
			expected[key] = n
			var data := Match.normalize(mixed)
			expect(data == expected and typeof(data[key]) == TYPE_INT, key + " in range")
	expect(Match.normalize(JSON.parse_string(JSON.stringify(FIRST))) == FIRST, "JSON round trip")


func assembly() -> void:
	var stock := Parts.spec({})
	expect(stock.grams == 670 and not stock.has("soc"), "stock K5 reference")
	expect(Match.spec({}) == stock and Match.spec({"parts": null}) == stock, "missing parts")
	for slot in Parts.slots():
		for item in Parts.options(slot):
			var ids := Parts.change({}, slot, item.id)
			var base := Parts.spec(ids)
			var craft := {"parts": ids, "match_data": {}}
			expect(Match.spec(craft) == base, item.id + " unmodified")
			craft.match_data = {"grams": 35, "charge": "90", "milliohm": 1.5}
			expect(Match.spec(craft) == base, item.id + " rejected fields")
			for grams in [250, 735, 1800]:
				craft.match_data = {"grams": grams}
				var before := craft.duplicate(true)
				var changed := Match.spec(craft)
				var reference := base.duplicate(true)
				reference.grams = float(grams)
				reference.mass_kg = grams * 0.001
				for axis in 3:
					reference.inertia[axis] = clampf(base.inertia[axis] * grams / base.grams, 0.00005, 0.05)
				expect(changed.inertia.is_equal_approx(reference.inertia), "body moments " + item.id)
				# Compare every other field, including rotor inertia, CG, drag and compatibility.
				reference.inertia = changed.inertia
				expect(changed == reference and craft == before, "only mass and inertia " + item.id)
				changed.selection.clear()
				changed.placements.clear()
				expect(craft == before and Parts.spec(ids) == base, "independent result " + item.id)
	var battery := Parts.change({}, "battery", "p1550")
	var fractional := Match.spec({"parts": battery, "match_data": {"charge": 10}})
	expect(fractional.resistance_ohm == 0.0195 and fractional.soc == 0.1, "retain fractional resistance")
	for resistance in [3, 31, 100]:
		for level in [10, 65, 100]:
			var data := {"milliohm": resistance, "charge": level}
			var expected := stock.duplicate(true)
			expected.resistance_ohm = resistance / 1000.0
			expected.soc = level / 100.0
			expect(Match.spec({"match_data": data}) == expected, "pack units and independent settings")


func legacy() -> void:
	var p := Profiles.new("user://legacy.json")
	var row: Dictionary = p.active().duplicate(true)
	# The 0.4.3 format has none of the optional 0.5 fields.
	row.erase("match_data")
	row.erase("motor_limit")
	row.erase("mode_ranges")
	# Pin the old on-disk options. Current defaults include optional settings
	# that older builds never wrote, even with their default values.
	var legacy := {
		"input":"keys", "radio":"", "pad":"apron", "volume":55, "sticks":true, "osd":true,
		"video_fx":true, "lens":true, "latency":false, "wind":0, "quality":1, "limit":165,
		"fullscreen":false, "custom_delay":false, "video_ms":0, "input_ms":0,
		"fps":false, "active":"k5", "launches":0
	}
	var body := JSON.stringify({"version": 1, "airframes": [row], "options": legacy}, "\t")
	row.name = "Earlier"
	var previous := JSON.stringify({"version": 1, "airframes": [row], "options": legacy}, "\t")
	write_file(p.file_path, body)
	write_file(p.file_path + ".bak", previous)
	expect(p.restore() and p.active().match_data == {}, "pre-match aircraft defaults")
	expect(p.active().motor_limit == 100 and p.active().mode_ranges == OFF, "legacy controller defaults")
	expect(is_same(p.global_settings.get("infinite_battery"), false), "legacy battery drains by default")
	expect(p.store() and FileAccess.get_file_as_string(p.file_path) == body, "unchanged v1 bytes")
	expect(FileAccess.get_file_as_string(p.file_path + ".bak") == previous, "preserve distinct backup")

	row.match_data = {"grams": 620, "milliohm": 0, "charge": [63], "unrecognized": 89}
	row.motor_limit = 49
	row.mode_ranges = {"angle": 1500, "horizon": 1500}
	var other := row.duplicate(true)
	other.id = "k6"
	other.match_data = "invalid"
	var encoded := {"version": 1, "airframes": [row, other], "options": p.global_settings}
	write_file(p.file_path, JSON.stringify(encoded))
	if not expect(p.restore() and p.airframes.size() == 2, "bad optional data retains both airframes"):
		return
	expect(p.active().match_data == {"grams": 620} and p.airframes[1].match_data == {}, "per-field recovery")
	expect(p.active().motor_limit == 100 and p.active().mode_ranges == OFF, "bad controller data ignored")
	p.airframes[1].match_data = {"charge": 58, "grams": INF, "other": true}
	expect(p.store() and p.restore(), "save valid fields only")
	expect(p.airframes[1].match_data == {"charge": 58}, "clean settings after reload")
	p.airframes[1].match_data.clear()
	expect(p.store(), "clear per-aircraft settings")
	var saved = JSON.parse_string(FileAccess.get_file_as_string(p.file_path))
	expect(not saved.airframes[1].has("match_data"), "empty settings omitted")
	expect(saved.airframes[0].match_data == {"grams": 620.0}, "other settings preserved")
	expect(not saved.airframes[0].has("motor_limit") and not saved.airframes[0].has("mode_ranges"),
			"invalid settings omitted on save")


func write_hangar() -> void:
	var p := Profiles.new()
	p.active().controller = "acro"
	p.active().match_data = FIRST.duplicate()
	p.active().motor_limit = 75
	p.active().mode_ranges = SWITCHES.duplicate()
	if not expect(p.store() and p.begin_copy(), "save and duplicate"):
		return
	expect(p.active().match_data == FIRST, "copy inherits active settings")
	expect(p.active().motor_limit == 75 and p.active().mode_ranges == SWITCHES, "copy inherits controller settings")
	p.active().match_data.grams = 777
	p.active().motor_limit = 85
	p.active().mode_ranges.angle = 0
	expect(p.airframes[0].match_data == FIRST and not p.store(), "pending copy isolated")
	p.abort_copy()
	expect(p.active().match_data == FIRST and p.index == 0, "rollback")
	expect(p.active().motor_limit == 75 and p.active().mode_ranges == SWITCHES, "copy edits isolated")
	if not expect(p.begin_copy(true), "fresh controller copy"):
		return
	expect(p.active().match_data == FIRST, "fresh controller retains matching")
	expect(p.active().motor_limit == 100 and p.active().mode_ranges == OFF, "fresh controller resets settings")
	p.active().match_data = SECOND.duplicate()
	expect(p.commit_copy() and p.active().match_data == SECOND, "save copy for restart")
	expect(p.airframes[0].match_data == FIRST and p.index == 1, "keep source after commit")
	var saved = JSON.parse_string(FileAccess.get_file_as_string(p.file_path))
	# Unnormalized JSON dictionaries contain floats even for integral values.
	expect(saved.airframes[0].get("motor_limit") == 75 and
			saved.airframes[0].get("mode_ranges") == {"angle": 1500.0, "horizon": 2000.0},
			"nondefault settings stored")
	expect(not saved.airframes[1].has("motor_limit") and not saved.airframes[1].has("mode_ranges"),
			"default controller settings omitted")


func read_hangar() -> void:
	var p := Profiles.new()
	if not expect(p.restore() and p.allow_write and p.airframes.size() == 2, "fresh process restore"):
		return
	var backup: String = p.file_path + ".bak"
	var previous := FileAccess.get_file_as_string(backup)
	if not expect(p.index == 1 and p.active().match_data == SECOND, "selected aircraft restored"):
		return
	if not expect(p.airframes[0].match_data == FIRST, "source restored"):
		return
	expect(p.airframes[0].motor_limit == 75 and p.airframes[0].mode_ranges == SWITCHES, "source controller restored")
	expect(p.active().motor_limit == 100 and p.active().mode_ranges == OFF, "fresh controller remains at defaults")
	expect(p.store() and FileAccess.get_file_as_string(backup) == previous, "restart keeps previous copy")
	var spec := Match.spec(p.airframes[0])
	expect(spec.grams == 730 and spec.mass_kg == 0.73 and spec.soc == 0.65 and spec.resistance_ohm == 0.031,
			"restored units")
	expect(Match.spec(p.active()).resistance_ohm == Parts.spec({}).resistance_ohm, "no inherited override")
	var current := FileAccess.get_file_as_string(p.file_path)
	expect(DirAccess.make_dir_absolute(p.file_path + ".new") == OK, "block pending save")
	if not expect(p.begin_copy(), "prepare blocked copy"):
		return
	p.active().match_data.clear()
	expect(not p.commit_copy() and p.active().match_data == SECOND and p.index == 1, "blocked save rollback")
	expect(FileAccess.get_file_as_string(p.file_path) == current and FileAccess.get_file_as_string(backup) == previous,
			"blocked save leaves both generations intact")
	expect(DirAccess.rename_absolute(p.file_path + ".new", p.file_path + ".blocked") == OK, "unblock")
	write_file(p.file_path, '{"version":1,"airframes":[')
	expect(p.restore() and not p.valid_primary and p.valid_backup, "recover previous aircraft")
	expect(p.active().match_data == FIRST and p.store(), "match settings survive repaired primary")
	expect(p.active().motor_limit == 75 and p.active().mode_ranges == SWITCHES, "controller settings recovered")
	expect(FileAccess.get_file_as_string(backup) == previous and p.restore(), "preserve backup after recovery")
	write_file(backup, '{"version":2}')
	expect(not p.restore() and p.newer_schema and not p.store(), "newer backup remains read only")
	expect(FileAccess.get_file_as_string(backup) == '{"version":2}', "future bytes retained")


func _initialize() -> void:
	var phase := OS.get_environment("KILN_MATCH_PHASE")
	var actual := OS.get_user_data_dir().simplify_path()
	var expected := OS.get_environment("KILN_MATCH_ROOT").simplify_path()
	var scratch := ProjectSettings.globalize_path("res://..").simplify_path()
	var sandbox := scratch.path_join("APPDATA").path_join("MatchFixture")
	if DisplayServer.get_name() != "headless" or actual != expected or actual != sandbox \
			or phase not in ["save", "read"]:
		print("MATCH_FAIL Use matching.py with isolated pilot storage.")
		quit(8)
		return
	if phase == "save":
		if not DirAccess.get_files_at("user://").is_empty() or not DirAccess.get_directories_at("user://").is_empty():
			print("MATCH_FAIL A fresh fixture is required.")
			quit(8)
			return
		validation()
		assembly()
		legacy()
		write_hangar()
	else:
		read_hangar()
	print("MATCH ", phase, " ", "PASS " if failures == 0 else "FAIL ", checks, " checks, ", failures, " failed")
	quit(int(failures > 0))
