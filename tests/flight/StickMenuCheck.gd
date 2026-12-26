extends SceneTree
## Run headless from an isolated project. See docs/Stick-Menu.md.

const Menu := preload("res://aircraft/StickMenu.gd")
const OPEN := Vector4(0, 1, -1, .5)
const CENTER := Vector4.ZERO
const UP := Vector4(0, 1, 0, 0)
const DOWN := Vector4(0, -1, 0, 0)
const LEFT := Vector4(-1, 0, 0, 0)
const RIGHT := Vector4(1, 0, 0, 0)
const BACK := Vector4(0, 0, -1, 0)
const SELECT := Vector4(0, 0, 1, 0)
const STOCK := {
	"active":true, "port":0, "clients":0, "type":3, "pid_profile":0, "rate_profile":0,
	"rc_rate":Vector3i(14,14,12), "srate":Vector3i(70,70,56), "expo":Vector3i(25,25,20),
	"p":Vector3i(45,47,45), "i":Vector3i(80,84,80), "d":Vector3i(30,34,0),
	"f":Vector3i(120,125,120), "warn":350, "critical":330,
}
var checks := 0
var failures := 0


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		if failures < 15: printerr("STICK MENU FAIL ", what)


func hold(m: Menu, fc: Dictionary, sticks: Vector4, frames: int, radio := true) -> void:
	for i in frames:
		if not m.step(.02, sticks, fc, true, false, radio):
			check(false, "captured frame leaked "+str(sticks))
			break


func opened(fc: Dictionary, radio := true) -> Menu:
	var m := Menu.new()
	hold(m, fc, OPEN if radio else Vector4(0, .39, -.51, .39), 45, radio)
	check(m.active and not m.releasing and m._wait and m._page == "home", "entry")
	hold(m, fc, CENTER, 12, radio)
	check(not m._wait and m._row == 0, "center to navigate")
	return m


func press(m: Menu, fc: Dictionary, commands: Array, radio := true) -> void:
	for command in commands:
		var v: Vector4 = command if radio else command*Vector4(.39, .39, .51, 1)
		hold(m, fc, v, 3, radio)
		hold(m, fc, CENTER, 13, radio)


func confirm(m: Menu, fc: Dictionary, radio := true) -> void:
	var v := SELECT if radio else SELECT*.51
	hold(m, fc, v, 32, radio)
	check(m.pending.is_empty() and not m.releasing, "no early commit")
	hold(m, fc, v, 1, radio)


func release(m: Menu, fc: Dictionary) -> void:
	check(m.releasing and m.pending.is_empty(), "captured during exit")
	hold(m, fc, SELECT, 18)
	hold(m, fc, Vector4(0, 0, 0, .06), 18)
	hold(m, fc, Vector4(.06, 0, 0, 0), 18)
	hold(m, fc, CENTER, 9)
	check(m.active and m.step(.02, CENTER, fc, true, true, true), "arm edge resets exit timer")
	hold(m, fc, CENTER, 9)
	check(m.active and m.step(.02, CENTER, fc, false, false, true), "lost input resets exit timer")
	hold(m, fc, CENTER, 9)
	m.cancel()
	hold(m, fc, Vector4(.055, 0, 0, .05), 9)
	check(m.active, "a second interruption restarts the neutral hold")
	hold(m, fc, Vector4(.055, 0, 0, .05), 1)
	check(not m.active and not m.step(.02, CENTER, fc, true, false, true), "released to host")


