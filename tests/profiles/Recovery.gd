# Only tests/profiles/recovery.py may run this test. It installs a synthetic
# receiver and sets a new, private user directory before launching Godot.
extends "res://Integration.gd"

const IMAGE="controller.eeprom"
const LIMIT=1024*1024

# Fail a real native write without changing filesystem permissions. Only the
# proposed copy gets a directory in place of its temporary EEPROM file.
class FaultHost:
	extends "res://Main.gd"
	var protect_id=""
	var injected=false
	func rebuild():
		if protect_id!="" and saves.active().id!=protect_id:
			var file=saves.directory().path_join("controller.eeprom.new")
			injected=DirAccess.make_dir_recursive_absolute(file)==OK
			protect_id=""
		super.rebuild()

func put(path,data):
	var f=FileAccess.open(path,FileAccess.WRITE)
	expect(f!=null,"open synthetic "+path.get_file())
	if f:
		f.store_buffer(data)
		f.close()

func write(path,body):
	put(path,body.to_utf8_buffer())

func digest(path):
	return FileAccess.get_sha256(path) if FileAccess.file_exists(path) else ""

func saved(path,id,count):
	if not FileAccess.file_exists(path):return false
	var doc=JSON.parse_string(FileAccess.get_file_as_string(path))
	return doc is Dictionary and doc.options.active==id and doc.airframes.size()==count

func formats():
	var stock='{"version":1,"options":{"active":"second"},"airframes":[{"id":"first","parts":{}},{"id":"second","parts":{}}]}'
	var future='{"version":2,"unknown":"preserve"}'
	var invalid="{truncated"
	var pairs=[[future,stock],[invalid,future],[stock,future]]
	for i in pairs.size():
		var p=Profiles.new("user://future"+str(i)+".json")
		write(p.file_path,pairs[i][0])
		write(p.file_path+".bak",pairs[i][1])
		p.restore()
		expect(not p.allow_write and p.active().controller=="acro","newer format temporary Acro "+str(i))
		expect(not p.store() and not p.duplicate_active(true),"newer format read only "+str(i))
		expect(FileAccess.get_file_as_string(p.file_path)==pairs[i][0],"protected primary "+str(i))
		expect(FileAccess.get_file_as_string(p.file_path+".bak")==pairs[i][1],"protected backup "+str(i))

	for broken in [false,true]:
		var p=Profiles.new("user://invalid"+str(int(broken))+".json")
		if broken:write(p.file_path,invalid)
		write(p.file_path+".bak",invalid)
		expect(not p.restore() and p.active().id!="k5" and p.warning!="","report unusable backup, primary exists "+str(broken))
		expect(p.store() and FileAccess.get_file_as_string(p.file_path+".bak")==invalid,"retain failed backup")

	var duplicate=Profiles.new("user://duplicate.json")
	write(duplicate.file_path,stock.replace("first","second"))
	write(duplicate.file_path+".bak",stock)
	expect(duplicate.restore() and duplicate.active().id=="second" and duplicate.airframes[0].id=="first","duplicate ID restores full backup")
	expect(duplicate.store() and FileAccess.get_file_as_string(duplicate.file_path+".bak")==stock,"complete backup remains intact")
	for id in ["","..","p\\q","x/y","con","aux","lpt1","com9","k5.","k5 ","K5","x:","é","x".repeat(41)]:
		expect(not duplicate.safe_id(id),"reject nonportable ID "+id)
	expect(duplicate.safe_id("k5_123"),"portable controller ID")

func size_limit():
	# A compact input can expand beyond the reader's limit when defaults and
	# indentation are added. A second save used to rotate that over the backup.
	var p=Profiles.new("user://near_limit.json")
	var input=JSON.stringify({"version":1,"options":{"radio":"a".repeat(LIMIT-176)},"airframes":[{"id":"saved","parts":{}}]})
	write(p.file_path,input)
	expect(p.restore() and p.active().id=="saved","read compact profile")
	for i in 2:
		p.store()
		expect(FileAccess.get_file_as_bytes(p.file_path).size()<=LIMIT,"readable UTF-8 size after save "+str(i))
	var reloaded=Profiles.new(p.file_path)
	expect(reloaded.restore() and reloaded.active().id=="saved","two successive saves remain readable")
	var other=Profiles.new("user://unicode_limit.json")
	expect(other.store(),"baseline before oversize write")
	var old=digest(other.file_path)
	other.global_settings.radio="日".repeat(342)
	expect(not other.store() and digest(other.file_path)==old,"1024-byte calibration bound")
	other.global_settings.radio=""
	other.global_settings.pad="日".repeat(LIMIT/3+1)
	if other.store():
		expect(FileAccess.get_file_as_bytes(other.file_path).size()<=LIMIT,"UTF-8 byte count, not character count")
	else:
		expect(digest(other.file_path)==old,"oversize leaves original intact")

