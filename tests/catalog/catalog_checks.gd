extends SceneTree
## Run with --headless --script res://tests/catalog/catalog_checks.gd in an
## isolated staging copy. Add -- --integrated to require the Win64 extension.

const Parts := preload("res://catalog/Catalog.gd")
var failures := 0
var checks := 0


func check(ok: bool, reason: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("CATALOG FAILURE ", reason)


func verify_components(ids: Dictionary) -> void:
	var spec := Parts.spec(ids)
	var weight := 0.0
	var moment := Vector3.ZERO
	for placed in spec.placements:
		weight += placed.grams
		moment += placed.position * placed.grams
	check(spec.compatible, "automatic matching")
	check(absf(weight - spec.grams) < 0.00001, "parts mass")
	check(absf(spec.mass_kg * 1000 - weight) < 0.00001, "mass conversion")
	check((moment / weight - spec.cg).length() < 1e-6, "centre of mass")
	check(spec.motor_positions.size() == 4, "motor count")
	check(absf(spec.motor_positions[0].distance_to(spec.motor_positions[3]) - spec.wheelbase_m) < 1e-6, "motor square")
	check(spec.rotor_inertia > 1e-7 and spec.rotor_inertia < 6e-5, "rotor moment in range")
	check(spec.mass_kg > 0.10 and spec.mass_kg < 2.5, "host mass bounds")
	check(spec.xing_5140_fit == (ids.motor == "xing2" and ids.prop == "p5140"), "bench fit gated by exact pairing")
	for axis in range(3):
		check(spec.inertia[axis] > 0.00005 and spec.inertia[axis] < 0.05, "inertia bounds")
		check(spec.drag_area[axis] > 0.001 and spec.drag_area[axis] < 0.2, "effective area bounds")
		check(spec.inertia[axis] <= spec.inertia[(axis+1)%3]+spec.inertia[(axis+2)%3], "inertia triangle inequality")


func static_checks() -> void:
	var defaults := Parts.defaults()
	var empty := Parts.spec({})
	check(Parts.slots().size() == 16, "slot count including test ballast")
	check(defaults == empty.selection, "missing profile normalizes")
	check(empty.grams == 670.0 and empty.avionics_watts == 8.0, "reference weight and avionics")
	check(empty.hd and empty.fov == 118.0 and empty.tilt == 25.0, "reference camera")
	check(Parts.options("undefined").is_empty(), "unknown category")
	check(Parts.part("motor", "undefined").is_empty(), "unknown part")
	check(Parts.normalize({"battery": {}, "future": "extra", "camera": 9}) == defaults, "malformed IDs")
	check(Parts.spec({"battery": "missing"}).warnings.size() == 1, "bad ID warning")
	var copy := Parts.options("motor")
	copy[0].grams = 800
	copy[0].specified.append("arbitrary")
	check(Parts.spec(defaults).grams == 670.0 and Parts.options("motor")[0].specified.is_empty(), "external mutation")
	var count := 0
	var variants := 0
	var manufacturers := 0
	for slot in Parts.slots():
		var seen := {}
		for option in Parts.options(slot):
			count += 1
			check(not seen.has(option.id) and not option.id.is_empty(), "unique ID")
			seen[option.id] = true
			check(option.quantity == (4 if slot in ["motor", "prop"] else 1), "unit count")
			check(not option.label.is_empty() and not option.details.is_empty(), "description")
			check(not option.source.is_empty() and option.grams >= 0, "provenance and mass")
			if not option.specified.is_empty():
				manufacturers += 1
				check(option.source_url.begins_with("https://"), "source URL")
				for key in option.specified:
					check(option.has(key), "manufacturer field exists")
			var ids := Parts.change(defaults, slot, option.id)
			check(ids[slot] == option.id, "change applied")
			check(Parts.normalize(JSON.parse_string(JSON.stringify(ids))) == ids, "selection JSON round trip")
			verify_components(ids)
			for other in Parts.slots():
				if other <= slot:
					continue
				for second in Parts.options(other):
					var pair := Parts.change(ids, other, second.id)
					check(ids[slot] == option.id, "source untouched")
					verify_components(pair)
					variants += 1
	check(defaults == Parts.defaults(), "default isolation")
	var larger := Parts.spec(Parts.change(defaults, "battery", "p1550"))
	check(larger.grams == 710 and larger.capacity_mah == 1550 and larger.resistance_ohm < empty.resistance_ohm, "pack swap")
	var ballast := Parts.spec(Parts.change(defaults, "ballast", "b50"))
	check(ballast.grams == 720 and ballast.cg == empty.cg and ballast.inertia == empty.inertia and ballast.drag_area == empty.drag_area, "point ballast")
	var camera := Parts.spec(Parts.change(defaults, "action_cam", "full"))
	check(camera.cg.y > empty.cg.y and camera.cg.z < empty.cg.z and camera.inertia.x > empty.inertia.x, "camera placement")
	var analog := Parts.change(defaults, "goggles", "sd_visor")
	check(analog.camera == "sd_cam" and analog.vtx == "sd_link", "analog matching")
	check(not Parts.spec(analog).hd and Parts.spec(analog).video_latency_ms == 8.0, "analog delay")
	analog.camera = "hd_cam"
	check(not Parts.spec(analog).compatible, "mixed formats rejected")
	var hd := Parts.change(defaults, "camera", "hd_mini")
	check(Parts.change(hd, "goggles", "hd_visor").camera == "hd_mini", "preserve compatible lens")
	print("Catalog ", count, " options, ", manufacturers, " with some specified fields, ", variants, " paired edits")


func integrated() -> void:
	if not ClassDB.class_exists("KilnCore"):
		check(false, "Win64 extension missing")
		return
	var core: Object = ClassDB.instantiate("KilnCore")
	var base := Parts.defaults()
	var matched := Parts.change(Parts.change(base, "motor", "xing2"), "prop", "p5140")
	var spec := Parts.spec(matched)
	core.configure(spec)
	core.reset(Vector3.UP, 0.0)
	var fit_hover: float = core.telemetry().hover
	spec.xing_5140_fit = false
	core.configure(spec)
	core.reset(Vector3.UP, 0.0)
	check(absf(fit_hover - core.telemetry().hover) > 0.001, "host applies bench switch")
	core.clear_site()
	core.surface(PackedVector3Array([Vector3(-50,0,-50), Vector3(-50,0,50), Vector3(50,0,50), Vector3(50,0,-50)]),
		PackedInt32Array([0,1,2,0,2,3]), 6)
	core.bake()
	var profile := "user://catalog_%d" % Time.get_ticks_usec()
	var fc: Dictionary = core.controller("open", ProjectSettings.globalize_path(profile), 1)
	check(fc.active and fc.port == 0, "isolated firmware")
	if not fc.active:
		return
	var suites: Array[Dictionary] = [base, matched]
	for slot in Parts.slots():
		for opt in Parts.options(slot):
			if opt.id != base[slot]:
				suites.append(Parts.change(base, slot, opt.id))
	var light := Parts.change(base, "frame", "light215")
	light = Parts.change(Parts.change(light, "battery", "rl3"), "accessory", "none")
	light = Parts.change(Parts.change(light, "camera", "sd_cam"), "motor", "m1950")
	suites.append(Parts.change(light, "prop", "bi40"))
	var heavy := Parts.change(base, "frame", "brace235")
	heavy = Parts.change(Parts.change(heavy, "battery", "p1550"), "action_cam", "full")
	heavy = Parts.change(Parts.change(heavy, "motor", "m1750"), "ballast", "b100")
	suites.append(Parts.change(heavy, "accessory", "armor"))
	var min_height := 100.0
	var min_roll := 1000.0
	var max_roll := 0.0
	for ids in suites:
		var candidate := Parts.spec(ids)
		core.configure(candidate)
		core.reset(Vector3(0,0.072,0),0.0)
		for i in range(10):
			core.tick(.01, Vector4.ZERO, false, false)
		for i in range(10):
			core.tick(.01, Vector4.ZERO, true, false)
		for i in range(60):
			core.tick(.01, Vector4(0,0,0,0.43), true, false)
		var launch: Dictionary = core.telemetry()
		check(launch.armed and launch.p.y > 0.3 and launch.v.y > 0.0, "takeoff " + str(ids))
		min_height = minf(min_height,launch.p.y)
		for i in range(20):
			core.tick(.01, Vector4(0.5,0,0,0.34), true, false)
		var roll: Dictionary = core.telemetry()
		min_roll = minf(min_roll,roll.rates.x)
		max_roll = maxf(max_roll,roll.rates.x)
		check(roll.armed and roll.rates.x > 90 and roll.rates.x < 250, "tracked roll " + str(ids))
		for i in range(20):
			core.tick(.01, Vector4(0,0,0,0.30), true, false)
		var end: Dictionary = core.telemetry()
		check(end.armed and end.rates.length() < 80.0 and end.drops==0, "settled " + str(ids))
		for i in range(10):
			core.tick(.01, Vector4.ZERO, false, false)
	core.controller("close", "", 0)
	print("Firmware catalog ",suites.size()," flights. Min launch height ",min_height," m, roll range ",min_roll," to ",max_roll," deg/s")


func _initialize() -> void:
	static_checks()
	if OS.get_cmdline_user_args().has("--integrated"):
		integrated()
	print("CATALOG ", "PASS" if failures == 0 else "FAIL", " checks=", checks, " failed=", failures)
	quit(0 if failures == 0 else 1)
