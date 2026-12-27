extends "res://SetupTest.gd"
## Round-trip a matched aircraft, both video kits and a linked parts change.
## Only the private runner's first successful process may authorize its second.

const MARK="user://kiln-parts-test.txt"
var sim
var original_hash=""

func approved(g):
	if not isolated(g):return false
	if "--restore-parts" in g.args:
		if not FileAccess.file_exists(MARK):return false
		var lines=FileAccess.get_file_as_string(MARK).split("\n")
		if lines.size()!=2 or lines[0]!=g.BUILD or lines[1].length()!=64:return false
		original_hash=lines[1]
		return true
	if FileAccess.file_exists(MARK) or DirAccess.dir_exists_absolute("user://aircraft"):return false
	for suffix in ["",".bak",".new",".bak.new"]:
		if FileAccess.file_exists(Profiles.FILE+suffix):return false
	return true

func refresh():
	sim.studio.pose(sim.preview_clock,true)
	sim.deck.queue_redraw()
	await sim.get_tree().process_frame
	if sim.headless:RenderingServer.force_draw(false)
	else:await RenderingServer.frame_post_draw

func shot(name):
	if sim.headless:return
	await refresh()
	await Inspect.grab(sim,sim.out_dir,name)

func hit(id):
	await refresh()
	for target in sim.deck.targets:
		if target[1]==id:
			var pos=target[0].get_center()
			expect(Rect2(Vector2.ZERO,sim.deck.size).has_point(pos),"inside "+id)
			click(sim,pos)
			return
	expect(false,"missing "+id+" on "+sim.page)

func first_tune():
	return FileAccess.get_sha256(sim.saves.directory(0).path_join("controller.eeprom"))

func try_part(slot,id):
	sim.slot=Parts.slots().find(slot)
	Driver.press(KEY_P)
	await hit("pr/item/"+id)
	expect(sim.page=="parts" and sim.part_review.plan.after[slot]==id,"selected "+id)

func fit(slot,id):
	await try_part(slot,id)
	Driver.press(KEY_ENTER)
	expect(sim.page=="bench" and sim.aircraft.parts[slot]==id and sim.fc.active,"fitted "+id)

func kit(hd):
	var parts=sim.aircraft.parts
	expect(sim.spec.hd==hd and sim.fc.active,"format open")
	expect(sim.state.camera_lag==(16 if hd else 11),"active video delay follows the kit")
	if hd:
		expect(parts.camera=="hd_sprint" and parts.vtx=="hd_dash" and parts.goggles=="hd_fast","three HD choices")
		expect(sim.aircraft.tilt==37 and sim.aircraft.fov==123 and sim.spec.video_latency_ms==16,"HD optics and delay")
	else:
		expect(parts.camera=="sd_nano" and parts.vtx=="sd_pico" and parts.goggles=="sd_box","three analog choices")
		expect(sim.aircraft.tilt==29 and sim.aircraft.fov==117 and sim.spec.video_latency_ms==11,"analog optics and delay")

