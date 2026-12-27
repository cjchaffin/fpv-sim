# Run through tests/radio/integration.py. Only its private build has the fixture action.
extends SceneTree
const Main = preload("res://Main.gd")
const Profiles = preload("res://Profiles.gd")
var g
var passed=0
var failed=[]
func _initialize() -> void:
	call_deferred("exercise")

func isolated():
	var path=OS.get_user_data_dir().replace("\\","/")
	var fixture=OS.get_environment("KILN_RADIO_ROOT").replace("\\","/")
	if path!=fixture or path.get_file()!="RadioQAFixture" or DisplayServer.get_name()!="headless":return false
	return not DirAccess.dir_exists_absolute("user://aircraft") and not FileAccess.file_exists(Profiles.FILE) and not FileAccess.file_exists(Profiles.FILE+".bak")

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

# Deliberate presses queued between the same two flight samples. These are
# separate key-down/up events, distinct from a key held through OS repeat.
func burst(count):
	for i in count:tap(KEY_F)

# Synthetic packet layout is X Y Z R U V and a button mask. The scenario uses
# inverted Z throttle, R yaw, inverted Y pitch, X roll and U as an arm switch.
func sample(data, slot=0, online=1):
	g.rx=g.core.receiver("fixture",str(online)+" "+data,slot)

func unplug_after(reads):
	# The packet injection itself performs one native read. Leave the UI's
	# cached status alone so only the next actual device poll can see loss.
	g.core.receiver("fixture","1 0 0 1 0 1 0 0 "+str(reads+1),0)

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
	for count in [2,3]:
		burst(count)
		frames(24)
		expect(not g.sampled.armed and not g.state.armed and g.sampled.ready,"ignore "+str(count)+" queued arm presses")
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
	burst(2)
	frames(12)
	expect(not g.state.armed and g.sampled.sticks.w==0,"multiple presses while armed still cut keyboard power")
	tap(KEY_R)
	expect(not g.state.armed and g.state.rpm==Vector4.ZERO and g.state.tick==0,"keyboard reset")
	frames(65)
	tap(KEY_F)
	var repeated=InputEventKey.new()
	repeated.pressed=true
	repeated.keycode=KEY_F
	repeated.echo=true
	g._input(repeated)
	frames(1)
	expect(g.sampled.armed,"one F edge with OS echo arms")
	tap(KEY_F)
	frames(12)
	expect(not g.sampled.armed and not g.state.armed,"next-sample F edge disarms")
	tap(KEY_ESCAPE)
	g.action("back")
	print("QA_KEYBOARD ",g.aircraft.controller," ",passed)

func click_button(id,fixture=true):
	# Use the actual hit boxes drawn for this step, including after an automatic capture.
	g.deck.queue_redraw()
	await process_frame
	await process_frame
	for target in g.deck.targets:
		if target[1]!=id:continue
		var event=InputEventMouseButton.new()
		if fixture:event.set_meta("kiln_fixture",true)
		event.position=target[0].get_center()
		event.button_index=MOUSE_BUTTON_LEFT
		event.pressed=true
		g._input(event)
		return
	expect(false,"missing radio button "+id)

func polls(n):
	for i in n:g._process(.01)

func check_center():
	var saved=g.pilot.radio
	var low="0 0 1 0 -1 0 0"
	hold(low)
	await click_button("center")
	expect(g.rx.checking and not g.rx.checked,"begin center check")
	tap(KEY_ENTER)
	polls(45)
	expect(g.rx.checking and not g.rx.calibrating and g.rx.center_time>0,"manual capture blocked during center test")
	g._notification(g.NOTIFICATION_APPLICATION_FOCUS_OUT)
	polls(225)
	g._notification(g.NOTIFICATION_APPLICATION_FOCUS_IN)
	expect(not g.rx.checking and not g.rx.checked and g.pilot.radio==saved,"focus cancels center check")
	hold("0 0 1 0 1 0 0")
	await click_button("center")
	expect(not g.rx.checking and not g.rx.checked and g.rx.center_hint.contains("OFF"),"center requires arm off")
	await click_button("center_cancel")
	hold(low)
	await click_button("center")
	sample(".011 0 1 0 -1 0 0")
	polls(210)
	expect(g.rx.checked and not g.rx.checking and g.rx.center_time==2.0,"center result ready")
	expect(g.rx.center_axes.x>.01 and g.rx.center_axes.x<.012 and is_equal_approx(g.rx.suggestion,.02),"unfiltered center peak and suggestion")
	tap(KEY_ENTER)
	expect(g.rx.checked and not g.rx.calibrating and g.rx.preset==saved and g.pilot.radio==saved,"suggestion leaves mapping unchanged")
	await click_button("center_apply")
	var reader=Profiles.new()
	expect(is_equal_approx(g.rx.deadband,.02) and g.rx.bound and g.rx.safe,"explicit center adjustment retains switch")
	expect(reader.restore() and reader.global_settings.radio==g.rx.preset and g.pilot.radio!=saved,"center adjustment persisted")
	hold(low)
	await click_button("center")
	polls(60)
	sample(low,0,0)
	polls(8)
	expect(not g.rx.connected and not g.rx.checked and not g.rx.checking,"disconnect cancels check")
	sample(low)
	g.action("scan")
	expect(g.rx.calibrated and g.radio_active and g.rx.bound and is_equal_approx(g.rx.deadband,.02),"restore new deadband after disconnect")

