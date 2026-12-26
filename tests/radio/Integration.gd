# Run through tests/radio/integration.py. Only its private build has the fixture action.
extends SceneTree
const Main = preload("res://Main.gd")
const Profiles = preload("res://Profiles.gd")
var g
var passed=0
var failed=[]
func _initialize() -> void:
	call_deferred("exercise")

func expect(ok,label):
	if ok:passed+=1
	else:failed.append(label);print("QA_FAIL ",label)

func key(k, pressed):
	var e=InputEventKey.new()
	e.keycode=k
	e.physical_keycode=k
	e.pressed=pressed
	Input.parse_input_event(e)
	Input.flush_buffered_events()

func tap(k):
	key(k,true)
	key(k,false)

# Synthetic packet layout is X Y Z R U V and a button mask. The scenario uses
# inverted Z throttle, R yaw, inverted Y pitch, X roll and U as an arm switch.
func sample(data, slot=0, online=1):
	g.rx=g.core.receiver("fixture",str(online)+" "+data,slot)

func hold(data, slot=0):
	sample(data,slot)
	for i in 7:g._process(.01)

func frames(n):
	for i in n:
		if g.page!="flight":break
		g.flight(.01)

func setup():
	g=Main.new()
	root.add_child(g)
	g.set_process(false)
	g.auto_mode=false
	expect(g.page=="home","home")
	expect(g.rx.count==2 and g.rx.connected,"two receivers available")

func close():
	# The test launches and resets several flights in a single frame. Allow
	# the mix thread to retire generator references before freeing the game.
	g.player.stop()
	g.playback=null
	g.player.stream=null
	await create_timer(.12).timeout
	g.saves.store()
	g.core.controller("close","",0)
	root.remove_child(g)
	g.free()
	await create_timer(.16).timeout

func launch_pads():
	var original_osd=g.pilot.osd
	g.pilot.osd=false
	g.action("keys")
	for i in g.site.meta.pads.size():
		var label=str(g.site.meta.pads[g.pad_index][0])+" "+g.aircraft.controller
		tap(KEY_ENTER)
		var start=g.state.p
		expect(g.state.tick==0 and not g.state.armed and g.page=="flight",label+" reset")
		frames(65)
		var rest=g.state.p
		expect(g.sampled.ready and rest.distance_to(start)<.09,label+" stable on pad")
		tap(KEY_F)
		frames(12)
		expect(g.state.armed,label+" arms")
		key(KEY_SPACE,true)
		frames(54)
		key(KEY_SPACE,false)
		expect(g.state.p.y>rest.y+.5 and g.state.contacts==0,label+" lifts clear")
		tap(KEY_R)
		expect(g.state.p.distance_to(start)<.0001 and g.state.rpm==Vector4.ZERO and not g.state.armed,label+" returns to pad")
		tap(KEY_ESCAPE)
		g.action("back")
		tap(KEY_RIGHT)
	g.pilot.osd=original_osd
	print("QA_PADS ",g.aircraft.controller," ",g.site.meta.pads.size()," ",passed)

func keyboard():
	g.action("keys")
	g.action("back")
	tap(KEY_ENTER)
	frames(70)
	expect(g.page=="flight" and g.sampled.ready,"keyboard centered")
	key(KEY_SPACE,true)
	tap(KEY_F)
	frames(22)
	expect(not g.state.armed,"held throttle blocks arm")
	key(KEY_SPACE,false)
	frames(35)
	tap(KEY_F)
	frames(14)
	expect(g.state.armed,"keyboard armed")
	key(KEY_SPACE,true)
	frames(50)
	key(KEY_SPACE,false)
	frames(8)
	expect(g.state.p.y>.20 and abs(g.sampled.sticks.w-g.hovering)<.001,"lift and autothrottle")
	key(KEY_X,true)
	frames(9)
	expect(g.sampled.sticks.w==0 and g.state.armed,"cut without disarm")
	key(KEY_X,false)
	frames(4)
	expect(abs(g.sampled.sticks.w-g.hovering)<.001,"cut release")
	g._notification(g.NOTIFICATION_APPLICATION_FOCUS_OUT)
	expect(g.page=="pause","focus pause")
	var frozen=g.state.tick
	var sent=g.audio_frames
	g._notification(g.NOTIFICATION_APPLICATION_FOCUS_IN)
	tap(KEY_ESCAPE)
	frames(34)
	expect(g.pending_hold and g.state.tick==frozen and not g.sampled.armed and g.sampled.ready,"keyboard focus resume waits for arm")
	expect(not g.player.playing and g.audio_frames==sent,"no stale RPM audio while waiting to rearm")
	tap(KEY_F)
	frames(10)
	expect(g.state.tick>frozen and g.state.armed,"keyboard rearm")
	expect(g.player.playing and g.audio_frames>sent,"audio restarts after rearm")
	tap(KEY_F)
	frames(12)
	expect(not g.state.armed and g.sampled.sticks.w==0,"keyboard power off")
	tap(KEY_R)
	expect(not g.state.armed and g.state.rpm==Vector4.ZERO and g.state.tick==0,"keyboard reset")
	frames(65)
	tap(KEY_F)
	frames(1)
	expect(g.sampled.armed,"first F edge arms")
	tap(KEY_F)
	frames(12)
	expect(not g.sampled.armed and not g.state.armed,"next-sample F edge disarms")
	tap(KEY_ESCAPE)
	g.action("back")
	print("QA_KEYBOARD ",g.aircraft.controller," ",passed)

