extends SceneTree
## Run in a disposable project containing only the view, this script and the three fonts.
const View=preload("res://aircraft/ReceiverView.gd")
const X=514.
const Y=265.
var checks=0
var failed=0

# Measure the real fonts without instantiating a gameplay scene or native extension.
class Deck:
	const WHITE=Color("fffaf6")
	const MUTED=Color("e4dbd6")
	const LIME=Color("fff1dd")
	const AMBER=Color("ffb567")
	const LINE=Color("fff5ec38")
	var BODY=FontFile.new()
	var BOLD=FontFile.new()
	var MONO=FontFile.new()
	var sim={}
	var labels=[]
	var text=[]
	var marks=[]
	var buttons=[]

	func label(value,x,y,px=21,_color=WHITE,font=BODY,align=0,limit=0.):
		var s=str(value)
		var scale=px
		while limit>0 and scale>13 and font.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,scale).x>limit:
			scale-=1
		var size=font.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,scale)
		labels.append(Rect2(round(x-size.x*align*.5),y-font.get_ascent(scale),size.x,size.y))
		text.append(s)

	func tile(x,y,w,h,_color):
		marks.append(Rect2(x,y,w,h))

	func line(x,y,end_x,end_y,_color=LINE):
		marks.append(Rect2(x,y,maxf(1.,end_x-x),maxf(1.,end_y-y)))

	func marker(x,y,s,color):
		tile(x,y-10,6,6,color)
		label(s,x+17,y,15,color,MONO)

	func button(x,y,w,h,id,s,_em=false):
		buttons.append([id,Rect2(x,y,w,h)])
		label(s,x+w*.5,y+h*.5+7,21,WHITE,BOLD,1,w-20)

var d=Deck.new()

func expect(ok,message):
	checks+=1
	if not ok:
		failed+=1
		if failed<10:push_error(message)

func draw_case(width,r,source,active,state,arm,missing):
	d.sim={"rx":r,"pilot":{"input":source},"radio_active":active}
	d.text.clear()
	d.labels.clear()
	d.marks.clear()
	d.buttons.clear()
	var before=d.sim.duplicate(true)
	var wide=width-X-67
	var panel=Rect2(X,Y,wide,490.)
	View.draw(d,X,Y,wide)
	expect(d.sim==before,"View modified the sample")
	expect(d.buttons.size()==1 and d.buttons[0][0]=="t/rx/setup","Only Radio setup is interactive")
	expect(panel.encloses(d.buttons[0][1]),"Button outside panel")
	expect("RECEIVER    /    "+state in d.text,state)
	expect(arm in d.text,"Arm binding "+arm)
	expect(d.text.count("—")==missing,"Missing channels on "+state)
	expect("RC EQUIV." in d.text and "RAW USB AXES" in d.text,"Distinguish input estimates from raw axes")
	var pointers=0
	for i in d.labels.size():
		var box:Rect2=d.labels[i]
		expect(panel.grow(1).encloses(box),"Outside panel "+d.text[i])
		for j in i:
			if box.intersects(d.labels[j]):expect(false,"Overlapping labels "+d.text[i]+" and "+d.text[j])
		for mark in d.marks:
			if box.intersects(mark):expect(false,"Overlapping gauge "+d.text[i])
		if d.text[i]!="Radio setup":expect(not box.intersects(d.buttons[0][1]),"Overlapping setup "+d.text[i])
	for mark in d.marks:
		expect(panel.grow(1).encloses(mark) and mark.has_area(),"Gauge outside panel")
		if mark.size==Vector2(4,16):pointers+=1
	var mapped=r.get("connected",false) and r.get("calibrated",false) and not r.get("calibrating",false)
	expect(pointers==16-missing-(4 if mapped else 0),"Gauge count "+state)

func bar_positions():
	# Bipolar axes fill from center. Throttle starts at the left stop.
	for i in 101:
		for throttle in [false,true]:
			d.marks.clear()
			var value=i/100. if throttle else i/50.-1.
			View._bar(d,20.,80.,200.,true,value,d.WHITE,throttle)
			var indicator:Rect2=d.marks.back()
			var center=clampf(20.+2.*i,22.,218.)
			expect(is_equal_approx(indicator.get_center().x,center),"Gauge indicator position")
			if value==0.:continue
			var fill:Rect2=d.marks[-2]
			var start=20. if throttle else 120.
			var end=20.+2.*i
			expect(is_equal_approx(fill.position.x,minf(start,end)) and is_equal_approx(fill.end.x,maxf(start,end)),"Gauge fill")

func _initialize():
	expect(d.BODY.load_dynamic_font("res://fonts/Barlow-Medium.ttf")==OK,"Body font")
	expect(d.BOLD.load_dynamic_font("res://fonts/Barlow-SemiBold.ttf")==OK,"Bold font")
	expect(d.MONO.load_dynamic_font("res://fonts/IBMPlexMono-Medium.ttf")==OK,"Mono font")
	bar_positions()
	for i in 1001:
		expect(View.rc_equivalent(i/500.-1.,false)==1000+i,"Bipolar mapping")
		expect(View.rc_equivalent(i/1000.,true)==1000+i,"Throttle mapping")
	for width in [1600.,1792.,2100.,2400.]:
		var r={"connected":true,"calibrated":true,"calibrating":false,"sticks":Vector4(-1,.5,-.25,.875),
			"axes":PackedFloat32Array([1.,-.5,.25,-.99,.8,.75,-1.,1.]),"mask":255,
			"bound":true,"on":false,"safe":true,"deadband":.025}
		draw_case(width,r,"radio",true,"RADIO SELECTED","ARM SWITCH    OFF",0)
		var readings=["Roll","-1.000","1000","Pitch","+0.500","1750","Throttle","0.875","1875","Yaw","-0.250","1375"]
		var first=d.text.find("Roll")
		expect(first>=0 and d.text.slice(first,first+readings.size())==readings,"AETR input values and order")
		expect("S1" in d.text and "S2" in d.text and "+0.750" in d.text,"Raw slot names and values")
		r.mask=15
		r.safe=false
		draw_case(width,r,"radio",true,"RADIO SELECTED","ARM SWITCH    MID",4)
		expect("+0.750" not in d.text,"Hide masked raw axes")
		r.on=true
		draw_case(width,r,"keys",false,"KEYBOARD SELECTED","ARM SWITCH    ON",4)
		expect("1875" in d.text,"Inactive radio preview")
		r.bound=false
		r.sticks=Vector4(-0.,.0001,-.0001,0.)
		draw_case(width,r,"radio",false,"RADIO INACTIVE","ARM KEY    F",4)
		expect(d.text.count("0.000")==4 and d.text.count("1500")==3 and "1000" in d.text,"Stable zero display")
		r.sticks=Vector4(-1,.5,-.25,.875)
		r.calibrating=true
		draw_case(width,r,"radio",false,"CALIBRATING","ARM SWITCH    —",12)
		r.calibrating=false
		r.calibrated=false
		draw_case(width,r,"keys",false,"CALIBRATION NEEDED","ARM SWITCH    —",12)
		expect("1875" not in d.text and "-0.990" in d.text,"Unmapped input still shows raw axes")
		r.connected=false
		r.calibrated=true
		draw_case(width,r,"radio",true,"RADIO DISCONNECTED","ARM SWITCH    —",16)
		expect("1875" not in d.text and "-0.990" not in d.text,"Hide stale data on disconnect")
		draw_case(width,{},"keys",false,"NO RADIO","ARM SWITCH    —",16)
	print("RECEIVER_VIEW ",checks," checks, ",failed," failures")
	quit(1 if failed else 0)