func new_aircraft(id,controller="firmware",manifest=""):
	g.navigate("home")
	g.core.controller("close","",0)
	g.saves=Profiles.new(manifest if manifest!="" else "user://"+id+".json")
	g.saves.active().id=id
	g.saves.active().controller=controller
	g.pilot=g.saves.global_settings
	g.pilot.active=id
	g.workshop.copy_after=0
	g.protect_id=""
	g.injected=false
	g.rebuild()
	expect(g.fc.active==(controller=="firmware") and g.fc.port==0 and g.saves.store(),"initialize isolated aircraft "+id)

func names():
	new_aircraft("names")
	var folder=g.saves.directory()
	g.action("bench")
	for text in ["  Åé🚁 東京  ","A\u0001B\u007fC\u0085D\u2028E\u2029F\u202eG\u2066H\u2069","🚁".repeat(26)]:
		g.action("rename")
		g.workshop.name_box.text=text
		g.action("save-name")
		var p=Profiles.new(g.saves.file_path)
		expect(p.restore() and p.directory()==folder and p.active().name==g.aircraft.name,"rename roundtrip with stable directory")
		var name=p.active().name
		if text.begins_with(" "):expect(name=="Åé🚁 東京","retain multilingual names")
		elif text.begins_with("A"):expect(name.replace(" ","")=="ABCDEFGH","single line free of display controls")
		else:expect(name=="🚁".repeat(23),"23 Unicode characters")

func preview():
	g.action("fc")
	g.action("t/import")
	g.action("t/sample")
	expect(g.tuning.allowed and g.fc.active and g.fc.srate.x==70,"import preview is nonmutating")

func staging():
	new_aircraft("stage")
	var p=g.saves
	var old=digest(p.file_path)
	expect(g.begin_copy() and p.copying() and g.aircraft.id!="stage","open tentative controller")
	expect(not p.store() and not p.restore(),"reject implicit save or reload while staging")
	expect(not g.begin_copy() and not p.begin_copy(),"reject nested copies")
	expect(digest(p.file_path)==old and not FileAccess.file_exists(p.file_path+".bak"),"staging leaves manifest untouched")
	g.abort_copy()
	expect(not p.copying() and g.aircraft.id=="stage" and g.fc.active and p.airframes.size()==1,"abort restores original")
	expect(not g.commit_copy() and digest(p.file_path)==old,"cannot commit after abort")

