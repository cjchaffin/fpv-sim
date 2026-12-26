extends RefCounted
## Practice shares the hangar's logical pixel canvas. Keep playback footage
## visible between the top instrument strip and the transport controls.
const PANEL = Color("191616ed")
const PANEL_ALT = Color("292323f5")
const CYAN = Color("77dfdf")
const HONEY = Color("ffc680")
const PAGE = 6
var rail := Rect2()

static func timecode(ms: float) -> String:
	var t := maxi(0, roundi(ms))
	return "%02d:%02d.%03d" % [t / 60000, (t / 1000) % 60, t % 1000]

static func _button(d, x, y, width, key, title, primary = false, disabled = false):
	d.button(x, y, width, 49, "dvr/" + key, title, primary, disabled)

func draw(p, d):
	rail = Rect2()
	if p.panel == "view":
		_player(p, d)
	elif p.panel == "retry":
		_wait(p, d)
	else:
		_library(p, d)

func _stick(d, x: float, y: float, dx: float, dy: float, caption: String):
	d.surface(Rect2(x-49, y-49, 98, 98), Color("181312c9"), 21)
	d.line(x-38, y, x+38, y)
	d.line(x, y-38, x, y+38)
	var pt := Vector2(x+clampf(dx,-1,1)*37, y-clampf(dy,-1,1)*37)
	d.draw_circle(pt, 10., Color("11100ec7"), true, -1, true)
	d.draw_circle(pt, 6., HONEY, true, -1, true)
	d.label(caption, x, y+72, 14, d.WHITE, d.MONO, 1)

# Disabled controls still offer an explanation when the pointer rests on them.
func _hint(p,d,x: float,y: float) -> String:
	if p.message!="":return p.message
	var h: Vector2 = d.pointer-Vector2(x,y)
	var t=p.tape
	if h.y>=0 and h.y<=49:
		if h.x>=0 and h.x<184:return "Space  /  Start or pause playback"
		if h.x>=196 and h.x<308:return "Tab  /  Normal, half speed, quarter speed, double speed or reverse"
		if h.x>=320 and h.x<446:
			if not p.sim.saves.allow_write:return "Library is read-only. Check the hangar notice."
			if not p.can_save():return "This clip is already saved."
			return "S  /  Save this recording on this PC. An earlier save stays intact."
		if h.x>=458 and h.x<593:
			if not p.sim.saves.allow_write:return "Spots are read-only. Check the hangar notice."
			return "Save a level launch under this frame. Fly there later with a fresh pack."
		if h.x>=605 and h.x<766:
			if p.reference==t:return "Stop comparing with this flight."
			if t.pad_id=="":return "A ghost needs a named launch pad. This flight started at a saved spot."
			if t.start_tick>0:return "A ghost needs a complete recording from launch."
			if t.first_arm_tick()<0 or t.end_tick<=t.first_arm_tick():return "Arm and fly from the pad to record a ghost."
			if not p.can_ghost():return "Choose this clip from the hangar to use its original launch pad."
			return "Chase this flight after the next launch. The clocks align when you arm."
		if h.x>=778 and h.x<942:
			if t!=p.live:return "Retry works on your current flight. Mark a spot to start near this frame."
			if not p.journal.valid:return p.journal.error if p.journal.error!="" else "Reset to record a new attempt."
			if p.frame.soc<=0.:return "Choose an earlier frame with charge remaining."
			if not p.can_retry():return "Seek to an earlier frame to retry."
			return "Return to "+timecode(p.journal.snap(t.cursor_ms))+". The aircraft will wait for your input." if p.frame.armed else "Return disarmed to "+timecode(p.journal.snap(t.cursor_ms))+"."
		if h.x>=d.w-x*2.-334 and h.x<d.w-x*2.-172:return "B  /  Open recordings and saved launch spots"
	if t==p.live and p.journal.valid and t.cursor_ms>=t.end_tick and not p.playing:
		return "Drag left to retry an earlier moment    /    ← →  1 s    /    Shift  50 ms"
	return "Drag to seek    /    ← →  1 s    /    Shift  50 ms    /    I  Sticks"

