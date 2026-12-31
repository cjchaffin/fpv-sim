extends SceneTree
## Run only in a fresh, isolated ComponentFixture project. See docs/Component-Expansion.md.

const Parts := preload("res://catalog/Catalog.gd")
const Profiles := preload("res://Profiles.gd")
const NEW := {
	"frame": ["dash212", "relay242"], "fc": ["f7_mini"], "esc": ["mini45", "mini52"],
	"motor": ["m1680", "m2020", "m2550"], "prop": ["tri5038", "quad5038", "bi5240"],
	"battery": ["p4s1500", "p1100", "p1800"], "camera": ["hd_sprint", "sd_nano"],
	"vtx": ["hd_dash", "sd_pico"], "antenna": ["rise"], "goggles": ["hd_fast", "sd_box"]
}
const AXES := ["frame", "motor", "prop", "battery", "esc"]
const K5 := {
	"frame": "yard225", "fc": "f7", "esc": "fifty", "motor": "m1850", "prop": "tri43",
	"battery": "p1300", "receiver": "rx900", "camera": "hd_cam", "vtx": "hd_link",
	"antenna": "stub", "gps": "none", "action_cam": "none", "accessory": "guards",
	"radio": "usb", "goggles": "hd_visor", "ballast": "none"
}
const DASH := {
	"frame": "dash212", "fc": "f7_mini", "esc": "mini45", "motor": "m2550", "prop": "tri5038",
	"battery": "p4s1500", "camera": "hd_sprint", "vtx": "hd_dash", "antenna": "rise", "goggles": "hd_fast"
}
const ANALOG := {
	"frame": "dash212", "fc": "f4", "esc": "mini52", "motor": "m2020", "prop": "quad5038",
	"battery": "p1100", "camera": "sd_nano", "vtx": "sd_pico", "goggles": "sd_box", "accessory": "none"
}
const RELAY := {
	"frame": "relay242", "motor": "m1680", "prop": "bi5240", "battery": "p1800",
	"action_cam": "naked", "gps": "gnss", "antenna": "rise"
}
var checks := 0
var failures := 0
var examined := 0
var accepted := 0
var legacy := 0
var min_hover := INF
var max_hover := 0.0


func expect(ok: bool, label: String) -> bool:
	checks += 1
	if not ok:
		failures += 1
		if failures <= 12:
			printerr("EXPANSION_FAIL ", label)
	return ok


func records() -> void:
	var base := Parts.spec({})
	expect(Parts.SCHEMA == 1 and Parts.defaults() == K5, "v1 defaults")
	expect(base.grams == 670 and base.avionics_watts == 8.0 and base.video_latency_ms == 28.0, "K5")
	expect(base.inertia.distance_to(Vector3(.002047, .002942, .001649)) < .000002, "K5 inertia")
	expect(base.cg.distance_to(Vector3(0, .00542, .00175)) < .00001, "K5 balance")
	for slot in NEW:
		for id in NEW[slot]:
			var part := Parts.part(slot, id)
			if not expect(not part.is_empty(), id):
				continue
			expect(part.source == "Estimate" and part.specified.is_empty() and part.source_url.is_empty(), "provenance")
			if slot not in Parts.OFFBOARD:
				expect(part.grams > 0 and part.size_mm[part.size_mm.min_axis_index()] > 0, "physical dimensions")
			var plan := Parts.preview({}, slot, id)
			expect(plan.valid and plan.compatible and plan.after[slot] == id, "requested part " + id)
			expect(plan.before == K5 and plan.changed.has(slot), "preview " + id)
			var saved = JSON.parse_string(JSON.stringify(plan.after))
			expect(Parts.normalize(saved) == plan.after, "part round trip")
			var assembly := Parts.spec(saved)
			expect(assembly.grams != base.grams or assembly.video_latency_ms != base.video_latency_ms, "effect " + id)
	var sprint := Parts.spec(DASH)
	var analog := Parts.spec(ANALOG)
	var relay := Parts.spec(RELAY)
	expect(sprint.cells == 4 and sprint.esc_amps == 45 and sprint.kv == 2550, "4S drive")
	expect(sprint.hd and sprint.tilt == 35 and sprint.fov == 124 and sprint.video_latency_ms == 16, "HD link")
	expect(not analog.hd and analog.tilt == 27 and analog.fov == 120 and analog.video_latency_ms == 11, "analog link")
	expect(analog.blades == 4 and analog.rotor_inertia > sprint.rotor_inertia, "four blade inertia")
	expect(relay.wheelbase_m == .242 and relay.capacity_mah == 1800 and relay.prop_inches == 5.2, "long frame")
	expect(relay.inertia.y > sprint.inertia.y and relay.drag_area.z > sprint.drag_area.z, "loaded frame")
	var pair := {"prop": "p5140", "motor": "xing2"}
	expect(Parts.spec(pair).xing_5140_fit, "6S reference")
	pair.battery = "p4s1500"
	expect(Parts.spec(pair).compatible and not Parts.spec(pair).xing_5140_fit, "4S uses estimated drive")


