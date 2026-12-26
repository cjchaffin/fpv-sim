extends SceneTree

## Headless script for a tiny scratch project. No files or devices are used.
const Parts := preload("res://catalog/Catalog.gd")
const Kit := preload("res://catalog/Kit.gd")
const Edit := preload("res://aircraft/BuildEdit.gd")
const HD := {"camera":"hd_sprint", "vtx":"hd_dash", "goggles":"hd_fast"}
const SD := {"camera":"sd_nano", "vtx":"sd_pico", "goggles":"sd_box"}
const MATCH := {"grams":755, "milliohm":27, "charge":65}
var checks := 0
var failures := 0


func expect(value: bool, message: String) -> void:
	checks += 1
	if not value:
		failures += 1
		if failures <= 10:
			printerr("KIT FAIL ", message)


func sample(kit := {}) -> Dictionary:
	var parts := Parts.defaults()
	parts.merge(kit, true)
	return {"parts":parts, "id":"pilot_1", "tilt":41, "fov":121, "optics":{}, "last_hd":"hd_cam",
			"match_data":MATCH.duplicate(), "accent":3, "rates":[70,60,50], "motor_limit":87,
			"mode_ranges":{"angle":1}, "controller":"firmware"}


func saved(row: Dictionary) -> Dictionary:
	# Simulate the call site after JSON parsing and normalizing the current parts.
	var entry: Dictionary = JSON.parse_string(JSON.stringify(row))
	var copy := entry.duplicate(true)
	copy.parts = Parts.normalize(entry.parts)
	copy.erase("video_kits")
	Kit.restore(copy, entry)
	return copy


func stock() -> void:
	var a := sample()
	var base := a.duplicate(true)
	Kit.restore(a, base)
	expect(a == base and not a.has("video_kits"), "unchanged stock")
	expect(Kit.other_camera(a) == "sd_cam", "first analog lens")
	var sd := Edit.preview(a, "camera", Kit.other_camera(a))
	expect(sd.after.camera == "sd_cam" and sd.after.vtx == "sd_link" and sd.after.goggles == "sd_visor", "first analog kit")
	expect(sd.aircraft.tilt == 20 and sd.aircraft.fov == 112, "first analog optics")
	expect(sd.aircraft.optics.hd_cam == [41,121], "remember outgoing optics")
	expect(a == base, "preview is reversible")
	var old := saved({"parts":sd.after, "last_hd":"hd_mini", "optics":{"hd_mini":[50,131]}})
	expect(Kit.other_camera(old) == "hd_mini", "legacy preference")
	for slot in ["goggles", "vtx"]:
		var hd := Edit.preview(old, slot, HD[slot])
		expect(hd.after.camera == "hd_mini" and hd.aircraft.tilt == 50 and hd.aircraft.fov == 131, "legacy via " + slot)
	expect(Edit.preview(old, "camera", "hd_sprint").after.camera == "hd_sprint", "explicit camera wins")
	var bare := Edit.preview({"parts":{}}, "camera", "hd_mini")
	expect(bare.aircraft.optics.hd_cam == [25,118] and bare.aircraft.tilt == 30, "sparse optics")
	expect(not bare.aircraft.has("match_data") and not bare.aircraft.has("video_kits"), "no empty metadata")


func switches() -> void:
	var hd := sample(HD)
	var sd: Dictionary = Edit.preview(hd, "camera", "sd_nano").aircraft
	sd = Edit.preview(sd, "goggles", "sd_box").aircraft
	sd = Edit.preview(sd, "vtx", "sd_pico").aircraft
	sd.tilt = 17
	sd.fov = 94
	sd = saved(sd)
	expect(sd.video_kits == {"hd":HD} and sd.last_hd == "hd_sprint", "remember HD")
	hd = saved(Edit.preview(sd, "camera", Kit.other_camera(sd)).aircraft)
	expect(hd.video_kits == {"sd":SD} and hd.parts == sample(HD).parts, "Settings restores HD")
	expect(hd.tilt == 41 and hd.fov == 121, "HD optics")
	var back: Dictionary = Edit.preview(hd, "camera", Kit.other_camera(hd)).aircraft
	expect(back.parts == sd.parts and back.tilt == 17 and back.fov == 94, "Settings restores analog")
	for source in [sd, hd]:
		var original: Dictionary = source.duplicate(true)
		var active := Parts.part("camera", source.parts.camera)
		for slot in Parts.VIDEO:
			for item in Parts.options(slot):
				var plan := Edit.preview(source, slot, item.id)
				var expected: Dictionary = source.parts.duplicate()
				var crossing: bool = item.hd != active.hd
				if crossing:
					expected.merge(HD if item.hd else SD, true)
				expected[slot] = item.id
				var result: Dictionary = plan.aircraft
				expect(plan.valid and plan.compatible and plan.before == source.parts, "original " + item.id)
				expect(plan.after == expected and result.parts == expected, "target " + item.id)
				expect(plan.warnings == Parts.spec(expected).warnings, "actual warnings")
				expect(plan.linked.size() == (2 if crossing else 0) and slot not in plan.linked, "linked " + item.id)
				for key in source.parts:
					expect(plan.changed.has(key) == (source.parts[key] != expected[key]), "diff " + key)
				expect(source == original, "source remains unchanged")
				expect(result.id == original.id and result.mode_ranges == original.mode_ranges and result.motor_limit == 87, "other data")
				result.mode_ranges.angle = 0
				result.rates[0] = 1
				result.optics.clear()
				result.video_kits.clear()
				result.parts.clear()
				expect(source == original and plan.after == expected, "candidate deep copy")
	var others: Dictionary = hd.duplicate(true)
	others.video_kits.sd.camera = "sd_cam"
	others.optics.sd_nano[0] = 6
	expect(Kit.other_camera(hd) == "sd_nano" and hd.optics.sd_nano[0] == 17, "aircraft copy independence")


