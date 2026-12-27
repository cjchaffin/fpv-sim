extends SceneTree
## Asset-host import. Pack mip chains once, without device-side JPEG decoding.
## Run from an empty external staging directory after generating Northbank.
const TILES := [
	"worn_asphalt", "damaged_concrete_floor_02", "leafy_grass", "cracked_concrete",
	"aerial_grass_rock", "factory_brick", "rusty_metal_02", "green_metal_rust",
	"concrete_wall_006", "worn_corrugated_iron", "metal_plate", "rusty_painted_metal",
	"pine_tree_01_bark", "nettle_plant", "grass_medium_01", "canopy"]
var file: FileAccess

func store(data: PackedByteArray):
	var packed := data.compress(FileAccess.COMPRESSION_DEFLATE)
	file.store_32(data.size())
	file.store_32(packed.size())
	file.store_buffer(packed)

func _init():
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		quit(2)
		return
	var source := args[0].path_join("game/surface")
	var stage := args[1]
	file = FileAccess.open(stage.path_join("layers.bin"),FileAccess.WRITE)
	for name in TILES:
		var path := source.path_join(name+"_diff_1k.jpg")
		if name == "canopy":
			path = stage.path_join("Northbank-canopy.png")
		var layer := Image.load_from_file(path)
		if not layer or layer.is_empty():
			quit(3)
			return
		layer.convert(Image.FORMAT_RGBA8)
		if name in ["nettle_plant","grass_medium_01"]:
			var mask := Image.load_from_file(source.path_join(name+"_alpha_1k.jpg"))
			if not mask or mask.get_size() != layer.get_size():
				quit(4)
				return
			var colors := layer.get_data()
			mask.convert(Image.FORMAT_R8)
			var alpha := mask.get_data()
			for i in alpha.size():
				colors[i*4+3] = alpha[i]
			layer = Image.create_from_data(layer.get_width(),layer.get_height(),false,Image.FORMAT_RGBA8,colors)
		layer.resize(512,512,Image.INTERPOLATE_LANCZOS)
		if layer.generate_mipmaps() != OK:
			quit(5)
			return
		store(layer.get_data())
	var sky := Image.load_from_file(source.path_join("industrial_sunset_02_puresky_4k.hdr"))
	if not sky or sky.is_empty():
		quit(6)
		return
	sky.resize(2048,1024,Image.INTERPOLATE_BILINEAR)
	sky.convert(Image.FORMAT_RGBE9995)
	store(sky.get_data())
	print("Northbank textures ",TILES.size()," + sky, ",file.get_position()," bytes")
	file.close()
	quit()
