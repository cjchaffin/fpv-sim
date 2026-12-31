extends SubViewport

const Quad=preload("res://aircraft/Quad.gd")
const COLORS=["d4fc54","ff733e","62e7da","b19cff","f4ecda"]
var quad
var cam
var yaw=.0
var pitch=.0
const STOCK_REACH := .225 * .5 + 5.1 * .0127
var _reach := STOCK_REACH
var _wide := false
var _model_scale := 1.0

func _ready():
	size=Vector2i(1360,880)
	transparent_bg=true
	own_world_3d=true
	msaa_3d=Viewport.MSAA_4X
	render_target_update_mode=SubViewport.UPDATE_ALWAYS
	var sky=WorldEnvironment.new()
	var env=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color(0,0,0,0)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("d7e2eb")
	env.ambient_light_energy=.74
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	env.tonemap_white=4.0
	env.ssao_enabled=true
	env.ssao_radius=.05
	env.ssao_light_affect=.27
	sky.environment=env
	add_child(sky)
	cam=Camera3D.new()
	cam.near=.002
	cam.far=3.
	cam.fov=32
	add_child(cam)
	cam.current=true
	light(Vector3(-53,145,0),1.95,"fff2db",true)
	light(Vector3(-17,-36,0),2.15,"aac6ff")
	light(Vector3(-21,-114,0),.56,"efca9b")
	quad=Quad.new()
	add_child(quad)

func light(rot,en,hex,shadow=false):
	var l=DirectionalLight3D.new()
	l.rotation_degrees=rot
	l.light_energy=en
	l.light_color=Color(hex)
	l.shadow_enabled=shadow
	l.directional_shadow_max_distance=1.
	l.shadow_bias=.032
	l.shadow_normal_bias=.8
	l.light_angular_distance=2.
	add_child(l)

func refresh(spec,accent):
	spec.accent=Color(COLORS[accent])
	_model_scale = spec.get("world_scale", 1.0)
	var span := clampf(float(spec.get("wheelbase_m", .225)), .065, .360)
	var inches := clampf(float(spec.get("prop_inches", 5.1)), 1.0, 8.)
	_reach = span * .5 + (inches * .0127 if _model_scale == 1.0 else .0428 * _model_scale)
	_wide = span > .235 or inches > 5.1
	quad.build(spec)

# Bound all four prop discs by a cylinder and project it onto each side of
# the camera frustum, leaving a 12 pixel inset. The bound is independent
# of yaw and blade phase so the view stays steady while orbiting.
func _framed_distance(target: Vector3, distance: float) -> float:
	var axes: Basis = cam.basis
	var scale := size.y / tan(deg_to_rad(cam.fov * .5))
	var right := axes.x * (scale / (size.x - 24.0))
	var up := axes.y * (scale / (size.y - 24.0))
	for normal: Vector3 in [axes.z+right, axes.z-right, axes.z+up, axes.z-up]:
		var rim := _reach * Vector2(normal.x, normal.z).length() + .004 * absf(normal.y)
		distance = maxf(distance, rim - target.dot(normal))
	return distance

func pose(t,workshop):
	var angle=(.348 if not workshop else yaw+.336)+.038*sin(t*.55)
	var elevation=(.413 if not workshop else .48+pitch)+.023*sin(t*.68)
	var eye=Vector3(sin(angle)*cos(elevation),sin(elevation),-cos(angle)*cos(elevation))
	var target=Vector3(0,.012,0)*_model_scale
	var distance := .438 if not workshop else .483+.17*maxf(0,sin(elevation)-.45)
	distance *= _model_scale
	if _wide and not workshop:
		distance *= _reach / STOCK_REACH
	cam.position=target+eye*distance
	cam.look_at(target)
	if not workshop:cam.rotate_object_local(Vector3.FORWARD,deg_to_rad(-7))
	if workshop:
		cam.position=target+eye*_framed_distance(target,distance)
