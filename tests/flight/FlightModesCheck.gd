extends SceneTree
## Headless integration with a real Kiln extension, virtual firmware and disposable profiles.
## Stage in a new local directory per docs/Flight-Modes.md. No radio or App calls.
const Hangar = preload("res://Profiles.gd")
const Match = preload("res://aircraft/Match.gd")
const Modes = preload("res://aircraft/ModesView.gd")
const NONE = {"angle": 0, "horizon": 0}
const MID_ANGLE = {"angle": 1500, "horizon": 2000}
const HIGH_ANGLE = {"angle": 2000, "horizon": 1500}
const LOW = Vector4.ZERO
const FULL = Vector4(0, 0, 0, 1)
const CRUISE = Vector4(0, 0, 0, 0.35)
const LABELS = ["acro", "angle", "horizon"]
const DT = 0.001
var core: Object
var hangar = Hangar.new()
var spec: Dictionary
var applied := 100.0
var sample: Dictionary
var checks := 0
var failures := 0
var ticks := 0
var resets := 0
var max_switch_ms := 0
var first_drive := Vector4.ZERO


func expect(value: bool, why: String) -> bool:
	checks += 1
	if not value:
		failures += 1
		if failures <= 12:
			printerr("FLIGHT_MODES failure at tick ", ticks, " / ", why)
	return value


func isolated() -> bool:
	var expected := OS.get_environment("KILN_MODES_ROOT").simplify_path()
	if DisplayServer.get_name() != "headless" or not ClassDB.class_exists("KilnCore"):
		return false
	if not expected.is_absolute_path() or expected.get_file() != "KilnFlightModes" \
			or expected != OS.get_user_data_dir().simplify_path() \
			or expected != OS.get_environment("APPDATA").simplify_path().path_join("KilnFlightModes"):
		return false
	var root := DirAccess.open("user://")
	if root == null:
		return false
	for name in ["aircraft", "hangar-v1.json", "hangar-v1.json.bak", "hangar-v1.json.new"]:
		if root.file_exists(name) or root.dir_exists(name) or root.is_link(name):
			return false
	return true


func open_aircraft() -> bool:
	var craft = hangar.active()
	spec = Match.spec(craft)
	spec.motor_limit = craft.motor_limit
	applied = craft.motor_limit
	core.configure(spec)
	var fc = core.controller("open", hangar.directory(), int(spec.hd))
	if not expect(fc.ok and fc.active and fc.get("modes_available", false) \
			and fc.port == 0 and fc.clients == 0, "isolated virtual controller"):
		return false
	craft.firmware_seen = true
	return true


func close_aircraft():
	var fc = core.firmware_state()
	expect(fc.port == 0 and fc.clients == 0, "controller stayed offline")
	var closed = core.controller("close", "", 0)
	expect(closed.ok and not closed.active, "closed firmware")
	expect(not core.select_mode(1) and not core.select_mode(2), "no mode without firmware")


func restore_aircraft(index: int, cap: int, mapping: Dictionary) -> bool:
	hangar.index = index
	var id = hangar.active().id
	if not expect(hangar.store(), "select and persist aircraft"):
		return false
	hangar = Hangar.new()
	if not expect(hangar.restore() and hangar.valid_primary, "read saved hangar"):
		return false
	var a = hangar.active()
	if not expect(a.id == id and a.controller == "firmware" and a.motor_limit == cap \
			and a.mode_ranges == mapping, "per-aircraft cap and bindings after reload"):
		return false
	return open_aircraft()


func make_copies() -> bool:
	for pair in [[75, MID_ANGLE], [50, HIGH_ANGLE]]:
		if not expect(hangar.duplicate_active(), "independent EEPROM copy"):
			return false
		hangar.active().motor_limit = pair[0]
		hangar.active().mode_ranges = pair[1].duplicate()
		if not expect(hangar.store(), "persist settings on copy"):
			return false
	var rows = JSON.parse_string(FileAccess.get_file_as_string(Hangar.FILE)).airframes
	expect(rows.size() == 3 and not rows[0].has("motor_limit") and not rows[0].has("mode_ranges"),
		"stock aircraft omits optional fields")
	expect(rows[1].motor_limit == 75 and rows[2].motor_limit == 50, "non-default caps written")
	if not expect(hangar.begin_copy(true), "start a clean controller copy"):
		return false
	expect(hangar.active().motor_limit == 100 and hangar.active().mode_ranges == NONE,
		"clean copy restores uncapped Acro")
	hangar.abort_copy()
	return expect(hangar.airframes.size() == 3 and hangar.active().motor_limit == 50,
		"cancel preserves original cap")


