extends Node3D
## Kiln / K5. Presentation geometry only. The flight backend owns dynamics and collision.
## Rotor plane at the origin, +Y up, -Z forward. Externally all measurements are meters.

const Forge = preload("res://aircraft/BenchGeometry.gd")
const F = Forge.Finish
const X := Vector3.RIGHT
const Y := Vector3.UP
const Z := Vector3.BACK
const DARK := Color("10141a")
const SOOT := Color("1c2229")
const GRAPHITE := Color("30383d")
const SHELL := Color("454f54")
const FIBER := Color("535b61")
const SILVER := Color("adb8b9")
const WHITE := Color("edf1df")
const COPPER := Color("da7040")
const ENAMEL := Color("c36329")
const GOLD := Color("dfa758")
const CABLE := Color("24252a")
const RED := Color("ca4226")
const DEFAULT_ACCENT := Color("d4fc54")
const SIGNS := [-1.0, 1.0, 1.0, -1.0] # RR, FR, RL, FL. Propellers-in, viewed from above.
const STATIONS := [Vector3(1,0,1), Vector3(1,0,-1), Vector3(-1,0,1), Vector3(-1,0,-1)]
const ROTOR_NAMES := ["RR", "FR", "RL", "FL"]
const START_PHASES := [-19.0, 47.0, 63.0, -34.0]
const MM := 0.001
const NOSE := Vector3(0, -2.2, -48.7)
const SIDES := [-1.0, 1.0]
const CACHE_LIMIT := 16

static var _assemblies := {}
var _accent := DEFAULT_ACCENT
var _rotors: Array[MeshInstance3D] = []
var _frame: MeshInstance3D
var _pack: MeshInstance3D
var _camera: MeshInstance3D
var _equipment: MeshInstance3D

func _part(label: String) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	part.name = label
	add_child(part)
	return part

func build(spec: Dictionary = {}) -> void:
	if not is_instance_valid(_frame):
		_frame = _part("X frame")
		_camera = _part("FPV optics")
		_pack = _part("Flight pack")
		_equipment = _part("Accessories")
		for i in 4:
			var rotor := _part("M%d %s" % [i + 1, ROTOR_NAMES[i]])
			rotor.rotation.y = deg_to_rad(START_PHASES[i])
			_rotors.push_back(rotor)
	var diagonal := clampf(float(spec.get("wheelbase_m", .225)) * 1000.0, 190.0, 280.0)
	var radius := clampf(float(spec.get("prop_inches", 5.1)), 3.5, 6.0) * 12.7
	var pitch := clampf(float(spec.get("pitch_inches", 4.3)), 2.0, 6.0)
	var blades := clampi(int(spec.get("blades", 3)), 2, 5)
	var mah := clampi(int(spec.get("capacity_mah", 1300)), 650, 2400)
	var nominal_size := clampf(float(mah - 1300) / 250.0, -1.0, 2.0)
	var dims := Vector3(38,40,76) + Vector3(1,6,4)*nominal_size
	if spec.get("battery_size") is Vector3:
		dims = (Vector3(spec.battery_size)*1000.0).clamp(Vector3(32,30,65),Vector3(46,58,88))
	var hd := bool(spec.get("hd", true))
	var action := bool(spec.get("action_cam", false))
	var gps := bool(spec.get("gps", false))
	var selection: Dictionary = spec.get("selection", {})
	var guard := str(selection.get("accessory", "guards"))
	var long_stem: bool = selection.get("antenna", "stub") == "long"
	var full_cam: bool = selection.get("action_cam", "full") == "full"
	_accent = spec.get("accent", DEFAULT_ACCENT)
	_accent.a = 1.0
	var color_id := _accent.to_html(false)
	# Split the expensive frame from the adjustable optics, pack and rotating assemblies.
	_frame.mesh = _cached("frame/%s/%.2f/%d/%s/%s" % [color_id, diagonal, int(hd), guard, long_stem],
			_chassis.bind(diagonal, hd, guard, long_stem))
	_pack.mesh = _cached("pack/%s/%d/%d/%s" % [color_id, mah, int(action), dims], _battery.bind(mah, action, dims))
	_camera.mesh = _cached("camera/%s/%d" % [color_id, int(hd)], _optics.bind(hd))
	_camera.position = NOSE * MM
	_camera.rotation.x = deg_to_rad(clampf(float(spec.get("tilt", 25.0)), -10.0, 60.0))
	_equipment.mesh = _cached("kit/%s/%d/%d/%s" % [color_id, int(gps), int(action), full_cam],
			_kit.bind(gps, action, full_cam)) if action or gps else null
	for i in 4:
		_rotors[i].position = STATIONS[i] * (diagonal * MM / sqrt(8.0))
		var hand: float = SIGNS[i]
		_rotors[i].mesh = _cached("rotor/%s/%d/%.3f/%.2f/%d" % [color_id, blades, radius, pitch, hand],
				_spinner.bind(radius, pitch, blades, hand))

func spin(rpm: Vector4, dt: float) -> void:
	if not is_finite(dt) or dt <= 0.0 or not rpm.is_finite():
		return
	for i in _rotors.size():
		var angle: float = SIGNS[i] * absf(rpm[i]) * (TAU / 60.0) * dt
		_rotors[i].rotation.y = wrapf(_rotors[i].rotation.y + angle, -PI, PI)

func _cached(key: String, make: Callable) -> ArrayMesh:
	if not _assemblies.has(key):
		if _assemblies.size() >= CACHE_LIMIT:
			_assemblies.erase(_assemblies.keys().front())
		_assemblies[key] = make.call()
	return _assemblies[key]

