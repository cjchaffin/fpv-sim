extends RefCounted
## Fly-to-Build track creator: reuses Kiln's 3D DVR Recording spline to place
## velocity-oriented gates automatically at turn apexes, altitude transitions,
## and straightaway intervals, while preserving live mid-flight gate drops.

const World := preload("res://site/World.gd")
const Recording := preload("res://practice/Recording.gd")
const Course := preload("res://race/Course.gd")

const SAMPLE_STEP_MS := 50
const MIN_SPEED := 2.0
const DEFAULT_MIN_SPACING := 18.0
const DEFAULT_MAX_SPACING := 55.0
const ESTUARY_MAX_SPACING := 140.0
const APEX_CURVATURE := 0.032 # rad/m horizontal turn rate
const SHARP_CURVATURE := 0.085 # rad/m -> flag/pylon hairpin
const DIVE_PITCH_DEG := 26.0
const ALT_TRANSITION_M := 6.0
const MIN_CLEARANCE_Y := 2.2
const FLAG_APEX_OFFSET := 2.6

var recording_active := false
var location := 0
var pad_id := "apron"
var live_drops: Array[Dictionary] = []
var error := ""


func begin_recording(site_location: int, launch_pad_id: String) -> bool:
	error = ""
	if site_location < 0 or site_location >= World.KEYS.size():
		error = "Invalid map for track recording."
		return false
	if not (launch_pad_id in Recording.PADS[site_location]):
		error = "Select a valid launch pad before recording a track."
		return false
	location = site_location
	pad_id = launch_pad_id
	live_drops.clear()
	recording_active = true
	return true


func cancel_recording() -> void:
	recording_active = false
	live_drops.clear()


static func _yaw_from_vec(v: Vector3) -> float:
	# Kiln convention: yaw=0 -> -Z, yaw=+90deg -> +X
	var horiz := Vector2(v.x, -v.z)
	if horiz.length_squared() < 1e-6:
		return 0.0
	return Course.normalize_yaw_deg(rad_to_deg(atan2(horiz.x, horiz.y)))


static func _pitch_from_vec(v: Vector3) -> float:
	var horiz := Vector2(v.x, v.z).length()
	if horiz < 1e-4 and absf(v.y) < 1e-4:
		return 0.0
	return clampf(rad_to_deg(atan2(v.y, maxf(horiz, 0.001))), -80.0, 80.0)


static func _forward_from_state(state: Dictionary) -> Vector3:
	var v: Vector3 = state.get("v", Vector3.ZERO)
	if v.length() >= MIN_SPEED:
		return v.normalized()
	var q = state.get("q", Quaternion.IDENTITY)
	if q is Quaternion and q.is_finite():
		var f: Vector3 = (Basis(q.normalized()) * Vector3.FORWARD).normalized()
		if f.is_finite() and f.length_squared() > 0.1:
			return f
	return Vector3.FORWARD


func drop_gate_live(state: Dictionary, requested_type := "") -> Dictionary:
	if not recording_active or not state is Dictionary or not state.has("p"):
		return {}
	var pos: Vector3 = state.p
	if not pos.is_finite():
		return {}
	var fwd := _forward_from_state(state)
	var yaw := _yaw_from_vec(fwd)
	var pitch := _pitch_from_vec(fwd)
	var gtype := Course.normalize_gate_type(requested_type)
	if gtype.is_empty():
		gtype = "dive" if pitch <= -DIVE_PITCH_DEG else "standard"
	var gate_pitch := pitch if gtype == "dive" else 0.0
	var placed_pos := Vector3(pos.x, maxf(pos.y, MIN_CLEARANCE_Y), pos.z)
	var drop := {
		"tick": int(state.get("tick", 0)),
		"position": placed_pos,
		"yaw": yaw,
		"pitch": gate_pitch,
		"type": gtype,
		"live": true,
	}
	live_drops.append(drop)
	return drop


