extends RefCounted

const Parts=preload("res://catalog/Catalog.gd")

func run(suite):
	var sim=suite.sim
	var deck=suite.deck
	var shop=sim.workshop
	sim.aircraft.name="W".repeat(23)
	sim.slot=0
	var slots=Parts.slots()
	var variants=0
	for dimensions in suite.SIZES:
		deck.size=dimensions
		var before=suite.checks
		var model_gap=INF
		var arrow_gap=INF
		for i in slots.size():
			var slot=slots[i]
			await suite.draw_page("bench")
			deck.activate(deck.rect_for("slot"+str(i)).get_center())
			suite.expect(sim.slot==i,"Pointer selects "+slot)
			var original=sim.aircraft.duplicate(true)
			suite.key(KEY_P)
			suite.expect(sim.page=="parts","Open parts "+slot)
			for n in Parts.options(slot).size():
				await suite.draw_page("parts")
				var item=sim.part_review.options[sim.part_review.index]
				suite.expect(item.details in deck.text and deck.has_action("pr/item/"+item.id),"Preview "+item.id)
				suite.expect(deck.has_action("pr/apply")==sim.part_review.allowed(),"Apply gate "+item.id)
				suite.expect(sim.aircraft==original and sim.saves.active()==original,"Preview preserves active "+item.id)
				suite.key(KEY_DOWN)
			suite.key(KEY_ESCAPE)
			suite.expect(sim.page=="bench" and sim.aircraft==original,"Cancel preview "+slot)
			var visited=[]
			for j in Parts.options(slot).size():
				await suite.draw_page("bench")
				var id=sim.aircraft.parts[slot]
				var item=Parts.part(slot,id)
				suite.expect(id not in visited,"Reach each item once in "+slot)
				visited.append(id)
				suite.expect(item.details in deck.text,"Details follow selection "+id)
				suite.expect(deck.has_action("launch")==sim.spec.compatible,"Launch availability "+id)
				if slot=="radio":
					var row=deck.rect_for("slot"+str(i))
					var title=deck.label_in("Radio model",row)
					var value=deck.label_in(item.label,row)
					suite.expect(title.has_area() and value.has_area(),"Radio model row "+id)
					suite.expect(deck.has_phrase("RADIO MODEL    /    "),"Radio model detail "+id)
					model_gap=minf(model_gap,value.position.x-title.end.x)
					arrow_gap=minf(arrow_gap,deck.rect_for("part+").position.x-value.end.x)
				suite.key(KEY_RIGHT)
				if sim.page=="parts":suite.key(KEY_ENTER)
				var next=sim.aircraft.parts[slot]
				suite.key(KEY_LEFT)
				if sim.page=="parts":suite.key(KEY_ENTER)
				suite.expect(sim.aircraft.parts[slot]==id,"Reverse part "+id)
				if not deck.has_action("part+"):await suite.draw_page("bench")
				deck.activate(deck.rect_for("part+").get_center())
				if sim.page=="parts":
					await suite.draw_page("parts")
					deck.activate(deck.rect_for("pr/apply").get_center())
				suite.expect(sim.aircraft.parts[slot]==next,"Pointer and key agree for "+id)
				variants+=1
			suite.key(KEY_DOWN)
			suite.expect(sim.slot==(i+1)%slots.size(),"Next row after "+slot)
			suite.key(KEY_UP)
			suite.expect(sim.slot==i,"Previous row before "+slot)
		sim.notify("Saved a separate copy.")
		await suite.draw_page("bench")
		suite.expect(deck.notice.has_area(),"Notice visible")
		for target in deck.targets:
			suite.expect(not deck.notice.intersects(target[0]),"Clear of "+target[1])
		suite.expect(deck.rect_for("part-").position.y-deck.rect_for("slot15").end.y<70,"Selector near list")
		suite.expect(deck.studio_rect.end.y<deck.size.y-237,"Preview clear of details")
		var name=deck.bounds[deck.text.find(sim.aircraft.name)]
		suite.expect(name.position.x>deck.rect_for("bike-").end.x+5 and name.end.x<deck.rect_for("bike+").position.x-5,"Long name fits")
		sim.note=""
		suite.key(KEY_F2)
		await suite.draw_page("rename")
		suite.expect(shop.name_box.visible and shop.name_box.size.x>0,"Rename field")
		suite.key(KEY_TAB)
		suite.expect(shop.name_box.has_focus() and sim.page=="rename","Tab stays in name field")
		shop.name_box.text="   "
		shop.submit()
		suite.expect(sim.page=="rename","Empty name stays open")
		sim.note=""
		suite.key(KEY_ESCAPE)
		suite.expect(sim.page=="bench" and not shop.name_box.visible,"Cancel returns to bench")
		suite.key(KEY_C)
		suite.expect(sim.page=="compare","Compare shortcut")
		for full in [false,true]:
			if full:suite.key(KEY_TAB)
			await suite.draw_page("compare")
			suite.expect(shop.show_parts==full,"Toggle comparison view")
			suite.expect(shop.other.name=="Factory K5","Factory comparison")
		suite.key(KEY_ESCAPE)
		suite.expect(sim.page=="bench","Leave comparison")
		suite.expect(is_finite(model_gap) and model_gap>=1 and arrow_gap>=1,"Radio model text clears value and next control")
		print("Workshop ",dimensions," assertions ",suite.checks-before," radio gaps ",model_gap," / ",arrow_gap)
	print("Catalog variants inspected across sizes ",variants)
	await keyboard(suite)
	lenses(suite)
	await limits(suite)

