extends SceneTree
## External NB4 integration checks. Run in a new profile with the Windows
## virtual controller or an isolated host. No hardware or live endpoints.
var h
var d
var p
var s
var pref
var touch
var failures := 0
var checks := 0
var snapshots := 0
var total_samples := 0

func _init():
	call_deferred("run")

func check(ok: bool,why: String):
	checks += 1
	if not ok:
		failures += 1
		if failures<30:printerr("NB4_FAIL ",why)

func press(key: String):
	if not d.widgets.has(key):
		check(false,"missing "+key+" on "+d.tab)
		return
	var b: Button = d.widgets[key]
	check(not b.disabled,"enabled "+key+" in "+d.tab)
	if not b.disabled:b.pressed.emit()

func time(n: int,ms:=10):
	for j in n:
		h.last = Time.get_ticks_usec()-ms*1000
		h._process(float(ms)*.001)

func settings():
	check(d.tab=="home" and pref.key()=="freestyle5" and pref.pad==0,"home and defaults")
	press("next")
	check(h.site.pad_index==1,"next pad")
	press("prev")
	check(h.site.pad_index==0,"original pad")
	press("tab_view")
	check(h.camera.keep_aspect==Camera3D.KEEP_HEIGHT and h.camera.fov==92.,"flown lens")
	press("windows")
	check(h.camera.keep_aspect==Camera3D.KEEP_WIDTH and h.camera.fov==118. and pref.view().tilt==25,"desktop lens")
	press("angle_more")
	press("fov_less")
	press("volume_more")
	press("sticks")
	press("osd")
	check(h.camera.fov==116. and pref.view().tilt==26 and h.rotors.volume==70 and pref.show_sticks and not pref.osd,"camera, volume and OSD")
	press("osd")
	press("legacy")
	press("tab_wind")
	press("wind_more")
	press("bearing_more")
	press("gust_more")
	press("hold")
	press("tab_home")
	press("touch")
	var data: Dictionary = p.instruments()
	check(data.hold and data.wind.length()>.99 and data.gust==1.,"wind and infinite battery reach plant")
	time(42)
	touch.tap(0)
	time(22)
	check(h.status.begins_with("ARMED") and h.rotors.produced>0,"OSD and sound connected")
	var samples: PackedVector2Array = p.audio(2400,48000,true)
	var energy := 0.
	for lr in samples:
		energy += lr.length_squared()
		check(lr.is_finite() and lr.abs().x<1. and lr.abs().y<1.,"bounded audio")
	total_samples += samples.size()
	check(energy>0. and samples.size()==2400 and p.audio(-1,48000,true).is_empty(),"motor synth")
	touch.finger(2,h.sticks.centers[0]+Vector2.DOWN*h.sticks.radius*.18)
	time(25)
	check(p.instruments().soc==1. and h.pose.y>.18,"charge held during lift")
	touch.finger(2,h.sticks.centers[0],false)
	touch.tap(2)
	check(d.tab=="pause" and not h.rotors.playing and not h.sticks.armed,"pause mutes")
	press("menu")
	press("tab_wind")
	press("drain")
	press("clear")
	press("tab_aircraft")
	for i in [0,2,3,1]:
		press("air"+str(i))
		var spec: Dictionary = pref.Fleet.Parts.spec(pref.Fleet.parts(pref.key()))
		check(p.instruments().wind==Vector3.ZERO and p.instruments().gust==0. and not p.instruments().hold,"calm")
		check(pref.aircraft==i and is_equal_approx(spec.mass_kg,p.instruments().mass),"preset mass "+str(i))
		check(p.tune(false)==pref.stock(i),"stock preset reached firmware "+str(i))
		for n in 11:
			check(h.site.select(p,n),"pad clearance %d / %d"%[i,n])
		h.site.select(p,0)
		for mode in 3:
			press("mode"+str(mode))
			check(p.restart() and p.level(pref.mode),"mode applied")
			for k in 4:p.advance(100,Vector4.ZERO,false)
			for k in 3:p.advance(100,Vector4.ZERO,true)
			check(p.instruments().armed and p.instruments().mode==mode,"virtual mode %d / %d"%[i,mode])
			check(not p.configure({},pref.factory,Vector3.ZERO,0.,false),"no live tune")
			var cmd := Vector4(0,0,0,.5)
			for k in 4:p.advance(100,cmd,true)
			var moved: Array = p.advance(50,cmd,true)
			check(moved.size()==9 and moved[0].y>.18,"powered lift %d / %d"%[i,mode])
			check(p.instruments().soc<1.,"pack drains")
			p.restart()
		print("NB4_PLANT ",pref.key()," ",p.instruments().mass," kg modes 0 1 2")
	press("mode0")
	press("tune")
	var before: PackedInt32Array = p.tune(false)
	for j in 3:
		press("axis"+str(j))
		for k in 7:press("set"+str(k)+"_more")
	check(p.tune(false)==before,"edits staged")
	press("apply")
	var after: PackedInt32Array = p.tune(false)
	for i in 21:check(after[i]==before[i]+1,"tune readback "+str(i))
	press("store")
	press("tune")
	press("stock")
	press("apply")
	check(p.tune(false)==before,"stock restored")
	press("load")
	check(p.tune(false)==after,"load saved aircraft")
	press("tune")
	press("stock")
	press("apply")
	check(p.tune(false)==before,"stock restored again")
	check(not p.level(30) and not p.configure({},PackedInt32Array(),Vector3.ZERO,0.,false),"invalid tune")
	press("tab_home")
	print("NB4_SETTINGS checks=",checks," errors=",failures," audio_samples=",total_samples)

