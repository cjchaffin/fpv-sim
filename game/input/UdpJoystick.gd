extends RefCounted
## Cross-platform Wi-Fi UDP joystick backend for ELRS 3.4+ and TBS (Tango 2 / Crossfire / Tracer).
## Uses Godot's built-in PacketPeerUDP with zero native dependencies so it can be reused on desktop and iOS.

const MODES: Array[String] = ["off", "auto", "elrs", "tbs"]
const MODE_LABELS: Dictionary = {
	"off": "Off",
	"auto": "Auto",
	"elrs": "ELRS 3.4+",
	"tbs": "TBS / CRSF",
}
const PORT_PRESETS: Array[int] = [11000, 14550, 20000]
const DEFAULT_PORT: int = 11000
const MIN_PORT: int = 1024
const MAX_PORT: int = 65535
const DEFAULT_FAILSAFE_MS: int = 500
const MAX_CHANNELS: int = 16
const AXIS_COUNT: int = 8
const MAX_PACKET_BYTES: int = 256
const MAX_DRAIN_PER_POLL: int = 128

const ELRS_FMT_AUTO: int = 0
const ELRS_FMT_INT16: int = 1
const ELRS_FMT_UINT16: int = 2
const ELRS_FMT_US: int = 3

const CRSF_SYNC_BYTES: Array[int] = [0xC8, 0xEE, 0xEA, 0xEC]
const CRSF_FRAMETYPE_RC_CHANNELS_PACKED: int = 0x16
const CRSF_FRAME_LEN: int = 24
const CRSF_TOTAL_BYTES: int = 26

## Discovery beacons (UDP 11000) and the HTTP /udpcontrol activation handshake.
## TBS Crossfire / Tango 2 / Tracer beacon with ASCII "VELOCIDRONE"; ELRS 3.4+ beacons with an
## advertisement that starts with "ELRS" (version, port LE, name length, device name) or plain "ELRS".
const BEACON_TBS: String = "VELOCIDRONE"
const BEACON_ELRS: String = "ELRS"
const ELRS_ADVERT_MIN_BYTES: int = 8
const ACTIVATION_PATH: String = "/udpcontrol"
const ACTIVATION_CONTENT_TYPE: String = "Content-Type: application/x-www-form-urlencoded"
const ACTIVATION_HTTP_PORT: int = 80
const ACTIVATION_INTERVAL_US: int = 4000
const ACTIVATION_CHANNELS: int = 16
const ACTIVATION_THROTTLE_MS: int = 4000
const ACTIVATION_TIMEOUT_MS: int = 3000
const ACTIVATION_MAX_STEPS_PER_POLL: int = 4

const ARM_ON_THRESHOLD: float = 0.35
const ARM_SAFE_THRESHOLD: float = -0.35

var _peer: PacketPeerUDP = PacketPeerUDP.new()
var _listening: bool = false
var _rate_stamps: Array[int] = []

var mode: String = "off"
var port: int = DEFAULT_PORT
var bound_port: int = 0
var failsafe_ms: int = DEFAULT_FAILSAFE_MS
var deadband: float = 0.0

var connected: bool = false
var failsafe: bool = false
var detected_protocol: String = ""
var source_ip: String = ""
var packet_rate_hz: float = 0.0
var packet_count: int = 0
var dropped_packets: int = 0
var bind_error: String = ""
var last_packet_ms: int = -1
var channel_count: int = 0

## Discovery / activation state (read-only for callers).
var discovered_ip: String = ""
var discovered_protocol: String = ""
var activation_attempts: int = 0
var last_activation_ms: int = -1
var activation_ok_count: int = 0
var activation_fail_count: int = 0
var activation_last_status: int = 0
## TCP port used for POST /udpcontrol (80 on real modules; overridden by loopback tests).
var activation_port: int = ACTIVATION_HTTP_PORT
## Set false to disable automatic activation (listening/parsing unaffected).
var auto_activate: bool = true

var _beacon_pending: bool = false
var _activation_last_by_ip: Dictionary = {}
var _http: HTTPClient = null
var _http_ip: String = ""
var _http_action: String = ""
var _http_body: String = ""
var _http_sent: bool = false
var _http_started_wall_ms: int = 0

var channels: PackedFloat32Array = PackedFloat32Array()
var axes: PackedFloat32Array = PackedFloat32Array()
var sticks: Vector4 = Vector4.ZERO
var arm_switch_on: bool = false
var arm_switch_safe: bool = true
var aux_mode: int = 1000


