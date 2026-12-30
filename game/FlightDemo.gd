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
var seek_goal=-1
var seek_cursor=0
var lab_age=-1

func attach(host):
	sim=host

func from_hangar():
	if not closed or sim.page!="home":return
	# The saved pad can belong to a different map on each cold start.
	# Build the list without opening either map viewport.
	sim.map.refresh_routes()
	if sim.map.routes.is_empty():
		sim.notify("No guided flights on "+sim.World.NAMES[sim.location]+" yet.")
		return
	var pad=sim.site.meta.pads[sim.pad_index][0]
	var selected=0
	for i in sim.map.routes.size():
		if sim.map.routes[i].PAD==pad:
			selected=i
			break
	_start(selected)

func begin(i):
	if sim.page=="map":_start(i)

func preview(i,target,age):
	# Keep the selected delay while the stock aircraft uses zero queues.
	# Never open the chart or allocate its cameras just to compare a turn.
	if sim.page!="delay" or not closed:return
	_start(i)
	if closed:return
	sim._stop_sound()
	lab_age=clampi(age,0,120)
	seek_goal=clampi(target,0,run.DURATION_MS)
	paused=true

func _start(i):
	if not closed or i<0 or i>=sim.map.routes.size():return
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
	slow=false
	clean=false
	demo_play_count+=1
	restart()
	sim.navigate("demo")
	sim.last_us=Time.get_ticks_usec()

func restart(audible=true):
	lab_age=-1
	seek_goal=-1
	seek_cursor=0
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
	if sim.page=="demo" and audible:
		sim._start_sound()
		sim.pilot_view()
	sim.last_us=Time.get_ticks_usec()

func leave(fly=false,to_lab=false):
	if closed:return
	lab_age=-1
	seek_goal=-1
	sim._stop_sound()
	sim.core.controller("close","",0)
	sim.pilot=sim.saves.global_settings
	if sim.pilot.input=="udp":
		sim.udp.poll()
		sim.udp_active=sim.udp_ready()
		sim.radio_active=sim.udp_active
	else:
		if restore_radio:sim.rx=sim.core.receiver("","",0)
		sim.radio_active=restore_radio and sim.rx.connected and sim.rx.calibrated
	closed=true
	sim.rebuild()
	sim.navigate("delay" if to_lab else "map")
	if sim.pilot.input=="radio" and restore_radio and not sim.radio_active:sim.notify("Radio disconnected. Reconnect and rescan.")
	if fly:
		sim.map.here(pad_id)
		sim.launch()

func jump(direction:int,fine=false):
	if closed or problem!="" or lab_age>=0:return
	var origin=seek_goal if seek_goal>=0 else tick
	var target=clampi(origin+100*direction,0,run.DURATION_MS)
	if not fine:
		var cues=CALLOUTS[index] if sim.location==0 else run.cues
		target=0 if direction<0 else run.DURATION_MS
		for cue in cues:
			if direction<0 and cue[0]<origin:target=cue[0]
			if direction>0 and cue[0]>origin:
				target=cue[0]
				break
	if target==origin:return
	sim._stop_sound()
	if seek_goal<0:seek_cursor=tick
	if target<seek_cursor:
		# Rewind from the launch with the actual stick tape. No pose or
		# motor injection, and no change to the flying pilot's controller.
		restart(false)
		seek_cursor=0
	seek_goal=target
	paused=true
	frozen=false
	remainder=0.
	sim.deck.queue_redraw()

func _seek_frame():
	# Long crossings can contain 170,000 steps. Keep the last rendered
	# view until the destination and allow stop/restart between slices.
	var started=Time.get_ticks_usec()
	var ok=true
	while seek_cursor<seek_goal:
		var stop=mini(seek_goal,seek_cursor+250)
		if not run.advance(sim.core,seek_cursor,stop):
			ok=false
			break
		seek_cursor=stop
		if seek_cursor<seek_goal and Time.get_ticks_usec()-started>=4500:return
	seek_goal=-1
	sim.osd_clock=1.
	_present(seek_cursor,started,ok)
	if lab_age>=0:
		var age=lab_age
		lab_age=-1
		if ok:sim.Delay.inspect(sim,age)
		else:
			var reason=problem
			leave(false,true)
			sim.notify(reason+". Could not prepare the delay comparison.")
	sim.last_us=Time.get_ticks_usec()

