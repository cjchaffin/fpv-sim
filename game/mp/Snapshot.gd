extends RefCounted
## 1.5d Multiplayer 2.0 Prep: versioned 30-60 Hz remote state snapshot schema,
## deterministic binary & JSON codecs, versioned lobby IDs, and bounded
## interpolation / dead-reckoning math. Never touches src/flight/.

const Fleet := preload("res://catalog/Fleet.gd")
const World := preload("res://site/World.gd")
const Course := preload("res://race/Course.gd")

const SCHEMA_VERSION := 1
const PROTOCOL_MAGIC := 0x31504D4B # "KMP1"
const MAP_ID_VERSION := 1
const CLASS_ID_VERSION := 1
const MIN_HZ := 30
const MAX_HZ := 60
const DEFAULT_HZ := 60
const MAX_PEERS := 16

const FIXED_HEADER_BYTES := 91
const MAX_COURSE_ID_BYTES := 64
const MAX_PACKET_BYTES := FIXED_HEADER_BYTES + MAX_COURSE_ID_BYTES # 155 bytes (well within UDP/WebRTC MTU)

const MAX_POS_M := 16384.0
const MAX_VEL_MPS := 500.0
const MAX_ANG_RAD := 200.0
const MAX_RPM := 65535.0
const MAX_SIM_MS := 1000000000000
const MAX_LAP := 1000
const MAX_GATE := 1000
const DEFAULT_MAX_EXTRAP_MS := 150.0


static func class_to_code(class_id: String) -> int:
	var idx: int = Fleet.ORDER.find(class_id)
	return idx if idx >= 0 else -1


static func code_to_class(code: int) -> String:
	if code >= 0 and code < Fleet.ORDER.size():
		return Fleet.ORDER[code]
	return ""


static func versioned_map_id(location: int) -> String:
	if location < 0 or location >= World.KEYS.size():
		return ""
	var slug: String = String(World.KEYS[location]).to_lower()
	return "kiln.map.%s.v%d" % [slug, MAP_ID_VERSION]


static func parse_versioned_map_id(map_id: String) -> int:
	var clean: String = map_id.strip_edges().to_lower()
	var prefix: String = "kiln.map."
	var suffix: String = ".v%d" % MAP_ID_VERSION
	if not clean.begins_with(prefix) or not clean.ends_with(suffix):
		return -1
	var slug: String = clean.substr(prefix.length(), clean.length() - prefix.length() - suffix.length())
	for i in World.KEYS.size():
		if String(World.KEYS[i]).to_lower() == slug:
			return i
	return -1


static func versioned_class_id(class_id: String) -> String:
	var clean: String = class_id.strip_edges().to_lower()
	if not Fleet.CLASSES.has(clean):
		return ""
	return "kiln.class.%s.v%d" % [clean, CLASS_ID_VERSION]


static func parse_versioned_class_id(versioned_id: String) -> String:
	var clean: String = versioned_id.strip_edges().to_lower()
	var prefix: String = "kiln.class."
	var suffix: String = ".v%d" % CLASS_ID_VERSION
	if not clean.begins_with(prefix) or not clean.ends_with(suffix):
		return ""
	var key: String = clean.substr(prefix.length(), clean.length() - prefix.length() - suffix.length())
	return key if Fleet.CLASSES.has(key) else ""


static func _finite_num(v: Variant) -> bool:
	return (typeof(v) == TYPE_INT or typeof(v) == TYPE_FLOAT) and is_finite(float(v))


static func _int_in_range(v: Variant, low: int, high: int) -> bool:
	if typeof(v) == TYPE_INT:
		var iv: int = int(v)
		return iv >= low and iv <= high
	if typeof(v) == TYPE_FLOAT:
		var fv: float = float(v)
		return is_finite(fv) and fv == floor(fv) and fv >= float(low) and fv <= float(high)
	return false


