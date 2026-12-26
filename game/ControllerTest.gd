extends "res://SetupTest.gd"
## Two processes, one private aircraft pair. The second phase requires a marker
## written only after the first completed all save and flight checks.

const MARK="user://kiln-controller-test.txt"
const Layout=preload("res://aircraft/OsdEditor.gd")
var sim
var t

func approved(g):
	if not isolated(g):return false
	if "--restore-controller" in g.args:
		return FileAccess.file_exists(MARK) and FileAccess.get_file_as_string(MARK)==g.BUILD
	if FileAccess.file_exists(MARK) or DirAccess.dir_exists_absolute("user://aircraft"):return false
	for suffix in ["",".bak",".new",".bak.new"]:
		if FileAccess.file_exists(Profiles.FILE+suffix):return false
	return true

func refresh():
	sim.deck.queue_redraw()
	await sim.get_tree().process_frame
	if sim.headless:RenderingServer.force_draw(false)
	else:await RenderingServer.frame_post_draw

func shot(name):
	if sim.headless:return
	# The fixture has disabled the normal process loop. Refresh after the
	# last click or gesture so this readback belongs to the asserted state.
	await refresh()
	await Inspect.grab(sim,sim.out_dir,name)

func hit(id):
	await refresh()
	for target in sim.deck.targets:
		if target[1]==id:
			var point=target[0].get_center()
			expect(sim.deck.size.x>=point.x and point.x>0 and point.y>0 and sim.deck.size.y>=point.y,"inside "+id)
			click(sim,point)
			return
	expect(false,"missing "+id+" on "+sim.page+" / "+t.tab)

func cycle_sticks(count):
	for i in count:sim.flight(.01)

func keys(codes,count=12):
	for code in codes:Driver.key(code,true)
	cycle_sticks(count)
	for code in codes:Driver.key(code,false)
	cycle_sticks(35)

func capture_sticks():
	keys([KEY_SPACE,KEY_Q,KEY_W],98)
	expect(sim.stick_menu.active and not sim.state.armed,"menu gesture never arms")

func check_sticks():
	sim.launch()
	expect(sim.page=="flight" and not sim.state.armed,"clean launch")
	cycle_sticks(35)
	var start=sim.fc.warn
	await capture_sticks()
	await shot("stick-menu")
	keys([KEY_S])
	keys([KEY_S])
	keys([KEY_D])
	keys([KEY_D])
	keys([KEY_Q])
	keys([KEY_S])
	keys([KEY_D])
	await shot("stick-confirm")
	keys([KEY_E],85)
	expect(not sim.stick_menu.active and sim.fc.warn==start+1 and not sim.sampled.armed,"commit via sticks")
	capture_sticks()
	keys([KEY_F])
	expect(not sim.stick_menu.active and not sim.state.armed and sim.fc.warn==start+1,"F cancels without arming")
	cycle_sticks(28)
	expect(sim.sampled.ready,"new neutral hold")
	Driver.press(KEY_F)
	cycle_sticks(12)
	expect(sim.sampled.armed and sim.state.armed,"fresh arming edge")
	for pair in [[KEY_8,1],[KEY_9,2],[KEY_7,0]]:
		Driver.press(pair[0])
		cycle_sticks(8)
		expect(sim.state.armed and sim.state.get("modes",-1)==pair[1],"observed mode "+str(pair[1]))
		if pair[1]==1:await shot("angle-flight")
	Driver.press(KEY_F)
	cycle_sticks(4)
	expect(not sim.state.armed,"explicit disarm")
	sim.pause_flight()
	sim.action("back")

func osd_drag():
	await hit("t/osd")
	t.poll(.1)
	await refresh()
	var rect=t.preview_rect
	var unit=rect.size/Vector2(t.canvas())
	var start=rect.position+(Vector2(t.draft_xy)+Vector2(.3,.4))*unit
	var dest=rect.position+Vector2(38.3,6.4)*unit
	var e=InputEventMouseButton.new()
	e.set_meta("kiln_fixture",true)
	e.button_index=MOUSE_BUTTON_LEFT
	e.position=start
	e.pressed=true
	sim._input(e)
	var move=InputEventMouseMotion.new()
	move.set_meta("kiln_fixture",true)
	move.button_mask=MOUSE_BUTTON_MASK_LEFT
	move.position=dest
	sim._input(move)
	e.position=dest
	e.pressed=false
	sim._input(e)
	expect(not t.layout.dragging and t.draft_xy==Vector2i(38,6),"HD grip and drop")
	await hit("t/layout/warnings")
	await refresh()
	click(sim,rect.position+Vector2(8.2,9.4)*unit)
	await shot("osd-draft")
	await hit("t/save")
	expect(sim.fc.vbat_pos==HD and Layout.position(sim.fc.warnings_pos)==Vector2i(8,9),"both HD positions committed")
	t.poll(.1)
	await shot("osd-live")
	sim.action("back")
	sim.action("format")
	expect(not sim.spec.hd,"PAL chain")
	sim.open_menu("fc")
	await hit("t/osd")
	t.poll(.1)
	await refresh()
	click(sim,t.preview_rect.position+Vector2(12.4,10.4)*t.preview_rect.size/Vector2(t.canvas()))
	await hit("t/save")
	expect(sim.fc.vbat_pos==SD,"PAL position committed")
	t.poll(.1)
	await shot("osd-pal")
	sim.action("back")
	sim.action("format")
	expect(sim.spec.hd and sim.fc.vbat_pos==HD,"HD bank restored")

