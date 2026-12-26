extends "res://SetupTest.gd"

# Refuse a reused hangar before Main restores or seeds any aircraft.
func fresh(sim):
	if sim.headless or not isolated(sim):return false
	for suffix in ["",".bak",".new",".bak.new"]:
		if FileAccess.file_exists(Profiles.FILE+suffix):return false
	return not DirAccess.dir_exists_absolute("user://aircraft")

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
	timing(sim)
	await replay(sim)
	sim.action("options")
	sim.action("latency")
	sim.action("home")
	await free_flight(sim)
	print("KILN_DELAY ",checks," checks ",("PASS" if failures.is_empty() else "FAIL"))
	end(sim)
