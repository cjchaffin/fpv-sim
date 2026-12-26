extends SceneTree
## Headless verification suite for Kiln FPV 1.5c:
## Moving Chase Targets (game/world/ChasePaths.gd, ChaseWorld.gd)
## and Wind & Turbulence Controls (game/world/WindConfig.gd, Profiles.gd, KilnCore).

const World := preload("res://site/World.gd")
const Boundary := preload("res://site/Boundary.gd")
const Profiles := preload("res://Profiles.gd")
const Match := preload("res://aircraft/Match.gd")
const WindConfig := preload("res://world/WindConfig.gd")
const ChasePaths := preload("res://world/ChasePaths.gd")
const ChaseWorld := preload("res://world/ChaseWorld.gd")

var checks: int = 0
var failures: int = 0

func expect(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		print("DYNAMIC_WORLD_FAIL ", label)

func _init() -> void:
	_test_chase_paths()
	_test_chase_world_runtime()
	_test_wind_config()
	_test_kiln_core_wind_physics()
	_test_profiles_roundtrip()
	print("DYNAMIC_WORLD_CHECK %d/%d %s" % [checks - failures, checks, "PASS" if failures == 0 else "FAIL"])
	quit(0 if failures == 0 else 1)

func _test_chase_paths() -> void:
	expect(ChasePaths.SPEED_COUNT == 4, "4 chase speed presets (Off/Slow/Medium/Fast)")
	expect(ChasePaths.speed_scale(0) == 0.0, "Off preset has 0 scale")
	expect(ChasePaths.speed_scale(1) > 0.0 and ChasePaths.speed_scale(1) < ChasePaths.speed_scale(2), "Slow < Medium")
	expect(ChasePaths.speed_scale(2) < ChasePaths.speed_scale(3), "Medium < Fast")

	for loc in range(World.KEYS.size()):
		var key: String = World.KEYS[loc]
		var lim: float = World.limit(loc)
		var defs: Array = ChasePaths.targets_for_location(loc)
		expect(defs.size() >= 2, key + " has >= 2 chase targets")

		for def in defs:
			var tid: String = str(def["id"])
			var p_slow: Dictionary = ChasePaths.evaluate(def, 5.0, 1)
			var p_med: Dictionary = ChasePaths.evaluate(def, 5.0, 2)
			var p_fast: Dictionary = ChasePaths.evaluate(def, 5.0, 3)
			expect(float(p_slow["speed"]) < float(p_med["speed"]) and float(p_med["speed"]) < float(p_fast["speed"]),
				tid + " speed increases monotonically with preset")

			var period: float = float(p_med["period"])
			expect(period > 5.0 and is_finite(period), tid + " valid positive loop period")

			# Determinism & exact loop wrap
			var repeat_pose: Dictionary = ChasePaths.evaluate(def, 12.345, 2)
			var repeat_pose2: Dictionary = ChasePaths.evaluate(def, 12.345, 2)
			expect((repeat_pose["position"] as Vector3) == (repeat_pose2["position"] as Vector3), tid + " deterministic position")
			expect((repeat_pose["velocity"] as Vector3) == (repeat_pose2["velocity"] as Vector3), tid + " deterministic velocity")
			var wrapped_pose: Dictionary = ChasePaths.evaluate(def, 12.345 + period, 2)
			expect((repeat_pose["position"] as Vector3).distance_to(wrapped_pose["position"] as Vector3) < 0.02,
				tid + " wraps cleanly after one period")

			# Check 64 samples around the closed loop for bounds & C1 smoothness
			var all_inside: bool = true
			var all_smooth: bool = true
			var prev_pos: Vector3 = Vector3.ZERO
			var prev_fwd: Vector3 = Vector3.FORWARD
			var max_step: float = float(p_med["speed"]) * (period / 64.0) * 1.6 + 0.5
			for i in range(65):
				var t: float = period * float(i) / 64.0
				var pose: Dictionary = ChasePaths.evaluate(def, t, 2)
				var pos: Vector3 = pose["position"]
				var fwd: Vector3 = pose["forward"]
				var vel: Vector3 = pose["velocity"]
				if Boundary.outside(pos, lim) or not pos.is_finite() or not vel.is_finite() or absf(fwd.length() - 1.0) > 0.01:
					all_inside = false
				if i > 0:
					if pos.distance_to(prev_pos) > max_step or fwd.dot(prev_fwd) < 0.65:
						all_smooth = false
				prev_pos = pos
				prev_fwd = fwd
			expect(all_inside, tid + " stays strictly inside World.limit(" + key + ")")
			expect(all_smooth, tid + " smooth continuous velocity/heading across full loop and seam")

func _test_chase_world_runtime() -> void:
	var cw: Node3D = ChaseWorld.new()
	root.add_child(cw)
	cw.configure(0, 0)
	expect(not cw.visible, "ChaseWorld hidden when chase=0 (default Off)")
	expect(cw.active_poses().is_empty(), "ChaseWorld has no active poses when Off")
	expect(not bool(cw.nearest_target(Vector3.ZERO)["active"]), "nearest_target inactive when Off")
	expect(not bool(cw.check_proximity(Vector3.ZERO)["hit"]), "check_proximity clear when Off")

	cw.configure(0, 2)
	expect(cw.visible, "ChaseWorld visible when chase=2 (Medium)")
	expect(cw.active_poses().size() >= 2, "ChaseWorld populates active poses")
	var pos0: Vector3 = cw.active_poses()[0]["position"]
	cw.step(1.0)
	var pos1: Vector3 = cw.active_poses()[0]["position"]
	expect(pos0.distance_to(pos1) > 5.0, "ChaseWorld advances target on step(1.0)")

	cw.reset_clock()
	var pos_reset: Vector3 = cw.active_poses()[0]["position"]
	expect(pos_reset.distance_to(pos0) < 0.001, "ChaseWorld reset_clock restores t=0 pose")

	cw.sync(7.5)
	var pose_sync: Dictionary = cw.active_poses()[0]
	var direct_hit: Dictionary = cw.check_proximity(pose_sync["position"], 0.25)
	expect(bool(direct_hit["hit"]) and float(direct_hit["clearance"]) < 0.0, "OBB proximity detects direct overlap")
	var far_pos: Vector3 = (pose_sync["position"] as Vector3) + Vector3(0.0, 12.0, 0.0)
	var far_check: Dictionary = cw.check_proximity(far_pos, 0.25)
	expect(not bool(far_check["hit"]) and float(far_check["clearance"]) > 5.0, "OBB proximity clear when 12 m above")

	var near: Dictionary = cw.nearest_target((pose_sync["position"] as Vector3) + Vector3(0.0, 0.0, 15.0), Vector3.FORWARD)
	expect(bool(near["active"]) and absf(float(near["distance"]) - 15.0) < 0.05, "nearest_target reports accurate distance")
	expect(absf(float(near["bearing_deg"])) < 1.0, "nearest_target reports 0 deg bearing directly ahead")

	# Switch to Violet (4) and Estuary (5)
	cw.configure(4, 3)
	expect(cw.active_poses().size() >= 2 and str(cw.active_poses()[0]["id"]) == "violet_drift", "Violet drift car loads")
	cw.configure(5, 1)
	expect(cw.active_poses().size() >= 2 and str(cw.active_poses()[0]["id"]) == "estuary_boat", "Estuary patrol boat loads")
	cw.queue_free()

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

func _test_profiles_roundtrip() -> void:
	var defs: Dictionary = Profiles.DEFAULT_OPTIONS
	expect(int(defs["wind"]) == 0 and int(defs.get("wind_dir", 0)) == 0 and int(defs.get("wind_gust", 0)) == 0 and int(defs.get("chase", 0)) == 0,
		"DEFAULT_OPTIONS defaults wind/wind_dir/wind_gust/chase to 0")

	var scratch_path: String = OS.get_environment("KILN_WORLD_TEST_PROFILE")
	if scratch_path.is_empty():
		scratch_path = "user://dynamic_world_test_hangar.json"

	# 1. Legacy save without new keys loads with 0 defaults
	var legacy: String = '{"version":1,"options":{"wind":2},"airframes":[{"id":"k5","parts":{}}]}'
	var f: FileAccess = FileAccess.open(scratch_path, FileAccess.WRITE)
	expect(f != null, "open scratch profile for legacy test")
	if f:
		f.store_string(legacy)
		f.close()
	var p1: RefCounted = Profiles.new(scratch_path)
	p1.restore()
	expect(int(p1.global_settings["wind"]) == 2 and int(p1.global_settings.get("wind_dir", 0)) == 0 and int(p1.global_settings.get("wind_gust", 0)) == 0 and int(p1.global_settings.get("chase", 0)) == 0,
		"Legacy save preserves wind=2 and defaults wind_dir/wind_gust/chase to 0")

	# 2. Save and reload custom values
	p1.global_settings["wind"] = 3
	p1.global_settings["wind_dir"] = 5
	p1.global_settings["wind_gust"] = 2
	p1.global_settings["chase"] = 3
	expect(p1.store(), "Store updated wind/chase options")
	var p2: RefCounted = Profiles.new(scratch_path)
	p2.restore()
	expect(int(p2.global_settings["wind"]) == 3 and int(p2.global_settings["wind_dir"]) == 5 and int(p2.global_settings["wind_gust"]) == 2 and int(p2.global_settings["chase"]) == 3,
		"Custom wind/wind_dir/wind_gust/chase round-trip cleanly")

	# 3. Out-of-range values clamp cleanly
	var bad: String = '{"version":1,"options":{"wind":99,"wind_dir":-4,"wind_gust":9,"chase":12},"airframes":[{"id":"k5","parts":{}}]}'
	var f2: FileAccess = FileAccess.open(scratch_path, FileAccess.WRITE)
	if f2:
		f2.store_string(bad)
		f2.close()
	var p3: RefCounted = Profiles.new(scratch_path)
	p3.restore()
	expect(int(p3.global_settings["wind"]) == 3 and int(p3.global_settings.get("wind_dir", 0)) == 0 and int(p3.global_settings.get("wind_gust", 0)) == 3 and int(p3.global_settings.get("chase", 0)) == 3,
		"Out-of-range wind/chase values clamp cleanly")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(scratch_path))