func _bolt(g: Forge, p: Vector3, axis: Vector3, radius := 2.25, tone := SHELL) -> void:
	var h := radius * .43
	g.tube(p, p + axis*h, radius, tone, F.METAL, 10, radius*.88)
	g.tube(p + axis*h, p + axis*(h+.055), radius*.49, DARK, F.RUBBER, 6, -1, 0, true)

func _chassis(diagonal: float, hd: bool, guard: String, long_stem: bool) -> ArrayMesh:
	var g := Forge.new()
	var span := diagonal * .5
	var compact := diagonal < 220.0
	var front_post := Vector2(9.9,-55.9) if compact else Vector2(11.4,-57.5)
	var journal := 12.91 if compact else 15.4
	# The arm roots are captured between the lower and upper carbon plates.
	g.plate(PackedVector2Array([
		Vector2(-11,-31),Vector2(11,-31),Vector2(24,-21),Vector2(24,-14),Vector2(18,-7),
		Vector2(18,7),Vector2(24,14),Vector2(24,21),Vector2(11,31),Vector2(-11,31),
		Vector2(-24,21),Vector2(-24,14),Vector2(-18,7),Vector2(-18,-7),Vector2(-24,-14),Vector2(-24,-21)
	]), -23.05, 2.1, .36, FIBER)
	var deck := PackedVector2Array([
		Vector2(-7,-64),Vector2(7,-64),Vector2(15,-59),Vector2(16.8,-33),
		Vector2(22,-22),Vector2(22,-13),Vector2(19,-9),Vector2(19,9),Vector2(22,13),
		Vector2(22,22),Vector2(17,29),Vector2(15,51),Vector2(10,56),Vector2(-10,56),
		Vector2(-15,51),Vector2(-17,29),Vector2(-22,22),Vector2(-22,13),Vector2(-19,9),
		Vector2(-19,-9),Vector2(-22,-13),Vector2(-22,-22),Vector2(-16.8,-33),Vector2(-15,-59)
	])
	g.plate(deck, -14.95, 2.1, .32, FIBER)
	var roof := PackedVector2Array([
		Vector2(-9,-62),Vector2(-5,-62),Vector2(-4,-57),Vector2(4,-57),Vector2(5,-62),
		Vector2(9,-62),Vector2(14.9,-58),Vector2(16,-37),Vector2(18.5,-31),Vector2(18.5,-22),
		Vector2(15.7,-18),Vector2(15.7,-7),Vector2(18.5,-3),Vector2(18.5,19),Vector2(15.7,22),
		Vector2(15.7,34),Vector2(17,37),Vector2(15.3,50),Vector2(10,55),Vector2(-10,55),
		Vector2(-15.3,50),Vector2(-17,37),Vector2(-15.7,34),Vector2(-15.7,22),Vector2(-18.5,19),
		Vector2(-18.5,-3),Vector2(-15.7,-7),Vector2(-15.7,-18),Vector2(-18.5,-22),
		Vector2(-18.5,-31),Vector2(-16,-37),Vector2(-14.9,-58)
	])
	g.plate(roof, 11.1, 2.2, .38, FIBER)
	for sign_x: float in SIDES:
		for post: Vector2 in [front_post,Vector2(14,-31),Vector2(14,19),Vector2(11.4,49.8)]:
			var p := Vector3(post.x * sign_x, 0, post.y)
			g.tube(p-Y*13.9, p+Y*10, 2.35, GRAPHITE, F.BRUSHED, 8, -1, 0, true)
			for y: float in [-13.85, 8.25]:
				g.tube(p+Y*y, p+Y*(y+1.68), 2.67, ENAMEL, F.METAL, 12)
			_bolt(g, p + Y*12.2, Y, 2.65)
			_bolt(g, p - Y*16, -Y)
		# Front cage. The lens can move independently of these keyed journals.
		var side := sign_x * X
		g.push(Vector3((11.1 if compact else 12.75)*sign_x,-2.1,-46.3), Basis(Z, PI*.5))
		g.plate(PackedVector2Array([Vector2(-11,-10),Vector2(-7,-14),Vector2(4,-13),Vector2(11,-8),
			Vector2(11,8),Vector2(7,12),Vector2(-7,12),Vector2(-11,8)]),0,2.2 if compact else 3.2,.45,FIBER)
		g.pop()
		g.tube(NOSE+side*9.5, NOSE+side*journal, 5.0, COPPER, F.BRUSHED, 20, 4.6)
		g.tube(NOSE+side*journal, NOSE+side*(journal+.5), 3.4, SOOT, F.RUBBER, 14)
		_bolt(g, NOSE+side*(journal+.5), side, 2.15, SILVER)
		# Anodized upper crash rails with three engraved angle ticks.
		var outer := 12.2 if compact else 14.35
		g.tube(Vector3(outer*sign_x,6.8,-57.5), Vector3((outer+1.15)*sign_x,6.8,-35), 1.52, ENAMEL, F.METAL, 8)
		for j in 3:
			g.box(Vector3((outer+.03)*sign_x,3.67,-50.7+float(j)*1.7),Vector3(.10,1.5,.46),WHITE)
		for sign_z: float in SIDES:
			var arm_dir := Vector3(sign_x, 0, sign_z).normalized()
			g.push(Vector3.ZERO, Basis(Y.cross(arm_dir), Y, arm_dir))
			_arm(g, span, guard)
			g.pop()
	if guard != "none":
		g.box(Vector3(0,-17.6,-56.5),Vector3(27,4,14),SOOT,F.RUBBER,1.3)
		g.box(Vector3(0,-16.9,-63.0),Vector3(18,3,2.6),_accent,F.SATIN,.55)
	g.box(Vector3(0,-24.8,0),Vector3(25,1.5,28),DARK,F.RUBBER,.6)
	for i in 5:
		g.box(Vector3(0,-25.65,-9.0+float(i)*4.5),Vector3(22,.56,2.1),GRAPHITE,F.RUBBER)
	_stack_boards(g, hd)
	_tail(g, hd, long_stem)
	return g.bake("K5 • airframe")

