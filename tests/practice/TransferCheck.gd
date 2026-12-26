extends "res://SetupTest.gd"
## Copy only over practice/PracticeTest.gd in an isolated imported QA project.
## Use the existing --test-practice path to load Main, native physics and the
## real virtual controller without adding a switch or fixture to production.

const STEP = .01
var sim
var practice
var native


func approved(g) -> bool:
	var path = OS.get_user_data_dir().replace("\\", "/").simplify_path()
	var expected = OS.get_environment("KILN_TRANSFER_ROOT").replace("\\", "/").simplify_path()
	if not g.headless or g.args.size() != 1 or g.args[0] != "--test-practice":
		return false
	if not isolated(g) or path != expected or not expected.is_absolute_path():
		return false
	for folder in ["aircraft", "recordings-v1", "practice-spots-v1"]:
		if DirAccess.dir_exists_absolute("user://" + folder):
			return false
	for suffix in ["", ".bak", ".new", ".bak.new"]:
		if FileAccess.file_exists(Profiles.FILE + suffix):
			return false
	return true


func key(code: int, down: bool, echo := false):
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = down
	event.echo = echo
	event.set_meta("kiln_fixture", true)
	sim._input(event)


func tap(code: int):
	key(code, true)
	key(code, false)


func frames(n: int):
	for i in n:
		if sim.page != "flight" or practice.panel != "":
			expect(false, "Unexpected page "+sim.page+" / "+practice.panel+" "+sim.note)
			return
		sim.flight(STEP)


func focus(active: bool):
	# Exercise the shipping focus branch synchronously. No live sampling
	# runs while the automation flag is down.
	sim.auto_mode = false
	sim._notification(sim.NOTIFICATION_APPLICATION_FOCUS_IN if active else sim.NOTIFICATION_APPLICATION_FOCUS_OUT)
	sim.auto_mode = true


func interrupt_frame():
	sim.auto_mode = false
	sim.last_us = Time.get_ticks_usec() - 251000
	sim._process(.251)
	sim.auto_mode = true


func witness() -> Array:
	return [native.telemetry(), sim.flight_clock, sim.audio_frames, practice.journal.count,
			practice.live.count if practice.live else 0]


func frozen(before: Array, label: String):
	expect(witness() == before and sim.state == before[0], label+" pose, input history and clocks")
	expect(not sim.player.playing and sim.playback == null, label+" retired sound")


func takeoff() -> Dictionary:
	tap(KEY_ENTER if sim.page == "home" else KEY_R)
	expect(sim.page == "flight" and sim.state.tick == 0 and not sim.state.armed, "cold launch")
	expect(practice.journal.valid and not sim.pending_hold and sim.keys == Vector4.ZERO, "clean launch gate")
	frames(32)
	expect(sim.sampled.ready and not sim.sampled.armed, "low and ready")
	tap(KEY_F)
	frames(12)
	key(KEY_SPACE, true)
	frames(80)
	key(KEY_SPACE, false)
	var at := native.telemetry() as Dictionary
	expect(at.armed and at.p.y > .35 and at.contacts == 0, "airborne branch")
	frames(33)
	expect(practice.journal.valid and native.telemetry().tick > at.tick, "record following frames")
	return at


