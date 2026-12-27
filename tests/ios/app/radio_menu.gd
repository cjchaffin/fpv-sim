extends VBoxContainer

var host
var rx
var address := LineEdit.new()
var mode_button := Button.new()
var mapping := Button.new()
var capture := Button.new()
var fly := Button.new()
var state := Label.new()
var help := Label.new()
var test_only := false

func setup(scene):
	host = scene
	rx = host.rx
	address.placeholder_text = "Transmitter IPv4"
	address.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_DEFAULT
	address.max_length = 15
	address.text_submitted.connect(func(_text): address.release_focus())
	var line := HBoxContainer.new()
	add_child(line)
	line.add_child(address)
	address.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	address.size_flags_stretch_ratio = 1.5
	line.add_child(mode_button)
	mode_button.pressed.connect(func():
		rx.disconnect_radio()
		rx.selected_mode = "tbs" if rx.selected_mode == "auto" else "auto")
	button(line,"CONNECT",func():
		address.release_focus()
		if not test_only:
			if rx.connect_radio(address.text.strip_edges()):
				rx.restore_cal = host.prefs.calibration if host.prefs.ip==rx.target else Vector2i.ZERO
				host.prefs.remember_radio(rx))
	line = HBoxContainer.new()
	add_child(line)
	line.add_child(mapping)
	mapping.pressed.connect(func():
		var next: int = rx.cycle_binding(true,1)
		if absi(next)<5:
			for ch in range(5,17):
				if ch not in [absi(rx.mode_binding),absi(rx.turtle_binding)]:
					next=ch
					break
		rx.set_bindings(next,rx.mode_binding,rx.turtle_binding)
		rx.interrupt()
		host.prefs.remember_radio(rx))
	line.add_child(capture)
	capture.pressed.connect(func():
		if rx.capture_tango(rx.tango_step(),Time.get_ticks_msec()):
			rx.restore_cal = Vector2i.ZERO
			host.prefs.remember_radio(rx)
		rx.interrupt())
	line.add_child(fly)
	fly.text = "FLY"
	fly.pressed.connect(func():
		if can_fly():host.begin_radio())
	button(line,"TOUCH",func():
		host.begin_touch(true))
	for label in [state,help]:
		add_child(label)
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.clip_text = true
	refresh()

func button(line: HBoxContainer, title: String, action: Callable):
	var b := Button.new()
	b.text = title
	b.pressed.connect(action)
	line.add_child(b)

func can_fly() -> bool:
	return rx.is_active() and rx.has_aux_arm() and not rx.calibrating() and rx.arm_switch_safe and rx.switches_valid() and rx.turtle_switch_safe

func refresh():
	fly.disabled = not can_fly()
	mode_button.text = rx.selected_mode.to_upper()
	mapping.text = "ARM CH%d%s" % [absi(rx.arm_binding)," INV" if rx.arm_binding < 0 else ""]
	capture.text = "CAL " + rx.tango_step().to_upper()
	capture.disabled = rx.tango_raw < 0 or not rx.arm_switch_safe
	state.text = rx.summary()
	help.text = rx.capture_hint(Time.get_ticks_msec()) if rx.tango_raw >= 0 and rx.tango_range.y == 0 else "AETR 1–4    •    Arm and Turtle OFF    •    "+host.prefs.MODES[host.prefs.mode]
	if help.text.is_empty():
		help.text = "Tap CAL to capture this endpoint."

func arrange(area: Rect2):
	var unit := minf(area.size.y*.05,area.size.x*.024)
	for line in get_children():
		var nodes = line.get_children() if line is HBoxContainer else [line]
		for item in nodes:
			item.add_theme_font_size_override("font_size",int(unit*.88))
			if line is HBoxContainer:
				item.size_flags_horizontal = Control.SIZE_EXPAND_FILL
				item.custom_minimum_size.y = unit*2.3
	position = area.position + area.size*Vector2(.05,.28)
	size = area.size*Vector2(.9,.44)
