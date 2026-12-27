extends Node3D

const Boundary = preload("res://Boundary.gd")
const CAMERA_LIFT := .095
const LENS_RADIUS := .045
const TILT := Quaternion(Vector3.RIGHT,deg_to_rad(12.))
var site = preload("res://northbank.gd").new()
var pads = preload("res://pads.gd").new()
var quality = preload("res://quality.gd").new()
var warning := ""
var impact_until := 0
var impact_speed := 0.
var sticks = preload("res://sticks.gd").new()
var camera := Camera3D.new()
var hud := Control.new()
var rx = preload("res://transmitter.gd").new()
var menu = preload("res://radio_menu.gd").new()
var use_radio := false
var radio_clock := -1
var pilot
var status := "Starting"
var credit := 0
var last := 0
var flights := 0
var demo := false
var elapsed := 0
var peak := 0.0
var worst := 0
var captured := false
var initialized := false
var pose := Vector3.ZERO

func _ready():
	add_child(camera)
	camera.fov = 92
	camera.keep_aspect = Camera3D.KEEP_HEIGHT
	camera.far = 2000.
	add_child(site)
	add_child(hud)
	hud.draw.connect(draw_hud)
	get_viewport().size_changed.connect(layout)
	layout()
	var config := ConfigFile.new()
	if config.load("user://practice.cfg") == OK:
		flights = config.get_value("practice","starts",0)
	flights += 1
	config.set_value("practice","starts",flights)
	if config.save("user://practice.cfg") != OK:
		status = "Save failed"
		return
	var file := FileAccess.open("user://pilot.gdextension",FileAccess.WRITE)
	if not file:
		status = "Cannot initialize the controller"
		return
	file.store_string('[configuration]\nentry_symbol="kiln_init"\ncompatibility_minimum="4.8"\n[libraries]\nios.arm64="res://Pilot.dylib"\nwindows.x86_64="res://Pilot.dll"\n')
	file.close()
	if GDExtensionManager.load_extension("user://pilot.gdextension") != OK:
		status = "Native controller unavailable"
		return
	pilot = ClassDB.instantiate("KilnPilot")
	if not pilot or not site.build(pilot):
		status = "Northbank unavailable   /   "+site.error
		pilot = null
		return
	rx.setup()
	hud.add_child(menu)
	menu.setup(self)
	menu.arrange(sticks.bounds)
	hud.add_child(pads)
	pads.setup(self)
	menu.visibility_changed.connect(func(): pads.visible = menu.visible)
	menu.hide()
	restart()
	if not initialized:
		return
	demo = OS.get_environment("KILN_DEMO") == "1"
	if demo:
		sticks.paused = false
	record("start")
	if initialized and OS.get_environment("KILN_CHECK") == "1":
		if preload("res://check.gd").new().run(self):
			record("gestures")
			if preload("res://radio_check.gd").new().run(self):
				record("radio")
	elif not demo:
		open_radio()

func open_radio():
	use_radio = true
	sticks.paused = true
	restart()
	menu.show()

func begin_radio():
	use_radio = true
	menu.hide()
	sticks.paused = false
	restart()

func _exit_tree():
	if rx.gate != null:
		rx.disconnect_radio()
	pilot = null

func change_pad(step: int):
	if not initialized or not menu.visible or sticks.armed or not sticks.paused:
		return
	var index: int = wrapi(site.pad_index+step,0,site.meta.pads.size())
	if site.select(pilot,index):
		restart()
		pads.refresh()

func layout():
	var rect := get_viewport().get_visible_rect()
	hud.size = rect.size
	quality.configure(get_viewport(),rect.size)
	# Enclose all four near-plane corners in the clearance sphere, including
	# the long edge in landscape. Keep the flown K5 field of view and tilt.
	var aspect := rect.size.x / maxf(rect.size.y,1.)
	var half_height := tan(deg_to_rad(camera.fov*.5))
	camera.near = minf(.025,(LENS_RADIUS-.001)/sqrt(1.+half_height*half_height*(1.+aspect*aspect)))
	var safe := Rect2(DisplayServer.get_display_safe_area())
	var screen := Vector2(DisplayServer.screen_get_size())
	if safe.has_area() and screen.x >= screen.y:
		safe = Rect2(safe.position*rect.size/screen,safe.size*rect.size/screen)
		rect = rect.intersection(safe)
	sticks.layout(rect.grow(-8))
	if initialized:
		menu.arrange(sticks.bounds)
		pads.arrange(sticks.bounds)
		restart()

