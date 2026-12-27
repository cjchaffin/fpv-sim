extends SceneTree
## Packaged scene checks on a real renderer. Use synthetic events and a fresh profile.
const SAFE := [
	Rect2(8,8,651,359), Rect2(44,8,724,338), Rect2(64,8,724,361),
	Rect2(8,8,1318,734), Rect2(144,8,2148,1050), Rect2(177,8,2202,1108),
	Rect2(177,8,2442,1219)]
var host
var checks := 0
var failures := 0

func _init():
	call_deferred("run")

func check(ok: bool, why: String):
	checks += 1
	if not ok:
		printerr("ACCEPT_FAIL ",why)
		failures += 1

func placements():
	# Exercise seven synthetic landscape content rectangles, including
	# left and right notches. They do not claim real-device safe-area data.
	for area in SAFE:
		host.sticks.layout(area)
		host.menu.arrange(area)
		host.pads.arrange(area)
		host.menu.mapping.text = "ARM CH16 INV"
		host.menu.capture.text = "CAL CONFIRM"
		for i in 3:
			await process_frame
		var menu: Rect2 = host.menu.get_global_rect()
		var selector: Rect2 = host.pads.get_global_rect()
		var box: Rect2 = area.grow(1.)
		check(box.encloses(menu),"radio layout "+str([area,menu]))
		check(box.encloses(selector) and not selector.intersects(menu),"selector separation "+str(area))
		var fields := []
		for row in host.menu.get_children():
			if row is HBoxContainer:
				fields.append_array(row.get_children())
		fields.append_array([host.pads.previous,host.pads.next])
		for i in fields.size():
			var control: Control = fields[i]
			var target := control.get_global_rect()
			check(box.encloses(target) and target.size.y>=36.,"button "+str([area,target]))
			for j in i:
				check(not target.intersects(fields[j].get_global_rect()),"overlapping touch areas")
		var fs := maxi(13,int(host.sticks.radius*.19))
		var title: Label = host.pads.title
		for i in host.site.meta.pads.size():
			var label: String = host.site.meta.pads[i][1].to_upper()
			var heading := "%02d    /    %s" % [i+1,label]
			var width := title.get_theme_font("font").get_string_size(heading,HORIZONTAL_ALIGNMENT_LEFT,
				-1,title.get_theme_font_size("font_size")).x
			check(width<=title.size.x,"pad title "+str([area,heading,width,title.size.x]))
			var ident := "%02d    %s" % [i+1,label]
			var right: float = area.position.x+fs*.45+ThemeDB.fallback_font.get_string_size(
				ident,HORIZONTAL_ALIGNMENT_LEFT,-1,fs).x
			check(right<host.sticks.buttons[0].position.x-2,"HUD stop separation "+str([area,ident,right]))
		print("LAYOUT ",area," minimum ",host.menu.get_combined_minimum_size())
	host.menu.refresh()
	host.layout()

func quality():
	var view := SubViewport.new()
	var tune = preload("res://quality.gd").new()
	tune.configure(view,Vector2(2556,1179))
	var top := view.scaling_3d_scale
	check(absf(top-.65173)<.0001,"mobile resolution budget")
	for i in 120:
		tune.sample(view,20000 if i<17 else 16667)
	check(view.scaling_3d_scale==top and tune.drops==0,"ignore isolated jitter")
	for i in 120:
		tune.sample(view,20000 if i<18 else 16667)
	check(is_equal_approx(view.scaling_3d_scale,top*.90) and tune.drops==1,"sustained pressure")
	for i in 1200:
		tune.sample(view,36000)
	check(is_equal_approx(view.scaling_3d_scale,tune.floor_scale) and tune.drops==3,"bounded scale")
	tune.configure(view,Vector2(1334,750))
	check(view.scaling_3d_scale==1.,"small screen native resolution")
	view.free()

func recovery():
	host.open_radio()
	host.change_pad(5-host.site.pad_index)
	var pad: Vector3 = host.pose
	var q: Quaternion = host.camera.quaternion
	for point in [Vector3(256,5,0),Vector3(-256,8,0),Vector3(0,5,256),Vector3(0,5,-256),
			Vector3(0,184,0),Vector3(0,-5,0),Vector3(NAN,2.,2.)]:
		# Present a fabricated out-of-bounds result at the display boundary.
		# No aircraft pose or velocity is injected into the controller.
		host.present([point])
		check(host.pose==pad and host.site.pad_index==5 and host.camera.quaternion.is_equal_approx(q),
			"return to selected roof pad")
		check(host.warning.contains("Returned") and not host.sticks.armed and not host.rx.radio_ready,
			"boundary clears arm state")
	host.menu.get_child(1).get_child(3).pressed.emit()
	check(not host.menu.visible and not host.use_radio,"enter touch mode")
	var sample = preload("res://check.gd").new()
	sample.scene = host
	sample.tap(2)
	sample.simulate(45)
	sample.tap(0)
	sample.simulate(20)
	check(host.sticks.armed and host.status.begins_with("ARMED"),"armed via touch input")
	host.change_pad(1)
	check(host.site.pad_index==5,"no pad changes in flight")
	host.last = Time.get_ticks_usec()-101000
	host._process(.101)
	check(host.sticks.paused and not host.sticks.armed and not host.sticks.ready and host.pose==pad,
		"overrun interrupts an armed flight")
	sample.scene = null
	host.open_radio()
	host._notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	host._notification(Node.NOTIFICATION_APPLICATION_RESUMED)
	check(host.menu.visible and host.sticks.paused and not host.sticks.armed and host.pose==pad,
		"focus recovery")

func run():
	host=load("res://main.tscn").instantiate()
	root.add_child(host)
	host.set_process(false)
	if not host.initialized or DisplayServer.get_name()=="headless":
		quit(2)
		return
	host.menu.test_only=true
	host.open_radio()
	await placements()
	quality()
	recovery()
	print("NB_ACCEPT checks=",checks," failures=",failures)
	quit(mini(failures,99))