func entry_tests() -> void:
	var m := Menu.new()
	for i in 70:
		check(not m.step(.02, OPEN, STOCK, true, true, true), "no armed entry")
		check(not m.step(.02, OPEN, STOCK, false, false, true), "no unavailable entry")
	for bad in [{"port":5761}, {"clients":1}, {"active":false}, {"pid_profile":4},
			{"type":-1}, {"rate_profile":-1}, {"critical":351}, {"warn":501}, {"i":[0,0]},
			{"d":Vector3i(50, -1, 0)}, {"rc_rate":[14, 201, 0]}, {"p":[true, 0, 0]}]:
		check(not m.step(.02, OPEN, STOCK.merged(bad, true), true, false, true), "invalid "+str(bad))
	for v in [Vector4(0, 1, -1, 0), Vector4(0, 1, -1, 1), Vector4(.5, 1, -1, .5),
			Vector4(0, -1, -1, .5), Vector4(0, 1, 1, .5), Vector4(0, NAN, -1, .5)]:
		check(not m.step(.02, v, STOCK, true, false, true), "incomplete entry")
	hold(m, STOCK, OPEN, 39)
	check(m._phase == Menu.Phase.ENTERING, "full entry hold required")
	hold(m, STOCK, CENTER, 1)
	release(m, STOCK)
	for dt in [1./30, 1./60, 1./120, 1./144, .047]:
		# The keyboard smooths X/Y/Z, but replaces throttle immediately.
		for hover in [.08, .7]:
			var keyboard := Menu.new()
			var v := CENTER
			for i in ceili(1.1/dt):
				v = v.lerp(Vector4(0, .39, -.51, 0), 1.-exp(-36.*dt))
				v.w = hover+.144
				keyboard.step(dt, v, STOCK, true, false, false)
			check(keyboard.active and keyboard._wait and not keyboard.releasing, "keyboard entry")
			for i in ceili(.4/dt):
				v = v.lerp(CENTER, 1.-exp(-36.*dt))
				v.w = 0
				keyboard.step(dt, v, STOCK, true, false, false)
			check(not keyboard._wait and keyboard._row == 0, "no phantom pitch")


func interruptions() -> void:
	for issue in ["disconnect", "focus", "arm", "switch", "profile", "external", "link", "nan", "gap"]:
		var m := opened(STOCK)
		press(m, STOCK, [RIGHT, DOWN, RIGHT, BACK, UP, UP, RIGHT])
		check(m._page == "save" and m._changes().size() == 1, "review before "+issue)
		hold(m, STOCK, SELECT, 32)
		match issue:
			"disconnect": m.step(.02, CENTER, STOCK, false, false, true)
			"focus": m.cancel()
			"arm": m.step(.02, SELECT, STOCK, true, true, true)
			"switch": m.step(.02, SELECT, STOCK, true, false, false)
			"profile": m.step(.02, SELECT, STOCK.merged({"pid_profile":1}, true), true, false, true)
			"external": m.step(.02, SELECT, STOCK.merged({"warn":355}, true), true, false, true)
			"link": m.step(.02, SELECT, STOCK.merged({"port":5761}, true), true, false, true)
			"nan": m.step(.02, Vector4(0, 0, 1, NAN), STOCK, true, false, true)
			"gap": m.step(.26, SELECT, STOCK, true, false, true)
		check(m._draft.is_empty() and m.pending == "", "clear on "+issue)
		release(m, STOCK)


func controls() -> void:
	var m := opened(STOCK)
	hold(m, STOCK, RIGHT, 80)
	check(m._page == "rates" and m._axis == 0 and m.matches(STOCK), "no carry across pages")
	hold(m, STOCK, CENTER, 12)
	press(m, STOCK, [DOWN, RIGHT+DOWN, RIGHT+Vector4(0, 0, 0, .2)])
	check(m._row == 1 and m.matches(STOCK), "ignore diagonals and raised throttle")
	press(m, STOCK, [RIGHT, LEFT, BACK, UP, UP, RIGHT])
	check(m._page == "home" and m.matches(STOCK), "reverted change disables save")
	press(m, STOCK, [DOWN, DOWN, RIGHT, RIGHT, DOWN, RIGHT, BACK, BACK])
	check(m._page == "close" and m._draft.rc_rate.y == 15, "edit pitch then back to discard")
	hold(m, STOCK, SELECT, 25)
	hold(m, STOCK, CENTER, 13)
	hold(m, STOCK, SELECT, 20)
	check(not m.releasing and m.pending.is_empty(), "confirmation must be continuous")
	hold(m, STOCK, CENTER, 13)
	confirm(m, STOCK)
	release(m, STOCK)
	m = opened(STOCK, false)
	press(m, STOCK, [DOWN, RIGHT, DOWN, RIGHT, BACK, DOWN, DOWN, RIGHT], false)
	confirm(m, STOCK, false)
	check(m.pending == "set p_roll = 46", "keyboard edit and save")
	check(not m.matches(STOCK), "readback catches skipped command")
	m.complete(false)
	release(m, STOCK)
	var alternate := STOCK.merged({"type":1}, true)
	m = opened(alternate)
	press(m, alternate, [RIGHT])
	check(m._page == "home", "unsupported family cannot edit rates")
	press(m, alternate, [DOWN, DOWN, RIGHT, RIGHT, BACK, DOWN, RIGHT])
	confirm(m, alternate)
	check(m.pending == "set vbat_warning_cell_voltage = 351", "independent voltage edit")
	m.step(.02, SELECT, alternate, true, false, true)
	check(m.pending.is_empty() and m.releasing, "no automatic retry")


