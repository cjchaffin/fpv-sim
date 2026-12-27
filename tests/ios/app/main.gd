extends Node3D

const Boundary = preload("res://Boundary.gd")
const CAMERA_LIFT := .095
const LENS_RADIUS := .045
const TILT := Quaternion(Vector3.RIGHT,deg_to_rad(12.))
var site = preload("res://northbank.gd").new()
var pads
var quality = preload("res://quality.gd").new()
var warning := ""
var impact_until := 0
var impact_speed := 0.
var sticks = preload("res://sticks.gd").new()
var camera := Camera3D.new()
var hud := Control.new()
var rx = preload("res://transmitter.gd").new()
var menu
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

var prefs = preload("res://profile.gd").new()
var rotors
var session
var flight_ui = preload("res://osd.gd").new()
var deck
var telemetry := {}
var live_result := []
var need_edge := false
var lens := TILT

func _ready():
	add_child(camera)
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
	session = preload("res://session.gd").new()
	if not session.setup(self):
		status = "Course unavailable"
		return
	pads = preload("res://pads.gd").new()
	menu = preload("res://radio_menu.gd").new()
	rotors = preload("res://rotors.gd").new()
	deck = preload("res://deck.gd").new()
	rx.setup()
	hud.add_child(menu)
	menu.setup(self)
	menu.arrange(sticks.bounds)
	hud.add_child(pads)
	pads.setup(self)
	menu.visibility_changed.connect(func(): pads.visible = menu.visible)
	menu.hide()
	pads.hide()
	add_child(rotors)
	hud.add_child(deck)
	deck.setup(self)
	if not pilot.restart() or not prefs.initialize(pilot,rx,menu):
		status = "Flight instruments unavailable"
		return
	rotors.enable(prefs.volume)
	if not prefs.apply(pilot,false):
		prefs.choose(1)
		prefs.sets[prefs.key()] = prefs.factory.duplicate()
		prefs.draft = prefs.factory.duplicate()
		prefs.warning = "Could not restore the tune. Reverted to stock K5."
		if not prefs.apply(pilot,false):
			status = "Stock firmware unavailable"
			return
	if not site.select(pilot,prefs.pad) and not site.select(pilot,0):
		status = "No clear launch pad."
		return
	pads.refresh()
	restart()
	if not initialized:return
	demo = OS.get_environment("KILN_DEMO") == "1"
	if demo:sticks.paused = false
	record("start")
	if OS.get_environment("KILN_CHECK") == "1":
		if preload("res://check.gd").new().run(self):
			record("gestures")
			if preload("res://radio_check.gd").new().run(self):
				record("radio")
	elif not demo:
		open_hangar()

func open_hangar(tab := "home"):
	menu.hide()
	pads.hide()
	sticks.stop()
	sticks.paused = true
	rx.interrupt()
	rotors.silence()
	if not pilot.restart():
		initialized = false
		status = "Controller reset failed"
		return
	if session.racing:
		if not session.select_course(false) or not prefs.apply(pilot,false):
			initialized = false
			status = "Free-flight reset failed"
			return
		session.clear_spot()
		site.select(pilot,prefs.pad)
	restart()
	deck.page(tab)

func prepare_flight(race: bool) -> bool:
	if not sticks.paused:return false
	if not pilot.restart() or not session.select_course(race) or not prefs.apply(pilot,race):
		return false
	if race or session.spot.is_empty():
		if not site.select(pilot,0 if race else prefs.pad): return false
	elif not pilot.select_pad(session.spot.p,session.spot.yaw):
		session.clear_spot()
		if not site.select(pilot,prefs.pad):return false
		deck.toast("Spot too narrow for this aircraft. Using launch pad.")
	pads.refresh()
	restart()
	return initialized

func open_radio():
	use_radio = true
	sticks.paused = true
	restart()
	menu.show()
	pads.show()
	pads.previous.disabled = session.racing
	pads.next.disabled = session.racing
	pads.refresh()
	deck.page("radio")

func begin_radio():
	prefs.remember_radio(rx)
	use_radio = true
	menu.hide()
	deck.close()
	sticks.paused = false
	restart()

func begin_touch(paused := false):
	rx.disconnect_radio()
	menu.hide()
	deck.close()
	use_radio = false
	sticks.paused = paused
	restart()

func _exit_tree():
	if rx.gate != null:rx.disconnect_radio()
	if rotors:rotors.silence()
	pilot = null

func change_pad(step: int):
	if not initialized or sticks.armed or not sticks.paused or session.racing:return
	if not menu.visible and deck.tab!="home":return
	var index: int = wrapi(site.pad_index+step,0,site.meta.pads.size())
	if site.select(pilot,index):
		session.clear_spot()
		prefs.pad = index
		prefs.save()
		restart()
		pads.refresh()

