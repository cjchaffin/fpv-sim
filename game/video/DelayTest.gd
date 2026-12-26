extends "res://SetupTest.gd"

# Refuse a reused hangar before Main restores or seeds any aircraft.
func fresh(sim):
	if sim.headless or not isolated(sim):return false
	for suffix in ["",".bak",".new",".bak.new"]:
		if FileAccess.file_exists(Profiles.FILE+suffix):return false
	return not DirAccess.dir_exists_absolute("user://aircraft")

func hit(sim,id):
	for target in sim.deck.targets:
		if target[1]==id:
			click(sim,target[0].get_center())
			return
	expect(false,"missing control "+id)

func shot(sim,tag):
	sim.deck.queue_redraw()
	await sim.get_tree().process_frame
	await RenderingServer.frame_post_draw
	await Inspect.grab(sim,sim.out_dir,tag)

func flight_state(s):
	return [s.p,s.q,s.v,s.rates,s.rpm,s.motor,s.volts,s.mah,s.armed,s.contacts,s.drops]

# Record the entire dive up to the catch one tick at a time. The reference
# does not call past_pose or assume constant velocity. Check every frame.
func timing(sim):
	sim.navigate("map")
	sim.demo.begin(1)
	var demo=sim.demo
	var core=sim.core
	var stop=12240
	var ref=[]
	for t in range(stop+1):
		if t>0 and not demo.run.advance(core,t-1,t):
			expect(false,"reference stopped at %d"%t)
			demo.leave()
			return
		ref.append(flight_state(core.telemetry()))
	var frames=0
	var irregular=[3,7,17,5,33,13,15,41,11,54,4,9]
	for ms in [0,15,25,35,55,120]:
		var spec=sim.spec.duplicate()
		spec.camera_lag=ms
		core.configure(spec)
		for hz in [30,60,120,144,0]:
			demo.restart()
			sim._stop_sound()
			var first=0
			var frame=0
			var tag="%d ms / %d Hz"%[ms,hz] if hz else "%d ms / irregular"%ms
			while first<stop:
				var last=roundi((frame+1)*1000./hz) if hz else first+irregular[frame%irregular.size()]
				last=mini(stop,last)
				if not demo.run.advance(core,first,last):break
				var s=core.telemetry()
				var past=ref[maxi(0,last-ms)]
				expect(s.tick==last and flight_state(s)==ref[last],"flight %d / "%last+tag)
				expect(s.camera_p==past[0] and s.camera_q==past[1],"camera %d / "%last+tag)
				if not failures.is_empty():break
				first=last
				frame+=1
			frames+=frame
			expect(first==stop and sim.core.telemetry().drops==0,"continuous "+tag)
			if not failures.is_empty():
				demo.leave()
				return
			for n in 121:
				var pose=core.past_pose(n)
				var sample=ref[stop-n]
				expect(pose.origin==sample[0] and pose.basis.is_equal_approx(Basis(sample[1])),"history %d / "%n+tag)
	print("DELAY_MATRIX 6 delays x 5 simulated schedules, ",frames," frames, 121 final poses per run")
	demo.leave()

# Shifting the stick events by hand must produce the same response as the
# input queue. Arm/disarm times stay fixed in both versions.
func sticks(sim):
	var core=sim.core
	for ms in [0,1,4,35,120]:
		var baseline=[]
		for queued in [false,true]:
			var spec=sim.spec.duplicate()
			spec.control_lag=ms if queued else 0
			core.configure(spec)
			core.reset(Vector3(0,45,0),0.)
			for t in 980:
				# Disarm discards queued samples, even if the delayed pulse
				# would still be high. Disarmed channels are live for the FC.
				var at=t if queued or t<300 or t>=800 else t-ms
				var keys=Vector4(.45,0,0,.42) if at>=480 and at<730 else Vector4.ZERO
				core.tick(.001,keys,t>=300 and t<800,false)
				var s=core.telemetry()
				# A reboot after an unrelated maneuver can leave subnormal
				# float32 setpoints. Compare every normal value exactly.
				var target=s.target
				for axis in 3:
					if absf(target[axis])<1.17549435e-38:target[axis]=0.
				var point=[s.p,s.q,s.rpm,s.motor,target,s.armed]
				if queued:expect(point==baseline[t],"shifted input %d at %d"%[ms,t])
				else:baseline.append(point)
				if t==799:expect(s.armed and s.rpm.length()>0,"armed before cut")
				if t==800:expect(not s.armed,"disarm bypass")
	sim.rebuild()