func _init() -> void:
	_reset_channels()


static func normalize_mode(value: Variant) -> String:
	if typeof(value) == TYPE_STRING:
		var s: String = str(value).strip_edges().to_lower()
		if s in MODES:
			return s
	return "off"


static func normalize_port(value: Variant) -> int:
	if typeof(value) in [TYPE_INT, TYPE_FLOAT] and is_finite(float(value)):
		var p: int = int(value)
		if p >= MIN_PORT and p <= MAX_PORT:
			return p
	return DEFAULT_PORT


static func mode_label(mode_id: String) -> String:
	var norm: String = normalize_mode(mode_id)
	return str(MODE_LABELS.get(norm, "Off"))


static func cycle_mode(current: String, delta: int) -> String:
	var norm: String = normalize_mode(current)
	var idx: int = MODES.find(norm)
	if idx < 0:
		idx = 0
	return MODES[posmod(idx + delta, MODES.size())]


static func cycle_port(current: int, delta: int) -> int:
	var idx: int = PORT_PRESETS.find(current)
	if idx < 0:
		return PORT_PRESETS[0] if delta >= 0 else PORT_PRESETS[PORT_PRESETS.size() - 1]
	return PORT_PRESETS[posmod(idx + delta, PORT_PRESETS.size())]


static func crc8_dvb_s2(data: PackedByteArray, start: int, length: int) -> int:
	var crc: int = 0
	var stop: int = mini(data.size(), start + length)
	for i in range(start, stop):
		crc = (crc ^ int(data[i])) & 0xFF
		for _bit in range(8):
			if (crc & 0x80) != 0:
				crc = ((crc << 1) ^ 0xD5) & 0xFF
			else:
				crc = (crc << 1) & 0xFF
	return crc


static func crsf_to_norm(raw: int) -> float:
	if raw >= 992:
		return clampf(float(raw - 992) / 819.0, 0.0, 1.0)
	return clampf(float(raw - 992) / 820.0, -1.0, 0.0)


static func norm_to_crsf(value: float) -> int:
	var v: float = clampf(value, -1.0, 1.0)
	if v >= 0.0:
		return clampi(992 + roundi(v * 819.0), 172, 1811)
	return clampi(992 + roundi(v * 820.0), 172, 1811)


static func us_to_norm(us: int) -> float:
	return clampf((float(us) - 1500.0) / 500.0, -1.0, 1.0)


static func int16_to_norm(s16: int) -> float:
	if s16 >= 0:
		return clampf(float(s16) / 32767.0, 0.0, 1.0)
	return clampf(float(s16) / 32768.0, -1.0, 0.0)


static func uint16_to_norm(u16: int) -> float:
	if u16 >= 32768:
		return clampf(float(u16 - 32768) / 32767.0, 0.0, 1.0)
	return clampf(float(u16 - 32768) / 32768.0, -1.0, 0.0)


static func _has_elrs_magic(packet: PackedByteArray) -> bool:
	return packet.size() >= 4 and packet[0] == 0x45 and packet[1] == 0x4C and packet[2] == 0x52 and packet[3] == 0x53


static func _looks_like_crsf(packet: PackedByteArray) -> bool:
	return packet.size() == CRSF_TOTAL_BYTES and (int(packet[0]) in CRSF_SYNC_BYTES) and int(packet[1]) == CRSF_FRAME_LEN and int(packet[2]) == CRSF_FRAMETYPE_RC_CHANNELS_PACKED


static func parse_crsf_rc_frame(packet: PackedByteArray) -> Dictionary:
	if not _looks_like_crsf(packet):
		return {"ok": false}
	var expected_crc: int = crc8_dvb_s2(packet, 2, 23)
	if expected_crc != int(packet[25]):
		return {"ok": false}
	var out: PackedFloat32Array = PackedFloat32Array()
	out.resize(MAX_CHANNELS)
	for ch in range(MAX_CHANNELS):
		var bit_pos: int = ch * 11
		var byte_idx: int = 3 + (bit_pos >> 3)
		var bit_off: int = bit_pos & 7
		var b0: int = int(packet[byte_idx])
		var b1: int = int(packet[byte_idx + 1]) if byte_idx + 1 < 25 else 0
		var b2: int = int(packet[byte_idx + 2]) if byte_idx + 2 < 25 else 0
		var raw: int = ((b0 | (b1 << 8) | (b2 << 16)) >> bit_off) & 0x7FF
		out[ch] = crsf_to_norm(raw)
	return {"ok": true, "protocol": "tbs", "channels": out, "count": MAX_CHANNELS}


