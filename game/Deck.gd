extends Control
# The deck is drawn in logical pixels, leaving the flight render at native resolution.
const HEAD=preload("res://fonts/BarlowCondensed-ExtraBoldItalic.ttf")
const TITLE=preload("res://fonts/BarlowCondensed-Bold.ttf")
const BODY=preload("res://fonts/Barlow-Medium.ttf")
const BOLD=preload("res://fonts/Barlow-SemiBold.ttf")
const MONO=preload("res://fonts/IBMPlexMono-Medium.ttf")
const Parts=preload("res://catalog/Catalog.gd")
const WHITE=Color("f5f6f2")
const MUTED=Color("b8c4c3")
const LIME=Color("d4fc54")
const INK=Color("121917")
const DARK=Color("101719dc")
const LINE=Color("dae4dc35")
const AMBER=Color("ffb567")
var sim
var pointer=Vector2(-1,-1)
var targets=[]
var w:float
var h:float
var studio_rect:Rect2

func label(value,x,y,px=21,color=WHITE,font=BODY,align=0,limit=0.):
	var s=str(value)
	var scale=px
	if limit>0:
		while scale>13 and font.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,scale).x>limit:scale-=1
	var width=font.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,scale).x
	var start=x-width*align*.5
	draw_string(font,Vector2(round(start),round(y)),s,HORIZONTAL_ALIGNMENT_LEFT,-1,scale,color)
	return width

func line(x,y,ex,ey,c=LINE,width=1.):
	draw_line(Vector2(x,y),Vector2(ex,ey),c,width,true)

func tile(x,y,wi,he,c=DARK):
	draw_rect(Rect2(x,y,wi,he),c)

func hit(x,y,wi,he,id):
	var rect=Rect2(x,y,wi,he)
	targets.append([rect,id])
	return rect.has_point(pointer)

func activate(p):
	for i in range(targets.size()-1,-1,-1):
		if targets[i][0].has_point(p):
			sim.action(targets[i][1])
			return

func chevron(x,y,dir,c,span=7.):
	var pts=PackedVector2Array([Vector2(x-dir*span*.45,y-span),Vector2(x+dir*span*.55,y),Vector2(x-dir*span*.45,y+span)])
	draw_polyline(pts,c,2.4,true)

func arrow(x,y,c=INK):
	line(x-16,y,x+10,y,c,2.8)
	chevron(x+4,y,1,c,10.)

func button(x,y,wi,he,id,text,em=false,disabled=false):
	var hover=false
	if not disabled:hover=hit(x,y,wi,he,id)
	var bg=(WHITE if hover else LIME) if em else (Color("43504df5") if hover else Color("2a3637e3"))
	var fg=INK if em else WHITE
	if disabled:
		bg=Color("303b3a9a")
		fg=Color("82908e")
	tile(x,y,wi,he,bg)
	label(text,x+wi*.5,y+he*.5+7,21,fg,BOLD,1,wi-20)

func marker(x,y,text,color=LIME):
	tile(x,y-10,6,6,color)
	label(text,x+17,y,15,color,MONO)

func stepper(x,y,wi,id,value):
	for d in [-1,1]:
		var cx=x+21 if d<0 else x+wi-21
		var over=hit(cx-21,y-21,42,42,id+("-" if d<0 else "+"))
		tile(cx-20,y-20,40,40,LIME if over else Color("ffffff10"))
		chevron(cx,y,d,INK if over else WHITE,6.5)
	label(value,x+wi*.5,y+7,21,WHITE,BOLD,1,wi-95)

func logo(x,y):
	for j in 3:
		var u=x+13*j
		draw_colored_polygon(PackedVector2Array([Vector2(u,y+30),Vector2(u+10,y+30),Vector2(u+24,y),Vector2(u+14,y)]),LIME)
	label("KILN",x+58,y+30,43,WHITE,HEAD)
	label("FPV",x+137,y+29,18,LIME,MONO)