func play_pause():
	if seek_goal>=0:return
	if frozen:
		restart()
		return
	paused=not paused
	sim.last_us=Time.get_ticks_usec()
	if paused:sim._stop_sound()
	else:sim._start_sound()

func process(dt):
	if seek_goal>=0:
		_seek_frame()
		return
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
	_present(target,start,ok)

func _present(target,start,ok):
	sim.state=sim.core.telemetry()
	# A failed batch may have completed only part of the requested interval.
	# Freeze the clock and controls on the last state the solver produced.
	if not ok:
		target=sim.state.tick
		sim.flight_clock=target*.001
		sim.feed.reset(sim,true)
	var elapsed=(target-tick)*.001 if ok else 0.
	sim.sampled.sticks=run.sticks(target-1) if target>0 and target<=run.DURATION_MS else Vector4.ZERO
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
	if lab_age>=0:
		if e.keycode in [KEY_ESCAPE,KEY_M,KEY_R]:leave(false,true)
		return
	if e.keycode in [KEY_LEFT,KEY_RIGHT] and not (e.ctrl_pressed or e.alt_pressed or e.meta_pressed):
		jump(-1 if e.keycode==KEY_LEFT else 1,e.shift_pressed)
		return
	if seek_goal>=0 and e.keycode not in [KEY_ESCAPE,KEY_M,KEY_R]:return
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
	if seek_goal>=0:
		d.tile(x,y,width,101,Color("0c1314ea"))
		d.marker(x+20,y+29,"LATENCY LAB    /    %d MS VIDEO"%lab_age if lab_age>=0 else "FINDING CUE    /    STOCK K5")
		d.label("Replaying to %.1f s"%(seek_goal*.001),x+20,y+66,26,d.WHITE,d.BOLD)
		d.label("Esc  Cancel" if lab_age>=0 else "R  Restart    Esc  Map",x+width-21,y+63,16,d.MUTED,d.MONO,2)
		d.tile(x,y+78,width,3,Color("ffffff33"))
		d.tile(x,y+78,width*float(seek_cursor)/maxi(1,seek_goal),3,d.LIME)
		return
	var hint=""
	var cues=CALLOUTS[index] if sim.location==0 else run.cues
	for cue in cues:
		if cue[0]<=tick:hint=cue[1]
	var status="½ SPEED" if slow else "1× REPLAY"
	var link_key="B  Clear feed" if sim.pilot.video_fx else "B  Signal FX"
	var keys="Space  Pause   ← →  Cue   Tab  Speed   R  Restart   V  Hide   "+link_key+"   Esc  Map"
	if paused:
		status="PAUSED"
		keys="Space  Resume   ← →  Cue   Shift ← →  0.1 s   R  Restart   Enter  Fly   Esc  Map"
	if frozen:
		status="ENDED" if problem=="" else "STOPPED"
		hint="Enter to start at pad %02d with your build"%(pad_id+1) if problem=="" else problem
		keys="Space  Replay      ←  Last cue      R  Restart      Esc  Map" if problem=="" else "R  Restart      Esc  Map"
	d.tile(x,y,width,101,Color("0c1314dc"))
	d.marker(x+20,y+29,(NAMES[index] if sim.location==0 else run.title).to_upper()+"    /    STOCK K5")
	d.label(hint,x+20,y+66,26,d.WHITE,d.BOLD,0,width-235)
	d.label("%4.1f  /  %4.1f s"%[tick*.001,run.DURATION_MS*.001],x+width-21,y+31,17,d.LIME,d.MONO,2)
	d.label(status+"   ·   %d km/h"%roundi(sim.state.v.length()*3.6),x+width-21,y+63,16,d.MUTED,d.MONO,2)
	d.tile(x,y+78,width,3,Color("ffffff33"))
	var cursor=width*float(tick)/run.DURATION_MS
	d.tile(x,y+78,cursor,3,d.LIME)
	for cue in cues:
		var mark=width*float(cue[0])/run.DURATION_MS
		if absf(cursor-mark)>5:
			d.tile(x+mark,y+76,2,7,Color("fffaf691"))
	d.tile(x+clampf(cursor,2.,width-2.)-2,y+74,4,11,d.LIME)
	d.label(keys+"      L  Delay",cx,y+98,14,d.MUTED,d.MONO,1,width-24)
