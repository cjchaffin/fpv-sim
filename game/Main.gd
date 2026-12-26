extends Node3D

const Parts=preload("res://catalog/Catalog.gd")
const Profiles=preload("res://Profiles.gd")
const World=preload("res://site/World.gd")
const Inspect=preload("res://Inspection.gd")
const Studio=preload("res://Studio.gd")
const Deck=preload("res://Deck.gd")
const BUILD="0.3.0"
const VOLUMES=[0,15,30,45,60,75,90,100]
const CAPS=[60,90,120,144,165,240,0]
const WINDS=[0.,2.,5.,9.]
var saves=Profiles.new()
var tuning=preload("res://Tuning.gd").new()
var workshop=preload("res://Workshop.gd").new()
var core=KilnCore.new()
var site
var camera
var studio
var deck
var shade
var feed
var glyphs
var player
var audio_out
var playback
var audio_frames=0
var audio_peak=0.
var rejected_buffers=0
var page="boot"
var pilot:Dictionary
var aircraft:Dictionary
var spec:Dictionary
var state:Dictionary
var rx={}
var fc={}
var sampled={"armed":false,"ready":false,"bound":false,"status":"Center sticks","sticks":Vector4.ZERO}
var pad_index=0
var preview_clock=0.
var arm_edge=false
var armed_once=false
var lifting=false
var pending_hold=false
var last_msec=0
var last_us=0
var keys=Vector4.ZERO
var osd_clock=0.
var note=""
var note_until=0
var headless=false
var auto_mode=false
var active_window=true
var args=OS.get_cmdline_user_args()
var out_dir=OS.get_environment("KILN_SHOTS")
var trace=[]
var radio_active=false
var profile={"core_us":0,"sound_us":0,"osd_us":0,"frames":0}
var slot=0
var origin_page="home"
var hovering=0.
var last_state_fresh=false
var flight_clock=0.

func _ready():
	headless=DisplayServer.get_name()=="headless"
	auto_mode=out_dir!="" or headless
	set_process(false)
	if "--checks" in args:
		get_tree().quit(preload("res://Checks.gd").run(core))
		return
	if "--app-check" in args and not out_dir.is_empty():
		await preload("res://AppTest.gd").serve(self)
		return
	if "--settings-read" in args or "--app-read" in args:
		preload("res://SetupTest.gd").new().read_back(self)
		return
	site=World.new()
	add_child(site)
	if not site.build(core,not headless):
		get_tree().quit(2)
		return
	if headless:
		get_tree().quit(0 if site.failures.is_empty() else 3)
		return
	camera=Camera3D.new()
	camera.near=.012
	camera.far=2000.
	add_child(camera)
	camera.current=true
	if "--models" in args and auto_mode:
		await Inspect.models(self,site,camera)
		get_tree().quit(0)
		return
	if "--shots" in args:
		await Inspect.capture(self,site,camera)
		get_tree().quit(0 if site.failures.is_empty() else 3)
		return
	saves.restore()
	pilot=saves.global_settings
	for i in site.meta.pads.size():
		if site.meta.pads[i][0]==pilot.pad:pad_index=i
	studio=Studio.new()
	add_child(studio)
	var hud=CanvasLayer.new()
	add_child(hud)
	feed=preload("res://video/LiveFeed.gd").new()
	hud.add_child(feed)
	glyphs=TextureRect.new()
	glyphs.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
	glyphs.stretch_mode=TextureRect.STRETCH_SCALE
	glyphs.mouse_filter=Control.MOUSE_FILTER_IGNORE
	hud.add_child(glyphs)
	glyphs.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	glyphs.visible=false
	shade=ColorRect.new()
	shade.material=ShaderMaterial.new()
	shade.material.shader=preload("res://Interface.gdshader")
	shade.mouse_filter=Control.MOUSE_FILTER_IGNORE
	hud.add_child(shade)
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	deck=Deck.new()
	deck.sim=self
	hud.add_child(deck)
	deck.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	tuning.attach(self)
	workshop.attach(self)
	_setup_audio()
	if auto_mode:AudioServer.set_bus_mute(0,true)
	apply_display()
	refresh_radio()
	rebuild()
	navigate("home")
	if saves.warning!="":notify(saves.warning)
	if not auto_mode and pilot.fullscreen:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	set_process(true)
	print("KILN_READY ",BUILD," | ",saves.active().name," | ",spec.grams," g | ",fc.version," | ",OS.get_user_data_dir())
	if "--tour" in args:
		await tour()
	elif "--drive" in args:
		await preload("res://PilotTest.gd").exercise(self)
	elif "--app-session" in args and auto_mode:
		await preload("res://AppTest.gd").session(self)
	elif "--settings-write" in args and auto_mode:
		await preload("res://SetupTest.gd").new().write(self)
	elif "--video" in args and auto_mode:
		await preload("res://SetupTest.gd").new().video(self)

