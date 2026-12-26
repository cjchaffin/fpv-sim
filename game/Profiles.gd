extends RefCounted

const Parts=preload("res://catalog/Catalog.gd")
const FILE="user://hangar-v1.json"
var global_settings={
	"input":"keys","radio":"","pad":"apron","volume":55,"sticks":true,"osd":true,
	"video_fx":true,"lens":true,"latency":false,"wind":0,"quality":1,"limit":165,"fullscreen":false,
	"fps":false,"active":"k5","launches":0
}
var airframes:Array=[]
var index=0
var warning=""
var file_path=FILE
var valid_primary=false
var allow_write=true
var newer_schema=false

# Byte counts for the pinned SimITL storage format. Its reader does the
# authoritative content validation before a controller can be used.
const IMAGE_BYTES={"controller.eeprom":32768,"hd.osd":172,"analog.osd":172}

func _init(file=FILE):
	file_path=file
	airframes=[_stock()]

func _stock():
	return {"id":"k5","name":"K5 Freestyle","parts":Parts.defaults(),"tilt":25,"fov":118,"accent":0,
			"controller":"firmware","rates":[70,70,56],"expo":[25,25,20],"center":[14,14,12],
			"optics":{},"last_hd":"hd_cam"}

func active():
	return airframes[index]

func directory(which=-1):
	var item=airframes[index if which<0 else which]
	return ProjectSettings.globalize_path("user://aircraft/"+item.id)

func safe_id(s):
	if typeof(s)!=TYPE_STRING or s.is_empty() or s.length()>40 or not s.is_valid_identifier() or s.to_lower()!=s:return false
	if s in ["con","aux","prn","nul"] or (s.length()==4 and s.left(3) in ["com","lpt"] and s[3].is_valid_int()):return false
	return true

func display_name(raw):
	var result=""
	for c in str(raw):
		if c.unicode_at(0)>=32 and c.unicode_at(0)!=127:result+=c
		if result.length()>=23:break
	result=result.strip_edges()
	return "Freestyle" if result=="" else result

func _read(path:String):
	if not FileAccess.file_exists(path):return false
	var f=FileAccess.open(path,FileAccess.READ)
	if f==null or f.get_length()>1024*1024:return false
	var parsed=JSON.new()
	if parsed.parse(f.get_as_text())!=OK:return false
	var data=parsed.data
	if typeof(data)!=TYPE_DICTIONARY or typeof(data.get("version")) not in [TYPE_INT,TYPE_FLOAT]:return false
	if data.version>1:
		newer_schema=true
		return false
	if data.version!=1 or typeof(data.get("options"))!=TYPE_DICTIONARY or typeof(data.get("airframes"))!=TYPE_ARRAY:return false
	# Dropping a damaged row and then saving would rotate a partial hangar
	# over the full backup. Validate the entire set before changing memory.
	if data.airframes.is_empty() or data.airframes.size()>32:return false
	var valid=[]
	var used={}
	for entry in data.airframes:
		if typeof(entry)!=TYPE_DICTIONARY or not safe_id(entry.get("id")) or used.has(entry.id):return false
		if typeof(entry.get("parts"))!=TYPE_DICTIONARY:return false
		var a=_stock()
		a.id=entry.id
		used[a.id]=true
		a.name=display_name(entry.get("name","Freestyle"))
		a.parts=Parts.normalize(entry.parts)
		a.tilt=clampi(str(entry.get("tilt",25)).to_int(),0,60)
		a.fov=clampi(str(entry.get("fov",118)).to_int(),75,150)
		if typeof(entry.get("optics"))==TYPE_DICTIONARY:
			for item in Parts.options("camera"):
				var saved=entry.optics.get(item.id)
				if typeof(saved)==TYPE_ARRAY and saved.size()==2:
					a.optics[item.id]=[clampi(str(saved[0]).to_int(),0,60),clampi(str(saved[1]).to_int(),75,150)]
		if typeof(entry.get("last_hd"))==TYPE_STRING and entry.last_hd=="hd_mini":a.last_hd="hd_mini"
		a.accent=clampi(str(entry.get("accent",0)).to_int(),0,4)
		a.controller="acro" if typeof(entry.get("controller"))==TYPE_STRING and entry.controller=="acro" else "firmware"
		for k in ["rates","center","expo"]:
			if typeof(entry.get(k))==TYPE_ARRAY and entry[k].size()==3:
				for i in 3:
					a[k][i]=clampi(str(entry[k][i]).to_int(),0 if k=="expo" else 1,100 if k=="expo" else 199)
		valid.append(a)
	if data.options.has("active") and (typeof(data.options.active)!=TYPE_STRING or not used.has(data.options.active)):return false
	airframes=valid
	var g=global_settings
	for k in g:
		var v=data.options.get(k)
		if typeof(v)==typeof(g[k]):g[k]=v
		elif typeof(g[k])==TYPE_INT and typeof(v)==TYPE_FLOAT:g[k]=int(v)
	if g.input!="radio":g.input="keys"
	g.wind=clampi(g.wind,0,3)
	g.volume=clampi(g.volume,0,100)
	g.quality=clampi(g.quality,0,2)
	if not g.limit in [0,60,90,120,144,165,240]:g.limit=165
	index=0
	for i in airframes.size():
		if airframes[i].id==g.active:index=i
	return true