func replay(sim):
	sim.action("map")
	sim.demo.begin(2)
	sim.demo.advance_to(4590)
	Driver.press(KEY_L)
	sim._process(.05)
	expect(sim.inspection and sim.demo.tick==4590 and sim.demo.paused,"frozen in viewer")
	await shot(sim,"dispatch")
	var view=sim.inspection
	expect(view.age==35 and view.samples.size()==121,"full history")
	var current=sim.core.past_pose(0)
	var past=sim.core.past_pose(view.age)
	var rotation=current.basis.get_rotation_quaternion().angle_to(past.basis.get_rotation_quaternion())
	expect(is_equal_approx(view.distance(view.age),current.origin.distance_to(past.origin)),"separation")
	expect(absf(view.angle(view.age)-rad_to_deg(rotation))<.001,"rotation")
	Driver.press(KEY_V)
	Driver.press(KEY_TAB)
	expect(view.mode==2 and sim.camera.position.is_equal_approx(current*sim.spec.camera_position),"swap camera")
	Driver.press(KEY_ESCAPE)
	expect(sim.page=="demo" and sim.demo.paused and sim.feed.visible,"back to replay")
	sim.demo.play_pause()
	sim.demo.advance_to(sim.demo.run.DURATION_MS-10)
	Driver.press(KEY_L)
	Driver.press(KEY_SPACE)
	expect(sim.demo.frozen and sim.state.tick==sim.demo.run.DURATION_MS,"step stops at last tick")
	Driver.press(KEY_SPACE)
	expect(sim.demo.frozen,"no restart while inspecting")
	Driver.press(KEY_L)
	Driver.press(KEY_ESCAPE)

func free_flight(sim):
	var delay=sim.spec.camera_lag
	sim.launch()
	expect(sim.state.camera_lag==delay and sim.state.control_lag==sim.spec.control_lag,"delays applied")
	Driver.press(KEY_L)
	expect(sim.inspection.age==0 and sim.inspection.samples.size()==1,"no pre-launch samples")
	await shot(sim,"at-reset")
	Driver.press(KEY_ESCAPE)
	await shot(sim,"pause")
	hit(sim,"delay/inspect")
	expect(sim.page=="pause" and sim.inspection!=null,"pause button")
	Driver.press(KEY_EQUAL)
	expect(sim.inspection.age==0,"cannot look before launch")
	Driver.press(KEY_L)
	sim.resume()
	for i in 45:sim.flight(.01)
	Driver.press(KEY_F)
	for i in 16:sim.flight(.01)
	Driver.key(KEY_SPACE,true)
	for i in 70:sim.flight(.01)
	Driver.key(KEY_SPACE,false)
	expect(sim.state.armed and sim.state.p.y>sim.state.camera_p.y,"delayed flight")
	var held=sim.state.tick
	Driver.press(KEY_L)
	sim._process(.05)
	expect(sim.page=="pause" and sim.pending_hold and sim.inspection.age==delay,"frozen in flight")
	await shot(sim,"free")
	sim._notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	sim._process(.05)
	sim._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	expect(sim.inspection!=null and sim.state.tick==held and sim.pending_hold,"focus cannot restart flight")
	Driver.press(KEY_SPACE)
	Driver.press(KEY_ESCAPE)
	expect(sim.page=="pause" and sim.state.tick==held and sim.pending_hold,"free flight cannot step")
	sim.pilot.input="radio"
	sim.radio_active=false
	sim.resume()
	expect(sim.page=="pause" and sim.state.tick==held,"missing radio blocks resume")
	sim.pilot.input="keys"
	sim.resume()
	for i in 40:sim.flight(.01)
	expect(sim.pending_hold and sim.state.tick==held and sim.sampled.ready,"manual rearm required")
	Driver.press(KEY_F)
	for i in 20:sim.flight(.01)
	expect(not sim.pending_hold and sim.state.armed and sim.state.tick>held,"rearmed")
	Driver.press(KEY_R)
	expect(sim.state.tick==0 and not sim.state.armed and sim.state.p==sim.core.past_pose(120).origin,"reset history")
	sim._stop_sound()

