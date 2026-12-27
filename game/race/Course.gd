extends RefCounted
## Shareable, versioned race course schema, validation, geometry basis, and
## user-library JSON persistence (user://courses-v1/). Never touches flight core.

const World := preload("res://site/World.gd")
const Recording := preload("res://practice/Recording.gd")

const SCHEMA_VERSION := 1
const FOLDER := "courses-v1"
const MAX_GATES := 64
const MIN_GATES := 2
const MAX_LAPS := 20
const MAX_JSON_BYTES := 256 * 1024
const GATE_TYPES := ["standard", "flag", "dive"]
const GATE_LABELS := {
	"standard": "Standard Gate",
	"flag": "Flag / Pylon",
	"dive": "Dive Gate",
}
const DEFAULT_DIMS := {
	"standard": {"width": 6.0, "height": 4.8, "depth": 2.4},
	"flag": {"width": 5.0, "height": 8.0, "depth": 2.0},
	"dive": {"width": 6.4, "height": 6.4, "depth": 2.6},
}
const SHARP_TURN_DEG := 40.0

var schema_version := SCHEMA_VERSION
var id := ""
var name := ""
var map_key := "Northbank"
var location := 0
var pad_id := "apron"
var laps := 3
var closed := true
var stock := false
var author := "Pilot"
var created_utc := ""
var gates: Array[Dictionary] = []
var error := ""


static func normalize_gate_type(raw: String) -> String:
	var key := raw.strip_edges().to_lower()
	if key == "double" or key == "split_s" or key == "split-s":
		return "standard"
	if key == "pylon":
		return "flag"
	return key if key in GATE_TYPES else ""


static func gate_label(type_id: String) -> String:
	return str(GATE_LABELS.get(type_id, "Standard Gate"))


static func _finite_num(v) -> bool:
	return typeof(v) in [TYPE_INT, TYPE_FLOAT] and is_finite(float(v))


static func sanitize_id(raw: String) -> String:
	var out := ""
	for ch in raw.strip_edges().to_lower():
		var code := ch.unicode_at(0)
		var is_alpha := code >= 97 and code <= 122
		var is_digit := code >= 48 and code <= 57
		if is_alpha or is_digit or ch in [".", "-", "_"]:
			out += ch
		elif ch == " " and not out.ends_with("-"):
			out += "-"
		if out.length() >= 72:
			break
	out = out.strip_edges()
	while out.begins_with(".") or out.begins_with("-"):
		out = out.substr(1)
	while out.ends_with(".") or out.ends_with("-"):
		out = out.substr(0, out.length() - 1)
	if out.is_empty() or ".." in out or "/" in out or "\\" in out:
		return ""
	return out


static func make_custom_id(course_name: String, map_name: String) -> String:
	var slug := sanitize_id(course_name)
	if slug.is_empty():
		slug = "track"
	var m := sanitize_id(map_name)
	if m.is_empty():
		m = "map"
	return "custom.%s.%s.v1" % [m, slug]


static func normalize_yaw_deg(deg: float) -> float:
	var wrapped := fmod(deg + 180.0, 360.0)
	if wrapped < 0.0:
		wrapped += 360.0
	return wrapped - 180.0


static func make_gate(index: int, pos: Vector3, yaw_deg: float, gate_type := "standard", pitch_deg := 0.0, label := "") -> Dictionary:
	var t := normalize_gate_type(gate_type)
	if t.is_empty():
		t = "standard"
	var dims: Dictionary = DEFAULT_DIMS[t]
	var p_deg := clampf(pitch_deg, -85.0, 85.0)
	if t == "dive" and absf(p_deg) < 10.0:
		p_deg = -45.0
	return {
		"id": "g%02d" % (index + 1),
		"type": t,
		"position": Vector3(pos.x, pos.y, pos.z),
		"yaw": normalize_yaw_deg(yaw_deg),
		"pitch": p_deg,
		"width": float(dims.width),
		"height": float(dims.height),
		"depth": float(dims.depth),
		"label": label if not label.is_empty() else ("Start / Finish" if index == 0 else "Gate %02d" % (index + 1)),
	}


