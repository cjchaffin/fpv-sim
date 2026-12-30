extends SceneTree
## Refuse an existing library. Run in a fresh headless scratch profile as
## described in docs/Recorder.md. Uses synthetic telemetry only.

const Recording := preload("res://practice/Recording.gd")
const Library := preload("res://practice/Library.gd")
const CAMERA := {"tilt": 22., "fov": 117., "hd": false, "camera_position": Vector3(.02, .03, -.08)}
const SENTINEL := "omit_this_private_fixture_value"
const INPUT := Vector4(.1, -.2, .4, .7)
const ROOT := "user://recordings-v1"
const SLOT := ROOT + "/slot-01"
const FINAL := SLOT + "/flight.kvr"
const STAGE := SLOT + "/pending.kvr"
var checks := 0
var failed := 0


func check(ok: bool, detail: String) -> void:
	checks += 1
	if not ok:
		failed += 1
		if failed <= 15:
			printerr("RECORDER FAIL ", detail)


func point(ms: int) -> Dictionary:
	var t := ms * .001
	return {"tick": ms, "p": Vector3(2 * t, 5 - t, -3 * t), "q": Quaternion(Vector3.UP, t),
			"v": Vector3(2, -1, -3), "camera_p": Vector3(2 * t - .1, 5.05 - t, .15 - 3 * t),
			"camera_q": Quaternion(Vector3.RIGHT, t - .05), "camera_lag": 50, "control_lag": 17,
			"rates": Vector3(1, 2, 3) * t, "target": Vector3(14, 22, 50),
			"motor": Vector4(.1, .2, .3, .4), "rpm": Vector4(101, 200, 311, 400),
			"drive": Vector4(.2, .3, .4, .5), "impact": .875, "peak": 1.25,
			"volts": 24.5 - t, "amps": 3. + t, "mah": t, "soc": .75, "ground": 1.,
			"hover": .3, "motor_limit": 81., "elapsed": t, "contacts": 1 if ms >= 1000 else 0,
			"drops": 2, "armed": ms >= 1000, "modes": 2 if ms >= 1000 else 0,
			"firmware": true, "status": SENTINEL, "radio": SENTINEL, "aircraft": SENTINEL}


func clip() -> Recording:
	var tape := Recording.new()
	tape.begin(4, point(900), Vector4.ZERO, "Violet/prism", CAMERA.merged({"name": SENTINEL}))
	tape.capture(point(1000), INPUT, Vector4.ZERO)
	tape.capture(point(1100), Vector4.ONE)
	return tape


