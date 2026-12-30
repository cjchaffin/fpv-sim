extends SceneTree
## Run with python tests/catalog/class_review.py --work <scratch-directory>.
const Review = preload("res://PartReview.gd")
const Profiles = preload("res://Profiles.gd")
const Parts = preload("res://catalog/Catalog.gd")
const Fleet = preload("res://catalog/Fleet.gd")
const Edit = preload("res://aircraft/BuildEdit.gd")
const Match = preload("res://aircraft/Match.gd")
var checks := 0
var failures := 0


func check(ok: bool, reason: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("CLASS REVIEW: ", reason)


# Substitute only host services. Exercise Workbench key routing, the actual
# edit transaction and profile storage without loading any native extension.
class Host:
	var page = "bench"
	var slot = 0
	var saves = Profiles.new()
	var aircraft
	var fc = {"port": false}
	var targets = []
	var studio: Host:
		get: return self
	var deck: Host:
		get: return self
	var workshop: Host:
		get: return self

	func navigate(next): page = next
	func refresh(_spec, _accent): pass
	func queue_redraw(): pass
	func notify(_message): pass
	func can_copy(): return true

	func apply_part(key, id, copy):
		if not copy or not saves.begin_copy():
			return false
		saves.airframes[saves.index] = Edit.preview(saves.active(), key, id).aircraft
		aircraft = saves.active()
		return saves.commit_copy()


func key(review, code, ctrl = false):
	var event := InputEventKey.new()
	event.keycode = code
	event.pressed = true
	event.ctrl_pressed = ctrl
	review.key(event)


func matrix():
	for cid in ["micro3", "freestyle5", "racer5", "cruiser7"]:
		var craft := Fleet.airframe(cid)
		var snapshot := craft.duplicate(true)
		var spec := Match.spec(craft)
		check(spec.schema == 1 and Fleet.detect_class(spec) == cid, cid)
		var portable = JSON.parse_string(JSON.stringify({"schema": spec.schema, "parts": spec.selection}))
		check(portable.schema == 1 and Parts.normalize(portable.parts) == craft.parts, cid + " IDs")
		for slot in Parts.slots():
			var ids = Review.class_options(craft, slot).map(func(item): return item.id)
			check(craft.parts[slot] in ids, cid + " fitted " + slot)
			var expected = []
			for item in Parts.options(slot):
				var plan := Edit.preview(craft, slot, item.id)
				var after := Match.spec(plan.aircraft)
				if after.compatible and Fleet.detect_class(after) == cid:
					expected.append(item.id)
			check(ids == expected, cid + " stable order " + slot)
		check(craft == snapshot, cid + " unchanged")

	# A Match override can put this high-KV build in Racer until an
	# onboard edit clears the mass. Its original tune is still Freestyle.
	var custom := Fleet.airframe("freestyle5")
	custom.parts.motor = "m2150"
	custom.match_data = {"grams":550}
	check(Fleet.detect_class(Match.spec(custom)) == "racer5", "matched badge")
	check(Review.class_options(custom, "battery").size() == 1, "onboard mass cleared")
	check(Review.class_options(custom, "radio").size() == Parts.options("radio").size(), "offboard mass kept")


func class_profiles():
	for cid in ["micro3", "racer5", "cruiser7"]:
		var path = "user://" + cid + ".json"
		var profile := Profiles.new(path)
		profile.restore()
		var craft := Fleet.airframe(cid)
		craft.controller = "acro"
		profile.airframes[0] = craft
		check(profile.store(), cid + " save")
		var loaded := Profiles.new(path)
		check(loaded.restore() and loaded.active().class_id == cid and loaded.active().parts == craft.parts,
				cid + " restore")
		check(loaded.active().rates == craft.rates and loaded.active().expo == craft.expo, cid + " tune")


func round_trip():
	var host := Host.new()
	var legacy = {"id":"k5", "name":"Legacy", "controller":"acro", "rates":[91,82,73],
			"parts":{"motor":"m1850", "battery":"removed"}, "match_data":{"grams":650,"charge":80}}
	var file := FileAccess.open(Profiles.FILE, FileAccess.WRITE)
	file.store_string(JSON.stringify({"version":1, "airframes":[legacy], "options":{}}))
	file.close()
	check(host.saves.restore(), "load partial v1")
	host.aircraft = host.saves.active()
	var original = host.aircraft.duplicate(true)
	check(original.parts == Parts.defaults() and not original.has("class_id"), "legacy defaults")
	var review := Review.new()
	review.open(host, "prop", "tri3028")
	check(Fleet.detect_class(review.proposed) == "micro3", "linked class switch available")
	key(review, KEY_F)
	check(review.same_class and not review.allowed() and review.options[review.index].id == "tri43",
			"hidden proposal returns to fitted")
	review.press("pr/item/tri3028")
	check(not review.allowed(), "stale click ignored")
	key(review, KEY_PAGEDOWN)
	check(review.slot == "battery" and review.same_class, "keep filter across slots")
	review.select_slot("motor", "m2550")
	check(review.allowed() and review.plan.after.battery == "p4s1500", "linked same-class choice")
	key(review, KEY_D, true)
	var reload := Profiles.new()
	check(reload.restore() and reload.airframes.size() == 2 and reload.index == 1, "copy persisted")
	check(reload.airframes[0] == original and reload.active().rates == [91,82,73], "source and tune")
	check(reload.active().parts.motor == "m2550" and reload.active().parts.battery == "p4s1500"
			and reload.active().match_data.is_empty(), "linked changes only on copy")
	host.aircraft.parts.vtx = "sd_pico"
	review.open(host, "motor", "m1850")
	key(review, KEY_F)
	check(not review.same_class and not review.allowed() and not review.plan.warnings.is_empty(),
			"conflicting legacy build keeps repair choices visible")
	review.select_slot("vtx", "hd_link")
	check(review.allowed(), "explicit repair")


func _initialize():
	if DisplayServer.get_name() != "headless" or OS.get_user_data_dir().get_file() != "CatalogFixture" \
			or OS.get_user_data_dir().simplify_path() != OS.get_environment("KILN_CLASS_ROOT").simplify_path() \
			or not DirAccess.get_files_at("user://").is_empty() or DirAccess.dir_exists_absolute("user://aircraft"):
		printerr("Use an empty CatalogFixture project.")
		quit(2)
		return
	matrix()
	class_profiles()
	round_trip()
	print("CLASS REVIEW ", checks, " checks, ", failures, " failures")
	quit(1 if failures else 0)