func refresh_radio():
	var handle=DisplayServer.window_get_native_handle(DisplayServer.WINDOW_HANDLE)
	rx=core.receiver("scan","",handle)
	if pilot.radio!="":rx=core.receiver("load",pilot.radio,0)
	radio_active=pilot.input=="radio" and rx.calibrated
	if pilot.input=="radio" and not radio_active:notify("Radio unavailable. Reconnect or select keyboard.")

func update_radio(command:String) -> bool:
	rx=core.receiver(command,"",1)
	var committed=rx.ok and rx.calibrated and command in ["hold","capture","bind","unbind"]
	if committed:
		pilot.radio=rx.preset
		pilot.input="radio"
		notify(rx.status)
	radio_active=pilot.input=="radio" and rx.calibrated
	return committed

func rebuild():
	aircraft=saves.active()
	spec=Parts.spec(aircraft.parts)
	spec.tilt=aircraft.tilt
	spec.fov=aircraft.fov
	studio.refresh(spec.duplicate(),aircraft.accent)
	var wind=WINDS[pilot.wind]
	spec.wind=Vector3(wind,0.,wind*.2)
	spec.gust=wind*.21
	spec.max_dps=triple(aircraft.rates)*10
	spec.center_dps=triple(aircraft.center)*10
	spec.expo=triple(aircraft.expo)/100.
	spec.camera_lag=spec.video_latency_ms if pilot.latency else 0.
	spec.control_lag=spec.radio_latency_ms if pilot.latency else 0.
	core.configure(spec)
	var path=saves.directory()
	if saves.allow_write:DirAccess.make_dir_recursive_absolute(path)
	else:aircraft.controller="acro"
	fc=core.controller("close","",0)
	if aircraft.controller=="firmware" and fc.available:
		fc=core.controller("open",path,int(spec.hd))
		if not fc.ok:notify("Controller did not start. Select Acro in settings.")
	reset_craft()
	preview_view()

func triple(t):
	return Vector3(t[0],t[1],t[2])

func reset_craft():
	var pad=site.meta.pads[pad_index]
	core.reset(site.point(pad,2)+Vector3.UP*maxf(0,spec.cg.y),deg_to_rad(pad[5]))
	state=core.telemetry()
	feed.reset(self)
	hovering=state.hover
	if fc.active:hovering=clampf(.055+.945*hovering-.003,.08,.7)
	arm_edge=false
	armed_once=false
	pending_hold=false
	lifting=false
	keys=Vector4.ZERO
	trace.clear()
	flight_clock=0.
	last_us=Time.get_ticks_usec()
	glyphs.texture=null
	osd_clock=1.
	if audio_out and audio_out.playing:
		audio_out.stop()
		_start_sound()
	sampled=core.sample(0.,radio_active,Vector4.ZERO,false)
	if page=="flight":pilot_view()

func preview_view():
	feed.visible=false
	camera.keep_aspect=Camera3D.KEEP_HEIGHT
	camera.fov=48
	var p=Vector3(45.+sin(preview_clock*.13)*3.1,12.4+cos(preview_clock*.24)*.66,69.)
	camera.position=p
	camera.look_at(Vector3(1.,9.4,7.))

func pilot_view():
	feed.project(self)
	var q=Basis(state.camera_q)
	camera.global_transform=Transform3D(q.rotated(q.x,deg_to_rad(aircraft.tilt)),state.camera_p+q*spec.camera_position)

