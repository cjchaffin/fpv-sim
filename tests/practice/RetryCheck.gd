extends SceneTree
## Isolated synthetic launch only. See docs/Retry.md.
const Retry = preload("res://practice/Retry.gd")
const Recording = preload("res://practice/Recording.gd")
const Catalog = preload("res://catalog/Catalog.gd")
const LOW = Vector4.ZERO
const CONFIG = "user://test_fc/controller.eeprom"
const MID = {"angle": 1500, "horizon": 2000}
const YAW = .61
var core: Object
var journal := Retry.new()
var identity := {}
var spawn := Vector3.ZERO
var config_before := ""
var config_time := 0
var failed := 0
var checks := 0
var tape := Recording.new()
var endpoints := {}
var longest_frame := 0
var sum_capture := 0
var captures := 0
var mode := -1
var aux := 1000
var worst := 0
var reset_us := 0


# Counts reset attempts and injects failures without opening a controller.
class Probe:
	var resets := 0
	var ticks := 0
	var selections := 0
	var fault := ""
	var settings := {"active": true, "port": 0, "clients": 0, "rate_profile": 0, "pid_profile": 0,
		"rc_rate": Vector3.ONE, "p": Vector3.ONE, "warn": 350, "modes_available": true}
	var s := {}

	func reset_practice(p: Vector3, yaw: float) -> bool:
		resets += 1
		var q := Quaternion(Vector3.UP, yaw)
		s = {"tick": 0, "drops": 0, "elapsed": 0., "p": p, "q": q, "v": Vector3.ZERO,
			"rates": Vector3.ZERO, "target": Vector3.ZERO, "motor": Vector4.ZERO,
			"rpm": Vector4.ZERO, "drive": Vector4.ZERO, "contacts": 0, "impact": 0.,
			"peak": 0., "volts": 16., "amps": 0., "mah": 0., "soc": 1., "hover": .3,
			"ground": .072, "armed": false, "firmware": true, "modes": 0, "motor_limit": 85.,
			"camera_lag": 55, "control_lag": 35, "camera_p": p, "camera_q": q, "status": ""}
		match fault:
			"refused": return false
			"settings": settings.rate_profile += 1
			"origin": s.p.y += 1.
			"status": s.status = "error"
		return true

	func telemetry() -> Dictionary:
		return s.duplicate()

	func firmware_state() -> Dictionary:
		return settings

	func select_mode(_mode: int) -> bool:
		selections += 1
		return fault != "mode"

	func interrupt() -> void:
		pass

	func tick(dt: float, _channels: Vector4, armed: bool, _stationary: bool) -> void:
		ticks += 1
		s.tick += roundi(dt * 1000.)
		s.armed = armed
		match fault:
			"target": s.target.x = 1.e-40
			"drive", "motor", "rpm": s[fault].w = .01
			"camera_p": s.camera_p.x += .001
			"modes": s.modes = 1
			"lag": s.control_lag += 1


