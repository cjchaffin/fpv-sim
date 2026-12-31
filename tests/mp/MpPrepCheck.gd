extends SceneTree
## Headless verification suite for Kiln FPV 1.5d (Multiplayer 2.0 Prep).
## Tests Snapshot binary/JSON codecs, validation, interpolation/extrapolation,
## N-drone RemoteFleet lifecycle & multi-ghost replay, and .kilnpack integrity.

const Snapshot := preload("res://mp/Snapshot.gd")
const RemoteCraft := preload("res://mp/RemoteCraft.gd")
const RemoteFleet := preload("res://mp/RemoteFleet.gd")
const Pack := preload("res://mp/Pack.gd")
const Fleet := preload("res://catalog/Fleet.gd")
const World := preload("res://site/World.gd")
const StockCourses := preload("res://race/StockCourses.gd")
const Recording := preload("res://practice/Recording.gd")

var passed: int = 0
var failed: int = 0


func expect(cond: bool, label: String) -> void:
	if cond:
		passed += 1
	else:
		failed += 1
		printerr("FAIL: " + label)


func _make_sample(tick_ms: int, pos: Vector3, vel: Vector3, armed: bool = true) -> Dictionary:
	return {
		"tick": tick_ms,
		"p": pos,
		"q": Quaternion.IDENTITY,
		"camera_p": pos,
		"camera_q": Quaternion.IDENTITY,
		"v": vel,
		"rates": Vector3(10.0, -5.0, 20.0),
		"target": Vector3.ZERO,
		"motor": Vector4(0.45, 0.46, 0.44, 0.47),
		"drive": Vector4(0.45, 0.46, 0.44, 0.47),
		"rpm": Vector4(18000.0, 18200.0, 17900.0, 18400.0),
		"impact": 0.0,
		"peak": 0.0,
		"volts": 22.8,
		"amps": 28.0,
		"mah": 120.0,
		"soc": 0.85,
		"ground": pos.y,
		"hover": 0.25,
		"motor_limit": 100.0,
		"elapsed": float(tick_ms) * 0.001,
		"contacts": 0,
		"drops": 0,
		"camera_lag": 0,
		"control_lag": 0,
		"modes": 0,
		"armed": armed,
		"firmware": true,
	}


func _make_recording(offset_x: float, speed_z: float, duration_ms: int = 600) -> Recording:
	var rec: Recording = Recording.new()
	var s0: Dictionary = _make_sample(0, Vector3(offset_x, 2.0, 0.0), Vector3(0.0, 0.0, -speed_z), false)
	var ok0: bool = rec.begin(0, s0, Vector4(0.0, 0.0, 0.0, 0.0), "apron", {"tilt": 25.0, "fov": 118.0, "camera_position": Vector3.ZERO, "hd": true})
	expect(ok0, "synthetic recording begin succeeds")
	for t in range(10, duration_ms + 1, 10):
		var armed: bool = t >= 20
		var dt_s: float = float(t) * 0.001
		var p: Vector3 = Vector3(offset_x, 2.0 + 0.5 * sin(dt_s * 3.0), -speed_z * dt_s)
		var v: Vector3 = Vector3(0.0, 1.5 * cos(dt_s * 3.0), -speed_z)
		rec.capture(_make_sample(t, p, v, armed), Vector4(0.0, 0.0, 0.0, 0.45), Vector4(0.0, 0.0, 0.0, 0.45))
	return rec


func _initialize() -> void:
	_test_versioned_ids()
	_test_snapshot_codecs_and_validation()
	_test_interpolation_and_extrapolation()
	_test_remote_fleet_lifecycle()
	_test_multi_ghost_replay()
	_test_pack_export_import_and_integrity()

	print("MP_PREP_CHECK: %d passed, %d failed" % [passed, failed])
	quit(0 if failed == 0 else 1)