func check_receiver():
	var saved=g.pilot.radio
	g.open_menu("fc")
	await click_button("t/receiver")
	expect(g.fc.active and g.tuning.tab=="receiver" and not g.state.armed,"receiver on the virtual controller")
	for active in [false,true]:
		var values="1 -1 -1 1 1 0 0" if active else "-1 1 1 -1 -1 0 0"
		g.core.receiver("fixture","1 "+values,0)
		g.tuning.poll(.01)
		var want=Vector4.ONE if active else Vector4(-1.,-1.,-1.,0.)
		expect(g.rx.sticks==want and g.rx.on==active and g.rx.safe!=active and not g.state.armed,"receiver live sweep "+str(active))
	g.core.receiver("fixture","0 0 0 1 0 -1 0 0",0)
	g.tuning.poll(.01)
	expect(not g.rx.connected and not g.rx.calibrated and g.pilot.radio==saved,"receiver shows loss without changing profile")
	await click_button("t/rx/setup")
	expect(g.page=="radio","receiver link to setup")
	sample("0 0 1 0 -1 0 0")
	g.action("scan")
	expect(g.rx.calibrated and g.radio_active and g.rx.bound and g.rx.preset==saved,"receiver restores mapping")
	g.action("back")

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
	sample(steps[0])
	polls(230)
	expect(not g.rx.calibrating and g.rx.step==0,"preview does not start on its own")
	await click_button("calibrate")
	polls(210)
	sample(steps[1])
	polls(150)
	expect(g.rx.step==1 and g.rx.held>1.4,"partial hold before reset")
	await click_button("calibrate")
	expect(g.rx.calibrating and g.rx.step==0 and g.rx.held==0,"mouse reset clears draft and timer")
	# An extra centered auxiliary channel can mask low throttle on an unknown radio.
	sample(steps[2])
	polls(220)
	sample(steps[1])
	polls(225)
	expect(g.rx.step==0 and g.rx.held==0,"off-center first movement requests center again")
	for i in 9:
		sample(steps[i])
		polls(200)
		expect(g.rx.step==i and g.rx.held>1.9 and not g.rx.calibrated,"waiting for two seconds "+str(i))
		g._process(.01)
		if i<8:expect(g.rx.step==i+1 and g.rx.held==0 and not g.radio_active,"automatic stage "+str(i))
	expect(g.rx.calibrated and g.radio_active and g.pilot.input=="radio","wizard commit")
	var auto_save=Profiles.new()
	expect(auto_save.restore() and auto_save.global_settings.radio==g.rx.preset,"last hold saves without a click")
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
	await check_center()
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
	expect(not g.rx.calibrated and g.rx.step==1,"manual center")
	hold("0 0 -.55 0 -1 0 0")
	polls(215)
	expect(g.rx.step==1 and g.rx.held==0,"partial travel waits")
	tap(KEY_ENTER)
	expect(g.rx.step==2,"manual short travel fallback")
	await click_button("cancel")
	expect(g.rx.calibrated and g.rx.preset==saved and g.rx.bound and g.radio_active,"transactional mouse cancel")
	sample(steps[2])
	await click_button("calibrate")
	expect(not g.rx.calibrated and not g.radio_active and g.rx.calibrating,"saved profile suspended during center")
	polls(220)
	expect(g.rx.step==0 and g.rx.held==0,"known throttle at low stop cannot count as center")
	sample(steps[0])
	polls(155)
	g._notification(g.NOTIFICATION_APPLICATION_FOCUS_OUT)
	polls(220)
	g._notification(g.NOTIFICATION_APPLICATION_FOCUS_IN)
	expect(not g.rx.calibrating and g.rx.preset==saved and g.rx.bound,"no background captures")
	g.action("calibrate")
	polls(225)
	g.action("keys")
	polls(240)
	expect(not g.rx.calibrating and g.pilot.input=="keys" and g.pilot.radio==saved,"keyboard stops calibration")
	g.action("calibrate")
	polls(115)
	g.action("cycle")
	expect(not g.rx.calibrating and g.rx.held==0 and g.pilot.input=="keys","device change clears timer")
	g.action("scan")
	g.action("calibrate")
	polls(115)
	sample(steps[0],0,0)
	expect(not g.rx.connected and not g.rx.calibrating and g.pilot.radio==saved,"loss cancels draft")
	sample(steps[0])
	g.action("scan")
	g.action("use")
	g.action("calibrate")
	polls(210)
	g.action("back")
	expect(not g.rx.calibrating and g.radio_active and g.rx.preset==saved,"leaving setup restores prior profile")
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
	tap(KEY_F)
	frames(25)
	expect(g.sampled.ready and not g.sampled.armed and not g.state.armed,"F cannot arm a bound receiver")
	for count in [1,2,3]:
		sample("0 0 1 0 -1 0 0")
		frames(26)
		sample("0 0 1 0 1 0 0")
		burst(count)
		frames(12)
		expect(not g.sampled.armed and not g.state.armed,"switch veto with "+str(count)+" F presses")
	sample("0 0 1 0 0 0 0")
	frames(28)
	sample("0 0 1 0 1 0 0")
	frames(12)
	expect(not g.sampled.armed and not g.sampled.ready,"middle switch position does not satisfy OFF")
	sample("0 0 1 0 -1 0 0")
	frames(30)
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
	burst(2)
	frames(8)
	expect(not g.state.armed,"multiple F presses disarm bound radio")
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

