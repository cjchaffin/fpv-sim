#pragma once

#include "Pilot.h"
#include <algorithm>

// Drive the same flight from the display link and the standalone check.
struct Demo {
    double time = 0;
    float peak = 0;
    bool armed = false;

    bool advance(double dt, PilotState previous, bool &request, float &throttle) {
        peak = std::max(peak, previous.y);
        armed = armed || previous.armed;
        time += dt;
        if (time >= 3.) return false;
        if (time >= .35 && previous.ready && !previous.error) request = true;
        if (time >= 2.2) request = false;
        throttle = request && time >= .5 ? (time < .8 ? .45f : .27f) : 0;
        return true;
    }
};
