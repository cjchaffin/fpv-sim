extends SceneTree
## Synthetic draft and layout tests in a minimal project. No game scene or controller.
const View = preload("res://aircraft/ModesView.gd")
const ACTIVE = {"active":true, "available":true, "modes_available":true, "port":0}
const OFF = {"angle":0, "horizon":0}
const PAIR = {"angle":1500, "horizon":2000}
var checks := 0
var failed := 0
var view = View.new()

func expect(ok, why):
	checks += 1
	if not ok:
		failed += 1
		if failed < 12:push_error(why)

func check_ranges():
	for bad in [null, {}, [], true, "1500", 1500, 1500., {"angle":1000}, {"horizon":1700},
			{"angle":1500.1, "horizon":1999.99}, {"angle":true, "horizon":"2000"},
			{"angle":NAN, "horizon":INF}, {"angle":[1500], "horizon":{}},
			{"angle":1500., "horizon":1500}, {"angle":2000, "horizon":2000}]:
		expect(View.normalize(bad) == OFF, "Reject malformed or conflicting ranges")
		expect(View.mode(bad, 1500) == "acro" and View.mode(bad, 2000) == "acro", "Invalid profile stays Acro")
	expect(View.normalize({"angle":"1500", "horizon":2000, "arm":2000}) == {"angle":0, "horizon":2000},
		"Drop unrecognized assignments without losing the valid one")
	for bad in [null, true, "1500", [], {}, NAN, INF, -INF, 1499.5, 1699.99, 2100.01]:
		expect(View.mode(PAIR, bad) == "acro", "Reject invalid positions")
	for angle in [0, 1500, 2000]:
		for horizon in [0, 1500, 2000]:
			if angle == horizon and angle != 0:continue
			var saved = {"angle":angle, "horizon":horizon}
			var restored = JSON.parse_string(JSON.stringify(saved))
			var clean = View.normalize(restored)
			expect(clean == saved and clean.angle is int and clean.horizon is int, "JSON round trip")
			for p in range(0, 2201):
				var mid = p >= 1300 and p <= 1699
				var high = p >= 1700 and p <= 2100
				var expected = "acro"
				if (mid and angle == 1500) or (high and angle == 2000):expected = "angle"
				if (mid and horizon == 1500) or (high and horizon == 2000):expected = "horizon"
				expect(View.mode(clean, p) == expected, "Mode range at %d" % p)
			for key in ["angle", "horizon"]:
				var other = "horizon" if key == "angle" else "angle"
				for slot in [0, 1500, 2000]:
					var craft = {"mode_ranges":saved.duplicate(), "controller":"firmware"}
					view.snapshot(ACTIVE, craft)
					expect(view.available and not view.dirty and view.preview == 1000, "Reset to low")
					var change = slot != saved[key] and (slot == 0 or slot != saved[other])
					expect(view.press("%s/%d" % [key,slot]) == change, "Reject occupied and unchanged positions")
					expect(view.dirty == change and view.ranges[other] == saved[other], "Preserve other mode")
					expect(view.ranges[key] == (slot if change else saved[key]), "Edit exactly one mode")
					expect(craft.mode_ranges == saved, "Keep the aircraft unmodified")
					for position in [2000, 1000, 1500]:
						var prior = view.ranges.duplicate()
						expect(not view.press("preview/%d" % position) and view.preview == position, "Preview only")
						expect(view.dirty == change and view.ranges == prior, "Preview preserves draft")
					if change:expect(view.press("%s/%d" % [key,saved[key]]) and not view.dirty, "Return to saved ranges")

func check_guards():
	view.snapshot(ACTIVE, {})
	expect(view.ranges == OFF, "Missing settings default to Acro")
	for invalid in ["", "angle", "angle/1000", "angle/1500x", "horizon/1500.0", "angle/1500/",
			"angle/+1500", "angle/01500", "preview/0", "preview/2100", "preview/1000/2000",
			"rx/setup", "arm/1500", "aux1/2000", "t/mode/angle/1500", "Angle/1500"]:
		expect(not view.press(invalid) and not view.dirty and view.preview == 1000 and view.ranges == OFF, "Reject "+invalid)
	for patch in [{"active":false}, {"available":false}, {"modes_available":false},
			{"modes_available":1}, {"port":5761}, {"active":1}, {"port":"0"}]:
		var fc = ACTIVE.duplicate()
		fc.merge(patch, true)
		view.snapshot(ACTIVE, {"mode_ranges":PAIR})
		view.press("preview/2000")
		view.press("angle/0")
		view.snapshot(fc, {"mode_ranges":PAIR})
		expect(not view.available and not view.dirty and view.ranges == OFF and view.preview == 1000, "Clear stale state")
		expect(not view.press("horizon/1500") and not view.press("preview/1500") and view.preview == 1000, "Disabled inputs")
	view.snapshot({"active":true, "port":0}, {})
	expect(not view.available, "Native mode support requires a positive flag")
	view.snapshot(ACTIVE, {"controller":"acro"})
	expect(not view.available, "Independent controller has no Betaflight modes")

