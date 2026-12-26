extends SceneTree
## Run via cooling_check.py. Use the shipping mesh and sphere sweeper.

const Parts := preload("res://catalog/Catalog.gd")
const Dive := preload("res://lines/CoolingDive.gd")
const Hall := preload("res://lines/TurbineRun.gd")
var failures = 0
var core


static func point(values: Array, offset: int) -> Vector3:
    return Vector3(values[offset], values[offset+1], values[offset+2])


func check_segment(label: String, start: Vector3, end: Vector3, radius: float, clear: bool) -> void:
    var hit: float = core.sweep(start, end, radius)
    if (hit < 0.0) != clear:
        failures += 1
        print(label, " expected clear=", clear, ", t=", hit,
               ", position=", start.lerp(end, clampf(hit, 0.0, 1.0)))


func clearance(start: Vector3, end: Vector3, minimum: float) -> float:
    var lo := minimum
    var hi := 8.
    for iteration in 14:
        var mid := (lo + hi) * 0.5
        if core.sweep(start, end, mid) < 0:
            lo = mid
        else:
            hi = mid
    return lo


func test_arcs() -> void:
    # Enter a quarter arc from the centre bore. Catch in all four directions
    # through the actual post grid and the converging V supports.
    var centre := Vector3(-44, 15.5, -155)
    var prior := centre
    for axis in [Vector3.BACK, Vector3.FORWARD, Vector3.LEFT, Vector3.RIGHT]:
        prior = centre
        for i in range(1, 65):
            var angle := PI*.5*i/64.
            var p: Vector3 = centre + 12.0 * (axis * (1.0 - cos(angle)) - Vector3.UP * sin(angle))
            check_segment("dive catch", prior, p, .48, true)
            prior = p
        check_segment("intake exit", prior, prior + 33.0*axis, .48, true)
    # One complete vertical circle under and back around the large manifold.
    centre = Vector3(33., 7.9, -139.4)
    prior = centre + Vector3.DOWN * 4.8
    for i in range(1, 129):
        var angle := TAU*i/128.
        var p: Vector3 = centre + 4.8 * (Vector3.DOWN * cos(angle) + Vector3.FORWARD * sin(angle))
        check_segment("manifold loop", prior, p, .42, true)
        prior = p


func fly(start: Vector3, yaw: float, attempt: int, prior: Array, line) -> Array:
    core.reset(start, yaw)
    var previous := start
    var top := start.y
    var bottom := 999.
    var drop_speed := 0.
    var entry := Vector3.ZERO
    var exit := Vector3.ZERO
    var states := []
    var first_change := 0
    var largest_delta := 0.
    var hall_levels := []
    var rack_levels := []
    var samples: Array[Vector4] = line.samples()
    if (samples.size() != line.DURATION_MS or line.sticks(-1) != Vector4.ZERO
            or line.sticks(samples.size()) != Vector4.ZERO):
        failures += 1
        return []
    for t in line.DURATION_MS:
        if (samples[t] != line.sticks(t) or line.arm_edge(t) != (t == 300)
                or not samples[t].is_finite()
                or samples[t].clamp(Vector4(-1,-1,-1,0), Vector4.ONE) != samples[t]):
            failures += 1
            return []
        var d: Dictionary = core.sample(.001, false, samples[t], line.arm_edge(t))
        core.tick(.001, d.sticks, d.armed, false)
        var s: Dictionary = core.telemetry()
        if (not d.ok or not s.firmware or (t >= 400 and not s.armed) or s.tick != t+1
                or not s.p.is_finite() or not s.v.is_finite() or s.contacts > 0 or s.drops > 0):
            print(line.PAD, " flight interrupted ", t, " ", s)
            failures += 1
            return []
        if t >= 1000 and core.sweep(previous, s.p, .64) >= 0:
            print(line.PAD, " route below clearance ", t, " ", s.p)
            failures += 1
            return []
        if previous.y > 95.16 and s.p.y <= 95.16:
            entry = s.p
        if previous.z > -189.0 and s.p.z <= -189.0:
            exit = s.p
        for z in [32., 7.2, -32.]:
            if previous.z > z and s.p.z <= z:
                hall_levels.append(s.p.y)
        if (previous.z > -55.58) != (s.p.z > -55.58):
            rack_levels.append(s.p.y)
        top = maxf(top, s.p.y)
        drop_speed = maxf(drop_speed, -s.v.y)
        if t > 9000:
            bottom = minf(bottom, s.p.y)
        var state := [s.p, s.v, s.q, s.rates, s.rpm, s.motor, s.volts, s.amps, s.soc, s.mah]
        if t < prior.size():
            largest_delta = maxf(largest_delta, s.p.distance_to(prior[t][0]))
            if first_change == 0 and state != prior[t]:
                first_change = t + 1
                print("First change ", first_change, " previous motors ", prior[t][5], " now ", s.motor)
        states.append(state)
        previous = s.p
    var delta: float = previous.distance_to(prior.back()[0]) if not prior.is_empty() else 0.
    if first_change != 0:
        failures += 1
    if line == Dive:
        var radial := Vector2(entry.x + 44., entry.z + 155.).length()
        if (top < 115.0 or radial > 15.0 or drop_speed < 25.0 or bottom < 1.8
                or exit.y < 2.3 or exit.y > 6.5 or previous.z > -200.):
            failures += 1
        print("NORTH FLIGHT ", attempt, " peak m ", top, " entry ", entry, " descent m/s ", drop_speed,
              " low m ", bottom, " exit ", exit, " end ", previous, " largest delta m ", largest_delta,
              " end delta m ", delta, " first changed tick ", first_change)
    else:
        if (hall_levels.size() != 3 or hall_levels.max() >= 5.6 or hall_levels.min() < 1.5
                or rack_levels.size() != 3 or rack_levels[0] >= 6. or rack_levels[1] <= 10.
                or rack_levels[2] >= 6. or previous.z > -82.5 or previous.y < 2.
                or absf(states.back()[1].y) > 2.):
            failures += 1
        print("HALL FLIGHT ", attempt, " peak m ", top, " hall ", hall_levels, " rack ", rack_levels,
              " end ", previous, " largest delta m ", largest_delta, " end delta m ", delta,
              " first changed tick ", first_change)
    return states


