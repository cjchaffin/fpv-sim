extends RefCounted

static func inspect(sim):
	if sim.inspection:return
	if sim.page=="flight":sim.pause_flight()
	if sim.page not in ["pause","demo"]:return
	if sim.page=="demo" and not sim.demo.paused and not sim.demo.frozen:sim.demo.play_pause()
	sim.inspection=preload("res://video/DelayView.gd").new()
	sim.add_child(sim.inspection)
	sim.inspection.open(sim)