func cold_contract() -> void:
	var id := {"location": 5, "pad_id": "Estuary/highland", "aircraft_id": "test",
		"spec": {"control_lag": 35}, "mode_ranges": MID}
	var p := Vector3(-1800, 37.072, 1900)
	var cases := {"": "", "refused": "Practice reset failed", "settings": "settings",
		"origin": "Launch state", "status": "reset error", "mode": "mode unavailable",
		"target": "diverged", "drive": "diverged", "motor": "diverged", "rpm": "diverged",
		"camera_p": "diverged", "modes": "diverged", "lag": "diverged", "cancel": "canceled"}
	for fault in cases:
		var probe := Probe.new()
		var logbook := Retry.new()
		expect(probe.reset_practice(p, YAW) and logbook.begin(probe, id, p, YAW), "probe launch")
		expect(probe.select_mode(0), "probe initial mode")
		for i in 2:
			probe.tick(.01, LOW, false, false)
			expect(logbook.capture(probe.telemetry(), LOW, false, 0), "probe capture")
		probe.fault = fault
		expect(logbook.start(id, 10), "probe start")
		if fault == "cancel":
			logbook.cancel()
		else:
			logbook.step(id)
			logbook.step(id)
		expect(not logbook.working and not logbook.step(id), "probe completed")
		expect(probe.resets == (1 if fault == "cancel" else 2), "one reset per restore")
		if not fault:
			expect(logbook.ready and logbook.valid and logbook.end_tick == 10, "probe restored")
			expect(probe.selections == 2 and probe.ticks == 3, "one mode and one replay tick")
			logbook.interrupt()
			for i in 2:
				probe.tick(.01, LOW, true, false)
				expect(logbook.capture(probe.telemetry(), LOW, true, 0), "powered probe branch")
			expect(logbook.start(id, 20) and logbook.step(id), "retry of a retry")
			for i in 2:
				if logbook.working:
					logbook.step(id)
			expect(logbook.ready and logbook.state.armed and logbook.end_tick == 20 and probe.resets == 3,
				"branch replay retains cold origin")
			continue
		expect(not logbook.valid and not logbook.ready and cases[fault] in logbook.error,
			"probe %s rejected %s" % [fault, logbook.error])
		if fault in ["refused", "settings", "origin", "status", "mode"]:
			expect(probe.ticks == 2 and probe.selections == (2 if fault == "mode" else 1),
				"no fallback on " + fault)
	for key in ["camera_p", "drive", "rates", "rpm", "motor", "volts", "soc"]:
		var probe := Probe.new()
		var logbook := Retry.new()
		expect(probe.reset_practice(p, YAW) and logbook.begin(probe, id, p, YAW), "invalid data setup")
		probe.tick(.01, LOW, false, false)
		var invalid := probe.telemetry()
		if invalid[key] is float:
			invalid[key] = NAN
		else:
			invalid[key].x = INF
		expect(not logbook.capture(invalid, LOW, false, 0) and not logbook.valid, "nonfinite " + key)


func expect(ok: bool, label: String) -> bool:
	checks += 1
	if not ok:
		failed += 1
		if failed <= 8:
			printerr("RETRY failure ", label)
	return ok


func isolated() -> bool:
	var dir := OS.get_environment("KILN_RETRY_ROOT").simplify_path()
	if DisplayServer.get_name() != "headless":
		return false
	if not dir.is_absolute_path() or dir.get_file() != "KilnRetry" \
			or dir != OS.get_environment("APPDATA").simplify_path().path_join("KilnRetry") \
			or dir != OS.get_user_data_dir().simplify_path():
		return false
	var root := DirAccess.open("user://")
	return root != null and root.get_files().is_empty() and root.get_directories().is_empty()


func launch() -> bool:
	var spec: Dictionary = Catalog.spec({})
	spec.control_lag = 35
	spec.camera_lag = 55
	spec.wind = Vector3(.3, 0, -.15)
	spec.gust = .05
	spec.motor_limit = 85
	identity = {"location": 0, "pad_id": "apron", "aircraft_id": "test-live",
		"spec": spec, "mode_ranges": MID.duplicate(), "site_revision": 1, "controller_revision": 1}
	spawn = Vector3(0, .072 + maxf(0, spec.cg.y), 0)
	core.configure(spec)
	var fc = core.controller("open", ProjectSettings.globalize_path("user://test_fc"), int(spec.hd))
	if not expect(fc.ok and fc.active and fc.port == 0 and fc.clients == 0, "offline virtual firmware"):
		return false
	config_before = FileAccess.get_sha256(CONFIG)
	config_time = FileAccess.get_modified_time(CONFIG)
	if not expect(config_before.length() == 64, "synthetic controller image"):
		return false
	return fresh()


func fresh() -> bool:
	if not expect(core.reset_practice(spawn, YAW), "live cold reset") or not start_capture():
		return false
	var mapping: Dictionary = identity.get("mode_ranges", {})
	var enabled: bool = mapping.get("angle", 0) > 0 or mapping.get("horizon", 0) > 0
	mode = 0 if core.firmware_state().active and enabled else -1
	aux = 1000
	if not expect(core.select_mode(mode), "initial mode"):
		return false
	var t: Dictionary = core.telemetry()
	endpoints = {0: t}
	return expect(tape.begin(identity.location, t, LOW, identity.pad_id), "new DVR")


func start_capture() -> bool:
	var ok := journal.begin(core, identity, spawn, YAW)
	return expect(ok, "start journal " + journal.error)


