extends RefCounted

# Interactive QA for the shipped Configurator. Drive the real controller page
# and both local servers. Leave the browser launch to the test operator.
static func session(sim):
	var bad=[]
	sim.open_menu("fc")
	# Click the rendered entry point. The isolated harness suppresses only
	# the external browser process, so the operator can connect a test tab.
	await sim.get_tree().process_frame
	await RenderingServer.frame_post_draw
	for target in sim.deck.targets:
		if target[1]=="t/launch":
			var click=InputEventMouseButton.new()
			click.set_meta("kiln_fixture",true)
			click.button_index=MOUSE_BUTTON_LEFT
			click.position=target[0].get_center()
			click.pressed=true
			sim._input(click)
			click.pressed=false
			sim._input(click)
			break
	if not sim.fc.port or not sim.tuning.app or sim.tuning.app.url=="":
		print("APP unavailable ",sim.fc," ",sim.tuning.last_error)
		sim.get_tree().quit(3)
		return
	var last=sim.fc
	var initial=[last.srate,last.vbat_pos,last.warn]
	var seen=false
	var up=Time.get_ticks_msec()
	print("APP_READY ",sim.tuning.app.url,"  ",last.srate," ",last.vbat_pos," ",last.warn)
	await preload("res://Inspection.gd").grab(sim,sim.out_dir,"listening")
	while Time.get_ticks_msec()-up<720000 and not FileAccess.file_exists(sim.out_dir.path_join("done")):
		await sim.get_tree().process_frame
		var f=sim.fc
		if f.clients>0:seen=true
		if f.clients!=last.clients or f.srate!=last.srate or f.vbat_pos!=last.vbat_pos or f.warn!=last.warn:
			print("APP_CHANGED ",f.clients,"  ",f.srate," ",f.vbat_pos," ",f.warn)
			last=f
	sim.action("t/rates")
	if not seen or sim.fc.port!=0 or sim.tuning.app.url!="":bad.append("link lifecycle")
	if last.srate==initial[0] or last.vbat_pos==initial[1] or last.warn==initial[2]:bad.append("incomplete edit set")
	var capture=preload("res://Inspection.gd")
	await capture.grab(sim,sim.out_dir,"rates")
	sim.action("t/osd")
	await capture.grab(sim,sim.out_dir,"layout")
	sim.action("back")
	sim.rebuild()
	print("APP_SAVED ",sim.fc.srate," ",sim.fc.vbat_pos," ",sim.fc.warn)
	if last.srate!=sim.fc.srate or last.vbat_pos!=sim.fc.vbat_pos or last.warn!=sim.fc.warn:bad.append("EEPROM")
	print("KILN_SESSION ","PASS" if bad.is_empty() else bad)
	sim.get_tree().quit(0 if bad.is_empty() else 6)
# Manual, bounded test for an unmodified Betaflight App and this exact simulator.
# Only runs with an explicit QA switch and the isolated harness output folder.
static func serve(sim):
	var folder=sim.out_dir.path_join("virtual-aircraft")
	DirAccess.make_dir_recursive_absolute(folder)
	var core=sim.core
	var before=core.controller("open",folder,1)
	if not before.ok:
		push_error("App test open failed "+before.status)
		sim.get_tree().quit(3)
		return
	var state=core.controller("connect","",1)
	print("KILN_MSP ",state.port,"  ",state.version,"  ",state.srate,"  ",state.vbat_pos,"  ",state.status)
	if state.port==0:
		sim.get_tree().quit(4)
		return
	var t=Time.get_ticks_msec()
	var last=t
	var now=t
	var seen=false
	while now-t<840000 and not FileAccess.file_exists(sim.out_dir.path_join("done")):
		await sim.get_tree().process_frame
		now=Time.get_ticks_msec()
		if last==now:continue
		core.tick((now-last)*.001,Vector4.ZERO,false,true)
		last=now
		var fc=core.firmware_state()
		if fc.clients>0:seen=true
		if fc.clients!=state.clients or fc.srate!=state.srate or fc.vbat_pos!=state.vbat_pos or fc.warn!=state.warn:
			print("KILN_APP_CHANGE ",now-t,"ms  clients=",fc.clients,"  rates=",fc.srate,"  voltage=",fc.vbat_pos,"  warn=",fc.warn)
			state=fc
	core.controller("connect","",0)
	core.controller("close","",0)
	var saved=core.controller("open",folder,1)
	print("KILN_APP_REOPEN seen=",seen,"  rates=",saved.srate,"  voltage=",saved.vbat_pos,"  warning=",saved.warn,"  closed=",saved.port==0)
	core.controller("close","",0)
	sim.get_tree().quit(0 if seen and saved.ok and saved.port==0 else 5)