func _player(p, d):
	var t = p.tape
	var s = p.frame
	var w: float = d.w
	var h: float = d.h
	var left := 48.
	var title := "FLIGHT DVR    /    "+str(p.name_of_clip()).to_upper()
	d.surface(Rect2(left,34,502,78), PANEL, 20)
	d.marker(left+22,62,title,HONEY)
	d.label(p.name_of_start(t.location,t.pad_id), left+20,94,24,d.WHITE,d.BOLD,0,451)
	d.surface(Rect2(w-620,34,572,78), PANEL, 20)
	var speed = s.v.length()*3.6
	for part in [[0,"SPEED","%.1f km/h"%speed], [146,"HEIGHT","%+.1f m"%s.p.y],
			[286,"VOLTAGE","%.2f V"%s.volts],[416,"THROTTLE","%d%%"%roundi(s.sticks.w*100)]]:
		var x := w-596.+float(part[0])
		d.label(part[1],x,61,14,d.MUTED,d.MONO)
		d.label(part[2],x,94,23,d.WHITE,d.BOLD)
	if p.instruments:
		_stick(d,103,h-328,s.sticks.z,2.*s.sticks.w-1.,"YAW  /  THR")
		_stick(d,w-103,h-328,s.sticks.x,s.sticks.y,"ROLL  /  PITCH")
	var y := h-223.
	d.surface(Rect2(left,y,w-2*left,195), PANEL, 27)
	var x := left+27.
	var mode = "PLAY" if p.playing else "HOLD"
	d.marker(x,y+35,mode+"    "+timecode(t.cursor_ms)+"   /   "+timecode(t.end_tick),HONEY)
	var msg := _hint(p,d,x,y+124.)
	d.label(msg,w-x,y+35,18,d.MUTED,d.BODY,2,w-x*2-438)
	rail = Rect2(x,y+52,w-x*2,56)
	d.hit(rail.position.x,rail.position.y,rail.size.x,rail.size.y,"dvr/seek")
	var ratio: float = clampf((t.cursor_ms-t.start_tick)/maxf(1.,t.duration_ms),0.,1.)
	var head := x+ratio*rail.size.x
	var base := rail.end.y-6.
	for i in p.strip.size():
		var at: float = x + rail.size.x*(i+.5)/p.strip.size()
		var height := 3.+clampf(p.strip[i],0.,1.)*36.
		d.line(at,base-height,at,base,HONEY if at<head else Color("e0d2cd77"),minf(4.,rail.size.x/p.strip.size()*.66))
	d.line(x,base+3,rail.end.x,base+3,d.LINE)
	d.line(head,rail.position.y,head,base+4,d.WHITE,2.2)
	d.draw_circle(Vector2(head,rail.position.y+1.),4.,d.WHITE,true,-1,true)
	var top := y+124.
	_button(d,x,top,184,"play","Pause   /   Space" if p.playing else "Play   /   Space",true,t.duration_ms<1)
	_button(d,x+196,top,112,"speed",p.speed_label())
	_button(d,x+320,top,126,"save","Save clip",false,not p.can_save())
	_button(d,x+458,top,135,"spot","Mark spot",false,not p.can_mark())
	_button(d,x+605,top,161,"ghost","Ghost off" if p.reference == t else "Use ghost",false,not p.can_ghost())
	_button(d,x+778,top,164,"retry","Retry here",false,not p.can_retry())
	_button(d,w-x-334,top,162,"library","Library")
	_button(d,w-x-160,top,160,"back","Back   /   Esc")

func _wait(p,d):
	var x: float = d.w*.5-330.
	var y: float = d.h*.5-138.
	d.surface(Rect2(x,y,660,276),PANEL_ALT,26)
	d.marker(x+32,y+45,"RETRY     /     "+timecode(p.journal.target_tick),HONEY)
	d.label("Replaying your inputs",x+30,y+105,43,d.WHITE,d.HEAD)
	d.label("The simulation will pause at the selected instant.",x+32,y+142,21,d.MUTED)
	d.tile(x+32,y+169,596,5,d.LINE)
	d.tile(x+32,y+169,596*clampf(p.journal.progress,0.,1.),5,HONEY)
	_button(d,x+430,y+200,198,"cancel","Cancel   /   Esc")
	d.label("%d%%"%roundi(100.*p.journal.progress),x+32,y+234,21,d.WHITE,d.MONO)
