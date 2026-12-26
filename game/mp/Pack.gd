extends RefCounted
## Shareable .kilnpack (schema_version = 1) bundle combining optional Course,
## Aircraft Tune / Class, and .kvr Ghost payload with SHA-256 integrity
## verification, strict validation, and atomic user://packs-v1/ persistence.

const Snapshot := preload("res://mp/Snapshot.gd")
const Course := preload("res://race/Course.gd")
const Fleet := preload("res://catalog/Fleet.gd")
const Catalog := preload("res://catalog/Catalog.gd")
const Recording := preload("res://practice/Recording.gd")

const SCHEMA_VERSION := 1
const FORMAT := "kilnpack"
const FOLDER := "packs-v1"
const EXTENSION := ".kilnpack"
const MAX_JSON_BYTES := 8 * 1024 * 1024
const MAX_CLI_BYTES := 16 * 1024


static func _canonical_json(value: Variant) -> String:
	var t: int = typeof(value)
	if t == TYPE_DICTIONARY:
		var d: Dictionary = value
		var keys: Array = d.keys()
		keys.sort()
		var parts: PackedStringArray = PackedStringArray()
		for k in keys:
			parts.append("%s:%s" % [JSON.stringify(str(k)), _canonical_json(d[k])])
		return "{%s}" % ",".join(parts)
	if t == TYPE_ARRAY:
		var arr: Array = value
		var items: PackedStringArray = PackedStringArray()
		for item in arr:
			items.append(_canonical_json(item))
		return "[%s]" % ",".join(items)
	if t == TYPE_FLOAT:
		# Normalize -0.0 and integral floats so JSON.parse_string() matches pre-stringify ints.
		var fv: float = float(value)
		if fv == 0.0:
			return "0"
		if is_finite(fv) and fv == floor(fv) and absf(fv) < 9007199254740992.0:
			return str(int(fv))
		return JSON.stringify(fv)
	return JSON.stringify(value)


static func compute_digest(pack_data: Dictionary) -> String:
	var body: Dictionary = {}
	for key in ["format", "schema_version", "id", "name", "author", "created_utc", "map_id", "class_id", "course", "tune", "ghost"]:
		if pack_data.has(key) and pack_data[key] != null:
			body[key] = pack_data[key]
	var canonical: String = _canonical_json(body)
	var ctx: HashingContext = HashingContext.new()
	if ctx.start(HashingContext.HASH_SHA256) != OK:
		return ""
	if ctx.update(canonical.to_utf8_buffer()) != OK:
		return ""
	return ctx.finish().hex_encode()


static func make_pack_id(pack_name: String, map_location: int = 0) -> String:
	var slug: String = Course.sanitize_id(pack_name)
	if slug.is_empty():
		slug = "session"
	var map_slug: String = "northbank"
	if map_location >= 0 and map_location < Course.World.KEYS.size():
		map_slug = String(Course.World.KEYS[map_location]).to_lower()
	return "pack.%s.%s.v%d" % [map_slug, slug, SCHEMA_VERSION]


static func encode_recording_kvr(recording) -> PackedByteArray:
	if recording == null or recording.count < 2:
		return PackedByteArray()
	var header: PackedByteArray = recording._header()
	var ctx: HashingContext = HashingContext.new()
	if ctx.start(HashingContext.HASH_SHA256) != OK or ctx.update(header) != OK:
		return PackedByteArray()
	var out: PackedByteArray = PackedByteArray()
	out.append_array(header)
	var index: int = recording._first
	var end_idx: int = recording._next
	while index < end_idx:
		var block: PackedByteArray = recording._pages[index >> Recording.PAGE_SHIFT]
		var offset: int = index % Recording.PAGE_ROWS
		var rows: int = mini(Recording.PAGE_ROWS - offset, end_idx - index)
		if rows != Recording.PAGE_ROWS:
			block = block.slice(offset * Recording.ROW_BYTES, (offset + rows) * Recording.ROW_BYTES)
		if ctx.update(block) != OK:
			return PackedByteArray()
		out.append_array(block)
		index += rows
	out.append_array(ctx.finish())
	if out.size() != recording.byte_count():
		return PackedByteArray()
	return out


