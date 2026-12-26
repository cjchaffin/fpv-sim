extends RefCounted

# Evaluate actual menu, shortcut and HUD drawing paths using synthetic state.
# Demo routing stops before starting a replay or opening a virtual controller.
const Flights=preload("res://FlightDemo.gd")
const PAD_NUMBERS=[1,9,11]

class Picker extends RefCounted:
	var picks=[]
	func begin(i):
		picks.append(i)

class Companion extends RefCounted:
	func stop():
		pass

class Playback extends RefCounted:
	func get_skips():
		return 7

# Only the firmware replies are simulated here. The aircraft transaction and
# resulting report use the production menu and hangar code.
class ImportCore extends "res://FixtureCore.gd":
	var settings={}
	func controller(action,path,value):
		if action=="preview":
			return {"ok":true,"report":"1 to apply\nL1 apply  set roll_srate = 76"}
		if action=="apply":
			fc.srate.x=76
			fc.report="1 applied\nL1 applied  set roll_srate = 76"
			return fc
		var result=super.controller(action,path,value)
		if action=="open" and result.ok:result.merge(settings)
		return result

func map_rows(suite):
	var sim=suite.sim
	var deck=suite.deck
	var gap=INF
	suite.expect(deck.has_phrase("1  2  3    Watch a line"),"Map shortcut hint")
	for i in PAD_NUMBERS.size():
		var number=PAD_NUMBERS[i]
		var tape=Flights.RUNS[i]
		suite.expect(sim.site.meta.pads[number-1][0]==tape.PAD,"Demo pad "+str(number))
		var row=deck.rect_for("play/"+str(i))
		var badge=deck.label_in(str(i+1),Rect2(row.position+Vector2(12,11),Vector2(25,25)))
		var title=deck.label_in(Flights.NAMES[i],row)
		var meta=deck.label_in("PAD %02d  ·  %.1f s"%[number,tape.DURATION_MS*.001],row)
		suite.expect(badge.has_area() and title.has_area() and meta.has_area(),"Demo row "+str(i+1)+" at pad "+str(sim.pad_index+1))
		suite.expect(badge.end.x<title.position.x and title.end.x<meta.position.x,"Demo row order "+str(i+1))
		gap=minf(gap,meta.position.x-title.end.x)
	if sim.pad_index==0:
		print("Map %s demo row width %.1f minimum title gap %.1f"%[deck.size,deck.rect_for("play/0").size.x,gap])

func shortcuts(suite):
	var sim=suite.sim
	var deck=suite.deck
	var replay=sim.demo
	sim.demo=Picker.new()
	var selected=sim.pad_index
	for i in PAD_NUMBERS.size():
		var code=KEY_1+i
		suite.key(code,false,true)
		suite.key(code,false,false,true)
		suite.expect(sim.demo.picks.is_empty(),"Ignore modified and repeated demo keys")
		suite.key(code)
		suite.expect(sim.demo.picks==[i],"Demo key "+str(i+1))
		deck.activate(deck.rect_for("play/"+str(i)).get_center())
		suite.expect(sim.demo.picks==[i,i],"One key and one click select demo "+str(i+1))
		sim.demo.picks.clear()
		suite.expect(sim.pad_index==selected and not sim.launched,"Replay preserves free flight choice")
	sim.page="home"
	suite.key(KEY_1)
	suite.expect(sim.demo.picks.is_empty(),"Demo keys only on map")
	sim.page="map"
	sim.demo=replay

func require_notice(suite,message):
	var deck=suite.deck
	suite.expect(deck.label_in(suite.sim.note,deck.notice).has_area() and deck.has_phrase(message),"Guard notice "+message)
	suite.expect(deck.has_action("t/launch"),"Check notice with App shortcut present")
	for target in deck.targets:
		suite.expect(not deck.notice.intersects(target[0]),"Guard notice clears "+target[1])
	for i in deck.bounds.size():
		if deck.text[i]!=suite.sim.note:
			suite.expect(not deck.notice.intersects(deck.bounds[i]),"Guard notice clears "+deck.text[i])

