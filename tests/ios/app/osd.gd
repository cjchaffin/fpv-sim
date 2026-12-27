extends RefCounted

const DISPLAY = preload("res://BarlowCondensed-Bold.ttf")
const GOLD := Color("ffc564")
const MINT := Color("89f4dd")
const PAPER := Color("f4f6ef")
const GLASS := Color("081820bf")
var target
var h := 0.
var a := Rect2()

func stamp(at: Vector2,text: String,width: float,fs: float,tint := PAPER,align := HORIZONTAL_ALIGNMENT_CENTER):
	var px := maxi(11,roundi(fs))
	target.draw_string_outline(DISPLAY,at,text,align,width,px,maxi(2,roundi(px*.17)),Color("08151fe8"))
	target.draw_string(DISPLAY,at,text,align,width,px,tint)

func flip_button(host) -> Rect2:
	var safe: Rect2 = host.sticks.bounds
	return Rect2(safe.position+safe.size*Vector2(.813,.17),safe.size*Vector2(.177,.125))

func key(rect: Rect2,text: String,tint := PAPER):
	target.draw_rect(rect,GLASS)
	stamp(rect.position+Vector2(0,rect.size.y*.62),text,rect.size.x,minf(h*.043,rect.size.x*.156),tint)

func controls(axes: Vector4,centres: Array,r: float):
	for i in 2:
		var p: Vector2 = centres[i]
		target.draw_circle(p,r,Color("09192850"))
		target.draw_arc(p,r,0,TAU,56,Color("e6f3f5aa"),maxf(1.,r*.02),true)
		target.draw_line(p-Vector2.UP*r,p+Vector2.UP*r,Color("ffffff4d"))
		target.draw_line(p-Vector2.RIGHT*r,p+Vector2.RIGHT*r,Color("ffffff4d"))
		var v := Vector2(axes.z,1.-2.*axes.w) if i==0 else Vector2(axes.x,-axes.y)
		target.draw_circle(p+v*r,r*.14,GOLD)

func race(host):
	var loop = host.session.loop
	if host.session.countdown():
		stamp(a.position+Vector2(0,h*.44),loop.countdown_label(),a.size.x,h*.18,GOLD)
		stamp(a.position+Vector2(0,h*.55),"ARM OFF    /    WAIT FOR GO",a.size.x,h*.044)
		return
	var gate: Dictionary = host.session.circuit.gates[loop.next_gate]
	var label: String = loop.target_gate_label()
	if loop.next_gate!=0:label += "    "+str(gate.label).to_upper()
	var dist: float = host.pose.distance_to(gate.position)
	var miss: bool = loop.missed_banner_remaining>0 and loop.missed_gate==loop.next_gate
	if miss:label = "MISSED    /    "+label
	var time: String = loop.format_time_ms(loop.lap_elapsed_ms)
	stamp(a.position+Vector2(0,h*.201),"LAP %d / 3      %s      %s   ·   %.0f M"%[loop.current_lap,time,label,dist],a.size.x,h*.044,Color("ff9974") if miss else MINT)
	var p: Vector2 = host.camera.unproject_position(gate.position)
	if host.camera.is_position_behind(gate.position) or not a.grow(-h*.05).has_point(p):
		var local: Vector3 = host.camera.to_local(gate.position)
		var right := local.x>=0.
		var edge := Vector2(a.end.x-h*.12 if right else a.position.x,h*.52+a.position.y)
		stamp(edge,"›" if right else "‹",h*.12,h*.15,GOLD)
	elif dist>12.:
		var u := h*.018
		p.y -= h*.052
		target.draw_colored_polygon(PackedVector2Array([p+Vector2(-u,-u),p+Vector2(u,-u),p+Vector2(0,u)]),GOLD)

