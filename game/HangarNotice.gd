extends Control
## Does not mount the hangar, bind inputs, or open the controller.
const Deck=preload("res://Deck.gd")
var reason=""
var section="HANGAR"

func present(why,area="HANGAR"):
	reason=why
	section=area
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	resized.connect(queue_redraw)
	queue_redraw()

func close_box():
	return Rect2(size*.5+Vector2(-340,75),Vector2(240,56))

func _draw():
	draw_rect(Rect2(Vector2.ZERO,size),Deck.INK)
	var origin=size*.5-Vector2(340,95)
	draw_rect(Rect2(origin,Vector2(47,5)),Deck.LIME)
	draw_string(Deck.TITLE,origin+Vector2(-2,66),"KILN FPV    /    "+section,HORIZONTAL_ALIGNMENT_LEFT,-1,49,Deck.WHITE)
	draw_multiline_string(Deck.BODY,origin+Vector2(0,114),reason,HORIZONTAL_ALIGNMENT_LEFT,668.,23,3,Deck.MUTED)
	var box=close_box()
	draw_rect(box,Deck.LIME if box.has_point(get_local_mouse_position()) else Deck.WHITE)
	draw_string(Deck.BOLD,box.position+Vector2(0,36),"Close   /   Esc",HORIZONTAL_ALIGNMENT_CENTER,box.size.x,22,Deck.INK)

func _input(event):
	if event is InputEventMouseMotion:queue_redraw()
	if event is InputEventMouseButton and event.button_index==MOUSE_BUTTON_LEFT and event.pressed and close_box().has_point(event.position):
		get_tree().quit()
	if event is InputEventKey and event.pressed and event.keycode in [KEY_ESCAPE,KEY_ENTER,KEY_KP_ENTER]:
		get_tree().quit()