func live(dt: float, sticks: Vector4, edge := false, wrong := false) -> Dictionary:
	var gate: Dictionary = core.sample(dt, false, sticks, edge)
	var applied: Vector4 = gate.sticks if gate.armed or not core.firmware_state().active else LOW
	core.tick(dt, applied, gate.armed, false)
	var t: Dictionary = core.telemetry()
	var before := Time.get_ticks_usec()
	var ok := journal.capture(t, Vector4(.6, 0, 0, .6) if wrong else applied, gate.armed, mode, aux)
	var duration := Time.get_ticks_usec() - before
	sum_capture += duration
	captures += 1
	longest_frame = maxi(longest_frame, duration)
	expect(ok, "live input " + journal.error)
	if t.tick > tape.end_tick:
		expect(tape.capture(t, gate.sticks, applied), "DVR timestamp")
		endpoints[t.tick] = t
	return t


func pause() -> void:
	core.interrupt()
	journal.interrupt()


func hold() -> void:
	# Skip all flight ticks until the real host interlock accepts a fresh edge.
	var tick: int = core.telemetry().tick
	expect(not core.sample(.01, false, Vector4(0, 0, 0, .7), true).armed, "high throttle")
	expect(not core.sample(.01, false, LOW, true).armed, "premature arm edge")
	for i in 22:
		expect(not core.sample(.01, false, LOW, false).armed, "center hold does not arm")
	expect(core.sample(.01, false, LOW, true).armed, "new low throttle edge")
	expect(core.telemetry().tick == tick, "hold consumed no simulated time")


func equal_state(a: Dictionary, b: Dictionary) -> void:
	for key in b:
		if key != "status":
			expect(a.get(key) == b[key], "%s at %d" % [key, b.tick])


func rejected(fragment: String) -> void:
	var t: Dictionary = core.telemetry()
	expect(not journal.valid and not journal.working and not journal.ready, "failed closed")
	expect(fragment in journal.error and "Reset" in journal.error, "reason " + journal.error)
	# A closed firmware session can leave its old drive probe behind.
	expect(not t.armed and t.motor == Vector4.ZERO, "motors disarmed on " + journal.error)
	expect(not t.firmware or t.drive == Vector4.ZERO, "firmware command off")
	expect(not core.sample(.01, false, LOW, true).armed, "new gate after rejection")
	expect(journal.byte_count == 0 and journal.count == 0 and journal.snap(0) == -1, "journal discarded")


func replay(ms: float, expected_error := "") -> bool:
	pause()
	var target := journal.snap(ms)
	if not expect(target >= 0 and endpoints.has(target), "logged boundary"):
		return false
	var expected: Dictionary = endpoints[target]
	var accepted := journal.start(identity, ms)
	if not expect(accepted, "start " + journal.error):
		return false
	var begin := Time.get_ticks_usec()
	journal.step(identity)
	var reset := Time.get_ticks_usec() - begin
	reset_us = maxi(reset_us, reset)
	var calls := 1
	while journal.working and calls <= 10000:
		var when := Time.get_ticks_usec()
		var p := journal.progress
		var more := journal.step(identity)
		worst = maxi(worst, Time.get_ticks_usec() - when)
		expect(more == journal.working and journal.progress >= p and journal.progress <= 1., "progress")
		calls += 1
	print("RETRY target ", target, " calls ", calls, " reset_us ", reset, " total_us ",
		Time.get_ticks_usec() - begin, " ", journal.error)
	if expected_error:
		rejected(expected_error)
		return false
	if not expect(journal.ready and journal.valid and not journal.working and not journal.error, "restore " + journal.error):
		return false
	expect(journal.end_tick == target and journal.target_tick == target and journal.progress == 1., "branch ends here")
	expect(journal.snap(target + 1) == -1 and journal.snap(target) == (target if target else -1), "future trimmed")
	equal_state(journal.state, expected)
	equal_state(core.telemetry(), expected)
	mode = journal.mode
	aux = journal.aux_position
	expect(tape.begin(identity.location, journal.state, LOW, identity.pad_id), "new DVR branch")
	expect(tape.count == 1 and tape.start_tick == target and tape.end_tick == target, "no future view frames")
	return true


func takeoff() -> void:
	for i in 30:
		live(.01, Vector4(0, 0, 0, 0))
	live(.01, LOW, true)
	for i in 12:
		live(.01, LOW)
	expect(core.telemetry().armed, "fresh takeoff")


