extends RefCounted
## Built-in starter race courses for Northbank, Tideway, Violet, and Estuary.
## Coordinates and launch pads are verified against each map's site generator.

const Course := preload("res://race/Course.gd")


static func _gate(idx: int, x: float, y: float, z: float, yaw: float, gtype := "standard", pitch := 0.0, label := "") -> Dictionary:
	return Course.make_gate(idx, Vector3(x, y, z), yaw, gtype, pitch, label)


static func _northbank_apron() -> Dictionary:
	# Northbank pad "apron" is at (0, 0.072, 66, yaw=0 facing -Z).
	# Open yard circuit looping north past apron -> east turn -> south over test field -> pylon apex -> return.
	return {
		"schema_version": Course.SCHEMA_VERSION,
		"id": "kiln.stock.northbank.apron-circuit.v1",
		"name": "Northbank Apron Circuit",
		"map": "Northbank",
		"location": 0,
		"pad_id": "apron",
		"laps": 3,
		"closed": true,
		"stock": true,
		"author": "Kiln Stock",
		"created_utc": "2026-12-26T00:00:00Z",
		"gates": [
			_gate(0, 0.0, 4.5, 48.0, 0.0, "standard", 0.0, "Start / Finish"),
			_gate(1, 0.0, 5.5, 18.0, 22.0, "standard", 0.0, "Yard Gate"),
			_gate(2, 24.0, 8.0, 4.0, 95.0, "standard", 0.0, "Silo Entry"),
			_gate(3, 44.0, 11.5, 24.0, 165.0, "dive", -38.0, "East Chute Dive"),
			_gate(4, 34.0, 5.2, 72.0, 195.0, "standard", 0.0, "Lamp Straight"),
			_gate(5, 6.5, 4.8, 111.5, -107.0, "flag", 0.0, "Field Pylon"),
			_gate(6, -28.0, 6.0, 98.0, -35.0, "standard", 0.0, "West Sweeper"),
			_gate(7, -14.0, 5.0, 68.0, 28.0, "standard", 0.0, "Apron Return"),
		],
	}


static func _tideway_cranes() -> Dictionary:
	# Tideway pad "Tideway/tide_cranes" is at (-21, 4.072, 115, yaw=0 facing -Z down Crane Alley).
	return {
		"schema_version": Course.SCHEMA_VERSION,
		"id": "kiln.stock.tideway.crane-sprint.v1",
		"name": "Tideway Crane Sprint",
		"map": "Tideway",
		"location": 1,
		"pad_id": "Tideway/tide_cranes",
		"laps": 3,
		"closed": true,
		"stock": true,
		"author": "Kiln Stock",
		"created_utc": "2026-12-26T00:00:00Z",
		"gates": [
			_gate(0, -21.0, 8.5, 92.0, 0.0, "standard", 0.0, "Crane Start"),
			_gate(1, -21.0, 9.5, 36.0, 0.0, "standard", 0.0, "Gantry Gate"),
			_gate(2, -21.0, 11.0, -38.0, 15.0, "standard", 0.0, "North Rail"),
			_gate(3, 6.0, 15.0, -76.0, 115.0, "dive", -40.0, "Harbour Dive"),
			_gate(4, 34.0, 10.5, -24.0, 175.0, "standard", 0.0, "Vesper Run"),
			_gate(5, 30.5, 12.0, 66.0, -168.0, "flag", 0.0, "Stern Pylon"),
			_gate(6, 12.0, 9.5, 108.0, -105.0, "standard", 0.0, "Pier Turn"),
			_gate(7, -14.0, 8.8, 122.0, -25.0, "standard", 0.0, "Dock Return"),
		],
	}


static func _violet_prism() -> Dictionary:
	# Violet pad "Violet/prism" is at (0, 0.072, 120, yaw=0 facing -Z down Prism Walk).
	return {
		"schema_version": Course.SCHEMA_VERSION,
		"id": "kiln.stock.violet.prism-run.v1",
		"name": "Violet Prism Run",
		"map": "Violet",
		"location": 4,
		"pad_id": "Violet/prism",
		"laps": 3,
		"closed": true,
		"stock": true,
		"author": "Kiln Stock",
		"created_utc": "2026-12-26T00:00:00Z",
		"gates": [
			_gate(0, 0.0, 5.2, 96.0, 0.0, "standard", 0.0, "Prism Portal"),
			_gate(1, 0.0, 7.0, 44.0, 0.0, "standard", 0.0, "Neon Arch"),
			_gate(2, 0.0, 8.5, -18.0, 12.0, "standard", 0.0, "Midtown Gate"),
			_gate(3, 24.0, 16.0, -68.0, 110.0, "dive", -42.0, "Spire Drop"),
			_gate(4, 38.0, 8.5, -12.0, 178.0, "standard", 0.0, "East Avenue"),
			_gate(5, 34.0, 7.2, 76.0, -170.0, "flag", 0.0, "Cyan Pylon"),
			_gate(6, 16.0, 6.2, 118.0, -108.0, "standard", 0.0, "Plaza Apex"),
			_gate(7, -8.0, 5.6, 128.0, 20.0, "standard", 0.0, "Walk Return"),
		],
	}


static func _estuary_foundry() -> Dictionary:
	# Estuary pad "Estuary/foundry" is at (-200, 0.072, 160, yaw=0 facing -Z).
	# Follows the 4-quay clockwise loop: Foundry -> Copper span -> Sail loft -> Beacon lock -> Sluice house -> Foundry.
	return {
		"schema_version": Course.SCHEMA_VERSION,
		"id": "kiln.stock.estuary.quay-circuit.v1",
		"name": "Estuary Quay Circuit",
		"map": "Estuary",
		"location": 5,
		"pad_id": "Estuary/foundry",
		"laps": 2,
		"closed": true,
		"stock": true,
		"author": "Kiln Stock",
		"created_utc": "2026-12-26T00:00:00Z",
		"gates": [
			_gate(0, -200.0, 7.0, 120.0, 0.0, "standard", 0.0, "Foundry Start"),
			_gate(1, -200.0, 10.0, -20.0, 0.0, "standard", 0.0, "Copper Span"),
			_gate(2, -184.0, 14.0, -160.0, 41.0, "flag", 0.0, "North Bend Pylon"),
			_gate(3, -40.0, 12.0, -200.0, 90.0, "standard", 0.0, "Fan Bridge West"),
			_gate(4, 120.0, 15.0, -195.0, 132.0, "dive", -35.0, "Beacon Dive"),
			_gate(5, 200.0, 10.0, -35.0, 180.0, "standard", 0.0, "Beacon Lock"),
			_gate(6, 188.0, 12.0, 132.0, -146.0, "flag", 0.0, "South Bend Pylon"),
			_gate(7, 45.0, 11.0, 200.0, -90.0, "standard", 0.0, "Sluice Approach"),
			_gate(8, -125.0, 10.0, 200.0, -58.0, "standard", 0.0, "Tide Lift Exit"),
			_gate(9, -198.0, 8.0, 185.0, -8.0, "standard", 0.0, "Foundry Return"),
		],
	}


static func all() -> Array:
	var raw := [
		_northbank_apron(),
		_tideway_cranes(),
		_violet_prism(),
		_estuary_foundry(),
	]
	var out: Array = []
	for item in raw:
		var c = Course.from_dict(item, true)
		if c.is_valid():
			out.append(c)
	return out


static func for_location(location: int) -> Array:
	var out: Array = []
	for c in all():
		if c.location == location:
			out.append(c)
	return out


static func by_id(course_id: String):
	for c in all():
		if c.id == course_id:
			return c
	return null