static func _parse_vec3(v: Variant, max_abs: float) -> Dictionary:
	var out: Vector3 = Vector3.ZERO
	if v is Vector3:
		out = v
	elif v is Array and (v as Array).size() == 3:
		var arr: Array = v
		if not (_finite_num(arr[0]) and _finite_num(arr[1]) and _finite_num(arr[2])):
			return {"ok": false}
		out = Vector3(float(arr[0]), float(arr[1]), float(arr[2]))
	else:
		return {"ok": false}
	if not out.is_finite():
		return {"ok": false}
	if absf(out.x) > max_abs or absf(out.y) > max_abs or absf(out.z) > max_abs:
		return {"ok": false}
	return {"ok": true, "value": out}


static func _parse_quat(v: Variant) -> Dictionary:
	var q: Quaternion = Quaternion.IDENTITY
	if v is Quaternion:
		q = v
	elif v is Array and (v as Array).size() == 4:
		var arr: Array = v
		if not (_finite_num(arr[0]) and _finite_num(arr[1]) and _finite_num(arr[2]) and _finite_num(arr[3])):
			return {"ok": false}
		q = Quaternion(float(arr[0]), float(arr[1]), float(arr[2]), float(arr[3]))
	else:
		return {"ok": false}
	if not q.is_finite():
		return {"ok": false}
	var len_sq: float = q.length_squared()
	if not is_finite(len_sq) or absf(len_sq - 1.0) > 0.01:
		return {"ok": false}
	return {"ok": true, "value": q.normalized()}


static func _parse_vec4(v: Variant, low: float, high: float) -> Dictionary:
	var out: Vector4 = Vector4.ZERO
	if v is Vector4:
		out = v
	elif v is Array and (v as Array).size() == 4:
		var arr: Array = v
		if not (_finite_num(arr[0]) and _finite_num(arr[1]) and _finite_num(arr[2]) and _finite_num(arr[3])):
			return {"ok": false}
		out = Vector4(float(arr[0]), float(arr[1]), float(arr[2]), float(arr[3]))
	else:
		return {"ok": false}
	if not out.is_finite():
		return {"ok": false}
	if out.x < low or out.x > high or out.y < low or out.y > high or out.z < low or out.z > high or out.w < low or out.w > high:
		return {"ok": false}
	return {"ok": true, "value": out}


static func _valid_course_id(raw: Variant) -> Dictionary:
	if typeof(raw) != TYPE_STRING and typeof(raw) != TYPE_STRING_NAME:
		return {"ok": false}
	var text: String = String(raw).strip_edges()
	if text.is_empty():
		return {"ok": true, "value": ""}
	var clean: String = Course.sanitize_id(text)
	if clean.is_empty() or clean != text.to_lower():
		return {"ok": false}
	if clean.to_utf8_buffer().size() > MAX_COURSE_ID_BYTES:
		return {"ok": false}
	return {"ok": true, "value": clean}


static func make(
	peer_id: int,
	seq: int,
	sim_ms: int,
	position: Vector3,
	orientation: Quaternion = Quaternion.IDENTITY,
	velocity: Vector3 = Vector3.ZERO,
	angular_vel: Vector3 = Vector3.ZERO,
	motor_rpm: Vector4 = Vector4.ZERO,
	throttle: float = 0.0,
	armed: bool = false,
	class_id: String = "freestyle5",
	course_id: String = "",
	lap: int = 0,
	gate: int = 0
) -> Dictionary:
	return {
		"schema_version": SCHEMA_VERSION,
		"peer_id": peer_id,
		"seq": seq,
		"sim_ms": sim_ms,
		"position": position,
		"orientation": orientation.normalized() if orientation.is_finite() and orientation.length_squared() > 0.0001 else Quaternion.IDENTITY,
		"velocity": velocity,
		"angular_vel": angular_vel,
		"motor_rpm": motor_rpm,
		"throttle": throttle,
		"armed": armed,
		"class_id": class_id,
		"course_id": course_id,
		"lap": lap,
		"gate": gate,
	}


