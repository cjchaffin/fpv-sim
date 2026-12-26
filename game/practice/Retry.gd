extends RefCounted
## Private command journal for one live launch. Never load commands from DVR.
## The host owns pause, the fresh arm interlock and all UI transitions.

const MAX_TICK := 300000
const MAX_ROWS := 150000
const ROW := 64
const PAGE := 512
const LOW := Vector4.ZERO
const TRACE := ["tick", "drops", "elapsed", "p", "q", "v", "rates", "target", "motor", "rpm",
	"drive", "contacts", "impact", "peak", "volts", "amps", "mah", "soc", "hover", "ground",
	"armed", "firmware", "modes", "motor_limit", "camera_lag", "control_lag", "camera_p", "camera_q"]

var valid := false
var working := false
var ready := false
var error := ""
var target_tick := -1
var end_tick := 0
var progress := 0.
var state := {}
var mode := -1
var aux_position := 1000
var count: int:
	get: return _count
var byte_count: int:
	get: return _pages.size() * PAGE * ROW

var _core
var _identity := {}
var _tune := {}
var _spawn := Vector3.ZERO
var _yaw := 0.
var _origin := PackedByteArray()
var _pages: Array[PackedByteArray] = []
var _count := 0
var _drops := 0
var _cut := false
var _goal := 0
var _index := 0
var _reset_pending := false
var _restart_mode := -1


static func _configuration(core) -> Dictionary:
	var fc: Dictionary = core.firmware_state().duplicate(true)
	if fc.get("port", -1) != 0 or fc.get("clients", -1) != 0:
		return {}
	if fc.get("active", false) and not fc.has_all(["rate_profile", "pid_profile", "rc_rate", "p", "warn"]):
		return {}
	# Exclude live status, including the currently active mode. Keep the
	# actual profiles, rates, PID values, flags and battery thresholds.
	for key in ["inhibit", "reason", "battery", "modes"]:
		fc.erase(key)
	return fc


static func _valid_identity(id: Dictionary) -> bool:
	return id.get("location") is int and id.location >= 0 \
		and id.get("pad_id") is String and not id.pad_id.is_empty() \
		and id.get("aircraft_id") is String and not id.aircraft_id.is_empty() \
		and id.get("spec") is Dictionary and not id.spec.is_empty() \
		and id.get("mode_ranges", {}) is Dictionary


static func _state_ok(s: Dictionary) -> bool:
	if not s.has_all(TRACE) or not s.armed is bool or not s.firmware is bool:
		return false
	for key in ["tick", "drops", "contacts", "modes", "camera_lag", "control_lag"]:
		if not s[key] is int or s[key] < 0:
			return false
	for key in ["elapsed", "impact", "peak", "volts", "amps", "mah", "soc", "hover", "ground", "motor_limit"]:
		if typeof(s[key]) not in [TYPE_FLOAT, TYPE_INT] or not is_finite(s[key]):
			return false
	for key in ["p", "camera_p", "v", "rates", "target"]:
		if not s[key] is Vector3 or not s[key].is_finite():
			return false
	for key in ["motor", "rpm", "drive"]:
		if not s[key] is Vector4 or not s[key].is_finite():
			return false
	return s.q is Quaternion and s.q.is_normalized() and s.camera_q is Quaternion and s.camera_q.is_normalized()


static func _seal(s: Dictionary, channels: Vector4, arm: bool, requested: int, aux: int, cut: bool) -> PackedByteArray:
	# Cold starts must reproduce all outputs, including raw rate setpoints.
	var h := HashingContext.new()
	h.start(HashingContext.HASH_SHA256)
	h.update(var_to_bytes([channels, arm, requested, aux, cut, s.tick, s.drops, s.elapsed,
		s.p, s.q, s.v, s.rates, s.target, s.motor, s.rpm, s.drive, s.contacts, s.impact, s.peak,
		s.volts, s.amps, s.mah, s.soc, s.hover, s.ground, s.armed, s.firmware, s.modes,
		s.motor_limit, s.camera_lag, s.control_lag, s.camera_p, s.camera_q]))
	return h.finish()


static func _command_ok(v: Vector4, requested: int, aux: int) -> bool:
	return v.is_finite() and v == v.clampf(-1., 1.) and v.w >= 0. \
		and requested >= -1 and requested <= 2 and aux in [1000, 1500, 2000]


func _clear(reason: String) -> bool:
	error = reason
	valid = false
	ready = false
	working = false
	_reset_pending = false
	state = {}
	mode = -1
	aux_position = 1000
	_pages.clear()
	_count = 0
	end_tick = 0
	_identity.clear()
	_tune.clear()
	_origin.clear()
	_core = null
	return false