func transactions() -> void:
	var original := K5.duplicate()
	var short := Parts.preview(original, "frame", "dash212")
	expect(short.linked == ["fc", "esc", "prop"] and short.after.esc == "mini52", "compact conversion")
	expect(Parts.preview(short.after, "frame", "dash212").changed.is_empty(), "idempotent preview")
	expect(Parts.preview(short.after, "esc", "sixty").linked == ["frame"], "restore dual mount")
	expect(Parts.preview(short.after, "prop", "bi5240").after.frame == "brace235", "large prop")
	var six := Parts.preview(DASH, "battery", "p1800")
	expect(six.linked == ["esc", "motor"] and six.after.frame == "dash212", "6S on short frame")
	var four := Parts.preview({}, "motor", "m2550")
	expect(four.linked == ["battery"] and four.after.battery == "p4s1500", "4S on original frame")
	expect(Parts.preview(ANALOG, "goggles", "hd_fast", "hd_sprint").after.camera == "hd_sprint", "restore HD")
	expect(Parts.preview(ANALOG, "vtx", "hd_dash", "sd_cam").after.camera == "hd_cam", "bad HD preference")
	var bad := Parts.preview(original, "motor", "missing")
	expect(not bad.valid and bad.changed.is_empty() and bad.after == K5, "unknown ID ignored")
	short.after.frame = "changed"
	expect(short.before == K5 and original == K5 and Parts.defaults() == K5, "cancel preserves source")
	var corrupt := {"frame": "dash212", "motor": "m2550"}
	var kept := Parts.normalize(corrupt)
	expect(kept.frame == "dash212" and kept.motor == "m2550", "raw conflicts kept")
	var check := Parts.preview(kept, "antenna", "rise")
	expect(not check.compatible and check.warnings.size() == 4 and check.linked.is_empty(), "unrelated conflict")
	var clear := Parts.clearance(DASH)
	expect(clear.disc_gap_mm > 22.0 and clear.post_gap_mm > 1 and clear.post_gap_mm < 2, "Dash clearances")
	expect(Parts.clearance(corrupt).post_gap_mm < 0, "undersized frame")
	expect(not Parts.spec({"camera": "sd_nano", "vtx": "hd_dash"}).compatible, "format conflict")


