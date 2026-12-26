extends "res://SetupTest.gd"
## Runs only in a named, isolated QA profile. Restart reads the original
## receipts and recordings without deleting or replacing either one.
const MARK = "user://practice-test.txt"
var sim
var p
var original := ""
var duration := 0

func approved(g) -> bool:
	if not isolated(g):return false
	if "--restore-practice" in g.args:
		if not FileAccess.file_exists(MARK):return false
		var rows=FileAccess.get_file_as_string(MARK).split("\n")
		if rows.size()!=3 or rows[0]!=g.BUILD or rows[1].length()!=64:return false
		original = rows[1]
		duration = rows[2].to_int()
		return duration>500
	for folder in ["aircraft","recordings-v1","practice-spots-v1"]:
		if DirAccess.dir_exists_absolute("user://"+folder):return false
	for suffix in ["",".bak",".new",".bak.new"]:
		if FileAccess.file_exists(Profiles.FILE+suffix):return false
	return not FileAccess.file_exists(MARK)


func refresh():
	sim.deck.queue_redraw()
	await sim.get_tree().process_frame
	if sim.headless:RenderingServer.force_draw(false)
	else:await RenderingServer.frame_post_draw


func shot(name):
	if sim.headless:return
	await refresh()
	await Inspect.grab(sim,sim.out_dir,"practice-"+name)


func hit(id):
	await refresh()
	for target in sim.deck.targets:
		if target[1]==id:
			expect(Rect2(Vector2.ZERO,sim.deck.size).encloses(target[0]),"bounds "+id)
			click(sim,target[0].get_center())
			return
	expect(false,"Missing "+id+" in "+sim.page+" "+p.panel+" "+p.message)


func fly(frames: int):
	for i in frames:
		if sim.page!="flight" or p.panel!="":
			expect(false,"Unexpected transition "+sim.page+" "+p.panel)
			return
		sim.flight(.01)


func launch():
	await hit("launch")
	if sim.page!="flight":
		expect(false,"launch blocked "+sim.note)
		return
	expect(not sim.state.armed and sim.state.tick==0 and p.journal.valid,"cold launch "+p.journal.error)
	fly(32)
	expect(sim.sampled.ready,"initial gate")
	Driver.press(KEY_F)
	fly(10)
	Driver.key(KEY_SPACE,true)
	fly(58)
	Driver.key(KEY_SPACE,false)
	expect(sim.state.armed and sim.state.p.y>.25,"free flight takeoff")


