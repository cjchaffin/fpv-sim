// Run through match.py in fresh scratch. No game, contacts, wind or radio.
#include "Flight.hpp"
#ifdef MATCH_BF
#include "bf_flight.h"
#endif
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
using namespace flight;
static_assert(dt == .001);

void check(bool ok, const char* why) {
    if (!ok) throw std::runtime_error(why);
}

Config stock() {
    Config c;
    std::ifstream in("spec.txt");
    auto vec = [&](Vec3& v) { in >> v.x >> v.y >> v.z; };
    in >> c.massKg;
    vec(c.cg); vec(c.inertia); vec(c.dragArea);
    in >> c.wheelbaseM >> c.kv >> c.propInches >> c.pitchInches >> c.blades >> c.cells
       >> c.capacityMah >> c.resistanceOhm >> c.escAmps >> c.windingOhm
       >> c.rotorInertia >> c.avionicsWatts;
    check(in && c.massKg == .670 && c.resistanceOhm == .024 && c.cells == 6, "K5 fixture");
    return c;
}

struct Trial {
    std::string label, mode;
    int grams, charge, milliohm;
    double side;
    Config apply(Config c) const {
        const double kg = grams / 1000.;
        c.inertia *= kg / c.massKg;
        c.massKg = kg;
        c.initialSoc = charge / 100.;
        c.resistanceOhm = milliohm / 1000.;
        c.dragArea.x *= side;
        return c;
    }
};

#ifdef MATCH_BF
struct VirtualController {
    VirtualController() {
        check(bf_abi() == BF_ABI && bf_open(":demo:", 1) == BF_OK && bf_port() == 0, "demo controller");
    }
    ~VirtualController() { bf_close(); }
};

// Same pre-step channels as Firmware.inc. No game loop or receiver gate here.
bf_output firmware(const Model& m, Controls cmd) {
    const State& s = m.state;
    bf_input in{};
    in.arm = cmd.armed;
    in.roll = float(cmd.roll);
    in.throttle = float(cmd.throttle);
    const Vec3 r = m.ratesDps();
    for (int i=0; i<3; ++i) {
        in.gyro_dps[i] = float(r[i]);
        in.accel[i] = float(s.specificForce[i]);
        in.position[i] = float(s.position[i]);
        in.velocity[i] = float(s.velocity[i]);
    }
    in.attitude[0]=float(s.attitude.x); in.attitude[1]=float(s.attitude.y);
    in.attitude[2]=float(s.attitude.z); in.attitude[3]=float(s.attitude.w);
    for (int i=0; i<4; ++i) in.rpm[i] = float(s.rpm[i]);
    in.volts=float(s.voltage); in.open_volts=float(m.openCircuit());
    in.amps=float(s.current); in.mah=float(s.usedMah); in.cells=m.config.cells;
    bf_output out{};
    check(bf_step(&in,&out) == BF_OK && !out.clients && !out.failsafe, "virtual step");
    return out;
}
#endif

void start(Model& m, const State& reference, const Trial& trial) {
    m.reset({0,20,0});
    auto& s = m.state;
    check(s.soc == m.config.initialSoc && s.voltage == m.openCircuit() && !s.tick &&
          !s.usedMah && !s.polarization && s.rpm == Motors{}, "cold reset");
    if (trial.mode == "idle") return;
#ifdef MATCH_BF
    const bool bf = trial.mode.rfind("bf-",0) == 0;
    if (bf) {
        check(bf_reset() == BF_OK && !bf_port(), "controller reset");
        // Synthetic level support. Hold the sensors stationary during arming.
        for (int t=0; t<420; ++t) firmware(m,{0,0,0,0,t>=300});
    }
#endif
    // Copy only the rotating assembly. Priming every aircraft at its own
    // hover would give the heavier craft more stored energy at release.
    s.rpm = reference.rpm;
    s.motor = reference.motor;
    s.duty = reference.duty;
    s.thrustN = reference.thrustN;
#ifdef MATCH_BF
    if (bf) {
        for (int t=0; t<350; ++t)
            check(firmware(m,{0,0,0,.254,true}).armed != 0, "controller precondition");
    }
#endif
    if (trial.mode.find("catch") != std::string::npos || trial.mode == "torque")
        s.velocity.x = 18;
}

