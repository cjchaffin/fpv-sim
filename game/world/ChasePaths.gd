extends RefCounted
## Deterministic closed-loop Catmull-Rom chase target splines for all Kiln maps.
## Evaluated purely from simulation time t and speed preset so headless checks
## and future 2.0 multiplayer snapshots can synchronize targets by phase/time.

const World := preload("res://site/World.gd")

const SPEED_COUNT: int = 4
const SPEED_LABELS: Array[String] = ["Off", "Slow", "Medium", "Fast"]
const SPEED_SCALES: Array[float] = [0.0, 0.65, 1.0, 1.45]
const ARC_SAMPLES: int = 256

static var _cache: Dictionary = {}

static func clamp_speed(value: int) -> int:
	return clampi(value, 0, SPEED_COUNT - 1)

static func speed_label(value: int) -> String:
	return SPEED_LABELS[clamp_speed(value)]

static func speed_scale(value: int) -> float:
	return SPEED_SCALES[clamp_speed(value)]

static func map_key(location: int) -> String:
	if location >= 0 and location < World.KEYS.size():
		return World.KEYS[location]
	return "Northbank"

static func _raw_defs(key: String) -> Array:
	match key:
		"Northbank":
			return [
				{
					"id": "northbank_drift",
					"name": "Northbank Drift Car",
					"kind": "car",
					"color": Color("ff6b35"),
					"accent": Color("ffe066"),
					"base_speed": 14.0,
					"phase_offset": 0.0,
					"bounds_half": Vector3(1.05, 0.78, 2.35),
					"bank_gain": 0.14,
					"points": [
						Vector3(-68.0, 0.0, 138.0),
						Vector3(24.0, 0.0, 146.0),
						Vector3(106.0, 0.0, 118.0),
						Vector3(118.0, 0.0, 26.0),
						Vector3(96.0, 0.0, -78.0),
						Vector3(14.0, 0.0, -118.0),
						Vector3(-82.0, 0.0, -88.0),
						Vector3(-104.0, 0.0, 18.0),
					],
				},
				{
					"id": "northbank_wing",
					"name": "Northbank Lead Wing",
					"kind": "wing",
					"color": Color("e8f1f2"),
					"accent": Color("34e5ff"),
					"base_speed": 18.0,
					"phase_offset": 0.35,
					"bounds_half": Vector3(1.15, 0.32, 0.75),
					"bank_gain": 1.45,
					"points": [
						Vector3(-125.0, 26.0, 115.0),
						Vector3(0.0, 32.0, 142.0),
						Vector3(128.0, 28.0, 95.0),
						Vector3(132.0, 22.0, -45.0),
						Vector3(64.0, 34.0, -135.0),
						Vector3(-72.0, 30.0, -132.0),
						Vector3(-136.0, 24.0, -35.0),
					],
				},
			]
		"Tideway":
			return [
				{
					"id": "tideway_tug",
					"name": "Tideway Chase Boat",
					"kind": "boat",
					"color": Color("fe6331"),
					"accent": Color("f5f2db"),
					"base_speed": 12.0,
					"phase_offset": 0.0,
					"bounds_half": Vector3(1.75, 1.45, 4.40),
					"bank_gain": 0.30,
					"points": [
						Vector3(106.0, 0.0, 138.0),
						Vector3(162.0, 0.0, 126.0),
						Vector3(188.0, 0.0, 42.0),
						Vector3(182.0, 0.0, -68.0),
						Vector3(148.0, 0.0, -148.0),
						Vector3(96.0, 0.0, -124.0),
						Vector3(98.0, 0.0, -24.0),
						Vector3(94.0, 0.0, 68.0),
					],
				},
				{
					"id": "tideway_wing",
					"name": "Tideway Coast Wing",
					"kind": "wing",
					"color": Color("f5f2db"),
					"accent": Color("41ad9c"),
					"base_speed": 18.0,
					"phase_offset": 0.4,
					"bounds_half": Vector3(1.15, 0.32, 0.75),
					"bank_gain": 1.45,
					"points": [
						Vector3(48.0, 28.0, 148.0),
						Vector3(156.0, 32.0, 132.0),
						Vector3(182.0, 26.0, 12.0),
						Vector3(154.0, 34.0, -138.0),
						Vector3(42.0, 30.0, -144.0),
						Vector3(-64.0, 26.0, -88.0),
						Vector3(-68.0, 28.0, 68.0),
					],
				},
			]
		"Mesa":
			return [
				{
					"id": "mesa_truck",
					"name": "Mesa Rally Truck",
					"kind": "truck",
					"color": Color("ef9b67"),
					"accent": Color("fee3aa"),
					"base_speed": 15.0,
					"phase_offset": 0.0,
					"bounds_half": Vector3(1.20, 1.10, 2.75),
					"bank_gain": 0.16,
					"points": [
						Vector3(-96.0, 0.0, 118.0),
						Vector3(16.0, 0.0, 132.0),
						Vector3(112.0, 0.0, 82.0),
						Vector3(118.0, 0.0, -34.0),
						Vector3(56.0, 0.0, -122.0),
						Vector3(-58.0, 0.0, -118.0),
						Vector3(-118.0, 0.0, -32.0),
						Vector3(-114.0, 0.0, 56.0),
					],
				},
				{
					"id": "mesa_wing",
					"name": "Mesa Canyon Wing",
					"kind": "wing",
					"color": Color("fee3aa"),
					"accent": Color("d47851"),
					"base_speed": 19.0,
					"phase_offset": 0.5,
					"bounds_half": Vector3(1.15, 0.32, 0.75),
					"bank_gain": 1.45,
					"points": [
						Vector3(-130.0, 30.0, 110.0),
						Vector3(0.0, 38.0, 145.0),
						Vector3(135.0, 32.0, 92.0),
						Vector3(140.0, 28.0, -76.0),
						Vector3(36.0, 36.0, -142.0),
						Vector3(-98.0, 34.0, -128.0),
						Vector3(-142.0, 28.0, -18.0),
					],
				},
			]
		"Meridian":
			return [
				{
					"id": "meridian_car",
					"name": "Meridian Street Car",
					"kind": "car",
					"color": Color("4ed5bc"),
					"accent": Color("ffb935"),
					"base_speed": 14.0,
					"phase_offset": 0.0,
					"bounds_half": Vector3(1.05, 0.78, 2.35),
					"bank_gain": 0.14,
					"points": [
						Vector3(-88.0, 0.0, 118.0),
						Vector3(0.0, 0.0, 128.0),
						Vector3(92.0, 0.0, 114.0),
						Vector3(114.0, 0.0, 18.0),
						Vector3(96.0, 0.0, -96.0),
						Vector3(0.0, 0.0, -118.0),
						Vector3(-94.0, 0.0, -92.0),
						Vector3(-112.0, 0.0, 16.0),
					],
				},
				{
					"id": "meridian_wing",
					"name": "Meridian Skyline Wing",
					"kind": "wing",
					"color": Color("f4efda"),
					"accent": Color("ff7138"),
					"base_speed": 18.0,
					"phase_offset": 0.3,
					"bounds_half": Vector3(1.15, 0.32, 0.75),
					"bank_gain": 1.45,
					"points": [
						Vector3(-124.0, 32.0, 124.0),
						Vector3(12.0, 40.0, 142.0),
						Vector3(128.0, 34.0, 108.0),
						Vector3(136.0, 30.0, -48.0),
						Vector3(84.0, 38.0, -134.0),
						Vector3(-68.0, 36.0, -132.0),
						Vector3(-134.0, 30.0, -24.0),
					],
				},
			]
		"Violet":
			return [
				{
					"id": "violet_drift",
					"name": "Violet Neon Drift Car",
					"kind": "car",
					"color": Color("ff389d"),
					"accent": Color("34e5ff"),
					"base_speed": 16.0,
					"phase_offset": 0.0,
					"bounds_half": Vector3(1.05, 0.78, 2.35),
					"bank_gain": 0.16,
					"neon": true,
					"points": [
						Vector3(-104.0, 0.0, 100.0),
						Vector3(0.0, 0.0, 100.0),
						Vector3(88.0, 0.0, 100.0),
						Vector3(88.0, 0.0, 0.0),
						Vector3(88.0, 0.0, -94.0),
						Vector3(0.0, 0.0, -94.0),
						Vector3(-104.0, 0.0, -94.0),
						Vector3(-104.0, 0.0, 0.0),
					],
				},
				{
					"id": "violet_wing",
					"name": "Violet Night Wing",
					"kind": "wing",
					"color": Color("ad67ff"),
					"accent": Color("34e5ff"),
					"base_speed": 19.0,
					"phase_offset": 0.45,
					"bounds_half": Vector3(1.15, 0.32, 0.75),
					"bank_gain": 1.45,
					"neon": true,
					"points": [
						Vector3(-132.0, 28.0, 122.0),
						Vector3(0.0, 36.0, 136.0),
						Vector3(128.0, 30.0, 112.0),
						Vector3(134.0, 26.0, -32.0),
						Vector3(96.0, 36.0, -132.0),
						Vector3(-56.0, 32.0, -134.0),
						Vector3(-136.0, 26.0, -18.0),
					],
				},
			]
		"Estuary":
			return [
				{
					"id": "estuary_boat",
					"name": "Estuary Patrol Boat",
					"kind": "boat",
					"color": Color("d96336"),
					"accent": Color("f5f4df"),
					"base_speed": 16.0,
					"phase_offset": 0.0,
					"bounds_half": Vector3(1.90, 1.55, 4.80),
					"bank_gain": 0.28,
					"points": [
						Vector3(-280.0, -2.4, 340.0),
						Vector3(180.0, -2.4, 380.0),
						Vector3(460.0, -2.4, 160.0),
						Vector3(440.0, -2.4, -220.0),
						Vector3(140.0, -2.4, -410.0),
						Vector3(-240.0, -2.4, -360.0),
						Vector3(-450.0, -2.4, -120.0),
						Vector3(-420.0, -2.4, 180.0),
					],
				},
				{
					"id": "estuary_wing",
					"name": "Estuary Lead Wing",
					"kind": "wing",
					"color": Color("f5f4df"),
					"accent": Color("f1b32f"),
					"base_speed": 24.0,
					"phase_offset": 0.25,
					"bounds_half": Vector3(1.30, 0.36, 0.85),
					"bank_gain": 1.45,
					"points": [
						Vector3(-420.0, 36.0, 420.0),
						Vector3(160.0, 48.0, 480.0),
						Vector3(540.0, 40.0, 180.0),
						Vector3(520.0, 34.0, -260.0),
						Vector3(140.0, 46.0, -520.0),
						Vector3(-340.0, 42.0, -460.0),
						Vector3(-540.0, 34.0, -80.0),
					],
				},
			]
		_:
			return _raw_defs("Northbank")