func set_lens(view: Dictionary):
	var aspect := hud.size.x / maxf(hud.size.y,1.)
	var vertical: bool = view.get("legacy",false)
	camera.keep_aspect = Camera3D.KEEP_HEIGHT if vertical else Camera3D.KEEP_WIDTH
	camera.fov = 92. if vertical else float(view.fov)
	camera.far = 2000.
	var half_height := tan(deg_to_rad(camera.fov*.5))/(1. if vertical else maxf(.5,aspect))
	camera.near = minf(.025,(LENS_RADIUS-.001)/sqrt(1.+half_height*half_height*(1.+aspect*aspect)))
	lens = Quaternion(Vector3.RIGHT,deg_to_rad(float(view.tilt)))

func layout():
	var rect := get_viewport().get_visible_rect()
	hud.size = rect.size
	quality.configure(get_viewport(),rect.size)
	var safe := Rect2(DisplayServer.get_display_safe_area())
	var screen := Vector2(DisplayServer.screen_get_size())
	if safe.has_area() and screen.x >= screen.y:
		safe = Rect2(safe.position*rect.size/screen,safe.size*rect.size/screen)
		rect = rect.intersection(safe)
	sticks.layout(rect.grow(-8))
	if initialized:
		menu.arrange(sticks.bounds)
		pads.arrange(sticks.bounds)
		if not deck.visible and not menu.visible:sticks.paused=true
		restart()
		if deck.visible and deck.tab in ["home","radio","aircraft","tune","view","wind","practice","race"]:
			deck.page(deck.tab)
		elif not menu.visible:deck.page("pause")

func restart():
	rx.interrupt()
	sticks.stop()
	rotors.silence()
	need_edge = false
	credit = 0
	elapsed = 0
	peak = 0.0
	impact_until = 0
	impact_speed = 0.
	warning = ""
	initialized = pilot.restart()
	status = "DISARMED" if initialized else "Controller reset failed"
	if not initialized:return
	telemetry = pilot.instruments()
	live_result = []
	set_lens(prefs.view())
	var launch: Transform3D = pilot.launch_pose()
	pose = launch.origin
	place_camera(launch.basis.get_rotation_quaternion())
	session.reset()
	last = Time.get_ticks_usec()
	hud.queue_redraw()

func place_camera(attitude: Quaternion):
	var desired := pose+Vector3.UP*CAMERA_LIFT
	var hit: float = pilot.sweep(pose,desired,LENS_RADIUS)
	camera.position = desired if hit < 0. else pose+Vector3.UP*maxf(0.,CAMERA_LIFT*hit-.001)
	camera.quaternion = attitude*lens

func show_frame(state: Dictionary,view: Dictionary):
	if state.is_empty():return
	set_lens(view)
	pose = state.p
	place_camera(state.q)

func restore_live_view():
	set_lens(prefs.view())
	if live_result.size()==9:
		pose = live_result[0]
		place_camera(live_result[1])
	else:
		var launch: Transform3D = pilot.launch_pose()
		pose = launch.origin
		place_camera(launch.basis.get_rotation_quaternion())

func pause_session(tab := "pause"):
	need_edge = need_edge or sticks.armed
	sticks.stop()
	sticks.paused = true
	rx.interrupt()
	rotors.silence()
	session.ghost.visible = false
	credit = 0
	deck.page(tab)

func resume_session():
	if session.rebuilding:return
	session.viewer = null
	session.playing = false
	restore_live_view()
	deck.close()
	sticks.stop()
	sticks.paused = false
	rx.interrupt()
	last = Time.get_ticks_usec()
	credit = 0
	sticks.ready = need_edge

func _notification(what):
	if initialized and what in [NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_APPLICATION_FOCUS_OUT]:
		demo = false
		rx.disconnect_radio()
		sticks.paused = true
		if use_radio:open_radio()
		else:open_hangar()
		record("suspended")
	if initialized and what == NOTIFICATION_APPLICATION_RESUMED:
		sticks.paused = true
		restart()
		if not menu.visible:deck.page("home")
		record("resumed")

func switch_flip(on: bool) -> bool:
	if sticks.armed:
		if not on:pilot.cut_recovery()
		return false
	if not pilot.recovery(on):return false
	session.invalidate_retry()
	rx.interrupt()
	sticks.stop()
	telemetry = pilot.instruments()
	return true

func _input(event):
	if not initialized or menu.visible:return
	if deck.visible:
		return
	if event is InputEventScreenTouch and event.pressed:
		if sticks.buttons[2].has_point(event.position) and not sticks.paused and not demo:
			pause_session()
			return
		if flight_ui.flip_button(self).has_point(event.position) and (telemetry.ready or telemetry.turtle) and (not use_radio or rx.turtle_binding==0):
			switch_flip(not telemetry.turtle)
			return
	if use_radio:
		if event is InputEventScreenTouch and event.pressed and (sticks.buttons[1].has_point(event.position) or sticks.buttons[0].has_point(event.position)):
			restart()
		return
	if event is InputEventScreenTouch:
		if sticks.paused and event.pressed and sticks.buttons[1].has_point(event.position):
			open_radio()
			return
		demo = false
		var action = sticks.touch(event.index,event.position,event.pressed,event.canceled)
		if action=="disarm":
			need_edge = false
		elif action!="":restart()
		hud.queue_redraw()
	elif event is InputEventScreenDrag:
		sticks.drag(event.index,event.position)

