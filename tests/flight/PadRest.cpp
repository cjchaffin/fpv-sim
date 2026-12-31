// Standalone MSVC test. Uses the same 1 kHz step, surface query and contact
// solver as KilnCore. No editor, controller service, hardware or pilot data.
#include "flight/PadRest.hpp"
#include "world/Collision.hpp"
#include <iostream>
#include <string>
#include <iomanip>
#include <stdexcept>

namespace {
using namespace flight;

// Numeric fixtures from the stock K5 and three proposed airframes.
Config stock() {
    Config c{};
    c.cg={0,0.005422986578196287,0.0017537312814965844};
    c.inertia={0.002046846318989992,0.002941739046946168,0.0016493293223902583};
    c.dragArea={0.012000000104308128,0.036000002175569534,0.008999999612569809};
    c.rotorInertia=5.500152899999999e-6;
    return c;
}
Config light() {
    auto c=stock();
    c.massKg=.863;
    c.cg={0,.01085268706083298,-.00443381490185857};
    c.inertia={.00256157852709293,.00329571799375117,.00169672933407128};
    c.dragArea={.01295999996364117,.03536999598145485,.0118000004440546};
    c.wheelbaseM=.215;c.resistanceOhm=.025;c.escAmps=35;c.avionicsWatts=8.35;
    return c;
}
Config fourS() {
    auto c=light();
    c.massKg=.81870000000000009;
    c.cg={0,.00974196381866932,-.00511061726137996};
    c.inertia={.00237790867686272,.00306840357370675,.00152762385550886};
    c.dragArea={.01253999955952168,.03523999825119972,.01157999970018864};
    c.kv=2020;c.rotorInertia=.0000049006375;c.windingOhm=.151;
    c.cells=4;c.capacityMah=1500;c.resistanceOhm=.018;c.escAmps=45;
    c.propInches=5.;c.blades=3;
    return c;
}
Config longProp() {
    // Loaded Braced 235, 2020 KV, bi5240, 4S 1500 mAh, 35 A.
    auto c=fourS();
    c.massKg=.89059999999999995;
    c.cg={0,.00728250760585070,-.00464583979919553};
    c.inertia={.00285267457365990,.00385294086299837,.00194313167594373};
    c.dragArea={.01453999988734722,.04323999583721161,.01308000087738037};
    c.wheelbaseM=.235;
    c.rotorInertia=.00000477708936;
    c.blades=2;
    c.propInches=5.2;
    c.pitchInches=4.;
    return c;
}

int checks = 0;
void require(bool condition, const char* why) {
    ++checks;
    if (!condition) throw std::runtime_error(why);
}
bool same(Vec3 a, Vec3 b) { return a.x == b.x && a.y == b.y && a.z == b.z; }
bool same(Quat a, Quat b) {
    return a.w == b.w && a.x == b.x && a.y == b.y && a.z == b.z;
}
bool identical(const State& a,const State& b) {
    return same(a.position,b.position) && same(a.velocity,b.velocity) &&
        same(a.omega,b.omega) && same(a.attitude,b.attitude) &&
        same(a.specificForce,b.specificForce) && same(a.targetDps,b.targetDps) &&
        a.motor == b.motor && a.rpm == b.rpm && a.thrustN == b.thrustN &&
        a.phaseA == b.phaseA && a.voltage == b.voltage && a.current == b.current &&
        a.usedMah == b.usedMah && a.soc == b.soc && a.tick == b.tick &&
        a.wash == b.wash && a.groundGain == b.groundGain && a.saturated == b.saturated &&
        a.duty == b.duty && a.motorC == b.motorC && same(a.integral,b.integral) &&
        same(a.previousRates,b.previousRates) && same(a.filteredSlope,b.filteredSlope) &&
        a.polarization == b.polarization && a.yawDemand == b.yawDemand;
}

kiln::World slab(double slope=0., double halfWidth=5., double floorY=0.) {
    kiln::World w;
    const double x = halfWidth;
    Vec3 a{-x,floorY-x*slope,-x}, b{-x,floorY-x*slope,x};
    Vec3 c{x,floorY+x*slope,x}, d{x,floorY+x*slope,-x};
    w.add(a,b,c);
    w.add(a,c,d);
    require(w.bake() == 2, "test pad");
    return w;
}
struct Trial {
    Model model;
    kiln::PadRest rest;
    Environment air{};
    double scale=1.;
    explicit Trial(Config config, bool onPad=true, double yaw=0., double lift=0.) : model(config) {
        model.reset({0,.072 + std::max(0.,config.cg.y) + lift,0},yaw);
        rest.reset(onPad);
    }
    double step(const kiln::World& w, Controls rc={}, bool request=false,
                const Motors* external=nullptr) {
        auto& s = model.state;
        const auto p = s.position;
        const auto q = s.attitude;
        air.heightAboveSurface = w.height(p,.65);
        rest.beforeStep(model,air,request || rc.armed);
        model.step(rc,air,external);
        const double impact = w.resolve(model,p,q,scale);
        rest.afterStep(model,w,impact);
        return impact;
    }
};
double drift(const State& s) { return 1000.*std::hypot(s.position.x,s.position.z); }

void minute(const kiln::World& pad, Config c, const char* name, bool expectRest=true) {
    Trial raw(c,false), trial(c);
    auto& s = trial.model.state;
    const auto& original = raw.model.state;
    Vec3 anchor{};
    Quat orientation{};
    unsigned lock = 0;
    double atOne = 0.;
    for (unsigned t = 1; t <= 60000; ++t) {
        raw.step(pad);
        const double impact = trial.step(pad);
        require(!raw.rest.enabled(), "unrequested hold");
        require(s.tick == t && s.soc == original.soc && s.usedMah == original.usedMah &&
                s.current == original.current && s.voltage == original.voltage, "time or pack changed");
        if (!lock && trial.rest.resting()) {
            require(expectRest, "captured an unstable setup");
            lock = t;
            anchor = s.position;
            orientation = s.attitude;
            require(t >= 500 && same(anchor,original.position) && same(orientation,original.attitude),
                    "early capture or snapped to home");
        }
        if (!lock) require(identical(s,original), "changed initial settling");
        else {
            require(trial.rest.resting() && impact > 0 && impact < .035, "lost stable support");
            require(same(anchor,s.position) && same(orientation,s.attitude), "pose creep");
            require(same(s.velocity,{}) && same(s.omega,{}) && s.rpm == Motors{} &&
                    s.motor == Motors{}, "motion or motor at rest");
            require(same(s.previousRates,{}) && s.yawDemand==0., "stale rate at capture");
            require((s.attitude.rotate(s.specificForce)-Vec3{0,gravity,0}).length() < 1e-10,
                    "IMU should report one g");
        }
        if (t == 1000) atOne = drift(s);
    }
    if (expectRest)
        require(lock && lock <= 1000 && atOne == drift(s) && drift(s) < 3., "60 s stability");
    else
        require(!lock && !trial.rest.enabled() && identical(s,original), "unsafe shape changed");
    require(s.usedMah > 0 && s.soc < 1., "avionics stopped");
    std::cout << name << " captured_ms=" << lock << " raw_mm=" << drift(original)
              << " rested_mm=" << drift(s) << " after_1s_mm=" << drift(s)-atOne
              << " used_mAh=" << s.usedMah << '\n';
}

Trial waiting(const kiln::World& pad, Config cfg, double yaw=0.) {
    Trial a(cfg,true,yaw);
    for (int t=0;t<1100;++t) a.step(pad);
    require(a.rest.resting(), "could not prepare waiting craft");
    return a;
}

// A wake tick must equal a plain solver step on the *same* current state.
// A divergent branch cannot hide behind a tolerance on the final position.
void compareWake(Trial a, const kiln::World& w, Controls rc={}, bool arm=false,
                 const Motors* external=nullptr) {
    Trial b = a;
    b.rest.reset();
    for (int t=0;t<80;++t) {
        double hit=a.step(w,rc,arm,external);
        require(hit == b.step(w,rc,arm,external) && identical(a.model.state,b.model.state),
                "wake changed physics");
        require(!a.rest.enabled(), "rest did not retire on wake");
    }
}
void disturbance(const kiln::World& pad,Config c) {
    const Trial ready = waiting(pad,c,.79);
    auto a = ready;
    // Arming on the very first resting tick must not differentiate a
    // stale rotation rate or produce a residual yaw demand.
    Trial first(c,true,.79);
    while (!first.rest.resting() && first.model.state.tick<1100) first.step(pad);
    require(first.rest.resting(), "did not reach first held tick");
    first.step(pad,{0,0,0,.45,true});
    require(same(first.model.state.filteredSlope,{}) && first.model.state.yawDemand==0.,
            "derivative kick on first armed tick");

    // A vertical plate appears 0.5 mm inside the body. Even a zero-speed
    // correction against this obstacle must be retained.
    const auto& s = ready.model.state;
    const auto local=Vec3{0,.008,0}-c.cg;
    const auto edge=s.position+s.attitude.rotate(local+Vec3{.0725,0,0});
    auto obstruction=pad;
    obstruction.add(edge+s.attitude.rotate({0,-.003,-.003}),
                    edge+s.attitude.rotate({0,.003,-.003}),
                    edge+s.attitude.rotate({0,0,.003}));
    obstruction.bake();
    compareWake(ready,obstruction);
    compareWake(a,pad,{},true); // FC not yet armed
    Controls rc{0,0,0,.67,true};
    compareWake(a,pad,rc);
    const Motors mixed{.52,.55,.53,.54};
    compareWake(a,pad,rc,true,&mixed);
    a.step(pad,rc,true,&mixed);
    require(a.model.state.motor == mixed && a.model.state.rpm[0] > 0, "delayed motor start");
    // The synthetic unequal vector above is an instantaneous mixer probe.
    // Use closed-loop control for the sustained climb.
    a=ready;
    for (int t=0;t<550;++t)a.step(pad,rc);
    require(a.model.state.position.y > 1. && !a.rest.enabled(), "no takeoff");
    for (int t=0;t<600;++t)a.step(pad);
    require(!a.rest.enabled(), "re-engaged after flight");

    a=ready;
    a.air.wind={.001,0,0};
    compareWake(a,pad);
    a=ready;
    a.air.turbulence=.001;
    compareWake(a,pad);
    a=ready;
    a.model.state.velocity.x=.0001;
    compareWake(a,pad);
    a=ready;
    a.model.state.omega.z=.01;
    compareWake(a,pad);
    a=ready;
    a.model.state.position.z+=.0001;
    compareWake(a,pad);
    a=ready;
    a.model.state.rpm[2]=3.;
    compareWake(a,pad);
    a=ready;
    a.model.state.soc=0.;
    compareWake(a,pad);
    a=ready;
    a.model.state.attitude=Quat::axisAngle({1,0,0},.0001)*a.model.state.attitude;
    compareWake(a,pad);
    compareWake(ready,slab(0,.025));
    compareWake(ready,slab(.01));
    compareWake(ready,slab(0.,5.,-.002));

    const kiln::World empty;
    compareWake(ready,empty);
    a=ready;
    const auto y=a.model.state.position.y;
    a.step(empty);
    require(a.model.state.position.y < y && a.model.state.velocity.y < -.009,
            "gravity failed on first unsupported tick");
    for (int t=1;t<100;++t)a.step(empty);
    require(std::abs(a.model.state.position.y-(y-.5*gravity*.01)) < .001, "free fall");
}

// For special starts, winds and the 300 ms stick tape arm time the guard
// must never edit a single sample, even if a caller opts in by mistake.
void unmodified(Trial a,const kiln::World& w,int requestAt=-1) {
    Trial b=a;
    b.rest.reset();
    for (int t=0;t<3000;++t) {
        Controls rc{};
        rc.armed = requestAt >= 0 && t >= requestAt+5 && t < requestAt+405;
        rc.throttle = rc.armed ? .31 : 0.;
        const double impact=a.step(w,rc,t==requestAt);
        require(!a.rest.resting() && b.step(w,rc) == impact && identical(a.model.state,b.model.state),
                "intervened outside a quiet launch");
    }
}
void exclusions(const kiln::World& pad) {
    auto c=stock();
    Trial a(c);
    unmodified(a,pad,300);
    unmodified(a,pad,499);
    unmodified(a,slab(.0005));
    unmodified(a,slab(.000001));
    unmodified(a,slab(0,.035));
    unmodified(Trial(c,true,0,.04),pad);
    unmodified(Trial(c,true,0,30.),pad);
    unmodified(Trial(c,true,0,-.004),pad);
    a.air.wind={2.4,0,.7};
    unmodified(a,pad);
    a=Trial(c);
    a.air.turbulence=.1;
    unmodified(a,pad);
    a=Trial(c);
    a.model.state.omega={0,1,0};
    unmodified(a,pad);
    a=Trial(c);
    a.model.state.velocity={.1,0,0};
    unmodified(a,pad);
    a=Trial(c);
    a.model.state.attitude=Quat::axisAngle({1,0,0},.02);
    unmodified(a,pad);
    a=Trial(c);
    a.model.primeHover();
    unmodified(a,pad);
    a=Trial(c,false);
    for (int t=0;t<100;++t)a.step(pad);
    a.rest.reset(true);
    unmodified(a,pad);
    // A disturbance during the qualifying window must not be rolled back.
    a=Trial(c);
    for (int t=0;t<498;++t)a.step(pad);
    a.model.state.velocity.z=1.;
    unmodified(a,pad);
    auto held=waiting(pad,c);
    held.rest.reset();
    require(!held.rest.resting() && !held.rest.enabled(), "reset should be opt-in");
    held.model.reset({0,.072+c.cg.y,0});
    held.rest.reset(true);
    for (int t=0;t<1100;++t)held.step(pad);
    require(held.rest.resting(), "could not rest on new launch");
}
} // namespace