func timeline() -> void:
	var tape := Recording.new()
	check(tape.sample(0.).is_empty() and tape.advance(1.).is_empty(), "empty playhead")
	check(not tape.capture(point(1), INPUT), "begin required")
	var seen := {}
	for site in Recording.PADS.size():
		for pad in Recording.PADS[site]:
			check(tape.begin(site, point(10), INPUT, pad) and tape.pad_id == pad, "launch " + pad)
			seen[pad] = true
	check(seen.size() == 51 and Recording.PADS[5].size() == 12, "51 unique named starts across nine sites")
	check(not tape.begin(0, point(20), INPUT, "Violet/prism"), "cross-map pad")
	check(not tape.begin(0, point(20), INPUT, SENTINEL), "unknown pad")
	check(not tape.begin(Recording.PADS.size(), point(20)), "unknown site")
	for invalid in [{"tilt": -1}, {"fov": 0}, {"camera_position": Vector3.INF}, {"hd": 1}]:
		check(not tape.begin(0, point(20), INPUT, "", invalid), "bad optics")
	tape = clip()
	var at := tape.sample(1000)
	check(tape.start_tick == 900 and tape.end_tick == 1100 and tape.duration_ms == 200, "absolute clock")
	check(tape.location == 4 and tape.pad_id == "Violet/prism" and tape.view == CAMERA, "camera metadata")
	check(at.p == point(1000).p and at.q == point(1000).q and at.tick == 1000, "exact endpoints")
	check(at.sticks == INPUT and at.channels == Vector4.ZERO, "pilot and transmitted commands")
	check(at.armed and at.firmware and at.modes == 2 and at.contacts == 1, "discrete endpoint")
	check(at.camera_lag == 50 and at.control_lag == 17 and at.drops == 2, "lag and drops")
	check(not at.has("status") and not at.has("aircraft") and not at.has("radio"), "string filtering")
	at.p = Vector3.INF
	var copied := tape.view
	copied.hd = true
	check(tape.sample(1000).p.is_finite() and not tape.view.hd, "copy isolation")
	var before := tape.sample(999.99)
	check(not before.armed and before.modes == 0 and before.contacts == 0 and before.sticks == Vector4.ZERO,
			"no command, arm or collision before the tick")
	check(tape.cursor_ms == 1100 and tape.sample(-20).tick == 900 and tape.sample(99999).tick == 1100, "ghost read")
	check(tape.seek(975.625).tick == 975.625 and tape.cursor_ms == 975.625, "sub-ms seek")
	check(tape.advance(.05, -1.5).tick == 900.625 and tape.advance(.1, -1.).tick == 900, "reverse")
	check(tape.advance(.2, 0.).tick == 900 and tape.advance(.2, 2.).tick == 1100, "pause and fast end")
	check(tape.advance(-1.).is_empty() and tape.seek(INF).is_empty() and tape.advance(.1, NAN).is_empty()
			and tape.cursor_ms == 1100, "nonfinite or negative clock")
	var a := point(0)
	var b := point(100)
	b.q = -Quaternion(Vector3.UP, deg_to_rad(10.))
	tape.begin(0, a)
	tape.capture(b, INPUT)
	check(tape.sample(50.).q.is_equal_approx(Quaternion(Vector3.UP, deg_to_rad(5.))), "shortest arc")
	check(not tape.capture(point(100), INPUT) and not tape.capture(a, INPUT) and tape.count == 2, "stale samples")
	a.tick = 16777217
	b.tick = 16777218
	tape.begin(0, a)
	tape.capture(b, INPUT)
	check(tape.duration_ms == 1 and tape.sample(16777217.5).tick == 16777217.5, "long simulation")


func timing() -> void:
	for hz in [15, 24, 30, 60, 90, 144, 165, 240, 500, 1000]:
		var tape := Recording.new()
		tape.begin(0, point(0))
		for i in range(1, hz * 2 + 1):
			if not tape.capture(point(roundi(1000. * i / hz)), INPUT):
				check(false, "capture cadence " + str(hz))
		check(tape.duration_ms == 2000 and tape.count == hz * 2 + 1, "cadence " + str(hz))
		for ms in [2.125, 237.5, 748.875, 1373.25, 1999.95]:
			var s := tape.sample(ms)
			var t: float = ms * .001
			check(s.p.distance_to(Vector3(2 * t, 5 - t, -3 * t)) < .00001, "position interpolation")
			check(s.camera_p.distance_to(Vector3(2 * t - .1, 5.05 - t, .15 - 3 * t)) < .00001, "camera position")
			check(s.q.is_equal_approx(Quaternion(Vector3.UP, t)) and s.q.is_normalized(), "attitude interpolation")
			check(s.camera_q.is_equal_approx(Quaternion(Vector3.RIGHT, t - .05)), "delayed camera attitude")
			check(absf(s.volts - (24.5 - t)) < .00001 and absf(s.elapsed - t) < .000001, "continuous telemetry")
		for speed in [.25, .5, 1., 2., -.5, -1.]:
			tape.seek(0 if speed > 0 else 2000)
			for i in hz:
				tape.advance(1. / hz, speed)
			var expected: float = (0 if speed > 0 else 2000) + 1000. * speed
			check(absf(tape.cursor_ms - expected) < 1e-7, "playback clock %s fps × %s" % [hz, speed])
		tape.seek(0.)
		for i in hz:
			tape.advance(1. / hz)
		check(tape.sample(tape.cursor_ms).armed, "exact arm tick at " + str(hz))