func nav(id,text,x,wi):
	var on=sim.page==id or (id=="bench" and sim.page in ["rename","compare"])
	var hot=hit(x,23,wi,56,id)
	if on or hot:tile(x+12,82,wi-24,3,LIME)
	label(text,x+wi*.5,60,21,LIME if on or hot else WHITE,BOLD,1)

func header():
	logo(64,34)
	if hit(57,21,203,60,"home"):line(63,75,244,75,LIME,2)
	nav("home","Free flight",w*.5-399,130)
	nav("bench","Workbench",w*.5-257,146)
	nav("radio","Radio",w*.5-99,90)
	nav("fc","Controller",w*.5+3,134)
	nav("options","Settings",w*.5+149,111)
	nav("help","Controls",w*.5+272,114)
	if sim.page=="home":
		var hot=hit(w-146,31,92,40,"quit")
		label("Quit",w-62,59,20,LIME if hot else WHITE,BOLD,2)
		var c=LIME if hot else WHITE
		draw_arc(Vector2(w-123,51),9,-1.02,4.16,30,c,1.9,true)
		line(w-123,39,w-123,50,c,2)
	else:
		var hot=hit(w-188,31,126,40,"back")
		label("Back  /  Esc",w-62,58,18,LIME if hot else MUTED,BOLD,2)
	line(64,86,w-64,86)

func title(kicker,heading):
	marker(66,135,kicker)
	label(heading,63,209,76,WHITE,TITLE)

func metric(x,y,title_,value,subtitle="",max_width=290):
	label(title_,x,y,15,MUTED,MONO)
	label(value,x,y+37,32,WHITE,TITLE,0,max_width)
	if subtitle!="":label(subtitle,x,y+64,18,MUTED,BODY,0,max_width)

func preview(x,y,width):
	studio_rect=Rect2(x,y,width,width*880./1360.)
	draw_texture_rect(sim.studio.get_texture(),studio_rect,false)

func home():
	var a=sim.aircraft
	var spec=sim.spec
	var g=sim.pilot
	var pad=sim.site.meta.pads[sim.pad_index]
	var cx=w*.695
	var size_x=minf(w*.55,938)
	preview(cx-size_x*.5,h*.443-size_x*.3235,size_x)
	var y=h*.50-224
	marker(69,y,"FREE FLIGHT     /     INDUSTRIAL     /     500 M × 500 M")
	label("NORTHBANK",58,y+121,132,WHITE,HEAD)
	label("WORKS",58,y+223,132,WHITE,HEAD)
	var row=y+270
	label("LAUNCH POINT",70,row,15,MUTED,MONO)
	tile(67,row+17,431,54,Color("0b1315bc"))
	stepper(74,row+44,417,"pad",pad[1])
	var hot=hit(67,row+88,431,73,"launch")
	tile(67,row+88,431,73,WHITE if hot else LIME)
	label("FLY ACRO",91,row+137,39,INK,TITLE)
	draw_rect(Rect2(343,row+110,71,30),Color("1c311c99"),false,1.25)
	label("ENTER",379,row+131,16,INK,MONO,1)
	arrow(463,row+125)
	var flybot=h-158
	var mx=68.
	line(64,flybot,w-64,flybot)
	for i in 4:
		var xx=mx+(w-128)*[0.,.286,.543,.806][i]
		var jump=["bench","bench","radio","fc"][i]
		var width=(w-128)*[.27,.235,.242,.194][i]
		var hover=hit(xx,flybot+3,width,107,jump)
		if hover:tile(xx,flybot,107,2,LIME)
		if i>0:line(xx-26,flybot+25,xx-26,flybot+90)
		match i:
			0:metric(xx,flybot+34,"AIRCRAFT",a.name,"%d g    /    %.1f″ props    /    %d KV"%[roundi(spec.grams),spec.prop_inches,spec.kv],width-14)
			1:metric(xx,flybot+34,"FLIGHT PACK","%dS   %d mAh"%[spec.cells,spec.capacity_mah],"%s    /    %d° camera"%["HD" if spec.hd else "Analog",a.tilt],width-14)
			2:metric(xx,flybot+34,"INPUT",("USB radio" if sim.radio_active else "Radio offline") if g.input=="radio" else "Keyboard","Open radio setup" if not sim.radio_active else str(sim.rx.name),width-14)
			3:metric(xx,flybot+34,"FLIGHT CONTROLLER","Betaflight" if sim.fc.active else "Acro","2025.12  /  SimITL" if sim.fc.active else "Independent rates",width-14)
	label("KILN   /   "+sim.BUILD+"     •     DEVELOPMENT BUILD",67,h-24,14,Color("96a5a5"),MONO)
	label("←  →    Change launch point",w-66,h-24,15,MUTED,MONO,2)

