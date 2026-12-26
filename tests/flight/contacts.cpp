// Run via contacts.py. The generated Collision.hpp is an observed scratch copy.
// No Godot runtime, renderer, USB adapter, profile or Configurator is involved.
#include "flight/Flight.hpp"
#include "bf_flight.h"
#include <cstring>
#include <exception>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>

using flight::Vec3;

// One raw pass per solver-selected hit, including support and corrections
// with no positive approach speed. A solver can do up to five passes per tick.
struct Observer {
    double floor{}, peak{};
    int raw{}, supports{}, impulses{}, rims{};
    void hit(Vec3 normal, Vec3 point, double approach) {
        ++raw;
        if (normal.y > .99999 && std::abs(point.y-floor) < .002) ++supports;
        if (approach > 0) ++impulses;
        peak = std::max(peak, approach);
    }
    bool floorOnly() const { return raw == supports && rims == 0; }
} observer;

#include "Collision.hpp"
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

static void require(bool ok, const char *reason) {
    if (!ok) throw std::runtime_error(reason);
}

#ifdef KILN_BF_SHA256
// The pinned Practice build uses the host's single-owner loader. It verifies
// the image again, the full export table, ABI and bf_can_reload() == 1.
#include "ControllerModule.hpp"
using Controller = kiln::ControllerModule;
#else
template<class Function>
static Function exported(HMODULE dll, const char *name) {
    const auto address = GetProcAddress(dll, name);
    require(address != nullptr, "required controller entry point missing");
    Function result{};
    static_assert(sizeof result == sizeof address);
    std::memcpy(&result, &address, sizeof result);
    return result;
}

static HMODULE loadController() {
    wchar_t path[32768];
    const DWORD n = GetFullPathNameW(L"bf_flight.dll", 32768, path, nullptr);
    require(n > 0 && n < 32768, "cannot resolve local controller");
    HMODULE dll = LoadLibraryExW(path, nullptr, LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_SYSTEM32);
    require(dll != nullptr, "cannot load verified scratch controller");
    return dll;
}

// Older controllers do not support terminal cleanup. Leave the single
// verified module resident until the process exits, even on a failed test.
struct Controller {
    const HMODULE dll = loadController();
    decltype(&::bf_open) bf_open = exported<decltype(bf_open)>(dll, "bf_open");
    decltype(&::bf_close) bf_close = exported<decltype(bf_close)>(dll, "bf_close");
    decltype(&::bf_port) bf_port = exported<decltype(bf_port)>(dll, "bf_port");
    decltype(&::bf_step) bf_step = exported<decltype(bf_step)>(dll, "bf_step");
    decltype(&::bf_reset) bf_reset = exported<decltype(bf_reset)>(dll, "bf_reset");
    decltype(&::bf_abi) bf_abi = exported<decltype(bf_abi)>(dll, "bf_abi");
    Controller() { require(bf_abi() == BF_ABI, "virtual controller ABI"); }
    Controller(const Controller&) = delete;
    Controller& operator=(const Controller&) = delete;
};
#endif

struct DemoSession {
    const Controller& fc;
    explicit DemoSession(const Controller& controller) : fc(controller) {
        require(fc.bf_open(":demo:", 1) == BF_OK, "virtual HD controller");
        if (fc.bf_port() != 0 || fc.bf_reset() != BF_OK || fc.bf_port() != 0) {
            fc.bf_close();
            throw std::runtime_error("isolated demo power cycle");
        }
    }
    ~DemoSession() { fc.bf_close(); }
    DemoSession(const DemoSession&) = delete;
    DemoSession& operator=(const DemoSession&) = delete;
};

static flight::Config stock() {
    flight::Config c;
    std::ifstream in("spec.txt");
    auto vec = [&](Vec3& v) { in >> v.x >> v.y >> v.z; };
    in >> c.massKg;
    vec(c.cg); vec(c.inertia); vec(c.dragArea);
    in >> c.wheelbaseM >> c.kv >> c.propInches >> c.pitchInches >> c.blades >> c.cells
       >> c.capacityMah >> c.resistanceOhm >> c.escAmps >> c.windingOhm
       >> c.rotorInertia >> c.avionicsWatts;
    require(!!in && c.massKg == .67, "stock physics fixture");
    return c;
}

static void loadGeometry(kiln::World& world, const std::string& prefix, int triangles) {
    std::ifstream in(prefix + "solids.bin", std::ios::binary);
    float a[9];
    world.reserve(triangles);
    while (in.read(reinterpret_cast<char*>(a), sizeof a)) {
        world.add({a[0],a[1],a[2]}, {a[3],a[4],a[5]}, {a[6],a[7],a[8]});
    }
    require(in.eof() && !in.gcount() && world.bake() == triangles, "collision geometry");
}

