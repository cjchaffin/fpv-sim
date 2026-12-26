extends Node3D
## A temporary, read-only view of a paused flight. No history is copied or
## geometry built during normal flying. All samples are body poses at the CG.
const Quad=preload("res://aircraft/Quad.gd")
const STEPS=[0,15,25,35,55]
const NOW=Color("79efd4")
const THEN=Color("ffb567")
const PANEL=Color("0d171aed")
const VIEWS=["Trail","Delayed FPV","Current FPV"]
var sim
var samples:Array[Transform3D]=[]
var models=[]
var age=35
var mode=0
var frame=Vector2.ZERO
var pin_height=138.
var wide=false
var from_lab=false

func open(host,preview_ms):
	sim=host
	sim.deck.targets.clear()
	sim.deck.pointer=Vector2(-1,-1)
	Input.mouse_mode=Input.MOUSE_MODE_VISIBLE
	sim.shade.visible=false
	sim.glyphs.visible=false
	from_lab=preview_ms>=0
	if from_lab:age=preview_ms
	elif sim.page=="pause" and sim.pilot.latency:age=sim.state.camera_lag
	capture()

func capture():
	samples.clear()
	for ms in range(mini(120,sim.state.tick)+1):
		samples.append(sim.core.past_pose(ms))
	age=mini(age,samples.size()-1)
	refresh()

func close():
	visible=false
	sim.inspection=null
	sim.deck.targets.clear()
	sim.deck.pointer=Vector2(-1,-1)
	sim.feed.visible=false
	sim.pilot_view()
	sim.shade.visible=sim.page=="pause"
	sim.glyphs.visible=sim.page=="demo" and sim.pilot.osd and sim.fc.active
	Input.mouse_mode=Input.MOUSE_MODE_HIDDEN if sim.page=="demo" else Input.MOUSE_MODE_VISIBLE
	sim.last_us=Time.get_ticks_usec()
	if from_lab:sim.demo.leave(false,true)
	sim.deck.queue_redraw()
	queue_free()

func input(e):
	if e is InputEventMouseMotion:sim.deck.pointer=e.position
	if e is InputEventMouseButton and e.button_index==MOUSE_BUTTON_LEFT and e.pressed:
		sim.deck.activate(e.position)
	if not e is InputEventKey or not e.pressed:return
	if e.echo and e.keycode not in [KEY_MINUS,KEY_EQUAL]:return
	match e.keycode:
		KEY_L,KEY_ESCAPE:close()
		KEY_TAB:press("span" if mode==0 else "swap")
		KEY_V:press("view/"+str((mode+1)%VIEWS.size()))
		KEY_LEFT,KEY_RIGHT:
			var options=STEPS.duplicate()
			if e.keycode==KEY_LEFT:options.reverse()
			for ms in options:
				if ms>=samples.size():continue
				if (ms-age)*(1 if e.keycode==KEY_RIGHT else -1)>0:
					press("age/"+str(ms))
					return
		KEY_MINUS:press("age/-")
		KEY_EQUAL:press("age/+")
		KEY_SPACE:press("step")

func press(id):
	if id=="close":
		close()
		return
	if id=="step":
		if sim.page!="demo" or sim.demo.frozen:return
		var replay=sim.demo
		replay.paused=false
		replay.advance_to(mini(replay.tick+maxi(age,1),replay.run.DURATION_MS))
		replay.paused=not replay.frozen
		capture()
		return
	var value=id.get_slice("/",1)
	if id=="span" and mode==0 and age<=60:
		wide=not wide
	elif id=="swap" and mode!=0:
		mode=3-mode
	elif id.begins_with("view/"):
		mode=clampi(value.to_int(),0,VIEWS.size()-1)
	elif id.begins_with("age/"):
		if value in ["-","+"]:age+=1 if value=="+" else -1
		else:age=value.to_int()
		age=clampi(age,0,samples.size()-1)
	else:return
	refresh()

func step_text():
	if sim.demo.problem!="":return sim.demo.problem
	if sim.demo.frozen:return "End of replay"
	return "Step %d ms    /    Space"%maxi(age,1)

func distance(ms):
	return samples[0].origin.distance_to(samples[ms].origin)

func angle(ms):
	# Shortest attitude difference. The relative quaternion stays accurate
	# for small rotations and is invariant to the sign of either endpoint.
	var q=samples[0].basis.get_rotation_quaternion().inverse()*samples[ms].basis.get_rotation_quaternion()
	return rad_to_deg(2.*atan2(Vector3(q.x,q.y,q.z).length(),absf(q.w)))