func _arm(g: Forge, span: float, guard: String) -> void:
	# Splayed motor pad and replaceable 6 mm arm, pinched where it exits the main deck.
	g.plate(PackedVector2Array([
		Vector2(-6,11),Vector2(6,11),Vector2(9,19),Vector2(9,31),Vector2(6.8,41),
		Vector2(6.5,span-22),Vector2(11.6,span-12),Vector2(13,span-5),Vector2(13,span+6),
		Vector2(6,span+13),Vector2(-6,span+13),Vector2(-13,span+6),Vector2(-13,span-5),
		Vector2(-11.6,span-12),Vector2(-6.5,span-22),Vector2(-6.8,41),Vector2(-9,31),Vector2(-9,19)
	]), -19, 6, .72, FIBER)
	for z: float in [17.0, 27.0]:
		_bolt(g, Vector3(0,-24.1,z), -Y, 2.55)
	# Three phases terminate at separate solder pads. Two narrow TPU keepers span the bundle.
	for j in 3:
		var x := float(j-1) * 2.15
		g.cable(Vector3(x,-10.3,23), Vector3(x,-13.8,32), Vector3(x,-15.0,34),
			Vector3(x,-14.92,46), .94, CABLE if j != 1 else SOOT, F.RUBBER, 6)
		g.cable(Vector3(x,-14.92,46),Vector3(x,-14.92,span-29),Vector3(x,-14.92,span-17),
			Vector3(x*.62,-13.7,span-9), .94,CABLE if j != 1 else SOOT, F.RUBBER, 6)
	for z: float in [45.0, span-30.0]:
		g.box(Vector3(0,-17.6,z), Vector3(14.6,9.6,6.1),SOOT,F.RUBBER,.78)
		g.box(Vector3(0,-12.76,z),Vector3(11.5,.15,1.25),_accent,F.SATIN)
	# Fine orientation stripe on the arm edge. Its endpoints stop under the clips.
	for s: float in SIDES:
		g.box(Vector3(s*5.12,-15.95,span*.5+7.6),Vector3(.7,.13,span-77.0),SHELL)
	g.push(Vector3(0,0,span))
	if guard != "none":
		g.box(Vector3(0,-23.1,1.5),Vector3(28.4,3.2,25),SOOT,F.RUBBER,1.25)
		g.box(Vector3(0,-25.6,3),Vector3(20,2.85,16),GRAPHITE,F.RUBBER,1.2)
		g.box(Vector3(0,-23.1,13.6),Vector3(13,2.35,2.5),_accent,F.SATIN,.54)
	if guard == "armor":
		g.tube(-Y*24.1,-Y*16.3,16.4,GRAPHITE,F.RUBBER,24,16.12,13.6)
		g.tube(-Y*18.01,-Y*16.72,16.33,_accent,F.SATIN,24,16.28,15.94)
	for s: float in SIDES:
		for t: float in SIDES:
			_bolt(g, Vector3(8*s,-22.0 if guard == "none" else -24.7,8*t),-Y,2.25)
	_stator(g)
	g.pop()

func _stator(g: Forge) -> void:
	g.tube(-Y*16,-Y*14.3,12.1,GRAPHITE,F.BRUSHED,28,13.0)
	g.tube(-Y*14.3,-Y*13.64,12.9,COPPER,F.METAL,28,12.3)
	g.tube(-Y*13.64,-Y*12.75,11.8,SOOT,F.BRUSHED,20,10.2)
	g.tube(-Y*12.75,-Y*5.8,6.6,DARK,F.METAL,18)
	# Twelve laminated stator teeth with individual copper windings visible through the bell.
	for i in 12:
		g.push(Vector3.ZERO, Basis(Y, TAU*float(i)/12.0))
		g.box(Vector3(8.3,-9.4,0),Vector3(4.1,6.4,2.4),GRAPHITE,F.BRUSHED)
		g.box(Vector3(10.65,-9.5,0),Vector3(1.1,6.7,4.2),SHELL,F.BRUSHED)
		for k in 3:
			var x := 7.2 + float(k)*1.12
			var wire := COPPER if k == 1 else ENAMEL
			g.box(Vector3(x,-9.36,0),Vector3(.99,8.6,3.1),wire,F.METAL,.27)
		g.pop()

