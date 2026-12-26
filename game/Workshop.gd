extends RefCounted

const Parts=preload("res://catalog/Catalog.gd")
const Match=preload("res://aircraft/Match.gd")
var sim
var name_box
var compare_index=-1
var show_parts=false
var other={}
var other_spec={}
var measured=[]
var selected_specs=[]
var active_id=""
var orbiting=false
var copy_after=0

func can_copy():
	return sim.saves.allow_write and sim.saves.airframes.size()<32 and Time.get_ticks_msec()>=copy_after

func begin_orbit(pos):
	orbiting=sim.deck.studio_rect.has_point(pos)
	for area in sim.deck.targets:
		if area[0].has_point(pos):
			orbiting=false
			break

func orbit(delta):
	sim.studio.yaw+=delta.x
	sim.studio.pitch=clampf(sim.studio.pitch+delta.y,-.65,.9)

# The name field and import dialog keep their own editing shortcuts.
func handle_key(event):
	var code=event.keycode
	if event.alt_pressed or event.meta_pressed:return false
	if sim.page=="compare":
		if event.ctrl_pressed:return false
		match code:
			KEY_TAB:show_parts=not show_parts
			KEY_LEFT,KEY_RIGHT:cycle(1 if code==KEY_RIGHT else -1)
			_:return false
		return true
	if sim.page!="bench":return false
	if event.ctrl_pressed:
		if code!=KEY_D or event.shift_pressed:return false
		sim.action("copy")
		return true
	if event.shift_pressed:
		match code:
			KEY_LEFT,KEY_RIGHT:orbit(Vector2(.16 if code==KEY_RIGHT else -.16,0.))
			KEY_UP,KEY_DOWN:orbit(Vector2(0.,.12 if code==KEY_DOWN else -.12))
			_:return false
		return true
	match code:
		KEY_UP,KEY_DOWN:sim.slot=posmod(sim.slot+(1 if code==KEY_DOWN else -1),Parts.slots().size())
		KEY_LEFT,KEY_RIGHT:sim.cycle_part(1 if code==KEY_RIGHT else -1)
		KEY_PAGEUP,KEY_PAGEDOWN:
			if sim.saves.airframes.size()>1:sim.action("bike+" if code==KEY_PAGEDOWN else "bike-")
		KEY_ENTER,KEY_KP_ENTER:
			if sim.spec.compatible:sim.action("launch")
		KEY_F2:sim.action("rename")
		KEY_P:sim.action("browse")
		KEY_C:sim.action("compare")
		KEY_M:sim.action("match")
		KEY_A:sim.action("accent")
		_:return false
	return true

func attach(host):
	sim=host
	name_box=LineEdit.new()
	name_box.visible=false
	name_box.max_length=23
	name_box.alignment=HORIZONTAL_ALIGNMENT_CENTER
	name_box.context_menu_enabled=true
	name_box.placeholder_text="Aircraft name"
	name_box.add_theme_font_override("font",sim.deck.BOLD)
	name_box.add_theme_font_size_override("font_size",32)
	name_box.add_theme_color_override("font_color",sim.deck.WHITE)
	name_box.add_theme_color_override("caret_color",sim.deck.LIME)
	name_box.add_theme_color_override("selection_color",Color("985733"))
	var box=StyleBoxFlat.new()
	box.bg_color=Color("30251f")
	box.border_color=sim.deck.LIME
	box.border_width_bottom=2
	box.content_margin_bottom=14
	box.content_margin_top=14
	name_box.add_theme_stylebox_override("normal",box)
	name_box.add_theme_stylebox_override("focus",StyleBoxEmpty.new())
	name_box.text_submitted.connect(submit)
	sim.deck.add_child(name_box)
	sim.deck.resized.connect(layout)

func layout():
	name_box.position=sim.deck.size*.5-Vector2(315,52)
	name_box.size=Vector2(630,77)

func rename():
	sim.navigate("rename")
	layout()
	name_box.text=sim.aircraft.name
	name_box.show()
	name_box.grab_focus()
	name_box.select_all()

func submit(_value=""):
	if sim.page!="rename" or not name_box.visible:return
	var n=sim.saves.display_name(name_box.text)
	if name_box.text.strip_edges().is_empty():
		sim.notify("Enter a name for this aircraft.")
		return
	sim.aircraft.name=n
	sim.navigate("bench")
	if not sim.saves.store():sim.notify(sim.saves.warning)

func exit_name():
	if name_box.has_focus():name_box.release_focus()
	name_box.hide()

func compare():
	var idx=sim.saves.index
	compare_index=idx-1 if idx>0 else (1 if sim.saves.airframes.size()>1 else -1)
	show_parts=false
	recompute()
	sim.navigate("compare")

func cycle(dir):
	var total=sim.saves.airframes.size()
	compare_index=posmod(compare_index+1+dir,total+1)-1
	if compare_index==sim.saves.index:compare_index=posmod(compare_index+1+dir,total+1)-1
	recompute()