func recording():
	press("touch")
	time(44)
	touch.tap(0)
	time(20)
	touch.finger(4,h.sticks.centers[0]+Vector2.DOWN*h.sticks.radius*.10)
	time(48)
	touch.finger(4,h.sticks.centers[0],false)
	check(h.sticks.armed and h.pose.y>.7 and s.live.has_armed(),"recorded takeoff")
	var first: int = h.elapsed
	var origin: Vector3 = h.pose
	time(20)
	touch.tap(2)
	check(d.tab=="pause" and s.live.count>50,"live freeze")
	press("mark")
	check(s.spots.list_spots().size()==1,"save flight spot "+s.error)
	press("review")
	check(d.tab=="viewer" and s.can_retry(),"open live viewer")
	s.seek(first)
	check(h.pose.distance_to(origin)<.0001,"seek pose")
	press("play")
	d.update_view(.04)
	check(s.viewer.cursor_ms>first,"play")
	press("play")
	for k in 4:press("speed")
	press("play")
	d.update_view(.02)
	check(s.viewer.cursor_ms<first+40.,"reverse")
	press("play")
	press("save")
	var saved = s.library.open(1)
	check(saved and saved.has_armed() and saved.sample(first).p.distance_to(origin)<.0001,"save KVR")
	s.seek(first)
	press("retry")
	for j in 300:
		if not s.rebuilding:break
		d.update_view(.016)
	check(h.need_edge and not h.sticks.armed and h.sticks.paused and not s.rebuilding and h.elapsed==first and h.pose.distance_to(origin)<.001,"retry match "+s.error)
	if d.tab=="retry":d.update_view(.016)
	press("resume")
	time(11)
	check(h.pose.distance_to(origin)<.001 and not h.sticks.armed,"retry needs new arm")
	touch.tap(0)
	time(3)
	check(h.sticks.armed and h.elapsed>first and p.instruments().armed,"return to live flight")
	touch.tap(2)
	press("menu")
	press("tab_practice")
	press("kind1")
	press("watch")
	check(not s.can_retry(),"saved clip stays read only")
	press("ghost")
	check(s.ghost_on and d.tab=="home","select ghost "+s.error)
	press("touch")
	time(46)
	touch.tap(0)
	time(25)
	check(s.ghost_on and s.ghost.running,"ghost starts with arm "+s.ghost.status)
	time(33)
	check(s.ghost.display_ms>=0 or s.ghost.distance_m>=0.,"ghost timeline "+s.ghost.status)
	touch.tap(2)
	press("menu")
	press("tab_practice")
	press("kind2")
	press("flyspot")
	check(s.spot_number==1 and d.tab=="home","load checked spot "+s.error)
	press("touch")
	var spawn: Vector3 = h.pose
	time(50)
	touch.tap(1)
	check(h.pose==spawn and not h.sticks.armed,"custom spot reset")
	h.open_hangar("practice")
	press("kind2")
	press("erase")
	press("erase")
	check(s.spots.list_spots().is_empty() and s.spot.is_empty() and h.site.pad_index==pref.pad,"remove spot")
	press("kind1")
	press("erase")
	press("erase")
	check(s.library.list_recordings().is_empty(),"remove clip")
	print("NB4_PRACTICE checks=",checks," errors=",failures," rewind_ms=",first)