static func validate(snap: Variant) -> Dictionary:
	if not (snap is Dictionary):
		return {"ok": false, "error": "Snapshot must be a Dictionary."}
	var d: Dictionary = snap
	var ver: Variant = d.get("schema_version", SCHEMA_VERSION)
	if not _int_in_range(ver, SCHEMA_VERSION, SCHEMA_VERSION):
		return {"ok": false, "error": "Unsupported snapshot schema_version."}
	if not _int_in_range(d.get("peer_id", 0), 1, 0xFFFFFFFE):
		return {"ok": false, "error": "peer_id out of range."}
	if not _int_in_range(d.get("seq", -1), 0, 0xFFFFFFFF):
		return {"ok": false, "error": "seq out of range."}
	if not _int_in_range(d.get("sim_ms", -1), 0, MAX_SIM_MS):
		return {"ok": false, "error": "sim_ms out of range."}
	var pos_res: Dictionary = _parse_vec3(d.get("position"), MAX_POS_M)
	if not bool(pos_res["ok"]):
		return {"ok": false, "error": "Invalid position."}
	var quat_res: Dictionary = _parse_quat(d.get("orientation"))
	if not bool(quat_res["ok"]):
		return {"ok": false, "error": "Invalid orientation quaternion."}
	var vel_res: Dictionary = _parse_vec3(d.get("velocity", Vector3.ZERO), MAX_VEL_MPS)
	if not bool(vel_res["ok"]):
		return {"ok": false, "error": "Invalid velocity."}
	var ang_res: Dictionary = _parse_vec3(d.get("angular_vel", Vector3.ZERO), MAX_ANG_RAD)
	if not bool(ang_res["ok"]):
		return {"ok": false, "error": "Invalid angular_vel."}
	var rpm_res: Dictionary = _parse_vec4(d.get("motor_rpm", Vector4.ZERO), 0.0, MAX_RPM)
	if not bool(rpm_res["ok"]):
		return {"ok": false, "error": "Invalid motor_rpm."}
	var thr_v: Variant = d.get("throttle", 0.0)
	if not _finite_num(thr_v) or float(thr_v) < 0.0 or float(thr_v) > 1.0:
		return {"ok": false, "error": "Invalid throttle."}
	var armed_v: Variant = d.get("armed", false)
	if typeof(armed_v) != TYPE_BOOL:
		return {"ok": false, "error": "armed must be a bool."}
	var cid_v: Variant = d.get("class_id", "")
	if typeof(cid_v) != TYPE_STRING and typeof(cid_v) != TYPE_STRING_NAME:
		return {"ok": false, "error": "class_id must be a String."}
	var cid: String = String(cid_v)
	if class_to_code(cid) < 0:
		return {"ok": false, "error": "Unknown class_id: " + cid}
	var course_res: Dictionary = _valid_course_id(d.get("course_id", ""))
	if not bool(course_res["ok"]):
		return {"ok": false, "error": "Invalid course_id."}
	if not _int_in_range(d.get("lap", 0), 0, MAX_LAP):
		return {"ok": false, "error": "lap out of range."}
	if not _int_in_range(d.get("gate", 0), 0, MAX_GATE):
		return {"ok": false, "error": "gate out of range."}

	var clean: Dictionary = {
		"schema_version": SCHEMA_VERSION,
		"peer_id": int(d["peer_id"]),
		"seq": int(d["seq"]),
		"sim_ms": int(d["sim_ms"]),
		"position": pos_res["value"] as Vector3,
		"orientation": quat_res["value"] as Quaternion,
		"velocity": vel_res["value"] as Vector3,
		"angular_vel": ang_res["value"] as Vector3,
		"motor_rpm": rpm_res["value"] as Vector4,
		"throttle": float(thr_v),
		"armed": bool(armed_v),
		"class_id": cid,
		"course_id": String(course_res["value"]),
		"lap": int(d.get("lap", 0)),
		"gate": int(d.get("gate", 0)),
	}
	return {"ok": true, "error": "", "snapshot": clean}