func failed_files():
	new_aircraft("rotation")
	var p=g.saves
	var old=digest(p.file_path)
	var folder=ProjectSettings.globalize_path(p.file_path+".bak")
	expect(DirAccess.make_dir_absolute(folder)==OK,"block backup replacement")
	var marker=folder.path_join("keep.txt")
	write(marker,"fixture")
	g.action("bench")
	g.action("copy")
	expect(g.saves.airframes.size()==1 and g.aircraft.id=="rotation" and g.fc.active,"rollback on backup failure")
	expect(digest(p.file_path)==old and FileAccess.get_file_as_string(marker)=="fixture","preserve primary and unrelated backup folder")
	var next=Profiles.new(p.file_path)
	expect(next.restore() and next.active().id=="rotation" and next.active().parts==p.active().parts,"read selected parts despite blocked backup")
	expect(not next.allow_write and next.active().controller=="acro" and not next.store(),"blocked backup forces read-only Acro")
	expect(DirAccess.rename_absolute(folder,folder+".detached")==OK,"detach synthetic backup obstacle")
	expect(next.restore() and next.active().id=="rotation" and next.airframes.size()==1,"ignore failed staged manifest")
	expect(next.allow_write and next.active().controller=="firmware" and digest(p.file_path)==old,"restore writable original after unblocking")

	new_aircraft("writefailure")
	folder=g.saves.directory()
	var file=folder.path_join(IMAGE)
	old=digest(file)
	expect(DirAccess.make_dir_absolute(file+".new")==OK,"block active controller save")
	g.action("fc")
	g.action("t/rate_01+")
	g.action("t/save")
	expect(g.fc.srate.x==70 and g.core.firmware_state().srate.x==70 and g.tuning.dirty,"failed rate save keeps original and draft")
	expect(digest(file)==old and not g.note.is_empty(),"native write failure reported with old file intact")
	g.action("back")
	expect(g.page=="fc" and g.tuning.dirty,"failed write cannot silently lose staged settings")
	g.action("t/undo")

	new_aircraft("layoutfailure")
	folder=g.saves.directory()
	file=folder.path_join(IMAGE)
	old=digest(file)
	expect(DirAccess.make_dir_absolute(folder.path_join("hd.osd.new"))==OK,"block layout save")
	g.action("options")
	var original=g.aircraft.duplicate(true)
	g.action("format")
	expect(digest(file)==old and g.aircraft==original and g.spec.hd,"failed layout switch preserves EEPROM and original kit")
	expect(g.fc.active and not g.copy_error.is_empty(),"failed layout switch reopens original controller")
	expect(DirAccess.remove_absolute(folder.path_join("hd.osd.new"))==OK,"remove synthetic layout obstruction")
	g.action("format")
	expect(g.fc.active and not g.spec.hd,"retry after layout storage recovers")
	g.action("format")
	expect(g.fc.active and g.spec.hd and digest(file)==old,"reopen original layout after failed switch")

func legacy():
	g.navigate("home")
	g.core.controller("close","",0)
	var p=Profiles.new("user://legacy.json")
	write(p.file_path,'{"version":1,"options":{},"airframes":[{"id":"legacy","controller":"firmware","parts":{}}]}')
	expect(p.restore() and p.active().firmware_seen,"old firmware aircraft without presence flag")
	g.saves=p
	g.pilot=p.global_settings
	g.rebuild()
	expect(not g.fc.active and not DirAccess.dir_exists_absolute(p.directory()),"missing legacy directory stays absent")
	g.action("fc")
	g.action("controller")
	g.action("bench")
	g.workshop.copy_after=0
	g.action("copy")
	expect(p.active().id=="legacy" and p.airframes.size()==1,"Acro cannot disguise a missing prior tune")

func failed_copy(id,action,native):
	new_aircraft(id)
	var p=g.saves
	var path=p.directory().path_join(IMAGE)
	var original=digest(path)
	if action=="t/importcopy":preview()
	else:g.action("bench" if action=="copy" else "fc")
	if native:
		g.protect_id=id
	else:
		expect(DirAccess.make_dir_absolute(ProjectSettings.globalize_path(p.file_path+".new"))==OK,"block hangar commit "+id)
	g.note=""
	g.action(action)
	expect(not native or g.injected,"inject candidate EEPROM failure "+id)
	expect(g.aircraft.id==id and p.airframes.size()==1 and p.index==0 and g.pilot.active==id,"rollback in memory "+id)
	expect(saved(p.file_path,id,1),"rollback on disk "+id)
	if FileAccess.file_exists(p.file_path+".bak"):expect(saved(p.file_path+".bak",id,1),"rollback in backup "+id)
	expect(g.fc.active and g.fc.port==0 and g.fc.srate.x==70,"original controller restored "+id)
	expect(original!="" and digest(path)==original,"source EEPROM intact "+id)
	if action=="t/importcopy":
		expect(g.tuning.last_error!="" and not g.tuning.allowed and g.tuning.text_copy=="","clear rejected import "+id)
		expect(g.tuning.edit[0][1]==70,"restore original rate preview "+id)
		expect(g.tuning.report.is_empty() and g.tuning.filename.is_empty() and not g.tuning.dirty,"discard failed import report "+id)
	else:
		expect(g.note!="" and not "Fresh virtual controller" in g.note and not "Saved a separate copy" in g.note,"no success on failed "+id)

