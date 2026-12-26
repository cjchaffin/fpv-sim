extends RefCounted
# Synthetic profiles only. Every destructive fixture lives under the isolated
# runner's unique QA directory, never in the pilot's actual hangar.
const Inspect=preload("res://Inspection.gd")
const Profiles=preload("res://Profiles.gd")
const Parts=preload("res://catalog/Catalog.gd")
const Driver=preload("res://PilotTest.gd")
const HD=2048+1024+32*6+6 # column 38, row 6, zero based
const SD=2048+32*10+12
var failures=[]
var checks=0

func expect(value,name):
	checks+=1
	if not value:
		failures.append(name)
		print("FAIL ",name)

func end(sim):
	sim.core.controller("close","",0)
	print("KILN_SETUP ",checks," checks, ",("PASS" if failures.is_empty() else str(failures)))
	sim.get_tree().quit(0 if failures.is_empty() else 7)

func isolated(sim):
	var output=sim.out_dir.replace("\\","/").simplify_path()
	var work=output.get_base_dir()
	var path=OS.get_user_data_dir().replace("\\","/").simplify_path()
	if not output.is_absolute_path() or work.get_file()!="work" or not path.begins_with(work+"/"):return false
	# run.py can deliberately reuse a named profile for a restart test.
	# Both that profile and the capture tag must live directly under work.
	var relative=path.trim_prefix(work+"/").split("/")
	return relative.size()==3 and relative[0]!="" and relative[1]=="roaming" and relative[2]=="KilnFPV"

func motion(core,expected):
	core.reset(Vector3(0,40,0),0)
	for i in 22:core.tick(.01,Vector4.ZERO,false,false)
	for i in 25:core.tick(.01,Vector4.ZERO,true,false)
	expect(core.telemetry().armed,"arm after setup")
	for i in 12:core.tick(.01,Vector4(1,0,0,.39),true,false)
	var t=core.telemetry()
	print("COMMAND measured setpoint ",t.target.x,"°/s, gyro ",t.rates.x,"°/s at 120 ms, expected ",expected)
	expect(absf(t.target.x-expected)<2.1,"commanded roll rate")
	expect(t.rates.x>expected*.48,"roll acceleration")
	expect(t.drops==0,"no simulation loss")
	core.reset(Vector3(0,40,0),0)

func voltage(core,hd,x,y):
	var cols=53 if hd else 30
	var rows=20 if hd else 16
	for i in 32:core.tick(.02,Vector4.ZERO,false,true)
	var index=y*cols+x
	var cells=core.osd_cells()
	expect(cells.size()==cols*rows,"firmware canvas size")
	if cells.size()!=cols*rows:return
	var v=cells.slice(index,index+7)
	print("OSD ",cols,"x",rows," @ ",x,",",y," cells ",v)
	expect(v.has(50) and v.has(53),"25 V at moved OSD origin")
	var pixels=core.osd_delta(1280 if hd else 960,720,true)
	expect(not pixels.is_empty(),"OSD raster")
	expect(core.osd_delta(1280 if hd else 960,720,false).is_empty(),"unchanged canvas bypass")
	for i in 20:core.tick(.01,Vector4.ZERO,true,false)
	for i in 80:core.tick(.01,Vector4(0,0,0,.78),true,false)
	var live=core.osd_cells().slice(index,index+7)
	print("OSD loaded ",core.telemetry().volts," V ",live)
	expect(live!=v and live.has(50),"live voltage changes with load")
	core.reset(Vector3(0,40,0),0)

