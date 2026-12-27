extends SceneTree

## Isolated, controller-free profile tests. Copy this file, game/Profiles.gd,
## game/aircraft/Match.gd, game/aircraft/ModesView.gd and game/catalog/ to an empty scratch project,
## preserving the subdirectories under game/. Set application settings
## config/use_custom_user_dir=true and config/custom_user_dir_name="HangarFixture".
## Redirect APPDATA to an empty scratch folder and KILN_HANGAR_TEST_ROOT to its
## HangarFixture child. Run Godot 4.8 --headless --path GAME --script res://Hangar.gd
## with a scratch --log-file. Never point this at the simulator's user folder.

const Profiles=preload("res://Profiles.gd")
const IMAGE="controller.eeprom"
const LIMIT=1024*1024
var count=0
var failures=0

func expect(ok,label):
	count+=1
	if not ok:
		failures+=1
		print("HANGAR_FAIL ",label)

func put(path,data):
	var stream=FileAccess.open(path,FileAccess.WRITE)
	expect(stream!=null,"open "+path.get_file())
	if not stream:return
	stream.store_buffer(data if typeof(data)==TYPE_PACKED_BYTE_ARRAY else data.to_utf8_buffer())
	stream.close()

func payload(size,byte=37):
	var data=PackedByteArray()
	data.resize(size)
	data.fill(byte)
	return data

func fixture(id):
	var p=Profiles.new("user://"+id+".json")
	p.active().id=id
	p.global_settings.active=id
	return p

func preserved(path,data):
	for name in DirAccess.get_files_at(path.get_base_dir()):
		if name.begins_with(path.get_file()+".recovery-") and FileAccess.get_file_as_string(path.get_base_dir().path_join(name))==data:return true
	return false

func recovery():
	var p=Profiles.new()
	expect(not p.restore() and p.active().id=="k5" and p.warning=="" and p.allow_write,"cold install")
	expect(not p.active().firmware_seen and p.active().controller=="firmware","stock first activation")
	expect(DirAccess.make_dir_recursive_absolute(p.directory())==OK,"orphan fixture")
	var image=p.directory().path_join(IMAGE)
	put(image,payload(32768))
	var original=FileAccess.get_sha256(image)
	expect(not p.restore() and p.active().id.begins_with("rescue_") and p.warning!="","stranded controller")
	expect(p.global_settings.active==p.active().id and p.store() and p.restore(),"rescue selection persisted")
	expect(FileAccess.get_sha256(image)==original and not p.active().firmware_seen,"orphan image preserved")

	var v1='{"version":1,"options":{},"airframes":[{"id":"saved","parts":{}}]}'
	var v2='{"version":2}'
	var bad='{"version":1,"airframes":['
	var pairs=[[v2,v1],[v1,v2],[bad,v2],[v2,bad]]
	for i in pairs.size():
		p=fixture("future"+str(i))
		put(p.file_path,pairs[i][0])
		put(p.file_path+".bak",pairs[i][1])
		expect(not p.restore() and p.newer_schema and not p.allow_write and p.active().controller=="acro","future generation "+str(i))
		expect(not p.store() and not p.begin_copy(true),"future read only")
		expect(FileAccess.get_file_as_string(p.file_path)==pairs[i][0] and FileAccess.get_file_as_string(p.file_path+".bak")==pairs[i][1],"future bytes retained")
	p=fixture("damaged")
	put(p.file_path+".bak",bad)
	expect(not p.restore() and p.warning!="" and p.active().id.begins_with("rescue_"),"bad backup alone")
	var files=DirAccess.get_files_at("user://")
	expect(not p.restore() and p.allow_write and files==DirAccess.get_files_at("user://"),"same damage needs one recovery file")
	expect(p.store() and FileAccess.get_file_as_string(p.file_path+".bak")==bad,"bad backup unchanged on first save")
	expect(p.store() and preserved(p.file_path+".bak",bad),"damaged backup retained after rotation")
	p=fixture("fallback")
	put(p.file_path,bad)
	put(p.file_path+".bak",v1)
	expect(p.restore() and p.active().id=="saved" and p.global_settings.active=="saved","whole previous generation")
	expect(p.store() and preserved(p.file_path,bad) and FileAccess.get_file_as_string(p.file_path+".bak")==v1,"do not rotate over good backup")
	p=fixture("obstructed")
	p.active().parts.camera="hd_mini"
	expect(p.store(),"primary before obstruction")
	var backup=ProjectSettings.globalize_path(p.file_path+".bak")
	expect(DirAccess.make_dir_absolute(backup)==OK,"obstruct backup with directory")
	put(backup.path_join("keep"),"unrelated")
	expect(p.restore() and p.active().id=="obstructed" and p.active().parts.camera=="hd_mini","readable parts during obstruction")
	expect(not p.allow_write and p.active().controller=="acro" and not p.store() and not p.begin_copy(true),"temporary Acro during obstruction")
	expect(FileAccess.get_file_as_string(backup.path_join("keep"))=="unrelated","unrelated folder protected")
	expect(DirAccess.rename_absolute(backup,backup+".detached")==OK,"move synthetic obstacle aside")
	expect(p.restore() and p.allow_write and p.active().controller=="firmware" and p.active().id=="obstructed","resume after obstruction")

