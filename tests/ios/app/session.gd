extends RefCounted
## Use the Windows course, checkpoint logic and KVR files. Only in-memory
## inputs from the current free flight can cross back into simulation.
const Recording = preload("res://practice/Recording.gd")
const Library = preload("res://practice/Library.gd")
const Spots = preload("res://practice/Spots.gd")
const Ghost = preload("res://practice/Ghost.gd")
const Loop = preload("res://race/RaceLoop.gd")
const Course = preload("res://race/Course.gd")
const Stock = preload("res://race/StockCourses.gd")
const Gates = preload("res://race/GateRenderer.gd")
var host
var library := Library.new()
var spots := Spots.new()
var ghost := Ghost.new()
var gates := Gates.new()
var loop := Loop.new()
var circuit
var racing := false
var show_pb := true
var ghost_on := false
var ghost_id := ""
var spot := {}
var spot_number := -1
var live := Recording.new()
var previous
var viewer
var frame := {}
var playing := false
var rate := 0
const SPEEDS := [1.,.5,.25,2.,-1.]
var flight_ms := 0
var instructions: Array = []
var retry_enabled := true
var rebuilding := false
var rewind_tick := 0
var rewind_index := 0
var rewind_frame := {}
var expected := {}
var error := ""

func setup(owner):
	host = owner
	host.add_child(ghost)
	host.add_child(gates)
	ghost.occlusion_probe = Callable(host.pilot,"sweep")
	circuit = Course.from_dict(Stock._northbank_apron(),true)
	_warm_effects()
	return circuit!=null and circuit.is_valid()

func _warm_effects():
	# A cold pipeline can take longer than one radio loss interval. Draw the
	# gate fade and both ghost surfaces at zero opacity during the first
	# hangar frame. Keep their materials resident, with no flight draws.
	if DisplayServer.get_name()=="headless":return
	var group := Node3D.new()
	host.camera.add_child(group)
	group.position = Vector3(0.,0.,-1.)
	group.scale = Vector3.ONE*.03
	var fade := Gates._make_material(Color(0.,0.,0.,0.),0.)
	fade.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var ink := ShaderMaterial.new()
	ink.shader = Ghost.INK
	ink.set_shader_parameter("opacity",0.)
	var ribbon := ImmediateMesh.new()
	ribbon.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for point in [Vector3.ZERO,Vector3.RIGHT,Vector3.UP,Vector3(1.,1.,0.)]:
		ribbon.surface_set_color(Color.WHITE)
		ribbon.surface_add_vertex(point)
	ribbon.surface_end()
	for shape in [BoxMesh.new(),Ghost._quad_mesh(),ribbon]:
		var sample := MeshInstance3D.new()
		sample.mesh = shape
		sample.material_override = fade if shape is BoxMesh else ink
		sample.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		sample.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		group.add_child(sample)
	RenderingServer.frame_post_draw.connect(group.hide,CONNECT_ONE_SHOT)

func pad_id() -> String:
	return Recording.PADS[0][host.site.pad_index] if spot.is_empty() else ""

func pad_name() -> String:
	if not spot.is_empty(): return "Saved spot %02d"%spot_number
	return host.site.meta.pads[host.site.pad_index][1]

func clear_spot():
	spot = {}
	spot_number = -1

func mark(state: Dictionary) -> int:
	if racing:
		error = "Mark launch spots in free flight."
		return -1
	var slot := spots.save(host.pilot,0,state)
	error = spots.error
	return slot

func use_spot(slot: int) -> bool:
	if racing or host.sticks.armed:return false
	var value := spots.open(slot,host.pilot,0)
	if value.is_empty():
		error = spots.error
		return false
	if not host.pilot.select_pad(value.p,value.yaw):
		error = "This aircraft needs more clearance."
		return false
	spot = value
	spot_number = slot
	clear_ghost()
	host.restart()
	return true

