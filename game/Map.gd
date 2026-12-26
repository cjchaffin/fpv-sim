extends RefCounted
const Flights=preload("res://FlightDemo.gd")
## The overview and preview render the same scene the pilot flies. Both
## cameras draw once on demand and stay inactive during regular flight.
const PADS={
	"apron":["OPEN APPROACH","Stay low under the hook and pipe rack.","Pull up after the rack for a loop."],
	"boilers":["PIPE RACKS","Skim under two rows of pipes, then","edge right between hoppers 3 and 2."],
	"silos":["VERTICAL DIVE","Dive silo 06. Take the low south exit","and ease left between tanks 01 and 02."],
	"inside":["INDOOR","Fly over a turbine and through a","broken window or a missing roof panel."],
	"field":["OPEN SPACE","Use the straight to check hover, roll","reversal and a low throttle catch."],
	"roof":["ROOFTOP","Aim west at the nearest roof opening.","Drop through its centre past the crane."],
	"rail":["FREIGHT YARD","Follow the tracks past the freight cars.","Hook back around the crane bridge."],
	"east":["EAST MILL","Line up a bay in the rolling mill.","Trace the steelwork high into the roof."],
	"cooling":["VERTICAL DIVE","Go above the striped rim, drop inside","and exit between the concrete piers."],
	"switchyard":["TECHNICAL","Slip through the yellow striped gate.","Loop a gantry or dive the lattice tower."],
	"dispatch":["LOADING BAYS","Cut under the sawtooth roof. Look for","a way out through the collapsed corner."]
}
var sim
var chart:SubViewport
var view:SubViewport
var preview:Camera3D
var hot=-1
var plan_size=0.
var chart_rect:Rect2

func attach(host):
	sim=host

func camera_for(size):
	var viewport=SubViewport.new()
	viewport.size=size
	viewport.render_target_update_mode=SubViewport.UPDATE_DISABLED
	viewport.msaa_3d=Viewport.MSAA_2X
	sim.add_child(viewport)
	var cam=Camera3D.new()
	viewport.add_child(cam)
	cam.current=true
	return cam

func open():
	if not chart:
		var top=camera_for(Vector2i(1440,1440))
		chart=top.get_parent()
		top.projection=Camera3D.PROJECTION_ORTHOGONAL
		top.size=500.
		top.position=Vector3(0,251,0)
		top.rotation_degrees=Vector3(-90,0,0)
		top.near=5.
		top.far=262.
		var env=Environment.new()
		env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color=Color("b4c4ce")
		env.ambient_light_energy=.81
		env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
		env.tonemap_exposure=1.18
		top.environment=env
		preview=camera_for(Vector2i(960,540))
		view=preview.get_parent()
		preview.fov=57
		preview.far=1600.
		preview.near=.035
	chart.render_target_update_mode=SubViewport.UPDATE_ONCE
	aim()

func aim():
	if not preview:return
	var pad=sim.site.meta.pads[sim.pad_index]
	preview.position=sim.site.point(pad,2)+Vector3.UP*1.66
	# Flight headings increase clockwise from north. Godot rotates positive
	# yaw toward the west when looking down the local negative Z axis.
	preview.rotation_degrees=Vector3(8.,-pad[5],0)
	if pad[0]=="roof":preview.rotation_degrees.x=-12
	if pad[0]=="cooling":preview.rotation_degrees.x=23
	view.render_target_update_mode=SubViewport.UPDATE_ONCE

func here(index):
	if index<0 or index>=sim.site.meta.pads.size():return
	sim.change_pad(index-sim.pad_index)

func marker_pos(pad):
	# The two pads in the turbine building are only 13 metres apart.
	var offset=Vector2.ZERO
	if pad[0]=="inside":offset=Vector2(-20,7)
	if pad[0]=="roof":offset=Vector2(16,-19)
	return origin_for(pad)+offset

func origin_for(pad):
	return chart_rect.get_center()+Vector2(pad[2],pad[4])*plan_size/500.