void run(Model& m, const State& reference, const Trial& trial, const std::string& dir) {
    const auto& mode = trial.mode;
    const bool rig = mode == "rig", torque = mode == "torque", idle = mode == "idle";
    const bool coast = mode.find("catch") != std::string::npos;
    const bool roll = mode.find("roll") != std::string::npos;
    const int duration = torque ? 1 : idle ? 230 : coast ? 1550 : roll ? 650 : 500;
    start(m,reference,trial);
    State& s = m.state;
    check(s.tick == 0 && s.velocity.y == 0, "release clock or vertical velocity");
    const Config& c = m.config;
    std::ofstream out(dir + "/" + trial.label + "-" + mode + ".csv");
    out.exceptions(std::ios::badbit | std::ios::failbit);
    out << std::setprecision(17)
        << "time_ms,roll_dps,pitch_dps,yaw_dps,setpoint_roll_dps,setpoint_pitch_dps,setpoint_yaw_dps,"
           "pack_v,current_a,rpm_rr,rpm_fr,rpm_rl,rpm_fl,up_mps,height_m,x,vx,z,vz,qw,qx,qy,qz,"
           "motor_rr,motor_fr,motor_rl,motor_fl,thrust_n,force_x,mah,soc,ocv_before,polar_before,"
           "balance_v,roll,throttle\n";
    for (int t=1; t<=duration; ++t) {
        // Restrain the body only on the static thrust stand. Never feed
        // the resulting acceleration or rotation back into the inflow.
        if (rig) {
            s.attitude = {}; s.omega = {}; s.position = {0,20,0}; s.velocity = {};
        }
        const double ocv = m.openCircuit(), polar = s.polarization;
        const double resistance = c.resistanceOhm * (.82 + .30*sq(1-s.soc));
        Controls cmd{0,0,0,t<=200 ? 1. : 0.,true};
        if (coast) cmd.throttle = t<=800 ? 0. : .70;
        if (idle) cmd.throttle = t<=180 ? 0. : 1.;
        if (roll) {
            cmd.roll = t<=150 ? .6 : t<=300 ? -.6 : 0.;
            cmd.throttle = .33;
        }
        Vec3 target{};
        if (rig || torque) {
            Motors motor{.15,.15,.90,.90};
            if (rig) motor.fill(t<=200 ? 1. : c.idle);
            cmd = {0,0,0,0,true};
            m.step(cmd,{},&motor);
#ifdef MATCH_BF
        } else if (mode.rfind("bf-",0) == 0) {
            const bf_output drive = firmware(m,cmd);
            check(drive.armed != 0,"unexpected disarm");
            m.config.propsOut = drive.props_out != 0;
            Motors motor{};
            for (int j=0; j<4; ++j) motor[j] = drive.motor[j];
            for (int j=0; j<3; ++j) target[j] = drive.setpoint_dps[j];
            m.step(cmd,{},&motor);
#endif
        } else {
            check(idle || mode.rfind("acro-",0) == 0, "unknown controller");
            m.step(cmd);
            target = s.targetDps;
        }
        const Vec3 r = m.ratesDps();
        const auto q = s.attitude;
        check(s.tick == uint64_t(t) && std::abs(q.w*q.w+q.x*q.x+q.y*q.y+q.z*q.z-1)<1e-10,
              "clock or attitude drift");
        const double balance = s.voltage + resistance*s.current - (ocv-polar);
        out << t << ',' << r.x << ',' << r.y << ',' << r.z
            << ',' << target.x << ',' << target.y << ',' << target.z
            << ',' << s.voltage << ',' << s.current;
        for (double rpm : s.rpm) out << ',' << rpm;
        out << ',' << s.velocity.y << ',' << s.position.y << ',' << s.position.x << ',' << s.velocity.x
            << ',' << s.position.z << ',' << s.velocity.z
            << ',' << q.w << ',' << q.x << ',' << q.y << ',' << q.z;
        for (double value : s.motor) out << ',' << value;
        out << ',' << (s.thrustN[0]+s.thrustN[1]+s.thrustN[2]+s.thrustN[3])
            << ',' << s.specificForce.x*c.massKg << ',' << s.usedMah << ',' << s.soc
            << ',' << ocv << ',' << polar << ',' << balance << ',' << cmd.roll << ',' << cmd.throttle << '\n';
    }
    out.close();
}
} // namespace

int main() try {
    const Config base = stock();
    Model reference(base), m(base);
    reference.primeHover();
    std::ifstream input("plan.txt");
    std::vector<Trial> plan;
    Trial item{};
    while (input >> item.label >> item.mode >> item.grams >> item.charge >> item.milliohm >> item.side) {
        check((item.label+item.mode).find_first_not_of("abcdefghijklmnopqrstuvwxyz0123456789-") ==
              std::string::npos, "trial name");
        plan.push_back(item);
    }
    check(input.eof() && !plan.empty(), "invalid flight plan");
#ifdef MATCH_BF
    VirtualController controller;
#endif
    // Reuse one warm model and one controller, changing the preceding trial.
    for (const char* dir : {"first","repeat"}) {
        for (const Trial& test : plan) {
            m.config = test.apply(base);
            run(m,reference.state,test,dir);
        }
        std::reverse(plan.begin(),plan.end());
    }
    return 0;
} catch (const std::exception& e) {
    std::cerr << "MATCH FAIL " << e.what() << '\n';
    return 1;
}