func quick_taps() -> void:
	var m := opened(STOCK, false)
	for i in 3:
		hold(m, STOCK, DOWN*.39, 3, false)
		hold(m, STOCK, DOWN*.21, 1, false)
		hold(m, STOCK, DOWN*.11, 1, false)
		check(m._row == i+1, "keyboard decay permits the next deliberate tap")
	m = opened(STOCK)
	press(m, STOCK, [RIGHT, DOWN])
	hold(m, STOCK, RIGHT, 3)
	hold(m, STOCK, RIGHT*.45, 5)
	hold(m, STOCK, RIGHT, 40)
	check(m._draft.rc_rate.x == 15, "no repeat after interrupted deflection")
	hold(m, STOCK, LEFT, 15)
	check(m._draft.rc_rate.x == 15, "direction reversal requires neutral")
	hold(m, STOCK, CENTER, 2)
	hold(m, STOCK, LEFT, 1)
	check(m.matches(STOCK), "return through neutral")
	m.cancel()
	hold(m, STOCK, CENTER, 9)
	hold(m, STOCK, CENTER, 9, false)
	check(m.active, "switching control source resets exit timer")
	hold(m, STOCK, CENTER, 1, false)
	check(not m.active, "new control source released")


func limits() -> void:
	for family in [0, 3]:
		for key in ["rc_rate", "srate", "expo", "p", "i", "d", "f"]:
			var hi: int = {"rc_rate":255, "srate":100, "expo":100, "p":250, "i":250, "d":250, "f":1000}[key]
			if family == 3 and key in ["rc_rate", "srate"]: hi = 200
			for bound in [1 if key == "rc_rate" else 0, hi]:
				var fc := STOCK.merged({"type":family, key:Vector3i.ONE*bound}, true)
				var m := opened(fc)
				press(m, fc, [DOWN, RIGHT] if key.length() == 1 else [RIGHT])
				for n in Menu.ROWS[m._page].find(key):
					press(m, fc, [DOWN])
				hold(m, fc, RIGHT if bound == hi else LEFT, 55)
				check(m.matches(fc), "limit "+str([family,key,bound]))
	var m := opened(STOCK)
	press(m, STOCK, [DOWN, DOWN, RIGHT])
	hold(m, STOCK, LEFT, 200)
	check(m._draft.warn == STOCK.critical, "warning above critical")
	hold(m, STOCK, CENTER, 12)
	press(m, STOCK, [DOWN, RIGHT])
	check(m._draft.critical == STOCK.critical, "critical at most warning")


func edited(fc: Dictionary) -> Menu:
	var m := opened(fc)
	press(m, fc, [RIGHT, DOWN, RIGHT, BACK, DOWN, RIGHT, DOWN, RIGHT, BACK,
			DOWN, RIGHT, RIGHT, DOWN, RIGHT, BACK, DOWN, RIGHT])
	confirm(m, fc)
	var expected := "set roll_rc_rate = %d\nset p_roll = %d\nset vbat_warning_cell_voltage = %d\nset vbat_min_cell_voltage = %d"
	check(m.pending == expected % [fc.rc_rate.x+1, fc.p.x+1, fc.warn+1, fc.critical+1], "CLI allowlist and units")
	return m


