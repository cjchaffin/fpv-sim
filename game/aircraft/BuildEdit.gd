extends RefCounted

## The caller commits or discards a whole aircraft, including the side effects.
const Parts := preload("res://catalog/Catalog.gd")
const Kit := preload("res://catalog/Kit.gd")


static func preview(aircraft: Dictionary, slot: Variant, id: Variant) -> Dictionary:
	var candidate := aircraft.duplicate(true)
	var selection = aircraft.get("parts")
	var valid := typeof(selection) == TYPE_DICTIONARY
	var source: Dictionary = selection if valid else {}
	valid = valid and typeof(slot) in [TYPE_STRING, TYPE_STRING_NAME]
	valid = valid and typeof(id) in [TYPE_STRING, TYPE_STRING_NAME]
	var key := String(slot) if valid else ""
	var plan := Parts.preview(source, key,
			String(id) if valid else "", Kit.other_camera(aircraft) if key in Parts.VIDEO else "")
	var cleared: Array[String] = []
	plan.aircraft = candidate
	plan.cleared = cleared
	if not plan.valid or plan.changed.is_empty():
		return plan
	if key in Parts.VIDEO:
		Kit.apply(candidate, plan)
	candidate.parts = plan.after.duplicate()

	var inputs = candidate.get("match_data")
	if typeof(inputs) == TYPE_DICTIONARY:
		for changed in plan.changed:
			if changed not in Parts.OFFBOARD:
				if inputs.erase("grams"):
					cleared.append("grams")
				break
		if "battery" in plan.changed:
			for field in ["charge", "milliohm"]:
				if inputs.erase(field):
					cleared.append(field)
	return plan

