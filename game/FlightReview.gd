extends RefCounted

const Inspect=preload("res://Inspection.gd")
const Pilot=preload("res://PilotTest.gd")
const Setup=preload("res://SetupTest.gd")
var failures=[]
var count=0

func require(pass_test,why):
	count+=1
	if not pass_test:
		print("FAILED ",why)
		failures.append(why)
	return pass_test

func finish(sim):
	sim.set_process(false)
	sim.set_process_input(false)
	var handle=sim.playback.get_instance_id() if sim.playback else 0
	sim._stop_sound()
	sim.player.stream=null
	sim.core.controller("close","",0)
	# The mixer retires its queue on an independent audio clock. An elapsed
	# game timer can include the entire preceding screenshot stall.
	if handle:
		var deadline=Time.get_ticks_msec()+500
		while is_instance_id_valid(handle) and Time.get_ticks_msec()<deadline:
			await sim.get_tree().process_frame
		require(not is_instance_id_valid(handle),"released mixer queue")
	print("KILN_LINES ",count," checks ",("PASS" if failures.is_empty() else str(failures)))
	sim.get_tree().quit(0 if failures.is_empty() else 1)

func ready(sim):
	return require(Setup.new().isolated(sim) and sim.fc.active and sim.fc.srate.x==70 and sim.saves.airframes.size()==1,"fresh isolated flight data")

func test(sim):
	if not ready(sim):
		await finish(sim)
		return
	var setup=Setup.new()
	sim.action("fc")
	sim.action("t/rate_01+")
	sim.action("t/save")
	sim.action("options")
	sim.action("latency")
	sim.action("format")
	sim.action("tilt+")
	sim.action("bench")
	sim.select_part("battery","p1550")
	sim.action("home")
	require(sim.fc.active and sim.fc.srate.x==71 and not sim.spec.hd,"custom controller")
	Pilot.press(KEY_M)
	await Inspect.grab(sim,sim.out_dir,"select")
	if not require(sim.page=="map" and sim.map.chart!=null,"map opened"):
		await finish(sim)
		return
	sim.action("wind+")
	var pads=sim.site.meta.pads
	for i in pads.size():
		var point=sim.map.marker_pos(pads[i])
		for j in range(i):require(point.distance_to(sim.map.marker_pos(pads[j]))>34.,"pin separation")
		setup.click(sim,point)
		await sim.get_tree().process_frame
		await RenderingServer.frame_post_draw
		require(sim.pad_index==i and sim.pilot.pad==pads[i][0],"select pad "+pads[i][0])
		if pads[i][0] in ["cooling","dispatch","switchyard"]:
			await Inspect.grab(sim,sim.out_dir,"select-"+pads[i][0])
	Pilot.press(KEY_DOWN)
	require(sim.pad_index==0,"wrap pads")
	var original=sim.saves.active().duplicate(true)
	var prior_mass=sim.spec.grams
	var globals=sim.pilot.duplicate(true)
	var path=sim.saves.directory().path_join("controller.eeprom")
	var digest=FileAccess.get_sha256(path)
	var stop=sim.demo
	sim.set_process(false)
	for i in stop.RUNS.size():
		await sim.get_tree().process_frame
		await RenderingServer.frame_post_draw
		for target in sim.deck.targets:
			if target[1]=="play/"+str(i):
				setup.click(sim,target[0].get_center())
				break
		if not require(sim.page=="demo" and not stop.closed,"play map flight"):
			await finish(sim)
			return
		require(sim.fc.port==0 and sim.fc.srate.x==70 and sim.spec.grams==670 and sim.spec.hd,"isolated stock controller")
		require(sim.pilot.latency==false and sim.pilot.sticks,"undelayed flight")
		require(not sim.pilot.video_fx,"guide starts with a clear feed")
		stop.advance_to(800)
		Pilot.press(KEY_SPACE)
		var held=sim.state.tick
		Pilot.press(KEY_B)
		require(sim.pilot.video_fx and sim.feed.optics.get_shader_parameter("signal") and sim.state.tick==held,"preview signal without advancing")
		Pilot.press(KEY_B)
		require(not sim.pilot.video_fx and not sim.feed.optics.get_shader_parameter("signal") and sim.saves.global_settings==globals,"clear feed without changing pilot preferences")
		stop.process(.1)
		require(held==sim.state.tick and stop.paused,"pause")
		if i==0:
			sim.deck.queue_redraw()
			await Inspect.grab(sim,sim.out_dir,"replay-paused")
		Pilot.press(KEY_SPACE)
		Pilot.press(KEY_TAB)
		stop.process(.08)
		require(sim.state.tick==held+40,"half speed")
		Pilot.press(KEY_TAB)
		Pilot.press(KEY_R)
		require(sim.state.tick==0 and sim.state.v.length()<.001 and sim.state.drops==0,"restart")
		var tag=["hall","tower","dispatch"][i]
		var captures=[[2900,5400,9000,11000,13200],[3000,6200,9500,12000,14000],
			[2100,4560,6600,10400,13250,15100,18100,21500]][i]
		for t in captures+[stop.run.DURATION_MS]:
			while stop.tick<t and not stop.frozen:
				stop.advance_to(mini(t,stop.tick+47))
			require(sim.state.tick==t and sim.state.drops==0 and sim.state.contacts==0 and stop.problem=="","clean replay to %d"%t)
			await Inspect.grab(sim,sim.out_dir,tag+"-"+str(t))
		require(stop.frozen and not sim.player.playing,"end with motion and sound stopped")
		Pilot.press(KEY_ESCAPE)
		require(sim.page=="map" and not sim.state.armed and stop.closed,"return disarmed")
		require(sim.aircraft==original and sim.pilot==globals and not sim.spec.hd and sim.fc.srate.x==71,"pilot restored exactly")
		require(not digest.is_empty() and FileAccess.get_sha256(path)==digest,"EEPROM unchanged")
	for i in stop.RUNS.size():
		Pilot.press(KEY_1+i)
		require(sim.page=="demo" and stop.index==i and stop.tick==0,"number key starts the matching route")
		Pilot.press(KEY_ESCAPE)
		require(sim.page=="map" and sim.aircraft==original and sim.pilot==globals,"shortcut return preserves hangar")
	sim.action("play/1")
	stop.advance_to(6900)
	Pilot.press(KEY_ENTER)
	print("HANDOFF ",sim.page,"  ",sim.pilot.pad,"  ",sim.spec.grams," g vs initial ",prior_mass," g  ticks ",sim.state.tick,"  armed ",sim.state.armed)
	require(sim.page=="flight" and sim.pilot.pad=="cooling" and sim.spec.grams==prior_mass and sim.aircraft==original and sim.fc.srate.x==71 and not sim.state.armed and sim.state.tick==0,"fly it on custom craft")
	sim.set_process(true)
	await Inspect.grab(sim,sim.out_dir,"take-over")
	await boundary(sim)
	await finish(sim)

func boundary(sim):
	sim.set_process(false)
	var pad=sim.site.point(sim.site.meta.pads[sim.pad_index],2)
	sim.core.reset(Vector3(238,48,90),-1.57)
	for i in 65:sim.core.tick(.01,Vector4.ZERO,false,false)
	# As in normal flight, Betaflight needs the low throttle arming interval.
	for i in 15:sim.core.tick(.01,Vector4.ZERO,true,false)
	for i in 20:sim.core.tick(.01,Vector4(0,0,0,.26),true,false)
	sim.state=sim.core.telemetry()
	sim.lifting=true
	sim.sampled.sticks=Vector4(0,0,0,.26)
	sim.note=""
	var t=Time.get_ticks_usec()
	sim.render_flight(.016,t,t)
	require(sim.state.armed and sim.Boundary.cue(sim.state.p,sim.state.v).begins_with("EAST"),"warning while still flying")
	sim.deck.queue_redraw()
	await Inspect.grab(sim,sim.out_dir,"edge")
	sim.sampled.sticks=Vector4.ZERO
	for p in [Vector3(256,40,0),Vector3(0,184,0),Vector3(0,40,-256)]:
		sim.core.reset(p,0.)
		sim.state=sim.core.telemetry()
		t=Time.get_ticks_usec()
		sim.render_flight(.016,t,t)
		require(not sim.state.armed and sim.state.tick==0 and sim.state.p.distance_to(pad)<.05 and sim.state.v.length()<.001 and sim.note.begins_with("Outside"),"outside returns to selected pad")
	sim.deck.queue_redraw()
	await Inspect.grab(sim,sim.out_dir,"edge-reset")

func summary(samples):
	var order=samples.duplicate()
	order.sort()
	var sum_us=0.
	var over=[0,0,0]
	for n in order:
		sum_us+=n
		if n>16667:over[0]+=1
		if n>33333:over[1]+=1
		if n>50000:over[2]+=1
	var result={"frames":order.size(),"fps":snappedf(order.size()*1000000./sum_us,.1),"max_ms":order[-1]*.001,"over16_67":over[0],"over33_33":over[1],"over50":over[2]}
	for p in [50,95,99]:
		result["p"+str(p)+"_ms"]=order[ceili(p*order.size()*.01)-1]*.001
	return result

func benchmark(sim):
	if not ready(sim):
		await finish(sim)
		return
	var quality=2 if "--ultra" in sim.args else (0 if "--low" in sim.args else 1)
	sim.pilot.quality=quality
	sim.pilot.limit=0 if "--uncapped" in sim.args else 165
	sim.apply_display()
	# Let the window manager establish the actual drawable size first.
	for n in 8:await sim.get_tree().process_frame
	await RenderingServer.frame_post_draw
	# Texture.get_size() includes the canvas transform on a stretched
	# viewport. Inspect an actual readback outside the timed loops.
	var measurement={"version":sim.BUILD,"resolution":str(sim.get_viewport().get_texture().get_image().get_size()),
		"sky":"night" if sim.site.daylight<0 else sim.Day.CODES[sim.site.daylight],
		"gpu":RenderingServer.get_video_adapter_name(),"quality":["low","high","ultra"][quality],
		"audio":AudioServer.get_driver_name(),"cpu":OS.get_processor_name(),"limit":Engine.max_fps,
		"seed":sim.site.meta.seed,"triangles":sim.site.tri_count,"location":sim.World.KEYS[sim.location],"runs":[]}
	measurement.bench_us=Time.get_ticks_usec()
	print("KILN_BENCH ",JSON.stringify(measurement))
	sim.navigate("map")
	var state=sim.demo
	require(sim.map.routes.size()=={"Estuary":6,"Northbank":3,"Hearth":0,"Glasshouse":0,"Overpass":0}.get(measurement.location,2),"complete location itinerary")
	for mode in sim.map.routes.size():
		sim.action("play/"+str(mode))
		if not require(sim.page=="demo","benchmark launched"):break
		# Warm first-person resources without writes, clipboard or screenshots.
		for frame in 65:await sim.get_tree().process_frame
		state.restart()
		var samples=PackedInt64Array()
		var frame_end_ticks=PackedInt64Array()
		var previous=0
		var skips=0
		var start_tick=0
		var first_us=0
		var counters={}
		var stalls=0
		var then=Time.get_ticks_usec()
		var watchdog=maxi(45_000_000,state.run.DURATION_MS*1000+30_000_000)
		while not state.frozen and Time.get_ticks_usec()-then<watchdog:
			await sim.get_tree().process_frame
			var now=Time.get_ticks_usec()
			if state.tick>=650:
				if previous:
					samples.append(now-previous)
					frame_end_ticks.append(state.tick)
					if now-previous>100000:stalls+=1
				else:
					start_tick=state.tick
					first_us=now
					skips=sim.audio_skips()
					counters=sim.profile.duplicate()
				previous=now
		require(state.frozen and state.problem=="" and sim.state.tick==state.run.DURATION_MS,"complete route")
		if not require(samples.size()>25,"enough frames"):break
		var row=summary(samples)
		row.sample_begin_us=first_us
		row.route=state.run.PAD
		row.drawable=str(sim.get_viewport().get_texture().get_image().get_size())
		row.window=str(sim.get_window().size)
		row.scale=sim.get_viewport().scaling_3d_scale
		require(row.drawable==measurement.resolution,"constant drawable")
		require(row.window==row.drawable,"native resolution")
		row.skips=sim.audio_skips()-skips
		row.sim_drops=sim.state.drops
		row.start_tick=start_tick
		row.clamped_us=state.clamped_us
		row.over100=stalls
		row.final_m=str(sim.state.p)
		if row.route in ["Estuary/airfield","Estuary/gardens"]:
			# Vector3 text near 1,900 m can discard the final tenths of a
			# millimetre. Retain the measured float components on these rows.
			var position:Vector3=sim.state.p
			row.final_m="(%.7f, %.7f, %.7f)"%[position.x,position.y,position.z]
		row.contacts=sim.state.contacts
		row.ticks=sim.state.tick
		row.work_us={}
		for key in counters:row.work_us[key]=sim.profile[key]-counters[key]
		print("ROUTE ",JSON.stringify(row))
		require(row.sim_drops==0 and row.contacts==0 and row.over100==0 and row.clamped_us==0,"controller completion with no clamps or contacts")
		row.frame_us=Array(samples)
		row.frame_end_ticks=Array(frame_end_ticks)
		if row.route=="Estuary/foundry":
			# Start each quay after rolling out of the previous turn.
			row.segments=[{"id":"copper_span","end_tick":23300},
				{"id":"fan_bridge","end_tick":43800},
				{"id":"beacon_lock","end_tick":64300},
				{"id":"tide_lift","end_tick":84800},
				{"id":"return","end_tick":row.ticks}]
		elif row.route=="Estuary/loft":
			row.segments=[{"id":"outbound","end_tick":9600},
				{"id":"reversal","end_tick":15600},
				{"id":"inbound","end_tick":22100},
				{"id":"return","end_tick":row.ticks}]
		elif row.route=="Estuary/beacon":
			row.segments=[{"id":"north_turn","end_tick":20435},
				{"id":"southbound","end_tick":49413},
				{"id":"south_turn","end_tick":55604},
				{"id":"northbound","end_tick":85752},
				{"id":"return","end_tick":row.ticks}]
		elif row.route=="Estuary/drydock":
			row.segments=[{"id":"northbound","end_tick":74543},
				{"id":"pier_turn","end_tick":83218},
				{"id":"southbound","end_tick":155046},
				{"id":"return","end_tick":row.ticks}]
		elif row.route in ["Estuary/airfield","Estuary/gardens"]:
			# First crossing of the departure landmark, map centre and
			# opposite landmark, followed by the turn back to the quay.
			var north=row.route=="Estuary/airfield"
			row.segments=[{"id":"departure","end_tick":18406 if north else 21013},
				{"id":"first_half","end_tick":79639 if north else 80296},
				{"id":"second_half","end_tick":133572 if north else 134721},
				{"id":"arrival","end_tick":row.ticks}]
		measurement.runs.append(row)
		state.leave()
	measurement.checks=count
	measurement.failures=failures
	var out=FileAccess.open(sim.out_dir.path_join("benchmark.json"),FileAccess.WRITE)
	out.store_string(JSON.stringify(measurement))
	out.close()
	await finish(sim)