func _stack_boards(g: Forge, hd: bool) -> void:
	# 30.5 mm stack. The grommets, power pads, FET banks and recessed USB opening stay readable
	# from the low front-quarter camera, including the space between the two PCBs.
	for sx: float in SIDES:
		for sz: float in SIDES:
			var p := Vector3(sx*15.25,0,sz*15.25)
			g.tube(p-Y*13.9,p+Y*6.5,1.34,SILVER,F.METAL,8)
			for y: float in [-12.5, -3.0]:
				g.tube(p+Y*y,p+Y*(y+5.2),3.05,Color("bc562f"),F.RUBBER,10)
			g.tube(p+Y*2.3,p+Y*4.4,3.1,GRAPHITE,F.METAL,6,-1,0,true)
			for i in 3:
				var pad := Vector3(sx*19.0,-9.92,sz*(10.6+3.25*float(i)))
				g.box(pad,Vector3(4.5,.66,2.6),GOLD,F.METAL)
				g.tube(pad,pad+Y*.6,1.25,SILVER,F.METAL,8,.94)
	g.box(Vector3(0,-10.65,0),Vector3(39,1.34,37.8),Color("354d48"),F.BRUSHED,.43)
	g.box(Vector3(0,.2,0),Vector3(36.8,1.36,36.8),Color("283d43"),F.BRUSHED,.45)
	for side: float in SIDES:
		for i in 6:
			var z := (float(i)-2.5)*4.3
			g.box(Vector3(10*side,-8.93,z),Vector3(7.3,2.1,3.5),DARK,F.SATIN)
			g.box(Vector3(14*side,-8.95,z),Vector3(1.55,.64,2.3),SILVER,F.METAL)
		for i in 8:
			var z := (float(i)-3.5)*3.1
			g.tube(Vector3(16.2*side,.86,z),Vector3(16.2*side,1.06,z),1.03,GOLD,F.METAL,8,-1,.56)
	g.box(Vector3(0,1.66,0),Vector3(11,1.6,11),DARK)
	g.box(Vector3(17.0,2.07,0),Vector3(6.4,3.26,9.4),SILVER,F.METAL,.4)
	g.box(Vector3(20.23,2.07,0),Vector3(.12,2.5,8.1),DARK,F.RUBBER)
	g.box(Vector3(20.34,2.07,0),Vector3(.14,.54,6.6),SHELL)
	g.box(Vector3(13.3,2.1,7.9),Vector3(1.9,1.9,1.2),_accent,F.LED)
	# Rear transmitter and heat spreader.
	g.box(Vector3(0,-9.5,35.6),Vector3(23.9,2.45,29),GRAPHITE,F.SATIN,.64)
	g.box(Vector3(0,-4.05,35.6),Vector3(22.6,8.4,26.7),SOOT,F.BRUSHED,.72)
	for i in (11 if hd else 6):
		var z := 24.7 + float(i) * (2.2 if hd else 4.35)
		g.box(Vector3(0,1.5,z),Vector3(22.7,4.4 if hd else 3.25,1.12),SHELL,F.BRUSHED)
	# Power supply electrolytic and its gasket.
	g.tube(Vector3(-9.3,-5.7,53.5),Vector3(9.3,-5.7,53.5),5.10,SOOT,F.RUBBER,16)
	for sx: float in SIDES:
		g.tube(Vector3(9.3*sx,-5.7,53.5),Vector3(9.55*sx,-5.7,53.5),4.64,SILVER,F.METAL,16)
	for i in 3:
		var x := -4.0 + float(i)*4.0
		g.cable(Vector3(x,-1,-41),Vector3(x,-3,-27),Vector3(x,-4,-20),Vector3(x,-1,-14),
				.73,[CABLE, RED, GOLD][i],F.RUBBER,7)

func _tail(g: Forge, hd: bool, long_stem: bool) -> void:
	# Low T dipole and separate elevated polarized video antenna.
	g.box(Vector3(0,-6.4,60.3),Vector3(23,13.5,6.4),GRAPHITE,F.RUBBER,1.4)
	g.tube(Vector3(0,-9.6,62),Vector3(0,-9.6,76.4),2.2,SOOT,F.RUBBER,10)
	g.tube(Vector3(-33,-9.6,76.4),Vector3(33,-9.6,76.4),1.96,CABLE,F.RUBBER,12)
	for s: float in SIDES:
		g.tube(Vector3(29.8*s,-9.6,76.4),Vector3(33.4*s,-9.6,76.4),2.12,_accent,F.SATIN,10)
	var amount := 2 if hd else 1
	for i in amount:
		var spread := (float(i)*2.0-1.0) if hd else 0.0
		var p := Vector3(spread*5,-2.6,61.5)
		var tip := Vector3(spread*16.5,43,115) if long_stem else Vector3(spread*14.5,21,91)
		var axis := (tip-p).normalized()
		g.tube(p, p+axis*11,3.5,SOOT,F.RUBBER,12,2.57)
		g.tube(p+axis*9,tip,1.93,GRAPHITE,F.RUBBER,12)
		g.tube(tip-axis*7,tip-axis*4,3.9,DARK,F.RUBBER,14,6.6)
		g.tube(tip-axis*4,tip+axis*3,6.6,GRAPHITE,F.SATIN,20,7.1)
		g.tube(tip+axis*3,tip+axis*4.7,7.1,_accent,F.SATIN,20)
		g.tube(tip+axis*4.7,tip+axis*8.6,7.0,SOOT,F.RUBBER,20,5.8)
		g.tube(tip+axis*8.6,tip+axis*8.86,3.75,SHELL,F.BRUSHED,14)