func restore():
	valid_primary=_read(file_path)
	if valid_primary:return true
	var recovered=false if newer_schema else _read(file_path+".bak")
	if newer_schema:
		allow_write=false
		airframes=[_stock()]
		index=0
		active().controller="acro"
		warning="Hangar requires a newer Kiln. Temporary Acro only."
		return false
	if not recovered and (FileAccess.file_exists(file_path) or FileAccess.file_exists(file_path+".bak")):
		# Leave orphaned EEPROMs with their original IDs for recovery.
		active().id="rescue_"+str(int(Time.get_unix_time_from_system()))+"_"+str(Time.get_ticks_usec())
		global_settings.active=active().id
	if FileAccess.file_exists(file_path):
		var copy=file_path+".recovery-"+str(int(Time.get_unix_time_from_system()))+"-"+str(Time.get_ticks_usec())
		if DirAccess.copy_absolute(file_path,copy)!=OK:
			allow_write=false
			warning="Hangar read only. Could not preserve damaged save."
			return recovered
		warning="Unreadable hangar retained. Using stock setup."
	if recovered:warning="Recovered the previous hangar save."
	return recovered

func store():
	if not allow_write:return false
	global_settings.active=active().id
	var body=JSON.stringify({"version":1,"airframes":airframes,"options":global_settings},"\t")
	var temp=file_path+".new"
	var stream=FileAccess.open(temp,FileAccess.WRITE)
	if not stream:
		warning="Could not open the local save."
		return false
	stream.store_string(body)
	stream.flush()
	var success=stream.get_error()==OK
	stream.close()
	if not success or FileAccess.get_file_as_string(temp)!=body:
		warning="Save verification failed."
		return false
	var backup=file_path+".bak"
	if valid_primary and FileAccess.file_exists(file_path):
		if DirAccess.copy_absolute(file_path,backup+".new")!=OK or DirAccess.rename_absolute(backup+".new",backup)!=OK:
			warning="Could not preserve previous save."
			return false
	if DirAccess.rename_absolute(temp,file_path)!=OK:
		warning="Save replacement failed."
		return false
	valid_primary=true
	return true

func duplicate_active(fresh=false):
	if airframes.size()>=32 or not allow_write:return false
	var previous=index
	var copy=active().duplicate(true)
	var source=directory()
	copy.id="k"+str(int(Time.get_unix_time_from_system()))+"_"+str(Time.get_ticks_usec())
	copy.name=active().name.left(17)+" "+str(airframes.size()+1)
	var target=ProjectSettings.globalize_path("user://aircraft/"+copy.id)
	var dir=DirAccess.open(source)
	var files=[]
	if not fresh:
		if copy.controller=="firmware" and (not dir or not FileAccess.file_exists(source.path_join("controller.eeprom"))):return false
		for file in IMAGE_BYTES:
			if not FileAccess.file_exists(source.path_join(file)):continue
			if not dir or dir.is_link(file):return false
			var stream=FileAccess.open(source.path_join(file),FileAccess.READ)
			if stream==null or stream.get_length()!=IMAGE_BYTES[file]:return false
			stream.close()
			files.append(file)
	if DirAccess.dir_exists_absolute(target) or DirAccess.make_dir_recursive_absolute(target)!=OK:return false
	for file in files:
		var digest=FileAccess.get_sha256(source.path_join(file))
		if digest.is_empty() or DirAccess.copy_absolute(source.path_join(file),target.path_join(file))!=OK:return false
		if digest!=FileAccess.get_sha256(target.path_join(file)):return false
	airframes.append(copy)
	index=airframes.size()-1
	if store():return true
	airframes.pop_back()
	index=previous
	global_settings.active=active().id
	return false
