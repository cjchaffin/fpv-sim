extends SceneTree
## Headless verification suite for Kiln FPV 1.5e:
## Wireless Wi-Fi UDP Joystick Input (ELRS 3.4+ & TBS Tango 2 / Crossfire / Tracer).
## Uses real PacketPeerUDP localhost (127.0.0.1) loopback packets.

const UdpJoystick = preload("res://input/UdpJoystick.gd")
const Profiles = preload("res://Profiles.gd")

var checks: int = 0
var failures: int = 0


func expect(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		print("UDP_INPUT_FAIL ", label)


func near(a: float, b: float, eps: float = 0.005) -> bool:
	return absf(a - b) <= eps


func _send_and_poll(sender: PacketPeerUDP, receiver: UdpJoystick, packet: PackedByteArray, now_ms: int) -> bool:
	var err: int = sender.put_packet(packet)
	expect(err == OK, "UDP send put_packet OK")
	# Yield briefly for OS loopback socket delivery
	var deadline: int = Time.get_ticks_msec() + 100
	while receiver._peer.get_available_packet_count() == 0 and Time.get_ticks_msec() < deadline:
		OS.delay_msec(1)
	return receiver.poll(now_ms)


func _init() -> void:
	_test_static_helpers()
	_test_tango_wifi()
	_test_tango_discovery_during_flight()
	_test_elrs_loopback()
	_test_tbs_crsf_loopback()
	_test_auto_detect_and_isolation()
	_test_malformed_packets()
	_test_rate_and_failsafe()
	_test_profiles_roundtrip()
	_test_aux_mapping()
	_test_beacon_parsing()
	_test_beacon_mode_filtering_loopback()
	_test_activation_handshake_loopback()
	print("UDP_INPUT_CHECK %d/%d %s" % [checks - failures, checks, "PASS" if failures == 0 else "FAIL"])
	quit(0 if failures == 0 else 1)


func _test_static_helpers() -> void:
	expect(UdpJoystick.normalize_mode("ELRS") == "elrs", "normalize_mode lowercases ELRS")
	expect(UdpJoystick.normalize_mode("tbs") == "tbs", "normalize_mode accepts tbs")
	expect(UdpJoystick.normalize_mode("auto") == "auto", "normalize_mode accepts auto")
	expect(UdpJoystick.normalize_mode("bogus") == "off", "normalize_mode rejects invalid")
	expect(UdpJoystick.normalize_mode(null) == "off", "normalize_mode rejects null")

	expect(UdpJoystick.normalize_port(11000) == 11000, "normalize_port accepts 11000")
	expect(UdpJoystick.normalize_port(14550) == 14550, "normalize_port accepts 14550")
	expect(UdpJoystick.normalize_port(20000) == 20000, "normalize_port accepts 20000")
	expect(UdpJoystick.normalize_port(80) == 11000, "normalize_port rejects privileged port")
	expect(UdpJoystick.normalize_port(99999) == 11000, "normalize_port rejects > 65535")

	expect(UdpJoystick.cycle_mode("off", 1) == "auto", "cycle_mode off -> auto")
	expect(UdpJoystick.cycle_mode("auto", 1) == "elrs", "cycle_mode auto -> elrs")
	expect(UdpJoystick.cycle_mode("elrs", 1) == "tbs", "cycle_mode elrs -> tbs")
	expect(UdpJoystick.cycle_mode("tbs", 1) == "off", "cycle_mode wraps tbs -> off")
	expect(UdpJoystick.cycle_port(11000, 1) == 14550, "cycle_port 11000 -> 14550")
	expect(UdpJoystick.cycle_port(14550, 1) == 20000, "cycle_port 14550 -> 20000")
	expect(UdpJoystick.cycle_port(20000, 1) == 11000, "cycle_port wraps 20000 -> 11000")

	expect(near(UdpJoystick.crsf_to_norm(172), -1.0, 0.0001), "CRSF 172 -> -1.0")
	expect(near(UdpJoystick.crsf_to_norm(992), 0.0, 0.0001), "CRSF 992 -> 0.0")
	expect(near(UdpJoystick.crsf_to_norm(1811), 1.0, 0.0001), "CRSF 1811 -> +1.0")

	expect(near(UdpJoystick.us_to_norm(1000), -1.0, 0.0001), "1000 us -> -1.0")
	expect(near(UdpJoystick.us_to_norm(1500), 0.0, 0.0001), "1500 us -> 0.0")
	expect(near(UdpJoystick.us_to_norm(2000), 1.0, 0.0001), "2000 us -> +1.0")

	expect(near(UdpJoystick.int16_to_norm(-32768), -1.0, 0.0001), "int16 -32768 -> -1.0")
	expect(near(UdpJoystick.int16_to_norm(0), 0.0, 0.0001), "int16 0 -> 0.0")
	expect(near(UdpJoystick.int16_to_norm(32767), 1.0, 0.0001), "int16 32767 -> +1.0")

	expect(near(UdpJoystick.uint16_to_norm(0), -1.0, 0.0001), "uint16 0 -> -1.0")
	expect(near(UdpJoystick.uint16_to_norm(32768), 0.0, 0.0001), "uint16 32768 -> 0.0")
	expect(near(UdpJoystick.uint16_to_norm(65535), 1.0, 0.0001), "uint16 65535 -> +1.0")


func _test_tango_discovery_during_flight() -> void:
	var sticks := PackedByteArray([1,16])
	sticks.resize(34)
	for i in 16:
		sticks.encode_u16(2 + 2*i, 0 if i in [2,4] else 16576)
	for m in ["auto","tbs"]:
		var rx := UdpJoystick.new()
		rx.auto_activate = false
		expect(rx.start_test_listener(m), "Discovery listener")
		var tx := PacketPeerUDP.new()
		tx.set_dest_address("127.0.0.1",rx.bound_port)
		expect(_send_and_poll(tx,rx,sticks,100),"Initial Tango sticks")
		var stamp := rx.loss_count
		for n in [16,32]:
			var beacon := "VELOCIDRONE".to_ascii_buffer()
			beacon.resize(n)
			expect(_send_and_poll(tx,rx,beacon,100+n),"Padded TBS beacon")
			expect(rx.tango_raw == 0 and rx.loss_count == stamp and rx.last_packet_ms == 100, "Discovery preserves Tango %s %d" % [m,n])
		expect(rx.packet_count == 1 and rx.discovered_protocol=="tbs", "Only sticks count as control input")
		expect(_send_and_poll(tx,rx,sticks,160) and rx.loss_count==stamp,"No false interlock trip on next frame")
		tx.close()
		rx.stop()


func _test_elrs_loopback() -> void:
	var rx: UdpJoystick = UdpJoystick.new()
	expect(rx.start_test_listener("elrs", 0, "127.0.0.1"), "ELRS loopback listener bound")
	expect(rx.is_listening() and rx.bound_port > 0, "ELRS listener has ephemeral port")

	var tx: PacketPeerUDP = PacketPeerUDP.new()
	expect(tx.set_dest_address("127.0.0.1", rx.bound_port) == OK, "ELRS sender destination set")

	# 1. Raw 8-channel 1000..2000 us frame
	var pkt_us: PackedByteArray = UdpJoystick.encode_elrs_packet([-1.0, 0.5, -1.0, 1.0, 1.0, 1.0, 0.0, 0.0], UdpJoystick.ELRS_FMT_US, false)
	expect(pkt_us.size() == 16, "Raw 8ch ELRS packet is 16 bytes")
	var active: bool = _send_and_poll(tx, rx, pkt_us, 1000)
	expect(active, "ELRS us packet activates link")
	expect(rx.detected_protocol == "elrs", "ELRS us detected_protocol == elrs")
	expect(rx.source_ip == "127.0.0.1", "ELRS source_ip == 127.0.0.1")
	expect(near(rx.sticks.x, -1.0), "ELRS us roll == -1.0")
	expect(near(rx.sticks.y, 0.5), "ELRS us pitch == +0.5")
	expect(near(rx.sticks.w, 0.0), "ELRS us throttle == 0.0 (low)")
	expect(near(rx.sticks.z, 1.0), "ELRS us yaw == +1.0")
	expect(rx.arm_switch_on and not rx.arm_switch_safe, "ELRS us AUX1 arm ON")
	expect(rx.aux_mode_us() == 2000, "ELRS us AUX2 mode 2000")

	# 2. Raw 16-channel signed int16 frame
	var ch16: Array = [1.0, -1.0, 1.0, 0.0, -1.0, 0.0, 0.25, -0.25, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
	var pkt_i16: PackedByteArray = UdpJoystick.encode_elrs_packet(ch16, UdpJoystick.ELRS_FMT_INT16, false)
	expect(pkt_i16.size() == 32, "Raw 16ch ELRS int16 packet is 32 bytes")
	expect(_send_and_poll(tx, rx, pkt_i16, 1010), "ELRS int16 packet accepted")
	expect(near(rx.sticks.x, 1.0), "ELRS int16 roll == +1.0")
	expect(near(rx.sticks.y, -1.0), "ELRS int16 pitch == -1.0")
	expect(near(rx.sticks.w, 1.0), "ELRS int16 throttle == 1.0 (full)")
	expect(near(rx.sticks.z, 0.0), "ELRS int16 yaw == 0.0")
	expect(not rx.arm_switch_on and rx.arm_switch_safe, "ELRS int16 AUX1 arm OFF/safe")
	expect(rx.aux_mode_us() == 1500, "ELRS int16 AUX2 mode 1500")

	# 3. Headered ELRS uint16 frame
	var pkt_u16: PackedByteArray = UdpJoystick.encode_elrs_packet([0.0, 0.0, 0.0, -0.5, -1.0, -1.0], UdpJoystick.ELRS_FMT_UINT16, true)
	expect(pkt_u16.size() == 6 + 12, "Headered 6ch ELRS uint16 packet is 18 bytes")
	expect(_send_and_poll(tx, rx, pkt_u16, 1020), "Headered ELRS uint16 packet accepted")
	expect(near(rx.sticks.x, 0.0), "Headered ELRS uint16 roll == 0.0")
	expect(near(rx.sticks.y, 0.0), "Headered ELRS uint16 pitch == 0.0")
	expect(near(rx.sticks.w, 0.5), "Headered ELRS uint16 throttle == 0.5 (mid)")
	expect(near(rx.sticks.z, -0.5), "Headered ELRS uint16 yaw == -0.5")
	expect(rx.aux_mode_us() == 1000, "Headered ELRS uint16 AUX2 mode 1000")

	# 4. Deadband applies to RPY only, never throttle
	rx.deadband = 0.05
	var pkt_db: PackedByteArray = UdpJoystick.encode_elrs_packet([0.03, -0.04, -0.96, 0.02, -1.0, -1.0, 0.0, 0.0], UdpJoystick.ELRS_FMT_US, false)
	expect(_send_and_poll(tx, rx, pkt_db, 1030), "Deadband packet accepted")
	expect(rx.sticks.x == 0.0 and rx.sticks.y == 0.0 and rx.sticks.z == 0.0, "Deadband zeros small RPY")
	expect(rx.sticks.w > 0.01 and rx.sticks.w < 0.03, "Deadband leaves throttle linear")

	tx.close()
	rx.stop()
	expect(not rx.is_listening() and not rx.is_active(), "ELRS listener stopped cleanly")


func _test_tango_wifi() -> void:
	var frame := PackedByteArray([1, 16])
	frame.resize(34)
	for i in 16:
		frame.encode_u16(2 + 2 * i, 16576)
	frame.encode_u16(4, 16974)
	frame.encode_u16(6, 2063)
	frame.encode_u16(10, 0)
	frame.encode_u16(12, 33151)
	for mode in ["auto", "tbs"]:
		var rx := UdpJoystick.new()
		expect(rx.start_test_listener(mode), "Tango listener " + mode)
		var tx := PacketPeerUDP.new()
		expect(tx.set_dest_address("127.0.0.1", rx.bound_port) == OK, "Tango sender")
		expect(_send_and_poll(tx, rx, frame, 100), "Tango synthetic frame " + mode)
		expect(rx.detected_protocol == "tbs" and rx.channels.size() == 16, "Tango channel count")
		expect(near(rx.channels[0], 0.0) and near(rx.channels[1], 0.024), "Tango roll and pitch")
		expect(near(rx.channels[2], -0.876) and near(rx.channels[3], 0.0), "Tango throttle and yaw")
		expect(rx.channels[4] == -1.0 and rx.channels[5] == 1.0 and near(rx.channels[15], 0.0), "Tango AUX and final channel")
		var bad := frame.duplicate()
		bad.encode_u16(32, 0xf26a)
		bad.encode_u16(2, 0)
		_send_and_poll(tx, rx, bad, 120)
		expect(rx.packet_count == 1 and near(rx.channels[0], 0.0), "Tango missing channel rejects whole packet")
		for length in [16,32]:
			_send_and_poll(tx, rx, frame.slice(0, length), 120 + length)
			expect(rx.packet_count == 1 and rx.last_packet_ms == 100, "Truncated Tango cannot refresh the stream")
		tx.close()
		rx.stop()
	for mode in ["off", "elrs"]:
		expect(not UdpJoystick.parse_packet(frame, mode).ok, "Tango mode isolation " + mode)
	for index in [0, 1, 33]:
		var invalid := frame.duplicate()
		invalid[index] = 255
		expect(not UdpJoystick.parse_packet(invalid, "auto").ok, "Tango invalid header or channel")
	expect(not UdpJoystick.parse_packet(frame.slice(0, 33), "tbs").ok, "Tango truncated frame")
	var channels := []
	channels.resize(14)
	channels.fill(0.0)
	var headered := UdpJoystick.encode_elrs_packet(channels, UdpJoystick.ELRS_FMT_US, true)
	var decoded := UdpJoystick.parse_packet(headered, "auto")
	expect(headered.size() == 34 and decoded.ok and decoded.protocol == "elrs" and decoded.count == 14, "34-byte ELRS in Auto")
	expect(not UdpJoystick.parse_packet(headered, "tbs").ok, "34-byte ELRS rejected in TBS")


func _test_tbs_crsf_loopback() -> void:
	var rx: UdpJoystick = UdpJoystick.new()
	expect(rx.start_test_listener("tbs", 0, "127.0.0.1"), "TBS loopback listener bound")
	var tx: PacketPeerUDP = PacketPeerUDP.new()
	expect(tx.set_dest_address("127.0.0.1", rx.bound_port) == OK, "TBS sender destination set")

	# 1. CRSF 0x16 frame with 0xC8 sync byte
	var frame1: PackedByteArray = UdpJoystick.encode_crsf_rc_frame([-1.0, 0.0, -1.0, 1.0, 1.0, 0.0, 0.5, -0.5], 0xC8)
	expect(frame1.size() == 26, "CRSF frame is 26 bytes")
	expect(frame1[0] == 0xC8 and frame1[1] == 24 and frame1[2] == 0x16, "CRSF header bytes valid")
	expect(_send_and_poll(tx, rx, frame1, 2000), "CRSF 0xC8 frame accepted over loopback")
	expect(rx.detected_protocol == "tbs", "CRSF detected_protocol == tbs")
	expect(near(rx.sticks.x, -1.0), "CRSF roll == -1.0 (172)")
	expect(near(rx.sticks.y, 0.0), "CRSF pitch == 0.0 (992)")
	expect(near(rx.sticks.w, 0.0), "CRSF throttle == 0.0 (172)")
	expect(near(rx.sticks.z, 1.0), "CRSF yaw == +1.0 (1811)")
	expect(rx.arm_switch_on, "CRSF AUX1 arm ON")
	expect(rx.aux_mode_us() == 1500, "CRSF AUX2 mode 1500")
	expect(near(rx.axes[6], 0.5), "CRSF CH7 == +0.5")
	expect(near(rx.axes[7], -0.5), "CRSF CH8 == -0.5")

	# 2. CRSF 0x16 frame with 0xEE sync byte
	var frame2: PackedByteArray = UdpJoystick.encode_crsf_rc_frame([0.25, -0.75, 0.0, -0.25, -1.0, 1.0], 0xEE)
	expect(_send_and_poll(tx, rx, frame2, 2010), "CRSF 0xEE frame accepted")
	expect(near(rx.sticks.x, 0.25), "CRSF 0xEE roll == +0.25")
	expect(near(rx.sticks.y, -0.75), "CRSF 0xEE pitch == -0.75")
	expect(near(rx.sticks.w, 0.5), "CRSF 0xEE throttle == 0.5")
	expect(near(rx.sticks.z, -0.25), "CRSF 0xEE yaw == -0.25")
	expect(not rx.arm_switch_on and rx.arm_switch_safe, "CRSF 0xEE AUX1 safe OFF")
	expect(rx.aux_mode_us() == 2000, "CRSF 0xEE AUX2 mode 2000")

	# 3. Corrupted CRC8 must be rejected
	var bad_crc: PackedByteArray = frame1.duplicate()
	bad_crc[25] = int(bad_crc[25]) ^ 0xFF
	var before_drops: int = rx.dropped_packets
	_send_and_poll(tx, rx, bad_crc, 2020)
	expect(rx.dropped_packets == before_drops + 1, "CRSF bad CRC8 rejected")
	expect(near(rx.sticks.x, 0.25), "Rejected CRSF leaves previous valid sticks intact")

	tx.close()
	rx.stop()


func _test_auto_detect_and_isolation() -> void:
	# Auto mode switches cleanly between ELRS and TBS/CRSF
	var rx: UdpJoystick = UdpJoystick.new()
	expect(rx.start_test_listener("auto", 0, "127.0.0.1"), "Auto listener bound")
	var tx: PacketPeerUDP = PacketPeerUDP.new()
	tx.set_dest_address("127.0.0.1", rx.bound_port)

	var elrs_pkt: PackedByteArray = UdpJoystick.encode_elrs_packet([0.5, 0.0, -1.0, 0.0, -1.0, -1.0, 0.0, 0.0], UdpJoystick.ELRS_FMT_US, false)
	var crsf_pkt: PackedByteArray = UdpJoystick.encode_crsf_rc_frame([-0.5, 0.0, -1.0, 0.0, -1.0, -1.0], 0xC8)

	expect(_send_and_poll(tx, rx, elrs_pkt, 3000), "Auto accepts ELRS")
	expect(rx.detected_protocol == "elrs" and near(rx.sticks.x, 0.5), "Auto detected ELRS")
	expect(_send_and_poll(tx, rx, crsf_pkt, 3010), "Auto accepts CRSF")
	expect(rx.detected_protocol == "tbs" and near(rx.sticks.x, -0.5), "Auto switched to TBS/CRSF")
	expect(_send_and_poll(tx, rx, elrs_pkt, 3020), "Auto switches back to ELRS")
	expect(rx.detected_protocol == "elrs" and near(rx.sticks.x, 0.5), "Auto back to ELRS")
	tx.close()
	rx.stop()

	# Mode isolation: ELRS rejects CRSF, TBS rejects ELRS magic
	expect(not bool(UdpJoystick.parse_packet(crsf_pkt, "elrs").get("ok", false)), "ELRS mode rejects CRSF frame")
	var hdr_elrs: PackedByteArray = UdpJoystick.encode_elrs_packet([0.0, 0.0, -1.0, 0.0], UdpJoystick.ELRS_FMT_US, true)
	expect(not bool(UdpJoystick.parse_packet(hdr_elrs, "tbs").get("ok", false)), "TBS mode rejects ELRS magic header")
	expect(not bool(UdpJoystick.parse_packet(elrs_pkt, "off").get("ok", false)), "Off mode rejects all packets")


func _test_malformed_packets() -> void:
	var rx: UdpJoystick = UdpJoystick.new()
	expect(rx.start_test_listener("auto", 0, "127.0.0.1"), "Malformed test listener bound")
	var tx: PacketPeerUDP = PacketPeerUDP.new()
	tx.set_dest_address("127.0.0.1", rx.bound_port)

	var bad_packets: Array = [
		PackedByteArray([0x01]),
		PackedByteArray([0x45, 0x4C, 0x52, 0x53, 0x00, 0x08]), # truncated ELRS header
		PackedByteArray([0x45, 0x4C, 0x52, 0x53, 0x09, 0x04, 0, 0, 0, 0, 0, 0, 0, 0]), # invalid fmt
		PackedByteArray([0xC8, 24, 0x16, 0, 0, 0]), # truncated CRSF
	]
	var big: PackedByteArray = PackedByteArray()
	big.resize(300)
	big.fill(0xAA)
	bad_packets.append(big)

	for i in range(bad_packets.size()):
		var pkt: PackedByteArray = bad_packets[i]
		_send_and_poll(tx, rx, pkt, 4000 + i * 10)

	expect(rx.dropped_packets == bad_packets.size(), "All %d malformed packets rejected" % bad_packets.size())
	expect(not rx.is_active() and rx.packet_count == 0, "Malformed packets never activate link")
	tx.close()
	rx.stop()


func _test_rate_and_failsafe() -> void:
	var rx: UdpJoystick = UdpJoystick.new()
	expect(rx.start_test_listener("auto", 0, "127.0.0.1"), "Failsafe test listener bound")
	var tx: PacketPeerUDP = PacketPeerUDP.new()
	tx.set_dest_address("127.0.0.1", rx.bound_port)

	var pkt: PackedByteArray = UdpJoystick.encode_crsf_rc_frame([0.4, -0.3, 0.2, 0.1, 1.0, 0.0], 0xC8)
	for i in range(10):
		expect(_send_and_poll(tx, rx, pkt, 5000 + i * 20), "Burst packet %d accepted" % i)

	expect(rx.packet_count == 10, "packet_count == 10")
	expect(near(rx.packet_rate_hz, 10.0, 0.1), "packet_rate_hz == 10 Hz over 1s window")
	expect(rx.is_active() and not rx.failsafe, "Link active after burst")
	expect(rx.status_text().begins_with("Connected · TBS"), "Status text shows Connected · TBS")

	expect(rx.poll(5430), "Link remains active at +250 ms")
	expect(not rx.failsafe, "No failsafe at +250 ms")
	expect(not rx.poll(5431), "Link drops after >250 ms silence")
	expect(rx.failsafe and not rx.is_active(), "Failsafe engaged")
	expect(rx.sticks == Vector4.ZERO, "Failsafe zeros sticks and throttle")
	expect(not rx.arm_switch_on and rx.arm_switch_safe, "Failsafe disarms AUX1")
	expect(rx.packet_rate_hz == 0.0, "Failsafe resets packet_rate_hz to 0")

	# Recovery on fresh packet
	expect(_send_and_poll(tx, rx, pkt, 6000), "Fresh packet recovers from failsafe")
	expect(rx.is_active() and not rx.failsafe, "Recovered link is active")
	expect(not _send_and_poll(tx, rx, pkt, 6400), "A queued packet after a stall cannot restore the link")
	expect(rx.failsafe and rx.last_packet_ms == 6000, "Backlog cannot refresh timestamp")
	expect(_send_and_poll(tx, rx, pkt, 6420), "New packet restores the link")

	tx.close()
	rx.stop()


func _test_aux_mapping() -> void:
	var rx := UdpJoystick.new()
	expect(rx.start_test_listener("elrs",0,"127.0.0.1"), "AUX listener")
	var tx := PacketPeerUDP.new()
	expect(tx.set_dest_address("127.0.0.1",rx.bound_port)==OK, "AUX sender")
	var axes := [0.,0.,-1.,0.,1.,1.,1.,-1.]
	var four := UdpJoystick.encode_elrs_packet(axes.slice(0,4),3,true)
	var eight := UdpJoystick.encode_elrs_packet(axes,3,true)
	expect(_send_and_poll(tx,rx,four,10) and not rx.arm_required(), "Legacy four-channel keyboard")
	expect(_send_and_poll(tx,rx,eight,20) and rx.arm_switch_on and rx.arm_required(), "Auto learns CH5")
	var stamp := rx.loss_count
	expect(_send_and_poll(tx,rx,four,30) and rx.arm_required() and not rx.has_aux_arm(), "Short packet never downgrades bound arm")
	expect(rx.loss_count>stamp, "Short packet tracked across render frames")
	expect(not rx.set_bindings(7,-7) and not rx.set_bindings(2,6), "No duplicate switch or stick assignments")
	expect(rx.set_bindings(-7,-8) and not rx.is_active(), "Rebinding requires a fresh packet")
	expect(_send_and_poll(tx,rx,eight,40) and rx.arm_switch_safe and not rx.arm_switch_on and rx.aux_mode_us()==2000, "Reversed AUX3 and AUX4")
	axes[6]=-1.
	axes[7]=0.
	expect(_send_and_poll(tx,rx,UdpJoystick.encode_elrs_packet(axes,3,true),50) and rx.arm_switch_on and rx.aux_mode_us()==1500, "Assigned high and middle")
	expect(rx.set_bindings(0,0) and _send_and_poll(tx,rx,eight,60) and not rx.has_aux_arm() and not rx.has_aux_mode(), "Explicit keyboard control")
	for arm in [false,true]:
		for step in 28:
			var choice:=rx.cycle_binding(arm,1)
			expect(rx.set_bindings(choice,rx.mode_binding) if arm else rx.set_bindings(rx.arm_binding,choice),"Cycle skips occupied channels")
	tx.close()
	rx.stop()


func _test_profiles_roundtrip() -> void:
	var path: String = "user://udp_input_test_hangar.json"
	for suffix in ["", ".bak", ".new", ".bak.new"]:
		if FileAccess.file_exists(path + suffix):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(path + suffix))

	# 1. Default-off guarantee
	var p1: Profiles = Profiles.new(path)
	expect(UdpJoystick.normalize_mode(p1.global_settings.get("udp_mode", "off")) == "off", "Default udp_mode is off")
	expect(UdpJoystick.normalize_port(p1.global_settings.get("udp_port", UdpJoystick.DEFAULT_PORT)) == 11000, "Default udp_port is 11000")
	expect(p1.global_settings.input == "keys", "Default input is keys")
	expect(p1.store(), "Store default profile succeeds")
	var raw_default: String = FileAccess.get_file_as_string(path)
	expect(not raw_default.contains("udp_mode") and not raw_default.contains("udp_port"), "Default profile omits udp_mode/udp_port for legacy compatibility")

	# 2. Non-default UDP settings round-trip
	p1.global_settings["udp_mode"] = "elrs"
	p1.global_settings["udp_port"] = 14550
	p1.global_settings["udp_arm"] = -8
	p1.global_settings["udp_flight_mode"] = 12
	p1.global_settings["input"] = "udp"
	expect(p1.store(), "Store UDP profile succeeds")

	var p2: Profiles = Profiles.new(path)
	expect(p2.restore(), "Restore UDP profile succeeds")
	expect(str(p2.global_settings.get("udp_mode", "off")) == "elrs", "Restored udp_mode == elrs")
	expect(int(p2.global_settings.get("udp_port", 0)) == 14550, "Restored udp_port == 14550")
	expect(p2.global_settings.input == "udp", "Restored input == udp")
	expect(p2.global_settings.get("udp_arm")==-8 and p2.global_settings.get("udp_flight_mode")==12,"Switch assignments restored")
	for bad in [2,17,-17,5.25,"5",false,-12]:
		p2.global_settings.udp_arm=bad
		expect(not p2.store(),"Refuse invalid or overlapping arm channel")
	var retained:=Profiles.new(path)
	expect(retained.restore() and retained.global_settings.get("udp_arm")==-8,"Invalid edit preserves previous profile")
	var conflict:=FileAccess.open(path,FileAccess.WRITE)
	conflict.store_string(JSON.stringify({"version":1,"airframes":[{"id":"k5","parts":{}}],"options":{"input":"udp","udp_mode":"auto","udp_arm":6}}))
	conflict.close()
	var rejected:=Profiles.new(path)
	expect(rejected.restore() and rejected.global_settings.input=="keys" and not rejected.global_settings.has("udp_mode"),"Conflicting stored assignments disable UDP")

	# 3. Invalid UDP settings fall back safely to off / 11000 / keys
	var bad_json: String = JSON.stringify({
		"version": 1,
		"airframes": [{"id": "k5", "parts": {}}],
		"options": {"input": "udp", "udp_mode": "invalid", "udp_port": 80}
	})
	var f: FileAccess = FileAccess.open(path, FileAccess.WRITE)
	f.store_string(bad_json)
	f.close()
	var p3: Profiles = Profiles.new(path)
	expect(p3.restore(), "Restore sanitized invalid UDP profile")
	expect(UdpJoystick.normalize_mode(p3.global_settings.get("udp_mode", "off")) == "off", "Invalid udp_mode sanitized to off")
	expect(UdpJoystick.normalize_port(p3.global_settings.get("udp_port", 11000)) == 11000, "Invalid udp_port sanitized to 11000")
	expect(p3.global_settings.input == "keys", "input=udp with udp_mode=off falls back to keys")

	for suffix in ["", ".bak", ".new", ".bak.new"]:
		if FileAccess.file_exists(path + suffix):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(path + suffix))



