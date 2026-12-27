extends RefCounted

# Only reports and whitelisted controller values leave the import preview.
# A preview is single-use, including when the copy cannot be saved.
const AXES=["roll","pitch","yaw"]
const TYPES=["Betaflight","Raceflight","KISS","Actual","Quick"]
const SAMPLE="""# Kiln FPV example, for the virtual controller only
rateprofile 0
set rates_type = ACTUAL
set roll_rc_rate = 14
set roll_srate = 76
set roll_rc_expo = 23
set pitch_srate = 72
set yaw_srate = 60
set vbat_warning_cell_voltage = 358
set osd_vbat_pos = 2147
resource MOTOR 1 B00
set motor_pwm_protocol = DSHOT600
set unsupported_example = 1
save
"""
const PER_PAGE=12
const TABS=["setup","receiver","rates","pid","modes","motors","osd","battery","import","app"]
const Presets=preload("res://aircraft/Presets.gd")
var setup_view=preload("res://aircraft/SetupView.gd").new()
var gains=preload("res://aircraft/GainEditor.gd").new()
var modes=preload("res://aircraft/ModesView.gd").new()
var motors=preload("res://aircraft/MotorView.gd").new()
var layout=preload("res://aircraft/OsdEditor.gd").new()
var power=preload("res://aircraft/PowerView.gd").new()
var saved_rate=-1
var saved_pid=-1
var aircraft_id=""
var sim
var tab="rates"
var family=3
var edit=[]
var dirty=false
var preview_rect:Rect2:
	get:return layout.preview_rect
var draft_xy:Vector2i:
	get:return layout.draft_xy
var warn:int:
	get:return power.warn
var texture
var pack_voltage=0.
var since_draw=0.
var text_copy=""
var report=[]
var summary=""
var report_index=0
var allowed=false
var app
var dialog
var filename=""
var mode_label=""
var waiting=false
var last_error=""

func attach(host):
	sim=host
	sim.get_window().files_dropped.connect(drop)
	if ResourceLoader.exists("res://LocalApp.gd"):
		app=load("res://LocalApp.gd").new()

func snapshot():
	var fc=sim.fc
	var a=sim.aircraft
	family=fc.type if fc.active else 3
	mode_label=TYPES[family] if family>=0 and family<TYPES.size() else "Custom"
	edit=[]
	for i in 3:
		edit.append([fc.rc_rate[i],fc.srate[i],fc.expo[i]] if fc.active else [a.center[i],a.rates[i],a.expo[i]])
	aircraft_id=a.id
	saved_rate=fc.get("rate_profile",-1) if fc.active else -1
	saved_pid=fc.get("pid_profile",-1) if fc.active else -1
	gains.snapshot(fc)
	power.snapshot(fc,a)
	layout.snapshot(fc,sim.spec.get("hd",true))
	motors.snapshot(fc,a)
	modes.snapshot(fc,a)
	dirty=false
	since_draw=1.

func _clear_controller_view():
	discard()
	sim.deck.targets.clear()
	layout.release()
	texture=null
	pack_voltage=0.
	last_error=""

func enter():
	setup_view.close()
	_clear_controller_view()
	tab="rates"
	snapshot()

func stop_link():
	if app:app.stop()
	if sim.fc.get("port",0):
		sim.fc=sim.core.controller("connect","",0)
		if not sim.fc.ok:sim.notify(sim.fc.status)
		snapshot()

func leave():
	setup_view.close()
	layout.release()
	motors.close()
	stop_link()
	discard()
	texture=null
	if dialog:dialog.hide()

func discard():
	allowed=false
	text_copy=""
	report.clear()
	summary=""
	filename=""
	report_index=0
	waiting=false

func poll(dt):
	if tab=="setup":setup_view.step(dt)
	if tab in ["receiver","modes"] and sim.active_window:
		if sim.pilot.input!="udp":sim.rx=sim.core.receiver("","",0)
	if app and sim.fc.port>0:app.poll()
	if not sim.fc.active:return
	sim.core.tick(clampf(dt,.0,.1),Vector4.ZERO,false,true)
	sim.fc=sim.core.firmware_state()
	since_draw+=dt
	if tab=="osd" and since_draw>.08:
		since_draw=0.
		pack_voltage=sim.core.telemetry().volts
		var width=1280 if sim.spec.hd else 960
		var pixels=sim.core.osd_delta(width,720,not texture or texture.get_width()!=width)
		if not pixels.is_empty():
			var frame=Image.create_from_data(width,720,false,Image.FORMAT_RGBA8,pixels)
			if not texture or texture.get_width()!=width:texture=ImageTexture.create_from_image(frame)
			else:texture.update(frame)