func contour(part,ink):
	# Sample the silhouette in eight directions, even on thin rotors
	# and flat-faced packs where a shell along the normals has gaps.
	var copies=MultiMesh.new()
	copies.transform_format=MultiMesh.TRANSFORM_3D
	copies.mesh=part.mesh
	copies.instance_count=8
	for n in 8:copies.set_instance_transform(n,Transform3D.IDENTITY)
	var edge=MultiMeshInstance3D.new()
	edge.multimesh=copies
	edge.material_override=ink
	edge.transform=part.transform
	edge.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return edge

func model(i):
	if i<models.size():return models[i]
	var quad=Quad.new() if i==0 else Node3D.new()
	add_child(quad)
	if i==0:
		var spec=sim.spec.duplicate()
		spec.accent=NOW
		quad.build(spec)
		var light=OmniLight3D.new()
		light.light_color=NOW
		light.omni_range=.6
		light.light_energy=.33
		light.position=Vector3(.13,.25,-.12)
		quad.add_child(light)
	else:
		var tint=StandardMaterial3D.new()
		tint.albedo_color=THEN if i==1 else Color("fff5df",.32)
		tint.emission_enabled=true
		tint.emission=THEN if i==1 else Color("c3ccc7")
		tint.emission_energy_multiplier=.42
		var outline
		if i==1:
			tint.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
			outline=ShaderMaterial.new()
			outline.shader=preload("res://video/Contour.gdshader")
		else:tint.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS
		# All ghosts share the actual build's mesh resources.
		for part in models[0].get_children():
			if not part is MeshInstance3D or not part.mesh:continue
			var mesh=part.duplicate(0)
			mesh.material_override=tint
			mesh.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			quad.add_child(mesh)
			if i==1:quad.add_child(contour(part,outline))
	models.append(quad)
	return quad

func span():
	return mini(samples.size()-1,120 if wide or age>60 else 60)

func refresh():
	sim.deck.targets.clear()
	sim.deck.queue_redraw()
	visible=mode==0
	sim.feed.visible=false
	if mode!=0:
		frame=sim.deck.size
		sim.feed.project(sim)
		var pose=samples[age if mode==1 else 0]
		var basis=pose.basis
		sim.camera.global_transform=Transform3D(basis.rotated(basis.x,deg_to_rad(sim.aircraft.tilt)),pose*sim.spec.camera_position)
		return
	for quad in models:quad.visible=false
	# One real quad, one highlighted camera-time pose, then a few older
	# silhouettes with exactly the same spacing. Do not stack coincident meshes.
	for i in 9:
		var ms=i*age
		if i>0 and (age==0 or ms>span()):break
		if i>1 and samples[ms].origin.distance_to(samples[ms-age].origin)<.16:break
		var quad=model(i)
		quad.transform=samples[ms].translated_local(-sim.spec.cg)
		quad.visible=i==0 or distance(ms)>.015 or angle(ms)>2.
	compose()

func compose():
	# 60 ms holds all four presets at a common scale. Zoom out to see
	# more of the trail. Longer delays always get the full 120 ms window.
	frame=sim.deck.size
	var a=samples[span()].origin
	var b=samples[0].origin
	var along=(b-a).normalized() if a.distance_to(b)>.02 else -samples[0].basis.z
	var side=along.cross(Vector3.UP)
	if side.length_squared()<.25:side=samples[0].basis.x.slide(along)
	if side.length_squared()<.01:side=Vector3.RIGHT.slide(along)
	var out=(side.normalized()+samples[0].basis.y*.53).slide(along).normalized()
	var tilt=clampf(-asin(clampf(along.y,-1.,1.)),-.47,.47)
	var scale=maxf((a.distance_to(b)*cos(tilt)+.54)/(frame.x-550.),
			(a.distance_to(b)*absf(sin(tilt))+.51)/(frame.y-350.))
	pin_height=maxf(138.,.15/scale+32.)
	var depth=frame.y*scale*.5/tan(deg_to_rad(18.))
	var center=(a+b)*.5
	var cam=sim.camera
	cam.keep_aspect=Camera3D.KEEP_HEIGHT
	cam.fov=36.
	var best=-1.
	# Try other angles if a wall or the ground hides the shot.
	for yaw in [0.,.8,-.8,1.57,-1.57,PI]:
		var back=out.rotated(along,yaw)
		var right=along.rotated(back,tilt)
		var eye=center+right*(207.*scale)+back*depth
		var clear=1.
		for p in [a,b,center]:
			var hit=sim.core.sweep(p,eye,.018)
			if hit>=0.:clear=minf(clear,hit)
		if clear>best:
			best=clear
			cam.global_transform=Transform3D(Basis(right,back.cross(right),back),eye)
		if clear>=1.:break