func check_live():
	await shot("hangar")
	await hit("practice")
	expect(p.panel=="library" and p.rows.is_empty(),"empty library")
	await shot("empty")
	Driver.press(KEY_ESCAPE)
	await launch()
	if not failures.is_empty():return
	var station:Vector3=sim.feed.eye
	var branch:Dictionary=sim.state.duplicate()
	Driver.key(KEY_W,true)
	fly(28)
	Driver.key(KEY_W,false)
	fly(44)
	Driver.key(KEY_S,true)
	fly(30)
	Driver.key(KEY_S,false)
	fly(43)
	duration = sim.state.tick
	var frozen:Dictionary = sim.state.duplicate()
	Driver.press(KEY_J)
	expect(sim.page=="pause" and p.panel=="view" and sim.pending_hold,"keyboard freeze")
	if not p.live:
		expect(false,"DVR unavailable")
		return
	expect(p.live.count==246 and p.live.end_tick==duration,"live endpoints")
	expect(p.frame.p==frozen.p and p.live.first_arm_tick()>0,"last camera and ghost timing")
	await hit("dvr/seek")
	expect(abs(p.tape.cursor_ms-duration*.5)<.1,"middle of transport")
	Driver.press(KEY_LEFT)
	expect(abs(p.tape.cursor_ms-(duration*.5-1000))<.1,"one second seek")
	Driver.press(KEY_HOME)
	await hit("dvr/spot")
	expect(p.bank.list_spots().size()==1,"spot saved "+p.message)
	await hit("dvr/play")
	p.process(.05)
	expect(p.playing and is_equal_approx(p.tape.cursor_ms,50.),"forward")
	for i in 4:Driver.press(KEY_TAB)
	p.process(.02)
	expect(is_equal_approx(p.tape.cursor_ms,30.),"reverse")
	Driver.press(KEY_SPACE)
	Driver.press(KEY_TAB)
	Driver.press(KEY_I)
	expect(not p.instruments and not p.playing,"transport and overlay")
	Driver.press(KEY_I)
	Driver.press(KEY_END)
	Driver.press(KEY_LEFT)
	await shot("review")
	expect(sim.state==frozen and sim.core.telemetry()==frozen,"view kept live physics unchanged")
	await hit("dvr/save")
	expect(p.saved_slot==1 and p.library.list_recordings().size()==1,"clip saved "+p.message)
	await hit("dvr/library")
	await hit("dvr/delete/1")
	await hit("dvr/erase/1")
	expect(p.library.list_recordings().is_empty(),"confirmed test slot removed")
	await hit("dvr/latest")
	expect(p.can_save() and p.tape==p.live,"deleting a saved copy leaves the live recording available")
	await hit("dvr/save")
	expect(p.saved_slot==1 and p.library.list_recordings().size()==1,"save the same paused run again")
	await hit("dvr/ghost")
	expect(p.reference==p.tape and p._ghost_pending,"fresh launch required for ghost")
	p._seek(branch.tick+3.)
	expect(p.can_retry() and p.journal.snap(p.tape.cursor_ms)==branch.tick,"measured tick selection")
	await hit("dvr/retry")
	expect(p.panel=="retry" and p.journal.working,"retry started")
	await shot("retry")
	for i in 1000:
		if p.panel!="retry":break
		p.process(.01)
	expect(sim.page=="pause" and p.panel=="" and p.journal.ready,"retry reached goal "+p.journal.error)
	expect(not p.failed and sim.state==branch and sim.pending_hold,"exact restored point "+sim.note)
	expect(sim.feed.eye==station and is_equal_approx(sim.feed.time,branch.tick*.001),"retry kept the launch and video clock")
	if not failures.is_empty():return
	expect(p.live.count==1 and p.live.end_tick==branch.tick,"new branch hides the future")
	await shot("restored")
	Driver.press(KEY_ESCAPE)
	fly(35)
	expect(sim.state==branch and sim.sampled.ready,"no automatic rearm after retry")
	Driver.press(KEY_F)
	fly(10)
	expect(sim.state.tick>branch.tick and sim.state.armed,"new input after retry")
	Driver.press(KEY_R)
	expect(sim.state.tick==0 and not sim.state.armed and not p._ghost_pending,"fresh reset")
	fly(32)
	Driver.press(KEY_F)
	fly(10)
	Driver.key(KEY_SPACE,true)
	fly(51)
	Driver.key(KEY_SPACE,false)
	fly(101)
	expect(p.ghost.running and p.ghost.reference_ms==sim.state.tick,"ghost alignment")
	var framing=sim.camera.unproject_position(p.ghost.pose.origin)/sim.get_viewport().get_visible_rect().size
	print("PRACTICE_FRAMING ",framing," / ",p.ghost.status," / ",p.ghost.distance_m)
	expect(p.ghost.visible and not sim.camera.is_position_behind(p.ghost.pose.origin) and Rect2(.1,.1,.8,.8).has_point(framing),"ghost in view "+str(framing))
	await shot("ghost")
	Driver.press(KEY_ESCAPE)
	await hit("practice")
	expect(p.panel=="view","pause button")
	await hit("dvr/library")
	expect(p.rows.size()==1,"one local item")
	await shot("clips")
	await hit("dvr/delete/1")
	expect(p.confirm==1,"confirmation")
	await hit("dvr/keep")
	expect(p.confirm==0 and p.library.list_recordings().size()==1,"deletion canceled")
	await hit("dvr/spots")
	await shot("spots")
	await hit("dvr/open/1")
	expect(sim.page=="flight" and not sim.state.armed and p.spot_slot==1 and p.reference==null,"launch spot")
	expect(p.live!=null and p.live.pad_id=="" and p.journal.valid,"custom origin")
	fly(10)
	Driver.press(KEY_R)
	expect(p.spot_slot==1 and not sim.state.armed,"repeat custom launch")
	Driver.press(KEY_ESCAPE)
	await hit("home")
	expect(sim.page=="home" and p.spot_slot==0,"stock pad retained")


func verify():
	await hit("practice")
	expect(p.panel=="library" and p.rows.size()==1,"saved recording")
	await hit("dvr/open/1")
	if p.panel!="view":
		expect(false,"open recording "+p.message)
		return
	expect(p.tape.duration_ms==duration and p.tape.first_arm_tick()>0,"saved length")
	expect(not p.can_retry() and not p.can_save() and p.can_ghost(),"saved tape is read-only")
	await hit("dvr/ghost")
	expect(p.reference!=null,"ghost available")
	await hit("dvr/library")
	await hit("dvr/clear")
	expect(not p.reference,"ghost cleared")
	await hit("dvr/spots")
	expect(p.rows.size()==1,"saved launch")
	await hit("dvr/open/1")
	expect(sim.page=="flight" and p.spot_slot==1 and not sim.state.armed,"return to saved pad")
	Driver.press(KEY_ESCAPE)
	await hit("home")


func tune() -> String:
	return FileAccess.get_sha256(sim.saves.directory().path_join("controller.eeprom"))


func run(g):
	sim = g
	sim.set_process(false)
	p = sim.practice
	var restore = "--restore-practice" in sim.args
	expect(sim.fc.active and sim.fc.port==0,"virtual controller offline")
	if not restore:original=tune()
	expect(original.length()==64 and tune()==original,"original tune")
	if failures.is_empty() and not restore:await check_live()
	if failures.is_empty():await verify()
	expect(tune()==original,"tune preserved")
	if failures.is_empty() and not restore:
		var receipt=FileAccess.open(MARK,FileAccess.WRITE)
		expect(receipt!=null,"write restart receipt")
		if receipt:
			receipt.store_string(sim.BUILD+"\n"+original+"\n"+str(duration))
			receipt.close()
	sim._stop_sound()
	sim.player.stream=null
	await sim.get_tree().create_timer(.15).timeout
	print("KILN_PRACTICE ","restart " if restore else "save ",checks," checks ",("PASS" if failures.is_empty() else "FAIL"))
	end(sim)