func matrix(ids: Dictionary, estimator: Object, level := 0, old := true) -> void:
	# Independent expectations for the three original envelope.gd load cases.
	if level < AXES.size():
		var key: String = AXES[level]
		for part in Parts.options(key):
			ids[key] = part.id
			matrix(ids, estimator, level + 1, old and part.id not in NEW[key] and part.id not in ["micro140", "whoop65", "whoop75", "cruiser308", "m3800", "m2150", "m1300", "tri3028", "race5048", "tri7037", "p4s750", "p6s4200"])
		return
	examined += 1
	var frame_ok: bool = (ids.prop != "bi5240" or ids.frame in ["brace235", "relay242", "cruiser308"]) and \
			(ids.prop != "tri7037" or ids.frame == "cruiser308") and (ids.prop != "tri3028") and (ids.motor != "m3800")
	if ids.frame == "dash212":
		frame_ok = ids.prop in ["bi40", "hqv2", "tri5038", "quad5038", "race5048"] and ids.motor != "m3800" and \
				ids.fc == "f4" and ids.esc in ["compact", "mini45", "mini52"]
	elif ids.frame in ["micro140", "whoop65", "whoop75"]:
		frame_ok = ids.prop == "tri3028" and ids.motor == "m3800" and ids.fc == "f4" and ids.esc in ["compact", "mini45", "mini52"]
	var cells_ok: bool = ids.battery in ["p4s1500", "p4s750"] or (ids.motor not in ["m2550", "m3800"] and ids.esc != "mini45")
	var data := Parts.spec(ids)
	expect(data.compatible == (frame_ok and cells_ok), "raw fit")
	if old:
		legacy += 1
		expect(data.compatible and data.selection == ids, "v1 build retained")
	if not data.compatible:
		expect(not data.warnings.is_empty(), "blocked reason")
		return
	accepted += 1
	if estimator != null:
		# Analytical hover at full charge. This does not run the controller.
		estimator.configure(data)
		estimator.reset(Vector3.ZERO, 0.0)
		var state: Dictionary = estimator.telemetry()
		expect(state.hover > 0 and state.hover < 1 and absf(state.volts - data.cells*4.2) < .00001, "hover and voltage")
		min_hover = minf(min_hover, state.hover)
		max_hover = maxf(max_hover, state.hover)
	expect(data.inertia.is_finite() and data.cg.is_finite() and data.drag_area.is_finite(), "finite assembly")
	expect(data.mass_kg > .10 and data.mass_kg < 2.5 and data.rotor_inertia > 1e-7 and data.rotor_inertia < 6e-5,
			"host mass and rotor limits")
	for axis in 3:
		expect(data.inertia[axis] > .00005 and data.inertia[axis] < .05 and data.drag_area[axis] > .001
				and data.drag_area[axis] < .20, "body limits")


func envelope(estimator: Object) -> void:
	var light := Parts.change({}, "camera", "sd_cam")
	light.merge({"fc": "f4", "receiver": "rx24", "accessory": "none"}, true)
	var loaded := Parts.defaults()
	loaded.merge({"action_cam": "full", "antenna": "long", "gps": "gnss", "accessory": "armor", "ballast": "b100"}, true)
	for selection in [Parts.defaults(), light, loaded]:
		matrix(selection, estimator)
	expect(examined == 145800 and accepted == 47006 and legacy == 2592, "envelope counts")
	print("COMPONENT_MATRIX ", accepted, " valid, ", examined-accepted, " rejected, ", legacy, " legacy")
	if estimator != null:
		print("COMPONENT_HOVER ", min_hover, " to ", max_hover)

func setup_controller(core: Object, folder: String, initial: int, replacement: int) -> void:
	var fc: Dictionary = core.controller("open", folder, 1)
	if expect(fc.active and fc.port == 0, "private controller"):
		if initial > 0:
			expect(fc.p.x == initial, "controller readback")
		if replacement > 0:
			fc = core.controller("apply", "set p_roll = %d" % replacement, 0)
			expect(fc.ok and fc.p.x == replacement, "virtual profile change")
	core.controller("close", "", 0)


