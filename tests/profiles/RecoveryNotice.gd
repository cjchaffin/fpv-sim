# Run only via tests/profiles/notice.py. The host stays out of the tree.
# Reuse the pilot fixture's inert controller and real menu draw recorder.
extends "res://PilotReview.gd"

class FaultHangar extends "res://Profiles.gd":
	var lose_rollback=false
	func store():
		# A deterministic stand-in for two failed renames on one save.
		# Keep the production state transition and its recovery instructions.
		if lose_rollback and allow_write:
			_hold_for_recovery()
			return false
		return super.store()

func aircraft(id,firmware=false):
	sim.core=preload("res://MenuCheck.gd").ImportCore.new()
	sim.core.settings={"props_out":false,"pid_profile":0,"rate_profile":0,"clients":0,
		"limit":Vector3i(1998,1998,1998),"critical":330,"warn":350,"vbat_pos":2081,
		"type":3,"rc_rate":Vector3i(14,14,12),"srate":Vector3i(70,70,56),"expo":Vector3i(25,25,20)}
	sim.saves=FaultHangar.new()
	sim.saves.file_path="user://"+id+".json"
	sim.saves.active().id=id
	sim.saves.active().controller="firmware" if firmware else "acro"
	sim.pilot=sim.saves.global_settings
	sim.pilot.active=id
	sim.rebuild()
	sim.page="fc"
	sim.note=""
	sim.tuning.enter()
	expect(sim.saves.store() and sim.fc.active==firmware,"start isolated "+id)

func check_warning(label):
	var text=sim.saves.warning
	expect(not sim.saves.allow_write and "rollback" in text,label+" read-only recovery state")
	expect("Retry" not in sim.note,label+" no retry when disabled")
	await draw_page("fc")
	expect(text in deck.text,label+" show recovery instructions")
	sim.note="" # Let the temporary notification expire.
	await draw_page("fc")
	expect(text in deck.text,label+" keep recovery instructions on screen")

func retry():
	aircraft("retry")
	var path=ProjectSettings.globalize_path(sim.saves.file_path+".new")
	expect(DirAccess.make_dir_absolute(path)==OK,"block ordinary local save")
	sim.action("t/rate_01+")
	sim.action("t/save")
	expect(sim.saves.allow_write and "Retry" in sim.note,"ordinary failure offers retry")
	expect(sim.tuning.dirty and sim.tuning.edit[0][1]==71 and sim.aircraft.rates[0]==70,"retry keeps draft separate")
	expect(DirAccess.rename_absolute(path,path+".detached")==OK,"release synthetic block")
	sim.action("t/save")
	var check=sim.Profiles.new(sim.saves.file_path)
	expect(check.restore() and check.active().rates[0]==71,"retry writes edited rates")
	expect(not sim.tuning.dirty and sim.tuning.last_error.is_empty() and sim.spec.max_dps.x==710,"retry clears stale error")

func rates():
	aircraft("local")
	sim.saves.lose_rollback=true
	sim.action("t/rate_01+")
	sim.action("t/save")
	expect(sim.tuning.dirty and sim.tuning.edit[0][1]==71 and sim.aircraft.rates[0]==70,"recovery retains local draft")
	await check_warning("Acro")
	sim.action("t/save")
	expect("Revert" in sim.note,"read-only attempt explains how to leave")
	await check_warning("repeated Save")
	sim.action("t/undo")
	expect(not sim.tuning.dirty and sim.tuning.edit[0][1]==70,"revert still works")

	aircraft("committed",true)
	sim.saves.lose_rollback=true
	for i in 6:sim.action("t/rate_01+")
	sim.action("t/save")
	expect("Controller saved" in sim.note and not sim.tuning.dirty and sim.fc.srate.x==76,"distinguish committed controller")
	await check_warning("Betaflight")

func copies():
	aircraft("benchcopy")
	sim.page="bench"
	sim.saves.lose_rollback=true
	sim.action("copy")
	expect(sim.aircraft.id=="benchcopy" and sim.saves.airframes.size()==1,"restore original after failed duplicate")
	expect(not sim.saves.allow_write and sim.note==sim.saves.warning,"Workbench shows recovery notice")

	aircraft("importcopy",true)
	sim.action("t/import")
	sim.tuning.preview("set roll_srate = 76","fixture.txt")
	expect(sim.tuning.allowed,"preview staged")
	sim.saves.lose_rollback=true
	sim.action("t/importcopy")
	expect(sim.aircraft.id=="importcopy" and sim.saves.airframes.size()==1 and not sim.tuning.allowed,"import rollback restores original")
	await check_warning("import")

func test():
	var folder=OS.get_environment("KILN_NOTICE_ROOT").simplify_path()
	var profile=OS.get_user_data_dir().simplify_path()
	if DisplayServer.get_name()!="headless" or folder.is_empty() or not profile.begins_with(folder+"/") or DirAccess.dir_exists_absolute("user://aircraft"):
		printerr("Run notice.py with a new, isolated profile.")
		quit(2)
		return
	sim.deck=deck
	sim.studio=Stand.new()
	sim.shade=ColorRect.new()
	sim.shade.material=ShaderMaterial.new()
	sim.shade.material.shader=preload("res://Interface.gdshader")
	sim.workshop.sim=sim
	sim.tuning.sim=sim
	deck.sim=sim
	deck.size=Vector2(1600,900)
	root.add_child(deck)
	retry()
	await rates()
	await copies()
	sim.studio.free()
	sim.shade.free()
	sim.free()
	deck.free()
	print("RECOVERY_NOTICE ",("PASS " if failed==0 else "FAIL "),checks," checks, ",failed," failed")
	quit(0 if failed==0 else 1)