static func encode_binary(snap: Dictionary) -> PackedByteArray:
	var check: Dictionary = validate(snap)
	if not bool(check["ok"]):
		return PackedByteArray()
	var s: Dictionary = check["snapshot"]
	var course_bytes: PackedByteArray = String(s["course_id"]).to_utf8_buffer()
	var total_bytes: int = FIXED_HEADER_BYTES + course_bytes.size()
	var buf: PackedByteArray = PackedByteArray()
	buf.resize(total_bytes)

	var class_code: int = class_to_code(String(s["class_id"]))
	var flags: int = (1 if bool(s["armed"]) else 0) | ((class_code & 0x7) << 1)

	buf.encode_u32(0, PROTOCOL_MAGIC)
	buf.encode_u16(4, SCHEMA_VERSION)
	buf.encode_u16(6, flags)
	buf.encode_u32(8, int(s["peer_id"]))
	buf.encode_u32(12, int(s["seq"]))
	buf.encode_s64(16, int(s["sim_ms"]))

	var p: Vector3 = s["position"]
	buf.encode_float(24, p.x)
	buf.encode_float(28, p.y)
	buf.encode_float(32, p.z)

	var q: Quaternion = s["orientation"]
	buf.encode_float(36, q.x)
	buf.encode_float(40, q.y)
	buf.encode_float(44, q.z)
	buf.encode_float(48, q.w)

	var v: Vector3 = s["velocity"]
	buf.encode_float(52, v.x)
	buf.encode_float(56, v.y)
	buf.encode_float(60, v.z)

	var w: Vector3 = s["angular_vel"]
	buf.encode_float(64, w.x)
	buf.encode_float(68, w.y)
	buf.encode_float(72, w.z)

	var rpm: Vector4 = s["motor_rpm"]
	buf.encode_u16(76, clampi(roundi(rpm.x), 0, 65535))
	buf.encode_u16(78, clampi(roundi(rpm.y), 0, 65535))
	buf.encode_u16(80, clampi(roundi(rpm.z), 0, 65535))
	buf.encode_u16(82, clampi(roundi(rpm.w), 0, 65535))

	buf.encode_u16(84, clampi(roundi(float(s["throttle"]) * 65535.0), 0, 65535))
	buf.encode_u16(86, int(s["lap"]))
	buf.encode_u16(88, int(s["gate"]))
	buf.encode_u8(90, course_bytes.size())

	for i in course_bytes.size():
		buf[FIXED_HEADER_BYTES + i] = course_bytes[i]

	return buf


static func decode_binary(buf: PackedByteArray) -> Dictionary:
	if buf.size() < FIXED_HEADER_BYTES or buf.size() > MAX_PACKET_BYTES:
		return {"ok": false, "error": "Packet size out of range."}
	if buf.decode_u32(0) != PROTOCOL_MAGIC:
		return {"ok": false, "error": "Invalid protocol magic."}
	var ver: int = buf.decode_u16(4)
	if ver != SCHEMA_VERSION:
		return {"ok": false, "error": "Unsupported protocol version."}
	var flags: int = buf.decode_u16(6)
	if (flags & ~0xF) != 0:
		return {"ok": false, "error": "Unknown reserved flags set."}
	var armed: bool = (flags & 1) != 0
	var class_code: int = (flags >> 1) & 0x7
	var class_id: String = code_to_class(class_code)
	if class_id.is_empty():
		return {"ok": false, "error": "Unknown class code in flags."}

	var course_len: int = buf.decode_u8(90)
	if course_len > MAX_COURSE_ID_BYTES or buf.size() != FIXED_HEADER_BYTES + course_len:
		return {"ok": false, "error": "Packet length mismatch with course_id."}
	var course_id: String = ""
	if course_len > 0:
		course_id = buf.slice(FIXED_HEADER_BYTES, FIXED_HEADER_BYTES + course_len).get_string_from_utf8()

	var raw: Dictionary = {
		"schema_version": ver,
		"peer_id": buf.decode_u32(8),
		"seq": buf.decode_u32(12),
		"sim_ms": buf.decode_s64(16),
		"position": Vector3(buf.decode_float(24), buf.decode_float(28), buf.decode_float(32)),
		"orientation": Quaternion(buf.decode_float(36), buf.decode_float(40), buf.decode_float(44), buf.decode_float(48)),
		"velocity": Vector3(buf.decode_float(52), buf.decode_float(56), buf.decode_float(60)),
		"angular_vel": Vector3(buf.decode_float(64), buf.decode_float(68), buf.decode_float(72)),
		"motor_rpm": Vector4(float(buf.decode_u16(76)), float(buf.decode_u16(78)), float(buf.decode_u16(80)), float(buf.decode_u16(82))),
		"throttle": float(buf.decode_u16(84)) / 65535.0,
		"armed": armed,
		"class_id": class_id,
		"course_id": course_id,
		"lap": buf.decode_u16(86),
		"gate": buf.decode_u16(88),
	}
	return validate(raw)