func reconnect():
	sample("0 0 1 0 -1 0 0")
	g.action("radio")
	g.action("scan")
	expect(g.radio_active and g.rx.connected and g.rx.bound and g.rx.preset==g.pilot.radio,"explicit rescan restores saved receiver")
	g.action("back")

func transition_loss():
	for command in [KEY_ENTER,KEY_ESCAPE,KEY_R,"reset","resume"]:
		for reads in [0,1]:
			sample("0 0 1 0 -1 0 0")
			tap(KEY_ENTER)
			frames(45)
			sample("0 0 1 0 1 0 0")
			frames(20)
			expect(g.page=="flight" and g.state.armed,"armed before disconnect")
			tap(KEY_ESCAPE)
			var label=str(command)+" after "+str(reads)+" valid polls"
			var tick=g.state.tick
			var pose=g.state.p
			unplug_after(reads)
			if command is String:await click_button(command)
			else:tap(command)
			expect(g.page=="pause" and not g.radio_active and "reconnect" in g.note.to_lower(),"block "+label)
			expect(g.pending_hold and not g.player.playing and g.state.tick==tick and g.state.p==pose,"preserve frozen flight "+label)
			if reads==1:expect(not g.sampled.ok,"loss after fresh status "+label)
			sample("0 0 1 0 -1 0 0")
			tap(KEY_ENTER)
			tap(KEY_R)
			expect(g.page=="pause" and g.state.tick==tick and not g.radio_active,"replug needs rescan "+label)
			reconnect()
	for reads in [0,1,2]:
		var count=g.pilot.launches
		unplug_after(reads)
		tap(KEY_ENTER)
		expect(g.page=="radio" and g.pilot.launches==count and not g.player.playing,"failed launch poll "+str(reads))
		reconnect()
	# Reset from active flight can also precede the next normal frame.
	tap(KEY_ENTER)
	frames(30)
	var frozen=g.state.tick
	unplug_after(0)
	tap(KEY_R)
	expect(g.page=="pause" and g.state.tick==frozen and not g.radio_active,"freeze on loss during live reset")
	reconnect()
	print("QA_TRANSITION_LOSS ",g.aircraft.controller," ",passed)

func switch_controller():
	var previous=g.aircraft.controller
	g.action("fc")
	g.action("controller")
	expect(g.page=="fc" and g.aircraft.controller!=previous,"switch via the controller page")
	g.action("back")

