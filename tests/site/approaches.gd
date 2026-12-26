extends SceneTree
## Simulated schedules only. Use a scratch import and the volatile controller.
const World=preload("res://site/World.gd")
const Parts=preload("res://catalog/Catalog.gd")
const Approach=preload("res://lines/Approach.gd")
# Finish beyond the last obstacle on each northbound line.
const EXIT_Z={"Tideway":-125,"Mesa":-145,"Meridian":-80,"Violet":-120}

func _initialize():
	var core=KilnCore.new()
	var spec=Parts.spec({})
	var failures=0
	var frames=0
	for key in EXIT_Z:
		var site=World.new()
		var route=Approach.new(key)
		if not site.build(core,false,World.KEYS.find(key)) or not site.failures.is_empty():
			site.free()
			quit(2)
			return
		var pad=site.meta.pads[0]
		var start=site.point(pad,2)+Vector3.UP*maxf(0,spec.cg.y)
		var expected=Vector3.ZERO
		for fps in [30,60,120,144,0]:
			core.configure(spec)
			if pad[0]!=route.PAD or not core.controller("open",":demo:",1).active:
				site.free()
				quit(3)
				return
			core.reset(start,deg_to_rad(pad[5]))
			var tick=0
			var frame=0
			while tick<route.DURATION_MS:
				frame+=1
				var until=mini(route.DURATION_MS,roundi(1000.*frame/fps) if fps else tick+47)
				if not route.advance(core,tick,until):
					printerr("Flight interrupted at ",tick," ms, ",core.telemetry().p)
					break
				tick=until
				frames+=1
			var state=core.telemetry()
			if expected==Vector3.ZERO:expected=state.p
			if tick!=route.DURATION_MS or state.p.distance_to(expected)>.001 or state.contacts or state.drops or state.p.z>EXIT_Z[key]:
				failures+=1
			print(route.title," ",str(fps)+" Hz" if fps else "47 ms"," ",state.tick," ticks, end ",state.p)
			core.controller("close","",0)
		site.free()
	print("KILN_APPROACHES ",frames," simulated frames, ",failures," failed")
	quit(failures)
