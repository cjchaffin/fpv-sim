extends Node3D
## N-drone remote aircraft manager (1..16 peers) decoupled from Kiln's 1 kHz
## flight core. Drives both future 2.0 live network peers and 1.5 multi-ghost
## .kvr replay through the exact same RemoteCraft snapshot pipeline.

const Snapshot := preload("res://mp/Snapshot.gd")
const RemoteCraft := preload("res://mp/RemoteCraft.gd")
const Fleet := preload("res://catalog/Fleet.gd")

const MAX_PEERS := Snapshot.MAX_PEERS
const GHOST_PEER_BASE := 1000
const GHOST_SAMPLE_STEP_MS := 16.6667 # 60 Hz snapshot cadence

const PALETTE: Array[Color] = [
	Color("d4fc54"), # Kiln Lime
	Color("4ae3f7"), # Cyan
	Color("ff6b4a"), # Signal Coral
	Color("f7c948"), # Amber
	Color("c084fc"), # Violet
	Color("34d399"), # Mint
	Color("fb7185"), # Rose
	Color("60a5fa"), # Sky
]

var stale_timeout_ms: float = RemoteCraft.DEFAULT_STALE_TIMEOUT_MS
var jitter_buffer_ms: float = RemoteCraft.DEFAULT_JITTER_BUFFER_MS
var max_extrap_ms: float = RemoteCraft.DEFAULT_MAX_EXTRAP_MS
var show_labels: bool = true
var show_trails: bool = true

var _peers: Dictionary = {} # int peer_id -> RemoteCraft
var _ghosts: Dictionary = {} # int peer_id -> Dictionary {recording, arm_tick, end_tick, class_id, course_id, seq, last_emitted_ms}
var _next_ghost_id: int = GHOST_PEER_BASE


func peer_count() -> int:
	return _peers.size()


func peer_ids() -> Array[int]:
	var ids: Array[int] = []
	for k in _peers.keys():
		ids.append(int(k))
	ids.sort()
	return ids


func get_peer(peer_id: int):
	return _peers.get(peer_id, null)


func color_for_peer(peer_id: int) -> Color:
	return PALETTE[posmod(peer_id - 1, PALETTE.size())]


func upsert_peer(
	peer_id: int,
	callsign: String = "",
	class_id: String = "freestyle5",
	accent: Variant = null,
	is_ghost_peer: bool = false
):
	if peer_id < 1:
		return null
	if _peers.has(peer_id):
		var existing = _peers[peer_id]
		if not callsign.is_empty():
			existing.callsign = callsign.strip_edges().left(24)
			existing._sync_label()
		existing.is_ghost = is_ghost_peer
		return existing
	if _peers.size() >= MAX_PEERS:
		return null
	var craft = RemoteCraft.new()
	craft.jitter_buffer_ms = 0.0 if is_ghost_peer else jitter_buffer_ms
	craft.max_extrap_ms = max_extrap_ms
	craft.is_ghost = is_ghost_peer
	var col: Color = accent if accent is Color else color_for_peer(peer_id)
	craft.configure(peer_id, callsign, Fleet.normalize_class(class_id), col, show_labels, show_trails)
	add_child(craft)
	_peers[peer_id] = craft
	return craft


func push_snapshot(snap: Dictionary, recv_time_ms: float = -1.0) -> bool:
	var check: Dictionary = Snapshot.validate(snap)
	if not bool(check["ok"]):
		return false
	var clean: Dictionary = check["snapshot"]
	var pid: int = int(clean["peer_id"])
	var craft = _peers.get(pid, null)
	if craft == null:
		craft = upsert_peer(pid, "", String(clean["class_id"]))
		if craft == null:
			return false
	return craft.push_snapshot(clean, recv_time_ms)


func push_binary_packet(bytes: PackedByteArray, recv_time_ms: float = -1.0) -> bool:
	var decoded: Dictionary = Snapshot.decode_binary(bytes)
	if not bool(decoded["ok"]):
		return false
	return push_snapshot(decoded["snapshot"] as Dictionary, recv_time_ms)


