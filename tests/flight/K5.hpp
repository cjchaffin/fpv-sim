#pragma once
#include "src/flight/Flight.hpp"
namespace flight {
inline Config k5() {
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
}
