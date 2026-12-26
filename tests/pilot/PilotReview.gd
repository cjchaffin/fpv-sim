extends SceneTree

# Keep the production input handler, part selection, pilot menus and fonts.
# The host never enters the scene tree or starts a game.
class Host extends "res://Main.gd":
	var launched=false
	func navigate(next):
		if page=="rename":workshop.exit_name()
		page=next
		deck.targets.clear()

	func launch():
		launched=true

	func reset_craft():
		pass

	func preview_view():
		pass

class Stand extends SubViewport:
	var yaw=0.
	var pitch=0.
	func refresh(_spec,_accent):
		pass

class View extends "res://Deck.gd":
	var text=[]
	var bounds=[]
	var overflows=[]
	var last_tile=Rect2()
	var notice=Rect2()
	var fps_tile=Rect2()
	var acro_tile=Rect2()
	var stick_tiles=[]
	var draws=0

	func _draw():
		text.clear()
		bounds.clear()
		overflows.clear()
		last_tile=Rect2()
		notice=Rect2()
		fps_tile=Rect2()
		acro_tile=Rect2()
		stick_tiles.clear()
		draws+=1
		super._draw()

	func tile(x,y,wi,he,c=DARK):
		last_tile=Rect2(x,y,wi,he)
		if sim.page in ["flight","demo"] and wi==98 and he==98:stick_tiles.append(last_tile)
		super.tile(x,y,wi,he,c)

	func label(value,x,y,px=21,color=WHITE,font=BODY,align=0,limit=0.):
		var width=super.label(value,x,y,px,color,font,align,limit)
		if limit>0 and width>limit+1:overflows.append("%s (%d > %d)"%[value,width,limit])
		if sim.note!="" and value==sim.note:notice=last_tile
		if str(value).ends_with(" FPS"):fps_tile=last_tile
		if value=="ACRO":acro_tile=last_tile
		text.append(str(value))
		bounds.append(Rect2(x-width*align*.5,y-px*.74,width,px*.90))
		return width

	func has_phrase(fragment):
		for line_text in text:
			if fragment in line_text:return true
		return false

	func has_action(id):
		for target in targets:
			if target[1]==id:return true
		return false

	func rect_for(id):
		for target in targets:
			if target[1]==id:return target[0]
		return Rect2()

	# A part name can also occur in the stepper and detail panel. Check the
	# instance inside the actual hit target, using the production font width.
	func label_in(value,rect):
		for i in text.size():
			if text[i]==value and rect.encloses(bounds[i]):return bounds[i]
		return Rect2()

var sim=Host.new()
var deck=View.new()
var checks=0
var failed=0
var menus=preload("res://MenuCheck.gd").new()
const SIZES=[Vector2(1600,900),Vector2(2100,900),Vector2(1600,1000),Vector2(1600,1200)]

func expect(ok,message):
	checks+=1
	if not ok:
		failed+=1
		printerr("FAIL ",message)

func _initialize():
	test.call_deferred()

func draw_page(page):
	sim.page=page
	var count=deck.draws
	deck.queue_redraw()
	await process_frame
	await process_frame
	expect(deck.draws>count and not deck.text.is_empty(),"Draw "+page)
	var screen=Rect2(Vector2.ZERO,deck.size).grow(1.)
	for line_text in deck.overflows:
		expect(false,"%s overflow %s"%[page,line_text])
	for i in deck.bounds.size():
		var box=deck.bounds[i]
		expect(screen.encloses(box),"%s off-screen %s"%[page,deck.text[i]])
		for j in i:
			# Ignore subpixel rounding of the estimated text edges.
			var overlap=box.intersection(deck.bounds[j]).size
			if minf(overlap.x,overlap.y)>1.:
				expect(false,"%s overlap %s / %s"%[page,deck.text[i],deck.text[j]])

func key(code,shift=false,ctrl=false,echo=false):
	var event=InputEventKey.new()
	event.keycode=code
	event.pressed=true
	event.shift_pressed=shift
	event.ctrl_pressed=ctrl
	event.echo=echo
	sim._input(event)
	return event