func _optics(hd: bool) -> ArrayMesh:
	var g := Forge.new()
	# A compact square camera tilted about the side journals, with keyed lock-ring and AR glass.
	g.box(Vector3(0,0,1.1),Vector3(19.6,18,14.5),SOOT,F.SATIN,1.16)
	g.box(Vector3(0,0,-5.85),Vector3(19.7,18.4,2.4),GRAPHITE,F.BRUSHED,.58)
	for sx: float in SIDES:
		for sy: float in SIDES:
			_bolt(g,Vector3(7.7*sx,7.2*sy,-7.06),-Z,1.03,SILVER)
	g.tube(-Z*7,-Z*9.5,7.52,SHELL,F.BRUSHED,24,7.04)
	g.tube(-Z*9.5,-Z*11.52,7.10,ENAMEL if hd else DARK,F.METAL,24)
	g.tube(-Z*11.5,-Z*13.5,7.46,SOOT,F.RUBBER,28)
	for i in 24:
		g.push(Vector3.ZERO,Basis(Z,TAU*float(i)/24.0))
		g.box(Vector3(7.41,0,-12.55),Vector3(.55,.67,1.93),GRAPHITE,F.BRUSHED)
		g.pop()
	g.tube(-Z*13.5,-Z*14.8,7.25,GRAPHITE,F.BRUSHED,32,6.76)
	g.tube(-Z*14.77,-Z*15.02,6.7,_accent if hd else COPPER,F.METAL,32)
	g.tube(-Z*15,-Z*15.42,6.33,DARK,F.RUBBER,32)
	g.lens(-Z*15.45,-Z,5.54)
	return g.bake("FPV optics")

func _spinner(radius: float, pitch: float, blades: int, hand: float) -> ArrayMesh:
	var g := Forge.new()
	# Open outrunner bell. The silver rim, copper shoulder and propeller nut rotate with it.
	g.tube(-Y*12.58,-Y*11.27,13.34,SOOT,F.BRUSHED,32,13.82,11.92)
	g.tube(-Y*11.27,-Y*10.79,13.84,COPPER,F.METAL,32,-1,11.92)
	g.tube(-Y*7.17,-Y*5.49,13.84,ENAMEL,F.METAL,32,13.22,11.92)
	g.tube(-Y*5.49,-Y*4.78,13.21,GRAPHITE,F.BRUSHED,32,12.32,11.35)
	g.tube(-Y*5.72,-Y*3.1,5.65,GRAPHITE,F.BRUSHED,20,5.1)
	for i in 10:
		g.push(Vector3.ZERO, Basis(Y, TAU*float(i)/10.0))
		g.push(Vector3(12.80,-8.97,0), Basis(X, .30*hand))
		g.box(Vector3.ZERO,Vector3(1.85,4.48,4.23),GRAPHITE,F.BRUSHED,.35)
		g.pop()
		g.push(Vector3(8.28,-4.4,0),Basis(Y,hand*.27) * Basis(Z,-.145))
		g.box(Vector3.ZERO,Vector3(8.4,1.55,2.7),COPPER if i % 5 == 0 else SHELL,F.BRUSHED,.34)
		g.pop()
		g.pop()
	# Knurled hub, washer, hex nut with dark nylon insert and threaded shaft.
	g.tube(-Y*3.19,-Y*2.58,5.47,COPPER,F.METAL,24)
	g.tube(-Y*2.65,Y*2.58,6.68,GRAPHITE,F.GLOSS,24,6.42)
	g.tube(Y*2.56,Y*3.04,5.25,_accent,F.GLOSS,24,5.05)
	g.tube(Y*3.04,Y*3.43,4.68,SILVER,F.METAL,16)
	g.tube(Y*3.43,Y*6.09,4.43,SHELL,F.METAL,6,-1,0,true)
	g.tube(Y*6.09,Y*6.67,4.43,SILVER,F.METAL,6,3.63,0,true)
	g.tube(Y*6.68,Y*6.83,3.42,DARK,F.RUBBER,14)
	g.tube(Y*6.84,Y*7.14,2.44,SILVER,F.METAL,14,2.24)
	g.tube(Y*7.15,Y*7.22,1.12,SOOT,F.BRUSHED,6,-1,0,true)
	for i in blades:
		g.push(Vector3.ZERO, Basis(Y, TAU*float(i)/float(blades)))
		_blade(g, radius, pitch, hand)
		g.pop()
	return g.bake("K5 • %d blade %s" % [blades, "CCW" if hand > 0 else "CW"])

