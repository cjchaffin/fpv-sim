extends SceneTree
## External QA only. live_flight.py supplies a disposable project, profile and one-run permit.
const Harbour := preload("res://lines/HarbourRun.gd")
const Quay := preload("res://lines/EstuaryCircuit.gd")
const Tape := preload("res://lines/StickTape.gd")
const HARBOUR_MARKS := [51500, 78889, 78890, 118987, 120000, 120001, 160277, 171500]
const QUAY_MARKS := [0, 9000, 9001, 15000, 18000]
const SIZE := Vector2i(1920, 1080)

var sim
var practice
var rendered := false
var chase := false
var folder := ""
var token := ""
var marks := {}
var selected := false


func _initialize():
	run.call_deferred()


func fail(reason: String) -> Dictionary:
	print("KILN_LIVE_FAIL ", reason)
	quit(11)
	return {}


func isolated() -> bool:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2 or args[0] not in ["harbour", "ghost"] or args[1] not in ["headless", "rendered"]:
		return false
	chase = args[0] == "ghost"
	rendered = args[1] == "rendered"
	folder = OS.get_environment("KILN_SHOTS").replace("\\", "/").simplify_path()
	token = OS.get_environment("KILN_LIVE_TOKEN")
	var profile := OS.get_user_data_dir().replace("\\", "/").simplify_path()
	var project := ProjectSettings.globalize_path("res://").replace("\\", "/").simplify_path().trim_suffix("/")
	if not folder.is_absolute_path() or folder.get_base_dir().get_file() != "work" \
			or project != folder + "/s" or profile != folder + "/roaming/KilnFPV" \
			or token.length() != 32 or not token.is_valid_hex_number(false) \
			or rendered == (DisplayServer.get_name() == "headless"):
		return false
	var permit := folder + "/permit"
	if not FileAccess.file_exists(permit) or FileAccess.get_file_as_string(permit) != token + " " + " ".join(args) \
			or FileAccess.file_exists("user://hangar-v1.json") or DirAccess.dir_exists_absolute("user://recordings-v1"):
		return false
	return DirAccess.remove_absolute(permit) == OK


func site_ready(child):
	# Main has selected Estuary and built the real scene. Consume the map
	# request before _ready dispatches its separate review or demo driver.
	if child == sim.site:
		selected = true
		sim.args = PackedStringArray()


func display_ok() -> bool:
	if not AudioServer.is_bus_mute(0) or Engine.max_fps != 165:
		return false
	if not rendered:
		return AudioServer.get_driver_name() == "Dummy"
	return AudioServer.get_driver_name() == "WASAPI" and DisplayServer.window_get_size() == SIZE \
			and root.size == SIZE and is_equal_approx(root.scaling_3d_scale, 1.0) \
			and DisplayServer.window_get_vsync_mode() == DisplayServer.VSYNC_DISABLED


