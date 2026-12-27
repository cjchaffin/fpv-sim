extends Control
## A single landscape surface. Every hit target and its label share the same
## device-safe coordinate transform. Radio retains the original K5 widgets.
const FONT = preload("res://BarlowCondensed-Bold.ttf")
const TEXT := Color("f7f6ed")
const DIM := Color("afc4ce")
const GOLD := Color("ffba54")
const LIME := Color("8debcd")
const INK := Color("0b1822")
const PANEL := Color("0c1d29ed")
const SOFT := Color("213b4af7")
const TABS := ["home","aircraft","view","wind","practice","race"]
const NAMES := ["FLY","AIRCRAFT","CAMERA + OSD","CONDITIONS","PRACTICE","RACE"]
var host
var prefs
var sim
var tab := ""
var widgets := {}
var captions := []
var surface := []
var unit := 1.
var origin := Vector2.ZERO
var w := 1440.
var note := ""
var note_until := 0
var from_pause := false
var kind := 0
var cursor := 0
var rows := []
var erase_pending := false
var tuning := 0
var status_line := ""
var pb := {}
var active_timeline := false
var throttle_path := PackedVector2Array()
var bar: HSlider
var pending_save := -1
var note_bar: Label

func setup(scene):
	host = scene
	prefs = host.prefs
	sim = host.session
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	hide()

func clear_page():
	if bar:bar = null
	active_timeline = false
	for child in get_children():
		remove_child(child)
		child.queue_free()
	widgets.clear()
	captions.clear()
	surface.clear()
	erase_pending = false

func close():
	clear_page()
	tab = ""
	hide()
	host.hud.queue_redraw()

func box(color: Color,edge:=Color.TRANSPARENT,radius:=9.) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.set_corner_radius_all(maxi(2,roundi(unit*radius)))
	if edge.a>0.:
		style.set_border_width_all(maxi(1,roundi(unit*1.5)))
		style.border_color = edge
	style.content_margin_left = 0.
	style.content_margin_right = 0.
	style.content_margin_bottom = 0.
	style.content_margin_top = 0.
	return style

func rect(x: float,y: float,width: float,h: float) -> Rect2:
	return Rect2(origin+unit*Vector2(x,y),unit*Vector2(width,h))

func pane(x: float,y: float,width: float,h: float,color:=PANEL,edge:=Color.TRANSPARENT):
	surface.append([rect(x,y,width,h),box(color,edge,16.)])

func caption(x: float,y: float,width: float,px: int,text: String,color:=TEXT,align:=HORIZONTAL_ALIGNMENT_LEFT):
	captions.append([x,y,width,px,text,color,align])

func ink(x: float,y: float,width: float,px: int,text: String,color:=TEXT,align:=HORIZONTAL_ALIGNMENT_LEFT):
	var size_px := maxi(10,roundi(px*unit))
	var line := width*unit
	var needed := FONT.get_string_size(text,HORIZONTAL_ALIGNMENT_LEFT,-1,size_px).x
	if needed>line:size_px = maxi(9,floori(size_px*line/needed))
	draw_string(FONT,origin+unit*Vector2(x,y),text,align,line,size_px,color)

func button(id: String,title: String,x: float,y: float,width: float,h: float,cb: Callable,tone:=0,px:=34) -> Button:
	var b := Button.new()
	b.name = id
	widgets[id] = b
	var pos := rect(x,y,width,h)
	b.position = pos.position
	b.size = pos.size
	b.focus_mode = Control.FOCUS_NONE
	b.text = title
	b.clip_text = true
	var bg: Color = [SOFT,GOLD,Color("193e40"),Color("112532db"),Color("643934")][tone]
	var edge: Color = [Color("416071"),Color.TRANSPARENT,LIME,Color.TRANSPARENT,Color("cb7763")][tone]
	var fg: Color = [TEXT,INK,LIME,DIM,TEXT][tone]
	b.add_theme_stylebox_override("normal",box(bg,edge))
	b.add_theme_stylebox_override("hover",box(bg.lightened(.08),edge))
	b.add_theme_stylebox_override("pressed",box(bg.lightened(.17),GOLD))
	b.add_theme_stylebox_override("disabled",box(Color("152934da")))
	for state in ["font_color","font_hover_color","font_pressed_color","font_focus_color"]:
		b.add_theme_color_override(state,fg)
	b.add_theme_color_override("font_disabled_color",Color("83949c"))
	b.add_theme_font_override("font",FONT)
	var fs := maxi(11,roundi(px*unit))
	var need := FONT.get_string_size(title,HORIZONTAL_ALIGNMENT_LEFT,-1,fs).x
	if need>pos.size.x-unit*10: fs = maxi(10,floori(fs*(pos.size.x-unit*10)/need))
	b.add_theme_font_size_override("font_size",fs)
	add_child(b)
	b.pressed.connect(cb)
	return b