func invalid() -> void:
	var a := sample()
	for broken in [null, [], 1, false]:
		Kit.restore(a, broken)
		expect(a == sample(), "bad memory source")
		var missing := Edit.preview({"parts":broken}, "camera", "sd_nano")
		expect(not missing.valid and missing.aircraft.parts == broken, "invalid parts source")
	for malformed in [null, false, 12, [], {}, {"sd":"sd_cam"}, {"sd":{"camera":"sd_nano"}}, {"sd":HD}]:
		Kit.restore(a, {"video_kits":malformed, "last_hd":[]})
		expect(not a.has("video_kits") and a.last_hd == "hd_cam", "invalid row")
	for slot in Parts.VIDEO:
		for bad in [null, 123, true, [], {}, "", "bad", HD[slot], "rise"]:
			var row := SD.duplicate()
			row[slot] = bad
			Kit.restore(a, {"video_kits":{"sd":row}, "last_hd":bad})
			expect(not a.has("video_kits") and Kit.other_camera(a) == "sd_cam", "ignored " + slot)
	var raw := {"video_kits":{"sd":SD.duplicate(), "hd":HD}, "last_hd":"sd_cam"}
	Kit.restore(a, raw)
	raw.video_kits.sd.vtx = "sd_link"
	expect(a.video_kits == {"sd":SD} and a.parts == Parts.defaults(), "detached inactive kit")
	var old := sample(SD)
	for bad in [null, 3, "hd_fast", "sd_nano", [], {}, "removed"]:
		Kit.restore(old, {"last_hd":bad})
		expect(Kit.other_camera(old) == "hd_cam", "legacy fallback")
	var incomplete := HD.duplicate()
	incomplete.erase("vtx")
	Kit.restore(old, {"video_kits":{"hd":incomplete}, "last_hd":"hd_sprint"})
	expect(not old.has("video_kits") and Kit.other_camera(old) == "hd_sprint", "reject partial row")
	Kit.restore(old, {"video_kits":{"hd":HD}, "last_hd":"hd_mini"})
	expect(Kit.other_camera(old) == "hd_sprint" and old.last_hd == "hd_sprint", "coherent memory priority")
	for edit in [["bad","sd_nano"], ["vtx","sd_nano"], ["camera",null], [{},20], ["camera",false]]:
		var invalid_plan := Edit.preview(a, edit[0], edit[1])
		expect(not invalid_plan.valid and invalid_plan.cleared.is_empty() and invalid_plan.aircraft == a, "invalid edit")
	for junk in [[-1,100],[25,151],[NAN,100],[20.5,101],[25,null],[46],{},false]:
		a.optics.sd_nano = junk
		var sd := Edit.preview(a, "camera", "sd_nano")
		expect(sd.aircraft.tilt == 27 and sd.aircraft.fov == 120, "lens default")


func lens_cycle() -> void:
	# Store distinct settings on every camera, including same-format lens
	# changes. Re-parse each hop as JSON so numeric types match actual saves.
	var a := sample()
	var choices := {"hd_cam":[1,75], "hd_mini":[60,150], "hd_sprint":[41,126],
			"sd_nano":[0,118], "sd_cam":[21,117]}
	for id in choices:
		a = Edit.preview(a, "camera", id).aircraft
		a.tilt = choices[id][0]
		a.fov = choices[id][1]
		a = saved(a)
	for id in ["hd_cam", "hd_mini", "sd_nano", "hd_sprint", "sd_cam"]:
		a = saved(Edit.preview(a, "camera", id).aircraft)
		expect(a.tilt == choices[id][0] and a.fov == choices[id][1], "saved optics " + id)
		expect(a.video_kits.size() == 1 and a.parts.camera == id, "exactly one inactive kit")
	var previous := a.duplicate(true)
	var independent := Edit.preview(a, "antenna", "rise")
	expect(independent.aircraft.video_kits == previous.video_kits and independent.aircraft.optics == previous.optics,
			"independent edits preserve memory")
	expect(a == previous, "independent preview remains detached")


