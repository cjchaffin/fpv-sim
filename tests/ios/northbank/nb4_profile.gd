extends SceneTree
## Run in sequence with a shared, disposable Godot profile and fresh virtual firmware.
func _init():
	call_deferred("run")

func run():
	var h=load("res://main.tscn").instantiate()
	root.add_child(h)
	h.set_process(false)
	var pref=h.prefs
	var rx=h.rx
	var test:=OS.get_environment("NB4_PHASE")
	var ok: bool=h.initialized and h.deck.tab=="home" and not rx.is_listening() and not h.sticks.armed and not h.telemetry.armed
	if test=="create":
		pref.choose(3)
		pref.pad=6
		pref.mode=2
		pref.speed=3
		pref.heading=160
		pref.gust=1
		pref.hold=true
		pref.show_sticks=true
		pref.volume=35
		pref.sets[pref.key()][4]+=1
		pref.view().tilt=38
		pref.view().fov=112
		pref.chosen_slot=2
		pref.remember_slot()
		pref.ip="192.0.2.33"
		pref.calibration=Vector2i(2063,31087)
		pref.protocol="tbs"
		pref.channels=[-8,6,-7]
		ok = ok and pref.save() and pref.save() and FileAccess.file_exists(pref.PATH+".bak")
	elif test in ["read","recover"]:
		ok=ok and pref.key()=="cruiser7" and h.site.pad_index==6 and pref.mode==2 and pref.slots.has("2")
		ok=ok and h.telemetry.hold and is_equal_approx(h.telemetry.wind.length(),3.) and h.telemetry.gust==1. and pref.show_sticks and pref.volume==35
		ok=ok and h.pilot.tune(false)[4]==pref.stock(3)[4]+1 and pref.view().tilt==38 and pref.view().fov==112
		ok=ok and h.menu.address.text=="192.0.2.33" and pref.calibration==Vector2i(2063,31087)
		ok=ok and rx.arm_binding==-8 and rx.mode_binding==6 and rx.turtle_binding==-7 and rx.selected_mode=="tbs"
		ok=ok and rx.target=="" and rx.tango_range==Vector2i.ZERO and (pref.warning!="")== (test=="recover")
	elif test=="default":
		ok=ok and pref.aircraft==1 and pref.view().legacy and pref.pad==0 and not pref.hold and pref.ip=="" and rx.arm_binding==5
	else:ok=false
	print("NB4_PROFILE ",test," success=",ok," firmware=",pref.key()," launches=",h.flights)
	quit(0 if ok else 1)