func toast(message: String):
	note = message
	note_until = Time.get_ticks_msec()+3400
	if note_bar:
		note_bar.text = message
		note_bar.visible = not message.is_empty()
	queue_redraw()

func notification_bar():
	note_bar = Label.new()
	note_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	note_bar.add_theme_font_override("font",FONT)
	note_bar.add_theme_font_size_override("font_size",maxi(12,roundi(30*unit)))
	note_bar.add_theme_stylebox_override("normal",box(Color("142935fc"),GOLD))
	note_bar.add_theme_color_override("font_color",GOLD)
	note_bar.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note_bar.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	note_bar.clip_text = true
	var r := rect(100,655,w-200,59)
	note_bar.position = r.position
	note_bar.size = r.size
	note_bar.text = note
	note_bar.visible = not note.is_empty() and Time.get_ticks_msec()<note_until
	add_child(note_bar)

func stepper(id: String,x: float,y: float,width: float,label: String,value: String,cb: Callable):
	pane(x,y,width,90,SOFT)
	caption(x+15,y+35,width-190,24,label,DIM)
	caption(x+15,y+73,width-190,38,value)
	button(id+"_less","−",x+width-174,y+5,80,80,func(): cb.call(-1),3,44)
	button(id+"_more","+",x+width-85,y+5,80,80,func(): cb.call(1),3,44)

func header():
	pane(10,8,w-20,100,Color("091b28f5"))
	caption(64,76,112,57,"KILN",TEXT)
	var tw := (w-207.)/TABS.size()
	for i in TABS.size():
		var page_name: String = TABS[i]
		var selected := tab==page_name or (tab=="tune" and page_name=="aircraft")
		button("tab_"+page_name,NAMES[i],186+tw*i,17,tw-8,82,func():go(page_name),2 if selected else 3,31)

func go(name: String):
	if name!=tab:
		note = ""
		if name=="practice":
			kind = 0
			cursor = 0
		if tab=="tune":prefs.draft = prefs.sets[prefs.key()].duplicate()
		page(name)

func vista():
	host.session.ghost.visible = false
	for v in host.site.meta.views:
		if v[0]=="hero":
			host.camera.keep_aspect = Camera3D.KEEP_HEIGHT
			host.camera.fov = v[7]
			host.camera.look_at_from_position(host.site.point(v,1),host.site.point(v,4))
			return

func page(value: String):
	clear_page()
	tab = value
	size = host.hud.size
	var safe: Rect2 = host.sticks.bounds
	unit = maxf(.2,minf(safe.size.x/1440.,safe.size.y/720.))
	w = minf(safe.size.x/unit,1840.)
	origin = safe.get_center()-Vector2(w,720.)*unit*.5
	show()
	if tab in TABS or tab=="tune":
		header()
		if tab=="view":host.restore_live_view()
		else:vista()
	match tab:
		"home": home()
		"aircraft": aircraft()
		"tune": tune()
		"wind": wind()
		"view": optics()
		"radio": radio()
		"pause": pause_panel()
		"practice": practice()
		"race": race()
		"finish": finish()
		"viewer": viewer()
		"retry": retry()
	notification_bar()
	if not prefs.warning.is_empty():toast(prefs.warning)
	queue_redraw()
	host.hud.queue_redraw()

func launch(race_mode: bool,radio_mode: bool):
	if not host.prepare_flight(race_mode):
		toast("Check the aircraft tune and launch clearance.")
		return
	if radio_mode:host.open_radio()
	else:host.begin_touch()

func home():
	var left := w*.457
	pane(10,128,left,573)
	caption(52,186,left-100,29,"FREE FLIGHT     /     INDUSTRIAL",LIME)
	caption(49,281,left-78,90,"Northbank Works")
	caption(52,335,left-95,34,prefs.info().name+"     /     "+prefs.MODES[prefs.mode]+"     /     "+("Hold charge" if prefs.hold else "Live pack"),DIM)
	caption(52,404,410,27,"LAUNCH PAD",GOLD)
	caption(52,404,left-84,26,("%02d   /   11"%(host.site.pad_index+1)) if sim.spot.is_empty() else "CUSTOM",DIM,HORIZONTAL_ALIGNMENT_RIGHT)
	button("prev","‹",48,421,88,88,func():shift_pad(-1),0,58)
	button("next","›",left-118,421,88,88,func():shift_pad(1),0,58)
	caption(144,481,left-272,44,sim.pad_name(),TEXT,HORIZONTAL_ALIGNMENT_CENTER)
	var bw := left-78.
	button("radio","FLY WITH RADIO",48,550,bw*.62-6,105,func():launch(false,true),1,40)
	button("touch","TOUCH",48+bw*.62+6,550,bw*.38-6,105,func():launch(false,false),0,38)
	pane(w-488,600,474,98,Color("0a1d29e8"))
	caption(w-459,639,412,26,"NORTHBANK     /     "+("GHOST ON" if sim.ghost_on else "NB4"),LIME)
	caption(w-459,677,412,31,("%d m/s    ·    %03d°   /   GUST %d m/s"%[prefs.speed,prefs.heading,prefs.gust]) if (prefs.speed or prefs.gust) else "CALM     /     LATE SUN")
	if sim.ghost_on:
		button("clearghost","CLEAR GHOST",w-272,492,254,88,func():sim.clear_ghost();page("home"),3,30)

