extends SceneTree
## Run headless in a scratch import with the firmware build and all three sites.
## The independent 1 ms replay drives software sticks, then normal playback must
## reproduce every sampled position and the same final physical state.

const World=preload("res://site/World.gd")
const Parts=preload("res://catalog/Catalog.gd")
# Gate keys are simulation milliseconds, positions are centre of mass in metres.
# stamp is Godot 4.8 EVENTS.hash(). Review gates before accepting a new tape.
const LINES=[
	{source=preload("res://lines/DockRun.gd"),pad="Tideway/tide_ship",stamp=1551362315,
		since=1000,radius=1.8,near_ms=23585,inverted=4810,gates={
			# Wheelhouse, roll, crane loop, return under truss, bow mast and aft run.
			3300:Vector3(24.02,14.20,62.28),4810:Vector3(24.02,15.78,33.90),
			7732:Vector3(24.11,16.40,-31.99),10332:Vector3(24.09,60.41,-20.95),
			16196:Vector3(24.08,15.75,-31.99),20023:Vector3(24.36,29.22,-127.98),
			23579:Vector3(21.75,16.02,-128.00),27000:Vector3(23.94,15.83,-55.33)}},
	{source=preload("res://lines/MesaRun.gd"),pad="Mesa/chimney",stamp=2344345933,
		since=2000,radius=3.4,near_ms=15371,inverted=10891,gates={
			# East and west windows, apex, shaft dive, catch and second west exit.
			5124:Vector3(109.99,5.58,-136.01),6603:Vector3(81.99,5.82,-136.01),
			10891:Vector3(85.54,76.27,-135.73),13611:Vector3(94.43,41.98,-135.60),
			14786:Vector3(95.67,12.77,-135.58),15322:Vector3(91.49,5.60,-135.56),
			15895:Vector3(82.00,6.02,-135.55),21100:Vector3(23.02,18.27,-142.66)}},
	{source=preload("res://lines/CrownDive.gd"),pad="Meridian/crown",stamp=1731795684,
		since=1200,radius=2.4,near_ms=10360,inverted=7399,gates={
			# Gold frame, roll between bridges, catch, low exit and three rings.
			6554:Vector3(-1.08,106.99,-31.61),7399:Vector3(-1.11,90.70,-32.62),
			10251:Vector3(-1.78,16.69,-39.40),10834:Vector3(-1.66,6.54,-37.45),
			12166:Vector3(-.83,6.72,-18.99),14733:Vector3(-.18,6.69,24.01),
			15390:Vector3(-.10,6.82,36.01),16036:Vector3(-.05,6.90,48.01),
			21200:Vector3(-2.65,11.06,85.54)}}
]

var core=KilnCore.new()
var frames=0

func fail(reason):
	printerr("Freestyle failed at ",core.telemetry().tick," ms: ",reason)
	return false

func reference(line,route,trace):
	# Read EVENTS directly, bypassing StickTape's segmentation and arm logic.
	var i=0
	var impact=0.
	for t in route.DURATION_MS:
		if i+1<route.EVENTS.size() and route.EVENTS[i+1][0]==t:i+=1
		var sticks=route.EVENTS[i][1]
		if route.sticks(t)!=sticks:return fail("wrong sticks at %d"%t)
		var d=core.sample(.001,false,sticks,t==300)
		if not d.ok or d.sticks!=sticks or d.armed!=(t>=300):return fail("input or arm")
		core.tick(.001,d.sticks,d.armed,false)
		var s=core.telemetry()
		if not s.firmware or s.tick!=t+1 or s.drops or s.contacts or (s.tick>=400 and not s.armed):
			return fail("firmware, tick or impact")
		if not s.p.is_finite() or not s.v.is_finite() or not s.q.is_finite():return fail("nonfinite pose")
		# Support ends by 427 ms, as measured in the native contact audits.
		# Allow the 0.373 m/s settle, then require decaying impact and sweep
		# every 1 ms segment once the 20 cm envelope clears the pad.
		var r=line.radius if t>=line.since else .20
		if s.peak>.40 or (t>=450 and s.impact>impact) or (t>=600 and core.sweep(trace[t],s.p,r)>=0):
			return fail("lost clearance at %s"%s.p)
		impact=s.impact
		# A wider sphere must touch the mast stay, window or bridge.
		if s.tick==line.near_ms and core.sweep(trace[t],s.p,r+.5)<0:
			return fail("expected nearby obstacle missing")
		if s.tick in line.gates and s.p.distance_to(line.gates[s.tick])>.25:
			return fail("gate %s, got %s"%[line.gates[s.tick],s.p])
		if s.tick==line.inverted and (s.q*Vector3.UP).y>-.4:return fail("missed inversion")
		trace[s.tick]=s.p
	var end=core.telemetry()
	if line.pad=="Tideway/tide_ship":
		if end.v.z<21:return fail("missing aft run")
	elif end.v.length()>.1:return fail("missed braking turn")
	return true

func endpoint(s):
	return [s.p,s.q,s.v,s.rates,s.rpm,s.motor,s.volts,s.amps,s.mah,s.soc,s.peak,s.armed]

func check_line(site,line):
	var route=line.source.new()
	if route.PAD!=line.pad or route.DURATION_MS!=line.gates.keys().max() or route.EVENTS.hash()!=line.stamp:
		return fail("stale pad, duration or input tape")
	if not site.build(core,false,World.for_pad(line.pad)) or not site.failures.is_empty():
		return fail("site load or collision probes")
	var pad=[]
	for row in site.meta.pads:
		if row[0]==line.pad:pad=row
	if pad.is_empty():return fail("pad missing")
	var spec=Parts.spec({})
	var start=site.point(pad,2)+Vector3.UP*maxf(0,spec.cg.y)
	var yaw=deg_to_rad(pad[5])
	core.configure(spec)
	var fc=core.controller("open",":demo:",1)
	if not fc.ok or not fc.active or fc.port:return fail("volatile HD firmware unavailable")
	core.reset(start,yaw)
	var trace=PackedVector3Array()
	trace.resize(route.DURATION_MS+1)
	trace[0]=start
	if not reference(line,route,trace):return false
	var expected=endpoint(core.telemetry())
	for fps in [30,60,120,144,0]:
		core.reset(start,yaw)
		var label=str(fps)+" Hz" if fps else "47 ms"
		var tick=0
		var frame=0
		while tick<route.DURATION_MS:
			frame+=1
			var until=mini(route.DURATION_MS,roundi(1000.*frame/fps) if fps else tick+47)
			if not route.advance(core,tick,until):return fail(label+" interrupted")
			var s=core.telemetry()
			if s.tick!=until or s.p!=trace[until] or s.drops or s.contacts or not s.firmware:
				return fail(label+" trajectory mismatch at %d"%until)
			tick=until
			frames+=1
		if endpoint(core.telemetry())!=expected:return fail(label+" different final state")
	print(route.title," ",route.DURATION_MS," ms, ",line.gates.size()," gates, end ",expected[0])
	return true

func _initialize():
	for line in LINES:
		var site=World.new()
		var ok=check_line(site,line)
		core.controller("close","",0)
		site.free()
		if not ok:
			printerr(line.pad)
			quit(2)
			return
	print("KILN_FREESTYLE PASS 3 lines, ",frames," simulated frames")
	quit(0)