func can_leave() -> bool:
	if dirty:
		sim.notify("Save settings or Revert before leaving.")
		return false
	if allowed:
		sim.notify("Apply to copy or discard the preview first.")
		return false
	return true

func change_tab(next) -> bool:
	if next not in TABS or (not sim.fc.active and next!="rates"):return false
	if next!=tab:
		if not can_leave():return false
		setup_view.close()
		motors.close()
		sim.deck.targets.clear()
		layout.release()
		stop_link()
		discard()
		snapshot()
		last_error=""
		tab=next
		if tab=="setup":setup_view.open(sim)
	return true

func start_link():
	if sim.page!="fc" or tab!="app":return
	sim.deck.targets.clear()
	if sim.fc.port>0:
		stop_link()
		return
	if not sim.fc.active:return
	last_error=""
	sim.fc=sim.core.controller("connect","",1)
	if not sim.fc.ok:
		last_error=sim.fc.status
		if "bind" in last_error:last_error="Local controller port 5761 is unavailable. Close the other session and retry."
		return
	if app:
		var folder=OS.get_executable_path().get_base_dir()
		var archive=folder.path_join("Betaflight-App.zip")
		if sim.auto_mode and OS.has_feature("editor"):
			archive=sim.out_dir.get_base_dir().path_join("bf-app/Betaflight-App.zip")
		var expected=preload("res://BuildInfo.gd").COMPANION
		if not OS.has_feature("editor") and (expected.is_empty() or FileAccess.get_sha256(archive)!=expected):
			last_error="App package does not match this build. Keep the original ZIP beside Kiln.exe."
		elif not app.start(archive):
			last_error=app.error
		if not last_error.is_empty():stop_link()

func choose():
	if not dialog:
		dialog=FileDialog.new()
		dialog.title="Open a local copy of Betaflight settings"
		dialog.access=FileDialog.ACCESS_FILESYSTEM
		dialog.file_mode=FileDialog.FILE_MODE_OPEN_FILE
		dialog.filters=PackedStringArray(["*.txt, *.cfg, *.cli, *.diff, *.dump, *.bflog ; Betaflight text","* ; All files"])
		dialog.use_native_dialog=true
		dialog.file_selected.connect(file_copy)
		sim.add_child(dialog)
	dialog.popup_centered_ratio(.68)

func drop(files):
	# File callbacks bypass Main._input and can arrive over a modal prompt.
	if sim.page!="fc" or not sim.fc.active or sim.deck.shutdown.opened or sim.deck.shutdown.closing:return
	if sim.fc.port:
		sim.notify("Close the App link before importing.")
		return
	if files.size()!=1:
		sim.notify("Drop one CLI or diff text file at a time.")
		return
	if not can_leave() or not change_tab("import"):return
	file_copy(files[0])

func file_copy(path):
	if sim.page!="fc" or tab!="import" or sim.fc.port or not sim.fc.active:return
	if sim.deck.shutdown.opened or sim.deck.shutdown.closing:return
	if not can_leave():return
	discard()
	var f=FileAccess.open(path,FileAccess.READ)
	if not f:
		last_error="Could not open this copy for reading."
		return
	if f.get_length()>262144 or f.get_length()==0:
		last_error="Choose a nonempty text file up to 256 KiB."
		return
	var raw=f.get_buffer(f.get_length())
	if raw.size()!=f.get_length() or raw.has(0):
		last_error="Choose a text export. Binary data is unsupported."
		return
	var decoded=raw.get_string_from_utf8()
	if decoded.is_empty() or decoded.to_utf8_buffer()!=raw:
		# Some parsers strip a leading UTF-8 BOM.
		if raw.size()<3 or raw.slice(0,3)!=PackedByteArray([239,187,191]) or decoded.to_utf8_buffer()!=raw.slice(3):
			last_error="Use UTF-8 or plain ASCII text."
			return
	preview(decoded,path.get_file().left(64))

func preview(value:String,source:String):
	if not can_leave():return
	discard()
	last_error=""
	if sim.page!="fc" or tab!="import" or not sim.fc.active or sim.fc.port:return
	filename=source
	var result=sim.core.controller("preview",value,0)
	allowed=result.ok
	if allowed:text_copy=value
	else:last_error=result.status
	sim.deck.targets.clear()
	show_report(result.report)

