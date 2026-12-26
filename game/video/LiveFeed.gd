extends ColorRect

var optics=ShaderMaterial.new()
var analog_glyphs=ShaderMaterial.new()
var time=0.
var next_sample=0.
var loss=0.
var target=0.
var eye=Vector3.ZERO
var coverage=Vector2.ONE
var last_key=Vector4.ZERO
var interruptions=0
var forced_loss=-1.

func _ready():
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	material=optics
	optics.shader=preload("res://video/Lens.gdshader")
	analog_glyphs.shader=preload("res://video/AnalogGlyphs.gdshader")
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	visible=false

# At a retry the pilot stays at launch while the aircraft moves back in time.
func reset(sim,retry=false):
	time=sim.flight_clock if retry else 0.
	next_sample=0.
	loss=0.
	target=0.
	interruptions=0
	last_key=Vector4.ZERO
	if not retry:eye=sim.state.p+Vector3.UP*1.58
	_sync_effects(sim)

func project(sim,recorded:Dictionary={}):
	var dimensions=Vector2(get_viewport().get_visible_rect().size)
	if dimensions.x<=0. or dimensions.y<=0.:return
	var hd=recorded.get("hd",sim.spec.hd)
	var g=sim.pilot
	var fov=recorded.get("fov",sim.aircraft.fov)
	var key=Vector4(dimensions.x,dimensions.y,fov,int(hd)+2*int(g.lens)+4*int(g.video_fx)+8*int(not recorded.is_empty()))
	if key==last_key and visible:return
	last_key=key
	var output_aspect=dimensions.x/dimensions.y
	var sensor_aspect=16./9. if hd else 4./3.
	coverage=Vector2(minf(1.,sensor_aspect/output_aspect),minf(1.,output_aspect/sensor_aspect))
	var k=.143 if hd else .191
	var overscan=(1.+k/(sensor_aspect*sensor_aspect)+.004) if g.lens else 1.
	# The visible centreline edges must still subtend the selected horizontal
	# angle on a 4:3, 16:9 or ultrawide monitor after masking and lens warp.
	sim.camera.keep_aspect=Camera3D.KEEP_WIDTH
	sim.camera.fov=clampf(rad_to_deg(2.*atan(tan(deg_to_rad(float(fov))*.5)*overscan/coverage.x)),1.,178.8)
	optics.set_shader_parameter("hd",hd)
	optics.set_shader_parameter("lens",g.lens)
	optics.set_shader_parameter("signal",g.video_fx and recorded.is_empty())
	optics.set_shader_parameter("aspect",sensor_aspect)
	optics.set_shader_parameter("coverage",coverage)
	optics.set_shader_parameter("distortion",k)
	optics.set_shader_parameter("overscan",overscan)
	sim.glyphs.material=analog_glyphs if not hd and g.video_fx else null
	sim.glyphs.anchor_left=.5-.5*coverage.x
	sim.glyphs.anchor_right=.5+.5*coverage.x
	sim.glyphs.anchor_top=.5-.5*coverage.y
	sim.glyphs.anchor_bottom=.5+.5*coverage.y
	visible=true

func update_link(sim,dt):
	var p=sim.state.camera_p
	time+=dt
	if time>=next_sample:
		next_sample=time+.05
		var range_m=eye.distance_to(p)
		var obstruction=0
		if range_m>4. and sim.pilot.video_fx:
			var ray=eye.direction_to(p)
			var at=eye+ray*.07
			for n in 4:
				var hit=sim.core.sweep(at,p,.005)
				if hit<0. or hit>=1.:break
				obstruction+=1
				at=at.lerp(p,hit)+ray*1.14
				if (p-at).dot(ray)<.01:break
		interruptions=obstruction
		# A distance and obstruction proxy for breakup, never displayed as
		# measured RF power. The link has no influence on physics or arming.
		var fade=pow(clampf((range_m-22.)/400.,0.,1.),1.55)
		var multi=(.5+.5*sin(p.z*.73+p.y*2.5)*cos(p.x*.81))*minf(.115,fade*.13+.018*obstruction)
		target=clampf(.73*fade+.123*obstruction+multi,0.,1.)
	loss=lerpf(loss,target,1.-exp(-minf(.1,dt)*13.))
	if forced_loss>=0. and sim.auto_mode:loss=forced_loss
	_sync_effects(sim)

func _sync_effects(sim):
	optics.set_shader_parameter("frame_id",floorf(fmod(time,360.)*(60. if sim.spec.hd else 50.)))
	optics.set_shader_parameter("interference",loss)
	analog_glyphs.set_shader_parameter("loss",loss)
