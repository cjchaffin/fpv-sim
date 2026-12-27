extends RefCounted
## Draw the host's latest setup sample. This view never polls, arms or edits a profile.

const CHANNELS=["Roll","Pitch","Throttle","Yaw"]
const SLOTS=["X","Y","Z","R","U","V","S1","S2"]
const TINT=[Color("fff0cf"),Color("dbbaff"),Color("79efd4"),Color("ff995c")]

# SimITL takes normalized AETR. This scale is a display equivalent.
static func rc_equivalent(value:float,throttle:bool) -> int:
	return roundi(1000.+1000.*value) if throttle else roundi(1500.+500.*value)

static func _signed(value:float) -> String:
	# A deadband can leave signed zero. Keep an idle channel visually still.
	return "0.000" if absf(value)<.0005 else "%+.3f"%value

static func _bar(d,x,y,span,enabled,value,tint,throttle=false):
	var start=x if throttle else x+span*.5
	d.tile(x,y-3,span,6,Color("ffffff25"))
	if not enabled:return
	var end=start+value*span*(1. if throttle else .5)
	if not throttle:d.line(start,y-9,start,y+9,d.MUTED)
	if end!=start:d.tile(minf(start,end),y-3,absf(end-start),6,tint)
	d.tile(clampf(end-2,x,x+span-4),y-8,4,16,tint)

static func draw(d,x,y,wide):
	var sim=d.sim
	var r=sim.rx
	var wireless=sim.pilot.input=="udp"
	var wants_radio=wireless or sim.pilot.input=="radio"
	if wireless:
		var u=sim.udp
		r={"connected":u.is_active(),"calibrated":true,"sticks":u.sticks,
			"bound":u.has_aux_arm(),"safe":u.arm_switch_safe,"on":u.arm_switch_on,
			"deadband":u.deadband,"mask":(1<<mini(u.channel_count,8))-1,"axes":u.axes}
	var connected=r.get("connected",false)
	var mapped=connected and r.get("calibrated",false) and not r.get("calibrating",false)
	var active=mapped and wants_radio and sim.radio_active
	var status="RADIO SELECTED"
	var hint="Preview only. The quad stays disarmed during setup."
	if wireless:
		status="WI-FI UDP" if active else "WI-FI UDP INACTIVE"
		if not active:hint="Check the Wi-Fi link and assigned channels in Radio setup."
	elif not connected:
		status="RADIO DISCONNECTED" if wants_radio else "NO RADIO"
		hint="Reconnect the radio and rescan." if wants_radio else "Keyboard selected. Connect a USB joystick to preview its inputs."
	elif not mapped:
		status="CALIBRATING" if r.get("calibrating",false) else "CALIBRATION NEEDED"
		hint="Complete calibration in Radio setup to map the sticks."
	elif not wants_radio:
		status="KEYBOARD SELECTED"
		hint="The keyboard controls flight. Radio channels are shown for preview."
	elif not active:
		status="RADIO INACTIVE"
		hint="Select the radio in Radio setup before flying."
	elif r.get("mode_bound",false):
		hint="Flight mode    /    USB %s    /    %d µs" % [r.mode_mapping, r.mode_us]
	d.marker(x,y+19,"RECEIVER    /    "+status,d.LIME if active else d.AMBER)
	var arm="ARM SWITCH    —"
	if mapped:
		arm="ARM KEY    F"
		if r.bound:arm="ARM SWITCH    "+("ON" if r.on else ("OFF" if r.safe else "MID"))
		elif wireless and sim.udp.arm_required():arm="ARM SWITCH    MISSING"
	d.label(arm,x+wide,y+19,16,d.AMBER if mapped and r.bound and not r.safe else d.MUTED,d.MONO,2)

	var split=x+wide*.615
	var left_end=split-28
	var right=split+28
	d.line(split,y+45,split,y+339)
	d.label("MAPPED STICKS    /    AETR",x,y+60,15,d.MUTED,d.MONO)
	d.label("INPUT",left_end-115,y+60,15,d.MUTED,d.MONO,2)
	d.label("RC EQUIV.",left_end,y+60,15,d.MUTED,d.MONO,2)
	# The host supplies roll, pitch, yaw, throttle in Vector4 order.
	var v:Vector4=r.sticks if mapped else Vector4.ZERO
	var values=[v.x,v.y,v.w,v.z]
	for i in 4:
		var row=y+100+59*i
		var throttle=i==2
		var value:float=values[i]
		d.tile(x,row-5,9,9,TINT[i] if mapped else d.LINE)
		d.label(CHANNELS[i],x+20,row+7,21,d.WHITE,d.BOLD)
		_bar(d,x+119,row,left_end-x-325,mapped,value,TINT[i],throttle)
		var sample=("%.3f"%value if throttle else _signed(value)) if mapped else "—"
		d.label(sample,left_end-115,row+7,18,d.WHITE if mapped else d.MUTED,d.MONO,2)
		d.label(str(rc_equivalent(value,throttle)) if mapped else "—",left_end,row+7,20,TINT[i] if mapped else d.MUTED,d.MONO,2)
	var band="%.1f %%"%(100.*r.deadband) if mapped else "—"
	d.label("Deadband   "+band+"     /     Before simulated delay",x,y+329,18,d.MUTED,d.BODY,0,left_end-x)

	d.label("WI-FI CHANNELS" if wireless else "RAW USB AXES",right,y+60,15,d.MUTED,d.MONO)
	d.label("−1 TO +1",x+wide,y+60,15,d.MUTED,d.MONO,2)
	for i in 8:
		var row=y+94+i*33
		var present=connected and (int(r.mask)&(1<<i))!=0 and i<r.axes.size()
		var value:float=r.axes[i] if present else 0.
		d.label(str(i+1) if wireless else SLOTS[i],right,row+6,16,d.MUTED,d.MONO)
		_bar(d,right+39,row,x+wide-right-123,present,value,d.LIME)
		d.label(_signed(value) if present else "—",x+wide,row+6,16,d.WHITE if present else d.MUTED,d.MONO,2)

	d.line(x,y+358,x+wide,y+358)
	d.label(hint,x,y+404,23,d.WHITE,d.BOLD,0,wide-239)
	d.label("RC equivalents are estimates on a 1000–2000 scale.",x,y+440,19,d.MUTED,d.BODY,0,wide-239)
	d.button(x+wide-212,y+384,212,57,"t/rx/setup","Radio setup",not mapped)
