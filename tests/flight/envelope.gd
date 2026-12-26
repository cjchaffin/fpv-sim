extends SceneTree

## Export exact physical inputs from the game catalog for envelope.cpp.
const Parts = preload("res://catalog/Catalog.gd")
const AXES = ["frame", "motor", "prop", "battery", "esc"]
var out: FileAccess
var count := 0

func _initialize():
	var args := OS.get_cmdline_user_args()
	if args.size() != 1 or not args[0].is_absolute_path() or FileAccess.file_exists(args[0]):
		push_error("Pass one new absolute output file in scratch.")
		quit(1)
		return
	out = FileAccess.open(args[0], FileAccess.WRITE)
	if not out:
		quit(1)
		return
	var light := Parts.change(Parts.defaults(), "camera", "sd_cam")
	light.merge({"fc":"f4", "receiver":"rx24", "accessory":"none"}, true)
	var loaded := Parts.defaults()
	loaded.merge({"action_cam":"full", "antenna":"long", "gps":"gnss",
		"accessory":"armor", "ballast":"b100"}, true)
	for condition in [["standard", Parts.defaults()], ["light", light], ["loaded", loaded]]:
		emit_build(condition[0], condition[1], 0)
	out.close()
	print("Flight fixtures ", count)
	quit(0)

func emit_build(label: String, selection: Dictionary, i: int):
	if i < AXES.size():
		for item in Parts.options(AXES[i]):
			selection[AXES[i]] = item.id
			emit_build(label, selection, i+1)
		return
	var d := Parts.spec(selection)
	assert(d.compatible, "Unexpected incompatible fixture")
	var line := PackedStringArray([label])
	for key in AXES:
		line.append(selection[key])
	for value in [
		d.mass_kg, d.cg.x, d.cg.y, d.cg.z, d.inertia.x, d.inertia.y, d.inertia.z,
		d.drag_area.x, d.drag_area.y, d.drag_area.z, d.wheelbase_m, d.kv,
		d.rotor_inertia, d.winding_ohm, d.prop_inches, d.pitch_inches, d.blades,
		d.cells, d.capacity_mah, d.resistance_ohm, d.esc_amps, d.avionics_watts,
		int(d.xing_5140_fit),
	]:
		line.append("%.17f" % value if value is float else str(value))
	out.store_line(" ".join(line))
	count += 1