func show_report(lines):
	report=Array(lines.split("\n",false))
	summary=report.pop_front() if not report.is_empty() else ""
	report_index=0

func apply_copy():
	if sim.page!="fc" or tab!="import" or not allowed or text_copy=="":return
	if not sim.fc.active or sim.fc.port:return
	_copy_controller(false)

func _copy_failed(reason:String):
	# Main has already restored the original selection and reopened its controller.
	snapshot()
	last_error=reason if not reason.is_empty() else "Could not save the new aircraft."
	sim.notify("Copy failed. Original retained.")

func _copy_controller(fresh:bool):
	var original=sim.aircraft.id
	var contents=text_copy
	var source=filename
	var receipt=""
	_clear_controller_view()
	if not sim.begin_copy(fresh):
		_copy_failed(sim.copy_error)
		return
	if sim.aircraft.id==original or not sim.fc.active:
		sim.abort_copy()
		_copy_failed("Could not open a separate virtual controller.")
		return
	if not fresh:
		var result=sim.core.controller("apply",contents,0)
		if not result.ok or not result.active:
			sim.abort_copy()
			_copy_failed(result.status)
			return
		sim.fc=result
		receipt=result.report
	# Only publish the new aircraft and report once its settings have persisted.
	if not sim.commit_copy():
		_copy_failed(sim.copy_error)
		return
	if fresh:
		tab="rates"
		snapshot()
		sim.notify("Fresh virtual controller on a new copy.")
		return
	sim.reset_craft()
	snapshot()
	filename=source
	show_report(receipt)
	sim.notify("Imported into "+sim.aircraft.name+". Original preserved.")

func tune_script():
	var lines=PackedStringArray()
	for i in 3:
		for j in 3:
			var key=AXES[i]+["_rc_rate","_srate","_expo"][j]
			var old=[sim.fc.rc_rate,sim.fc.srate,sim.fc.expo][j][i]
			if edit[i][j]!=old:lines.append("set %s = %d"%[key,edit[i][j]])
	return "\n".join(lines)

func _save_error(controller_saved=false):
	# Keep recovery instructions on the page after the short notice fades.
	if not sim.saves.allow_write:last_error=sim.saves.warning
	if controller_saved:sim.notify("Controller saved. Could not update the hangar.")
	elif sim.saves.allow_write:sim.notify("Could not save settings. Retry Save or choose Revert.")
	else:sim.notify("Hangar is read only. Revert to leave.")

func change_profile(pid:bool,delta:int):
	if not sim.fc.active or sim.fc.port or tab not in ["rates","pid"]:return
	if not can_leave():return
	if not sim.saves.allow_write:
		_save_error()
		return
	var key="pid_profile" if pid else "rate_profile"
	var command="profile" if pid else "rateprofile"
	var index=posmod(int(sim.fc[key])+delta,4)
	var result=sim.core.controller("apply","%s %d"%[command,index],0)
	if not result.ok or not result.active:
		sim.notify(result.status)
		return
	sim.fc=result
	snapshot()
	if result[key]!=index:
		last_error="The controller changed profiles unexpectedly. Check the active profile."
		return
	sim.note=""
	last_error=""

func _script() -> String:
	match tab:
		"rates":return tune_script()
		"pid":return gains.script()
		"osd":return layout.script()
		"motors":return motors.script()
		"battery":return power.script()
	return ""

func _verified(fc) -> bool:
	if not fc.active or fc.pid_profile!=saved_pid or fc.rate_profile!=saved_rate:return false
	match tab:
		"rates":
			for i in 3:
				if edit[i]!=[fc.rc_rate[i],fc.srate[i],fc.expo[i]]:return false
			return true
		"pid":return gains.matches(fc)
		"osd":return layout.matches(fc)
		"battery":return power.matches(fc)
		"motors":return motors.matches(fc)
		"modes":return modes.available
	return false

