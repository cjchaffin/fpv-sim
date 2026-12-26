extends SceneTree
## Synthetic Windows files only. Run from a fresh isolated copy. See docs/Profile-Guard.md.
const HD = "hd.osd"
const ANALOG = "analog.osd"
const TUNE = "profile 1\nrateprofile 2\nset p_roll = 62\nset roll_expo = 21\n" \
	+ "set osd_vbat_pos = 2084\nset vbat_warning_cell_voltage = 355"
const EDIT = "set p_roll = 60"
const EEPROM = "controller.eeprom"
const SPAWN = Vector3(1.5, 25, 3)
const YAW = 0.61
var core: Object
var path: String
var sandbox: String
var checks := 0
var failed := 0
var completed := 0
var moves := 0


func isolated() -> bool:
	sandbox = OS.get_environment("KILN_PROFILE_ROOT").simplify_path()
	var user := OS.get_user_data_dir().simplify_path()
	if DisplayServer.get_name() != "headless" or not sandbox.is_absolute_path() or sandbox.get_file() != "KilnProfileGuard" \
			or sandbox != OS.get_environment("APPDATA").simplify_path().path_join("KilnProfileGuard") or sandbox != user:
		return false
	var dir := DirAccess.open(user)
	if dir == null:
		return false
	dir.include_hidden = true
	return dir.get_files().is_empty() and dir.get_directories().is_empty()


func expect(ok: bool, label: String) -> bool:
	checks += 1
	if not ok:
		failed += 1
		printerr("PROFILE failure ", label)
	return ok


func open(hd: int) -> Dictionary:
	var fc: Dictionary = core.controller("open", path, hd)
	expect(fc.port == 0 and fc.clients == 0, "isolated firmware")
	return fc


func close() -> void:
	var fc: Dictionary = core.controller("close", "", 0)
	expect(not fc.active and fc.port == 0 and fc.clients == 0, "close is offline")


func snapshot() -> Dictionary:
	var result := {}
	if not DirAccess.dir_exists_absolute(path):
		return {"missing": true}
	for name in DirAccess.get_files_at(path):
		var file := path.path_join(name)
		result[name] = [FileAccess.get_sha256(file), FileAccess.get_modified_time(file)]
	return result


func store(file: String, bytes: PackedByteArray) -> void:
	var f := FileAccess.open(file, FileAccess.WRITE)
	if expect(f != null, "write synthetic fixture"):
		f.store_buffer(bytes)
		f.close()


func move(source: String, target: String) -> void:
	expect(source.simplify_path().begins_with(sandbox + "/") and target.simplify_path().begins_with(sandbox + "/") \
		and DirAccess.rename_absolute(source, target) == OK, "move scratch fixture")


func park(file: String) -> String:
	moves += 1
	var target := sandbox.path_join("saved-%d" % moves)
	move(file, target)
	return target


func settings() -> Dictionary:
	var fc: Dictionary = core.firmware_state()
	expect(fc.active and fc.available and fc.port == 0 and fc.clients == 0, "controller is local")
	var values := {}
	for k in ["type", "rc_rate", "srate", "expo", "limit", "p", "i", "d", "f", "warn", "critical",
			"vbat_pos", "warnings_pos", "hd", "rate_profile", "pid_profile", "props_out"]:
		values[k] = fc.get(k)
	return values


func cold(label: String) -> void:
	var before := snapshot()
	var tune := settings()
	if not expect(core.reset_practice(SPAWN, YAW), label + " cold reset"):
		return
	completed += 1
	var t: Dictionary = core.telemetry()
	expect(t.tick == 0 and not t.armed and t.status == "" and t.firmware and t.p == SPAWN \
			and t.camera_p == SPAWN and t.motor == Vector4.ZERO and t.drive == Vector4.ZERO, label + " origin")
	expect(settings() == tune, label + " tune survived")
	expect(snapshot() == before, label + " no writes")
	expect(core.osd_cells().size() == (53 * 20 if tune.hd else 30 * 16), label + " OSD dimensions")


