extends RefCounted
## A 60 Hz presentation budget independent of the 1 kHz pilot. Keep HUD,
## touch coordinates and input polling at the native viewport resolution.
const TARGET_PIXELS := 1280000.
const WINDOW := 120
var ceiling := 1.
var floor_scale := 1.
var frames := 0
var slow := 0
var drops := 0

func configure(view: Viewport, size: Vector2):
	if size.x <= 0. or size.y <= 0. or DisplayServer.get_name() == "headless":
		return
	ceiling = clampf(sqrt(TARGET_PIXELS/(size.x*size.y)),.50,1.)
	floor_scale = maxf(.45,ceiling*.75)
	frames = 0
	slow = 0
	view.scaling_3d_scale = ceiling

func sample(view: Viewport, usec: int):
	# One-way, bounded reductions only after repeated misses. Never chase
	# brief spikes, or adjust the flight clock to conceal a late frame.
	if usec <= 0 or usec >= 100000 or view.scaling_3d_scale <= floor_scale+.001:
		return
	frames += 1
	if usec > 18800:
		slow += 1
	if frames == WINDOW:
		if slow >= 18:
			view.scaling_3d_scale = maxf(floor_scale,view.scaling_3d_scale*.9)
			drops += 1
		frames = 0
		slow = 0
