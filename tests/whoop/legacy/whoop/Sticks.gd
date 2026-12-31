extends Control
## Room-only virtual sticks. Drag either pad and use keys for the other pair.
const RADIUS := 78.0
const NEUTRAL := Vector4(0, 0, 0, 0.5)
var active := -1
var drag := Vector2.ZERO
var shown := NEUTRAL

func center(side: int) -> Vector2:
	return Vector2(135 if side == 0 else size.x - 135, size.y - 158)

func clear():
	active = -1
	drag = Vector2.ZERO
	shown = NEUTRAL
	queue_redraw()

func pointer(event: InputEvent):
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if not event.pressed:
			clear()
			return
		for side in 2:
			if event.position.distance_to(center(side)) <= RADIUS:
				active = side
	elif not event is InputEventMouseMotion:
		return
	if active >= 0:
		drag = ((event.position - center(active)) / RADIUS).limit_length()

# Same Vector4 order as Main._keyboard. No hardware sampling.
func sample(keys: Vector4) -> Vector4:
	if active == 0:
		keys.z = drag.x
		keys.w = (1.0 - drag.y) * 0.5
	elif active == 1:
		keys.x = drag.x
		keys.y = -drag.y
	if keys != shown:
		shown = keys
		queue_redraw()
	return keys

func _draw():
	for side in 2:
		var c := center(side)
		var offset := Vector2(shown.z, 1.0 - shown.w * 2.0) if side == 0 else Vector2(shown.x, -shown.y)
		draw_circle(c, RADIUS, Color("14232ca0"))
		draw_arc(c, RADIUS, 0, TAU, 64, Color("fff1dd"), 2, true)
		for axis in [Vector2.RIGHT, Vector2.UP]:
			draw_line(c - axis * RADIUS, c + axis * RADIUS, Color("fff1dd70"), 1.5)
		draw_circle(c + offset.limit_length() * RADIUS, 10, Color("62ffcd"))
		var caption := "YAW / LIFT" if side == 0 else "ROLL / PITCH"
		draw_string(ThemeDB.fallback_font, c + Vector2(-100, -91), caption, HORIZONTAL_ALIGNMENT_CENTER, 200, 18)