func shift_pad(direction: int):
	host.change_pad(direction)
	page("home")

func select_air(index: int):
	var prior: int = prefs.aircraft
	prefs.choose(index)
	if not host.prepare_flight(false):
		prefs.choose(prior)
		host.prepare_flight(false)
		toast("Could not load that aircraft.")
	else:prefs.save()
	page("aircraft")

func aircraft():
	var half := w*.49
	pane(10,128,half,573)
	pane(half+26,128,w-half-36,573)
	caption(48,189,half-78,46,"Aircraft")
	caption(48,188,half-78,27,"VIRTUAL BETAFLIGHT",LIME,HORIZONTAL_ALIGNMENT_RIGHT)
	for i in 4:
		var air: Dictionary = prefs.Fleet.CLASSES[prefs.Fleet.ORDER[i]]
		var active: bool = i==prefs.aircraft
		button("air"+str(i),air.name.to_upper(),46,217+110*i,half-72,95,func():select_air(i),2 if active else 0,39)
	var x := half+61.
	var width := w-x-47.
	var spec: Dictionary = prefs.Fleet.Parts.spec(prefs.Fleet.parts(prefs.key()))
	caption(x,188,width,35,prefs.info().badge,GOLD)
	caption(x,256,width,45,"%d g    /    %dS    /    %d mAh    /    %d KV"%[roundi(spec.grams),spec.cells,spec.capacity_mah,spec.kv])
	caption(x,307,width,28,"FLIGHT MODE    ·    AUX overrides the selection",DIM)
	for i in 3:
		button("mode"+str(i),prefs.MODES[i].to_upper(),x+i*width/3.,328,width/3.-8,78,func():prefs.mode=i;prefs.save();page("aircraft"),2 if prefs.mode==i else 0,31)
	button("tune","RATES   /   EXPO   /   PID",x,425,width-8,89,func():page("tune"),1,36)
	var slot = prefs.slots.get(str(prefs.chosen_slot))
	var name: String = prefs.Fleet.CLASSES[prefs.Fleet.ORDER[slot.aircraft]].name if slot else "Empty"
	caption(x,560,width-8,30,"SLOT %02d    /    %s"%[prefs.chosen_slot+1,name],DIM)
	button("slot","SLOT   ›",x,580,width*.29,84,func():prefs.chosen_slot=(prefs.chosen_slot+1)%4;page("aircraft"))
	button("store","SAVE BUILD",x+width*.31,580,width*.34,84,save_build,0,30)
	button("load","LOAD",x+width*.67,580,width*.33-8,84,load_build).disabled = not slot

func save_build():
	if prefs.slots.has(str(prefs.chosen_slot)) and pending_save!=prefs.chosen_slot:
		pending_save = prefs.chosen_slot
		toast("Tap Save Build again to replace slot %d."%(pending_save+1))
		return
	prefs.remember_slot()
	pending_save = -1
	page("aircraft")
	toast("Aircraft, tune and camera saved.")

func load_build():
	if prefs.recall_slot():
		select_air(prefs.aircraft)
		toast("Saved build loaded.")

func tune():
	pane(10,128,w-20,573)
	caption(46,190,w-690,45,prefs.info().name.to_upper()+"    /    ACTUAL RATES")
	for axis in 3:
		button("axis"+str(axis),["ROLL","PITCH","YAW"][axis],w-644+axis*198,147,187,78,func():prefs.axes=axis;page("tune"),2 if prefs.axes==axis else 0)
	var width := (w-115.)/3.
	var terms := ["CENTER   °/s","MAX   °/s","EXPO   %","P   /   PROPORTIONAL","I   /   INTEGRAL","D   /   DERIVATIVE","F   /   FEEDFORWARD"]
	for j in 7:
		var k: int = j*3+prefs.axes
		var v: int = prefs.draft[k]*(10 if j<2 else 1)
		stepper("set"+str(j),46+(j%3)*(width+12),251+int(j/3.)*105,width,terms[j],str(v),func(dir):edit(k,dir))
	button("scale","STEP   ×%d"%[1,5,10][tuning],46+width+12,461,width,90,func():tuning=(tuning+1)%3;page("tune"),3)
	button("stock","RESTORE STOCK",46+2*(width+12),461,width,90,func():prefs.draft=prefs.stock(prefs.aircraft);page("tune"),0,31)
	button("discard","CANCEL",46,580,width,86,func():go("aircraft"))
	button("apply","APPLY AND SAVE",46+width+12,580,2*width+12,86,apply_tune,1,37)