static func gate_basis(gate: Dictionary) -> Dictionary:
	var yaw := deg_to_rad(float(gate.get("yaw", 0.0)))
	var pitch := deg_to_rad(clampf(float(gate.get("pitch", 0.0)), -85.0, 85.0))
	var cp := cos(pitch)
	var sp := sin(pitch)
	# Godot Kiln convention: yaw=0 faces -Z (North), yaw=+90deg faces +X (East).
	var forward := Vector3(sin(yaw) * cp, sp, -cos(yaw) * cp).normalized()
	var right := Vector3(cos(yaw), 0.0, sin(yaw)).normalized()
	var up := right.cross(forward).normalized()
	return {"forward": forward, "right": right, "up": up}


static func gate_transform(gate: Dictionary) -> Transform3D:
	var b := gate_basis(gate)
	# Basis columns: X = right, Y = up, Z = -forward (so -Z points forward).
	var basis := Basis(b.right, b.up, -b.forward).orthonormalized()
	var pos: Vector3 = gate.get("position", Vector3.ZERO)
	return Transform3D(basis, pos)


static func _horiz_dir(v: Vector3, fallback := Vector3.FORWARD) -> Vector3:
	var h := Vector3(v.x, 0.0, v.z)
	if h.length_squared() > 1e-4:
		return h.normalized()
	var fb := Vector3(fallback.x, 0.0, fallback.z)
	return fb.normalized() if fb.length_squared() > 1e-4 else Vector3.FORWARD


static func signed_horiz_turn_deg(a: Vector3, b: Vector3) -> float:
	var ha := _horiz_dir(a)
	var hb := _horiz_dir(b)
	# Godot Y-up: right turn has cross.y < 0, so -cross.y > 0 => positive right turn.
	return rad_to_deg(atan2(-ha.cross(hb).y, clampf(ha.dot(hb), -1.0, 1.0)))


static func gate_turn_info(gates_arr: Array, index: int, is_closed := true) -> Dictionary:
	var empty := {
		"has_next": false,
		"next_index": -1,
		"prev_index": -1,
		"turn_deg": 0.0,
		"turn_abs": 0.0,
		"turn_sign": 0.0,
		"sharp": false,
		"in_dir": Vector3.FORWARD,
		"out_dir": Vector3.FORWARD,
		"next_dir": Vector3.FORWARD,
	}
	var n := gates_arr.size()
	if n < 2 or index < 0 or index >= n:
		return empty
	var next_idx := (index + 1) % n if is_closed else (index + 1 if index + 1 < n else -1)
	if next_idx < 0:
		return empty
	var prev_idx := (index - 1 + n) % n if is_closed else (index - 1 if index > 0 else -1)
	var g: Dictionary = gates_arr[index]
	var g_next: Dictionary = gates_arr[next_idx]
	var b := gate_basis(g)
	var fwd_h := _horiz_dir(b.forward)
	var next_vec: Vector3 = g_next.position - g.position
	var next_dir: Vector3 = next_vec.normalized() if next_vec.length_squared() > 1e-4 else b.forward
	var out_h := _horiz_dir(next_vec, fwd_h)
	var in_h := fwd_h
	if prev_idx >= 0:
		var prev_vec: Vector3 = g.position - gates_arr[prev_idx].position
		if Vector2(prev_vec.x, prev_vec.z).length_squared() > 0.04:
			in_h = _horiz_dir(prev_vec, fwd_h)
	var in_turn := signed_horiz_turn_deg(in_h, out_h)
	var fwd_turn := signed_horiz_turn_deg(fwd_h, out_h)
	var turn_deg := in_turn if absf(in_turn) >= absf(fwd_turn) else fwd_turn
	var turn_abs := absf(turn_deg)
	var turn_sign := 1.0 if turn_deg > 0.0 else (-1.0 if turn_deg < 0.0 else 0.0)
	return {
		"has_next": true,
		"next_index": next_idx,
		"prev_index": prev_idx,
		"turn_deg": turn_deg,
		"turn_abs": turn_abs,
		"turn_sign": turn_sign,
		"sharp": turn_abs >= SHARP_TURN_DEG,
		"in_dir": in_h,
		"out_dir": out_h,
		"next_dir": next_dir,
	}


