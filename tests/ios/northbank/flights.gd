extends SceneTree
## Synthetic K5 tests using the complete pilot ABI, the independent Windows
## recordings and the same BF reset, contact and menu paths as the phone.
const FLIGHTS = [
	[0,preload("res://lines/TurbineRun.gd"),Vector3(.233452,4.414067,-82.95831)],
	[8,preload("res://lines/CoolingDive.gd"),Vector3(-44.10868,5.459273,-204.483)],
	[10,preload("res://lines/DispatchRun.gd"),Vector3(169.0001,2.448043,137.9735)]]
var host
var pilot
var checks := 0
var failures := 0
var max_reset := 0
var max_batch := 0
var ticks := 0

func _init():
	call_deferred("run")

func check(condition: bool, why: String):
	checks += 1
	if not condition:
		failures += 1
		if failures < 25:
			printerr("NB_FAIL ",why)

func batches(n: int, sticks: Vector4, arm: bool) -> Array:
	var a := Time.get_ticks_usec()
	var data: Array = pilot.advance(n,sticks,arm)
	max_batch = maxi(max_batch,Time.get_ticks_usec()-a)
	ticks += n
	check(data.size()==9,"controller output")
	if data.size() == 9:
		check(data[0].is_finite() and data[1].is_finite() and data[6].is_finite(),"finite state")
		check(data[3]>0. and data[7]>=0.,"telemetry")
	return data

func choose(i: int):
	var t := Time.get_ticks_usec()
	host.open_radio()
	host.change_pad(i-host.site.pad_index)
	check(host.site.pad_index == i,"correct pad")
	check(host.initialized and not host.sticks.armed and not host.sticks.ready,"reset cold")
	check(host.pose == pilot.launch_pose().origin,"reset camera")
	check(host.camera.position == host.pose+Vector3.UP*.095,"consistent FPV offset")
	max_reset = maxi(max_reset,Time.get_ticks_usec()-t)

func replay(spec: Array, hz: int) -> Dictionary:
	choose(spec[0])
	var tape = spec[1]
	var t := 0
	var frame := 0
	var index := 0
	var data: Array
	var peak := 0.
	var high := 0.
	var last := 0
	var digest := HashingContext.new()
	digest.start(HashingContext.HASH_SHA256)
	while t < tape.DURATION_MS:
		frame += 1
		var stop := mini(roundi(1000.*frame/hz),tape.DURATION_MS)
		# Split on all stick edges, arm and fixed samples. No pose injection.
		while t < stop:
			var end := mini(stop,(t/100+1)*100)
			if t < 300:
				end = mini(end,300)
			if index+1 < tape.EVENTS.size():
				end = mini(end,tape.EVENTS[index+1][0])
			data = batches(end-t,tape.EVENTS[index][1],t>=300)
			if data.size() != 9:
				return {}
			t = end
			check(data[4]==t and (t<400 or data[2]),"contiguous powered ticks")
			if data[7] > 0.:
				last = t
			high = maxf(high,data[0].y)
			peak = maxf(peak,data[7])
			if t%100 == 0:
				digest.update(var_to_bytes([data[0],data[1],data[3],data[6]]))
			if index+1<tape.EVENTS.size() and t==tape.EVENTS[index+1][0]:
				index += 1
	var delta: float = data[0].distance_to(spec[2])
	print("ROUTE ",tape.PAD," ",hz," Hz ",t," ticks end=",data[0]," error_m=",delta,
		" max_y=",high," last_contact_by_ms=",last," peak_mps=",peak," bumps=",data[8])
	check(delta<.001,"1.6 recorded endpoint for "+tape.PAD)
	check(data[8]==0 and peak<1. and last<=500,"support only "+tape.PAD)
	check(index == tape.EVENTS.size()-1,"all stick edges")
	return {"hash":digest.finish().hex_encode(),"end":data[0]}