func keyboard(suite):
	var sim=suite.sim
	var deck=suite.deck
	var shop=sim.workshop
	sim.aircraft.name="First aircraft"
	var source=sim.saves.directory().path_join("controller.eeprom")
	var payload=FileAccess.get_file_as_bytes(source)
	suite.expect(sim.fc.active and payload.size()==32768,"Synthetic controller open")
	suite.expect(sim.saves.store(),"Original aircraft saved")
	# Opening a provisional copy can fail. Confirm the UI returns to the
	# selected source and the original remains the only persisted aircraft.
	var original_id=sim.aircraft.id
	sim.core.fail_next_open=true
	suite.key(KEY_D,false,true)
	var after_failure=sim.Profiles.new()
	suite.expect(sim.fc.active and sim.aircraft.id==original_id and not sim.saves.copying(),"Failed open rolls back")
	suite.expect(after_failure.restore() and after_failure.airframes.size()==1 and after_failure.active().id==original_id,"Failed open never published")
	suite.expect(FileAccess.get_file_as_bytes(source)==payload,"Source image retained after failure")
	# Block only the temporary fixture's final save, after a valid image opens.
	# The same input action should reopen the original and report the failure.
	var path=sim.saves.file_path
	var before=FileAccess.get_file_as_bytes(path)
	sim.saves.file_path="user://missing-parent/hangar-v1.json"
	shop.copy_after=0
	suite.key(KEY_D,false,true)
	sim.saves.file_path=path
	suite.expect(not sim.copy_error.is_empty() and sim.note==sim.copy_error,"Commit failure is visible")
	suite.expect(not sim.saves.copying() and sim.saves.airframes.size()==1 and sim.aircraft.id==original_id,"Failed commit rolls back")
	suite.expect(sim.fc.active and sim.pilot.active==original_id and FileAccess.get_file_as_bytes(source)==payload,"Commit rollback restores original controller")
	suite.expect(FileAccess.get_file_as_bytes(path)==before,"Original hangar retained after failed commit")
	shop.copy_after=0
	suite.key(KEY_D,false,true,true)
	suite.expect(sim.saves.airframes.size()==1,"Ignore key repeats")
	suite.key(KEY_D,false,true)
	suite.key(KEY_D,false,true)
	suite.expect(sim.saves.airframes.size()==2 and sim.saves.index==1,"Duplicate once")
	var copied=sim.saves.directory().path_join("controller.eeprom")
	suite.expect(sim.fc.active and not sim.saves.copying() and copied!=source,"Copy committed and active")
	suite.expect(FileAccess.get_file_as_bytes(copied)==payload and sim.core.created==1,"Copied existing image")
	var first=sim.saves.airframes[0].duplicate(true)
	var copy_id=sim.aircraft.id
	suite.key(KEY_F2)
	shop.name_box.text="  New name  "
	suite.key(KEY_D,false,true)
	suite.key(KEY_A)
	suite.key(KEY_C)
	suite.expect(sim.page=="rename" and sim.saves.airframes.size()==2 and sim.aircraft.accent==first.accent,"No bench commands in text entry")
	suite.key(KEY_TAB,true)
	suite.expect(shop.name_box.has_focus(),"Shift Tab keeps focus")
	var enter=suite.key(KEY_ENTER)
	suite.expect(sim.page=="rename" and not sim.launched,"Rename ignores launch")
	# Production Main handles shortcuts before Godot dispatches to the LineEdit.
	suite.root.push_input(enter,true)
	await suite.process_frame
	suite.expect(sim.page=="bench" and sim.aircraft.name=="New name" and not sim.launched,"Enter submits only")
	suite.key(KEY_F2)
	shop.name_box.text="Ignore"
	suite.key(KEY_ESCAPE)
	suite.expect(sim.aircraft.name=="New name" and sim.page=="bench","Escape cancels")
	shop.name_box.show()
	shop.name_box.grab_focus()
	suite.key(KEY_ENTER)
	suite.expect(not sim.launched,"Focused editor cannot launch even across a page transition")
	shop.exit_name()
	suite.key(KEY_PAGEUP)
	suite.expect(sim.aircraft.id==first.id,"Earlier build")
	suite.key(KEY_PAGEDOWN)
	suite.expect(sim.aircraft.id==copy_id,"Later build")
	suite.key(KEY_A)
	suite.expect(sim.aircraft.accent!=first.accent,"Accent")
	suite.key(KEY_C)
	suite.key(KEY_RIGHT)
	suite.expect(shop.other.name=="Factory K5","Cycle factory reference")
	suite.key(KEY_LEFT)
	suite.expect(shop.other.id==first.id,"Cycle back")
	suite.key(KEY_ESCAPE)
	await suite.draw_page("bench")
	var parts=sim.aircraft.parts.duplicate()
	var slot=sim.slot
	suite.key(KEY_LEFT,true)
	suite.key(KEY_UP,true)
	suite.expect(sim.studio.yaw<0 and sim.studio.pitch<0 and sim.aircraft.parts==parts and sim.slot==slot,"Orbit keys leave parts alone")
	var yaw=sim.studio.yaw
	drag(sim,deck.rect_for("accent").get_center())
	suite.expect(sim.studio.yaw==yaw,"Controls cannot orbit")
	drag(sim,deck.studio_rect.get_center())
	suite.expect(sim.studio.yaw>yaw and not shop.orbiting,"Drag model and release")
	sim.tuning.dialog={"visible":true}
	suite.key(KEY_ENTER)
	sim.tuning.dialog=null
	sim.page="fc"
	sim.tuning.tab="import"
	suite.key(KEY_KP_ENTER)
	sim.page="bench"
	sim.spec.compatible=false
	suite.key(KEY_ENTER)
	suite.expect(not sim.launched,"No launch from dialog, import or incompatible build")
	sim.spec.compatible=true
	suite.key(KEY_KP_ENTER)
	suite.expect(sim.launched,"Fly from bench")
	suite.key(KEY_ESCAPE)
	suite.expect(sim.page=="home" and sim.saves.airframes[0]==first,"Return home with original unchanged")
	var restored=sim.Profiles.new()
	suite.expect(restored.restore() and restored.active().name=="New name","Name persists")
	suite.expect(restored.airframes.size()==2 and restored.airframes[0].name==first.name,"Original name persists")