func _test_versioned_ids() -> void:
	for loc in World.KEYS.size():
		var mid: String = Snapshot.versioned_map_id(loc)
		expect(not mid.is_empty(), "versioned_map_id non-empty for loc %d" % loc)
		expect(Snapshot.parse_versioned_map_id(mid) == loc, "versioned_map_id round-trip for loc %d" % loc)
	expect(Snapshot.versioned_map_id(-1) == "", "versioned_map_id rejects -1")
	expect(Snapshot.versioned_map_id(99) == "", "versioned_map_id rejects 99")
	expect(Snapshot.parse_versioned_map_id("kiln.map.unknown.v1") == -1, "parse_versioned_map_id rejects unknown")
	expect(Snapshot.parse_versioned_map_id("kiln.map.northbank.v9") == -1, "parse_versioned_map_id rejects bad version")

	for cid in Fleet.ORDER:
		var vcid: String = Snapshot.versioned_class_id(cid)
		expect(not vcid.is_empty(), "versioned_class_id non-empty for " + cid)
		expect(Snapshot.parse_versioned_class_id(vcid) == cid, "versioned_class_id round-trip for " + cid)
	expect(Snapshot.versioned_class_id("unknown_class") == "", "versioned_class_id rejects unknown class")
	expect(Snapshot.parse_versioned_class_id("kiln.class.freestyle5.v2") == "", "parse_versioned_class_id rejects wrong version")


