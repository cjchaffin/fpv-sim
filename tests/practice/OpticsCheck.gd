extends "res://SetupTest.gd"
## Substitute for practice/PracticeTest.gd in an isolated QA import.
## Record both complete video chains, then cross them at the player boundary.
const CLIP = "user://recordings-v1/slot-%02d/flight.kvr"
const SPOT = "user://practice-spots-v1/spot-%02d/launch.ksp"
var sim
var p
var views := {}
var endpoints := {}
var saved := {}


func approved(g) -> bool:
	var path := OS.get_user_data_dir().replace("\\", "/").simplify_path()
	var root := OS.get_environment("KILN_OPTICS_ROOT").replace("\\", "/").simplify_path()
	if not g.headless or g.args.size()!=1 or g.args[0]!="--test-practice":return false
	if not isolated(g) or not root.is_absolute_path() or root!=path:return false
	for folder in ["aircraft","recordings-v1","practice-spots-v1"]:
		if DirAccess.dir_exists_absolute("user://"+folder):return false
	for suffix in ["",".bak",".new",".bak.new"]:
		if FileAccess.file_exists(Profiles.FILE+suffix):return false
	return true


func hit(id: String):
	sim.deck.queue_redraw()
	await sim.get_tree().process_frame
	RenderingServer.force_draw(false)
	for target in sim.deck.targets:
		if target[1]!=id:continue
		expect(Rect2(Vector2.ZERO,sim.deck.size).encloses(target[0]),"bounds "+id)
		click(sim,target[0].get_center())
		return
	expect(false,"missing "+id+" "+sim.page+"/"+p.panel+" "+p.message+" "+sim.note)


func fly(frames: int):
	for i in frames:
		if sim.page!="flight" or p.panel!="":
			expect(false,"flight interrupted "+sim.page+"/"+p.panel)
			return
		sim.flight(.01)


func remember(path: String):
	var hash := FileAccess.get_sha256(path)
	expect(hash.length()==64,"committed "+path.get_file())
	saved[path]=hash


func settings() -> Array:
	return [sim.aircraft.duplicate(true),sim.pilot.duplicate(true),sim.spec.duplicate(true),
			sim.saves.index,FileAccess.get_sha256(Profiles.FILE)]


func optics() -> Dictionary:
	return {"hd":sim.spec.hd, "camera_position":sim.spec.camera_position,
			"tilt":float(sim.aircraft.tilt), "fov":float(sim.aircraft.fov)}


func check_camera(v: Dictionary, frame: Dictionary, replay: bool, label: String):
	var c=sim.camera
	var feed=sim.feed
	var shader=feed.optics
	var ratio := 16./9. if v.hd else 4./3.
	var k := .143 if v.hd else .191
	var scale := (1.004+k/(ratio*ratio)) if sim.pilot.lens else 1.
	var size:Vector2=sim.get_viewport().get_visible_rect().size
	var crop:Vector2=feed.coverage
	var visible:Vector2=size*crop
	expect(feed.visible and c.keep_aspect==Camera3D.KEEP_WIDTH,label+" pilot projection")
	expect(absf(visible.x/visible.y-ratio)<.0001 and is_equal_approx(maxf(crop.x,crop.y),1.),label+" crop")
	# Undo the sensor mask and overscan. The delivered horizontal FOV must
	# agree with the requested lens even when the viewport is wider.
	var horizontal:=rad_to_deg(2.*atan(tan(deg_to_rad(c.fov)*.5)*crop.x/scale))
	expect(absf(horizontal-v.fov)<.001,label+" horizontal FOV "+str(horizontal))
	expect(shader.get_shader_parameter("hd")==v.hd and shader.get_shader_parameter("coverage")==crop,label+" shader sensor")
	expect(absf(shader.get_shader_parameter("aspect")-ratio)<.0001
			and absf(shader.get_shader_parameter("distortion")-k)<.0001,label+" projection coefficients")
	expect(shader.get_shader_parameter("lens")==sim.pilot.lens and absf(shader.get_shader_parameter("overscan")-scale)<.0001,label+" lens")
	expect(shader.get_shader_parameter("signal")==bool(sim.pilot.video_fx and not replay),label+" signal effects")
	var q:=Basis(frame.camera_q)
	var mount:=Transform3D(q,frame.camera_p)*Transform3D(Basis(Vector3.RIGHT,deg_to_rad(v.tilt)),v.camera_position)
	expect(c.global_position.distance_to(mount.origin)<.00005,label+" delayed camera position")
	expect(c.global_basis.is_equal_approx(mount.basis),label+" mounting angle")
	var g=sim.glyphs
	var rect:=Vector2(g.anchor_right-g.anchor_left,g.anchor_bottom-g.anchor_top)
	expect(rect.is_equal_approx(crop) and is_equal_approx(g.anchor_left+g.anchor_right,1.)
			and is_equal_approx(g.anchor_top+g.anchor_bottom,1.),label+" OSD aligned to sensor")
	var material=feed.analog_glyphs if not v.hd and sim.pilot.video_fx else null
	expect(g.material==material,label+" OSD material")
	expect(g.visible==(sim.page=="flight" and sim.pilot.osd and not replay),label+" OSD visibility")