func select_course(on: bool) -> bool:
	if host.sticks.armed or not host.sticks.paused:return false
	if racing==on:return true
	var data := PackedVector3Array()
	if on:
		for surface in Gates.build_collision_surfaces(circuit):
			for index in surface.idx:
				data.append(surface.pos[index])
	if not host.pilot.course(data):
		error = "Course collision setup failed."
		return false
	racing = on
	clear_ghost()
	clear_spot()
	gates.clear()
	loop.reset()
	if racing:gates.rebuild(circuit)
	return true

func pb() -> Dictionary:
	return Loop.load_pb("Northbank",circuit.id,host.prefs.key())

func clear_ghost():
	ghost.clear()
	ghost_id = ""
	ghost_on = false

func use_ghost(tape) -> bool:
	if not tape or tape.pad_id.is_empty() or tape.location!=0 or tape.pad_id not in Recording.PADS[0]:
		error = "Choose a recording from a named Northbank pad."
		return false
	ghost_on = ghost.select(tape.snapshot(),0,tape.pad_id)
	if not ghost_on:
		error = ghost.error
		return false
	ghost_id = tape.pad_id
	return true

func fresh_tape():
	live = Recording.new()
	flight_ms = 0
	var launch: Transform3D = host.pilot.launch_pose()
	var view: Dictionary = host.prefs.view().duplicate()
	if view.legacy:
		view.fov = clampf(rad_to_deg(2.*atan(tan(deg_to_rad(46.))*host.hud.size.x/maxf(host.hud.size.y,1.))),75.,150.)
	var state := {"tick":0,"volts":host.pilot.instruments().volts,"p":launch.origin,"q":launch.basis.get_rotation_quaternion(),"firmware":true,"armed":false}
	return live.begin(0,state,Vector4.ZERO,pad_id(),view)

func reset():
	if live.has_armed():
		previous = live
	instructions.clear()
	retry_enabled = not racing
	rebuilding = false
	playing = false
	viewer = null
	frame = {}
	if not fresh_tape(): error = "Recording unavailable"
	if ghost_on:
		if ghost_id!=pad_id(): clear_ghost()
		else: ghost.reset()
	if racing:
		if show_pb and (not ghost_on or loop.state==Loop.State.FINISHED):
			var best = Loop.load_pb_ghost("Northbank",circuit.id,host.prefs.key())
			if best and best.pad_id=="apron":
				ghost_on = ghost.select(best,0,"apron")
				ghost_id = "apron" if ghost_on else ""
		loop.begin(circuit,host.prefs.key())
		gates.update_highlight(0)
		gates.set_start_finish_caption("START")

func countdown() -> bool:
	return racing and loop.state==Loop.State.COUNTDOWN

func invalidate_retry():
	instructions.clear()
	retry_enabled = false

func record_step(result: Array, axes: Vector4, ticks: int, data: Dictionary) -> Dictionary:
	if result[2]: flight_ms += ticks
	var state := {"tick":result[4],"p":result[0],"q":result[1],"v":result[6],"volts":result[3],
		"armed":result[2],"firmware":true,"impact":result[7],"contacts":result[8],"mah":data.mah,
		"amps":data.amps,"soc":data.soc,"rpm":data.rpm,"modes":data.mode,"elapsed":float(flight_ms)*.001}
	if not live.capture(state,axes):
		invalidate_retry()
		error = "Recording stopped."
	return state

func tick(ticks: int,result: Array,axes: Vector4,arm: bool,mode: int,data: Dictionary):
	if data.turtle or result[4]>300000 or instructions.size()>=48000:
		if retry_enabled:invalidate_retry()
	if retry_enabled:instructions.append([result[4],ticks,axes,arm,mode])
	var state := record_step(result,axes,ticks,data)
	if ghost_on:
		ghost.step(state,0,pad_id(),host.camera.position,true,live)
	if racing:
		var events := loop.step(ticks*.001,result[0],result[6],result[2],live)
		gates.update_highlight(loop.next_gate,loop.missed_gate if loop.missed_banner_remaining>0 else -1,-1,loop.cleared_gates)
		if events.passed>=0:
			gates.set_start_finish_caption("FINISH" if loop.current_lap==circuit.laps else "LAP %d"%loop.current_lap)
		if events.finished:
			host.pause_session("finish")

