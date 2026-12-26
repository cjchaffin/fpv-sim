extends RefCounted
## An original scripted Acro flight from the Cooling tower pad. Stock five-inch
## quad with the default HD controller, Actual rates, calm air and a fresh pack.
## Timing is in milliseconds. No poses or velocities are assigned during flight.

const Tape := preload("res://lines/StickTape.gd")
const PAD := "cooling"
const DURATION_MS := 14750
const EVENTS := [
    [0, Vector4.ZERO],
    [400, Vector4(0, 0, .03, .91)],
    [500, Vector4(0, .45, 0, .91)],
    [588, Vector4(0, 0, 0, .91)],
    [3600, Vector4(0, -.45, 0, .91)],
    [3738, Vector4(0, 0, 0, .91)],
    [4300, Vector4(0, .45, 0, .91)],
    [4350, Vector4(0, 0, 0, .91)],
    [4500, Vector4.ZERO],
    [5700, Vector4(0, .55, 0, 0)],
    [6114, Vector4.ZERO],
    [12090, Vector4(0, -.68, 0, 0)],
    [12275, Vector4(0, 0, 0, .92)],
    [12885, Vector4(0, 0, 0, .325)],
    [13900, Vector4(0, 0, 0, .48)],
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