func fixed() -> void:
	for i in range(1, 1401):
		live(.001, LOW if i < 460 else Vector4(.08, -.04, .1, .42), i == 305)
	expect(endpoints[1200].armed and endpoints[1200].p.y > .5, "airborne")
	expect(journal.count == 1400 and journal.byte_count == 3 * 512 * 64, "three pages")
	expect(journal.snap(-1) == -1 and journal.snap(INF) == -1 and journal.snap(NAN) == -1, "invalid cursors")
	var original = tape.snapshot()
	var last := tape.sample(1400)
	var arm_tick := tape.first_arm_tick()
	expect(arm_tick > 0 and original.first_arm_tick() == arm_tick, "complete launch snapshot")
	if not replay(1200.99):
		return
	expect(journal.count == 1200 and aux == 1000 and mode == 0, "Acro retained")
	expect(tape.first_arm_tick() == -1, "powered branch has no initial arm edge")
	hold()
	for i in 450:
		live(.001, Vector4(-.06, .08, -.01, .3))
	expect(journal.count == 1650 and journal.byte_count == 4 * 512 * 64, "branch expanded")
	expect(original.end_tick == 1400 and original.sample(1400) == last and tape.sample(1400) != last,
		"retry leaves the original DVR intact")
	original.seek(0.)
	expect(tape.cursor_ms == 1650 and journal.end_tick == 1650, "passive snapshot cursor")
	if replay(1536):
		expect(journal.count == 1536 and journal.byte_count == 3 * 512 * 64, "exact page trim")
		hold()
		live(.006, LOW)
		expect(journal.count == 1537, "branch after exact page")
		if replay(.9):
			expect(journal.end_tick == 0 and journal.count == 0 and journal.byte_count == 0, "launch rewind")
			expect(not journal.state.armed, "launch off")
			live(.003, LOW)
			expect(journal.end_tick == 3 and journal.count == 1, "restart from zero")


func long_idle() -> void:
	if not fresh():
		return
	# Keep a real, disarmed controller at 165 Hz past the shorter DVR window.
	var dt := 1. / 165.
	for i in 49000:
		var gate: Dictionary = core.sample(dt, false, LOW, false)
		core.tick(dt, LOW, gate.armed, false)
		var t: Dictionary = core.telemetry()
		if not expect(not gate.armed and journal.capture(t, LOW, false, mode, aux), "long idle"):
			return
		expect(tape.capture(t, LOW), "long DVR")
	takeoff()
	for i in 120:
		live(.01, Vector4(.02, -.04, .01, .38))
	var target := journal.end_tick
	live(.01, LOW)
	expect(tape.start_tick > 150000 and tape.duration_ms <= 120000, "DVR expired old frames")
	expect(journal.snap(200) > 0, "journal retained original prefix")
	print("RETRY long DVR first ", tape.start_tick, " target ", target, " rows ", journal.count,
		" bytes ", journal.byte_count)
	if replay(target):
		expect(journal.state.armed, "near-limit airborne restore")
		hold()
		live(.006, LOW)


func uneven() -> void:
	if not fresh():
		return
	takeoff()
	var frames := [.00603, .00947, 1./60., .0003, .0004, .012, .00422, 1./144.]
	for i in 103:
		live(frames[i % frames.size()], Vector4(.07, -.05, .08, .43))
	# Cut across delayed high-throttle packets and a fractional remainder.
	pause()
	pause()
	hold()
	live(.00035, LOW)
	expect(journal.end_tick == core.telemetry().tick, "sub-tick frame")
	live(.134, LOW)
	for i in 44:
		live(frames[i % frames.size()], Vector4(-.03, .1, -.05, .29))
	var t := live(.0056, Vector4(.02, -.08, .02, .26))
	live(.012, Vector4(.15, -.1, .01, .4))
	live(.009, LOW, true)
	var off := live(.012, LOW)
	live(.013, LOW)
	expect(not off.armed and t.armed and t.drops == 34, "pause and drop fixture")
	expect(journal.snap(t.tick + 6.5) == t.tick and tape.end_tick == journal.end_tick, "snap backward")
	if replay(off.tick):
		expect(not journal.state.armed, "disarmed point")
		if replay(t.tick + 6.5):
			expect(journal.state.armed and journal.state.drops == 34, "active point")
			hold()
			live(.009, LOW)