func _blade(g: Forge, radius: float, pitch: float, hand: float) -> void:
	# Span fraction, chord, aft sweep and airfoil half-thickness. The twist follows a
	# nominal catalog pitch helix with a flattened root and progressive tip washout.
	# These are visual design sections, not measured propeller performance data.
	const PROFILE := [
		Vector4(.073,6.9,0.0,1.63),Vector4(.119,8.2,-.28,1.43),
		Vector4(.174,9.9,-.58,1.27),Vector4(.235,11.5,-.86,1.14),
		Vector4(.310,13.1,-1.03,1.05),Vector4(.396,14.35,-1.25,.93),
		Vector4(.492,15.1,-1.21,.86),Vector4(.575,15.3,-.92,.80),
		Vector4(.659,14.94,-.25,.72),Vector4(.746,14.1,.91,.66),
		Vector4(.818,13.1,2.23,.62),Vector4(.858,12.42,3.10,.59),
		Vector4(.875,12.1,3.48,.57),Vector4(.897,11.56,3.98,.55),
		Vector4(.913,11.12,4.42,.53),Vector4(.942,10.10,5.20,.49),
		Vector4(.965,8.45,5.74,.43),Vector4(.983,5.82,6.18,.37),
		Vector4(.993,3.27,6.38,.27),Vector4(.999,1.18,6.45,.16)
	]
	const SECTIONS := 16
	var rows: Array[PackedVector3Array] = []
	var normals: Array[PackedVector3Array] = []
	var size_ratio := radius / 64.77
	for profile: Vector4 in PROFILE:
		var r := profile.x * radius
		var chord := profile.y * size_ratio
		var sweep := profile.z * size_ratio
		var x := sqrt(r*r - sweep*sweep)
		var beta := minf(.663, atan(pitch * 25.4 / (TAU * r))) - .043 * pow(profile.x, 4)
		var ring := PackedVector3Array()
		for i in SECTIONS:
			var theta := TAU * float(i) / float(SECTIONS)
			var u := cos(theta)
			var t := profile.w * sin(theta) * (.91 + .36*u)
			var camber := (.041 * chord) * (1.0 - u*u)
			var y := .5 * chord * u * sin(beta) + (t + camber) * cos(beta)
			var z := hand * (sweep - .5 * chord * u * cos(beta) + (t + camber) * sin(beta))
			ring.push_back(Vector3(x,y,z))
		rows.push_back(ring)
	for j in rows.size():
		var n := PackedVector3Array()
		var lower := maxi(j-1,0)
		var upper := mini(j+1,rows.size()-1)
		for i in SECTIONS:
			var across := rows[j][(i+1)%SECTIONS] - rows[j][i-1]
			var outward := rows[upper][i] - rows[lower][i]
			n.push_back(across.cross(outward).normalized() * hand)
		normals.push_back(n)
	for j in rows.size()-1:
		var ink := Color("364542").lerp(_accent, .045 + .065 * float(j) / float(rows.size()))
		if j == 11 or j >= 14:
			ink = _accent
		elif j == 12 or j == 13:
			ink = SOOT
		for i in SECTIONS:
			var k := (i+1) % SECTIONS
			var tone := ink
			if (i == 0 or i == SECTIONS-1) and j < 11:
				tone = ink.lerp(_accent,.14)
			g.smooth_quad(rows[j][i],rows[j][k],rows[j+1][k],rows[j+1][i],
					normals[j][i],normals[j][k],normals[j+1][k],normals[j+1][i],tone,F.GLOSS)
	var tip := (rows[-1][0] + rows[-1][SECTIONS/2]) * .5
	for i in SECTIONS:
		g.tri(tip, rows[-1][i], rows[-1][(i+1)%SECTIONS], X, _accent, F.GLOSS)

func _battery(mah: int, action: bool, dimensions: Vector3) -> ArrayMesh:
	var g := Forge.new()
	var w := dimensions.x * .5
	var h := dimensions.y
	var l := dimensions.z * .5
	var z := 10.0 if action else 0.0
	var floor_y := 15.45
	var upper := floor_y + h
	g.push(Vector3(0,floor_y,z))
	g.box(Vector3(0,-1.61,0),Vector3(w*2.03,3.40,l*1.96),GRAPHITE,F.RUBBER,.75)
	for side: float in SIDES:
		g.box(Vector3(w*side,-1.61,0), Vector3(.78,.75,l*1.86), SOOT,F.RUBBER)
	# Slightly proud molded end caps and pressed seams under the shrink sleeve.
	g.box(Vector3(0,h*.5,0),Vector3(w*2,h,l*2),Color("262d32"),F.SATIN,1.85)
	for side: float in SIDES:
		g.box(Vector3(0,h*.5,(l-1.65)*side),Vector3(w*2+.61,h+.4,4.8),GRAPHITE,F.SATIN,1.28)
		g.box(Vector3(0,h*.5,(l-4.2)*side),Vector3(w*2+.3,h+.25,1.02),SOOT,F.RUBBER,.18)
		for i in 5:
			var y := float(i + 1)*h/6
			g.box(Vector3(0,y,(l+.76)*side),Vector3(w*1.84,.21,.19),SOOT)
	# Central graphics printed inside the two wrap straps.
	g.box(Vector3(0,h+.06,0),Vector3(w*1.85,.19,30.1),SOOT,F.SATIN,.052)
	g.print_on("KILN",Vector3(0,h+.25,2.32),Y,Z,26.6,11.8,WHITE,.15)
	g.print_on("6S    /    %d mAh" % mah,Vector3(0,h+.26,-7.64),Y,Z,25,3.1,_accent)
	for i in 3:
		g.push(Vector3(-10.4+float(i)*3.03,h+.26,11.1),Basis(Y,-.39))
		g.box(Vector3.ZERO,Vector3(1.8,.14,4.48),_accent)
		g.pop()
	g.box(Vector3(5.58,h+.26,11.1),Vector3(15,.13,1.02),_accent)
	# Side capacity panels. Dark print fields and overlaid vector lettering avoid blurry decals.
	for sx: float in SIDES:
		var n := X*sx
		g.box(Vector3((w+.03)*sx,h*.51,0),Vector3(.19,h*.84,30.1),SOOT)
		g.box(Vector3((w+.15)*sx,h*.78,0),Vector3(.14,3.04,26.6),_accent)
		g.print_on("LITHIUM  POLYMER",Vector3((w+.29)*sx,h*.78,0),n,Y,22.3,2.07,DARK)
		g.print_on(str(mah),Vector3((w+.21)*sx,h*.525,0),n,Y,26.4,11.95,WHITE,.13)
		g.print_on("6S    22.2 V",Vector3((w+.20)*sx,h*.28,0),n,Y,24.3,3.72,_accent)
		for i in 7:
			var tab := Vector3((w+.18)*sx,h*.178,-11.1 + float(i)*3.7)
			g.box(tab,Vector3(.16,1.23,2.75),SHELL if i < 3 else COPPER)
	# The nose-facing end stamp is visible over the pilot camera at a front-quarter angle.
	g.box(Vector3(0,h*.5,-l-.94),Vector3(w*1.67,h*.81,.34),SOOT,F.SATIN)
	g.print_on("6S", Vector3(1.65,h*.55,-l-1.2),-Z,Y,16.4,12.1,WHITE,.13)
	g.print_on("KILN    /    %d" % mah, Vector3(0,h*.246,-l-1.22),-Z,Y,22.4,3.05,_accent)
	for i in 2:
		g.push(Vector3(-10.44+float(i)*2.88,h*.55,-l-1.17),Basis(Z,.21))
		g.box(Vector3.ZERO,Vector3(1.54,11.78,.17),_accent)
		g.pop()
	for side: float in SIDES:
		_strap(g, side*(l*.63), w, h, side)
	g.pop()
	_pack_wires(g,z+l,upper,w)
	return g.bake("K5 • %d mAh" % mah)

