extends "res://SetupTest.gd"
## Headless substitute for practice/PracticeTest.gd in an isolated QA copy.
## Drive the real deck and keyboard. All movement, surfaces and files are live.
const RECEIPT = "user://navigation-check.txt"
const OUTER = "Estuary/railyard"
const ESTUARY = 5
const SPOT = "user://practice-spots-v1/spot-%02d/launch.ksp"
const CLIP = "user://recordings-v1/slot-%02d/flight.kvr"
var sim
var p
var original := {}
var digest := ""
var loaded := false


func approved(g) -> bool:
	if not g.headless or not isolated(g):return false
	var user := OS.get_user_data_dir().replace("\\","/").simplify_path()
	if not user.get_base_dir().get_base_dir().get_file().begins_with("nav90-"):return false
	if "--restore-practice" in g.args:
		if FileAccess.file_exists("res://Estuary.site") or not FileAccess.file_exists(RECEIPT):return false
		var rows := FileAccess.get_file_as_string(RECEIPT).split("\n")
		if rows.size()!=7 or rows[0]!=g.BUILD:return false
		for i in range(1,7):
			if rows[i].length()!=64:return false
		digest = rows[1]
		for i in range(1,4):original[CLIP%i]=rows[1+i]
		for i in range(1,3):original[SPOT%i]=rows[4+i]
		for name in original:
			if not FileAccess.file_exists(name) or FileAccess.get_sha256(name)!=original[name]:return false
		loaded = true
		return true
	if FileAccess.file_exists(RECEIPT) or not FileAccess.file_exists("res://Estuary.site"):return false
	for folder in ["aircraft","recordings-v1","practice-spots-v1"]:
		if DirAccess.dir_exists_absolute("user://"+folder):return false
	for suffix in ["",".bak",".new",".bak.new"]:
		if FileAccess.file_exists(Profiles.FILE+suffix):return false
	return true


func touch(id: String):
	sim.deck.queue_redraw()
	await sim.get_tree().process_frame
	RenderingServer.force_draw(false)
	for target in sim.deck.targets:
		if target[1]!=id:continue
		expect(Rect2(Vector2.ZERO,sim.deck.size).encloses(target[0]),"target bounds "+id)
		var at:Vector2=target[0].get_center()
		click(sim,at)
		return at
	expect(false,"Missing "+id+" in "+sim.page+"/"+p.panel+" "+p.message+" "+sim.note)
	return Vector2(-1,-1)


func fly(n: int):
	for i in n:
		if sim.page!="flight" or p.panel!="":
			expect(false,"unexpected flight transition "+sim.page+"/"+p.panel)
			return
		sim.flight(.01)


func takeoff():
	await touch("launch")
	expect(sim.page=="flight" and not sim.state.armed and sim.state.tick==0 and p.journal.valid,"cold launch")
	if not failures.is_empty():return
	lift()


func lift():
	fly(32)
	expect(sim.sampled.ready,"arming gate")
	Driver.press(KEY_F)
	fly(10)
	Driver.key(KEY_SPACE,true)
	fly(58)
	Driver.key(KEY_SPACE,false)
	expect(sim.state.armed and sim.state.p.y>.25,"live takeoff on "+sim.pilot.pad)


func remember(path: String):
	var sha := FileAccess.get_sha256(path)
	expect(sha.length()==64,"committed "+path)
	original[path]=sha


func unchanged(reason: String):
	for name in original:
		expect(FileAccess.get_sha256(name)==original[name],reason+" retained "+name)
	expect(p.library.list_recordings().size()==3 and p.bank.list_spots().size()==2,reason+" slot counts")
	expect(tune()==digest,reason+" aircraft EEPROM")


func tune() -> String:
	return FileAccess.get_sha256(sim.saves.directory().path_join("controller.eeprom"))