func calibrate():
	tap(KEY_R)
	expect(g.page=="radio","R to radio")
	g.action("scan")
	g.action("cycle")
	expect(g.rx.name.ends_with("2"),"select next device")
	g.action("cycle")
	expect(g.rx.name.ends_with("1"),"wrap selection")
	var steps=[
		"0 0 0 0 -1 0 0",
		"0 0 -1 0 -1 0 0",
		"0 0 1 0 -1 0 0",
		"0 0 1 1 -1 0 0",
		"0 0 1 -1 -1 0 0",
		"0 -1 1 0 -1 0 0",
		"0 1 1 0 -1 0 0",
		"1 0 1 0 -1 0 0",
		"-1 0 1 0 -1 0 0"
	]
	for i in 9:
		hold(steps[i])
		tap(KEY_ENTER)
		if i<8:expect(g.rx.step==i+1 and not g.rx.calibrated,"wizard stage "+str(i))
	expect(g.rx.calibrated and g.radio_active and g.pilot.input=="radio","wizard commit")
	hold("1 -1 -1 1 -1 0 0")
	expect(g.rx.sticks==Vector4.ONE,"normalized sign and endpoints")
	hold("0 0 1 0 -1 0 0")
	expect(g.rx.sticks==Vector4.ZERO,"neutral and low")
	g.action("dead+")
	expect(abs(g.rx.deadband-.03)<.001,"deadband adjustment")
	g.action("off")
	hold("0 0 1 0 1 0 0")
	g.action("bind")
	expect(g.rx.bound and g.rx.on and not g.rx.safe and g.rx.ok,"auxiliary axis binding")
	hold("0 0 1 0 0 0 0")
	expect(g.rx.bound and not g.rx.on and not g.rx.safe,"three-position switch mid")
	hold("0 0 1 0 -1 0 0")
	expect(g.rx.bound and not g.rx.on and g.rx.safe,"three-position switch off")
	var saved=g.pilot.radio
	var reader=Profiles.new()
	expect(reader.restore() and reader.global_settings.radio==saved and reader.global_settings.input=="radio","disk persistence")
	g.action("keys")
	g.rx=g.core.receiver("load",saved,0)
	g.action("bind")
	expect(not g.rx.ok,"missing OFF reference rejected")
	expect(g.pilot.input=="keys","rejected bind does not silently select radio")
	g.action("keys")
	hold("-1 -1 -1 1 1 0 0")
	g.action("capture")
	expect(not g.rx.ok,"invalid center rejected")
	expect(g.pilot.input=="keys","rejected center does not silently select radio")
	g.action("use")
	g.action("cycle")
	g._process(.01)
	expect(not g.rx.calibrated and not g.radio_active,"no fallback to different radio")
	g.action("scan")
	expect(g.rx.calibrated and g.radio_active and g.rx.bound and g.rx.preset==saved,"rescan exact receiver/profile")
	hold("0 0 0 0 -1 0 0")
	tap(KEY_ENTER)
	expect(not g.rx.calibrated and g.rx.step==1,"recalibrate")
	g.action("cancel")
	expect(g.rx.calibrated and g.rx.preset==saved and g.rx.bound,"transactional cancel")
	g.action("back")
	print("QA_CALIBRATED ",g.rx.mapping," ",passed)
	return saved

