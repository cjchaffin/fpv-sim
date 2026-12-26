extends RefCounted
## Violet City's night lighting belongs to the site. Replacing it also
## retires the reflection environment and every illuminated street patch.

const CYAN = "43e2ff"
const PINK = "ff3888"
const AMBER = "ff9659"
const BLUE = "8b78ff"
const POOLS = [
	# x, y, z, tint, range, intensity
	[-5,9,76,CYAN,20,3.8], [5,9,58,PINK,20,3.9], [-5,9,40,CYAN,20,3.8],
	[0,11,0,BLUE,23,3.2], [0,9,-46,AMBER,20,3.8], [0,9,-103,PINK,20,3.1],
	[80,11,-42,CYAN,21,4.0], [96,11,-42,PINK,21,4.0], [88,10,0,BLUE,23,3.0],
	[88,10,14,CYAN,19,3.7], [88,10,32,PINK,19,3.9], [88,10,50,AMBER,19,3.6],
	[-166,5,36,PINK,14,2.1], [-144,6,36,CYAN,16,2.6], [-122,5,36,AMBER,15,2.1],
	[-104,30,-140,CYAN,25,4.0]
]

static func light(site):
	var env:Environment=site.env
	var moon:DirectionalLight3D=site.sun
	var night=ShaderMaterial.new()
	night.shader=preload("res://site/Dusk.gdshader")
	env.sky.sky_material=night
	env.sky_rotation=Vector3.ZERO
	env.ambient_light_sky_contribution=.32
	env.ambient_light_color=Color("8878d5")
	env.ambient_light_energy=.88
	env.fog_light_color=Color("7645aa")
	env.fog_light_energy=.49
	env.fog_density=.00235
	env.fog_aerial_perspective=.48
	env.fog_sun_scatter=.02
	env.fog_sky_affect=.04
	env.tonemap_exposure=1.08
	env.glow_intensity=.73
	env.glow_strength=.92
	env.glow_hdr_threshold=1.14
	env.glow_bloom=.045
	env.ssao_intensity=2.26
	moon.light_color=Color("9fc7ff")
	moon.light_energy=.98
	moon.light_specular=.095
	moon.rotation_degrees=Vector3(-17.,-154.,0.)
	moon.light_angular_distance=1.2
	for pool in POOLS:
		var cone=SpotLight3D.new()
		cone.position=Vector3(pool[0],pool[1],pool[2])
		cone.rotation_degrees.x=-90.
		cone.light_color=Color(pool[3])
		cone.spot_angle=62.
		cone.spot_attenuation=.83
		cone.spot_angle_attenuation=.63
		cone.spot_range=pool[4]
		cone.light_energy=pool[5]
		cone.light_specular=.88
		cone.distance_fade_enabled=true
		cone.distance_fade_begin=155.
		cone.distance_fade_length=55.
		site.add_child(cone)