func reset(mode := -1):
	resets += 1
	core.reset(Vector3(0, 0.072 + maxf(0, spec.cg.y), 0), 0.0)
	var t = core.telemetry()
	expect(t.tick == 0 and t.firmware and not t.armed and t.modes == 0, "disarmed boot")
	expect(t.drive == LOW and t.motor == LOW and t.rpm == LOW and t.q == Quaternion.IDENTITY,
		"reset motor and pose history")
	if mode >= 0:
		expect(core.select_mode(mode), "select mode while disarmed")


# Mirror Main.flight's keyboard interlock and neutral disarmed input. A malformed sample
# may only reach sample(), never a motor, a radio polling call or a hardware endpoint.
func step(sticks: Vector4, edge := false, sample_dt := DT) -> Dictionary:
	sample = core.sample(sample_dt, false, sticks, edge)
	core.tick(DT, sample.sticks if sample.armed else LOW, sample.armed, false)
	var t: Dictionary = core.telemetry()
	ticks += 1
	expect(t.firmware and t.drops == 0 and t.modes in [0, 1, 2], "firmware sample and mode bits")
	expect(t.q.is_normalized() and t.target.is_finite() and t.rates.is_finite()
		and t.p.is_finite() and t.v.is_finite() and t.rpm.is_finite(), "finite flight state")
	expect(is_equal_approx(t.motor_limit, applied) and t.drive == t.drive.clampf(0, applied * 0.01),
		"post-mix limit on every rotor")
	if t.soc > 0:
		expect(t.drive == t.motor and (not t.armed or sample.armed) and (t.armed or t.drive == LOW),
			"physical motor input and arm gate")
	return t


func hold(ms: int, sticks: Vector4, armed := true) -> Dictionary:
	var t: Dictionary
	for i in ms:
		t = step(sticks)
		expect(t.armed == armed, "arm state during hold")
	return t


func launch(mode := -1):
	reset(mode)
	var t = hold(300, LOW, false)
	expect(sample.ready and t.modes == 0 and t.rpm == LOW, "mode request cannot arm aircraft")
	first_drive = LOW
	for i in 100:
		t = step(LOW, i == 0)
		if first_drive == LOW and t.drive != LOW:
			first_drive = t.drive
	expect(t.armed and t.modes == maxi(mode, 0) and first_drive != LOW, "explicit arm and mode")
	expect(t.tick == 400 and t.contacts == 0, "repeatable takeoff start")


func cut():
	var t = step(FULL, true)
	expect(not t.armed and t.motor == LOW and t.rpm.length() > 0.0, "cut power before rotors coast")
	var rpm = t.rpm.length()
	t = hold(30, LOW, false)
	expect(t.rpm.length() < rpm and t.modes == 0, "clear level flags and coast")


func tilt(t: Dictionary) -> float:
	return rad_to_deg(Vector3.UP.angle_to(t.q * Vector3.UP))


func punch(mode: int) -> Dictionary:
	launch(mode)
	var peak := 0.0
	var t: Dictionary
	for i in 500:
		t = step(FULL)
		expect(t.armed and t.modes == maxi(mode, 0), "power and mode through punch")
		peak = maxf(peak, t.drive[t.drive.max_axis_index()])
	expect(peak >= 0.95 * applied * 0.01 and t.p.y > 0.5 and t.v.y > 1, "cap exercised in flight")
	expect(t.tick == 900 and t.contacts == 0 and t.soc < 1, "punch timing and battery")
	var result = {"drive": peak, "idle": first_drive, "v": t.v, "p": t.p, "q": t.q,
			"rpm": t.rpm, "volts": t.volts, "motor": t.motor}
	cut()
	return result


func check_punches(stock: Dictionary, rows: Dictionary):
	for mode in 3:
		var low = rows[50][mode]
		var mid = rows[75][mode]
		var full = rows[100][mode]
		# The first nonzero drive precedes any flight response. Simple clipping
		# would pass the peak test above but leave all four idle channels unchanged.
		for cap in [50, 75]:
			expect(rows[cap][mode].idle.is_equal_approx(full.idle * (cap / 100.0)),
				"scale every rotor before feedback can change the idle mix")
		for key in ["v", "p"]:
			expect(low[key].y < mid[key].y and mid[key].y < full[key].y, "climb increases with limit")
		expect(low.rpm.length() < mid.rpm.length() and mid.rpm.length() < full.rpm.length(),
			"rotation increases with limit")
		expect(low.volts > mid.volts and mid.volts > full.volts, "sag is load dependent")
		for cap in [50, 75, 100]:
			var row = rows[cap][mode]
			print("PUNCH ", LABELS[mode], " cap=", cap, " peak=", row.drive,
				" y=%.4f vy=%.4f V=%.4f" % [row.p.y, row.v.y, row.volts])
	expect(stock == rows[100][0] and stock == punch(-1), "original Acro flight after switching copies")