func _library(p,d):
	var spots: bool = p.panel == "spots"
	var w: float = minf(1470., d.w-116.)
	var x: float = (d.w-w)*.5
	var y: float = (d.h-806.)*.5
	d.tile(0,0,d.w,d.h,Color("100e10a6"))
	d.surface(Rect2(x,y,w,806),PANEL_ALT,34)
	x += 45.
	w -= 90.
	d.marker(x,y+53,"PRACTICE   /   ON THIS PC",HONEY)
	d.label("Launch spots" if spots else "Flight library",x-3,y+120,57,d.WHITE,d.HEAD)
	if p.current_here() and p.previous_here():
		_button(d,x+w-748,y+65,181,"previous","Last flight")
	_button(d,x+w-554,y+65,182,"latest","Current flight" if p.current_here() else "Last flight",false,not p.recent_here())
	_button(d,x+w-359,y+65,183,"library" if spots else "spots","Recordings" if spots else "Launch spots")
	_button(d,x+w-163,y+65,163,"close","Back   /   Esc")
	var help := "Mark a clear surface below the replay. Launch with your current build and a fresh pack." if spots else "J freezes free flight. Review up to two minutes and save a clip to keep it here."
	d.label(help,x,y+166,22,d.MUTED,d.BODY,0,w-200)
	d.label("%02d  /  24"%p.rows.size(),x+w,y+166,18,d.MUTED,d.MONO,2)
	d.line(x,y+192,x+w,y+192)
	if p.rows.is_empty():
		_empty(p,d,spots,x,y,w)
	else:
		for i in PAGE:
			var index: int = p.page*PAGE+i
			if index >= p.rows.size():break
			var item = p.rows[index]
			var top: float = y+210+i*76
			d.surface(Rect2(x,top,w,70),Color("ffecd708") if i%2==0 else Color("ffecd710"),14)
			d.label("%02d"%item.slot,x+19,top+43,23,HONEY,d.MONO)
			var place: String = "Unavailable"
			var info: String = "Check the local file."
			if item.available:
				if spots:
					place = p.World.NAMES[item.location]
					info = "E %+.1f   N %+.1f    /    %.1f m high    /    %03d°"%[item.p.x,-item.p.z,item.p.y,posmod(roundi(rad_to_deg(item.yaw)),360)]
				else:
					place = p.name_of_start(item.location,item.pad_id)
					info = ("HD" if item.view.hd else "Analog")+"    /    "+timecode(item.duration_ms)+"    /    %d° tilt"%roundi(item.view.tilt)
			if item.status=="protected":info = "Protected folder"
			if item.recovered:info += "    /    Recovered"
			d.label(place,x+80,top+29,22,d.WHITE,d.BOLD,0,w-670)
			d.label(info,x+80,top+54,17,d.MUTED,d.MONO,0,w-670)
			var id = str(item.slot)
			if p.confirm==item.slot:
				d.label("Delete permanently?",x+w-353,top+43,20,HONEY,d.BOLD,2)
				# A double-click on the original Delete target must be harmless.
				_button(d,x+w-330,top+10,151,"erase/"+id,"Delete")
				_button(d,x+w-166,top+10,150,"keep","Keep",true)
			elif p.switch_slot==item.slot:
				d.label("Leave this flight?" if p.sim.page=="pause" else "Open this map?",x+w-374,top+43,20,HONEY,d.BOLD,2)
				_button(d,x+w-351,top+10,149,"keep","Stay",true)
				_button(d,x+w-189,top+10,173,"switch/"+id,"Switch map")
			else:
				var other: bool = item.available and item.location!=p.sim.location
				var title := "Switch map" if other else ("Fly here" if spots else "Open clip")
				_button(d,x+w-365,top+10,185,"open/"+id,title,false,not item.available)
				_button(d,x+w-166,top+10,150,"delete/"+id,"Delete",false,not item.deletable or not p.sim.saves.allow_write)
	d.line(x,y+688,x+w,y+688)
	var text: String = p.message
	if text=="":
		text = "Spots store position and heading. Clearance is checked again before launch." if spots else "Saved clips stay on this PC. Use a full launch recording for a ghost."
	d.label(text,x,y+750,21,HONEY if p.message!="" else d.MUTED,d.BODY,0,w-435)
	_button(d,x+w-409,y+717,153,"clear","Clear ghost",false,p.reference==null)
	_button(d,x+w-241,y+717,71,"prev","‹",false,p.page==0)
	d.label("%d / %d"%[p.page+1,p.page_count()],x+w-121,y+750,18,d.WHITE,d.MONO,1)
	_button(d,x+w-72,y+717,72,"next","›",false,p.page+1==p.page_count())

func _empty(p,d,spots,x,y,w):
	var cx: float = x+w*.5
	var cy: float = y+395.
	if spots:
		for i in 3:
			d.draw_arc(Vector2(cx,cy),17.+i*15,0.,TAU,96,Color(HONEY,1.-i*.29),2.6,true)
		d.draw_circle(Vector2(cx,cy),5.,HONEY)
	else:
		for i in 43:
			var height: float = 5.+absf(sin(i*.61)+sin(i*.32)*.5)*28.*sin(PI*i/42.)
			var xpos: float = cx+(i-21)*6.
			d.line(xpos,cy-height,xpos,cy+height,HONEY if i<=21 else Color("f6d0ae70"),3.)
	d.label("No saved spots" if spots else "No saved flights",cx,cy+106,36,d.WHITE,d.HEAD,1)
	var hint := "Choose Mark spot in the player to save a launch point." if spots else "Take off, press J and choose Save clip."
	d.label(hint,cx,cy+150,23,d.MUTED,d.BODY,1)
	if not p.recent_here() and p.sim.page=="home":
		_button(d,cx-115,cy+183,230,"fly","Start flying",true)
