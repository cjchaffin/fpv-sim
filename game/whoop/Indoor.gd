extends Node3D
## Read only the already loaded Hearth scene. The native map and collision
## tree stay with the hangar. All practice contacts live in our SubViewport.
var start: Vector3
var heading: float
var pad_name: String

func prepare(site, index: int) -> bool:
	if not site or not site.meta.has("pads") or index < 0 or index >= site.meta.pads.size():
		return false
	var pad: Array = site.meta.pads[index]
	if not str(pad[0]).begins_with("Hearth/") or site._base_solids.is_empty():
		return false
	start = site.point(pad, 2) + Vector3.UP * 0.9
	heading = -deg_to_rad(pad[5])
	pad_name = pad[1]
	var faces := PackedVector3Array()
	for batch in site._base_solids:
		for i in batch.idx:
			faces.append(batch.pos[i])
	if faces.is_empty():
		return false
	var geometry := ConcavePolygonShape3D.new()
	geometry.backface_collision = true
	geometry.set_faces(faces)
	var wall := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = geometry
	wall.add_child(shape)
	add_child(wall)
	var meshes := 0
	for child in site.get_children():
		if child is MeshInstance3D:
			var view := MeshInstance3D.new()
			view.mesh = child.mesh
			view.transform = child.transform
			view.cast_shadow = child.cast_shadow
			add_child(view)
			meshes += 1
		elif child is WorldEnvironment or child is Light3D:
			add_child(child.duplicate(0))
	return meshes > 0
