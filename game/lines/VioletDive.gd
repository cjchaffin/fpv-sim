extends RefCounted
## Spire roof, Violet City. Stock K5, 25° camera, full pack and still air.
## Each row starts a new hold at the given millisecond, in roll, pitch, yaw, throttle order.

const Tape := preload("res://lines/StickTape.gd")
const PAD := "Violet/spire"
const DURATION_MS := 22200
const title := "Neon chute"
const cues := [
	[0, "Lift off the cyan roof"],
	[1460, "Yaw left to face north"],
	[2910, "Bank left to stop the slide"],
	[4140, "Cut power and half-roll left"],
	[5110, "Pull into the chute"],
	[6530, "Follow the glowing arrows"],
	[8100, "Hold between the towers"],
	[9490, "Pull up and add power"],
	[10800, "Exit under the skybridge"],
	[12450, "Stay low under the rail"],
	[14000, "Thread cyan, pink, amber"],
	[16200, "Climb after amber"],
	[17500, "Roll right to face the spires"],
	[18800, "Brake over the avenue"],
	[20100, "Level off facing north"],
]

const EVENTS := [
	# Slide east across the roof, turn north and brake above the slot.
	[0, Vector4.ZERO],
	[400, Vector4(0, 0, 0, .52)],
	[630, Vector4(0, .55, 0, .415)],
	[799, Vector4(0, 0, 0, .315)],
	[1420, Vector4(0, -.55, 0, .29)],
	[1589, Vector4(0, 0, 0, .225)],
	[1680, Vector4(0, 0, -.61, .225)],
	[2113, Vector4(0, 0, 0, .225)],
	[3460, Vector4(-.55, 0, 0, .295)],
	[3613, Vector4(0, 0, 0, .295)],
	[4057, Vector4(.55, 0, 0, .255)],
	[4202, Vector4(0, 0, 0, .2)],
	# Invert, then pull until the camera looks down the shaft. Feed in
	# just enough power to hold the line as the descent accelerates.
	[4580, Vector4(-.8, 0, 0, 0)],
	[5002, Vector4.ZERO],
	[5130, Vector4(0, -.63, 0, 0)],
	[5406, Vector4.ZERO],
	[6400, Vector4(0, 0, 0, .145)],
	[7700, Vector4(0, 0, 0, .202)],
	[8900, Vector4(0, 0, 0, .221)],
	# Finish the split S. Catch facing south and trim before the rail.
	[10020, Vector4(0, -.7, 0, .221)],
	[10203, Vector4(0, -.7, 0, .94)],
	[10291, Vector4(0, 0, 0, .94)],
	[10641, Vector4(0, 0, 0, .35)],
	[10800, Vector4(.1, 0, 0, .35)],
	[10885, Vector4(0, 0, 0, .35)],
	[11900, Vector4(-.1, 0, 0, .35)],
	[11955, Vector4(0, 0, 0, .35)],
	[12700, Vector4(0, 0, 0, .357)],
	[14500, Vector4(0, 0, 0, .363)],
	# After the amber fins, pitch back through a climbing half-loop.
	# Roll out to the right, brake and settle facing the spires.
	[17000, Vector4(0, 0, 0, .65)],
	[17180, Vector4(0, -.76, 0, .65)],
	[17400, Vector4(0, -.76, 0, 0)],
	[17777, Vector4.ZERO],
	[17897, Vector4(.802, 0, 0, 0)],
	[18328, Vector4(0, 0, 0, .308)],
	[18628, Vector4(0, 0, 0, .264)],
	[20579, Vector4(-.084, -.492, 0, .247)],
	[20604, Vector4(0, -.492, 0, .247)],
	[20724, Vector4(0, 0, 0, .247)],
	[21009, Vector4(0, 0, 0, .259)],
]


func sticks(t: int) -> Vector4:
	if t < 0 or t >= DURATION_MS:
		return Vector4.ZERO
	return EVENTS[Tape.segment(EVENTS, t)][1]


func advance(core: Object, first: int, stop: int) -> bool:
	return Tape.advance(core, EVENTS, DURATION_MS, first, stop)
