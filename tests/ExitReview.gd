extends SceneTree
## Exercise the game's own close paths. No OS input, radio scan or menu automation.

func _initialize():
	run.call_deferred()

func _window_close():
	# Same notification and signal order as a root Window close.
	root.propagate_notification(Node.NOTIFICATION_WM_CLOSE_REQUEST)
	root.close_requested.emit()

func _key(code,ctrl=false,repeat=false):
	for edge in ([0,1,2] if repeat else [0,2]):
		var event=InputEventKey.new()
		event.set_meta("kiln_fixture",true)
		event.keycode=code
		event.pressed=edge!=2
		event.echo=edge==1
		event.ctrl_pressed=ctrl
		root.push_input(event,true)

func _quit_rect(main):
	for row in main.deck.targets:
		if row[1]=="exit/quit":return row[0]
	return Rect2()

func _click(pos,twice=false):
	for down in [true,false]:
		var event=InputEventMouseButton.new()
		event.set_meta("kiln_fixture",true)
		event.position=pos
		event.button_index=MOUSE_BUTTON_LEFT
		event.pressed=down
		event.double_click=twice and down
		root.push_input(event,true)

func _wait_for_panel(main,tag,retry=false):
	await process_frame
	await RenderingServer.frame_post_draw
	var modal=main.deck.shutdown
	if not modal.opened or modal.closing or auto_accept_quit:return false
	var buttons={}
	for row in main.deck.targets:
		if row[1] not in ["exit/quit","exit/stay","exit/retry"]:return false
		if buttons.has(row[1]) or not Rect2(Vector2.ZERO,main.deck.size).encloses(row[0]):return false
		for area in buttons.values():
			if area.intersects(row[0]):return false
		buttons[row[1]]=row[0]
	if not buttons.has("exit/quit") or not buttons.has("exit/stay") or buttons.has("exit/retry")!=retry:return false
	# Neither a second close notification nor a stray launch input confirms loss.
	_window_close()
	_key(KEY_ENTER)
	main.action("launch")
	if not modal.opened or modal.closing or main.page=="flight":return false
	var photo=OS.get_environment("KILN_SHOTS").path_join(tag+".png")
	return root.get_texture().get_image().save_png(photo)==OK

func _drafts(main):
	main.action("bench")
	main.action("rename")
	main.workshop.name_box.text="Dawn"
	_window_close()
	if not await _wait_for_panel(main,"name") or main.workshop.name_box.visible:return false
	main.workshop.name_box.text_submitted.emit("Dawn")
	if main.aircraft.name=="Dawn" or main.page!="rename":return false
	_key(KEY_ESCAPE,false,true)
	await process_frame
	if main.page!="rename" or not main.workshop.name_box.has_focus():return false
	if not main.workshop.name_box.visible or main.workshop.name_box.text!="Dawn":return false
	main.action("back")
	main.action("match")
	main.action("match/grams+")
	if not main.match_view.dirty:return false
	_window_close()
	if not await _wait_for_panel(main,"match"):return false
	main.action("exit/stay")
	if not main.match_view.dirty:return false
	main.action("match/cancel")
	main.action("fc")
	main.action("t/rates")
	main.action("t/rate_00+")
	if not main.tuning.dirty:return false
	var edit=main.tuning.edit.duplicate(true)
	_window_close()
	if not await _wait_for_panel(main,"rates"):return false
	main.action("exit/stay")
	if not main.tuning.dirty or main.tuning.edit!=edit:return false
	main.action("t/undo")
	main.action("t/import")
	main.action("t/sample")
	if not main.tuning.allowed:return false
	_window_close()
	if not await _wait_for_panel(main,"preview"):return false
	main.action("exit/stay")
	if not main.tuning.allowed:return false
	main.action("t/discard")
	main.action("home")
	return main.page=="home" and main.fc.active