static func extract_samples(tape: Recording, step_ms := SAMPLE_STEP_MS) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if tape == null or tape.count < 2:
		return out
	var start_t := tape.first_arm_tick()
	if start_t < 0:
		start_t = tape.start_tick
	var end_t := tape.end_tick
	if end_t <= start_t:
		return out
	var t := float(start_t)
	while t <= float(end_t):
		var s := tape.sample(t)
		if not s.is_empty() and s.get("p") is Vector3 and s.p.is_finite():
			out.append({
				"tick": int(roundi(t)),
				"p": s.p,
				"v": s.get("v", Vector3.ZERO),
				"q": s.get("q", Quaternion.IDENTITY),
				"armed": bool(s.get("armed", true)),
			})
		t += float(step_ms)
	if out.is_empty() or out[out.size() - 1].tick < end_t:
		var last := tape.sample(float(end_t))
		if not last.is_empty():
			out.append({
				"tick": end_t,
				"p": last.p,
				"v": last.get("v", Vector3.ZERO),
				"q": last.get("q", Quaternion.IDENTITY),
				"armed": bool(last.get("armed", true)),
			})
	return out


func stop_and_generate(tape: Recording, options := {}):
	recording_active = false
	var samples := extract_samples(tape, int(options.get("step_ms", SAMPLE_STEP_MS)))
	var opts := options.duplicate()
	opts["location"] = tape.location if tape and tape.location >= 0 else location
	opts["pad_id"] = tape.pad_id if tape and not tape.pad_id.is_empty() else pad_id
	opts["live_drops"] = live_drops.duplicate(true)
	return generate_from_samples(samples, opts)


