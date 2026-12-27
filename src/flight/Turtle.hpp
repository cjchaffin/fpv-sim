#pragma once
#include "Flight.hpp"

namespace kiln {

// One deliberate recovery per selection. Host owns the switch, fresh input,
// firmware disarm and normal site sweep. No command goes to the controller.
class Turtle {
    unsigned age = 0;
    unsigned unsupported = 0;
    bool entered = false;
    bool done = false;
public:
    void reset() { *this = {}; }
    bool stopped() const { return done; }

    static bool eligible(const flight::Model& m, const flight::Environment& air, double contact) {
        const auto& s = m.state;
        return s.soc > 0 && contact > 0 && contact < .5 &&
            air.heightAboveSurface > 0 && air.heightAboveSurface < .2 &&
            s.attitude.rotate({0,1,0}).y < -.05 &&
            s.velocity.lengthSq() < 1 && s.omega.lengthSq() < 16 &&
            !s.reversing && *std::max_element(s.rpm.begin(),s.rpm.end()) < 1200;
    }

    // Exactly one model tick, including when centred or stopped. Call resolve
    // immediately afterwards. contact is the preceding sweep's impact.
    bool step(flight::Model& m, const flight::Environment& air,
              double roll, double pitch, double contact) {
        const auto& s = m.state;
        const double up = s.attitude.rotate({0,1,0}).y;
        // The sweep returns zero across tiny bounces over a rolling hub.
        // A sustained loss of support ends the attempt even near the ground.
        unsupported = contact > 0 ? 0 : unsupported + 1;
        const auto deflection = (std::max)(std::abs(roll),std::abs(pitch));
        if (done || (!entered && !eligible(m,air,contact)) || age >= 1500 ||
            unsupported >= 20 || !(s.soc > 0) ||
            !(air.heightAboveSurface > 0 && air.heightAboveSurface < .2) ||
            !(up < 0) || !std::isfinite(roll) || !std::isfinite(pitch) || !std::isfinite(contact)) {
            done = true;
            m.step({},air);
            return false;
        }
        entered = true;
        const double strength = flight::unit((deflection - .15) / .85);
        // Waiting for a stick is unlimited. From the first demand a release
        // cuts drive but cannot extend the 1.5 s window or clear a cutoff.
        if (age || strength) ++age;
        if (!strength) {
            m.step({},air);
            return false;
        }
        // Ease off as the craft gains rotation. Leave the coast and landing
        // to the driven rotors' inertia, gravity and the contact solver.
        const double limit = .44 * flight::unit((14 - s.omega.length()) / 4);
        if (!limit) {
            done = true;
            m.step({},air);
            return false;
        }
        // Dominant body axis, right bank and nose down positive. Hubs are
        // ordered RR, FR, RL, FL. Reverse force on +X produces negative Z torque.
        flight::Motors reverse{};
        if (std::abs(roll) >= std::abs(pitch)) pitch = 0;
        else roll = 0;
        for (int i = 0; i < 4; ++i) {
            const auto hub = m.motorLocation(i);
            if (roll*hub.x - pitch*hub.z > 0) reverse[i] = limit*strength;
        }
        m.stepReverse(air,reverse);
        return true;
    }
};

} // namespace kiln
