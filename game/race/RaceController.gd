extends RefCounted
## Host coordinator for 1.5b Race Modes & Fly-to-Build Track Creator.
## Keeps all race/track state cleanly in the Godot game layer (game/race/).

const Lobby := preload("res://mp/LoopbackLobby.gd")
const Course := preload("res://race/Course.gd")
const StockCourses := preload("res://race/StockCourses.gd")
const TrackBuilder := preload("res://race/TrackBuilder.gd")
const GateEditor := preload("res://race/GateEditor.gd")
const RaceLoop := preload("res://race/RaceLoop.gd")
const GateRenderer := preload("res://race/GateRenderer.gd")
const RaceUI := preload("res://race/RaceUI.gd")

var sim
var lobby: Lobby
var builder := TrackBuilder.new()
var editor := GateEditor.new()
var loop := RaceLoop.new()
var ui := RaceUI.new()
var renderer: GateRenderer
var selected_course
var course_page := 0
var panel := ""
var mode := "off" # "off", "race", "record"
var message := ""
var _collision_has_gates := false
var _collision_world = null


func attach(owner) -> void:
	sim = owner
	if renderer == null and sim != null:
		renderer = GateRenderer.new()
		renderer.name = "RaceGates"
		sim.add_child(renderer)
	_sync_default_course()


func active_class_id() -> String:
	if sim and sim.aircraft is Dictionary:
		var cid := str(sim.aircraft.get("class_id", RaceLoop.DEFAULT_CLASS_ID))
		var clean := Course.sanitize_id(cid)
		if not clean.is_empty():
			return clean
	return RaceLoop.DEFAULT_CLASS_ID


func available_courses() -> Array:
	var loc: int = sim.location if sim else 0
	var out: Array = StockCourses.for_location(loc)
	for custom in Course.list_custom(loc):
		out.append(custom)
	return out


func _sync_default_course() -> void:
	var list := available_courses()
	if selected_course != null and selected_course.location == (sim.location if sim else 0):
		return
	selected_course = list[0] if not list.is_empty() else null


func _sync_course_page() -> void:
	var courses := available_courses()
	course_page = 0
	if selected_course == null:
		return
	for i in courses.size():
		if courses[i].id == selected_course.id:
			course_page = floori(float(i) / RaceUI.COURSES_PER_PAGE)
			return


func _turn_course_page(direction: int) -> void:
	var courses := available_courses()
	var last := maxi(0, ceili(float(courses.size()) / RaceUI.COURSES_PER_PAGE) - 1)
	var next := clampi(course_page + direction, 0, last)
	if next == course_page:
		return
	course_page = next
	# Keep the selected course visible and Start Race consistent with the page.
	selected_course = courses[course_page * RaceUI.COURSES_PER_PAGE]
	message = ""


func _world():
	if sim == null:
		return null
	var w = sim.get("site")
	if w != null:
		return w
	return sim.get("world")


func _core():
	if sim == null:
		return null
	return sim.get("core")


func _sync_collision(course) -> int:
	var w = _world()
	var c = _core()
	if w == null or c == null or not w.has_method("rebuild_collision"):
		if course == null:
			_collision_has_gates = false
			_collision_world = null
		return -1
	if course != null and course.is_valid():
		var surfaces := GateRenderer.build_collision_surfaces(course)
		var count: int = w.rebuild_collision(c, surfaces)
		if count > 0:
			_collision_has_gates = true
			_collision_world = w
		return count
	if _collision_has_gates:
		var restored: int = w.rebuild_collision(c, [])
		_collision_has_gates = false
		_collision_world = null
		return restored
	return -1


func _exit_editor_to_hub() -> void:
	panel = "hub"
	_sync_course_page()
	# Browsing a course, including a saved edit, does not start it.
	if mode == "race" and loop.course != null and loop.course.is_valid():
		if renderer:
			renderer.rebuild(loop.course)
			var active_idx := -1 if loop.state == RaceLoop.State.FINISHED else loop.next_gate
			renderer.update_highlight(active_idx, loop.missed_gate, -1, loop.cleared_gates)
		_sync_collision(loop.course)
	else:
		if renderer:
			renderer.clear()
		_sync_collision(null)
	if sim:
		sim.shade.visible = true
		if sim.deck:
			sim.deck.queue_redraw()


func _leave_lobby() -> void:
	if lobby:
		lobby.close()
		lobby = null