func keyboard_hold():
	var at := takeoff()
	if not failures.is_empty(): return
	var before := witness()
	# Arm edge received in the same input batch as J must not survive.
	key(KEY_F, true)
	key(KEY_SPACE, true)
	tap(KEY_J)
	expect(sim.page == "pause" and practice.panel == "view" and sim.pending_hold, "J freezes live flight")
	expect(not sim.arm_edge and not sim.arm_repeated and sim.keys == Vector4.ZERO, "J clears controls")
	tap(KEY_LEFT)
	tap(KEY_SPACE)
	practice.process(.04)
	expect(practice.playing and practice.frame.tick < before[0].tick, "DVR transport independent")
	focus(false)
	expect(not practice.playing and not practice.dragging, "focus loss stops transport")
	focus(true)
	frozen(before, "J playback")
	tap(KEY_J)
	expect(sim.page == "pause" and practice.panel == "", "J exits to pause only")
	key(KEY_SPACE, true)
	tap(KEY_ENTER)
	frames(38)
	expect(not sim.sampled.ready and not sim.sampled.armed and sim.sampled.sticks.w > .05, "held throttle blocks")
	frozen(before, "held throttle")
	key(KEY_SPACE, false)
	key(KEY_F, true, true)
	frames(35)
	expect(sim.sampled.ready and not sim.sampled.armed, "held F and key echo cannot arm")
	frozen(before, "held F")
	key(KEY_F, false)
	tap(KEY_F)
	tap(KEY_F)
	frames(5)
	expect(not sim.sampled.armed, "two edges cannot arm")
	frozen(before, "double F")
	key(KEY_W, true)
	frames(8)
	tap(KEY_F)
	frames(5)
	expect(not sim.sampled.ready and not sim.sampled.armed, "deflected pitch blocks")
	key(KEY_W, false)
	frames(14)
	tap(KEY_F)
	frames(3)
	expect(not sim.sampled.armed and not sim.sampled.ready, "early F resets hold")
	frozen(before, "deflected and early arm")
	frames(25)
	tap(KEY_F)
	frames(5)
	expect(sim.state.tick == before[0].tick+50 and sim.state.armed, "fresh F releases from frozen tick")
	expect(sim.player.playing and not sim.pending_hold and not sim.lifting, "no inherited keyboard lift")
	expect(sim.sampled.sticks.w == 0 and at.tick < sim.state.tick, "resume with zero throttle")
	tap(KEY_F)
	frames(3)
	expect(not sim.state.armed and sim.state.motor == Vector4.ZERO, "F disarms")
	frames(24)
	tap(KEY_F)
	frames(4)
	expect(sim.sampled.armed and sim.state.armed, "rearm after disarm")


func interruptions():
	for reason in ["gap", "focus"]:
		takeoff()
		if not failures.is_empty(): return
		var before := witness()
		key(KEY_F, true)
		key(KEY_SPACE, true)
		if reason == "gap":
			interrupt_frame()
		else:
			focus(false)
			focus(true)
		expect(sim.page == "pause" and sim.pending_hold and not sim.arm_edge, reason+" clears edge")
		key(KEY_SPACE, false)
		key(KEY_F, false)
		tap(KEY_ESCAPE)
		frames(32)
		frozen(before, reason+" resume")
		expect(sim.sampled.ready and not sim.sampled.armed, reason+" waits for F")
		tap(KEY_F)
		frames(6)
		expect(sim.state.tick == before[0].tick+60 and sim.state.armed, reason+" accepted fresh F")


func start_retry(at: Dictionary):
	tap(KEY_J)
	practice._seek(at.tick+3.)
	expect(practice.can_retry() and practice.journal.snap(practice.tape.cursor_ms) == at.tick, "snap to frame")
	sim.action("dvr/retry")
	expect(practice.panel == "retry" and practice.journal.working and sim.page == "pause", "retry starts")


func finish_retry(at: Dictionary):
	for i in 1000:
		if practice.panel != "retry": break
		practice.process(STEP)
	expect(practice.journal.ready and not practice.failed, "retry ready "+practice.journal.error)
	expect(sim.page == "pause" and practice.panel == "", "retry ends in pause")
	expect(sim.state == at and native.telemetry() == at, "restored full native state")
	expect(sim.pending_hold == at.armed and not sim.sampled.armed and not sim.sampled.ready, "fresh native gate")
	expect(practice.live.count == 1 and practice.live.end_tick == at.tick, "branch discards future")
	expect(is_equal_approx(sim.flight_clock, at.tick*.001), "restored clock")


func rewind():
	var at := takeoff()
	if not failures.is_empty(): return
	start_retry(at)
	key(KEY_F, true)
	key(KEY_SPACE, true)
	tap(KEY_R)
	expect(practice.panel == "retry" and not sim.arm_edge, "retry ignores F, Space and R")
	finish_retry(at)
	if not failures.is_empty(): return
	var before := witness()
	# Resume, lose focus, then incur a second long gap, all before rearming.
	tap(KEY_ENTER)
	frames(28)
	frozen(before, "retry held throttle")
	key(KEY_SPACE, false)
	frames(30)
	frozen(before, "retry held F")
	focus(false)
	focus(true)
	tap(KEY_ESCAPE)
	frames(12)
	key(KEY_F, false)
	tap(KEY_F)
	interrupt_frame()
	expect(sim.page == "pause" and sim.pending_hold and not sim.arm_edge, "gap while already holding")
	tap(KEY_ESCAPE)
	frames(36)
	frozen(before, "retry repeated interruptions")
	expect(sim.sampled.ready and not sim.sampled.armed, "ready but cannot move")
	tap(KEY_F)
	frames(6)
	expect(sim.state.tick == at.tick+60 and sim.state.armed, "release restored branch")
	expect(sim.sampled.sticks == Vector4.ZERO and not sim.lifting, "no inherited thrust")
	expect(practice.live.count == 7 and practice.journal.valid, "fresh branch captures only accepted samples")



