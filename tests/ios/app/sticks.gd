extends RefCounted

var bounds := Rect2()
var centers := [Vector2.ZERO, Vector2.ZERO]
var radius := 1.0
var owners := [-1, -1]
var axes := Vector4.ZERO
var armed := false
var paused := true
var ready := false
var buttons := []

func stop():
	owners = [-1, -1]
	axes = Vector4.ZERO
	armed = false
	ready = false

func layout(area: Rect2):
	stop()
	bounds = area
	radius = minf(area.size.y * .205, area.size.x * .14)
	var edge := Vector2.ONE * radius * 1.22
	centers[0] = Vector2(area.position.x + edge.x, area.end.y - edge.y)
	centers[1] = area.end - edge
	buttons.clear()
	var size := Vector2(area.size.x * .14, area.size.y * .14)
	for i in 3:
		buttons.append(Rect2(Vector2(area.get_center().x + (i - 1.5) * size.x, area.position.y), size))

func touch(id: int, pos: Vector2, down: bool, cancelled := false) -> String:
	if cancelled:
		paused = true
		stop()
		return "cancel"
	if not down:
		var side := owners.find(id)
		if side >= 0:
			owners[side] = -1
			if side == 0:
				axes.z = 0
				axes.w = 0
			else:
				axes.x = 0
				axes.y = 0
		return ""
	if not bounds.has_point(pos) or owners.has(id):
		return ""
	for i in 3:
		if buttons[i].has_point(pos):
			if i == 0:
				if armed:
					stop()
					return "disarm"
				if ready and not paused and axes.length() < .03:
					armed = true
			elif i == 1:
				stop()
				return "reset"
			else:
				stop()
				paused = not paused
				return "pause"
			return ""
	if not paused:
		for i in 2:
			if owners[i] < 0 and centers[i].distance_to(pos) <= radius * 1.2:
				owners[i] = id
				drag(id, pos)
				break
	return ""

func drag(id: int, pos: Vector2):
	var i := owners.find(id)
	if i == -1:
		return
	var v := ((pos - Vector2(centers[i])) / radius).clamp(-Vector2.ONE, Vector2.ONE)
	if i == 0:
		axes.z = v.x
		axes.w = (1.0 - v.y) * .5
	else:
		axes.x = v.x
		axes.y = -v.y