func read_back(sim):
	if not isolated(sim):
		expect(false,"must use isolated runner")
		end(sim)
		return
	var core=sim.core
	var s=sim.saves
	expect(s.restore(),"recover profile after process restart")
	var app="--app-read" in sim.args
	expect(s.airframes.size()==(1 if app else 2),"preserve airframes")
	if not failures.is_empty():
		end(sim)
		return
	var p=Parts.spec(s.active().parts)
	core.configure(p)
	var f=core.controller("open",s.directory(),1)
	expect(f.active and f.port==0 and f.type==3,"private open")
	if not f.active:
		end(sim)
		return
	if app:
		expect(f.srate==Vector3i(82,70,56) and f.warn==362 and f.vbat_pos==10273,"three App edits after process restart")
		voltage(core,true,1,1)
		motion(core,820.)
	else:
		expect(s.index==1 and p.hd and s.active().tilt==26 and s.active().fov==120,"selected HD camera settings")
		expect(s.active().name=="Long session" and s.active().parts.battery=="p1550" and p.grams==710,"name and battery after restart")
		expect(s.airframes[0].parts.battery=="p1300" and s.airframes[0].name=="K5 Freestyle","source build unchanged")
		expect(s.active().optics.has("sd_cam") and s.active().optics.sd_cam==[33,105],"alternate lens memory after restart")
		expect(s.global_settings.latency and not s.global_settings.lens,"global delay and clean lens")
		expect(f.srate==Vector3i(76,72,60) and f.warn==359 and f.vbat_pos==HD and f.expo.x==23,"imported data and HD edit")
		voltage(core,true,38,6)
		motion(core,760.)
		f=core.controller("open",s.directory(),0)
		expect(f.vbat_pos==SD and f.hd==0 and f.srate.x==76 and f.warn==359,"independent SD layout with shared tune")
		voltage(core,false,12,10)
		f=core.controller("open",s.directory(0),1)
		expect(f.vbat_pos==2081 and f.srate.x==71 and f.warn==350,"unedited source except explicit rate")
		motion(core,710.)
		backups(sim)
	end(sim)

func put(path,bytes):
	var f=FileAccess.open(path,FileAccess.WRITE)
	if not f:
		expect(false,"fixture write")
		return
	f.store_buffer(bytes)
	f.close()

func backups(sim):
	var path=sim.out_dir.path_join("test-hangar.json")
	var test=Profiles.new(path)
	test.active().name="First"
	expect(test.store(),"fixture store")
	test.active().name="Second"
	expect(test.store(),"fixture rotate")
	put(path,'{"version":1,"airframes":[],"options":{}}'.to_utf8_buffer())
	var restored=Profiles.new(path)
	expect(restored.restore() and restored.active().name=="First","recover schema-invalid primary")
	restored.active().name="Third"
	expect(restored.store(),"write following recovery")
	var from_backup=Profiles.new(path+".bak")
	expect(from_backup.restore() and from_backup.active().name=="First","good backup protected")
	for name in ["../k5","AUX","con","..","k:","", "com1","foo/../../"]:
		expect(not test.safe_id(name),"reject unsafe identifier")
	var legacy=test.file_path+".legacy"
	put(legacy,'{"version":1,"options":{"volume":-9,"limit":15},"airframes":[{"id":"k5","name":"K5","parts":{"camera":"bad"},"tilt":98,"fov":-24}]}'.to_utf8_buffer())
	test=Profiles.new(legacy)
	expect(test.restore() and test.active().parts.camera=="hd_cam","invalid catalog fallback")
	expect(test.active().tilt==60 and test.active().fov==75 and test.global_settings.volume==0 and test.global_settings.limit==165,"clamp persisted values")
	var full={"version":1,"options":{"active":"k2"},"airframes":[{"id":"k5","parts":{}},{"id":"k2","name":"Spare","parts":{}}]}
	var baseline=JSON.stringify(full).to_utf8_buffer()
	for damage in ["row","duplicate","missing","version","active"]:
		var damaged=full.duplicate(true)
		match damage:
			"row":damaged.airframes[1].parts=3
			"duplicate":damaged.airframes[1].id="k5"
			"missing":damaged.airframes.pop_back()
			"version":damaged.version={}
			"active":damaged.options.active=[]
		var fixture=path+"."+damage
		put(fixture+".bak",baseline)
		var broken=JSON.stringify(damaged).to_utf8_buffer()
		put(fixture,broken)
		var previous=Profiles.new(fixture)
		expect(previous.restore() and previous.airframes.size()==2 and previous.active().id=="k2","complete backup over "+damage)
		expect(previous.store() and FileAccess.get_file_as_bytes(fixture+".bak")==baseline,"preserved full backup "+damage)
		var kept=false
		for file in DirAccess.get_files_at(sim.out_dir):
			if file.begins_with(fixture.get_file()+".recovery-") and FileAccess.get_file_as_bytes(sim.out_dir.path_join(file))==broken:kept=true
		expect(kept,"damaged original retained "+damage)
	var future=path+".future"
	put(future+".bak",baseline)
	var future_body='{"version":11}'.to_utf8_buffer()
	put(future,future_body)
	test=Profiles.new(future)
	expect(not test.restore() and not test.allow_write and test.active().controller=="acro","future format temporary Acro")
	expect(not test.store() and not test.duplicate_active(true) and FileAccess.get_file_as_bytes(future)==future_body,"future file protected")
	var unusual=path+".unusual"
	put(unusual,'{"version":1,"options":{},"airframes":[{"id":"k3","parts":{},"controller":[],"last_hd":22}]}'.to_utf8_buffer())
	test=Profiles.new(unusual)
	expect(test.restore() and test.active().controller=="firmware" and test.active().last_hd=="hd_cam","normalize optional values")
	test.active().id="fault_"+str(Time.get_ticks_usec())
	expect(DirAccess.make_dir_recursive_absolute(test.directory())==OK,"blank profile")
	expect(not test.duplicate_active(),"missing EEPROM rejected")
	put(test.directory().path_join("controller.eeprom"),PackedByteArray([1]))
	expect(not test.duplicate_active() and test.airframes.size()==1,"truncated EEPROM rejected")