static func _decode_16bit_words(packet: PackedByteArray, offset: int, count: int, fmt: int) -> PackedFloat32Array:
	var words: Array[int] = []
	words.resize(count)
	var all_us: bool = true
	for i in range(count):
		var idx: int = offset + i * 2
		var u16: int = int(packet[idx]) | (int(packet[idx + 1]) << 8)
		words[i] = u16
		if i < 4 and (u16 < 800 or u16 > 2200):
			all_us = false
	var chosen_fmt: int = fmt
	if chosen_fmt == ELRS_FMT_AUTO:
		chosen_fmt = ELRS_FMT_US if all_us else ELRS_FMT_INT16
	var out: PackedFloat32Array = PackedFloat32Array()
	out.resize(MAX_CHANNELS)
	for i in range(MAX_CHANNELS):
		out[i] = -1.0 if i == 2 else 0.0
	for i in range(mini(count, MAX_CHANNELS)):
		var u16: int = words[i]
		if chosen_fmt == ELRS_FMT_US:
			out[i] = us_to_norm(u16)
		elif chosen_fmt == ELRS_FMT_UINT16:
			out[i] = uint16_to_norm(u16)
		else:
			var s16: int = u16 - 65536 if u16 >= 32768 else u16
			out[i] = int16_to_norm(s16)
	return out


static func parse_elrs_packet(packet: PackedByteArray, allow_tbs_raw: bool = false) -> Dictionary:
	if _has_elrs_magic(packet):
		if allow_tbs_raw or packet.size() < 14:
			return {"ok": false}
		var fmt: int = int(packet[4])
		var count: int = int(packet[5])
		if fmt < 0 or fmt > ELRS_FMT_US or count < 4 or count > MAX_CHANNELS:
			return {"ok": false}
		if packet.size() != 6 + count * 2:
			return {"ok": false}
		var out: PackedFloat32Array = _decode_16bit_words(packet, 6, count, fmt)
		return {"ok": true, "protocol": "elrs", "channels": out, "count": count}
	if packet.size() == 16 or packet.size() == 32:
		var count: int = packet.size() / 2
		var out: PackedFloat32Array = _decode_16bit_words(packet, 0, count, ELRS_FMT_AUTO)
		return {"ok": true, "protocol": "tbs" if allow_tbs_raw else "elrs", "channels": out, "count": count}
	return {"ok": false}


static func _starts_with_ascii(packet: PackedByteArray, text: String) -> bool:
	var raw: PackedByteArray = text.to_ascii_buffer()
	if packet.size() < raw.size():
		return false
	for i in range(raw.size()):
		if int(packet[i]) != int(raw[i]):
			return false
	return true


static func _is_valid_headered_elrs(packet: PackedByteArray) -> bool:
	if not _has_elrs_magic(packet):
		return false
	return bool(parse_elrs_packet(packet, false).get("ok", false))


static func _is_elrs_advertisement(packet: PackedByteArray) -> bool:
	# ELRS 3.4+ discovery advertisement:
	#   "ELRS" | version (1) | port LE (2) | name_len (1) | name
	if not _starts_with_ascii(packet, BEACON_ELRS) or packet.size() < ELRS_ADVERT_MIN_BYTES:
		return false
	var advert_port: int = int(packet[5]) | (int(packet[6]) << 8)
	if advert_port != DEFAULT_PORT:
		return false
	var name_len: int = int(packet[7])
	return packet.size() == ELRS_ADVERT_MIN_BYTES + name_len


## Recognizes TBS ("VELOCIDRONE...") and ELRS ("ELRS" / ELRS advertisement) discovery beacons.
## Valid CRSF 0x16 frames and valid headered ELRS channel frames are never reported as beacons.
## Returns {"ok": true, "protocol": "tbs"|"elrs", "beacon": true} or {"ok": false}.
static func parse_beacon(packet: PackedByteArray) -> Dictionary:
	if packet.is_empty() or packet.size() > MAX_PACKET_BYTES:
		return {"ok": false}
	if bool(parse_crsf_rc_frame(packet).get("ok", false)):
		return {"ok": false}
	if _is_valid_headered_elrs(packet):
		return {"ok": false}
	if _starts_with_ascii(packet, BEACON_TBS):
		return {"ok": true, "protocol": "tbs", "beacon": true}
	if packet.size() == BEACON_ELRS.length() and _starts_with_ascii(packet, BEACON_ELRS):
		return {"ok": true, "protocol": "elrs", "beacon": true}
	if _is_elrs_advertisement(packet):
		return {"ok": true, "protocol": "elrs", "beacon": true}
	return {"ok": false}