func draw(host):
	target = host.hud
	var sticks = host.sticks
	var rx = host.rx
	var info: Dictionary = host.telemetry
	var pref = host.prefs
	var session = host.session
	a = sticks.bounds
	h = a.size.y
	var centre := a.get_center()
	var fs := h*.045
	var wide := a.size.x
	var title: String = pref.MODES[clampi(info.mode,0,2)].to_upper()
	var active: bool = not host.live_result.is_empty() and host.live_result[2] and not host.need_edge
	if not active:title = pref.MODES[pref.mode].to_upper()
	var label := "DISARM" if sticks.armed else ("ARM" if sticks.ready and not sticks.paused else "WAIT")
	if not sticks.armed and sticks.ready and not sticks.paused and sticks.axes.length()>.03:label = "CENTER"
	var keys: Array = ["STOP" if host.use_radio else label,"RADIO" if sticks.paused else "RESET","FLY" if sticks.paused else "PAUSE"]
	for i in 3:
		key(sticks.buttons[i].grow(-h*.006),keys[i],GOLD if i==0 and not active else PAPER)
	if pref.osd:
		var pad: String = session.pad_name().to_upper()
		stamp(a.position+Vector2(h*.015,h*.063),pad,wide*.27,h*.044,PAPER,HORIZONTAL_ALIGNMENT_LEFT)
		var callout: String = pref.info().name.to_upper()+"    /    "+title
		stamp(Vector2(a.end.x-wide*.28,a.position.y+h*.063),callout,wide*.267,h*.039,MINT,HORIZONTAL_ALIGNMENT_RIGHT)
		var v: float = host.live_result[3] if not host.live_result.is_empty() else info.volts
		var speed: float = host.live_result[6].length()*3.6 if not host.live_result.is_empty() else 0.
		var s: int = int(session.flight_ms/1000.)
		var timer := "%02d:%02d"%[int(s/60.),s%60]
		var text := "%s    %4.1f V    %4.0f mAh    %s    %3.0f km/h    %4.1f m"%["HOLD" if info.hold else "BAT",v,info.mah,timer,speed,host.pose.y]
		stamp(a.position+Vector2(0,h*.968),text,wide,minf(fs,wide*.019),Color("ff9776") if v>0 and v/info.cells<pref.sets[pref.key()][21]*.01 else PAPER)
		for dir in [Vector2.UP,Vector2.RIGHT]:
			target.draw_line(centre-dir*h*.015,centre+dir*h*.015,Color("08121aee"),4)
			target.draw_line(centre-dir*h*.015,centre+dir*h*.015,PAPER,1.7)
	if not host.use_radio:
		controls(sticks.axes,sticks.centers,sticks.radius)
	elif pref.show_sticks:
		controls(sticks.axes,[a.position+Vector2(h*.14,h*.82),a.end-Vector2(h*.14,h*.18)],h*.095)
	if session.racing:race(host)
	var notice: String = host.warning
	if host.impact_speed>1.:notice = "IMPACT    %.1f m/s"%host.impact_speed
	if info.turtle:
		notice = "TURTLE    /    "+("DISARM   ·   TURTLE OFF" if info.cut else "ROLL OR PITCH   ·   ZERO THROTTLE" if sticks.armed else "ARM AT IDLE TO FLIP")
	if (info.ready or info.turtle) and (not host.use_radio or rx.turtle_binding==0):
		key(flip_button(host),"TURTLE OFF" if info.turtle else "TURTLE",GOLD)
	if host.need_edge:
		notice = "PAUSED    /    ARM OFF THEN ON AT IDLE" if host.use_radio else "PAUSED    /    CENTER AND TAP ARM"
	elif info.soc<=0:notice = "EMPTY    /    RESET FOR A FRESH PACK"
	elif session.racing and session.loop.go_banner_remaining>0:notice = "GO"
	if not notice.is_empty():
		stamp(a.position+Vector2(0,h*.31),notice,wide,h*.052,GOLD)
	if not active and not info.turtle and not session.countdown() and not host.need_edge:
		var hint := "DISARMED"
		if host.use_radio:
			hint = "LINK LOST    /    RESET OR OPEN RADIO" if not rx.is_active() else ("READY    /    ARM ON" if rx.radio_ready else "ARM OFF    ·    CENTER    ·    THROTTLE LOW")
			if rx.is_active() and rx.turtle_required() and not rx.turtle_switch_safe:hint = "TURTLE OFF    ·    ARM OFF"
		elif sticks.paused:hint = "TAP FLY"
		elif sticks.ready:hint = "READY"
		stamp(a.position+Vector2(0,h*.834),hint,wide,h*.041,GOLD)
	target = null