// A glancing contact must be visible even when the host's >1 m/s impact
// counter stays zero. Use the same solver, a single panel and a spinning FR.
static void negativeControl(const flight::Config& config) {
    kiln::World world;
    flight::Model craft(config);
    auto& s = craft.state;
    const Vec3 hub = craft.motorLocation(1)-config.cg;
    s.rpm.fill(10800);
    s.velocity.x = .70;
    const double x = hub.x + .0127*config.propInches + .0003;
    const Vec3 p{x,hub.y-.05,hub.z-.05}, q{x,hub.y+.05,hub.z+.05};
    world.add(p,{x,q.y,p.z},q);
    world.add(p,q,{x,p.y,q.z});
    require(world.bake() == 2, "panel geometry");
    s.position = s.velocity*flight::dt;
    observer = {};
    const double speed = world.resolve(craft,{},{});
    std::cout << "panel peak=" << speed << " raw=" << observer.raw << " rim_passes=" << observer.rims
              << " hard=" << (speed>1.) << " rpm_fr=10800->" << s.rpm[1] << '\n';
    require(speed > .69 && speed <= 1 && observer.raw > 0 && observer.rims > 0
            && !observer.floorOnly() && s.rpm[1] < 10800, "missed low-speed panel contact");
}

// The Python driver emits this immutable plan from ROUTES, independently
// of the per-site replay files. A renamed or reordered trace must fail even
// when its site, stick values and endpoint still match each other.
struct Line {
    const char *site, *id;
    int duration;
};
static constexpr Line plan[] = {
#include "RoutePlan.inc"
};

struct Event {
    int start;
    float roll, pitch, yaw, throttle;
};

static void put(float (&a)[3], Vec3 v) {
    a[0]=float(v.x); a[1]=float(v.y); a[2]=float(v.z);
}

// Match Firmware.inc's sensor boundary and KilnCore's order of operations.
// StickTape has no nonzero input before arm. Its software gate arms at 300 ms.
static void tick(const Controller& fc, const kiln::World& world, flight::Model& m,
                 const Event& e, std::ostream* trace) {
    auto& s = m.state;
    bf_input in{};
    in.arm = s.tick >= 300;
    in.roll=e.roll; in.pitch=e.pitch; in.yaw=e.yaw; in.throttle=e.throttle;
    put(in.gyro_dps,m.ratesDps()); put(in.accel,s.specificForce);
    put(in.position,s.position); put(in.velocity,s.velocity);
    in.attitude[0]=float(s.attitude.x); in.attitude[1]=float(s.attitude.y);
    in.attitude[2]=float(s.attitude.z); in.attitude[3]=float(s.attitude.w);
    for (int i=0; i<4; ++i) in.rpm[i]=float(s.rpm[i]);
    in.volts=float(s.voltage); in.open_volts=float(m.openCircuit());
    in.amps=float(s.current); in.mah=float(s.usedMah); in.cells=m.config.cells;
    bf_output out{};
    require(fc.bf_step(&in,&out) == BF_OK, "controller tick");
    if (trace) {
        // Raw Win64 ABI in plan order. The 30 input and 17 output scalars
        // are four bytes each, without inter-field or trailing padding.
        static_assert(sizeof(bf_input)==120 && sizeof(bf_output)==68);
        trace->write(reinterpret_cast<const char*>(&in), sizeof in);
        trace->write(reinterpret_cast<const char*>(&out), sizeof out);
        require(!!*trace, "controller trace write");
    }
    flight::Controls cmd{};
    cmd.armed = out.armed && in.arm && !out.failsafe;
    require(s.tick < 400 || cmd.armed, "unexpected disarm");
    m.config.propsOut = out.props_out != 0;
    flight::Motors drives{};
    for (int i=0; i<4; ++i) drives[i]=cmd.armed ? out.motor[i] : 0.;
    const auto start = s.position;
    const auto before = s.attitude;
    flight::Environment air{};
    air.heightAboveSurface = world.height(start,.65);
    m.step(cmd,air,&drives);
    world.resolve(m,start,before);
}