func edit(k: int,direction: int):
	var v: PackedInt32Array = prefs.draft
	var low := 1 if k<6 else 0
	var high: int = prefs.LIMITS[k]
	if k<3:high = v[k+3]
	elif k<6:low = v[k-3]
	v[k] = clampi(v[k]+direction*[1,5,10][tuning],low,high)
	page("tune")

func apply_tune():
	var prior: PackedInt32Array = prefs.sets[prefs.key()]
	prefs.sets[prefs.key()] = prefs.draft.duplicate()
	if not host.prepare_flight(false):
		prefs.sets[prefs.key()] = prior
		host.prepare_flight(false)
		toast("Virtual firmware rejected that tune.")
		return
	prefs.save()
	page("aircraft")
	toast("Tune verified by the virtual controller.")


func optics():
	var cam: Dictionary = prefs.view()
	var width := minf(710.,w*.51)
	pane(10,128,width,573)
	caption(46,192,width-70,44,"FPV camera")
	caption(46,192,width-72,28,prefs.info().name.to_upper(),LIME,HORIZONTAL_ALIGNMENT_RIGHT)
	var bw := width-72
	button("legacy","NB1 VIEW",46,218,bw*.5-6,80,func():camera_preset(true),2 if cam.legacy else 0,32)
	button("windows","WINDOWS 1.6",52+bw*.5,218,bw*.5-6,80,func():camera_preset(false),2 if cam==prefs.preset(prefs.aircraft) else 0,32)
	stepper("angle",46,312,bw,"CAMERA TILT","%d°"%cam.tilt,func(d):change_camera(d,0))
	stepper("fov",46,414,bw,"VERTICAL FOV" if cam.legacy else "HORIZONTAL FOV","92°" if cam.legacy else "%d°"%cam.fov,func(d):change_camera(0,d))
	stepper("volume",46,516,bw,"MOTOR AUDIO","MUTED" if not prefs.volume else "%d%%"%prefs.volume,func(d):adjust("volume",d*5,0,100))
	caption(46,663,bw,27,"Changes are saved for your next flight.",DIM)
	pane(w-579,570,564,129)
	button("osd","OSD  "+("ON" if prefs.osd else "OFF"),w-555,590,243,87,func():toggle("osd"),2 if prefs.osd else 0)
	button("sticks","STICKS  "+("ON" if prefs.show_sticks else "OFF"),w-299,590,261,87,func():toggle("show_sticks"),2 if prefs.show_sticks else 0)

func camera_preset(legacy: bool):
	prefs.optics[prefs.key()] = {"legacy":true,"tilt":12,"fov":118} if legacy else prefs.preset(prefs.aircraft)
	prefs.save()
	page("view")

func change_camera(angle: int,field: int):
	var cam: Dictionary = prefs.view()
	cam.tilt = clampi(cam.tilt+angle,0,60)
	if field!=0:
		if cam.legacy:
			cam.fov = roundi(rad_to_deg(2.*atan(tan(deg_to_rad(46.))*size.x/maxf(1.,size.y))))
			cam.legacy = false
		cam.fov = clampi(cam.fov+field*2,75,150)
	prefs.save()
	page("view")

func toggle(name: String):
	prefs.set(name,not prefs.get(name))
	prefs.save()
	page(tab)

func adjust(name: String,d: int,lo: int,hi: int):
	prefs.set(name,clampi(prefs.get(name)+d,lo,hi))
	host.rotors.enable(prefs.volume)
	prefs.save()
	page(tab)

