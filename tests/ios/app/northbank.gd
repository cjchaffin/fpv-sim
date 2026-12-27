extends Node3D
## Only the verified NB1 asset stream may back the active pilot. The light
## atlas, spatial batching and visibility ranges have no physics authority.
const Build = preload("res://NorthbankBuild.gd")
const PATH := "res://Northbank.nbk"
const FONT := preload("res://BarlowCondensed-Bold.ttf")
const SHADERS := [preload("res://works.gdshader"),preload("res://yard.gdshader"),preload("res://leaves.gdshader")]
const SKY := preload("res://light.gdshader")
const SOLIDS := 425480
const FACES := 760726
var meta: Dictionary
var batches := 0
var face_count := 0
var materials: Array[ShaderMaterial] = []
var error := ""
var ready_ms := 0
var tree_ms := 0
var pad_index := 0

func fail(reason: String) -> bool:
	error = reason
	push_error("Northbank Works / "+reason)
	return false

func block(f: FileAccess, expected: int) -> PackedByteArray:
	if f.get_position()+8 > f.get_length():
		return PackedByteArray()
	var length := f.get_32()
	var compressed := f.get_32()
	if length <= 0 or length > 32*1024*1024 or (expected > 0 and length != expected):
		return PackedByteArray()
	if compressed <= 0 or compressed > length+65536 or compressed > f.get_length()-f.get_position():
		return PackedByteArray()
	var raw := f.get_buffer(compressed).decompress(length,FileAccess.COMPRESSION_DEFLATE)
	return raw if raw.size() == length else PackedByteArray()

static func point(a: Array,i: int) -> Vector3:
	return Vector3(a[i],a[i+1],a[i+2])

func select(pilot, index: int) -> bool:
	if index < 0 or index >= meta.pads.size():
		return false
	var pad: Array = meta.pads[index]
	if not pilot.select_pad(point(pad,2),deg_to_rad(pad[5])):
		return false
	pad_index = index
	return true

func collision(f: FileAccess, pilot) -> bool:
	var t := Time.get_ticks_msec()
	var solid := block(f,SOLIDS*36)
	if solid.is_empty() or pilot.install_site(solid.to_vector3_array()) != SOLIDS:
		return fail("Collision data")
	solid.clear()
	for probe in meta.tests:
		var hit: float = pilot.sweep(point(probe,1),point(probe,4),probe[7])
		if hit < -1. or (hit < 0.) != probe[8]:
			return fail("Probe "+probe[0])
	for i in meta.pads.size():
		if not select(pilot,i):
			return fail("Launch "+meta.pads[i][1])
	tree_ms = Time.get_ticks_msec()-t
	return select(pilot,0)

func lighting(f: FileAccess) -> bool:
	var grade := block(f,2048*2048*4)
	var shadow := block(f,4096*2048)
	if grade.is_empty() or shadow.is_empty():
		return false
	var layer := Image.create_from_data(2048,2048,false,Image.FORMAT_RGBA8,grade)
	grade.clear()
	if layer.generate_mipmaps() != OK:
		return false
	var floor_map := ImageTexture.create_from_image(layer)
	layer = Image.create_from_data(4096,2048,false,Image.FORMAT_R8,shadow)
	shadow.clear()
	var sun_map := ImageTexture.create_from_image(layer)
	layer = null
	var images: Array[Image] = []
	for i in 16:
		var data := block(f,1398100)
		if data.is_empty():
			return false
		images.append(Image.create_from_data(512,512,true,Image.FORMAT_RGBA8,data))
	var tiles := Texture2DArray.new()
	if tiles.create_from_images(images) != OK:
		return false
	images.clear()
	for i in SHADERS.size():
		var shader := ShaderMaterial.new()
		shader.shader = SHADERS[i]
		shader.set_shader_parameter("tiles",tiles)
		if i != 2:
			shader.set_shader_parameter("sun_atlas",sun_map)
		if i == 1:
			shader.set_shader_parameter("grade",floor_map)
		materials.append(shader)
	var panorama := block(f,2048*1024*4)
	if panorama.is_empty():
		return false
	var sky_tex := Image.create_from_data(2048,1024,false,Image.FORMAT_RGBE9995,panorama)
	var sky := ShaderMaterial.new()
	sky.shader = SKY
	sky.set_shader_parameter("panorama",ImageTexture.create_from_image(sky_tex))
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.radiance_size = Sky.RADIANCE_SIZE_64
	env.sky.sky_material = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_white = 5.7
	env.tonemap_exposure = .96
	var sky_node := WorldEnvironment.new()
	sky_node.environment = env
	add_child(sky_node)
	return true

