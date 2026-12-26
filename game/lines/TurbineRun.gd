extends RefCounted
## Launch from the turbine apron, thread both doors beneath the suspended
## hoist, then power-loop the north pipe rack and recover over the fire road.
## Stock HD and Actual rates. The recording contains only normalized sticks.

const Tape := preload("res://lines/StickTape.gd")
const PAD := "apron"
const DURATION_MS := 15200
const EVENTS := [
    [0, Vector4.ZERO],
    [400, Vector4(0, 0, 0, .4)],
    [680, Vector4(0, .5, 0, .33)],
    [860, Vector4(0, 0, 0, .255)],
    [2050, Vector4(0, 0, 0, .313)],
    [3800, Vector4(0, 0, 0, .364)],
    [5450, Vector4(0, 0, 0, .410)],
    [9000, Vector4(0, -.8, 0, .410)],
    [9080, Vector4(0, -.8, 0, .92)],
    [9245, Vector4(0, 0, 0, .92)],
    [9620, Vector4.ZERO],
    [10100, Vector4(0, -.75, 0, 0)],
    [10685, Vector4.ZERO],
    [12060, Vector4(0, -.68, 0, 0)],
    [12205, Vector4(0, 0, 0, .86)],
    [12520, Vector4(0, 0, 0, .335)],
    [13500, Vector4(0, 0, 0, .402)],
    [14300, Vector4(0, -.46, 0, .358)],
    [14386, Vector4(0, 0, 0, .321)],
]


static func sticks(t: int) -> Vector4:
    if t < 0 or t >= DURATION_MS:
        return Vector4.ZERO
    return EVENTS[Tape.segment(EVENTS,t)][1]


static func arm_edge(t: int) -> bool:
    return t == Tape.ARM_MS


static func samples() -> Array[Vector4]:
    return Tape.expand(EVENTS, DURATION_MS)


static func advance(core: Object, from_tick: int, to_tick: int) -> bool:
    return Tape.advance(core, EVENTS, DURATION_MS, from_tick, to_tick)
