extends RefCounted
## One local file, separate from Windows and NB1. Never persist arm or link state.
const Fleet = preload("res://catalog/Fleet.gd")
const MODES = ["Acro","Angle","Horizon"]
const PATH := "user://hangar-v1.json"
const LIMITS = [180,180,180,180,180,180,100,100,100,200,200,200,200,200,200,200,200,200,250,250,250]
var factory := PackedInt32Array()
var aircraft := 1
var pad := 0
var mode := 0
var speed := 0
var heading := 0
var gust := 0
var hold := false
var osd := true
var show_sticks := false
var volume := 65
var axes := 0
var sets := {}
var draft := PackedInt32Array()
var optics := {}
var ip := ""
var protocol := "auto"
var channels := [5,0,0]
var calibration := Vector2i.ZERO
var warning := ""
var chosen_slot := 0
var slots := {}

func key() -> String:
	return Fleet.ORDER[aircraft]

func info() -> Dictionary:
	return Fleet.CLASSES[key()]

func stock(index: int) -> PackedInt32Array:
	var air: Dictionary = Fleet.CLASSES[Fleet.ORDER[index]]
	var v := factory.duplicate()
	for i in 3:
		v[i] = air.center[i]
		v[3+i] = air.rates[i]
		v[6+i] = air.expo[i]
		if not air.pid.is_empty():
			for j in 4:
				v[9+3*j+i] = air.pid[["p","i","d","f"][j]][i]
	if air.vbat_warn > 0:
		v[21] = air.vbat_warn
		v[22] = air.vbat_min
	return v

static func integer(v,lo: int,hi: int,fallback: int) -> int:
	if typeof(v) in [TYPE_INT,TYPE_FLOAT] and v >= lo and v <= hi and v == int(v):
		return int(v)
	return fallback

func read_tune(a,index: int) -> PackedInt32Array:
	var v := stock(index)
	if not a is Array or a.size()!=23:
		return v
	for j in 21:
		v[j] = integer(a[j],1 if j<6 else 0,LIMITS[j],v[j])
	for j in 3:
		v[j] = mini(v[j],v[3+j])
	return v

func preset(index: int) -> Dictionary:
	var cfg: Dictionary = Fleet.CLASSES[Fleet.ORDER[index]]
	return {"tilt":cfg.tilt, "fov":cfg.fov, "legacy":false}

func view() -> Dictionary:
	return optics[key()]

func read_view(src, i: int) -> Dictionary:
	var dest := preset(i)
	if src is Dictionary:
		dest.tilt = integer(src.get("tilt"),0,60,dest.tilt)
		dest.fov = integer(src.get("fov"),75,150,dest.fov)
		dest.legacy = src.get("legacy") == true
	return dest

