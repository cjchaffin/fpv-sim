# Run only through ControllerAccess.py. Its private copy routes App I/O here.
extends "res://Integration.gd"

# No sockets or OS browser calls. Native rate/OSD edits still go through the
# real virtual controller. "clients" below models its connection status only.
class Offline:
	extends RefCounted
	var native
	var busy=false
	var fail_app=false
	var edge=true
	var fail_edge=false
	var fail_browser=false
	var port=0
	var clients=0
	var url=""
	var error=""
	var starts=0
	var opened=[]
	var shell=[]
	const ADDRESS="http://127.0.0.1:53761/?connect=ws%3A%2F%2F127.0.0.1%3A5761"

	func controller(_action,_data,on):
		if on:starts+=1
		port=5761 if on and not busy else 0
		clients=0
		var state=firmware_state()
		state.ok=not (on and busy)
		state.status="" if state.ok else "Could not bind the virtual UART to loopback."
		return state

	func firmware_state():
		var state=native.firmware_state()
		state.port=port
		state.clients=clients
		return state

	func start(_archive):
		error="Local App port 53761 is busy." if fail_app else ""
		url="" if fail_app else ADDRESS
		return not fail_app

	func stop():
		url=""

	func poll():
		pass

	func create_process(_path,args):
		opened.append(args.duplicate())
		return -1 if fail_edge else 1

	func shell_open(address):
		shell.append(address)
		return ERR_UNAVAILABLE if fail_browser else OK

var app=Offline.new()
const SOURCE="user://sample.cfg"

func drop():
	g.get_window().files_dropped.emit(PackedStringArray([ProjectSettings.globalize_path(SOURCE)]))

func closed():
	return app.port==0 and app.url.is_empty() and g.fc.port==0 and g.core.firmware_state().port==0

func blocked(tab):
	var t=g.tuning
	var edit=t.edit.duplicate(true)
	var warn=t.warn
	var dirty=t.dirty
	var copy=t.text_copy
	var preview=t.allowed
	for target in ["t/app","t/launch","controller","bench","radio","home","back"]:
		await click_button(target)
		expect(g.page=="fc" and t.tab==tab and g.fc.active and closed() and app.starts==0,"retain "+tab+" on "+target)
	tap(KEY_ESCAPE)
	tap(KEY_1)
	drop()
	expect(g.page=="fc" and t.tab==tab and t.edit==edit and t.warn==warn,"protect "+tab+" across Esc and drop")
	expect(t.dirty==dirty and t.allowed==preview and t.text_copy==copy,"retain exact draft "+tab)
	expect(app.opened.is_empty() and app.shell.is_empty(),"no browser during "+tab)

func drafts():
	await click_button("fc")
	await click_button("t/rate_01+")
	expect(g.tuning.dirty and g.tuning.edit[0][1]==71 and g.fc.srate.x==70,"rate draft")
	await blocked("rates")
	await click_button("t/undo")
	expect(not g.tuning.dirty and g.tuning.edit[0][1]==70 and g.note=="","revert rate and dismiss old warning")
	await click_button("t/battery")
	await click_button("t/power/warn+")
	expect(g.tuning.dirty and g.tuning.warn==351 and g.fc.warn==350,"voltage draft")
	await blocked("battery")
	await click_button("t/save")
	expect(not g.tuning.dirty and g.fc.warn==351,"persist voltage")
	drop()
	expect(g.tuning.allowed and g.tuning.text_copy=="set roll_srate = 77","review dropped tune")
	await blocked("import")
	await click_button("t/discard")
	expect(not g.tuning.allowed and g.tuning.text_copy.is_empty() and g.tuning.report.is_empty(),"discard import")
	g.tuning.preview("set vbat_min_cell_voltage = 395","invalid pair")
	expect(not g.tuning.allowed and not g.tuning.last_error.is_empty(),"invalid preview")
	await click_button("t/rates")
	expect(g.tuning.tab=="rates","invalid preview permits leaving")
	drop()
	await click_button("t/importcopy")
	expect(g.saves.index==1 and g.aircraft.id!="k5" and g.fc.srate.x==77 and g.fc.warn==351,"apply into a duplicate")
	expect(not g.tuning.allowed and not g.tuning.report.is_empty(),"completed import receipt")
	print("OFFLINE_DRAFT rates, voltage, drop and copy ",passed)

