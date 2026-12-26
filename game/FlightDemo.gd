extends RefCounted
## Play original stick commands through the same controller, contact and
## dynamics used in free flight. The viewer never opens the pilot EEPROM.
const Parts=preload("res://catalog/Catalog.gd")
const RUNS=[preload("res://lines/TurbineRun.gd"),preload("res://lines/CoolingDive.gd"),preload("res://lines/DispatchRun.gd")]
const NAMES=["Turbine loop","Tower dive","Dispatch roll"]
const CALLOUTS=[
	[[0,"Lift and pitch forward"],[1800,"Stay under the crane"],[6160,"Line up the pipe rack"],[8940,"Pull back and add power"],[9600,"Cut and coast inverted"],[12040,"Catch the dive"],[13500,"Level out over the road"]],
	[[0,"Climb off the apron"],[3380,"Set the entry above the rim"],[5350,"Pitch the nose down"],[7450,"Keep the throat centred"],[9450,"Line up between the racks"],[11350,"Pull back and catch the dive"],[12650,"Exit between the supports"],[13800,"Level before the trees"]],
	[[0,"Line up with D02"],[2600,"Duck under the sorting bridge"],[4140,"Bank right into the cross aisle"],[7070,"Climb toward bay five"],[9870,"Thread the broken window"],[12760,"Roll over the loading court"],[14100,"Swing back toward the trailer"],[17400,"Hold the D03 tunnel"],[19950,"Brake by the spiral chute"]]
]
var sim
var run
var index=0
var tick=0
var remainder=0.
var clamped_us=0
var paused=false
var closed=true
var slow=false
var clean=false
var frozen=false
var pad_id=0
var restore_radio=false
var problem=""
var demo_play_count=0

func attach(host):
	sim=host

func begin(i):
	if not closed or sim.page!="map" or i<0 or i>=sim.map.routes.size():return
	if not sim.fc.available:
		sim.notify("This demonstration needs the virtual Betaflight controller.")
		return
	index=i
	run=sim.map.routes[index]
	pad_id=-1
	for j in sim.site.meta.pads.size():
		if sim.site.meta.pads[j][0]==run.PAD:pad_id=j
	if pad_id<0:
		sim.notify("This line needs a different version of the site.")
		return
	restore_radio=sim.radio_active
	sim.core.controller("close","",0)
	sim.core.configure(Parts.spec({}))
	sim.fc=sim.core.controller("open",":demo:",1)
	if not sim.fc.active:
		sim.rebuild()
		sim.notify("Could not start the stock flight demonstration.")
		return
	sim.aircraft=sim.saves._stock()
	sim.spec=Parts.spec(sim.aircraft.parts)
	sim.pilot=sim.saves.global_settings.duplicate(true)
	sim.pilot.sticks=true
	sim.pilot.osd=true
	sim.pilot.latency=false
	# The launch pad can be behind a tower during a guided dive. Keep
	# the line readable unless the viewer asks to see the simulated link.
	# This is the temporary playback copy, never the pilot's saved setup.
	sim.pilot.video_fx=false
	sim.radio_active=false
	sim.note=""
	closed=false
	demo_play_count+=1
	restart()
	sim.navigate("demo")
	sim.last_us=Time.get_ticks_usec()

func restart():
	sim._stop_sound()
	var pad=sim.site.meta.pads[pad_id]
	sim.core.reset(sim.site.point(pad,2)+Vector3.UP*maxf(0,sim.spec.cg.y),deg_to_rad(pad[5]))
	sim.state=sim.core.telemetry()
	sim.sampled={"sticks":Vector4.ZERO,"armed":false,"ready":false}
	sim.feed.reset(sim)
	sim.glyphs.texture=null
	sim.osd_clock=1.
	sim.pending_hold=false
	sim.arm_edge=false
	sim.arm_repeated=false
	sim.flight_clock=0.
	problem=""
	tick=0
	remainder=0.
	clamped_us=0
	frozen=false
	paused=false
	if sim.page=="demo":
		sim._start_sound()
		sim.pilot_view()
	sim.last_us=Time.get_ticks_usec()

func leave(fly=false):
	if closed:return
	sim._stop_sound()
	sim.core.controller("close","",0)
	sim.pilot=sim.saves.global_settings
	if restore_radio:sim.rx=sim.core.receiver("","",0)
	sim.radio_active=restore_radio and sim.rx.connected and sim.rx.calibrated
	closed=true
	sim.rebuild()
	sim.navigate("map")
	if restore_radio and not sim.radio_active:sim.notify("Radio disconnected. Reconnect and rescan.")
	if fly:
		sim.map.here(pad_id)
		sim.launch()

