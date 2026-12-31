extends SceneTree
## Optional combined check with #24 and its baked Hearth.site in an isolated project.
## Read the actual mesh and collision batches. Native probes and GPU lighting are
## outside this fixture, which tests the room's separate Godot contacts only.
class SceneData extends "res://site/World.gd":
	func _valid_meta(data) -> bool:
		if not super._valid_meta(data):
			return false
		data.tests = []
		return true
	func _pad_clear(_core, _pad) -> bool:
		return true
	func read_lighting():
		return true
	func material(_key: String):
		return StandardMaterial3D.new()
	func lighting():
		add_child(WorldEnvironment.new())
		add_child(DirectionalLight3D.new())

class GeometryOnly:
	func vertex_data(_normal, _uv, _col, _n):
		return true
	func surface(_pos, _idx, _solid):
		return true
	func bake():
		return 1

class Host extends "res://Main.gd":
	func _ready():
		set_process(false)
		auto_mode = true
		deck = Deck.new()
		add_child(deck)
		deck.visible = false
		page = "home"

var failures := 0

func check(ok: bool, message: String):
	if not ok:
		failures += 1
		printerr("INDOOR_FAIL ", message)

func key(host, code: int, down := true):
	var event := InputEventKey.new()
	event.keycode = code
	event.pressed = down
	event.set_meta("kiln_fixture", true)
	host._input(event)

func _initialize():
	run.call_deferred()

func run():
	var host := Host.new()
	root.add_child(host)
	host.site = SceneData.new()
	host.add_child(host.site)
	host.location = host.World.KEYS.find("Hearth")
	host.site.location = host.location
	if host.location < 0 or not host.site._load_site(GeometryOnly.new(), true):
		printerr("Stage Hearth from #24 with its baked geometry first")
		quit(1)
		return
	var original: int = host.site.get_child_count()
	for index in host.site.meta.pads.size():
		host.pad_index = index
		key(host, KEY_Y)
		var room = host.whoop_room
		room.set_physics_process(false)
		key(host, KEY_H)
		await physics_frame
		await physics_frame
		check(room.house and not room.court.is_inside_tree(), "isolated house")
		check(room.indoor.pad_name == host.site.meta.pads[index][1], "selected pad")
		check(room.indoor.get_child_count() >= host.site.batches, "copied mesh instances")
		var start: Vector3 = room.body.position
		key(host, KEY_W)
		for tick in 12:
			room._physics_process(1.0 / 60)
		check(room.body.position.distance_to(start) > 0.1 and room.contacts == 0, "clear start %d" % index)
		key(host, KEY_W, false)
		key(host, KEY_CTRL)
		for tick in 100:
			room._physics_process(1.0 / 60)
		check(room.contacts > 0 and room.body.position.y > 0, "floor contact %d" % index)
		key(host, KEY_CTRL, false)
		key(host, KEY_R)
		check(room.body.position == start and not room.running, "pad retry")
		key(host, KEY_H)
		check(not room.house and room.body.position == room.START, "back to gates")
		if index == 0:
			key(host, KEY_H)
		key(host, KEY_ESCAPE)
		await process_frame
		check(host.site.get_child_count() == original and host.pad_index == index, "hangar preserved")
	print("INDOOR pads=",host.site.meta.pads.size()," failures=",failures)
	quit(int(failures > 0))