static func beacon_allowed_in_mode(protocol: String, active_mode: String) -> bool:
	var norm_mode: String = normalize_mode(active_mode)
	if norm_mode == "auto":
		return protocol == "tbs" or protocol == "elrs"
	return norm_mode == protocol


## Builds the POST http://<ip>/udpcontrol activation request (port 80 by default).
static func build_activation_request(ip: String, interval_us: int = ACTIVATION_INTERVAL_US, channels: int = ACTIVATION_CHANNELS) -> Dictionary:
	var count: int = clampi(channels, 4, MAX_CHANNELS)
	var interval: int = interval_us if interval_us >= 0 else ACTIVATION_INTERVAL_US
	return {
		"method": "POST",
		"host": ip,
		"port": ACTIVATION_HTTP_PORT,
		"path": ACTIVATION_PATH,
		"body": "action=joystick_begin&interval=%d&channels=%d" % [interval, count],
		"headers": PackedStringArray([ACTIVATION_CONTENT_TYPE]),
		"content_type": "application/x-www-form-urlencoded",
	}


static func build_release_request(ip: String) -> Dictionary:
	return {
		"method": "POST",
		"host": ip,
		"port": ACTIVATION_HTTP_PORT,
		"path": ACTIVATION_PATH,
		"body": "action=joystick_end",
		"headers": PackedStringArray([ACTIVATION_CONTENT_TYPE]),
		"content_type": "application/x-www-form-urlencoded",
	}


static func parse_packet(packet: PackedByteArray, active_mode: String) -> Dictionary:
	if packet.is_empty() or packet.size() > MAX_PACKET_BYTES:
		return {"ok": false}
	var norm_mode: String = normalize_mode(active_mode)
	if norm_mode == "off":
		return {"ok": false}
	if norm_mode == "auto":
		var crsf: Dictionary = parse_crsf_rc_frame(packet)
		if bool(crsf.get("ok", false)):
			return crsf
		return parse_elrs_packet(packet, false)
	if norm_mode == "tbs":
		var crsf: Dictionary = parse_crsf_rc_frame(packet)
		if bool(crsf.get("ok", false)):
			return crsf
		return parse_elrs_packet(packet, true)
	if norm_mode == "elrs":
		if _looks_like_crsf(packet):
			return {"ok": false}
		return parse_elrs_packet(packet, false)
	return {"ok": false}


static func encode_crsf_rc_frame(channels_norm: Array, sync_byte: int = 0xC8) -> PackedByteArray:
	var frame: PackedByteArray = PackedByteArray()
	frame.resize(CRSF_TOTAL_BYTES)
	frame.fill(0)
	frame[0] = sync_byte & 0xFF
	frame[1] = CRSF_FRAME_LEN
	frame[2] = CRSF_FRAMETYPE_RC_CHANNELS_PACKED
	for ch in range(MAX_CHANNELS):
		var v: float = float(channels_norm[ch]) if ch < channels_norm.size() else (-1.0 if ch == 2 else 0.0)
		var raw: int = norm_to_crsf(v)
		var bit_pos: int = ch * 11
		for b in range(11):
			if ((raw >> b) & 1) != 0:
				var abs_bit: int = bit_pos + b
				var byte_idx: int = 3 + (abs_bit >> 3)
				frame[byte_idx] = int(frame[byte_idx]) | (1 << (abs_bit & 7))
	frame[25] = crc8_dvb_s2(frame, 2, 23)
	return frame