# Change the selector without changing the stick packet. The firmware reports the
# mode on an RX update. Do not confuse the immediate request with the returned bits.
func switch_mode(request: int, want: int, sticks: Vector4):
	var old = core.telemetry().modes
	var valid := request >= -1 and request <= 2
	expect(core.select_mode(request) == valid, "selector range")
	var first := 0
	for i in 24:
		var t = step(sticks)
		expect(t.armed and t.drive != LOW, "mode switch preserves arm")
		if t.modes == want and first == 0:
			first = i + 1
		expect(t.modes == (old if not first else want), "no spurious or bouncing level bit")
	expect(first > 0 and first <= 20 and core.firmware_state().modes == want, "firmware mode response")
	if old != want:
		max_switch_ms = maxi(max_switch_ms, first)


func check_switches(mapping: Dictionary):
	launch(0)
	hold(400, FULL)
	# Check both assignments on true interval boundaries, then release the selector.
	for position in [1300, 1699, 1700, 2100, 2101, 1500, 1299, 2000, 1000]:
		var slot := 1500 if position >= 1300 and position < 1700 else (
			2000 if position >= 1700 and position <= 2100 else 0)
		var want := 1 if mapping.angle == slot else (2 if mapping.horizon == slot else 0)
		var actual := LABELS.find(Modes.mode(hangar.active().mode_ranges, position))
		switch_mode(actual, want, CRUISE)
	for selector in [-1, -2, 3, 4294967297]:
		switch_mode(1, 1, CRUISE)
		switch_mode(selector, 0, CRUISE)
	switch_mode(2, 2, CRUISE)
	cut()


# Compare the same moderate roll in all modes. For the second pass the complete
# trajectory through the last non-zero stick is Acro, then the assist is selected.
func roll(mode: int, change_at_release: bool) -> Dictionary:
	launch(0 if change_at_release else mode)
	hold(500, Vector4(0, 0, 0, 0.55))
	var bank = hold(210, Vector4(0.58, 0, 0, 0.35))
	expect(bank.target.x > 100 and bank.rates.x > 10 and tilt(bank) > 8, "positive roll response")
	if change_at_release:
		expect(core.select_mode(mode), "select while banked")
	var early = hold(170, CRUISE)
	var late = hold(650, CRUISE)
	expect(early.modes == mode and late.modes == mode, "level mode held in flight")
	expect(early.target.length() < 0.1 and late.target.length() < 0.1, "released stick demand")
	expect(late.tick == 1930 and late.p.y > 1 and late.contacts == 0, "unobstructed bank recovery")
	var result = {"q": bank.q, "bank": tilt(bank), "early": tilt(early), "late": tilt(late),
		"rate": early.rates.x, "target": bank.target.x}
	print("ROLL ", LABELS[mode], " switch=", change_at_release,
		" held=%.3f after_170=%.3f after_820=%.3f rate_170=%.3f target=%.3f" % [
		result.bank, result.early, result.late, result.rate, result.target])
	cut()
	return result


func check_rolls(change_at_release: bool):
	var acro = roll(0, change_at_release)
	var angle = roll(1, change_at_release)
	var horizon = roll(2, change_at_release)
	if change_at_release:
		expect(acro.q == angle.q and acro.q == horizon.q, "same bank before assisted recovery")
	else:
		expect(angle.bank < horizon.bank and horizon.bank < acro.bank, "blend differs from fixed bank")
	expect(acro.late > 0.8 * acro.bank and absf(acro.rate) < 20, "centered Acro holds bank")
	expect(angle.early < horizon.early and horizon.early < acro.early, "ordered recovery at 170 ms")
	for assist in [angle, horizon]:
		expect(assist.rate < -10 and assist.late < 0.4 * assist.bank and assist.late < assist.early,
			"active levelling despite neutral raw rate target")