func test_line(pad: Array, line) -> void:
    var spec := Parts.spec({})
    core.configure(spec)
    var profile := ProjectSettings.globalize_path("user://"+line.PAD)
    var fc: Dictionary = core.controller("open", profile, int(spec.hd))
    if not fc.active or not fc.ok or fc.port != 0 or fc.clients != 0:
        failures += 1
        return
    var start := point(pad,2) + Vector3.UP*maxf(0.,spec.cg.y)
    var prior := []
    for attempt in 3:
        prior = fly(start, deg_to_rad(pad[5]), attempt, prior, line)
        if prior.is_empty():
            break
    if not prior.is_empty():
        for fps in [30,60,120,144,0]:
            core.reset(start, deg_to_rad(pad[5]))
            var from_tick := 0
            var frame := 0
            var max_delta := 0.
            var jitter := [3,0,7,17,5,179,13,15,41,11,238,4,9]
            if line.advance(core,1,2) or line.advance(core,-1,0) or line.advance(core,0,-1):
                failures += 1
            while from_tick < line.DURATION_MS:
                frame += 1
                var to_tick: int = (floori(frame*1000.0/fps) if fps > 0
                                    else from_tick + jitter[frame % jitter.size()])
                if not line.advance(core, from_tick, to_tick):
                    print("Demo stopped at ", from_tick)
                    failures += 1
                    break
                from_tick = mini(to_tick, line.DURATION_MS)
                if from_tick > 0:
                    var pose: Vector3 = core.telemetry().p
                    max_delta = maxf(max_delta, pose.distance_to(prior[from_tick-1][0]))
            if max_delta != 0.:
                failures += 1
            print(line.PAD, " demo ", str(fps)+" Hz" if fps else "irregular",
                  ", maximum difference from warm path in m ", max_delta)
    core.controller("close", "", 0)


func check(path: String) -> void:
    var f = FileAccess.open("res://"+path, FileAccess.READ)
    assert(f and f.get_buffer(4).get_string_from_ascii() == "KFP3")
    var meta = JSON.parse_string(f.get_buffer(f.get_32()).get_string_from_utf8())
    core.clear_site()
    var batches = f.get_32()
    for i in batches:
        f.get_buffer(f.get_32()) # Material key.
        var n = f.get_32()
        var count = f.get_32()
        var solid = f.get_32()
        var pos = f.get_buffer(n*12).to_vector3_array()
        f.seek(f.get_position()+n*36)
        var idx = f.get_buffer(count*4).to_int32_array()
        if solid > 0:
            core.surface(pos, idx, solid)
    f.close()
    var solids = core.bake()
    var reverse = 0
    for test in meta.tests:
        var a := point(test, 1)
        var b := point(test, 4)
        check_segment(test[0], a, b, test[7], test[8])
        if test[0].begins_with("north "):
            reverse += 1
            check_segment(test[0]+" reverse", b, a, test[7], test[8])
            if path == "north-198604.site" and test[8]:
                print("  ", test[0], " clearance radius ", clearance(a,b,test[7]))
    for pad in meta.pads:
        var q := point(pad, 2)
        check_segment(pad[1], q, q + Vector3.UP*1.45, .064, true)
    if path == "combined.site":
        var lines := [Hall, Dive] if "--hall-first" in OS.get_cmdline_user_args() else [Dive, Hall]
        for line in lines:
            for pad in meta.pads:
                if pad[0] == line.PAD:
                    test_line(pad, line)
    test_arcs()
    if reverse < 13 or solids < 50000:
        failures += 1
    print(path, " ", solids, " solid ", meta.tests.size(), " probes ", reverse, " reverse ",
          meta.pads.size(), " pads, 388 curved line segments, ", failures, " cumulative failures")


func _initialize() -> void:
    core = ClassDB.instantiate("KilnCore")
    for arg in OS.get_cmdline_user_args():
        if arg != "--hall-first":
            check(arg)
    if failures == 0 and OS.get_cmdline_user_args().size() > 0:
        print("COOLING PASS")
    quit(1 if failures else 0)