func test_keys():
	for page in ["home","bench","compare","map","help","radio","fc","pause","rename","demo"]:
		sim.page=page
		for code in [KEY_BRACKETRIGHT,KEY_BRACKETLEFT,KEY_MINUS,KEY_EQUAL]:
			key(code)
			expect(sim.aircraft.tilt==25 and sim.aircraft.fov==118,"Optics changed on "+page)
	for page in ["flight","options"]:
		sim.page=page
		key(KEY_BRACKETRIGHT)
		key(KEY_MINUS)
		expect(sim.aircraft.tilt==26 and sim.aircraft.fov==116,"Optics shortcuts on "+page)
		key(KEY_BRACKETLEFT)
		key(KEY_EQUAL)
		expect(sim.aircraft.tilt==25 and sim.aircraft.fov==118,"Optics reverse on "+page)
	sim.note=""

func test_controls():
	sim.pilot.input="keys"
	await draw_page("help")
	expect(deck.has_phrase("Press F") and deck.has_phrase("tap Space"),"Keyboard start")
	expect(deck.has_phrase("Raise or lower throttle") and deck.has_phrase("−   ="),"Actual control labels")
	sim.pilot.input="radio"
	sim.rx={"name":"Fixture USB 1","connected":true,"calibrated":false,"calibrating":false,
		"count":1,"hold_time":2,"mapping":"No active calibration","status":"",
		"axes":[0,0,-1,0,0,0,0,0],"mask":15,"deadband":.025,"bound":false,
		"step":0,"held":.5,"prompt":"Center all sticks including throttle. Set arm switch off.",
		"sticks":Vector4.ZERO,"safe":true,"on":false}
	await draw_page("help")
	expect(deck.has_phrase("RADIO UNAVAILABLE") and not deck.has_phrase("Press F"),"Unavailable input")
	await draw_page("radio")
	expect(deck.has_phrase("including throttle") and deck.has_phrase("Calibrate to enable"),"Center first")
	expect(not deck.has_action("dead+") and not deck.has_phrase("Keyboard F"),"No invalid deadband or binding")
	sim.rx.calibrating=true
	await draw_page("radio")
	expect(deck.has_phrase("Reset calibration") and not deck.has_phrase("lower throttle"),"Calibration context")
	sim.rx.calibrating=false
	sim.rx.calibrated=true
	sim.rx.mapping="Thr Z+  Yaw R+  Pitch Y-  Roll X+  Arm key"
	sim.radio_active=true
	await draw_page("radio")
	expect(deck.has_phrase("lower throttle"),"Arming context after calibration")
	expect(deck.has_action("dead+") and deck.has_phrase("Keyboard F"),"Calibrated controls enabled")
	await draw_page("help")
	expect(deck.has_phrase("Press F") and not deck.has_phrase("Space"),"Unbound radio")
	sim.rx.bound=true
	sim.rx.mapping="Thr Z+  Yaw R+  Pitch Y-  Roll X+  Arm U+"
	await draw_page("help")
	expect(deck.has_phrase("Switch OFF or F") and deck.has_phrase("arm switch from OFF to ON"),"Switch binding")
	expect(not deck.has_phrase("Press F") and not deck.has_phrase("Space"),"Keyboard axes hidden")
	sim.radio_active=false
	sim.pilot.input="keys"

func test_camera():
	sim.pilot.latency=false
	await draw_page("options")
	expect(deck.has_phrase("Delay off") and deck.has_phrase("video only"),"Delay disabled")
	sim.action("format")
	await draw_page("options")
	expect(not sim.spec.hd and deck.has_phrase("%d° tilt   /   %d° FOV"%[sim.aircraft.tilt,sim.aircraft.fov]),"Analog optics")
	sim.action("latency")
	await draw_page("options")
	expect(deck.has_phrase("Delay on") and deck.has_phrase("8 ms video"),"Analog delay")
	sim.action("format")
	await draw_page("options")
	expect(sim.spec.hd and deck.has_phrase("25° tilt   /   118° FOV") and deck.has_phrase("28 ms video"),"Restored HD")
	sim.workshop.sim=sim
	sim.workshop.recompute()
	for show_parts in [false,true]:
		sim.workshop.show_parts=show_parts
		await draw_page("compare")
		expect(deck.has_phrase("25° tilt") and deck.has_phrase("Estimates assume"),"Comparison notice and footer")
	sim.note=""