func check_input_loss():
	# The input interlock rejects a stale frame or malformed axis before it can
	# become a firmware command. A radio packet-loss injection is a different test.
	for fault in ["gap", "nan", "range", "interrupt"]:
		launch(2)
		hold(280, FULL)
		var t: Dictionary
		match fault:
			"gap":
				t = step(FULL, false, 0.251)
			"nan":
				t = step(Vector4(NAN, 0, 0, 1))
			"range":
				t = step(Vector4(0, 0, 0, 1.1))
			"interrupt":
				core.interrupt()
				t = step(FULL)
		expect(not sample.ready and not sample.armed and not t.armed and t.motor == LOW,
			"loss of input must cut the motor on the next physics tick")
		t = hold(32, FULL, false)
		expect(t.drive == LOW and t.modes == 0, "mode released and high throttle cannot rearm")
		expect(not step(FULL, true).armed and not sample.armed, "high throttle blocks arm edge")
		hold(199, LOW, false)
		expect(not sample.ready, "new hold still required")
		step(LOW)
		expect(sample.ready and not sample.armed, "center alone never arms")
		expect(core.select_mode(0), "request Acro while disarmed")
		step(LOW, true)
		# Request and actual firmware arm are separate events.
		expect(sample.armed, "new edge accepted")
		for i in 50:
			t = step(LOW)
		expect(t.armed and t.modes == 0, "explicit low-throttle rearm")
		cut()


func check_bounds():
	# Invalid saved values revert to stock. Direct native configuration instead
	# clamps finite numeric arguments and defaults non-finite ones.
	for raw in [null, true, "75", 49, 101, 73.5, NAN, INF]:
		expect(Hangar.motor_limit(raw) == 100, "malformed saved cap")
	for x in [50, 51, 73, 99, 100]:
		expect(Hangar.motor_limit(float(x)) == x, "JSON number round trip")
	for row in [[49, 50], [50, 50], [75, 75], [100, 100], [101, 100], [NAN, 100], [INF, 100]]:
		var adjusted := spec.duplicate()
		adjusted.motor_limit = row[0]
		core.configure(adjusted)
		applied = row[1]
		reset()
		step(LOW)
	core.configure(spec)
	applied = spec.motor_limit
	reset(1)
	hold(250, LOW, false)
	expect(not step(Vector4(0.056, 0, 0, 0), true).armed and not sample.armed, "roll guard")
	hold(250, LOW, false)
	expect(not step(Vector4(0, 0, 0, 0.051), true).armed and not sample.armed, "throttle guard")
	# Reset must remove the previous assisted request even if no explicit 0 follows.
	launch()
	expect(core.telemetry().modes == 0, "implicit stock mode after reset")
	cut()


func check_live_cap():
	# Direct host stress only. The UI normally edits a disarmed aircraft.
	launch(1)
	hold(230, FULL)
	for cap in [50, 75, 100]:
		var changed := spec.duplicate()
		changed.motor_limit = cap
		core.configure(changed)
		applied = cap
		var t = hold(100, FULL)
		expect(t.modes == 1 and t.drive[t.drive.max_axis_index()] > 0.92 * applied * 0.01,
			"live cap works without changing mode")
	cut()


func check_delay():
	var delayed := spec.duplicate()
	delayed.control_lag = 120
	core.configure(delayed)
	launch(1)
	hold(400, FULL)
	cut()
	hold(210, LOW, false)
	step(LOW, true)
	var maximum := 0.0
	for i in 200:
		var t = step(LOW)
		maximum = maxf(maximum, t.drive[t.drive.max_axis_index()])
	expect(core.telemetry().armed and maximum < 0.35, "old full-throttle packets lost on disarm")
	cut()
	core.configure(spec)


