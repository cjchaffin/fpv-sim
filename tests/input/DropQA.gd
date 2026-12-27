extends SceneTree
## Headless synthetic 93 Hz receiver QA. Packets traverse real ephemeral UDP
## sockets. Virtual timestamps control gaps without scheduler or GPU dependence.

const Radio = preload("res://input/UdpJoystick.gd")
const LOCAL := "127.0.0.1"
const STEP_HZ := 93

# Release a real loopback packet immediately after observing an empty queue.
# This forces the boundary interleaving without relying on thread timing.
class Arrival extends Radio:
	var after_empty: Callable

	func _queue_depth() -> int:
		var depth := super._queue_depth()
		if depth == 0 and after_empty.is_valid():
			var callback := after_empty
			after_empty = Callable()
			callback.call()
		return depth

var failed := 0
var rx := Radio.new()
var tx := PacketPeerUDP.new()
var alternate := PacketPeerUDP.new()
var now := 1000


func check(condition: bool, label: String) -> void:
	if not condition:
		failed += 1
		printerr("DROP_QA_FAIL ", label)


func packet(bad := false) -> PackedByteArray:
	var p := PackedByteArray([1, 16])
	p.resize(34)
	for i in 16:
		p.encode_u16(2 + 2 * i, 16576)
	p.encode_u16(6, 0)
	p.encode_u16(10, 0)
	p.encode_u16(32, 0xf26a if bad else 16576)
	return p


func send(peer: PacketPeerUDP, bad := false) -> void:
	check(peer.put_packet(packet(bad)) == OK, "send")


func wait_queue(count: int) -> void:
	var deadline := Time.get_ticks_msec() + 300
	while rx._peer.get_available_packet_count() < count and Time.get_ticks_msec() < deadline:
		OS.delay_msec(1)
	check(rx._peer.get_available_packet_count() == count, "queued %d" % count)


func poll_gate() -> bool:
	var prior := rx.loss_count
	return rx.poll(now) and prior == rx.loss_count


func run_case(label: String, frames: int, accepted: int, dropped: int, losses: int, active: bool) -> void:
	var mode := rx.mode
	rx = Radio.new()
	rx.auto_activate = false
	if not rx.start_test_listener(mode):
		check(false, "listen")
		return
	for peer in [tx, alternate]:
		check(peer.set_dest_address(LOCAL, rx.bound_port) == OK, "destination")
	now = 1000
	send(tx)
	wait_queue(1)
	check(poll_gate() and rx.source_ip == LOCAL, "initial Tango packet")
	var gate := true
	for i in range(1, frames + 1):
		now = 1000 + roundi(1000.0 * i / STEP_HZ)
		match label:
			"stall":
				send(tx)
				if i < frames:
					continue
				wait_queue(frames)
			"silence":
				pass
			"bad":
				send(tx, true)
				wait_queue(1)
			"sparse_bad":
				send(tx, i == 5)
				wait_queue(1)
			"gap_then_fresh":
				if i == frames:
					send(tx)
					wait_queue(1)
			"source_change":
				send(alternate)
				wait_queue(1)
			"expired_change":
				if i == frames:
					send(alternate)
					wait_queue(1)
			"source_back":
				send(alternate)
				send(tx)
				wait_queue(2)
			"port_change":
				var other := PacketPeerUDP.new()
				check(other.bind(0, LOCAL) == OK and other.get_local_port() != tx.get_local_port(), "new source port")
				check(other.set_dest_address(LOCAL, rx.bound_port) == OK, "same IP")
				send(other)
				wait_queue(1)
				other.close()
		gate = poll_gate()
	print(rx.mode, " ", label, " dt=", now - 1000, " accepted=", rx.packet_count - 1,
		" dropped=", rx.dropped_packets, " losses=", rx.loss_count, " active=", rx.is_active(),
		" failsafe=", rx.failsafe, " gate=", gate, " rate=", rx.packet_rate_hz, " ip=", rx.source_ip)
	check(rx.packet_count - 1 == accepted and rx.dropped_packets == dropped and rx.loss_count == losses, label + " counts")
	check(rx.is_active() == active and rx.failsafe != active, label + " status")
	check(gate == (losses == 0), label + " gate")
	if label.begins_with("source"):
		check(rx.source_ip == LOCAL and rx.other_packets == 1,"foreign packets isolated")
	if label == "expired_change":
		check(rx.source_ip == "127.0.0.2" and rx.last_loss.contains("258 ms"), "reselect after timeout")
	if label == "bad":
		check(rx.invalid_packets == 24 and rx.last_loss.contains("CH16"), "bad word evidence")
	if label == "stall" and frames == 24:
		check(rx.stale_packets == 24 and rx.last_loss.contains("polling"),"app gap evidence")
	if label == "silence" and frames == 24:
		check(rx.last_loss.contains("No stick packets"),"silence evidence")
	var reason := rx.last_loss
	now += 11
	send(tx)
	wait_queue(1)
	var recovery_gate := poll_gate()
	var new_loss := label == "silence" and frames == 23
	check(recovery_gate != new_loss and rx.is_active(), label + " recovery")
	if not new_loss: check(rx.last_loss == reason,"reason retained")
	rx.stop()