func open_lobby(host: bool, port := Lobby.PORT) -> void:
	if not OS.has_feature("pc") or panel != "hub" or mode != "off" or sim.page != "home" or lobby:
		return
	if sim.pilot.input != "keys":
		message = "Choose keyboard input for a local race."
		return
	lobby = Lobby.new()
	lobby.open(host, selected_course, active_class_id(), sim.remote_fleet, port)
	message = "Waiting for local partner · Esc to cancel" if host else "Joining local race · Esc to cancel"


func poll_lobby(dt: float) -> void:
	if not lobby:
		return
	if mode == "race" and sim.page != "flight":
		end_session()
		return
	var now := Time.get_ticks_msec()
	lobby.poll(now)
	if lobby.phase == Lobby.Phase.CLOSED:
		var reason := lobby.error
		if mode == "race":
			end_session()
			sim.notify(reason)
		else:
			_leave_lobby()
			message = reason
		return
	if lobby.phase == Lobby.Phase.LAUNCH:
		if not start_race():
			_leave_lobby()
			return
		lobby.launched()
	elif lobby.phase == Lobby.Phase.LIVE:
		sim.remote_fleet.step(lobby.elapsed_ms(now), dt, now)
		# Both pilots spawn on the same stock pad. Keep the FPV view clear.
		var other = sim.remote_fleet.get_peer(3 - lobby.local_id)
		if other and other.position.distance_to(sim.state.p) < 0.5:
			other.visible = false


func end_session() -> void:
	_leave_lobby()
	mode = "off"
	builder.cancel_recording()
	loop.reset()
	loop.course = null
	if renderer:
		renderer.clear()
	if _collision_has_gates and is_instance_valid(_collision_world) and _collision_world == _world():
		_sync_collision(null)
	else:
		_collision_has_gates = false
		_collision_world = null


func location_changed() -> void:
	end_session()
	selected_course = null
	_sync_default_course()


func show() -> void:
	if panel != "" or not sim or sim.page not in ["home", "pause", "flight"]:
		return
	if sim.page == "flight":
		sim.pause_flight()
	_sync_default_course()
	_sync_course_page()
	panel = "hub"
	message = ""
	sim.shade.visible = true
	sim.glyphs.visible = false
	if sim.deck:
		sim.deck.queue_redraw()


func close() -> void:
	_leave_lobby()
	panel = ""
	message = ""
	if mode == "off":
		if renderer:
			renderer.clear()
		_sync_collision(null)
	if sim:
		sim.shade.visible = sim.page == "pause"
		if sim.deck:
			sim.deck.queue_redraw()


func start_race(course = null) -> bool:
	var target = course if course != null else selected_course
	if target == null or not target.is_valid() or target.location != sim.location:
		message = "Select a valid course first."
		return false
	if _sync_collision(target) <= 0 and _world() != null:
		message = "Could not install the race gates. Check the course and retry."
		return false
	builder.cancel_recording()
	selected_course = target
	mode = "race"
	panel = ""
	_select_course_pad(target)
	loop.begin(target, active_class_id(), false)
	if renderer:
		renderer.rebuild(target)
		renderer.update_highlight(0, -1, -1, loop.cleared_gates)
	if not _launch_session():
		return false
	if not lobby:
		_load_pb_ghost_if_available(target)
	return true


func _launch_session() -> bool:
	if sim.page != "flight":
		sim.launch()
		if sim.page == "flight":
			return true
	elif not sim.practice or sim.practice.reset_live(false):
		return true
	# A failed preflight can leave us on the same menu or in Radio.
	# Never leak a failed race into the pilot's next free flight.
	if mode != "off":
		end_session()
	return false


func start_fly_to_build() -> bool:
	if not sim:
		return false
	var pad_id: String = sim.site.meta.pads[sim.pad_index][0]
	if not builder.begin_recording(sim.location, pad_id):
		message = builder.error
		return false
	mode = "record"
	panel = ""
	loop.reset()
	if renderer:
		renderer.clear()
	_sync_collision(null)
	if not _launch_session():
		return false
	sim.notify("Fly-to-Build recording started. Press T to drop gates, K to finish.")
	return true


func finish_fly_to_build() -> bool:
	if not builder.recording_active or not sim:
		return false
	var tape = sim.practice.live if sim.practice.live and sim.practice.live.count > 1 else sim.practice.recent
	var generated = builder.stop_and_generate(tape, {"location": sim.location, "pad_id": sim.site.meta.pads[sim.pad_index][0]})
	mode = "off"
	if generated == null or not generated.is_valid():
		message = generated.error if generated else "Fly a longer line before generating gates."
		panel = "hub"
		return false
	selected_course = generated
	open_editor(generated)
	return true