func build():
	var r=sim.part_review
	sim.aircraft.match_data={"grams":750,"milliohm":50,"charge":75}
	sim.rebuild()
	expect(sim.saves.store() and sim.spec.grams==750,"matched stock aircraft")
	original_hash=first_tune()
	expect(original_hash.length()==64,"original controller image")
	var before=sim.aircraft.duplicate(true)
	sim.action("options")
	sim.action("format")
	expect(sim.page=="parts" and r.plan.cleared==["grams"],"Settings protects matched mass")
	Driver.press(KEY_ESCAPE)
	expect(sim.page=="options" and sim.aircraft==before and sim.spec.hd,"cancel linked change in Settings")
	sim.action("delay/open")
	sim.action("delay/parts")
	expect(sim.spec.camera_lag==28,"stock HD delay")
	sim.action("home")
	Driver.press(KEY_B)
	sim.note=""
	await shot("workbench-stock")
	await try_part("frame","dash212")
	expect(r.plan.linked.size()==3 and r.plan.cleared==["grams"],"linked stack and prop, pack inputs stay")
	await shot("workbench-build")
	Driver.press(KEY_TAB)
	expect(r.current_view and sim.aircraft==before,"compare without committing")
	Driver.press(KEY_ESCAPE)
	expect(sim.page=="bench" and sim.saves.active()==before and first_tune()==original_hash,"discard")
	# Walk the catalog backwards, including wraparound. New classes can add
	# frames between the stock build and Dash. Each step is a fresh preview.
	var frames=[]
	for frame in Parts.options("frame"):frames.append(frame.id)
	var start=frames.find(before.parts.frame)
	var dash=frames.find("dash212")
	expect(start>=0 and dash>=0 and start!=dash,"stock and race frames available")
	if start<0 or dash<0 or start==dash:return
	for step in range(1,posmod(start-dash,frames.size())+1):
		var expected=frames[posmod(start-step,frames.size())]
		Driver.press(KEY_LEFT)
		expect(sim.page=="parts" and r.plan.after.frame==expected and "grams" in r.plan.cleared,
			"stepper guards matched mass for "+expected)
		expect(sim.aircraft==before and sim.saves.active()==before,"preview preserves original "+expected)
		if sim.page!="parts":return
	expect(r.plan.after.frame=="dash212" and r.plan.cleared==["grams"],"race frame keeps matched pack")
	await hit("pr/copy")
	expect(sim.page=="bench" and sim.saves.index==1 and sim.saves.airframes.size()==2,"new copy selected")
	if sim.saves.index!=1:return
	var parts=sim.aircraft.parts
	expect(parts.frame=="dash212" and parts.prop=="tri5038" and parts.fc=="f7_mini" and parts.esc=="mini52","linked fit")
	expect(sim.aircraft.match_data=={"milliohm":50,"charge":75} and sim.saves.airframes[0]==before,"matched original intact")
	sim.note=""
	await shot("workbench-dash")
	var path=sim.saves.file_path
	var fitted=sim.aircraft.duplicate(true)
	sim.saves.file_path="user://missing-parent/invalid.json"
	expect(not sim.apply_part("camera","sd_nano",false),"storage failure rejected")
	sim.saves.file_path=path
	expect(sim.aircraft==fitted and sim.spec.hd and sim.fc.active,"previous kit and tune recovered")
	await fit("camera","hd_sprint")
	expect(sim.aircraft.tilt==35 and sim.aircraft.fov==124,"race lens defaults")
	await fit("vtx","hd_dash")
	await fit("goggles","hd_fast")
	sim.aircraft.tilt=37
	sim.aircraft.fov=123
	await try_part("camera","sd_nano")
	sim.note=""
	await shot("workbench-analog")
	await hit("pr/apply")
	expect(sim.aircraft.tilt==27 and sim.aircraft.fov==120,"nano lens defaults")
	await fit("vtx","sd_pico")
	await fit("goggles","sd_box")
	sim.aircraft.tilt=29
	sim.aircraft.fov=117
	sim.action("options")
	sim.action("format")
	kit(true)
	sim.action("format")
	kit(false)
	sim.action("bench")
	sim.aircraft.motor_limit=50
	await try_part("motor","m2550")
	expect(r.plan.after.battery=="p4s1500" and r.plan.cleared.size()==2 and r.proposed.cells==4,"4S pairing and pack reset")
	sim.note=""
	await shot("workbench-4s")
	Driver.press(KEY_ENTER)
	expect(sim.spec.cells==4 and sim.aircraft.match_data.is_empty() and sim.state.motor_limit==50,"4S changes and existing motor limit")
	sim.aircraft.motor_limit=100
	await try_part("prop","bi5240")
	expect(r.plan.after.frame=="brace235","wide prop requires more clearance")
	sim.note=""
	await shot("workbench-clearance")
	Driver.press(KEY_ENTER)
	expect(sim.saves.store(),"persist build")

