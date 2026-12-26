extends SceneTree

## Stage with timing.py. The local Acro solver consumes synthetic commands.
## No device enumeration, virtual firmware, physical output or recording.
const Demo := preload("res://FlightDemo.gd")
const RATE := 48000
const PER_TICK := 48
const FPS := 60
const START := Vector3(0,20,0)
var core: Object
var failures := 0
var checks := 0

# Exercise the production offline time loop with a short Acro input and
# counters in place of the view, overlay and playback device.
class Trace:
	const DURATION_MS := 1000
	static func sticks(t: int) -> Vector4:
		return Vector4(0,0,0,.31 if t < 700 else .52)

	static func advance(craft: Object, start: int, stop: int) -> bool:
		for i in range(start,stop):
			craft.tick(.001,sticks(i),i >= 300,false)
		return true

class Host:
	var core: Object
	var state: Dictionary
	var sampled := {}
	var rendered := 0
	var redraws := 0
	var stopped := 0
	var deck:
		get: return self

	func queue_redraw() -> void:
		redraws += 1

	func render_flight(_dt, _start, _end) -> void:
		rendered += 1

	func _stop_sound() -> void:
		stopped += 1

func expect(condition: bool, label: String) -> void:
	checks += 1
	if not condition:
		failures += 1
		if failures < 10:
			printerr("AUDIO_TIMING_FAIL ",label)

func _initialize() -> void:
	var profile := OS.get_user_data_dir().simplify_path()
	if (DisplayServer.get_name() != "headless" or AudioServer.get_driver_name() != "Dummy"
			or profile != OS.get_environment("KILN_AUDIO_TEST_ROOT").simplify_path()
			or profile.get_file() != "SoundFixture" or not ClassDB.class_exists("KilnCore")):
		printerr("Run timing.py with an isolated headless Dummy project.")
		quit(2)
		return
	call_deferred("run")

func run() -> void:
	core = ClassDB.instantiate("KilnCore")
	core.configure({})
	core.surface(PackedVector3Array([Vector3(-50,0,-50),Vector3(-50,0,50),
		Vector3(50,0,50),Vector3(50,0,-50)]),PackedInt32Array([0,1,2,0,2,3]),6)
	expect(core.bake() == 2,"test pad")
	for ms in [17,33]:
		localization(ms)
	for line in Demo.RUNS:
		expect(line.DURATION_MS * FPS % 1000 == 0,"whole video frames for "+line.PAD)
	var first := film_second(false)
	var second := film_second(true)
	expect(first == second,"reset and split reads reproduce identical stereo samples")
	core.reset(START,0.)
	var cold := PackedVector2Array()
	cold.resize(2047)
	expect(core.audio(cold.size(),RATE,true) == cold,"no old samples after an active reset")
	await queue_test()
	print("AUDIO_TIMING ","PASS " if failures == 0 else "FAIL ",checks," checks, ",failures," failed")
	quit(int(failures > 0))

func pulse(ms: int, command: bool, per_tick: bool) -> Dictionary:
	core.reset(START,0.)
	core.audio(2047,RATE,true)
	var samples := PackedVector2Array()
	for i in ms:
		var active := command and i == ms - 1
		core.tick(.001,Vector4(0,0,0,.8) if active else Vector4.ZERO,active,false)
		if per_tick:
			samples.append_array(core.audio(PER_TICK,RATE,true))
	if not per_tick:
		samples = core.audio(PER_TICK*ms,RATE,true)
	return {"samples":samples,"state":core.telemetry()}