static func to_dict(snap: Dictionary) -> Dictionary:
	var check: Dictionary = validate(snap)
	if not bool(check["ok"]):
		return {}
	var s: Dictionary = check["snapshot"]
	var p: Vector3 = s["position"]
	var q: Quaternion = s["orientation"]
	var v: Vector3 = s["velocity"]
	var w: Vector3 = s["angular_vel"]
	var rpm: Vector4 = s["motor_rpm"]
	return {
		"schema_version": SCHEMA_VERSION,
		"peer_id": int(s["peer_id"]),
		"seq": int(s["seq"]),
		"sim_ms": int(s["sim_ms"]),
		"position": [p.x, p.y, p.z],
		"orientation": [q.x, q.y, q.z, q.w],
		"velocity": [v.x, v.y, v.z],
		"angular_vel": [w.x, w.y, w.z],
		"motor_rpm": [rpm.x, rpm.y, rpm.z, rpm.w],
		"throttle": float(s["throttle"]),
		"armed": bool(s["armed"]),
		"class_id": String(s["class_id"]),
		"course_id": String(s["course_id"]),
		"lap": int(s["lap"]),
		"gate": int(s["gate"]),
	}


static func from_dict(data: Variant) -> Dictionary:
	return validate(data)


static func from_recording_sample(
	sample: Dictionary,
	peer_id: int,
	seq: int,
	class_id: String = "freestyle5",
	course_id: String = "",
	lap: int = 0,
	gate: int = 0,
	sim_ms_override: int = -1
) -> Dictionary:
	var pos: Vector3 = sample.get("p", Vector3.ZERO) as Vector3
	var quat: Quaternion = sample.get("q", Quaternion.IDENTITY) as Quaternion
	var vel: Vector3 = sample.get("v", Vector3.ZERO) as Vector3
	var rates_deg: Vector3 = sample.get("rates", Vector3.ZERO) as Vector3
	var ang_rad: Vector3 = Vector3(deg_to_rad(rates_deg.x), deg_to_rad(rates_deg.y), deg_to_rad(rates_deg.z))
	ang_rad = ang_rad.clamp(Vector3(-MAX_ANG_RAD, -MAX_ANG_RAD, -MAX_ANG_RAD), Vector3(MAX_ANG_RAD, MAX_ANG_RAD, MAX_ANG_RAD))
	var rpm: Vector4 = sample.get("rpm", Vector4.ZERO) as Vector4
	rpm = Vector4(
		clampf(rpm.x, 0.0, MAX_RPM),
		clampf(rpm.y, 0.0, MAX_RPM),
		clampf(rpm.z, 0.0, MAX_RPM),
		clampf(rpm.w, 0.0, MAX_RPM)
	)
	var sticks: Vector4 = sample.get("sticks", Vector4.ZERO) as Vector4
	var thr: float = clampf(sticks.w, 0.0, 1.0)
	var t_ms: int = sim_ms_override if sim_ms_override >= 0 else int(sample.get("tick", 0))
	var cid: String = Fleet.normalize_class(class_id)
	return make(
		peer_id,
		seq,
		t_ms,
		pos,
		quat.normalized(),
		vel,
		ang_rad,
		rpm,
		thr,
		bool(sample.get("armed", false)),
		cid,
		course_id,
		lap,
		gate
	)


