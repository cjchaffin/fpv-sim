extends RefCounted
## One same-machine race. Read fixed-length handshake fields and KMP1
## frames from the ordered TCP stream. No object deserialization or configurable address.

const Snapshot := preload("res://mp/Snapshot.gd")
const RaceLoop := preload("res://race/RaceLoop.gd")
const ADDRESS := "127.0.0.1"
const PORT := 38461
const COUNTDOWN_MS := int(RaceLoop.COUNTDOWN_SECONDS * 1000)
const TIMEOUT_MS := 2000
const SEND_MS := 25

enum Phase { CONNECT, MATCH, LAUNCH, READY, LIVE, CLOSED }

var phase := Phase.CONNECT
var error := ""
var local_id := 1
var start_ms := -1
var last_seq := -1
var last_stamp := -1
var server := TCPServer.new()
var socket: StreamPeerTCP
var _fleet
var _avatar_ready := false
var _course_id: String
var _class_id: String
var _signature: PackedByteArray
var _pending := PackedByteArray()
var _deadline: int
var _seq := 0
var _next_send := 0


func open(host: bool, course, aircraft: String, fleet, port := PORT) -> void:
	_fleet = fleet
	local_id = 1 if host else 2
	_deadline = Time.get_ticks_msec() + 30000
	if not course or not course.stock or not course.is_valid() or Snapshot.class_to_code(aircraft) < 0:
		close("Choose a stock course and aircraft class.")
		return
	_course_id = course.id
	_class_id = aircraft
	_signature = ("Kiln loopback v1|%s|%s|%s" % [
		Snapshot.versioned_map_id(course.location), Snapshot.versioned_class_id(aircraft),
		course.to_json()]).sha256_buffer()
	if host:
		if server.listen(port, ADDRESS) != OK:
			close("Local race port busy.")
	else:
		socket = StreamPeerTCP.new()
		if socket.connect_to_host(ADDRESS, port) != OK:
			close("Could not join local race.")


func close(reason := "") -> void:
	error = reason
	phase = Phase.CLOSED
	server.stop()
	if socket:
		socket.disconnect_from_host()
	if _avatar_ready:
		_fleet.remove_peer(3 - local_id)
		_avatar_ready = false


func launched() -> void:
	# The host schedules GO only after both local preflights succeeded.
	phase = Phase.READY
	if local_id == 2:
		_pending.append(1)


func elapsed_ms(now: int) -> int:
	return now - start_ms + COUNTDOWN_MS


func poll(now: int) -> void:
	if phase == Phase.CLOSED:
		return
	if now >= _deadline:
		close("Local race timed out.")
		return
	if server.is_listening():
		if not server.is_connection_available():
			return
		socket = server.take_connection()
		server.stop()
	socket.poll()
	if socket.get_status() == StreamPeerTCP.STATUS_CONNECTING:
		return
	if socket.get_status() != StreamPeerTCP.STATUS_CONNECTED:
		close("Local partner disconnected.")
		return
	if phase == Phase.CONNECT:
		socket.set_no_delay(true)
		_pending = _signature.duplicate()
		phase = Phase.MATCH
		_deadline = now + 5000
	if not _pending.is_empty():
		var result := socket.put_partial_data(_pending)
		if result[0] != OK:
			close("Local race send failed.")
			return
		_pending = _pending.slice(result[1])

	# Bound work per frame even if another local program fills the socket.
	for i in 8:
		var size := Snapshot.FIXED_HEADER_BYTES + _course_id.length()
		match phase:
			Phase.MATCH: size = _signature.size()
			Phase.READY: size = 1 if local_id == 1 else 8
			Phase.LIVE: pass
			_: return
		if socket.get_available_bytes() < size:
			return
		var read := socket.get_data(size)
		if read[0] != OK:
			close("Local race read failed.")
			return
		var data: PackedByteArray = read[1]
		match phase:
			Phase.MATCH:
				if data != _signature:
					close("Match the stock course and class in both games.")
					return
				# Building the quad on the first live packet can stall longer
				# than the snapshot age limit. Finish it before either side
				# signals readiness, while the race clock is still stopped.
				if _fleet.upsert_peer(3 - local_id, "", _class_id) == null:
					close("Could not create local race partner.")
					return
				_avatar_ready = true
				phase = Phase.LAUNCH
			Phase.READY:
				_schedule(data, now)
			Phase.LIVE:
				if not _receive(data, now):
					close("Invalid or stale local race snapshot.")
					return
				_deadline = now + TIMEOUT_MS


func _schedule(data: PackedByteArray, now: int) -> void:
	# Same OS clock across processes. Convert once to monotonic time.
	var wall := roundi(Time.get_unix_time_from_system() * 1000.0)
	if local_id == 1:
		if data[0] != 1:
			close("Invalid local ready message.")
			return
		start_ms = now + COUNTDOWN_MS
		var epoch := PackedByteArray()
		epoch.resize(8)
		epoch.encode_s64(0, wall + COUNTDOWN_MS)
		_pending.append_array(epoch)
	else:
		var epoch := data.decode_s64(0)
		if epoch <= wall or epoch > wall + COUNTDOWN_MS + 10:
			close("Invalid local start time.")
			return
		start_ms = now + (epoch - wall)
	phase = Phase.LIVE
	_deadline = now + TIMEOUT_MS


func _receive(data: PackedByteArray, now: int) -> bool:
	if data.slice(Snapshot.FIXED_HEADER_BYTES) != _course_id.to_utf8_buffer():
		return false
	var decoded := Snapshot.decode_binary(data)
	if not decoded.ok:
		return false
	var s: Dictionary = decoded.snapshot
	if s.peer_id != 3 - local_id or s.class_id != _class_id or s.course_id != _course_id:
		return false
	var age: int = elapsed_ms(now) - s.sim_ms
	if s.seq <= last_seq or s.sim_ms <= last_stamp or age < -100 or age > 500:
		return false
	if not _fleet.push_snapshot(s, now):
		return false
	last_seq = s.seq
	last_stamp = s.sim_ms
	return true


func publish(sample: Dictionary, lap: int, gate: int, now: int) -> void:
	if phase != Phase.LIVE or now < _next_send or not _pending.is_empty():
		return
	var snap := Snapshot.from_recording_sample(sample, local_id, _seq, _class_id,
		_course_id, lap, gate, elapsed_ms(now))
	_pending = Snapshot.encode_binary(snap)
	_seq += 1
	_next_send = now + SEND_MS
