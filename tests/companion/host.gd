extends SceneTree
## Isolated headless host. No simulator, firmware, browser or physical IO.

const Host := preload("res://LocalApp.gd")
var app := Host.new()
var deadline := 0
var next_check := 0
var peak_us := 0
var total_us := 0
var polls := 0


func _initialize() -> void:
	Engine.max_fps = 144
	var path := OS.get_cmdline_user_args()[0]
	if app.start(path+".absent") or app.error.is_empty() or not app.url.is_empty():
		quit(2)
		return
	var start := Time.get_ticks_usec()
	if not app.start(path):
		printerr("Host failed ",app.error)
		quit(3)
		return
	print("Preload us ",Time.get_ticks_usec()-start)
	var ready := FileAccess.open("user://ready",FileAccess.WRITE)
	ready.store_string(app.url)
	ready.close()
	deadline = Time.get_ticks_msec()+60000


func _process(_delta: float) -> bool:
	var before := Time.get_ticks_usec()
	app.poll()
	var elapsed := Time.get_ticks_usec()-before
	peak_us = maxi(peak_us,elapsed)
	total_us += elapsed
	polls += 1
	var now := Time.get_ticks_msec()
	if now >= next_check:
		next_check = now+50
		if now >= deadline or FileAccess.file_exists("user://done"):
			app.stop()
			app.stop()
			app.poll()
			print("Polls ",polls," mean us ",float(total_us)/polls," max us ",peak_us)
			if now >= deadline or not app.url.is_empty():
				quit(4)
			else:
				print("COMPANION STOPPED")
				quit(0)
	return false