func link():
	app.busy=true
	await click_button("t/launch")
	expect(g.tuning.tab=="app" and closed() and "5761" in g.tuning.last_error,"busy virtual controller")
	app.busy=false
	app.fail_app=true
	await click_button("t/launch")
	expect(closed() and "53761" in g.tuning.last_error and app.opened.is_empty() and app.shell.is_empty(),"busy companion closes controller")
	app.fail_app=false
	g.auto_mode=true
	var before=app.starts
	await click_button("t/launch",false)
	expect(app.starts==before and closed() and app.opened.is_empty() and app.shell.is_empty(),"automated launch ignores an untagged click")
	await click_button("t/launch")
	expect(g.fc.port==5761 and app.url==Offline.ADDRESS and app.opened.is_empty() and app.shell.is_empty(),"automation suppresses browser")
	g.auto_mode=false
	var starts=app.starts
	await click_button("t/launch")
	expect(app.starts==starts and app.opened.size()==1 and app.opened[0].has("--new-window") and app.opened[0].back()==Offline.ADDRESS,"one window on existing link")
	app.clients=1
	g.tuning.poll(.01)
	g.deck.queue_redraw()
	await process_frame
	await process_frame
	var ids=[]
	for target in g.deck.targets:ids.append(target[1])
	expect("t/launch" not in ids and "t/plug" in ids,"connected client retains only the close action")
	g.action("t/launch")
	expect(app.opened.size()==1 and app.starts==starts,"ignore obsolete launch action during active session")
	g._notification(g.NOTIFICATION_APPLICATION_FOCUS_OUT)
	tap(KEY_ESCAPE)
	await click_button("t/plug")
	g._notification(g.NOTIFICATION_APPLICATION_FOCUS_IN)
	drop()
	g.action("controller")
	expect(g.page=="fc" and g.tuning.tab=="app" and g.fc.port==5761 and g.fc.clients==1,"focus, file drop and mode guard")
	# Simulate a committed tune in the virtual controller, without any MSP peer.
	var applied=g.core.controller("apply","profile 1\nrateprofile 2\nset rates_type = ACTUAL\nset roll_srate = 81",0)
	g.tuning.poll(.01)
	expect(applied.ok and g.fc.srate.x==81,"surface live native tune")
	expect(g.fc.pid_profile==1 and g.fc.rate_profile==2,"surface independent PID and rate selections")
	app.clients=0
	g.tuning.poll(.01)
	expect(g.fc.clients==0 and g.fc.port==5761,"client disconnect leaves explicit link available")
	await click_button("t/rates")
	expect(closed() and g.tuning.edit[0][1]==81 and not g.tuning.dirty,"tab exit reflects committed values")
	print("OFFLINE_LINK simulated endpoint and browser results ",passed)