func battery_preference():
	var p=fixture("pack")
	expect(is_same(p.global_settings.infinite_battery,false),"battery drains by default")
	for enabled in [true,false]:
		p.global_settings.infinite_battery=enabled
		expect(p.store() and p.restore() and is_same(p.global_settings.infinite_battery,enabled),"battery preference round trip "+str(enabled))
	for options in [{},{"infinite_battery":null},{"infinite_battery":1},{"infinite_battery":"true"},{"infinite_battery":[]}]:
		put(p.file_path,JSON.stringify({"version":1,"options":options,"airframes":[{"id":"pack","parts":{}}]}))
		p.global_settings.infinite_battery=true
		expect(p.restore() and is_same(p.global_settings.infinite_battery,false),"invalid or missing battery preference "+str(options))

func bounds():
	var p=fixture("bytes")
	var body=JSON.stringify({"version":1,"options":{"input":"radio","radio":"a".repeat(LIMIT-176)},"airframes":[{"id":"saved","parts":{}}]})
	expect(body.to_utf8_buffer().size()<=LIMIT,"compact hangar fits")
	put(p.file_path,body)
	expect(p.restore() and p.active().id=="saved" and p.warning!="","recover oversized optional calibration")
	expect(p.global_settings.radio=="" and p.global_settings.input=="keys","keyboard fallback")
	expect(p.store() and p.store() and p.restore() and p.active().id=="saved","rotated generations readable")
	p.global_settings.radio="x".repeat(1024)
	expect(p.store(),"exact 1024-byte calibration bound")
	var primary=FileAccess.get_sha256(p.file_path)
	var backup=FileAccess.get_sha256(p.file_path+".bak")
	p.global_settings.radio="日".repeat(342)
	expect(not p.store(),"reject calibration over byte limit")
	p.global_settings.radio=""
	p.global_settings.pad="日".repeat(349526)
	expect(not p.store(),"reject manifest over byte limit")
	expect(FileAccess.get_sha256(p.file_path)==primary and FileAccess.get_sha256(p.file_path+".bak")==backup,"oversize preserves both")
	expect(not FileAccess.file_exists(p.file_path+".new"),"size checked before staging")
	for id in ["","K5","..","con","aux","com1","lpt0","a/b","a\\b","é","x".repeat(41)]:
		expect(not p.safe_id(id),"unsafe ID "+id)
	expect(p.display_name("  Åé🚁 東京 العَرَبِيَّة  ")=="Åé🚁 東京 العَرَبِيَّة","language retained")
	expect(p.display_name("👩‍🚀")=="👩‍🚀" and p.display_name("🚁".repeat(24))=="🚁".repeat(23),"joined emoji and Unicode length")
	expect(p.display_name("A\u0001B\u007fC\u0085D\u009fE\u2028F\u2029G\u202eH\u2066I\u2069J\u061cK\u200fL")=="ABCDEFGHIJKL","display controls removed")