func apply_display():
	Engine.max_fps=pilot.limit
	site.sun.directional_shadow_max_distance=[92.,156.,230.][pilot.quality]
	site.env.ssao_enabled=pilot.quality>0
	get_viewport().msaa_3d=[Viewport.MSAA_DISABLED,Viewport.MSAA_2X,Viewport.MSAA_4X][pilot.quality]
	player.volume_db=linear_to_db(maxf(.0001,pilot.volume*.01))

func _setup_audio():
	player=AudioStreamPlayer.new()
	var stream=AudioStreamGenerator.new()
	stream.mix_rate=48000
	stream.buffer_length=.036
	player.stream=stream
	add_child(player)
	audio_out=player

func _start_sound():
	player.play()
	playback=player.get_stream_playback()
	_sound()

func _sound():
	if not player.playing or not playback:return
	var n=playback.get_frames_available()
	if n>0:
		var pcm=core.audio(n,48000,pilot.volume>0)
		if playback.push_buffer(pcm):
			audio_frames+=pcm.size()
			if auto_mode and not pcm.is_empty():
				for j in range(0,pcm.size(),29):audio_peak=maxf(audio_peak,pcm[j].length())
		else:rejected_buffers+=1

func notify(message:String):
	note=message
	note_until=Time.get_ticks_msec()+4300

func navigate(next):
	var was=page
	if was=="fc":tuning.leave()
	if was=="rename":workshop.exit_name()
	if was=="radio" and next!="radio" and rx.calibrating:update_radio("cancel")
	page=next
	if next=="fc":tuning.enter()
	if next in ["home","bench"] and was in ["flight","pause","options"]:
		studio.refresh(spec.duplicate(),aircraft.accent)
	var flying=next=="flight"
	Input.mouse_mode=Input.MOUSE_MODE_HIDDEN if flying else Input.MOUSE_MODE_VISIBLE
	shade.visible=not flying
	shade.material.set_shader_parameter("mode",0 if next=="home" else (2 if next=="pause" else 1))
	glyphs.visible=flying and fc.active and pilot.osd
	studio.render_target_update_mode=SubViewport.UPDATE_ALWAYS if next in ["home","bench"] else SubViewport.UPDATE_DISABLED
	if not flying:
		arm_edge=false
		core.interrupt()
		player.stop()
		if next!="pause":preview_view()
	else:
		if not pending_hold:_start_sound()
		pilot_view()
		last_us=Time.get_ticks_usec()
	deck.pointer=Vector2(-1,-1)
	deck.queue_redraw()

func launch():
	note=""
	if pilot.input=="radio" and radio_active:
		rx=core.receiver("","",0)
		radio_active=rx.connected and rx.calibrated
	if not spec.compatible:
		notify("Check the selected parts in the workbench.")
		return
	if pilot.input=="radio" and not radio_active:
		notify("Reconnect the saved radio or choose keyboard.")
		open_menu("radio")
		return
	if aircraft.controller=="firmware" and fc.available and not fc.active:
		notify("Virtual controller unavailable. Select independent Acro.")
		return
	fc=core.firmware_state()
	if fc.port!=0:fc=core.controller("connect","",0)
	pilot.launches+=1
	saves.store()
	reset_craft()
	navigate("flight")

func pause_flight(message=""):
	if page!="flight":return
	pending_hold=state.armed or pending_hold
	keys=Vector4.ZERO
	lifting=false
	navigate("pause")
	if message!="":notify(message)

func resume():
	if page!="pause":return
	if pilot.input=="radio" and not radio_active:
		notify("Reconnect and rescan your radio before flying.")
		return
	sampled=core.sample(0.,radio_active,Vector4.ZERO,false)
	navigate("flight")

func open_menu(where):
	origin_page=page
	if page=="pause":
		reset_craft()
		origin_page="home"
	navigate(where)

func change_pad(delta):
	pad_index=posmod(pad_index+delta,site.meta.pads.size())
	pilot.pad=site.meta.pads[pad_index][0]
	saves.store()