func remove_peer(peer_id: int) -> bool:
	_ghosts.erase(peer_id)
	if not _peers.has(peer_id):
		return false
	var craft: Node = _peers[peer_id]
	_peers.erase(peer_id)
	if is_instance_valid(craft):
		if craft.get_parent() == self:
			remove_child(craft)
		craft.free()
	return true


func clear_all() -> void:
	_ghosts.clear()
	var ids: Array[int] = peer_ids()
	for pid in ids:
		remove_peer(pid)


func step(render_ms: float, dt: float, now_wall_ms: float = -1.0) -> int:
	var wall_ms: float = now_wall_ms if now_wall_ms >= 0.0 else render_ms
	var to_remove: Array[int] = []
	for pid in _peers.keys():
		var craft = _peers[pid]
		if craft.is_stale(wall_ms, stale_timeout_ms):
			to_remove.append(int(pid))
		else:
			craft.step(render_ms, dt)
	for pid in to_remove:
		remove_peer(pid)
	return _peers.size()


func attach_ghost_recording(
	recording,
	callsign: String = "Ghost",
	class_id: String = "freestyle5",
	course_id: String = "",
	peer_id: int = -1,
	accent: Variant = null
) -> int:
	if recording == null or recording.count < 2:
		return -1
	var arm_tick: int = recording.first_arm_tick()
	if arm_tick < 0:
		arm_tick = recording.start_tick
	var end_tick: int = recording.end_tick
	if end_tick <= arm_tick:
		return -1

	var pid: int = peer_id
	if pid < 1:
		while _peers.has(_next_ghost_id) or _ghosts.has(_next_ghost_id):
			_next_ghost_id += 1
		pid = _next_ghost_id
		_next_ghost_id += 1

	var craft = upsert_peer(pid, callsign, Fleet.normalize_class(class_id), accent, true)
	if craft == null:
		return -1

	_ghosts[pid] = {
		"recording": recording,
		"arm_tick": arm_tick,
		"end_tick": end_tick,
		"class_id": Fleet.normalize_class(class_id),
		"course_id": course_id,
		"seq": 0,
		"last_emitted_ms": -1000.0,
	}
	return pid


func clear_ghosts() -> void:
	var gids: Array[int] = []
	for k in _ghosts.keys():
		gids.append(int(k))
	for pid in gids:
		remove_peer(pid)


func step_ghosts(elapsed_ms: float, dt: float) -> int:
	var clamped_ms: float = maxf(0.0, elapsed_ms)
	for pid_v in _ghosts.keys():
		var pid: int = int(pid_v)
		var entry: Dictionary = _ghosts[pid]
		var rec = entry["recording"]
		var arm_tick: int = int(entry["arm_tick"])
		var end_tick: int = int(entry["end_tick"])
		var dur_ms: int = end_tick - arm_tick
		var sample_rel_ms: float = minf(clamped_ms, float(dur_ms))
		var last_ms: float = float(entry["last_emitted_ms"])

		if last_ms < 0.0 or (sample_rel_ms - last_ms) >= GHOST_SAMPLE_STEP_MS or sample_rel_ms < last_ms:
			var sample_dict: Dictionary = rec.sample(float(arm_tick) + sample_rel_ms)
			if not sample_dict.is_empty():
				var seq: int = int(entry["seq"])
				var snap: Dictionary = Snapshot.from_recording_sample(
					sample_dict,
					pid,
					seq,
					String(entry["class_id"]),
					String(entry["course_id"]),
					0,
					0,
					roundi(sample_rel_ms)
				)
				push_snapshot(snap, clamped_ms)
				entry["seq"] = seq + 1
				entry["last_emitted_ms"] = sample_rel_ms

	return step(clamped_ms, dt, clamped_ms)