func wind():
	var mid := w*.53
	pane(10,128,mid-12,573)
	caption(46,193,mid-62,46,"Wind and turbulence")
	var span := mid-84.
	stepper("wind",46,224,span,"WIND SPEED","%d m/s"%prefs.speed,func(d):adjust("speed",d,0,18))
	stepper("bearing",46,331,span,"BLOWING TOWARD    /    0° NORTH","%03d°"%prefs.heading,func(d):turn_wind(d))
	stepper("gust",46,438,span,"TURBULENCE","%d m/s"%prefs.gust,func(d):adjust("gust",d,0,4))
	button("clear","CALM AIR",46,570,span,92,calm)
	pane(mid+18,128,w-mid-28,573)
	var x := mid+55.
	var width := w-x-48.
	caption(x,197,width,44,"Battery")
	caption(x,260,width,31,"Free flight",GOLD)
	button("drain","NORMAL",x,288,width/2.-6,92,func():battery(false),2 if not prefs.hold else 0)
	button("hold","INFINITE",x+width/2.+6,288,width/2.-6,92,func():battery(true),2 if prefs.hold else 0)
	caption(x,451,width,32,"Infinite holds your starting charge.",TEXT)
	caption(x,494,width,32,"Voltage still dips under load.",DIM)
	caption(x,604,width,30,"Races always use normal drain.",LIME)

func turn_wind(d: int):
	prefs.heading = wrapi(prefs.heading+15*d,0,360)
	prefs.save()
	page("wind")

func calm():
	prefs.speed = 0
	prefs.heading = 0
	prefs.gust = 0
	prefs.save()
	page("wind")

func battery(value: bool):
	prefs.hold = value
	prefs.save()
	page("wind")

func channel(ch: int) -> String:
	return "OFF" if ch==0 else "CH%d%s"%[absi(ch)," INV" if ch<0 else ""]

func radio():
	var rx = host.rx
	var width := (w-100.)/3.
	button("back","‹    HANGAR",34,545,width,90,func():host.open_hangar(),0,34)
	button("mode","MODE    /    "+channel(rx.mode_binding),50+width,545,width,90,func():change_channel(false),0,31)
	button("turtle","TURTLE    /    "+channel(rx.turtle_binding),66+2*width,545,width,90,func():change_channel(true),0,31)
	caption(36,684,w-72,27,"Mode switch    /    LOW  Acro      MID  Angle      HIGH  Horizon       •       Assign Turtle to a separate switch.",TEXT,HORIZONTAL_ALIGNMENT_CENTER)

func change_channel(turtle: bool):
	var rx = host.rx
	var mode: int = rx.mode_binding
	var flip: int = rx.turtle_binding
	if turtle:
		flip = rx.next_turtle_binding(1)
	else:
		var options := [0]
		for i in range(5,17):
			if i not in [absi(rx.arm_binding),absi(flip)]:
				options.append(i)
				options.append(-i)
		mode = options[(options.find(mode)+1)%options.size()]
	if rx.set_bindings(rx.arm_binding,mode,flip):
		rx.interrupt()
		prefs.remember_radio(rx)
	page("radio")

func pause_panel():
	var x := w*.5-514.
	pane(x,66,1028,588)
	caption(x+42,146,945,58,"Flight paused")
	caption(x+42,142,945,31,sim.pad_name().to_upper(),LIME,HORIZONTAL_ALIGNMENT_RIGHT)
	caption(x+42,207,945,29,"Center sticks and lower throttle. Resume needs a fresh arm if you were flying.",DIM)
	button("resume","RESUME",x+42,242,458,98,func():host.resume_session(),1,38)
	button("reset","RESET TO PAD",x+518,242,467,98,reset_flight)
	button("review","REPLAY   /   RETRY",x+42,357,458,98,func():watch(sim.live,true),0,34).disabled = sim.live.count<2 or sim.racing
	button("mark","MARK SPOT",x+518,357,467,98,func():mark_spot(false)).disabled = sim.racing or host.live_result.is_empty()
	button("menu","HANGAR",x+42,472,458,98,func():host.open_hangar(),0,34)
	button("radio","RADIO",x+518,472,467,98,func():host.open_radio(),0,34)
	caption(x+42,623,945,28,"Reset, Radio and Hangar end the flight. Keep the last two minutes in Practice.",DIM)

func reset_flight():
	close()
	host.sticks.paused = false
	host.restart()

func mark_spot(recorded: bool):
	var state: Dictionary = sim.frame if recorded else {"p":host.live_result[0],"q":host.live_result[1]}
	var id: int = sim.mark(state)
	toast("Spot %02d saved in Practice."%id if id>0 else sim.error)

