extends SceneTree
## Synthetic Tango II frames through the real UDP listener and native interlock.
## Both nominal and manually confirmed endpoints. No physical input.

const Joystick = preload("res://input/UdpJoystick.gd")
const HIGH := 33151
const CENTER := 16576
const REST_SAMPLE := 2063
const STEP_MS := 20

var rx := Joystick.new()
var tx := PacketPeerUDP.new()
var core := KilnCore.new()
var now := 1000
var checks := 0
var failures := 0


func expect(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("TANGO_INTERLOCK_FAIL ", rx.mode, " ", label)


func frame(throttle: int, arm: int, flight_mode: int) -> PackedByteArray:
	var packet := PackedByteArray([1, 16])
	packet.resize(34)
	for i in 16:
		packet.encode_u16(2 + i * 2, CENTER)
	packet.encode_u16(6, throttle)
	packet.encode_u16(10, arm)
	packet.encode_u16(12, flight_mode)
	return packet


func sample_input(edge: bool = false) -> Dictionary:
	var prior := rx.loss_count
	var active := rx.poll(now) and prior == rx.loss_count and not rx.calibrating()
	return core.sample_udp(STEP_MS * .001, rx.sticks, edge, rx.has_aux_arm(),
			rx.arm_switch_on, rx.arm_switch_safe, rx.last_packet_ms if active else -1)


func send(throttle: int, arm: int, flight_mode: int = 0, edge: bool = false) -> Dictionary:
	now += STEP_MS
	var total := rx.packet_count
	expect(tx.put_packet(frame(throttle, arm, flight_mode)) == OK, "send frame")
	var deadline := Time.get_ticks_msec() + 200
	while rx._peer.get_available_packet_count() == 0 and Time.get_ticks_msec() < deadline:
		OS.delay_msec(1)
	var prior := rx.loss_count
	var state := sample_input(edge)
	var valid := not rx.calibrating() and prior == rx.loss_count
	expect(state.ok == valid and rx.packet_count == total + 1, "fresh frame")
	return state


func hold(throttle: int, arm: int) -> Dictionary:
	var state: Dictionary
	for i in 12:
		state = send(throttle, arm)
		expect(not state.armed, "no arm during hold")
	return state


func exercise() -> void:
	expect(not hold(0, HIGH).ready, "held high at startup")
	expect(rx.detected_protocol == "tbs" and rx.channel_count == 16, "16 Tango channels")
	expect(rx.has_aux_arm() and rx.arm_switch_on and not rx.arm_switch_safe, "CH5 high")
	expect(not hold(REST_SAMPLE, 0).ready, "resting sample blocks readiness")
	expect(absf(rx.sticks.w - 2063.0 / 33151.0) < .000001, "CH3 sample about 6.22 percent")
	expect(not send(REST_SAMPLE, HIGH).armed, "raised throttle switch rejected")
	expect(not hold(0, HIGH).ready, "lowering with switch held cannot arm")
	expect(hold(1657, 0).ready, "last raw word below 5 percent")
	expect(not send(1658, HIGH).armed, "first raw word above 5 percent vetoes ready edge")
	expect(hold(0, 0).ready and rx.sticks.w == 0.0, "idle and safe hold")
	expect(rx.arm_switch_safe and rx.aux_mode_us() == 1000, "CH5 safe and CH6 low")
	expect(not send(0, 0, CENTER, true).armed, "key cannot bypass assigned arm switch")
	expect(rx.aux_mode_us() == 1500, "CH6 middle")
	expect(hold(0, 0).ready and send(0, HIGH, HIGH).armed, "fresh CH5 off to on")
	expect(rx.aux_mode_us() == 2000, "CH6 high")
	expect(send(HIGH, HIGH).armed and rx.sticks.w == 1.0, "full throttle after arming")

	now += rx.failsafe_ms + 1
	var lost := sample_input()
	expect(rx.failsafe and not lost.ok and not lost.armed and not lost.ready, "silence disarms")
	expect(not hold(0, HIGH).ready, "reconnecting held high cannot rearm")
	expect(not send(0, 0).ready and not send(0, HIGH).armed, "short off pulse insufficient")
	expect(hold(0, 0).ready and send(0, HIGH).armed, "fresh hold and edge recover")
	expect(not send(0, 0).armed, "switch off disarms")

	expect(rx.set_bindings(0, 6), "keyboard arm selected")
	expect(not hold(REST_SAMPLE, HIGH).ready, "key gate also blocked at sample")
	expect(not send(REST_SAMPLE, HIGH, 0, true).armed, "raised throttle key rejected")
	expect(hold(0, HIGH).ready and not rx.has_aux_arm(), "key gate ready without AUX arm")
	expect(send(0, HIGH, 0, true).armed, "fresh key arms")
	expect(not send(0, HIGH, 0, true).armed, "second key disarms")


func stable(raw: int, arm: int = 0) -> void:
	for i in 20:
		var state := send(raw, arm)
		expect(not state.armed and (not rx.calibrating() or not state.ready), "capture disarmed")


func calibrate() -> void:
	stable(REST_SAMPLE)
	expect(rx.capture_tango("low", now), "capture low")
	core.interrupt()
	stable(31087)
	expect(rx.capture_tango("high", now), "capture high")
	stable(REST_SAMPLE)
	expect(rx.capture_tango("confirm", now), "repeat low")
	core.interrupt()
	expect(rx.tango_range == Vector2i(2063,31087) and rx.sticks.w == 0., "range applied")


func calibrated_checks() -> void:
	core.interrupt()
	expect(rx.set_bindings(5, 6), "restore AUX")
	stable(REST_SAMPLE, HIGH)
	expect(not rx.capture_tango("low", now), "Arm switch must be safe")
	stable(CENTER)
	expect(not rx.capture_tango("low", now), "middle is not low")
	stable(REST_SAMPLE)
	expect(not rx.capture_tango("low", now + 81), "stale")
	send(2600, 0)
	expect(not rx.capture_tango("low", now), "moving")
	stable(REST_SAMPLE)
	expect(rx.capture_tango("low", now) and not rx.capture_tango("low", now), "no double capture")
	core.interrupt()
	stable(CENTER)
	expect(not rx.capture_tango("high", now), "reject partial travel")
	stable(31087)
	expect(rx.capture_tango("high", now), "high after partial")
	stable(1100)
	expect(not rx.capture_tango("confirm", now), "reject inconsistent low")
	expect(rx.capture_tango("cancel", now) and rx.tango_range == Vector2i.ZERO, "cancel")
	calibrate()
	expect(not hold(REST_SAMPLE, HIGH).ready, "held high after calibration")
	expect(hold(REST_SAMPLE, 0).ready, "calibrated low ready")
	expect(not send(3515, HIGH).armed, "above 5 percent still rejected")
	expect(hold(3514, 0).ready and send(3514, HIGH).armed, "below 5 percent can arm")
	expect(send(31087, HIGH, HIGH).armed and rx.sticks.w == 1. and rx.aux_mode_us() == 2000, "full and CH6")
	expect(send(HIGH, HIGH).armed and rx.sticks.w == 1., "clamp high")
	expect(not send(0, 0).armed and rx.sticks.w == 0., "clamp low")
	send(16575, 0)
	expect(absf(rx.sticks.w - .5) < .00001, "linear midpoint")
	expect(rx.capture_tango("clear", now) and rx.tango_range == Vector2i.ZERO, "clear")
	expect(not hold(REST_SAMPLE, 0).ready, "cleared default")
	calibrate()
	expect(hold(REST_SAMPLE, 0).ready and send(REST_SAMPLE, HIGH).armed, "arm before loss")
	now += rx.failsafe_ms + 1
	expect(not sample_input().armed and rx.tango_range == Vector2i.ZERO, "loss deactivates range and disarms")
	expect(not hold(REST_SAMPLE, HIGH).ready and not send(REST_SAMPLE, HIGH).armed, "held high reconnect")
	expect(rx.tango_range == Vector2i(2063,31087) and rx.sticks.w == 0., "same Tango gets confirmed range")
	expect(not send(REST_SAMPLE, 0).ready and not send(REST_SAMPLE, HIGH).armed, "no early rearm")
	expect(hold(REST_SAMPLE, 0).ready and send(REST_SAMPLE, HIGH).armed, "rearm without recapture")
	expect(not send(REST_SAMPLE, 0).armed, "disarm after reconnect")
	now += Joystick.RANGE_GRACE_MS + 1
	expect(not sample_input().ok and not hold(REST_SAMPLE,0).ready and rx.tango_range.y==0,"long outage forgets endpoints")
	calibrate()
	var losses := rx.loss_count
	rx._ingest(Joystick.parse_packet(frame(REST_SAMPLE, 0, 0), rx.mode), "127.0.0.2", now)
	expect(rx.loss_count > losses and rx.tango_range == Vector2i.ZERO and rx.sticks.w > .06, "source change")
	now += rx.failsafe_ms + 1
	expect(not sample_input().ok,"sender expires before reselect")
	calibrate()
	now += rx.failsafe_ms + 1
	expect(not sample_input().ok,"interruption before new sender")
	rx._ingest(Joystick.parse_packet(frame(REST_SAMPLE, 0, 0), rx.mode), "127.0.0.2", now+5)
	expect(rx.tango_range.y==0 and rx.sticks.w>.06,"new sender never gets cached endpoints")
	now += rx.failsafe_ms + 10
	expect(not sample_input().ok,"new sender expires")
	calibrate()
	losses = rx.loss_count
	var crsf := Joystick.encode_crsf_rc_frame([0.,0.,-1.,0.,-1.,-1.,0.,0.])
	rx._ingest(Joystick.parse_packet(crsf, rx.mode), "127.0.0.1", now)
	expect(rx.loss_count > losses and rx.tango_raw < 0 and rx.tango_range == Vector2i.ZERO, "same protocol format change")


func _init() -> void:
	rx.auto_activate = false
	for mode in ["auto", "tbs"]:
		core.interrupt()
		if not rx.start_test_listener(mode) or tx.set_dest_address("127.0.0.1", rx.bound_port) != OK:
			expect(false, "loopback setup " + mode)
			break
		if rx.set_bindings(Joystick.AUTO_AUX, Joystick.AUTO_AUX):
			exercise()
			calibrated_checks()
		else:
			expect(false, "automatic bindings")
		tx.close()
		rx.stop()
	print("TANGO_INTERLOCK %d/%d %s" % [checks - failures, checks, "PASS" if not failures else "FAIL"])
	quit(1 if failures else 0)
