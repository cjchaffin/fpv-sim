extends SceneTree
## Headless client of the shipped KilnCore interface. Run via replay.py in a
## disposable local staging directory. No editor, controller, GPU or network.

const Parts := preload("res://catalog/Catalog.gd")
const CASES := {
	"stock": {},
	"ballast": {"ballast": "b50"},
	"pack": {"battery": "p1550"},
}
const TRACE := "res://tests/flight/sticks.csv"
# A repeatable render cadence with short frames and isolated hitches. All
# intervals stay below the host's 100 ms cap. fps=0 selects this schedule.
const IRREGULAR_MS := [3,7,17,5,33,13,15,41,11,54,4,9]
var core: Object
var failures := 0
var worst_reset_ms := 0.0
var spec: Dictionary
var fps: int
var frame_sampled: bool
var log_file: FileAccess
var frame_file: FileAccess
var reference_ticks := {}
var held_frames := {}
var warm_ticks := 0


func check(success: bool, message: String) -> void:
	if success:
		return
	failures += 1
	if failures < 8:
		printerr("REPLAY FAILURE ", message)


func load_traces(path: String = TRACE) -> Dictionary:
	var f := FileAccess.open(path, FileAccess.READ)
	if not f:
		check(false, "Trace file missing")
		return {}
	var traces := {}
	f.get_csv_line()
	while not f.eof_reached():
		var row := f.get_csv_line()
		if row.size() == 1 and row[0].is_empty():
			continue
		if row.size() != 8 or row[2].to_int() <= 0 or row[3] not in ["0","1"]:
			check(false, "Malformed trace row")
			return {}
		var sticks := Vector4.ZERO
		for j in 4:
			check(row[4+j].is_valid_float(), "Non-numeric input")
			sticks[j] = row[4+j].to_float()
			check(absf(sticks[j]) <= 1.0, "Input range")
		check(sticks.w >= 0.0, "Negative throttle")
		if not traces.has(row[0]):
			traces[row[0]] = []
		var trace: Array = traces[row[0]]
		var start: int = 0 if trace.is_empty() else trace.back().end_ms
		trace.append({"name": row[1], "end_ms": start + row[2].to_int(),
			"armed": row[3] == "1", "sticks": sticks})
	f.close()
	return traces


func restart(altitude: float) -> void:
	var then := Time.get_ticks_usec()
	core.reset(Vector3(0,altitude,0), 0.0)
	var duration := (Time.get_ticks_usec() - then) * 0.001
	worst_reset_ms = maxf(worst_reset_ms, duration)
	var s: Dictionary = core.telemetry()
	check(duration < 1000, "Reset took a second or longer")
	check(s.firmware and not s.armed and s.tick == 0 and s.drops == 0, "Reset state")
	check(s.rpm == Vector4.ZERO and s.motor == Vector4.ZERO, "Motor history")
	check(s.v == Vector3.ZERO and s.rates == Vector3.ZERO and s.q == Quaternion.IDENTITY, "Motion history")
	check(s.elapsed == 0 and s.contacts == 0 and s.impact == 0 and s.peak == 0, "Contact history")
	check(s.soc == 1.0 and s.mah == 0.0 and absf(s.volts-25.2) < 1e-6, "Pack history")


func state_row(s: Dictionary) -> Dictionary:
	return {"tick":s.tick, "drops":s.drops, "contacts":s.contacts, "armed":s.armed,
		"p":[s.p.x,s.p.y,s.p.z], "v":[s.v.x,s.v.y,s.v.z], "rates":[s.rates.x,s.rates.y,s.rates.z],
		"q":[s.q.x,s.q.y,s.q.z,s.q.w], "rpm":[s.rpm.x,s.rpm.y,s.rpm.z,s.rpm.w],
		"motor":[s.motor.x,s.motor.y,s.motor.z,s.motor.w],
		"volts":s.volts, "amps":s.amps, "soc":s.soc, "mah":s.mah}