func _fault(main,mode):
	var status=main.deck.shutdown
	if mode=="pause-hd":
		main.set_process(false)
		main.action("launch")
		if main.page!="flight":return false
		for i in 40:main.flight(.01)
		_key(KEY_F)
		for i in 12:main.flight(.01)
		if not main.state.armed:return false
		main.set_process(true)
	if mode=="drop-hd":
		main.action("fc")
		main.action("t/rates")
		if main.tuning.tab!="rates" or not main.fc.active:return false
	if mode=="conflict-analog":
		main.action("bench")
		main.action("rename")
		main.workshop.name_box.text="Wind"
	if not main.saves.store():return false
	var file=main.saves.file_path
	var digest=FileAccess.get_sha256(file)
	if digest=="":return false
	var block=file+".new"
	if mode=="protected-hd":
		main.saves.allow_write=false
		main.saves.warning="Hangar storage unavailable. Temporary Acro only."
	elif DirAccess.make_dir_absolute(block)!=OK:return false
	var old_quit=Rect2()
	main.pilot.sticks=false
	if mode=="discard-analog":main.action("quit")
	else:_window_close()
	if mode=="conflict-analog":
		if not await _wait_for_panel(main,"discard") or status.draft=="":return false
		old_quit=_quit_rect(main)
		if not old_quit.has_area():return false
		_click(old_quit.get_center())
	if not await _wait_for_panel(main,"blocked",mode!="protected-hd"):return false
	if FileAccess.get_sha256(file)!=digest or status.problem=="":return false
	if mode=="conflict-analog":
		if _quit_rect(main).intersects(old_quit):return false
		_click(old_quit.get_center(),true)
		if not status.opened or status.closing or not _quit_rect(main).has_area():return false
	if mode=="drop-hd":
		var path=main.out_dir.path_join("synthetic.txt")
		var stream=FileAccess.open(path,FileAccess.WRITE)
		if not stream:return false
		stream.store_string(main.tuning.SAMPLE)
		stream.close()
		var rows=main.deck.targets.duplicate(true)
		root.files_dropped.emit(PackedStringArray([path]))
		if main.tuning.allowed or main.tuning.tab!="rates" or main.deck.targets!=rows:return false
		main.action("exit/stay")
		main.action("t/import")
		_window_close()
		if not await _wait_for_panel(main,"drop",true):return false
		main.tuning.file_copy(path)
		if main.tuning.allowed or main.deck.targets!=rows:return false
		main.action("exit/stay")
		main.tuning.file_copy(path)
		if not main.tuning.allowed:return false
		main.action("t/discard")
		_window_close()
		if not await _wait_for_panel(main,"retry",true):return false
	if mode=="protected-hd":
		_key(KEY_R)
		if status.closing or not status.opened:return false
	elif mode=="pause-hd":
		_key(KEY_ESCAPE)
		if main.page!="pause" or not main.pending_hold or main.playback or status.opened:return false
		_window_close()
		if not await _wait_for_panel(main,"again",true):return false
	else:
		_key(KEY_R)
		if status.closing or not status.opened or FileAccess.get_sha256(file)!=digest:return false
	# Remove only the empty obstruction created above in this new fixture.
	if mode!="protected-hd" and DirAccess.remove_absolute(block)!=OK:return false
	if mode in ["discard-analog","protected-hd"]:_key(KEY_Q,true)
	else:_key(KEY_R)
	return status.closing

func run():
	var shot=OS.get_environment("KILN_SHOTS").replace("\\","/").simplify_path()
	var base=shot.get_base_dir()
	var args=OS.get_cmdline_user_args()
	var profile=OS.get_user_data_dir().replace("\\","/").simplify_path()
	if not base.is_absolute_path() or base.get_file()!="work" or profile!=shot+"/roaming/KilnFPV" or args.size()!=1:
		quit(10)
		return
	var mode=args[0]
	if mode not in ["button-hd","window-analog","button-analog","window-hd","retry-hd","discard-analog","pause-hd","protected-hd","drafts-hd","conflict-analog","drop-hd"]:
		quit(11)
		return
	var analog=mode.ends_with("-analog")
	if DisplayServer.get_name()=="headless":
		var saved=preload("res://Profiles.gd").new()
		var kept=mode in ["discard-analog","protected-hd"]
		if not saved.restore() or saved.global_settings.sticks!=kept or (saved.active().parts.camera=="sd_cam")!=analog or saved.active().name!="K5 Freestyle" or not saved.active().match_data.is_empty():
			quit(12)
			return
		print("KILN_REOPEN ",mode," PASS")
		quit(0)
		return
	if FileAccess.file_exists("user://hangar-v1.json"):
		quit(13)
		return
	var main=load("res://Main.tscn").instantiate()
	root.add_child(main)
	current_scene=main
	await process_frame
	if not main.auto_mode or main.page!="home" or not main.fc.active or main.pilot.input!="keys":
		quit(14)
		return
	if analog:
		main.action("options")
		main.select_part("camera","sd_cam")
		main.action("back")
	if main.page!="home" or main.spec.hd==analog or not main.pilot.sticks:
		quit(15)
		return
	if mode=="drafts-hd":
		if not await _drafts(main):
			quit(16)
			return
	elif not mode.begins_with("button-") and not mode.begins_with("window-"):
		if not await _fault(main,mode):
			quit(17)
			return
		print("KILN_CLOSE ",mode," confirmed")
		return
	# The final change can reach the manifest only via the close handler.
	main.pilot.sticks=false
	await RenderingServer.frame_post_draw
	if mode.begins_with("button-"):
		main.action("quit")
	else:
		_window_close()
	if not main.deck.shutdown.closing:
		quit(18)
		return
	print("KILN_CLOSE ",mode," confirmed")
