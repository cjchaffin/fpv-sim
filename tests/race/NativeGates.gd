extends SceneTree
## Exercise KilnCore's active collision tree with a synthetic course.
## Run headless against a staged project in a disposable profile.

const World := preload("res://site/World.gd")
const Course := preload("res://race/Course.gd")
const Gates := preload("res://race/GateRenderer.gd")
var core := KilnCore.new()
var checks := 0
var failed := 0

func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failed += 1
		printerr("GATE_FAIL ", label)

func sweep(point: Vector3, direction: Vector3, hit: bool, label: String) -> void:
	for sign_value in [-1., 1.]:
		var offset: Vector3 = direction * sign_value * 3.
		for radius in [0., .073]:
			var t := core.sweep(point - offset, point + offset, radius)
			check((t >= 0. and t <= 1.) if hit else t < 0., label)

func drop() -> Dictionary:
	core.reset(Vector3(0., 8.5, 40.), 0.)
	for i in 65:
		core.tick(.01, Vector4.ZERO, false, false)
	return core.telemetry()

func _initialize() -> void:
	var world := World.new()
	var floor_vertices := PackedVector3Array([
		Vector3(-50, 0, -50), Vector3(-50, 0, 50),
		Vector3(50, 0, 50), Vector3(50, 0, -50)])
	world._base_solids = [{"pos":floor_vertices, "idx":PackedInt32Array([0,1,2,0,2,3]), "solid":6}]
	var arch := Vector3(0,5,40)
	var dive := Vector3(0,12,0)
	var flag := Vector3(36,5,0)
	var course = Course.from_dict({
		"schema_version":1, "id":"custom.northbank.native.v1",
		"name":"Native contacts", "map":"Northbank", "location":0,
		"pad_id":"apron", "laps":1, "closed":true, "gates":[
			Course.make_gate(0, arch, 0., "standard"),
			Course.make_gate(1, dive, 0., "dive", -45.),
			Course.make_gate(2, flag, 135., "flag")]})
	check(course.is_valid(), "valid fixture")
	core.configure({})
	check(world.rebuild_collision(core, Gates.build_collision_surfaces(course)) > 2, "install geometry")
	sweep(arch, Vector3.FORWARD, false, "arch opening")
	for side in [-3., 3.]:
		sweep(arch + Vector3.RIGHT * side, Vector3.FORWARD, true, "arch post")
	var bar := arch + Vector3.UP * 2.4
	sweep(bar, Vector3.FORWARD, true, "crossbar")
	var basis := Course.gate_basis(course.gates[1])
	sweep(dive, basis.forward, false, "dive opening")
	sweep(dive + basis.right * 3.2, basis.forward, true, "angled rail")
	var mast := Course.gate_basis(course.gates[2])
	sweep(flag, mast.forward, true, "flag pole")
	sweep(flag + mast.right * 2.5, mast.forward, false, "turn clearance")
	var contact := drop()
	check(contact.contacts > 0 and contact.peak > 1. and contact.drops == 0, "native crossbar impact")
	check(world.rebuild_collision(core, [{"pos":floor_vertices, "idx":PackedInt32Array([0,1,99])}]) == -1, "reject invalid index")
	sweep(bar, Vector3.FORWARD, true, "failed edit retains previous course")
	check(world.rebuild_collision(core) == 2, "restore ground")
	sweep(bar, Vector3.FORWARD, false, "crossbar removed")
	sweep(flag, mast.forward, false, "flag removed")
	var clear := drop()
	check(clear.contacts == 0 and clear.peak == 0. and clear.p.y < bar.y, "identical drop clears old gate")
	sweep(Vector3.ZERO, Vector3.UP, true, "base floor retained")
	world.free()
	print("NATIVE_GATES ", checks, " checks, ", failed, " failed, impact ", contact.peak)
	quit(1 if failed else 0)