func bench():
	var a=sim.aircraft
	var s=sim.spec
	var which=Parts.slots()[sim.slot]
	var item=Parts.part(which,a.parts[which])
	var width=minf(627,w*.403)
	label("AIRCRAFT   %02d / %02d    •    AUTO-SAVE"%[sim.saves.index+1,sim.saves.airframes.size()],67,125,15,LIME,MONO)
	stepper(65,165,width*.56,"bike",a.name)
	button(65+width*.58,143,width*.19,44,"rename","Rename")
	button(65+width*.78,143,width*.22,44,"copy","Duplicate",false,sim.saves.airframes.size()>=32)
	var row=199.
	var spacing=minf(35.2,(h-317)/Parts.slots().size())
	for i in Parts.slots().size():
		var key=Parts.slots()[i]
		var part=Parts.part(key,a.parts[key])
		var yy=row+i*spacing
		var hot=hit(65,yy,width,spacing,"slot"+str(i))
		if i==sim.slot:tile(65,yy,width,spacing,LIME)
		elif hot:tile(65,yy,width,spacing,Color("ffffff16"))
		else:line(65,yy+spacing,65+width,yy+spacing)
		label(Parts.label(key),76,yy+spacing*.5+6,18,INK if i==sim.slot else MUTED,BODY,0,165)
		label(part.label,260,yy+spacing*.5+6,19,INK if i==sim.slot else WHITE,BOLD,0,width-229)
		chevron(65+width-15,yy+spacing*.5,1,INK if i==sim.slot else MUTED,5.)
		if i==sim.slot:hit(65+width-43,yy,43,spacing,"part+")
	stepper(65,h-66,width,"part",item.label)
	var x=width+132
	var ww=w-x-65
	marker(x,127,"FIVE-INCH FREESTYLE    /    "+("HD" if s.hd else "ANALOG"))
	label("%d g"%roundi(s.grams),x,194,69,WHITE,HEAD)
	label("ALL-UP WEIGHT",x+186,185,15,MUTED,MONO)
	button(w-242,128,176,44,"accent","Accent color")
	button(w-406,128,153,44,"compare","Compare")
	var size_x=min(ww*.98,794)
	preview(x+(ww-size_x)*.5,389-size_x*.3235,size_x)
	var y=h-229
	label("Drag to orbit",w-67,y-8,17,MUTED,BODY,2)
	line(x,y, x+ww,y)
	label(Parts.label(which).to_upper()+"    /    "+item.source.to_upper(),x,y+33,15,LIME,MONO)
	label(item.label,x,y+72,34,WHITE,TITLE,0,ww-159)
	label("%s g"%str(snappedf(item.grams*item.quantity,.1)),w-67,y+72,25,WHITE,MONO,2)
	label(item.details,x,y+102,19,MUTED,BODY,0,ww)
	label(("Estimated build   /   %.0f mm   /   %d mAh"%[s.wheelbase_m*1000,s.capacity_mah]) if s.warnings.is_empty() else s.warnings[0],x,y+169,19,MUTED if s.warnings.is_empty() else AMBER,BODY,0,ww-230)
	button(w-262,y+135,195,56,"launch","Fly build",true,not s.compatible)