func play_pause():
	if frozen:
		restart()
		return
	paused=not paused
	sim.last_us=Time.get_ticks_usec()
	if paused:sim._stop_sound()
	else:sim._start_sound()

func process(dt):
	if paused or frozen:return
	# Input blocks are shorter than the native scheduler's backlog limit.
	# Record any discarded wall time before the demo splits them.
	if dt>.1:clamped_us+=roundi((dt-.1)*1000000.)
	remainder+=minf(dt,.1)*(500. if slow else 1000.)
	var steps=floori(remainder)
	remainder-=steps
	if steps==0:return
	advance_to(mini(run.DURATION_MS,tick+steps))

func advance_to(target,offline_pcm=null):
	if target<=tick or paused or frozen:return
	var start=Time.get_ticks_usec()
	var ok=true
	if offline_pcm==null:
		ok=run.advance(sim.core,tick,target)
	else:
		# Keep the capture clock locked to the motor and impact history.
		# Only the offline recorder pays for these per-tick readbacks.
		for step in range(tick,target):
			if not run.advance(sim.core,step,step+1):
				ok=false
				break
			offline_pcm.append_array(sim.core.audio(48,48000,true))
	var elapsed=(target-tick)*.001
	sim.state=sim.core.telemetry()
	sim.sampled.sticks=run.sticks(target-1)
	sim.sampled.armed=sim.state.armed
	tick=target
	sim.render_flight(elapsed,start,Time.get_ticks_usec())
	sim.deck.queue_redraw()
	if not ok or tick>=run.DURATION_MS:
		frozen=true
		sim._stop_sound()
		if not ok:
			problem="Flight interrupted"
			print("DEMO_STOP ",index," ",tick," ",sim.state)
		else:
			print("DEMO_END ",index," ",tick," ",sim.state.p," ",sim.state.drops," drops")

func input(e):
	if not (e is InputEventKey and e.pressed and not e.echo):return
	match e.keycode:
		KEY_ESCAPE,KEY_M:leave()
		KEY_R:restart()
		KEY_SPACE:play_pause()
		KEY_ENTER,KEY_KP_ENTER:leave(true)
		KEY_I:sim.pilot.sticks=not sim.pilot.sticks
		KEY_B:
			sim.pilot.video_fx=not sim.pilot.video_fx
			sim.feed.project(sim)
		KEY_H:
			sim.pilot.osd=not sim.pilot.osd
			sim.glyphs.visible=sim.pilot.osd
		KEY_TAB:slow=not slow
		KEY_V:clean=not clean

func hud(d):
	if clean and not paused and not frozen:return
	var cx=d.w*.5
	var width=minf(820,d.w-410)
	var x=cx-width*.5
	var y=d.h-126
	var hint=""
	for cue in (CALLOUTS[index] if sim.location==0 else run.cues):
		if cue[0]<=tick:hint=cue[1]
	var status="½ SPEED" if slow else "1× REPLAY"
	var link_key="B  Clear feed" if sim.pilot.video_fx else "B  Signal FX"
	var keys="Space  Pause    Tab  Speed    R  Restart    V  Hide guide    "+link_key+"    Esc  Map"
	if paused:
		status="PAUSED"
		keys="Space  Resume    R  Restart    Enter  Fly from pad    "+link_key+"    Esc  Map"
	if frozen:
		status="ENDED" if problem=="" else "STOPPED"
		hint="Enter to start at pad %02d with your build"%(pad_id+1) if problem=="" else problem
		keys="Space  Replay      R  Restart      Esc  Map"
	d.tile(x,y,width,101,Color("0c1314dc"))
	d.marker(x+20,y+29,(NAMES[index] if sim.location==0 else run.title).to_upper()+"    /    STOCK K5")
	d.label(hint,x+20,y+66,26,d.WHITE,d.BOLD,0,width-235)
	d.label("%4.1f  /  %4.1f s"%[tick*.001,run.DURATION_MS*.001],x+width-21,y+31,17,d.LIME,d.MONO,2)
	d.label(status+"   ·   %d km/h"%roundi(sim.state.v.length()*3.6),x+width-21,y+63,16,d.MUTED,d.MONO,2)
	d.tile(x,y+78,width,3,Color("ffffff33"))
	d.tile(x,y+78,width*float(tick)/run.DURATION_MS,3,d.LIME)
	d.label(keys+"      L  Delay",cx,y+98,14,d.MUTED,d.MONO,1,width-24)
