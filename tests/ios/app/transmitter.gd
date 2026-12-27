extends "res://UdpJoystick.gd"

# The HTTP/UDP implementation lives entirely in the input layer.
var target := ""
var restore_cal := Vector2i.ZERO
var gate
var radio_ready := false
var radio_armed := false
var selected_mode := "auto"
var last_sample := -1
var notice := ""

func setup():
	gate = ClassDB.instantiate("KilnCore")
	set_bindings(5,0)

func interrupt():
	gate.interrupt()
	radio_ready = false
	radio_armed = false
	last_sample = -1

func disconnect_radio():
	interrupt()
	stop()
	target = ""
	restore_cal = Vector2i.ZERO
	notice = ""

static func local_target(address: String, interfaces: PackedStringArray) -> bool:
	if not address.is_valid_ip_address() or address.contains(":"):
		return false
	var octets := address.split(".")
	if octets.size() != 4 or address in interfaces:
		return false
	for part in octets:
		if str(int(part)) != part:
			return false
	var b := int(octets[1])
	if not (octets[0] == "10" or (octets[0] == "172" and b in range(16,32)) or (octets[0] == "192" and b == 168)):
		return false
	if int(octets[3]) in [0,255]:
		return false
	for own in interfaces:
		if own.get_slice_count(".") == 4 and own.rsplit(".",true,1)[0] == address.rsplit(".",true,1)[0]:
			return true
	return false

func connect_radio(address: String) -> bool:
	disconnect_radio()
	if not local_target(address,IP.get_local_addresses()):
		notice = "Enter a private IPv4 on the same /24 as this phone."
		return false
	if not configure(selected_mode,DEFAULT_PORT):
		notice = bind_error
		return false
	target = address
	request_stream(Time.get_ticks_msec())
	return true

func request_stream(now: int):
	if target.is_empty() or not is_listening():
		return
	discovered_ip = target
	discovered_protocol = "tbs" if mode == "auto" else mode
	_maybe_activate(target,now)

func _on_beacon(_protocol: String, _ip: String, _now: int) -> void:
	# No broadcast discovery or activation of a sender selected by a packet.
	pass

func _ingest(parsed: Dictionary, ip: String, now: int) -> void:
	if ip != target or target.is_empty():
		other_packets += 1
		return
	super._ingest(parsed,ip,now)
	# Apply a saved Tango range only to the selected sender and a fresh,
	# disarmed, confirmed-low sample. A high switch never arms on restore.
	if restore_cal.y>0 and tango_raw>=0 and not calibrating() and arm_switch_safe and abs(tango_raw-restore_cal.x)<=JITTER:
		tango_range = restore_cal
		restore_cal = Vector2i.ZERO
		sticks.w = _tango_throttle()
		interrupt()

func switches_valid() -> bool:
	return (not mode_required() or has_aux_mode()) and (not turtle_required() or has_aux_turtle())

func sample_radio(now: int, allow: bool, settled: bool, flipping := false):
	var prior := loss_count
	var valid := poll(now)
	if not valid:
		request_stream(now)
	var dt := .001 * (now-last_sample) if last_sample >= 0 else 0.0
	if not allow or not valid or prior != loss_count or not has_aux_arm() or not switches_valid() or calibrating() or dt > .25 or dt < 0:
		interrupt()
		return
	# Respect the stricter native threshold. Never turn a held-high reconnect
	# or premature arm edge into a later takeoff by lowering the stick.
	# Never interpret a simultaneous Turtle + ARM switch as a flight arm.
	# Normal flight keeps control until disarmed. Recovery requires a fresh
	# edge after it has actually been selected by the disarmed pilot.
	var safe_mode := not turtle_required() or (turtle_switch_on if flipping else turtle_switch_safe)
	if not radio_armed and (not safe_mode or not settled or sticks.w > .03):
		interrupt()
		return
	last_sample = now
	var state: Dictionary = gate.sample_udp(dt,sticks,false,true,arm_switch_on,arm_switch_safe,last_packet_ms)
	radio_armed = state.armed
	radio_ready = state.ready and sticks.w <= .03

func summary() -> String:
	if not notice.is_empty():
		return notice
	if not is_listening():
		return "Enter transmitter IPv4   •   UDP 11000   •   AETR"
	if not is_active():
		return "No signal   •   Allow Local Network and retry Connect"
	var hint := "ARMED" if radio_armed else "READY" if radio_ready else "Switch OFF · center · throttle ≤3%"
	return "%s   •   CH%d %s   •   %.1f%%   •   %s" % [status_text(),absi(arm_binding),"ON" if arm_switch_on else "OFF",100*sticks.w,hint]