# Start with the unsaved voltage placement from the OSD grid test.
func controller(suite):
	var sim=suite.sim
	var deck=suite.deck
	var t=sim.tuning
	var position=t.draft_xy
	t.app=Companion.new()
	suite.key(KEY_ESCAPE)
	sim.action("t/import")
	suite.expect(sim.page=="fc" and t.tab=="osd" and t.dirty and t.draft_xy==position,"OSD draft survives Esc and tab change")
	await suite.draw_page("fc")
	require_notice(suite,"Save settings or Revert")
	sim.action("t/undo")
	sim.action("t/import")
	suite.expect(t.tab=="import" and not t.dirty,"Revert allows navigation")
	await suite.draw_page("fc")
	suite.expect(deck.has_action("t/file") and deck.has_action("t/sample"),"New import choices")
	suite.expect(deck.has_phrase("IMPORT    /    VIRTUAL SETTINGS ONLY"),"Import before preview")
	t.allowed=true
	t.filename="fixture.txt"
	t.text_copy="synthetic"
	t.show_report("1 to apply\nL1 apply  roll_srate")
	sim.action("home")
	sim.action("t/app")
	suite.expect(sim.page=="fc" and t.tab=="import" and t.allowed and t.text_copy=="synthetic","Import preview survives Home and tab change")
	await suite.draw_page("fc")
	require_notice(suite,"Apply to copy or discard")
	suite.expect(deck.has_phrase("PREVIEW    /    VIRTUAL SETTINGS ONLY"),"Pending copy marked as preview")
	suite.expect(deck.has_action("t/discard") and deck.has_action("t/importcopy") and not deck.has_action("t/file"),"Pending import choices")
	sim.action("t/discard")
	sim.action("t/app")
	suite.expect(t.tab=="app" and not t.allowed and t.text_copy.is_empty(),"Discard allows navigation")
	# Draw all App states. Neither launch nor link actions are invoked.
	for status in ["Link closed","Listening","Connected"]:
		sim.fc.port=0 if status=="Link closed" else 5761
		sim.fc.clients=1 if status=="Connected" else 0
		await suite.draw_page("fc")
		suite.expect(status in deck.text and deck.has_phrase("Leave real flight controllers unplugged"),"App panel "+status)
		var link="Close link" if sim.fc.port else "Start link only"
		suite.expect(deck.label_in(link,deck.rect_for("t/plug")).has_area(),"App link label "+status)
		suite.expect(deck.has_action("t/launch")==(sim.fc.clients==0),"App launch availability "+status)
		suite.expect(deck.has_action("t/clean")==(sim.fc.port==0),"App reset availability "+status)
	t.app=null
	sim.fc.port=0
	sim.fc.clients=0
	sim.action("t/rates")

func import_report(suite):
	var sim=suite.sim
	var deck=suite.deck
	var original_core=sim.core
	var original_saves=sim.saves
	sim.core=ImportCore.new()
	sim.core.settings=sim.fc.duplicate(true)
	sim.saves=sim.Profiles.new("user://import-report.json")
	sim.saves.active().id="import_source"
	sim.pilot=sim.saves.global_settings
	sim.pilot.active=sim.saves.active().id
	sim.rebuild()
	sim.page="fc"
	sim.tuning.enter()
	sim.action("t/import")
	sim.tuning.preview("set roll_srate = 76","example.txt")
	sim.action("t/importcopy")
	var saved=sim.Profiles.new(sim.saves.file_path)
	suite.expect(saved.restore() and saved.airframes.size()==2 and saved.active().id==sim.aircraft.id and sim.aircraft.id!="import_source","Import commits a separate aircraft")
	suite.expect(not sim.tuning.allowed and sim.tuning.summary=="1 applied" and sim.tuning.edit[0][1]==76,"Committed import has a receipt")
	for dimensions in suite.SIZES:
		deck.size=dimensions
		await suite.draw_page("fc")
		suite.expect(deck.has_phrase("IMPORT REPORT") and not deck.has_phrase("PREVIEW"),"Applied import leaves preview")
		suite.expect("1 applied" in deck.text and "example.txt" in deck.text and "View only" in deck.text,"Receipt identifies applied file")
		suite.expect(not deck.has_action("t/importcopy") and deck.has_action("t/file"),"Cannot apply the same receipt again")
	sim.tuning.leave()
	sim.note=""
	sim.page="home"
	sim.core=original_core
	sim.saves=original_saves
	sim.pilot=original_saves.global_settings
	sim.rebuild()

