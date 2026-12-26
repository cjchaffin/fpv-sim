extends RefCounted
## West crown to Art Walk. Stock K5, 25° camera, still air, full pack.
## Each row gives the first tick and normalized roll, pitch, yaw and throttle.
const Tape = preload("res://lines/StickTape.gd")
const PAD = "Meridian/crown"
const DURATION_MS = 21200
const title = "Crown dive"
const cues = [
    [0, "Lift off the west tower"],
    [1620, "Yaw right to face the plaza"],
    [3050, "Bank right to stop the slide"],
    [4320, "Cut power and point down"],
    [5350, "Drop through the gold frame"],
    [6690, "Roll around the camera axis"],
    [8100, "Stay between the skybridges"],
    [9450, "Pull back and catch the drop"],
    [10900, "Exit below the south bridge"],
    [12450, "Line up the three rings"],
    [14300, "Hold steady through all three"],
    [16120, "Turn right to look back"],
    [17300, "Brake facing the towers"],
    [19100, "Level out above the avenue"],
]
const EVENTS = [
    # Clear the roof facing east, turn south and brake the eastward slide.
    [0, Vector4.ZERO],
    [400, Vector4(0, 0, 0, .55)],
    [650, Vector4(0, .58, 0, .42)],
    [800, Vector4(0, 0, 0, .32)],
    [1470, Vector4(0, -.58, 0, .29)],
    [1620, Vector4(0, 0, 0, .22)],
    [1830, Vector4(0, 0, .61, .22)],
    [2265, Vector4(0, 0, 0, .22)],
    [3400, Vector4(.58, 0, 0, .285)],
    [3540, Vector4(0, 0, 0, .285)],
    [4090, Vector4(-.58, 0, 0, .255)],
    [4230, Vector4(0, 0, 0, .20)],
    # Pitch past vertical. Mix opposite yaw into the roll to keep the lens
    # pointed down the shaft while the bridges rotate around it.
    [4570, Vector4(0, .72, 0, 0)],
    [4890, Vector4.ZERO],
    [7050, Vector4(.77, 0, -.56, 0)],
    [7895, Vector4.ZERO],
    # Bring the nose up before the catch, then trim toward the ring centers.
    [10180, Vector4(0, -.70, 0, 0)],
    [10350, Vector4(0, -.70, 0, .94)],
    [10460, Vector4(0, 0, 0, .94)],
    [10810, Vector4(.13, 0, 0, .316)],
    [11005, Vector4(0, 0, 0, .316)],
    [11600, Vector4(-.13, 0, 0, .336)],
    [11710, Vector4(0, 0, 0, .336)],
    [13600, Vector4(0, 0, 0, .358)],
    # Turn through 180° with the lens near the horizon, brake and level out.
    [16400, Vector4(.408, 0, .70, .297)],
    [17010, Vector4(0, 0, 0, .245)],
    [18350, Vector4(0, 0, 0, .263)],
    [19695, Vector4(-.136, -.49, 0, .247)],
    [19805, Vector4(0, -.49, 0, .247)],
    [19849, Vector4(0, 0, 0, .247)],
    [20500, Vector4(0, 0, 0, .258)],
]


func sticks(t: int) -> Vector4:
    if t < 0 or t >= DURATION_MS:
        return Vector4.ZERO
    return EVENTS[Tape.segment(EVENTS, t)][1]


func advance(core: Object, first: int, stop: int) -> bool:
    return Tape.advance(core, EVENTS, DURATION_MS, first, stop)
