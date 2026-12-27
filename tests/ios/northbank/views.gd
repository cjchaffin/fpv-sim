extends SceneTree
## External GPU review only. Set KILN_SHOTS to an empty scratch directory.
var host
var dest: String
var errors := 0

func _init():
	call_deferred("run")

func shot(tag: String):
	for i in 3:
		await RenderingServer.frame_post_draw
	var frame := root.get_texture().get_image()
	if not frame or frame.is_empty() or frame.save_png(dest.path_join(tag+".png")) != OK:
		printerr("Missing frame ",tag)
		errors += 1
		return
	print("VIEW ",tag," ",frame.get_size()," calls ",int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))," primitives ",int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))

func run():
	dest = OS.get_environment("KILN_SHOTS")
	if not DirAccess.dir_exists_absolute(dest):
		quit(2)
		return
	host = load("res://main.tscn").instantiate()
	root.add_child(host)
	await process_frame
	if not host.initialized:
		printerr(host.status)
		quit(3)
		return
	host.set_process(false)
	await shot("menu")
	var area: Rect2 = host.sticks.bounds
	print("LAYOUT safe ",area," pads ",host.pads.get_global_rect()," menu ",host.menu.get_global_rect()," scale ",root.scaling_3d_scale)
	host.pads.previous.pressed.emit()
	await shot("menu_dispatch")
	host.pads.next.pressed.emit()
	host.begin_radio()
	await shot("hud")
	host.hud.hide()
	for i in host.site.meta.pads.size():
		host.open_radio()
		if not host.site.select(host.pilot,i):
			errors += 1
		host.restart()
		await shot("pad_%02d"%(i+1))
	for p in host.site.meta.views:
		if OS.get_environment("KILN_BRIEF")=="1" and p[0] not in ["hero","hall","exit","overview","north_dive","dispatch_court","switch_gate"]:
			continue
		host.camera.fov = p[7]
		host.camera.look_at_from_position(host.site.point(p,1),host.site.point(p,4))
		await shot(p[0])
	print("VIEW_CHECK failures=",errors)
	quit(errors)