func _keyboard(dt):
	var v=Vector4.ZERO
	var fine=Input.is_key_pressed(KEY_SHIFT)
	var rate=.19 if fine else .39
	v.x=(float(Input.is_key_pressed(KEY_D))-float(Input.is_key_pressed(KEY_A)))*rate
	v.y=(float(Input.is_key_pressed(KEY_W))-float(Input.is_key_pressed(KEY_S)))*rate
	v.z=(float(Input.is_key_pressed(KEY_E))-float(Input.is_key_pressed(KEY_Q)))*(.29 if fine else .51)
	var power=Input.is_key_pressed(KEY_SPACE)
	if sampled.armed and power:lifting=true
	if not sampled.armed:lifting=false
	if power or lifting:
		v.w=hovering
		if power:v.w+=.051 if fine else .144
		if Input.is_key_pressed(KEY_CTRL):v.w=max(0.,v.w-(.046 if fine else .127))
		if Input.is_key_pressed(KEY_X):v.w=0.
	keys=keys.lerp(v,1.-exp(-36.*dt))
	keys.w=v.w
	return keys

func flight(dt):
	var wants_radio=pilot.input=="radio"
	if wants_radio and not radio_active:
		pause_flight("Radio disconnected. Reconnect and rescan.")
		return
	var values=Vector4.ZERO if wants_radio else _keyboard(dt)
	sampled=core.sample(dt,wants_radio,values,arm_edge)
	arm_edge=false
	if not sampled.ok:
		radio_active=false
		pause_flight("Radio disconnected. Flight frozen.")
		return
	if pending_hold and not sampled.armed:return
	var resume_sound=pending_hold
	pending_hold=false
	if sampled.armed:armed_once=true
	var bench=Time.get_ticks_usec()
	core.tick(dt,sampled.sticks,sampled.armed,false)
	state=core.telemetry()
	if resume_sound and not player.playing:_start_sound()
	var bench2=Time.get_ticks_usec()
	flight_clock+=dt
	if not state.p.is_finite() or max(absf(state.p.x),absf(state.p.z))>255. or state.p.y>183. or state.p.y< -4.:
		reset_craft()
		notify("Outside Northbank. Returned to launch.")
	pilot_view()
	feed.update_link(self,dt)
	osd_clock+=dt
	if fc.active and pilot.osd and osd_clock>=.0333:
		osd_clock=fmod(osd_clock,.0333)
		var w=1280 if spec.hd else 960
		var pixels=core.osd_delta(w,720,glyphs.texture==null)
		if not pixels.is_empty():
			var img=Image.create_from_data(w,720,false,Image.FORMAT_RGBA8,pixels)
			if not glyphs.texture:glyphs.texture=ImageTexture.create_from_image(img)
			else:glyphs.texture.update(img)
	var bench3=Time.get_ticks_usec()
	_sound()
	if auto_mode:
		profile.core_us+=bench2-bench
		profile.osd_us+=bench3-bench2
		profile.sound_us+=Time.get_ticks_usec()-bench3
		profile.frames+=1

func _process(delta):
	var now=Time.get_ticks_usec()
	var dt=float(now-last_us)*.000001
	last_us=now
	preview_clock+=minf(delta,.05)
	if Time.get_ticks_msec()>note_until:note=""
	match page:
		"flight":
			if dt>.25 and not auto_mode:pause_flight("Frame interruption. Flight frozen.")
			else:flight(dt)
		"home","bench":
			preview_view()
			studio.pose(preview_clock,page=="bench")
		"radio":
			if active_window:
				var committed=update_radio("hold" if rx.calibrating else "")
				if committed and not saves.store():notify(saves.warning)
		"fc":
			tuning.poll(dt)
	deck.queue_redraw()

func _notification(what):
	if what==NOTIFICATION_WM_CLOSE_REQUEST and page!="boot":
		if page=="fc":tuning.leave()
		saves.store()
		core.controller("close","",0)
	if what==NOTIFICATION_APPLICATION_FOCUS_IN:active_window=true
	if what==NOTIFICATION_APPLICATION_FOCUS_OUT:
		active_window=false
		if page=="flight" and not auto_mode:pause_flight("Focus lost. Flight frozen.")
		if page=="radio" and rx.calibrating:
			update_radio("cancel")
			notify("Focus lost. Calibration canceled.")