func drop_gate_live() -> void:
	if not builder.recording_active or not sim or sim.page != "flight":
		return
	var dropped := builder.drop_gate_live(sim.state)
	if not dropped.is_empty():
		sim.notify("Gate %d dropped (%s)" % [builder.live_drops.size(), Course.gate_label(dropped.type)])


func open_editor(course = null) -> bool:
	var target = course if course != null else selected_course
	if not editor.open(target):
		message = editor.status
		return false
	panel = "editor"
	if renderer:
		renderer.rebuild(editor.course)
		renderer.update_highlight(-1, -1, editor.selected)
	_sync_collision(editor.course)
	_apply_editor_camera()
	if sim:
		sim.shade.visible = false
		sim.glyphs.visible = false
		if sim.deck:
			sim.deck.queue_redraw()
	return true


func _apply_editor_camera() -> void:
	if sim and sim.camera and editor.has_course():
		sim.camera.global_transform = editor.preview_camera_transform()


func _select_course_pad(course) -> void:
	if not sim or not sim.site or not sim.site.meta.has("pads"):
		return
	for i in sim.site.meta.pads.size():
		if sim.site.meta.pads[i][0] == course.pad_id:
			sim.pad_index = i
			sim.pilot.pad = course.pad_id
			break


func _load_pb_ghost_if_available(course) -> void:
	if not sim or not sim.practice:
		return
	var pb_tape = RaceLoop.load_pb_ghost(course.map_key, course.id, active_class_id())
	if pb_tape != null:
		sim.practice.tape = pb_tape
		sim.practice._select_ghost()


func on_reset() -> void:
	if lobby:
		end_session()
		return
	if mode == "race" and loop.course != null:
		loop.begin(loop.course, active_class_id(), false)
		if renderer:
			renderer.update_highlight(0, -1, -1, loop.cleared_gates)


func tick_flight(dt: float) -> void:
	if mode != "race" or not sim or sim.page != "flight":
		return
	var s: Dictionary = sim.state
	if s.is_empty() or not s.has("p"):
		return
	if lobby:
		if lobby.phase != Lobby.Phase.LIVE:
			return
		var now := Time.get_ticks_msec()
		lobby.publish(s, loop.current_lap, loop.next_gate, now)
		# Feed the existing race loop a common time origin even at unequal FPS.
		if loop.state == RaceLoop.State.COUNTDOWN:
			loop.countdown_remaining = maxf(0.0, (lobby.start_ms - now) * 0.001)
			dt = 0.0
		elif loop.state == RaceLoop.State.RACING:
			dt = maxf(0.0, (now - lobby.start_ms - loop.race_elapsed_ms) * 0.001)
	var tape = sim.practice.live if sim.practice else null
	var ev := loop.step(dt, s.p, s.get("v", Vector3.ZERO), bool(s.get("armed", false)), tape, sim.saves.allow_write and lobby == null)
	if renderer:
		var active_idx := -1 if loop.state == RaceLoop.State.FINISHED else loop.next_gate
		renderer.update_highlight(active_idx, loop.missed_gate, -1, loop.cleared_gates)
		if loop.course != null and loop.course.closed and loop.next_gate == 0:
			renderer.set_start_finish_caption(loop.target_gate_label())
		elif loop.course != null and loop.course.closed:
			renderer.set_start_finish_caption("START / FINISH")
	if ev.missed >= 0:
		sim.notify("Missed Gate %02d — return to pass." % (ev.missed + 1))
	elif ev.finished:
		var msg := "New PB! " + RaceLoop.format_time_ms(loop.total_time_ms) if ev.new_pb else "Finished " + RaceLoop.format_time_ms(loop.total_time_ms)
		sim.notify(msg)


func draw(deck) -> void:
	if panel != "":
		ui.draw_panel(self, deck)


func draw_hud(deck) -> void:
	ui.draw_hud(self, deck)