static func flag_inward_dir(gates_arr: Array, index: int, is_closed := true) -> Vector3:
	var n := gates_arr.size()
	if n < 3 or index < 0 or index >= n:
		return Vector3.ZERO
	var prev_idx := (index - 1 + n) % n if is_closed else (index - 1 if index > 0 else -1)
	var next_idx := (index + 1) % n if is_closed else (index + 1 if index + 1 < n else -1)
	if prev_idx < 0 or next_idx < 0 or prev_idx == next_idx:
		return Vector3.ZERO
	var p_prev: Vector3 = gates_arr[prev_idx].position
	var p_cur: Vector3 = gates_arr[index].position
	var p_next: Vector3 = gates_arr[next_idx].position
	var v_in := Vector3(p_cur.x - p_prev.x, 0.0, p_cur.z - p_prev.z)
	var v_out := Vector3(p_next.x - p_cur.x, 0.0, p_next.z - p_cur.z)
	if v_in.length_squared() < 0.04 or v_out.length_squared() < 0.04:
		return Vector3.ZERO
	var in_h := v_in.normalized()
	var out_h := v_out.normalized()
	var turn_abs := absf(signed_horiz_turn_deg(in_h, out_h))
	if turn_abs < 8.0 or turn_abs > 172.0:
		return Vector3.ZERO
	var inward := out_h - in_h
	return inward.normalized() if inward.length_squared() > 1e-4 else Vector3.ZERO


static func flag_outside_sign(gates_arr: Array, index: int, is_closed := true) -> float:
	if index < 0 or index >= gates_arr.size():
		return 0.0
	var g: Dictionary = gates_arr[index]
	var inward := flag_inward_dir(gates_arr, index, is_closed)
	if inward.length_squared() > 0.5:
		var outward := -inward
		var b := gate_basis(g)
		var proj := outward.dot(b.right)
		if absf(proj) > 0.05:
			return 1.0 if proj > 0.0 else -1.0
	var ps := float(g.get("pass_side", 0.0))
	if ps > 0.5:
		return 1.0
	if ps < -0.5:
		return -1.0
	return 0.0


static func _parse_vec3(raw) -> Dictionary:
	if raw is Vector3:
		if not raw.is_finite():
			return {"ok": false}
		return {"ok": true, "value": raw}
	if raw is Array and raw.size() == 3 and _finite_num(raw[0]) and _finite_num(raw[1]) and _finite_num(raw[2]):
		return {"ok": true, "value": Vector3(float(raw[0]), float(raw[1]), float(raw[2]))}
	return {"ok": false}