func edit_all(fc: Dictionary) -> Menu:
	var m := opened(fc)
	press(m, fc, [RIGHT])
	for i in 3:
		press(m, fc, [DOWN, RIGHT, DOWN, RIGHT, DOWN, RIGHT, DOWN, DOWN, RIGHT])
	press(m, fc, [BACK, DOWN, RIGHT])
	for i in 3:
		press(m, fc, [DOWN, RIGHT, DOWN, RIGHT, DOWN, RIGHT, DOWN, RIGHT, DOWN, DOWN, RIGHT])
	press(m, fc, [BACK, DOWN, RIGHT, RIGHT, DOWN, RIGHT, BACK, DOWN, RIGHT])
	check(m._changes().size() == 23 and m._page == "save", "all axes and both voltage settings")
	for i in 19:
		press(m, fc, [DOWN])
	check(m._row == 17, "last six review rows")
	press(m, fc, [UP])
	check(m._row == 16, "scroll review both ways")
	return m


class Layout:
	# Measure the same font files, alignment and shrink rules as Deck without a renderer.
	const WHITE := Color.WHITE
	const MUTED := Color.SILVER
	const AMBER := Color.ORANGE
	const LIME := Color.BEIGE
	const INK := Color.BLACK
	const LINE := Color.GRAY
	var BODY := FontFile.new()
	var BOLD := FontFile.new()
	var MONO := FontFile.new()
	var TITLE := BOLD
	var w := 1440.
	var h := 900.
	var labels := []
	var error := ""

	func fonts() -> bool:
		return BODY.load_dynamic_font("res://fonts/Barlow-Medium.ttf") == OK \
				and BOLD.load_dynamic_font("res://fonts/Barlow-SemiBold.ttf") == OK \
				and MONO.load_dynamic_font("res://fonts/IBMPlexMono-Medium.ttf") == OK

	func surface(r, _color, _radius):
		if not Rect2(0, 0, w, h).encloses(r): error = "outside viewport"

	func tile(x, y, width, height, color):
		surface(Rect2(x, y, width, height), color, 0)

	func chevron(_x, _y, _dir, _color): pass
	func line(_x, _y, _u, _v): pass

	func marker(x, y, text, color):
		label(text, x+17, y, 15, color, MONO)

	func label(value, x, y, size, _color, font, align := 0, limit := 0.):
		var s := str(value)
		if s.is_empty(): return
		var px: int = size
		while limit > 0 and px > 13 and font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x > limit:
			px -= 1
		var length: float = font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
		var box := Rect2(roundf(x-length*align*.5), y-font.get_ascent(px), length, font.get_height(px))
		if px < 15 or not Rect2(0, 0, w, h).encloses(box): error = "clipped "+s
		for prior in labels:
			if box.intersects(prior): error = "overlap "+s
		labels.append(box)

	func measure(m: Menu) -> String:
		labels.clear()
		error = ""
		m.draw(self)
		if labels.is_empty(): return "empty"
		return error


func layout() -> void:
	var d := Layout.new()
	if not d.fonts():
		check(false, "project fonts required")
		return
	var m := edit_all(STOCK)
	for dims in [Vector2(1024,720), Vector2(1440,900), Vector2(1600,900), Vector2(2520,1080)]:
		d.w = dims.x
		d.h = dims.y
		for radio in [false, true]:
			m._radio = radio
			for page in ["home", "rates", "gains", "battery", "save", "close"]:
				m._show(page)
				m._wait = false
				var problem := d.measure(m)
				check(problem.is_empty(), page+" "+problem)
		var message := Menu.new()
		message.step(.02, OPEN, STOCK, true, false, true)
		check(d.measure(message).is_empty(), "entry layout")
		message.cancel()
		check(d.measure(message).is_empty(), "release layout")