func persistence(core: Object) -> void:
	var p := Profiles.new()
	var legacy_row := {"id": "k5", "name": "K5", "parts": {"motor": "xing2", "prop": "p5140"},
			"controller": "acro", "firmware_seen": false, "rates": [78, 72, 64]}
	var saved := FileAccess.open(p.file_path, FileAccess.WRITE)
	if not expect(saved != null, "scratch profile"):
		return
	saved.store_string(JSON.stringify({"version": 1, "airframes": [legacy_row], "options": {}}))
	saved.close()
	if not expect(p.restore() and p.active().parts.battery == "p1300", "sparse v1 load"):
		return
	expect(Parts.spec(p.active().parts).xing_5140_fit and p.active().rates[0] == 78, "retain old fit and rates")
	if core != null:
		setup_controller(core, p.directory(), 0, 51)
		p.active().controller = "firmware"
		p.active().firmware_seen = true
	if not expect(p.store(), "write normalized v1"):
		return
	var original: Dictionary = p.active().duplicate(true)
	var image: String = p.directory().path_join("controller.eeprom")
	var digest := FileAccess.get_sha256(image) if core != null else ""
	if core != null:
		expect(not digest.is_empty(), "source controller image")
	if not expect(p.begin_copy(), "candidate aircraft"):
		return
	var ids: Dictionary = p.active().parts
	for slot in DASH:
		ids = Parts.change(ids, slot, DASH[slot])
	p.active().parts = ids
	p.active().optics.hd_sprint = [39, 125]
	p.active().rates[0] = 84
	p.active().match_data = {"charge": 81}
	p.active().motor_limit = 76
	if core != null:
		setup_controller(core, p.directory(), 51, 54)
	if not expect(p.commit_copy(), "save expanded copy"):
		return
	var reopened := Profiles.new()
	if not expect(reopened.restore() and reopened.index == 1, "reopen copy"):
		return
	var copy: Dictionary = reopened.active()
	expect(copy.parts == Parts.normalize(DASH) and copy.optics.hd_sprint == [39, 125], "new options survive")
	expect(copy.rates[0] == 84 and copy.motor_limit == 76 and copy.match_data == {"charge": 81}, "copy settings")
	expect(reopened.airframes[0] == original, "source settings retained")
	var raw = JSON.parse_string(FileAccess.get_file_as_string(p.file_path))
	expect(not raw.airframes[0].has("match_data") and not raw.airframes[0].has("motor_limit"), "sparse v1 save")
	expect(raw.airframes[1].match_data == {"charge": 81.0} and not raw.airframes[1].has("mode_ranges"), "sparse copy")
	if core != null:
		expect(FileAccess.get_sha256(image) == digest, "source firmware bytes unchanged")
		setup_controller(core, reopened.directory(), 54, 0)
		setup_controller(core, reopened.directory(0), 51, 0)


func mesh_differs(a: ArrayMesh, b: ArrayMesh) -> bool:
	if a.get_surface_count() != b.get_surface_count():
		return true
	for i in a.get_surface_count():
		if a.surface_get_arrays(i) != b.surface_get_arrays(i):
			return true
	return false