func history():
	var p=fixture("legacy")
	var rows=[]
	for id in ["known","acro","hidden","explicit","old","bank"]:
		rows.append({"id":id,"parts":{},"controller":"acro"})
	rows[0].firmware_seen=true
	rows[3].controller="firmware"
	rows[3].firmware_seen=false
	rows[4].controller="firmware"
	for id in ["hidden","bank"]:
		var path=ProjectSettings.globalize_path("user://aircraft/"+id)
		expect(DirAccess.make_dir_absolute(path)==OK,"legacy folder")
		if id=="hidden":put(path.path_join(IMAGE),payload(32768))
		else:put(path.path_join("analog.osd"),payload(172))
	put(p.file_path,JSON.stringify({"version":1,"options":{},"airframes":rows}))
	expect(p.restore() and p.store() and p.restore(),"upgrade legacy marker")
	for i in rows.size():
		p.index=i
		expect(p.active().firmware_seen==(i in [0,2,4,5]),"history "+rows[i].id)
		if i in [0,3,4,5]:expect(not p.begin_copy(),"missing required EEPROM "+rows[i].id)
	p.index=1
	expect(p.duplicate_active() and not p.active().firmware_seen and p.active().controller=="acro","ordinary unused Acro copy")
	p.index=0
	expect(p.begin_copy(true) and not p.active().firmware_seen and DirAccess.get_files_at(p.directory()).is_empty(),"fresh copy from lost image")
	p.abort_copy()
	expect(p.active().id=="known" and p.active().firmware_seen,"abort fresh copy")

func transaction():
	var p=fixture("transaction")
	p.active().controller="acro"
	expect(p.store() and p.duplicate_active(),"start on second aircraft")
	var original=p.active()
	original.controller="firmware"
	original.firmware_seen=true
	var source=p.directory()
	var bytes={IMAGE:payload(32768),"hd.osd":payload(172,71),"analog.osd":payload(172,83)}
	for name in bytes:put(source.path_join(name),bytes[name])
	put(source.path_join(IMAGE+".new"),"partial")
	put(source.path_join("extra"),"ignored")
	expect(p.store(),"source saved")
	var pilot=p.global_settings
	var before=pilot.duplicate(true)
	var primary=FileAccess.get_sha256(p.file_path)
	var backup=FileAccess.get_sha256(p.file_path+".bak")
	expect(p.begin_copy() and p.copying() and p.index==2 and p.active().firmware_seen,"stage selected copy")
	var target=p.directory()
	expect(target!=source and pilot.active==p.active().id and DirAccess.get_files_at(target).size()==bytes.size(),"only approved images copied")
	for file in bytes:expect(FileAccess.get_file_as_bytes(target.path_join(file))==bytes[file],"exact "+file)
	expect(not p.begin_copy(true) and not p.store() and not p.restore(),"staging blocks reentry and saves")
	p.active().rates[0]=199
	pilot.volume=2
	p.abort_copy()
	expect(not p.copying() and not p.commit_copy() and p.airframes.size()==2 and p.index==1,"abort state")
	expect(is_same(p.global_settings,pilot) and pilot==before and is_same(p.active(),original) and original.rates[0]==70,"aliases and nested isolation")
	expect(not DirAccess.dir_exists_absolute(target),"discard pristine transient")
	expect(FileAccess.get_sha256(p.file_path)==primary and FileAccess.get_sha256(p.file_path+".bak")==backup,"abort leaves both generations")
	expect(p.begin_copy(),"stage change")
	var changed=p.directory().path_join(IMAGE)
	put(changed,payload(32768,42))
	p.abort_copy()
	expect(FileAccess.get_file_as_bytes(changed)==payload(32768,42),"retain changed candidate data")
	expect(DirAccess.make_dir_absolute(ProjectSettings.globalize_path(p.file_path+".new"))==OK,"block commit")
	expect(p.begin_copy(),"stage commit failure")
	pilot.wind=2
	expect(not p.commit_copy() and not p.copying() and p.index==1 and pilot==before,"failed commit restores settings")
	expect(FileAccess.get_sha256(p.file_path)==primary and FileAccess.get_sha256(p.file_path+".bak")==backup,"failed commit preserves both")
	expect(DirAccess.remove_absolute(p.file_path+".new")==OK,"remove fixture obstacle")
	expect(DirAccess.make_dir_absolute(ProjectSettings.globalize_path(p.file_path+".bak.new"))==OK,"block backup replacement")
	expect(not p.duplicate_active() and not p.copying() and p.index==1 and pilot==before,"wrapper rolls back failed rotation")
	expect(FileAccess.get_sha256(p.file_path)==primary and FileAccess.get_sha256(p.file_path+".bak")==backup,"blocked rotation preserves both")
	expect(DirAccess.remove_absolute(p.file_path+".bak.new")==OK,"remove backup obstacle")
	for file in bytes:
		put(source.path_join(file),payload(bytes[file].size()-1))
		expect(not p.begin_copy() and not p.copying(),"reject truncated "+file)
		put(source.path_join(file),bytes[file])
	expect(p.begin_copy() and p.commit_copy() and p.airframes.size()==3,"validated commit")
	var selected=p.active().id
	expect(not p.commit_copy() and FileAccess.get_sha256(p.file_path+".bak")==primary,"exactly one rotation")
	expect(p.restore() and p.active().id==selected and p.active().firmware_seen,"new selection persisted")
	for file in bytes:expect(FileAccess.get_file_as_bytes(source.path_join(file))==bytes[file],"original intact "+file)

