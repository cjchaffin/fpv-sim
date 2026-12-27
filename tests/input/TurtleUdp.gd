extends SceneTree
## Headless switch and profile regression using synthetic frames only.

const Joystick = preload("res://input/UdpJoystick.gd")
const Profiles = preload("res://Profiles.gd")

var checks := 0
var failures := 0


func expect(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		print("TURTLE_UDP_FAIL ",label)


func switches() -> void:
	var rx := Joystick.new()
	expect(not rx.turtle_required() and Joystick.turtle_label(0) == "Key U", "keyboard default")
	expect(rx.next_turtle_binding(1) == 7 and rx.next_turtle_binding(-1) == -16, "skip automatic CH5/6")
	for invalid in [1, -1, 4, -5, 6, 17]:
		expect(not rx.set_bindings(1, 1, invalid) and rx.turtle_binding == 0, "reject invalid or shared channel")
	expect(rx.set_bindings(0, 0, -5), "released CH5 available")
	expect(rx.cycle_binding(true, -1) == -16, "skip automatic arm on Turtle channel")
	expect(rx.cycle_binding(false, 1) == 6, "skip both directions of occupied CH5")
	expect(rx.set_bindings(1, 1, 0), "restore auto")
	for direction in [-1, 1]:
		var seen := {}
		for step in 21:
			var choice := rx.next_turtle_binding(direction)
			expect(not seen.has(choice) and rx.set_bindings(1, 1, choice), "cycle free channels in both directions")
			seen[choice] = true
		expect(rx.turtle_binding == 0, "return to keyboard")
	expect(rx.set_bindings(5, -6, -16), "bind reversed CH16")
	var values := [0., 0., -1., 0., 1., -1., 0., 0., 0., 0., 0., 0., 0., 0., 0., 1.]
	var now := 10
	var send := func(ch: Array, stamp: int):
		var packet := Joystick.encode_elrs_packet(ch, Joystick.ELRS_FMT_US, true)
		rx._ingest(Joystick.parse_packet(packet, "auto"), "127.0.0.1", stamp)
	send.call(values, now)
	expect(rx.has_aux_turtle() and rx.turtle_switch_safe and not rx.turtle_switch_on, "reversed off")
	expect(rx.arm_switch_on and rx.aux_mode_us() == 2000, "arm and mode remain independent")
	values[15] = 0.
	send.call(values, now + 10)
	expect(not rx.turtle_switch_safe and not rx.turtle_switch_on, "middle is neither safe nor on")
	values[15] = -1.
	send.call(values, now + 20)
	expect(rx.turtle_switch_on and not rx.turtle_switch_safe, "reversed on")
	var stamp := rx.loss_count
	send.call(values.slice(0, 15), now + 30)
	expect(rx.turtle_required() and not rx.has_aux_turtle(), "missing never changes binding")
	expect(not rx.turtle_switch_on and not rx.turtle_switch_safe, "missing is not a safe off")
	send.call(values, now + 30)
	expect(rx.loss_count == stamp + 1 and rx.has_aux_turtle(), "same-poll restoration still reports loss")
	rx._expire("Synthetic timeout")
	expect(not rx.has_aux_turtle() and not rx.turtle_switch_safe and not rx.turtle_switch_on, "timeout")
	expect(rx.set_bindings(5, -6, 16) and not rx.has_aux_turtle(), "require fresh sample on reversal")
	values[15] = 1.
	send.call(values, now + 40)
	expect(rx.turtle_switch_on and not rx.turtle_switch_safe, "forward on")
	expect(rx.set_bindings(1, 1) and not rx.turtle_required() and rx.turtle_switch_safe, "legacy API")


func profiles() -> void:
	var path := "user://turtle-udp-%d.json" % Time.get_ticks_usec()
	var data := Profiles.new(path)
	data.global_settings.merge({"input":"udp", "udp_mode":"auto", "udp_turtle":0}, true)
	expect(data.store() and not FileAccess.get_file_as_string(path).contains("udp_turtle"), "omit default")
	data.global_settings.udp_turtle = -12
	expect(data.store(), "store reversed switch")
	var loaded := Profiles.new(path)
	expect(loaded.restore() and loaded.global_settings.get("udp_turtle") == -12, "restore channel and direction")
	for bad in [1, -1, 2, 17, -17, 7.25, "9", false, -5, 6]:
		loaded.global_settings.udp_turtle = bad
		expect(not loaded.store(), "refuse invalid assignment")
	var retained := Profiles.new(path)
	expect(retained.restore() and retained.global_settings.get("udp_turtle") == -12, "retain previous mapping")
	var conflict := FileAccess.open(path, FileAccess.WRITE)
	conflict.store_string(JSON.stringify({"version":1, "airframes":[{"id":"k5","parts":{}}],
			"options":{"input":"udp","udp_mode":"auto","udp_arm":-9,"udp_turtle":9}}))
	conflict.close()
	var rejected := Profiles.new(path)
	expect(rejected.restore() and rejected.global_settings.input == "keys" and not rejected.global_settings.has("udp_mode"), "reject overlapping saved assignments")
	for suffix in ["", ".bak", ".new", ".bak.new"]:
		if FileAccess.file_exists(path + suffix):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(path + suffix))


func _init() -> void:
	switches()
	profiles()
	print("TURTLE_UDP %d/%d %s" % [checks - failures, checks, "PASS" if not failures else "FAIL"])
	quit(1 if failures else 0)