func save():
	if sim.page!="fc" or not dirty or sim.fc.port or aircraft_id!=sim.aircraft.id:return
	last_error=""
	if not sim.saves.allow_write:
		_save_error()
		return
	if sim.fc.active:
		if tab not in ["rates","pid","motors","modes","osd","battery"]:return
		if sim.fc.pid_profile!=saved_pid or sim.fc.rate_profile!=saved_rate:
			last_error="The active profile changed. Revert before editing."
			return
		var script=_script()
		if not script.is_empty():
			var result=sim.core.controller("apply",script,0)
			if not result.ok or not result.active:
				sim.notify(result.status)
				return
			sim.fc=result
		if not _verified(sim.fc):
			last_error="The virtual controller did not confirm the requested values. Revert to inspect."
			return
		# Firmware writes and the hangar manifest are separate transactions.
		# Never publish a new pack or output limit after a failed hangar write.
		var changed={}
		if tab=="battery" and power.pack_dirty:changed.match_data=power.match_data.duplicate()
		if tab=="motors" and sim.aircraft.motor_limit!=motors.limit:changed.motor_limit=motors.limit
		if tab=="modes":changed.mode_ranges=modes.ranges.duplicate()
		var old={}
		for key in changed:
			old[key]=sim.aircraft[key]
			sim.aircraft[key]=changed[key]
		if not sim.saves.store():
			for key in old:sim.aircraft[key]=old[key]
			_save_error(not script.is_empty())
			return
		if not changed.is_empty():sim.rebuild()
	else:
		if tab!="rates":return
		# Local rates and the aircraft live in the same JSON. Keep both
		# the old live rates and the draft available until it is durable.
		var old_center=sim.aircraft.center.duplicate()
		var old_rates=sim.aircraft.rates.duplicate()
		var old_expo=sim.aircraft.expo.duplicate()
		for i in 3:
			sim.aircraft.center[i]=edit[i][0]
			sim.aircraft.rates[i]=edit[i][1]
			sim.aircraft.expo[i]=edit[i][2]
		if not sim.saves.store():
			sim.aircraft.center=old_center
			sim.aircraft.rates=old_rates
			sim.aircraft.expo=old_expo
			_save_error()
			return
		sim.rebuild()
	snapshot()
	sim.notify("Saved to "+sim.aircraft.name+".")

func canvas():
	return layout.canvas(sim.spec.hd)

func move_voltage(pos,first=false):
	if tab=="osd" and sim.fc.active and layout.move(pos,first):dirty=layout.dirty

func press(id):
	if id in TABS:
		change_tab(id)
		return
	if id=="rx/setup" and tab in ["receiver","modes"] and can_leave():
		sim.open_menu("radio")
		return
	if id.begins_with("profile/"):
		if id in ["profile/pid+","profile/pid-","profile/rates+","profile/rates-"]:
			change_profile(id.begins_with("profile/pid"),1 if id.ends_with("+") else -1)
		return
	if tab=="setup" and id.begins_with("setup/"):
		setup_view.press(id.trim_prefix("setup/"))
		return
	if tab=="import" and id.begins_with("preset/"):
		var preset=id.trim_prefix("preset/")
		var text=Presets.script(preset,sim.fc)
		if text!="":preview(text,Presets.title(preset))
		return
	if sim.fc.active and not sim.fc.port:
		var control={"pid":["gain/",gains],"motors":["motor/",motors],"battery":["power/",power],"osd":["layout/",layout],"modes":["mode/",modes]}.get(tab)
		if control and id.begins_with(control[0]):
			control[1].press(id.trim_prefix(control[0]))
			dirty=control[1].dirty
			return
	if tab=="rates" and family in [0,3] and id.length()==8 and id.begins_with("rate_") and id[5] in ["0","1","2"] and id[6] in ["0","1","2"] and id[7] in ["+","-"]:
		var i=id[5].to_int()
		var j=id[6].to_int()
		var limits=[200,200,100] if family==3 else [255,100,100]
		if not sim.fc.active:limits=[199,199,100]
		var lower=0 if j==2 or (j==1 and sim.fc.active) else 1
		edit[i][j]=clampi(edit[i][j]+(-1 if id.ends_with("-") else 1),lower,limits[j])
		dirty=true
		return
	match id:
		"save":save()
		"undo":
			last_error=""
			snapshot()
			sim.note=""
		"plug":start_link()
		"launch":sim.deck.glass.open_window(sim)
		"discard":
			if tab!="import":return
			discard()
			last_error=""
			sim.deck.targets.clear()
			sim.note=""
		"sample":preview(SAMPLE,"Kiln example   /   6S Actual")
		"file":
			if can_leave():choose()
		"prev","next":
			report_index=clampi(report_index+(-1 if id=="prev" else 1),0,maxi(0,ceili(float(report.size())/PER_PAGE)-1))
		"importcopy":apply_copy()
		"volts":
			if tab=="osd" and layout.press("volts"):dirty=layout.dirty
		"pos":move_voltage(sim.deck.pointer,true)
		"clean":
			if sim.page!="fc" or sim.fc.port or (app and not app.url.is_empty()):return
			_copy_controller(true)
