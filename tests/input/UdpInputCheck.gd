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
	_test_elrs_loopback()
	_test_tbs_crsf_loopback()
	_test_auto_detect_and_isolation()
	_test_malformed_packets()
	_test_rate_and_failsafe()
	_test_profiles_roundtrip()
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

	# Still within 500 ms failsafe timeout (last packet at 5180, check at 5630 = +450 ms)
	expect(rx.poll(5630), "Link remains active at +450 ms")
	expect(not rx.failsafe, "No failsafe at +450 ms")

	# Past 500 ms failsafe timeout (5180 + 501 = 5681)
	expect(not rx.poll(5681), "Link drops after >500 ms silence")
	expect(rx.failsafe and not rx.is_active(), "Failsafe engaged")
	expect(rx.sticks == Vector4.ZERO, "Failsafe zeros sticks and throttle")
	expect(not rx.arm_switch_on and rx.arm_switch_safe, "Failsafe disarms AUX1")
	expect(rx.packet_rate_hz == 0.0, "Failsafe resets packet_rate_hz to 0")

	# Recovery on fresh packet
	expect(_send_and_poll(tx, rx, pkt, 6000), "Fresh packet recovers from failsafe")
	expect(rx.is_active() and not rx.failsafe, "Recovered link is active")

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
	p1.global_settings["input"] = "udp"
	expect(p1.store(), "Store UDP profile succeeds")

	var p2: Profiles = Profiles.new(path)
	expect(p2.restore(), "Restore UDP profile succeeds")
	expect(str(p2.global_settings.get("udp_mode", "off")) == "elrs", "Restored udp_mode == elrs")
	expect(int(p2.global_settings.get("udp_port", 0)) == 14550, "Restored udp_port == 14550")
	expect(p2.global_settings.input == "udp", "Restored input == udp")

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