static func decode_recording_kvr(bytes: PackedByteArray):
	var size: int = bytes.size()
	if size < Recording.HEADER_BYTES + Recording.DIGEST_BYTES + 2 * Recording.ROW_BYTES or size > Recording.MAX_BYTES:
		return null
	var header: PackedByteArray = bytes.slice(0, Recording.HEADER_BYTES)
	var meta: Dictionary = Recording._metadata(header, size)
	if meta.is_empty():
		return null
	var payload_end: int = size - Recording.DIGEST_BYTES
	var expected_digest: PackedByteArray = bytes.slice(payload_end, size)
	var ctx: HashingContext = HashingContext.new()
	if ctx.start(HashingContext.HASH_SHA256) != OK or ctx.update(bytes.slice(0, payload_end)) != OK:
		return null
	if ctx.finish() != expected_digest:
		return null

	var rec = Recording.new()
	var pages: Dictionary = {}
	var count_rows: int = int(meta["count"])
	var previous: int = int(meta["start_tick"]) - 1
	var first_powered: int = -1
	var index: int = 0
	var cursor_byte: int = Recording.HEADER_BYTES
	while index < count_rows:
		var rows: int = mini(Recording.PAGE_ROWS, count_rows - index)
		var byte_len: int = rows * Recording.ROW_BYTES
		var block: PackedByteArray = bytes.slice(cursor_byte, cursor_byte + byte_len)
		cursor_byte += byte_len
		if block.size() != byte_len:
			return null
		for j in rows:
			var s: Dictionary = Recording._decode(block, j * Recording.ROW_BYTES)
			if not Recording._valid(s, s.sticks, s.channels, int(meta["location"])) or int(s.tick) <= previous 					or (index == 0 and j == 0 and int(s.tick) != int(meta["start_tick"])):
				return null
			if first_powered < 0 and bool(s.armed):
				first_powered = int(s.tick)
			previous = int(s.tick)
		if rows < Recording.PAGE_ROWS:
			block.resize(Recording.PAGE_ROWS * Recording.ROW_BYTES)
		pages[index >> Recording.PAGE_SHIFT] = block
		index += rows
	if previous != int(meta["end_tick"]):
		return null
	rec._location = int(meta["location"])
	rec._pad_id = String(meta["pad_id"])
	rec._view = (meta["view"] as Dictionary).duplicate()
	rec._pages = pages
	rec._first = 0
	rec._next = count_rows
	rec._first_powered = first_powered
	rec._cursor = float(meta["start_tick"])
	rec._clock_error = 0.0
	return rec