func _stop(reason: String, neutralize := true) -> bool:
	# interrupt() clears the gate and input delay but not the latched
	# motor commands. Give the virtual receiver two full OFF periods.
	var stopped := {}
	if is_instance_valid(_core):
		_core.interrupt()
		# A failed cold reset already inhibits the core. Never issue a
		# command to a failed or unexpected replacement controller.
		var fc: Dictionary = _core.firmware_state() if neutralize else {}
		if fc.get("port", -1) == 0 and fc.get("clients", -1) == 0:
			_core.select_mode(-1)
			_core.tick(.008, LOW, false, false)
			_core.interrupt()
		stopped = _core.telemetry()
	_clear(reason + " Reset to launch.")
	state = stopped
	return false


func invalidate(reason := "This flight changed.") -> void:
	if working:
		_stop(reason)
	else:
		_clear(reason)


func begin(core, identity: Dictionary, spawn: Vector3, yaw: float) -> bool:
	if working:
		return _stop("Retry interrupted by a new flight.")
	_clear("")
	target_tick = -1
	progress = 0.
	_drops = 0
	_cut = false
	if not is_instance_valid(core) or not _valid_identity(identity) or not spawn.is_finite() or not is_finite(yaw):
		return _clear("Missing launch identity.")
	if not core.has_method("reset_practice"):
		return _clear("Practice reset unavailable.")
	var s: Dictionary = core.telemetry()
	var tune := _configuration(core)
	if not _state_ok(s):
		return _clear("Incomplete launch telemetry.")
	if tune.is_empty() or tune.get("active") != s.firmware:
		return _clear("Close the controller link before launch.")
	if tune.active and not s.get("status", "").is_empty():
		return _clear("Controller reported a launch error.")
	if s.tick != 0 or s.drops != 0 or s.armed or s.p != spawn:
		return _clear("Retry needs a fresh launch.")
	_core = core
	_identity = identity.duplicate(true)
	_tune = tune
	_spawn = spawn
	_yaw = yaw
	var ranges: Dictionary = identity.get("mode_ranges", {})
	_restart_mode = 0 if tune.active and tune.get("modes_available", false) and (ranges.get("angle", 0) or ranges.get("horizon", 0)) else -1
	_origin = _seal(s, LOW, false, -1, 1000, false)
	valid = true
	return true


func interrupt() -> void:
	# Call beside each live core.interrupt(), including pauses with no
	# elapsed simulation time. Repeated interruptions coalesce.
	if working:
		_stop("Retry was interrupted.")
	elif valid:
		_cut = true


func capture(s: Dictionary, channels: Vector4, arm: bool, requested := -1, aux := 1000) -> bool:
	if working:
		return _stop("Live input interrupted retry.")
	if not valid:
		return false
	ready = false
	if not _command_ok(channels, requested, aux) or not _state_ok(s) or s.firmware != _tune.active \
			or (requested >= 0 and not (_tune.active and _tune.get("modes_available", false))):
		return _clear("Invalid flight command.")
	var moved: int = s.tick - end_tick
	var lost: int = s.drops - _drops
	if moved < 0 or moved > 100 or lost < 0 or lost > 150 or (lost and moved != 100):
		return _clear("Missing command boundary. Reset for retry.")
	if not moved:
		return true
	if _count >= MAX_ROWS or s.tick > MAX_TICK:
		return _clear("Retry limit reached. Reset to start a new flight.")
	var i := (_count % PAGE) * ROW
	if i == 0:
		var page := PackedByteArray()
		page.resize(PAGE * ROW)
		_pages.append(page)
	var b := _pages[_count / PAGE]
	b.encode_u32(i, s.tick)
	b.encode_u32(i + 4, s.drops)
	for axis in 4:
		b.encode_float(i + 8 + axis * 4, channels[axis])
	b.encode_u8(i + 24, int(arm))
	b.encode_u8(i + 25, int(_cut))
	b.encode_u8(i + 26, requested + 1)
	b.encode_u16(i + 28, aux)
	var digest := _seal(s, channels, arm, requested, aux, _cut)
	for j in range(0, 32, 8):
		b.encode_s64(i + 32 + j, digest.decode_s64(j))
	end_tick = s.tick
	_drops = s.drops
	_count += 1
	_cut = false
	return true


func _tick(index: int) -> int:
	return _pages[index / PAGE].decode_u32((index % PAGE) * ROW)


func _commands(ms: float) -> int:
	var lo := 0
	var hi := _count
	while lo < hi:
		var mid := (lo + hi) >> 1
		if _tick(mid) <= ms:
			lo = mid + 1
		else:
			hi = mid
	return lo


func snap(ms: float) -> int:
	if not valid or not _count or not is_finite(ms) or ms < 0 or ms > end_tick:
		return -1
	var length := _commands(ms)
	return _tick(length - 1) if length else 0


