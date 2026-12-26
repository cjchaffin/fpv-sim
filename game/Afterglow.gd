extends RefCounted
## Menu animation and local companion window. All hit regions stay in Deck's logical coordinates.
const SUNSET=preload("res://Afterglow.png")
var page=""
var start=0
var previous=Rect2()
var panel=Rect2()
var pill=Rect2()
var origin=Rect2()
var zoom=1.
var old_zoom=1.
var last_frame=0
var dt=0.
var buttons={}
var selection=Rect2()

func focus_row(d,rect):
	if selection!=rect:
		selection=rect
		buttons["row"]=0.
	var t=feedback("row",true)
	d.surface(rect.grow(-3.*(1.-t)),Color("e5c9aa").lerp(d.LIME,t),15)

func update(d):
	var now=Time.get_ticks_msec()
	dt=clampf((now-last_frame)*.001,0.,.05)
	last_frame=now
	var next=d.sim.page
	if next in ["flight","demo"]:
		page=next
		return 1.
	var w=d.w
	var h=d.h
	var goal=Rect2(36,96,w-72,h-104)
	match next:
		"home":goal=Rect2(49,h*.5-276,516,508)
		"rename":goal=Rect2(w*.5-352,h*.5-219,704,443)
		"pause":goal=Rect2(w*.5-257,h*.5-296,514,592)
	if page!=next:
		selection=Rect2()
		start=now
		previous=panel
		if page in ["","flight","demo"] or next=="pause":
			previous=goal.grow(-24.)
		page=next
		origin=pill
		old_zoom=zoom
	var t=clampf((now-start)/510.,0.,1.)
	# Damped spring, with a small overshoot and an exact resting position.
	var progress=1.-exp(-7.*t)*cos(8.*t) if t<1. else 1.
	panel=Rect2(previous.position.lerp(goal.position,progress),previous.size.lerp(goal.size,progress))
	zoom=lerpf(old_zoom,1. if next=="home" else 1.09,progress)
	var mat=d.sim.shade.material
	mat.set_shader_parameter("sunset",SUNSET)
	# The DVR draws its own cards. Keep only the landscape and blur underneath.
	var library = d.sim.practice.panel!=""
	mat.set_shader_parameter("show_tabs",not library and next not in ["rename","pause"])
	mat.set_shader_parameter("logical_size",d.size)
	mat.set_shader_parameter("pointer",d.pointer)
	mat.set_shader_parameter("panel",Vector4(-500.,-500.,1.,1.) if library else Vector4(panel.position.x,panel.position.y,panel.size.x,panel.size.y))
	mat.set_shader_parameter("zoom",zoom)
	mat.set_shader_parameter("reveal",smoothstep(0.,.3,t) if next=="pause" else 1.)
	return progress

func select_tab(d,rect):
	if origin.size==Vector2.ZERO:origin=rect
	pill=Rect2(origin.position.lerp(rect.position,d.spring),origin.size.lerp(rect.size,d.spring))
	d.surface(pill,Color("ffffff38"),24)

func feedback(id,hot):
	var amount=lerpf(buttons.get(id,0.),1. if hot else 0.,1.-exp(-dt*18.))
	buttons[id]=amount
	return amount

# Only an explicit button press may open the pinned virtual App. Keep the
# original two-step link controls for manual clients and diagnostics.
func open_window(sim):
	var t=sim.tuning
	var app=t.app
	if sim.page!="fc" or not sim.fc.active or not app or sim.fc.get("clients",0)>0:return
	if not t.change_tab("app"):return
	sim.note=""
	if not sim.fc.port:t.start_link()
	if not sim.fc.port or app.url=="" or t.last_error!="":return
	if sim.auto_mode:return
	if OS.get_name()=="Windows":
		for key in ["ProgramFiles(x86)","ProgramFiles"]:
			var root=OS.get_environment(key)
			if not root.is_absolute_path():continue
			var edge=root.path_join("Microsoft/Edge/Application/msedge.exe")
			if FileAccess.file_exists(edge) and OS.create_process(edge,["--new-window","--window-size=1280,840",app.url])>0:
				return
	if OS.shell_open(app.url)!=OK:
		t.stop_link()
		sim.notify("Could not open the browser. Link closed. Try again.")
