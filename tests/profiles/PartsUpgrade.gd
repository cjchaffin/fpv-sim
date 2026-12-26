extends SceneTree

## Only the private script projects from parts_upgrade.py run these disk probes.
## The same fixture can run with an earlier writer, without loading the new code.
const Profiles := preload("res://Profiles.gd")
const Parts := preload("res://catalog/Catalog.gd")
const HD := {"camera":"hd_sprint", "vtx":"hd_dash", "goggles":"hd_fast"}
const SD := {"camera":"sd_nano", "vtx":"sd_pico", "goggles":"sd_box"}
const LEGACY := {
	"frame":["yard225", "light215", "brace235"], "fc":["f7", "f4"],
	"esc":["fifty", "compact", "sixty"], "motor":["m1850", "m1750", "m1950", "xing2"],
	"prop":["tri43", "tri35", "bi40", "hqv2", "bms", "p5140"], "battery":["p1300", "p1550", "rl3", "rl5"],
	"receiver":["rx900", "rx24"], "camera":["hd_cam", "sd_cam", "hd_mini"],
	"vtx":["hd_link", "sd_link", "hd_link"], "antenna":["stub", "long"], "gps":["none", "gnss"],
	"action_cam":["none", "naked", "full"], "accessory":["guards", "none", "armor"],
	"radio":["usb", "generic"], "goggles":["hd_visor", "sd_visor", "hd_visor"],
	"ballast":["none", "b25", "b50", "b100"]
}
const FILE := "user://hangar-v1.json"
var edit
var kit
var checks := 0
var failures := 0


func check(ok: bool, message: String) -> bool:
	checks += 1
	if not ok:
		failures += 1
		if failures <= 12:
			printerr("PARTS_UPGRADE_FAIL ", message)
	return ok


func put(path: String, body: String) -> void:
	var f := FileAccess.open(path, FileAccess.WRITE)
	if not check(f != null, "create private fixture"):
		return
	f.store_string(body)
	f.close()


func read(path: String) -> String:
	return FileAccess.get_file_as_string(path)


func original(minor: int, previous := false) -> Dictionary:
	# Keep the old on-disk fields independent of today's catalog and defaults.
	var options := {"input":"keys", "radio":"", "pad":"silos", "volume":15 if previous else 65,
			"sticks":false, "osd":true, "video_fx":false, "lens":minor == 6, "latency":true,
			"wind":2, "quality":2, "limit":144, "fullscreen":false, "custom_delay":true,
			"video_ms":22, "input_ms":7, "fps":true, "active":"k5" if previous else "fleet_31", "launches":17}
	if minor == 6:
		options.daylight = 2
	var rows := []
	for i in 32:
		var parts := {}
		for slot in LEGACY:
			parts[slot] = LEGACY[slot][i % LEGACY[slot].size()]
		var seen := i % 2 == 1
		var row := {"id":"k5" if i == 0 else "fleet_%02d" % i, "name":"Ridge %02d · Å" % i,
				"parts":parts, "accent":i % 5, "tilt":14+i, "fov":90+i,
				"controller":"firmware" if seen else "acro", "firmware_seen":seen,
				"rates":[65+i,79,54], "center":[12,15,11], "expo":[25,16+i,22],
				"last_hd":"hd_mini" if seen else "hd_cam", "optics":{}}
		if i > 0:
			row.optics = {"hd_cam":[i,80+i], "hd_mini":[i+5,90+i], "sd_cam":[i+10,101+i]}
		if i % 4 != 0:
			row.match_data = {}
			if seen:
				row.match_data.grams = 590+i
			if i % 4 >= 2:
				row.match_data.merge({"milliohm":14+i, "charge":95-i})
		if seen:
			row.motor_limit = 60+i
		if i % 3 != 0:
			row.mode_ranges = {"angle":1500, "horizon":2000}
		rows.append(row)
	return {"version":1, "airframes":rows, "options":options}


