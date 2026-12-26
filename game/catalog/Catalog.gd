extends RefCounted

## Pure workbench calculations. Persist selection IDs only, never the derived spec.

const Data := preload("res://catalog/PartsData.gd")
const VIDEO := ["camera", "vtx", "goggles"]
const OFFBOARD := ["radio", "goggles"]
const SCHEMA := 1
static var _table: Dictionary = Data.make()


static func slots() -> Array[String]:
	var result: Array[String] = []
	result.assign(Data.LABELS.keys())
	return result


static func label(slot: String) -> String:
	return Data.LABELS.get(slot, slot.capitalize())


static func options(slot: String) -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	for item in _table.get(slot, []):
		result.append(item.duplicate(true))
	return result


static func _lookup(slot: String, id: Variant) -> Dictionary:
	if typeof(id) not in [TYPE_STRING, TYPE_STRING_NAME]:
		return {}
	for item in _table.get(slot, []):
		if item.id == id:
			return item
	return {}


static func part(slot: String, id: Variant) -> Dictionary:
	return _lookup(slot, id).duplicate(true)


static func defaults() -> Dictionary:
	var result := {}
	for slot in Data.LABELS:
		result[slot] = _table[slot][0].id
	return result


static func normalize(selection: Dictionary) -> Dictionary:
	# Invalid or removed IDs fall back independently. No mutation of saved data.
	var result := defaults()
	for slot in result:
		var entry := _lookup(slot, selection.get(slot))
		if not entry.is_empty():
			result[slot] = entry.id
	return result


static func change(selection: Dictionary, slot: String, id: String) -> Dictionary:
	var result := normalize(selection)
	var entry := _lookup(slot, id)
	if entry.is_empty():
		return result
	result[slot] = id
	if slot in VIDEO:
		# Keep a compatible non-default lens if only the goggles changed.
		for linked in VIDEO:
			if _lookup(linked, result[linked]).hd == entry.hd:
				continue
			for candidate in _table[linked]:
				if candidate.hd == entry.hd:
					result[linked] = candidate.id
					break
	return result


static func _place(row: Dictionary, center: Vector3) -> Dictionary:
	return {
		"slot": row.slot, "id": row.id, "grams": row.grams, "position": center,
		"size": row.size_mm * 0.001,
	}


static func _moments(placements: Array[Dictionary], cg: Vector3) -> Vector3:
	# Local box inertia about each component's centre, then the parallel axis
	# theorem. Store the diagonal in body X, Y, Z order. Cross terms are omitted.
	var moment := Vector3.ZERO
	for item in placements:
		var d: Vector3 = item.position - cg
		var dims: Vector3 = item.size
		var spread := d * d + dims * dims / 12.0
		var m: float = item.grams * 0.001
		moment += m * Vector3(spread.y + spread.z, spread.x + spread.z, spread.x + spread.y)
	return moment


static func spec(selection: Dictionary) -> Dictionary:
	var ids := normalize(selection)
	var p := {}
	var warnings: Array[String] = []
	var placements: Array[Dictionary] = []
	var compatible := true
	for slot in ids:
		p[slot] = _lookup(slot, ids[slot])
		if selection.has(slot) and _lookup(slot, selection[slot]).is_empty():
			warnings.append("%s reset to default." % label(slot))
	for slot in VIDEO:
		if p[slot].hd != p.camera.hd:
			compatible = false
			warnings.append("Select a matching camera, VTX and goggle format.")
			break
	if p.prop.prop_inches > p.frame.max_prop:
		compatible = false
		warnings.append("Prop diameter exceeds the frame allowance.")
	for slot in ["motor", "esc", "fc"]:
		if p[slot].max_cells < p.battery.cells:
			compatible = false
			warnings.append("%s exceeds its simulated cell limit." % label(slot))
	if p.esc.esc_amps <= 35.0 and p.motor.kv >= 1850.0 and p.prop.pitch_inches >= 4.0:
		warnings.append("Current limit may slow punch-outs.")

	var arm: float = 0.5 * p.frame.wheelbase_m / sqrt(2.0)
	var centers: Array[Vector3] = [
		Vector3(arm,0,arm), Vector3(arm,0,-arm), Vector3(-arm,0,arm), Vector3(-arm,0,-arm),
	]
	var grams := 0.0
	var drag := Vector3.ZERO
	var watts := 0.0
	var first_moment := Vector3.ZERO
	for slot in ids:
		if slot in OFFBOARD or slot == "ballast":
			continue
		var row: Dictionary = p[slot]
		for index in range(row.quantity):
			var pos: Vector3 = row.position_mm * 0.001
			if row.quantity == 4:
				pos += centers[index]
			elif slot == "battery" and p.action_cam.grams > 0:
				pos.z += 0.010  # move aft to clear the nose camera and mount
			grams += row.grams
			first_moment += pos * row.grams
			drag += row.drag_area
			watts += row.watts
			if row.grams > 0.0:
				placements.append(_place(row, pos))
	var cg: Vector3 = first_moment / grams
	# Ideal diagnostic ballast leaves COM, inertia, drag and battery unchanged.
	if p.ballast.grams > 0.0:
		grams += p.ballast.grams
		placements.append(_place(p.ballast, cg))
	var inertia := _moments(placements, cg)
	if absf(cg.z) > 0.008:
		warnings.append("The CG is %.1f mm %s of centre." % [1000.0 * absf(cg.z), "ahead" if cg.z < 0 else "aft"])

	var r: float = p.prop.prop_inches * 0.0127
	# Component spin estimate is separate from the principal body moments.
	var spin: float = p.motor.bell_inertia + 0.25 * p.prop.grams * 0.001 * r * r
	var video_delay: float = p.camera.latency_ms + p.vtx.latency_ms + p.goggles.latency_ms
	return {
		"selection": ids, "schema": SCHEMA, "compatible": compatible, "warnings": warnings,
		"grams": grams, "mass_kg": grams * 0.001, "cg": cg, "inertia": inertia,
		"drag_area": drag, "wheelbase_m": p.frame.wheelbase_m, "motor_positions": centers,
		"placements": placements, "kv": p.motor.kv, "winding_ohm": p.motor.winding_ohm,
		"xing_5140_fit": ids.motor == "xing2" and ids.prop == "p5140",
		"rotor_inertia": spin, "prop_inches": p.prop.prop_inches,
		"pitch_inches": p.prop.pitch_inches, "blades": p.prop.blades,
		"cells": p.battery.cells, "capacity_mah": p.battery.capacity_mah,
		"resistance_ohm": p.battery.resistance_ohm, "esc_amps": p.esc.esc_amps,
		"avionics_watts": watts, "gps": p.gps.grams > 0, "action_cam": p.action_cam.grams > 0,
		"hd": p.camera.hd, "tilt": p.camera.tilt, "fov": p.camera.fov,
		"video_latency_ms": video_delay, "radio_latency_ms": p.radio.latency_ms,
		"camera_position": p.camera.position_mm * 0.001 - cg,
		"battery_size": p.battery.size_mm * 0.001, "battery_grams": p.battery.grams,
		"ballast_grams": p.ballast.grams,
	}
