extends RefCounted
## Packaged map switching, virtual-controller takeoffs, recovery and restart.
## Main accepts this fixture only under the isolated profile runner.
const Inspect=preload("res://Inspection.gd")
const Driver=preload("res://PilotTest.gd")
const Setup=preload("res://SetupTest.gd")
const FREESTYLE={
	"Tideway":["Tideway/tide_ship",[2500,4780,6950,9700,11850,13620,15800,20023,22300,23579,25300]],
	"Mesa":["Mesa/chimney",[4900,6500,10400,13300,14600,15500,16100,18100]],
	"Meridian":["Meridian/crown",[4550,6400,7410,9850,10834,11900,14650,15390,17300,21100]]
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

func watch(sim,key,mode,saved):
	var label=key+("-stunt-" if mode else "-line-")
	var start_pad=FREESTYLE[key][0] if mode else sim.site.meta.pads[0][0]
	var previous=sim.pilot.pad
	var pilot_link=sim.pilot.video_fx
	sim.set_process(false)
	Driver.press(KEY_2 if mode else KEY_1)
	var demo=sim.demo
	if not check(sim.page=="demo" and demo.index==mode and demo.run.PAD==start_pad and sim.site.meta.pads[demo.pad_id][0]==start_pad,label+"launch"):
		sim.set_process(true)
		return false
	check(not sim.pilot.video_fx and sim.saves.global_settings.video_fx==pilot_link,label+"clear guide")
	var marks=FREESTYLE[key][1].duplicate() if mode else [5800,8900]
	marks.append(demo.run.DURATION_MS)
	for mark in marks:
		while demo.tick<mark and not demo.frozen:
			demo.advance_to(mini(mark,demo.tick+47))
		if not check(demo.tick==mark and sim.state.tick==mark and sim.state.contacts==0 and sim.state.drops==0 and demo.problem=="",label+str(mark)):break
		await Inspect.grab(sim,sim.out_dir,label+str(mark))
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
		check(sim.location==3 and sim.pad_index==3,"restored last map and pad")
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
			check(sim.site.failures.is_empty() and sim.site.meta.pads.size()==4,key+" collision")
			check(target(sim,"play/0").has_area() and target(sim,"play/1").has_area() and not target(sim,"play/2").has_area(),key+" demo rows")
			Driver.press(KEY_3)
			check(sim.page=="map" and sim.demo.closed,key+" unavailable shortcut")
			if not await watch(sim,key,0,saved):break
			if not await watch(sim,key,1,saved):break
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
		sim.action("location/3")
		check(sim.location==3 and sim.pad_index==3,"revisit last pad")
		check(sim.saves.store(),"save")
	sim._stop_sound()
	sim.core.controller("close","",0)
	print("KILN_MAPS ",checks," checks ",("PASS" if failures.is_empty() else str(failures)))
	sim.get_tree().quit(0 if failures.is_empty() else 5)
