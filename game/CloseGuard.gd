extends RefCounted
## Intercept only a draft or failed hangar write. The pilot decides whether
## to retry or leave. The close notification itself never confirms data loss.
var opened=false
var problem=""
var draft=""
var previous_mouse=Input.MOUSE_MODE_VISIBLE
var closing=false

func _pending(sim):
	if sim.page=="rename" and sim.workshop.name_box.text!=sim.aircraft.name:
		return "The new aircraft name has not been applied."
	if sim.page=="match" and sim.match_view.dirty:
		return "The changes to this aircraft’s match settings are still open."
	if sim.page=="fc":
		if sim.tuning.dirty:return "The controller settings have unsaved changes."
		if sim.tuning.allowed:return "The import preview has not been applied to a copy."
	return ""

func request(sim):
	if closing or opened:return
	draft=_pending(sim)
	if draft=="" and _save(sim):return
	opened=true
	sim.practice.focus_lost()
	if sim.page=="flight":sim.pause_flight()
	elif sim.page=="demo" and not sim.demo.paused and not sim.demo.frozen:sim.demo.play_pause()
	elif sim.page=="fc":
		sim.tuning.layout.release()
		if sim.fc.get("port",0):sim.tuning.stop_link()
	elif sim.page=="radio":
		if sim.rx.calibrating:sim.update_radio("cancel")
		elif sim.rx.get("checking",false) or sim.rx.get("checked",false):sim.update_radio("center_cancel")
	elif sim.page=="rename":sim.workshop.name_box.hide()
	sim.workshop.orbiting=false
	previous_mouse=Input.mouse_mode
	Input.mouse_mode=Input.MOUSE_MODE_VISIBLE
	_refresh(sim)

func _refresh(sim):
	sim.deck.targets.clear()
	sim.deck.pointer=Vector2(-1,-1)
	sim.deck.queue_redraw()

func _save(sim):
	if sim.saves.store():
		_finish(sim)
		return true
	problem=sim.saves.warning
	if problem=="":problem="Kiln could not write the local hangar."
	return false

func _finish(sim):
	closing=true
	if sim.page=="fc":sim.tuning.leave()
	sim.core.controller("close","",0)
	sim.get_tree().quit()

func press(sim,id):
	if closing or not opened:return
	match id:
		"exit/stay":
			opened=false
			problem=""
			draft=""
			Input.mouse_mode=previous_mouse
			if sim.page=="rename":
				sim.workshop.name_box.show()
				sim.workshop.name_box.grab_focus()
			sim.last_us=Time.get_ticks_usec()
		"exit/quit":
			if problem!="":_finish(sim)
			else:_save(sim)
		"exit/retry":
			if problem!="" and sim.saves.allow_write:_save(sim)
		_:return
	_refresh(sim)

func input(sim,event):
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode==KEY_ESCAPE:press(sim,"exit/stay")
		elif event.keycode==KEY_R:press(sim,"exit/retry")
		elif event.keycode==KEY_Q and event.ctrl_pressed:press(sim,"exit/quit")
	elif event is InputEventMouseMotion:sim.deck.pointer=event.position
	elif event is InputEventMouseButton and event.pressed and not event.double_click and event.button_index==MOUSE_BUTTON_LEFT:
		sim.deck.activate(event.position)
	sim.get_viewport().set_input_as_handled()

func draw(d):
	var x=(d.w-742.)*.5
	var y=(d.h-320.)*.5
	var failed=problem!=""
	d.draw_rect(Rect2(0,0,d.w,d.h),Color("170f0ad9"))
	d.surface(Rect2(x,y,742,320),Color("30251ffa"),28)
	d.marker(x+36,y+45,"KILN    /    HANGAR",d.AMBER)
	d.label("Hangar not saved" if failed else "Discard your changes?",x+36,y+101,40,d.WHITE,d.HEAD)
	d.label(problem if failed else draft,x+36,y+147,23,d.WHITE,d.BODY,0,669)
	var detail="Stay to finish editing. Quitting will discard this draft."
	if failed:
		detail="Quitting will lose changes made since the last save."
		if draft!="":detail="Quitting will discard the draft and any unsaved hangar changes."
	d.label(detail,x+36,y+181,21,d.MUTED,d.BODY,0,669)
	d.line(x+36,y+208,x+706,y+208,d.LINE)
	d.button(x+36,y+233,189,52,"exit/stay","Stay   ·   Esc",true)
	# If a write fails after discard was chosen, a second press at the
	# previous location must not confirm a different loss of data.
	if failed:
		d.button(x+237,y+233,229,52,"exit/quit","Quit anyway   ·   Ctrl+Q")
		if d.sim.saves.allow_write:
			d.button(x+478,y+233,228,52,"exit/retry","Retry save   ·   R")
	else:
		d.button(x+478,y+233,228,52,"exit/quit","Discard & quit   ·   Ctrl+Q")