func save_flight(slot: int, pad: String):
	expect(sim.page=="home" and sim.pilot.pad==pad,"selected "+pad)
	await takeoff()
	if not failures.is_empty():return
	Driver.key(KEY_E,true)
	fly(14)
	Driver.key(KEY_E,false)
	fly(18)
	Driver.press(KEY_J)
	expect(sim.page=="pause" and p.panel=="view" and p.live==p.tape and sim.pending_hold,"frozen DVR")
	expect(p.live.pad_id==pad and p.live.location==sim.location and p.live.first_arm_tick()>0,"recording identity")
	await touch("dvr/save")
	expect(p.saved_slot==slot,"saved clip %d "%slot+p.message)
	remember(CLIP%slot)
	if slot<=2:
		await touch("dvr/spot")
		var row:Dictionary=p.bank.open(slot,sim.core,sim.location)
		expect(not row.is_empty(),"saved spot %d "%slot+p.message+" "+p.bank.error)
		if row.is_empty():return
		remember(SPOT%slot)
		var nose:Vector3=p.frame.q*Vector3.FORWARD
		expect(absf(angle_difference(row.yaw,atan2(nose.x,-nose.z)))<.0001,"marked heading")
		expect(absf(row.p.x-p.frame.p.x)<.001 and absf(row.p.z-p.frame.p.z)<.001,"marked surface below")
		expect(absf(row.p.y-.072)<.001,"solid deck height")
		if slot==2:expect(row.p.x < -1800.,"outer Estuary coordinate retained")
		print("NAV mark ",slot," ",pad," at ",row.p," yaw ",rad_to_deg(row.yaw))
	print("NAV clip ",slot," ",pad," samples ",p.live.count," tick ",p.live.end_tick)
	await touch("dvr/back")
	await touch("home")
	expect(sim.page=="home" and p.live==null and p.panel=="","returned to hangar")


func confirm_spot(slot: int, where: int):
	expect(p.panel=="" and sim.page=="flight" and p.spot_slot==slot,"spot launched "+str(slot)+" "+p.message)
	if not failures.is_empty():return
	var row:Dictionary=p.bank.open(slot,sim.core,where)
	expect(not row.is_empty() and sim.location==where,"spot map")
	if row.is_empty():return
	expect(not sim.state.armed and sim.state.tick==0 and p.journal.valid and not sim.pending_hold,"fresh spot state")
	expect(p.live!=null and p.live.pad_id=="" and p.live.location==where,"custom recording")
	expect(p.reference==null and not p._ghost_pending,"no stale reference")
	var origin:Vector3=row.p
	var basis := Basis(Vector3.UP,-row.yaw)
	var start:Vector3=sim.state.p
	expect(start.distance_to(origin+basis*sim.spec.cg)<.0005,"body origin")
	var actual:Vector3=sim.state.q*Vector3.FORWARD
	expect(actual.distance_to(basis*Vector3.FORWARD)<.00005,"restored heading")
	# Probe the currently committed real tree, independently of the bank.
	var floor_hit:float=sim.core.sweep(origin,origin-Vector3.UP*.144,0.)
	expect(absf(floor_hit-.5)<.01,"vertical support")
	var lift=Vector3.UP*1.45
	var body=origin+Vector3.UP*.008
	expect(sim.core.sweep(body,body+lift,.073)==-1.,"body clearance")
	for span in [.212,.215,.225,.235,.242]:
		var arm:float=span/sqrt(8.)
		for x in [-arm,arm]:
			for z in [-arm,arm]:
				var m:Vector3=origin+basis*Vector3(x,0.,z)
				expect(sim.core.sweep(m,m+lift,.06604)==-1.,"motor clearance")
	fly(12)
	Driver.press(KEY_R)
	expect(p.spot_slot==slot and sim.state.tick==0 and not sim.state.armed and sim.state.p==start,"repeat custom origin")
	Driver.press(KEY_ESCAPE)
	await touch("home")
	expect(sim.page=="home" and p.spot_slot==0 and sim.pilot.pad==sim.site.meta.pads[sim.pad_index][0],"stock selection retained")