func malformed() -> void:
	var tape := clip()
	for bad in [null, {}, {"p": Vector3.ZERO}, {"tick": 1234, "q": Quaternion.IDENTITY}, "foreign"]:
		check(not tape.capture(bad, INPUT), "bad sample type")
	for patch in [{"tick": 1250.5}, {"tick": -1}, {"tick": Recording.MAX_TICK + 1}, {"p": Vector3.INF},
			{"q": Quaternion(0, 0, 0, 0)}, {"camera_q": Vector4.ZERO}, {"camera_p": null},
			{"v": "invalid"}, {"rates": Vector3(NAN, 0, 0)}, {"motor": -Vector4.ONE}, {"drive": Vector4.INF},
			{"rpm": Vector4.ONE * 1e7}, {"volts": NAN}, {"amps": -1}, {"soc": 1.01}, {"modes": 4},
			{"elapsed": INF}, {"firmware": 1}, {"armed": "yes"}, {"contacts": -1}, {"camera_lag": 121}]:
		check(not tape.capture(point(1200).merged(patch, true), INPUT), "bad field " + str(patch.keys()))
	for sticks in [Vector4.INF, Vector4(2, 0, 0, 0), Vector4(0, 0, 0, -.1), Vector3.ZERO]:
		check(not tape.capture(point(1200), sticks) and not tape.capture(point(1200), INPUT, sticks), "bad inputs")
	check(tape.count == 3 and tape.end_tick == 1100, "rejected samples preserve last flight")


func write_fixture(path: String, data: PackedByteArray) -> bool:
	if path not in [FINAL, STAGE, SLOT + "/foreign.bin"]:
		return false
	var f := FileAccess.open(path, FileAccess.WRITE)
	if not f:
		return false
	var ok := f.store_buffer(data)
	f.close()
	return ok


func with_digest(bytes: PackedByteArray) -> PackedByteArray:
	var hash := HashingContext.new()
	hash.start(HashingContext.HASH_SHA256)
	hash.update(bytes)
	var result := bytes.duplicate()
	result.append_array(hash.finish())
	return result


func storage() -> void:
	var library := Library.new()
	var tape := clip()
	var single := Recording.new()
	single.begin(4, point(1))
	check(library.list_recordings().is_empty() and library.open(1) == null, "empty library")
	check(library.save(null) == -1 and library.save(single) == -1, "incomplete save refused")
	check(not DirAccess.dir_exists_absolute(ROOT), "no automatic folder or save")
	check(library.save(tape) == 1 and library.error.is_empty(), "explicit save")
	var bytes := FileAccess.get_file_as_bytes(FINAL)
	check(bytes.decode_u16(4) == 1 and bytes.decode_u16(8) == 4 and bytes.decode_u16(10) == 1,
			"legacy Violet launch code")
	check(bytes.size() == tape.byte_count() and not bytes.hex_encode().contains(SENTINEL.to_utf8_buffer().hex_encode()),
			"only schema fields stored")
	var entries := library.list_recordings()
	check(entries.size() == 1 and entries[0].available and entries[0].status == "saved", "saved status")
	check(entries[0].slot == 1 and entries[0].location == 4 and entries[0].pad_id == tape.pad_id
			and entries[0].bytes == tape.byte_count() and entries[0].duration_ms == 200, "slot metadata")
	var copy := library.open(1)
	check(copy != null and copy.cursor_ms == 900 and copy.view == CAMERA, "reopen starts at beginning")
	for ms in [900., 951.125, 1000., 1045., 1100.]:
		check(copy.sample(ms) == tape.sample(ms), "exact saved round trip")
	check(copy.capture(point(1200), INPUT) and copy.count == 4 and tape.count == 3, "independent loaded copy")
	check(FileAccess.get_file_as_bytes(FINAL) == bytes, "playback and capture leave disk alone")
	for bad_slot in [null, -1, 0, 25, true, 1., "1", "../slot-01", FINAL, []]:
		check(library.open(bad_slot) == null and not library.erase(bad_slot, true), "arbitrary path or bad slot")
	check(not library.erase(1) and not library.erase(1, "yes") and not library.erase(1, 1), "confirmation required")
	check(DirAccess.rename_absolute(FINAL, STAGE) == OK, "interrupted promotion fixture")
	check(library.list_recordings()[0].recovered and library.open(1).sample(1000.) == tape.sample(1000.),
			"complete staged recording")
	check(not FileAccess.file_exists(FINAL) and FileAccess.get_file_as_bytes(STAGE) == bytes,
			"recovery read is non-mutating")
	check(write_fixture(FINAL, bytes.slice(0, 20)) and library.open(1) != null, "bad primary and good stage")
	check(library.list_recordings()[0].bytes == bytes.size() + 20, "count both generations")
	check(write_fixture(STAGE, bytes.slice(0, 17)) and library.open(1) == null, "neither complete")
	check(not library.list_recordings()[0].available and library.save(tape) == 2, "damaged slot retained")
	check(FileAccess.get_file_as_bytes(FINAL).size() == 20 and library.erase(2, true), "no overwrite")
	check(library.erase(1, true) and library.list_recordings().is_empty(), "explicit delete")


