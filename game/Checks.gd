extends RefCounted

const Border=preload("res://site/Boundary.gd")

static func edge_checks():
	var errors=0
	for i in Border.PLANES.size():
		var limit=Border.CEILING if i==4 else Border.LIMIT
		var axis=Border.PLANES[i]
		if Border.outside(axis*limit) or not Border.outside(axis*(limit+.01)):errors+=1
		var p=axis*(limit-47)
		if Border.cue(p,Vector3.ZERO)!="":errors+=1
		if not Border.cue(p,axis*25.).begins_with(Border.NAMES[i]):errors+=1
		p=axis*(limit-9)
		if not "9 m" in Border.cue(p,Vector3.ZERO) or Border.cue(p,axis*-4.)!="":errors+=1
	if not Border.outside(Vector3(NAN,1,1)) or not Border.outside(Vector3.DOWN*5.):errors+=1
	if Border.cue(Vector3(222,20,-242),Vector3(23,0,7)).find("EAST")!=0:errors+=1
	if Border.cue(Vector3.ZERO,Vector3(70,40,80))!="":errors+=1
	var world=preload("res://site/World.gd")
	var wide=world.limit(world.KEYS.find("Estuary"))
	if wide!=2005. or world.limit(0)!=Border.LIMIT:errors+=1
	for i in Border.PLANES.size():
		var limit=Border.CEILING if i==4 else wide
		var axis=Border.PLANES[i]
		if Border.outside(axis*limit,wide) or not Border.outside(axis*(limit+.01),wide):errors+=1
		var p=axis*(limit-46.)
		if Border.cue(p,Vector3.ZERO,wide)!="" or Border.cue(p,-axis*30.,wide)!="":errors+=1
		if not Border.cue(p,axis*30.,wide).begins_with(Border.NAMES[i]):errors+=1
	if not Border.outside(Vector3(200,6.5,440)) or Border.outside(Vector3(200,6.5,440),wide):errors+=1
	if not Border.outside(Vector3(0,-4.01,0),wide) or Border.outside(Vector3(0,-2.4,0),wide):errors+=1
	for p in [Vector3(200,6.5,900),Vector3(-900,6.5,200),Vector3(-200,6.5,-900),Vector3(900,6.5,-200)]:
		if not Border.outside(p,505.) or Border.outside(p,wide):errors+=1
	print("PERIMETER ",45," checks, ",errors," failures")
	return errors

static func run(core):
	var failures = edge_checks()
	var base = "user://checks/%s" % Time.get_ticks_usec()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(base))
	print("KILN_BOOT  ", OS.get_user_data_dir(), "  ", core.firmware_state())
	core.clear_site()
	core.surface(PackedVector3Array([Vector3(-150,0,-150),Vector3(-150,0,150),Vector3(150,0,150),Vector3(150,0,-150)]),PackedInt32Array([0,1,2,0,2,3]),6)
	core.bake()
	core.configure({})
	for actual in [false,true]:
		if actual:
			if not core.firmware_state().available:
				print("Independent Acro build")
				if "--require-bf" in OS.get_cmdline_user_args():return 3
				continue
			var fc = core.controller("open",ProjectSettings.globalize_path(base),1)
			print("Virtual controller ",fc)
			if not fc.active:
				return 2
		core.reset(Vector3(0,0.066,0),0)
		for i in range(60):
			core.tick(.01,Vector4.ZERO,false,false)
		print("settled ",core.telemetry()," ",core.firmware_state())
		for i in range(12):
			core.tick(.01,Vector4.ZERO,true,false)
		if not core.telemetry().armed:
			print("ARM FAIL ",core.firmware_state())
			failures+=1
		for i in range(80):
			core.tick(.01,Vector4(0,0,0,0.34),true,false)
		var launch=core.telemetry()
		print("launch ",launch)
		if launch.p.y < 0.5 or launch.v.y <= 0 or absf(launch.p.x)>0.20 or absf(launch.p.z)>0.20:
			failures+=1
		for i in range(12):
			core.tick(.01,Vector4(0.5,0,0,0.34),true,false)
		var roll=core.telemetry()
		print("roll ",roll)
		if roll.rates.x<80 or roll.q.z>=0 or absi(roll.drops)>0:
			failures+=1
		for i in range(20):
			core.tick(.01,Vector4(0,0,0,.28),true,false)
		var bank=core.telemetry()
		print("held bank ",bank)
		if bank.q.z>-.05 or bank.v.x<.1 or not bank.armed:
			failures+=1
		if actual:
			var cells=core.osd(1280,720)
			var n=0
			for i in range(3,cells.size(),4):
				if cells[i]>125:n+=1
			print("Firmware glyph alpha ",n)
			if cells.size()!=1280*720*4 or n<20 or n>1280*720*.5:failures+=1
		var t0=Time.get_ticks_usec()
		core.reset(Vector3(0,0.066,0),0)
		var after=core.telemetry()
		var duration=Time.get_ticks_usec()-t0
		print("reset ",duration," us")
		if after.v.length()>.000001 or after.tick>0 or after.rpm!=Vector4.ZERO or after.armed or after.elapsed!=0 or after.contacts or duration>=1000000:
			failures+=1
		if actual:
			core.controller("close","",0)
	print("KILN_CHECK ", "PASS" if failures==0 else "FAIL %d" % failures)
	return failures