func exercises():
	await save_flight(1,"apron")
	if not failures.is_empty():return
	Driver.press(KEY_M)
	await touch("location/5")
	expect(sim.location==ESTUARY and sim.site.failures.is_empty(),"loaded full Estuary")
	await touch("pin/9")
	Driver.press(KEY_M)
	await save_flight(2,OUTER)
	if not failures.is_empty():return
	await touch("practice")
	await touch("dvr/spots")
	await touch("dvr/open/2")
	await confirm_spot(2,ESTUARY)
	if not failures.is_empty():return
	# Leave Foundry selected. A ghost must resolve the clip's actual outer pad.
	Driver.press(KEY_M)
	await touch("pin/0")
	expect(sim.pilot.pad=="Estuary/foundry","different stock pad selected")
	await touch("location/0")
	await touch("pin/1")
	Driver.press(KEY_M)
	await save_flight(3,"boilers")
	if not failures.is_empty():return
	unchanged("setup")
	await touch("practice")
	await touch("dvr/open/1")
	await touch("dvr/ghost")
	expect(p.reference==p.tape and sim.pilot.pad=="apron","home ghost selects matching stock pad")
	await touch("dvr/back")
	await takeoff()
	if not failures.is_empty():return
	expect(p.ghost.running and p.ghost.reference_ms==sim.state.tick,"Northbank ghost on actual arm")
	Driver.press(KEY_J)
	await touch("dvr/library")
	await cancel_switches()
	if not failures.is_empty():return
	await ghost_conflict()
	if not failures.is_empty():return
	await switch_clip()
	if not failures.is_empty():return
	await switch_spots()


func cancel_switches():
	var pose:Dictionary=sim.state.duplicate(true)
	var site=sim.site
	var launch=p.live
	var ref=p.reference
	var saved:=FileAccess.get_sha256(Profiles.FILE)
	for tab in ["library","spots"]:
		if p.panel!=tab:await touch("dvr/"+tab)
		var at:Vector2=await touch("dvr/delete/2")
		expect(p.confirm==2 and p.switch_slot==0,"confirm delete "+tab)
		sim.deck.queue_redraw()
		await sim.get_tree().process_frame
		RenderingServer.force_draw(false)
		click(sim,at)
		expect(p.confirm==0 and p.switch_slot==0 and p.message=="","second click kept "+tab)
		await touch("dvr/open/2")
		expect(p.switch_slot==2 and p.confirm==0 and sim.page=="pause","asked before changing "+tab)
		await touch("dvr/keep")
		expect(p.switch_slot==0 and p.panel==tab and p.message=="","Stay canceled "+tab)
		await touch("dvr/open/2")
		Driver.press(KEY_ESCAPE)
		expect(p.switch_slot==0 and p.panel==tab,"Escape canceled "+tab)
		expect(sim.location==0 and sim.site==site and p.live==launch and p.reference==ref,"same map and run "+tab)
		expect(sim.state==pose and sim.core.telemetry()==pose and sim.pending_hold,"unchanged frozen pose "+tab)
		expect(saved==FileAccess.get_sha256(Profiles.FILE),"cancel kept pad and launch counters "+tab)
		unchanged("cancel "+tab)
	await touch("dvr/close")
	expect(sim.page=="pause" and sim.state==pose,"closed library back to pause")
	Driver.press(KEY_ESCAPE)
	fly(33)
	expect(sim.state==pose and sim.sampled.ready,"held on resume until re-arm")
	Driver.press(KEY_F)
	fly(5)
	expect(sim.state.tick>pose.tick and sim.state.armed,"resumed original flight")
	Driver.press(KEY_ESCAPE)
	await touch("practice")
	await touch("dvr/library")