func previous_save() -> void:
	# The eight-pad writer produced this exact KVR1 file from the same inputs.
	var start := {"tick": 0, "armed": false, "p": Vector3(-1000., 183., 1000.), "q": Quaternion.IDENTITY}
	var finish := start.merged({"tick": 20, "armed": true, "modes": 1}, true)
	var tape := Recording.new()
	var library := Library.new()
	check(tape.begin(5, start, Vector4.ZERO, "Estuary/headland") and tape.capture(finish, Vector4.ZERO),
			"previous recorder inputs")
	check(library.save(tape) == 1, "legacy save")
	var expected := "a1258ec68ee2d4e88997bc3824c705eebc7c6e201d4f55fb0efd5ab87a713b98"
	check(FileAccess.get_sha256(FINAL) == expected, "eight-pad writer bytes unchanged")
	var loaded := library.open(1)
	check(loaded != null and loaded.first_arm_tick() == 20 and loaded.pad_id == "Estuary/headland",
			"derive arm on open without changing header")
	check(FileAccess.get_sha256(FINAL) == expected and library.erase(1, true), "passive legacy playback")


func launch_alignment() -> void:
	var tape := Recording.new()
	const PAD := "Estuary/airfield"
	check(tape.first_arm_tick() == -1, "empty recording has no launch")
	check(tape.begin(5, point(0), INPUT, PAD) and tape.first_arm_tick() == -1, "one sample")
	check(tape.capture(point(900), INPUT) and tape.first_arm_tick() == -1, "still disarmed")
	check(not tape.capture(point(900).merged({"armed": true}, true), INPUT)
			and tape.first_arm_tick() == -1, "discarded arm does not register")
	check(tape.capture(point(1000), INPUT, Vector4.ZERO) and tape.first_arm_tick() == 1000,
			"first observed powered tick")
	check(tape.capture(point(1200).merged({"armed": false}, true), INPUT)
			and tape.capture(point(1300), INPUT), "disarm and rearm")
	tape.seek(950.125)
	check(tape.first_arm_tick() == 1000 and tape.cursor_ms == 950.125, "first arm independent of cursor")
	check(not tape.begin(5, point(0), INPUT, "bad") and tape.first_arm_tick() == 1000, "invalid reset")
	var library := Library.new()
	check(library.save(tape) == 1, "save alignment")
	var loaded := library.open(1)
	check(loaded != null and loaded.first_arm_tick() == 1000 and loaded.cursor_ms == 0,
			"loaded first arm remains the original edge")
	check(library.erase(1, true), "remove alignment fixture")
	for pad in ["", PAD]:
		var start := 100 if pad == PAD else 0
		check(tape.begin(5, point(start), INPUT, pad) and tape.capture(point(1000), INPUT)
				and tape.first_arm_tick() == -1, "custom or missing reset")
	check(tape.begin(5, point(0).merged({"armed": true}, true), INPUT, PAD)
			and tape.capture(point(100), INPUT) and tape.capture(point(1000), INPUT)
			and tape.first_arm_tick() == -1, "initially armed cannot become a launch")
	check(tape.begin(5, point(0), INPUT, PAD) and tape.first_arm_tick() == -1, "begin resets powered history")