class Deck:
	const WHITE=Color("fffaf6")
	const MUTED=Color("e4dbd6")
	const AMBER=Color("ffb567")
	const LIME=Color("fff1dd")
	var BODY=FontFile.new()
	var BOLD=FontFile.new()
	var MONO=FontFile.new()
	var sim={"rx":{}, "pilot":{"input":"keys"}, "radio_active":false}
	var buttons={}
	var words=[]
	var labels=[]
	var marks=[]

	func label(text,x,y,px,_color,font,align=0,limit=0.):
		var size=font.get_string_size(text,HORIZONTAL_ALIGNMENT_LEFT,-1,px)
		while limit>0 and px>13 and size.x>limit:
			px-=1
			size=font.get_string_size(text,HORIZONTAL_ALIGNMENT_LEFT,-1,px)
		labels.append(Rect2(round(x-size.x*align*.5),y-font.get_ascent(px),size.x,size.y))
		words.append(text)

	func marker(x,y,text,color=LIME):
		tile(x,y-10,6,6,color)
		label(text,x+17,y,15,color,MONO)

	func tile(x,y,w,h,_color):
		marks.append(Rect2(x,y,w,h))

	func line(x,y,end_x,_end_y):
		marks.append(Rect2(x,y,end_x-x,1))

	func button(x,y,w,h,id,text,em=false,disabled=false):
		buttons[id]={"rect":Rect2(x,y,w,h),"index":words.size(),"selected":em,"disabled":disabled}
		label(text,x+w*.5,y+h*.5+7,21,WHITE,BOLD,1,w-20)

var d=Deck.new()

func layout(width, arm):
	d.buttons.clear()
	d.labels.clear()
	d.words.clear()
	d.marks.clear()
	var panel = Rect2(514,265,width-581,480)
	var before = d.sim.duplicate(true)
	var ranges = view.ranges.duplicate()
	view.draw(d,514.,265.,panel.size.x)
	expect(d.sim == before and view.ranges == ranges, "Drawing cannot arm or change inputs")
	expect(arm in d.words, "Expected arm state "+arm)
	expect(d.buttons["t/rx/setup"].disabled == view.dirty, "Preserve pending edits")
	if view.available:
		expect(d.buttons.size() == 10, "One setup, six range and three preview buttons")
		for key in ["angle","horizon"]:
			for slot in [0,1500,2000]:
				var b = d.buttons["t/mode/%s/%d" % [key,slot]]
				expect(b.selected == (ranges[key] == slot), "Selected position")
				expect(b.disabled == (slot != 0 and not b.selected and slot in ranges.values()), "Protect occupied position")
		for slot in [1000,1500,2000]:
			expect(d.buttons["t/mode/preview/%d" % slot].selected == (view.preview == slot), "Preview highlight")
		expect("AUX2    %d    /    %s" % [view.preview, View.mode(ranges,view.preview).to_upper()] in d.words,
			"Show previewed mode")
	else:
		expect(d.buttons.size() == 1 and "FLIGHT MODES    /    UNAVAILABLE" in d.words, "No unsupported edits")
	for i in d.labels.size():
		var box = d.labels[i]
		expect(panel.grow(1).encloses(box), "Outside panel "+d.words[i])
		for j in i:
			if box.intersects(d.labels[j]):expect(false, "Overlap "+d.words[i]+" and "+d.words[j])
		for mark in d.marks:
			if box.intersects(mark):expect(false, "Mark overlap "+d.words[i])
		for button in d.buttons.values():
			if button.index == i:expect(button.rect.encloses(box), "Button text fits "+d.words[i])
			elif button.rect.intersects(box):expect(false, "Button overlap "+d.words[i])
	var rects=[]
	for button in d.buttons.values():
		expect(panel.grow(1).encloses(button.rect), "Button in panel")
		for other in rects:
			if other.intersects(button.rect):expect(false, "Button collision")
		rects.append(button.rect)

func _initialize():
	expect(d.BODY.load_dynamic_font("res://fonts/Barlow-Medium.ttf")==OK, "Body font")
	expect(d.BOLD.load_dynamic_font("res://fonts/Barlow-SemiBold.ttf")==OK, "Bold font")
	expect(d.MONO.load_dynamic_font("res://fonts/IBMPlexMono-Medium.ttf")==OK, "Mono font")
	check_ranges()
	check_guards()
	for width in [1600.,1792.,2100.,2400.]:
		view.snapshot(ACTIVE, {})
		d.sim.pilot.input="keys"
		layout(width,"F key")
		d.sim.pilot.input="radio"
		d.sim.rx={"connected":true,"calibrated":true,"bound":true,"on":false,"safe":true}
		d.sim.radio_active=true
		view.press("angle/1500")
		view.press("preview/1500")
		layout(width,"Switch OFF")
		d.sim.rx.safe=false
		view.press("horizon/2000")
		view.press("preview/2000")
		layout(width,"Switch MID")
		d.sim.rx.on=true
		layout(width,"Switch ON")
		d.sim.rx.connected=false
		layout(width,"Disconnected")
		d.sim.rx.connected=true
		d.sim.radio_active=false
		layout(width,"Radio inactive")
		d.sim.radio_active=true
		d.sim.rx.bound=false
		view.snapshot(ACTIVE, {"mode_ranges":PAIR})
		layout(width,"F key")
		view.snapshot({}, {})
		layout(width,"F key")
	print("MODES_VIEW ",checks," checks, ",failed," failures")
	quit(1 if failed else 0)
