extends RefCounted

static func capture(root,site,cam):
	var folder=OS.get_environment("KILN_SHOTS")
	if folder=="":
		return
	DirAccess.make_dir_recursive_absolute(folder)
	for mark in site.meta.views:
		cam.global_position=site.point(mark,1)
		cam.look_at(site.point(mark,4))
		cam.fov=mark[7]
		await grab(root,folder,mark[0])
	var quad=preload("res://aircraft/Quad.gd").new()
	root.add_child(quad)
	quad.build({})
	quad.position=Vector3(0,32,48)
	cam.near=.004
	cam.position=quad.position+Vector3(.23,.18,-.36)
	cam.look_at(quad.position+Vector3.UP*.01)
	cam.fov=34.
	await grab(root,folder,"quad")
	quad.queue_free()

static func models(root,site,cam):
	var parts=preload("res://catalog/Catalog.gd")
	var selected=parts.defaults()
	for option in [["frame","light215"],["prop","p5140"],["antenna","long"],["gps","gnss"],["action_cam","full"]]:
		selected=parts.change(selected,option[0],option[1])
	var quad=preload("res://aircraft/Quad.gd").new()
	root.add_child(quad)
	quad.build(parts.spec(selected))
	quad.position=Vector3(0,32,48)
	cam.near=.002
	cam.fov=32.
	for item in [["nose",Vector3(.234,.16,-.345)],["tail",Vector3(-.29,.16,.30)],["plan",Vector3(0,.602,-.018)],["side",Vector3(.38,.046,-.025)]]:
		cam.position=quad.position+item[1]
		cam.look_at(quad.position+Vector3.UP*.022)
		await grab(root,root.out_dir,"build-"+item[0])
	quad.queue_free()

static func grab(root,folder,tag):
	for i in 6:
		await root.get_tree().process_frame
	await RenderingServer.frame_post_draw
	var image=root.get_viewport().get_texture().get_image()
	var code=image.save_png(folder.path_join(tag+".png"))
	print("SHOT ",tag," ",image.get_size()," ",code)