func make_fixture(minor: int, writer: bool) -> void:
	var p := Profiles.new()
	for prior in [true, false]:
		var data := original(minor, prior)
		var body := JSON.stringify(data, "\t")
		if writer:
			p.airframes = data.airframes.duplicate(true)
			for row in p.airframes:
				row.merge({"match_data":{}, "motor_limit":100, "mode_ranges":{"angle":0,"horizon":0}})
			p.global_settings.merge(data.options, true)
			p.index = 0 if prior else 31
			check(p.store(), "historical store")
			check(read(FILE) == body, "historical bytes match fixture")
		else:
			put(FILE+".bak" if prior else FILE, body)
	check(read(FILE+".bak") == JSON.stringify(original(minor, true), "\t"), "previous hangar")
	if writer:
		check(p.restore() and p.index == 31 and p.airframes.size() == 32, "historical reopen")


func inspect_options(p, minor: int) -> void:
	var expected: Dictionary = original(minor).options
	expected.infinite_battery = false
	if minor == 5:
		expected.daylight = 0
	check(p.global_settings == expected, "global options including lens effect and daylight")
	check(p.index == 31 and p.active().id == "fleet_31", "last aircraft active")


func view(camera: String, i: int) -> Array:
	return [60-i,150-i] if camera == HD.camera else [i,75+i]


func apply_kit(a: Dictionary, target: Dictionary, i: int) -> Dictionary:
	for key in ["camera", "vtx", "goggles"]:
		var plan: Dictionary = edit.preview(a, key, target[key])
		check(plan.valid and plan.compatible and plan.after[key] == target[key], "install " + target[key])
		a = plan.aircraft
	var values := view(target.camera, i)
	a.tilt = values[0]
	a.fov = values[1]
	return a


func toggle(a: Dictionary) -> Dictionary:
	return edit.preview(a, "camera", kit.other_camera(a)).aircraft


func inspect(minor: int) -> void:
	var data := original(minor)
	var primary := JSON.stringify(data, "\t")
	var backup := JSON.stringify(original(minor, true), "\t")
	var p := Profiles.new()
	if not check(p.restore() and p.allow_write and p.airframes.size() == 32, "full hangar upgrade"):
		return
	inspect_options(p, minor)
	var ids := {}
	for i in 32:
		var a: Dictionary = p.airframes[i]
		var source: Dictionary = data.airframes[i]
		for key in source:
			check(a.get(key) == source[key], "original %d %s" % [i,key])
		for slot in source.parts:
			ids[slot + "/" + source.parts[slot]] = true
		check(Parts.spec(a.parts).compatible and not a.has("video_kits"), "old inventory")
		check(a.match_data == source.get("match_data", {}) and a.motor_limit == source.get("motor_limit", 100),
				"sparse match and cap")
		check(a.mode_ranges == source.get("mode_ranges", {"angle":0,"horizon":0}), "sparse switches")
		var opposite: String = a.last_hd if a.parts.camera == "sd_cam" else "sd_cam"
		var next := toggle(a)
		check(next.parts.camera == opposite, "previous camera choice")
		var pair = source.optics.get(opposite, [20,112])
		check([next.tilt,next.fov] == pair, "legacy lens pair")
	check(ids.size() == 47, "entire previous catalog")
	check(not p.begin_copy() and not p.begin_copy(true) and not p.copying(), "32 aircraft limit")
	check(p.store() and read(FILE) == primary and read(FILE+".bak") == backup, "byte-preserving no-op")


func upgrade(minor: int) -> void:
	var p := Profiles.new()
	var primary := JSON.stringify(original(minor), "\t")
	if not check(p.restore() and p.allow_write and p.airframes.size() == 32, "restart before upgrade"):
		return
	for i in 32:
		var a := apply_kit(p.airframes[i], HD, i)
		a = apply_kit(a, SD, i)
		p.airframes[i] = toggle(a) if i % 2 == 0 else a
	check(p.store() and read(FILE+".bak") == primary, "one upgrade rotation")
	check(p.store() and read(FILE+".bak") == primary, "second store retains original")


