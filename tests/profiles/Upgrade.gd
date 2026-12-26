# Run via upgrade.py. Model the fields written by the earlier v1 writers,
# without calling today's defaults or loading an old game or pilot profile.
extends SceneTree

const Profiles=preload("res://Profiles.gd")
const Catalog=preload("res://catalog/Catalog.gd")
const SECOND="k1766711000_745001"
# Synthetic six-axis WinMM preset, stored even when keyboard is selected.
const PRESET="FPVR1 mm.0.48.880.8.63.b3028bd9 0.015625 2 0 -1 1 3 0 1 -1 1 0 -1 1 0 0 1 -1 2 4 -1 1 7ec3e13d"
var checks=0
var failures=0

func expect(ok,label):
	checks+=1
	if not ok:
		failures+=1
		print("UPGRADE_FAIL ",label)
	return ok

func legacy(minor):
	var options={
		"input":"radio" if minor==3 else "keys","radio":PRESET,"pad":"silos","volume":35,
		"sticks":false,"osd":false,"video_fx":false,"latency":true,"wind":2,"quality":2,
		"limit":144,"fullscreen":true,"fps":true,"active":SECOND,"launches":13
	}
	var parts={
		"frame":"light215","fc":"f4","esc":"sixty","motor":"m1950","prop":"p5140",
		"battery":"rl3","receiver":"rx24","camera":"sd_cam","vtx":"sd_link","antenna":"long",
		"gps":"gnss","action_cam":"naked","accessory":"armor","radio":"usb",
		"goggles":"sd_visor","ballast":"b25"
	}
	var second={
		"id":SECOND,"name":"Silos · Åsa","parts":parts,"tilt":37,"fov":106,"accent":3,
		"controller":"acro" if minor==3 else "firmware","rates":[77,78,63],
		"center":[17,18,12],"expo":[31,32,22]
	}
	var first=second.duplicate(true)
	first.merge({"id":"k5","name":"HD Freestyle","controller":"firmware","tilt":24,
		"fov":124,"rates":[70,70,56]},true)
	first.parts.merge({"camera":"hd_cam","vtx":"hd_link","goggles":"hd_visor"},true)
	# 0.2 stored the selected lens with a single tilt/FOV. 0.3 also
	# remembered individual lens settings. Neither writer knew firmware_seen.
	if minor==3:
		first.merge({"last_hd":"hd_cam","optics":{}})
		second.merge({"last_hd":"hd_mini","optics":{"hd_mini":[41,112],"sd_cam":[37,106]}})
	return {"version":1,"options":options,"airframes":[first,second]}

func put(path,body):
	var f=FileAccess.open(path,FileAccess.WRITE)
	if not expect(f!=null,"create synthetic "+path):return
	f.store_string(body)
	f.close()

func preserved(actual,source):
	for key in source:
		if not actual.has(key) or actual[key]!=source[key]:return false
	return true

func inspect(p,source,label):
	if not expect(p.restore() and p.allow_write and p.airframes.size()==2,label+" readable pair"):return
	expect(p.index==1 and p.active().id==SECOND and p.directory().get_file()==SECOND,label+" selected aircraft and folder")
	expect(preserved(p.global_settings,source.options) and p.global_settings.lens,label+" input, calibration, pad, flags and new lens default")
	for i in 2:
		var a=p.airframes[i]
		expect(preserved(a,source.airframes[i]),label+" parts, rates, controller and camera "+a.id)
		expect(a.firmware_seen,label+" existing virtual tune "+a.id)
		expect(Catalog.spec(a.parts).hd==(i==0),label+" video format "+a.id)
	if not source.airframes[1].has("optics"):
		expect(p.active().last_hd=="hd_cam" and p.active().optics.is_empty(),label+" no invented lens history")