func _beacon_bytes(text: String, trailer: Array = []) -> PackedByteArray:
	var out: PackedByteArray = text.to_ascii_buffer()
	for b in trailer:
		out.append(int(b))
	return out


func _elrs_advert(device_name: String, advert_port: int = 11000, version: int = 1) -> PackedByteArray:
	var out: PackedByteArray = "ELRS".to_ascii_buffer()
	out.append(version)
	out.append(advert_port & 0xFF)
	out.append((advert_port >> 8) & 0xFF)
	var nm: PackedByteArray = device_name.to_ascii_buffer()
	out.append(nm.size())
	out.append_array(nm)
	return out


class FakeRadio:
	extends RefCounted
	var server: TCPServer = TCPServer.new()
	var port: int = 0
	var conns: Array = []
	var buffers: Dictionary = {}
	var requests: Array = []

	func listen() -> bool:
		for candidate in range(18080, 18140):
			if server.listen(candidate, "127.0.0.1") == OK:
				port = candidate
				return true
		return false

	func service() -> void:
		while server.is_connection_available():
			conns.append(server.take_connection())
		var live: Array = []
		for c in conns:
			var peer: StreamPeerTCP = c
			peer.poll()
			if peer.get_status() != StreamPeerTCP.STATUS_CONNECTED:
				buffers.erase(peer.get_instance_id())
				continue
			live.append(peer)
			var avail: int = peer.get_available_bytes()
			if avail > 0:
				var res: Array = peer.get_data(avail)
				if int(res[0]) == OK:
					var key: int = peer.get_instance_id()
					var buf: PackedByteArray = buffers.get(key, PackedByteArray())
					buf.append_array(res[1])
					buffers[key] = buf
					var text: String = buf.get_string_from_utf8()
					var head_end: int = text.find("\r\n\r\n")
					if head_end >= 0:
						var head: String = text.substr(0, head_end)
						var body: String = text.substr(head_end + 4)
						var want: int = 0
						for line in head.split("\r\n"):
							if line.to_lower().begins_with("content-length:"):
								want = int(line.split(":")[1].strip_edges())
						if body.to_utf8_buffer().size() >= want:
							requests.append({"head": head, "body": body})
							var reply: PackedByteArray = "HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok".to_utf8_buffer()
							peer.put_data(reply)
							peer.disconnect_from_host()
							buffers.erase(key)
							live.erase(peer)
		conns = live

	func close() -> void:
		for c in conns:
			(c as StreamPeerTCP).disconnect_from_host()
		conns.clear()
		server.stop()