static func interpolate(a: Dictionary, b: Dictionary, target_ms: float) -> Dictionary:
	var t0: float = float(a["sim_ms"])
	var t1: float = float(b["sim_ms"])
	var dt_ms: float = t1 - t0
	if dt_ms <= 0.0001:
		return b.duplicate(true)
	var u: float = clampf((target_ms - t0) / dt_ms, 0.0, 1.0)
	var dt_s: float = dt_ms * 0.001

	var p0: Vector3 = a["position"]
	var p1: Vector3 = b["position"]
	var v0: Vector3 = a["velocity"]
	var v1: Vector3 = b["velocity"]

	# Cubic Hermite position blend when interval is small (< 250 ms), linear fallback otherwise.
	var pos: Vector3
	if dt_s <= 0.25:
		var u2: float = u * u
		var u3: float = u2 * u
		var h00: float = 2.0 * u3 - 3.0 * u2 + 1.0
		var h10: float = u3 - 2.0 * u2 + u
		var h01: float = -2.0 * u3 + 3.0 * u2
		var h11: float = u3 - u2
		pos = h00 * p0 + h10 * (v0 * dt_s) + h01 * p1 + h11 * (v1 * dt_s)
	else:
		pos = p0.lerp(p1, u)

	var q0: Quaternion = (a["orientation"] as Quaternion).normalized()
	var q1: Quaternion = (b["orientation"] as Quaternion).normalized()
	if q0.dot(q1) < 0.0:
		q1 = -q1
	var quat: Quaternion = q0.slerp(q1, u).normalized()

	var vel: Vector3 = v0.lerp(v1, u)
	var ang: Vector3 = (a["angular_vel"] as Vector3).lerp(b["angular_vel"] as Vector3, u)
	var rpm: Vector4 = (a["motor_rpm"] as Vector4).lerp(b["motor_rpm"] as Vector4, u)
	var thr: float = lerpf(float(a["throttle"]), float(b["throttle"]), u)

	var src: Dictionary = b if u >= 0.5 else a
	return {
		"schema_version": SCHEMA_VERSION,
		"peer_id": int(src["peer_id"]),
		"seq": int(src["seq"]),
		"sim_ms": roundi(target_ms),
		"position": pos,
		"orientation": quat,
		"velocity": vel,
		"angular_vel": ang,
		"motor_rpm": rpm,
		"throttle": thr,
		"armed": bool(src["armed"]),
		"class_id": String(src["class_id"]),
		"course_id": String(src["course_id"]),
		"lap": int(src["lap"]),
		"gate": int(src["gate"]),
		"extrapolated_ms": 0.0,
	}


static func extrapolate(last: Dictionary, target_ms: float, max_extrap_ms: float = DEFAULT_MAX_EXTRAP_MS) -> Dictionary:
	var cap_ms: float = maxf(0.0, max_extrap_ms)
	var raw_dt_ms: float = maxf(0.0, target_ms - float(last["sim_ms"]))
	var clamped_ms: float = minf(raw_dt_ms, cap_ms)
	var dt_s: float = clamped_ms * 0.001

	var p0: Vector3 = last["position"]
	var v0: Vector3 = last["velocity"]
	var q0: Quaternion = (last["orientation"] as Quaternion).normalized()
	var w0: Vector3 = last["angular_vel"]

	# Exponentially damped dead-reckoning so packet loss never causes runaway drift.
	var k: float = 2.5
	var eff_dt: float = (1.0 - exp(-k * dt_s)) / k if dt_s > 0.0 else 0.0
	var damp: float = exp(-k * dt_s)
	var pos: Vector3 = p0 + v0 * eff_dt
	var vel: Vector3 = v0 * damp

	var quat: Quaternion = q0
	var omega_mag: float = w0.length()
	if omega_mag > 0.0001 and eff_dt > 0.0:
		var angle: float = minf(omega_mag * eff_dt, PI * 0.5)
		var dq: Quaternion = Quaternion(w0 / omega_mag, angle)
		quat = (q0 * dq).normalized()

	var out: Dictionary = last.duplicate(true)
	out["sim_ms"] = int(last["sim_ms"]) + roundi(clamped_ms)
	out["position"] = pos
	out["orientation"] = quat
	out["velocity"] = vel
	out["angular_vel"] = w0 * damp
	out["extrapolated_ms"] = clamped_ms
	return out