func radio():
	title("INPUT   /   USB JOYSTICK","RADIO SETUP")
	var r=sim.rx
	var x=65.
	var right=w*.536
	var span=right-131
	button(x,250,span*.45,51,"keys","Use keyboard",sim.pilot.input=="keys")
	button(x+span*.47,250,span*.53,51,"use","Use radio",sim.radio_active,not r.calibrated)
	metric(x,353,"USB DEVICE",r.name if r.connected else "No radio detected","Tango 2   /   Select USB joystick mode on the radio",span)
	button(x,445,200,45,"scan","Rescan")
	button(x+212,445,200,45,"cycle","Next device",false,r.count<2)
	if r.calibrating:
		marker(x,548,"CALIBRATION    /    %d OF 9"%(r.step+1))
		label("HOLD   %.1f s"%maxf(.1,ceilf((r.hold_time-r.held)*10.)*.1),x+span,548,17,LIME,MONO,2)
		label(r.prompt,x,598,29,WHITE,BOLD,0,span)
		var hint="Hold still until the bar fills."
		if r.step>=3:hint="Keep throttle low. Hold still until the bar fills."
		label(r.status if r.status!="" else hint,x,634,20,MUTED,BODY,0,span)
		tile(x,653,span,8,LINE)
		tile(x,653,span*r.held/r.hold_time,8,LIME)
		button(x,686,span*.62,58,"calibrate","Reset calibration")
		button(x+span*.64,686,span*.36,58,"cancel","Cancel")
		label("Enter   /   Capture manually",x,787,17,MUTED,MONO,0,span)
	else:
		marker(x,548,"CALIBRATION    /    "+("SAVED" if r.calibrated else "SETUP"))
		var prompt="Check the live channels." if r.calibrated else "Hold center, then each end stop for %d seconds."%r.hold_time
		var hint="Sticks are captured automatically. Leave the arm switch off."
		if r.calibrated:hint="Lower throttle and center the other sticks before arming."
		label(prompt if r.connected else "Connect a USB transmitter and rescan.",x,598,29,WHITE,BOLD,0,span)
		label((r.status if r.status!="" else hint) if r.connected else "You can fly now with the keyboard.",x,639,20,MUTED,BODY,0,span)
		button(x,686,span*.62,58,"calibrate","Recalibrate" if r.calibrated else "Start calibration",true,not r.connected)
		label(r.mapping,x,787,17,MUTED,MONO,0,span)
	line(right-37,183,right-37,h-66)
	var len_x=w-right-65
	label("LIVE AXES",right,205,17,WHITE,MONO)
	for i in 8:
		var y=248+i*35
		var enabled=r.connected and (int(r.mask)&(1<<i))!=0
		var amount=r.axes[i] if enabled else 0.
		label(["X","Y","Z","R","U","V","S1","S2"][i],right,y+7,17,MUTED,MONO)
		var wi=len_x-125
		tile(right+50,y-3,wi,6,Color("ffffff21"))
		var center=right+50+wi*.5
		if enabled:tile(min(center,center+amount*wi*.5),y-4,abs(amount)*wi*.5,8,LIME)
		line(center,y-9,center,y+9,MUTED)
		label("%+.2f"%amount if enabled else "—",right+len_x,y+6,16,MUTED,MONO,2)
	if r.calibrated:
		var v=r.sticks
		label("ROLL %+.2f    PITCH %+.2f    YAW %+.2f    THR %d%%"%[v.x,v.y,v.z,roundi(100*v.w)],right,529,16,LIME,MONO,0,len_x)
	label("Deadband",right,569,22)
	stepper(right+len_x-287,554,287,"dead","%.1f %%"%(r.deadband*100))
	label("Arm switch",right,627,22)
	label(("ON" if r.on else ("OFF" if r.safe else "MID")) if r.bound else "Keyboard F",right+len_x,627,21,LIME,BOLD,2)
	label("Record off, then hold the switch on and bind.",right,669,19,MUTED,BODY,0,len_x)
	for i in 3:button(right+i*len_x/3,697,len_x/3-9,48,["off","bind","unbind"][i],["Record off","Bind on","Clear"][i],false,not r.calibrated)
	label("Centered sticks and low throttle are required before arming.",right,789,18,MUTED,BODY,0,len_x)