func run():
	if not isolated():
		return fail("Fresh profile and live_flight.py required")
	print("KILN_LIVE_BEGIN ", token)
	sim = load("res://Main.tscn").instantiate()
	sim.args = PackedStringArray(["--benchmark" if rendered else "--test-maps", "--location=Estuary"])
	sim.child_entered_tree.connect(site_ready)
	root.add_child(sim)
	sim.set_process(false)
	sim.set_process_input(false)
	current_scene = sim
	if not selected or not sim.auto_mode or sim.page != "home" or not sim.saves.allow_write \
			or not sim.fc.active or sim.fc.port != 0 or sim.fc.get("clients", 0) != 0 \
			or sim.location != 5 or sim.pilot.input != "keys" or sim.radio_active \
			or sim.pilot.quality != 1 or not sim.pilot.osd or sim.pilot.wind != 0 or sim.pilot.latency:
		return fail("Expected the stock virtual controller and isolated High preset")
	practice = sim.practice
	var pad := Quay.PAD if chase else Harbour.PAD
	for index in sim.site.meta.pads.size():
		if sim.site.meta.pads[index][0] == pad:
			sim.change_pad(index - sim.pad_index)
			break
	if sim.pilot.pad != pad or sim.pad_save_warning != "":
		return fail("Launch selection")
	sim.launch()
	if sim.page != "flight" or sim.state.tick != 0 or not practice.live or practice.live.pad_id != pad:
		return fail("Free flight launch")
	# Let the new viewport and pump settle outside the interval sample.
	if rendered:
		for i in 90:
			await process_frame
			sim._sound()
		# Query the actual drawable once outside the timed section. The
		# texture size alone can reflect a stretched canvas transform.
		await RenderingServer.frame_post_draw
		if root.get_texture().get_image().get_size() != SIZE:
			return fail("Expected native 1920 x 1080 drawable")
	if not display_ok():
		return fail("Incorrect audio, mute, cap or resolution")
	var source: Dictionary = await fly(18000 if chase else Harbour.DURATION_MS, 0)
	if source.is_empty():
		return
	var source_voice: int = sim.playback.get_instance_id() if sim.playback else 0
	if not reopen(source):
		return fail("Saved slot, scrub, trim or first-arm mismatch")
	var voice := 0
	var measured := {}
	if chase:
		practice.press("dvr/ghost")
		if not practice.reference or practice.reference != practice.tape:
			return fail("Ghost selection")
		var reference = practice.reference
		practice.close()
		sim.action("reset")
		if sim.page != "flight" or sim.state.tick != 0 or not practice.live or practice.live == reference \
				or practice.reference != reference:
			return fail("Ghost reset")
		# Keep the true arm edge. Delay the lift and all later changes.
		measured = await fly(15000, 300)
		if measured.is_empty():
			return
		if practice.reference != reference or reference.end_tick != 18000 \
				or measured.in_frustum * 2 < measured.frames or measured.max_gap_m < 4.0:
			return fail("Ghost did not stay ahead in the camera frustum")
		voice = sim.playback.get_instance_id() if sim.playback else 0
		sim.pause_flight()
	if rendered and root.get_texture().get_image().get_size() != SIZE:
		return fail("Drawable resized")
	if not display_ok() or not sim.fc.active or sim.fc.port or sim.radio_active:
		return fail("Display or virtual controller changed")
	# Like FlightReview.finish, wait for the mixer to release the stopped
	# queue on its own clock before quitting this short-lived process.
	sim.player.stream = null
	sim.core.controller("close", "", 0)
	var deadline := Time.get_ticks_msec() + 500
	for handle in [source_voice, voice]:
		while handle and is_instance_id_valid(handle):
			if Time.get_ticks_msec() >= deadline:
				return fail("Mixer still owns playback")
			await process_frame
	var report := {
		"token": token, "version": sim.BUILD, "pad": pad, "rendered": rendered,
		"audio": AudioServer.get_driver_name(), "muted": AudioServer.is_bus_mute(0),
		"limit": Engine.max_fps, "quality": "High", "source": source,
		"resolution": [root.size.x, root.size.y] if rendered else [],
		"case": "ghost" if chase else "harbour"
	}
	if chase:
		report.chase = measured
	var output := FileAccess.open(folder + "/trace.json", FileAccess.WRITE)
	if not output:
		return fail("Report unavailable")
	output.store_string(JSON.stringify(report, "", true, true))
	output.close()
	print("KILN_LIVE_PASS ", token)
	quit(0)


func bookmark(channels: Vector4) -> Dictionary:
	return {"p": sim.state.p, "q": sim.state.q, "v": sim.state.v, "channels": channels,
			"soc": sim.state.soc, "armed": sim.state.armed}