func initialize(pilot,rx,menu):
	factory = pilot.tune(true)
	if factory.size()!=23:
		return false
	var saved := {}
	for name in [PATH,PATH+".bak"]:
		if not FileAccess.file_exists(name):continue
		var f := FileAccess.open(name,FileAccess.READ)
		if f and f.get_length()<=65536:
			var parser := JSON.new()
			var data = parser.data if parser.parse(f.get_as_text())==OK else null
			if data is Dictionary and data.get("version")==1:
				saved = data
				break
		warning = "Settings unavailable. Using a safe profile."
	aircraft = integer(saved.get("aircraft"),0,3,1)
	pad = integer(saved.get("pad"),0,10,0)
	mode = integer(saved.get("mode"),0,2,0)
	speed = integer(saved.get("speed"),0,18,0)
	heading = integer(saved.get("heading"),0,359,0)
	gust = integer(saved.get("gust"),0,4,0)
	hold = saved.get("hold")==true
	osd = saved.get("osd")!=false
	show_sticks = saved.get("sticks")==true
	volume = integer(saved.get("volume"),0,100,65)
	for i in 4:
		var name: String = Fleet.ORDER[i]
		var v = saved.get("tunes",{})
		sets[name] = read_tune(v.get(name) if v is Dictionary else null,i)
		var cams = saved.get("optics",{})
		var cam = cams.get(name) if cams is Dictionary else null
		optics[name] = read_view(cam,i)
		if i==1 and not cam is Dictionary:
			optics[name] = {"tilt":12,"fov":118,"legacy":true}
	var saved_slots = saved.get("slots")
	if saved_slots is Dictionary:
		for j in 4:
			var slot = saved_slots.get(str(j))
			if not slot is Dictionary: continue
			var i := integer(slot.get("aircraft"),0,3,-1)
			if i<0:continue
			slots[str(j)] = {"aircraft":i,"tune":Array(read_tune(slot.get("tune"),i)), "view":read_view(slot.get("view"),i)}
	draft = sets[key()].duplicate()
	var radio = saved.get("channels",[])
	if radio is Array and radio.size()==3:
		var arm := integer(radio[0],-16,16,5)
		var level := integer(radio[1],-16,16,0)
		var flip := integer(radio[2],-16,16,0)
		if absi(arm)>=5 and (level==0 or absi(level)>=5) and rx.set_bindings(arm,level,flip):
			channels = [arm,level,flip]
	protocol = "tbs" if saved.get("protocol")=="tbs" else "auto"
	rx.selected_mode = protocol
	var address = saved.get("ip")
	if address is String and address.length()<=15 and address.is_valid_ip_address() and not address.contains(":"):
		ip = address
		menu.address.text = ip
		var low := integer(saved.get("low"),0,int(rx.TANGO_MAX*.15),-1)
		var high := integer(saved.get("high"),int(rx.TANGO_MAX*.85),rx.TANGO_MAX,-1)
		if low>=0 and high-low>=rx.TANGO_MAX*.75:
			calibration = Vector2i(low,high)
	return true

func remember_radio(rx):
	protocol = rx.selected_mode
	channels = [rx.arm_binding,rx.mode_binding,rx.turtle_binding]
	if not rx.target.is_empty() and rx.target!="127.0.0.1":
		if ip!=rx.target:
			calibration = Vector2i.ZERO
		ip = rx.target
		if rx.tango_raw>=0 and not rx.calibrating():
			calibration = rx.tango_range
	save()

func save() -> bool:
	var values := {}
	for name in sets:values[name] = Array(sets[name])
	var state := {"version":1,"aircraft":aircraft,"pad":pad,"mode":mode,"tunes":values,"slots":slots,
		"speed":speed,"heading":heading,"gust":gust,"hold":hold,"osd":osd,"sticks":show_sticks,"volume":volume,
		"optics":optics,"ip":ip,"protocol":protocol,"channels":channels,"low":calibration.x,"high":calibration.y}
	var file := FileAccess.open(PATH+".new",FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(state))
		file.flush()
		var ok := file.get_error()==OK
		file.close()
		var folder := DirAccess.open("user://")
		if ok and folder:
			if folder.file_exists(PATH+".bak"): folder.remove(PATH+".bak")
			if not folder.file_exists(PATH) or folder.rename(PATH,PATH+".bak")==OK:
				if folder.rename(PATH+".new",PATH)==OK:
					warning = ""
					return true
	warning = "Could not save settings. Check free space."
	return false

func remember_slot():
	slots[str(chosen_slot)] = {"aircraft":aircraft,"tune":Array(sets[key()]),"view":view().duplicate()}
	save()

func recall_slot() -> bool:
	var slot = slots.get(str(chosen_slot))
	if slot == null: return false
	aircraft = slot.aircraft
	draft = read_tune(slot.tune,aircraft)
	sets[key()] = draft.duplicate()
	optics[key()] = slot.view.duplicate()
	return true

func choose(index: int):
	aircraft = wrapi(index,0,4)
	draft = sets[key()].duplicate()

func apply(pilot,racing: bool) -> bool:
	var spec: Dictionary = {} if aircraft==1 else Fleet.Parts.spec(Fleet.parts(key()))
	var wind := Vector3.FORWARD.rotated(Vector3.UP,-deg_to_rad(heading))*speed
	return pilot.configure(spec,sets[key()],wind,float(gust),hold and not racing) and pilot.level(mode)