static func _valid_cli_script(script_text: String) -> bool:
	if script_text.to_utf8_buffer().size() > MAX_CLI_BYTES:
		return false
	if script_text.is_empty():
		return true
	for raw_line in script_text.split("
"):
		var line: String = raw_line.strip_edges()
		if line.is_empty() or line.begins_with("#"):
			continue
		var ok_prefix: bool = line.begins_with("set ") or line.begins_with("profile ") or line.begins_with("rateprofile ")
		if not ok_prefix:
			return false
		for ch in line:
			var code: int = ch.unicode_at(0)
			if code < 32 or code > 126:
				return false
	return true


static func _validate_int_triplet(raw: Variant, low: int, high: int) -> Dictionary:
	if not (raw is Array) or (raw as Array).size() != 3:
		return {"ok": false}
	var arr: Array = raw
	var out: Array[int] = []
	for i in 3:
		var v: Variant = arr[i]
		if not Snapshot._int_in_range(v, low, high):
			return {"ok": false}
		out.append(int(v))
	return {"ok": true, "value": out}


static func build_tune_snapshot(class_id: String, airframe_override: Dictionary = {}, cli_override: String = "") -> Dictionary:
	var cid: String = Fleet.normalize_class(class_id)
	var base: Dictionary = Fleet.airframe(cid)
	var merged_parts: Dictionary = Catalog.normalize(airframe_override.get("parts", base["parts"]))
	var cli: String = cli_override if not cli_override.is_empty() else Fleet.cli_script(cid)
	return {
		"class_id": cid,
		"name": str(airframe_override.get("name", base["name"])).strip_edges().left(48),
		"parts": merged_parts,
		"rates": airframe_override.get("rates", base["rates"]),
		"expo": airframe_override.get("expo", base["expo"]),
		"center": airframe_override.get("center", base["center"]),
		"tilt": float(airframe_override.get("tilt", base["tilt"])),
		"fov": float(airframe_override.get("fov", base["fov"])),
		"motor_limit": int(airframe_override.get("motor_limit", base["motor_limit"])),
		"cli_script": cli,
	}


static func _validate_tune(raw: Variant) -> Dictionary:
	if not (raw is Dictionary):
		return {"ok": false, "error": "Tune must be a Dictionary."}
	var d: Dictionary = raw
	var cid: String = str(d.get("class_id", ""))
	if not Fleet.CLASSES.has(cid):
		return {"ok": false, "error": "Invalid tune class_id."}
	var t_name: String = str(d.get("name", "")).strip_edges()
	if t_name.is_empty() or t_name.length() > 48:
		return {"ok": false, "error": "Invalid tune name."}
	if not (d.get("parts") is Dictionary):
		return {"ok": false, "error": "Tune parts must be a Dictionary."}
	var parts_clean: Dictionary = Catalog.normalize(d["parts"])
	var rates_r: Dictionary = _validate_int_triplet(d.get("rates"), 0, 200)
	var expo_r: Dictionary = _validate_int_triplet(d.get("expo"), 0, 100)
	var center_r: Dictionary = _validate_int_triplet(d.get("center"), 0, 200)
	if not (bool(rates_r["ok"]) and bool(expo_r["ok"]) and bool(center_r["ok"])):
		return {"ok": false, "error": "Invalid tune rates/expo/center."}
	if not Snapshot._finite_num(d.get("tilt")) or float(d["tilt"]) < 0.0 or float(d["tilt"]) > 60.0:
		return {"ok": false, "error": "Invalid tune tilt."}
	if not Snapshot._finite_num(d.get("fov")) or float(d["fov"]) < 75.0 or float(d["fov"]) > 150.0:
		return {"ok": false, "error": "Invalid tune fov."}
	if not Snapshot._int_in_range(d.get("motor_limit", 100), 25, 100):
		return {"ok": false, "error": "Invalid tune motor_limit."}
	var cli: String = str(d.get("cli_script", ""))
	if not _valid_cli_script(cli):
		return {"ok": false, "error": "Invalid tune cli_script."}
	return {
		"ok": true,
		"tune": {
			"class_id": cid,
			"name": t_name,
			"parts": parts_clean,
			"rates": rates_r["value"],
			"expo": expo_r["value"],
			"center": center_r["value"],
			"tilt": float(d["tilt"]),
			"fov": float(d["fov"]),
			"motor_limit": int(d.get("motor_limit", 100)),
			"cli_script": cli,
		},
	}


static func build_pack(opts: Dictionary) -> Dictionary:
	var course_obj = opts.get("course", null)
	var tune_in = opts.get("tune", null)
	var recording = opts.get("recording", null)
	if course_obj == null and tune_in == null and recording == null:
		return {"ok": false, "error": "Pack must contain at least one of course, tune, or ghost recording."}

	var location: int = int(opts.get("location", 0))
	var course_dict: Variant = null
	if course_obj != null:
		if course_obj is Dictionary:
			var parsed_c = Course.from_dict(course_obj, false)
			if not parsed_c.is_valid():
				return {"ok": false, "error": "Invalid course: " + parsed_c.error}
			course_dict = parsed_c.to_dict()
			location = parsed_c.location
		else:
			if not course_obj.is_valid():
				return {"ok": false, "error": "Invalid course: " + course_obj.error}
			course_dict = course_obj.to_dict()
			location = course_obj.location

	var class_id: String = Fleet.normalize_class(opts.get("class_id", "freestyle5"))
	var tune_clean: Variant = null
	if tune_in != null:
		var t_check: Dictionary = _validate_tune(tune_in)
		if not bool(t_check["ok"]):
			return {"ok": false, "error": String(t_check["error"])}
		tune_clean = t_check["tune"]
		class_id = String((tune_clean as Dictionary)["class_id"])

	var ghost_dict: Variant = null
	if recording != null:
		var kvr_bytes: PackedByteArray = encode_recording_kvr(recording)
		if kvr_bytes.is_empty():
			return {"ok": false, "error": "Failed to encode ghost recording."}
		location = recording.location
		ghost_dict = {
			"format": "kvr1",
			"location": recording.location,
			"pad_id": recording.pad_id,
			"duration_ms": recording.duration_ms,
			"best_time_ms": int(opts.get("best_time_ms", 0)),
			"kvr_base64": Marshalls.raw_to_base64(kvr_bytes),
		}

	var map_id: String = Snapshot.versioned_map_id(location)
	if map_id.is_empty():
		return {"ok": false, "error": "Invalid map location."}
	var ver_class_id: String = Snapshot.versioned_class_id(class_id)
	var pack_name: String = str(opts.get("name", "Kiln Session Pack")).strip_edges().left(64)
	if pack_name.is_empty():
		pack_name = "Kiln Session Pack"
	var pack_id: String = Course.sanitize_id(str(opts.get("id", "")))
	if pack_id.is_empty():
		pack_id = make_pack_id(pack_name, location)
	var author: String = str(opts.get("author", "Pilot")).strip_edges().left(32)
	if author.is_empty():
		author = "Pilot"
	var created: String = str(opts.get("created_utc", Time.get_datetime_string_from_system(true) + "Z")).strip_edges().left(32)

	var pack: Dictionary = {
		"format": FORMAT,
		"schema_version": SCHEMA_VERSION,
		"id": pack_id,
		"name": pack_name,
		"author": author,
		"created_utc": created,
		"map_id": map_id,
		"class_id": ver_class_id,
	}
	if course_dict != null:
		pack["course"] = course_dict
	if tune_clean != null:
		pack["tune"] = tune_clean
	if ghost_dict != null:
		pack["ghost"] = ghost_dict

	var digest: String = compute_digest(pack)
	if digest.is_empty():
		return {"ok": false, "error": "Failed to compute pack SHA-256 digest."}
	pack["sha256"] = digest
	return {"ok": true, "error": "", "pack": pack}


static func validate_pack(data: Variant) -> Dictionary:
	if not (data is Dictionary):
		return {"ok": false, "error": "Pack must be a Dictionary."}
	var d: Dictionary = data
	if str(d.get("format", "")) != FORMAT:
		return {"ok": false, "error": "Invalid pack format identifier."}
	if not Snapshot._int_in_range(d.get("schema_version", 0), SCHEMA_VERSION, SCHEMA_VERSION):
		return {"ok": false, "error": "Unsupported pack schema_version."}
	var pack_id: String = Course.sanitize_id(str(d.get("id", "")))
	if pack_id.is_empty() or pack_id != str(d.get("id", "")):
		return {"ok": false, "error": "Invalid pack id."}
	var pack_name: String = str(d.get("name", "")).strip_edges()
	if pack_name.is_empty() or pack_name.length() > 64:
		return {"ok": false, "error": "Invalid pack name."}
	var loc: int = Snapshot.parse_versioned_map_id(str(d.get("map_id", "")))
	if loc < 0:
		return {"ok": false, "error": "Invalid versioned map_id."}
	var cid: String = Snapshot.parse_versioned_class_id(str(d.get("class_id", "")))
	if cid.is_empty():
		return {"ok": false, "error": "Invalid versioned class_id."}

	var given_sha: String = str(d.get("sha256", "")).strip_edges().to_lower()
	if given_sha.length() != 64:
		return {"ok": false, "error": "Missing or malformed sha256 digest."}
	var expected_sha: String = compute_digest(d)
	if given_sha != expected_sha:
		return {"ok": false, "error": "Pack SHA-256 integrity check failed."}

	var has_any: bool = false
	var parsed_course = null
	if d.has("course") and d["course"] != null:
		has_any = true
		parsed_course = Course.from_dict(d["course"], false)
		if not parsed_course.is_valid():
			return {"ok": false, "error": "Invalid course in pack: " + parsed_course.error}
		if parsed_course.location != loc:
			return {"ok": false, "error": "Course location does not match pack map_id."}

	var parsed_tune: Dictionary = {}
	if d.has("tune") and d["tune"] != null:
		has_any = true
		var t_res: Dictionary = _validate_tune(d["tune"])
		if not bool(t_res["ok"]):
			return {"ok": false, "error": String(t_res["error"])}
		parsed_tune = t_res["tune"]

	var parsed_recording = null
	if d.has("ghost") and d["ghost"] != null:
		has_any = true
		if not (d["ghost"] is Dictionary):
			return {"ok": false, "error": "Ghost section must be a Dictionary."}
		var g: Dictionary = d["ghost"]
		if str(g.get("format", "")) != "kvr1":
			return {"ok": false, "error": "Unsupported ghost format."}
		var b64: String = str(g.get("kvr_base64", ""))
		if b64.is_empty():
			return {"ok": false, "error": "Empty ghost payload."}
		var raw_bytes: PackedByteArray = Marshalls.base64_to_raw(b64)
		parsed_recording = decode_recording_kvr(raw_bytes)
		if parsed_recording == null:
			return {"ok": false, "error": "Ghost KVR1 payload failed validation."}
		if parsed_recording.location != loc:
			return {"ok": false, "error": "Ghost location does not match pack map_id."}

	if not has_any:
		return {"ok": false, "error": "Pack has no course, tune, or ghost content."}

	return {
		"ok": true,
		"error": "",
		"pack": d,
		"location": loc,
		"class_id": cid,
		"course": parsed_course,
		"tune": parsed_tune,
		"recording": parsed_recording,
	}


static func to_json(pack: Dictionary) -> String:
	return JSON.stringify(pack, "	")


static func from_json(text: String) -> Dictionary:
	if text.length() > MAX_JSON_BYTES:
		return {"ok": false, "error": "Pack JSON exceeds maximum size."}
	var parsed: Variant = JSON.parse_string(text)
	if parsed == null or not (parsed is Dictionary):
		return {"ok": false, "error": "Invalid JSON syntax."}
	return validate_pack(parsed)


static func _root(create: bool) -> DirAccess:
	var user: DirAccess = DirAccess.open("user://")
	if not user or user.is_link(FOLDER) or user.file_exists(FOLDER):
		return null
	if not user.dir_exists(FOLDER):
		if not create or user.make_dir(FOLDER) != OK:
			return null
	return DirAccess.open("user://" + FOLDER)


static func save_pack(pack: Dictionary) -> Dictionary:
	var check: Dictionary = validate_pack(pack)
	if not bool(check["ok"]):
		return {"ok": false, "error": String(check["error"])}
	var safe_id: String = Course.sanitize_id(str(pack["id"]))
	if safe_id.is_empty():
		return {"ok": false, "error": "Invalid pack id."}
	var dir: DirAccess = _root(true)
	if not dir:
		return {"ok": false, "error": "Pack folder unavailable."}
	var final_name: String = safe_id + EXTENSION
	var stage_name: String = safe_id + EXTENSION + ".tmp"
	if dir.is_link(final_name) or dir.is_link(stage_name):
		return {"ok": false, "error": "Refused symlinked pack file."}
	var base: String = dir.get_current_dir()
	var f: FileAccess = FileAccess.open(base.path_join(stage_name), FileAccess.WRITE)
	if not f:
		return {"ok": false, "error": "Could not write pack file."}
	f.store_string(to_json(pack))
	f.close()
	if dir.file_exists(final_name):
		dir.remove(final_name)
	if dir.rename(stage_name, final_name) != OK:
		dir.remove(stage_name)
		return {"ok": false, "error": "Could not commit pack file."}
	return {"ok": true, "path": "user://" + FOLDER + "/" + final_name, "id": safe_id}


static func load_pack(pack_id: String) -> Dictionary:
	var safe_id: String = Course.sanitize_id(pack_id)
	if safe_id.is_empty():
		return {"ok": false, "error": "Invalid pack id."}
	var dir: DirAccess = _root(false)
	if not dir:
		return {"ok": false, "error": "Pack library not found."}
	var fname: String = safe_id + EXTENSION
	if dir.is_link(fname) or not dir.file_exists(fname):
		return {"ok": false, "error": "Pack not found."}
	var f: FileAccess = FileAccess.open(dir.get_current_dir().path_join(fname), FileAccess.READ)
	if not f:
		return {"ok": false, "error": "Could not read pack file."}
	if f.get_length() > MAX_JSON_BYTES:
		f.close()
		return {"ok": false, "error": "Pack file exceeds size limit."}
	var text: String = f.get_as_text()
	f.close()
	return from_json(text)


static func list_packs() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var dir: DirAccess = _root(false)
	if not dir:
		return out
	var base: String = dir.get_current_dir()
	var names: PackedStringArray = dir.get_files()
	names.sort()
	for fname in names:
		if not fname.ends_with(EXTENSION) or dir.is_link(fname):
			continue
		var f: FileAccess = FileAccess.open(base.path_join(fname), FileAccess.READ)
		if not f:
			continue
		if f.get_length() <= MAX_JSON_BYTES:
			var res: Dictionary = from_json(f.get_as_text())
			if bool(res["ok"]):
				var p: Dictionary = res["pack"]
				out.append({
					"id": String(p["id"]),
					"name": String(p["name"]),
					"author": String(p["author"]),
					"map_id": String(p["map_id"]),
					"class_id": String(p["class_id"]),
					"has_course": p.has("course"),
					"has_tune": p.has("tune"),
					"has_ghost": p.has("ghost"),
					"sha256": String(p["sha256"]),
				})
		f.close()
	return out


static func delete_pack(pack_id: String) -> bool:
	var safe_id: String = Course.sanitize_id(pack_id)
	if safe_id.is_empty():
		return false
	var dir: DirAccess = _root(false)
	if not dir:
		return false
	var fname: String = safe_id + EXTENSION
	if dir.is_link(fname) or not dir.file_exists(fname):
		return false
	return dir.remove(fname) == OK
