extends Node3D

const MAIN_FONT=preload("res://fonts/BarlowCondensed-Bold.ttf")
const SURFACE=preload("res://site/Weather.gdshader")
const PLANTS=preload("res://site/Foliage.gdshader")
const MATERIALS={
	"brick":["factory_brick",1.88,1.68,.03,.72,.83,.02],
	"floor":["damaged_concrete_floor_02",5.34,1.16,.0,.65,1.32,.15],
	"asphalt":["worn_asphalt",4.25,1.9,.0,.71,1.25,.36],
	"crack":["cracked_concrete",5.3,1.12,.0,.53,1.1,.12],
	"iron":["rusty_metal_02",1.63,2.05,.36,.55,.68,.72],
	"paint":["rusty_metal_02",1.77,2.5,.08,.26,.42,.82],
	"green":["green_metal_rust",1.44,1.06,.26,.49,.74,.11],
	"wall":["concrete_wall_006",3.45,1.41,.02,.65,1.04,.21],
	"clad":["worn_corrugated_iron",2.75,1.85,.24,.88,.93,.50],
	"plate":["metal_plate",1.12,1.45,.47,.8,.61,.55],
	"red":["rusty_painted_metal",2.7,1.6,.18,.72,.61,.18],
}
var meta:Dictionary
var mats:Dictionary={}
var sun:DirectionalLight3D
var env:Environment
var solids:int
var failures:Array=[]
var batches:int
var tri_count:int
var sky_field:ImageTexture3D
var sky_floor:ImageTexture
var occlusion:ImageTexture

func read_floor_layer(f:FileAccess,n:int):
	var source=Image.create_from_data(n,n,false,Image.FORMAT_R8,f.get_buffer(n*n))
	source.generate_mipmaps()
	return ImageTexture.create_from_image(source)

func read_lighting():
	var f=FileAccess.open("res://Northbank-light.site",FileAccess.READ)
	if not f or f.get_buffer(4).get_string_from_ascii()!="KL02":return false
	var n=f.get_32()
	var count=f.get_32()
	var apron=f.get_32()
	if n!=512 or count!=40 or apron!=2048 or f.get_length()!=16+n*n*count+apron*apron*2:
		return false
	var images:Array[Image]=[]
	for i in count:images.append(Image.create_from_data(n,n,false,Image.FORMAT_R8,f.get_buffer(n*n)))
	sky_field=ImageTexture3D.new()
	if sky_field.create(Image.FORMAT_R8,n,n,count,false,images)!=OK:return false
	sky_floor=read_floor_layer(f,apron)
	occlusion=read_floor_layer(f,apron)
	return true

