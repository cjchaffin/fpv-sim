extends RefCounted
## Packaged map switching, virtual-controller takeoffs, recovery and restart.
## Main accepts this fixture only under the isolated profile runner.
const Inspect=preload("res://Inspection.gd")
const Driver=preload("res://PilotTest.gd")
const Setup=preload("res://SetupTest.gd")
const FREESTYLE={
	"Tideway":["Tideway/tide_ship",[2500,4780,6950,9700,11850,13620,15800,20023,22300,23579,25300]],
	"Mesa":["Mesa/chimney",[4900,6500,10400,13300,14600,15500,16100,18100]],
	"Meridian":["Meridian/crown",[4550,6400,7410,9850,10834,11900,14650,15390,17300,21100]],
	"Violet":["Violet/spire",[1800,4580,5100,7900,10020,11292,11821,14132,14875,15818,16752,17778,18328,20800]],
	"Estuary":["Estuary/loft",[4300,6100,6710,8110,10900,13300,16700,19204,21800,24700]]
}
var checks=0
var failures=[]

func check(ok,what):
	checks+=1
	if not ok:
		failures.append(what)
		print("MAP FAIL ",what)
	return ok

func frame(sim):
	sim.deck.queue_redraw()
	await sim.get_tree().process_frame
	if sim.headless:RenderingServer.force_draw(false)
	else:await RenderingServer.frame_post_draw

func target(sim,id):
	for hit in sim.deck.targets:
		if hit[1]==id:return hit[0]
	return Rect2()

func compare_sensors(sim,label):
	# Reproject one frozen pose with each video shader. Hide the stock HD
	# glyphs here. The video fixture checks each real OSD and camera chain.
	var g=sim.pilot
	var display=[sim.spec.hd,g.video_fx,sim.glyphs.visible,sim.deck.visible]
	var pose=sim.camera.transform
	var tick=sim.state.tick
	sim.deck.hide()
	sim.glyphs.hide()
	g.video_fx=true
	sim.feed.forced_loss=0.
	for hd in [true,false]:
		sim.spec.hd=hd
		sim.feed.project(sim)
		sim.feed.update_link(sim,0.)
		var size=sim.feed.coverage*sim.get_viewport().get_visible_rect().size
		check(absf(size.x/size.y-(16./9. if hd else 4./3.))<.001,label+" sensor")
		await Inspect.grab(sim,sim.out_dir,label+("-hd" if hd else "-sd"))
	sim.spec.hd=display[0]
	g.video_fx=display[1]
	sim.glyphs.visible=display[2]
	sim.deck.visible=display[3]
	sim.feed.forced_loss=-1.
	sim.feed.project(sim)
	check(pose==sim.camera.transform and sim.state.tick==tick,label+" fixed pose")

