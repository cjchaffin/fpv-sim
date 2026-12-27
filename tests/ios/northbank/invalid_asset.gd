extends SceneTree
## Negative test for a disposable, unpacked project with a broken map copy.
## No radio listener, firmware startup or fallback map should be possible.
func _init():
	call_deferred("run")

func run():
	var host = load("res://main.tscn").instantiate()
	root.add_child(host)
	var expected := OS.get_environment("KILN_EXPECT_ERROR")
	if expected.is_empty() or host.initialized or host.pilot != null or host.rx.gate != null or \
			host.rx.is_listening() or host.site.error != expected or host.sticks.armed or \
			not host.status.begins_with("Northbank unavailable"):
		printerr("INVALID_ASSET_FAIL ",host.status)
		quit(1)
		return
	print("PASS prevented flight before radio or firmware setup / ",host.site.error)
	quit()
