extends SceneTree
## Exercise the real hangar event routing without booting a map or loading pilot data.
class Fixture extends "res://Main.gd":
	func _ready():
		set_process(false)
		deck = Deck.new()
		add_child(deck)
		deck.visible = false
		page = "home"
		auto_mode = true

func _initialize():
	run.call_deferred()

func press(host, code: int, fixture := true):
	var event := InputEventKey.new()
	event.keycode = code
	event.pressed = true
	if fixture:
		event.set_meta("kiln_fixture", true)
	host._input(event)
	event.pressed = false
	host._input(event)

func run():
	var host := Fixture.new()
	root.add_child(host)
	press(host, KEY_Y, false)
	if host.whoop_room != null:
		quit(1)
		return
	press(host, KEY_Y)
	if not host.whoop_room:
		quit(1)
		return
	press(host, KEY_2)
	if host.whoop_room.craft != 1:
		quit(1)
		return
	press(host, KEY_M)
	if not host.whoop_room.manual or host.page != "home":
		quit(1)
		return
	press(host, KEY_ESCAPE)
	await process_frame
	if host.whoop_room != null or host.page != "home":
		quit(1)
		return
	host.action("whoop")
	if not host.whoop_room or host.whoop_room.manual:
		quit(1)
		return
	press(host, KEY_ESCAPE)
	print("WHOOP hangar fixture guard, shortcut, size, exit and button action passed")
	quit(0)
