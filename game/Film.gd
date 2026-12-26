extends RefCounted
## Offline review of the actual cockpit view. One rendered frame per 1/60 s,
## driven by integer physics time. Never consult the wall clock to fly a line.
const Setup=preload("res://SetupTest.gd")
const FPS=60
const AUDIO=48000
const SAMPLES=800
var stream
var csv
var frames=0
var peak=0.

func finish(sim,reason=""):
	if stream:stream.close()
	if csv:csv.close()
	sim._stop_sound()
	sim.core.controller("close","",0)
	if reason!="":push_error("Film: "+reason)
	print("KILN_FILM ",frames," frames, ",frames*SAMPLES," stereo samples, peak ",peak," ",("PASS" if reason=="" else reason))
	sim.get_tree().quit(0 if reason=="" else 8)

func capture(sim):
	sim.set_process(false)
	sim.set_process_input(false)
	if not Setup.new().isolated(sim) or not sim.fc.active or sim.pilot.launches!=0 or sim.saves.airframes.size()!=1:
		finish(sim,"Use a new isolated pilot folder and a firmware build.")
		return
	var indices=["--tower","--dispatch","--stunt","--reach","--harbour","--north","--south"].filter(func(key):return key in sim.args)
	var wrong_map=(("--reach" in sim.args or "--harbour" in sim.args or "--north" in sim.args or "--south" in sim.args) and sim.World.KEYS[sim.location]!="Estuary") or ("--stunt" in sim.args and sim.location==0)
	if indices.size()>1 or wrong_map or (sim.location!=0 and ("--tower" in sim.args or "--dispatch" in sim.args)):
		finish(sim,"Choose a single line available at the selected location.")
		return
	var folder=sim.out_dir.path_join("frames")
	if DirAccess.make_dir_absolute(folder)!=OK:
		finish(sim,"Pass a fresh output folder.")
		return
	stream=FileAccess.open(folder.path_join("pilot.f32"),FileAccess.WRITE)
	csv=FileAccess.open(folder.path_join("frames.csv"),FileAccess.WRITE)
	if not stream or not csv:
		finish(sim,"Could not write review files.")
		return
	csv.store_line("frame,tick_ms,x,y,z,speed_mps,omega_dps,interference,mean_luma,white_ratio,black_ratio,rpm0,rpm1,rpm2,rpm3,peak")
	var i=2 if "--dispatch" in sim.args or "--reach" in sim.args else (1 if "--tower" in sim.args or "--stunt" in sim.args else 0)
	if "--harbour" in sim.args:i=3
	if "--north" in sim.args:i=4
	if "--south" in sim.args:i=5
	if "--ultra" in sim.args:sim.pilot.quality=2
	sim.pilot.limit=0
	sim.apply_display()
	sim.navigate("map")
	sim.demo.begin(i)
	if sim.page!="demo" or not sim.fc.active or sim.spec.grams!=670:
		finish(sim,"Stock flight not available.")
		return
	sim.demo.clean="--clean-view" in sim.args
	sim.pilot.osd="--no-osd" not in sim.args
	sim.glyphs.visible=sim.pilot.osd
	# Match a normal demonstration. Make the obstruction preview opt-in.
	sim.pilot.video_fx="--signal-fx" in sim.args and "--clear-link" not in sim.args
	# Paired motion review uses the same stock camera pose and physics.
	# A display override never changes the airframe or the demo EEPROM.
	var sensors=["--sensor-hd","--sensor-sd"].filter(func(k):return k in sim.args)
	if sensors.size()>1:
		finish(sim,"Choose one sensor for motion review.")
		return
	if sensors.size()==1:
		sim.spec.hd=sensors[0]=="--sensor-hd"
		sim.pilot.osd=false
		sim.glyphs.hide()
		sim.deck.hide()
		sim.pilot.video_fx=true
		sim.feed.forced_loss=0.
		print("FILM_SENSOR ",sensors[0]," sky ",sim.light_setting())
	sim.pilot_view()
	sim.render_flight(0.,0,0)
	sim.deck.queue_redraw()
	for n in 12:await sim.get_tree().process_frame
	var total=roundi(sim.demo.run.DURATION_MS*FPS*.001)
	if "--sample-film" in sim.args:total=mini(total,90)
	var title=sim.demo.NAMES[i] if sim.location==0 else sim.demo.run.title
	print("FILM_START ",title," frames ",total," fps ",FPS," mix ",AUDIO," quality ",sim.pilot.quality)
	for n in total:
		await sim.get_tree().process_frame
		await RenderingServer.frame_post_draw
		var picture=sim.get_viewport().get_texture().get_image()
		if not picture or picture.is_empty() or picture.get_size()!=sim.get_window().size:
			finish(sim,"Viewport changed size.")
			return
		if picture.save_jpg(folder.path_join("%05d.jpg"%n),.97)!=OK:
			finish(sim,"Could not save a frame.")
			return
		var s=sim.state
		var brightness=measure(picture)
		var link=sim.feed.loss
		var t=roundi(float(n+1)*1000./FPS)
		var pcm=PackedVector2Array()
		sim.demo.advance_to(t,pcm)
		if sim.state.tick!=t or sim.state.drops or sim.state.contacts or sim.demo.problem!="" or not sim.fc.active:
			finish(sim,"Interrupted simulation at %d ms."%t)
			return
		if pcm.size()!=(t-s.tick)*48:
			finish(sim,"Missing audio samples.")
			return
		var level=0.
		for p in pcm:level=maxf(level,maxf(absf(p.x),absf(p.y)))
		peak=maxf(level,peak)
		stream.store_buffer(pcm.to_byte_array())
		var row=[n,s.tick,s.p.x,s.p.y,s.p.z,s.v.length(),s.rates.length(),link,brightness.x,brightness.y,brightness.z,s.rpm.x,s.rpm.y,s.rpm.z,s.rpm.w,level]
		csv.store_csv_line(PackedStringArray(row))
		if stream.get_error()!=OK or csv.get_error()!=OK or stream.get_position()!=t*48*8 or not is_finite(level) or level>=1.:
			finish(sim,"Invalid audio or file write.")
			return
		frames=n+1
		if frames%180==0:print("FILM_PROGRESS ",frames,"/",total)
	if stream.get_position()!=total*SAMPLES*8:
		finish(sim,"Audio does not end with the video.")
		return
	if peak<.01 or ("--sample-film" not in sim.args and not sim.demo.frozen):
		finish(sim,"Silent or incomplete flight.")
		return
	finish(sim)

func measure(picture:Image) -> Vector3:
	var total=Vector3.ZERO
	for row in 18:
		for col in 32:
			var c=picture.get_pixel(floori((col+.5)*picture.get_width()/32.),floori((row+.5)*picture.get_height()/18.))
			var lum=c.get_luminance()
			total+=Vector3(lum,float(lum>.975),float(lum<.025))
	return total/576.
