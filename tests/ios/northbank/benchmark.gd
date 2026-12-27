extends SceneTree
## Render the three 1.6 tapes through the mobile K5 host with measured frame
## intervals. Fixed replay sampling separates the route from desktop jitter.
const RUNS = preload("res://lines/TurbineRun.gd")
const TOWER = preload("res://lines/CoolingDive.gd")
const DISPATCH = preload("res://lines/DispatchRun.gd")
const ROUTES = [[0,RUNS],[8,TOWER],[10,DISPATCH]]
var host
var dest: String
var failures := 0
var summary := []
var shots := false
var uncapped := false

func _init():
	call_deferred("run")

func stats(values: Array) -> Dictionary:
	var data = values.duplicate()
	data.sort()
	return {"n":data.size(),"mean":data.reduce(func(a,b):return a+b,0.)/data.size(),
		"p50":data[ceili(.50*data.size())-1],"p95":data[ceili(.95*data.size())-1],
		"p99":data[ceili(.99*data.size())-1],"max":data.back()}

func replay(spec: Array, leg: int):
	host.open_radio()
	host.change_pad(spec[0]-host.site.pad_index)
	host.begin_radio()
	var tape = spec[1]
	var frame := 0
	var t := 0
	var edge := 0
	var intervals := []
	var pilot_us := []
	var calls := []
	var triangles := []
	var late := 0
	var worst := 0
	var stalled := 0
	var armed := false
	var data: Array
	# Warm the real camera and HUD. Exclude loading, pad change and shader
	# compilation here, report those separately in the cold-load tests.
	for i in 12:
		await RenderingServer.frame_post_draw
	var last := Time.get_ticks_usec()
	while t < tape.DURATION_MS:
		var start := Time.get_ticks_usec()
		frame += 1
		var stop := mini(roundi(1000.*frame/60.),tape.DURATION_MS)
		while t < stop:
			var end := stop
			if t < 300:
				end = mini(end,300)
			if edge+1 < tape.EVENTS.size():
				end = mini(end,tape.EVENTS[edge+1][0])
			host.sticks.armed = t>=300
			host.sticks.axes = tape.EVENTS[edge][1]
			data = host.pilot.advance(end-t,host.sticks.axes,t>=300)
			if data.size()!=9 or data[4]!=end or data[8]!=0 or (end>=400 and not data[2]):
				printerr("BENCH_FAIL at ",t)
				failures += 1
				return
			armed = armed or data[2]
			t = end
			if edge+1<tape.EVENTS.size() and t==tape.EVENTS[edge+1][0]:
				edge += 1
		pilot_us.append(Time.get_ticks_usec()-start)
		host.elapsed = t
		host.present(data)
		await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		var dt := now-last
		last = now
		if dt>18800:
			late += 1
		if dt>33334:
			stalled += 1
		if dt>100000:
			worst += 1
		intervals.append(dt)
		calls.append(int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
		triangles.append(int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))
		if not uncapped and not shots:
			host.quality.sample(root,dt)
		if shots and frame%6 == 0:
			var image := root.get_texture().get_image()
			if image.save_jpg(dest.path_join("%d_%04d.jpg"%[leg,frame]),.92) != OK:
				failures += 1
	if not armed or t!=tape.DURATION_MS or data[8]!=0:
		failures += 1
	var report := {"pad":tape.PAD,"ticks":t,"position":str(data[0]),"frame_us":stats(intervals),
		"pilot_us":stats(pilot_us),"triangles":stats(triangles),"draws":stats(calls),
		"over_18p8ms":late,"over_33p3ms":stalled,"over_100ms":worst,"scale":root.scaling_3d_scale,
		"gpu":RenderingServer.get_video_adapter_name(),"resolution":str(root.size),
		"memory_render":int(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED)),
		"scale_drops":host.quality.drops,"capture":shots,"max_fps":Engine.max_fps}
	report.fps = 1000000./report.frame_us.mean
	summary.append(report)
	print("NB_BENCH ",JSON.stringify(report))
	var out := FileAccess.open(dest.path_join("frames-%d.json"%leg),FileAccess.WRITE)
	out.store_string(JSON.stringify({"summary":report,"frame_us":intervals,"pilot_us":pilot_us}, "  "))
	out.close()

func run():
	dest = OS.get_environment("KILN_SHOTS")
	shots = OS.get_environment("KILN_FRAMES")=="1"
	uncapped = OS.get_environment("KILN_UNCAPPED")=="1"
	host = load("res://main.tscn").instantiate()
	root.add_child(host)
	host.set_process(false)
	if not host.initialized or not DirAccess.dir_exists_absolute(dest):
		printerr("BENCH_FAIL setup")
		quit(2)
		return
	if uncapped:
		Engine.max_fps = 0
	var repetitions := maxi(1,int(OS.get_environment("KILN_REPEAT")))
	for i in ROUTES.size()*repetitions:
		await replay(ROUTES[i%ROUTES.size()],i)
	host.open_radio()
	print("NB_RENDER routes=",summary.size()," failures=",failures)
	quit(failures)