func powered_pause() -> Dictionary:
	for i in 6:
		core.tick(.1, Vector4.ZERO, i >= 3, false)
	core.tick(.1, Vector4(.08, -.04, .10, .42), true, false)
	var t: Dictionary = core.telemetry()
	expect(t.armed and t.tick == 700 and t.mah > 0 and t.motor != Vector4.ZERO, "powered motion")
	core.interrupt()
	expect(core.telemetry().tick == t.tick, "pause does not advance")
	return t


func refused(label: String) -> void:
	var t: Dictionary = core.telemetry()
	expect(not t.armed and t.motor == Vector4.ZERO and t.drive == Vector4.ZERO \
			and t.status != "" and not core.select_mode(1), label + " inhibits motion")
	core.tick(.02, Vector4(0, 0, 0, .7), true, false)
	expect(core.telemetry().tick == t.tick, label + " no fallback")
	core.reset_pad(SPAWN, YAW)
	expect(core.telemetry().status == t.status and not core.select_mode(1), label + " warm reset retains warning")


func stale(label: String, edit_first: bool) -> void:
	var before := snapshot()
	var tune := settings()
	if not edit_first:
		expect(not core.reset_practice(SPAWN, YAW), label + " reject reset")
		refused(label)
	var result: Dictionary = core.controller("apply", EDIT, 0)
	expect(not result.ok and result.status != "", label + " reject stale edit")
	refused(label)
	expect(not core.reset_practice(SPAWN, YAW), label + " remains blocked")
	expect(snapshot() == before and settings() == tune, label + " preserve all bytes and settings")


func setup() -> bool:
	path = sandbox.path_join("Vol 漢字 é")
	if not expect(open(1).ok, "first open with Unicode"):
		return false
	var initial := snapshot()
	expect(initial.keys() == [EEPROM], "no banks created on first open")
	var original := settings()
	expect(core.controller("preview", TUNE, 0).ok, "preview accepted")
	expect(snapshot() == initial and settings() == original, "preview is inert")
	cold("preview")
	var fc: Dictionary = core.controller("apply", TUNE, 0)
	if not expect(fc.ok and fc.pid_profile == 1 and fc.rate_profile == 2 and fc.p.x == 62 \
			and fc.expo.x == 21 and fc.vbat_pos == 2084 and fc.warn == 355, "save selected tune"):
		return false
	expect(snapshot()[EEPROM][0] != initial[EEPROM][0], "tune changed image")
	cold("saved tune")
	var t := powered_pause()
	expect(not core.controller("apply", EDIT, 0).ok, "interrupted live firmware remains armed")
	cold("paused")
	expect(powered_pause() == t, "paused cold replay telemetry")
	cold("second paused")
	var file := path.path_join(ANALOG)
	store(file, "unexpected".to_utf8_buffer())
	stale("previously absent bank", false)
	park(file)
	cold("restore absent bank")
	close()
	if not expect(open(0).ok, "switch to analog"):
		return false
	expect(core.controller("apply", "set osd_vbat_pos = 2085", 0).ok, "analog tune")
	cold("analog")
	close()
	fc = open(1)
	if not expect(fc.ok and fc.vbat_pos == 2084 and fc.p.x == 62, "recover HD layout"):
		return false
	cold("both banks")
	var files := snapshot()
	return expect(files.size() == 3 and files.has(HD) and files.has(ANALOG) \
		and files[ANALOG][0] != files[HD][0], "distinct saved banks")