func draw(d):
	var entries=sim.site.meta.pads
	var chosen=sim.pad_index
	var pad=entries[chosen]
	var info=PADS.get(pad[0],["FREE FLIGHT","Take off and find a line.",""])
	var usable=d.w-132.
	plan_size=minf(d.h-202.,usable*.462)
	var left=floorf((usable-plan_size-74.)*.44)
	var x=66.+left+37.
	var y=(d.h-plan_size)*.5+28.
	var right=x+plan_size+37.
	var width=d.w-right-66.
	chart_rect=Rect2(x,y,plan_size,plan_size)
	var gap=minf(51.,(plan_size-113.)/entries.size())
	var first=y+111.
	var pointer=d.pointer
	hot=-1
	for i in entries.size():
		if Rect2(66,first+i*gap,left,gap-2).has_point(pointer) or marker_pos(entries[i]).distance_to(pointer)<19.:
			hot=i
			break
	d.marker(66,y+14,"NORTHBANK     /     %02d PADS"%entries.size())
	d.label("Launch map",63,y+78,63,d.WHITE,d.TITLE,0,left)
	d.line(66,first-12,66+left,first-12)
	for i in entries.size():
		var top=first+i*gap
		var center=top+gap*.5
		var is_current=i==chosen
		var over=d.hit(66,top,left,gap-2,"pin/"+str(i)) or i==hot
		if is_current or over:
			d.tile(66,top,left,gap-2,d.LIME if is_current else Color("ffffff25"))
		d.label("%02d"%(i+1),80,center+5,16,d.INK if is_current else d.MUTED,d.MONO)
		d.label(entries[i][1],126,center+6,22,d.INK if is_current else d.WHITE,d.BOLD,0,left-100)
		if is_current:d.chevron(66+left-24,center,1,d.INK,6.)
	preview_map(d,entries,chosen)
	var area=Rect2(right,y,width,minf(width*.5625,plan_size*.357))
	# Cover the frame even with a wide monitor. Never stretch the view.
	var crop=540.-minf(540.,960.*area.size.y/area.size.x)
	d.draw_texture_rect_region(view.get_texture(),area,Rect2(0,crop*.5,960,540.-crop))
	d.tile(right,y,width,32,Color("201914db"))
	d.label("SCOUT VIEW  %02d"%(chosen+1),right+12,y+21,15,d.LIME,d.MONO)
	d.label("FPV  %d° tilt / %d° FOV"%[sim.aircraft.tilt,sim.aircraft.fov],right+width-12,y+21,15,d.WHITE,d.MONO,2,width-158)
	var sy=area.end.y+35
	d.marker(right,sy,info[0])
	d.label(str(pad[1]),right-1,sy+57,55,d.WHITE,d.TITLE,0,width)
	d.label(info[1],right,sy+94,20,d.MUTED,d.BODY,0,width)
	d.label(info[2],right,sy+121,20,d.MUTED,d.BODY,0,width)
	d.button(right,sy+151,width,59,"launch","Fly here     /     Enter",true)
	var bot=y+plan_size
	var slots=Flights.RUNS.size()
	d.marker(right,bot-52*slots-13,"WATCH A LINE     /     STOCK K5")
	for i in slots:
		var top=bot+5.-52.*(slots-i)
		var on=d.hit(right,top,width,47,"play/"+str(i))
		var start_pad=0
		for j in entries.size():
			if entries[j][0]==Flights.RUNS[i].PAD:
				start_pad=j+1
				break
		d.tile(right,top,width,47,Color("ffffff38") if on else Color("ffffff17"))
		d.surface(Rect2(right+12,top+11,25,25),d.LIME,6)
		d.label(str(i+1),right+24,top+29,16,d.INK,d.MONO,1)
		d.label(Flights.NAMES[i],right+49,top+31,21,d.WHITE,d.BOLD,0,width-218)
		d.label("PAD %02d  ·  %.1f s"%[start_pad,Flights.RUNS[i].DURATION_MS*.001],right+width-15,top+30,15,d.MUTED,d.MONO,2)
	d.label("↑  ↓    Select a pad      /      Click a pin      /      1  2  3    Watch a line      /      M    Back",66,d.h-22,15,d.MUTED,d.MONO)
	d.label("EAST  %+.1f m     NORTH  %+.1f m"%[pad[2],-pad[4]],d.w-66,d.h-22,15,d.MUTED,d.MONO,2)

