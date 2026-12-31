extends SceneTree
## 1.5a Multi-Class Open-Prop Fleet verification (catalog + class-matched Betaflight + 1 kHz flight).
## Run headlessly with an isolated scratch --user profile.

const Parts := preload("res://catalog/Catalog.gd")
const Fleet := preload("res://catalog/Fleet.gd")
const Profiles := preload("res://Profiles.gd")

var checks := 0
var failures := 0


func expect(ok: bool, msg: String) -> bool:
	checks += 1
	if not ok:
		failures += 1
		printerr("FLEET_FAIL ", msg)
	return ok


func verify_profiles_roundtrip() -> void:
	var stamp := Time.get_ticks_usec()
	var save_path := "user://fleet_test_%d.json" % stamp
	var p := Profiles.new(save_path)
	expect(p.active().id == "k5" and p.airframes.size() == 1, "cold profiles start with K5")
	for cid in Fleet.ORDER:
		if cid == "freestyle5": continue
		expect(p.begin_class(cid), "begin_class " + cid)
		expect(p.commit_copy(), "commit_class " + cid)
		expect(p.find_class(cid) >= 0, "find_class " + cid)
	expect(p.airframes.size() == Fleet.ORDER.size(), "all fleet classes stored")
	var p2 := Profiles.new(save_path)
	expect(p2.restore(), "restore fleet hangar")
	expect(p2.airframes.size() == Fleet.ORDER.size(), "restored all airframes")
	for cid in Fleet.ORDER:
		var idx := p2.find_class(cid)
		expect(idx >= 0, "restored find_class " + cid)
		if idx >= 0:
			var a: Dictionary = p2.airframes[idx]
			p2.index = idx
			expect(p2.store() and p2.restore() and p2.active().id == a.id, "persist preset selection " + cid)
			expect(Fleet.detect_class(Parts.spec(p2.active().parts)) == cid, "select restored " + cid)
			expect(not Fleet.short_label(cid).is_empty(), "preset menu label " + cid)


func verify_class_changes() -> void:
	for cid in Fleet.ORDER:
		var original := Fleet.parts(cid)
		for target in Fleet.ORDER:
			var prop: String = Fleet.parts(target).prop
			var changed := Parts.change(original, "prop", prop)
			expect(changed.prop == prop and Parts.spec(changed).compatible,
					cid + " to " + target + " prop fits")
	var micro := Fleet.parts("micro3")
	var long_range := Parts.change(micro, "prop", "tri7037")
	expect(long_range.frame == "cruiser308" and long_range.motor == "m1300" and
		long_range.battery == micro.battery and long_range.esc == micro.esc and Parts.spec(long_range).compatible,
		"micro to 7-inch retains compatible 4S components, unlike the 6S cruiser preset")
	var back := Parts.change(long_range, "prop", "tri3028")
	expect(back.frame == "micro140" and back.motor == "m3800" and
		back.battery == "p4s750" and Parts.spec(back).compatible, "7-inch to micro fits")
	var custom := Fleet.parts("freestyle5")
	custom.battery = "p1550"
	var retained := Parts.change(custom, "prop", "tri7037")
	expect(retained.battery == "p1550" and retained.esc == custom.esc and Parts.spec(retained).compatible,
		"7-inch suggestion preserves compatible 6S pack and ESC")


