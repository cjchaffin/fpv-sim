extends "res://SetupTest.gd"
## Isolated settings and paired-sensor review. Use one stock flight time per
## comparison. Never move the underlying aircraft while exposure is compared.
const MARK="user://kiln-daylight-test.txt"
const Day=preload("res://site/Day.gd")
const ROUTES={
	"Northbank":[0,2900,5400,9000],
	"Tideway":[1,20023,22300],
	"Mesa":[1,6500,10400,14600],
	"Meridian":[1,14650,15390],
	"Violet":[1,11292],
	"Estuary":[0,10800,30500,50500,71700],
}
var review=preload("res://LocationReview.gd").new()

func approved(g):
	if not isolated(g):return false
	for option in g.args:
		if option.begins_with("--sky=") or option.begins_with("--location="):return false
	if "--restore-light" in g.args:
		return FileAccess.file_exists(MARK) and FileAccess.get_file_as_string(MARK)==g.BUILD
	if FileAccess.file_exists(MARK) or DirAccess.dir_exists_absolute("user://aircraft"):return false
	for suffix in ["",".bak",".new",".bak.new"]:
		if FileAccess.file_exists(Profiles.FILE+suffix):return false
	return true

func setting(g,id):
	await review.frame(g)
	var box=review.target(g,id)
	expect(box.has_area() and Rect2(Vector2.ZERO,g.deck.size).encloses(box),"visible "+id)
	if box.has_area():click(g,box.get_center())

func check_environment(g,index):
	var site=g.site
	if g.World.KEYS[g.location]=="Violet":
		expect(site.daylight==-1 and site.sun.light_color==Color("9fc7ff"),"night retained")
	else:
		expect(site.daylight==index,"applied "+Day.CODES[index])
		var sky=site.env.sky.sky_material
		expect(sky.shader==Day.SKY and sky.get_shader_parameter("period")==index,"active sky")
		expect(site.sun.basis.z.is_equal_approx(sky.get_shader_parameter("sun_dir")),"shadow direction")
	expect(site.env.ssao_enabled==(g.pilot.quality>0),"ambient quality")
	expect(site.env.ssr_enabled==(g.pilot.quality>0 and g.World.KEYS[g.location] in ["Tideway","Estuary"]),"reflection quality")
	for name in site.mats:
		if name=="water" or site.MATERIALS.has(name):
			var span=1024. if g.World.KEYS[g.location]=="Estuary" else 512.
			expect(site.mats[name].get_shader_parameter("sky_span")==span,"sky scale "+name)

func poses(g,key,run):
	var pilot=g.pilot.duplicate(true)
	g.demo.begin(run[0])
	if g.page!="demo":
		expect(false,key+" replay unavailable")
		return
	g._stop_sound()
	for mark in run.slice(1):
		while g.demo.tick<mark and not g.demo.frozen:
			g.demo.advance_to(mini(mark,g.demo.tick+47))
		expect(g.demo.tick==mark and g.state.tick==mark and g.state.contacts==0 and g.demo.problem=="",key+" "+str(mark))
		var state=g.state.duplicate(true)
		var pose=g.camera.global_transform
		for i in Day.CODES.size():
			var material=g.site.env.sky.sky_material
			Day.set_light(g.site,i)
			check_environment(g,i)
			if key=="Violet":expect(material==g.site.env.sky.sky_material,"no night replacement")
			var tag=key+"-"+str(mark)+"-"+Day.CODES[i]
			if not g.headless and (key!="Violet" or i==0):
				await review.compare_sensors(g,tag)
			expect(state==g.state and pose==g.camera.global_transform,"unchanged pose "+tag)
			expect(g.saves.global_settings==pilot,"unchanged preferences "+tag)
		Day.set_light(g.site,pilot.daylight)
	g.demo.leave()
	expect(g.page=="map" and g.pilot==pilot and g.demo.closed,key+" returned")
	await review.frame(g)

func finish(g):
	g._stop_sound()
	g.core.controller("close","",0)
	failures.append_array(review.failures)
	print("KILN_LIGHT ",checks+review.checks," checks ",("PASS" if failures.is_empty() else str(failures)))
	g.get_tree().quit(0 if failures.is_empty() else 7)

func run(g):
	g.set_process(false)
	if "--restore-light" in g.args:
		expect(g.location==0 and g.pilot.daylight==2 and g.pilot.quality==1,"restored blue hour")
		check_environment(g,2)
		finish(g)
		return
	var craft=g.aircraft.duplicate(true)
	for value in [0,1,2,1.,2.,JSON.parse_string("2")]:
		expect(Profiles.daylight_choice(value)==int(value),"valid daylight")
	for value in [null,"2",true,[],{},-1,.9,1.5,2.2,3,NAN,INF]:
		expect(Profiles.daylight_choice(value)==0,"unknown daylight")
	expect(g.location==0 and g.pilot.daylight==0 and g.pilot.quality==1,"older default")
	if g.location!=0 or not g.fc.active:
		expect(false,"stock hangar with virtual controller required")
		finish(g)
		return
	g.action("options")
	for i in [1,2,0,2]:
		await setting(g,"daylight-" if i==2 and g.pilot.daylight==0 else "daylight+")
		expect(g.pilot.daylight==i,"daylight selection")
		check_environment(g,i)
		if not g.headless and i==1:
			await review.frame(g)
			await Inspect.grab(g,g.out_dir,"daylight-settings")
	for i in [0,2,1]:
		await setting(g,"quality-")
		expect(g.pilot.quality==i,"quality selection")
		check_environment(g,2)
	g.action("home")
	g.action("map")
	await review.frame(g)
	for key in ROUTES:
		g.select_location(g.World.KEYS.find(key))
		if g.World.KEYS[g.location]!=key:
			expect(false,"missing "+key)
			break
		check_environment(g,2)
		if key in ["Tideway","Estuary"]:
			g.action("quality-")
			check_environment(g,2)
			g.action("quality+")
			check_environment(g,2)
		await poses(g,key,ROUTES[key])
		expect(g.saves.active()==craft,key+" preserved aircraft")
	g.select_location(0)
	check_environment(g,2)
	expect(g.pilot.daylight==2 and g.saves.store(),"saved blue hour")
	if failures.is_empty() and review.failures.is_empty():
		var f=FileAccess.open(MARK,FileAccess.WRITE)
		if f:
			f.store_string(g.BUILD)
			f.close()
		else:expect(false,"receipt")
	finish(g)