func acro():
	# A first-use Acro aircraft can have no controller image at all.
	new_aircraft("acrocopy","acro")
	var file=g.saves.directory().path_join(IMAGE)
	expect(not FileAccess.file_exists(file),"Acro needs no controller image")
	g.action("bench")
	g.action("copy")
	expect(g.aircraft.controller=="acro" and g.saves.index==1 and g.saves.airframes.size()==2,"copy Acro without EEPROM")
	expect(not FileAccess.file_exists(g.saves.directory().path_join(IMAGE)),"Acro leaves storage empty")
	g.action("fc")
	g.action("controller")
	expect(g.fc.active and g.aircraft.controller=="firmware" and FileAccess.file_exists(g.saves.directory().path_join(IMAGE)),"first Betaflight activation")
	expect(not FileAccess.file_exists(file),"Acro source untouched")

func acro_rates():
	# Give Betaflight a distinct rate on the same aircraft. Use the normal
	# manifest name inside the disposable profile so Main can reload it.
	new_aircraft("acrorates","firmware",Profiles.FILE)
	g.action("fc")
	g.action("t/rate_01+")
	g.action("t/rate_01+")
	g.action("t/save")
	expect(g.fc.active and g.fc.srate.x==72,"independent Betaflight baseline")
	g.action("controller")
	expect(not g.fc.active and g.aircraft.controller=="acro" and g.tuning.edit[0][1]==70,"Acro starts at its own rate")
	var image=g.saves.directory().path_join(IMAGE)
	var tune=digest(image)
	var before=digest(Profiles.FILE)
	var backup=digest(Profiles.FILE+".bak")
	var temp=ProjectSettings.globalize_path(Profiles.FILE+".new")
	expect(DirAccess.make_dir_absolute(temp)==OK,"block temporary hangar write")
	g.action("t/rate_01+")
	g.note=""
	g.action("t/save")
	expect(g.tuning.dirty and g.tuning.edit[0][1]==71,"failed Acro save keeps the draft")
	expect(g.aircraft.rates[0]==70 and g.saves.active().rates[0]==70 and g.spec.max_dps.x==700,"failed Acro save leaves live rates alone")
	expect("Retry" in g.note and "Revert" in g.note,"failed Acro save offers retry or revert")
	for action in ["back","controller"]:
		g.action(action)
		expect(g.page=="fc" and not g.fc.active and g.aircraft.controller=="acro" and g.tuning.dirty and g.tuning.edit[0][1]==71,"failed Acro draft blocks "+action)
	expect(before!="" and digest(Profiles.FILE)==before and digest(Profiles.FILE+".bak")==backup,"failed Acro save preserves both generations")
	expect(DirAccess.rename_absolute(temp,temp+".detached")==OK,"unblock temporary hangar write")
	g.action("t/save")
	expect(not g.tuning.dirty and g.aircraft.rates[0]==71 and g.spec.max_dps.x==710,"retry applies Acro rate")
	# Check durability before close() gets another chance to save.
	var check=Profiles.new()
	expect(check.restore() and check.active().controller=="acro" and check.active().rates[0]==71,"retry committed Acro rate immediately")
	expect(tune!="" and digest(image)==tune,"Acro retry preserves Betaflight EEPROM")
	await close()
	setup()
	g.action("fc")
	expect(g.aircraft.id=="acrorates" and not g.fc.active and g.tuning.edit[0][1]==71 and g.spec.max_dps.x==710,"restart restores Acro rate")
	g.action("controller")
	expect(g.fc.active and g.tuning.edit[0][1]==72 and g.fc.srate.x==72 and digest(image)==tune,"restart preserves independent Betaflight tune")

