extends RefCounted

## Active video parts are authoritative. Persist only the other format.
const Parts := preload("res://catalog/Catalog.gd")


static func _format(hd: bool) -> String:
	return "hd" if hd else "sd"


static func _fits(slot: String, id: Variant, hd: bool) -> bool:
	if typeof(id) != TYPE_STRING:
		return false
	var part := Parts.part(slot, id)
	return not part.is_empty() and part.hd == hd


static func _row(values: Variant, hd: bool) -> Dictionary:
	if typeof(values) != TYPE_DICTIONARY:
		return {}
	var result := {}
	for slot in Parts.VIDEO:
		if not _fits(slot, values.get(slot), hd):
			return {}
		result[slot] = values[slot]
	return result


static func _saved(entry: Dictionary, hd: bool) -> Dictionary:
	var kits = entry.get("video_kits")
	if typeof(kits) != TYPE_DICTIONARY:
		return {}
	var row = kits.get(_format(hd))
	if typeof(row) != TYPE_DICTIONARY or row.size() != Parts.VIDEO.size():
		return {}
	return _row(row, hd)


static func _active_hd(aircraft: Dictionary) -> bool:
	var selection = aircraft.get("parts")
	var camera = selection.get("camera") if typeof(selection) == TYPE_DICTIONARY else null
	return Parts.part("camera", camera).get("hd", true)


static func _last_hd(entry: Dictionary) -> String:
	var id = entry.get("last_hd")
	return id if _fits("camera", id, true) else Parts.defaults().camera


static func restore(aircraft: Dictionary, entry: Variant) -> void:
	# Invoked after normalizing the live parts. A bad row cannot replace them.
	var source: Dictionary = entry if typeof(entry) == TYPE_DICTIONARY else {}
	var opposite := not _active_hd(aircraft)
	var remembered := _saved(source, opposite)
	aircraft.last_hd = remembered.camera if opposite and not remembered.is_empty() else _last_hd(source)
	aircraft.erase("video_kits")
	if not remembered.is_empty():
		aircraft.video_kits = {_format(opposite): remembered}


static func other_camera(aircraft: Dictionary) -> String:
	var opposite := not _active_hd(aircraft)
	var remembered := _saved(aircraft, opposite)
	if not remembered.is_empty():
		return remembered.camera
	if opposite:
		return _last_hd(aircraft)
	for camera in Parts.options("camera"):
		if not camera.hd:
			return camera.id
	return ""


static func lens_pair(value: Variant) -> Array:
	# Preserve whole JSON numbers. Discard an invalid pair as a unit.
	if typeof(value) == TYPE_ARRAY and value.size() == 2:
		var usable := true
		for n in value:
			if typeof(n) not in [TYPE_FLOAT, TYPE_INT] or not is_finite(n) or n != floor(n):
				usable = false
				break
		if usable and value[0] >= 0 and value[0] <= 60 and value[1] >= 75 and value[1] <= 150:
			return [int(value[0]), int(value[1])]
	return []


static func _optics(value: Variant, camera: Dictionary) -> Array:
	var pair := lens_pair(value)
	return [int(camera.tilt), int(camera.fov)] if pair.is_empty() else pair


static func apply(aircraft: Dictionary, plan: Dictionary) -> void:
	# Only called on a detached candidate. The catalog identifies which
	# parts must follow the request. Never overwrite the explicitly chosen ID.
	var before: Dictionary = plan.before
	var after: Dictionary = plan.after
	var old := Parts.part("camera", before.camera)
	var target := Parts.part("camera", after.camera)
	if old.hd != target.hd:
		var remembered := _saved(aircraft, target.hd)
		if not remembered.is_empty():
			for slot in plan.linked:
				if slot in Parts.VIDEO:
					after[slot] = remembered[slot]
			target = Parts.part("camera", after.camera)
			# A different lens or transmitter can change balance warnings.
			var assembly := Parts.spec(after)
			plan.compatible = assembly.compatible
			plan.warnings = assembly.warnings
		var outgoing := _row(before, old.hd)
		aircraft.erase("video_kits")
		if not outgoing.is_empty():
			aircraft.video_kits = {_format(old.hd): outgoing}
	if old.id == target.id:
		return
	if old.hd:
		aircraft.last_hd = old.id
	var optics = aircraft.get("optics")
	if typeof(optics) != TYPE_DICTIONARY:
		optics = {}
	var current = optics.get(old.id)
	if aircraft.has("tilt") and aircraft.has("fov"):
		current = [aircraft.tilt, aircraft.fov]
	optics[old.id] = _optics(current, old)
	aircraft.optics = optics
	var restored := _optics(optics.get(target.id), target)
	aircraft.tilt = restored[0]
	aircraft.fov = restored[1]