func _guard(identity: Dictionary) -> String:
	if not is_instance_valid(_core):
		return "Flight core unavailable."
	if _identity != identity:
		return "Aircraft, map or setup changed."
	if _configuration(_core) != _tune:
		return "Controller settings or connection changed."
	return ""


static func _channels(b: PackedByteArray, i: int) -> Vector4:
	return Vector4(b.decode_float(i + 8), b.decode_float(i + 12), b.decode_float(i + 16), b.decode_float(i + 20))


func _matches(s: Dictionary, length: int) -> bool:
	if not _state_ok(s):
		return false
	if not length:
		return _origin == _seal(s, LOW, false, -1, 1000, false)
	var index := length - 1
	var b := _pages[index / PAGE]
	var i := (index % PAGE) * ROW
	return s.tick == b.decode_u32(i) and s.drops == b.decode_u32(i + 4) \
		and b.slice(i + 32, i + ROW) == _seal(s, _channels(b, i), bool(b[i + 24]),
			b[i + 26] - 1, b.decode_u16(i + 28), bool(b[i + 25]))


func start(identity: Dictionary, ms: float) -> bool:
	if working:
		return _stop("Another retry was requested.")
	if not valid:
		return false
	target_tick = snap(ms)
	if target_tick < 0 or target_tick >= end_tick:
		return _stop("Select an earlier recorded moment.")
	var reason := _guard(identity)
	if reason:
		return _stop(reason)
	if not _matches(_core.telemetry(), _count):
		return _stop("Live flight no longer matches.")
	_goal = _commands(ms)
	_index = 0
	_reset_pending = true
	progress = 0.
	ready = false
	working = true
	state = {}
	_core.interrupt()
	return true


func cancel() -> void:
	if working:
		_stop("Retry canceled.")


func _finish(s: Dictionary) -> bool:
	if s.soc <= 0.:
		return _stop("Invalid or depleted flight state.")
	# The exact pose is already in the native solver. Pause on that pose,
	# empty the delayed command queue and require a new low-throttle arm.
	_core.interrupt()
	state = s
	end_tick = s.tick
	_drops = s.drops
	_count = _goal
	_pages.resize((_count + PAGE - 1) / PAGE)
	if _count % PAGE:
		var last := _pages.back() as PackedByteArray
		last.resize((_count % PAGE) * ROW)
		last.resize(PAGE * ROW)
	_cut = true
	working = false
	ready = true
	progress = 1.
	return false


func step(identity: Dictionary, budget_us := 2500) -> bool:
	if not working:
		return false
	var reason := _guard(identity)
	if reason:
		return _stop(reason)
	if _reset_pending:
		# Match live launch exactly. Native code owns the cold controller,
		# pending-change check and pad reset. No second reset or fallback.
		_reset_pending = false
		if not _core.reset_practice(_spawn, _yaw):
			return _stop("Practice reset failed.", false)
		reason = _guard(identity)
		if reason:
			return _stop(reason, false)
		var origin: Dictionary = _core.telemetry()
		if _tune.active and not origin.get("status", "").is_empty():
			return _stop("Controller reported a reset error.", false)
		if not _matches(origin, 0):
			return _stop("Launch state changed.", false)
		mode = _restart_mode
		aux_position = 1000
		if not _core.select_mode(mode):
			return _stop("Flight mode unavailable.", false)
		return true if _goal else _finish(origin)
	var deadline := Time.get_ticks_usec() + clampi(budget_us, 1, 8000)
	var s: Dictionary = _core.telemetry()
	if not _matches(s, _index):
		return _stop("Flight advanced outside retry.")
	while _index < _goal:
		var b := _pages[_index / PAGE]
		var i := (_index % PAGE) * ROW
		var next := b.decode_u32(i)
		var moved: int = next - s.tick
		var lost: int = b.decode_u32(i + 4) - s.drops
		var channels := _channels(b, i)
		var desired := b[i + 26] - 1
		aux_position = b.decode_u16(i + 28)
		if not _command_ok(channels, desired, aux_position) or b[i + 24] > 1 or b[i + 25] > 1 \
				or moved <= 0 or moved > 100 or lost < 0 or lost > 150 or (lost and moved != 100):
			return _stop("Invalid command history.")
		if b[i + 25]:
			_core.interrupt()
		if desired != mode:
			if not _core.select_mode(desired):
				return _stop("Flight mode unavailable.")
			mode = desired
		# Reproduce executed ticks and discarded steps. The final pause
		# clears the host's fractional frame remainder just like live pause.
		_core.tick((moved + lost) * .001, channels, bool(b[i + 24]), false)
		s = _core.telemetry()
		_index += 1
		if not _matches(s, _index):
			return _stop("Flight diverged at %d ms." % next)
		progress = float(next) / target_tick
		if _index == _goal:
			return _finish(s)
		if Time.get_ticks_usec() >= deadline:
			return true
	return _stop("Incomplete command history.")