func rejected_retry(reason: String):
	var at := takeoff()
	if not failures.is_empty(): return
	start_retry(at)
	if reason not in ["cancel", "reset"]:
		# Limit each journal slice rather than racing the speed of the CPU.
		practice.process(STEP)
		for i in 500:
			if not practice.journal.working or native.telemetry().armed: break
			practice.journal.step(practice._identity(), 1)
		expect(practice.journal.working and native.telemetry().armed, reason+" interrupted in a powered slice")
	var partial: Dictionary = native.telemetry()
	if reason == "cancel":
		tap(KEY_ESCAPE)
	elif reason == "reset":
		# The launch was valid when recorded. Inject a bad position only
		# into the transient replay request to exercise native reset refusal.
		practice.journal._spawn = Vector3(NAN, 0, 0)
		practice.process(STEP)
		expect("Practice reset failed" in practice.journal.error, "cold reset refusal")
	elif reason == "focus":
		focus(false)
		focus(true)
	else:
		# In-memory identity drift. Do not alter the real tune or any files.
		var original = sim.spec
		sim.spec = original.duplicate(true)
		sim.spec.grams += 1
		practice.process(STEP)
		sim.spec = original
	expect(sim.page == "pause" and practice.failed and practice.panel == "", reason+" blocked resume")
	expect(not practice.journal.valid and not practice.live, reason+" discarded partial history")
	var extra := 0 if reason == "reset" else 8
	expect(sim.state.tick == partial.tick+extra and sim.state.elapsed == partial.elapsed, reason+" bounded neutralization")
	expect(not sim.state.armed and sim.state.drive == Vector4.ZERO and sim.state.motor == Vector4.ZERO, reason+" power off")
	var before := witness()
	tap(KEY_F)
	tap(KEY_ENTER)
	tap(KEY_ESCAPE)
	sim.action("resume")
	for i in 8: sim._process(.016)
	expect(sim.page == "pause" and not sim.arm_edge and practice.failed, reason+" resume stays blocked")
	frozen(before, reason+" rejected retry")
	tap(KEY_R)
	expect(sim.page == "flight" and sim.state.tick == 0 and not sim.state.armed, reason+" R recovers")
	expect(not practice.failed and practice.journal.valid and not sim.sampled.ready, reason+" fresh journal")


# This imported host has no WinMM fixture. Intercept only receiver status
# and samples, then delegate flight to the same running virtual controller.
# The switch packets represent the OUTPUT of a bound gate. They test Main's
# handling, not the native switch decoder. F and analog sticks still go
# through the native unbound interlock with use_radio=false.
class Receiver:
	var target
	var online := true
	var calibrated := true
	var missed := false
	var sticks := Vector4.ZERO
	var packet := {}
	var polls := 0
	var scans := 0

	func receiver(action, _detail, _value):
		if action != "": scans += 1
		return {"connected": online, "calibrated": calibrated}

	func sample(dt, radio, values, edge):
		if not radio: return target.sample(dt, false, values, edge)
		polls += 1
		if missed or not online or not calibrated:
			target.interrupt()
			var lost = target.sample(0., false, Vector4.ZERO, false)
			lost.ok = false
			return lost
		if not packet.is_empty(): return packet.duplicate()
		return target.sample(dt, false, sticks, edge)

	func switch_status(off, ready, armed):
		packet = {"ok": true, "sticks": Vector4.ZERO, "bound": true, "safe": off,
				"ready": ready, "armed": armed, "status": "Fixture"}

	func tick(dt, channels, armed, stationary): target.tick(dt, channels, armed, stationary)
	func telemetry(): return target.telemetry()
	func interrupt(): target.interrupt()
	func firmware_state(): return target.firmware_state()
	func audio(n, hz, enabled): return target.audio(n, hz, enabled)