func all_pads():
	choose(0)
	host.pads.previous.pressed.emit()
	check(host.site.pad_index == 10,"previous wraps")
	host.pads.next.pressed.emit()
	check(host.site.pad_index == 0,"next wraps")
	for i in 11:
		choose(i)
		var pad: Array = host.site.meta.pads[i]
		var origin: Vector3 = host.site.point(pad,2)+Vector3.UP*.00542298657819629
		check(origin.is_equal_approx(host.pose),pad[0]+" height")
		var forward := Vector3.FORWARD.rotated(Vector3.UP,-deg_to_rad(pad[5]))
		check((-pilot.launch_pose().basis.z).is_equal_approx(forward),pad[0]+" heading")
		check(pilot.advance(1,Vector4.ZERO,true).is_empty(),"early arm")
		var data: Array
		for n in 12:
			data = batches(100,Vector4.ZERO,false)
			if data.size()!=9:
				return
		check(data[5] and data[6].length()<.015 and data[0].distance_to(origin)<.025,"stable "+pad[0])
		check(pilot.advance(1,Vector4(0.,0.,0.,.031),true).is_empty(),"throttle interlock")
		for n in 2:
			data = batches(100,Vector4.ZERO,true)
		check(data[2] and not data[5],"firmware arm")
		check(not pilot.select_pad(origin,0.),"pad change while armed")
		for n in 3:
			data = batches(100,Vector4(0.,0.,0.,.45),true)
		check(data[0].y>origin.y+.10 and data[8]==0,"unobstructed lift "+pad[0])
		var at: int = Time.get_ticks_usec()
		host.restart()
		max_reset = maxi(max_reset,Time.get_ticks_usec()-at)
		data = batches(1,Vector4.ZERO,false)
		check(data[4]==1 and not data[2] and data[8]==0 and data[0].distance_to(origin)<.00002,"reset clears "+pad[0])
		check(host.sticks.axes==Vector4.ZERO and not host.sticks.armed and not host.sticks.ready,"cleared input")
	print("PADS 11 arm / lift / reset, max restart and selection ",max_reset," us")

func crash():
	# Power up from the real turbine hall pad with no lateral input. The
	# overhead crane / roof and floor are swept by the actual moving K5.
	choose(3)
	var impact := 0.
	var roof_y := 0.
	var data: Array
	for n in 30:
		data = batches(20,Vector4.ZERO,n>=15)
	for n in 140:
		data = batches(10,Vector4(0.,0.,0.,.80),true)
		if data.size() != 9:
			return
		roof_y = maxf(roof_y,data[0].y)
		if data[8]>0:
			impact = data[7]
			break
	print("CRASH roof peak_y=",roof_y," hit_mps=",impact," touches=",data[8])
	# The centre ridge is higher than the 16.3 m side deck. Its underside
	# is at 17.81-.23/2. Check the swept face and the actual K5 rebound.
	var height: float = 20.*pilot.sweep(Vector3(0,0,21)+Vector3.UP,Vector3(0,21,21),0.)+1.
	check(absf(height-17.695)<.001,"ridge underside")
	check(impact>20. and roof_y<height and roof_y>height-.20 and data[6].y<0.,"high speed ceiling impact")
	host.present(data)
	check(data[0].y+.095>height,"ceiling challenges the ordinary camera offset")
	check(host.pose==data[0] and host.camera.position.y>=host.pose.y,"view leaves physics untouched")
	check(host.camera.position.y+.045<=height,"lens below the ridge")
	check(pilot.sweep(host.pose,host.camera.position,.045)==-1.,"no camera clipping")
	check(host.impact_speed>20.,"impact displayed")
	check(pilot.restart(),"restart after crash")
	check(pilot.advance(1,Vector4.ZERO,true).is_empty(),"held high after crash")
	for n in 4:
		data = batches(100,Vector4.ZERO,false)
	check(not data[2] and data[5] and data[8]==0,"settle after hit")
	for n in 2:
		data = batches(100,Vector4.ZERO,true)
	check(data[2],"deliberate rearm after crash")
	choose(0)

func run():
	host = load("res://main.tscn").instantiate()
	root.add_child(host)
	host.set_process(false)
	if not host.initialized:
		printerr("NB_FAIL ",host.status)
		quit(2)
		return
	pilot = host.pilot
	check(host.site.face_count==760726 and host.site.meta.labels.size()==116,"map loaded")
	check(not pilot.select_pad(Vector3(0,80,0),0.),"reject midair spawn")
	check(not pilot.select_pad(Vector3(300,0,0),0.),"reject invalid region")
	check(not pilot.select_pad(Vector3(NAN,0,0),0.),"reject NaN")
	check(pilot.install_site(PackedVector3Array())==0,"reject replacement collision")
	check(pilot.advance(0,Vector4.ZERO,false).is_empty(),"reject empty steps")
	check(pilot.advance(101,Vector4.ZERO,false).is_empty(),"reject excessive steps")
	all_pads()
	crash()
	for spec in FLIGHTS:
		var baseline := replay(spec,60)
		check(not baseline.is_empty(),"60 Hz replay")
		for hz in [30,120]:
			check(replay(spec,hz)==baseline,"exact 100 ms snapshots at "+str(hz))
	host.open_radio()
	check(not host.sticks.armed and host.sticks.paused,"safe exit")
	check(max_reset<1000000,"sub-second reset")
	print("NB_FLIGHTS checks=",checks," ticks=",ticks," worst_batch_us=",max_batch," failures=",failures)
	pilot = null
	host = null
	quit(mini(failures,99))