static func encode_elrs_packet(channels_norm: Array, fmt: int = ELRS_FMT_US, headered: bool = false) -> PackedByteArray:
	var count: int = clampi(channels_norm.size(), 4, MAX_CHANNELS)
	if not headered:
		count = 16 if count > 8 else 8
	var offset: int = 6 if headered else 0
	var packet: PackedByteArray = PackedByteArray()
	packet.resize(offset + count * 2)
	if headered:
		packet[0] = 0x45
		packet[1] = 0x4C
		packet[2] = 0x52
		packet[3] = 0x53
		packet[4] = clampi(fmt, 0, ELRS_FMT_US)
		packet[5] = count
	for i in range(count):
		var v: float = clampf(float(channels_norm[i]) if i < channels_norm.size() else (-1.0 if i == 2 else 0.0), -1.0, 1.0)
		var u16: int = 0
		if fmt == ELRS_FMT_US or (fmt == ELRS_FMT_AUTO and not headered):
			u16 = clampi(roundi(1500.0 + v * 500.0), 1000, 2000)
		elif fmt == ELRS_FMT_UINT16:
			u16 = clampi(32768 + roundi(v * (32767.0 if v >= 0.0 else 32768.0)), 0, 65535)
		else:
			var s16: int = clampi(roundi(v * (32767.0 if v >= 0.0 else 32768.0)), -32768, 32767)
			u16 = s16 & 0xFFFF
		var idx: int = offset + i * 2
		packet[idx] = u16 & 0xFF
		packet[idx + 1] = (u16 >> 8) & 0xFF
	return packet


func _reset_channels() -> void:
	channels.resize(MAX_CHANNELS)
	for i in range(MAX_CHANNELS):
		channels[i] = -1.0 if i == 2 else 0.0
	axes.resize(AXIS_COUNT)
	for i in range(AXIS_COUNT):
		axes[i] = -1.0 if i == 2 else 0.0
	sticks = Vector4.ZERO
	arm_switch_on = false
	arm_switch_safe = true
	aux_mode = 1000
	channel_count = 0


func _apply_deadband(v: float) -> float:
	if deadband <= 0.0:
		return v
	if absf(v) <= deadband:
		return 0.0
	var sign_v: float = 1.0 if v > 0.0 else -1.0
	return sign_v * clampf((absf(v) - deadband) / maxf(0.001, 1.0 - deadband), 0.0, 1.0)


func stop() -> void:
	_release_discovered()
	if _listening:
		_peer.close()
	_listening = false
	bound_port = 0
	connected = false
	failsafe = false
	detected_protocol = ""
	source_ip = ""
	packet_rate_hz = 0.0
	last_packet_ms = -1
	bind_error = ""
	_rate_stamps.clear()
	_reset_channels()
	discovered_ip = ""
	discovered_protocol = ""
	activation_attempts = 0
	last_activation_ms = -1
	activation_ok_count = 0
	activation_fail_count = 0
	activation_last_status = 0
	_beacon_pending = false
	_activation_last_by_ip.clear()


func configure(next_mode: String, next_port: int, bind_host: String = "*") -> bool:
	var norm_mode: String = normalize_mode(next_mode)
	var norm_port: int = normalize_port(next_port)
	if norm_mode == "off":
		mode = "off"
		port = norm_port
		stop()
		return true
	if _listening and mode == norm_mode and port == norm_port and bind_error.is_empty():
		return true
	stop()
	mode = norm_mode
	port = norm_port
	var err: int = _peer.bind(port, bind_host)
	if err != OK:
		bind_error = "UDP port %d busy" % port
		return false
	_listening = true
	bound_port = _peer.get_local_port()
	bind_error = ""
	return true


func start_test_listener(next_mode: String, bind_port: int = 0, bind_host: String = "127.0.0.1") -> bool:
	var norm_mode: String = normalize_mode(next_mode)
	stop()
	if norm_mode == "off":
		mode = "off"
		return false
	mode = norm_mode
	var err: int = _peer.bind(bind_port, bind_host)
	if err != OK:
		bind_error = "UDP test bind failed (%d)" % err
		return false
	_listening = true
	bound_port = _peer.get_local_port()
	port = bound_port
	bind_error = ""
	return true


func is_listening() -> bool:
	return _listening


func is_active() -> bool:
	return _listening and connected and not failsafe


func has_aux_arm() -> bool:
	return connected and channel_count >= 5


func has_aux_mode() -> bool:
	return connected and channel_count >= 6


func aux_mode_us() -> int:
	return aux_mode