func harbour() -> void:
	# Independent wire-order fixture from the three generations of Estuary.
	var codes := ["", "Estuary/foundry", "Estuary/loft", "Estuary/beacon", "Estuary/sluice",
			"Estuary/drydock", "Estuary/seagate", "Estuary/eventpier", "Estuary/headland",
			"Estuary/airfield", "Estuary/railyard", "Estuary/gardens", "Estuary/highland"]
	var library := Library.new()
	var tape := Recording.new()
	var a := point(1000)
	var b := point(1001)
	a.tick = 16777217
	b.tick = 16777218
	for code in codes.size():
		var pad: String = codes[code]
		# The corner is more than 2.8 km from the centre.
		a.p = Vector3(2000 if code & 1 else -2000, 183, 2000 if code & 2 else -2000)
		a.camera_p = a.p + CAMERA.camera_position
		b.p = a.p + Vector3.DOWN
		b.camera_p = b.p + CAMERA.camera_position
		check(tape.begin(5, a, INPUT, pad, CAMERA) and tape.capture(b, INPUT), "harbour " + pad)
		check(library.save(tape) == 1, "harbour save " + pad)
		var bytes := FileAccess.get_file_as_bytes(FINAL)
		check(bytes.decode_u16(4) == 1 and bytes.decode_u16(8) == 5 and bytes.decode_u16(10) == code,
				"stable site and launch codes")
		var listing := library.list_recordings()
		check(listing.size() == 1 and listing[0].location == 5 and listing[0].pad_id == pad, "harbour listing")
		var copy := library.open(1)
		check(copy != null and copy.location == 5 and copy.pad_id == pad and copy.cursor_ms == a.tick
				and copy.sample(a.tick).p == a.p and copy.sample(b.tick).camera_p == b.camera_p
				and copy.seek(a.tick + .5).p == a.p + Vector3.DOWN * .5, "harbour round trip " + pad)
		if code == 12:
			for pair in [[5, 13], [8, 5], [4, 8], [Recording.PADS.size(), 0], [5, 65535]]:
				var body := bytes.slice(0, -Recording.DIGEST_BYTES)
				body.encode_u16(8, pair[0])
				body.encode_u16(10, pair[1])
				check(write_fixture(FINAL, with_digest(body)) and library.open(1) == null
						and not library.list_recordings()[0].available, "unknown site/pad code " + str(pair))
			for offset in [8, 16, 48, 56]:
				var body := bytes.slice(0, -Recording.DIGEST_BYTES)
				body.encode_float(Recording.HEADER_BYTES + offset, -2007.5 if offset >= 48 else 2005.5)
				check(write_fixture(FINAL, with_digest(body)) and library.open(1) == null,
						"reject out-of-bounds saved body or camera")
		check(library.erase(1, true), "release harbour fixture")
	for pad in [null, 7, "Estuary", "eventpier/Estuary", "Estuary/Grandstand", "Estuary/eventpier ",
			"Estuary/Headland", "Estuary/seagates", "Violet/prism", "Estuary/Terminus",
			"Estuary/airfield/", "Estuary/garden", "Estuary/../highland"]:
		check(not tape.begin(5, a, INPUT, pad), "invalid harbour pad")
	for site in [0, 1, 2, 3, 4, 6, 7, 8, -1, Recording.PADS.size(), true, 5.0, "5"]:
		check(not tape.begin(site, a, INPUT, "Estuary/loft"), "foreign or malformed site")
	check(not tape.begin(5, a.merged({"p": Vector3.INF}, true), INPUT, ""), "invalid custom start")
	check(not tape.begin(5, a.merged({"camera_p": Vector3(16385, 0, 0)}, true), INPUT, ""),
			"custom start camera outside telemetry bounds")
	check(not tape.begin(5, a.merged({"q": Quaternion(0, 0, 0, 0)}, true), INPUT, ""),
			"custom start attitude invalid")
	check(tape.pad_id == "Estuary/highland" and tape.count == 2, "invalid launch preserves history")
	tape._pad_id = "Violet/prism"
	check(library.save(tape) == -1 and library.list_recordings().is_empty(), "never downgrade to custom start")