func options():
	title("PILOT VIEW    /    DISPLAY","SETTINGS")
	var g=sim.pilot
	var a=sim.aircraft
	var rows=[["Camera tilt","tilt","%d°"%a.tilt],["Horizontal FOV","fov","%d°"%a.fov],["Motor volume","volume","%d %%"%g.volume],["Wind","wind",["Still","2 m/s","5 m/s","9 m/s"][g.wind]],["Graphics","quality",["Low","High","Ultra"][g.quality]],["Frame limit","cap",str(g.limit) if g.limit else "Unlimited"]]
	var left=65.
	var right=w*.537
	var wide=right-152
	for i in rows.size():
		var row=rows[i]
		var y=288+79*i
		line(left,y+37,left+wide,y+37)
		label(row[0],left,y+8,23)
		stepper(left+wide-303,y,303,row[1],row[2])
	for i in 8:
		var key=["format","lens","video_fx","latency","osd","sticks","fps","fullscreen"][i]
		var y=278+59*i
		label(["Video system","Lens distortion","Signal effects","Simulated delay","On-screen display","Live sticks","Frame counter","Fullscreen"][i],right,y+8,22)
		if i==0:
			button(w-294,y-22,229,44,key,"HD   /   16∶9" if sim.spec.hd else "Analog   /   4∶3")
		else:button(w-227,y-22,162,44,key,"On" if g[key] else "Off",g[key])
		line(right,y+30,w-65,y+30)
	label("CAMERA   /   "+("HD" if sim.spec.hd else "ANALOG"),left,758,15,LIME,MONO)
	label("Changing video system matches the camera, VTX and goggles.",left,793,20,MUTED,BODY,0,wide)
	label("Optional delay   /   %d ms video   +   %d ms input   /   Estimated"%[sim.spec.video_latency_ms,sim.spec.radio_latency_ms],left,829,19,MUTED,BODY,0,wide)
	button(w-297,h-113,232,53,"back","Done",true)

func controller():
	preload("res://TuningView.gd").draw(self)

func help():
	title("ACRO    /    PILOT REFERENCE","FLIGHT CONTROLS")
	var rows=[["Arm or disarm","F  /  switch"],["Pitch forward or back","W  /  S"],["Roll left or right","A  /  D"],["Yaw left or right","Q  /  E"],["Climb or descend","Space  /  Ctrl"],["Throttle cut","X"],["Fine keyboard control","Shift"],["Instant reset","R"],["Pause or resume","Esc"],["Camera tilt","[    ]"],["Horizontal FOV","−   +"],["Live sticks","I"],["OSD","H"],["Fullscreen","F11"]]
	for i in rows.size():
		var x=66 if i<7 else w*.54
		var y=278+(i%7)*63
		var end=w*.46 if i<7 else w-66
		label(rows[i][0],x,y,22,WHITE)
		label(rows[i][1],end,y,21,LIME,MONO,2)
		line(x,y+23,end,y+23)
	label("Start with low throttle and centered sticks. Press F to arm, then tap Space to rise.",67,h-106,23,WHITE,BOLD)
	label("Keyboard throttle returns near hover after lift-off. A radio gives you direct throttle. Acro does not self-level.",67,h-66,20,MUTED)
	button(w-276,h-113,211,53,"back","Done",true)

