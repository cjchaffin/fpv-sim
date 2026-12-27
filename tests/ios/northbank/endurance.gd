extends SceneTree
## One continuous discharge, flying gentle figure eights at the Northbank test
## field. This external regression driver is never shipped. It can only write
## synthetic stick frames to a Godot loopback listener, never to hardware.
var host
var sample = preload("res://radio_check.gd").new()
var tx := PacketPeerUDP.new()
var realtime := false
var fail := ""
var number := 0
var hover := .27
var velocity := Vector3.ZERO
var path := 0.
var origin: Vector3
var max_error := 0.
var highest := 0.
var lowest := 1000.
var spans: Array[int] = []

func _init():
	call_deferred("run")

func move_sticks(command: Vector4, arm: bool) -> bool:
	var frame: PackedByteArray = sample.frame(roundi(command.w*33151.),arm)
	for i in 3:
		frame.encode_u16([2,4,8][i],roundi((1.+command[i])*16575.5))
	if tx.put_packet(frame) != OK:
		return false
	var wait_until := Time.get_ticks_usec()+200000
	while host.rx._peer.get_available_packet_count()==0:
		if Time.get_ticks_usec()>wait_until:
			return false
		OS.delay_usec(10)
	number += 1
	if not realtime:
		var ms := roundi(1000.*number/60.)-roundi(1000.*(number-1)/60.)
		host.radio_clock += ms
		host.last = Time.get_ticks_usec()-ms*1000
	host._process(1./60.)
	return true

func idle(count: int, armed: bool):
	for i in count:
		if not move_sticks(Vector4.ZERO,armed):
			fail="loopback"
			return
		if realtime:
			await RenderingServer.frame_post_draw

func control(t: float, dt: float) -> Vector4:
	var turn := maxf(0.,t-6.)*TAU/21.
	var target := origin+Vector3(9.*sin(turn),5.+sin(turn*.5),-4.*sin(2.*turn))
	var error: Vector3 = target-host.pose
	if t>6.:
		max_error = maxf(max_error,error.length())
	var body: Quaternion = host.camera.quaternion*Quaternion(Vector3.RIGHT,deg_to_rad(-12.))
	var target_up := Vector3(.105*error.x-.19*velocity.x,1.,.105*error.z-.19*velocity.z).normalized()
	var local_up := body.inverse()*target_up
	hover = clampf(hover+dt*.006*clampf(error.y,-1.,1.),.16,.55)
	return Vector4(clampf(3.5*local_up.x,-.19,.19),clampf(-3.5*local_up.z,-.19,.19),0.,
		clampf(hover+.042*error.y-.057*velocity.y,.10,.62))

