extends SceneTree
## Headless verification suite for Kiln FPV 1.5c: Wind & Turbulence Controls
## (game/world/WindConfig.gd, Profiles.gd, KilnCore).
## Moving Chase Targets were removed from 1.5 (deferred to 3.0); this suite also
## checks that saves from 1.5 previews carrying a "chase" option still load.

const World := preload("res://site/World.gd")
const Profiles := preload("res://Profiles.gd")
const Match := preload("res://aircraft/Match.gd")
const WindConfig := preload("res://world/WindConfig.gd")

var checks: int = 0
var failures: int = 0

func expect(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		print("DYNAMIC_WORLD_FAIL ", label)

func _init() -> void:
	_test_chase_removed()
	_test_wind_config()
	_test_kiln_core_wind_physics()
	_test_profiles_roundtrip()
	print("DYNAMIC_WORLD_CHECK %d/%d %s" % [checks - failures, checks, "PASS" if failures == 0 else "FAIL"])
	quit(0 if failures == 0 else 1)

func _test_chase_removed() -> void:
	expect(not FileAccess.file_exists("res://world/ChasePaths.gd"), "ChasePaths.gd removed from 1.5")
	expect(not FileAccess.file_exists("res://world/ChaseWorld.gd"), "ChaseWorld.gd removed from 1.5")
	for path in ["res://Main.gd", "res://Deck.gd"]:
		var src: String = FileAccess.get_file_as_string(path)
		expect(not src.is_empty(), path + " readable")
		expect(not src.contains("ChaseWorld") and not src.contains("ChasePaths") and not src.contains("chase_world"),
			path + " has no chase target wiring")
		expect(not src.contains("Chase targets") and not src.contains("CHASE %s"), path + " has no chase target UI")
	var deck: String = FileAccess.get_file_as_string("res://Deck.gd")
	var maps: String = FileAccess.get_file_as_string("res://Map.gd")
	for row in ['["Wind","wind"', '["Wind heading","wind_dir"', '["Turbulence","wind_gust"']:
		expect(maps.contains(row) and not deck.contains(row), "Maps only: " + row)

func _test_wind_config() -> void:
	# Calm (preset 0) MUST always be exact zero wind and zero turbulence
	for loc in range(World.KEYS.size()):
		for d in range(WindConfig.DIR_COUNT):
			for g in range(WindConfig.GUST_COUNT):
				var env: Dictionary = WindConfig.compute(0, d, g, loc)
				if (env["wind"] as Vector3) != Vector3.ZERO or float(env["gust"]) != 0.0 or bool(env["active"]):
					expect(false, "Calm must always emit exact zero wind/gust")
					return
	expect(true, "Calm (preset 0) emits exact Vector3.ZERO and 0.0 gust across all maps/dirs/gusts")

	# Check cardinal headings
	var north: Dictionary = WindConfig.compute(2, 1, 0, 0)
	var east: Dictionary = WindConfig.compute(2, 3, 0, 0)
	var south: Dictionary = WindConfig.compute(2, 5, 0, 0)
	var west: Dictionary = WindConfig.compute(2, 7, 0, 0)
	expect((north["wind"] as Vector3).z < -5.0 and absf((north["wind"] as Vector3).x) < 0.01, "North wind points -Z")
	expect((east["wind"] as Vector3).x > 5.0 and absf((east["wind"] as Vector3).z) < 0.01, "East wind points +X")
	expect((south["wind"] as Vector3).z > 5.0 and absf((south["wind"] as Vector3).x) < 0.01, "South wind points +Z")
	expect((west["wind"] as Vector3).x < -5.0 and absf((west["wind"] as Vector3).z) < 0.01, "West wind points -X")

	# Check gust overrides and bounds
	var smooth: Dictionary = WindConfig.compute(3, 3, 1, 0)
	var mod: Dictionary = WindConfig.compute(3, 3, 2, 0)
	var heavy: Dictionary = WindConfig.compute(3, 3, 3, 0)
	expect(float(smooth["gust"]) == 0.0 and float(mod["gust"]) == 1.2 and float(heavy["gust"]) == 2.6, "Gust presets map to 0.0 / 1.2 / 2.6 m/s")
	expect(WindConfig.dir_label(0, 0).begins_with("Map ("), "Map heading label formats prevailing compass sector")

func _run_hover(spec: Dictionary) -> Vector3:
	var core: KilnCore = KilnCore.new()
	core.configure(spec)
	core.reset(Vector3(0.0, 0.066, 0.0), 0.0)
	for _i in range(40):
		core.tick(0.01, Vector4.ZERO, false, false)
	for _i in range(12):
		core.tick(0.01, Vector4.ZERO, true, false)
	for _i in range(120):
		core.tick(0.01, Vector4(0.0, 0.0, 0.0, 0.34), true, false)
	var t: Dictionary = core.telemetry()
	return t["p"]

func _test_kiln_core_wind_physics() -> void:
	var p: RefCounted = Profiles.new("user://unused_wind_physics.json")
	var base_spec: Dictionary = Match.spec(p.active())
	base_spec["wind"] = Vector3.ZERO
	base_spec["gust"] = 0.0
	var p_ref: Vector3 = _run_hover(base_spec)

	var calm_spec: Dictionary = Match.spec(p.active())
	WindConfig.apply(p.global_settings, 0, calm_spec)
	var p_calm: Vector3 = _run_hover(calm_spec)
	var calm_drift: float = p_ref.distance_to(p_calm)
	expect(calm_drift == 0.0, "Zero-wind baseline is bit-identical (drift=%.9f m)" % calm_drift)

	var windy_pilot: Dictionary = p.global_settings.duplicate()
	windy_pilot["wind"] = 3
	windy_pilot["wind_dir"] = 3 # East (+X)
	windy_pilot["wind_gust"] = 3 # Heavy turbulence
	var windy_spec: Dictionary = Match.spec(p.active())
	WindConfig.apply(windy_pilot, 0, windy_spec)
	var p_windy: Vector3 = _run_hover(windy_spec)
	var dx: float = p_windy.x - p_calm.x
	expect(dx > 0.5, "Strong East wind produces measurable +X drift (dx=%.3f m)" % dx)

func _write(path: String, body: String) -> bool:
	var f: FileAccess = FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		return false
	f.store_string(body)
	f.close()
	return true

func _test_profiles_roundtrip() -> void:
	var defs: Dictionary = Profiles.DEFAULT_OPTIONS
	expect(int(defs["wind"]) == 0 and int(defs.get("wind_dir", 0)) == 0 and int(defs.get("wind_gust", 0)) == 0,
		"DEFAULT_OPTIONS defaults wind/wind_dir/wind_gust to 0")

	var scratch_path: String = OS.get_environment("KILN_WORLD_TEST_PROFILE")
	if scratch_path.is_empty():
		scratch_path = "user://dynamic_world_test_hangar.json"

	# 1. Legacy save without new keys loads with 0 defaults
	expect(_write(scratch_path, '{"version":1,"options":{"wind":2},"airframes":[{"id":"k5","parts":{}}]}'), "open scratch profile for legacy test")
	var p1: RefCounted = Profiles.new(scratch_path)
	p1.restore()
	expect(int(p1.global_settings["wind"]) == 2 and int(p1.global_settings.get("wind_dir", 0)) == 0 and int(p1.global_settings.get("wind_gust", 0)) == 0,
		"Legacy save preserves wind=2 and defaults wind_dir/wind_gust to 0")

	# 2. Save and reload custom wind values
	p1.global_settings["wind"] = 3
	p1.global_settings["wind_dir"] = 5
	p1.global_settings["wind_gust"] = 2
	expect(p1.store(), "Store updated wind options")
	var p2: RefCounted = Profiles.new(scratch_path)
	p2.restore()
	expect(int(p2.global_settings["wind"]) == 3 and int(p2.global_settings["wind_dir"]) == 5 and int(p2.global_settings["wind_gust"]) == 2,
		"Custom wind/wind_dir/wind_gust round-trip cleanly")

	# 3. Out-of-range values clamp cleanly
	expect(_write(scratch_path, '{"version":1,"options":{"wind":99,"wind_dir":-4,"wind_gust":9},"airframes":[{"id":"k5","parts":{}}]}'), "write out-of-range save")
	var p3: RefCounted = Profiles.new(scratch_path)
	p3.restore()
	expect(int(p3.global_settings["wind"]) == 3 and int(p3.global_settings.get("wind_dir", 0)) == 0 and int(p3.global_settings.get("wind_gust", 0)) == 3,
		"Out-of-range wind values clamp cleanly")

	# 4. Saves written by 1.5 previews with a retired "chase" option load cleanly
	var legacy_chase: Array = [
		['{"version":1,"options":{"wind":2,"wind_dir":3,"wind_gust":1,"chase":3},"airframes":[{"id":"k5","parts":{}}]}', 2, 3, 1],
		['{"version":1,"options":{"wind":1,"chase":0},"airframes":[{"id":"k5","parts":{}}]}', 1, 0, 0],
		['{"version":1,"options":{"wind":3,"wind_gust":2,"chase":12},"airframes":[{"id":"k5","parts":{}}]}', 3, 0, 2],
		['{"version":1,"options":{"wind":2,"chase":"fast"},"airframes":[{"id":"k5","parts":{}}]}', 2, 0, 0],
		['{"version":1,"options":{"wind":2,"chase":null},"airframes":[{"id":"k5","parts":{}}]}', 2, 0, 0],
		['{"version":1,"options":{"wind":2,"chase":{"nested":true}},"airframes":[{"id":"k5","parts":{}}]}', 2, 0, 0],
	]
	for row in legacy_chase:
		expect(_write(scratch_path, str(row[0])), "write preview save with chase option")
		var pc: RefCounted = Profiles.new(scratch_path)
		pc.restore()
		expect(pc.valid_primary, "Preview save with chase loads as a valid primary: " + str(row[0]))
		expect(str(pc.warning).is_empty(), "Preview save with chase loads without warning: " + str(row[0]))
		expect(pc.airframes.size() == 1 and str(pc.active().id) == "k5", "Preview save with chase keeps its airframe")
		expect(int(pc.global_settings["wind"]) == int(row[1]) and int(pc.global_settings.get("wind_dir", 0)) == int(row[2])
			and int(pc.global_settings.get("wind_gust", 0)) == int(row[3]),
			"Preview save with chase keeps wind/wind_dir/wind_gust: " + str(row[0]))
		expect(not pc.global_settings.has("chase"), "Retired chase option is not kept in memory")
		expect(pc.store(), "Re-saving a preview save with chase succeeds")
		var saved: Variant = JSON.parse_string(FileAccess.get_file_as_string(scratch_path))
		expect(typeof(saved) == TYPE_DICTIONARY and not (saved["options"] as Dictionary).has("chase"),
			"Re-saved hangar drops the retired chase option")
		expect(typeof(saved) == TYPE_DICTIONARY and int((saved["options"] as Dictionary).get("wind", 0)) == int(row[1]),
			"Re-saved hangar keeps wind")
		var pr: RefCounted = Profiles.new(scratch_path)
		pr.restore()
		expect(pr.valid_primary and int(pr.global_settings["wind"]) == int(row[1]), "Re-saved hangar reloads cleanly")

	for suffix in ["", ".bak", ".new", ".bak.new"]:
		var abs_path: String = ProjectSettings.globalize_path(scratch_path + suffix)
		if FileAccess.file_exists(abs_path):
			DirAccess.remove_absolute(abs_path)