func practice():
	pane(10,128,w-20,573)
	var left := w*.362
	caption(50,193,left-60,48,"Practice")
	for i in 3:
		button("kind"+str(i),["LAST FLIGHT","SAVED CLIPS","LAUNCH SPOTS"][i],48,225+i*112,left-72,96,func():category(i),2 if kind==i else 0,34)
	button("clear","CLEAR GHOST",48,562,left-72,96,func():sim.clear_ghost();page("practice"),0,32).disabled = not sim.ghost_on
	rows = []
	if kind==1:rows = sim.library.list_recordings()
	if kind==2:rows = sim.spots.list_spots()
	cursor = clampi(cursor,0,maxi(0,rows.size()-1))
	var x := left+22.
	var width := w-x-48.
	var available := (kind==0 and sim.previous!=null) or (kind!=0 and not rows.is_empty())
	if not available:
		caption(x,320,width,54,["Ready for your first flight","No saved clips","No saved launch spots"][kind],TEXT,HORIZONTAL_ALIGNMENT_CENTER)
		caption(x,394,width,32,["Fly, then pause or return to the hangar.","In a replay, tap Save Clip to keep the flight.","Pause over a clear, flat surface and tap Mark Spot."][kind],DIM,HORIZONTAL_ALIGNMENT_CENTER)
		return
	if kind!=0:
		button("prev","‹",x,174,94,88,func():browse(-1),0,55)
		button("next","›",x+width-94,174,94,88,func():browse(1),0,55)
		caption(x+105,234,width-210,38,"%02d   /   %02d"%[cursor+1,rows.size()],TEXT,HORIZONTAL_ALIGNMENT_CENTER)
		button("erase","DELETE",x,566,width,92,remove_row,4,31)
		if not rows[cursor].available:
			caption(x,367,width,40,"This item could not be loaded.",GOLD)
			return
	if kind==2:
		var row: Dictionary = rows[cursor]
		caption(x,333,width,45,"SPOT %02d   /   NORTHBANK"%row.slot,LIME)
		caption(x,393,width,32,"X %.1f m     Z %.1f m     HEIGHT %.1f m"%[row.p.x,row.p.z,row.p.y],DIM)
		button("flyspot","USE THIS LAUNCH SPOT",x,443,width,98,choose_spot,1)
	else:
		var item = sim.previous if kind==0 else rows[cursor]
		var pad: String = item.pad_id
		var title := "CUSTOM SPOT" if pad.is_empty() else str(host.site.meta.pads[sim.Recording.PADS[0].find(pad)][1]).to_upper()
		caption(x,337,width,49,title,LIME)
		caption(x,395,width,32,("LAST FLIGHT" if kind==0 else "CLIP %02d"%item.slot)+"    /    "+sim.Loop.format_time_ms(item.duration_ms),DIM)
		button("watch","WATCH",x,443,width*.49,98,func():watch(selected_clip(),false),1)
		button("ghost","USE GHOST",x+width*.51,443,width*.49,98,func():select_ghost(selected_clip())).disabled = pad.is_empty()

func category(value: int):
	kind = value
	cursor = 0
	page("practice")

func browse(d: int):
	cursor = wrapi(cursor+d,0,rows.size())
	page("practice")

func selected_clip():
	return sim.previous if kind==0 else sim.library.open(rows[cursor].slot)

func remove_row():
	if not erase_pending:
		erase_pending = true
		widgets["erase"].text = "CONFIRM DELETE"
		return
	var slot: int = rows[cursor].slot
	var ok: bool = sim.spots.erase(slot,true) if kind==2 else sim.library.erase(slot,true)
	if ok and kind==2 and sim.spot_number==slot:
		sim.clear_spot()
		host.prepare_flight(false)
	page("practice")
	toast("Item deleted." if ok else "Item unavailable.")

func choose_spot():
	if sim.use_spot(rows[cursor].slot): page("home")
	else:toast(sim.error)

func watch(tape,paused: bool):
	if not sim.watch(tape):
		toast(sim.error)
		return
	from_pause = paused
	if paused:sim.seek(maxi(tape.start_tick,tape.end_tick-1500))
	page("viewer")

func select_ghost(tape):
	if not sim.use_ghost(tape):
		toast(sim.error)
		return
	var i: int = sim.Recording.PADS[0].find(tape.pad_id)
	prefs.pad = i
	sim.clear_spot()
	if host.prepare_flight(false):
		prefs.save()
		page("home")
		toast("Ghost selected. Launch from "+sim.pad_name()+".")
	else:
		sim.clear_ghost()
		toast("Launch unavailable.")