func replay(name: String, events: Array, record: bool, check_held := false) -> Dictionary:
	restart(0.072 + maxf(0.0,spec.cg.y))
	var result := {"phases":{}, "inputs":[], "catch_ms":-1, "reverse_ms":-1, "low_y":1e6, "max_a":0.0}
	var frame := 0
	var t := 0.0
	var i := 0
	var previous_event := -1
	var previous_tick := 0
	var gate := false
	var duration: int = events.back().end_ms
	var matched := 0
	if frame_sampled and not check_held:
		held_frames[name] = []
	if record:
		reference_ticks[name] = []
	while t < duration - 1e-8:
		frame += 1
		var next_frame: float = frame * 1000.0 / fps if fps else t + IRREGULAR_MS[(frame-1)%IRREGULAR_MS.size()]
		if check_held:
			next_frame = t + 1
		var end := minf(duration,next_frame)
		while t < end - 1e-8:
			while t >= events[i].end_ms - 1e-8:
				i += 1
			var event: Dictionary = events[i]
			# Exact replay splits at stick transitions inside a frame. The
			# comparison mode holds the frame-start sample to the next frame.
			var stop := end if frame_sampled else minf(end,event.end_ms)
			var dt := (stop-t) * 0.001
			var input: Dictionary = core.sample(dt,false,event.sticks,gate != event.armed)
			gate = event.armed
			check(input.ok and input.armed == gate, "Software interlock")
			# A one-tick shift can land between virtual receiver updates and
			# leave the motion unchanged. Check input timing independently.
			if i != previous_event:
				var cmd: Vector4 = input.sticks
				result.inputs.append([event.name,previous_tick,input.armed,cmd.x,cmd.y,cmd.z,cmd.w])
				previous_event = i
			core.tick(dt,input.sticks,input.armed,false)
			t = stop
			var s: Dictionary = core.telemetry()
			previous_tick = s.tick
			check(s.tick == int(floor(t+1e-8)) and s.drops == 0, "Fixed step count")
			check(s.p.is_finite() and s.v.is_finite() and s.q.is_finite(), "Non-finite telemetry")
			check(s.firmware and (t < 400 or s.armed), "Firmware arming")
			if frame_file and absf(t-end) < 1e-8:
				frame_file.store_line(JSON.stringify([name,state_row(s)],"",true,true))
			if check_held:
				# Python projected the commands onto the frame-start clock.
				# Replay that input at 1 kHz and compare every observed frame.
				if matched < held_frames[name].size() and s.tick == held_frames[name][matched].tick:
					check(state_row(s) == held_frames[name][matched],
						"Held replay diverged at %s tick %d" % [name,s.tick])
					matched += 1
			elif frame_sampled:
				held_frames[name].append(state_row(s))
			if fps == 1000:
				# Compare unrounded host values across warm boots, including the
				# first arm and low-throttle transition after a full power run.
				var physical := [s.tick,s.drops,s.contacts,s.armed,s.p,s.v,s.q,s.rates,
					s.rpm,s.motor,s.volts,s.amps,s.soc,s.mah]
				if record:
					reference_ticks[name].append(physical)
				else:
					check(physical == reference_ticks[name][s.tick-1],
						"Warm replay diverged at %s tick %d" % [name,s.tick])
					warm_ticks += 1
			if record:
				log_file.store_csv_line(PackedStringArray([name,event.name,str(s.tick),
					str(input.sticks.x),str(input.sticks.y),str(input.sticks.z),str(input.sticks.w),
					str(s.p.x),str(s.p.y),str(s.p.z),str(s.v.x),str(s.v.y),str(s.v.z),
					str(s.q.x),str(s.q.y),str(s.q.z),str(s.q.w),
					str(s.rates.x),str(s.rates.y),str(s.rates.z),str(s.volts),str(s.amps),
					str(s.mah),str(s.armed),str(s.drops),
					str(s.target.x),str(s.target.y),str(s.target.z),
					str(s.rpm.x),str(s.rpm.y),str(s.rpm.z),str(s.rpm.w)]))
			if event.name == "catch":
				result.low_y = minf(result.low_y,s.p.y)
				if s.v.y >= 0 and result.catch_ms < 0:
					result.catch_ms = s.tick - events[i-1].end_ms
			if event.name == "left" and result.reverse_ms < 0 and s.rates.x <= 0:
				result.reverse_ms = s.tick - events[i-1].end_ms
			if event.name == "punch":
				result.max_a = maxf(result.max_a,s.amps)
			if not frame_sampled and absf(t-event.end_ms) < 1e-8:
				result.phases[event.name] = state_row(s)
	var final: Dictionary = core.telemetry()
	check(final.tick == duration and final.drops == 0, "Replay end time")
	check(final.armed and final.contacts == 0, "Uncommanded stop or impact during replay")
	result.final = state_row(final)
	result.frames = frame
	result.held_checks = matched
	return result


func held(count: int, throttle: float, armed: bool, edge: bool = false) -> void:
	# Steady intervals in 20 ms blocks. Sim still runs at 1 kHz.
	for i in count:
		var d: Dictionary = core.sample(.020,false,Vector4(0,0,0,throttle),edge and i==0)
		check(d.armed == armed, "Hold interlock")
		core.tick(.020,d.sticks,d.armed,false)


func hover_at(stick: float) -> float:
	# Start clear of the floor, drop during centring and arm, brake the drop
	# with a short pulse and allow five seconds for inflow and vertical drag.
	restart(20.0)
	held(15,0.0,false)
	held(5,0.0,true,true)
	held(16,0.44,true)
	held(200,stick,true)
	var before: Dictionary = core.telemetry()
	held(50,stick,true)
	var after: Dictionary = core.telemetry()
	check(after.tick == 5720 and after.drops == 0 and after.armed, "Hover timing")
	check(after.contacts == 0 and after.p.y > 1, "Hover ground contact")
	return after.p.y - before.p.y