func localization(ms: int) -> void:
	var reference := pulse(ms,false,true)
	var exact := pulse(ms,true,true)
	var quiet := pulse(ms,false,false)
	var block := pulse(ms,true,false)
	var start := (ms-1)*PER_TICK
	expect(exact.state == block.state and reference.state == quiet.state,"audio cadence leaves flight unchanged")
	expect(exact.samples.size() == ms*PER_TICK and block.samples.size() == ms*PER_TICK,"pulse length")
	expect(exact.samples.slice(0,start) == reference.samples.slice(0,start),"no command heard before its physics interval")
	expect(exact.samples.slice(start) != reference.samples.slice(start),"response in final millisecond")
	# An endpoint-based live fill cannot distinguish a late change from an
	# earlier one. Characterize the discrepancy without requiring it forever.
	var energy := 0.
	var early := -1
	for i in start:
		var delta: Vector2 = block.samples[i] - quiet.samples[i]
		energy += delta.length_squared()
		if early < 0 and delta.length() > 1.e-5:
			early = i
	print("LATE_STEP ",ms," ms, expected sample ",start,", endpoint difference at ",early,
		", earlier stereo RMS difference ",sqrt(energy/(2.*start)))

func film_second(split: bool) -> PackedVector2Array:
	# Match a 60 Hz picture clock to whole 1 ms physics intervals. Extract
	# 48 stereo frames per tick and verify every cumulative frame boundary.
	core.reset(START,0.)
	var pcm := PackedVector2Array()
	var t := 0
	var host := Host.new()
	host.core = core
	var demo := Demo.new()
	demo.attach(host)
	demo.run = Trace
	for f in FPS:
		var stop := roundi((f+1)*1000./FPS)
		if split:
			while t < stop:
				Trace.advance(core,t,t+1)
				pcm.append_array(core.audio(13,RATE,true))
				pcm.append_array(core.audio(PER_TICK-13,RATE,true))
				t += 1
		else:
			var chunk := PackedVector2Array()
			demo.advance_to(stop,chunk)
			pcm.append_array(chunk)
		var state: Dictionary = core.telemetry()
		expect(state.tick == stop and state.drops == 0 and not state.firmware,"1 kHz Acro clock")
		expect(pcm.size() == stop*PER_TICK and absi(pcm.size()-(f+1)*800) <= 16,"picture and PCM boundary")
	expect(pcm.size() == RATE and pcm.to_byte_array().size() == RATE*8,"one second interleaved float stereo")
	if not split:
		expect(demo.frozen and demo.problem.is_empty() and host.stopped == 1,"one clean offline completion")
		expect(host.rendered == FPS and host.redraws == FPS,"one view update per picture")
	var peak := 0.
	for pair in pcm:
		peak = maxf(peak,maxf(absf(pair.x),absf(pair.y)))
	expect(is_finite(peak) and peak > .01 and peak < 1.,"finite active pass")
	return pcm

func queue_test() -> void:
	var stream := AudioStreamGenerator.new()
	stream.mix_rate = RATE
	stream.buffer_length = .036
	var isolated := stream.instantiate_playback() as AudioStreamGeneratorPlayback
	var capacity := isolated.get_frames_available()
	var silence := PackedVector2Array()
	silence.resize(capacity)
	expect(capacity >= 1728 and capacity <= 32768,"queue fits one native request")
	expect(isolated.push_buffer(silence) and isolated.get_frames_available() == 0,"fill disconnected generator")
	expect(not isolated.push_buffer(silence) and isolated.get_skips() == 0,"push rejection differs from starvation")
	var player := AudioStreamPlayer.new()
	player.stream = stream
	root.add_child(player)
	player.play()
	var previous := player.get_stream_playback() as AudioStreamGeneratorPlayback
	expect(previous.push_buffer(silence),"startup fill")
	# Starve the Dummy consumer deliberately. Mix quantum and wall-time
	# scheduling are platform dependent, so report skip counts separately.
	await create_timer(.25).timeout
	var skipped := previous.get_skips()
	var available := previous.get_frames_available()
	silence.resize(available)
	expect(available == 0 or previous.push_buffer(silence),"refill after starvation")
	player.stop()
	player.play()
	var current := player.get_stream_playback() as AudioStreamGeneratorPlayback
	expect(previous != current and current.get_frames_available() == capacity,"new playback after stop")
	print("GENERATOR source Hz ",stream.mix_rate,", Dummy mix Hz ",AudioServer.get_mix_rate(),
		", capacity ",capacity,", skips before refill ",skipped,", replacement skips ",current.get_skips())
	player.stop()
	player.queue_free()
	await create_timer(.25).timeout