func check_empty():
	# Exhaust an actually configured 10% pack rather than changing the simulation
	# clock or forcing telemetry. The last powered step can spend the last charge.
	var depleted = hangar.active().duplicate(true)
	depleted.match_data = {"charge": 10}
	var low_pack = Match.spec(depleted)
	low_pack.motor_limit = 100
	core.configure(low_pack)
	launch(1)
	var t = core.telemetry()
	expect(t.soc > 0.09 and t.soc <= 0.1, "low-charge fixture")
	for i in 10000:
		t = step(FULL)
		if t.soc == 0:
			break
		expect(t.armed and t.modes == 1, "assisted flight until depletion")
	if not expect(t.soc == 0 and is_equal_approx(t.mah, low_pack.capacity_mah * 0.10), "spent pack"):
		core.configure(spec)
		return
	var empty_tick = t.tick
	var rpm = t.rpm.length()
	# Record the last unexpected sample. A transient zero must not hide a later spike.
	var cutoff := {"motor": 0, "drive": 0, "armed": 0, "sample": 0, "modes": 0}
	for ms in range(1, 501):
		t = step(FULL)
		if sample.armed: cutoff.sample = ms
		if t.armed: cutoff.armed = ms
		if t.motor != LOW: cutoff.motor = ms
		if t.drive != LOW: cutoff.drive = ms
		if t.modes != 0: cutoff.modes = ms
	expect(t.soc == 0 and t.rpm.length() < rpm, "unpowered rotors slow")
	for field in cutoff:
		cutoff[field] += 1
	print("EMPTY tick=", empty_tick, " settled_ms=", cutoff)
	expect(cutoff.armed == 1 and cutoff.motor == 1, "empty pack cannot power the model")
	expect(cutoff.drive == 1, "empty pack stops requesting power")
	expect(cutoff.sample <= 2, "input gate drops by the next sample")
	expect(cutoff.modes <= 20, "firmware releases assist after depletion")
	hold(250, LOW, false)
	t = step(LOW, true)
	expect(not t.armed and not sample.armed, "spent pack cannot rearm")
	expect(not sample.ready and "reset" in sample.status.to_lower(), "empty pack reset cue")

	# One render frame may contain several physics ticks. The last accepted arm
	# packet must stop driving the mixer mid-frame, without waiting for sample().
	launch(1)
	var before = hold(empty_tick - 400 - 4, FULL)
	var held = core.sample(0.040, false, FULL, false)
	expect(before.soc > 0 and held.armed and before.modes == 1, "arm packet before depletion")
	core.tick(0.040, held.sticks, held.armed, false)
	ticks += 40
	t = core.telemetry()
	expect(t.tick == empty_tick + 36 and t.soc == 0 and not t.armed and t.motor == LOW,
		"cross depletion inside a single held frame")
	expect(t.drive == LOW and t.modes == 0, "release the mixer within the frame")
	expect(not step(FULL).armed and not sample.armed, "no stale arm at next frame")
	reset()
	expect(is_equal_approx(core.telemetry().soc, 0.1), "reset restores the chosen initial charge")
	expect(not step(LOW, true).armed and not sample.armed, "fresh arming hold required after reset")
	core.configure(spec)


func run():
	if not open_aircraft():
		return
	# A legacy stock spec omits the cap and leaves AUX2 unassigned.
	var legacy := spec.duplicate()
	legacy.erase("motor_limit")
	core.configure(legacy)
	var stock = punch(-1)
	close_aircraft()
	var image := FileAccess.get_sha256(hangar.directory().path_join("controller.eeprom"))
	if not expect(not image.is_empty(), "seeded controller image"):
		return
	if not expect(hangar.store(), "save original") or not make_copies():
		return
	var rows := {}
	for choice in [[2, 50, HIGH_ANGLE], [1, 75, MID_ANGLE], [0, 100, NONE]]:
		var cap: int = choice[1]
		if not restore_aircraft(choice[0], cap, choice[2]):
			return
		rows[cap] = []
		for mode in 3:
			var row = punch(mode)
			expect(row == punch(mode), "repeat after controller reset")
			rows[cap].append(row)
		if cap != 100:
			check_switches(choice[2])
		else:
			check_punches(stock, rows)
			check_rolls(false)
			check_rolls(true)
			check_input_loss()
			check_bounds()
			check_live_cap()
			check_delay()
			check_empty()
			expect(stock == punch(-1), "fresh stock trajectory after depletion")
		close_aircraft()
		expect(FileAccess.get_sha256(hangar.directory().path_join("controller.eeprom")) == image,
			"flight and host-only cap/switch settings preserve the firmware image")


func _initialize():
	if not isolated():
		printerr("Use a fresh, isolated headless project and KILN_MODES_ROOT.")
		quit(2)
		return
	core = ClassDB.instantiate("KilnCore")
	core.clear_site()
	core.surface(PackedVector3Array([Vector3(-300, 0, -300), Vector3(-300, 0, 300),
		Vector3(300, 0, 300), Vector3(300, 0, -300)]), PackedInt32Array([0, 1, 2, 0, 2, 3]), 6)
	if expect(core.bake() == 2, "isolated flat pad"):
		run()
	if core.firmware_state().active:
		core.controller("close", "", 0)
	core = null
	print("FLIGHT_MODES ", "PASS" if not failures else "FAIL", " checks=", checks,
		" failures=", failures, " resets=", resets, " ticks=", ticks, " max_switch_ms=", max_switch_ms)
	quit(0 if not failures else 1)