func radio_hold():
	var at := takeoff()
	if not failures.is_empty(): return
	var previous_rx = sim.rx
	var rx := Receiver.new()
	rx.target = native
	sim.core = rx
	sim.pilot.input = "radio"
	sim.radio_active = true
	rx.switch_status(false, false, false)
	start_retry(at)
	finish_retry(at)
	expect(rx.polls == 0 and not sim.resume_throttle_hint, "no radio reads in DVR or replay")
	var before := witness()
	rx.online = false
	tap(KEY_ESCAPE)
	tap(KEY_R)
	expect(sim.page == "pause" and not sim.radio_active and rx.polls == 0, "unplug before resume or R")
	rx.online = true
	tap(KEY_ENTER)
	expect(sim.page == "pause" and not sim.radio_active, "reconnect alone cannot resume")
	sim.radio_active = true
	rx.calibrated = false
	tap(KEY_ENTER)
	expect(sim.page == "pause" and not sim.radio_active and rx.polls == 0, "calibration lost")
	rx.calibrated = true
	sim.radio_active = true
	rx.missed = true
	tap(KEY_ENTER)
	expect(sim.page == "pause" and not sim.radio_active and rx.polls == 1, "disconnect on resume sample")
	frozen(before, "radio preflight")
	rx.missed = false
	sim.radio_active = true
	tap(KEY_ENTER)
	frames(30)
	tap(KEY_F)
	frames(8)
	expect(sim.sampled.bound and not sim.sampled.armed and sim.pending_hold, "held switch status respected")
	frozen(before, "held switch and F")
	rx.online = false
	frames(1)
	expect(sim.page == "pause" and not sim.radio_active, "unplug during resume hold")
	frozen(before, "radio loss while holding")
	rx.packet.clear()
	rx.online = true
	sim.radio_active = true
	rx.sticks.w = .72
	tap(KEY_ESCAPE)
	tap(KEY_F)
	frames(27)
	expect(not sim.sampled.armed and not sim.sampled.ready and sim.sampled.sticks.w > .7, "high radio throttle")
	rx.sticks = Vector4.ZERO
	frames(26)
	frozen(before, "radio recenter")
	expect(sim.sampled.ready, "radio centered")
	tap(KEY_F)
	frames(6)
	expect(sim.state.tick == at.tick+60 and sim.state.armed, "unbound radio fresh F")
	before = witness()
	rx.missed = true
	frames(1)
	expect(sim.page == "pause" and sim.pending_hold and not sim.radio_active, "unplug in flight")
	frozen(before, "mid-air radio loss")
	rx.missed = false
	rx.switch_status(true, false, false)
	sim.radio_active = true
	tap(KEY_ESCAPE)
	frames(24)
	rx.switch_status(true, true, false)
	frames(5)
	frozen(before, "bound OFF")
	rx.switch_status(false, false, true)
	frames(4)
	expect(sim.state.tick == before[0].tick+40 and sim.state.armed, "bound ON grant releases once")
	expect(rx.scans == 0, "no fixture scan")
	sim.core = native
	sim.rx = previous_rx
	sim.pilot.input = "keys"
	sim.radio_active = false


func unarmed_retry():
	takeoff()
	if not failures.is_empty(): return
	tap(KEY_F)
	frames(6)
	var at: Dictionary = native.telemetry()
	expect(not at.armed and at.p.y > .35 and at.motor == Vector4.ZERO, "unpowered airborne branch")
	frames(12)
	start_retry(at)
	tap(KEY_F)
	finish_retry(at)
	if not failures.is_empty(): return
	var before := witness()
	key(KEY_SPACE, true)
	for i in 4: sim._process(.015)
	frozen(before, "unpowered paused")
	tap(KEY_ESCAPE)
	tap(KEY_F)
	frames(12)
	expect(not sim.state.armed and not sim.sampled.armed and sim.state.motor == Vector4.ZERO, "unpowered stays off")
	expect(sim.state.tick == at.tick+120 and sim.state.elapsed == at.elapsed, "unpowered coast only after resume")
	key(KEY_SPACE, false)
	frames(26)
	tap(KEY_F)
	frames(5)
	expect(sim.state.armed and sim.state.tick == at.tick+430, "fresh F after unpowered restore")
	tap(KEY_R)
	var origin: Dictionary = native.telemetry()
	frames(35)
	tap(KEY_F)
	frames(15)
	start_retry(origin)
	finish_retry(origin)
	if not failures.is_empty(): return
	tap(KEY_ENTER)
	frames(30)
	expect(sim.sampled.ready and not sim.state.armed and sim.state.tick == 300, "origin restore clean and disarmed")