func material(key:String):
	# Mesh and collision groups stay separate. The overlapping apron, lip
	# and visual hills all sample the same terrain in world metres.
	if key in ["grass","wild"]:
		key="yard"
	if mats.has(key):
		return mats[key]
	var m
	if key=="yard":
		m=ShaderMaterial.new()
		m.shader=preload("res://site/Ground.gdshader")
		var file=FileAccess.open("res://Northbank-ground.site",FileAccess.READ)
		if not file or file.get_buffer(4).get_string_from_ascii()!="KG01":
			push_error("Rebuild Northbank with the service-road layer.")
			return StandardMaterial3D.new()
		var n=file.get_32()
		if n not in [1024,2048,4096] or file.get_length()!=8+4*n*n:
			push_error("Invalid ground weights.")
			return StandardMaterial3D.new()
		var sheet=Image.create_from_data(n,n,false,Image.FORMAT_RGBA8,file.get_buffer(4*n*n))
		sheet.generate_mipmaps()
		m.set_shader_parameter("grade",ImageTexture.create_from_image(sheet))
		var names=["worn_asphalt","damaged_concrete_floor_02","leafy_grass","cracked_concrete","aerial_grass_rock"]
		var ids=["asphalt","slab","meadow","split","ridge"]
		for j in names.size():
			for channel in ["diff","nor_gl"]:
				m.set_shader_parameter(ids[j]+"_"+channel,load("res://surface/"+names[j]+"_"+channel+"_1k.jpg"))
		m.set_shader_parameter("ridge_arm",preload("res://surface/aerial_grass_rock_arm_1k.jpg"))
	elif key=="canopy":
		m=ShaderMaterial.new()
		m.shader=load("res://site/Canopy.gdshader")
		m.set_shader_parameter("leaves",load("res://Northbank-canopy.png"))
	elif key in ["tuft","twig","leaf","ivy"]:
		var file={"tuft":"grass_medium_01","twig":"pine_tree_01_twig","leaf":"tree_small_02_leaves","ivy":"nettle_plant"}[key]
		m=ShaderMaterial.new()
		m.shader=PLANTS
		m.set_shader_parameter("leaves",load("res://surface/"+file+"_diff_1k.jpg"))
		m.set_shader_parameter("cutout",load("res://surface/"+file+"_alpha_1k.jpg"))
		m.set_shader_parameter("light_level",2.3 if key=="tuft" else (1.65 if key=="ivy" else 1.55))
	elif key=="glass":
		m=ShaderMaterial.new()
		m.shader=preload("res://site/Glass.gdshader")
		m.set_shader_parameter("frost",preload("res://surface/concrete_wall_006_diff_1k.jpg"))
		m.set_shader_parameter("ripples",preload("res://surface/metal_plate_nor_gl_1k.jpg"))
	elif key in ["lamp","bark"]:
		m=StandardMaterial3D.new()
		m.vertex_color_use_as_albedo=true
		if key=="lamp":
			m.emission_enabled=true
			m.emission=Color("ffbf76")
			m.emission_energy_multiplier=3.3
		if key=="bark":
			m.albedo_texture=preload("res://surface/pine_tree_01_bark_diff_1k.jpg")
			m.roughness=.92
			m.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	else:
		var a=MATERIALS[key]
		var file="res://surface/"+a[0]+"_"
		m=ShaderMaterial.new()
		m.shader=SURFACE
		m.set_shader_parameter("patina",load(file+"diff_1k.jpg"))
		m.set_shader_parameter("relief",load(file+"nor_gl_1k.jpg"))
		m.set_shader_parameter("packed_arm",load(file+"arm_1k.jpg"))
		m.set_shader_parameter("erosion",preload("res://surface/concrete_wall_006_diff_1k.jpg"))
		m.set_shader_parameter("tile",a[1])
		m.set_shader_parameter("brightness",a[2])
		m.set_shader_parameter("metal",a[3])
		m.set_shader_parameter("depth",a[4])
		m.set_shader_parameter("age",a[5])
		m.set_shader_parameter("tint_mix",a[6])
		m.set_shader_parameter("kind",1 if key in ["floor","crack","asphalt"] else 0)
	if key=="yard" or MATERIALS.has(key):
		m.set_shader_parameter("sky_floor",sky_floor)
		m.set_shader_parameter("contact",occlusion)
	if MATERIALS.has(key):
		m.set_shader_parameter("sky_field",sky_field)
	mats[key]=m
	return m

