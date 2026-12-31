extends RefCounted

## Fleet presets and virtual controller profiles. Append new classes to preserve snapshot IDs.
## Leaves the 5-inch K5 Freestyle baseline (freestyle5) completely unchanged.

const Parts := preload("res://catalog/Catalog.gd")
const Modes := preload("res://aircraft/ModesView.gd")

const ORDER: Array[String] = ["micro3", "freestyle5", "racer5", "cruiser7", "whoop65", "whoop75"]

const CLASSES := {
	"micro3": {
		"id": "micro3",
		"stock_id": "k3_micro",
		"name": "K3 Micro",
		"short_label": "3″ Micro",
		"badge": "3″ SUB-250G MICRO",
		"tagline": "Sub-250 g 4S freestyle micro with low rotational inertia for tight gaps.",
		"parts": {
			"frame": "micro140",
			"fc": "f7_mini",
			"esc": "mini45",
			"motor": "m3800",
			"prop": "tri3028",
			"battery": "p4s750",
			"receiver": "rx24",
			"camera": "hd_mini",
			"vtx": "hd_dash",
			"antenna": "stub",
			"gps": "none",
			"action_cam": "none",
			"accessory": "none",
			"radio": "usb",
			"goggles": "hd_fast",
			"ballast": "none",
		},
		"tilt": 25,
		"fov": 110,
		"accent": 2,
		"center": [16, 16, 14],
		"rates": [76, 76, 60],
		"expo": [22, 22, 18],
		"pid": {
			"p": Vector3i(38, 40, 38),
			"i": Vector3i(72, 76, 72),
			"d": Vector3i(24, 26, 0),
			"f": Vector3i(105, 110, 100),
		},
		"vbat_warn": 0,
		"vbat_min": 0,
	},
	"freestyle5": {
		"id": "freestyle5",
		"stock_id": "k5",
		"name": "K5 Freestyle",
		"short_label": "5″ Freestyle",
		"badge": "FIVE-INCH FREESTYLE",
		"tagline": "Reference 6S 5-inch freestyle baseline (unchanged 1.0.0 tune).",
		"parts": {},
		"tilt": 25,
		"fov": 118,
		"accent": 0,
		"center": [14, 14, 12],
		"rates": [70, 70, 56],
		"expo": [25, 25, 20],
		"pid": {},
		"vbat_warn": 0,
		"vbat_min": 0,
	},
	"racer5": {
		"id": "racer5",
		"stock_id": "k5_racer",
		"name": "K5 Spec Racer",
		"short_label": "5″ Racer",
		"badge": "5″ SPEC RACER",
		"tagline": "Ultralight Dash X 212 6S race build with high-KV punch and crisp rates.",
		"parts": {
			"frame": "dash212",
			"fc": "f7_mini",
			"esc": "mini52",
			"motor": "m2150",
			"prop": "race5048",
			"battery": "p1100",
			"receiver": "rx24",
			"camera": "hd_sprint",
			"vtx": "hd_dash",
			"antenna": "stub",
			"gps": "none",
			"action_cam": "none",
			"accessory": "none",
			"radio": "usb",
			"goggles": "hd_fast",
			"ballast": "none",
		},
		"tilt": 35,
		"fov": 124,
		"accent": 1,
		"center": [18, 18, 15],
		"rates": [54, 54, 48],
		"expo": [12, 12, 10],
		"pid": {
			"p": Vector3i(52, 55, 50),
			"i": Vector3i(85, 90, 85),
			"d": Vector3i(33, 36, 0),
			"f": Vector3i(145, 150, 135),
		},
		"vbat_warn": 0,
		"vbat_min": 0,
	},
	"cruiser7": {
		"id": "cruiser7",
		"stock_id": "k7_cruiser",
		"name": "K7 LR Cruiser",
		"short_label": "7″ Cruiser",
		"badge": "7″ LONG-RANGE CRUISER",
		"tagline": "High-inertia 7-inch 6S Li-Ion cruiser tuned for the 4 × 4 km Estuary map.",
		"parts": {
			"frame": "cruiser308",
			"fc": "f7",
			"esc": "sixty",
			"motor": "m1300",
			"prop": "tri7037",
			"battery": "p6s4200",
			"receiver": "rx900",
			"camera": "hd_cam",
			"vtx": "hd_link",
			"antenna": "long",
			"gps": "gnss",
			"action_cam": "none",
			"accessory": "none",
			"radio": "usb",
			"goggles": "hd_visor",
			"ballast": "none",
		},
		"tilt": 20,
		"fov": 118,
		"accent": 3,
		"center": [11, 11, 9],
		"rates": [46, 46, 36],
		"expo": [30, 30, 25],
		"pid": {
			"p": Vector3i(62, 66, 58),
			"i": Vector3i(95, 100, 90),
			"d": Vector3i(42, 46, 0),
			"f": Vector3i(95, 100, 90),
		},
		"vbat_warn": 320,
		"vbat_min": 290,
	},
	"whoop65": {
		"id": "whoop65", "stock_id": "k65_whoop", "name": "K65 Whoop",
		"short_label": "65 mm Whoop", "badge": "65 MM WHOOP · MICRO MODEL",
		"tagline": "Compact indoor preset using the virtual Micro model.",
		"tilt": 12, "accent": 1,
	},
	"whoop75": {
		"id": "whoop75", "stock_id": "k75_whoop", "name": "K75 Whoop",
		"short_label": "75 mm Whoop", "badge": "75 MM WHOOP · MICRO MODEL",
		"tagline": "Larger indoor preset using the virtual Micro model.",
		"tilt": 15, "accent": 3,
	},
}