func mesh_block(f: FileAccess) -> bool:
	var group := f.get_32()
	var n := f.get_32()
	var count := f.get_32()
	var distant := f.get_32()
	if group > 3 or n < 3 or n > 500000 or count < 3 or count > 1500000 or count%3 != 0:
		return false
	if distant > count or distant%3 != 0 or (distant > 0 and group != 0):
		return false
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = block(f,12*n).to_vector3_array()
	a[Mesh.ARRAY_NORMAL] = block(f,12*n).to_vector3_array()
	a[Mesh.ARRAY_TEX_UV] = block(f,8*n).to_vector2_array()
	a[Mesh.ARRAY_COLOR] = block(f,16*n).to_color_array()
	a[Mesh.ARRAY_TEX_UV2] = block(f,8*n).to_vector2_array()
	a[Mesh.ARRAY_INDEX] = block(f,4*count).to_int32_array()
	for key in [Mesh.ARRAY_VERTEX,Mesh.ARRAY_NORMAL,Mesh.ARRAY_TEX_UV,Mesh.ARRAY_COLOR,Mesh.ARRAY_TEX_UV2]:
		if a[key].size() != n:
			return false
	if a[Mesh.ARRAY_INDEX].size() != count:
		return false
	var lods := {}
	if distant > 0:
		var indices := block(f,4*distant).to_int32_array()
		if indices.size() != distant:
			return false
		# Reserve the reduced rings for distances where a 6 cm deviation is
		# subpixel. All rays and contacts still use the full desktop triangles.
		lods[.24] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[],lods)
	if mesh.get_surface_count() != 1:
		return false
	mesh.surface_set_material(0,materials[mini(group,2)])
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if group == 3:
		node.visibility_range_end = 136.
		node.visibility_range_end_margin = 22.
	add_child(node)
	face_count += count/3
	return true

func signs():
	for data in meta.labels:
		var signboard := Label3D.new()
		signboard.font = FONT
		signboard.outline_size = 0
		signboard.font_size = 128
		signboard.text = data[3]
		signboard.modulate = Color(data[6])
		signboard.double_sided = false
		signboard.alpha_cut = Label3D.ALPHA_CUT_DISCARD
		signboard.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		signboard.position = point(data,0)
		signboard.pixel_size = data[4]/108.
		signboard.rotation_degrees.y = data[5]
		signboard.visibility_range_end = clampf(data[4]*110.,94.,320.)
		signboard.visibility_range_end_margin = 15.
		add_child(signboard)

func build(pilot) -> bool:
	var start := Time.get_ticks_msec()
	var f := FileAccess.open(PATH,FileAccess.READ)
	if not f or f.get_length() != Build.BYTES or f.get_buffer(4).get_string_from_ascii() != "KNB2":
		return fail("Map missing or wrong size")
	if FileAccess.get_sha256(PATH) != Build.SHA256:
		return fail("Map verification failed")
	var data = JSON.parse_string(block(f,0).get_string_from_utf8())
	if not data is Dictionary or data.seed != 198604 or data.pads.size() != 11 or data.tests.size() != 205:
		return fail("Map metadata")
	meta = data
	if not collision(f,pilot):
		return false
	if not lighting(f):
		return fail("Lighting and materials")
	batches = f.get_32()
	if batches < 1 or batches > 584:
		return fail("Batch count")
	for i in batches:
		if not mesh_block(f):
			return fail("Mesh %d"%i)
	if f.get_position() != f.get_length() or face_count != FACES:
		return fail("Geometry incomplete")
	f.close()
	signs()
	ready_ms = Time.get_ticks_msec()-start
	print("NORTHBANK ",Build.SHA256," | ",face_count," faces | ",SOLIDS," solid | ",batches,
		" batches | ",meta.tests.size()," probes | ",meta.pads.size()," pads | ",tree_ms," ms collision | ",ready_ms," ms total")
	return true