static func _catmull(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3, u: float) -> Vector3:
	var u2: float = u * u
	var u3: float = u2 * u
	return 0.5 * (
		(2.0 * p1)
		+ (-p0 + p2) * u
		+ (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2
		+ (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3
	)

static func _catmull_deriv(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3, u: float) -> Vector3:
	var u2: float = u * u
	return 0.5 * (
		(-p0 + p2)
		+ 2.0 * (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u
		+ 3.0 * (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u2
	)

static func _sample_raw(pts: Array, param: float) -> Dictionary:
	var n: int = pts.size()
	var wrapped: float = fposmod(param, float(n))
	var seg: int = int(floor(wrapped)) % n
	var u: float = wrapped - floor(wrapped)
	var p0: Vector3 = pts[(seg - 1 + n) % n]
	var p1: Vector3 = pts[seg]
	var p2: Vector3 = pts[(seg + 1) % n]
	var p3: Vector3 = pts[(seg + 2) % n]
	var pos: Vector3 = _catmull(p0, p1, p2, p3, u)
	var d1: Vector3 = _catmull_deriv(p0, p1, p2, p3, u)
	return {"pos": pos, "d1": d1}

static func _compile(def: Dictionary) -> Dictionary:
	var pts: Array = def["points"]
	var n: int = pts.size()
	var samples: PackedVector3Array = PackedVector3Array()
	var cum_len: PackedFloat64Array = PackedFloat64Array()
	samples.resize(ARC_SAMPLES + 1)
	cum_len.resize(ARC_SAMPLES + 1)
	var total: float = 0.0
	for i in range(ARC_SAMPLES + 1):
		var param: float = float(n) * float(i) / float(ARC_SAMPLES)
		var s: Dictionary = _sample_raw(pts, param)
		var p: Vector3 = s["pos"]
		samples[i] = p
		if i > 0:
			total += p.distance_to(samples[i - 1])
		cum_len[i] = total
	var out: Dictionary = def.duplicate(true)
	out["samples"] = samples
	out["cum_len"] = cum_len
	out["length"] = maxf(total, 1.0)
	return out

static func targets_for_location(location: int) -> Array:
	var key: String = map_key(location)
	if not _cache.has(key):
		var compiled: Array = []
		for raw in _raw_defs(key):
			compiled.append(_compile(raw))
		_cache[key] = compiled
	return _cache[key]

static func _param_at_distance(compiled: Dictionary, dist: float) -> float:
	var total: float = float(compiled["length"])
	var d: float = fposmod(dist, total)
	var cum: PackedFloat64Array = compiled["cum_len"]
	var lo: int = 0
	var hi: int = ARC_SAMPLES
	while lo + 1 < hi:
		var mid: int = (lo + hi) >> 1
		if cum[mid] <= d:
			lo = mid
		else:
			hi = mid
	var d0: float = cum[lo]
	var d1: float = cum[hi]
	var frac: float = 0.0 if d1 <= d0 else (d - d0) / (d1 - d0)
	var n: int = (compiled["points"] as Array).size()
	return float(n) * (float(lo) + frac) / float(ARC_SAMPLES)

static func evaluate(compiled: Dictionary, sim_time: float, speed_preset: int) -> Dictionary:
	var scale: float = speed_scale(speed_preset)
	var speed: float = float(compiled["base_speed"]) * scale
	var total: float = float(compiled["length"])
	var phase_offset: float = float(compiled.get("phase_offset", 0.0))
	var period: float = total / maxf(speed, 0.001)
	var dist: float = phase_offset * total + speed * sim_time
	var phase: float = fposmod(dist / total, 1.0)
	var pts: Array = compiled["points"]
	var param: float = _param_at_distance(compiled, dist)
	var cur: Dictionary = _sample_raw(pts, param)
	var pos: Vector3 = cur["pos"]
	var raw_tan: Vector3 = cur["d1"]
	var forward: Vector3 = raw_tan.normalized() if raw_tan.length_squared() > 1e-8 else Vector3.FORWARD
	var velocity: Vector3 = forward * speed

	# Estimate lateral curvature from a short forward/backward arc sample for smooth banking.
	var ds: float = 2.0
	var p_prev: Dictionary = _sample_raw(pts, _param_at_distance(compiled, dist - ds))
	var p_next: Dictionary = _sample_raw(pts, _param_at_distance(compiled, dist + ds))
	var f_prev: Vector3 = (p_prev["d1"] as Vector3).normalized()
	var f_next: Vector3 = (p_next["d1"] as Vector3).normalized()
	var right_flat: Vector3 = Vector3(-forward.z, 0.0, forward.x)
	if right_flat.length_squared() > 1e-8:
		right_flat = right_flat.normalized()
	else:
		right_flat = Vector3.RIGHT
	var curvature: float = (f_next - f_prev).dot(right_flat) / (2.0 * ds)
	var bank_gain: float = float(compiled.get("bank_gain", 0.15))
	var bank: float = clampf(-curvature * speed * bank_gain * 0.25, -0.78, 0.78)
	var yaw: float = atan2(-forward.x, -forward.z)
	var horiz: float = sqrt(forward.x * forward.x + forward.z * forward.z)
	var pitch: float = atan2(forward.y, maxf(horiz, 1e-4))
	var basis_orient: Basis = Basis.from_euler(Vector3(pitch, yaw, bank), EULER_ORDER_YXZ)

	return {
		"id": str(compiled["id"]),
		"name": str(compiled["name"]),
		"kind": str(compiled["kind"]),
		"position": pos,
		"velocity": velocity,
		"forward": forward,
		"basis": basis_orient,
		"yaw": yaw,
		"pitch": pitch,
		"bank": bank,
		"speed": speed,
		"phase": phase,
		"period": period,
		"bounds_half": compiled["bounds_half"],
	}

static func proximity_to_obb(point: Vector3, pose: Dictionary, radius: float = 0.25) -> Dictionary:
	var center: Vector3 = pose["position"]
	var half: Vector3 = pose["bounds_half"]
	var basis_orient: Basis = pose["basis"]
	var local: Vector3 = basis_orient.inverse() * (point - center)
	var clamped: Vector3 = Vector3(
		clampf(local.x, -half.x, half.x),
		clampf(local.y, -half.y, half.y),
		clampf(local.z, -half.z, half.z)
	)
	var outside_vec: Vector3 = local - clamped
	var outside_dist: float = outside_vec.length()
	var clearance: float = outside_dist - radius
	var inside: bool = outside_dist <= 1e-6
	if inside:
		var pen_x: float = half.x - absf(local.x)
		var pen_y: float = half.y - absf(local.y)
		var pen_z: float = half.z - absf(local.z)
		clearance = -minf(pen_x, minf(pen_y, pen_z)) - radius
	return {
		"hit": clearance <= 0.0,
		"clearance": clearance,
		"distance": center.distance_to(point),
	}