func trail(d):
	if frame!=d.size:compose()
	var path=PackedVector2Array()
	for i in range(span()+1):path.append(sim.camera.unproject_position(samples[i].origin))
	if path.size()>1:d.draw_polyline(path,Color("fbfffc6e"),1.8,true)
	if age>0:d.draw_polyline(path.slice(0,age+1),Color("ffb567bd"),2.5,true)
	for i in [0,age]:
		if i>0 and path[0].distance_to(path[i])<24.:continue
		var point=path[i]
		var color=NOW if i==0 else THEN
		var above=(path[0].y<=path[age].y)==(i==0)
		var y=clampf(point.y+(-1 if above else 1)*pin_height,165,d.h-160)
		d.draw_line(point,Vector2(point.x,y),PANEL,3.5,true)
		d.draw_line(point,Vector2(point.x,y),color,1.5,true)
		d.draw_circle(point,6.5,PANEL)
		d.draw_circle(point,5.,color)
		d.surface(Rect2(point.x-74,y-19,148,38),PANEL,10)
		d.label("NOW" if i==0 else "−%d ms"%i,point.x,y+6,19,color,d.MONO,1)
		if age==0:break

func draw(d):
	if mode==0:trail(d)
	elif frame!=d.size:refresh()
	var x=d.w-446
	var title=sim.Delay.title(sim.demo,sim.demo.run) if sim.page=="demo" else "Free flight"
	d.surface(Rect2(36,32,520,86),PANEL,16)
	var tick=sim.state.tick-(age if mode==1 else 0)
	var view="LATENCY LAB" if mode==0 else VIEWS[mode].to_upper()
	d.marker(58,65,"%s    /    FROZEN    /    %.3f s"%[view,tick*.001],THEN if mode==1 else NOW)
	d.label(title,58,101,28,d.WHITE,d.BOLD)
	d.label("%.1f km/h"%(sim.state.v.length()*3.6),530,101,20,d.WHITE,d.MONO,2)
	d.surface(Rect2(x,32,410,600),PANEL,16)
	d.marker(x+24,72,"VIDEO DELAY    /    SIMULATED",THEN)
	d.stepper(x+23,127,364,"age/","%d ms"%age)
	d.line(x+24,174,x+386,174)
	d.label("Separation",x+24,214,19,d.MUTED)
	d.label("Rotation",x+227,214,19,d.MUTED)
	d.label("%.2f m"%distance(age),x+24,265,42,d.WHITE,d.BOLD)
	d.label("%.1f°"%angle(age),x+227,265,42,d.WHITE,d.BOLD)
	for i in STEPS.size():
		var ms=STEPS[i]
		var y=299+i*49
		var ready=ms<samples.size()
		var over=ready and d.hit(x+18,y,374,45,"age/"+str(ms))
		var color=d.INK if ms==age else d.WHITE
		d.tile(x+18,y,374,45,THEN if ms==age else Color("ffffff33" if over else "ffffff10"))
		d.label("%d ms"%ms,x+35,y+30,19,color,d.MONO)
		d.label("%.2f m"%distance(ms) if ready else "—",x+238,y+30,19,color,d.MONO,2)
		d.label("%.1f°"%angle(ms) if ready else "—",x+370,y+30,19,color,d.MONO,2)
	d.label("Select a row or use the arrow keys.",x+24,578,19,d.MUTED)
	d.label("− / =   Adjust by 1 ms" if samples.size()==121 else "Only flight since reset is available.",x+24,605,18,d.MUTED)
	d.surface(Rect2(36,d.h-108,941,76),PANEL,18)
	if mode==0 and samples.size()>61 and age<=60:
		d.button(716,d.h-96,248,52,"span","Zoom in   /   Tab" if wide else "Longer trail   /   Tab")
	elif mode!=0:
		d.button(716,d.h-96,248,52,"swap","Show now   /   Tab" if mode==1 else "Show delay   /   Tab")
	else:d.label("V    Switch view",840,d.h-62,19,d.MUTED,d.MONO,1)
	for i in VIEWS.size():
		d.button(49+i*216,d.h-96,203,52,"view/"+str(i),VIEWS[i],mode==i)
	if sim.page=="demo":
		d.surface(Rect2(x,650,410,86),PANEL,16)
		d.button(x+16,666,378,54,"step",step_text(),false,sim.demo.frozen)
	var back="Latency lab" if from_lab else ("Pause" if sim.page=="pause" else "Replay")
	d.button(d.w-328,d.h-97,292,58,"close",back+"    /    Esc",true)
	d.mouse_default_cursor_shape=Control.CURSOR_ARROW
	for target in d.targets:
		if target[0].has_point(d.pointer):d.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND
