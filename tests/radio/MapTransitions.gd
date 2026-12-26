# Run via tests/radio/MapTransitions.py using the same real pages, synthetic
# receiver and isolated profile as Integration.gd. Never open a browser.
extends "res://Integration.gd"

const OFF="0 0 1 0 -1 0 0"
const ON="0 0 1 0 1 0 0"

func redraw():
	g.deck.queue_redraw()
	await process_frame
	await process_frame

func target(id):
	for t in g.deck.targets:
		if t[1]==id:return t[0].get_center()
	expect(false,"missing target "+id)
	return Vector2(-1,-1)

func click(pos):
	var event=InputEventMouseButton.new()
	event.button_index=MOUSE_BUTTON_LEFT
	event.pressed=true
	event.position=pos
	g._input(event)

func focus(active):
	g._notification(g.NOTIFICATION_APPLICATION_FOCUS_IN if active else g.NOTIFICATION_APPLICATION_FOCUS_OUT)

func link_closed():
	return g.fc.port==0 and g.core.firmware_state().port==0 and g.tuning.app.url.is_empty() and not g.tuning.app._server.is_listening()

func start_link(missing=false):
	# The editor's QA path locates the copied, digest-verified App bundle.
	# Use normal manual input mode again before any focus change.
	g.out_dir=ProjectSettings.globalize_path("res://").get_base_dir().get_base_dir().path_join("empty/qa" if missing else "qa")
	g.auto_mode=true
	g.action("t/plug")
	g.auto_mode=false

func check_link():
	g.action("fc")
	g.action("t/app")
	start_link(true)
	expect(link_closed() and "missing" in g.tuning.last_error.to_lower(),"missing companion leaves no listener")
	print("MAP_LINK missing bundle ",g.tuning.last_error)
	for port in [5761,53761]:
		var occupied=TCPServer.new()
		expect(occupied.listen(port,"127.0.0.1")==OK,"reserve test port "+str(port))
		start_link()
		polls(3)
		expect(link_closed() and not g.tuning.last_error.is_empty(),"busy port leaves no partial link "+str(port))
		print("MAP_LINK busy ",port," ",g.tuning.last_error)
		if not link_closed():g.tuning.stop_link()
		occupied.stop()
	await redraw()
	var count=g.saves.airframes.size()
	var clean=target("t/clean")
	start_link()
	click(clean)
	expect(g.saves.airframes.size()==count,"obsolete clean-copy target cannot interrupt active link")
	expect(g.fc.port==5761 and g.tuning.last_error=="" and g.tuning.app._server.is_listening(),"both verified bundle listeners running")
	if g.fc.port==0:
		print("MAP_LINK unexpected start error ",g.tuning.last_error)
		g.action("back")
		return
	await redraw()
	var unplug=target("t/plug")
	var here=target("fc")
	var client=WebSocketPeer.new()
	expect(client.connect_to_url("ws://127.0.0.1:5761")==OK,"loopback WebSocket starts")
	for i in 100:
		client.poll()
		g._process(.01)
		if client.get_ready_state()==WebSocketPeer.STATE_OPEN and g.fc.clients==1:break
		await process_frame
	expect(g.fc.clients==1 and client.get_ready_state()==WebSocketPeer.STATE_OPEN,"virtual controller client connected")
	focus(false)
	click(unplug)
	tap(KEY_ESCAPE)
	tap(KEY_M)
	polls(4)
	focus(true)
	g.demo.begin(0)
	click(here)
	client.poll()
	expect(g.page=="fc" and g.tuning.tab=="app" and g.demo.closed,"controller remains on App tab")
	expect(g.core.firmware_state().port==5761 and not g.tuning.app.url.is_empty() and client.get_ready_state()==WebSocketPeer.STATE_OPEN,"focus and active tab retain link")
	tap(KEY_ESCAPE)
	expect(g.page=="home" and link_closed(),"intentional exit stops both listeners")
	click(unplug)
	g.action("t/plug")
	expect(link_closed(),"obsolete App click after navigation stays closed")
	for i in 100:
		client.poll()
		if client.get_ready_state()==WebSocketPeer.STATE_CLOSED:break
		await process_frame
	expect(client.get_ready_state()==WebSocketPeer.STATE_CLOSED,"intentional exit ends client session")
	g.action("fc")
	g.action("t/app")
	start_link()
	expect(g.fc.port==5761,"reconnect after intentional exit")
	g.action("t/rates")
	click(unplug)
	g.tuning.start_link()
	expect(link_closed() and g.tuning.tab=="rates","tab change stops link and invalidates old button")
	g.action("back")
	print("MAP_LINK verified bundle and loopback lifecycle ",passed)

func has_target(id):
	for t in g.deck.targets:
		if t[1]==id:return true
	return false

func battery_trace():
	g.rebuild()
	var trace=[]
	for phase in [[false,0.,40],[true,0.,12],[true,.6,35]]:
		for i in phase[2]:
			g.core.tick(.01,Vector4(0,0,0,phase[1]),phase[0],false)
		var t=g.core.telemetry()
		trace.append([t.volts,t.amps,t.mah,t.soc,t.armed])
	expect(trace[2][4] and trace[2][0]<trace[0][0] and trace[2][2]>trace[0][2] and trace[2][3]<trace[0][3],"native sag and drain")
	return trace

func check_settings():
	g.action("options")
	await redraw()
	for id in ["wind","wind_dir","wind_gust"]:
		expect(not has_target(id+"-") and not has_target(id+"+"),"no Settings stepper "+id)
	expect(not g.pilot.infinite_battery,"real drain by default")
	var baseline=battery_trace()
	var spec=g.spec.duplicate(true)
	click(target("infinite_battery"))
	var reader=Profiles.new()
	expect(g.pilot.infinite_battery and reader.restore() and reader.global_settings.infinite_battery,"battery preference enabled and saved")
	expect(battery_trace()==baseline and g.spec==spec,"preference leaves flight spec, drain and sag unchanged")
	click(target("infinite_battery"))
	expect(not g.pilot.infinite_battery and reader.restore() and not reader.global_settings.infinite_battery,"battery preference disabled and saved")
	g.reset_craft()
	tap(KEY_ESCAPE)

func check_aircraft():
	tap(KEY_B)
	await redraw()
	for cid in g.Fleet.ORDER:
		expect(not has_target("fleet/"+cid),"no separate Workbench preset "+cid)
	click(target("aircraft"))
	expect(g.page=="aircraft" and g.deck.targets.is_empty(),"aircraft menu clears Workbench targets")
	g.saves.allow_write=false
	await redraw()
	expect(has_target("fleet/freestyle5") and not has_target("fleet/micro3"),"read-only presets limited to saved classes")
	tap(KEY_1)
	expect(g.page=="aircraft" and g.saves.airframes.size()==1,"keyboard respects disabled preset")
	g.saves.allow_write=true
	tap(KEY_ESCAPE)
	expect(g.page=="bench","escape closes selector")
	for cid in g.Fleet.ORDER:
		tap(KEY_B)
		await redraw()
		click(target("fleet/"+cid))
		expect(g.page=="bench" and g.Fleet.detect_class(g.spec)==cid and g.fc.active,"select preset "+cid)
		if cid!="freestyle5":expect(g.fc.p==g.Fleet.info(cid).pid.p,"class tune "+cid)
	tap(KEY_B)
	tap(KEY_1)
	expect(g.page=="bench" and g.Fleet.detect_class(g.spec)=="micro3" and g.saves.airframes.size()==4,"keyboard reuses saved preset")
	tap(KEY_B)
	await redraw()
	click(target("saved/0"))
	expect(g.page=="bench" and g.aircraft.id=="k5","return to saved K5")
	tap(KEY_PAGEDOWN)
	expect(g.saves.index==1,"next saved build")
	tap(KEY_PAGEUP)
	expect(g.saves.index==0,"previous saved build")
	tap(KEY_ESCAPE)

func check_map():
	tap(KEY_M)
	await redraw()
	var pads=g.site.meta.pads
	expect(g.page=="map" and pads.size()>=11 and g.site.failures.is_empty(),"current site and map available")
	tap(KEY_UP)
	expect(g.pad_index==pads.size()-1,"keyboard wraps to last pad")
	for i in pads.size():
		var pad=pads[i]
		click(g.map.marker_pos(pad))
		expect(g.pad_index==i and g.pilot.pad==pad[0],"visible marker selects "+pad[0])
		var preview=-g.map.preview.basis.z
		g.reset_craft()
		var actual=-Basis(g.state.camera_q).z
		var direction=Vector2(preview.x,preview.z).normalized()
		expect(direction.distance_to(Vector2(actual.x,actual.z).normalized())<.001,"flight heading matches preview "+pad[0])
	var launches=g.pilot.launches
	var fly=target("launch")
	click(fly)
	click(fly)
	click(g.map.marker_pos(pads[0]))
	expect(g.page=="flight" and g.pilot.launches==launches+1,"no duplicate launch before redraw")
	expect(g.pilot.pad==pads.back()[0],"obsolete marker cannot change active pad")
	tap(KEY_ESCAPE)
	g.action("back")
	await redraw()
	var old_fly=target("launch")
	tap(KEY_R)
	g.action("calibrate")
	click(old_fly)
	expect(g.page=="radio" and g.rx.calibrating,"obsolete Home click cannot launch from calibration")
	g.action("back")
	print("MAP_PINS ",pads.size()," headings and current click targets ",passed)

func fingerprints():
	var hashes={}
	for i in g.saves.airframes.size():
		for name in Profiles.IMAGE_BYTES:
			var path=g.saves.directory(i).path_join(name)
			if FileAccess.file_exists(path):hashes[path]=FileAccess.get_sha256(path)
	hashes[Profiles.FILE]=FileAccess.get_sha256(Profiles.FILE)
	return hashes

func configure_pilot():
	for id in ["bench","copy","format"]:g.action(id)
	g.select_part("battery","rl5")
	for id in ["tilt+","fov-","back","fc","t/rate_01+","t/save","t/battery","t/power/warn+","t/save","back"]:
		g.action(id)
	for id in ["options","latency","osd","sticks","back"]:g.action(id)
	tap(KEY_M)
	await redraw()
	for key in ["wind","wind_dir","wind_gust"]:
		click(target(key+"+"))
		expect(g.pilot[key]==1,"increase "+key)
		click(target(key+"-"))
		expect(g.pilot[key]==0,"decrease "+key)
		click(target(key+"+"))
	var reader=Profiles.new()
	expect(reader.restore() and reader.global_settings.wind==1 and reader.global_settings.wind_dir==1 and reader.global_settings.wind_gust==1,"map conditions saved")
	var env=g.WindConfig.compute(1,1,1,g.location)
	expect(g.page=="map" and g.spec.wind==env.wind and g.spec.gust==env.gust,"live wind spec")
	tap(KEY_M)
	expect(g.aircraft.id!="k5" and not g.spec.hd and g.fc.srate.x==71 and g.fc.warn==351,"distinct analog aircraft and pilot tune")
	var preset=await calibrate()
	sample("0 0 0 0 -1 0 0")
	tap(KEY_R)
	g.action("calibrate")
	polls(130)
	expect(g.rx.calibrating and g.rx.held>1.1,"partial recalibration started")
	g.action("home")
	expect(g.radio_active and g.rx.preset==preset and not g.rx.calibrating,"leaving setup restores prior receiver")
	tap(KEY_M)
	g.action("pin/9")

func check_lines():
	var parts=g.aircraft.duplicate(true)
	var prefs=g.pilot.duplicate(true)
	var tune=[g.fc.srate,g.fc.vbat_pos,g.fc.warn,g.fc.hd]
	var original=fingerprints()
	var pads=[]
	for i in g.demo.RUNS.size():
		await redraw()
		click(target("play/"+str(i)))
		expect(g.page=="demo" and g.fc.active and g.fc.hd and not g.radio_active,"stock HD demo "+str(i))
		if g.page!="demo":return
		pads.append(g.demo.run.PAD)
		g.demo.advance_to(3456)
		focus(false)
		for k in [KEY_SPACE,KEY_R,KEY_ESCAPE,KEY_ENTER]:tap(k)
		g.demo.process(.05)
		expect(g.page=="demo" and g.demo.paused and not g.player.playing and g.demo.tick==3456,"unfocused demo cannot restart, resume or launch")
		focus(true)
		expect(g.demo.paused,"demo requires explicit resume after focus return")
		tap(KEY_SPACE)
		g.demo.process(.02)
		expect(g.demo.tick>3456,"explicit resume")
		for k in [KEY_H,KEY_I,KEY_TAB,KEY_V,KEY_R]:tap(k)
		expect(g.demo.tick==0 and not g.demo.paused,"restart uses beginning of tape")
		g.demo.advance_to(g.demo.run.DURATION_MS)
		expect(g.demo.frozen and g.demo.problem=="" and g.state.tick==g.demo.run.DURATION_MS,"full tape "+str(i))
		expect(g.state.drops==0 and g.state.contacts==0 and not g.player.playing,"clean stop "+str(i))
		expect(g.fc.port==0 and fingerprints()==original,"demo cannot alter saved controller or pilot")
		tap(KEY_ESCAPE if i==0 else KEY_M)
		expect(g.page=="map" and g.demo.closed and g.aircraft==parts and g.pilot==prefs,"restore pilot and map on exit")
		expect(g.radio_active and g.rx.bound and g.pad_index==9,"radio, binding and previous pad restored")
		expect(tune==[g.fc.srate,g.fc.vbat_pos,g.fc.warn,g.fc.hd] and original==fingerprints(),"restore exact saved tune and OSD")
	for pad in ["apron","cooling","dispatch"]:expect(pad in pads,"completed line at "+pad)
	print("MAP_TAPES ",g.demo.RUNS.size()," full lines, saved pilot and EEPROM ",passed)

func check_handoff():
	var launches=g.pilot.launches
	var pilot_id=g.aircraft.id
	g.action("play/1")
	g.demo.advance_to(8888)
	# Leave the UI's cached receiver connected. Only a fresh read sees loss.
	g.core.receiver("fixture","0 "+OFF,0)
	g.demo.advance_to(g.demo.run.DURATION_MS)
	expect(g.demo.frozen and g.demo.problem=="","unplug cannot interrupt stock playback")
	tap(KEY_ESCAPE)
	expect(g.page=="map" and not g.radio_active and not g.rx.connected and "reconnect" in g.note.to_lower(),"disconnected receiver refreshed on exit")
	tap(KEY_M)
	tap(KEY_ENTER)
	expect(g.page=="radio" and not g.radio_active and "reconnect" in g.note.to_lower(),"Home launch routes to reconnect instructions")
	sample(ON)
	g.action("scan")
	g.action("back")
	tap(KEY_M)
	g.action("play/1")
	g.core.receiver("fixture","0 "+OFF,0)
	tap(KEY_ENTER)
	expect(g.page=="radio" and g.pilot.launches==launches and not g.state.armed,"unplugged demo Enter cannot launch")
	sample(ON)
	g.action("scan")
	g.action("back")
	tap(KEY_M)
	g.action("play/0")
	g.demo.advance_to(7500)
	tap(KEY_ENTER)
	frames(65)
	expect(g.page=="flight" and g.pilot.pad=="apron" and g.aircraft.id==pilot_id and g.radio_active,"Enter uses demo pad with pilot aircraft")
	expect(g.pilot.launches==launches+1 and not g.state.armed and not g.sampled.ready,"held switch cannot arm during handoff")
	sample(OFF)
	frames(32)
	sample(ON)
	frames(18)
	expect(g.state.armed,"fresh switch transition arms pilot aircraft")
	var frozen=g.state.tick
	focus(false)
	tap(KEY_ENTER)
	sample(OFF)
	frames(32)
	sample(ON)
	frames(22)
	expect(g.page=="pause" and not g.player.playing and g.pending_hold and g.state.tick==frozen,"background Enter and switches cannot resume")
	focus(true)
	tap(KEY_ENTER)
	frames(35)
	expect(g.page=="flight" and g.state.tick==frozen,"held switch cannot resume after focus return")
	sample(OFF)
	frames(30)
	sample(ON)
	frames(16)
	expect(g.state.tick>frozen and g.state.armed,"fresh switch edge after manual resume")
	tap(KEY_ESCAPE)
	g.action("back")
	print("MAP_HANDOFF loss, switch and focus ",passed)

func check_delayed_loss():
	# Lose the receiver at each step from leaving stock playback through
	# restoring the aircraft, validating the selected device and launching.
	var launches=g.pilot.launches
	var pilot=g.aircraft.id
	var preset=g.pilot.radio
	for reads in 5:
		sample(OFF)
		tap(KEY_M)
		g.action("play/"+str(reads%g.demo.RUNS.size()))
		g.demo.advance_to(2900)
		unplug_after(reads)
		tap(KEY_ENTER)
		expect(g.page=="radio" and g.demo.closed and not g.radio_active and not g.player.playing,"stop lost handoff after "+str(reads)+" polls")
		expect(g.pilot.launches==launches and not g.state.armed and g.fc.port==0,"no accidental launch "+str(reads))
		expect(g.aircraft.id==pilot and g.pilot.radio==preset and g.fc.srate.x==71,"keep pilot on failed handoff "+str(reads))
		reconnect()
	print("MAP_LOSS five receiver polls ",passed)

func check_switch():
	var preset=g.pilot.radio
	var keys=[KEY_1,KEY_2,KEY_3]
	tap(KEY_1)
	expect(g.page=="home" and g.demo.closed,"number shortcuts stay on the map")
	for i in g.demo.RUNS.size():
		var pad=g.demo.RUNS[i].PAD
		sample(ON)
		tap(KEY_M)
		if i==0:
			focus(false)
			tap(KEY_1)
			expect(g.page=="map" and g.demo.closed,"ignore unfocused demo shortcut")
			focus(true)
		if i<keys.size():tap(keys[i])
		else:g.action("play/"+str(i))
		expect(g.page=="demo" and g.demo.index==i,"play selected map line "+pad)
		if g.page!="demo":return
		g.demo.advance_to(4700)
		tap(keys[(i+1)%keys.size()])
		expect(g.demo.index==i and g.demo.tick==4700,"number keys cannot replace active line "+pad)
		tap(KEY_F)
		expect(g.page=="demo" and g.demo.tick==4700 and not g.arm_edge,"ignore F during "+pad)
		tap(KEY_ENTER)
		frames(48)
		expect(g.page=="flight" and g.pilot.pad==pad and g.rx.bound and g.radio_active,"launch with bound radio "+pad)
		expect(not g.sampled.ready and not g.state.armed and g.fc.srate.x==71,"held switch blocked with pilot tune "+pad)
		sample(OFF)
		frames(25)
		sample(ON)
		frames(15)
		expect(g.state.armed,"fresh switch rise after "+pad)
		tap(KEY_F)
		frames(26)
		expect(not g.sampled.armed and not g.state.armed and not g.sampled.ready,"F stops bound flight at "+pad)
		sample(OFF)
		frames(25)
		tap(KEY_F)
		sample(ON)
		frames(12)
		expect(not g.state.armed and not g.sampled.armed,"F vetoes simultaneous switch at "+pad)
		tap(KEY_ESCAPE)
		g.action("back")
	# Unbinding changes only the arming source. The sticks must remain live.
	g.action("radio")
	g.action("unbind")
	g.action("back")
	sample(OFF)
	tap(KEY_M)
	g.action("play/2")
	g.demo.advance_to(4300)
	tap(KEY_ENTER)
	frames(45)
	sample(ON)
	frames(10)
	expect(g.radio_active and not g.rx.bound and g.sampled.ready and not g.state.armed,"unbound switch cannot arm")
	for count in [2,3]:
		burst(count)
		frames(25)
		expect(g.sampled.ready and not g.state.armed and not g.sampled.armed,"reject queued F presses on unbound radio "+str(count))
	tap(KEY_F)
	frames(14)
	expect(g.state.armed,"F arms unbound pilot after demo")
	burst(2)
	frames(15)
	expect(not g.state.armed,"queued F presses disarm unbound pilot after demo")
	tap(KEY_ESCAPE)
	g.action("radio")
	hold(OFF)
	g.action("off")
	hold(ON)
	g.action("bind")
	hold(OFF)
	expect(g.rx.bound and g.radio_active and g.pilot.radio==preset,"restore exact switch binding")
	g.action("back")
	print("MAP_ARM bound and unbound after all lines ",passed)

func check_acro():
	for id in ["radio","keys","back","fc","controller","back","map","play/1"]:g.action(id)
	expect(g.page=="demo" and g.fc.active,"Acro pilot can view a real firmware demo")
	tap(KEY_ENTER)
	frames(60)
	expect(g.page=="flight" and g.pilot.pad=="cooling" and g.pilot.input=="keys","Enter returns to keyboard at the cooling tower")
	expect(not g.fc.active and g.aircraft.controller=="acro" and g.sampled.ready and not g.state.armed,"independent controller restored safely")
	tap(KEY_ESCAPE)
	g.action("back")

func check_shutdown():
	# Exercise Acro, firmware with keyboard and firmware with the bound radio.
	# Inspect the files before the fixture's teardown can issue its own save.
	for i in g.demo.RUNS.size():
		if i==1:
			g.action("fc")
			g.action("controller")
			g.action("back")
		if i==2:
			sample(ON)
			g.action("radio")
			g.action("use")
			g.action("back")
		var aircraft=g.aircraft.duplicate(true)
		var prefs=g.pilot.duplicate(true)
		var original=fingerprints()
		tap(KEY_M)
		g.action("play/"+str(i))
		g.demo.advance_to(1234)
		expect(g.page=="demo" and g.fc.active,"quit during line "+str(i))
		g._notification(g.NOTIFICATION_WM_CLOSE_REQUEST)
		var core=g.core.firmware_state()
		expect(not core.active and core.port==0 and fingerprints()==original,"close discards stock controller "+str(i))
		await close()
		setup()
		expect(g.aircraft==aircraft and not g.spec.hd,"pilot build after restart "+str(i))
		expect(g.pilot==prefs and g.radio_active==(i>=2) and g.rx.bound,"pilot preferences and binding after restart "+str(i))
		expect(g.fc.active==(i!=0) and fingerprints()==original,"controller and files preserved "+str(i))
		if i!=0:expect(g.fc.srate.x==71 and g.fc.warn==351,"tuned EEPROM after replay "+str(i))
	print("MAP_CLOSE ",g.demo.RUNS.size()," demo exits and fixture restarts ",passed)

func exercise():
	if not isolated():
		push_error("Use the isolated MapTransitions.py harness.")
		quit(1)
		return
	setup()
	if not g.deck or not failed.is_empty():
		quit(1)
		return
	if "--link" in OS.get_cmdline_user_args():await check_link()
	await check_settings()
	await check_aircraft()
	await check_map()
	await configure_pilot()
	await check_lines()
	check_handoff()
	check_delayed_loss()
	check_switch()
	check_acro()
	await check_shutdown()
	await close()
	if failed.is_empty():print("MAP_TRANSITIONS PASS ",passed)
	else:print("MAP_TRANSITIONS FAIL ",failed)
	quit(0 if failed.is_empty() else 1)