func queued_commands():
	sim.pilot.latency = true
	sim.pilot.custom_delay = true
	sim.pilot.input_ms = 120
	sim.pilot.video_ms = 120
	sim.Delay.configure(sim)
	takeoff()
	if not failures.is_empty(): return
	key(KEY_D, true)
	key(KEY_SPACE, true)
	frames(8)
	var at: Dictionary = native.telemetry()
	expect(at.camera_lag == 120 and at.control_lag == 120 and at.camera_p != at.p, "maximum delay")
	expect(sim.sampled.sticks.x > .3 and at.target.length() < 1., "roll in the delayed input queue")
	frames(9)
	expect(absf(sim.state.target.x) > 1., "control test delivers queued roll")
	key(KEY_D, false)
	key(KEY_SPACE, false)
	start_retry(at)
	# The replay may reconstruct an earlier tick during a long frame,
	# but must not take live input, run unbounded or release into flight.
	key(KEY_F, true)
	interrupt_frame()
	expect(sim.page == "pause" and native.telemetry().tick <= at.tick, "long retry frame never resumes")
	finish_retry(at)
	if not failures.is_empty(): return
	var before := witness()
	tap(KEY_ENTER)
	frames(26)
	frozen(before, "held F with delay")
	key(KEY_F, false)
	tap(KEY_F)
	var worst := 0.
	for i in 18:
		frames(1)
		worst = maxf(worst, absf(sim.state.target.x))
	expect(sim.state.tick == at.tick+180 and sim.state.armed, "delayed restore accepts exactly 180 ms")
	expect(worst < 1. and sim.sampled.sticks == Vector4.ZERO, "queued pre-rewind roll never applied")
	# Retry the resumed branch as well. The cut itself must survive journal replay.
	var second: Dictionary = native.telemetry()
	frames(12)
	start_retry(second)
	finish_retry(second)
	if not failures.is_empty(): return
	before = witness()
	tap(KEY_ENTER)
	frames(30)
	frozen(before, "second branch also needs fresh arm")
	tap(KEY_R)
	expect(sim.state.tick == 0 and sim.state.rpm == Vector4.ZERO and not sim.sampled.ready, "reset from resumed hold")


func run(g):
	sim = g
	sim.set_process(false)
	native = sim.core
	practice = sim.practice
	sim.pilot.osd = false
	sim.pilot.video_fx = false
	expect(sim.auto_mode and sim.headless and sim.pilot.input == "keys" and sim.rx.count == 0, "synthetic keys only")
	expect(sim.fc.active and sim.fc.port == 0 and sim.fc.clients == 0, "offline virtual Betaflight")
	var path = sim.saves.directory().path_join("controller.eeprom")
	var tune = FileAccess.get_sha256(path)
	expect(tune.length() == 64, "initial virtual tune")
	if failures.is_empty(): keyboard_hold()
	if failures.is_empty(): interruptions()
	if failures.is_empty(): rewind()
	for reason in ["cancel", "focus", "identity", "reset"]:
		if failures.is_empty(): rejected_retry(reason)
	if failures.is_empty(): radio_hold()
	if failures.is_empty(): unarmed_retry()
	if failures.is_empty(): queued_commands()
	if failures.is_empty():
		print("TRANSFER virtual Betaflight ", checks)
		tap(KEY_ESCAPE)
		sim.action("home")
		sim.aircraft.controller = "acro"
		sim.pilot.latency = false
		sim.rebuild()
		expect(sim.page == "home" and not sim.fc.active, "Kiln Acro")
		rewind()
		if failures.is_empty(): rejected_retry("cancel")
	expect(FileAccess.get_sha256(path) == tune, "tune preserved")
	sim._stop_sound()
	sim.player.stream = null
	# Many starts and stops run in one frame. Give the dummy mixer time
	# to retire old generators before Godot tears down its object table.
	await sim.get_tree().create_timer(.5).timeout
	print("KILN_TRANSFER ", checks, " checks ", "PASS" if failures.is_empty() else "FAIL")
	end(sim)