func recompute():
	other=sim.saves.airframes[compare_index] if compare_index>=0 else sim.saves._stock()
	if compare_index<0:other.name="Factory K5"
	other_spec=Match.spec(other)
	measured=[metrics(sim.spec),metrics(other_spec)]
	selected_specs=[]
	for slot in Parts.slots():
		selected_specs.append([Parts.label(slot),Parts.part(slot,sim.aircraft.parts[slot]).label,Parts.part(slot,other.parts[slot]).label])

func metrics(spec):
	# Independent analytical hover demands. This object is never connected
	# to a receiver, firmware or world and cannot change the live tune.
	var estimator=KilnCore.new()
	estimator.configure(spec)
	estimator.reset(Vector3.ZERO,0.)
	var motor=estimator.telemetry().hover
	return [
		["All-up weight",spec.grams,"g",0],
		["Motor demand at hover",100.*motor,"%",2],
		["Nominal energy",spec.cells*3.7*spec.capacity_mah*.001,"Wh",2],
		["Starting charge",100.*spec.get("soc",1.),"%",0],
		["Pack resistance",spec.resistance_ohm*1000.,"mΩ",1],
		["CG behind motor center",spec.cg.z*1000.,"mm",2],
		["CG above prop plane",spec.cg.y*1000.,"mm",2],
		["Roll inertia",spec.inertia.z*1000.,"g·m²",3],
		["Pitch inertia",spec.inertia.x*1000.,"g·m²",3],
		["Yaw inertia",spec.inertia.y*1000.,"g·m²",3],
		["Frontal drag area",spec.drag_area.z*10000.,"cm²",1],
		["Avionics power",spec.avionics_watts,"W",2],
		["Video delay option",spec.video_latency_ms,"ms",1],
		["Input delay option",spec.radio_latency_ms,"ms",1]
	]

func rename_view(d):
	var x=d.w*.5-315
	var y=d.h*.5
	d.marker(x,y-170,"WORKBENCH    /    "+sim.aircraft.id.to_upper().left(24))
	d.label("Name your build",x,y-93,65,d.WHITE,d.TITLE)
	d.label("Saved locally with this aircraft. Up to 23 characters.",x,y+70,19,d.MUTED)
	d.button(x,y+127,264,55,"back","Cancel   /   Esc")
	d.button(x+278,y+127,352,55,"save-name","Save name   /   Enter",true)

func comparison(d):
	var width=d.w-132
	var x=66.
	var col1=x+width*.292
	var col2=x+width*.583
	var colwidth=width*.266
	d.marker(x,130,"WORKBENCH    /    SIDE BY SIDE")
	d.label("Compare builds",x-1,195,65,d.WHITE,d.TITLE)
	d.button(d.w-490,137,201,51,"summary","Estimates",not show_parts)
	d.button(d.w-277,137,211,51,"details","Parts",show_parts)
	d.label("CURRENT",col1,224,14,d.LIME,d.MONO,1)
	d.label("REFERENCE",col2,224,14,d.MUTED,d.MONO,1)
	d.label(sim.aircraft.name,col1,269,29,d.LIME,d.TITLE,1,colwidth)
	d.stepper(col2-colwidth*.5,260,colwidth,"reference",other.name)
	d.label("CURRENT − REFERENCE" if not show_parts else "FIT",d.w-72,269,16,d.MUTED,d.MONO,2)
	var count=selected_specs.size() if show_parts else measured[0].size()
	var inc=minf(42.,(d.h-411)/count)
	for i in count:
		var y=294+i*inc
		var base=y+inc*.5+6
		d.line(x,y,d.w-66,y)
		if show_parts:
			var row=selected_specs[i]
			var diff=row[1]!=row[2]
			if diff:d.tile(x,y,width,inc,Color("d4fc540a"))
			d.label(row[0],x+6,base,18,d.MUTED)
			d.label(row[1],col1,base,19,d.WHITE,d.BOLD,1,colwidth)
			d.label(row[2],col2,base,19,d.WHITE,d.BOLD,1,colwidth)
			d.label("Changed" if diff else "Same",d.w-73,base,17,d.LIME if diff else d.MUTED,d.MONO,2)
		else:
			var m=measured[0][i]
			var v=measured[1][i][1]
			var fmt="%."+str(m[3])+"f"
			var delta=m[1]-v
			var changed=absf(delta)>=pow(.1,m[3])*.5
			d.label(m[0],x+6,base,19,d.MUTED,d.BODY,0,width*.206)
			d.label(fmt%m[1]+" "+m[2],col1,base,19,d.WHITE,d.MONO,1,colwidth)
			d.label(fmt%v+" "+m[2],col2,base,19,d.WHITE,d.MONO,1,colwidth)
			d.label((("+" if delta>0 else "")+fmt%delta+" "+m[2]) if changed else "—",d.w-73,base,19,d.LIME if changed else d.MUTED,d.MONO,2)
	d.label("Hover estimates use each pack’s starting charge and still air. Mixing and motor limits can change the actual command.",x,d.h-59,19,d.MUTED,d.BODY,0,width-262)
	d.button(d.w-309,d.h-99,243,55,"back","Workbench",true)
	d.label("←  →   Reference build      /      Tab   Switch view",x,d.h-18,15,d.MUTED,d.MONO)