func verify():
	expect(sim.saves.airframes.size()==2 and sim.saves.index==1,"selected copy")
	if sim.saves.airframes.size()!=2:return
	var stock=sim.saves.airframes[0]
	expect(first_tune()==original_hash and stock.parts==Parts.defaults(),"stock tune and parts unchanged")
	expect(stock.match_data=={"grams":750,"milliohm":50,"charge":75},"all original inputs")
	expect(sim.aircraft.parts.frame=="brace235" and sim.aircraft.parts.prop=="bi5240" and sim.spec.cells==4,"wide 4S build")
	kit(false)
	sim.action("options")
	sim.action("format")
	kit(true)
	sim.action("format")
	kit(false)
	sim.action("bench")
	sim.slot=Parts.slots().find("prop")
	sim.note=""
	await shot("workbench-flight-ready")
	Driver.press(KEY_ENTER)
	expect(sim.page=="flight" and not sim.state.armed,"free flight disarmed")
	if sim.page!="flight":return
	for i in 10:sim.flight(.01)
	expect(sim.glyphs.texture==null,"no stale 6S boot reading")
	for i in 10:sim.flight(.01)
	var cells=sim.core.osd_cells()
	var volts=""
	for cell in cells:
		if cell>32 and cell<=126:volts+=char(cell)
	expect(sim.glyphs.texture!=null and volts.contains("16.8") and not volts.contains("25.2"),"live 4S voltage before arming")
	for i in 180:sim.core.tick(.01,Vector4.ZERO,false,false)
	var a=sim.core.telemetry()
	for i in 580:sim.core.tick(.1,Vector4.ZERO,false,false)
	var b=sim.core.telemetry()
	expect(a.p==b.p and a.q==b.q and b.tick-a.tick==58000 and b.drops==0,"one minute on the pad")
	for i in 10:sim.core.tick(.01,Vector4.ZERO,true,false)
	for i in 40:sim.core.tick(.01,Vector4(0,0,0,.70),true,false)
	sim.state=sim.core.telemetry()
	expect(sim.state.armed and sim.state.p.y>b.p.y+.15 and sim.state.v.y>1. and sim.state.drops==0,"arm and lift after wait")
	print("KILN_PARTS 4S pad displacement ",a.p.distance_to(b.p)," m, climb ",sim.state.p.y-b.p.y," m at ",sim.state.v.y," m/s")
	# Let each audio stream start mixing before stopping or replacing it.
	await sim.get_tree().create_timer(.08).timeout
	Driver.press(KEY_R)
	expect(not sim.state.armed and sim.state.rpm==Vector4.ZERO,"reset unpowered")
	await sim.get_tree().create_timer(.08).timeout
	Driver.press(KEY_ESCAPE)
	sim.action("home")
	expect(sim.page=="home" and first_tune()==original_hash,"return with original tune")

func run(host):
	sim=host
	sim.set_process(false)
	var restore="--restore-parts" in sim.args
	expect(sim.fc.active and sim.fc.port==0,"private controller")
	if failures.is_empty() and not restore:await build()
	if failures.is_empty():await verify()
	if failures.is_empty() and not restore:
		var receipt=FileAccess.open(MARK,FileAccess.WRITE)
		expect(receipt!=null,"write restart receipt")
		if receipt:
			receipt.store_string(sim.BUILD+"\n"+original_hash)
			receipt.close()
	sim._stop_sound()
	sim.player.stream=null
	await sim.get_tree().create_timer(.15).timeout
	sim.core.controller("close","",0)
	print("KILN_PARTS ","restart " if restore else "save ",checks," checks ",("PASS" if failures.is_empty() else "FAIL"))
	sim.get_tree().quit(0 if failures.is_empty() else 7)