func _ingest(parsed: Dictionary, ip: String, now: int) -> void:
	var ch_data: PackedFloat32Array = parsed["channels"]
	for i in range(MAX_CHANNELS):
		channels[i] = ch_data[i] if i < ch_data.size() else (-1.0 if i == 2 else 0.0)
	for i in range(AXIS_COUNT):
		axes[i] = channels[i]
	channel_count = int(parsed.get("count", 8))
	var roll: float = _apply_deadband(channels[0])
	var pitch: float = _apply_deadband(channels[1])
	var throttle: float = clampf((channels[2] + 1.0) * 0.5, 0.0, 1.0)
	var yaw: float = _apply_deadband(channels[3])
	sticks = Vector4(roll, pitch, yaw, throttle)
	if channel_count >= 5:
		arm_switch_on = channels[4] >= ARM_ON_THRESHOLD
		arm_switch_safe = channels[4] <= ARM_SAFE_THRESHOLD
	else:
		arm_switch_on = false
		arm_switch_safe = true
	if channel_count >= 6:
		if channels[5] <= -0.35:
			aux_mode = 1000
		elif channels[5] >= 0.35:
			aux_mode = 2000
		else:
			aux_mode = 1500
	else:
		aux_mode = 1000
	detected_protocol = str(parsed.get("protocol", ""))
	if not ip.is_empty():
		source_ip = ip
	connected = true
	failsafe = false
	last_packet_ms = now
	packet_count += 1
	# Stick frames are flowing: stop asking the radio to activate.
	_beacon_pending = false
	_rate_stamps.append(now)


func _update_rate(now: int) -> void:
	var cutoff: int = now - 1000
	var keep: int = 0
	while keep < _rate_stamps.size() and _rate_stamps[keep] < cutoff:
		keep += 1
	if keep > 0:
		_rate_stamps = _rate_stamps.slice(keep)
	packet_rate_hz = float(_rate_stamps.size())


func poll(now_ms: int = -1) -> bool:
	var now: int = Time.get_ticks_msec() if now_ms < 0 else now_ms
	if not _listening:
		return false
	var drained: int = 0
	while _peer.get_available_packet_count() > 0 and drained < MAX_DRAIN_PER_POLL:
		var packet: PackedByteArray = _peer.get_packet()
		var err: int = _peer.get_packet_error()
		drained += 1
		if err != OK or packet.is_empty():
			dropped_packets += 1
			continue
		var ip: String = _peer.get_packet_ip()
		var parsed: Dictionary = parse_packet(packet, mode)
		if bool(parsed.get("ok", false)):
			_ingest(parsed, ip, now)
			continue
		var beacon: Dictionary = parse_beacon(packet)
		if bool(beacon.get("ok", false)):
			_on_beacon(str(beacon.get("protocol", "")), ip, now)
			continue
		dropped_packets += 1
	_update_rate(now)
	_service_activation(now)
	if last_packet_ms >= 0 and (now - last_packet_ms) > failsafe_ms:
		if connected:
			connected = false
			failsafe = true
			sticks = Vector4.ZERO
			arm_switch_on = false
			arm_switch_safe = true
			packet_rate_hz = 0.0
	return is_active()


func is_activating() -> bool:
	return _listening and _beacon_pending and not is_active() and not discovered_ip.is_empty()


func activation_in_flight() -> bool:
	return _http != null


func status_text() -> String:
	if mode == "off":
		return "Off"
	if not bind_error.is_empty():
		return bind_error
	if is_active():
		var proto: String = "TBS" if detected_protocol == "tbs" else "ELRS"
		return "Connected · %s · %d Hz" % [proto, roundi(packet_rate_hz)]
	if is_activating():
		var bproto: String = "TBS" if discovered_protocol == "tbs" else "ELRS"
		return "Activating %s · %s" % [bproto, discovered_ip]
	if failsafe:
		return "Signal lost · UDP :%d" % port
	return "Listening on UDP :%d" % port


func snapshot() -> Dictionary:
	return {
		"listening": _listening,
		"connected": is_active(),
		"failsafe": failsafe,
		"mode": mode,
		"port": port,
		"protocol": detected_protocol,
		"source_ip": source_ip,
		"rate_hz": packet_rate_hz,
		"sticks": sticks,
		"axes": axes,
		"arm_on": arm_switch_on,
		"arm_safe": arm_switch_safe,
		"aux_mode": aux_mode,
		"packet_count": packet_count,
		"dropped_packets": dropped_packets,
		"bind_error": bind_error,
		"discovered_ip": discovered_ip,
		"discovered_protocol": discovered_protocol,
		"activation_attempts": activation_attempts,
		"status": status_text(),
	}