# Compare three controller states without opening or saving a controller.
func controller_labels(suite):
	var sim=suite.sim
	var deck=suite.deck
	var selected=sim.aircraft.controller
	var active=sim.fc.active
	for mode in ["Betaflight","Kiln Acro","Offline"]:
		sim.fc.active=mode=="Betaflight"
		sim.aircraft.controller="acro" if mode=="Kiln Acro" else "firmware"
		sim.tuning.snapshot()
		await suite.draw_page("home")
		suite.expect(mode in deck.text,"Hangar identifies "+mode)
		suite.expect(("Actual Rates" in deck.text)==(mode=="Kiln Acro"),"Hangar rate subtitle "+mode)
		await suite.draw_page("fc")
		suite.expect(mode in deck.text,"Controller identifies "+mode)
		if mode=="Kiln Acro":
			suite.expect(deck.has_phrase("Actual Rates · Separate from Betaflight"),"Independent rates labelled")
			suite.expect(deck.has_phrase("ACTUAL RATES    /    KILN ACRO") and not deck.has_action("t/app"),"Independent rates only")
		elif mode=="Offline":
			suite.expect(deck.has_phrase("Unable to open") and not deck.has_action("t/app"),"Controller recovery")
		else:
			suite.expect(deck.has_phrase("ACTUAL RATES    /    PROFILE 01") and deck.has_action("t/app"),"Firmware profile")
	sim.aircraft.controller=selected
	sim.fc.active=active
	sim.tuning.snapshot()

func audio(suite):
	# Only the counter path runs. There is no audio player in the fixture.
	var sim=suite.sim
	var previous=sim.retired_skips
	sim.playback=Playback.new()
	suite.expect(sim.audio_skips()==previous+7,"Live skip count")
	sim._stop_sound()
	suite.expect(sim.playback==null and sim.audio_skips()==previous+7,"Retire skip count once")
	sim._stop_sound()
	suite.expect(sim.audio_skips()==previous+7,"Repeated stop preserves count")
	sim.retired_skips=previous

# Factory current and timer occupy the penultimate row in bf_flight.cpp. Project the
# bottom two rows through the same safe area as the OSD editor. This models
# the firmware surface independently of the in-game stick placement.
func check_sticks(suite,hd):
	var deck=suite.deck
	var format=Vector2(16,9) if hd else Vector2(4,3)
	var pixels=format*minf(deck.size.x/format.x,deck.size.y/format.y)
	var offset=Vector2(.03,.035) if hd else Vector2(9./720.,0.)
	var origin=(deck.size-pixels)*.5+pixels*offset
	var cells=Vector2(53,20) if hd else Vector2(30,16)
	var cell=pixels*(Vector2(.94,.93) if hd else Vector2.ONE)/cells
	var mode=("HD " if hd else "SD ")+str(deck.size)
	suite.expect(suite.sim.fc.active and suite.sim.pilot.osd and deck.stick_tiles.size()==2,"Factory HUD and sticks "+mode)
	for column in [1,cells.x-7]:
		var start=origin+cell*Vector2(column,cells.y-2)
		var reserved=Rect2(start,cell*Vector2(7,2))
		for panel in deck.stick_tiles:
			suite.expect(not panel.intersects(reserved),"Sticks clear "+("current " if column==1 else "timer ")+mode)