func geometry() -> void:
	var model = load("res://aircraft/Quad.gd").new()
	model.build(Parts.spec({}))
	var baseline := {"frame": model._frame.mesh, "battery": model._pack.mesh,
			"camera": model._camera.mesh, "rotor": model._rotors[0].mesh}
	var variants := 0
	for slot in NEW:
		for id in NEW[slot]:
			var spec := Parts.spec(Parts.change({}, slot, id))
			model.build(spec)
			for i in 4:
				var rotor = model._rotors[i]
				expect(rotor.position.is_equal_approx(spec.motor_positions[i]), "hub " + id)
				expect(rotor.mesh.get_surface_count() > 0 and rotor.mesh.get_aabb().size.is_finite(), "prop " + id)
			for component in [model._frame, model._camera, model._pack]:
				expect(component.mesh.get_surface_count() > 0 and component.mesh.get_aabb().has_volume(), "mesh " + id)
			match slot:
				"motor", "prop":
					expect(mesh_differs(model._rotors[0].mesh, baseline.rotor), "rotor geometry " + id)
				"battery":
					expect(mesh_differs(model._pack.mesh, baseline.battery), "pack geometry " + id)
				"camera":
					expect(mesh_differs(model._camera.mesh, baseline.camera), "optics geometry " + id)
				"goggles":
					# Offboard profiles can switch formats but never add mass.
					var partner := Parts.change({}, "camera", "hd_cam" if spec.hd else "sd_cam")
					expect(spec.grams == Parts.spec(partner).grams, "offboard " + id)
				_:
					expect(mesh_differs(model._frame.mesh, baseline.frame), "chassis geometry " + id)
			variants += 1
	model.build(Parts.spec({}))
	var original = [model._frame.mesh, model._pack.mesh, model._camera.mesh]
	model.build(Parts.spec({"vtx": "hd_dash"}))
	expect(model._frame.mesh != original[0] and model._camera.mesh == original[2], "same format link swap")
	model.build(Parts.spec({"antenna": "rise"}))
	expect(model._frame.mesh != original[0], "mast swap")
	var four := Parts.spec({})
	four.cells = 4
	model.build(four)
	expect(mesh_differs(model._pack.mesh, original[1]), "pack details follow cell count")
	model.build(Parts.spec({}))
	expect(model._pack.mesh == original[1], "stock pack restored")
	for pack in Parts.options("battery"):
		var spec := Parts.spec({"battery": pack.id})
		expect(spec.battery_connector == ("XT60" if pack.id == "rl5" else ""), "connector evidence " + pack.id)
		expect(spec.battery_chemistry == ("Li-Ion" if pack.id == "p6s4200" else "LiPo"), "chemistry " + pack.id)
	# Hold dimensions, color, cells and capacity fixed to isolate each mesh cache key.
	for field in ["battery_connector", "battery_chemistry"]:
		var changed := Parts.spec({})
		changed[field] = "XT60" if field == "battery_connector" else "Li-Ion"
		model.build(changed)
		expect(mesh_differs(model._pack.mesh, original[1]), "printed " + field)
		expect(model._frame.mesh == original[0], "markings reuse chassis " + field)
	for frame in ["micro140", "cruiser308"]:
		var changed := Parts.spec({})
		changed.selection.frame = frame
		model.build(changed)
		var series := "K3" if frame == "micro140" else "K7"
		expect(model._pack.mesh.resource_name.begins_with(series) and mesh_differs(model._pack.mesh, original[1]),
				"strap follows " + frame)
	model.build(Parts.spec({}))
	# The bounded assembly cache may have evicted the original object by now.
	expect(not mesh_differs(model._pack.mesh, original[1]), "stock markings restored after swaps")
	var fleet := preload("res://catalog/Fleet.gd")
	model.build(Parts.spec(fleet.parts("micro3")))
	var width := 0.0
	for cid in ["whoop65", "whoop75"]:
		var spec := Parts.spec(fleet.parts(cid))
		model.build(spec)
		var span := .065 if cid == "whoop65" else .075
		var bounds: AABB = model._frame.transform * model._frame.mesh.get_aabb()
		expect(is_equal_approx(model._rotors[0].position.distance_to(model._rotors[3].position), span), "rendered span " + cid)
		expect(absf(bounds.size.x - (span / sqrt(2.0) + .0856 * spec.world_scale)) < .0002, "duct width " + cid)
		expect(model._camera.scale.is_equal_approx(Vector3.ONE * spec.world_scale), "camera scale " + cid)
		expect(bounds.has_volume() and bounds.size.x > width, "ducted chassis " + cid)
		expect(model._pack.mesh.resource_name.begins_with("K" + cid.right(2)), "strap " + cid)
		width = bounds.size.x
	model.build(Parts.spec({}))
	expect(model._frame.scale == Vector3.ONE and model._rotors[0].scale == Vector3.ONE, "restore K5 size")
	model.free()
	print("COMPONENT_MESH ", variants, " selections")


func framing() -> void:
	var studio = load("res://Studio.gd").new()
	root.add_child(studio)
	var target := Vector3(0, .012, 0)
	var viewport := Vector2(studio.size)
	var minimum := INF
	for ids in [K5, RELAY]:
		var spec := Parts.spec(ids)
		studio.refresh(spec, 0)
		for bench in [false, true]:
			for j in (9 if bench else 1):
				studio.pitch = lerpf(-.65, .9, j / 8.0)
				var first := 0.0
				for i in 16:
					studio.yaw = TAU * i / 16.0
					studio.pose(0 if bench else i * .5, bench)
					var distance: float = studio.cam.position.distance_to(target)
					if i == 0:
						first = distance
					expect(absf(first - distance) < .000001, "steady framing through yaw")
					if not bench and ids == K5:
						expect(absf(distance - .438) < .000001, "original home position")
					for hub in spec.motor_positions:
						for phase in 16:
							var angle := TAU * phase / 16.0
							var rim: Vector3 = hub + Vector3(cos(angle),0,sin(angle)) * (spec.prop_inches*.0127)
							for y in [-.004, .004]:
								var screen: Vector2 = studio.cam.unproject_position(rim + Vector3.UP*y)
								var gap := screen.min(viewport-screen)
								minimum = minf(minimum, minf(gap.x, gap.y))
	expect(minimum > 11.9, "rotor clearance from viewport edges")
	print("COMPONENT_FRAMING minimum ", minimum, " px")
	studio.free()