func exercise_ui():
	await hit("bench")
	await hit("match")
	await hit("match/grams-fast+")
	expect(sim.match_view.dirty and sim.spec.grams==670,"match uses draft")
	await hit("home")
	expect(sim.page=="match","guard match during navigation")
	sim.note=""
	await shot("match")
	await hit("match/save")
	expect(sim.page=="bench" and sim.spec.grams==720,"saved pilot mass")
	await hit("fc")
	await hit("t/setup")
	await hit("t/setup/level")
	await hit("t/setup/roll+")
	await hit("t/setup/pitch-")
	t.poll(.04)
	expect(t.setup_view.angles==Vector3(15,-15,0),"tilted preview")
	await shot("setup")
	await hit("t/setup/follow")
	expect(t.setup_view.following,"return to simulated posture")
	await hit("t/receiver")
	t.poll(.02)
	expect(not sim.rx.connected and not sim.sampled.armed,"no equipment")
	await shot("receiver")
	await hit("t/rates")
	await hit("t/profile/rates+")
	expect(sim.fc.rate_profile==1,"second rate profile")
	await hit("t/profile/rates-")
	await hit("t/profile/pid+")
	expect(sim.fc.pid_profile==1 and sim.fc.rate_profile==0,"independent selectors")
	await hit("t/rate_01+")
	await hit("t/save")
	expect(sim.fc.srate.x==71,"roll rate applied")
	await shot("rates")
	await hit("t/pid")
	var p=sim.fc.p.x
	await hit("t/gain/p_roll+")
	sim.action("t/receiver")
	sim.action("t/profile/pid-")
	expect(t.dirty and t.tab=="pid" and sim.fc.pid_profile==1 and sim.fc.p.x==p,"protected gain draft")
	sim.note=""
	await shot("gains")
	await hit("t/save")
	expect(sim.fc.p.x==p+1 and not t.dirty,"PID readback")
	await hit("t/modes")
	await hit("t/mode/angle/1500")
	await hit("t/mode/horizon/2000")
	Driver.press(KEY_9)
	expect(t.modes.preview==2000 and sim.aux_position==1000,"preview isolated")
	await shot("modes")
	await hit("t/save")
	expect(sim.aircraft.mode_ranges=={"angle":1500,"horizon":2000},"mode persistence")
	await hit("t/motors")
	await hit("t/motor/limit75")
	await hit("t/motor/half")
	await hit("t/motor/m2")
	expect(is_equal_approx(t.motors.output(1),37.5) and sim.state.rpm==Vector4.ZERO,"read-only preview")
	await shot("motors")
	await hit("t/save")
	expect(sim.aircraft.motor_limit==75 and sim.state.motor_limit==75,"applied mixer cap")
	await hit("t/battery")
	await hit("t/power/charge-")
	await hit("t/power/milliohm+")
	await hit("t/power/warn+")
	await shot("battery")
	await hit("t/save")
	expect(sim.fc.warn==351 and sim.spec.grams==720 and is_equal_approx(sim.spec.soc,.99) and is_equal_approx(sim.spec.resistance_ohm,.025),"pack and alert")
	await osd_drag()
	expect(not sim.aircraft.match_data.has("grams") and sim.aircraft.match_data.charge==99,"new camera invalidates weight only")
	await hit("bench")
	await hit("match")
	await hit("match/grams-fast+")
	await hit("match/save")
	await hit("fc")
	await hit("t/import")
	await shot("presets")
	await hit("t/preset/cinematic")
	expect(t.allowed and sim.saves.airframes.size()==1,"preview only")
	await shot("preview")
	await hit("t/importcopy")
	expect(sim.saves.airframes.size()==2 and sim.saves.index==1 and sim.fc.srate.x==38,"preset applied to copy")
	await shot("receipt")
	sim.action("back")
	await check_sticks()

func verify_pair():
	expect(sim.saves.airframes.size()==2 and sim.saves.index==1,"second aircraft selected")
	expect(sim.fc.active and sim.fc.srate.x==38 and sim.fc.warn==352 and sim.fc.pid_profile==1,"copy tune retained")
	expect(sim.spec.grams==720 and sim.state.motor_limit==75 and sim.aircraft.mode_ranges.horizon==2000,"copy model retained")
	expect(sim.fc.vbat_pos==HD and Layout.position(sim.fc.warnings_pos)==Vector2i(8,9),"HD retained")
	var saved=sim.fc.p
	sim.action("bike-")
	expect(sim.saves.index==0 and sim.fc.srate.x==71 and sim.fc.warn==351 and sim.fc.p==saved,"original independent of copy")
	sim.action("bike+")
	expect(sim.fc.port==0 and sim.saves.index==1 and sim.state.rpm==Vector4.ZERO,"no listener or running motor")

func run(host):
	sim=host
	t=sim.tuning
	sim.set_process(false)
	var restore="--restore-controller" in sim.args
	expect(sim.fc.active and sim.fc.get("modes_available",false) and sim.fc.port==0,"virtual controller present")
	if failures.is_empty() and not restore:await exercise_ui()
	if failures.is_empty():verify_pair()
	if not restore and failures.is_empty():
		var out=FileAccess.open(MARK,FileAccess.WRITE)
		expect(out!=null,"private fixture receipt")
		if out:
			out.store_string(sim.BUILD)
			out.close()
	sim._stop_sound()
	sim.player.stream=null
	print("KILN_CONTROLLER ","restart " if restore else "save ",checks," checks ",("PASS" if failures.is_empty() else "FAIL"))
	end(sim)