func assisted(bank: bool) -> void:
	var spec: Dictionary = identity.spec
	spec.wind = Vector3(.3, 0, -.15) if bank else Vector3.ZERO
	spec.gust = .05 if bank else 0.
	core.configure(spec)
	if not fresh():
		return
	var controls := Vector4(.08, -.04, .1, .42) if bank else Vector4(0, 0, 0, .42)
	for i in range(1, 1401):
		if i == 547 or i == 933:
			mode += 1
			aux += 500
			expect(core.select_mode(mode), "mode change")
		live(.001, LOW if i < 460 else controls, i == 305)
	expect(endpoints[800].modes & 1 and endpoints[1200].modes & 2, "real Angle and Horizon flags")
	if replay(1200.99):
		expect(mode == 2 and aux == 2000, "Horizon restored")
		if bank:
			mixed_branch()
		if replay(750.5):
			expect(mode == 1 and aux == 1500, "Angle restored")


func mixed_branch() -> void:
	# Branch from the powered Horizon endpoint. Switch requests take effect
	# through Betaflight's own mode flags, even on irregular frame schedules.
	var rng := RandomNumberGenerator.new()
	rng.seed = 198604
	var modes := [2, 1, 0, 1, 2, 0]
	var target := -1
	var seen := 0
	hold()
	for i in 470:
		if i == 77 or i == 245 or i == 375:
			pause()
			hold()
		if i % 47 == 0:
			mode = modes[(i / 47) % modes.size()]
			aux = 1000 + mode * 500
			expect(core.select_mode(mode), "mixed controller mode")
		var sticks := Vector4(.11 * sin(i * .083), .09 * cos(i * .037), .06 * sin(i * .031),
			.33 + .05 * cos(i * .044))
		var t := live(rng.randf_range(.00025, .016), sticks)
		seen |= int(t.modes)
		if i == 436:
			target = t.tick
			expect(t.armed and t.modes == 1, "powered Angle target")
	expect(seen == 3, "both assisted flags on branch")
	if replay(target):
		expect(mode == 1 and aux == 1500, "branch mode and switch")
		hold()
		live(.0125, LOW)


func default_mode() -> void:
	identity.mode_ranges = {"angle": 0, "horizon": 0}
	if not fresh():
		return
	takeoff()
	for i in 80:
		live(.006, Vector4(-.03, .07, .06, .36))
	if replay(831.5):
		expect(mode == -1 and aux == 1000 and journal.state.firmware, "firmware without override")
	identity.mode_ranges = MID.duplicate()


func deck(height: float) -> bool:
	core.clear_site()
	core.surface(PackedVector3Array([Vector3(-300, height, -300), Vector3(-300, height, 300),
		Vector3(300, height, 300), Vector3(300, height, -300)]), PackedInt32Array([0,1,2,0,2,3]), 6)
	return expect(core.bake() == 2, "synthetic level deck")


func elevated() -> void:
	# Use a calm pad to exercise the native settling hold. A plain reset
	# without reset_pad semantics cannot reproduce this stationary prefix.
	var height := 37.5
	journal.invalidate("Rebake.")
	if not deck(height):
		return
	identity.site_revision += 1
	identity.location = 5
	identity.pad_id = "Estuary/highland"
	var spec: Dictionary = identity.spec
	spec.wind = Vector3.ZERO
	spec.gust = 0.
	spec.control_lag = 120
	spec.camera_lag = 120
	spawn = Vector3(-8., height + .072 + maxf(0, spec.cg.y), 12.)
	core.configure(spec)
	if not fresh():
		return
	for i in 20:
		live(.1, LOW)
	var settled: Dictionary = endpoints[2000]
	expect(settled.p.y > height and settled.v == Vector3.ZERO and settled.rates == Vector3.ZERO,
		"rested on raised pad")
	expect(settled.control_lag == 120 and settled.camera_lag == 120, "maximum delays")
	takeoff()
	for i in 90:
		live(.01, Vector4(.08, -.04, .1, .42))
	if not replay(3200):
		return
	expect(journal.state.armed and journal.state.camera_p == endpoints[3080].p, "delayed view")
	var restored := journal.state.duplicate()
	pause()
	hold()
	equal_state(core.telemetry(), restored)
	for i in 30:
		live(.01, Vector4(-.07, .04, 0., .38))
	if replay(3440):
		expect(journal.state.armed, "powered branch after paused retry")
		if replay(2000):
			equal_state(journal.state, settled)
			expect(journal.state.v == Vector3.ZERO and not journal.state.armed, "pad hold restored")


