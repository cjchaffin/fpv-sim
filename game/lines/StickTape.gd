extends RefCounted
## Each event is [first inclusive millisecond, normalized roll/pitch/yaw/throttle].
## The caller owns the virtual firmware, pad, view and replay clock.

const ARM_MS := 300
const MAX_BLOCK_MS := 20


static func segment(events: Array, tick: int) -> int:
    var i := 0
    while i + 1 < events.size() and events[i + 1][0] <= tick:
        i += 1
    return i


static func expand(events: Array, duration: int) -> Array[Vector4]:
    var result: Array[Vector4] = []
    result.resize(duration)
    for i in events.size():
        var stop: int = events[i+1][0] if i+1 < events.size() else duration
        for t in range(events[i][0], stop):
            result[t] = events[i][1]
    return result


static func advance(core: Object, events: Array, duration: int, first: int, stop: int) -> bool:
    # [first, stop) is exact even when a stick change falls inside a frame.
    # Only software input is active. Never read or reconfigure a physical radio.
    if first < 0 or first > duration or first > stop or not is_instance_valid(core):
        return false
    stop = mini(stop, duration)
    var before: Dictionary = core.telemetry()
    if not before.firmware or before.tick != first or before.drops != 0:
        return false
    var t := first
    var i := segment(events, first)
    while t < stop:
        var end := mini(stop, t + MAX_BLOCK_MS)
        if t < ARM_MS:
            end = mini(end, ARM_MS)
        if i + 1 < events.size():
            end = mini(end, events[i + 1][0])
        var dt := (end - t) * .001
        var d: Dictionary = core.sample(dt, false, events[i][1], t == ARM_MS)
        if not d.ok or d.armed != (t >= ARM_MS):
            return false
        core.tick(dt, d.sticks, d.armed, false)
        t = end
        if i + 1 < events.size() and t == events[i + 1][0]:
            i += 1
    var after: Dictionary = core.telemetry()
    return (after.firmware and after.tick == stop and after.drops == 0 and after.contacts == 0
            and (stop < 400 or after.armed) and after.p.is_finite() and after.v.is_finite())