func matrix() -> void:
	# Cross every complete HD and analog kit in both directions. On each
	# pair, try all video requests including no-ops and same-format edits.
	var kits := []
	for camera in Parts.options("camera"):
		for link in Parts.options("vtx"):
			for display in Parts.options("goggles"):
				if link.hd == camera.hd and display.hd == camera.hd:
					kits.append({"camera":camera.id, "vtx":link.id, "goggles":display.id})
	var requests := 0
	for active in kits:
		var hd: bool = Parts.part("camera", active.camera).hd
		for other in kits:
			if hd == Parts.part("camera", other.camera).hd:
				continue
			var a := sample(active)
			a.video_kits = {"sd" if hd else "hd":other.duplicate()}
			a.optics[other.camera] = [19,129]
			a = saved(a)
			expect(Kit.other_camera(a) == other.camera, "Settings target")
			var original := a.duplicate(true)
			for slot in Parts.VIDEO:
				for item in Parts.options(slot):
					requests += 1
					var crossing: bool = item.hd != hd
					var expected: Dictionary = a.parts.duplicate()
					if crossing:
						expected.merge(other, true)
					expected[slot] = item.id
					var plan := Edit.preview(a, slot, item.id)
					var result: Dictionary = plan.aircraft
					var next = active if crossing else other
					expect(plan.valid and plan.compatible and result.parts == expected, "matrix " + item.id)
					expect(result.video_kits == {"sd" if item.hd else "hd":next}, "matrix inactive kit")
					expect(Kit.other_camera(result) == next.camera, "matrix return")
					if expected.camera == other.camera:
						expect(result.tilt == 19 and result.fov == 129, "matrix remembered optics")
					elif expected.camera == active.camera:
						expect(result.tilt == 41 and result.fov == 121, "matrix live optics")
					else:
						var camera := Parts.part("camera", expected.camera)
						expect(result.tilt == camera.tilt and result.fov == camera.fov, "matrix fresh optics")
			expect(a == original, "matrix original")
	expect(kits.size() == 20 and requests == 2496, "complete video matrix")


func parts() -> void:
	var a := sample()
	for slot in Parts.slots():
		for item in Parts.options(slot):
			var plan := Edit.preview(a, slot, item.id)
			var baseline := Parts.preview(a.parts, slot, item.id)
			for key in baseline:
				expect(plan[key] == baseline[key], "catalog " + item.id + " " + key)
			var mass := false
			for changed in plan.changed:
				mass = mass or changed not in Parts.OFFBOARD
			var expected: Dictionary = MATCH.duplicate()
			if mass:
				expected.erase("grams")
			if "battery" in plan.changed:
				expected.erase("charge")
				expected.erase("milliohm")
			expect(plan.aircraft.match_data == expected and plan.cleared.size() == MATCH.size() - expected.size(), "Match " + item.id)
			for field in plan.cleared:
				expect(field in MATCH and field not in expected, "cleared " + field)
			if slot not in Parts.VIDEO or plan.changed.is_empty():
				expect(not plan.aircraft.has("video_kits") and plan.aircraft.optics.is_empty(), "sparse " + item.id)
			if plan.changed.is_empty():
				expect(plan.aircraft == a, "no-op")
	var partial := sample()
	partial.match_data = {"charge":65}
	expect(Edit.preview(partial, "esc", "mini45").cleared == ["charge"], "linked battery")
	expect(Edit.preview(a, "goggles", "hd_fast").cleared.is_empty(), "goggles only")
	expect(Edit.preview(a, "goggles", "sd_box").cleared == ["grams"], "goggles linked to onboard")
	expect(a == sample(), "Match immutable")
	var dash := Edit.preview(a, "frame", "dash212")
	expect(dash.after.prop == "tri5038" and dash.after.esc == "mini52" and dash.after.fc == "f7_mini", "frame followers")
	expect(dash.cleared == ["grams"], "frame keeps battery inputs")
	var low := Edit.preview(a, "motor", "m2550")
	expect(low.linked == ["battery"] and low.cleared == ["grams", "charge", "milliohm"], "linked powertrain reset")
	low.aircraft.parts.esc = "mini45"
	low.aircraft.match_data = MATCH.duplicate()
	var high := Edit.preview(low.aircraft, "battery", "p1800")
	expect(high.after.motor == "m1850" and high.after.esc == "mini52" and high.aircraft.match_data.is_empty(), "direct pack edit")
	var mixed := sample()
	mixed.parts.vtx = "sd_pico"
	var unrelated := Edit.preview(mixed, "antenna", "rise")
	expect(not unrelated.compatible and unrelated.after.vtx == "sd_pico", "independent changes preserve a conflict")
	var fixed := Edit.preview(mixed, "goggles", "sd_box")
	expect(fixed.compatible and fixed.after.vtx == "sd_pico" and not fixed.aircraft.has("video_kits"), "ignore mixed outgoing kit")


func _initialize() -> void:
	if DisplayServer.get_name() != "headless":
		quit(2)
		return
	stock()
	switches()
	invalid()
	lens_cycle()
	matrix()
	parts()
	print("KIT ", "PASS" if failures == 0 else "FAIL", " ", checks, " checks, ", failures, " failures")
	quit(0 if failures == 0 else 1)