func reopen(minor: int) -> void:
	var p := Profiles.new()
	if not check(p.restore() and p.allow_write and p.airframes.size() == 32, "new process reopen"):
		return
	inspect_options(p, minor)
	var data := original(minor)
	var upgraded := read(FILE)
	for i in 32:
		var a: Dictionary = p.airframes[i]
		var source: Dictionary = data.airframes[i]
		var active := HD if i % 2 == 0 else SD
		var other := SD if i % 2 == 0 else HD
		var expected: Dictionary = source.parts.duplicate()
		expected.merge(active, true)
		check(a.parts == expected and [a.tilt,a.fov] == view(active.camera,i), "individual video view")
		var next := toggle(a)
		expected.merge(other, true)
		check(next.parts == expected and [next.tilt,next.fov] == view(other.camera,i), "remembered opposite view")
		var old: Dictionary = source.optics.duplicate(true)
		old[source.parts.camera] = [source.tilt,source.fov]
		for id in old:
			check(a.optics.get(id) == old[id], "legacy lens retained")
		for key in ["id","name","accent","controller","firmware_seen","rates","center","expo"]:
			check(a[key] == source[key], "metadata " + key)
		var inputs: Dictionary = source.get("match_data", {}).duplicate()
		inputs.erase("grams")
		check(a.match_data == inputs and a.motor_limit == source.get("motor_limit",100), "onboard edit clears only mass")
		check(a.mode_ranges == source.get("mode_ranges", {"angle":0,"horizon":0}), "modes retained")
	check(p.store() and read(FILE) == upgraded and read(FILE+".bak") == JSON.stringify(data, "\t"),
			"new process no-op preserves original")


func expanded_builds() -> void:
	# Apply the new hardware in a separate file. Include a 4S conversion
	# linked from the ESC and two explicit pack selections.
	var groups := [
		{"frame":"dash212", "fc":"f7_mini", "esc":"mini45", "motor":"m2550", "prop":"quad5038", "antenna":"rise"},
		{"frame":"relay242", "motor":"m1680", "esc":"mini52", "prop":"bi5240", "battery":"p1800"},
		{"motor":"m2020", "prop":"tri5038", "battery":"p1100"}
	]
	var path := "user://expanded.json"
	var before := read(FILE)
	put(path,before)
	var p := Profiles.new(path)
	if not check(p.restore() and p.airframes.size() == 32, "start hardware pass"):
		return
	var ids := {}
	for i in 32:
		var a: Dictionary = p.airframes[i]
		var row: Dictionary = groups[i % groups.size()]
		var memory: Dictionary = a.video_kits.duplicate(true)
		var lenses: Dictionary = a.optics.duplicate(true)
		for slot in row:
			var plan: Dictionary = edit.preview(a, slot, row[slot])
			check(plan.valid and plan.compatible, "upgrade " + slot)
			a = plan.aircraft
		for slot in row:
			check(a.parts[slot] == row[slot], "retain requested " + slot)
		if i % 3 == 0:
			check(a.parts.battery == "p4s1500", "linked 4S choice")
		for slot in a.parts:
			if a.parts[slot] not in LEGACY[slot]:
				ids[slot + "/" + a.parts[slot]] = true
		check(a.match_data.is_empty() and a.video_kits == memory and a.optics == lenses, "pack reset and video isolation")
		p.airframes[i] = a
	check(ids.size() == 21, "all 21 new components")
	check(p.store() and read(path+".bak") == before, "preserve video-only generation")
	var reload := Profiles.new(path)
	check(reload.restore() and reload.airframes == p.airframes, "all component choices round-trip")
	check(reload.store() and read(path+".bak") == before, "retain video-only backup")