func watch(sim,key,mode,saved):
	var label=key+["-line-","-stunt-","-reach-","-harbour-","-north-","-south-"][mode]
	var start_pad=FREESTYLE[key][0] if mode else sim.site.meta.pads[0][0]
	if mode==2:start_pad="Estuary/beacon"
	if mode==3:start_pad="Estuary/drydock"
	if mode==4:start_pad="Estuary/airfield"
	if mode==5:start_pad="Estuary/gardens"
	var previous=sim.pilot.pad
	var pilot_link=sim.pilot.video_fx
	sim.set_process(false)
	Driver.press(KEY_1+mode)
	var demo=sim.demo
	if not check(sim.page=="demo" and demo.index==mode and demo.run.PAD==start_pad and sim.site.meta.pads[demo.pad_id][0]==start_pad,label+"launch"):
		sim.set_process(true)
		return false
	check(not sim.pilot.video_fx and sim.saves.global_settings.video_fx==pilot_link,label+"clear guide")
	var marks=FREESTYLE[key][1].duplicate() if mode else [5800,8900]
	if key=="Estuary" and not mode:
		marks=[5400,10800,21553,30500,42049,50500,53000,62546,71700,83048]
	elif mode==2:
		marks=[16000,16889,17741,31000,33500,34932,50400,51583,52515,69300,70647,86680,88419]
	elif mode==3:
		marks=[5700,9885,13800,34800,63600,67916,71648,76500,77889,78889,79889,86128,
			89902,93100,117700,143000,148699,152080,159277,160277,167500]
	elif mode==4:
		marks=[8300,14800,15500,18406,20100,32700,36400,50156,74000,75100,78805,79639,80472,108670,
			117800,121900,130000,132100,133572,155138,157300,159221,164300]
	elif mode==5:
		marks=[5200,16800,17900,21013,23900,33900,37200,50615,74200,75300,80296,110223,118700,122100,
			130800,132700,134721,155970,158400,159701,162800]
	marks.append(demo.run.DURATION_MS)
	for mark in marks:
		while demo.tick<mark and not demo.frozen:
			demo.advance_to(mini(mark,demo.tick+47))
		if not check(demo.tick==mark and sim.state.tick==mark and sim.state.contacts==0 and sim.state.drops==0 and demo.problem=="",label+str(mark)):break
		await Inspect.grab(sim,sim.out_dir,label+str(mark))
		var pair=key=="Violet" and mark in [5800,8900,10020,11292,14132,15818,18328]
		if key=="Estuary":
			pair=mark in [10800,30500,50500,71700,6710,10900,19204,17741,33500,50400,52515,69300,
				9885,67916,76500,78889,117700,148699,160277,
				18406,74000,79639,133572,157300,159221,21013,74200,80296,134721,158400,159701]
			if mode>=2:
				check(not sim.Boundary.outside(sim.state.p,sim.World.limit(sim.location)),label+"within expanded area")
				if mark in [17741,52515]:
					check(absf(sim.state.p.z)>430. and sim.Boundary.outside(sim.state.p),label+"outer reversal")
				if mark in [78889,160277]:
					check(absf(sim.state.p.z)>950. and sim.Boundary.outside(sim.state.p,505.),label+"outer harbour")
				if mark in [159221,159701]:
					check(absf(sim.state.p.z)>1920. and sim.Boundary.outside(sim.state.p,1005.),label+"beyond harbour")
				if mode>=3 and mark==demo.run.DURATION_MS:
					check(sim.state.soc>.20 and sim.state.v.length()<.01,label+"reserve and stop")
		if not sim.headless and "--compare-sensors" in sim.args and pair:
			await compare_sensors(sim,label+str(mark))
	check(demo.frozen and demo.tick==demo.run.DURATION_MS,label+"finished")
	if mode:
		# Restart the stock line, then take a fresh personal launch from
		# that line's start even if another pad was selected originally.
		Driver.press(KEY_SPACE)
		check(not demo.frozen and demo.tick==0,label+"restart")
		demo.advance_to(47)
		Driver.press(KEY_ENTER)
		check(sim.page=="flight" and sim.pilot.pad==start_pad and not sim.state.armed and sim.state.tick==0,label+"personal launch")
		Driver.press(KEY_ESCAPE)
		sim.action("home")
		Driver.press(KEY_M)
	else:
		Driver.press(KEY_ESCAPE)
		check(previous==sim.pilot.pad,label+"preserved original pad")
	sim.set_process(true)
	await frame(sim)
	check(sim.pilot.video_fx==pilot_link,label+"restored pilot signal")
	return check(sim.page=="map" and demo.closed and sim.fc.active and sim.saves.active()==saved,label+"pilot restored")

