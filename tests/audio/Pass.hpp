#pragma once
#include "flight/Flight.hpp"
#include <algorithm>
#include <cmath>

namespace bench {

// A synthetic inflow and throttle fixture, never a pilot log or a free-flight record.
// Prescribe reorientation and airspeed to put the same stock rotor model through
// idle, hover, fine inputs, acceleration, a turn, a cut, wash, catch and impact.
struct Pass {
    static constexpr int milliseconds = 6800;
    static constexpr int hit = 6050;
    flight::Model craft;
    double hover = craft.config.idle + (1. - craft.config.idle) * craft.hoverThrottle();

    void advance(int ms) {
        auto ramp = [ms](int start, int stop) {
            return flight::unit(double(ms - start) / (stop - start));
        };
        const double t = ms * .001;
        const double idle = craft.config.idle;
        double drive = idle + (hover - idle) * ramp(310, 660);
        if (ms >= 940 && ms < 1440) drive += .013 * std::sin(2. * flight::pi * 6. * t);
        drive += (.86 - hover) * (ramp(1500, 1640) - ramp(2090, 2400));
        drive += (.52 - hover) * (ramp(2090, 2400) - ramp(2970, 3020));
        drive -= (hover - idle) * (ramp(2970, 3020) - ramp(3440, 3660));
        drive += (.68 - hover) * (ramp(4480, 4590) - ramp(4800, 5300));
        drive -= (hover - .22) * ramp(5390, 5670);
        const double split = .14 * std::sin(2. * flight::pi * 1.65 * t)
            * (ramp(2240, 2470) - ramp(2830, 2940));
        const flight::Motors motors{drive + split, drive + .7 * split,
                                    drive - split, drive - .7 * split};
        const double forward = 33. * (ramp(1490, 2310) - ramp(3000, 3600))
            + 21. * ramp(4510, 5360);
        const double down = 6.3 * (ramp(3170, 3500) - ramp(4480, 4580))
            + 7. * ramp(5500, 6030);
        auto& s = craft.state;
        s.attitude = {};
        s.velocity = {0., -down, -forward};
        s.omega = {};
        flight::Environment environment;
        environment.heightAboveSurface = .06 + 8. * (ramp(480, 1440) - ramp(5400, hit));
        craft.step({0., 0., 0., 0., ms < hit}, environment, &motors);
        if (ms >= hit) s.velocity = {};
    }
};

} // namespace bench