func _input(event):
	if not deck:return
	if page=="rename" and event is InputEventKey:
		if event.pressed and event.keycode==KEY_ESCAPE:action("back")
		return
	if event is InputEventMouseMotion:
		deck.pointer=event.position
		if page=="fc" and event.button_mask & MOUSE_BUTTON_MASK_LEFT:tuning.move_voltage(deck.pointer)
		if page=="bench" and event.button_mask & MOUSE_BUTTON_MASK_LEFT and event.position.x>deck.size.x*.43:
			studio.yaw+=event.relative.x*.009
			studio.pitch=clampf(studio.pitch+event.relative.y*.008,-.65,.9)
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index==MOUSE_BUTTON_LEFT:
			deck.pointer=event.position
			deck.activate(event.position)
		elif event.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN] and page=="bench":
			slot=posmod(slot+(1 if event.button_index==MOUSE_BUTTON_WHEEL_DOWN else -1),Parts.slots().size())
		elif event.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN] and page=="fc" and tuning.tab=="import":
			tuning.press("next" if event.button_index==MOUSE_BUTTON_WHEEL_DOWN else "prev")
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_ESCAPE:
				if page=="flight":pause_flight()
				elif page=="pause":resume()
				elif page!="home":action("back")
			KEY_ENTER,KEY_KP_ENTER:
				if page=="home":launch()
				elif page=="pause":resume()
				elif page=="radio":action("capture")
			KEY_F:
				if page=="flight":arm_edge=true
			KEY_R:
				if page=="flight" or page=="pause":action("reset")
				elif page=="home":open_menu("radio")
			KEY_B:
				if page=="home":open_menu("bench")
			KEY_I:
				if page=="flight":action("sticks")
			KEY_H:
				if page=="flight":action("osd")
			KEY_F11:action("fullscreen")
			KEY_BRACKETLEFT:action("tilt-")
			KEY_BRACKETRIGHT:action("tilt+")
			KEY_MINUS:action("fov-")
			KEY_EQUAL:action("fov+")
			KEY_LEFT,KEY_RIGHT:
				var dir=1 if event.keycode==KEY_RIGHT else -1
				if page=="home":change_pad(dir)
				elif page=="bench":cycle_part(dir)
				elif page=="compare":workshop.cycle(dir)
			KEY_UP,KEY_DOWN:
				if page=="bench":slot=posmod(slot+(1 if event.keycode==KEY_DOWN else -1),Parts.slots().size())

func cycle_part(dir):
	var id=Parts.slots()[slot]
	var options=Parts.options(id)
	var i=0
	for j in options.size():
		if options[j].id==aircraft.parts[id]:i=j
	var item=options[posmod(i+dir,options.size())]
	select_part(id,item.id)

func select_part(id,part_id):
	var old_camera=aircraft.parts.camera
	aircraft.optics[old_camera]=[aircraft.tilt,aircraft.fov]
	aircraft.parts=Parts.change(aircraft.parts,id,part_id)
	if old_camera!=aircraft.parts.camera:
		var optics=Parts.spec(aircraft.parts)
		var previous=aircraft.optics.get(aircraft.parts.camera,[optics.tilt,optics.fov])
		aircraft.tilt=int(previous[0])
		aircraft.fov=int(previous[1])
	rebuild()
	saves.store()