func _test_snapshot_codecs_and_validation() -> void:
	var q_rot: Quaternion = Quaternion(Vector3(0.0, 1.0, 0.0), deg_to_rad(37.5)).normalized()
	for i in Fleet.ORDER.size():
		var cid: String = Fleet.ORDER[i]
		var course_str: String = "stock.northbank.apron.v1" if i % 2 == 0 else ""
		var snap: Dictionary = Snapshot.make(
			10 + i,
			42 + i,
			123456 + i * 16,
			Vector3(12.5, 8.25, -44.75),
			q_rot,
			Vector3(18.2, -2.5, -31.0),
			Vector3(1.2, -0.8, 2.4),
			Vector4(19200.0, 19500.0, 18800.0, 20100.0),
			0.625,
			i != 0,
			cid,
			course_str,
			2,
			5
		)
		var bin: PackedByteArray = Snapshot.encode_binary(snap)
		expect(bin.size() >= Snapshot.FIXED_HEADER_BYTES and bin.size() <= Snapshot.MAX_PACKET_BYTES,
			"binary packet size within budget for " + cid)
		expect(bin.size() == Snapshot.FIXED_HEADER_BYTES + course_str.length(),
			"exact binary packet byte count for " + cid)
		var dec: Dictionary = Snapshot.decode_binary(bin)
		expect(bool(dec["ok"]), "binary decode succeeds for " + cid)
		var out: Dictionary = dec["snapshot"]
		expect(int(out["peer_id"]) == 10 + i, "binary peer_id matches")
		expect(int(out["seq"]) == 42 + i, "binary seq matches")
		expect(int(out["sim_ms"]) == 123456 + i * 16, "binary sim_ms matches")
		expect((out["position"] as Vector3).distance_to(snap["position"] as Vector3) < 0.0005, "binary position matches")
		expect(absf((out["orientation"] as Quaternion).dot(q_rot)) > 0.99999, "binary orientation matches")
		expect((out["velocity"] as Vector3).distance_to(snap["velocity"] as Vector3) < 0.0005, "binary velocity matches")
		expect((out["angular_vel"] as Vector3).distance_to(snap["angular_vel"] as Vector3) < 0.0005, "binary angular_vel matches")
		expect((out["motor_rpm"] as Vector4).distance_to(snap["motor_rpm"] as Vector4) <= 1.0, "binary motor_rpm within 1 RPM")
		expect(absf(float(out["throttle"]) - 0.625) < 0.0001, "binary throttle matches")
		expect(bool(out["armed"]) == (i != 0), "binary armed matches")
		expect(String(out["class_id"]) == cid, "binary class_id matches")
		expect(String(out["course_id"]) == course_str, "binary course_id matches")
		expect(int(out["lap"]) == 2 and int(out["gate"]) == 5, "binary lap/gate matches")

		# JSON dictionary round-trip
		var jdict: Dictionary = Snapshot.to_dict(snap)
		var jstr: String = JSON.stringify(jdict)
		var parsed: Variant = JSON.parse_string(jstr)
		var jdec: Dictionary = Snapshot.from_dict(parsed)
		expect(bool(jdec["ok"]), "JSON round-trip succeeds for " + cid)
		expect((jdec["snapshot"]["position"] as Vector3).distance_to(snap["position"] as Vector3) < 0.0005, "JSON position matches")

	# Strict rejection checks
	var base: Dictionary = Snapshot.make(1, 1, 100, Vector3.ZERO, Quaternion.IDENTITY)
	var bad_nan: Dictionary = base.duplicate(true)
	bad_nan["position"] = Vector3(NAN, 0.0, 0.0)
	expect(not bool(Snapshot.validate(bad_nan)["ok"]), "rejects NaN position")

	var bad_inf: Dictionary = base.duplicate(true)
	bad_inf["velocity"] = Vector3(0.0, INF, 0.0)
	expect(not bool(Snapshot.validate(bad_inf)["ok"]), "rejects INF velocity")

	var bad_quat: Dictionary = base.duplicate(true)
	bad_quat["orientation"] = Quaternion(0.0, 0.0, 0.0, 0.0)
	expect(not bool(Snapshot.validate(bad_quat)["ok"]), "rejects zero quaternion")

	var bad_pos: Dictionary = base.duplicate(true)
	bad_pos["position"] = Vector3(20000.0, 0.0, 0.0)
	expect(not bool(Snapshot.validate(bad_pos)["ok"]), "rejects out-of-bounds position")

	var bad_thr: Dictionary = base.duplicate(true)
	bad_thr["throttle"] = 1.5
	expect(not bool(Snapshot.validate(bad_thr)["ok"]), "rejects throttle > 1")

	var bad_rpm: Dictionary = base.duplicate(true)
	bad_rpm["motor_rpm"] = Vector4(-10.0, 0.0, 0.0, 0.0)
	expect(not bool(Snapshot.validate(bad_rpm)["ok"]), "rejects negative motor_rpm")

	var bad_class: Dictionary = base.duplicate(true)
	bad_class["class_id"] = "ufo99"
	expect(not bool(Snapshot.validate(bad_class)["ok"]), "rejects unknown class_id")

	var bad_peer: Dictionary = base.duplicate(true)
	bad_peer["peer_id"] = 0
	expect(not bool(Snapshot.validate(bad_peer)["ok"]), "rejects peer_id == 0")

	var bad_ver: Dictionary = base.duplicate(true)
	bad_ver["schema_version"] = 99
	expect(not bool(Snapshot.validate(bad_ver)["ok"]), "rejects wrong schema_version")

	var valid_bin: PackedByteArray = Snapshot.encode_binary(base)
	var bad_magic: PackedByteArray = valid_bin.duplicate()
	bad_magic.encode_u32(0, 0x12345678)
	expect(not bool(Snapshot.decode_binary(bad_magic)["ok"]), "rejects bad binary magic")

	var truncated: PackedByteArray = valid_bin.slice(0, 40)
	expect(not bool(Snapshot.decode_binary(truncated)["ok"]), "rejects truncated binary packet")

	var bad_flags: PackedByteArray = valid_bin.duplicate()
	bad_flags.encode_u16(6, 0x00F0)
	expect(not bool(Snapshot.decode_binary(bad_flags)["ok"]), "rejects reserved flags")