func _process(delta):
	var now := Time.get_ticks_usec()
	var span := now-last
	last = now
	if not initialized:return
	var count_in: bool = session.countdown()
	if use_radio:
		var stamp := radio_clock if radio_clock >= 0 else Time.get_ticks_msec()
		var losses: int = rx.loss_count
		rx.sample_radio(stamp,not sticks.paused and not count_in,sticks.ready or need_edge,telemetry.turtle)
		if menu.visible:menu.refresh()
		if not sticks.paused:
			if sticks.armed and not rx.radio_armed and (not rx.is_active() or losses!=rx.loss_count or not rx.arm_switch_safe):
				restart()
				return
			sticks.armed = rx.radio_armed
			sticks.axes = rx.sticks if rx.radio_armed else Vector4.ZERO
			if rx.turtle_required() and rx.has_aux_turtle():
				if telemetry.turtle and not rx.turtle_switch_on:
					switch_flip(false)
				elif rx.turtle_switch_on and not telemetry.turtle:
					if not sticks.armed and rx.arm_switch_safe and telemetry.ready:
						switch_flip(true)
					elif not sticks.armed:rx.interrupt()
			if need_edge and not rx.is_active():
				restart()
				return
	if deck.visible:
		deck.update_view(delta)
	if sticks.paused:
		hud.queue_redraw()
		return
	if span > 100000 and (sticks.armed or need_edge) and not demo:
		sticks.paused = true
		if use_radio:open_radio()
		else:
			restart()
			deck.page("pause")
		record("overrun")
		return
	if count_in:
		sticks.stop()
		session.loop.step(minf(delta,.1),pose,Vector3.ZERO,false)
		hud.queue_redraw()
		return
	if need_edge:
		if not sticks.armed:
			sticks.ready = true
			hud.queue_redraw()
			return
		if sticks.axes.w>.03 or Vector3(sticks.axes.x,sticks.axes.y,sticks.axes.z).length()>.15:
			rx.interrupt()
			sticks.stop()
			return
		need_edge = false
	quality.sample(get_viewport(),span)
	credit += span if demo else mini(span,100000)
	var ticks := mini(100,int(credit / 1000))
	if demo:
		for boundary in [400,600,900,1600]:
			if elapsed < boundary:
				ticks = mini(ticks,boundary-elapsed)
				break
	credit -= ticks*1000
	if ticks<1:return
	if demo:
		if elapsed>=400 and sticks.ready:sticks.armed = true
		if elapsed>=600:sticks.axes.w = .45 if elapsed<900 else .27
	var mode: int = prefs.mode
	if use_radio and rx.has_aux_mode():
		mode = 0 if rx.aux_mode_us()<1300 else 1 if rx.aux_mode_us()<1700 else 2
	pilot.level(mode)
	var result: Array = pilot.advance(ticks,sticks.axes,sticks.armed)
	worst = maxi(worst,Time.get_ticks_usec()-now)
	if result.is_empty():
		sticks.paused = true
		if use_radio:open_radio()
		else:
			restart()
			deck.page("pause")
		status = "Flight interrupted"
		return
	elapsed += ticks
	live_result = result
	telemetry = pilot.instruments()
	present(result)
	if not live_result.is_empty() and not sticks.paused:
		session.tick(ticks,result,sticks.axes,sticks.armed,mode,telemetry)
		if not sticks.paused:rotors.mix(pilot)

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
		rotors.silence()
		record("flight")
		sticks.paused = true
		demo = false
		sticks.stop()
		initialized = pilot.restart()
	hud.queue_redraw()

func record(event: String):
	var f := FileAccess.open("user://"+event+".json",FileAccess.WRITE)
	if not f:return
	f.store_string(JSON.stringify({"event":event,"launch":flights,"ticks":elapsed,"peak":peak,"max_batch_us":worst,"armed":sticks.armed,"paused":sticks.paused,"ok":initialized}))
	f.close()

func draw_hud():
	var font := ThemeDB.fallback_font
	var fs := maxi(13,int(sticks.radius*.19))
	if not initialized:
		hud.draw_rect(Rect2(Vector2.ZERO,hud.size),Color("102332"))
		hud.draw_string(font,Vector2(0,sticks.bounds.get_center().y),status,HORIZONTAL_ALIGNMENT_CENTER,hud.size.x,fs)
		return
	if menu.visible:
		pads.backdrop(hud,font,fs)
		return
	if deck.visible:
		return
	flight_ui.draw(self)