func flights(core: Object) -> void:
	# Flight starts with a cold pack above a synthetic pad. No receiver or network.
	core.clear_site()
	core.surface(PackedVector3Array([Vector3(-50,0,-50), Vector3(-50,0,50), Vector3(50,0,50), Vector3(50,0,-50)]),
			PackedInt32Array([0,1,2,0,2,3]), 6)
	core.bake()
	var folder := ProjectSettings.globalize_path("user://flights")
	var samples := [DASH, ANALOG, RELAY, {"battery": "p4s1500", "motor": "xing2", "prop": "p5140"}]
	for ids in samples:
		var spec := Parts.spec(ids)
		core.configure(spec)
		var fc: Dictionary = core.controller("open", folder, int(spec.hd))
		if not expect(fc.active and fc.port == 0, "private flight controller"):
			core.controller("close", "", 0)
			return
		core.reset(Vector3(0,.072,0), 0.0)
		var start: Dictionary = core.telemetry()
		expect(absf(start.volts-4.2*spec.cells) < .00001, "fresh pack voltage")
		for i in 10:
			core.tick(.01, Vector4.ZERO, false, false)
		for i in 10:
			core.tick(.01, Vector4.ZERO, true, false)
		for i in 60:
			core.tick(.01, Vector4(0,0,0,.52), true, false)
		var launch: Dictionary = core.telemetry()
		expect(launch.armed and launch.p.y > .3 and launch.v.y > 0, "combined takeoff")
		expect(launch.volts > 0 and launch.volts < start.volts and launch.mah > 0, "loaded pack")
		for i in 20:
			core.tick(.01, Vector4(.5,0,0,.36), true, false)
		var roll: Dictionary = core.telemetry()
		expect(roll.armed and roll.rates.x > 90 and roll.rates.x < 250, "combined tracking")
		for i in 20:
			core.tick(.01, Vector4(0,0,0,.30), true, false)
		var end: Dictionary = core.telemetry()
		expect(end.armed and end.rates.length() < 80 and end.drops == 0 and end.p.is_finite(), "combined settling")
		for i in 10:
			core.tick(.01, Vector4.ZERO, false, false)
		core.controller("close", "", 0)
		print("COMPONENT_FLIGHT ", spec.selection.frame, " ", spec.cells, "S, ", launch.p.y, " m, ", roll.rates.x, " deg/s")


func _initialize() -> void:
	var actual := OS.get_user_data_dir().simplify_path()
	var expected := OS.get_environment("KILN_COMPONENT_ROOT").simplify_path()
	var temp := OS.get_environment("APPDATA").simplify_path().path_join("ComponentFixture")
	if DisplayServer.get_name() != "headless" or actual != expected or actual != temp \
			or not DirAccess.get_files_at("user://").is_empty() or not DirAccess.get_directories_at("user://").is_empty():
		printerr("EXPANSION_FAIL Use an isolated, empty ComponentFixture project.")
		quit(8)
		return
	run.call_deferred()


func run() -> void:
	records()
	transactions()
	var core: Object = ClassDB.instantiate("KilnCore") if ClassDB.class_exists("KilnCore") else null
	envelope(core)
	persistence(core)
	var has_model := ResourceLoader.exists("res://aircraft/Quad.gd")
	if has_model:
		geometry()
	var has_studio := ResourceLoader.exists("res://Studio.gd")
	if has_studio:
		framing()
	if core != null:
		flights(core)
	print("EXPANSION ", "PASS" if failures == 0 else "FAIL", " checks=", checks, " failed=", failures,
			" geometry=", has_model, " studio=", has_studio, " host=", core != null)
	quit(int(failures != 0))