func _pump(rx: UdpJoystick, radio: FakeRadio, ms: int, now_ms: int) -> void:
	var deadline: int = Time.get_ticks_msec() + ms
	while Time.get_ticks_msec() < deadline:
		if radio != null:
			radio.service()
		rx.poll(now_ms)
		OS.delay_msec(2)
	if radio != null:
		radio.service()


func _test_beacon_parsing() -> void:
	var tbs: Dictionary = UdpJoystick.parse_beacon(_beacon_bytes("VELOCIDRONE"))
	expect(bool(tbs.get("ok", false)) and str(tbs.get("protocol", "")) == "tbs", "VELOCIDRONE beacon detected as tbs")
	var tbs_trail: Dictionary = UdpJoystick.parse_beacon(_beacon_bytes("VELOCIDRONE", [0x00, 0x01, 0x02]))
	expect(bool(tbs_trail.get("ok", false)) and str(tbs_trail.get("protocol", "")) == "tbs", "VELOCIDRONE beacon with trailing bytes detected")
	var elrs_plain: Dictionary = UdpJoystick.parse_beacon(_beacon_bytes("ELRS"))
	expect(bool(elrs_plain.get("ok", false)) and str(elrs_plain.get("protocol", "")) == "elrs", "Plain ELRS beacon detected as elrs")
	var advert: PackedByteArray = _elrs_advert("RM TX16S")
	var elrs_adv: Dictionary = UdpJoystick.parse_beacon(advert)
	expect(bool(elrs_adv.get("ok", false)) and str(elrs_adv.get("protocol", "")) == "elrs", "ELRS advertisement (version/port/name) detected as elrs")
	var adv_empty: Dictionary = UdpJoystick.parse_beacon(_elrs_advert(""))
	expect(bool(adv_empty.get("ok", false)) and str(adv_empty.get("protocol", "")) == "elrs", "ELRS advertisement with empty name detected")

	# Non-collision with real stick frames
	var crsf: PackedByteArray = UdpJoystick.encode_crsf_rc_frame([0.0, 0.0, -1.0, 0.0, -1.0, -1.0], 0xC8)
	expect(not bool(UdpJoystick.parse_beacon(crsf).get("ok", false)), "CRSF 0x16 frame is not a beacon")
	var hdr: PackedByteArray = UdpJoystick.encode_elrs_packet([0.0, 0.0, -1.0, 0.0, -1.0, -1.0, 0.0, 0.0], UdpJoystick.ELRS_FMT_INT16, true)
	expect(hdr[0] == 0x45 and hdr[4] == 1, "Headered ELRS channel frame starts with ELRS magic")
	expect(not bool(UdpJoystick.parse_beacon(hdr).get("ok", false)), "Headered ELRS channel frame is not a beacon")
	expect(bool(UdpJoystick.parse_packet(hdr, "auto").get("ok", false)), "Headered ELRS channel frame still parses as sticks")
	var hdr16: PackedByteArray = UdpJoystick.encode_elrs_packet([0.0, 0.0, -1.0, 0.0, -1.0, -1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], UdpJoystick.ELRS_FMT_UINT16, true)
	expect(not bool(UdpJoystick.parse_beacon(hdr16).get("ok", false)), "Headered 16ch ELRS frame is not a beacon")
	var raw16: PackedByteArray = UdpJoystick.encode_elrs_packet([0.0, 0.0, -1.0, 0.0], UdpJoystick.ELRS_FMT_US, false)
	expect(not bool(UdpJoystick.parse_beacon(raw16).get("ok", false)), "Raw 8ch frame is not a beacon")
	expect(not bool(UdpJoystick.parse_beacon(PackedByteArray()).get("ok", false)), "Empty packet is not a beacon")
	expect(not bool(UdpJoystick.parse_beacon(_beacon_bytes("VELOCIDRON")).get("ok", false)), "Truncated VELOCIDRONE is not a beacon")
	expect(not bool(UdpJoystick.parse_beacon(_beacon_bytes("velocidrone")).get("ok", false)), "Lowercase velocidrone is not a beacon")
	# Existing malformed ELRS packets must stay malformed, not become beacons
	expect(not bool(UdpJoystick.parse_beacon(PackedByteArray([0x45, 0x4C, 0x52, 0x53, 0x00, 0x08])).get("ok", false)), "Truncated ELRS header is not a beacon")
	expect(not bool(UdpJoystick.parse_beacon(PackedByteArray([0x45, 0x4C, 0x52, 0x53, 0x09, 0x04, 0, 0, 0, 0, 0, 0, 0, 0])).get("ok", false)), "Invalid-format ELRS packet is not a beacon")
	expect(not bool(UdpJoystick.parse_beacon(_elrs_advert("X", 14550)).get("ok", false)), "ELRS advertisement on wrong port is not a beacon")

	# Mode filtering
	expect(UdpJoystick.beacon_allowed_in_mode("tbs", "auto") and UdpJoystick.beacon_allowed_in_mode("elrs", "auto"), "auto mode accepts both beacons")
	expect(not UdpJoystick.beacon_allowed_in_mode("tbs", "elrs"), "elrs mode ignores VELOCIDRONE")
	expect(UdpJoystick.beacon_allowed_in_mode("elrs", "elrs"), "elrs mode accepts ELRS beacon")
	expect(not UdpJoystick.beacon_allowed_in_mode("elrs", "tbs"), "tbs mode ignores ELRS beacon")
	expect(UdpJoystick.beacon_allowed_in_mode("tbs", "tbs"), "tbs mode accepts VELOCIDRONE")
	expect(not UdpJoystick.beacon_allowed_in_mode("tbs", "off") and not UdpJoystick.beacon_allowed_in_mode("elrs", "off"), "off mode ignores beacons")

	# Activation request formatting
	var req: Dictionary = UdpJoystick.build_activation_request("192.168.4.1")
	expect(str(req.get("method", "")) == "POST", "Activation request method POST")
	expect(str(req.get("host", "")) == "192.168.4.1", "Activation request host is beacon sender IP")
	expect(int(req.get("port", 0)) == 80, "Activation request defaults to port 80")
	expect(str(req.get("path", "")) == "/udpcontrol", "Activation request path /udpcontrol")
	expect(str(req.get("body", "")) == "action=joystick_begin&interval=4000&channels=16", "Activation request body action=joystick_begin&interval=4000&channels=16")
	var headers: PackedStringArray = req.get("headers", PackedStringArray())
	expect(headers.size() == 1 and headers[0] == "Content-Type: application/x-www-form-urlencoded", "Activation request Content-Type form-urlencoded")
	var req2: Dictionary = UdpJoystick.build_activation_request("10.0.0.5", 10000, 8)
	expect(str(req2.get("body", "")) == "action=joystick_begin&interval=10000&channels=8", "Activation request honors custom interval/channels")
	expect(str(UdpJoystick.build_release_request("10.0.0.5").get("body", "")) == "action=joystick_end", "Release request body action=joystick_end")
	expect(UdpJoystick.ACTIVATION_HTTP_PORT == 80, "Default activation port constant is 80")
	expect(UdpJoystick.new().activation_port == 80, "New UdpJoystick activation_port defaults to 80")