func _strap(g: Forge, z: float, w: float, h: float, side: float) -> void:
	g.push(Vector3(0,0,z))
	var web := Color("353a3d") if side > 0 else Color("252b30")
	g.box(Vector3(0,h+.93,0),Vector3(2*w+.7,1.85,11.6),web,F.TEXTILE,.48)
	g.box(Vector3(0,-6.12,0),Vector3(2*w+1.5,1.9,11.6),web,F.TEXTILE,.36)
	for sx: float in SIDES:
		g.box(Vector3((w+.86)*sx,(h-4.95)*.5,0),Vector3(1.76,h+7.7,11.6),web,F.TEXTILE,.58)
		# High-contrast bound edges. The weave follows the major plane of the strap.
		for border: float in SIDES:
			var line := _accent if (side < 0 or border > 0) else COPPER
			g.box(Vector3((w+1.76)*sx,(h-4.91)*.5,4.99*border),Vector3(.17,h+6.17,.56),line)
			g.box(Vector3(0,h+1.91,4.99*border),Vector3(w*2,.16,.56),line)
		# Woven short marks down the side, between the seams.
		for i in 3:
			g.push(Vector3((w+1.82)*sx,h*.24+float(i)*2.62,0),Basis(X,.37))
			g.box(Vector3.ZERO,Vector3(.18,1.4,6.73),_accent if side < 0 else SILVER)
			g.pop()
	# Molded rectangular loop and folded free end.
	var x := (w+2.01)*side
	for e: float in SIDES:
		g.box(Vector3(x,h*.74+5.45*e,0),Vector3(3.84,2.34,15.7),SOOT,F.SATIN,.54)
		g.box(Vector3(x,h*.74,6.69*e),Vector3(3.84,10.4,2.31),SOOT,F.SATIN,.54)
	g.box(Vector3(x+.72*side,h*.74,0),Vector3(1.92,8.8,10.7),GRAPHITE,F.TEXTILE,.34)
	g.box(Vector3(x+1.74*side,h*.74,0),Vector3(.2,2.42,8.24),_accent if side < 0 else COPPER)
	# Reinforced patch and readable woven stamp across the top.
	g.box(Vector3(0,h+2.04,0),Vector3(26.05,.46,8.67),_accent if side < 0 else SOOT,F.SATIN,.16)
	g.print_on("KILN   /   K5",Vector3(0,h+2.36,0),Y,Z,21.4,4.34,DARK if side < 0 else WHITE,.13)
	g.pop()

func _pack_wires(g: Forge, back: float, top: float, half_width: float) -> void:
	# Keyed XT60 shell and insulated leads. Route the return near the centerline under the
	# propeller plane, then outward to the ESC. No wires extend through a swept disc.
	const YELLOW := Color("e6a32f")
	var plug := Vector3(14.2,minf(29.5,top-22.0),back+22.0)
	for i in 2:
		var side := float(i)*2.0 - 1.0
		var color := CABLE if i == 0 else RED
		var offset := X*side*3.53
		var inlet := Vector3(4.9+3.1*side,top-7.6,back)
		g.tube(inlet-Z*1.2,inlet+Z*4.8,2.83,SOOT,F.RUBBER,10,2.35)
		g.cable(inlet+Z*3.9,Vector3(inlet.x,top-6.6,back+16.8),plug+offset+Vector3(0,22.7,1.5),
				plug+offset+Y*11.8,2.04,color,F.RUBBER,13,9)
		g.cable(plug+offset-Y*11.1,plug+offset-Vector3(3.9,23.3,3.9),Vector3(6+3.5*side,4,44),
				Vector3(6+3.5*side,-3.6,38),2.04,color,F.RUBBER,12,9)
		g.cable(Vector3(6+3.5*side,-3.6,38),Vector3(6+3.5*side,-9.8,35),
				Vector3(6+3.5*side,-11,33),Vector3(3+3.5*side,-10,18),2.04,color,F.RUBBER,9,9)
	g.push(plug)
	g.box(Vector3(0,3.9,0),Vector3(15.6,10.8,8),YELLOW,F.SATIN,1.05)
	g.box(Vector3(0,-4.4,0),Vector3(15.9,7.8,8.25),YELLOW,F.SATIN,1.02)
	g.box(Vector3(0,-.62,0),Vector3(16.14,.49,8.36),SOOT,F.RUBBER)
	g.box(Vector3(0,8.65,0),Vector3(15.54,6.67,8.7),GRAPHITE,F.RUBBER,.75)
	g.box(Vector3(0,-9.37,0),Vector3(15.54,4.7,8.7),GRAPHITE,F.RUBBER,.72)
	g.print_on("XT60",Vector3(0,2.38,-4.13),-Z,Y,10.3,3.3,SOOT)
	for side: float in SIDES:
		g.box(Vector3(side*5.24,-3.83,-4.21),Vector3(3.15,.57,.25),SOOT)
	g.box(Vector3(5.24,-3.83,-4.21),Vector3(.57,3.15,.25),SOOT)
	g.pop()
	# Six series cells, seven thin balance taps and a tucked, keyed white connector.
	for i in 7:
		var a := Vector3(-13.8+float(i)*1.15,top-8.4,back+.54)
		var end := Vector3(-half_width-1.55,top-13.7+float(i)*1.43,back-4.1)
		g.cable(a,a+Vector3(-4.2,2.2,14.4),end+Vector3(-4.3,.1,12.8),end,
			.52,RED if i == 6 else CABLE,F.RUBBER,10,5)
	g.box(Vector3(-half_width-1.55,top-9.41,back-7.6),Vector3(4.1,12.6,7.23),WHITE,F.SATIN,.62)
	g.box(Vector3(-half_width-3.72,top-9.41,back-7.6),Vector3(1.03,6.65,4.5),SILVER)