static func _validate_gate(raw, index: int, site_limit: float) -> Dictionary:
	if not raw is Dictionary:
		return {"ok": false, "error": "Gate %d is not a dictionary." % (index + 1)}
	var t := normalize_gate_type(str(raw.get("type", "standard")))
	if t.is_empty():
		return {"ok": false, "error": "Gate %d has unsupported type." % (index + 1)}
	var parsed_pos := _parse_vec3(raw.get("position"))
	if not parsed_pos.ok:
		return {"ok": false, "error": "Gate %d has invalid position." % (index + 1)}
	var pos: Vector3 = parsed_pos.value
	if absf(pos.x) > site_limit or absf(pos.z) > site_limit or pos.y < -50.0 or pos.y > 500.0:
		return {"ok": false, "error": "Gate %d is outside map bounds." % (index + 1)}
	if not _finite_num(raw.get("yaw", 0.0)) or not _finite_num(raw.get("pitch", 0.0)):
		return {"ok": false, "error": "Gate %d has invalid orientation." % (index + 1)}
	var dims: Dictionary = DEFAULT_DIMS[t]
	var w := float(raw.get("width", dims.width))
	var h := float(raw.get("height", dims.height))
	var d := float(raw.get("depth", dims.depth))
	if not is_finite(w) or not is_finite(h) or not is_finite(d) or w < 1.5 or w > 30.0 or h < 1.5 or h > 30.0 or d < 0.5 or d > 12.0:
		return {"ok": false, "error": "Gate %d has invalid dimensions." % (index + 1)}
	var gid := sanitize_id(str(raw.get("id", "g%02d" % (index + 1))))
	if gid.is_empty():
		gid = "g%02d" % (index + 1)
	var lbl := str(raw.get("label", "Gate %02d" % (index + 1))).strip_edges()
	if lbl.length() > 40:
		lbl = lbl.left(40)
	var gate_out := {
		"id": gid,
		"type": t,
		"position": pos,
		"yaw": normalize_yaw_deg(float(raw.get("yaw", 0.0))),
		"pitch": clampf(float(raw.get("pitch", 0.0)), -85.0, 85.0),
		"width": w,
		"height": h,
		"depth": d,
		"label": lbl if not lbl.is_empty() else "Gate %02d" % (index + 1),
	}
	if raw.has("pass_side") and _finite_num(raw.get("pass_side")):
		var ps := int(roundi(float(raw.get("pass_side"))))
		if ps == -1 or ps == 1:
			gate_out["pass_side"] = ps
	return {
		"ok": true,
		"gate": gate_out,
	}


static func from_dict(data, is_stock := false):
	var script = load("res://race/Course.gd")
	var course = script.new()
	if not data is Dictionary:
		course.error = "Course payload must be a JSON object."
		return course
	var ver = data.get("schema_version", 0)
	if typeof(ver) not in [TYPE_INT, TYPE_FLOAT] or int(ver) != SCHEMA_VERSION:
		course.error = "Unsupported course schema_version (expected %d)." % SCHEMA_VERSION
		return course
	var m_key := str(data.get("map", "")).strip_edges()
	var loc := World.KEYS.find(m_key)
	if loc < 0:
		var raw_loc = data.get("location", -1)
		if typeof(raw_loc) in [TYPE_INT, TYPE_FLOAT] and int(raw_loc) >= 0 and int(raw_loc) < World.KEYS.size():
			loc = int(raw_loc)
			m_key = World.KEYS[loc]
		else:
			course.error = "Unknown map '%s'." % m_key
			return course
	var p_id := str(data.get("pad_id", "")).strip_edges()
	if p_id.is_empty() or not (p_id in Recording.PADS[loc]):
		course.error = "Invalid launch pad '%s' for map %s." % [p_id, m_key]
		return course
	var raw_id := sanitize_id(str(data.get("id", "")))
	if raw_id.is_empty():
		course.error = "Course id is missing or invalid."
		return course
	var cname := str(data.get("name", "")).strip_edges()
	if cname.is_empty():
		course.error = "Course name is required."
		return course
	if cname.length() > 48:
		cname = cname.left(48)
	var raw_laps = data.get("laps", 3)
	if typeof(raw_laps) not in [TYPE_INT, TYPE_FLOAT] or int(raw_laps) < 1 or int(raw_laps) > MAX_LAPS:
		course.error = "Course laps must be between 1 and %d." % MAX_LAPS
		return course
	var raw_gates = data.get("gates")
	if not raw_gates is Array or raw_gates.size() < MIN_GATES or raw_gates.size() > MAX_GATES:
		course.error = "Course must contain between %d and %d gates." % [MIN_GATES, MAX_GATES]
		return course
	var limit := World.limit(loc)
	var parsed_gates: Array[Dictionary] = []
	for i in raw_gates.size():
		var checked := _validate_gate(raw_gates[i], i, limit)
		if not checked.ok:
			course.error = checked.error
			return course
		parsed_gates.append(checked.gate)
	course.schema_version = SCHEMA_VERSION
	course.id = raw_id
	course.name = cname
	course.map_key = m_key
	course.location = loc
	course.pad_id = p_id
	course.laps = int(raw_laps)
	course.closed = bool(data.get("closed", true))
	course.stock = is_stock or bool(data.get("stock", false))
	course.author = str(data.get("author", "Kiln Stock" if course.stock else "Pilot")).strip_edges().left(32)
	course.created_utc = str(data.get("created_utc", "")).strip_edges().left(32)
	course.gates = parsed_gates
	course.error = ""
	return course


