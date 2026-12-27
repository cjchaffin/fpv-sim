extends SceneTree
## Fly using only simulated TBS packets. No firmware or plant state injection.
## KILN_REALTIME=1 uses the actual clock. Run with
## a rendering backend, a fresh cache and a disposable pilot profile.
var realtime := OS.get_environment("KILN_REALTIME")=="1"
var host
var sample = preload("res://radio_check.gd").new()
var tx := PacketPeerUDP.new()
var number := 0
var speed := 9.0
var trim := .27
var pts := []
var flows := []
var when := []
var worst := 0.
var sim
var loop
var count := 0
var start_ms := 0
var fail := ""
func _init():
	call_deferred("run")
func frame(cmd: Vector4,arm: bool) -> bool:
	var packet: PackedByteArray=sample.frame(roundi(cmd.w*33151.),arm)
	for i in 3:
		packet.encode_u16([2,4,8][i],roundi((1.+cmd[i])*16575.5))
	if tx.put_packet(packet)!=OK:return false
	var until := Time.get_ticks_usec()+200000
	while host.rx._peer.get_available_packet_count()==0:
		if Time.get_ticks_usec()>=until:return false
		OS.delay_usec(20)
	number+=1
	if realtime:
		host._process((Time.get_ticks_usec()-host.last)*.000001)
		return true
	var ms:=roundi(number*1000./60.)-roundi((number-1)*1000./60.)
	host.radio_clock+=ms
	host.last=Time.get_ticks_usec()-ms*1000
	host._process(ms*.001)
	return true
func neutral(frames: int, arm: bool) -> bool:
	for j in frames:
		if not frame(Vector4.ZERO,arm):return false
		if realtime:await RenderingServer.frame_post_draw
	return true

func anchor(pos:Vector3,velocity:Vector3,duration:float):
	pts.append(pos)
	flows.append(velocity)
	when.append((when.back() if when.size() else 0.)+duration)

func plan():
	anchor(host.pose,Vector3.ZERO,0.)
	anchor(Vector3(0.,3.,63.),Vector3(0.,1.,-5.),1.8)
	for j in 26:
		var i := j%8
		var gate:Dictionary=sim.circuit.gates[i]
		var basis:Dictionary=sim.Course.gate_basis(gate)
		var pos:Vector3=gate.position
		if gate.type=="flag":pos+=basis.right*3.*sim.Course.flag_outside_sign(sim.circuit.gates,i,true)
		var v:Vector3=basis.forward
		v.y*=.44
		v=v.normalized()
		var dt:float=pts[-1].distance_to(pos)/speed*1.13
		anchor(pos,v*speed,dt)
func at(t:float)->Vector3:
	if t<=0.:return pts[0]
	var j:=1
	while j<when.size()-1 and t>when[j]:j+=1
	var dt:float=when[j]-when[j-1]
	var u:float=(t-when[j-1])/dt
	var k:=1.-u
	return pts[j-1]*((1.+2.*u)*k*k)+flows[j-1]*(u*k*k*dt)+pts[j]*(u*u*(3.-2.*u))-flows[j]*(u*u*k*dt)
func pilot(t:float)->Vector4:
	var pos:Vector3=host.pose
	var vel:Vector3=host.live_result[6]
	var body:Quaternion=host.live_result[1]
	# A cubic trajectory uses the course gate bases. The pilot reacts to
	# measured pose and velocity with bounded AETR stick commands.
	var goal:=at(t)
	var v:Vector3=(at(t+.08)-at(t-.08))/.16
	var acc:Vector3=(at(t+.35)+at(t-.35)-goal*2.)/.1225
	var err:Vector3=goal-pos
	worst=maxf(worst,err.length())
	var a:Vector3=err*3.8+(v-vel)*3.1+acc+v*.12
	var up:=Vector3(clampf(a.x,-9.,9.),clampf(9.81+a.y,6.,16.),clampf(a.z,-9.,9.)).normalized()
	var local:=body.inverse()*up
	var heading:Vector3=body.inverse()*(at(t+.48)-pos)
	var turn:=atan2(heading.x,-heading.z)
	trim=clampf(trim+.0001*clampf(err.y,-1.,1.),.2,.4)
	var thrust:=trim+err.y*.056+(v.y-vel.y)*.067+acc.y*.011+(1.-up.y)*.16
	if t<1.:turn=0.
	return Vector4(clampf(3.5*local.x,-.35,.35),clampf(-3.5*local.z,-.35,.35),clampf(turn*.90,-.4,.4),clampf(thrust,.10,.72))