func faults() -> void:
	for name in [EEPROM, HD, ANALOG]:
		var file := path.path_join(name)
		var bytes := FileAccess.get_file_as_bytes(file)
		if not expect(not bytes.is_empty(), "nonempty " + name):
			return
		var changed := bytes.duplicate()
		changed[0] ^= 1
		store(file, changed)
		stale("changed " + name, true)
		store(file, bytes)
		cold("restored " + name)

		if name == EEPROM:
			powered_pause()
		var saved := park(file)
		stale("removed " + name, false)
		move(saved, file)
		expect(not core.controller("apply", EDIT, 0).ok, "blocked until clean reset")
		cold("returned " + name)

		var held := FileAccess.open(file, FileAccess.READ_WRITE)
		if expect(held != null, "hold writer"):
			expect(not core.reset_practice(SPAWN, YAW), "busy " + name)
			refused("busy " + name)
			held.close()
			cold("released " + name)
			expect(FileAccess.get_file_as_bytes(file) == bytes, "held bytes preserved")

	var dir := park(path)
	stale("missing directory", false)
	move(dir, path)
	cold("directory restored")
	var blocked := path.path_join(EEPROM + ".new")
	expect(DirAccess.make_dir_absolute(blocked) == OK, "obstruct apply")
	var before := snapshot()
	var tune := settings()
	expect(not core.controller("apply", EDIT, 0).ok, "obstructed edit refused")
	expect(snapshot() == before and settings() == tune, "obstructed edit rolled back")
	park(blocked)
	cold("rollback")
	close()
	var busy := FileAccess.open(path.path_join(ANALOG), FileAccess.READ_WRITE)
	if expect(busy != null, "hold dormant bank during capture"):
		var bad := open(1)
		expect(not bad.ok and not bad.active and bad.status != "", "reject incomplete capture")
		busy.close()
		expect(not core.reset_practice(SPAWN, YAW), "failed open cannot launch")
		refused("failed open")
	expect(open(1).ok, "explicit reopen")
	cold("after rejected open")
	expect(core.controller("apply", EDIT, 0).ok and settings().p.x == 60, "save after recovery")
	cold("newly saved setting")
	close()
	var fc := open(0)
	expect(fc.ok and fc.p.x == 60 and fc.vbat_pos == 2085, "analog and edited PID after reopen")
	close()
	expect(open(1).vbat_pos == 2084, "HD restored again")
	close()


func failed_switch() -> void:
	var hd := path.path_join(HD)
	var analog := path.path_join(ANALOG)
	var image := path.path_join(EEPROM)
	var alternate := FileAccess.get_file_as_bytes(image)
	expect(open(1).ok, "reopen before layout tests")
	expect(core.controller("apply", "set osd_vbat_pos = 2086", 0).ok, "HD differs from last bank")
	close()
	var original := FileAccess.get_file_as_bytes(image)
	expect(original.size() == alternate.size() and original != alternate, "two distinct valid EEPROM images")

	# A bad destination must not even refresh the outgoing layout.
	var fixture := {hd: FileAccess.get_file_as_bytes(hd), analog: FileAccess.get_file_as_bytes(analog),
			image: original}
	for file in [analog, hd]:
		store(file, "bad".to_utf8_buffer())
		var before := snapshot()
		expect(not open(0).ok and snapshot() == before, "damaged bank preserved " + file.get_file())
		close()
		for target in fixture:
			if FileAccess.get_file_as_bytes(target) != fixture[target]:
				store(target, fixture[target])
	var block := image + ".new"
	expect(DirAccess.make_dir_absolute(block) == OK, "obstruct switch commit")
	expect(not open(0).ok, "layout switch commit failed")
	close()
	expect(FileAccess.get_file_as_bytes(image) == original, "old image survived blocked close")
	park(block)

	# A retry must compare against the last committed image, even if the
	# intervening file has the right length and is itself a valid EEPROM.
	store(image, alternate)
	var before := snapshot()
	close()
	expect(snapshot() == before, "stale retry did not replace an intervening valid image")
	var other := sandbox.path_join("pending")
	expect(not core.controller("open", other, 1).ok and not DirAccess.dir_exists_absolute(other),
		"pending switch cannot move to a different profile")
	var saved := park(image)
	close()
	expect(not FileAccess.file_exists(image), "pending switch cannot recreate lost image")
	move(saved, image)
	store(image, original)
	close()
	expect(FileAccess.get_file_as_bytes(image) != original, "explicit close recovers switch")
	var fc := open(0)
	if expect(fc.ok and fc.vbat_pos == 2085 and fc.p.x == 60, "intended analog tune committed"):
		cold("restored switch")
	close()
	fc = open(1)
	expect(fc.ok and fc.vbat_pos == 2086 and fc.p.x == 60, "HD and tune survived rejected switch")

	store(block, "unrecovered prior image".to_utf8_buffer())
	before = snapshot()
	expect(not core.controller("apply", "set p_roll = 65", 0).ok, "do not truncate prior staging file")
	expect(snapshot() == before, "staging file preserved")
	if FileAccess.file_exists(block):
		park(block)
	cold("staging obstruction")
	close()