func race():
	pb = sim.pb()
	var half := w*.52
	pane(10,128,half-10,573)
	pane(half+17,128,w-half-27,573,Color("0c1d29e5"))
	caption(48,191,half-102,29,"NORTHBANK   /   STOCK COURSE",LIME)
	caption(47,278,half-82,88,"Apron Circuit")
	caption(48,337,half-96,36,"8 GATES    ·    3 LAPS    ·    "+prefs.info().name.to_upper(),TEXT)
	caption(48,405,half-96,33,"BEST TOTAL    /    "+sim.Loop.format_time_ms(pb.get("total_time_ms",-1)),GOLD)
	button("ghost","PERSONAL BEST GHOST    /    "+("ON" if sim.show_pb else "OFF"),48,437,half-94,87,func():sim.show_pb=not sim.show_pb;page("race"),2 if sim.show_pb else 0,32)
	var bw := half-94.
	button("radio","RACE WITH RADIO",48,555,bw*.63-5,103,func():launch(true,true),1,37)
	button("touch","TOUCH",53+bw*.63,555,bw*.37-5,103,func():launch(true,false))
	caption(half+52,184,w-half-94,28,"ENTRY SIDE    /    01 START + FINISH",LIME)
	caption(half+52,657,w-half-94,26,"Take off after GO. Cross the bright side of each gate.",DIM)

func finish():
	var x := w*.5-473.
	pane(x,73,946,575)
	var loop = sim.loop
	caption(x+36,151,874,56,"Apron Circuit")
	caption(x+36,151,874,34,"PERSONAL BEST" if loop.is_new_pb else "FINISH",GOLD,HORIZONTAL_ALIGNMENT_RIGHT)
	caption(x+36,269,874,105,loop.format_time_ms(loop.total_time_ms),LIME,HORIZONTAL_ALIGNMENT_CENTER)
	for i in loop.lap_times_ms.size():
		caption(x+64,342+i*60,820,35,"LAP %d"%(i+1),DIM)
		caption(x+64,342+i*60,820,43,loop.format_time_ms(loop.lap_times_ms[i]),TEXT,HORIZONTAL_ALIGNMENT_RIGHT)
	button("home","HANGAR",x+36,518,423,92,func():host.open_hangar("race"))
	button("reset","RACE AGAIN",x+480,518,430,92,reset_flight,1)


func viewer():
	pane(10,14,w-20,103,Color("071721df"))
	pane(10,486,w-20,220,Color("071721ef"))
	button("back","‹   BACK",26,24,184,82,exit_viewer,0,32)
	button("save","SAVE CLIP",w-519,24,237,82,save_clip,0,31)
	button("mark","MARK SPOT",w-265,24,237,82,func():mark_spot(true),0,31)
	bar = HSlider.new()
	bar.min_value = sim.viewer.start_tick
	bar.max_value = maxi(sim.viewer.end_tick,sim.viewer.start_tick+1)
	bar.step = 1.
	bar.value = sim.viewer.cursor_ms
	throttle_path.clear()
	for x in 256:
		var r_norm := float(x)/255.
		var sample: Dictionary = sim.viewer.sample(sim.viewer.start_tick+sim.viewer.duration_ms*r_norm)
		throttle_path.append(origin+unit*Vector2(44+(w-88)*r_norm,549-39*sample.sticks.w))
	bar.focus_mode = FOCUS_NONE
	var r := rect(44,501,w-88,79)
	bar.position = r.position
	bar.size = r.size
	bar.add_theme_stylebox_override("slider",box(Color("476472"),Color.TRANSPARENT,4.))
	bar.add_theme_stylebox_override("grabber_area",box(GOLD))
	bar.add_theme_stylebox_override("grabber_area_highlight",box(LIME))
	bar.value_changed.connect(func(n):
		sim.playing = false
		sim.seek(n)
		queue_redraw())
	bar.drag_started.connect(func():active_timeline=true;sim.playing=false)
	bar.drag_ended.connect(func(_changed):active_timeline=false)
	add_child(bar)
	var bw := (w-112.)/6.
	button("prev","−1 SEC",34,593,bw,91,func():seek_by(-1000))
	button("play","PLAY",43+bw,593,bw,91,func():sim.toggle_play(),1)
	button("next","+1 SEC",52+bw*2,593,bw,91,func():seek_by(1000))
	button("speed","1×",61+bw*3,593,bw,91,func():sim.rate=(sim.rate+1)%sim.SPEEDS.size())
	if from_pause:
		button("retry","RETRY HERE",70+bw*4,593,bw*2+9,91,retry_here,2).disabled = not sim.can_retry()
	else:
		button("ghost","USE GHOST",70+bw*4,593,bw*2+9,91,func():select_ghost(sim.viewer),2).disabled = sim.viewer.pad_id.is_empty()

func seek_by(ms: int):
	sim.playing = false
	sim.seek(sim.viewer.cursor_ms+ms)

func save_clip():
	var n: int = sim.library.save(sim.viewer)
	if n<1:toast(sim.library.error)
	else:
		widgets.save.disabled = true
		toast("Clip %02d saved to Practice."%n)

func exit_viewer():
	sim.viewer = null
	sim.playing = false
	host.restore_live_view()
	page("pause" if from_pause else "practice")