static func generate_from_samples(raw_samples: Array, options := {}):
	var loc := int(options.get("location", 0))
	var pad := str(options.get("pad_id", Recording.PADS[loc][0] if loc >= 0 and loc < Recording.PADS.size() else "apron"))
	var map_name: String = World.KEYS[loc] if loc >= 0 and loc < World.KEYS.size() else "Northbank"
	var course_name := str(options.get("name", "%s Custom Track" % map_name)).strip_edges()
	var min_spacing := float(options.get("min_spacing", DEFAULT_MIN_SPACING))
	var default_max := ESTUARY_MAX_SPACING if map_name == "Estuary" else DEFAULT_MAX_SPACING
	var max_spacing := float(options.get("max_spacing", default_max))
	var drops: Array = options.get("live_drops", [])

	# Filter to moving airborne spline points and compute 3D and horizontal arc lengths.
	var pts: Array[Dictionary] = []
	var arc := 0.0
	var h_arc := 0.0
	for s in raw_samples:
		if not s is Dictionary or not s.has("p"):
			continue
		var p: Vector3 = s.p
		var v: Vector3 = s.get("v", Vector3.ZERO)
		if not p.is_finite() or not v.is_finite():
			continue
		if v.length() < MIN_SPEED and pts.is_empty():
			continue
		if not pts.is_empty():
			var prev_p: Vector3 = pts[pts.size() - 1].p
			var d: float = p.distance_to(prev_p)
			if d < 0.35:
				continue
			arc += d
			h_arc += Vector2(p.x - prev_p.x, p.z - prev_p.z).length()
		pts.append({
			"tick": int(s.get("tick", pts.size() * SAMPLE_STEP_MS)),
			"p": p,
			"v": v,
			"q": s.get("q", Quaternion.IDENTITY),
			"arc": arc,
			"h_arc": h_arc,
		})

	var candidates: Array[Dictionary] = []

	# 1. Start with pilot live-dropped gates (highest priority).
	for drop in drops:
		if drop is Dictionary and drop.has("position"):
			var d_arc := _nearest_arc(pts, drop.position)
			candidates.append({
				"arc": d_arc,
				"priority": 100,
				"position": drop.position,
				"yaw": float(drop.get("yaw", 0.0)),
				"pitch": float(drop.get("pitch", 0.0)),
				"type": str(drop.get("type", "standard")),
				"reason": "live",
			})

	if pts.size() >= 3:
		# Compute smoothed tangent, horizontal curvature, and vertical pitch at each spline sample.
		var curvatures := PackedFloat32Array()
		var turn_signs := PackedFloat32Array()
		var pitches := PackedFloat32Array()
		var dirs: Array[Vector3] = []
		curvatures.resize(pts.size())
		turn_signs.resize(pts.size())
		pitches.resize(pts.size())
		for i in pts.size():
			var i0 := maxi(0, i - 2)
			var i1 := mini(pts.size() - 1, i + 2)
			var seg: Vector3 = pts[i1].p - pts[i0].p
			var dir: Vector3 = pts[i].v.normalized() if pts[i].v.length() >= MIN_SPEED else (seg.normalized() if seg.length() > 0.01 else Vector3.FORWARD)
			dirs.append(dir)
			pitches[i] = _pitch_from_vec(dir)
		for i in pts.size():
			if i < 2 or i >= pts.size() - 2:
				curvatures[i] = 0.0
				turn_signs[i] = 0.0
				continue
			var h_prev := Vector2(dirs[i - 2].x, -dirs[i - 2].z)
			var h_next := Vector2(dirs[i + 2].x, -dirs[i + 2].z)
			var ds_h := float(pts[i + 2].h_arc) - float(pts[i - 2].h_arc)
			if h_prev.length() > 0.15 and h_next.length() > 0.15 and ds_h >= 0.4:
				var signed_ang := h_prev.normalized().angle_to(h_next.normalized())
				curvatures[i] = absf(signed_ang) / ds_h
				turn_signs[i] = 1.0 if signed_ang >= 0.0 else -1.0
			else:
				curvatures[i] = 0.0
				turn_signs[i] = 0.0

		# 2. Start / Finish gate near start of spline (after ~8m of movement).
		var start_idx := 0
		for i in pts.size():
			if pts[i].arc >= 8.0:
				start_idx = i
				break
		candidates.append(_candidate_at(pts, dirs, pitches, start_idx, 90, "standard", "start"))

		# 3. Turn apexes (group contiguous same-direction curved runs; pick curvature-weighted apex).
		var site_limit := World.limit(loc) - 2.0
		var ti := 2
		while ti < pts.size() - 2:
			if curvatures[ti] < APEX_CURVATURE:
				ti += 1
				continue
			var run_sign: float = turn_signs[ti]
			var run_start := ti
			var run_end := ti
			var peak_k: float = curvatures[ti]
			while run_end + 1 < pts.size() - 2 and curvatures[run_end + 1] >= APEX_CURVATURE and turn_signs[run_end + 1] == run_sign:
				run_end += 1
				if curvatures[run_end] > peak_k:
					peak_k = curvatures[run_end]
			var is_sharp := peak_k >= SHARP_CURVATURE
			var apex_start := run_start
			var apex_end := run_end
			if is_sharp:
				while apex_start < run_end and curvatures[apex_start] < SHARP_CURVATURE:
					apex_start += 1
				while apex_end > apex_start and curvatures[apex_end] < SHARP_CURVATURE:
					apex_end -= 1
			var apex_idx := _turn_apex_index(pts, curvatures, apex_start, apex_end)
			if is_sharp:
				candidates.append(_flag_apex_candidate_at(pts, dirs, apex_idx, 75, site_limit))
			else:
				candidates.append(_candidate_at(pts, dirs, pitches, apex_idx, 70, "standard", "apex"))
			ti = run_end + 1

		# 4. Altitude transitions (steep dives or vertical climbs).
		var di := 2
		while di < pts.size() - 2:
			if pitches[di] <= -DIVE_PITCH_DEG:
				var dive_start := di
				var dive_end := di
				var min_pitch: float = pitches[di]
				while dive_end + 1 < pts.size() - 2 and pitches[dive_end + 1] <= -DIVE_PITCH_DEG:
					dive_end += 1
					if pitches[dive_end] < min_pitch:
						min_pitch = pitches[dive_end]
				var steep_indices: Array[int] = []
				var descending_steep: Array[int] = []
				for j in range(dive_start, dive_end + 1):
					if pitches[j] <= min_pitch + 1.5:
						steep_indices.append(j)
						var y_prev: float = float(pts[maxi(0, j - 1)].p.y)
						var y_next: float = float(pts[mini(pts.size() - 1, j + 1)].p.y)
						if y_next < y_prev - 0.05:
							descending_steep.append(j)
				var pick_pool: Array[int] = descending_steep if not descending_steep.is_empty() else steep_indices
				var dive_idx: int = pick_pool[pick_pool.size() >> 1] if not pick_pool.is_empty() else ((dive_start + dive_end) >> 1)
				candidates.append(_candidate_at(pts, dirs, pitches, dive_idx, 80, "dive", "dive"))
				di = dive_end + 1
				continue
			var i_prev := maxi(0, di - 4)
			var i_next := mini(pts.size() - 1, di + 4)
			var dy: float = float(pts[i_next].p.y) - float(pts[i_prev].p.y)
			if absf(dy) >= ALT_TRANSITION_M and absf(pitches[di]) >= 16.0:
				candidates.append(_candidate_at(pts, dirs, pitches, di, 65, "standard", "altitude"))
			di += 1

		# 5. Select non-overlapping prioritized candidates first.
		candidates.sort_custom(func(a, b): return a.priority > b.priority)
		var kept: Array[Dictionary] = []
		for cand in candidates:
			if _far_enough(kept, cand, min_spacing):
				kept.append(cand)
		kept.sort_custom(func(a, b): return a.arc < b.arc)

		# 6. Fill long straightaway gaps exceeding max_spacing.
		var filled: Array[Dictionary] = []
		if kept.is_empty():
			kept.append(_candidate_at(pts, dirs, pitches, 0, 90, "standard", "start"))
			kept.append(_candidate_at(pts, dirs, pitches, pts.size() - 1, 50, "standard", "finish"))
		for i in kept.size():
			filled.append(kept[i])
			if i + 1 < kept.size():
				var gap: float = kept[i + 1].arc - kept[i].arc
				if gap > max_spacing:
					var count := int(floor(gap / max_spacing))
					var step := gap / float(count + 1)
					for k in range(1, count + 1):
						var target_arc: float = kept[i].arc + step * float(k)
						var idx := _index_at_arc(pts, target_arc)
						var mid := _candidate_at(pts, dirs, pitches, idx, 40, "standard", "straight")
						if _far_enough(filled, mid, min_spacing * 0.85) and mid.position.distance_to(kept[i + 1].position) >= min_spacing * 0.85:
							filled.append(mid)
		# Ensure tail of flight has a closing gate if far from last kept gate.
		var tail_gap: float = pts[pts.size() - 1].arc - filled[filled.size() - 1].arc
		if tail_gap >= maxf(min_spacing, max_spacing * 0.5):
			var tail_idx := _index_at_arc(pts, pts[pts.size() - 1].arc - 4.0)
			var tail_cand := _candidate_at(pts, dirs, pitches, tail_idx, 50, "standard", "finish")
			if _far_enough(filled, tail_cand, min_spacing):
				filled.append(tail_cand)
		filled.sort_custom(func(a, b): return a.arc < b.arc)
		candidates = filled
	else:
		candidates.sort_custom(func(a, b): return a.arc < b.arc)

	# Cap to Course.MAX_GATES and enforce at least 2 gates if possible.
	if candidates.size() > Course.MAX_GATES:
		candidates.resize(Course.MAX_GATES)

	var gate_list: Array = []
	for i in candidates.size():
		var c: Dictionary = candidates[i]
		var lbl := "Start / Finish" if i == 0 else _reason_label(str(c.get("reason", "")), i)
		var g := Course.make_gate(i, c.position, float(c.yaw), str(c.type), float(c.get("pitch", 0.0)), lbl)
		if g.type == "flag" and c.has("pass_side"):
			var ps := int(c.get("pass_side", 0))
			if ps == -1 or ps == 1:
				g["pass_side"] = ps
		gate_list.append(g)

	var payload := {
		"schema_version": Course.SCHEMA_VERSION,
		"id": str(options.get("id", Course.make_custom_id(course_name, map_name))),
		"name": course_name,
		"map": map_name,
		"location": loc,
		"pad_id": pad,
		"laps": int(options.get("laps", 3)),
		"closed": bool(options.get("closed", true)),
		"stock": false,
		"author": str(options.get("author", "Pilot")),
		"created_utc": Time.get_datetime_string_from_system(true) + "Z",
		"gates": gate_list,
	}
	return Course.from_dict(payload, false)