func live(label: String, expect_texture := true):
	check_camera(optics(),sim.state,false,label)
	expect(sim.fc.active and sim.fc.port==0 and not sim.radio_active,label+" offline firmware")
	expect(sim.core.osd_cells().size()==(53*20 if sim.spec.hd else 30*16),label+" firmware canvas")
	expect(sim.state.camera_lag==(28 if sim.spec.hd else 8),label+" parts delay")
	var image=sim.glyphs.texture
	if expect_texture and sim.pilot.osd:
		expect(image!=null and image.get_width()==(1280 if sim.spec.hd else 960) and image.get_height()==720,label+" OSD texture")
	else:
		expect(image==null,label+" clean glyph buffer")


func arm():
	fly(32)
	expect(sim.sampled.ready,"calibrated")
	Driver.press(KEY_F)
	fly(10)
	Driver.key(KEY_SPACE,true)
	fly(58)
	Driver.key(KEY_SPACE,false)
	expect(sim.state.armed and sim.state.tick==1000 and sim.state.p.y>.25,"powered takeoff")
	expect(sim.state.p.y>sim.state.camera_p.y+.001,"delayed vertical position")
	live("takeoff")


func record(slot: int):
	var hd:=slot==1
	if not hd:
		Driver.press(KEY_B)
		await hit("copy")
		expect(sim.saves.airframes.size()==2 and sim.saves.index==1,"independent second airframe")
	await hit("options")
	if hd:await hit("latency")
	else:await hit("format")
	expect(sim.page=="options" and sim.spec.hd==hd and sim.pilot.latency and not sim.pilot.custom_delay,"parts and sensor")
	for i in (6 if hd else 5):Driver.press(KEY_BRACKETRIGHT if hd else KEY_BRACKETLEFT)
	for i in (5 if hd else 6):Driver.press(KEY_EQUAL if hd else KEY_MINUS)
	views[slot]=optics()
	expect(views[slot].tilt==(31 if hd else 15) and views[slot].fov==(128 if hd else 100),"per-camera settings")
	await hit("home")
	await hit("launch")
	expect(sim.page=="flight" and p.journal.valid and p.live.view==views[slot],"launch view")
	if not failures.is_empty():return
	arm()
	Driver.key(KEY_E,true)
	fly(18)
	Driver.key(KEY_E,false)
	Driver.key(KEY_W,true)
	fly(12)
	Driver.key(KEY_W,false)
	endpoints[slot]=sim.state.duplicate(true)
	expect(absf(sim.state.q.dot(sim.state.camera_q))<.9999999,"delayed attitude differs from instantaneous")
	live("moving")
	Driver.press(KEY_J)
	expect(sim.page=="pause" and p.panel=="view" and p.live==p.tape,"review current")
	check_camera(views[slot],p.frame,true,"current")
	await hit("dvr/save")
	expect(p.saved_slot==slot,"saved "+p.message)
	remember(CLIP%slot)
	remember(sim.saves.directory().path_join("controller.eeprom"))
	print("OPTICS clip ",slot," FOV ",views[slot].fov," tilt ",views[slot].tilt," lag ",sim.state.camera_lag,
			" ms delay displacement ",sim.state.p.distance_to(sim.state.camera_p)," m")
	await hit("dvr/back")
	await hit("home")


func read_clip(slot: int):
	var before:=settings()
	var frozen:Dictionary=sim.core.telemetry().duplicate(true)
	var v:Dictionary=views[slot]
	expect(v.hd!=sim.spec.hd,"opposite chain")
	await hit("dvr/open/%d"%slot)
	expect(p.panel=="view" and p.saved_slot==slot and p.tape.view==v,"read captured sensor and mount")
	if not failures.is_empty():return
	check_camera(v,p.frame,true,"clip start")
	Driver.press(KEY_SPACE)
	p.process(.025)
	Driver.press(KEY_SPACE)
	expect(absf(p.tape.cursor_ms-25.)<.001,"interpolated playback")
	check_camera(v,p.frame,true,"between samples")
	Driver.press(KEY_END)
	var end:Dictionary=endpoints[slot]
	expect(p.frame.tick==end.tick and p.frame.camera_p==end.camera_p and p.frame.camera_q==end.camera_q,"retained delayed pose")
	check_camera(v,end,true,"clip end")
	Driver.press(KEY_BRACKETRIGHT)
	Driver.press(KEY_MINUS)
	expect(settings()==before and sim.core.telemetry()==frozen,"clip shortcuts cannot alter aircraft or tune")
	expect(not p.can_retry() and not p.can_save(),"saved tape read-only")