func capacity():
	var p=fixture("full")
	var rows=[]
	for i in 31:rows.append({"id":"row_"+str(i),"parts":{},"controller":"acro"})
	var data={"version":1,"airframes":rows,"options":{"active":"row_30"}}
	put(p.file_path,JSON.stringify(data))
	expect(p.restore() and p.index==30,"capacity fixture")
	expect(p.begin_copy(),"stage final slot")
	p.index=0
	expect(not p.commit_copy() and not p.copying() and p.index==30,"wrong selection never commits")
	expect(p.duplicate_active() and p.index==31 and p.restore() and p.index==31,"32nd aircraft can be selected and saved")
	var primary=FileAccess.get_sha256(p.file_path)
	expect(not p.begin_copy() and not p.duplicate_active(true) and p.airframes.size()==32,"reject 33rd aircraft")
	expect(FileAccess.get_sha256(p.file_path)==primary,"full hangar unchanged")
	rows.append({"id":"row_31","parts":{}})
	rows.append({"id":"row_32","parts":{}})
	put(p.file_path,JSON.stringify(data))
	expect(p.restore() and p.index==30 and p.airframes.size()==31,"reject over-capacity primary as a whole")

func _initialize():
	var allowed=OS.get_environment("KILN_HANGAR_TEST_ROOT").simplify_path()
	var actual=OS.get_user_data_dir().simplify_path()
	if DisplayServer.get_name()!="headless" or actual.get_file()!="HangarFixture" or actual!=allowed or DirAccess.dir_exists_absolute("user://aircraft") or not DirAccess.get_files_at("user://").is_empty():
		print("HANGAR_REFUSED Use a new isolated HangarFixture with an external log.")
		quit(2)
		return
	recovery()
	battery_preference()
	bounds()
	history()
	transaction()
	capacity()
	print("HANGAR ", "PASS " if failures==0 else "FAIL ",count," checks, ",failures," failed")
	quit(int(failures>0))