func _test_beacon_mode_filtering_loopback() -> void:
	for m in ["elrs", "tbs", "auto"]:
		var rx: UdpJoystick = UdpJoystick.new()
		rx.auto_activate = false
		expect(rx.start_test_listener(m, 0, "127.0.0.1"), "Beacon filter listener bound (%s)" % m)
		var tx: PacketPeerUDP = PacketPeerUDP.new()
		tx.set_dest_address("127.0.0.1", rx.bound_port)
		_send_and_poll(tx, rx, _beacon_bytes("VELOCIDRONE"), 7000)
		var tbs_seen: bool = rx.discovered_protocol == "tbs"
		expect(tbs_seen == (m != "elrs"), "VELOCIDRONE discovery in %s mode == %s" % [m, str(m != "elrs")])
		rx.discovered_protocol = ""
		rx.discovered_ip = ""
		_send_and_poll(tx, rx, _elrs_advert("Boxer"), 7010)
		var elrs_seen: bool = rx.discovered_protocol == "elrs"
		expect(elrs_seen == (m != "tbs"), "ELRS discovery in %s mode == %s" % [m, str(m != "tbs")])
		expect(rx.dropped_packets == 0, "Beacons not counted as dropped in %s mode" % m)
		expect(rx.packet_count == 0 and not rx.is_active(), "Beacons never count as stick packets (%s)" % m)
		tx.close()
		rx.stop()