static func normalize_class(id: Variant) -> String:
	if typeof(id) in [TYPE_STRING, TYPE_STRING_NAME] and CLASSES.has(String(id)):
		return String(id)
	return "freestyle5"


static func info(class_id: String) -> Dictionary:
	var key := normalize_class(class_id)
	if key in ["whoop65", "whoop75"]:
		# Reuse the supported Micro components and virtual profile. Each saved
		# aircraft still gets its own editable parts and controller directory.
		var entry: Dictionary = CLASSES.micro3.duplicate(true)
		entry.merge(CLASSES[key], true)
		entry.parts.frame = key
		return entry
	return CLASSES[key].duplicate(true)


static func badge(class_id: String) -> String:
	return CLASSES[normalize_class(class_id)].badge


static func short_label(class_id: String) -> String:
	return CLASSES[normalize_class(class_id)].short_label


static func stock_id(class_id: String) -> String:
	return CLASSES[normalize_class(class_id)].stock_id


static func parts(class_id: String) -> Dictionary:
	var entry := info(class_id)
	if entry.parts.is_empty():
		return Parts.defaults()
	return Parts.normalize(entry.parts)


static func detect_class(spec: Dictionary) -> String:
	var sel = spec.get("selection", {})
	var frame := str(sel.get("frame", "")) if typeof(sel) == TYPE_DICTIONARY else ""
	if frame in ["whoop65", "whoop75"]:
		return frame
	var prop_in := float(spec.get("prop_inches", 5.1))
	if prop_in <= 3.5:
		return "micro3"
	if prop_in >= 6.0:
		return "cruiser7"
	if frame == "dash212" or (float(spec.get("kv", 1850.0)) >= 2000.0 and int(spec.get("cells", 6)) == 6 and float(spec.get("mass_kg", 0.67)) < 0.58):
		return "racer5"
	return "freestyle5"


static func airframe(class_id: String, id_override := "") -> Dictionary:
	var key := normalize_class(class_id)
	var entry := info(key)
	var build := parts(key)
	var cam := Parts.part("camera", build.camera)
	return {
		"id": entry.stock_id if id_override.is_empty() else id_override,
		"name": entry.name,
		"class_id": key,
		"parts": build,
		"tilt": entry.tilt,
		"fov": entry.fov,
		"accent": entry.accent,
		"controller": "firmware",
		"firmware_seen": false,
		"rates": entry.rates.duplicate(),
		"expo": entry.expo.duplicate(),
		"center": entry.center.duplicate(),
		"optics": {},
		"last_hd": cam.id if cam.get("hd", true) else "hd_cam",
		"match_data": {},
		"motor_limit": 100,
		"mode_ranges": Modes.normalize(null),
	}


static func cli_script(class_id: String) -> String:
	var key := normalize_class(class_id)
	# Keep the 5-inch K5 Freestyle reference on untouched Betaflight factory defaults.
	if key == "freestyle5":
		return ""
	var entry := info(key)
	var pid: Dictionary = entry.pid
	var lines := PackedStringArray()
	if not pid.is_empty():
		lines.append("profile 0")
		var axes := ["roll", "pitch", "yaw"]
		for kind in ["p", "i", "d", "f"]:
			var vec: Vector3i = pid[kind]
			for i in 3:
				lines.append("set %s_%s = %d" % [kind, axes[i], vec[i]])
	lines.append("rateprofile 0")
	lines.append("set rates_type = ACTUAL")
	var rate_axes := ["roll", "pitch", "yaw"]
	for i in 3:
		lines.append("set %s_rc_rate = %d" % [rate_axes[i], entry.center[i]])
		lines.append("set %s_srate = %d" % [rate_axes[i], entry.rates[i]])
		lines.append("set %s_expo = %d" % [rate_axes[i], entry.expo[i]])
	if int(entry.vbat_warn) > 0:
		lines.append("set vbat_warning_cell_voltage = %d" % int(entry.vbat_warn))
	if int(entry.vbat_min) > 0:
		lines.append("set vbat_min_cell_voltage = %d" % int(entry.vbat_min))
	return "\n".join(lines)
