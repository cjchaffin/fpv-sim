extends SceneTree
## Exercise the game's own close paths. No OS input, radio scan or menu automation.

func _initialize():
	run.call_deferred()

func run():
	var shot=OS.get_environment("KILN_SHOTS").replace("\\","/").simplify_path()
	var base=shot.get_base_dir()
	var args=OS.get_cmdline_user_args()
	var profile=OS.get_user_data_dir().replace("\\","/").simplify_path()
	if not base.is_absolute_path() or base.get_file()!="work" or profile!=shot+"/roaming/KilnFPV" or args.size()!=1:
		quit(10)
		return
	var mode=args[0]
	if mode not in ["button-hd","button-analog","window-hd","window-analog"]:
		quit(11)
		return
	var analog=mode.ends_with("-analog")
	if DisplayServer.get_name()=="headless":
		var saved=preload("res://Profiles.gd").new()
		if not saved.restore() or saved.global_settings.sticks or (saved.active().parts.camera=="sd_cam")!=analog:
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
	# The final change can reach the manifest only via the close handler.
	main.pilot.sticks=false
	await RenderingServer.frame_post_draw
	print("KILN_CLOSE ",mode)
	if mode.begins_with("button-"):
		main.action("quit")
	else:
		# Same notification and signal order as a root Window close.
		root.propagate_notification(Node.NOTIFICATION_WM_CLOSE_REQUEST)
		root.close_requested.emit()
