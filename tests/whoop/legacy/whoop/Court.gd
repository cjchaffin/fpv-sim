extends Node3D
## A compact out-and-back course, independent of location saves and map assets.

const GATES = [
	Vector3(-1.4, 1.1, 1.7), Vector3(-0.9, 1.55, -1.9),
	Vector3(1.4, 1.15, -1.9), Vector3(1.0, 0.8, 1.7),
]
const HALF = 0.55
var frames: Array[StandardMaterial3D] = []

func crossed(index: int, start: Vector3, end: Vector3, radius: float) -> bool:
	var center: Vector3 = GATES[index]
	var sign_z := -1.0 if index < 2 else 1.0
	if (start.z - center.z) * sign_z >= 0 or (end.z - center.z) * sign_z < 0:
		return false
	var offset := start.lerp(end, inverse_lerp(start.z, end.z, center.z)) - center
	return maxf(absf(offset.x), absf(offset.y)) + radius < HALF

func highlight(index: int):
	for i in frames.size():
		frames[i].albedo_color = Color("62ffcd" if i == index else "ef8844")
		frames[i].emission_enabled = i == index
		frames[i].emission = Color("32ac83")

func paint(hex: String) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(hex)
	return material

func box(at: Vector3, size: Vector3, material: Material, solid := true):
	var block := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	block.mesh = mesh
	block.material_override = material
	block.position = at
	add_child(block)
	if solid:
		var wall := StaticBody3D.new()
		var shape := CollisionShape3D.new()
		var bounds := BoxShape3D.new()
		bounds.size = size
		shape.shape = bounds
		block.add_child(wall)
		wall.add_child(shape)

func _ready():
	var environment := WorldEnvironment.new()
	environment.environment = Environment.new()
	environment.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.environment.ambient_light_color = Color("d3e5ff")
	environment.environment.ambient_light_energy = 0.68
	add_child(environment)
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-54, -30, 0)
	add_child(light)
	var slate := paint("283946")
	var panel := paint("486173")
	var stripe := paint("c69868")
	box(Vector3(0,-0.05,0), Vector3(8,0.1,10), slate)
	box(Vector3(0,3.05,0), Vector3(8,0.1,10), panel)
	for side in [-1, 1]:
		box(Vector3(side*4.05,1.5,0), Vector3(0.1,3,10), panel)
		box(Vector3(0,1.5,side*5.05), Vector3(8,3,0.1), slate)
		box(Vector3(0,1,side*4.995), Vector3(8,0.01,0.01), stripe, false)
		for n in range(-4,5):
			box(Vector3(side*3.99,1.5,n), Vector3(0.02,3,0.06), slate, false)
			box(Vector3(side*1.4,0.001,n), Vector3(0.04,0.002,0.55), stripe, false)
	for x in range(-3,4):
		box(Vector3(x,0.001,0), Vector3(0.012,0.002,10), panel, false)
		box(Vector3(x,1.5,-4.99), Vector3(0.04,3,0.02), panel, false)
		box(Vector3(x,1.5,4.99), Vector3(0.04,3,0.02), stripe, false)
	for center in GATES:
		var frame := paint("ef8844")
		frames.append(frame)
		for side in [-1, 1]:
			box(center + Vector3(side*0.59,0,0), Vector3(0.08,1.26,0.08), frame)
			box(center + Vector3(0,side*0.59,0), Vector3(1.1,0.08,0.08), frame)
			var height: float = center.y - 0.63
			box(Vector3(center.x + side*0.59,height/2,center.z), Vector3(0.06,height,0.06), panel)
		box(Vector3(center.x,0.003,center.z), Vector3(1.26,0.006,0.08), frame, false)