func input(event: InputEvent) -> void:
	# Main routes every event here while the race panel is open, so mouse
	# motion and clicks must reach the deck the same way Practice does.
	if event is InputEventMouseMotion:
		if sim and sim.deck:
			sim.deck.pointer = event.position
		return
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT and sim and sim.deck:
			sim.deck.pointer = event.position
			if event.pressed:
				sim.deck.activate(event.position)
		return
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	if event.keycode == KEY_ESCAPE or event.keycode == KEY_K:
		if panel == "editor":
			_exit_editor_to_hub()
		else:
			close()
		return
	if panel == "editor":
		match event.keycode:
			KEY_G, KEY_TAB:
				editor.step(-1 if event.shift_pressed else 1)
				_refresh_editor()
			KEY_T:
				editor.cycle_type(1)
				_refresh_editor()
			KEY_LEFT:
				editor.nudge_position(-1.0, 0.0)
				_refresh_editor()
			KEY_RIGHT:
				editor.nudge_position(1.0, 0.0)
				_refresh_editor()
			KEY_UP:
				editor.nudge_position(0.0, 1.0)
				_refresh_editor()
			KEY_DOWN:
				editor.nudge_position(0.0, -1.0)
				_refresh_editor()
			KEY_PAGEUP, KEY_E:
				editor.nudge_height(1.0)
				_refresh_editor()
			KEY_PAGEDOWN, KEY_Q:
				editor.nudge_height(-1.0)
				_refresh_editor()
			KEY_BRACKETLEFT:
				editor.nudge_yaw(-10.0)
				_refresh_editor()
			KEY_BRACKETRIGHT:
				editor.nudge_yaw(10.0)
				_refresh_editor()
			KEY_Z:
				if event.ctrl_pressed:
					editor.undo()
					_refresh_editor()


func _refresh_editor() -> void:
	if renderer and editor.has_course():
		renderer.rebuild(editor.course)
		renderer.update_highlight(-1, -1, editor.selected)
	if editor.has_course():
		_sync_collision(editor.course)
	_apply_editor_camera()
	if sim and sim.deck:
		sim.deck.queue_redraw()


func press(id: String) -> void:
	if id == "race/close":
		close()
	elif lobby:
		return
	elif id in ["race/host", "race/join"]:
		open_lobby(id == "race/host")
	elif id == "race/page/prev":
		_turn_course_page(-1)
	elif id == "race/page/next":
		_turn_course_page(1)
	elif id.begins_with("race/select/"):
		var idx := int(id.get_slice("/", 2))
		var list := available_courses()
		if idx >= 0 and idx < list.size():
			selected_course = list[idx]
			course_page = floori(float(idx) / RaceUI.COURSES_PER_PAGE)
			message = "Selected: %s (%d gates)" % [selected_course.name, selected_course.gates.size()]
	elif id == "race/start":
		start_race()
	elif id == "race/build_start":
		start_fly_to_build()
	elif id == "race/build_finish":
		finish_fly_to_build()
	elif id == "race/edit":
		open_editor()
	elif id == "race/export":
		if selected_course != null:
			var res := Course.save_custom(selected_course)
			message = "Saved JSON: " + str(res.get("path", "")) if res.ok else str(res.get("error", "Save failed."))
	elif id == "race/clear":
		end_session()
		message = "Race cleared."
	elif id.begins_with("race/ed/"):
		match id.get_slice("/", 2):
			"prev": editor.step(-1)
			"next": editor.step(1)
			"left": editor.nudge_position(-1.0, 0.0)
			"right": editor.nudge_position(1.0, 0.0)
			"fwd": editor.nudge_position(0.0, 1.0)
			"back": editor.nudge_position(0.0, -1.0)
			"up": editor.nudge_height(1.0)
			"down": editor.nudge_height(-1.0)
			"yaw-": editor.nudge_yaw(-10.0)
			"yaw+": editor.nudge_yaw(10.0)
			"type": editor.cycle_type(1)
			"add": editor.add_gate_after()
			"del": editor.delete_gate()
			"undo": editor.undo()
			"save":
				if editor.has_course():
					editor.course.stock = false
					if editor.course.id.begins_with("kiln.stock."):
						editor.course.id = Course.make_custom_id(editor.course.name + " Edit", editor.course.map_key)
						editor.course.name = editor.course.name + " (Custom)"
					var res := Course.save_custom(editor.course)
					selected_course = editor.course
					editor.status = "Saved " + str(res.get("id", "")) if res.ok else str(res.get("error", "Save failed"))
			"race":
				if editor.has_course():
					selected_course = editor.course
					start_race(editor.course)
					return
			"close":
				_exit_editor_to_hub()
				return
		_refresh_editor()