func preview_map(d,entries,chosen):
	var x=chart_rect.position.x
	var y=chart_rect.position.y
	var size=plan_size
	d.draw_texture_rect(chart.get_texture(),chart_rect,false,Color(.74,.88,.84))
	d.tile(x,y,size,size,Color("061c244d"))
	for cell in range(1,10):
		var t=size*cell/10.
		var color=Color("ebf4fb43") if cell==5 else Color("ebf4fb1b")
		d.line(x+t,y,x+t,y+size,color)
		d.line(x,y+t,x+size,y+t,color)
	d.draw_rect(chart_rect,Color("a6c0bd66"),false,1.)
	# Draw the horizontal camera angle behind the markers. A displaced pin
	# still points from the real launch position, even on the turbine roof.
	var origin_point=origin_for(entries[chosen])
	var heading=deg_to_rad(entries[chosen][5])-PI*.5
	var half_angle=deg_to_rad(sim.aircraft.fov)*.5
	var inset=origin_point-chart_rect.position
	var radius=minf(size*.14,minf(minf(inset.x,inset.y),size-maxf(inset.x,inset.y))-2.)
	var cone=PackedVector2Array([origin_point])
	for i in 25:
		var angle=heading+lerpf(-half_angle,half_angle,i/24.)
		cone.append(origin_point+Vector2.from_angle(angle)*radius)
	d.draw_colored_polygon(cone,Color("ffbf7835"))
	for edge in [cone[1],cone[-1]]:
		d.draw_line(origin_point,edge,Color("121917b0"),3.,true)
		d.draw_line(origin_point,edge,Color("ffbf78d0"),1.4,true)
	d.draw_arc(origin_point,radius,heading-half_angle,heading+half_angle,25,Color("ffbf7880"),1.2,true)
	for i in entries.size():
		var p=marker_pos(entries[i])
		var origin=origin_for(entries[i])
		var current=i==chosen
		var color=d.LIME if current else (d.WHITE if hot==i else Color("e6eeec"))
		d.hit(p.x-17,p.y-17,34,34,"pin/"+str(i))
		if p!=origin:
			d.draw_line(origin,p,color,1.9,true)
			d.draw_circle(origin,2.8,color)
		if current:
			var dir=Vector2.from_angle(heading)
			var side=Vector2(-dir.y,dir.x)
			d.draw_colored_polygon(PackedVector2Array([p+dir*31,p+dir*18-side*6,p+dir*18+side*6]),color)
		if hot==i or current:d.draw_arc(p,20,0,TAU,40,color,1.5,true)
		d.draw_circle(p,16,d.INK,true,-1,true)
		d.draw_circle(p,14,color,true,-1,true)
		d.label("%02d"%(i+1),p.x,p.y+5,14,d.INK,d.MONO,1)
	d.tile(x+15,y+15,47,58,d.DARK)
	d.label("N",x+38,y+36,16,d.WHITE,d.MONO,1)
	d.draw_colored_polygon(PackedVector2Array([Vector2(x+38,y+42),Vector2(x+29,y+62),Vector2(x+38,y+58),Vector2(x+47,y+62)]),d.LIME)
	var bar=size*.1
	d.tile(x+14,y+size-61,bar+25,48,d.DARK)
	d.line(x+26,y+size-25,x+26+bar,y+size-25,d.WHITE,2.)
	for a in [x+26,x+26+bar]:d.line(a,y+size-31,a,y+size-22,d.WHITE,2.)
	d.label("50 m",x+26,y+size-36,15,d.WHITE,d.MONO)
