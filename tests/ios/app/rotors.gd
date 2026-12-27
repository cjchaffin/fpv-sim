extends AudioStreamPlayer
## The virtual quad drives the Windows Rotors synth. No microphone or samples.
const RATE := 48000
var playback: AudioStreamGeneratorPlayback
var volume := -1
var produced := 0
var skips := 0
var capacity := 0
var target := 0

func enable(value: int):
	if volume==value:return
	volume = value
	if value==0:
		silence()
	else:
		volume_db = linear_to_db(float(value)*.01)

func silence():
	if playing: stop()
	playback = null

func mix(pilot):
	if volume<=0 or not is_inside_tree():return
	if not playing or not playback:
		if stream==null:
			var source := AudioStreamGenerator.new()
			source.mix_rate = RATE
			source.buffer_length = .165
			stream = source
		play()
		playback = get_stream_playback() as AudioStreamGeneratorPlayback
		if not playback:return
		capacity = playback.get_frames_available()
		target = 0
		skips = 0
	# The backend consumes whole mixer blocks. Budget one full block plus
	# two video frames. Short device blocks keep stick-to-sound delay low.
	if not target or playback.get_skips()>skips:
		var block := AudioServer.get_time_since_last_mix()+AudioServer.get_time_to_next_mix()
		target = mini(capacity,ceili(RATE*clampf(block+.034,.050,.156)))
	var n := maxi(0,target-(capacity-playback.get_frames_available()))
	if n>=16:
		var samples: PackedVector2Array = pilot.audio(n,RATE,true)
		if samples.size()==n and playback.push_buffer(samples):
			produced += n
	skips = playback.get_skips()
