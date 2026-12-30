extends RefCounted
# Exercise the actual scene through its event handler. Requires the flight extension.
var scene
var failures := 0

func check(ok: bool, label: String):
	if not ok:
		failures += 1
		printerr("PRACTICE_FAIL ",label)

func finger(id: int, point: Vector2, down := true, cancel := false):
	var e := InputEventScreenTouch.new()
	e.index = id
	e.position = point
	e.pressed = down
	e.canceled = cancel
	scene._input(e)

func tap(i: int):
	var point = scene.sticks.buttons[i].get_center()
	finger(25,point)
	finger(25,point,false)

func simulate(count: int):
	for i in count:
		scene.last = Time.get_ticks_usec()-10000
		scene._process(.01)

func run(host) -> bool:
	scene = host
	var s = scene.sticks
	check(s.paused and not s.armed,"cold menu")
	tap(2)
	tap(0)
	check(not s.armed,"early arm")
	simulate(35)
	tap(0)
	simulate(18)
	check(s.armed and scene.status.begins_with("ARMED"),"firmware armed")
	finger(1,s.centers[0]+Vector2.DOWN*s.radius*.1)
	finger(2,s.centers[1])
	simulate(45)
	check(scene.pose.y > .2,"climb")
	finger(2,s.centers[1],false,true)
	check(s.paused and not s.armed and s.axes == Vector4.ZERO,"cancel in flight")
	simulate(35)
	tap(0)
	check(scene.elapsed == 0 and not s.ready and not s.armed,"cancel holds simulation")
	tap(2)
	var drag := InputEventScreenDrag.new()
	drag.index = 1
	drag.position = s.centers[0] + Vector2.UP*s.radius
	scene._input(drag)
	tap(0)
	check(not s.paused and not s.armed and s.axes == Vector4.ZERO,"resume ignores stale finger")
	simulate(35)
	tap(0)
	simulate(18)
	check(s.armed and scene.status.begins_with("ARMED"),"warm re-arm")
	tap(2)
	check(s.paused and not s.armed and not s.ready,"pause interlock")
	tap(2)
	simulate(35)
	tap(0)
	tap(1)
	check(not s.armed and not s.ready,"reset")
	print("PRACTICE failures=",failures)
	tap(2)
	scene = null
	return failures == 0