func retry_here():
	if sim.start_retry():page("retry")
	else:
		if not sim.viewer:page("pause")
		toast(sim.error)

func retry():
	pane(w*.5-419,201,838,318)
	caption(w*.5-405,300,810,53,"Replaying stick inputs",TEXT,HORIZONTAL_ALIGNMENT_CENTER)
	button("cancel","CANCEL AND RESET",w*.5-267,386,534,88,func():sim.cancel_retry("Retry canceled.");page("pause"))

func update_view(delta: float):
	if note_bar and note_bar.visible and Time.get_ticks_msec()>=note_until:
		note_bar.hide()
	if tab=="retry":
		sim.rebuild_slice()
		if not sim.rebuilding:
			page("pause")
			toast(sim.error if not sim.error.is_empty() else "Ready at %.2f s. Resume and rearm at idle."%(sim.rewind_tick*.001))
		queue_redraw()
	elif tab=="viewer" and sim.viewer:
		sim.playback(delta)
		widgets.play.text = "PAUSE" if sim.playing else "PLAY"
		widgets.speed.text = str(sim.SPEEDS[sim.rate])+"×"
		if not active_timeline:bar.set_value_no_signal(sim.viewer.cursor_ms)
		queue_redraw()

func diagram():
	var points := PackedVector2Array()
	var center := Vector2(w*.76,402.)
	for gate in sim.circuit.gates:
		var p: Vector3 = gate.position
		points.append(origin+unit*(center+Vector2(p.x*5.,(p.z-58.)*3.33)))
	points.append(points[0])
	draw_polyline(points,Color("63938d"),unit*5.,true)
	for i in points.size()-1:
		var pos := points[i]
		var toward := pos.lerp(points[i+1],.5)
		var dir := pos.direction_to(points[i+1])
		draw_colored_polygon(PackedVector2Array([toward+dir*unit*13.,toward+dir.orthogonal()*unit*7.,toward-dir.orthogonal()*unit*7.]),LIME)
		draw_circle(pos,unit*25.,GOLD if i==0 else SOFT)
		draw_arc(pos,unit*25.,0,TAU,32,LIME if i!=0 else GOLD,unit*3.,true)
		var p := (pos-origin)/unit
		ink(p.x-21,p.y+10.,42,29,"%02d"%(i+1),INK if i==0 else TEXT,HORIZONTAL_ALIGNMENT_CENTER)

func _draw():
	if tab!="radio":
		draw_rect(Rect2(Vector2.ZERO,size),Color("03121a35") if tab in ["home","view","viewer"] else Color("05111b88"))
	for p in surface:draw_style_box(p[1],p[0])
	for line in captions:ink.callv(line)
	if tab in TABS or tab=="tune":
		for i in 2:
			var x := 28.+i*12
			draw_colored_polygon(PackedVector2Array([origin+unit*Vector2(x,79),origin+unit*Vector2(x+12,36),origin+unit*Vector2(x+20,36),origin+unit*Vector2(x+8,79)]),GOLD)
	match tab:
		"race":diagram()
		"viewer":
			if sim.viewer:
				var track := rect(44,552,w-88,6)
				draw_rect(track,Color("537582"))
				if throttle_path.size()>1:draw_polyline(throttle_path,LIME,maxf(1.,2.3*unit),true)
				var fraction: float = (sim.viewer.cursor_ms-sim.viewer.start_tick)/maxf(1.,sim.viewer.duration_ms)
				track.size.x *= fraction
				draw_rect(track,GOLD)
				draw_line(track.end-Vector2(0,56*unit),track.end+Vector2(0,8*unit),GOLD,unit*4.)
				draw_circle(track.end-Vector2(0,3*unit),unit*11.,GOLD)
				var t := "REPLAY     /     %s    ·    %s"%[sim.Loop.format_time_ms(sim.viewer.cursor_ms),sim.Loop.format_time_ms(sim.viewer.end_tick)]
				ink(240,79,w-795,41,t,GOLD)
				if not sim.frame.is_empty():
					var s: Dictionary = sim.frame
					host.flight_ui.target = self
					host.flight_ui.controls(s.sticks,[origin+unit*Vector2(118,385),origin+unit*Vector2(w-118,385)],72.*unit)
					host.flight_ui.target = null
					ink(65,468,w-130,30,"%.1f V     /     %.0f km/h     /     %.1f m"%[s.volts,s.v.length()*3.6,s.p.y],TEXT,HORIZONTAL_ALIGNMENT_CENTER)
		"retry":
			ink(0,354,w,33,"%d   /   %d ms"%[sim.rewind_frame.get("tick",0),sim.rewind_tick],LIME,HORIZONTAL_ALIGNMENT_CENTER)
