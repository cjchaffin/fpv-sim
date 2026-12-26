extends RefCounted
## Eagle Window, Red Mesa. Stock K5, HD Betaflight, full pack and still air.
## Time in milliseconds, then normalized roll, pitch, yaw and throttle.

const Tape := preload("res://lines/StickTape.gd")
const PAD := "Mesa/chimney"
const DURATION_MS := 21100
const title := "Window loop"
const cues := [
	[0, "Lift toward Eagle Window"],
	[3000, "Line up both openings"],
	[5500, "Stay low until the far lip"],
	[6800, "Pull back and power up"],
	[8650, "Cut power and loop over the rim"],
	[10300, "Look down into the chimney"],
	[12500, "Keep the shaft centred"],
	[14200, "Pull back and catch the dive"],
	[15400, "Slip under the west lip again"],
	[16700, "Turn right to face the tower"],
	[19000, "Brake and frame the window"],
]
const EVENTS := [
	# Fly west through the two windows, level with the opening.
	[0, Vector4.ZERO],
	[400, Vector4(0, 0, 0, .45)],
	[680, Vector4(0, .50, 0, .33)],
	[860, Vector4(0, 0, 0, .255)],
	[2050, Vector4(0, 0, 0, .313)],
	[3800, Vector4(0, 0, 0, .364)],
	[5450, Vector4(0, 0, 0, .410)],
	# Reverse the drift on the climb and coast backwards over the rim.
	[7060, Vector4(0, -.66, 0, .82)],
	[7288, Vector4(0, 0, 0, .94)],
	[8930, Vector4(0, -.45, 0, 0)],
	[10240, Vector4.ZERO],
	# Hold the throat in view and trim the drift during the drop.
	[10700, Vector4(0, -.12, 0, 0)],
	[11650, Vector4(0, 0, 0, .145)],
	[13200, Vector4(0, 0, 0, .225)],
	# Catch the dive inside the shaft and take the west exit again.
	[14620, Vector4(0, -.72, 0, 0)],
	[14810, Vector4(0, -.72, 0, .99)],
	[14890, Vector4(0, 0, 0, .99)],
	[15250, Vector4(0, 0, 0, .410)],
	# Coordinate yaw and roll to look back as the quad slows to a stop.
	[17000, Vector4(.26, 0, .45, .358)],
	[18440, Vector4(0, 0, 0, .248)],
	[19780, Vector4(-.09, 0, -.146, .248)],
	[20400, Vector4(0, 0, 0, .248)],
]


func sticks(t: int) -> Vector4:
	if t < 0 or t >= DURATION_MS:
		return Vector4.ZERO
	return EVENTS[Tape.segment(EVENTS, t)][1]


func advance(core: Object, first: int, stop: int) -> bool:
	return Tape.advance(core, EVENTS, DURATION_MS, first, stop)
