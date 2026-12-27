extends SceneTree
## Run on a windowed rendering backend. Exercises touch-to-mouse routing.
var h
var d
var n := 0
var failed := 0
func _init():
	call_deferred("run")
func send(at: Vector2,down: bool):
	var touch := InputEventScreenTouch.new()
	touch.index=0
	touch.pressed=down
	touch.position=at
	Input.parse_input_event(touch)
	Input.flush_buffered_events()
func tap(at: Vector2):
	send(at,true)
	await process_frame
	send(at,false)
	await process_frame
	await process_frame
	n+=1
func press(key: String):
	if not d.widgets.has(key):
		print("NO WIDGET ",key," current ",d.tab)
		quit(6)
		await process_frame
		return
	await tap(d.widgets[key].get_global_rect().get_center())
func check(ok: bool,why: String):
	if not ok:
		failed+=1
		printerr("NB4_TAP_FAIL ",why," ",d.tab)
func run():
	h=load("res://main.tscn").instantiate()
	root.add_child(h)
	d=h.deck
	h.set_process(false)
	h.menu.test_only = true
	await process_frame
	await process_frame
	for k in ["aircraft","view","wind","practice","race","home"]:
		await press("tab_"+k)
		check(d.tab==k,k)
	if failed:
		quit(failed)
		return
	await press("next")
	check(h.site.pad_index==1,"next")
	await press("prev")
	await press("radio")
	check(h.menu.visible and d.tab=="radio","radio")
	await press("mode")
	await press("turtle")
	check(h.rx.mode_binding==6 and h.rx.turtle_binding==7,"channel selection")
	await press("back")
	await press("touch")
	check(not h.use_radio and not h.sticks.paused,"touch launch")
	for i in 43:
		h.last=Time.get_ticks_usec()-10000
		h._process(.01)
	await tap(h.sticks.buttons[0].get_center())
	for i in 30:
		h.last=Time.get_ticks_usec()-10000
		h._process(.01)
	check(h.telemetry.armed,"touch arm")
	await tap(h.sticks.buttons[2].get_center())
	check(d.tab=="pause","pause")
	await press("review")
	check(d.tab=="viewer","viewer")
	var rect: Rect2 = d.bar.get_global_rect()
	await tap(rect.position+rect.size*Vector2(.65,.5))
	check(h.session.viewer.cursor_ms>380,"seek")
	await press("back")
	await press("resume")
	check(not d.visible and h.need_edge,"require rearm")
	await tap(h.sticks.buttons[0].get_center())
	for i in 5:
		h.last=Time.get_ticks_usec()-10000
		h._process(.01)
	check(h.telemetry.armed and not h.need_edge,"resume")
	h.rotors.silence()
	h.queue_free()
	await create_timer(.25).timeout
	print("NB4_TAPS ",n," errors=",failed)
	quit(failed)
