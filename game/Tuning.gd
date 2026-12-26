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
var sim
var tab="rates"
var family=3
var edit=[]
var dirty=false
var warn=350
var volts=2081
var draft_xy=Vector2i.ZERO
var preview_rect=Rect2()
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
	if fc.active:
		warn=fc.warn
		volts=fc.vbat_pos
		draft_xy=Vector2i((volts&31)|((volts>>5)&32),(volts>>5)&31)
	else:
		warn=0
		volts=0
		draft_xy=Vector2i.ZERO
	dirty=false
	since_draw=1.

func _clear_controller_view():
	discard()
	sim.deck.targets.clear()
	preview_rect=Rect2()
	texture=null
	pack_voltage=0.
	last_error=""

func enter():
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
	if next!=tab:
		if not can_leave():return false
		sim.deck.targets.clear()
		preview_rect=Rect2()
		stop_link()
		discard()
		snapshot()
		last_error=""
		tab=next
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
	if sim.page!="fc" or not sim.fc.active:return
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
	elif sim.saves.allow_write:sim.notify("Could not save rates. Retry Save or choose Revert.")
	else:sim.notify("Hangar is read only. Revert to leave.")

func save():
	if not dirty or sim.fc.port:return
	last_error=""
	if not sim.saves.allow_write:
		_save_error()
		return
	if sim.fc.active:
		var script=tune_script() if tab=="rates" else "set osd_vbat_pos = %d\nset vbat_warning_cell_voltage = %d"%[volts,warn]
		if script!="":
			var result=sim.core.controller("apply",script,0)
			if not result.ok:
				sim.notify(result.status)
				return
			sim.fc=result
		# The controller has already committed its own image. Keep the
		# notification accurate if writing the hangar metadata fails.
		if not sim.saves.store():
			snapshot()
			_save_error(true)
			return
	else:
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
	return Vector2i(53,20) if sim.spec.hd else Vector2i(30,16)

func move_voltage(pos):
	if tab!="osd" or not sim.fc.active or not preview_rect.has_point(pos):return
	var relative=(pos-preview_rect.position)/preview_rect.size
	var dims=canvas()
	draft_xy=Vector2i(relative*Vector2(dims)).clampi(0,100)
	draft_xy.x=mini(draft_xy.x,dims.x-7)
	draft_xy.y=mini(draft_xy.y,dims.y-1)
	volts=(volts&0xf800)|2048|(draft_xy.x&31)|((draft_xy.x&32)<<5)|(draft_xy.y<<5)
	dirty=true

func press(id):
	if id in ["rates","osd","import","app"]:
		change_tab(id)
		return
	if id.begins_with("rate_"):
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
			volts^=2048
			dirty=true
		"pos":move_voltage(sim.deck.pointer)
		"warn-","warn+":
			warn=clampi(warn+(-1 if id.ends_with("-") else 1),maxi(100,sim.fc.critical),500)
			dirty=true
		"clean":
			if sim.page!="fc" or sim.fc.port or (app and not app.url.is_empty()):return
			_copy_controller(true)