func reopen(row: Dictionary) -> bool:
	var live = practice.live
	var boundary: int = row.start_tick
	if not live.has_armed() or (live.first_arm_tick() > 0) != chase:
		return false
	practice.show()
	if sim.page != "pause" or practice.tape != live:
		return false
	practice.press("dvr/save")
	if practice.saved_slot != 1:
		return false
	practice.press("dvr/library")
	practice.press("dvr/open/1")
	var saved = practice.tape
	if not saved or saved == live or practice.live != live or saved.count != row.retained \
			or saved.start_tick != boundary or saved.end_tick != row.end_tick \
			or saved.pad_id != live.pad_id or saved.first_arm_tick() != live.first_arm_tick() \
			or not saved.has_armed() or practice.can_ghost() != chase:
		return false
	# Compare the original telemetry with the on-disk reopening. Exercise
	# clamping, a half-millisecond interpolation, then backwards exact seeks.
	practice._seek(boundary - 2000)
	if practice.frame.tick != boundary:
		return false
	practice._seek(row.end_tick + 2000)
	if practice.frame.tick != row.end_tick:
		return false
	var mid := 9000 if chase else 78889
	practice._seek(mid + 0.5)
	if practice.frame.tick != mid + 0.5 or practice.frame.channels != marks[mid].channels \
			or not practice.frame.p.is_equal_approx(marks[mid].p.lerp(marks[mid + 1].p, 0.5)):
		return false
	var backwards := marks.keys()
	backwards.reverse()
	for tick in backwards:
		practice._seek(tick)
		var frame = practice.frame
		var original = marks[tick]
		if frame.tick != tick or frame.p != original.p or frame.v != original.v or frame.q != original.q \
				or frame.channels != original.channels or frame.armed != original.armed \
				or absf(frame.soc - original.soc) > 0.000001:
			return false
	return sim.state.tick == row.end_tick and practice.journal.valid and practice.journal.end_tick == row.end_tick