func _test_interpolation_and_extrapolation() -> void:
	# 30 Hz (33 ms) & 60 Hz (16 ms) interpolation accuracy
	var q0: Quaternion = Quaternion.IDENTITY
	var q1: Quaternion = Quaternion(Vector3.UP, deg_to_rad(30.0)).normalized()
	var a30: Dictionary = Snapshot.make(1, 1, 1000, Vector3(0.0, 5.0, 0.0), q0, Vector3(20.0, 0.0, 0.0), Vector3.ZERO, Vector4(10000, 10000, 10000, 10000), 0.4, true, "racer5")
	var b30: Dictionary = Snapshot.make(1, 2, 1033, Vector3(0.66, 5.0, 0.0), q1, Vector3(20.0, 0.0, 0.0), Vector3.ZERO, Vector4(14000, 14000, 14000, 14000), 0.6, true, "racer5")
	var mid30: Dictionary = Snapshot.interpolate(a30, b30, 1016.5)
	expect(absf((mid30["position"] as Vector3).x - 0.33) < 0.01, "30 Hz midpoint position accurate")
	expect(absf(float(mid30["throttle"]) - 0.5) < 0.01, "30 Hz midpoint throttle accurate")
	var expected_mid_q: Quaternion = Quaternion(Vector3.UP, deg_to_rad(15.0)).normalized()
	expect(absf((mid30["orientation"] as Quaternion).dot(expected_mid_q)) > 0.999, "30 Hz slerp midpoint accurate")

	var a60: Dictionary = Snapshot.make(2, 1, 2000, Vector3(0.0, 10.0, 0.0), q0, Vector3(0.0, 0.0, -30.0), Vector3.ZERO, Vector4(20000, 20000, 20000, 20000), 0.8, true, "freestyle5")
	var b60: Dictionary = Snapshot.make(2, 2, 2016, Vector3(0.0, 10.0, -0.48), q0, Vector3(0.0, 0.0, -30.0), Vector3.ZERO, Vector4(20000, 20000, 20000, 20000), 0.8, true, "freestyle5")
	var mid60: Dictionary = Snapshot.interpolate(a60, b60, 2008.0)
	expect(absf((mid60["position"] as Vector3).z - (-0.24)) < 0.005, "60 Hz midpoint position accurate")

	# Bounded dead-reckoning extrapolation clamps cleanly on packet loss
	var ex_short: Dictionary = Snapshot.extrapolate(b60, 2066.0, 150.0) # 50 ms
	expect(absf(float(ex_short["extrapolated_ms"]) - 50.0) < 0.01, "50 ms extrapolation reported accurately")
	expect((ex_short["position"] as Vector3).z < -0.48 and (ex_short["position"] as Vector3).z > -2.5, "50 ms extrapolation advances smoothly")

	var ex_long: Dictionary = Snapshot.extrapolate(b60, 7016.0, 150.0) # 5000 ms packet loss
	expect(absf(float(ex_long["extrapolated_ms"]) - 150.0) < 0.01, "5000 ms packet loss clamped at 150 ms")
	var ex_cap: Dictionary = Snapshot.extrapolate(b60, 2166.0, 150.0)
	expect((ex_long["position"] as Vector3).distance_to(ex_cap["position"] as Vector3) < 0.0001, "clamped extrapolation never drifts further")


