extends SceneTree

var s = preload("res://sticks.gd").new()
var failures := 0

func check(ok: bool, label: String):
	if not ok:
		printerr(label)
		failures += 1

func _init():
	for area in [Rect2(40,10,840,380), Rect2(90,20,2200,1010)]:
		s.layout(area)
		var arm = s.buttons[0].get_center()
		var menu = s.buttons[2].get_center()
		s.touch(3,menu,true)
		s.touch(4,arm,true)
		check(not s.armed,"startup hold")
		s.ready = true
		s.touch(7,s.centers[0],true)
		s.touch(4,arm,true)
		check(not s.armed,"high throttle")
		s.drag(7,s.centers[0]+Vector2.DOWN*s.radius)
		s.touch(4,arm,true)
		check(s.armed,"low throttle arm")
		s.touch(13,s.centers[1],true)
		s.drag(7,s.centers[0]+Vector2(-1,-1)*s.radius)
		s.drag(13,s.centers[1]+Vector2(1,-1)*s.radius)
		s.touch(2,s.centers[0],true)
		check(s.axes.is_equal_approx(Vector4(1,1,-1,1)),"independent fingers")
		s.touch(13,Vector2.ZERO,false)
		check(s.axes.is_equal_approx(Vector4(0,0,-1,1)),"release centers pitch and roll")
		s.touch(13,s.centers[1],true)
		check(s.touch(7,Vector2.ZERO,false,true) == "cancel","cancel requests restart")
		check(not s.armed and s.axes == Vector4.ZERO and not s.ready,"cancel")
		s.drag(7,Vector2.ZERO)
		s.drag(13,Vector2.ZERO)
		check(s.axes == Vector4.ZERO and s.owners == [-1,-1],"orphan drags")
		s.touch(8,s.centers[0],true)
		s.touch(9,arm,true)
		check(s.paused and not s.armed and s.axes == Vector4.ZERO,"cancel waits for FLY")
		s.touch(11,menu,true)
		s.drag(8,Vector2.ZERO)
		s.touch(9,arm,true)
		check(not s.paused and not s.armed and s.axes == Vector4.ZERO,"fresh input required")
		s.ready = true
		s.touch(9,arm,true)
		check(s.touch(10,arm,true) == "disarm" and not s.armed,"disarm")
		s.touch(11,menu,true)
		check(s.paused and not s.ready,"pause")
	print("GESTURES failures=",failures)
	quit(failures)