func ghost_conflict():
	# A mismatched stock pad must not silently discard a valid reference.
	var ref=p.reference
	var clock:int=p.ghost.reference_ms
	await touch("dvr/open/3")
	expect(p.tape.pad_id=="boilers" and sim.pilot.pad=="apron","other pad playback")
	expect(not p.can_ghost(),"other pad cannot become a ghost in this run")
	if p.can_ghost():
		await touch("dvr/ghost")
	expect(ref!=null and p.reference==ref and p.ghost.running and p.ghost.reference_ms==clock,
			"other pad playback preserved current ghost and clock "+p.message)
	await touch("dvr/library")


func switch_clip():
	await touch("dvr/open/2")
	expect(p.switch_slot==2 and sim.location==0,"cross-map clip confirmation")
	await touch("dvr/switch/2")
	expect(sim.location==ESTUARY and p.panel=="view" and sim.page=="home","confirmed switch to Estuary "+p.message)
	if not failures.is_empty():return
	expect(p.live==null and p.reference==null and not sim.pending_hold,"paused session ended")
	expect(sim.pilot.pad=="Estuary/foundry" and p.tape.pad_id==OUTER,"review independent of stock pad")
	expect(not p.can_save() and not p.can_retry() and p.can_mark() and p.can_ghost(),"read-only playback")
	expect(p.saved_slot==2 and p.frame.p.x < -1800.,"outer recording loaded")
	var frozen:Dictionary=sim.core.telemetry().duplicate(true)
	Driver.press(KEY_END)
	expect(p.frame.p==p.tape.sample(p.tape.end_tick).p and sim.core.telemetry()==frozen,"seek leaves installed map idle")
	await touch("dvr/ghost")
	expect(p.reference==p.tape and sim.pilot.pad==OUTER and sim.site.meta.pads[sim.pad_index][0]==OUTER,"ghost recovered Terminus")
	await touch("dvr/back")
	await takeoff()
	if not failures.is_empty():return
	expect(p.ghost.running and p.ghost.reference_ms==sim.state.tick and sim.state.p.x < -1800.,"outer ghost follows true launch clock")
	print("NAV Estuary ghost aligned ",p.ghost.reference_ms," ms")
	unchanged("cross clip")


func switch_spots():
	Driver.press(KEY_J)
	await touch("dvr/library")
	await touch("dvr/spots")
	await touch("dvr/open/1")
	expect(p.switch_slot==1 and sim.location==ESTUARY,"ask before leaving outer flight")
	await touch("dvr/switch/1")
	await confirm_spot(1,0)
	if not failures.is_empty():return
	await touch("practice")
	await touch("dvr/spots")
	await touch("dvr/open/2")
	await touch("dvr/switch/2")
	await confirm_spot(2,ESTUARY)
	if not failures.is_empty():return
	await touch("practice")
	await touch("dvr/open/1")
	await touch("dvr/switch/1")
	expect(p.panel=="view" and p.saved_slot==1 and sim.location==0 and p.tape.pad_id=="apron","return clip")
	await touch("dvr/back")
	unchanged("cross spots")


