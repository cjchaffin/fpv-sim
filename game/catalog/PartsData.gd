extends RefCounted

## Editable source catalog. The first entry in every category is the default.
## All lengths here are mm unless the field name states otherwise. Coordinates
## are right/up/aft relative to the motor square at the propeller plane.
## All figures are estimates except the listed manufacturer fields.

const LABELS := {
	"frame": "Frame",
	"fc": "Flight controller",
	"esc": "ESC",
	"motor": "Motors ×4",
	"prop": "Propellers ×4",
	"battery": "Battery",
	"receiver": "Receiver",
	"camera": "FPV camera",
	"vtx": "Video transmitter",
	"antenna": "Video antenna",
	"gps": "GPS",
	"action_cam": "Action camera",
	"accessory": "Accessories",
	"radio": "Radio model",
	"goggles": "Goggles",
	"ballast": "CG ballast",
}

const XING := "https://iflight-rc.eu/en-gb/products/xing2-2207-1855kv-fpv-motor"
const XING_TEST := "https://www.rotorama.com/assets/docs/a7096414bfd47dcb0cecd5ae9a9d2967/46280-1/iflight-xing2-2207-1855kv-manual-en.pdf#page=8"
const HQ_FREESTYLE := "https://www.hqprop.com/hq-freestyle-prop-5x43x3v2s-2cw2ccw-poly-carbonate-p0233.html"
const HQ_BMS := "https://www.hqprop.com/hq-racing-prop-bms-2cw2ccw-poly-carbonate--p0363.html"
const RLINE_3 := "https://www.genstattu.com/ta-rl3-120c-1300-6s1p.html"
const RLINE_5 := "https://genstattu.com/tattu-r-line-version-5-0-1550mah-6s-150c-22-2v-lipo-battery-pack-with-xt60-plug/"


static func _item(id: String, label: String, grams: float, pos: Vector3, size: Vector3,
		details: String, fields: Dictionary = {}, url: String = "", specified: Array = []) -> Dictionary:
	var item := {
		"id": id, "label": label, "grams": grams, "position_mm": pos,
		"size_mm": size, "watts": 0.0, "drag_area": Vector3.ZERO, "details": details,
		"source": "Estimate" if url.is_empty() else "Manufacturer + estimates",
		"source_url": url, "specified": specified,
	}
	item.merge(fields, true)
	return item