func run(sim):
	if not sim.fc.active or sim.saves.airframes.size()!=1:
		expect(false,"new isolated firmware profile required")
		end(sim)
		return
	sim.set_process(false)
	expect(not sim.pilot.latency and sim.spec.camera_lag==0 and sim.spec.control_lag==0,"opt in")
	var old=Profiles.new()
	old._load({"options":{"latency":true},"airframes":old.airframes})
	expect(sim.Delay.values(old.global_settings,sim.spec)==Vector2i(28,0),"old delay means parts")
	old=Profiles.new()
	old._load({"options":{"latency":true,"custom_delay":true,"input_ms":999,"video_ms":-2},"airframes":old.airframes})
	expect(sim.Delay.values(old.global_settings,sim.spec)==Vector2i(0,120),"saved limits")
	timing(sim)
	sticks(sim)
	sim.action("options")
	await shot(sim,"options")
	hit(sim,"delay/open")
	expect(sim.page=="delay","open delay")
	await shot(sim,"off")
	hit(sim,"delay/watch/0")
	expect(sim.inspection and sim.inspection.age==35,"example while off")
	Driver.press(KEY_ESCAPE)
	expect(sim.page=="delay" and not sim.pilot.latency and sim.spec.camera_lag==0,"preview leaves delay off")
	await RenderingServer.frame_post_draw
	hit(sim,"delay/video/120")
	sim.action("delay/video/+")
	expect(sim.spec.camera_lag==120 and sim.spec.control_lag==0,"manual video limit")
	sim.action("delay/input/120")
	sim.action("delay/input/+")
	expect(sim.spec.control_lag==120 and sim.spec.camera_lag==120,"manual input limit")
	sim.action("delay/off")
	hit(sim,"delay/parts")
	expect(sim.spec.camera_lag==28,"HD parts")
	Driver.press(KEY_ESCAPE)
	expect(sim.page=="options" and sim.deck.targets.is_empty(),"back clears lab buttons")
	sim.action("format")
	expect(sim.spec.camera_lag==8,"analog parts")
	sim.select_part("radio","generic")
	expect(sim.spec.control_lag==4,"buffered input profile")
	sim.select_part("radio","usb")
	sim.action("format")
	Driver.press(KEY_L)
	expect(sim.page=="delay","lab shortcut")
	await shot(sim,"parts")
	hit(sim,"delay/video/35")
	await shot(sim,"custom")
	hit(sim,"delay/input/4")
	sim.action("delay/input/+")
	expect(sim.spec.control_lag==5 and sim.spec.camera_lag==35,"one ms input step")
	sim.action("delay/input/-")
	sim.action("delay/off")
	expect(sim.spec.control_lag==0 and sim.spec.camera_lag==0,"off")
	sim.action("delay/custom")
	Driver.press(KEY_ESCAPE)
	sim.action("latency")
	expect(not sim.pilot.latency and sim.spec.camera_lag==0 and sim.spec.control_lag==0,"settings toggle off")
	sim.action("latency")
	expect(sim.spec.camera_lag==35 and sim.spec.control_lag==4,"settings toggle restores custom")
	Driver.press(KEY_L)
	var loaded=Profiles.new()
	expect(loaded.restore() and sim.Delay.values(loaded.global_settings,sim.spec)==Vector2i(35,4),"saved delays")
	await shot(sim,"split")
	var before=sim.pilot.duplicate(true)
	var path=sim.saves.directory().path_join("controller.eeprom")
	var digest=FileAccess.get_sha256(path)
	for i in sim.Delay.CUES.size():
		if i>0:await RenderingServer.frame_post_draw
		hit(sim,"delay/watch/"+str(i))
		if not sim.inspection:
			expect(false,"stock preview opened")
			end(sim)
			return
		var view=sim.inspection
		var tick=sim.state.tick
		var cue=sim.Delay.CUES[i]
		expect(sim.demo.index==cue[0] and tick==cue[1] and sim.demo.paused,"cue")
		expect(view.age==35 and sim.state.control_lag==0 and sim.state.camera_lag==0,"unmodified tape")
		expect(view.distance(0)==0. and view.angle(0)<.001,"zero reference")
		expect(view.models[1].get_child_count()>0 and view.models[1].get_child(0).mesh==view.models[0].get_child(0).mesh,"shared geometry")
		await shot(sim,"cue-"+str(i))
		print("DELAY_CUE ",tick," ",sim.state.v.length()*3.6," km/h, 35 ms ",view.distance(35)," m ",view.angle(35)," deg")
		if i==0:
			var observer=sim.camera.global_transform
			Driver.press(KEY_TAB)
			expect(view.span()==120 and view.models.size()>=4,"extended trail")
			await shot(sim,"tower-wide")
			Driver.press(KEY_TAB)
			await RenderingServer.frame_post_draw
			hit(sim,"age/15")
			await shot(sim,"tower-15")
			Driver.press(KEY_RIGHT)
			expect(view.age==25 and sim.camera.global_transform.is_equal_approx(observer),"same observer")
			await shot(sim,"tower-25")
			hit(sim,"age/55")
			await shot(sim,"tower-55")
			hit(sim,"view/1")
			await shot(sim,"delayed")
			var pose=sim.core.past_pose(55)
			expect(sim.camera.position.is_equal_approx(pose*sim.spec.camera_position),"delayed lens")
			Driver.press(KEY_V)
			await shot(sim,"current")
			var now=sim.camera.global_transform
			expect(now.origin.is_equal_approx(sim.core.past_pose(0)*sim.spec.camera_position),"current lens")
			Driver.press(KEY_TAB)
			expect(view.mode==1 and sim.camera.position.is_equal_approx(pose*sim.spec.camera_position),"compare with delay")
			Driver.press(KEY_TAB)
			expect(view.mode==2 and sim.camera.global_transform.is_equal_approx(now),"compare with now")
			expect(sim.state.tick==tick and not sim.player.playing,"inspection held still")
			var prior=sim.core.past_pose(0)
			Driver.press(KEY_SPACE)
			expect(sim.demo.paused and sim.state.tick==tick+55 and sim.core.past_pose(55)==prior,"one interval")
			Driver.press(KEY_MINUS)
			expect(view.age==54,"one millisecond earlier")
			Driver.press(KEY_EQUAL)
			expect(view.age==55,"one millisecond later")
		Driver.press(KEY_ESCAPE)
		expect(sim.page=="delay" and not sim.inspection and sim.pilot==before,"back to lab")
		expect(not digest.is_empty() and FileAccess.get_sha256(path)==digest,"controller intact")
	await replay(sim)
	await free_flight(sim)
	print("KILN_DELAY ",checks," checks ",("PASS" if failures.is_empty() else "FAIL"))
	end(sim)