static func _turn_apex_index(pts: Array[Dictionary], curvatures: PackedFloat32Array, start_idx: int, end_idx: int) -> int:
	if start_idx >= end_idx:
		return start_idx
	var weights := PackedFloat32Array()
	weights.resize(end_idx - start_idx + 1)
	var total_w := 0.0
	for j in range(start_idx, end_idx + 1):
		var h0 := float(pts[maxi(0, j - 1)].h_arc)
		var h1 := float(pts[mini(pts.size() - 1, j + 1)].h_arc)
		var step_h := maxf(0.5 * (h1 - h0), 0.1)
		var w := float(curvatures[j]) * step_h
		weights[j - start_idx] = w
		total_w += w
	if total_w <= 1e-6:
		return (start_idx + end_idx) >> 1
	var half := total_w * 0.5
	var acc := 0.0
	for j in range(start_idx, end_idx + 1):
		acc += weights[j - start_idx]
		if acc >= half:
			return j
	return (start_idx + end_idx) >> 1


static func _flag_apex_candidate_at(pts: Array[Dictionary], dirs: Array[Vector3], idx: int, priority: int, site_limit: float) -> Dictionary:
	var p: Vector3 = pts[idx].p
	var pos := Vector3(p.x, maxf(p.y, MIN_CLEARANCE_Y), p.z)
	var i0 := maxi(0, idx - 2)
	var i1 := mini(pts.size() - 1, idx + 2)
	var in_h := Vector3(dirs[i0].x, 0.0, dirs[i0].z)
	var out_h := Vector3(dirs[i1].x, 0.0, dirs[i1].z)
	var yaw := _yaw_from_vec(dirs[idx])
	var pass_side := 0
	if in_h.length_squared() > 0.04 and out_h.length_squared() > 0.04:
		in_h = in_h.normalized()
		out_h = out_h.normalized()
		var inward := out_h - in_h
		var bis := in_h + out_h
		if bis.length_squared() > 0.04:
			yaw = _yaw_from_vec(bis.normalized())
		if inward.length_squared() > 1e-4:
			inward = inward.normalized()
			pos += inward * FLAG_APEX_OFFSET
			pos = Vector3(clampf(pos.x, -site_limit, site_limit), pos.y, clampf(pos.z, -site_limit, site_limit))
			var yaw_rad := deg_to_rad(yaw)
			var right := Vector3(cos(yaw_rad), 0.0, sin(yaw_rad))
			var outward := -inward
			pass_side = 1 if outward.dot(right) >= 0.0 else -1
	var cand := {
		"arc": pts[idx].arc,
		"priority": priority,
		"position": pos,
		"yaw": yaw,
		"pitch": 0.0,
		"type": "flag",
		"reason": "apex",
	}
	if pass_side != 0:
		cand["pass_side"] = pass_side
	return cand