func refused_reset() -> void:
	# Exercise real native rejection after the request is already queued.
	# The read/write handle holds the isolated image open without editing it.
	for pending in ["site", "profile"]:
		if not fresh():
			return
		takeoff()
		for i in 20:
			live(.01, Vector4(.04, -.03, 0., .4))
		pause()
		var before: Dictionary = core.telemetry()
		expect(before.armed and before.drive != LOW, "powered before " + pending)
		if not expect(journal.start(identity, 510), "queue retry before " + pending):
			return
		var writer: FileAccess
		if pending == "site":
			core.begin_site()
		else:
			writer = FileAccess.open(CONFIG, FileAccess.READ_WRITE)
			if not expect(writer != null, "hold synthetic controller image"):
				journal.cancel()
				return
		expect(not journal.step(identity), "refused practice reset " + pending)
		if writer:
			writer.close()
		else:
			expect(not core.finish_site(false), "discard unbaked site")
		rejected("Practice reset failed")
		var stopped: Dictionary = core.telemetry()
		expect(stopped.firmware and stopped.tick == before.tick and not stopped.status.is_empty(),
			"no fallback or advance on " + pending)
		expect(not core.select_mode(1), "mode inhibited after " + pending)
		for i in 22:
			expect(not core.sample(.01, false, LOW, false).ready, "blocked neutral hold")
		expect(not core.sample(.01, false, LOW, true).armed, "blocked arm after " + pending)
		# Challenge the native interlock directly, outside the journal.
		core.tick(.01, Vector4(.1, .1, 0., .4), true, false)
		equal_state(core.telemetry(), stopped)


func unsafe_cases() -> void:
	# Return to the original delay for the intentional wrong-input case.
	journal.invalidate("Change delay.")
	identity.spec.control_lag = 35
	identity.spec.camera_lag = 55
	core.configure(identity.spec)
	for field in ["location", "pad_id", "aircraft_id", "spec", "mode_ranges", "site_revision", "controller_revision"]:
		if not fresh():
			return
		live(.01, LOW)
		live(.01, LOW)
		var good := identity.duplicate(true)
		match field:
			"spec": identity.spec.mass_kg += .01
			"mode_ranges": identity.mode_ranges.angle = 0
			"pad_id", "aircraft_id": identity[field] += "-other"
			_: identity[field] += 1
		pause()
		expect(not journal.start(identity, 10), "reject different " + field)
		rejected("changed")
		identity = good
	if not fresh():
		return
	takeoff()
	for i in 15:
		live(.01, Vector4(.1, -.06, 0, .4))
	# Same user-selected cursor but the native flight has already advanced.
	core.tick(.001, LOW, false, false)
	expect(not journal.start(identity, 510), "reject stale live endpoint")
	rejected("Live flight")
	if not fresh():
		return
	takeoff()
	live(.01, Vector4(0, 0, 0, .4), false, true)
	for i in 20:
		live(.01, Vector4(0, 0, 0, .4))
	replay(570, "Flight diverged")
	if not fresh():
		return
	takeoff()
	live(.01, LOW)
	pause()
	expect(journal.start(identity, 400), "start checked replay")
	expect(journal.step(identity), "reset only")
	core.tick(.001, LOW, false, false)
	expect(not journal.step(identity), "untracked tick during replay")
	rejected("advanced")
	if not fresh():
		return
	takeoff()
	for i in 40:
		live(.01, Vector4(.02, 0, 0, .4))
	pause()
	expect(journal.start(identity, 790), "start cancellable replay")
	expect(journal.step(identity, 1), "cancel test reset")
	for i in 64:
		if not journal.working or core.telemetry().armed:
			break
		journal.step(identity, 1)
	expect(journal.working and core.telemetry().armed, "cancellation while powered")
	journal.cancel()
	rejected("canceled")
	if not fresh():
		return
	takeoff()
	live(.01, LOW)
	pause()
	expect(journal.start(identity, 420), "start guarded replay")
	expect(journal.step(identity), "guard test reset")
	identity.site_revision += 1
	expect(not journal.step(identity), "site changed in progress")
	rejected("changed")
	if not fresh():
		return
	takeoff()
	var before: Dictionary = core.telemetry()
	journal.invalidate("Tune changed.")
	expect(not journal.valid and journal.byte_count == 0, "normal invalidation")
	equal_state(core.telemetry(), before)
	if not fresh():
		return
	takeoff()
	expect(not journal.start(identity, journal.end_tick), "reject live edge")
	rejected("earlier")
	if not fresh():
		return
	takeoff()
	pause()
	var closed: Dictionary = core.controller("close", "", 0)
	expect(closed.ok and not closed.active, "firmware disconnected")
	expect(not journal.start(identity, 330), "controller guard")
	rejected("Controller")