func fly(duration: int, delay: int) -> Dictionary:
	var events: Array = Quay.EVENTS if chase else Harbour.EVENTS
	var anchors := QUAY_MARKS if chase else HARBOUR_MARKS
	var a := 0
	var i := 0
	var t := 0
	var frames := 0
	var evicted := 0
	var ticks := PackedInt32Array([0])
	var intervals := PackedInt64Array()
	var ends := PackedInt32Array()
	var distance := 0.0
	var low_z: float = sim.state.p.z
	var high_z: float = low_z
	var visible := 0
	var in_frustum := 0
	var gap := 0.0
	var live = practice.live
	var journal = practice.journal
	marks.clear()
	if not live or not journal.valid or journal.count or live.count != 1 or events[0][0] != 0:
		return fail("Missing clean journal or recording")
	if anchors[0] == 0:
		marks[0] = bookmark(Vector4.ZERO)
		a += 1
	if rendered:
		await process_frame
	var skips: int = sim.audio_skips()
	var rejected: int = sim.rejected_buffers
	var audio: int = sim.audio_frames
	var profile: Dictionary = sim.profile.duplicate()
	var start := Time.get_ticks_usec()
	var previous := start
	while t < duration:
		frames += 1
		var target := mini(duration, floori(frames * 1000.0 / 165.0))
		if rendered:
			await process_frame
			var now := Time.get_ticks_usec()
			intervals.append(now - previous)
			previous = now
			# Follow cumulative wall time. Preserve long intervals and split
			# the physics work, including stick edges inside the same frame.
			target = mini(duration, floori((now - start) * 0.001))
			ends.append(target)
		elif frames % 500 == 0:
			await process_frame
		var first := t
		var bench := Time.get_ticks_usec()
		while t < target:
			var stop := mini(target, t + Tape.MAX_BLOCK_MS)
			if t < Tape.ARM_MS:
				stop = mini(stop, Tape.ARM_MS)
			if i + 1 < events.size():
				stop = mini(stop, events[i + 1][0] + delay)
			if a < anchors.size():
				stop = mini(stop, anchors[a])
			if stop <= t:
				return fail("Invalid command boundary")
			var dt := (stop - t) * 0.001
			var edge := t == Tape.ARM_MS
			var d: Dictionary = sim.core.sample(dt, false, events[i][1], edge)
			sim.sampled = d
			if not d.ok or d.armed != (t >= Tape.ARM_MS) or sim.pending_hold \
					or sim.stick_input(dt, edge or d.armed or sim.state.armed or not d.get("safe", true), false):
				return fail("Unexpected input gate at %d" % t)
			if d.armed:
				sim.armed_once = true
			var channels: Vector4 = d.sticks if d.armed else Vector4.ZERO
			var before: Vector3 = sim.state.p
			sim.core.tick(dt, channels, d.armed, false)
			sim.state = sim.core.telemetry()
			practice.capture(channels)
			var state = sim.state
			t = stop
			ticks.append(t)
			while ticks[evicted] < t - 120000:
				evicted += 1
			if not state.firmware or state.tick != t or state.drops or state.contacts or (t >= 400 and not state.armed) \
					or not state.p.is_finite() or not state.v.is_finite() or state.soc <= 0.0 \
					or not journal.valid or journal.end_tick != t or journal.count != ticks.size() - 1 \
					or practice.live != live or live.end_tick != t or live.start_tick != ticks[evicted] \
					or live.count != ticks.size() - evicted:
				return fail("Flight, DVR or retry continuity at %d" % t)
			distance += before.distance_to(state.p)
			low_z = minf(low_z, state.p.z)
			high_z = maxf(high_z, state.p.z)
			if a < anchors.size() and t == anchors[a]:
				marks[t] = bookmark(channels)
				a += 1
				if t == 120000 and (live.start_tick != 0 or live.first_arm_tick() <= 0):
					return fail("Early eviction")
				if t == 120001 and (live.start_tick == 0 or live.first_arm_tick() != -1):
					return fail("Missing first eviction")
			if i + 1 < events.size() and t == events[i + 1][0] + delay:
				i += 1
		sim.render_flight((t - first) * 0.001, bench, Time.get_ticks_usec())
		sim.deck.queue_redraw()
		if sim.page != "flight" or sim.state.tick != t or practice.live != live:
			return fail("Unexpected reset or pause")
		if delay and practice.ghost and practice.ghost.visible:
			visible += 1
			if sim.camera.is_position_in_frustum(practice.ghost.pose.origin):
				in_frustum += 1
				gap = maxf(gap, practice.ghost.distance_m)
	var state = sim.state
	if sim.profile.frames - profile.frames != frames or not display_ok():
		return fail("Render path or display changed")
	if not chase and (distance < 3800.0 or low_z > -950.0 or high_z < 953.0 or live.start_tick != 51500 \
			or state.p.distance_to(Vector3(200, 6.5, 900)) > 0.01 or state.v.length() > 0.01):
		return fail("Harbour route or final hover")
	if chase and (distance < 220.0 or live.start_tick != 0 or live.first_arm_tick() <= 0):
		return fail("Quay route or arm evidence")
	var result := {
		"frames": frames, "interval_us": Array(intervals), "frame_end_tick": Array(ends),
		"journal_rows": journal.count,
		"evicted": evicted, "retained": live.count, "start_tick": live.start_tick, "end_tick": live.end_tick,
		"distance_m": distance, "min_z": low_z, "max_z": high_z,
		"final_m": [state.p.x, state.p.y, state.p.z], "soc": state.soc,
		"delay_ms": delay, "visible": visible, "in_frustum": in_frustum, "max_gap_m": gap,
		"drops": state.drops, "contacts": state.contacts, "skips": sim.audio_skips() - skips,
		"audio_frames": sim.audio_frames - audio, "rejected": sim.rejected_buffers - rejected,
		"core_us": sim.profile.core_us - profile.core_us, "osd_us": sim.profile.osd_us - profile.osd_us,
		"sound_us": sim.profile.sound_us - profile.sound_us
	}
	if rendered:
		await process_frame
		result.drain_us = Time.get_ticks_usec() - previous
	return result
