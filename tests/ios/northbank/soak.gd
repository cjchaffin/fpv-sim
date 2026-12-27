extends SceneTree
## Sustained wall-clock radio exercise. Synthetic TBS-style frames are sent
## ONLY to the isolated receiver's ephemeral IPv4 loopback socket.
var host
var tx := PacketPeerUDP.new()
var sample = preload("res://radio_check.gd").new()
var frames := 0
var packets := 0
var failures := 0
var armed_frames := 0
var worst_restart := 0
var spans: Array[int] = []
var timestamp := 0
var start := 0
var scheduled := 0
var cycles := 0
var actual_impact := false
var lost := 0
var mode := "auto"

func _init():
	call_deferred("run")

func check(ok: bool, label: String):
	if not ok:
		if failures < 12:
			printerr("SOAK_FAIL ",label," | ",host.status," / ",host.rx.summary())
		failures += 1

func tap(i: int):
	var event := InputEventScreenTouch.new()
	event.index = 12
	event.position = host.sticks.buttons[i].get_center()
	event.pressed = true
	var t := Time.get_ticks_usec()
	host._input(event)
	worst_restart = maxi(worst_restart,Time.get_ticks_usec()-t)
	event.pressed = false
	host._input(event)

func tick(raw: int, arm: bool, transmit := true):
	# Send 93 synthetic samples/s on average, including multiple datagrams
	# between 60 Hz polls. No public interface, discovery or activation.
	var now := Time.get_ticks_usec()
	var goal := (now-start)*93/1000000+1
	while scheduled < goal:
		scheduled += 1
		if transmit:
			check(tx.put_packet(sample.frame(raw,arm)) == OK,"send")
			packets += 1
	host._process(.016667)
	if host.status.begins_with("ARMED"):
		armed_frames += 1
	if host.impact_speed > 4.:
		actual_impact = true
	frames += 1
	await RenderingServer.frame_post_draw
	var end := Time.get_ticks_usec()
	if timestamp > 0:
		spans.append(end-timestamp)
	timestamp = end

func hold(n: int, raw: int, arm: bool, transmit := true):
	for i in n:
		await tick(raw,arm,transmit)

func session(pad: int, long_run: bool):
	host.open_radio()
	host.change_pad(pad-host.site.pad_index)
	var origin: Vector3 = host.pose
	await hold(16,0,false)
	check(host.rx.is_active() and host.rx.arm_switch_safe,"active off")
	# Use the real radio menu's guarded FLY button.
	var fly: Button = host.menu.get_child(1).get_child(2)
	fly.pressed.emit()
	check(not host.menu.visible and not host.sticks.paused,"fly")
	await hold(42,0,false)
	check(host.rx.radio_ready and not host.sticks.armed,"ready")
	await hold(13,0,true)
	check(host.status.begins_with("ARMED"),"switch arm")
	await hold(24,14918,true)
	check(host.pose.y>origin.y+.20,"lift")
	if pad==3:
		await hold(60,26520,true)
		check(actual_impact,"impact response")
	else:
		# Regulate collective only from the observed telemetry. The craft is
		# never snapped to position, velocity or attitude by the test.
		var previous: float = host.pose.y
		var velocity := 0.
		for i in (426 if long_run else 40):
			var altitude: float = host.pose.y
			velocity = lerpf(velocity,(altitude-previous)*60.,.28)
			previous = altitude
			var throttle := clampf(.27+.042*(origin.y+3.-altitude)-.067*velocity,.08,.58)
			await tick(roundi(throttle*33151.),true)
			check(host.sticks.armed and host.pose.y>origin.y+.12,"continued flight")
	tap(1)
	check(not host.sticks.armed and not host.sticks.ready and host.pose==origin,"reset to selected pad")
	await hold(43,0,true)
	check(not host.sticks.armed and not host.rx.radio_ready,"high switch remains blocked")
	await hold(24,0,false)
	check(host.rx.radio_ready,"new low")
	await hold(12,0,true)
	check(host.status.begins_with("ARMED"),"rearm")
	if cycles%4==0:
		var before: int = host.rx.loss_count
		await hold(21,0,true,false)
		check(not host.sticks.armed and host.rx.loss_count>before,"silence timeout")
		lost += 1
		await hold(43,0,true)
		check(not host.sticks.armed and not host.rx.radio_ready,"high reconnect")
	else:
		tap(0)
		await hold(8,0,true)
		check(not host.sticks.armed,"stop")
	await hold(15,0,false)
	check(host.site.pad_index==pad and host.initialized,"same selection after recovery")
	cycles += 1

func run():
	host = load("res://main.tscn").instantiate()
	root.add_child(host)
	host.set_process(false)
	if not host.initialized:
		quit(2)
		return
	host.menu.test_only = true
	if OS.get_environment("KILN_TBS")=="1":
		mode = "tbs"
	if not host.rx.start_test_listener(mode,0,"127.0.0.1"):
		quit(3)
		return
	host.rx.target = "127.0.0.1"
	host.rx.auto_activate = false
	# The initial CH5 binding increments the same interlock generation as
	# a timeout. Count only changes after the loopback listener is ready.
	var initial: int = host.rx.loss_count
	tx.set_dest_address("127.0.0.1",host.rx.bound_port)
	for i in 10:
		await RenderingServer.frame_post_draw
	var duration := maxi(1,int(OS.get_environment("KILN_SECONDS")))
	start = Time.get_ticks_usec()
	while cycles<2 or Time.get_ticks_usec()-start < duration*1000000:
		await session((cycles+3)%11,duration>40)
		if failures:
			break
		if cycles%5==0:
			print("SOAK elapsed_s=",(Time.get_ticks_usec()-start)/1000000.," cycles=",cycles," errors=",failures)
	var seconds := (Time.get_ticks_usec()-start)/1000000.
	check(host.rx.loss_count-initial==lost,"only deliberate interruptions")
	check(worst_restart<1000000,"sub-second reset")
	check(host.rx.other_packets==0 and host.rx.invalid_packets==0,"loopback only")
	host._notification(Node.NOTIFICATION_APPLICATION_PAUSED)
	check(host.sticks.paused and not host.sticks.armed and not host.rx.is_listening(),"suspend")
	host._notification(Node.NOTIFICATION_APPLICATION_RESUMED)
	check(host.sticks.paused and not host.sticks.armed and not host.rx.radio_ready and host.menu.visible,"resume")
	tx.close()
	spans.sort()
	var result := {"mode":mode,"frames":frames,"seconds":seconds,"fps":frames/seconds,"packets":packets,
		"synthetic_losses":lost,"cycles":cycles,"armed_frames":armed_frames,"max_reset_us":worst_restart,
		"scheduled":scheduled,"detected_impact":actual_impact,"p50_us":spans[spans.size()/2],
		"p95_us":spans[ceili(.95*spans.size())-1],"p99_us":spans[ceili(.99*spans.size())-1],
		"max_us":spans.back(),"failures":failures,"scale":root.scaling_3d_scale}
	print("NB_SOAK ",JSON.stringify(result))
	# Release the dummy mixer after the timed sample, before process exit.
	host.rotors.silence()
	await create_timer(.25).timeout
	quit(mini(failures,99))