func arm_gate(core: Object, fc: Dictionary) -> void:
	# Exercise only the keyboard branch of sample(). No receiver polling or
	# tick() calls. The last press checks the gate, never arms the firmware.
	core.interrupt()
	var m := Menu.new()
	var sample: Dictionary
	var captured := true
	for i in 58:
		var value := Vector4(0, .39, -.51, .4) if i < 45 else CENTER
		sample = core.sample(.02, false, value, false)
		var used := m.step(.02, sample.sticks, fc, sample.ok, sample.armed, false)
		if used: core.interrupt()
		captured = captured and used and not sample.armed and not sample.ready
	check(captured and not m._wait, "capture keeps native gate reset")
	sample = core.sample(.02, false, CENTER, true)
	check(not sample.armed and m.step(.02, sample.sticks, fc, sample.ok, true, false) and m.releasing,
			"arm attempt cancels menu")
	core.interrupt()
	for i in 10:
		sample = core.sample(.02, false, CENTER, false)
		check(m.step(.02, sample.sticks, fc, sample.ok, sample.armed, false), "captured exit")
		core.interrupt()
	check(not m.active and not sample.ready, "gate still cold on final exit sample")
	for i in 11:
		sample = core.sample(.02, false, CENTER, false)
		check(not sample.armed, "no queued arm")
	check(sample.ready, "normal native centering required after exit")
	check(core.sample(.02, false, CENTER, true).armed, "fresh key edge accepted by gate")
	core.interrupt()


func native() -> void:
	var root := OS.get_environment("KILN_STICK_ROOT").replace("\\", "/").simplify_path()
	var folder := ProjectSettings.globalize_path("user://synthetic_fc")
	if not ClassDB.class_exists("KilnCore") or root.get_file() != "StickMenuFixture" \
			or root != OS.get_user_data_dir().simplify_path() \
			or DirAccess.dir_exists_absolute(folder) or FileAccess.file_exists(folder):
		check(false, "native check requires a fresh isolated StickMenuFixture")
		return
	var core := ClassDB.instantiate("KilnCore") as Object
	var fc: Dictionary = core.controller("open", folder, 1)
	if not fc.ok or not fc.active or fc.port or fc.clients:
		check(false, "virtual controller required without a listener")
		core.controller("close", "", 0)
		return
	arm_gate(core, fc)
	var m := edited(fc)
	var result: Dictionary = core.controller("apply", m.pending, 0)
	check(result.ok and m.matches(result), "controller readback")
	core.controller("close", "", 0)
	var reopened: Dictionary = core.controller("open", folder, 1)
	check(reopened.ok and not reopened.port and not reopened.clients and m.matches(reopened), "durable after reopen")
	m.complete(result.ok and m.matches(result))
	release(m, reopened)
	var selected: Dictionary = core.controller("apply", "profile 1\nrateprofile 1\nset rates_type = BETAFLIGHT", 0)
	check(selected.ok and selected.type == 0 and selected.rate_profile == 1 and selected.pid_profile == 1,
			"independent alternate profiles")
	m = edit_all(selected)
	confirm(m, selected)
	check(m.pending.split("\n").size() == 23, "one command per change")
	result = core.controller("apply", m.pending, 0)
	check(result.ok and m.matches(result), "all 23 alternate-family values match")
	core.controller("close", "", 0)
	reopened = core.controller("open", folder, 1)
	check(reopened.ok and m.matches(reopened), "all 23 values persisted")
	var first: Dictionary = core.controller("apply", "profile 0\nrateprofile 0", 0)
	for key in ["rc_rate", "srate", "expo", "p", "i", "d", "f"]:
		check(first.ok and first[key] == fc[key] + (Vector3i.RIGHT if key in ["p", "rc_rate"] else Vector3i.ZERO),
				"original profile preserved "+key)
	core.controller("close", "", 0)


func _initialize() -> void:
	if DisplayServer.get_name() != "headless":
		quit(2)
		return
	entry_tests()
	interruptions()
	controls()
	quick_taps()
	limits()
	layout()
	var m := edited(STOCK)
	m.cancel()
	m.complete(true)
	release(m, STOCK)
	if "--native" in OS.get_cmdline_user_args(): native()
	print("STICK_MENU ", checks, " checks, ", "PASS" if not failures else "FAIL")
	quit(1 if failures else 0)