func prompts(suite):
	var sim=suite.sim
	var deck=suite.deck
	var saved_state=sim.state
	var saved_sample=sim.sampled
	var saved_fps=sim.pilot.fps
	sim.pilot.fps=true
	sim.state={"armed":false,"impact":0.,"p":Vector3.ZERO,"v":Vector3.ZERO,"volts":25.2,"status":"Waiting"}
	sim.sampled={"armed":false,"ready":false,"bound":false,"status":"Center sticks","sticks":Vector4.ZERO}
	for hd in [false,true]:
		sim.spec.hd=hd
		sim.sampled.sticks.w=0.
		sim.sampled.ready=false
		await suite.draw_page("flight")
		suite.expect(deck.has_phrase("Release the flight keys") and not deck.has_phrase("Space"),"Neutral check before arming")
		sim.sampled.sticks.w=.4
		await suite.draw_page("flight")
		suite.expect(deck.has_phrase("Release Space to lower throttle"),"Held throttle recovery")
		sim.sampled.sticks.w=0.
		sim.sampled.ready=true
		await suite.draw_page("flight")
		check_sticks(suite,hd)
		suite.expect(deck.has_phrase("Press F to arm") and not deck.has_phrase("Space"),"Arm before takeoff")
	sim.sampled.ready=false
	sim.sampled.armed=true
	await suite.draw_page("flight")
	suite.expect(deck.has_phrase("Arming   /   Waiting") and not deck.has_phrase("lift off"),"Wait for controller")
	sim.state.armed=true
	await suite.draw_page("flight")
	suite.expect(deck.has_phrase("Tap Space to lift off"),"Takeoff after arming")
	sim.lifting=true
	await suite.draw_page("flight")
	suite.expect(not deck.has_phrase("lift off"),"Takeoff cue retires")
	sim.fc.active=false
	await suite.draw_page("flight")
	suite.expect(deck.label_in("ACRO",deck.acro_tile).has_area(),"Independent mode fits its panel")
	suite.expect(deck.fps_tile.has_area() and not deck.acro_tile.intersects(deck.fps_tile),"ACRO clears FPS background")
	sim.pilot.fps=false
	await suite.draw_page("flight")
	suite.expect(deck.label_in("ACRO",deck.acro_tile).has_area() and not deck.fps_tile.has_area(),"Independent HUD without FPS")
	sim.pilot.fps=true
	sim.fc.active=true
	sim.lifting=false
	sim.radio_active=true
	sim.pending_hold=true
	sim.sampled.armed=false
	sim.sampled.bound=true
	await suite.draw_page("flight")
	suite.expect(deck.has_phrase("Resume   /   Center sticks") and not deck.has_phrase("Space"),"Radio hold prompt")
	sim.sampled.ready=true
	await suite.draw_page("flight")
	suite.expect(deck.has_phrase("Resume   /   Switch arm ON") and not deck.has_phrase("Press F"),"Bound radio resume")
	sim.pending_hold=false
	sim.radio_active=false
	await replay_hud(suite)
	sim.state=saved_state
	sim.sampled=saved_sample
	sim.pilot.fps=saved_fps

func replay_hud(suite):
	var sim=suite.sim
	var deck=suite.deck
	var demo=Flights.new()
	demo.attach(sim)
	var original=sim.demo
	sim.demo=demo
	for i in PAD_NUMBERS.size():
		demo.index=i
		demo.run=Flights.RUNS[i]
		demo.pad_id=PAD_NUMBERS[i]-1
		demo.frozen=false
		for cue in Flights.CALLOUTS[i]:
			demo.tick=cue[0]
			await suite.draw_page("demo")
			suite.expect(cue[1] in deck.text and deck.has_phrase("1× REPLAY") and deck.has_phrase("Space  Pause"),"Active replay cue "+cue[1])
		demo.paused=true
		await suite.draw_page("demo")
		suite.expect(deck.has_phrase("PAUSED") and deck.has_phrase("Space  Resume"),"Paused replay")
		demo.paused=false
		demo.frozen=true
		demo.tick=demo.run.DURATION_MS
		await suite.draw_page("demo")
		suite.expect(deck.has_phrase("ENDED") and deck.has_phrase("Space  Replay"),"Ended replay")
		suite.expect(deck.has_phrase("Enter to start at pad %02d with your build"%PAD_NUMBERS[i]),"Fly from replay pad")
	sim.demo=original