func click(sim,pos):
	for down in [true,false]:
		var e=InputEventMouseButton.new()
		e.set_meta("kiln_fixture",true)
		e.button_index=MOUSE_BUTTON_LEFT
		e.position=pos
		e.pressed=down
		sim._input(e)

func grid(sim,x,y):
	var t=sim.tuning
	sim.action("t/osd")
	await sim.get_tree().process_frame
	await RenderingServer.frame_post_draw
	var xy=Vector2(x+.4,y+.4)
	click(sim,t.preview_rect.position+xy*t.preview_rect.size/Vector2(t.canvas()))
	expect(t.draft_xy==Vector2i(x,y),"preview click")
	sim.action("t/save")
	expect(not t.dirty,"committed voltage move")
	for i in 12:await sim.get_tree().process_frame

func write(sim):
	if not isolated(sim) or sim.saves.airframes.size()!=1 or sim.fc.get("srate",Vector3i.ZERO).x!=70:
		expect(false,"new isolated profile required")
		end(sim)
		return
	var t=sim.tuning
	sim.action("fc")
	sim.action("t/rate_01+")
	expect(t.edit[0][1]==71 and sim.fc.srate.x==70,"edit stays staged")
	for id in ["back","controller","t/app","t/osd","t/launch"]:
		sim.action(id)
		expect(sim.page=="fc" and sim.fc.active and not sim.fc.port and t.tab=="rates" and t.edit[0][1]==71 and t.dirty,"retain draft on "+id)
	t.drop(PackedStringArray(["ignore-before-file-access"]))
	expect(t.dirty and t.tab=="rates" and t.edit[0][1]==71,"file drop keeps existing rate edits")
	await Inspect.grab(sim,sim.out_dir,"retained-rate")
	sim.action("t/undo")
	expect(not t.dirty and t.edit[0][1]==70,"explicit revert of staged rate")
	sim.action("t/rate_01+")
	sim.action("t/save")
	expect(sim.fc.srate.x==71 and t.dirty==false,"explicit rate save")
	sim.action("t/import")
	var input=sim.out_dir.path_join("example.txt")
	put(input,PackedByteArray([115,101,116,0,48]))
	t.file_copy(input)
	expect(not t.allowed and "Binary" in t.last_error,"reject NUL bytes")
	var too_big=PackedByteArray()
	too_big.resize(262145)
	put(input,too_big)
	t.file_copy(input)
	expect(not t.allowed and "256" in t.last_error,"reject oversized input")
	t.preview("set vbat_min_cell_voltage = 390","inverted warning")
	expect(not t.allowed and sim.fc.critical==330,"invalid pair blocked before mutation")
	sim.action("t/sample")
	for id in ["back","controller","t/app","t/launch","t/rates"]:
		sim.action(id)
		expect(sim.page=="fc" and t.tab=="import" and t.allowed and t.text_copy==t.SAMPLE and not sim.fc.port,"preserve preview on "+id)
	t.drop(PackedStringArray([input]))
	expect(t.allowed and t.text_copy==t.SAMPLE,"second drop cannot replace pending preview")
	await Inspect.grab(sim,sim.out_dir,"retained-import")
	sim.action("t/discard")
	expect(not t.allowed and t.text_copy=="" and t.report.is_empty(),"discard clears the preview")
	put(input,(t.SAMPLE+"# NEVER_PRINT_THIS\n").to_utf8_buffer())
	var before=FileAccess.get_sha256(input)
	sim.get_window().files_dropped.emit(PackedStringArray([input]))
	expect(t.allowed and "8 to apply, 1 to translate, 2 skipped, 2 hardware-specific"==t.summary,"file preview counts")
	expect(not str(t.report).contains("NEVER_PRINT_THIS"),"no raw comments")
	expect(sim.core.firmware_state().srate.x==71 and sim.saves.index==0,"nonmutating preview")
	sim.action("t/importcopy")
	expect(sim.saves.airframes.size()==2 and sim.saves.index==1 and sim.fc.warn==358 and sim.fc.srate.x==76 and t.text_copy=="","new private controller")
	expect(FileAccess.get_sha256(input)==before,"source text preserved")
	if sim.saves.index!=1:
		end(sim)
		return
	sim.note=""
	await Inspect.grab(sim,sim.out_dir,"copied")
	await grid(sim,38,6)
	expect(sim.fc.vbat_pos==HD,"packed HD move with column >31")
	sim.action("t/battery")
	sim.action("t/power/warn+")
	sim.action("t/save")
	expect(sim.fc.warn==359,"warning increment")
	sim.note=""
	await Inspect.grab(sim,sim.out_dir,"hd-layout")
	sim.action("options")
	sim.action("format")
	expect(not sim.spec.hd and sim.spec.compatible and sim.fc.vbat_pos!=HD,"analog conversion")
	sim.aircraft.tilt=33
	sim.aircraft.fov=105
	sim.action("fc")
	await grid(sim,12,10)
	expect(sim.fc.vbat_pos==SD,"PAL voltage moved")
	sim.note=""
	await Inspect.grab(sim,sim.out_dir,"sd-layout")
	sim.action("options")
	sim.action("format")
	sim.action("lens")
	sim.action("latency")
	sim.action("tilt+")
	sim.action("fov+")
	expect(sim.fc.vbat_pos==HD and sim.fc.warn==359 and sim.state.camera_lag==28,"HD retained on return")
	sim.action("bench")
	sim.action("bike-")
	expect(sim.fc.srate.x==71 and sim.fc.vbat_pos==2081 and sim.fc.warn==350,"source isolated")
	sim.action("bike+")
	expect(sim.fc.srate.x==76 and sim.fc.vbat_pos==HD and sim.fc.warn==359,"copy isolated")
	sim.action("rename")
	sim.workshop.name_box.text="  Long session  "
	sim.action("save-name")
	expect(sim.page=="bench" and not sim.workshop.name_box.visible and sim.aircraft.name=="Long session","renamed build")
	sim.select_part("battery","p1550")
	sim.action("compare")
	var view=sim.workshop
	expect(view.other.id=="k5" and view.measured[0][0][1]==710 and view.measured[1][0][1]==670,"physical comparison in grams")
	expect(view.measured[0][1][1]>view.measured[1][1][1] and view.measured[0][2][1]>view.measured[1][2][1],"higher hover demand and energy")
	await Inspect.grab(sim,sim.out_dir,"compare-builds")
	sim.action("details")
	await Inspect.grab(sim,sim.out_dir,"compare-parts")
	sim.action("reference+")
	expect(view.other.name=="Factory K5" and sim.aircraft.name=="Long session","factory reference and current unchanged")
	sim.action("back")
	expect(sim.fc.active and sim.fc.srate.x==76 and sim.fc.vbat_pos==HD,"comparison leaves selected tune intact")
	expect(sim.saves.store(),"hangar stored")
	end(sim)