func radio_flight():
	sample("0 0 1 0 1 0 0")
	tap(KEY_ENTER)
	frames(65)
	expect(g.page=="flight" and not g.state.armed and not g.sampled.ready,"held arm switch cannot launch")
	sample("0 0 1 0 -1 0 0")
	frames(33)
	expect(g.sampled.ready,"switch low ready")
	sample("0 0 1 0 1 0 0")
	frames(12)
	expect(g.state.armed,"switch rising edge arms")
	sample("0 0 .18 0 1 0 0")
	frames(54)
	expect(g.state.p.y>.3 and abs(g.sampled.sticks.w-.41)<.001,"radio power direct")
	g._notification(g.NOTIFICATION_APPLICATION_FOCUS_OUT)
	var frozen=g.state.tick
	expect(g.page=="pause","focus loss freezes radio")
	g._notification(g.NOTIFICATION_APPLICATION_FOCUS_IN)
	tap(KEY_ENTER)
	frames(40)
	expect(g.page=="flight" and g.pending_hold and g.state.tick==frozen,"held switch pause interlock")
	sample("0 0 1 0 -1 0 0")
	frames(25)
	expect(g.sampled.ready and g.state.tick==frozen,"radio rearm awaiting switch")
	sample("0 0 1 0 1 0 0")
	frames(8)
	expect(g.state.armed and g.state.tick>frozen,"radio resumes only on rising edge")
	tap(KEY_F)
	frames(8)
	expect(not g.state.armed,"F disarms bound radio")
	frames(35)
	expect(not g.state.armed,"switch stuck on after emergency disarm")
	sample("0 0 1 0 -1 0 0")
	frames(25)
	sample("0 0 1 0 1 0 0")
	frames(12)
	expect(g.state.armed,"switch relaunch")
	sample("0 0 1 0 1 0 0",0,0)
	frames(1)
	expect(g.page=='pause' and not g.radio_active and g.pilot.input=='radio',"disconnect freezes selected radio")
	frozen=g.state.tick
	tap(KEY_R)
	expect(g.page=="pause" and g.state.tick==frozen,"guarded reset after loss")
	tap(KEY_ESCAPE)
	expect(g.page=="pause" and g.state.tick==frozen,"guarded resume after loss")
	g.action("radio")
	g.action("scan")
	expect(g.rx.count==1 and not g.radio_active,"remaining device cannot replace saved receiver")
	sample("0 0 1 0 -1 0 0")
	g.action("scan")
	expect(g.rx.count==2 and g.rx.calibrated and g.radio_active,"explicit rescan restores only saved receiver")
	g.action("back")
	tap(KEY_ENTER)
	frames(26)
	expect(g.sampled.ready and not g.state.armed,"rescan low switch remains disarmed")
	tap(KEY_ESCAPE)
	g.action("back")
	print("QA_RADIO_FLIGHT ",passed)

func exercise():
	if OS.get_user_data_dir().get_file() != "RadioQAFixture" or DisplayServer.get_name() != "headless":
		push_error("Run only through the isolated radio integration harness.")
		quit(1)
		return
	setup()
	print("QA_USER ",OS.get_user_data_dir())
	launch_pads()
	keyboard()
	g.action("controller")
	launch_pads()
	keyboard()
	var profile=calibrate()
	await close()
	setup()
	expect(g.rx.calibrated and g.radio_active and g.pilot.radio==profile and g.rx.bound,"new game object restored profile")
	print("QA_RESTORED ",g.rx.mapping," rates ",g.aircraft.rates," center ",g.aircraft.center," expo ",g.aircraft.expo)
	expect(g.aircraft.rates==[70,70,56] and g.aircraft.expo==[25,25,20],"controller rates persisted")
	var launches=g.pilot.launches
	g.core.receiver("fixture","0 0 0 1 0 -1 0 0",0)
	tap(KEY_ENTER)
	expect(g.page=="radio" and not g.radio_active and g.pilot.launches==launches,"unplug while in hangar blocks launch")
	sample("0 0 1 0 -1 0 0")
	g.action("scan")
	g.action("back")
	radio_flight()
	g.action("controller")
	radio_flight()
	await close()
	print("QA_RESULT ",passed," passed, defects ",failed)
	quit(0 if failed.is_empty() else 1)