func _on_beacon(protocol: String, ip: String, now: int) -> void:
	# Beacons are never dropped packets, even when the current mode ignores them.
	if not beacon_allowed_in_mode(protocol, mode):
		return
	if ip.is_empty():
		return
	# While stick frames are flowing from another radio, ignore a second module's beacon.
	if is_active() and not source_ip.is_empty() and source_ip != ip:
		return
	discovered_ip = ip
	discovered_protocol = protocol
	if is_active():
		# Stick frames are flowing from this radio: no (re)activation needed.
		_beacon_pending = false
		return
	_beacon_pending = true
	_maybe_activate(ip, now)


func _maybe_activate(ip: String, now: int) -> void:
	if not auto_activate or ip.is_empty() or is_active():
		return
	if _http != null:
		return
	if _activation_last_by_ip.has(ip):
		var last: int = int(_activation_last_by_ip[ip])
		if now >= last and (now - last) < ACTIVATION_THROTTLE_MS:
			return
	_activation_last_by_ip[ip] = now
	last_activation_ms = now
	activation_attempts += 1
	var req: Dictionary = build_activation_request(ip)
	_start_http(ip, "joystick_begin", str(req["body"]))


func _start_http(ip: String, action: String, body: String) -> void:
	_close_http()
	var client: HTTPClient = HTTPClient.new()
	var err: int = client.connect_to_host(ip, activation_port)
	if err != OK:
		activation_fail_count += 1
		return
	_http = client
	_http_ip = ip
	_http_action = action
	_http_body = body
	_http_sent = false
	_http_started_wall_ms = Time.get_ticks_msec()


func _close_http() -> void:
	if _http != null:
		_http.close()
	_http = null
	_http_ip = ""
	_http_action = ""
	_http_body = ""
	_http_sent = false


## Advances the non-blocking HTTPClient a few steps; never waits on the network.
func _service_activation(now: int) -> void:
	# A beacon heard during the throttle window (or while a request was in flight) retries
	# once the cooldown has passed and no stick frames are flowing.
	if _beacon_pending and _http == null and not is_active() and not discovered_ip.is_empty():
		_maybe_activate(discovered_ip, now)
	if _http == null:
		return
	if is_active() and _http_action == "joystick_begin" and not _http_sent:
		# Stick frames started arriving before the request went out; nothing to activate.
		_close_http()
		return
	if Time.get_ticks_msec() - _http_started_wall_ms > ACTIVATION_TIMEOUT_MS:
		if not _http_sent or _http_action == "joystick_begin":
			activation_fail_count += 1
		_close_http()
		return
	for _step in range(ACTIVATION_MAX_STEPS_PER_POLL):
		if _http == null:
			return
		_http.poll()
		var st: int = _http.get_status()
		match st:
			HTTPClient.STATUS_RESOLVING, HTTPClient.STATUS_CONNECTING:
				continue
			HTTPClient.STATUS_CONNECTED:
				if not _http_sent:
					var headers: PackedStringArray = PackedStringArray([ACTIVATION_CONTENT_TYPE])
					var err: int = _http.request(HTTPClient.METHOD_POST, ACTIVATION_PATH, headers, _http_body)
					if err != OK:
						activation_fail_count += 1
						_close_http()
						return
					_http_sent = true
				elif not _http.has_response():
					continue
				else:
					_finish_http()
					return
			HTTPClient.STATUS_REQUESTING:
				continue
			HTTPClient.STATUS_BODY:
				_http.read_response_body_chunk()
				continue
			_:
				# Disconnected after the response, or any connection error: finish quietly.
				if _http_sent and (_http.has_response() or st == HTTPClient.STATUS_DISCONNECTED):
					_finish_http()
				else:
					activation_fail_count += 1
					_close_http()
				return


func _finish_http() -> void:
	var code: int = _http.get_response_code() if _http.has_response() else 0
	if _http_action == "joystick_begin":
		activation_last_status = code
		if code >= 200 and code < 300:
			activation_ok_count += 1
		else:
			activation_fail_count += 1
	_close_http()


## Best-effort, non-blocking joystick_end. Only sent immediately when a fresh non-blocking
## connection is already usable, which it never is synchronously; otherwise any pending
## activation client is simply closed. Kept separate so stop() never waits on the network.
func _release_discovered() -> void:
	_close_http()