func run():
	host = load("res://main.tscn").instantiate()
	root.add_child(host)
	host.set_process(false)
	if not host.initialized:
		quit(2)
		return
	host.menu.test_only=true
	host.open_radio()
	host.change_pad(4)
	origin=host.pose
	if host.site.meta.pads[4][0]!="field" or not host.rx.start_test_listener("tbs",0,"127.0.0.1"):
		quit(3)
		return
	host.rx.target="127.0.0.1"
	host.rx.auto_activate=false
	tx.set_dest_address("127.0.0.1",host.rx.bound_port)
	realtime = OS.get_environment("KILN_REALTIME")=="1"
	if not realtime:
		host.radio_clock=10000
	if realtime:
		for i in 10:
			await RenderingServer.frame_post_draw
	await idle(30,false)
	var fly: Button = host.menu.get_child(1).get_child(2)
	fly.pressed.emit()
	await idle(48,false)
	var losses: int = host.rx.loss_count
	await idle(15,true)
	if not host.status.begins_with("ARMED") or fail!="":
		printerr("ENDURANCE_FAIL arm ",host.status)
		quit(4)
		return
	var start := Time.get_ticks_usec()
	var stamp := start
	var dur := maxi(15,int(OS.get_environment("KILN_SECONDS")))
	var begin: int = host.elapsed
	var last_report := 0
	var dt := 1./60.
	var t := 0.
	while t < dur:
		var before: Vector3 = host.pose
		var input := control(t,dt)
		if not move_sticks(input,true):
			fail="packet"
			break
		if realtime:
			await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		spans.append(now-stamp)
		dt = clampf((now-stamp)/1000000.,.004,.08) if realtime else 1./60.
		stamp = now
		t=(host.elapsed-begin)/1000.
		path += before.distance_to(host.pose)
		velocity=velocity.lerp((host.pose-before)/dt,.37)
		if not host.status.begins_with("ARMED") or host.rx.loss_count!=losses or t<0:
			fail="interruption"
			break
		if host.impact_speed>1. or (t>3. and host.pose.y<origin.y+.5) or host.pose.distance_to(origin)>30.:
			fail="outside course"
			break
		if t>3.:
			lowest=minf(lowest,host.pose.y)
		highest=maxf(highest,host.pose.y)
		if floori(t/30)>last_report:
			last_report=floori(t/30)
			print("CONTINUOUS ",host.status," / ",snappedf(path,.01)," m path")
	var seconds := (stamp-start)/1000000.
	var final_status: String = host.status
	var skips: int = host.rotors.skips
	var samples: int = host.rotors.produced
	if fail=="" and (path<dur or max_error>10.):
		fail="tracking"
	if fail=="" and OS.get_environment("KILN_RETRY")=="1":
		host.pause_session()
		var s = host.session
		if s.live.start_tick<=0 or not s.watch(s.live) or not s.can_retry():
			printerr("RETRY_FAIL run with KILN_SECONDS=135")
			quit(8)
			return
		s.seek(s.live.end_tick-8625)
		var begin_replay := Time.get_ticks_usec()
		if not s.start_retry():
			printerr("RETRY_FAIL ",s.error)
			quit(9)
			return
		while s.rebuilding:s.rebuild_slice()
		print("REBUILT ",s.rewind_tick,"ms in ",(Time.get_ticks_usec()-begin_replay)/1000.,"ms error=",s.error)
		if not s.error.is_empty() or not host.need_edge or host.elapsed!=s.rewind_tick:
			fail="resimulation"
		host.resume_session()
		var pose: Vector3 = host.pose
		await idle(24,true)
		if not host.need_edge or pose.distance_to(host.pose)>.001:fail="rearm guard"
		await idle(44,false)
		if host.sticks.armed or not host.rx.radio_ready:fail="off"
		await idle(15,true)
		if not host.status.begins_with("ARMED"):fail="rearm"
	elif fail=="":
		await idle(53,false)
		if host.sticks.armed or host.pilot.instruments().armed or not host.rx.radio_ready:
			fail="switch off"
		# Disarming lets a crashed aircraft settle for Turtle. Reset separately.
		host.restart()
		await idle(53,false)
		if host.pose.distance_to(origin)>.02 or not host.rx.radio_ready:
			fail="reset"
		await idle(12,true)
		if not host.status.begins_with("ARMED"):
			fail="rearm"
	spans.sort()
	print("NB_CONTINUOUS ",JSON.stringify({"seconds":seconds,"sim_s":t,"real_time":realtime,"height_min":lowest,
		"height_max":highest,"distance_m":path,"max_error":max_error,"last":final_status,"packets":number,
		"max_us":spans.back(),"p99_us":spans[ceili(spans.size()*.99)-1],"frames":spans.size(),
		"scale":root.scaling_3d_scale,"audio_skips":skips,"samples":samples,"fps":(spans.size()/maxf(.001,seconds) if realtime else null),"failure":fail}))
	tx.close()
	host.rx.disconnect_radio()
	host.open_radio()
	# Release the dummy mixer after the timed sample, before process exit.
	host.rotors.silence()
	await create_timer(.25).timeout
	quit(0 if fail=="" else 1)