func _test_remote_fleet_lifecycle() -> void:
	var fleet: RemoteFleet = RemoteFleet.new()
	root.add_child(fleet)

	# Spawn 8 simultaneous craft across all 4 fleet classes
	for idx in 8:
		var pid: int = idx + 1
		var cid: String = Fleet.ORDER[idx % Fleet.ORDER.size()]
		var craft = fleet.upsert_peer(pid, "PILOT_%d" % pid, cid)
		expect(craft != null, "spawned remote craft %d (%s)" % [pid, cid])
		# Push 3 snapshots at 60 Hz (one via binary packet)
		for step_i in 3:
			var t_ms: int = 1000 + step_i * 16
			var s: Dictionary = Snapshot.make(
				pid,
				step_i + 1,
				t_ms,
				Vector3(float(pid) * 3.0, 4.0, -float(step_i) * 0.5),
				Quaternion.IDENTITY,
				Vector3(0.0, 0.0, -30.0),
				Vector3.ZERO,
				Vector4(18000, 18000, 18000, 18000),
				0.55,
				true,
				cid
			)
			if step_i == 2:
				var ok_bin: bool = fleet.push_binary_packet(Snapshot.encode_binary(s), float(t_ms))
				expect(ok_bin, "binary packet push accepted for peer %d" % pid)
			else:
				var ok_dict: bool = fleet.push_snapshot(s, float(t_ms))
				expect(ok_dict, "dict snapshot push accepted for peer %d" % pid)

	expect(fleet.peer_count() == 8, "RemoteFleet holds 8 active peers")
	var active: int = fleet.step(1066.0, 0.016, 1066.0)
	expect(active == 8, "all 8 peers remain active on step")
	for pid in range(1, 9):
		var c = fleet.get_peer(pid)
		expect(c != null and c.visible, "peer %d visible after step" % pid)
		expect(absf(c.pose.origin.x - float(pid) * 3.0) < 0.05, "peer %d positioned accurately" % pid)

	# Class hot-swap on live peer
	var swap_snap: Dictionary = Snapshot.make(1, 10, 1080, Vector3(3.0, 4.0, -2.0), Quaternion.IDENTITY, Vector3.ZERO, Vector3.ZERO, Vector4(12000, 12000, 12000, 12000), 0.3, true, "cruiser7")
	expect(fleet.push_snapshot(swap_snap, 1080.0), "class hot-swap snapshot accepted")
	expect(fleet.get_peer(1).class_id == "cruiser7", "peer 1 geometry swapped to cruiser7")

	# Stale peer timeout auto-despawn (peer 1 updated at 1080, peers 2..8 updated at 1032)
	fleet.stale_timeout_ms = 500.0
	var remaining: int = fleet.step(1550.0, 0.016, 1550.0)
	expect(remaining == 1 and fleet.get_peer(1) != null, "stale peers 2..8 auto-despawned, fresh peer 1 kept")

	# Clean clear_all with zero leaked child nodes
	fleet.clear_all()
	expect(fleet.peer_count() == 0 and fleet.get_child_count() == 0, "clear_all leaves zero peers and zero leaked nodes")

	root.remove_child(fleet)
	fleet.free()


func _test_multi_ghost_replay() -> void:
	var fleet: RemoteFleet = RemoteFleet.new()
	root.add_child(fleet)

	var rec1: Recording = _make_recording(-4.0, 20.0, 500)
	var rec2: Recording = _make_recording(0.0, 25.0, 500)
	var rec3: Recording = _make_recording(4.0, 30.0, 500)

	var g1: int = fleet.attach_ghost_recording(rec1, "Ghost Micro", "micro3", "stock.northbank.apron.v1")
	var g2: int = fleet.attach_ghost_recording(rec2, "Ghost Racer", "racer5", "stock.northbank.apron.v1")
	var g3: int = fleet.attach_ghost_recording(rec3, "Ghost Cruiser", "cruiser7", "stock.northbank.apron.v1")
	expect(g1 > 0 and g2 > 0 and g3 > 0 and g1 != g2 and g2 != g3, "3 multi-ghost recordings attached with unique peer IDs")

	for ms in range(0, 420, 20):
		fleet.step_ghosts(float(ms), 0.020)

	var p1: Vector3 = fleet.get_peer(g1).pose.origin
	var p2: Vector3 = fleet.get_peer(g2).pose.origin
	var p3: Vector3 = fleet.get_peer(g3).pose.origin
	expect(absf(p1.x - (-4.0)) < 0.1 and p1.z < -6.0, "ghost 1 tracks recording trajectory")
	expect(absf(p2.x - 0.0) < 0.1 and p2.z < p1.z, "ghost 2 faster than ghost 1")
	expect(absf(p3.x - 4.0) < 0.1 and p3.z < p2.z, "ghost 3 fastest along track")

	fleet.clear_ghosts()
	expect(fleet.peer_count() == 0 and fleet.get_child_count() == 0, "clear_ghosts removes all ghost nodes cleanly")

	root.remove_child(fleet)
	fleet.free()


