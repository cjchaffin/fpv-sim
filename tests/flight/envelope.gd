extends SceneTree

## Export exact physical inputs from the game catalog for envelope.cpp.
const Parts = preload("res://catalog/Catalog.gd")
const AXES = ["frame", "motor", "prop", "battery", "esc"]
const ORIGINAL = {
	"frame": ["yard225", "light215", "brace235"],
	"motor": ["m1850", "m1750", "m1950", "xing2"],
	"prop": ["tri43", "tri35", "bi40", "hqv2", "bms", "p5140"],
	"battery": ["p1300", "p1550", "rl3", "rl5"],
	"esc": ["fifty", "compact", "sixty"]
}
var out: FileAccess
var legacy: FileAccess
var rejected: FileAccess
var count := 0
var retained := 0
var blocked := 0
var failed := false

func _initialize():
	var args := OS.get_cmdline_user_args()
	if DisplayServer.get_name() != "headless" or args.size() != 1 or not args[0].is_absolute_path():
		push_error("Pass one new absolute output file in scratch.")
		quit(1)
		return
	for path in [args[0], args[0]+".legacy", args[0]+".rejected.tsv"]:
		if FileAccess.file_exists(path) or DirAccess.dir_exists_absolute(path):
			push_error("Use a new destination for all fixture files.")
			quit(1)
			return
	out = FileAccess.open(args[0], FileAccess.WRITE)
	legacy = FileAccess.open(args[0]+".legacy", FileAccess.WRITE)
	rejected = FileAccess.open(args[0]+".rejected.tsv", FileAccess.WRITE)
	if not out or not legacy or not rejected:
		push_error("Could not open the fixture files.")
		quit(1)
		return
	rejected.store_line("load\tframe\tmotor\tprop\tbattery\tesc\twarnings")
	var light := Parts.change(Parts.defaults(), "camera", "sd_cam")
	light.merge({"fc":"f4", "receiver":"rx24", "accessory":"none"}, true)
	var loaded := Parts.defaults()
	loaded.merge({"action_cam":"full", "antenna":"long", "gps":"gnss",
		"accessory":"armor", "ballast":"b100"}, true)
	for condition in [["standard", Parts.defaults()], ["light", light], ["loaded", loaded]]:
		emit_build(condition[0], condition[1], 0)
	for stream in [out, legacy, rejected]:
		stream.flush()
		if stream.get_error() != OK:
			failed = true
		stream.close()
	if failed or count != 18630 or blocked != 14445 or retained != 2592:
		push_error("Flight coverage changed or export failed.")
		quit(1)
		return
	print("Flight fixtures ", count, " accepted, ", blocked, " rejected, ", retained, " legacy")
	quit(0)

func emit_build(label: String, selection: Dictionary, i: int):
	if i < AXES.size():
		for item in Parts.options(AXES[i]):
			selection[AXES[i]] = item.id
			emit_build(label, selection, i+1)
		return
	# Keep raw cross-products. Linked edits would hide a rejected setup
	# by silently testing a different compatible build in its place.
	var d := Parts.spec(selection)
	var original := true
	var line := PackedStringArray([label])
	for key in AXES:
		line.append(selection[key])
		if selection[key] not in ORIGINAL[key]:
			original = false
	if d.selection != selection:
		failed = true
	if not d.compatible:
		if original or d.warnings.is_empty():
			failed = true
		line.append(" | ".join(d.warnings))
		rejected.store_line("\t".join(line))
		blocked += 1
		return
	for value in [
		d.mass_kg, d.cg.x, d.cg.y, d.cg.z, d.inertia.x, d.inertia.y, d.inertia.z,
		d.drag_area.x, d.drag_area.y, d.drag_area.z, d.wheelbase_m, d.kv,
		d.rotor_inertia, d.winding_ohm, d.prop_inches, d.pitch_inches, d.blades,
		d.cells, d.capacity_mah, d.resistance_ohm, d.esc_amps, d.avionics_watts,
		int(d.xing_5140_fit),
	]:
		line.append("%.17f" % value if value is float else str(value))
	var row := " ".join(line)
	out.store_line(row)
	if original:
		legacy.store_line(row)
		retained += 1
	count += 1