func run():
	if realtime and DisplayServer.get_name()=="headless":
		printerr("Real-time race needs a rendering backend.")
		quit(9)
		return
	host=load("res://main.tscn").instantiate()
	root.add_child(host)
	host.set_process(false)
	if not host.initialized:quit(2);return
	host.menu.test_only=true
	var index := int(OS.get_environment("NB4_AIRCRAFT")) if OS.has_environment("NB4_AIRCRAFT") else 1
	if index<0 or index>=4:quit(8);return
	host.prefs.choose(index)
	if realtime:
		# Let the stock hangar draw before opening Race and the radio menu.
		host.prefs.show_sticks=true
		for j in 8:await RenderingServer.frame_post_draw
	host.deck.launch(true,true)
	sim=host.session
	loop=sim.loop
	if realtime:
		for j in 12:await RenderingServer.frame_post_draw
	else:
		host.radio_clock=5000
	if not host.rx.start_test_listener("tbs",0,"127.0.0.1"):quit(3);return
	host.rx.auto_activate=false
	host.rx.target="127.0.0.1"
	tx.set_dest_address(host.rx.target,host.rx.bound_port)
	if not await neutral(18,false):quit(4);return
	host.menu.fly.pressed.emit()
	if not await neutral(230,false):quit(5);return
	if not await neutral(15,true):quit(6);return
	if not host.telemetry.armed or sim.countdown():print("arm ",host.status);quit(7);return
	plan()
	start_ms=host.elapsed
	var prev:int=loop.next_gate
	var total:=0.
	var spans: Array[int]=[]
	var start:=Time.get_ticks_usec()
	var last:=start
	var over:=0
	var losses:int=host.rx.loss_count
	while total<when[-2]+3.0 and number<8000:
		var cmd:=pilot(total)
		if not frame(cmd,true):
			fail="packet"
			break
		if realtime:
			var processed:=Time.get_ticks_usec()
			await RenderingServer.frame_post_draw
			var now:=Time.get_ticks_usec()
			var dt:=now-last
			spans.append(dt)
			if dt*30>1000000:
				over+=1
				print("LATE t=",total," us=",dt," draw_us=",now-processed," cpu_us=",processed-last)
			last=now
		if host.live_result.is_empty() or host.rx.loss_count!=losses:
			fail="unexpected reset or radio interruption"
			break
		total=(host.elapsed-start_ms)*.001
		if prev!=loop.next_gate or loop.state==sim.Loop.State.FINISHED:
			count+=1
			print("PASSED ",count," gate ",prev+1," t=",snappedf(total,.01)," pos=",host.pose," v=",snappedf(host.live_result[6].length(),.01)," worst=",snappedf(worst,.01))
			prev=loop.next_gate
			worst=0.
		if loop.state==sim.Loop.State.FINISHED:break
		if total>1. and (host.impact_speed>1. or worst>5. or not host.telemetry.armed or total>when[count+2]+1.):
			print("BREAK t=",total," pos=",host.pose," target=",at(total)," v=",host.live_result[6]," cmd=",cmd," impact=",host.impact_speed," status=",host.status," missed=",loop.missed_count)
			fail="deviation"
			break
	if realtime and not spans.is_empty():
		spans.sort()
		var seconds:=(last-start)*.000001
		print("NB4_TIMED ",JSON.stringify({"seconds":seconds,"frames":spans.size(),"fps":spans.size()/seconds,
			"p99_us":spans[ceili(.99*spans.size())-1],"max_us":spans.back(),"over_33ms":over,
			"audio_skips":host.rotors.skips,"gates":count,"misses":loop.missed_count,
			"impacts":host.live_result[8] if not host.live_result.is_empty() else -1,
			"scale":root.scaling_3d_scale,"laps":loop.lap_times_ms}))
	if loop.missed_count or host.live_result.is_empty() or host.live_result[8]>0:fail+=" collision or miss"
	if count!=25 or loop.lap_times_ms.size()!=3 or not loop.is_new_pb or not sim.pb().has("total_time_ms"):fail+=" incomplete"
	print("NB4_CIRCUIT aircraft=",host.prefs.key()," packets=",number," passed=",count," miss=",loop.missed_count," times=",loop.lap_times_ms," total_ms=",loop.total_time_ms," failure=",fail)
	if fail.is_empty():
		if host.deck.tab!="finish" or not host.sticks.paused or absf(loop.holeshot_ms+loop.lap_times_ms.reduce(func(x,y):return x+y,0.)-loop.total_time_ms)>.01:fail="timing"
		host.deck.widgets.reset.pressed.emit()
		if not sim.ghost_on or not sim.countdown():fail="PB ghost missing"
		if not await neutral(230,false):fail="reset"
		if not await neutral(31,true):fail="rearm"
		if not host.telemetry.armed or not sim.ghost.running:fail="ghost launch"
		# Stay on the pad while the reference pulls ahead. Check both meshes
		# are visible in front of the lens, beyond the close-pass fade.
		var visible_frames:=0
		for j in 150:
			if not frame(Vector4.ZERO,true):
				fail="ghost packet"
				break
			if realtime:await RenderingServer.frame_post_draw
			if sim.ghost.visible and sim.ghost._ribbon.get_surface_count()>0 and \
					host.camera.is_position_in_frustum(sim.ghost.pose.origin):
				visible_frames+=1
		if not visible_frames or host.rx.loss_count!=losses or not host.telemetry.armed:
			fail="ghost not visible or flight interrupted"
		print("NB4_GHOST in_view=",visible_frames," losses=",host.rx.loss_count-losses)
		print("NB4_RESTART ",host.prefs.key()," ghost=",sim.ghost.running," feedback=",fail)
	tx.close()
	host.rx.disconnect_radio()
	host.open_hangar()
	await create_timer(.25).timeout
	quit(1 if not fail.is_empty() else 0)