func video(sim):
	if not isolated(sim):
		expect(false,"isolated runner")
		end(sim)
		return
	sim.pilot.sticks=false
	# Use the real setting. Selecting an already fitted camera leaves
	# the active controller and delay queues alone.
	sim.action("options")
	sim.action("delay/open")
	expect(sim.map.chart==null and sim.map.landscape==null and sim.map.view==null,"video settings allocate no map cameras")
	expect(sim.map.routes[0].PAD==sim.site.meta.pads[0][0],"settings use this location's first route")
	sim.action("delay/parts")
	expect(sim.pilot.latency and not sim.pilot.custom_delay and sim.spec.camera_lag==28,"parts delay through Settings")
	sim.pilot.lens=true
	sim.pilot.video_fx=true
	sim.pilot.osd=true
	for analog in [false,true]:
		var tag="sd" if analog else "hd"
		sim.navigate("options")
		sim.select_part("camera","sd_cam" if analog else "hd_cam")
		expect(sim.spec.hd!=analog and sim.spec.compatible,"video chain")
		sim.note=""
		await Inspect.grab(sim,sim.out_dir,tag+"-settings")
		var tested=false
		for target in sim.deck.targets:
			if target[1]!="format":continue
			var outside=InputEventMouseButton.new()
			outside.button_index=MOUSE_BUTTON_LEFT
			outside.position=target[0].get_center()
			outside.pressed=true
			sim._input(outside)
			outside.pressed=false
			sim._input(outside)
			tested=sim.spec.hd!=analog and sim.page=="options"
			break
		expect(tested,"ignore outside click on video system")
		sim.launch()
		expect(sim.page=="flight","video launch")
		expect(sim.state.camera_lag==(8 if analog else 28),"video delay")
		# Simulate an unrelated untagged shortcut and a held throttle.
		# Neither should reach the automated pilot, even in a focused window.
		for key in [KEY_L,KEY_SPACE]:
			var other=InputEventKey.new()
			other.pressed=true
			other.keycode=key
			sim._input(other)
			expect(sim.page=="flight" and not sim.inspection and not sim.key_down(key),"ignore outside input")
			other.pressed=false
			sim._input(other)
		await Driver.wait_sim(sim,330)
		expect(sim.sampled.ready,"ready for video takeoff")
		Driver.press(KEY_F)
		await Driver.wait_sim(sim,130)
		Driver.key(KEY_SPACE,true)
		var release=InputEventKey.new()
		release.keycode=KEY_SPACE
		release.pressed=false
		sim._input(release)
		expect(sim.key_down(KEY_SPACE),"outside key-up cannot release fixture throttle")
		await Driver.wait_sim(sim,670)
		Driver.key(KEY_SPACE,false)
		expect(sim.state.armed and sim.state.p.y>.5 and sim.state.camera_p.y<sim.state.p.y,"moving delayed pose")
		expect(sim.glyphs.visible and sim.glyphs.texture!=null,"OSD visible")
		var frame=sim.feed.coverage*sim.get_viewport().get_visible_rect().size
		expect(absf(frame.x/frame.y-(4./3. if analog else 16./9.))<.001,"sensor ratio")
		print("FEED ",tag,"  ",frame,"  lag ",sim.state.camera_lag," ms  distance ",sim.state.p.distance_to(sim.state.camera_p))
		sim.set_process(false)
		for label in ["good","weak","clean"]:
			sim.feed.forced_loss=.89 if label=="weak" else 0.
			sim.pilot.video_fx=label!="clean"
			sim.pilot.lens=label!="clean"
			sim.pilot_view()
			sim.feed.update_link(sim,.02)
			await Inspect.grab(sim,sim.out_dir,tag+"-"+label)
		sim.feed.forced_loss=-1.
		sim.pilot.video_fx=true
		sim.pilot.lens=true
		# Back from pause already resets the aircraft. Avoid starting a
		# second generator between the final readback and audio shutdown.
		sim.pause_flight()
		sim.action("back")
		sim.set_process(true)
	sim.set_process(false)
	sim.set_process_input(false)
	var stream_id=sim.player.stream.get_instance_id()
	sim._stop_sound()
	sim.player.stream=null
	var deadline=Time.get_ticks_msec()+500
	while is_instance_id_valid(stream_id) and Time.get_ticks_msec()<deadline:
		await sim.get_tree().process_frame
	expect(not is_instance_id_valid(stream_id),"released sensor mixer queue")
	end(sim)