func check_link(label: String, station: Vector3):
	var feed=sim.feed
	expect(feed.eye==station and absf(feed.time-sim.flight_clock)<.00001,label+" receiver origin and time")
	var count:=floorf(fmod(feed.time,360.)*(60. if sim.spec.hd else 50.))
	var frame=feed.optics.get_shader_parameter("frame_id")
	var loss=feed.optics.get_shader_parameter("interference")
	print("OPTICS ",label," frame ",frame," expected ",count," link ",loss," internal ",feed.loss)
	expect(frame==count and absf(loss-feed.loss)<.00001,label+" shader clock and interference")
	if not sim.spec.hd:
		expect(absf(feed.analog_glyphs.get_shader_parameter("loss")-feed.loss)<.00001,label+" analog interference")


func from_hangar(slot:int):
	var before:=settings()
	await hit("practice")
	await read_clip(slot)
	if not failures.is_empty():return
	await hit("dvr/spot")
	expect(p.bank.list_spots().size()==slot,"spot from other sensor "+p.message)
	remember(SPOT%slot)
	await hit("dvr/back")
	expect(sim.page=="home" and not sim.feed.visible and not sim.glyphs.visible,"restored preview")
	expect(sim.camera.keep_aspect==Camera3D.KEEP_HEIGHT and is_equal_approx(sim.camera.fov,48.),"Northbank preview angle")
	expect(settings()==before,"preserved settings after hangar review")
	await hit("practice")
	await hit("dvr/spots")
	await hit("dvr/open/%d"%slot)
	expect(sim.page=="flight" and p.spot_slot==slot and sim.state.tick==0 and not sim.state.armed,"cold spot")
	expect(p.live.pad_id=="" and p.live.view==optics() and p.journal.valid,"spot adopts current camera")
	expect(sim.feed.eye==sim.state.p+Vector3.UP*1.58,"receiver over new spot")
	check_link("spot",sim.feed.eye)
	live("launch spot",false)


func from_pause(slot: int):
	var before:=settings()
	var state:Dictionary=sim.state.duplicate(true)
	var image=sim.glyphs.texture
	var elapsed:float=sim.feed.time
	var active=p.live
	Driver.press(KEY_J)
	await hit("dvr/library")
	await read_clip(slot)
	if not failures.is_empty():return
	if slot==1:
		await hit("dvr/back")
	else:
		await hit("dvr/library")
		await hit("dvr/close")
	expect(sim.page=="pause" and p.panel=="" and sim.pending_hold,"restored pause")
	live("pause")
	expect(p.live==active and p.live.view==optics() and p.journal.valid,"original live view still retryable")
	expect(sim.feed.time==elapsed and sim.glyphs.texture==image and settings()==before,"retained settings and OSD")
	Driver.press(KEY_ESCAPE)
	fly(34)
	expect(sim.state==state and sim.core.telemetry()==state and sim.pending_hold and sim.sampled.ready,"held on resume")
	live("return to flight")
	Driver.press(KEY_F)
	fly(58)
	expect(sim.state.tick==2000 and sim.state.armed,"second half of attempt")
	live("new input")


func retry(station: Vector3, branch: Dictionary):
	var before:=settings()
	Driver.press(KEY_J)
	Driver.press(KEY_LEFT)
	expect(p.can_retry() and p.frame.tick==branch.tick,"one second back")
	await hit("dvr/retry")
	for i in 1000:
		if p.panel!="retry":break
		p.process(.01)
	expect(p.journal.ready and not p.failed and p.panel=="" and sim.page=="pause","retry completed "+p.journal.error)
	expect(sim.state==branch and sim.core.telemetry()==branch and sim.pending_hold,"exact restored delayed state")
	expect(p.live.view==optics() and p.live.start_tick==branch.tick,"branch sensor")
	if not failures.is_empty():return
	check_link("retry",station)
	expect(sim.feed.loss==0. and sim.feed.time==branch.tick*.001,"discarded future interference")
	live("retry",false)
	Driver.press(KEY_ESCAPE)
	fly(34)
	expect(sim.state==branch and sim.pending_hold and sim.sampled.ready and settings()==before,"held branch and profile")
	check_link("held",station)
	live("held branch",false)
	Driver.press(KEY_F)
	fly(8)
	expect(sim.state.armed and sim.state.tick==branch.tick+80,"new input from branch")
	check_link("resumed",station)
	live("resumed branch")
	Driver.press(KEY_ESCAPE)
	await hit("home")