func is_valid() -> bool:
	return error.is_empty() and not id.is_empty() and gates.size() >= MIN_GATES and gates.size() <= MAX_GATES


func duplicate_course():
	var copy = from_dict(to_dict(), stock)
	return copy


func to_dict() -> Dictionary:
	var out_gates: Array = []
	for i in gates.size():
		var g: Dictionary = gates[i]
		var p: Vector3 = g.position
		var entry := {
			"id": str(g.get("id", "g%02d" % (i + 1))),
			"type": str(g.get("type", "standard")),
			"position": [snappedf(p.x, 0.001), snappedf(p.y, 0.001), snappedf(p.z, 0.001)],
			"yaw": snappedf(float(g.get("yaw", 0.0)), 0.01),
			"pitch": snappedf(float(g.get("pitch", 0.0)), 0.01),
			"width": snappedf(float(g.get("width", 6.0)), 0.01),
			"height": snappedf(float(g.get("height", 4.8)), 0.01),
			"depth": snappedf(float(g.get("depth", 2.4)), 0.01),
			"label": str(g.get("label", "Gate %02d" % (i + 1))),
		}
		if g.has("pass_side"):
			var ps := int(g.get("pass_side", 0))
			if ps == -1 or ps == 1:
				entry["pass_side"] = ps
		out_gates.append(entry)
	return {
		"schema_version": SCHEMA_VERSION,
		"id": id,
		"name": name,
		"map": map_key,
		"location": location,
		"pad_id": pad_id,
		"laps": laps,
		"closed": closed,
		"stock": stock,
		"author": author,
		"created_utc": created_utc,
		"gates": out_gates,
	}


func to_json() -> String:
	return JSON.stringify(to_dict(), "\t")


static func from_json(text: String, is_stock := false):
	var script = load("res://race/Course.gd")
	var fail = script.new()
	if text.length() > MAX_JSON_BYTES:
		fail.error = "Course JSON exceeds maximum size."
		return fail
	var parsed = JSON.parse_string(text)
	if parsed == null or not parsed is Dictionary:
		fail.error = "Invalid JSON syntax."
		return fail
	return from_dict(parsed, is_stock)


static func _root(create: bool) -> DirAccess:
	var user := DirAccess.open("user://")
	if not user or user.is_link(FOLDER) or user.file_exists(FOLDER):
		return null
	if not user.dir_exists(FOLDER):
		if not create or user.make_dir(FOLDER) != OK:
			return null
	return DirAccess.open("user://" + FOLDER)


## Choose a stable identity for a stock export without replacing a pilot's
## existing course. An identical previous export is reused.
static func _stock_export_copy(course):
	var copy = course.duplicate_course()
	copy.stock = false
	var base := "custom.%s.stock-%s" % [sanitize_id(course.map_key), course.id.sha256_text().left(24)]
	var dir := _root(false)
	for attempt in 1000:
		copy.id = base + ("" if attempt == 0 else "-%d" % (attempt + 1)) + ".v1"
		if not dir or not dir.file_exists(copy.id + ".json"):
			return copy
		var existing = load_custom(copy.id)
		if existing.is_valid() and existing.to_dict() == copy.to_dict():
			return copy
	return null


