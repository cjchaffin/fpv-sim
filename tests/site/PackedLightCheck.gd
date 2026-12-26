extends SceneTree

# Read only the two files. The renderer uses this same plane reader.
const World = preload("res://site/World.gd")

func compare(raw: FileAccess, packed: FileAccess) -> bool:
	if not raw or not packed or raw.get_length() != 301989904:
		return false
	if raw.get_buffer(4).get_string_from_ascii() != "KL02" or packed.get_buffer(4).get_string_from_ascii() != "KL03":
		return false
	for expected in [2048, 40, 8192]:
		if raw.get_32() != expected or packed.get_32() != expected:
			return false
	for i in 42:
		var side := 2048 if i < 40 else 8192
		var original := World.read_light_plane(raw, side * side, false)
		var decoded := World.read_light_plane(packed, side * side, true)
		if decoded.size() != side * side or decoded != original:
			printerr("Different light plane ", i)
			return false
	return raw.get_position() == raw.get_length() and packed.get_position() == packed.get_length()

func _initialize():
	var args := OS.get_cmdline_user_args()
	if args.size() != 1 or not args[0].is_absolute_path():
		printerr("Pass the absolute path of the original KL02 file after --")
		quit(2)
		return
	if not compare(FileAccess.open(args[0], FileAccess.READ), FileAccess.open("res://Estuary-light.site", FileAccess.READ)):
		quit(1)
		return
	print("LIGHT_PACK PASS 42 planes, 301989888 identical R8 samples")
	quit(0)