static func _candidate_at(pts: Array[Dictionary], dirs: Array[Vector3], pitches: PackedFloat32Array, idx: int, priority: int, gtype: String, reason: String) -> Dictionary:
	var p: Vector3 = pts[idx].p
	var pos := Vector3(p.x, maxf(p.y, MIN_CLEARANCE_Y), p.z)
	var d: Vector3 = dirs[idx]
	return {
		"arc": pts[idx].arc,
		"priority": priority,
		"position": pos,
		"yaw": _yaw_from_vec(d),
		"pitch": pitches[idx] if gtype == "dive" else 0.0,
		"type": gtype,
		"reason": reason,
	}


static func _far_enough(kept: Array[Dictionary], cand: Dictionary, min_dist: float) -> bool:
	for k in kept:
		if absf(float(k.arc) - float(cand.arc)) < min_dist or k.position.distance_to(cand.position) < min_dist * 0.75:
			return false
	return true


static func _index_at_arc(pts: Array[Dictionary], target_arc: float) -> int:
	var best := 0
	var best_err := INF
	for i in pts.size():
		var err := absf(float(pts[i].arc) - target_arc)
		if err < best_err:
			best_err = err
			best = i
	return best


static func _nearest_arc(pts: Array[Dictionary], pos: Vector3) -> float:
	if pts.is_empty():
		return 0.0
	var best := 0.0
	var best_d := INF
	for p in pts:
		var d: float = p.p.distance_squared_to(pos)
		if d < best_d:
			best_d = d
			best = p.arc
	return best


static func _reason_label(reason: String, idx: int) -> String:
	match reason:
		"live": return "Dropped %02d" % (idx + 1)
		"apex": return "Apex %02d" % (idx + 1)
		"dive": return "Dive %02d" % (idx + 1)
		"altitude": return "Climb %02d" % (idx + 1)
		_: return "Gate %02d" % (idx + 1)