func independent() -> void:
	identity.erase("site_revision")
	identity.erase("controller_revision")
	identity.erase("mode_ranges")
	if not fresh():
		return
	expect(not endpoints[0].firmware, "Independent Acro")
	takeoff()
	for i in 60:
		live(.0085, Vector4(.08, -.05, .03, .4))
	if replay(847.5):
		expect(mode == -1 and aux == 1000 and not journal.state.firmware, "no override")
	if not fresh():
		return
	for field in ["location", "pad_id", "aircraft_id", "spec"]:
		var missing := identity.duplicate(true)
		missing.erase(field)
		expect(not journal.begin(core, missing, spawn, YAW), "require " + field)
	expect(not journal.begin(core, identity, spawn + Vector3.UP, YAW), "spawn mismatch")
	expect(not journal.begin(core, identity, spawn, INF), "bad yaw")
	expect(start_capture(), "minimum identity")
	core.tick(.251, LOW, false, false)
	expect(not journal.capture(core.telemetry(), LOW, false), "oversized frame")
	expect(not journal.valid, "oversized frame invalidated")
	if not fresh():
		return
	core.tick(.005, LOW, false, false)
	expect(not journal.capture(core.telemetry(), Vector4(0, 0, 0, -1), false), "unsafe throttle")
	expect(not journal.begin(core, identity, spawn, YAW), "must start at launch")


func limits() -> void:
	for pair in [[.1, 3000], [.001, 150000]]:
		if not fresh():
			return
		var dt: float = pair[0]
		var rows: int = pair[1]
		for i in rows:
			core.tick(dt, LOW, false, false)
			if not expect(journal.capture(core.telemetry(), LOW, false), "idle capture %d" % i):
				return
		expect(journal.count == rows and journal.valid, "last allowed frame")
		expect(journal.byte_count <= 9601024, "bounded allocation")
		print("RETRY idle ticks ", journal.end_tick, " rows ", journal.count, " bytes ", journal.byte_count)
		core.tick(dt, LOW, false, false)
		var t: Dictionary = core.telemetry()
		expect(not journal.capture(t, LOW, false), "limit reached")
		expect(not journal.valid and journal.byte_count == 0 and "limit" in journal.error, "limit cleanup")
		equal_state(core.telemetry(), t)


func _initialize():
	if not isolated():
		printerr("RETRY needs an empty isolated headless fixture")
		quit(2)
		return
	cold_contract()
	if "--journal-only" in OS.get_cmdline_user_args():
		print("RETRY script %s %d checks %d failures" % ["FAIL" if failed else "PASS", checks, failed])
		quit(1 if failed else 0)
		return
	if not ClassDB.class_exists("KilnCore") or not ClassDB.class_has_method("KilnCore", "reset_practice"):
		printerr("RETRY requires a native practice reset")
		quit(2)
		return
	core = ClassDB.instantiate("KilnCore")
	if deck(0.) and launch():
		fixed()
		if "--long" in OS.get_cmdline_user_args():
			long_idle()
		uneven()
		assisted(false)
		assisted(true)
		default_mode()
		elevated()
		refused_reset()
		unsafe_cases()
		independent()
		if "--limits" in OS.get_cmdline_user_args():
			limits()
	if core.firmware_state().active:
		core.controller("close", "", 0)
	if config_before:
		expect(config_before == FileAccess.get_sha256(CONFIG), "synthetic profile unchanged")
		expect(config_time == FileAccess.get_modified_time(CONFIG), "no new profile write")
	print("RETRY %s %d checks %d failures" % ["FAIL" if failed else "PASS", checks, failed])
	print("RETRY capture_us avg %.2f worst %d reset_max_us %d slice_max_us %d" %
		[float(sum_capture) / maxi(captures, 1), longest_frame, reset_us, worst])
	quit(1 if failed else 0)