func race():
	press("tab_race")
	press("touch")
	check(s.racing and s.countdown() and d.tab=="","race opened")
	var a := Vector3(3.,4.5,49.)
	var b := Vector3(3.,4.5,47.)
	check(p.sweep(a,b,.02)>=0,"solid post")
	check(p.sweep(Vector3(0,4.5,49),Vector3(0,4.5,47),.02)==-1.,"clear opening")
	touch.tap(0)
	time(20)
	check(not h.sticks.armed and s.countdown(),"countdown block")
	time(295)
	time(40)
	touch.tap(0)
	time(20)
	check(h.sticks.armed and not s.countdown(),"race arm")
	touch.finger(1,h.sticks.centers[0]+Vector2.DOWN*h.sticks.radius*.10)
	time(30)
	touch.finger(1,h.sticks.centers[0],false)
	var t = s.loop
	check(t.state==s.Loop.State.RACING and not t.lap_started and not p.instruments().hold,"race state")
	# Test the actual Windows crossing/records pipeline with synthetic plane
	# segments. These are not presented as a flown lap or a stick recording.
	for j in 25:
		var i := j%8
		var gate: Dictionary = s.circuit.gates[i]
		var basis: Dictionary = s.Course.gate_basis(gate)
		var pos: Vector3 = gate.position
		if gate.type=="flag":pos+=basis.right*2.*s.Course.flag_outside_sign(s.circuit.gates,i,true)
		var f: Vector3 = basis.forward
		var reverse: Dictionary = t.check_gate_crossing(gate,pos+f,pos-f,-f)
		check(not reverse.forward,"reverse excluded "+str(j))
		t.step(.10,pos-f,-f,false,null,false)
		var event: Dictionary = t.step(.10,pos+f,f,true,s.live,true)
		check(event.passed==i,"gate "+str(j)+" got "+str(event))
	check(t.state==s.Loop.State.FINISHED and t.lap_times_ms.size()==3 and t.is_new_pb,"three laps and PB")
	check(not s.pb().is_empty() and s.pb().laps==3,"PB read back")
	check(s.Loop.load_pb_ghost("Northbank",s.circuit.id,pref.key())!=null,"race tape saved")
	h.pause_session("finish")
	check(d.tab=="finish","finish summary")
	press("reset")
	check(s.racing and s.ghost_on and s.countdown(),"Race Again loads the new PB")
	h.open_hangar("race")
	check(not s.racing and p.sweep(a,b,.02)==-1.,"no invisible post in free flight")
	press("touch")
	check(s.racing and s.ghost_on,"PB ghost on next launch")
	time(345)
	touch.tap(0)
	time(30)
	check(h.telemetry.armed,"touch race active")
	h._notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	check(h.initialized and h.sticks.paused and not h.sticks.armed and not s.racing and h.deck.tab=="home","race interruption safe")
	h._notification(Node.NOTIFICATION_APPLICATION_RESUMED)
	check(h.initialized and not h.telemetry.armed and h.sticks.paused and not h.need_edge,"resume into hangar")
	print("NB4_RACE checks=",checks," errors=",failures," synthetic crossings 25")

func run():
	h = load("res://main.tscn").instantiate()
	root.add_child(h)
	h.set_process(false)
	if not h.initialized:
		printerr("NB4_FAIL ",h.status)
		quit(2)
		return
	d = h.deck
	p = h.pilot
	pref = h.prefs
	s = h.session
	touch = preload("res://check.gd").new()
	touch.scene = h
	settings()
	if failures==0:recording()
	if failures==0:race()
	touch.scene = null
	print("NB4_CHECKS checks=",checks," failures=",failures)
	p = null
	quit(mini(failures,99))