func usb_modes():
	# The calibrated U axis remains ARM. Record the two ends of V for modes.
	var low="0 0 1 0 -1 -1 0"
	var high="0 0 1 0 -1 1 0"
	var arm_only=g.pilot.radio
	g.action("radio")
	hold(low)
	expect(g.rx.bound and g.rx.safe and not g.rx.mode_bound and g.rx.mode_us==0,"existing ARM-only preset")
	g.action("mode_low")
	expect(g.rx.ok and g.rx.mode_pending and not g.rx.mode_bound and g.pilot.radio==arm_only,"mode low is a draft")
	g._notification(g.NOTIFICATION_APPLICATION_FOCUS_OUT)
	expect(not g.rx.mode_pending and g.pilot.radio==arm_only,"focus loss cancels incomplete assignment")
	g._notification(g.NOTIFICATION_APPLICATION_FOCUS_IN)
	g.action("mode_low")
	g.action("back")
	expect(not g.rx.mode_pending and g.pilot.radio==arm_only,"leaving setup drops mode draft")
	g.action("radio")
	hold(low)
	g.action("mode_low")
	hold(high)
	var path=g.saves.file_path
	g.saves.file_path="user://missing-fixture-parent/invalid.json"
	g.action("mode_high")
	g.saves.file_path=path
	expect(not g.rx.mode_bound and g.rx.preset==arm_only and g.pilot.radio==arm_only,"failed mode save restores native and pilot assignments")
	hold(low)
	g.action("mode_low")
	hold(high)
	g.action("mode_high")
	var mapping=g.rx.mode_mapping
	var both=g.pilot.radio
	expect(g.rx.ok and g.rx.mode_bound and not g.rx.mode_pending and not mapping.is_empty(),"commit V as flight mode")
	expect(g.rx.bound and g.rx.safe and g.rx.mode_us==2000 and g.rx.preset==both and both!=arm_only,"independent ARM and mode bindings")
	hold(low)
	expect(g.rx.mode_us==1000 and g.rx.safe,"low endpoint keeps ARM off")
	g.action("back")
	for id in ["fc","t/modes","t/mode/angle/1500","t/mode/horizon/2000","t/save","back"]:
		g.action(id)
	expect(g.aircraft.mode_ranges=={"angle":1500,"horizon":2000},"aircraft mode ranges saved")
	await close()
	setup()
	sample(low)
	expect(g.radio_active and g.rx.bound and g.rx.mode_bound and g.rx.mode_mapping==mapping,"both USB switches survive restart")
	expect(g.rx.preset==both and g.pilot.radio==both and g.rx.mode_us==1000,"exact mode preset restored")
	tap(KEY_ENTER)
	frames(65)
	expect(g.page=="flight" and g.state.firmware and g.sampled.ready and not g.state.armed,"firmware launch waits for ARM")
	sample(high)
	frames(8)
	expect(not g.state.armed and g.aux_position==2000 and g.sampled.mode_us==2000,"mode switch alone cannot arm")
	for row in [[-1,1000,0,KEY_8],[0,1500,1,KEY_9],[1,2000,2,KEY_7]]:
		sample("0 0 1 0 1 "+str(row[0])+" 0")
		frames(12)
		var label=str(row[1])
		expect(g.sampled.bound and g.sampled.armed and g.state.armed,"mode leaves ARM on "+label)
		expect(g.sampled.mode_us==row[1] and g.aux_position==row[1] and g.state.modes==row[2],"firmware follows USB "+label)
		tap(row[3])
		# Check before the next poll could hide a keyboard override.
		expect(g.aux_position==row[1],"bound mode blocks keyboard "+label)
	sample(high)
	frames(8)
	expect(not g.state.armed and g.sampled.mode_us==2000,"ARM off leaves mode high")
	tap(KEY_ESCAPE)
	g.action("radio")
	hold(high)
	g.saves.file_path="user://missing-fixture-parent/invalid.json"
	g.action("mode_clear")
	g.saves.file_path=path
	expect(g.rx.mode_bound and g.rx.preset==both and g.pilot.radio==both,"failed clear leaves mode and ARM intact")
	g.action("mode_clear")
	expect(g.rx.ok and not g.rx.mode_bound and not g.rx.mode_pending and g.rx.mode_us==0,"clear mode switch")
	var saved=Profiles.new()
	expect(g.rx.bound and g.rx.safe and saved.restore() and saved.global_settings.radio==g.rx.preset and g.rx.preset!=both,"clear preserves ARM and persists")
	g.action("back")
	tap(KEY_ENTER)
	frames(65)
	sample("0 0 1 0 1 1 0")
	frames(12)
	expect(g.state.armed and g.sampled.mode_us==0 and g.state.modes==0,"cleared switch ignored on fresh launch")
	for row in [[KEY_8,1],[KEY_9,2],[KEY_7,0]]:
		tap(row[0])
		frames(8)
		expect(g.state.armed and g.state.modes==row[1],"mode key restored "+str(row[0]))
	sample(low)
	frames(8)
	tap(KEY_ESCAPE)
	g.action("back")
	print("QA_USB_MODES ",passed)

func exercise():
	if not isolated():
		push_error("Run only through the isolated radio integration harness.")
		quit(1)
		return
	setup()
	print("QA_USER ",OS.get_user_data_dir())
	launch_pads()
	keyboard()
	switch_controller()
	launch_pads()
	keyboard()
	var profile=await calibrate()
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
	await transition_loss()
	switch_controller()
	await check_receiver()
	radio_flight()
	await transition_loss()
	await usb_modes()
	await close()
	print("QA_RESULT ",passed," passed, defects ",failed)
	quit(0 if failed.is_empty() else 1)
