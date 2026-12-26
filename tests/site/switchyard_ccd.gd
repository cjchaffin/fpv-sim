extends SceneTree
## Read-only sweeps on the actual extension. Run via switchyard_check.py.
const Catalog := preload("res://catalog/Catalog.gd")
var core
var errors := 0
var sweeps := 0


func segment(label: String, a: Vector3, b: Vector3, radius: float, clear := true) -> void:
    for ends in [[a,b],[b,a]]:
        var hit: float = core.sweep(ends[0], ends[1], radius)
        sweeps += 1
        if (hit < 0.) != clear:
            errors += 1
            if errors < 15:
                print("Mismatch ", label, " wanted clear=", clear, " ", ends[0], " -> ", ends[1], " t=", hit)


func loop(centre: Vector3, direction: Vector3, radius: float) -> void:
    var a := centre - Vector3.UP*radius
    for step in range(1,129):
        var t := TAU*step/128.
        var b := centre + radius*(direction*sin(t)-Vector3.UP*cos(t))
        segment("portal power loop",a,b,.48)
        a = b


func curved_lines() -> void:
    loop(Vector3(-124,12.465,113.7),Vector3.BACK,6.2)
    loop(Vector3(-124,9.765,151),Vector3.BACK,5.8)
    loop(Vector3(-145,17.765,118),Vector3.RIGHT,6.55)
    # Complete the pylon dive with an eastward catch into the service gate.
    var origin := Vector3(-192,6.25,118)
    var previous := origin
    for i in range(1,65):
        var angle := PI*i/128.
        var p := origin + 3.12*(Vector3.RIGHT*(1.-cos(angle))-Vector3.UP*sin(angle))
        segment("tower exit",previous,p,.54)
        previous = p
    segment("low return",previous,Vector3(-124,3.13,118),.54)
    # Inside both trestles on a single low oval.
    var centre := Vector3(-124,1.73,124.4)
    previous = centre + Vector3.RIGHT*12.
    for i in range(1,129):
        var angle := TAU*i/128.
        var p := centre + Vector3(12.*cos(angle),0.,6.5*sin(angle))
        segment("trestle oval",previous,p,.53)
        previous = p


func gate_flight(pad: Array, firmware: bool) -> void:
    # Fly the selected spawn orientation through both actual gates. The
    # keyboard-like pitch pulse and throttle corrections only drive the
    # normal controller inputs. No transforms are injected after reset.
    var spec := Catalog.spec({})
    core.configure(spec)
    if firmware:
        var path := ProjectSettings.globalize_path("user://yard-check")
        DirAccess.make_dir_recursive_absolute(path)
        if not core.controller("open",path,int(spec.hd)).active:
            errors += 1
            print("Could not start the isolated virtual controller")
            return
    var spawn := Vector3(pad[2],pad[3]+maxf(spec.cg.y,0.),pad[4])
    core.reset(spawn,deg_to_rad(pad[5]))
    var hover: float = core.telemetry().hover
    if firmware:
        hover = clampf(.052+.945*hover,.08,.7)
    for i in 68:
        core.tick(.01,Vector4.ZERO,false,false)
    for i in 12:
        core.tick(.01,Vector4.ZERO,true,false)
    var pitch := 0.
    var power := hover+.144
    var aircraft: Dictionary = core.telemetry()
    for i in 900:
        pitch = lerpf(pitch,.39 if i>=23 and i<49 else 0.,1.-exp(-.36))
        if i==23:
            power = hover
        if i>=49 and (i-49)%10==0:
            var estimated_y: float = aircraft.p.y+.57*aircraft.v.y
            power = hover+(.144 if estimated_y<=1.85 else (.051 if estimated_y<2.36 else 0.))
        core.tick(.01,Vector4(0.,pitch,0.,power),true,false)
        aircraft = core.telemetry()
        if aircraft.contacts or aircraft.p.z>158.:
            break
    if aircraft.contacts or aircraft.drops or not aircraft.armed or aircraft.firmware!=firmware \
            or absf(aircraft.p.x+124.)>2.5 or aircraft.p.z<=158. or aircraft.p.y<.5 or aircraft.p.y>4.:
        errors += 1
    print("Gate flight ", "Betaflight" if firmware else "Acro", " exit ", aircraft.p,
          " speed ", aircraft.v.length(), " contacts ", aircraft.contacts)
    if firmware:
        core.controller("close","",0)


func check(filename: String) -> void:
    var file := FileAccess.open("res://"+filename, FileAccess.READ)
    if not file or file.get_buffer(4).get_string_from_ascii() != "KFP3":
        errors += 1
        return
    var data = JSON.parse_string(file.get_buffer(file.get_32()).get_string_from_utf8())
    core.clear_site()
    for i in file.get_32():
        file.get_buffer(file.get_32())
        var size := file.get_32()
        var count := file.get_32()
        var solid := file.get_32()
        var vertices := file.get_buffer(size*12).to_vector3_array()
        file.seek(file.get_position()+size*36)
        var indices := file.get_buffer(count*4).to_int32_array()
        if solid:
            core.surface(vertices,indices,solid)
    file.close()
    var total: int = core.bake()
    var before := sweeps
    for test in data.tests:
        var a := Vector3(test[1],test[2],test[3])
        var b := Vector3(test[4],test[5],test[6])
        segment(test[0],a,b,test[7],test[8])
    for pad in data.pads:
        var p := Vector3(pad[2],pad[3],pad[4])
        segment(pad[1],p,p+Vector3.UP*1.45,.064)
        if pad[0]=="switchyard" and filename in ["yard-198604.site","combined.site"]:
            gate_flight(pad,true)
            gate_flight(pad,false)
    curved_lines()
    if total < 36000 or sweeps == before:
        errors += 1
    print(filename, " | ", total, " solid | ", sweeps-before, " sweeps | ", errors, " cumulative errors")


func _initialize() -> void:
    var files := OS.get_cmdline_user_args()
    core = ClassDB.instantiate("KilnCore")
    for filename in files:
        check(filename)
    if not files.is_empty() and errors == 0:
        print("SWITCHYARD PASS ",sweeps," bidirectional segment tests")
        quit()
    else:
        quit(1)