func readonly_rates():
	g.navigate("home")
	g.core.controller("close","",0)
	var p=Profiles.new("user://readonlyrates.json")
	write(p.file_path,'{"version":2,"unknown":"keep"}')
	var before=digest(p.file_path)
	p.restore()
	g.saves=p
	g.pilot=p.global_settings
	g.rebuild()
	g.action("fc")
	expect(not p.allow_write and not g.fc.active and g.aircraft.controller=="acro","temporary read-only Acro")
	g.action("t/rate_01+")
	g.action("t/save")
	expect("read only" in g.note and g.tuning.dirty and g.tuning.edit[0][1]==71,"read-only save reports retained draft")
	expect(g.aircraft.rates[0]==70 and g.spec.max_dps.x==700 and digest(p.file_path)==before,"read-only save leaves rates and future manifest intact")
	g.action("t/undo")
	expect(not g.tuning.dirty and g.tuning.edit[0][1]==70,"revert restores temporary Acro rate")
	g.action("back")
	expect(g.page=="home" and digest(p.file_path)==before,"can leave temporary Acro after reverting")

func tuned_copy():
	new_aircraft("twobanks")
	g.action("fc")
	g.action("t/rate_01+")
	g.action("t/save")
	g.action("options")
	g.action("format")
	g.action("format")
	g.action("fc")
	g.action("controller")
	var folder=g.saves.directory()
	var before={}
	for file in [IMAGE,"hd.osd","analog.osd"]:
		before[file]=digest(folder.path_join(file))
		expect(before[file]!="","original has "+file)
	g.action("bench")
	g.action("copy")
	var copy=g.saves.directory()
	expect(folder!=copy and g.aircraft.controller=="acro" and not g.fc.active,"Acro copy retains previous tune offline")
	for file in before:
		expect(digest(copy.path_join(file))==before[file],"duplicate "+file)
	g.action("fc")
	g.action("controller")
	expect(g.fc.active and g.fc.srate.x==71,"resume tune from Acro")
	g.action("t/rate_01+")
	g.action("t/save")
	expect(g.fc.active and g.fc.srate.x==72 and digest(copy.path_join(IMAGE))!=before[IMAGE],"retune only the duplicate")
	for file in before:
		expect(digest(folder.path_join(file))==before[file],"independent source "+file)

func damaged():
	new_aircraft("damaged")
	g.core.controller("close","",0)
	var file=g.saves.directory().path_join(IMAGE)
	var bytes=FileAccess.get_file_as_bytes(file)
	expect(bytes.size()==32768,"controller image present")
	if bytes.size()!=32768:return
	bytes[0]^=255
	put(file,bytes)
	g.rebuild()
	expect(not g.fc.active,"checksum failure prevents use")
	g.action("bench")
	g.action("copy")
	expect(g.saves.airframes.size()==1 and saved(g.saves.file_path,"damaged",1),"no new damaged aircraft")
	expect(FileAccess.get_file_as_bytes(file)==bytes,"damaged original retained")
	new_aircraft("badlayout")
	var layout=g.saves.directory().path_join("analog.osd")
	put(layout,PackedByteArray([3,1,4]))
	g.action("bench")
	g.action("copy")
	expect(g.saves.airframes.size()==1 and saved(g.saves.file_path,"badlayout",1),"reject truncated alternate layout")
	expect(FileAccess.get_file_as_bytes(layout)==PackedByteArray([3,1,4]),"retain damaged layout")

func followup():
	new_aircraft("source")
	var p=g.saves
	var original=p.directory().path_join(IMAGE)
	var old=digest(original)
	preview()
	g.action("t/importcopy")
	expect(g.fc.active and g.fc.srate.x==76 and p.index==1 and p.airframes.size()==2,"tuned duplicate committed")
	if p.index!=1:return
	var selected=p.active().id
	var file=p.directory().path_join(IMAGE)
	expect(digest(file)!="" and digest(file)!=old and digest(original)==old,"only the new image changed")
	expect(saved(p.file_path,selected,2) and saved(p.file_path+".bak","source",1),"one atomic hangar commit")
	# Failing on a later aircraft must restore its tune and nonzero selection.
	g.tuning.preview("set roll_srate = 82","newer tune")
	expect(g.tuning.allowed,"preview changes to tuned duplicate")
	g.protect_id=selected
	g.action("t/importcopy")
	expect(g.injected and g.aircraft.id==selected and p.index==1 and p.airframes.size()==2,"rollback to a nonzero selection")
	expect(g.fc.active and g.fc.srate.x==76 and g.tuning.edit[0][1]==76,"restore actual tune and edit state")
	expect(saved(p.file_path,selected,2) and saved(p.file_path+".bak","source",1),"failed follow-up preserves both generations")

