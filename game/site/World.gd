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
	"grass":["leafy_grass",3.88,1.05,0,.81,.82,.11],
	"wild":["aerial_grass_rock",34.,.9,0.,.69,.73,.1],
}
var meta:Dictionary
var mats:Dictionary={}
var sun:DirectionalLight3D
var env:Environment
var solids:int
var failures:Array=[]
var batches:int
var tri_count:int

func material(key:String):
	if mats.has(key):
		return mats[key]
	var m
	if key=="canopy":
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
	elif key in ["lamp","glass","bark"]:
		m=StandardMaterial3D.new()
		m.vertex_color_use_as_albedo=true
		if key=="lamp":
			m.emission_enabled=true
			m.emission=Color("ffbf76")
			m.emission_energy_multiplier=3.3
		if key=="glass":
			m.metallic=.54
			m.roughness=.25
			m.albedo_color=Color(.58,.71,.8)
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
	mats[key]=m
	return m

func build(core,render=true):
	var start=Time.get_ticks_msec()
	var f=FileAccess.open("res://Northbank.site",FileAccess.READ)
	if not f or f.get_buffer(4).get_string_from_ascii()!="KFP3":
		push_error("Site file is missing or incompatible.")
		return false
	meta=JSON.parse_string(f.get_buffer(f.get_32()).get_string_from_utf8())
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
	env.ambient_light_energy=.70
	env.ambient_light_sky_contribution=.60
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure=1.0
	env.tonemap_white=4.8
	env.fog_enabled=true
	env.fog_density=.00185
	env.fog_aerial_perspective=.36
	env.fog_light_color=Color("bbc4c9")
	env.fog_light_energy=.81
	env.fog_sky_affect=.16
	env.fog_sun_scatter=.12
	env.ssao_enabled=true
	env.ssao_radius=1.87
	env.ssao_intensity=2.63
	env.ssao_detail=.58
	env.ssao_light_affect=.34
	env.glow_enabled=true
	env.glow_intensity=.32
	env.glow_strength=.72
	env.glow_hdr_threshold=1.48
	world.environment=env
	add_child(world)
	sun=DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-23,-42,0)
	sun.light_color=Color("ffdfb0")
	sun.light_energy=3.45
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