func damaged_rows() -> void:
	# Keep valid siblings and test the on-disk reader before any preview.
	var bad := [[null,100],["30",110],[false,93],[0,[]],[18.5,120],[1,113.5],[0,151],[61,100],
			[-1,80],[0,74],[20],{},[0,75],[60,150],[11.0,122.0],null]
	var data: Dictionary = JSON.parse_string(read(FILE))
	for i in 32:
		var row: Dictionary = data.airframes[i]
		var target := SD if i % 2 == 0 else HD
		var key := "sd" if i % 2 == 0 else "hd"
		row.optics = {target.camera:bad[i % bad.size()], row.parts.camera:[25,112], "unknown":[12,100]}
		row.tilt = "90"
		row.fov = "4"
		row.last_hd = "sd_nano"
		match i % 6:
			0: row.video_kits = 12
			1: row.video_kits = {key:{"camera":target.camera}}
			2: row.video_kits[key].vtx = row.parts.vtx
			3: row.video_kits[key].goggles = []
			4: row.video_kits[key].camera = "missing"
			5: row.video_kits["unused"] = {"camera":"junk"}
		match i % 4:
			0: row.match_data = {"grams":"700", "charge":85, "milliohm":2}
			1: row.match_data = {"grams":777, "charge":false, "milliohm":27.5}
			2: row.match_data = [1,2]
			3: row.match_data = {"grams":2501, "charge":10, "milliohm":100, "junk":93}
	var path := "user://mixed.json"
	var before := JSON.stringify(data,"\t")
	put(path, before)
	var p := Profiles.new(path)
	if not check(p.restore() and p.allow_write and p.airframes.size() == 32, "optional damage preserves hangar"):
		return
	for i in 32:
		var a: Dictionary = p.airframes[i]
		var target := SD if i % 2 == 0 else HD
		var key := "sd" if i % 2 == 0 else "hd"
		var good_pair := i % 16 in [12,13,14]
		var good_kit := i % 6 == 5
		var pair = bad[i % 16]
		var expected := {a.parts.camera:[25,112]}
		if good_pair:
			expected[target.camera] = [int(pair[0]), int(pair[1])]
			var result = a.optics.get(target.camera)
			check(result is Array and result[0] is int and result[1] is int, "integral pair types")
		check(a.optics == expected and a.tilt == 60 and a.fov == 75, "strict memories and legacy active bounds")
		var fresh := [27,120] if i % 2 == 0 else [35,124]
		var next: Dictionary = edit.preview(a, "camera", target.camera).aircraft
		check([next.tilt,next.fov] == expected.get(target.camera, fresh), "invalid optics use catalog view")
		check(a.get("video_kits") == ({key:target} if good_kit else null), "kit row validation")
		check(a.last_hd == ("hd_sprint" if good_kit and key == "hd" else "hd_cam"), "HD fallback")
		check(a.match_data == [{"charge":85},{"grams":777},{},{"charge":10,"milliohm":100}][i % 4], "independent match validation")
		check(a.parts == data.airframes[i].parts and a.id == data.airframes[i].id, "row identity")
	check(p.store() and read(path+".bak") == before, "save normalized copy beside damaged data")
	var cleaned := read(path)
	var reload := Profiles.new(path)
	check(reload.restore() and reload.airframes == p.airframes, "cleaned rows reopen identically")
	check(reload.store() and read(path) == cleaned and read(path+".bak") == before, "retain damaged backup on no-op")


func copies(fresh: bool) -> void:
	# Isolate a 31-row copy fixture. The last aircraft has three opaque
	# marker files. No controller library is loaded or invoked.
	var data: Dictionary = JSON.parse_string(read(FILE))
	data.airframes.remove_at(30)
	var body := JSON.stringify(data, "\t")
	var path := "user://fresh.json" if fresh else "user://copy.json"
	var backup := read(FILE+".bak")
	put(path, body)
	put(path+".bak", backup)
	var p := Profiles.new(path)
	if not check(p.restore() and p.index == 30 and p.active().firmware_seen, "prepare copy"):
		return
	var source: Dictionary = p.active()
	var original_rows: Array = p.airframes.duplicate(true)
	var options: Dictionary = p.global_settings.duplicate(true)
	for operation in ["cancel","blocked","held","commit"]:
		if not check(p.begin_copy(fresh), "begin " + operation):
			return
		var folder: String = p.directory()
		var copy: Dictionary = p.active()
		check(copy.id != source.id and copy.video_kits == source.video_kits, "new storage and video memory")
		check(copy.motor_limit == (100 if fresh else 91) and copy.firmware_seen != fresh, "copy cap and history")
		check(copy.mode_ranges.angle == (0 if fresh else 1500) and copy.match_data == source.match_data, "copy modes and Match")
		check(not p.store() and not p.restore() and not p.begin_copy(), "pending copy interlocks")
		if operation == "commit":
			p.airframes[p.index] = toggle(copy)
			check(p.commit_copy() and not p.copying(), "commit copy")
			var reload := Profiles.new(path)
			check(reload.restore() and reload.index == 31 and reload.airframes.size() == 32, "copy persisted")
			check(reload.active() == p.active() and reload.airframes[30] == source, "source and candidate remain independent")
			check(read(path+".bak") == body and reload.store() and read(path+".bak") == body, "copy backup")
			return
		copy.video_kits.hd.camera = "hd_cam"
		copy.optics.hd_sprint[0] = 0
		copy.match_data.charge = 10
		copy.rates[0] = 1
		p.global_settings.volume = 0
		if operation == "cancel":
			p.abort_copy()
		elif operation == "held":
			# Windows permits the read but refuses replacement. This reaches
			# the later failure path after staging the former primary.
			var held := FileAccess.open(path, FileAccess.READ)
			if not check(held != null, "hold primary"):
				return
			check(not p.commit_copy() and not p.warning.is_empty(), "late copy failure rolls back")
			held.close()
		else:
			var blocked := path+".new"
			if not check(DirAccess.make_dir_absolute(blocked) == OK, "block staging"):
				return
			put(blocked.path_join("sentinel"), "untouched")
			check(not p.commit_copy() and not p.warning.is_empty(), "blocked commit rolls back")
			check(read(blocked.path_join("sentinel")) == "untouched", "leave obstacle intact")
			check(DirAccess.rename_absolute(blocked, blocked+".detached") == OK, "unblock private path")
		check(not p.copying() and not DirAccess.dir_exists_absolute(folder), "discard pristine candidate folder")
		check(is_same(source,p.active()) and p.airframes == original_rows and p.global_settings == options, "restore originals in memory")
		check(read(path) == body and read(path+".bak") == backup, "preserve both generations on rollback")
		if operation == "held":
			# A failed final rename may leave a .new file. Loading must
			# select the committed 31, even while the staging file remains.
			if FileAccess.file_exists(path+".new"):
				print("PARTS_UPGRADE staging file present after blocked replacement")
			var reopened := Profiles.new(path)
			check(reopened.restore() and reopened.airframes == original_rows and reopened.index == 30,
					"ignore failed candidate on reopen")