func test_controller():
	sim.fc={"available":true,"active":true,"port":0,"props_out":false,"pid_profile":0,"rate_profile":0,
		"limit":Vector3i(1998,1998,1998),"critical":330,"warn":350,"vbat_pos":2081,"clients":0,
		"type":3,"rc_rate":Vector3i(14,14,12),"srate":Vector3i(70,70,56),"expo":Vector3i(25,25,20)}
	sim.core.fc=sim.fc
	var t=sim.tuning
	t.sim=sim
	t.tab="rates"
	t.snapshot()
	await draw_page("fc")
	expect(deck.has_phrase("Roll + Pitch"),"Coincident axes")
	sim.fc.limit.y=600
	await draw_page("fc")
	expect(not deck.has_phrase("Roll + Pitch"),"Axis limits split traces")
	sim.fc.limit.y=1998
	t.edit[2]=[14,70,25]
	await draw_page("fc")
	expect(deck.has_phrase("Roll + Pitch + Yaw"),"Three coincident axes")
	t.tab="osd"
	for hd in [false,true]:
		sim.spec.hd=hd
		sim.core.voltage=23.71 if hd else 24.86
		t.poll(.1)
		await draw_page("fc")
		expect(deck.has_phrase("23.71 V" if hd else "24.86 V"),"Voltage from latest telemetry")
		t.move_voltage(t.preview_rect.end-Vector2.ONE)
		await draw_page("fc")
		expect(deck.has_phrase("Column 47    /    Row 20" if hd else "Column 24    /    Row 16"),"Last OSD position")

func test_map():
	sim.site={"meta":{"pads":[["apron","Turbine apron",0,.072,66,0],["boilers","Boiler row",-45.9,.072,72,0],
		["silos","Silo approach",26.85,.072,36,17],["inside","Turbine hall",0,.174,21,0],
		["field","Test field",0,.072,154,0],["roof","Roof deck",8.75,16.307,11.5,-75],
		["rail","West siding",-176,.072,81,0],["east","East mill",144,.072,40,0],
		["cooling","Cooling tower",-44,.072,-99,0],["switchyard","Switchyard",-124,.072,101.5,180],
		["dispatch","Dispatch hall",158,.072,178,0]]}}
	sim.map.attach(sim)
	sim.map.view=SubViewport.new()
	sim.map.chart=SubViewport.new()
	for i in sim.site.meta.pads.size():
		sim.pad_index=i
		sim.aircraft.fov=[75,118,150][i%3]
		await draw_page("map")
		expect(deck.has_phrase("SCOUT VIEW  %02d"%(i+1)),"Scout view")
		expect(deck.has_phrase("FPV  25° tilt / %d° FOV"%sim.aircraft.fov),"Actual FPV angles")
		var current=sim.map.marker_pos(sim.site.meta.pads[i])
		var hits=[]
		for entry in deck.targets:
			if entry[0].has_point(current):hits.append(entry[1])
		expect(hits==["pin/"+str(i)],"Selectable pin %d"%i)
		menus.map_rows(self)
	menus.shortcuts(self)
	sim.aircraft.fov=118
	sim.pad_index=0
	sim.map.view.free()
	sim.map.chart.free()
	await draw_page("home")
	expect(deck.has_action("launch") and deck.has_action("map"),"Hangar entry points")
	await draw_page("pause")
	expect(deck.has_action("resume") and deck.has_action("reset"),"Pause actions")

func test():
	var folder=OS.get_environment("KILN_MENU_WORK").replace("\\","/").to_lower()
	var profile=OS.get_user_data_dir().replace("\\","/").to_lower()
	if folder.is_empty() or not profile.begins_with(folder+"/"):
		printerr("Refusing to write outside the isolated menu fixture")
		quit(2)
		return
	sim.pilot=sim.saves.global_settings
	sim.deck=deck
	sim.studio=Stand.new()
	sim.shade=ColorRect.new()
	sim.shade.material=ShaderMaterial.new()
	sim.shade.material.shader=preload("res://Interface.gdshader")
	sim.rebuild()
	deck.sim=sim
	deck.size=Vector2(1600,900)
	root.add_child(deck)
	sim.workshop.attach(sim)
	test_keys()
	menus.audio(self)
	for dimensions in SIZES:
		deck.size=dimensions
		await test_controls()
		await test_camera()
		await test_controller()
		await menus.controller(self)
		await test_map()
		await menus.controller_labels(self)
		await menus.prompts(self)
	await menus.import_report(self)
	print("Pilot pages ",checks)
	await preload("res://WorkshopCheck.gd").new().run(self)
	sim.studio.free()
	sim.shade.free()
	sim.free()
	deck.free()
	if failed==0:print("PILOT_CHECK PASS ",checks)
	else:printerr(failed," failures in ",checks," checks")
	quit(1 if failed else 0)