func restart():
	rx.interrupt()
	sticks.stop()
	credit = 0
	elapsed = 0
	peak = 0.0
	impact_until = 0
	impact_speed = 0.
	warning = ""
	initialized = pilot.restart()
	status = "DISARMED" if initialized else "Controller reset failed"
	var launch: Transform3D = pilot.launch_pose()
	pose = launch.origin
	place_camera(launch.basis.get_rotation_quaternion())
	last = Time.get_ticks_usec()
	hud.queue_redraw()

func place_camera(attitude: Quaternion):
	# The regular offset is above the swept body. At a low ceiling the body
	# can rebound while the lens looks through the roof. Pull only the view
	# inward, leaving a millimetre of clearance from the first solid hit.
	var desired := pose+Vector3.UP*CAMERA_LIFT
	var hit: float = pilot.sweep(pose,desired,LENS_RADIUS)
	camera.position = desired if hit < 0. else pose+Vector3.UP*maxf(0.,CAMERA_LIFT*hit-.001)
	camera.quaternion = attitude*TILT

func _notification(what):
	if initialized and what in [NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_APPLICATION_FOCUS_OUT]:
		demo = false
		rx.disconnect_radio()
		if use_radio:
			menu.show()
		sticks.paused = true
		restart()
		record("suspended")
	if initialized and what == NOTIFICATION_APPLICATION_RESUMED:
		sticks.paused = true
		restart()
		record("resumed")

func _input(event):
	if not initialized:
		return
	if menu.visible:
		return
	if use_radio:
		if event is InputEventScreenTouch and event.pressed:
			if sticks.buttons[2].has_point(event.position):
				open_radio()
			elif sticks.buttons[1].has_point(event.position) or sticks.buttons[0].has_point(event.position):
				restart()
		return
	if event is InputEventScreenTouch:
		if sticks.paused and event.pressed and sticks.buttons[1].has_point(event.position):
			open_radio()
			return
		demo = false
		var action = sticks.touch(event.index,event.position,event.pressed,event.canceled)
		if action != "":
			restart()
		hud.queue_redraw()
	elif event is InputEventScreenDrag:
		sticks.drag(event.index,event.position)

func _process(_delta):
	var now := Time.get_ticks_usec()
	var span := now-last
	last = now
	if initialized and use_radio:
		var stamp := radio_clock if radio_clock >= 0 else Time.get_ticks_msec()
		rx.sample_radio(stamp,not sticks.paused,sticks.ready)
		if menu.visible:
			menu.refresh()
		if sticks.armed and not rx.radio_armed:
			restart()
			return
		sticks.armed = rx.radio_armed
		sticks.axes = rx.sticks if rx.radio_armed else Vector4.ZERO
	if not initialized or sticks.paused:
		hud.queue_redraw()
		return
	if span > 100000 and sticks.armed and not demo:
		sticks.paused = true
		restart()
		if use_radio:
			menu.show()
		record("overrun")
		return
	quality.sample(get_viewport(),span)
	credit += span if demo else mini(span,100000)
	var ticks := mini(100, int(credit / 1000))
	if demo:
		# Split batches at synthetic input edges, regardless of frame duration.
		for boundary in [400,600,900,1600]:
			if elapsed < boundary:
				ticks = mini(ticks,boundary-elapsed)
				break
	credit -= ticks * 1000
	if ticks < 1:
		return
	if demo:
		if elapsed >= 400 and sticks.ready:
			sticks.armed = true
		if elapsed >= 600:
			sticks.axes.w = .45 if elapsed < 900 else .27
	var result: Array = pilot.advance(ticks,sticks.axes,sticks.armed)
	worst = maxi(worst,Time.get_ticks_usec()-now)
	if result.is_empty():
		sticks.paused = true
		restart()
		if use_radio:
			menu.show()
		status = "Flight interrupted"
		return
	elapsed += ticks
	present(result)

func present(result: Array):
	pose = result[0]
	if Boundary.outside(pose):
		restart()
		warning = "Outside Northbank   /   Returned to launch"
		impact_until = Time.get_ticks_msec()+1800
		return
	if result[7] > 1.0:
		impact_speed = maxf(impact_speed,result[7])
		impact_until = Time.get_ticks_msec()+1400
	if Time.get_ticks_msec() >= impact_until:
		impact_speed = 0.
		warning = Boundary.cue(pose,result[6])
	peak = maxf(peak,pose.y)
	place_camera(result[1])
	sticks.ready = result[5]
	status = "%s   %.1f V   %.1f m   %d ms" % ["ARMED" if result[2] else "SAFE",result[3],pose.y,result[4]]
	if demo and elapsed >= 1600 and result[2] and peak > 1 and not captured:
		captured = true
		record("flight")
		sticks.paused = true
		demo = false
		sticks.stop()
		initialized = pilot.restart()
	hud.queue_redraw()

