extends RefCounted
## Wind and turbulence presets wired to KilnCore's flight::Environment hooks
## (spec.wind in [-18, 18] m/s per axis, spec.gust in [0, 4] m/s).
## Calm (index 0, default) always emits Vector3.ZERO and 0.0 turbulence so
## baseline 5" K5 Freestyle physics remain bit-identical.

const World := preload("res://site/World.gd")

const PRESET_COUNT: int = 4
const DIR_COUNT: int = 9
const GUST_COUNT: int = 4

const PRESET_NAMES: Array[String] = ["Calm", "Light", "Gusty", "Strong"]
const PRESET_LABELS: Array[String] = ["Calm (Off)", "Light 2.5 m/s", "Gusty 5.5 m/s", "Strong 9.5 m/s"]
const PRESET_SPEEDS: Array[float] = [0.0, 2.5, 5.5, 9.5]
const PRESET_GUSTS: Array[float] = [0.0, 0.45, 1.35, 2.20]

# Index 0 uses the active map's prevailing wind heading; 1..8 are 45-degree compass bearings
# where 0 deg = North (-Z), 90 deg = East (+X), 180 deg = South (+Z), 270 deg = West (-X).
const DIR_NAMES: Array[String] = ["Map", "N", "NE", "E", "SE", "S", "SW", "W", "NW"]
const DIR_DEGREES: Array[float] = [0.0, 0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0]

const GUST_NAMES: Array[String] = ["Preset", "Smooth", "Moderate", "Heavy"]

# Prevailing wind bearing (degrees clockwise from North) for each map in World.KEYS.
const MAP_HEADINGS_DEG: Dictionary = {
	"Northbank": 78.0,
	"Tideway": 115.0,
	"Mesa": 240.0,
	"Meridian": 35.0,
	"Violet": 160.0,
	"Estuary": 105.0,
	"Overpass": 255.0,
	"Glasshouse": 65.0,
	"Hearth": 215.0,
}

static func clamp_preset(value: int) -> int:
	return clampi(value, 0, PRESET_COUNT - 1)

static func clamp_dir(value: int) -> int:
	return clampi(value, 0, DIR_COUNT - 1)

static func clamp_gust(value: int) -> int:
	return clampi(value, 0, GUST_COUNT - 1)

static func map_key(location: int) -> String:
	if location >= 0 and location < World.KEYS.size():
		return World.KEYS[location]
	return "Northbank"

static func heading_degrees(dir_index: int, location: int) -> float:
	var idx: int = clamp_dir(dir_index)
	if idx == 0:
		var key: String = map_key(location)
		return float(MAP_HEADINGS_DEG.get(key, 90.0))
	return DIR_DEGREES[idx]

static func compass_label(degrees: float) -> String:
	var dirs: Array[String] = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
	var norm: float = fposmod(degrees, 360.0)
	var sector: int = int(floor((norm + 22.5) / 45.0)) % 8
	return dirs[sector]

static func preset_label(preset_index: int) -> String:
	return PRESET_LABELS[clamp_preset(preset_index)]

static func dir_label(dir_index: int, location: int) -> String:
	var idx: int = clamp_dir(dir_index)
	if idx == 0:
		return "Map (" + compass_label(heading_degrees(0, location)) + ")"
	return DIR_NAMES[idx]

static func gust_label(gust_index: int, preset_index: int) -> String:
	var p: int = clamp_preset(preset_index)
	if p == 0:
		return "Off"
	return GUST_NAMES[clamp_gust(gust_index)]

static func compute(preset_index: int, dir_index: int, gust_index: int, location: int) -> Dictionary:
	var p: int = clamp_preset(preset_index)
	if p == 0:
		return {
			"active": false,
			"speed": 0.0,
			"heading_deg": heading_degrees(dir_index, location),
			"wind": Vector3.ZERO,
			"gust": 0.0,
		}
	var speed: float = PRESET_SPEEDS[p]
	var deg: float = heading_degrees(dir_index, location)
	var rad: float = deg_to_rad(deg)
	# Wind vector in world coordinates (+X east, -Z north) clamped safely within [-18, 18].
	var wx: float = clampf(sin(rad) * speed, -18.0, 18.0)
	var wz: float = clampf(-cos(rad) * speed, -18.0, 18.0)
	var g_idx: int = clamp_gust(gust_index)
	var gust: float = PRESET_GUSTS[p]
	if g_idx == 1:
		gust = 0.0
	elif g_idx == 2:
		gust = 1.2
	elif g_idx == 3:
		gust = 2.6
	gust = clampf(gust, 0.0, 4.0)
	return {
		"active": true,
		"speed": speed,
		"heading_deg": deg,
		"wind": Vector3(wx, 0.0, wz),
		"gust": gust,
	}

static func apply(pilot: Dictionary, location: int, spec: Dictionary) -> Dictionary:
	var p_idx: int = int(pilot.get("wind", 0))
	var d_idx: int = int(pilot.get("wind_dir", 0))
	var g_idx: int = int(pilot.get("wind_gust", 0))
	var env: Dictionary = compute(p_idx, d_idx, g_idx, location)
	spec["wind"] = env["wind"]
	spec["gust"] = env["gust"]
	return env