func test(sim):
	print("KILN_MAP_REVIEW ",("headless" if sim.headless else "rendered"))
	var setup=Setup.new()
	var saved=sim.saves.active().duplicate(true)
	if "--restore-map" in sim.args:
		check(sim.location==sim.World.KEYS.size()-1 and sim.pad_index==11 and sim.pilot.pad=="Estuary/highland","restored last map and pad")
		check(sim.site.meta.pads[sim.pad_index][0]==sim.pilot.pad,"restored ID")
		await Inspect.grab(sim,sim.out_dir,"resume")
		check(sim.studio.cam.position.length()>.4,"restored hangar camera")
	else:
		check(sim.location==0 and sim.pad_index==0,"fresh hangar")
		check(sim.fc.active and sim.pilot.input=="keys","virtual controller")
		Driver.press(KEY_M)
		await frame(sim)
		await Inspect.grab(sim,sim.out_dir,"northbank")
		for index in range(1,sim.World.KEYS.size()):
			var key=sim.World.KEYS[index]
			var tab=target(sim,"location/"+str(index))
			if not check(tab.has_area(),key+" tab"):break
			if index==2:Driver.press(KEY_TAB)
			else:setup.click(sim,tab.get_center())
			await frame(sim)
			if not check(sim.location==index and sim.site.location==index,key+" selected"):break
			check(sim.site.failures.is_empty() and sim.site.meta.pads.size()==(12 if key=="Estuary" else 4),key+" collision")
			check(target(sim,"play/0").has_area() and target(sim,"play/1").has_area() and target(sim,"play/2").has_area()==(key=="Estuary"),key+" demo rows")
			check(target(sim,"play/3").has_area()==(key=="Estuary"),key+" fourth guide")
			for extra in [4,5]:
				check(target(sim,"play/"+str(extra)).has_area()==(key=="Estuary"),key+" passage "+str(extra))
			if key!="Estuary":
				for code in [KEY_5,KEY_6]:
					Driver.press(code)
					check(sim.page=="map" and sim.demo.closed,key+" no passage shortcut")
				Driver.press(KEY_4)
				check(sim.page=="map" and sim.demo.closed,key+" no harbour shortcut")
				Driver.press(KEY_3)
				check(sim.page=="map" and sim.demo.closed,key+" unavailable shortcut")
			if not await watch(sim,key,0,saved):break
			if not await watch(sim,key,1,saved):break
			if key=="Estuary" and not await watch(sim,key,2,saved):break
			if key=="Estuary" and not await watch(sim,key,3,saved):break
			if key=="Estuary" and not await watch(sim,key,4,saved):break
			if key=="Estuary" and not await watch(sim,key,5,saved):break
			for i in sim.site.meta.pads.size():
				var pad=sim.site.meta.pads[i]
				var mark=sim.map.marker_pos(pad)
				setup.click(sim,mark)
				await frame(sim)
				check(sim.pad_index==i and sim.pilot.pad==pad[0],pad[0]+" pin")
				await Inspect.grab(sim,sim.out_dir,key+"-map-"+str(i))
				# Keep menu cameras live. Only the synthetic flight sequence
				# needs manual steps to make takeoff independent of render rate.
				sim.set_process(false)
				Driver.press(KEY_ENTER)
				if not check(sim.page=="flight",pad[0]+" launch"):break
				var start=sim.site.point(pad,2)
				check(sim.state.p.distance_to(start)<.05 and not sim.state.armed,pad[0]+" start")
				for t in 60:sim.core.tick(.01,Vector4.ZERO,false,false)
				for t in 15:sim.core.tick(.01,Vector4.ZERO,true,false)
				for t in 42:sim.core.tick(.01,Vector4(0,0,0,.34),true,false)
				sim.state=sim.core.telemetry()
				check(sim.state.p.y>start.y+.2 and sim.state.armed,pad[0]+" lift")
				sim.lifting=true
				sim.sampled.sticks=Vector4(0,0,0,.34)
				var now=Time.get_ticks_usec()
				sim.render_flight(.016,now,now)
				sim.deck.queue_redraw()
				if i==0:await Inspect.grab(sim,sim.out_dir,key+"-lift")
				Driver.press(KEY_R)
				check(sim.state.tick==0 and not sim.state.armed and sim.state.p.distance_to(start)<.05,pad[0]+" reset")
				Driver.press(KEY_ESCAPE)
				sim.action("home")
				sim.set_process(true)
				if i==0:
					await Inspect.grab(sim,sim.out_dir,key+"-home")
					check(sim.studio.cam.position.length()>.4,key+" hangar camera")
				Driver.press(KEY_M)
				await frame(sim)
			check(sim.saves.active()==saved,key+" aircraft intact")
		Driver.press(KEY_TAB)
		await frame(sim)
		check(sim.location==0 and sim.site.failures.is_empty() and target(sim,"play/0").has_area(),"back to Northbank")
		sim.action("location/"+str(sim.World.KEYS.size()-1))
		check(sim.location==sim.World.KEYS.size()-1 and sim.pad_index==11 and sim.pilot.pad=="Estuary/highland","revisit last pad")
		check(sim.saves.store(),"save")
	sim._stop_sound()
	sim.core.controller("close","",0)
	print("KILN_MAPS ",checks," checks ",("PASS" if failures.is_empty() else str(failures)))
	sim.get_tree().quit(0 if failures.is_empty() else 5)