func limits_at_sea() -> void:
	var tape := Recording.new()
	for x in [-1., 1.]:
		for z in [-1., 1.]:
			var a := point(0)
			a.p = Vector3(2005. * x, 183., 2005. * z)
			a.camera_p = a.p + Vector3(2. * x, 0., 0.)
			check(tape.begin(5, a, INPUT, "Estuary/railyard"), "square edge plus camera allowance")
			var b := a.merged({"tick": 1}, true)
			for shift in [Vector3(x * .01, 0., 0.), Vector3(0., 0., z * .01)]:
				var bad := b.merged({"p": a.p + shift}, true)
				check(not tape.capture(bad, INPUT) and not tape.begin(5, bad, INPUT, ""),
						"outside host return margin")
			b.camera_p = a.p + Vector3(0., 0., z * 2.01)
			check(not tape.capture(b, INPUT) and tape.count == 1 and tape.end_tick == 0,
					"reject camera outside allowed offset without moving the clock")
			b.camera_p = a.p
			check(tape.capture(b, INPUT) and tape.sample(1).p == a.p, "recording continues after rejection")


func passage(pad: String, duration: int, hz: int, direction: float) -> void:
	# Synthetic one-way line, using the same span and duration as a passage.
	# The first arm has expired by the end, but a later re-arm is retained.
	var tape := Recording.new()
	var library := Library.new()
	var state := point(0)
	state.p = Vector3(200. * direction, 6.5, 1900. * direction)
	state.camera_p = state.p
	check(tape.begin(5, state, Vector4.ZERO, pad, CAMERA), "passage launch")
	var frames := ceili(duration * hz / 1000.)
	var capture_us := 0
	var first_arm := -1
	for frame in range(1, frames + 1):
		var tick := mini(duration, roundi(frame * 1000. / hz))
		state.tick = tick
		state.armed = (tick >= 500 and tick < 30000) or tick >= 60000
		state.elapsed = tick * .001
		state.p.z = direction * (1900. - 3800. * tick / duration)
		state.camera_p.z = direction * (1900. - 3800. * maxi(0, tick - 50) / duration)
		var began := Time.get_ticks_usec()
		var accepted := tape.capture(state, INPUT, Vector4.ZERO)
		capture_us += Time.get_ticks_usec() - began
		if not accepted:
			check(false, "passage capture %s at tick %d after %d" % [pad, tick, tape.end_tick])
			return
		if first_arm < 0 and state.armed:
			first_arm = tick
			check(tape.first_arm_tick() == tick, "live first arm " + pad)
		if tick == 120000:
			check(tape.first_arm_tick() == first_arm and tape.start_tick == 0, "last eligible launch tick")
	var first := duration - Recording.WINDOW_MS
	check(tape.start_tick >= first and tape.start_tick < first + ceili(1000. / hz)
			and tape.end_tick == duration and tape.count <= 120 * hz + 1, "retained passage window")
	check(tape.first_arm_tick() == -1 and not tape.sample(tape.start_tick).armed and tape.sample(60000).armed,
			"never align a trimmed recording to a re-arm")
	check(not state.has("sticks") and not state.has("channels") and state.status == SENTINEL,
			"recording does not mutate input telemetry")
	var last := tape.sample(duration)
	check(last.p == state.p and last.camera_p == state.camera_p and last.channels == Vector4.ZERO
			and last.sticks == INPUT and not last.has("status"), "passive commanded and observed values")
	state.p = Vector3.ZERO
	check(tape.sample(duration).p == last.p and library.list_recordings().is_empty(), "no shared pose or autosave")
	check(library.save(tape) == 1, "save passage")
	var digest := FileAccess.get_sha256(FINAL)
	var before := Time.get_ticks_usec()
	var loaded := library.open(1)
	var open_us := Time.get_ticks_usec() - before
	check(loaded != null and loaded.duration_ms == tape.duration_ms and loaded.first_arm_tick() == -1,
			"reopened trimmed timeline")
	if loaded:
		var middle := duration * .5
		check(loaded.sample(0).tick == loaded.start_tick and loaded.seek(middle).p.distance_to(
				Vector3(200. * direction, 6.5, 0.)) < .0003, "interpolate across center plane")
		check(loaded.advance(1., -1.) == tape.sample(middle - 1000.)
				and loaded.advance(500., 2.) == last, "passage rewind and clamp")
		check(loaded.sample(duration - .25) == tape.sample(duration - .25)
				and FileAccess.get_sha256(FINAL) == digest, "fractional sample leaves save intact")
	print("RECORDER ", pad, " at ", hz, " Hz, ", frames, " captures, ", tape.count, " retained. ",
			"Mean capture %.2f us, open %.1f ms." % [capture_us / float(frames), open_us / 1000.])
	check(library.erase(1, true), "release passage fixture")