func persistence():
	var selected=g.aircraft.id
	await click_button("bench")
	await click_button("bike-")
	expect(g.aircraft.id=="k5" and g.fc.srate.x==70 and g.fc.warn==351,"first controller unchanged")
	expect(g.fc.pid_profile==0 and g.fc.rate_profile==0,"original profile selectors unchanged")
	await click_button("bike+")
	expect(g.aircraft.id==selected and g.fc.srate.x==81 and g.fc.warn==351,"duplicate tune reopens")
	expect(g.fc.pid_profile==1 and g.fc.rate_profile==2,"duplicate profile selectors reopen")
	await click_button("fc")
	app.edge=false
	await click_button("t/launch")
	expect(app.shell==[Offline.ADDRESS] and app.port==5761,"missing Edge uses default browser")
	await click_button("t/plug")
	expect(closed(),"manual close after successful fallback")
	app.edge=true
	app.fail_edge=true
	app.fail_browser=true
	await click_button("t/launch")
	expect(app.opened.size()>1 and app.shell.size()==2 and "browser" in g.note.to_lower(),"both browser launches failed")
	expect(closed() and "closed" in g.note.to_lower(),"both failures close the simulated link")
	app.fail_browser=false
	await click_button("t/launch")
	expect(app.shell.size()==3 and app.port==5761 and app.url==Offline.ADDRESS,"failed Edge start falls back to default browser")
	expect("browser" not in g.note.to_lower(),"retry dismisses stale browser error")
	g._notification(g.NOTIFICATION_WM_CLOSE_REQUEST)
	expect(closed() and not g.core.firmware_state().active,"window exit closes both simulated endpoints")
	expect(g.get_meta("qa_exit_requested",false),"shutdown requested exit before restart")
	app.native=null
	await close()
	setup()
	app.native=g.core
	expect(not g.get_meta("qa_exit_requested",false),"restart creates a fresh host")
	expect(g.aircraft.id==selected and g.fc.srate.x==81 and g.fc.warn==351 and closed(),"restart preserves tune and leaves link closed")
	expect(g.fc.pid_profile==1 and g.fc.rate_profile==2,"restart restores profile selectors")
	print("OFFLINE_RESTORE two profiles, simulated link shutdown and reload ",passed)

func receiver_loss():
	var preset=await calibrate()
	var launches=g.pilot.launches
	await click_button("fc")
	await click_button("t/launch")
	app.clients=1
	g.tuning.poll(.01)
	unplug_after(0)
	tap(KEY_F)
	tap(KEY_ENTER)
	expect(g.page=="fc" and g.fc.clients==1 and not g.arm_edge and not g.state.armed,"flight keys stay inactive on controller page")
	tap(KEY_ESCAPE)
	expect(g.page=="home" and closed(),"leaving controller closes both simulated endpoints")
	tap(KEY_ENTER)
	expect(g.page=="radio" and not g.radio_active and g.pilot.launches==launches,"receiver loss during App blocks next flight")
	sample("0 0 1 0 1 0 0")
	g.action("scan")
	g.action("back")
	tap(KEY_ENTER)
	frames(48)
	expect(g.page=="flight" and g.rx.preset==preset and not g.sampled.ready and not g.state.armed,"held switch blocked after reconnect")
	sample("0 0 1 0 -1 0 0")
	frames(30)
	sample("0 0 1 0 1 0 0")
	frames(14)
	expect(g.state.armed and g.fc.rate_profile==2,"fresh switch transition arms saved rate profile")
	tap(KEY_F)
	frames(12)
	expect(not g.state.armed and closed(),"F disarms with both endpoints closed")
	tap(KEY_ESCAPE)
	g.action("back")
	print("OFFLINE_RECEIVER disconnect, launch and emergency disarm ",passed)

func exercise():
	if not isolated() or OS.get_environment("KILN_OFFLINE_CONTROLLER")!="1":
		quit(2)
		return
	Engine.set_meta("qa_companion",app)
	setup()
	app.native=g.core
	if not g.fc.active or g.tuning.app!=app:
		quit(3)
		return
	var file=FileAccess.open(SOURCE,FileAccess.WRITE)
	file.store_string("set roll_srate = 77")
	file.close()
	await drafts()
	await link()
	await persistence()
	await receiver_loss()
	app.native=null
	await close()
	Engine.remove_meta("qa_companion")
	print("CONTROLLER_ACCESS ",("PASS " if failed.is_empty() else "FAIL "),passed," checks")
	quit(0 if failed.is_empty() else 1)
