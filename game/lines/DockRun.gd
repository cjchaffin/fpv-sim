extends RefCounted
## Vesper stern, Tideway Docks. Stock K5, HD Betaflight, full pack and still air.
## First millisecond of each input, then normalized roll, pitch, yaw and throttle.

const Tape := preload("res://lines/StickTape.gd")
const PAD := "Tideway/tide_ship"
const DURATION_MS := 27000
const title := "Vesper loop"
const cues := [
	[0, "Lift toward the wheelhouse"],
	[1800, "Fly under the bridge"],
	[3960, "Pop up and roll right"],
	[5570, "Line up the middle crane"],
	[7300, "Pull back and add power"],
	[8960, "Cut power over the cables"],
	[10900, "Look down the deck aisle"],
	[12600, "Catch the dive with throttle"],
	[14300, "Pass under the crane again"],
	[16600, "Aim for the bow mast"],
	[18200, "Climb past the last crane"],
	[19500, "Half-roll left over the mast"],
	[21100, "Pull through to face aft"],
	[22400, "Slip inside the port stay"],
	[24400, "Run back between the stacks"],
]
const EVENTS := [
	# Keep low between the two deckhouses.
	[0, Vector4.ZERO],
	[400, Vector4(0, 0, 0, .545)],
	[555, Vector4(0, .520, 0, .370)],
	[760, Vector4(0, 0, 0, .246)],
	[1690, Vector4(0, 0, 0, .330)],
	[3120, Vector4(0, 0, 0, .410)],
	# Blend left yaw into the roll to keep the camera pointed up the aisle.
	[4260, Vector4(0, 0, 0, .724)],
	[4520, Vector4(.900, 0, -.630, .046)],
	[5127, Vector4(0, 0, 0, .660)],
	[5341, Vector4(0, 0, 0, .444)],
	[5420, Vector4(.024, -.012, -.064, .444)],
	[5770, Vector4(0, 0, 0, .444)],
	# Power loop over both trusses of the middle crane.
	[7590, Vector4(0, -.318, 0, .995)],
	[8240, Vector4(0, -.392, 0, .973)],
	[9050, Vector4(0, -.380, 0, .078)],
	[9600, Vector4(0, -.116, 0, 0)],
	# Pitch through vertical and catch above the deck.
	[12820, Vector4(0, -.398, 0, 0)],
	[13340, Vector4(0, -.398, 0, .980)],
	[13410, Vector4(0, 0, 0, .980)],
	[13795, Vector4(0, 0, 0, .441)],
	# Split-S off the bow. Cross the mast inverted.
	[18300, Vector4(0, -.052, 0, .832)],
	[19700, Vector4(-.836, 0, .554, .056)],
	[20054, Vector4.ZERO],
	[20200, Vector4(0, -.390, 0, .309)],
	[21490, Vector4(0, 0, 0, .550)],
	# Return on the port side of the mast and straighten under the jib.
	[22470, Vector4(-.234, -.124, -.188, .387)],
	[22935, Vector4(0, 0, 0, .392)],
	[23420, Vector4(.240, -.030, .150, .436)],
	[23870, Vector4(0, 0, 0, .452)],
	[24400, Vector4(-.068, -.052, -.002, .432)],
	[24750, Vector4(0, 0, 0, .432)],
]


func sticks(t: int) -> Vector4:
	if t < 0 or t >= DURATION_MS:
		return Vector4.ZERO
	return EVENTS[Tape.segment(EVENTS, t)][1]


func advance(core: Object, first: int, stop: int) -> bool:
	return Tape.advance(core, EVENTS, DURATION_MS, first, stop)