func build(core,render=true):
	var start=Time.get_ticks_msec()
	var f=FileAccess.open("res://Northbank.site",FileAccess.READ)
	if not f or f.get_buffer(4).get_string_from_ascii()!="KFP3":
		push_error("Site file is missing or incompatible.")
		return false
	meta=JSON.parse_string(f.get_buffer(f.get_32()).get_string_from_utf8())
	if render and not read_lighting():
		push_error("Rebake the static Northbank light field.")
		return false
	core.clear_site()
	batches=f.get_32()
	for i in batches:
		var key=f.get_buffer(f.get_32()).get_string_from_utf8()
		var n=f.get_32()
		var count=f.get_32()
		var solid=f.get_32()
		var pos=f.get_buffer(n*12).to_vector3_array()
		var normal=f.get_buffer(n*12).to_vector3_array()
		var uv=f.get_buffer(n*8).to_vector2_array()
		var col=f.get_buffer(n*16).to_color_array()
		var idx=f.get_buffer(count*4).to_int32_array()
		if solid>0:
			core.surface(pos,idx,solid)
		tri_count+=int(count/3.)
		if not render:continue
		var a=[]
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX]=pos
		a[Mesh.ARRAY_NORMAL]=normal
		a[Mesh.ARRAY_TEX_UV]=uv
		a[Mesh.ARRAY_COLOR]=col
		a[Mesh.ARRAY_INDEX]=idx
		var mesh=ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
		mesh.surface_set_material(0,material(key))
		var inst=MeshInstance3D.new()
		inst.mesh=mesh
		if key in ["tuft","lamp","wild"]:
			inst.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if key=="tuft":
			inst.visibility_range_end=136.
			inst.visibility_range_end_margin=22.
		add_child(inst)
	f.close()
	solids=core.bake()
	for test in meta.tests:
		var t=core.sweep(point(test,1),point(test,4),test[7])
		if (t<0)!=test[8]:
			failures.append(test[0])
			print("BLOCK ",test[0]," at ",t," ",point(test,1).lerp(point(test,4),t))
	for pad in meta.pads:
		var q=point(pad,2)
		if core.sweep(q,q+Vector3.UP*1.45,.064)>-1:
			failures.append(pad[1])
			print("PAD BLOCK ",pad[1])
	if render:
		for data in meta.labels:
			var signboard=Label3D.new()
			signboard.font=MAIN_FONT
			signboard.outline_size=0
			signboard.font_size=128
			signboard.text=data[3]
			signboard.modulate=Color(data[6])
			signboard.shaded=true
			signboard.double_sided=false
			signboard.alpha_cut=Label3D.ALPHA_CUT_DISCARD
			signboard.position=point(data,0)
			signboard.pixel_size=data[4]/108.
			signboard.rotation_degrees.y=data[5]
			add_child(signboard)
		lighting()
	print("NORTHBANK ",meta.seed," | ",batches," batches | ",tri_count," faces | ",solids," solid | ",meta.tests.size()," probes + ",meta.pads.size()," pads | ",failures.size()," failed | ",Time.get_ticks_msec()-start," ms")
	return true

static func point(a:Array,i:int):
	return Vector3(a[i],a[i+1],a[i+2])

func lighting():
	var world=WorldEnvironment.new()
	env=Environment.new()
	var sky=Sky.new()
	var sky_material=PanoramaSkyMaterial.new()
	sky_material.panorama=preload("res://surface/industrial_sunset_02_puresky_4k.hdr")
	sky_material.energy_multiplier=.83
	sky.sky_material=sky_material
	env.background_mode=Environment.BG_SKY
	env.sky=sky
	env.sky_rotation.y=deg_to_rad(45.)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_color=Color("adbdc9")
	env.ambient_light_energy=.66
	env.ambient_light_sky_contribution=.60
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure=.93
	env.tonemap_white=6.4
	env.fog_enabled=true
	env.fog_density=.00107
	env.fog_aerial_perspective=.44
	env.fog_light_color=Color("a6bac6")
	env.fog_light_energy=.72
	env.fog_sky_affect=.16
	env.fog_sun_scatter=.09
	env.ssao_enabled=true
	env.ssao_radius=1.21
	env.ssao_intensity=3.18
	env.ssao_detail=1.04
	env.ssao_light_affect=.43
	env.glow_enabled=true
	env.glow_intensity=.32
	env.glow_strength=.72
	env.glow_hdr_threshold=1.48
	world.environment=env
	add_child(world)
	sun=DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-23,-42,0)
	sun.light_color=Color("ffdfb5")
	sun.light_energy=3.89
	sun.shadow_enabled=true
	sun.shadow_bias=.043
	sun.shadow_normal_bias=.66
	sun.directional_shadow_max_distance=156
	sun.directional_shadow_split_1=.083
	sun.directional_shadow_split_2=.23
	sun.directional_shadow_split_3=.53
	sun.directional_shadow_blend_splits=true
	sun.light_angular_distance=.42
	add_child(sun)
	# Surviving sodium work lights pick out columns on either side of the
	# aisle. The fixtures themselves are already part of the structure.
	for z in [-24,-8,0,16,24]:
		for s in [-1,1]:
			if (s==1 and z==-8) or (s==-1 and z==16):continue
			var spot=SpotLight3D.new()
			spot.position=Vector3(s*9,13.49,z)
			spot.rotation_degrees.x=-90
			spot.spot_angle=44
			spot.spot_angle_attenuation=.74
			spot.spot_range=16.
			spot.spot_attenuation=.95
			spot.light_color=Color("ffbf79")
			spot.light_energy=.98
			spot.light_specular=.58
			add_child(spot)