func hover_grid() -> Dictionary:
	var rows := []
	var zero := -1.0
	for level in [.234,.242,.250,.258,.266,.274,.282]:
		var velocity := hover_at(level)
		if not rows.is_empty() and rows.back()[1] <= 0.0 and velocity >= 0.0:
			var prev: Array = rows.back()
			zero = lerpf(prev[0],level,-prev[1]/(velocity-prev[1]))
		rows.append([level,velocity])
	check(zero > 0.2 and zero < 0.29, "Hover crossing")
	var rounded := snappedf(maxf(0.23,zero),.001)
	var residual := hover_at(rounded)
	check(absf(residual) < 0.22, "Hover verification drift")
	return {"grid":rows, "crossing":zero, "rounded":rounded, "drift_mps":residual}


func fixture() -> Array:
	# Exact physical fields consumed by the independent C++ coast fixture.
	return [spec.mass_kg,spec.cg.x,spec.cg.y,spec.cg.z,
		spec.inertia.x,spec.inertia.y,spec.inertia.z,
		spec.drag_area.x,spec.drag_area.y,spec.drag_area.z,
		spec.wheelbase_m,spec.kv,spec.prop_inches,spec.pitch_inches,spec.blades,spec.cells,
		spec.capacity_mah,spec.resistance_ohm,spec.esc_amps,spec.winding_ohm,
		spec.rotor_inertia,spec.avionics_watts]


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var expected := OS.get_environment("KILN_REPLAY_ROOT").simplify_path()
	if (args.size() != 3 or not CASES.has(args[0]) or not ClassDB.class_exists("KilnCore")
			or DisplayServer.get_name() != "headless" or expected.get_file() != "Replay"
			or expected != OS.get_user_data_dir().simplify_path()):
		printerr("Stage with replay.py so each replay gets its own process and virtual controller.")
		quit(2)
		return
	fps = args[1].to_int()
	frame_sampled = args[2] == "held"
	if (args[1] not in ["0","30","60","120","144","1000"] or args[2] not in ["held","exact"]
			or (fps == 1000 and frame_sampled)):
		quit(2)
		return
	spec = Parts.spec(CASES[args[0]])
	check(spec.compatible and spec.warnings.is_empty(), "Spec selection")
	core = ClassDB.instantiate("KilnCore")
	core.clear_site()
	core.surface(PackedVector3Array([Vector3(-300,0,-300),Vector3(-300,0,300),
		Vector3(300,0,300),Vector3(300,0,-300)]),PackedInt32Array([0,1,2,0,2,3]),6)
	check(core.bake() == 2, "Flat pad")
	core.configure(spec)
	var profile := ProjectSettings.globalize_path("user://replay_fc")
	if DirAccess.dir_exists_absolute(profile):
		printerr("Refusing to reuse a controller profile")
		quit(2)
		return
	var fc: Dictionary = core.controller("open",profile,int(spec.hd))
	if not fc.active or not fc.ok or fc.port != 0 or fc.clients != 0:
		printerr("Isolated firmware required")
		quit(2)
		return
	var result := {"case":args[0],"fps":fps,"mode":args[2],"fc":fc.version,"fixture":fixture()}
	var traces := load_traces()
	var reference := fps == 1000
	if not frame_sampled:
		frame_file = FileAccess.open("user://frames.ndjson",FileAccess.WRITE)
		check(frame_file != null, "Frame log")
	if reference:
		log_file = FileAccess.open("user://samples.csv",FileAccess.WRITE)
		log_file.store_line("trace,phase,tick,r,p,y,t,x_m,y_m,z_m,vx,vy,vz,qx,qy,qz,qw,roll_dps,pitch_dps,yaw_dps,V,A,mAh,armed,drops,setpoint_roll_dps,setpoint_pitch_dps,setpoint_yaw_dps,rpm_rr,rpm_fr,rpm_rl,rpm_fl")
	for name in traces:
		result[name] = replay(name,traces[name],reference)
	if frame_sampled:
		var accepted := load_traces("res://tests/flight/held-%d.csv" % fps)
		for name in traces:
			var repeated := replay(name,accepted[name],false,true)
			check(repeated.inputs == result[name].inputs, "Held input timing or values diverged in " + name)
			result[name].held_checks = repeated.held_checks
			check(repeated.held_checks == result[name].frames, "Missing held frame")
	if frame_file:
		frame_file.close()
		frame_file = null
	if reference:
		log_file.close()
		result.in_process = replay("coast",traces.coast,false).final
		result.power_in_process = replay("power",traces.power,false).final
		result.warm_ticks = warm_ticks
		result.hover = hover_grid()
		restart(1.0)
		core.tick(.175,Vector4.ZERO,false,false)
		var stalled: Dictionary = core.telemetry()
		check(stalled.tick == 100 and stalled.drops == 75, "Deliberate long-frame counter")
		result.stall = [stalled.tick,stalled.drops]
		restart(1.0)
	core.controller("close","",0)
	result.reset_ms = worst_reset_ms
	result.failures = failures
	print("REPLAY ",JSON.stringify(result,"",true,true))
	quit(1 if failures else 0)