func missing_map():
	expect(sim.location==0 and sim.pilot.pad=="apron","restored home map")
	await touch("practice")
	await touch("dvr/open/1")
	await touch("dvr/ghost")
	var ref=p.reference
	expect(ref!=null,"restored reference")
	await touch("dvr/library")
	var before=sim.site
	var state:Dictionary=sim.core.telemetry().duplicate(true)
	var pad:=FileAccess.get_sha256(Profiles.FILE)
	for tab in ["library","spots"]:
		if p.panel!=tab:await touch("dvr/"+tab)
		await touch("dvr/open/2")
		expect(p.switch_slot==2,"missing target still asks first")
		await touch("dvr/switch/2")
		expect(sim.location==0 and sim.site==before and sim.pilot.pad=="apron","retained installed map")
		expect(sim.page=="home" and p.panel==tab and p.switch_slot==0 and p.message.contains("Could not open"),"failure message "+tab)
		expect(p.reference==ref and sim.core.telemetry()==state,"failure preserved ghost and physical state")
		expect(pad==FileAccess.get_sha256(Profiles.FILE),"failure left hangar untouched")
		unchanged("missing "+tab)
	# Consent from pause ends the old run even if the destination fails to
	# load. The original recording must remain accessible as the latest.
	await touch("dvr/close")
	await takeoff()
	if not failures.is_empty():return
	var prior=p.live
	var current:=FileAccess.get_sha256(Profiles.FILE)
	Driver.press(KEY_J)
	await touch("dvr/library")
	await touch("dvr/open/2")
	expect(p.switch_slot==2 and p.message.contains("end"),"warn before ending paused flight")
	await touch("dvr/switch/2")
	expect(sim.page=="home" and p.panel=="library" and p.message.contains("Could not open"),"failed switch from pause")
	expect(sim.location==0 and sim.site==before and sim.pilot.pad=="apron","failed switch retained Northbank")
	expect(p.live==null and p.recent==prior and not sim.pending_hold and not sim.state.armed,"idle after confirmed exit")
	expect(current==FileAccess.get_sha256(Profiles.FILE),"failed switch from pause did not save")
	unchanged("missing from pause")
	await touch("dvr/latest")
	expect(p.panel=="view" and p.tape==prior and p.frame.p==prior.sample(prior.end_tick).p,"latest run reviewable")
	await touch("dvr/library")
	await touch("dvr/spots")
	await touch("dvr/open/1")
	await confirm_spot(1,0)
	unchanged("usable after map failure")
	if not failures.is_empty():return
	await takeoff()
	await double_reset("stock")
	if not failures.is_empty():return
	await touch("practice")
	await touch("dvr/spots")
	await touch("dvr/open/1")
	expect(p.spot_slot==1 and sim.page=="flight","repeat saved start")
	lift()
	await double_reset("custom")
	unchanged("reset and review")


func double_reset(kind:String):
	var prior=p.live
	expect(sim.state.armed and prior.sample(prior.end_tick).armed,kind+" armed before R")
	for i in 2:
		Driver.press(KEY_R)
		fly(12)
		expect(not sim.state.armed and sim.state.tick==120,kind+" cold reset "+str(i+1))
		expect(p.recent==prior,kind+" retained airborne flight after R "+str(i+1))
	var current=p.live
	Driver.press(KEY_J)
	await touch("dvr/library")
	await touch("dvr/previous")
	expect(p.panel=="view" and p.tape==prior and p.frame.armed and not p.can_retry(),kind+" Last flight")
	print("NAV ",kind," Last flight ",p.tape.end_tick," ms, expected ",prior.end_tick," ms")
	await touch("dvr/library")
	await touch("dvr/latest")
	expect(p.panel=="view" and p.tape==current and not p.frame.armed and p.tape.end_tick==120,kind+" Current flight")
	await touch("dvr/back")
	await touch("home")


func run(g):
	sim=g
	sim.set_process(false)
	p=sim.practice
	expect(sim.auto_mode and not sim.radio_active and sim.pilot.input=="keys","keyboard only")
	expect(sim.fc.active and sim.fc.port==0,"offline virtual controller")
	if not loaded:digest=tune()
	expect(digest.length()==64 and tune()==digest,"initial tune")
	if failures.is_empty():
		if loaded:await missing_map()
		else:await exercises()
	# A receipt belongs only to a complete run under an isolated fresh profile.
	if not loaded and failures.is_empty():
		var rows=[sim.BUILD,digest]
		for i in range(1,4):rows.append(original[CLIP%i])
		for i in range(1,3):rows.append(original[SPOT%i])
		var file=FileAccess.open(RECEIPT,FileAccess.WRITE)
		expect(file!=null,"new receipt")
		if file:
			file.store_string("\n".join(rows))
			file.close()
	sim._stop_sound()
	sim.player.stream=null
	await sim.get_tree().create_timer(.15).timeout
	print("KILN_NAVIGATION ","missing" if loaded else "fresh"," checks ",checks," ","PASS" if failures.is_empty() else "FAIL")
	end(sim)