func action(id:String):
	var dir=-1 if id.ends_with("-") else 1
	if id.begins_with("t/"):
		tuning.press(id.substr(2))
		if id in ["t/save","t/clean","t/importcopy"] and not saves.store():notify(saves.warning)
		return
	if id.begins_with("slot"):
		slot=id.substr(4).to_int()
		return
	match id:
		"quit":
			saves.store()
			core.controller("close","",0)
			get_tree().quit()
		"home","back":
			if page=="pause":reset_craft()
			navigate("bench" if id=="back" and page in ["rename","compare"] else "home")
			saves.store()
		"launch":launch()
		"resume":resume()
		"reset":
			if pilot.input=="radio" and not radio_active:
				notify("Reconnect and rescan the radio or select keyboard.")
				return
			reset_craft()
			if page=="pause":navigate("flight")
		"radio","bench","options","fc","help":open_menu(id)
		"pad-","pad+":change_pad(dir)
		"part-","part+":cycle_part(dir)
		"rename":workshop.rename()
		"save-name":workshop.submit()
		"compare":workshop.compare()
		"reference-","reference+":workshop.cycle(dir)
		"summary","details":workshop.show_parts=id=="details"
		"accent":
			aircraft.accent=posmod(aircraft.accent+1,Studio.COLORS.size())
			studio.refresh(spec.duplicate(),aircraft.accent)
		"copy":
			core.controller("close","",0)
			notify("Saved a separate copy." if saves.duplicate_active() else "Could not duplicate build.")
			rebuild()
		"bike-","bike+":
			saves.index=posmod(saves.index+dir,saves.airframes.size())
			rebuild()
		"tilt-","tilt+":
			aircraft.tilt=clampi(aircraft.tilt+dir,0,60)
			spec.tilt=aircraft.tilt
			if page!="flight":studio.refresh(spec.duplicate(),aircraft.accent)
			if page=="flight":notify("Camera tilt   %d°"%aircraft.tilt)
		"fov-","fov+":
			aircraft.fov=clampi(aircraft.fov+dir*2,75,150)
			spec.fov=aircraft.fov
			if page=="flight":notify("Horizontal FOV   %d°"%aircraft.fov)
		"fullscreen":
			pilot.fullscreen=not pilot.fullscreen
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if pilot.fullscreen else DisplayServer.WINDOW_MODE_WINDOWED)
		"sticks":pilot.sticks=not pilot.sticks
		"osd":
			pilot.osd=not pilot.osd
			glyphs.visible=pilot.osd and page=="flight" and fc.active
		"fps":pilot.fps=not pilot.fps
		"format":
			if spec.hd:
				aircraft.last_hd=aircraft.parts.camera
				select_part("camera","sd_cam")
			else:select_part("camera",aircraft.last_hd)
			notify("Camera, VTX and goggles matched to "+("HD" if spec.hd else "analog")+".")
		"lens":pilot.lens=not pilot.lens
		"video_fx":pilot.video_fx=not pilot.video_fx
		"latency":
			pilot.latency=not pilot.latency
			rebuild()
		"wind-","wind+":
			pilot.wind=posmod(pilot.wind+dir,4)
			rebuild()
		"volume-","volume+":
			pilot.volume=clampi(pilot.volume+dir*5,0,100)
			apply_display()
		"quality-","quality+":
			pilot.quality=posmod(pilot.quality+dir,3)
			apply_display()
		"cap-","cap+":
			pilot.limit=CAPS[posmod(CAPS.find(pilot.limit)+dir,CAPS.size())]
			apply_display()
		"controller":
			if fc.port:return
			if not saves.allow_write:
				notify(saves.warning)
				return
			aircraft.controller="acro" if aircraft.controller=="firmware" else "firmware"
			rebuild()
			tuning.enter()
		"keys":
			if rx.calibrating:update_radio("cancel")
			radio_active=false
			pilot.input="keys"
			notify("Keyboard selected.")
		"use":
			if rx.calibrated:
				pilot.radio=rx.preset
				pilot.input="radio"
				radio_active=true
				notify("USB radio saved and selected.")
			else:notify("Complete calibration first.")
		"scan":refresh_radio()
		"cycle","calibrate","capture","cancel","off","bind","unbind":
			update_radio(id)
		"dead-","dead+":
			rx=core.receiver("deadband","",clampi(roundi(rx.deadband*1000)+dir*5,0,200))
			if rx.calibrated:pilot.radio=rx.preset
	if not saves.store():notify(saves.warning)

func tour():
	for target in ["home","bench","radio","options","help","fc","home","flight","pause"]:
		if target=="flight":
			launch()
			for i in 30:
				await get_tree().process_frame
		elif target=="pause":pause_flight()
		else:navigate(target)
		await Inspect.grab(self,out_dir,target)
		if target=="bench":
			action("rename")
			await Inspect.grab(self,out_dir,"rename")
			action("back")
			action("compare")
			await Inspect.grab(self,out_dir,"compare")
			action("details")
			await Inspect.grab(self,out_dir,"compare-parts")
			action("back")
		if target=="fc" and fc.active:
			for tab in ["osd","app","import"]:
				action("t/"+tab)
				if tab=="import":action("t/sample")
				await Inspect.grab(self,out_dir,"fc-"+tab)
	print("KILN_TOUR COMPLETE")
	get_tree().quit(0 if site.failures.is_empty() else 3)
