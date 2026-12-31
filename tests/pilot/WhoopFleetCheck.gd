extends RefCounted
## Exercise ordinary game routing with the pilot suite's synthetic core and map fixtures.
const Menus = preload("res://MenuCheck.gd")
const INPUT := Vector4(0.1, -0.2, 0.3, 0.4)

class Core extends Menus.ResumeCore:
	var profiles := preload("res://FixtureCore.gd").new()
	var maps := {}
	var failed_location := -1
	var configured := {}
	var applied := []
	var last_input := Vector4.ZERO

	func controller(action, path, value):
		if action == "apply":
			applied.append(path)
			return fc
		fc = profiles.controller(action, path, value)
		return fc

	func configure(spec):
		configured = spec.duplicate(true)

	func sample(dt, radio, values, edge):
		var result = super.sample(dt, radio, values, edge)
		result.sticks = INPUT
		return result

	func tick(dt, values, armed, idle):
		last_input = values
		super.tick(dt, values, armed, idle)

class Host extends Menus.ResumeHost:
	func apply_display():
		pass

func run(suite):
	var original = suite.sim
	var g := Host.new()
	var deck = suite.deck
	var initial_checks = suite.checks
	g.core = Core.new()
	g.core.maps = original.core.maps
	g.saves = g.Profiles.new("user://whoop-fleet.json")
	suite.expect(not FileAccess.file_exists(g.saves.file_path) and g.saves.active().id == "k5", "fresh K5 profile")
	g.pilot = g.saves.global_settings
	suite.expect(g.pilot.input == "keys", "default synthetic keyboard")
	g.glyphs = {"visible":false, "texture":null}
	g.player = {"playing":false}
	g.studio = original.studio
	g.shade = original.shade
	g.camera = original.camera
	g.site = g.World.new()
	g.add_child(g.site)
	g.site.build(g.core, true, 0)
	g.feed = preload("res://video/LiveFeed.gd").new()
	g.deck = deck
	deck.sim = g
	suite.sim = g
	g.map.attach(g)
	g.workshop.attach(g)
	g.map.landscape = original.map.landscape
	g.page = "home"
	g.rebuild()
	var baseline = g.aircraft.duplicate(true)
	suite.key(KEY_Y)
	suite.expect(g.page == "home" and not deck.has_action("whoop"), "no separate room")
	for cid in ["whoop65", "whoop75"]:
		var span := 0.065 if cid == "whoop65" else 0.075
		suite.key(KEY_B)
		suite.key(KEY_B)
		suite.expect(g.page == "aircraft", "normal preset list")
		await suite.draw_page("aircraft")
		var target = deck.rect_for("fleet/" + cid)
		suite.expect(deck.label_in(g.Fleet.short_label(cid), target).has_area(), "visible preset " + cid)
		suite.key(KEY_5 if cid == "whoop65" else KEY_6)
		suite.expect(g.page == "bench" and g.Fleet.detect_class(g.spec) == cid, "Workbench " + cid)
		suite.expect(g.fc.active and g.aircraft.controller == "firmware" and g.aircraft.firmware_seen, "virtual profile " + cid)
		suite.expect(g.core.configured.selection.frame == cid and g.spec.compatible, "normal configure " + cid)
		suite.key(KEY_ESCAPE)
		suite.key(KEY_M)
		suite.expect(g.page == "map", "ordinary map page")
		suite.expect(g.World.KEYS[g.location] == "Northbank", "card starting map")
		suite.key(KEY_TAB, true)
		suite.expect(g.World.KEYS[g.location] == "Hearth", "ordinary Hearth selection")
		suite.expect(g.World.NAMES[g.location] == "Hearth House" and g.site.meta.pads.size() == 4, "card map and pads")
		suite.expect(g.pad_index == (0 if cid == "whoop65" else 3), "remember last Hearth pad across builds")
		for index in 4:
			if index > 0 or cid == "whoop75":
				suite.key(KEY_DOWN)
			var pad = g.site.meta.pads[index]
			suite.expect(g.pilot.pad == pad[0], "selected " + pad[0])
			suite.key(KEY_ENTER)
			suite.expect(g.page == "flight" and g.fc.active and g.practice.live != null, "Free Flight " + cid)
			suite.expect(is_equal_approx(g.core.configured.wheelbase_m, span) and g.core.configured.world_scale < 1.0, "world span " + cid)
			suite.expect(g.practice.live.pad_id == pad[0] and g.practice.live.location == g.location, "recording " + pad[0])
			var spawn = g.site.point(pad, 2) + Vector3.UP * maxf(0, g.spec.cg.y)
			suite.expect(g.state.p.is_equal_approx(spawn), "authored spawn " + pad[0])
			suite.key(KEY_F)
			g.flight(0.016)
			suite.expect(g.core.last_input == INPUT and g.state.tick == 16, "same sample and tick path " + cid)
			suite.key(KEY_ESCAPE)
			g.action("home")
			suite.key(KEY_M)
		suite.key(KEY_TAB)
		suite.key(KEY_ESCAPE)
		var saved = g.Profiles.new(g.saves.file_path)
		suite.expect(saved.restore() and saved.active().class_id == cid and saved.active().parts == g.aircraft.parts, "restore " + cid)
		var restored = preload("res://aircraft/Match.gd").spec(saved.active())
		suite.expect(is_equal_approx(restored.motor_positions[0].distance_to(restored.motor_positions[3]), span), "saved span " + cid)
		suite.expect(saved.global_settings.input == "keys" and g.saves.airframes[0] == baseline, "unchanged input and original")
	suite.key(KEY_B)
	suite.key(KEY_B)
	await suite.draw_page("aircraft")
	deck.activate(deck.rect_for("fleet/whoop65").get_center())
	suite.expect(g.aircraft.class_id == "whoop65" and g.saves.airframes.size() == 3, "reuse saved 65")
	suite.expect(g.core.applied == [g.Fleet.cli_script("micro3"), g.Fleet.cli_script("micro3")], "seed once per new profile")
	deck.sim = original
	suite.sim = original
	g.feed.free()
	g.free()
	print("Whoop Free Flight checks ", suite.checks - initial_checks)