func _test_activation_handshake_loopback() -> void:
	var radio: FakeRadio = FakeRadio.new()
	expect(radio.listen(), "Fake radio TCPServer listening on 127.0.0.1")
	var rx: UdpJoystick = UdpJoystick.new()
	expect(rx.activation_port == 80, "activation_port default 80 before override")
	rx.activation_port = radio.port
	expect(rx.start_test_listener("auto", 0, "127.0.0.1"), "Handshake listener bound")
	var tx: PacketPeerUDP = PacketPeerUDP.new()
	tx.set_dest_address("127.0.0.1", rx.bound_port)

	# 1. TBS beacon triggers activation
	_send_and_poll(tx, rx, _beacon_bytes("VELOCIDRONE"), 10000)
	expect(rx.discovered_ip == "127.0.0.1" and rx.discovered_protocol == "tbs", "TBS beacon records discovered ip/protocol")
	expect(rx.activation_attempts == 1, "TBS beacon starts one activation")
	expect(rx.dropped_packets == 0, "TBS beacon not counted as dropped")
	expect(rx.status_text() == "Activating TBS · 127.0.0.1", "Status shows Activating TBS · 127.0.0.1 (got '%s')" % rx.status_text())
	_pump(rx, radio, 1500, 10010)
	expect(radio.requests.size() == 1, "Fake radio received exactly one POST (got %d)" % radio.requests.size())
	if radio.requests.size() >= 1:
		var head: String = str(radio.requests[0]["head"])
		var body: String = str(radio.requests[0]["body"])
		expect(head.begins_with("POST /udpcontrol HTTP/1.1"), "Received request line POST /udpcontrol HTTP/1.1")
		expect(head.to_lower().contains("content-type: application/x-www-form-urlencoded"), "Received Content-Type form-urlencoded")
		expect(body == "action=joystick_begin&interval=4000&channels=16", "Received body action=joystick_begin&interval=4000&channels=16 (got '%s')" % body)
	expect(rx.activation_ok_count == 1 and rx.activation_last_status == 200, "Activation response 200 recorded")
	expect(not rx.activation_in_flight(), "HTTP client closed after response")

	# 2. Second beacon within cooldown does not re-trigger
	_send_and_poll(tx, rx, _beacon_bytes("VELOCIDRONE"), 12000)
	_pump(rx, radio, 300, 12010)
	expect(rx.activation_attempts == 1, "Beacon within 4 s cooldown does not re-trigger")
	expect(radio.requests.size() == 1, "No extra POST within cooldown")
	expect(rx.dropped_packets == 0, "Repeated beacon still not dropped")

	# 3. After cooldown, still no sticks: re-activate
	_send_and_poll(tx, rx, _beacon_bytes("VELOCIDRONE"), 14000)
	_pump(rx, radio, 1500, 14010)
	expect(rx.activation_attempts == 2, "Beacon after cooldown re-triggers activation")
	expect(radio.requests.size() == 2, "Second POST received after cooldown")

	# 4. Stick frames arrive: activation stops
	var sticks: PackedByteArray = UdpJoystick.encode_crsf_rc_frame([0.2, -0.2, -1.0, 0.0, -1.0, -1.0], 0xC8)
	expect(_send_and_poll(tx, rx, sticks, 19920), "Stick frame activates link")
	expect(rx.status_text().begins_with("Connected · TBS"), "Status returns to Connected once sticks flow")
	_send_and_poll(tx, rx, _beacon_bytes("VELOCIDRONE"), 20000)
	_send_and_poll(tx, rx, sticks, 20010)
	_pump(rx, radio, 300, 20020)
	expect(rx.activation_attempts == 2, "Beacon while stick frames flow does not activate")
	expect(radio.requests.size() == 2, "No POST while stick frames flow")
	expect(rx.dropped_packets == 0, "Beacon during streaming not counted as dropped")

	# 5. Stream goes stale (failsafe), beacon re-activates
	rx.poll(21000)
	expect(rx.failsafe, "Failsafe after stick silence")
	_send_and_poll(tx, rx, _elrs_advert("HappyModel"), 25000)
	expect(rx.discovered_protocol == "elrs", "ELRS advertisement discovered after failsafe")
	expect(rx.status_text() == "Activating ELRS · 127.0.0.1", "Status shows Activating ELRS · 127.0.0.1 (got '%s')" % rx.status_text())
	_pump(rx, radio, 1500, 25010)
	expect(rx.activation_attempts == 3, "Beacon after stream went stale re-activates")
	expect(radio.requests.size() == 3, "Third POST received after stale stream")
	expect(rx.dropped_packets == 0, "No beacon counted as dropped across handshake")

	# 6. Headered ELRS stick frame that starts with ELRS is treated as sticks, not a beacon
	var hdr: PackedByteArray = UdpJoystick.encode_elrs_packet([0.3, 0.0, -1.0, 0.0, -1.0, -1.0, 0.0, 0.0], UdpJoystick.ELRS_FMT_INT16, true)
	expect(_send_and_poll(tx, rx, hdr, 25100), "Headered ELRS frame accepted as sticks after beacon")
	expect(rx.detected_protocol == "elrs" and near(rx.sticks.x, 0.3), "Headered ELRS frame decoded as sticks")
	expect(rx.activation_attempts == 3, "Headered ELRS stick frame does not trigger activation")

	tx.close()
	rx.stop()
	expect(rx.discovered_ip == "" and rx.activation_attempts == 0 and not rx.activation_in_flight(), "stop() clears discovery/activation state")
	radio.close()

	# 7. Unreachable radio: activation failure is ignored, no crash, no block
	var rx2: UdpJoystick = UdpJoystick.new()
	var dead: FakeRadio = FakeRadio.new()
	expect(dead.listen(), "Reserve a closed port for unreachable test")
	var dead_port: int = dead.port
	dead.close()
	rx2.activation_port = dead_port
	expect(rx2.start_test_listener("auto", 0, "127.0.0.1"), "Unreachable-radio listener bound")
	var tx2: PacketPeerUDP = PacketPeerUDP.new()
	tx2.set_dest_address("127.0.0.1", rx2.bound_port)
	var t0: int = Time.get_ticks_msec()
	_send_and_poll(tx2, rx2, _beacon_bytes("VELOCIDRONE"), 30000)
	_pump(rx2, null, 800, 30010)
	expect(Time.get_ticks_msec() - t0 < 5000, "Unreachable activation does not block")
	expect(rx2.activation_attempts == 1, "Unreachable radio still counts one attempt")
	expect(rx2.dropped_packets == 0, "Beacon to unreachable radio not dropped")
	var st: PackedByteArray = UdpJoystick.encode_elrs_packet([0.0, 0.0, -1.0, 0.0], UdpJoystick.ELRS_FMT_US, false)
	expect(_send_and_poll(tx2, rx2, st, 30100), "Stick frames still accepted after failed activation")
	tx2.close()
	rx2.stop()