func watch(tape) -> bool:
	if not tape or tape.count<2 or tape.location!=0:
		error = "No Northbank flight selected."
		return false
	viewer = tape
	playing = false
	rate = 0
	ghost.visible = false
	seek(viewer.start_tick)
	return true

func seek(tick: float):
	if not viewer:return
	frame = viewer.seek(tick)
	host.show_frame(frame,viewer.view)

func playback(dt: float):
	if not viewer or not playing:return
	var speed: float = SPEEDS[rate]
	frame = viewer.advance(minf(dt,.1),speed)
	host.show_frame(frame,viewer.view)
	if (speed>=0 and viewer.cursor_ms>=viewer.end_tick) or (speed<0 and viewer.cursor_ms<=viewer.start_tick):
		playing = false

func toggle_play():
	if not viewer:return
	if not playing:
		if SPEEDS[rate]>0 and viewer.cursor_ms>=viewer.end_tick: seek(viewer.start_tick)
		if SPEEDS[rate]<0 and viewer.cursor_ms<=viewer.start_tick: seek(viewer.end_tick)
	playing = not playing

func can_retry() -> bool:
	return retry_enabled and not racing and not instructions.is_empty() and viewer==live and host.sticks.paused

func start_retry() -> bool:
	if not can_retry() or rebuilding:return false
	var end := instructions.size()-1
	while end>=0 and instructions[end][0]>viewer.cursor_ms:end -= 1
	if end<0 or instructions[end][0]<live.start_tick:
		error = "Choose a point after launch."
		return false
	error = ""
	rewind_tick = instructions[end][0]
	expected = live.sample(rewind_tick)
	previous = live
	host.rx.interrupt()
	host.sticks.stop()
	host.rotors.silence()
	rebuilding = true
	playing = false
	viewer = null
	rewind_index = 0
	rewind_frame = {}
	if not host.pilot.restart() or not fresh_tape():
		cancel_retry("Could not restart controller.")
		return false
	ghost.reset()
	return true

func cancel_retry(reason: String):
	rebuilding = false
	host.restart()
	error = reason

func rebuild_slice():
	# Replay original, bounded 1 ms Betaflight inputs. Yield to the UI each
	# few milliseconds. Never inject an attitude or a recorded motor output.
	var stop := Time.get_ticks_usec()+5500
	while rebuilding and Time.get_ticks_usec()<stop:
		if rewind_index>=instructions.size():
			cancel_retry("Missing retry input.")
			return
		var step: Array = instructions[rewind_index]
		rewind_index += 1
		host.pilot.level(step[4])
		var res: Array = host.pilot.advance(step[1],step[2],step[3])
		if res.size()!=9 or res[4]!=step[0]:
			cancel_retry("Retry timing mismatch.")
			return
		var data: Dictionary = host.pilot.instruments()
		rewind_frame = record_step(res,step[2],step[1],data)
		if not retry_enabled:
			cancel_retry("Retry recording error.")
			return
		if step[0]==rewind_tick:
			if res[0].distance_to(expected.p)>.001 or res[6].distance_to(expected.v)>.001 or \
					absf(res[1].dot(expected.q))<.99999 or res[2]!=expected.armed:
				cancel_retry("Replay mismatch. Returned to pad.")
				return
			instructions.resize(rewind_index)
			rebuilding = false
			host.elapsed = rewind_tick
			host.credit = 0
			host.impact_speed = 0.
			host.impact_until = 0
			host.warning = ""
			host.telemetry = data
			host.live_result = res
			host.restore_live_view()
			host.need_edge = step[3]
			host.sticks.ready = false
			host.last = Time.get_ticks_usec()