func first_save() -> void:
	path = sandbox.path_join("new Ω")
	var file := path.path_join(EEPROM)
	var blocked := file + ".new"
	expect(DirAccess.make_dir_recursive_absolute(blocked) == OK, "obstruct first save")
	expect(not open(1).ok and not FileAccess.file_exists(file), "failed first save")
	close()
	var other := sandbox.path_join("another")
	expect(not core.controller("open", other, 1).ok and not DirAccess.dir_exists_absolute(other),
		"pending first save blocks switching")
	var surprise := "intervening image".to_utf8_buffer()
	store(file, surprise)
	close()
	expect(FileAccess.get_file_as_bytes(file) == surprise, "still obstructed")
	park(blocked)
	close()
	expect(FileAccess.get_file_as_bytes(file) == surprise, "first save refuses replacement")
	park(file)
	close()
	expect(FileAccess.file_exists(file), "explicit close retries same pending save")
	if expect(open(1).ok, "first save recovered"):
		cold("recovered first save")
	close()


func switch_profiles() -> void:
	var saved := path
	var first := snapshot()
	first_save()
	var second := snapshot()
	var fresh := open(1)
	if expect(fresh.ok and fresh.pid_profile == 0 and fresh.rate_profile == 0 and fresh.p.x != 60,
			"fresh profile independent of prior tune"):
		cold("different profile")
	close()
	var demo: Dictionary = core.controller("open", ":demo:", 1)
	if expect(demo.ok and demo.port == 0 and not core.controller("apply", EDIT, 0).ok, "stock demo read-only"):
		cold("volatile demo")
	close()
	expect(snapshot() == second, "second profile unchanged")
	path = saved
	var previous := open(1)
	if expect(previous.ok and previous.p.x == 60 and previous.expo.x == 21 and previous.vbat_pos == 2086,
			"return to the edited profile"):
		cold("original profile")
	expect(snapshot() == first, "first profile unchanged")
	# Leave the controller active for the normal owner shutdown path.


func _initialize() -> void:
	if not isolated() or not ClassDB.class_has_method("KilnCore", "reset_practice"):
		printerr("Use an empty isolated KilnProfileGuard directory.")
		quit(3)
		return
	core = ClassDB.instantiate("KilnCore")
	if not expect(core.lock_profile(sandbox) == "" and core.firmware_state().available, "locked virtual controller"):
		core = null
		quit(3)
		return
	var rival: Object = ClassDB.instantiate("KilnCore")
	expect(not rival.firmware_state().available and not rival.lock_profile(sandbox).is_empty(), "single owner")
	rival = null
	core.configure({"camera_lag": 55, "control_lag": 35, "motor_limit": 85})
	if setup():
		faults()
		failed_switch()
		switch_profiles()
	var prior := snapshot()
	core = null
	expect(snapshot() == prior, "shutdown leaves saved profile unchanged")
	core = ClassDB.instantiate("KilnCore")
	expect(core.lock_profile(sandbox) == "" and core.firmware_state().available, "unloaded and released lock")
	core = null
	print("PROFILE ", "FAIL" if failed else "PASS", " checks=", checks, " cold=", completed, " failures=", failed)
	quit(1 if failed else 0)