func pause():
	var x=w*.5-214
	marker(x,h*.5-186,"FREE FLIGHT     /     "+sim.site.meta.pads[sim.pad_index][1].to_upper())
	label("PAUSED",x-4,h*.5-91,98,WHITE,HEAD)
	for i in 4:button(x,h*.5-48+69*i,428,56,["resume","reset","radio","home"][i],["Resume    /    Esc","Reset    /    R","Radio setup","Return to hangar"][i],i==0)
	label("Opening setup resets the flight.",w*.5,h*.5+257,18,MUTED,BODY,1)

func flight():
	var s=sim.state
	var g=sim.pilot
	var live=sim.sampled
	if g.fps:
		tile(w-168,24,142,32,Color("070b0cd1"))
		label("%d FPS"%Engine.get_frames_per_second(),w-40,47,17,LIME,MONO,2)
	if g.osd and not sim.fc.active:
		tile(43,35,155,44,Color("0a111397"))
		label("%.2f V"%s.volts,58,65,24,WHITE if s.volts>21. else AMBER,MONO)
		label("ACRO",w-47,65,24,WHITE,MONO,2)
	if g.sticks:
		var v=live.sticks
		for i in 2:
			var x=99 if i==0 else w-99
			var y=h-205
			var p=Vector2(x,y)
			tile(x-49,y-49,98,98,Color("1015155f"))
			draw_rect(Rect2(x-49,y-49,98,98),Color("e0efed99"),false,1.5,true)
			line(x-49,y,x+49,y,Color("d9f4ef99"))
			line(x,y-49,x,y+49,Color("d9f4ef99"))
			var d=Vector2(v.z,1-2*v.w) if i==0 else Vector2(v.x,-v.y)
			draw_circle(p+d*45,7,Color("111612"))
			draw_circle(p+d*45,5,LIME)
	if not s.armed or sim.pending_hold:
		var x=w*.5-345
		var y=h-148
		tile(x,y,690,94,Color("0a1113e8"))
		tile(x,y,4,94,LIME)
		var heading=live.status
		if live.ready:heading="Switch arm ON" if live.bound else "Press F to arm"
		if sim.pending_hold:heading="Resume   /   "+heading
		elif live.armed and not s.armed:heading="Arming   /   "+s.status
		label(heading,w*.5,y+38,29,LIME,BOLD,1,660)
		var sub="Radio   •   Direct throttle     /     R reset     /     Esc pause" if sim.radio_active else "Space lift   •   W S pitch   •   A D roll   •   Q E yaw   •   Esc pause"
		label(sub,w*.5,y+72,19,WHITE,BODY,1)
	elif not sim.radio_active and not sim.lifting:
		tile(w*.5-183,h-112,366,50,DARK)
		label("Tap Space to lift off",w*.5,h-79,23,LIME,BOLD,1)
	if s.impact>2.4:
		draw_rect(Rect2(0,0,w,h),Color(1.,.4,.13,clampf(s.impact*.02,.12,.55)),false,10.)

func _draw():
	if not sim or sim.page=="boot":return
	w=size.x
	h=size.y
	targets.clear()
	if sim.page not in ["flight","pause","rename"]:header()
	match sim.page:
		"home":home()
		"flight":flight()
		"bench":bench()
		"rename":sim.workshop.rename_view(self)
		"compare":sim.workshop.comparison(self)
		"radio":radio()
		"pause":pause()
		"options":options()
		"help":help()
		"fc":controller()
	if sim.note!="":
		var y=32 if sim.page=="flight" else h-94
		tile(w*.5-345,y,690,49,Color("111a1cf5"))
		label(sim.note,w*.5,y+31,19,LIME,BOLD,1,664)
	var over=false
	for target in targets:
		if target[0].has_point(pointer):over=true
	mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND if over else Control.CURSOR_ARROW