func _test_pack_export_import_and_integrity() -> void:
	var stock_courses: Array = StockCourses.for_location(0)
	expect(not stock_courses.is_empty(), "stock Northbank course available for pack test")
	var course = stock_courses[0]
	var tune: Dictionary = Pack.build_tune_snapshot("racer5")
	var rec: Recording = _make_recording(2.0, 22.0, 400)

	var built: Dictionary = Pack.build_pack({
		"name": "Northbank Spec Racer Session",
		"author": "CJ",
		"course": course,
		"tune": tune,
		"recording": rec,
		"best_time_ms": 28450,
	})
	expect(bool(built["ok"]), "Pack.build_pack succeeds with course + tune + ghost")
	var pack: Dictionary = built["pack"]
	expect(String(pack["sha256"]).length() == 64, "pack includes 64-char SHA-256 digest")
	expect(String(pack["map_id"]) == "kiln.map.northbank.v1", "pack uses versioned map_id")
	expect(String(pack["class_id"]) == "kiln.class.racer5.v1", "pack uses versioned class_id")

	# JSON export / import round-trip
	var json_text: String = Pack.to_json(pack)
	var loaded: Dictionary = Pack.from_json(json_text)
	expect(bool(loaded["ok"]), "Pack.from_json validates full pack round-trip")
	expect(loaded["course"] != null and loaded["course"].gates.size() == course.gates.size(), "pack course gates preserved")
	expect(String(loaded["tune"]["class_id"]) == "racer5", "pack tune class_id preserved")
	expect(loaded["recording"] != null and loaded["recording"].count == rec.count, "pack ghost recording samples preserved")

	# Tamper detection (SHA-256 mismatch)
	var tampered: Dictionary = pack.duplicate(true)
	tampered["name"] = "Tampered Pack Name"
	expect(not bool(Pack.validate_pack(tampered)["ok"]), "SHA-256 rejects tampered pack name")

	var tampered_ghost: Dictionary = pack.duplicate(true)
	tampered_ghost["ghost"]["kvr_base64"] = "AAAA" + String(tampered_ghost["ghost"]["kvr_base64"]).substr(4)
	expect(not bool(Pack.validate_pack(tampered_ghost)["ok"]), "SHA-256 rejects tampered ghost payload")

	# Unsafe CLI script rejection
	var bad_tune: Dictionary = tune.duplicate(true)
	bad_tune["cli_script"] = "set p_roll = 50\nexec rm -rf /"
	var bad_built: Dictionary = Pack.build_pack({"name": "Bad CLI", "tune": bad_tune, "location": 0})
	expect(not bool(bad_built["ok"]), "rejects unsafe CLI commands in tune")

	# Empty pack rejection
	var empty_built: Dictionary = Pack.build_pack({"name": "Empty"})
	expect(not bool(empty_built["ok"]), "rejects pack with no course, tune, or ghost")

	# Persistence round-trip in isolated user://packs-v1/
	var saved: Dictionary = Pack.save_pack(pack)
	expect(bool(saved["ok"]), "Pack.save_pack succeeds atomically")
	var listing: Array[Dictionary] = Pack.list_packs()
	var found: bool = false
	for item in listing:
		if String(item["id"]) == String(pack["id"]):
			found = true
	expect(found, "Pack.list_packs finds saved pack")
	var disk_loaded: Dictionary = Pack.load_pack(String(pack["id"]))
	expect(bool(disk_loaded["ok"]), "Pack.load_pack loads and verifies SHA-256 from disk")
	expect(Pack.delete_pack(String(pack["id"])), "Pack.delete_pack cleans up saved pack")