func damage() -> void:
	var library := Library.new()
	var tape := clip()
	check(library.save(tape) == 1, "fresh damaged-file fixture")
	var original := FileAccess.get_file_as_bytes(FINAL)
	var flipped := original.duplicate()
	flipped[Recording.HEADER_BYTES + 20] ^= 1
	for bad in [PackedByteArray(), original.slice(0, 55), original.slice(0, -1), flipped, original + flipped]:
		check(write_fixture(FINAL, bad) and library.open(1) == null, "truncated, corrupt or trailing data")
		check(library.list_recordings()[0].status == "damaged", "damage visible")
	# The schema validator must also reject malformed but checksum-consistent
	# rows. No arbitrary Variant or object deserialization is used.
	var row := Recording.HEADER_BYTES
	var second := row + Recording.ROW_BYTES
	for patch in [["u32", 0, 0], ["u16", 4, 99], ["u16", 6, 4], ["u16", 8, 99], ["u16", 10, 100],
			["u32", 12, Recording.MAX_COUNT + 1], ["s64", 16, 899], ["s64", 24, 1101],
			["f32", 32, INF], ["f32", 36, 73], ["f32", 40, NAN], ["u32", 52, 2],
			["s64", second, 900], ["s64", second, 899], ["f32", row + 8, NAN], ["f32", row + 20, 3.],
			["f32", row + 100, -2.], ["f32", row + 116, INF], ["f32", row + 200, 2.],
			["u16", row + 232, 121], ["u32", row + 236, 16]]:
		var body := original.slice(0, -Recording.DIGEST_BYTES)
		match patch[0]:
			"u32": body.encode_u32(patch[1], patch[2])
			"u16": body.encode_u16(patch[1], patch[2])
			"s64": body.encode_s64(patch[1], patch[2])
			"f32": body.encode_float(patch[1], patch[2])
		check(write_fixture(FINAL, with_digest(body)) and library.open(1) == null, "malformed field " + str(patch))
	check(write_fixture(FINAL, original) and write_fixture(SLOT + "/foreign.bin", original), "protected fixture")
	check(not library.list_recordings()[0].deletable and not library.erase(1, true)
			and library.save(tape) == -1 and library.open(1) == null, "protect unknown contents")
	check(FileAccess.get_file_as_bytes(FINAL) == original and DirAccess.remove_absolute(SLOT + "/foreign.bin") == OK,
			"protected data unchanged")
	check(library.erase(1, true), "fixture cleaned")