static func make() -> Dictionary:
	var o := Vector3.ZERO
	# Frame size is the equivalent box for mass distribution, excluding motors.
	# Frame CdA includes wiring, typical components and the standard size pack.
	var catalog := {
		"frame": [
			_item("yard225", "Works X 225", 178, Vector3(0,-14,0), Vector3(124,22,166),
				"225 mm true X. Includes fasteners, straps and leads.",
				{"wheelbase_m": 0.225, "max_prop": 5.1, "drag_area": Vector3(0.011,0.034,0.0084)}),
			_item("light215", "Light X 215", 134, Vector3(0,-14,0), Vector3(116,17,148),
				"Shorter moment arms and less mass for fast direction changes.",
				{"wheelbase_m": 0.215, "max_prop": 5.1, "drag_area": Vector3(0.010,0.030,0.0079)}),
			_item("brace235", "Braced X 235", 209, Vector3(0,-15,0), Vector3(148,23,175),
				"Longer arms, more inertia and a larger frontal area.",
				{"wheelbase_m": 0.235, "max_prop": 5.2, "drag_area": Vector3(0.012,0.038,0.0094)}),
		],
		"fc": [
			_item("f7", "F7 stack", 9, Vector3(0,0,0), Vector3(36,7,36),
				"Mass and power only. Uses the active virtual flight controller.", {"watts": 1.2, "max_cells": 6}),
			_item("f4", "F4 mini", 6.5, Vector3(0,0,0), Vector3(27,6,27),
				"Smaller board. Processor speed and gyro noise are unmodeled.", {"watts": 0.9, "max_cells": 6}),
		],
		"esc": [
			_item("fifty", "50 A four-in-one", 17, Vector3(0,-10,0), Vector3(40,7,42),
				"50 A effective current limit per motor.", {"esc_amps": 50.0, "max_cells": 6}),
			_item("compact", "35 A compact", 12, Vector3(0,-10,0), Vector3(33,6,34),
				"Lower current limit reduces spool-up under heavy load.", {"esc_amps": 35.0, "max_cells": 6}),
			_item("sixty", "60 A four-in-one", 21, Vector3(0,-10,0), Vector3(42,8,44),
				"More transient current available to the motors.", {"esc_amps": 60.0, "max_cells": 6}),
		],
		"motor": [
			_item("m1850", "2207 · 1850 KV", 32, Vector3(0,-10,0), Vector3(29,20,29),
				"All-round winding. Each motor drives its own propeller.",
				{"kv": 1850.0, "winding_ohm": 0.16, "bell_inertia": 1.305e-6, "max_cells": 6}),
			_item("m1750", "2306 · 1750 KV", 34, Vector3(0,-10,0), Vector3(30,18,30),
				"Lower speed per volt and a heavier rotor.",
				{"kv": 1750.0, "winding_ohm": 0.169, "bell_inertia": 1.55e-6, "max_cells": 6}),
			_item("m1950", "2207 · 1950 KV", 31, Vector3(0,-10,0), Vector3(29,19,29),
				"Higher speed per volt, with increased pack loading.",
				{"kv": 1950.0, "winding_ohm": 0.148, "bell_inertia": 1.24e-6, "max_cells": 6}),
			_item("xing2", "XING2 2207 · 1855 KV", 31.6, Vector3(0,-10,0), Vector3(29.08,19.1,29.08),
				"iFlight listed mass with wires. Drive losses and rotor inertia estimated.",
				{"kv": 1855.0, "winding_ohm": 0.16, "bell_inertia": 1.32e-6, "max_cells": 6},
				XING, ["grams", "kv", "size_mm"]),
		],
		"prop": [
			_item("tri43", "5.1 × 4.3 · three blade", 4.0, o, Vector3(129.54,7,129.54),
				"Standard pitch and rotational load.",
				{"prop_inches": 5.1, "pitch_inches": 4.3, "blades": 3}),
			_item("tri35", "5.1 × 3.5 · three blade", 3.7, o, Vector3(129.54,7,129.54),
				"Lower pitch changes aerodynamic load and thrust.",
				{"prop_inches": 5.1, "pitch_inches": 3.5, "blades": 3}),
			_item("bi40", "5.0 × 4.0 · two blade", 3.0, o, Vector3(127,6,127),
				"Lower inertia and blade area change both spool and grip.",
				{"prop_inches": 5.0, "pitch_inches": 4.0, "blades": 2}),
			_item("hqv2", "HQProp V2S · 5 × 4.3", 3.8, o, Vector3(127,6.5,127),
				"Three blades. Dimensions and weight from HQProp.",
				{"prop_inches": 5.0, "pitch_inches": 4.3, "blades": 3}, HQ_FREESTYLE,
				["grams", "prop_inches", "pitch_inches", "blades"]),
			_item("bms", "HQProp BMS · 5.1 × 4.3", 4.3, o, Vector3(129.54,6.8,129.54),
				"Three blades. Uses the rounded 4.3 g specification.",
				{"prop_inches": 5.1, "pitch_inches": 4.3, "blades": 3}, HQ_BMS,
				["grams", "prop_inches", "pitch_inches", "blades"]),
			_item("p5140", "5140 · 5.1 × 4.0", 4.0, o, Vector3(129.54,7,129.54),
				"Pairs with XING2 1855 KV for a 24 V static fit. Blade count and mass estimated.",
				{"prop_inches": 5.1, "pitch_inches": 4.0, "blades": 3}, XING_TEST,
				["prop_inches", "pitch_inches"]),
		],
		"battery": [
			_item("p1300", "6S · 1300 mAh", 232, Vector3(0,35.45,0), Vector3(38,40,76),
				"Standard pack. Estimated 24 mΩ including leads.",
				{"cells": 6, "capacity_mah": 1300.0, "resistance_ohm": 0.024}),
			_item("p1550", "6S · 1550 mAh", 272, Vector3(0,38.45,0), Vector3(39,46,80),
				"Adds 40 g. Estimated 19.5 mΩ reduces voltage drop.",
				{"cells": 6, "capacity_mah": 1550.0, "resistance_ohm": 0.0195,
				 "drag_area": Vector3(0.00044,0.00015,0.00023)}),
			_item("rl3", "Tattu R-Line V3 · 1300", 208, Vector3(0,34.45,0), Vector3(38,38,75),
				"6S. Listed mass 208 ± 20 g. Resistance estimated.",
				{"cells": 6, "capacity_mah": 1300.0, "resistance_ohm": 0.025,
				 "drag_area": Vector3(-0.00014,-0.00003,-0.00007)}, RLINE_3,
				["grams", "size_mm", "cells", "capacity_mah"]),
			_item("rl5", "Tattu R-Line V5 · 1550", 254, Vector3(0,41.45,0), Vector3(37,52,78),
				"6S. Listed mass 254 ± 20 g. Resistance estimated.",
				{"cells": 6, "capacity_mah": 1550.0, "resistance_ohm": 0.019,
				 "drag_area": Vector3(0.0008,0.00003,0.00035)}, RLINE_5,
				["grams", "size_mm", "cells", "capacity_mah"]),
		],
		"receiver": [
			_item("rx900", "900 MHz · diversity", 4, Vector3(0,-10,40), Vector3(19,7,25),
				"Includes antennas. Mass and electrical load only.", {"watts": 0.4}),
			_item("rx24", "2.4 GHz · nano", 1.5, Vector3(0,-10,40), Vector3(12,5,15),
				"Light receiver. No RF protocol emulation.", {"watts": 0.24}),
		],
		"camera": [
			_item("hd_cam", "HD wide · 118°", 9, Vector3(0,4.5,-63), Vector3(19,19,22),
				"Pairs HD goggles and link. Default uptilt 25°.",
				{"hd": true, "tilt": 25.0, "fov": 118.0, "watts": 0.8, "latency_ms": 6.0}),
			_item("sd_cam", "Analog micro · 112°", 6, Vector3(0,4.5,-63), Vector3(19,19,19),
				"Pairs analog goggles and link. Default uptilt 20°.",
				{"hd": false, "tilt": 20.0, "fov": 112.0, "watts": 0.55, "latency_ms": 3.0}),
			_item("hd_mini", "HD compact · 110°", 6.5, Vector3(0,4.5,-63), Vector3(16,16,19),
				"Narrower lens, lighter module. Default uptilt 30°.",
				{"hd": true, "tilt": 30.0, "fov": 110.0, "watts": 0.65, "latency_ms": 5.0}),
		],
		"vtx": [
			_item("hd_link", "HD · wideband", 35, Vector3(0,-4.5,35.6), Vector3(33,13,33),
				"Digital video profile. Hardware latency is unknown.",
				{"hd": true, "watts": 5.6, "latency_ms": 14.0}),
			_item("sd_link", "Analog · 5.8 GHz", 11, Vector3(0,-4.5,35.6), Vector3(25,9,25),
				"Analog video profile with a lower power draw.",
				{"hd": false, "watts": 2.3, "latency_ms": 1.5}),
		],
		"antenna": [
			_item("stub", "5.8 GHz · stub", 6, Vector3(0,14,86), Vector3(15,14,28),
				"Compact rear mount. Signal radiation pattern unmodeled."),
			_item("long", "5.8 GHz · long stem", 11, Vector3(0,30,102), Vector3(15,28,65),
				"Adds weight high and aft, with a little more drag.",
				{"drag_area": Vector3(0.0002,0.0002,0.00007)}),
		],
		"gps": [
			_item("none", "No GPS", 0, o, o, "No additional board."),
			_item("gnss", "GNSS · rear mount", 10, Vector3(0,17,62), Vector3(22,9,22),
				"Adds board mass and power draw. Navigation is unmodeled.", {"watts": 0.35}),
		],
		"action_cam": [
			_item("none", "No action camera", 0, o, o, "Bare nose."),
			_item("naked", "Decased · 42 g", 42, Vector3(0,32,-56), Vector3(54,32,24),
				"Forward mass with a smaller projected area. Pack powered.",
				{"watts": 2.6, "drag_area": Vector3(0.0007,0.0011,0.0015)}),
			_item("full", "Full camera · 128 g", 128, Vector3(0,39,-61), Vector3(68,47,33),
				"Self powered. Higher nose weight, pitch inertia and drag.",
				{"drag_area": Vector3(0.0015,0.002,0.003)}),
		],
		"accessory": [
			_item("guards", "Skids and bumpers", 36, Vector3(0,-16,-5), Vector3(149,17,152),
				"Distributed mass on the arms. Adds drag.",
				{"drag_area": Vector3(0.001,0.002,0.0006)}),
			_item("none", "No guards", 0, o, o, "Removes printed guards and skids."),
			_item("armor", "Heavy guards", 59, Vector3(0,-16,-4), Vector3(157,22,163),
				"Extra mass near the motors raises roll and pitch inertia.",
				{"drag_area": Vector3(0.0014,0.0032,0.0009)}),
		],
		"radio": [
			_item("usb", "Tango 2 · USB", 0, o, o, "Direct USB input profile. Calibrate the physical radio separately.",
				{"latency_ms": 0.0}),
			_item("generic", "USB · buffered", 0, o, o, "Optional 4 ms input delay estimate. No physical radio changes.",
				{"latency_ms": 4.0}),
		],
		"goggles": [
			_item("hd_visor", "HD · monitor", 0, o, o, "HD view on the monitor. Display timing is estimated.",
				{"hd": true, "latency_ms": 8.0}),
			_item("sd_visor", "Analog · monitor", 0, o, o, "Analog view on the monitor. No physical headset output.",
				{"hd": false, "latency_ms": 3.5}),
		],
		"ballast": [
			_item("none", "No ballast", 0, o, o, "Use only fitted components."),
			_item("b25", "25 g at CG", 25, o, o, "Ideal point mass for controlled comparisons."),
			_item("b50", "50 g at CG", 50, o, o, "Adds 50 g without altering inertia, drag or battery."),
			_item("b100", "100 g at CG", 100, o, o, "Isolate weight with an ideal 100 g point mass."),
		],
	}
	for slot in catalog:
		for item in catalog[slot]:
			item["quantity"] = 4 if slot in ["motor", "prop"] else 1
			item["slot"] = slot
	return catalog