func cross(slot:int):
	expect(optics()==views[3-slot],"active aircraft")
	await from_hangar(slot)
	if not failures.is_empty():return
	# Move only the virtual receiver for one attempt. The other uses the
	# real launch position. Neither should follow the aircraft on retry.
	if slot==1:sim.feed.eye+=Vector3(121.,7.,-29.)
	var station:Vector3=sim.feed.eye
	arm()
	var branch:Dictionary=sim.state.duplicate(true)
	Driver.key(KEY_E,true)
	fly(12)
	Driver.key(KEY_E,false)
	fly(30)
	if slot==1:expect(sim.feed.loss>.01,"synthetic receiver exercises link loss")
	check_link("original",station)
	await from_pause(slot)
	if failures.is_empty():await retry(station,branch)


func clean_view():
	# Switch off the presentation options and change the active analog lens
	# mid-flight. Previous, saved, and live recordings now have three views.
	Driver.press(KEY_B)
	await hit("bike+")
	await hit("options")
	for id in ["lens","video_fx","osd"]:await hit(id)
	expect(not sim.pilot.lens and not sim.pilot.video_fx and not sim.pilot.osd,"clean view in settings")
	await hit("home")
	await hit("launch")
	arm()
	if not failures.is_empty():return
	var prior=p.live
	Driver.press(KEY_BRACKETRIGHT)
	Driver.press(KEY_EQUAL)
	fly(20)
	var updated:=optics()
	expect(updated.tilt==16 and updated.fov==102 and not updated.hd,"live lens adjustment")
	expect(p.live.view==updated and p.live.start_tick==1000 and not p.journal.valid,"new camera segment")
	expect(p.recent==prior and prior.view==views[2],"earlier segment retained original settings")
	live("clean flight")
	Driver.press(KEY_J)
	Driver.press(KEY_HOME)
	expect(not p.can_retry() and not p.can_ghost(),"partial segment excludes retry and ghost")
	check_camera(updated,p.frame,true,"new segment")
	await hit("dvr/library")
	await hit("dvr/previous")
	expect(p.tape==prior,"previous segment selected")
	check_camera(views[2],p.frame,true,"previous segment")
	await hit("dvr/library")
	await read_clip(1)
	if not failures.is_empty():return
	Driver.press(KEY_ESCAPE)
	Driver.press(KEY_ESCAPE)
	fly(34)
	expect(sim.pending_hold and optics()==updated,"restored modified camera")
	live("clean return")
	Driver.press(KEY_R)
	expect(p.journal.valid and p.live.view==updated and not sim.pending_hold,"cold reset adopted optics")
	live("clean reset",false)
	fly(32)
	live("clean reset settled")
	Driver.press(KEY_ESCAPE)
	await hit("home")
	await hit("options")
	await hit("osd")
	await hit("home")
	await hit("launch")
	fly(32)
	expect(sim.pilot.osd and not sim.pilot.video_fx and not sim.pilot.lens,"OSD independent of signal effects")
	live("analog without effects")
	Driver.press(KEY_ESCAPE)
	await hit("home")


func exercise():
	await record(1)
	if not failures.is_empty():return
	await record(2)
	if not failures.is_empty():return
	expect(views[1].camera_position.distance_to(views[2].camera_position)>.0001,"distinct physical offsets")
	await cross(1)
	if not failures.is_empty():return
	Driver.press(KEY_B)
	await hit("bike-")
	await hit("home")
	await cross(2)
	if not failures.is_empty():return
	await clean_view()


func run(g):
	sim=g
	p=sim.practice
	sim.set_process(false)
	expect(sim.auto_mode and not sim.radio_active and sim.pilot.input=="keys","synthetic keyboard")
	expect(sim.fc.active and sim.fc.port==0,"virtual firmware offline")
	if failures.is_empty():await exercise()
	for path in saved:
		expect(FileAccess.get_sha256(path)==saved[path],"preserved "+path.get_file())
	sim._stop_sound()
	sim.player.stream=null
	await sim.get_tree().create_timer(.15).timeout
	print("KILN_OPTICS ",checks," checks ","PASS" if failures.is_empty() else "FAIL")
	end(sim)