int main(int argc, char** argv) {
    try {
        std::cout << std::setprecision(8);
        const bool legacy = argc == 2 && std::string(argv[1]) == "--legacy-hull";
        require(legacy || argc==1, "usage: PadRest [--legacy-hull]");
        auto pad=slab();
        minute(pad,stock(),"Stock K5");
        minute(pad,light(),"Loaded Light X 215");
        minute(pad,fourS(),"Loaded 4S");
        minute(pad,longProp(),"Loaded 5.2",!legacy);
        for (auto c : {stock(),light(),fourS()}) disturbance(pad,c);
        if (!legacy) disturbance(pad,longProp());
        exclusions(pad);
        for (double s:{.065/.140,.075/.150}) {
            Config c;
            c.wheelbaseM=s==.5?.150:.140;
            c.propInches=3.;
            c.cg={0,.002,0};
            Trial tiny(c);
            tiny.scale=s;
            tiny.model.reset({0,.072+c.cg.y*s,0},0);
            tiny.rest.reset(true,s);
            auto narrow=slab(0.,.035);
            for (int t=0;t<1500;t++)tiny.step(narrow);
            require(tiny.rest.resting(),"ducted pad hold");
            require(std::abs(tiny.model.state.position.y-(.065+c.cg.y)*s)<.00001,"ducted pad height");
        }
        std::cout << "PAD_REST PASS " << checks << " checks\n";
    } catch(const std::exception& e) {
        std::cerr << "PAD_REST FAIL " << checks << " " << e.what() << '\n';
        return 1;
    }
}