func verify_fleet_and_firmware() -> void:
	expect(ClassDB.class_exists("KilnCore"), "KilnCore extension loaded")
	if not ClassDB.class_exists("KilnCore"):
		return
	var core: Object = ClassDB.instantiate("KilnCore")
	core.clear_site()
	core.surface(
		PackedVector3Array([Vector3(-50, 0, -50), Vector3(-50, 0, 50), Vector3(50, 0, 50), Vector3(50, 0, -50)]),
		PackedInt32Array([0, 1, 2, 0, 2, 3]), 6)
	core.bake()

	var k5_ref := Parts.spec(Parts.defaults())
	expect(absf(k5_ref.grams - 670.0) < 0.001, "K5 Freestyle baseline mass 670.0 g unchanged")
	expect(Fleet.cli_script("freestyle5") == "", "K5 Freestyle keeps untouched Betaflight defaults")

	for cid in Fleet.ORDER:
		var info := Fleet.info(cid)
		var parts := Fleet.parts(cid)
		var spec := Parts.spec(parts)
		expect(spec.compatible, cid + " parts compatible")
		expect(Fleet.detect_class(spec) == cid, cid + " detect_class")
		if cid == "micro3":
			expect(spec.grams < 250.0, "micro3 strictly sub-250g: %.1f g" % spec.grams)
			expect(spec.cells == 4 and absf(spec.prop_inches - 3.0) < 0.01, "micro3 4S 3-inch")
		elif cid == "freestyle5":
			expect(parts == Parts.defaults() and absf(spec.grams - 670.0) < 0.001, "freestyle5 exact K5 reference")
		elif cid == "racer5":
			expect(spec.grams < 530.0 and spec.cells == 6 and spec.kv >= 2100.0, "racer5 ultralight 6S high-KV")
		elif cid == "cruiser7":
			expect(spec.grams > 950.0 and spec.cells == 6 and spec.capacity_mah >= 4000.0 and absf(spec.prop_inches - 7.0) < 0.01, "cruiser7 7-inch 6S Li-Ion")

		core.configure(spec)
		var dir := "user://fleet_%s_%d" % [cid, Time.get_ticks_usec()]
		var abs_dir := ProjectSettings.globalize_path(dir)
		DirAccess.make_dir_recursive_absolute(abs_dir)
		var fc: Dictionary = core.controller("open", abs_dir, int(spec.hd))
		expect(fc.ok and fc.active and fc.port == 0, cid + " virtual Betaflight open")
		if not fc.active:
			continue
		var script := Fleet.cli_script(cid)
		if not script.is_empty():
			var applied: Dictionary = core.controller("apply", script, 0)
			expect(applied.ok and applied.active, cid + " apply class Betaflight profile: " + str(applied.get("status", "")))
			fc = applied
			expect(fc.p == info.pid.p, cid + " PID P match: " + str(fc.p))
			expect(fc.i == info.pid.i, cid + " PID I match: " + str(fc.i))
			expect(fc.d == info.pid.d, cid + " PID D match: " + str(fc.d))
			expect(fc.f == info.pid.f, cid + " PID F match: " + str(fc.f))
			expect(fc.type == 3, cid + " ACTUAL rates type")
			expect(fc.rc_rate == Vector3i(info.center[0], info.center[1], info.center[2]), cid + " rc_rate match")
			expect(fc.srate == Vector3i(info.rates[0], info.rates[1], info.rates[2]), cid + " srate match")
			expect(fc.expo == Vector3i(info.expo[0], info.expo[1], info.expo[2]), cid + " expo match")

		# 1 kHz closed-loop virtual Betaflight flight verification
		core.reset(Vector3(0, 0.072, 0), 0.0)
		var hover_pct: float = core.telemetry().hover * 100.0
		for i in range(30):
			core.tick(0.01, Vector4.ZERO, false, false)
		for i in range(12):
			core.tick(0.01, Vector4.ZERO, true, false)
		expect(core.telemetry().armed, cid + " armed")
		for i in range(60):
			core.tick(0.01, Vector4(0, 0, 0, 0.45), true, false)
		var launch: Dictionary = core.telemetry()
		expect(launch.armed and launch.p.y > 0.35 and launch.v.y > 0.0, cid + " takeoff y=%.2f vy=%.2f" % [launch.p.y, launch.v.y])
		for i in range(20):
			core.tick(0.01, Vector4(0.5, 0, 0, 0.35), true, false)
		var roll: Dictionary = core.telemetry()
		expect(roll.armed and roll.rates.x > 60.0 and roll.rates.x < 400.0 and roll.drops == 0, cid + " roll rate=%.1f" % roll.rates.x)
		for i in range(25):
			core.tick(0.01, Vector4(0, 0, 0, 0.30), true, false)
		var settle: Dictionary = core.telemetry()
		expect(settle.armed and settle.rates.length() < 80.0 and settle.drops == 0, cid + " settle rates=%.1f" % settle.rates.length())
		core.reset(Vector3(0, 0.072, 0), 0.0)
		var after: Dictionary = core.telemetry()
		expect(after.v.length() < 1e-6 and after.tick == 0 and not after.armed, cid + " clean reset")

		print("FLEET_CLASS %s | mass=%.1fg | %dS %dmAh | %.1fin %dKV | hover=%.1f%% | I=(%.5f,%.5f,%.5f) | P=%s I=%s D=%s F=%s | rates=%s/%s/%s | launch_y=%.2fm roll=%.1fdps" % [
			cid, spec.grams, spec.cells, int(spec.capacity_mah), spec.prop_inches, int(spec.kv), hover_pct,
			spec.inertia.x, spec.inertia.y, spec.inertia.z,
			str(fc.p), str(fc.i), str(fc.d), str(fc.f),
			str(fc.rc_rate), str(fc.srate), str(fc.expo),
			launch.p.y, roll.rates.x
		])
		core.controller("close", "", 0)


func _initialize() -> void:
	verify_profiles_roundtrip()
	verify_class_changes()
	verify_fleet_and_firmware()
	print("FLEET_CHECK ", "PASS" if failures == 0 else "FAIL", " checks=", checks, " failed=", failures)
	quit(0 if failures == 0 else 1)
