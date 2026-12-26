// Feed exact catalog rows via endurance.py. Only pilot commands change in flight.
#include "flight/Flight.hpp"
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>

using namespace flight;

Config fixture() {
    Config c;
    auto vector = [](Vec3& v) { std::cin >> v.x >> v.y >> v.z; };
    std::cin >> c.massKg;
    vector(c.cg);
    vector(c.inertia);
    vector(c.dragArea);
    std::cin >> c.wheelbaseM >> c.kv >> c.rotorInertia >> c.windingOhm
             >> c.propInches >> c.pitchInches >> c.blades >> c.cells
             >> c.capacityMah >> c.resistanceOhm >> c.escAmps >> c.avionicsWatts >> c.xing5140Fit;
    if (!std::cin || c.cells != 6 || c.initialSoc != 1 || c.cg.x != 0)
        throw std::runtime_error("expected a symmetric 6S catalog fixture");
    return c;
}

struct Pilot {
    double base, idleOffset, fullV;
    explicit Pilot(const Model& m) : base(m.hoverThrottle()),
        idleOffset(m.config.idle / (1 - m.config.idle)), fullV(m.openCircuit()) {}

    // Level by throttle PI + vertical damping, normalize duty for measured bus
    // voltage. Pitch stick requests rate in response to speed error and acceleration.
    Controls cruise(const State& s, double target) {
        const double err = 100 - s.position.y;
        const double accel = -s.attitude.rotate(s.specificForce).z;
        base += dt*(.016*err - .016*s.velocity.y);
        const double throttle = (base + idleOffset)*(fullV/s.voltage) - idleOffset + .025*err - .055*s.velocity.y;
        const double pitch = .06*(target + s.velocity.z) - .045*accel;
        return {0, bounded(pitch,-.30,.30), 0, unit(throttle), true};
    }
};

// A trim sample starts airborne at speed. A return starts airborne at rest,
// brakes into a short station hold and flies backwards with the original heading.
void fly(Config c, const std::string& label, double speed, double leg, int dwell) {
    Model m(c);
    m.reset({0, 100, 0});
    m.primeHover();
    Pilot pilot(m);
    auto& s = m.state;
    if (leg == 0) {
        // Hold the test stand at full charge only during calibration. Keep all
        // mechanical, thermal, controller and polarization history for the run.
        for (int i=0; i<60000; ++i) {
            m.step(pilot.cruise(s, speed*unit(i/12000.)));
            s.soc = 1;
            s.usedMah = 0;
        }
    }
    const double startZ = s.position.z;
    const auto startTick = s.tick;
    int hold = 0, direction = 1;
    double command = leg ? 0 : speed;
    double worstY = 0, worstSpeed = 0, peak = 0, minV = s.voltage;
    double integrated = 0, peakMotor = 0, peakRpm = 0;
    for (int tick=1; tick<=2000000; ++tick) {
        // Hold just across each required plane, within 20 cm of the mark.
        const double goal = direction == 1 ? leg + .1 : -.1;
        if (leg) {
            const double delta = goal - (startZ - s.position.z);
            // Brake early for the Acro response lag. Bound acceleration of the
            // target itself, leaving pitch and velocity to the physics model.
            const double braking = std::sqrt(4 + 2.6*std::abs(delta)) - 2;
            const double v = std::copysign((std::min)(speed, braking), delta);
            command += bounded(v-command, -1.6*dt, 1.6*dt);
        }
        const double priorSoc = s.soc;
        const double priorZ = s.position.z;
        const auto u = pilot.cruise(s, command);
        m.step(u);
        const double progress = startZ - s.position.z;
        const double heightError = std::abs(100 - s.position.y);
        worstY = (std::max)(worstY, heightError);
        worstSpeed = (std::max)(worstSpeed, std::abs(-s.velocity.z - command));
        peakMotor = (std::max)(peakMotor, *std::max_element(s.motor.begin(), s.motor.end()));
        peakRpm = (std::max)(peakRpm, *std::max_element(s.rpm.begin(), s.rpm.end()));
        peak = (std::max)(peak, progress);
        minV = (std::min)(minV, s.voltage);
        integrated += s.current;
        const double motion = progress + heightError + s.velocity.length() + s.position.x;
        if (!std::isfinite(motion + integrated + s.usedMah + s.soc + s.voltage) ||
            s.saturated || u.throttle <= 0 || u.throttle >= 1 || s.soc >= priorSoc || std::abs(s.position.x) > .01 ||
            std::abs((std::min)(c.capacityMah, integrated*dt/3.6) - s.usedMah) > .000001 ||
            std::abs(1 - s.usedMah / c.capacityMah - s.soc) > .000001 ||
            (leg ? (worstY > 5 || progress > leg+2 || progress < -2) : (worstY > .1 || worstSpeed > .1)))
            throw std::runtime_error("unexpected motion, control or charge at tick " + std::to_string(tick));
        auto emit = [&](const char* mark) {
            std::cout << label << ',' << speed << ',' << leg << ',' << mark << ','
                      << (s.tick-startTick) << ',' << progress << ',' << peak << ','
                      << s.usedMah << ',' << 100*s.soc << ',' << s.voltage << ',' << minV << ','
                      << worstY << ',' << worstSpeed << ',' << peakMotor << ',' << peakRpm << '\n';
        };
        if (leg == 0) {
            for (int metres : {3800,7600,7800,15600})
                if (startZ-priorZ < metres && progress >= metres) emit("cross");
            for (int pct : {25,20,15})
                if (100*priorSoc > pct && 100*s.soc <= pct) emit("reserve");
        } else {
            const bool stopped = std::abs(goal-progress)<.10 && std::abs(s.velocity.z)<.10 && heightError<.25;
            hold = stopped ? hold + 1 : 0;
            if (hold == dwell && s.soc > 0) {
                emit(direction == 1 ? "far" : "home");
                if (direction == -1) return;
                direction = -1;
                hold = 0;
            }
        }
        if (s.soc <= 0) {
            emit("empty");
            return;
        }
    }
    throw std::runtime_error("test timed out");
}

int main() {
    std::cout << std::fixed << std::setprecision(6)
              << "build,mps,leg_m,event,ticks,along_m,furthest_m,mah,left_pct,volts,min_volts,"
                 "max_height_error_m,max_speed_error_mps,peak_motor,peak_rpm\n";
    std::string name;
    double speed, leg;
    int dwell;
    while (std::cin >> name >> speed >> leg >> dwell) {
        try {
            fly(fixture(), name, speed, leg, dwell);
        } catch (const std::exception& e) {
            std::cerr << name << ' ' << speed << ' ' << leg << ' ' << e.what() << '\n';
            return 1;
        }
    }
    return std::cin.eof() ? 0 : 1;
}
