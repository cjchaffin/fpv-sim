extends RefCounted
## Sail loft, Estuary. Stock K5 with HD video, 25° camera, full pack and still air.
## Holds begin at the indicated millisecond. Channels are roll, pitch, yaw, throttle.

const Tape := preload("res://lines/StickTape.gd")
const PAD := "Estuary/loft"
const DURATION_MS := 27600
const title := "Fan sprint"
const cues := [
	[0, "Launch east from Sail loft"],
	[1450, "Aim below the white ribs"],
	[2800, "Ease up for the first beam"],
	[4350, "Hold the middle of the lane"],
	[5850, "Skim under the central deck"],
	[7500, "Keep the far bank in sight"],
	[9070, "Clear the last beam"],
	[10100, "Level off, then yaw right"],
	[11300, "Pitch in to brake the slide"],
	[12750, "Build speed back to the west"],
	[14400, "Settle below the white ribs"],
	[16100, "Hold low under the next beam"],
	[18100, "Cross under the deck again"],
	[20100, "Track the centre stripe"],
	[21600, "Clear the final beam"],
	[22500, "Level off, then yaw left"],
	[23800, "Brake facing the bridge"],
	[25100, "Level out above Sail loft"],
]

const EVENTS := [
	# Punch out east from Sail loft. Ease the pitch before the first beam.
	[0, Vector4.ZERO],
	[400, Vector4(0, 0, 0, .427)],
	[590, Vector4(0, .64, 0, .42)],
	[840, Vector4(0, 0, 0, .56)],
	[1850, Vector4(0, 0, 0, .71)],
	[2850, Vector4(0, -.54, 0, .677)],
	[2940, Vector4(0, 0, 0, .677)],
	[5200, Vector4(0, 0, 0, .688)],
	[8100, Vector4(0, 0, 0, .7)],
	# Yaw right while coasting east. Brake facing the bridge, then head west.
	[10300, Vector4(0, -.64, 0, .24)],
	[10478, Vector4(0, 0, 0, .274)],
	[10600, Vector4(0, 0, .75, .274)],
	[11193, Vector4(0, 0, 0, .274)],
	[11700, Vector4(0, .64, 0, .29)],
	[11950, Vector4(0, 0, 0, .27)],
	[12800, Vector4(0, 0, 0, .6)],
	# Flatten the return line and feed in throttle as the pack sags.
	[14000, Vector4(0, -.54, 0, .598)],
	[14085, Vector4(0, 0, 0, .598)],
	[15000, Vector4(0, 0, 0, .649)],
	[16600, Vector4(0, 0, 0, .705)],
	[18800, Vector4(0, 0, 0, .718)],
	[21000, Vector4(0, 0, 0, .73)],
	# Yaw left beyond the last beam. Catch the westward slide over the pad.
	[22780, Vector4(0, -.64, 0, .24)],
	[22960, Vector4(0, 0, 0, .281)],
	[23080, Vector4(0, 0, -.75, .281)],
	[23673, Vector4(0, 0, 0, .281)],
	[24180, Vector4(0, .64, 0, .305)],
	[24430, Vector4(0, 0, 0, .368)],
	[25251, Vector4(0, -.64, 0, .257)],
	[25495, Vector4(0, 0, 0, .275)],
	# Trim out the lateral drift and hold the new eastbound heading.
	[25600, Vector4(.1, 0, 0, .3)],
	[25703, Vector4(0, 0, 0, .3)],
	[25970, Vector4(0, 0, 0, .276)],
	[26500, Vector4(-.1, .032, 0, .276)],
	[26566, Vector4(0, 0, 0, .276)],
]


func sticks(t: int) -> Vector4:
	if t < 0 or t >= DURATION_MS:
		return Vector4.ZERO
	return EVENTS[Tape.segment(EVENTS, t)][1]


func advance(core: Object, first: int, stop: int) -> bool:
	return Tape.advance(core, EVENTS, DURATION_MS, first, stop)