static func save_custom(course) -> Dictionary:
	if course == null or not course.is_valid():
		return {"ok": false, "error": course.error if course else "No course to save."}
	if course.stock or course.id.begins_with("kiln.stock."):
		course = _stock_export_copy(course)
		if course == null:
			return {"ok": false, "error": "No unused stock export ID available."}
		var previous = load_custom(course.id)
		if previous.is_valid() and previous.to_dict() == course.to_dict():
			return {"ok": true, "path": "user://" + FOLDER + "/" + course.id + ".json", "id": course.id}
	var safe := sanitize_id(course.id)
	if safe.is_empty():
		return {"ok": false, "error": "Invalid course id."}
	var dir := _root(true)
	if not dir:
		return {"ok": false, "error": "Course folder unavailable."}
	var final_name := safe + ".json"
	var stage_name := safe + ".json.tmp"
	if dir.is_link(final_name) or dir.is_link(stage_name):
		return {"ok": false, "error": "Refused symlinked course file."}
	var payload: String = course.to_json()
	var base := dir.get_current_dir()
	var f := FileAccess.open(base.path_join(stage_name), FileAccess.WRITE)
	if not f:
		return {"ok": false, "error": "Could not write course file."}
	f.store_string(payload)
	f.close()
	if dir.file_exists(final_name):
		dir.remove(final_name)
	if dir.rename(stage_name, final_name) != OK:
		dir.remove(stage_name)
		return {"ok": false, "error": "Could not commit course file."}
	return {"ok": true, "path": "user://" + FOLDER + "/" + final_name, "id": safe}


static func load_custom(course_id: String):
	var script = load("res://race/Course.gd")
	var safe := sanitize_id(course_id)
	var fail = script.new()
	if safe.is_empty():
		fail.error = "Invalid course id."
		return fail
	var dir := _root(false)
	if not dir:
		fail.error = "Course library not found."
		return fail
	var fname := safe + ".json"
	if dir.is_link(fname) or not dir.file_exists(fname):
		fail.error = "Course '%s' not found." % safe
		return fail
	var f := FileAccess.open(dir.get_current_dir().path_join(fname), FileAccess.READ)
	if not f:
		fail.error = "Could not open course '%s'." % safe
		return fail
	var text := f.get_as_text()
	f.close()
	var loaded = from_json(text, false)
	loaded.stock = false
	return loaded


static func list_custom(location_filter := -1) -> Array:
	var results: Array = []
	var dir := _root(false)
	if not dir:
		return results
	var files := dir.get_files()
	files.sort()
	for fname in files:
		if not fname.ends_with(".json") or dir.is_link(fname):
			continue
		var f := FileAccess.open(dir.get_current_dir().path_join(fname), FileAccess.READ)
		if not f:
			continue
		var text := f.get_as_text()
		f.close()
		var c = from_json(text, false)
		if c.is_valid() and (location_filter < 0 or c.location == location_filter):
			c.stock = false
			# Older versions exported stock courses under the stock ID. Present
			# these as distinct custom courses without modifying the old file.
			if c.id.begins_with("kiln.stock."):
				c = _stock_export_copy(c)
				if c == null or dir.file_exists(c.id + ".json"):
					continue
			results.append(c)
	return results


static func delete_custom(course_id: String) -> bool:
	var safe := sanitize_id(course_id)
	if safe.is_empty():
		return false
	var dir := _root(false)
	if not dir:
		return false
	var fname := safe + ".json"
	if dir.is_link(fname) or not dir.file_exists(fname):
		return false
	return dir.remove(fname) == OK
