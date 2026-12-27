extends SceneTree
## Run headless with the native extension. Keep Main outside the scene tree:
## its flight input path runs without opening a profile, listener or USB device.
class Host extends "res://Main.gd":
	var pauses := 0
	var modes: Array = []

	func pause_flight(_message=""):
		pauses += 1
		interrupt_input()

	func set_aux(position:int):
		aux_position = position
		modes.append(position)

class Fixture extends "res://input/UdpJoystick.gd":
	var frames: Array = []
	var now := 0

	func send(values: Array) -> void:
		frames.append(PackedFloat32Array(values))

	func configure(_mode: String, _port: int, _host: String = "*") -> bool:
		return true

	func is_active() -> bool:
		return connected and not failsafe

	func poll(_now_ms: int = -1) -> bool:
		for values in frames:
			_ingest({"channels": values, "count": values.size(), "protocol": "elrs"}, "127.0.0.1", now)
		frames.clear()
		return is_active()

const LOW := [0, 0, -1, 0]
const OFF := [0, 0, -1, 0, -1]
const MID := [0, 0, -1, 0, 0]
const ON := [0, 0, -1, 0, 1]
var sim
var rx := Fixture.new()
var checks := 0
var failures := 0

func expect(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("UDP_FLIGHT_FAIL ", label)

func frame(values: Array, edge := false) -> Dictionary:
	rx.now += 20
	if not values.is_empty():
		rx.send(values)
	sim.sampled = sim.sample_udp(.02, edge)
	return sim.sampled

func hold(values: Array) -> Dictionary:
	var result: Dictionary
	for i in 12:
		result = frame(values)
	return result

func check_transitions() -> void:
	sim.interrupt_input()
	sim.auto_mode = true
	sim.pending_hold = true
	sim.state = {"armed":false}
	sim.fc = {"active":true, "modes_available":true}
	sim.aircraft = {"mode_ranges":{"angle":1500,"horizon":2000}}
	sim.out_dir = ""
	rx.send(LOW)
	sim.refresh_radio()
	expect(sim.radio_active and not sim.rx.connected, "refresh retains UDP with no USB profile")
	expect(sim.flight_input_ready(), "UDP startup preflight")
	for i in 4:
		rx.now += 20
		rx.send([0, 0, -1, 0, -1, 0])
		sim.flight(.02)
	expect(sim.modes == [1500], "one mode message for a held switch")
	rx.now += 20
	rx.send([0, 0, -1, 0, -1, 1])
	sim.flight(.02)
	expect(sim.modes == [1500, 2000], "second mode on switch change")
	# Retry restored the previous AUX position while the live switch stayed high.
	sim.aux_position = 1500
	for i in 2:
		rx.now += 20
		rx.send([0, 0, -1, 0, -1, 1])
		sim.flight(.02)
	expect(sim.aux_position == 2000 and sim.modes == [1500, 2000, 2000], "live mode wins once after retry")
	rx.now += 20
	rx.send(OFF)
	sim.flight(.02)
	expect(sim.pauses == 1 and not sim.sampled.armed, "losing assigned mode pauses flight")
	expect(not sim.flight_input_ready(), "resume blocked until mode channel returns")
	rx.send([0, 0, -1, 0, 1, -1])
	expect(sim.flight_input_ready(), "full receiver restores input")
	expect(not frame([0, 0, -1, 0, 1, -1]).armed, "held high after resume remains disarmed")
	rx.stop()
	sim.interrupt_input()

func check_packet_gap() -> void:
	expect(hold(OFF).ready and frame(ON).armed, "armed before packet gap")
	var pauses: int = sim.pauses
	# A packet arrives after the gate's 250 ms limit, before the next poll.
	rx.now += 300
	rx.send(ON)
	sim.flight(.02)
	expect(sim.pauses == pauses + 1 and not sim.sampled.ok and not sim.sampled.armed, "300 ms gap freezes flight")
	expect(not hold(ON).armed, "high switch cannot rearm after gap")
	expect(hold(OFF).ready and frame(ON).armed, "fresh off hold recovers after gap")
	rx.stop()
	sim.interrupt_input()

func check_keyboard_edges() -> void:
	for i in 9:
		frame(LOW)
	expect(not sim.sampled.ready and not frame([], true).armed, "early F before centering completes")
	for i in 4:
		expect(not frame(LOW).armed, "early F cannot arm later")
	expect(hold(LOW).ready, "ready for delayed F")
	expect(not frame([], true).armed and not frame([]).armed, "wait for a new stick packet")
	expect(frame(LOW).armed, "fresh centered packet consumes delayed F")
	expect(not frame([], true).armed, "F disarms immediately without a fresh packet")
	expect(hold(LOW).ready, "ready before two F presses")
	frame([], true)
	expect(not frame([], true).armed and not frame(LOW).armed, "second F cancels pending arm")
	expect(hold(LOW).ready, "ready before fresh cancellation")
	frame([], true)
	expect(not frame(LOW, true).armed and not frame(LOW).armed, "second F on fresh packet also cancels")
	expect(hold(LOW).ready, "ready before interruption")
	frame([], true)
	sim.interrupt_input()
	expect(not frame(LOW).armed and not hold(LOW).armed, "interruption drops pending F")
	expect(hold(LOW).ready, "ready before throttle change")
	frame([], true)
	expect(not frame([0, 0, 0, 0]).armed and not hold(LOW).armed, "fresh high throttle vetoes delayed F")
	rx.stop()
	sim.interrupt_input()

func _initialize() -> void:
	sim = Host.new()
	sim.pilot = {"input":"udp"}
	sim.udp = rx
	sim.core.reset(Vector3.UP, 0.)
	check_transitions()
	check_packet_gap()
	check_keyboard_edges()
	expect(hold(LOW).ready, "four channel center hold")
	expect(frame(LOW, true).armed, "four channels allow F")
	expect(not frame(ON).armed, "a newly present arm switch interrupts keyboard flight")
	expect(not hold(ON).ready, "held high at startup blocks readiness")
	expect(not hold(MID).ready, "middle never counts as safe off")
	expect(not frame(ON).armed, "middle to high cannot arm")
	expect(hold(OFF).ready, "fresh off hold")
	expect(not frame(OFF, true).armed, "F cannot arm with bound switch")
	expect(hold(OFF).ready and not frame(ON, true).armed, "F vetoes simultaneous switch rise")
	expect(hold(OFF).ready and frame(ON).armed, "fresh switch rise arms")
	expect(not frame(ON, true).armed and not hold(ON).ready, "F disarms even when held high")
	expect(hold(OFF).ready and frame(ON).armed, "switch returns off before rearm")
	expect(not frame(MID).armed and not frame(ON).armed, "middle disarms and locks out")
	expect(hold(OFF).ready and frame(ON).armed, "armed before channel loss")
	var lost := frame(LOW, true)
	expect(not lost.ok and not lost.armed and not sim.radio_active, "missing switch never falls back to F")
	expect(not hold(ON).armed, "restored high cannot arm")
	expect(hold(OFF).ready and frame(ON).armed, "fresh low then high recovers")
	rx.send(LOW)
	var burst := frame(ON)
	expect(not burst.ok and not burst.armed, "short frame inside a burst interrupts the gate")
	expect(not hold(ON).armed, "recovered burst still needs off")
	expect(hold(OFF).ready and frame(ON).armed, "rearmed before timeout")
	rx.connected = false
	rx.failsafe = true
	expect(not frame([]).ok and not hold(ON).armed, "timeout and high reconnect disarm")
	frame(OFF)
	for i in 16:
		expect(not frame([]).ready, "rendering a repeated packet cannot satisfy hold")
	expect(hold(OFF).ready and frame(ON).armed, "fresh packets restore readiness")
	sim.interrupt_input()
	expect(not hold(ON).armed, "pause interrupt requires fresh off")
	expect(hold(OFF).ready and frame(ON).armed, "fresh edge after pause")
	sim.core.reset(Vector3.UP, 0.)
	expect(not hold(ON).armed, "reset with switch high")
	expect(not hold([0, 0, 0, 0, -1]).ready, "throttle above minimum blocks arming")
	expect(not hold([1, 0, -1, 0, -1]).ready, "off-center roll blocks arming")
	expect(hold(OFF).ready, "centered after invalid inputs")
	expect(not frame([], true).armed, "F cannot use a stale packet")
	expect(rx.set_bindings(-7, 8), "reversed CH7 and CH8 mode")
	var reverse_off := [0, 0, -1, 0, 1, 0, 1, 0]
	var reverse_on := [0, 0, -1, 0, -1, 0, -1, 0]
	expect(hold(reverse_off).ready and frame(reverse_on).armed, "reversed ARM ignores CH5")
	expect(not frame(ON).ok, "assigned channels required")
	expect(rx.set_bindings(0, 0), "explicit keys")
	expect(hold(ON).ready and frame(ON, true).armed, "explicit keyboard ignores CH5")
	expect(not sim.core.sample(.02, false, Vector4.ZERO, true).armed, "keyboard API can disarm")
	sim.free()
	print("UDP_FLIGHT ", "PASS " if failures == 0 else "FAIL ", checks)
	quit(0 if failures == 0 else 1)