func record(event: String):
	var f := FileAccess.open("user://"+event+".json",FileAccess.WRITE)
	f.store_string(JSON.stringify({"event":event,"launch":flights,"ticks":elapsed,"peak":peak,"max_batch_us":worst,"armed":sticks.armed,"paused":sticks.paused,"ok":initialized}))
	f.close()

func draw_hud():
	var font := ThemeDB.fallback_font
	var r: float = sticks.radius
	var fs := maxi(13,int(r*.19))
	var c: Vector2 = sticks.bounds.get_center()
	if not initialized:
		hud.draw_rect(Rect2(Vector2.ZERO,hud.size),Color("102332"))
		hud.draw_string(font,Vector2(0,c.y),status,HORIZONTAL_ALIGNMENT_CENTER,hud.size.x,fs)
		return
	if menu.visible:
		pads.backdrop(hud,font,fs)
		return
	var bar := Color("0a1829c9")
	hud.draw_rect(Rect2(0,sticks.bounds.end.y-fs*(3.86 if use_radio else 2.),hud.size.x,hud.size.y),bar)
	if impact_speed > 1. or warning != "":
		var hint := "IMPACT   %.1f m/s     /     RESET to pad" % impact_speed if impact_speed > 1. else warning
		var line := Vector2(0,sticks.bounds.position.y+r*1.19)
		hud.draw_string_outline(font,line,hint,HORIZONTAL_ALIGNMENT_CENTER,hud.size.x,fs,5,Color("172532"))
		hud.draw_string(font,line,hint,HORIZONTAL_ALIGNMENT_CENTER,hud.size.x,fs,Color("ffca70"))
	if use_radio:
		var ident := "%02d    %s" % [site.pad_index+1,site.meta.pads[site.pad_index][1].to_upper()]
		var label_pos: Vector2 = sticks.bounds.position+Vector2(fs*.45,fs*1.3)
		hud.draw_string_outline(font,label_pos,ident,HORIZONTAL_ALIGNMENT_LEFT,-1,fs,4,Color("102536"))
		hud.draw_string(font,label_pos,ident,HORIZONTAL_ALIGNMENT_LEFT,-1,fs)
	if use_radio:
		hud.draw_string(font,Vector2(0,sticks.bounds.end.y-fs*2.6),rx.summary(),HORIZONTAL_ALIGNMENT_CENTER,hud.size.x,fs)
	for i in range(0 if use_radio else 2):
		var p: Vector2 = sticks.centers[i]
		hud.draw_circle(p,r,Color(0,0,0,.23))
		hud.draw_arc(p,r,0,TAU,64,Color.WHITE,2,true)
		var axis := Vector2(sticks.axes.z,1-2*sticks.axes.w) if i==0 else Vector2(sticks.axes.x,-sticks.axes.y)
		hud.draw_circle(p+axis*r,r*.14,Color("ffcd67"))
	for i in 3:
		var b: Rect2 = sticks.buttons[i]
		hud.draw_rect(b.grow(-3),Color("122735dd"))
		var arm_title := "WAIT"
		if sticks.armed:
			arm_title = "DISARM"
		elif sticks.ready and not sticks.paused:
			arm_title = "ARM" if sticks.axes.length() < .03 else "CENTER"
		var title = [arm_title,"RESET","FLY" if sticks.paused else "PAUSE"][i]
		if use_radio:
			title = ["STOP","RESET","MENU"][i]
		elif sticks.paused and i == 1:
			title = "RADIO"
		hud.draw_string(font,Vector2(b.position.x,b.get_center().y+fs*.32),title,HORIZONTAL_ALIGNMENT_CENTER,b.size.x,fs)
	hud.draw_string(font,Vector2(0,sticks.bounds.end.y-fs),status,HORIZONTAL_ALIGNMENT_CENTER,hud.size.x,fs)
	hud.draw_line(c-Vector2(12,0),c+Vector2(12,0),Color.WHITE,2)
	if sticks.paused:
		hud.draw_string(font,Vector2(0,c.y-r*.48),"KILN   /   K5     •     ACRO",HORIZONTAL_ALIGNMENT_CENTER,hud.size.x,int(fs*1.45))