func limits() -> void:
	var library := Library.new()
	var tape := clip()
	for i in range(1, Library.MAX_SLOTS + 1):
		check(library.save(tape) == i, "slot " + str(i))
	check(library.list_recordings().size() == Library.MAX_SLOTS and library.save(tape) == -1, "slot cap")
	check(library.erase(3, true) and library.save(tape) == 3, "reuse confirmed empty slot only")
	for i in range(1, Library.MAX_SLOTS + 1):
		check(library.erase(i, true), "confirmed clear " + str(i))
	check(DirAccess.make_dir_absolute(SLOT) == OK, "interrupted empty slot")
	check(not library.list_recordings()[0].available, "empty slot stays visible")
	var file := FileAccess.open(FINAL, FileAccess.WRITE)
	file.seek(Library.MAX_BYTES - 1)
	check(file.store_8(0), "oversize marker")
	file.close()
	check(library.open(1) == null and library.save(tape) == -1 and "full" in library.error, "byte cap")
	check(library.erase(1, true), "remove oversize fixture")


func retention() -> void:
	var tape := Recording.new()
	var s := point(1000)
	tape.begin(0, s, INPUT, "apron", CAMERA)
	var start := Time.get_ticks_usec()
	var latest := Recording.WINDOW_MS + 2375
	for tick in range(1001, latest + 1):
		s.tick = tick
		s.p.x = tick * .001
		if not tape.capture(s, INPUT):
			check(false, "full-rate capture")
			break
	var capture_us := Time.get_ticks_usec() - start
	check(tape.count == Recording.MAX_COUNT and tape.duration_ms == Recording.WINDOW_MS, "rolling bound")
	check(tape.start_tick == 2375 and tape.end_tick == latest, "partial first page trimmed")
	check(tape._pages.size() <= ceili(float(Recording.MAX_COUNT) / Recording.PAGE_ROWS) + 1, "page bound")
	check(tape.sample(0.).tick == tape.start_tick, "old samples inaccessible")
	start = Time.get_ticks_usec()
	var matched := true
	for i in 5000:
		var t := tape.start_tick + float((i * 4831) % Recording.WINDOW_MS) + .25
		matched = matched and absf(tape.sample(t).p.x - t * .001) < .00002
	var seek_us := Time.get_ticks_usec() - start
	check(matched, "random-access seek over full retention window")
	var library := Library.new()
	start = Time.get_ticks_usec()
	var slot := library.save(tape)
	var write_us := Time.get_ticks_usec() - start
	start = Time.get_ticks_usec()
	var loaded := library.open(slot)
	var open_us := Time.get_ticks_usec() - start
	check(slot == 1 and loaded != null and loaded.count == tape.count, "largest allowed save")
	if loaded:
		for ms in [0., 2375., 2375.5, 2700., 3071., 3072., 65535.75, float(latest)]:
			check(loaded.sample(ms) == tape.sample(ms), "page round trip")
	check(library.erase(slot, true), "remove large fixture")
	print("RECORDER synthetic full window ", tape.byte_count(), " bytes. Mean capture %.2f us, seek %.2f us. " %
			[capture_us / float(latest - 1000), seek_us / 5000.], "Save %.1f ms, open %.1f ms." %
			[write_us / 1000., open_us / 1000.])


func _initialize() -> void:
	var expected := OS.get_environment("KILN_RECORDING_ROOT").replace("\\", "/").to_lower()
	var actual := OS.get_user_data_dir().replace("\\", "/").to_lower()
	var dir := DirAccess.open("user://")
	if DisplayServer.get_name() != "headless" or not expected.ends_with("/kilndvrfixture") \
			or actual != expected or not dir \
			or dir.dir_exists(Library.FOLDER) or dir.file_exists(Library.FOLDER) or dir.is_link(Library.FOLDER):
		printerr("Use a fresh, isolated headless recording fixture.")
		quit(2)
		return
	timeline()
	timing()
	malformed()
	storage()
	previous_save()
	launch_alignment()
	harbour()
	limits_at_sea()
	passage("Estuary/airfield", 169800, 165, 1.)
	passage("Estuary/gardens", 169400, 60, -1.)
	damage()
	limits()
	retention()
	print("RECORDER checks=", checks, " failed=", failed)
	quit(0 if failed == 0 else 1)