static void replay(std::istream& in, const kiln::World& world, const flight::Config& c,
                   const Line& line, const Controller& fc, std::ostream* trace) {
    std::string name;
    int duration{}, count{};
    float x{}, y{}, z{};
    double yaw{};
    Vec3 expected;
    in >> name >> duration >> x >> y >> z >> yaw >> expected.x >> expected.y >> expected.z >> count;
    require(!!in && duration>400 && duration<=180000 && count>=2 && count<=duration, "route header");
    require(name == line.id && duration == line.duration, "wrong route identity");
    std::vector<Event> events(count);
    for (auto& e: events) {
        in >> e.start >> e.roll >> e.pitch >> e.yaw >> e.throttle;
        require(!!in && std::abs(e.roll)<=1 && std::abs(e.pitch)<=1 && std::abs(e.yaw)<=1
                && e.throttle>=0 && e.throttle<=1, "stick events");
    }
    const auto& idle = events.front();
    require(idle.start==0 && idle.roll==0 && idle.pitch==0 && idle.yaw==0 && idle.throttle==0
            && events[1].start==400, "pre-arm events");
    for (int i=1; i<count; ++i) {
        require(events[i].start>events[i-1].start && events[i].start<duration, "stick order");
    }
    const DemoSession session(fc);
    flight::Model m(c);
    const Vec3 launch{x,float(y+float(c.cg.y)),z};
    observer = {};
    observer.floor = y-world.height({x,y,z},.5);
    require(std::abs(observer.floor-(y-.072)) < .001, "pad floor mismatch");
    m.reset(launch,yaw*flight::degToRad);
    int first=-1, last=-1, clear=-1, afterClear=0, contactTicks=0;
    double maxTravel=0.;
    std::size_t index=0;
    const auto& s=m.state;
    for (int t=0; t<duration; ++t) {
        if (index+1<events.size() && t==events[index+1].start) ++index;
        const int prior=observer.raw;
        tick(fc,world,m,events[index],trace);
        if (observer.raw != prior) {
            if (first < 0) first=t+1;
            last=t+1;
            ++contactTicks;
            maxTravel=std::max(maxTravel,std::hypot(s.position.x-launch.x,s.position.z-launch.z));
            if (clear >= 0) afterClear+=observer.raw-prior;
        }
        if (clear < 0 && t>=400 && s.position.y>launch.y+.010) clear=t+1;
    }
    const double error=(s.position-expected).length();
    std::cout << name << " ticks=" << s.tick << " events=" << count << " start=(" << launch.x << ',' << launch.y << ',' << launch.z
              << ") end=(" << std::setprecision(std::numeric_limits<double>::max_digits10)
              << s.position.x << ',' << s.position.y << ',' << s.position.z
              << ") error_mm=" << std::setprecision(10) << error*1000
              << "\n  raw=" << observer.raw << " floor=" << observer.supports << " impulse=" << observer.impulses
              << " contact_ticks=" << contactTicks << " first=" << first << " last=" << last << " clear=" << clear
              << " after_clear=" << afterClear << " rim_passes=" << observer.rims
              << " peak_mps=" << observer.peak << " travel_mm=" << maxTravel*1000 << '\n';
    require(index+1 == events.size(), "unplayed stick events");
    require(first>0 && first<300 && last>=400 && last<clear && clear<=duration && afterClear==0,
            "unexpected contact timing");
    require(observer.floorOnly() && observer.peak<=1 && maxTravel<.001, "contact beyond launch support");
    require(s.tick==std::uint64_t(duration) && error<=.0002 && fc.bf_port()==0, "route endpoint or isolation");
}

static void checkRoutes(int argc, char** argv, const flight::Config& c, const Controller& fc) {
    const bool capture = std::strcmp(argv[1], "--trace") == 0;
    std::ofstream trace;
    if (capture) {
        require(argc>2, "missing locations for trace");
        trace.open("controller.bin", std::ios::binary);
        require(!!trace, "open controller trace");
    }
    std::set<std::string> seen;
    for (int i=capture ? 2 : 1; i<argc; ++i) {
        const std::string prefix=std::string(argv[i]) + "/";
        std::ifstream in(prefix + "routes.txt");
        int triangles{}, routes{};
        std::string site;
        in >> site >> triangles >> routes;
        std::vector<const Line*> schedule;
        for (const auto& line: plan) if (site == line.site) schedule.push_back(&line);
        require(!!in && site==argv[i] && seen.insert(site).second && triangles>0 && triangles<=1000000
                && routes>0 && routes<=32 && std::size_t(routes)==schedule.size(), "site header");
        std::cout << argv[i] << " triangles=" << triangles << " routes=" << routes << '\n';
        kiln::World world;
        loadGeometry(world,prefix,triangles);
        for (const Line* line: schedule) replay(in,world,c,*line,fc,capture ? &trace : nullptr);
        in >> std::ws;
        require(in.eof(), "extra route data");
    }
    if (capture) {
        trace.close();
        require(!!trace, "finish controller trace");
    }
}

int main(int argc, char** argv) {
    try {
        std::cout << std::setprecision(10);
        const auto c=stock();
        negativeControl(c);
        require(argc>1, "expected location names from contacts.py");
        Controller fc;
#ifdef KILN_BF_SHA256
        if (fc.acquire() != BF_OK) throw std::runtime_error(fc.reason());
        std::exception_ptr failure;
        try {
            checkRoutes(argc,argv,c,fc);
        } catch (...) {
            failure = std::current_exception();
        }
        // All demo sessions have ended, even on a failed route. On this
        // thread release() calls bf_close then bf_shutdown and unloads only
        // after BF_OK. Do not call back into the controller after release.
        if (fc.release() != BF_OK) throw std::runtime_error(fc.reason());
        std::cout << "Practice controller shutdown and release complete\n";
        if (failure) std::rethrow_exception(failure);
#else
        checkRoutes(argc,argv,c,fc);
        std::cout << "Legacy controller retained until process exit\n";
#endif
        std::cout << "PASS launch support and airborne contact checks\n";
    } catch (const std::exception& error) {
        std::cerr << "FAIL " << error.what() << '\n';
        return 1;
    }
}