func attempt(minor,lock):
	var label="0.%d %s"%[minor,lock]
	var folder=ProjectSettings.globalize_path("user://v%d_%s"%[minor,lock])
	if not expect(DirAccess.make_dir_absolute(folder)==OK,label+" fresh folder"):return
	var path=folder.path_join("hangar-v1.json")
	var source=legacy(minor)
	var original=JSON.stringify(source,"\t")
	var backup=path+".bak"
	var previous=source.duplicate(true)
	previous.options.active="k5"
	previous.options.volume=15
	var prior=JSON.stringify(previous,"\t")
	var had_backup=lock!="first"
	put(path,original)
	if had_backup:put(backup,prior)
	var p=Profiles.new(path)
	inspect(p,source,label)
	if p.airframes.size()!=2:return
	expect(FileAccess.get_file_as_string(path)==original,label+" read without rewriting")
	# Windows allows a concurrent read, but not a rename over that handle.
	# A blocked primary fails after backup staging. A blocked backup fails
	# earlier. With no previous backup a failed write must not invent one.
	var held
	var obstacle=""
	if lock in ["new","bak.new"]:
		obstacle=path+"."+lock
		if not expect(DirAccess.make_dir_absolute(obstacle)==OK,label+" block staging"):return
		put(obstacle.path_join("marker"),"untouched")
	else:
		held=FileAccess.open(backup if lock=="backup" else path,FileAccess.READ)
		if not expect(held!=null,label+" hold reader"):return
	p.global_settings.volume=65
	expect(not p.store() and not p.warning.is_empty(),label+" refuses blocked replacement")
	if held:held.close()
	else:
		expect(FileAccess.get_file_as_string(obstacle.path_join("marker"))=="untouched",label+" leave obstacle intact")
		if not expect(DirAccess.rename_absolute(obstacle,obstacle+".detached")==OK,label+" unblock staging"):return
	expect(FileAccess.get_file_as_string(path)==original,label+" preserve primary bytes")
	if had_backup:
		expect(FileAccess.get_file_as_string(backup)==prior,label+" preserve earlier backup bytes")
	else:
		expect(not FileAccess.file_exists(backup),label+" leave backup absent")
	expect(p.store(),label+" retry after unblocking")
	expect(FileAccess.get_file_as_string(backup)==original,label+" rotate original once")
	expect(p.store() and FileAccess.get_file_as_string(backup)==original,label+" no-op exit preserves distinct backup")
	source.options.volume=65
	var reload=Profiles.new(path)
	inspect(reload,source,label+" retry")
	# No edit on this launch. A reader should not cause a spurious Save
	# failure or rotate away the last pre-upgrade state.
	held=FileAccess.open(path,FileAccess.READ)
	if expect(held!=null,label+" hold reloaded primary"):
		expect(reload.store() and FileAccess.get_file_as_string(backup)==original,label+" no-op after restart")
		held.close()
	expect(DirAccess.get_files_at(folder).size()==2,label+" no stray staging or rollback files")

func fallback():
	# A truncated newer write must not replace the last readable v1 backup.
	var source=legacy(2)
	var original=JSON.stringify(source,"\t")
	var path=Profiles.FILE
	put(path,'{"version":1,"options":')
	put(path+".bak",original)
	var p=Profiles.new()
	inspect(p,source,"0.2 fallback")
	expect(not p.valid_primary and not p.warning.is_empty(),"announce recovery")
	expect(p.store() and FileAccess.get_file_as_string(path+".bak")==original,"retain readable v1 backup after repair")
	inspect(Profiles.new(),source,"repaired")

func repair_backup():
	# The primary already has the current encoding. A no-op save normally
	# skips rotation, but here the only backup is a truncated file.
	var path="user://previous.json"
	var backup=path+".bak"
	var source=legacy(3)
	put(path,JSON.stringify(source,"\t"))
	var p=Profiles.new(path)
	if not expect(p.restore() and p.store(),"prepare upgraded primary"):return
	var primary=FileAccess.get_file_as_string(path)
	var damaged='{"version":1,"airframes":['
	put(backup,damaged)
	var current=Profiles.new(path)
	inspect(current,source,"damaged backup")
	var recovery=""
	for file in DirAccess.get_files_at("user://"):
		if file.begins_with(backup.get_file()+".recovery-"):
			recovery="user://"+file
	expect(recovery!="" and FileAccess.get_file_as_string(recovery)==damaged,"protect damaged bytes before repair")
	var held=FileAccess.open(backup,FileAccess.READ)
	if not expect(held!=null,"hold damaged backup"):return
	expect(not current.store(),"locked damaged backup cannot be repaired")
	held.close()
	expect(FileAccess.get_file_as_string(path)==primary and FileAccess.get_file_as_string(backup)==damaged,"failed repair preserves originals")
	expect(current.store() and FileAccess.get_file_as_string(backup)==primary,"repair unreadable backup on unchanged save")
	expect(recovery!="" and FileAccess.get_file_as_string(recovery)==damaged,"keep damaged bytes after successful repair")
	inspect(Profiles.new(backup),source,"read repaired backup independently")

func _initialize():
	var root_path=OS.get_user_data_dir().simplify_path()
	var expected=OS.get_environment("KILN_UPGRADE_ROOT").simplify_path()
	if DisplayServer.get_name()!="headless" or root_path!=expected or root_path.get_file()!="UpgradeFixture" or not DirAccess.get_files_at("user://").is_empty():
		print("UPGRADE_FAIL Use the isolated upgrade.py runner.")
		quit(8)
		return
	for minor in [2,3]:
		for lock in ["primary","backup","first","new","bak.new"]:
			attempt(minor,lock)
	fallback()
	repair_backup()
	print("UPGRADE ",("PASS " if failures==0 else "FAIL "),checks," checks, ",failures," failed")
	quit(0 if failures==0 else 1)
