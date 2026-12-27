extends HBoxContainer
## Pad selection is available only on the disarmed radio screen.
const DISPLAY = preload("res://BarlowCondensed-Bold.ttf")
const AMBER := Color("ffbc59")
const INK := Color("0b1b27")
const PAPER := Color("f3f5ee")
const MUTED := Color("a9c3cd")
var host
var previous := Button.new()
var title := Label.new()
var next := Button.new()

func setup(scene):
	host = scene
	previous.text = "‹"
	next.text = "›"
	previous.pressed.connect(func(): host.change_pad(-1))
	next.pressed.connect(func(): host.change_pad(1))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	add_child(previous)
	add_child(title)
	add_child(next)
	refresh()
	arrange(host.sticks.bounds)

func refresh():
	var i: int = host.site.pad_index
	title.text = ("%02d    /    " % (i+1) if host.session.spot.is_empty() else "CUSTOM    /    ")+host.session.pad_name().to_upper()

func panel(tint: Color, h: float) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = tint
	box.set_corner_radius_all(maxi(3,int(h*.013)))
	box.content_margin_left = h*.016
	box.content_margin_right = h*.016
	box.content_margin_top = 0
	box.content_margin_bottom = 0
	return box

func style_button(b: Button,h: float,primary: bool):
	b.add_theme_stylebox_override("normal",panel(AMBER if primary else Color("254255"),h))
	b.add_theme_stylebox_override("hover",panel(Color("ffd08a") if primary else Color("2d5064"),h))
	b.add_theme_stylebox_override("pressed",panel(Color("f5a238") if primary else Color("426a7a"),h))
	b.add_theme_stylebox_override("disabled",panel(Color("192f3e"),h))
	b.add_theme_stylebox_override("focus",StyleBoxEmpty.new())
	for state in ["font_color","font_hover_color","font_pressed_color","font_focus_color"]:
		b.add_theme_color_override(state,INK if primary else PAPER)
	b.add_theme_color_override("font_disabled_color",Color("8296a2"))
	b.focus_mode = Control.FOCUS_NONE

func arrange(area: Rect2):
	var h := area.size.y
	add_theme_constant_override("separation",int(h*.018))
	title.add_theme_font_override("font",DISPLAY)
	title.add_theme_font_size_override("font_size",int(h*.065))
	title.add_theme_color_override("font_color",PAPER)
	for b in [previous,next]:
		b.custom_minimum_size = Vector2(h*.138,h*.12)
		b.add_theme_font_size_override("font_size",int(h*.086))
		style_button(b,h,false)
	position = area.position+area.size*Vector2(.19,.124)
	size = area.size*Vector2(.62,.12)
	host.menu.add_theme_constant_override("separation",int(h*.02))
	for line in host.menu.get_children():
		if line is HBoxContainer:
			line.add_theme_constant_override("separation",int(h*.018))
			for field in line.get_children():
				if field is Button:
					style_button(field,h,field.text == "FLY")
				if field is LineEdit:
					field.add_theme_stylebox_override("normal",panel(Color("ecf1eb"),h))
					field.add_theme_stylebox_override("focus",panel(Color("fff8e5"),h))
					field.add_theme_color_override("font_color",INK)
					field.add_theme_color_override("font_placeholder_color",Color("4c6575"))
					field.add_theme_color_override("caret_color",INK)
		if line is Label:
			line.add_theme_color_override("font_color",MUTED if line == host.menu.help else PAPER)

func backdrop(hud: Control,font: Font,fs: int):
	var area: Rect2 = host.sticks.bounds
	var h := area.size.y
	hud.draw_rect(Rect2(Vector2.ZERO,hud.size),Color("05121d70"))
	var rect := Rect2(area.position+area.size*Vector2(.026,.027),area.size*Vector2(.948,.69))
	hud.draw_style_box(panel(Color("0b1d2aeb"),h),rect)
	var at := area.position+area.size*Vector2(.05,.096)
	hud.draw_string(DISPLAY,at,"KILN     /     NORTHBANK WORKS",HORIZONTAL_ALIGNMENT_LEFT,-1,int(h*.058),AMBER)
	hud.draw_string(font,at,host.prefs.info().name.to_upper()+"    •    WI-FI RADIO",HORIZONTAL_ALIGNMENT_RIGHT,area.size.x*.9,fs,MUTED)