func send_late() -> void:
	send(tx)
	wait_queue(1)


func queue_boundary(mode: String) -> void:
	var listener := Arrival.new()
	rx = listener
	rx.auto_activate = false
	check(rx.start_test_listener(mode), "boundary listener")
	check(tx.set_dest_address(LOCAL, rx.bound_port) == OK,"boundary sender")
	now = 1000
	send_late()
	check(poll_gate(), "initial frame")
	for count in [0, 1, Radio.MAX_DRAIN_PER_POLL]:
		for i in count: send(tx)
		wait_queue(count)
		var total := rx.packet_count
		var stamp := rx.last_packet_ms
		listener.after_empty = send_late
		now += 10
		check(poll_gate() and rx.loss_count == 0 and rx.last_loss.is_empty(), "late arrival after %d" % count)
		check(rx.packet_count == total + count and rx.last_packet_ms == (stamp if count == 0 else now), "no early consumption")
		now += 5
		check(poll_gate() and rx.packet_count == total + count + 1 and rx.dropped_packets == 0, "next poll accepts late packet")
	for i in Radio.MAX_DRAIN_PER_POLL + 1: send(tx)
	wait_queue(Radio.MAX_DRAIN_PER_POLL + 1)
	now += 11
	check(not poll_gate() and rx.failsafe and rx.loss_count == 1 and rx.last_loss.contains("Backlog"), "real backlog freezes")
	now += 11
	check(not poll_gate() and rx.stale_packets == 1, "discard stale remainder")
	now += 11
	send_late()
	check(poll_gate() and rx.loss_count == 1, "fresh packet after real backlog")
	rx.stop()


func _init() -> void:
	if tx.bind(0, LOCAL) != OK or alternate.bind(0, "127.0.0.2") != OK:
		printerr("Cannot bind loopback peers")
		quit(1)
		return
	for mode in ["auto", "tbs"]:
		queue_boundary(mode)
		rx.mode = mode
		run_case("silence", 23, 0, 0, 0, true)
		run_case("silence", 24, 0, 0, 1, false)
		run_case("stall", 23, 23, 0, 0, true)
		run_case("stall", 24, 0, 24, 1, false)
		run_case("bad", 24, 0, 24, 1, false)
		run_case("sparse_bad", 24, 23, 1, 0, true)
		run_case("gap_then_fresh", 24, 1, 0, 1, true)
		run_case("source_change", 1, 0, 1, 0, true)
		run_case("source_back", 1, 1, 1, 0, true)
		run_case("expired_change", 24, 1, 0, 1, true)
		run_case("port_change", 1, 1, 0, 0, true)
	tx.close()
	alternate.close()
	print("DROP_QA ", "PASS" if failed == 0 else "FAIL")
	quit(1 if failed else 0)