func missing():
	new_aircraft("remaining")
	var p=g.saves
	var original=p.directory().path_join(IMAGE)
	var old=digest(original)
	preview()
	g.action("t/importcopy")
	expect(p.index==1 and g.fc.active and g.fc.srate.x==76,"missing image starts as a tuned duplicate")
	if p.index!=1:return
	var selected=p.active().id
	var file=p.directory().path_join(IMAGE)
	g.core.controller("close","",0)
	expect(DirAccess.rename_absolute(file,file+".detached")==OK,"simulate previously tuned image missing")
	var moved=digest(file+".detached")
	g.saves=Profiles.new(p.file_path)
	expect(g.saves.restore() and g.saves.active().id==selected,"previously tuned selection restored")
	g.pilot=g.saves.global_settings
	g.rebuild()
	expect(not g.fc.active and not FileAccess.file_exists(file),"no silent stock replacement")
	g.launch()
	expect(g.page!="flight","block launch with missing tuned image")
	g.action("fc")
	g.action("controller")
	g.action("controller")
	expect(not g.fc.active and not FileAccess.file_exists(file),"switching Acro on and off preserves the missing path")
	g.action("fc")
	g.action("t/clean")
	expect(g.fc.active and g.fc.srate.x==70 and g.saves.airframes.size()==3,"recover with fresh controller on separate aircraft")
	expect(g.aircraft.id!=selected and saved(p.file_path,g.aircraft.id,3),"fresh copy persisted")
	expect(digest(original)==old and digest(file+".detached")==moved and digest(file)=="","recovery leaves both previous paths intact")

func orphan():
	setup()
	var path=g.saves.file_path
	var dir=g.saves.directory()
	expect(g.aircraft.id=="k5" and g.fc.active and g.fc.srate.x==70 and g.fc.port==0,"ordinary first startup")
	g.action("fc")
	g.action("t/rate_01+")
	g.action("t/save")
	g.action("options")
	g.action("format")
	expect(g.fc.active and g.fc.srate.x==71 and not g.spec.hd,"synthetic tuned analog aircraft")
	await close()
	var before={}
	for file in DirAccess.get_files_at(dir):before[file]=digest(dir.path_join(file))
	for file in [path,path+".bak"]:
		if FileAccess.file_exists(file):expect(DirAccess.rename_absolute(file,file+".detached")==OK,"detach synthetic manifest")
	g=FaultHost.new()
	root.add_child(g)
	g.set_process(false)
	g.auto_mode=false
	expect(g.page=="home" and g.fc.active and g.aircraft.id!="k5" and g.fc.srate.x==70 and g.saves.warning!="","rescue orphan on startup")
	var after={}
	for file in DirAccess.get_files_at(dir):after[file]=digest(dir.path_join(file))
	expect(before.has(IMAGE) and before==after,"do not switch orphaned analog EEPROM to HD")

func exercise():
	var actual=OS.get_user_data_dir().replace("\\","/")
	var allowed=OS.get_environment("KILN_RECOVERY_ROOT").replace("\\","/")
	if DisplayServer.get_name()!="headless" or allowed!=actual or actual.get_file()!="RadioQAFixture":
		print("QA_FAIL run tests/profiles/recovery.py in a private work folder")
		quit(8)
		return
	if DirAccess.dir_exists_absolute("user://aircraft") or FileAccess.file_exists(Profiles.FILE) or FileAccess.file_exists(Profiles.FILE+".bak"):
		print("QA_FAIL recovery requires an empty isolated fixture")
		quit(8)
		return
	await orphan()
	formats()
	size_limit()
	names()
	staging()
	failed_files()
	legacy()
	for action in ["copy","t/clean","t/importcopy"]:
		var id=action.get_file()
		failed_copy(id+"_metadata",action,false)
		if action!="copy":failed_copy(id+"_controller",action,true)
	acro()
	tuned_copy()
	damaged()
	followup()
	missing()
	await acro_rates()
	readonly_rates()
	expect(g.core.firmware_state().port==0,"no listener")
	await close()
	print("SAVE_RECOVERY ",("PASS " if failed.is_empty() else "FAIL "),passed," passed, ",failed.size()," failed")
	quit(0 if failed.is_empty() else 7)
