extends SceneTree
## Run via cooling_check.py. Use the shipping mesh and sphere sweeper.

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
    test_arcs()
    if reverse < 13 or solids < 50000:
        failures += 1
    print(path, " ", solids, " solid ", meta.tests.size(), " probes ", reverse, " reverse ",
          meta.pads.size(), " pads, 388 curved line segments, ", failures, " cumulative failures")


func _initialize() -> void:
    core = ClassDB.instantiate("KilnCore")
    for arg in OS.get_cmdline_user_args():
        check(arg)
    if failures == 0 and OS.get_cmdline_user_args().size() > 0:
        print("COOLING PASS")
    quit(1 if failures else 0)
