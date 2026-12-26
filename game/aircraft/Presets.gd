extends RefCounted
## Simulator starting points. Each selection becomes an ordinary import preview.

# Actual Rates CLI units: center and maximum in tens of degrees/s, expo in percent.
const PRESETS = {
	"cinematic": {"name":"Cinematic", "feel":"Gentle pans and tracking shots",
		"roll_pitch":Vector3i(8, 38, 38), "yaw":Vector3i(6, 28, 32)},
	"freestyle": {"name":"Freestyle", "feel":"Fast flips near full stick",
		"roll_pitch":Vector3i(14, 82, 30), "yaw":Vector3i(12, 58, 24)},
	"race": {"name":"Race", "feel":"Quick corrections near center",
		"roll_pitch":Vector3i(22, 68, 8), "yaw":Vector3i(17, 52, 8)},
}


static func title(id: String) -> String:
	return PRESETS[id].name if PRESETS.has(id) else ""


static func _profile(fc: Dictionary) -> int:
	if not is_same(fc.get("active"), true) or not is_same(fc.get("port"), 0):
		return -1
	var index = fc.get("rate_profile")
	return index if typeof(index) == TYPE_INT and index >= 0 and index < 4 else -1


static func script(id: String, fc: Dictionary) -> String:
	var index := _profile(fc)
	if index < 0 or not PRESETS.has(id):
		return ""
	var preset: Dictionary = PRESETS[id]
	var lines := PackedStringArray(["rateprofile %d" % index, "set rates_type = ACTUAL"])
	for axis in ["roll", "pitch", "yaw"]:
		var v: Vector3i = preset.yaw if axis == "yaw" else preset.roll_pitch
		lines.append("set %s_rc_rate = %d" % [axis, v.x])
		lines.append("set %s_srate = %d" % [axis, v.y])
		lines.append("set %s_expo = %d" % [axis, v.z])
	return "\n".join(lines)


static func draw(d, x, y, wide) -> void:
	var index := _profile(d.sim.fc)
	if index < 0:
		d.label("Close the App link and select an active Betaflight profile.", x, y+144, 22, d.WHITE, d.BODY, 0, wide)
		return
	d.marker(x, y+122, "ACTUAL RATES    /    PROFILE %02d" % (index+1))
	var limits = d.sim.fc.get("limit")
	var capped := false
	var left = x+(wide-168)*.45
	var span = (x+wide-168-left)*.5
	for j in 2:
		d.label(["ROLL + PITCH", "YAW"][j], left+span*(j+.5), y+122, 15, d.MUTED, d.MONO, 1)
	var ids := PRESETS.keys()
	for i in ids.size():
		var id: String = ids[i]
		var preset: Dictionary = PRESETS[id]
		var cy = y+175+i*84
		d.line(x, cy-39, x+wide, cy-39)
		d.label(title(id), x, cy-1, 27, d.WHITE, d.TITLE)
		d.label(preset.feel, x, cy+23, 18, d.MUTED, d.BODY, 0, left-x-12)
		for j in 2:
			var v: Vector3i = preset.roll_pitch if j == 0 else preset.yaw
			var mid = left+span*(j+.5)
			var limited: bool = limits is Vector3i and v.y*10 > (mini(limits.x, limits.y) if j == 0 else limits.z)
			capped = capped or limited
			var label := "%d°/s max" % (v.y*10) + (" *" if limited else "")
			d.label(label, mid, cy-1, 21, d.AMBER if limited else d.WHITE, d.BOLD, 1, span-10)
			d.label("%d center · %d%% expo" % [v.x*10, v.z], mid, cy+23, 17, d.MUTED, d.BODY, 1, span-10)
		d.button(x+wide-148, cy-24, 148, 48, "t/preset/"+id, "Preview")
	d.line(x, y+388, x+wide, y+388)
	if capped:
		var note := "* Saved limits cap these rates. Roll %d°/s, pitch %d°/s, yaw %d°/s." % [limits.x, limits.y, limits.z]
		d.label(note, x, y+423, 19, d.AMBER, d.BODY, 0, wide)
	else:
		d.label("Presets change rates only. File imports skip unsupported and hardware commands.", x, y+423, 19, d.MUTED, d.BODY, 0, wide)
	d.label("Review the changes, then choose Apply to copy to keep the original aircraft unchanged.", x, y+457, 20, d.WHITE, d.BODY, 0, wide)