func _kit(gps: bool, action: bool, full_cam: bool) -> ArrayMesh:
	var g := Forge.new()
	if gps:
		g.box(Vector3(0,13.5,58.3),Vector3(21,5.4,19.4),SOOT,F.RUBBER,1.06)
		g.box(Vector3(0,16.6,61.5),Vector3(19,1.55,18.5),Color("254a43"),F.BRUSHED,.39)
		g.box(Vector3(0,19.1,61.5),Vector3(15.9,3.6,15.9),Color("e3d8b6"),F.SATIN,.56)
		g.box(Vector3(0,21.1,61.5),Vector3(13,.44,13),Color("b39d77"),F.BRUSHED,.16)
		g.tube(Vector3(1.23,21.32,60.49),Vector3(1.23,21.69,60.49),1.03,GOLD,F.METAL,8)
		g.cable(Vector3(-7,15,57),Vector3(-14,10,51),Vector3(-11,3,42),Vector3(-10,-3,14),1.16,CABLE)
	if action:
		g.box(Vector3(0,14.3,-47.8),Vector3(33.4,4.6,28),SOOT,F.RUBBER,1.35)
		g.box(Vector3(0,20.2,-45.6),Vector3(27.5,8.4,14.32),GRAPHITE,F.RUBBER,1.6)
		if full_cam:
			g.box(Vector3(0,21.8,-51.8),Vector3(56,7.3,19.2),SOOT,F.RUBBER,1.6)
		g.push(Vector3(0,42.4,-58.7) if full_cam else Vector3(0,37.2,-51.8),Basis(X,deg_to_rad(21.0)))
		if full_cam:
			g.box(Vector3(0,0,2.25),Vector3(68,47,28.5),SOOT,F.RUBBER,3.34)
			g.box(Vector3(0,0,16.9),Vector3(60.8,40.3,1.04),DARK,F.GLOSS,.31)
			g.box(Vector3(24.88,-.7,-12.17),Vector3(1.34,32,.79),_accent,F.SATIN)
			g.tube(Vector3(-14.4,23.42,2),Vector3(-14.4,24.7,2),5.4,RED,F.SATIN,16)
		g.box(Vector3.ZERO,Vector3(48.3,35.75,22.7),SOOT,F.SATIN,2.74)
		g.box(Vector3(0,0,-10.6),Vector3(47.6,34.7,3.15),GRAPHITE,F.RUBBER,.85)
		g.box(Vector3(-9.64,2.2,-12.3),Vector3(24.7,24.7,5.45),DARK,F.BRUSHED,1.12)
		var lens := Vector3(-9.64,2.2,-15.04)
		g.tube(lens,lens-Z*2.1,11.5,SHELL,F.METAL,28,10.74)
		g.tube(lens-Z*2.1,lens-Z*2.67,10.73,DARK,F.RUBBER,28)
		g.lens(lens-Z*2.71,-Z,9.54)
		g.box(Vector3(12.6,4.7,-12.41),Vector3(16.25,13.53,.82),DARK,F.GLOSS,.25)
		g.print_on("4K",Vector3(12.6,5.23,-12.91),-Z,Y,9.34,4.68,WHITE)
		g.tube(Vector3(17.8,-6.1,-12.23),Vector3(17.8,-6.1,-12.58),.82,_accent,F.LED,8)
		g.print_on("KILN",Vector3(11.54,-11.35,-12.36),-Z,Y,13.52,5.3,WHITE,.14)
		g.tube(Vector3(-11.7,17.84,.18),Vector3(-11.7,18.96,.18),4.93,RED,F.SATIN,16)
		g.box(Vector3(0,0,11.35),Vector3(43.5,30.9,.76),DARK,F.GLOSS,.18)
		for side: float in SIDES:
			g.box(Vector3(side*23.79,-1.34,0),Vector3(3.47,35.15,10.74),GRAPHITE,F.RUBBER,1.03)
			g.box(Vector3(side*24.43,1.08,0),Vector3(2.66,16.28,5.28),_accent,F.SATIN,.61)
		g.pop()
	return g.bake("K5 • camera and GPS kit")
