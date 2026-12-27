#include "Pilot.h"
#if !defined(BF_STATIC) || !defined(KILN_FLIGHT_ONLY)
#error The mobile prototype requires the static flight-only bridge
#endif
#include "src/StaticControllerModule.hpp"
#include "src/flight/Flight.hpp"
#include <cmath>
#include <climits>

namespace {
using namespace flight;
static_assert(dt == .001);
constexpr double pad = .065;

// Same stock K5 and flat stand as tests/flight/ClosedLoop.cpp.
static Config k5() {
    // RC5 Parts.spec(Parts.defaults()), vectors converted through Godot Vector3.
    Config c;
    c.massKg=.670;
    c.cg={0,0.00542298657819629,0.00175373128149658};
    c.inertia={0.00204684631898999,0.00294173904694617,0.00164932932239026};
    c.dragArea={0.01200000010430813,0.03600000217556953,0.00899999961256981};
    c.wheelbaseM=.225; c.kv=1850; c.propInches=5.1; c.pitchInches=4.3;
    c.blades=3; c.cells=6; c.capacityMah=1300; c.resistanceOhm=.024;
    c.escAmps=50; c.windingOhm=.16; c.rotorInertia=.0000055001529;
    c.avionicsWatts=8; c.initialSoc=1; c.infiniteBattery=false;
    return c;
}

kiln::StaticControllerModule& host() {
    static kiln::StaticControllerModule controller;
    return controller;
}

Model model(k5());
double fraction = 0;
double neutralSeconds = 0;
int waitingTicks = 0;
bool requested = false;
bool powered = false;
bool fault = true;
float applied = 0;

bool ready() { return neutralSeconds + 1e-12 >= .2 && !fault; }

PilotState snapshot() {
    const auto& s = model.state;
    const auto& q = s.attitude;
    return {float(s.position.x),float(s.position.y),float(s.position.z),
            float(q.x),float(q.y),float(q.z),float(q.w),
            float(s.velocity.length()),float(s.voltage),applied,
            int(s.tick),int(powered),int(ready()),int(fault)};
}

bool step(Controls command) {
    auto& s = model.state;
    if (s.soc <= 0 || s.tick >= INT_MAX) return false;
    const auto rates = model.ratesDps();
    bf_input in{};
    in.arm = requested;
    if (powered) {
        in.roll = float(command.roll);
        in.pitch = float(command.pitch);
        in.yaw = float(command.yaw);
        in.throttle = float(command.throttle);
    }
    for (int i=0; i<3; ++i) {
        in.gyro_dps[i] = float(rates[i]);
        in.accel[i] = float(s.specificForce[i]);
        in.position[i] = float(s.position[i]);
        in.velocity[i] = float(s.velocity[i]);
    }
    const auto& q = s.attitude;
    in.attitude[0] = float(q.x);
    in.attitude[1] = float(q.y);
    in.attitude[2] = float(q.z);
    in.attitude[3] = float(q.w);
    for (int i=0; i<4; ++i) in.rpm[i] = float(s.rpm[i]);
    in.volts = float(s.voltage);
    in.open_volts = float(model.openCircuit());
    in.amps = float(s.current);
    in.mah = float(s.usedMah);
    in.cells = model.config.cells;

    bf_output out{};
    if (host().bf_step(&in,&out) != BF_OK || out.clients || out.failsafe ||
        host().bf_port() != 0 || (out.modes & 3)) return false;
    if (powered && !out.armed) return false;
    powered = requested && out.armed;
    if (requested && !powered && ++waitingTicks >= 250) requested = false;
    applied = powered ? in.throttle : 0;
    Motors motors{};
    for (int i=0; i<4; ++i) {
        if (!(out.motor[i] >= 0 && out.motor[i] <= 1)) return false;
        if (powered) motors[i] = out.motor[i];
    }
    model.config.propsOut = out.props_out != 0;
    Environment env{};
    env.heightAboveSurface = s.position.y;
    command.armed = powered;
    model.step(command,env,&motors);
    if (s.position.y < pad) {
        s.position.y = pad;
        model.contact({0,-s.velocity.y,0});
        s.velocity.y = 0;
    }
    return std::isfinite(s.position.length()) && std::isfinite(s.velocity.length())
        && std::isfinite(s.attitude.w) && s.voltage > 0 && s.soc > 0;
}
} // namespace

extern "C" int pilot_open(void) {
    auto& fc = host();
    if (fc.acquire() != BF_OK) return 0;
    if (fc.bf_open(":demo:",0) == BF_OK) {
        pilot_reset();
        if (!fault) return 1;
    }
    pilot_close();
    return 0;
}

extern "C" void pilot_reset(void) {
    requested = powered = false;
    neutralSeconds = 0;
    waitingTicks = 0;
    applied = 0;
    fraction = 0;
    model.reset({0,pad,0});
    fault = host().bf_reset() != BF_OK || host().bf_port() != 0;
}

extern "C" PilotState pilot_frame(double seconds,float roll,float pitch,float yaw,float throttle,int arm) {
    if (fault) return snapshot();
    if (!std::isfinite(seconds) || seconds < 0 || seconds > .1 ||
        !(std::abs(roll) <= 1 && std::abs(pitch) <= 1 && std::abs(yaw) <= 1 &&
          throttle >= 0 && throttle <= 1 && (arm == 0 || arm == 1))) {
        pilot_reset();
        return snapshot();
    }
    const bool neutral = std::abs(roll) <= .05f && std::abs(pitch) <= .05f &&
                         std::abs(yaw) <= .05f && throttle <= .05f;
    if (!arm) {
        requested = powered = false;
        applied = 0;
    } else if (ready() && neutral) {
        requested = true;
        waitingTicks = 0;
    }
    // A preceding off-centre fraction cannot count towards the hold.
    if (arm || !neutral) neutralSeconds = 0;
    else if (!ready()) neutralSeconds += seconds;

    fraction += seconds * 1000;
    const int ticks = int(std::floor(fraction + 1e-9));
    fraction -= ticks;
    for (int i=0; i<ticks; ++i) {
        if (!step({roll,pitch,yaw,throttle,requested})) {
            pilot_reset();
            fault = true;
            break;
        }
    }
    return snapshot();
}

extern "C" void pilot_close(void) {
    (void)host().release();
    requested = powered = false;
    neutralSeconds = 0;
    applied = 0;
    fault = true;
}
