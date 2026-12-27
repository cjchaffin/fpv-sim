extends SceneTree
## Local channels, cache and recovery checks. No request can leave the loopback peer.
var h
var rx
var p
var sample = preload("res://radio_check.gd").new()
var tx := PacketPeerUDP.new()
var failures := 0
var packets := 0
const MID := 16576
const MAXIMUM := 33151
const LOW := 2063

func _init():
	call_deferred("run")

func check(ok: bool, label: String):
	if not ok:
		failures+=1
		printerr("NB4_RADIO_FAIL ",label)

func send(count: int,arm: bool,mode:=0,turtle:=0,raw:=LOW,roll:=MID):
	var data: PackedByteArray=sample.frame(raw,arm,roll)
	data.encode_u16(12,mode)
	data.encode_u16(14,turtle)
	for j in count:
		if tx.put_packet(data)!=OK:
			check(false,"loopback")
			return
		packets+=1
		var until:=Time.get_ticks_usec()+200000
		while rx._peer.get_available_packet_count()==0 and Time.get_ticks_usec()<until:
			OS.delay_usec(10)
		h.last=Time.get_ticks_usec()-20000
		h.radio_clock+=20
		h._process(.020)

func tick(ms: int,arm:=false,w:=0.,x:=0.) -> Array:
	var res: Array=[]
	while ms>0:
		var t:=mini(10,ms)
		res=p.advance(t,Vector4(x,0,0,w),arm)
		if res.size()!=9:
			check(false,"firmware step")
			return []
		ms-=t
	return res

func invert():
	h.restart()
	p.level(0)
	tick(500)
	tick(210,true)
	tick(415,true,.45)
	tick(235,true,.16,1.)
	tick(130,true,.08)
	var res:=tick(2800)
	check(p.turtle_ready() and (res[1]*Vector3.UP).y<-.85,"inverted rest")
	h.telemetry=p.instruments()
	h.present(res)

func run():
	h=load("res://main.tscn").instantiate()
	root.add_child(h)
	h.set_process(false)
	h.menu.test_only=true
	h.open_radio()
	rx=h.rx
	p=h.pilot
	h.radio_clock=20000
	if not rx.start_test_listener("tbs",0,"127.0.0.1"):
		quit(2)
		return
	rx.auto_activate=false
	rx.target="127.0.0.1"
	tx.set_dest_address(rx.target,rx.bound_port)
	check(rx.set_bindings(5,6,7) and not rx.set_bindings(5,6,6),"distinct AUX")
	rx.restore_cal=Vector2i(LOW,31087)
	send(14,true)
	check(rx.tango_range.y==0,"no calibration restore with arm high")
	send(12,false,0,0,9452)
	check(rx.tango_range.y==0,"no calibration restore with throttle high")
	send(12,false)
	check(rx.tango_range==Vector2i(LOW,31087) and rx.sticks.w==0.,"restore at idle")
	h.begin_radio()
	send(40,false)
	check(rx.radio_ready,"ready")
	send(20,true,0,MAXIMUM)
	send(22,true)
	check(not rx.radio_armed and not h.telemetry.armed,"simultaneous arm and Turtle inhibited")
	send(30,false)
	send(18,true,0,MID)
	check(not rx.radio_armed and not h.telemetry.armed,"ambiguous Turtle inhibited")
	send(32,false)
	send(18,true)
	check(rx.radio_armed and h.telemetry.armed and h.telemetry.mode==0,"Acro")
	send(18,true,MID)
	check(h.telemetry.mode==1,"Angle")
	send(18,true,MAXIMUM)
	check(h.telemetry.mode==2,"Horizon")
	send(9,true,0,MAXIMUM)
	check(h.telemetry.armed and not h.telemetry.turtle,"no in-air flip")
	h.pause_session()
	h.resume_session()
	var keep: int=h.elapsed
	send(20,true)
	check(h.need_edge and h.elapsed==keep and not h.sticks.armed,"held-high resume inhibited")
	send(25,false)
	send(20,true)
	check(not h.need_edge and h.telemetry.armed and h.elapsed>keep,"fresh edge resumes")
	send(32,false)
	check(not h.telemetry.armed and not h.switch_flip(true),"upright flip inhibited")
	invert()
	send(12,false,0,MAXIMUM)
	check(h.telemetry.turtle and not h.telemetry.armed,"select while inverted")
	send(33,false,0,MAXIMUM)
	send(8,true,0,MAXIMUM)
	check(rx.radio_armed and not h.telemetry.armed and not h.telemetry.cut,"recovery only")
	send(28,true,0,MAXIMUM,LOW,MAXIMUM)
	check(h.telemetry.cut and not h.telemetry.armed,"reverse stops")
	send(14,true,0,0)
	check(not h.telemetry.armed and h.telemetry.turtle,"latch until disarm")
	send(95,false)
	check(not h.telemetry.turtle and (h.live_result[1]*Vector3.UP).y>.85,"landed upright")
	send(20,true)
	check(h.telemetry.armed,"rearmed")
	send(25,false)
	invert()
	send(33,false,0,MAXIMUM)
	send(8,true,0,MAXIMUM)
	send(4,true,0,MAXIMUM,8300)
	check(h.telemetry.cut and not h.telemetry.armed,"throttle cuts recovery")
	h.radio_clock+=301
	h.last=Time.get_ticks_usec()-20000
	h._process(.020)
	check(not h.telemetry.turtle and not h.telemetry.armed and not h.sticks.armed,"loss resets recovery")
	tx.close()
	rx.disconnect_radio()
	h.open_hangar()
	print("NB4_RADIO packets=",packets," failures=",failures)
	quit(failures)