func fallback() -> void:
	# The 33rd row is structurally invalid. Recover the complete old backup,
	# retain the rejected primary bytes and never import a partial fleet.
	var data: Dictionary = JSON.parse_string(read(FILE))
	var extra: Dictionary = data.airframes[0].duplicate(true)
	extra.id = "over_limit"
	data.airframes.append(extra)
	var invalid := JSON.stringify(data,"\t")
	var older := read(FILE+".bak")
	var path := "user://overflow.json"
	put(path, invalid)
	put(path+".bak", older)
	var p := Profiles.new(path)
	if not check(p.restore() and not p.valid_primary and p.valid_backup and p.airframes.size() == 32, "recover complete previous fleet"):
		return
	var preserved := path + ".recovery-" + invalid.sha256_text().left(20)
	check(p.active().id == "fleet_31" and not p.active().has("video_kits"), "selected previous build")
	check(p.store() and read(path) == older and read(path+".bak") == older, "recover older generation")
	check(read(preserved) == invalid, "preserve rejected primary")


func _initialize() -> void:
	var expected := OS.get_environment("KILN_PARTS_UPGRADE_ROOT").replace("\\","/").simplify_path()
	var args := OS.get_cmdline_user_args()
	if DisplayServer.get_name() != "headless" or OS.get_user_data_dir().simplify_path() != expected \
			or expected.get_file() != "PartsUpgradeFixture" or args.size() != 2 or args[1] not in ["5","6"]:
		printerr("Run the isolated parts_upgrade.py fixture.")
		quit(8)
		return
	var minor := int(args[1])
	if args[0] in ["write","seed"]:
		if FileAccess.file_exists(FILE) or FileAccess.file_exists(FILE+".bak") or DirAccess.dir_exists_absolute("user://aircraft"):
			quit(8)
			return
		make_fixture(minor, args[0] == "write")
	elif args[0] in ["inspect","upgrade","reopen"]:
		if not FileAccess.file_exists(FILE) or not FileAccess.file_exists(FILE+".bak"):
			quit(8)
			return
		edit = load("res://aircraft/BuildEdit.gd")
		kit = load("res://catalog/Kit.gd")
		if args[0] == "inspect":
			inspect(minor)
		elif args[0] == "upgrade":
			upgrade(minor)
		else:
			reopen(minor)
			expanded_builds()
			damaged_rows()
			copies(false)
			copies(true)
			fallback()
	else:
		quit(8)
		return
	print("PARTS_UPGRADE ", "PASS " if failures == 0 else "FAIL ", args[0], " 0.", minor, " ", checks, " checks")
	quit(0 if failures == 0 else 1)