func drag(sim,where):
	var press=InputEventMouseButton.new()
	press.button_index=MOUSE_BUTTON_LEFT
	press.position=where
	press.pressed=true
	sim._input(press)
	var move=InputEventMouseMotion.new()
	move.relative=Vector2(50,0)
	move.position=where+move.relative
	move.button_mask=MOUSE_BUTTON_MASK_LEFT
	sim._input(move)
	press.pressed=false
	sim._input(press)

func lenses(suite):
	var sim=suite.sim
	sim.page="bench"
	sim.select_part("camera","hd_mini")
	sim.aircraft.tilt=32
	sim.aircraft.fov=116
	for link in ["goggles","vtx","camera"]:
		sim.select_part(link,{"goggles":"sd_visor","vtx":"sd_link","camera":"sd_cam"}[link])
		suite.expect(not sim.spec.hd and sim.aircraft.last_hd=="hd_mini","Store compact on "+link)
		var saved=sim.Profiles.new()
		suite.expect(saved.restore() and saved.active().last_hd=="hd_mini","Saved HD lens")
		if link=="goggles":sim.select_part("goggles","hd_visor")
		elif link=="vtx":sim.select_part("vtx","hd_link")
		else:sim.action("format")
		suite.expect(sim.spec.hd and sim.aircraft.parts.camera=="hd_mini" and sim.aircraft.tilt==32 and sim.aircraft.fov==116,"Restore compact optics after "+link)
	sim.select_part("goggles","sd_visor")
	sim.select_part("camera","hd_cam")
	suite.expect(sim.aircraft.parts.camera=="hd_cam","Explicit camera selection wins")

func limits(suite):
	var sim=suite.sim
	var deck=suite.deck
	sim.note=""
	sim.workshop.copy_after=0
	sim.saves.allow_write=false
	await suite.draw_page("bench")
	suite.key(KEY_D,false,true)
	suite.expect(not deck.has_action("copy") and deck.has_phrase("READ ONLY") and sim.saves.airframes.size()==2,"Read-only duplicate disabled")
	sim.saves.allow_write=true
	for i in range(2,32):
		var item=sim.saves._stock()
		item.id="fixture_"+str(i)
		sim.saves.airframes.append(item)
	await suite.draw_page("bench")
	suite.key(KEY_D,false,true)
	suite.expect(not deck.has_action("copy") and sim.saves.airframes.size()==32,"Full hangar blocks duplicate")
	suite.key(KEY_C)
	var visited=[]
	for i in 32:
		var reference=sim.workshop.compare_index
		suite.expect(reference!=sim.saves.index and reference not in visited,"Distinct comparison reference")
		visited.append(reference)
		suite.key(KEY_RIGHT)
	suite.expect(sim.workshop.compare_index==visited[0] and -1 in visited,"Reference cycle includes factory")
	suite.key(KEY_ESCAPE)
	suite.key(KEY_ESCAPE)
	suite.expect(sim.page=="home","Back out of full hangar")
