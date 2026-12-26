#pragma once
#include "flight/Flight.hpp"
#include <array>
#include <algorithm>
#include <cstddef>

// Delay in simulation ticks. The camera can lag the physics without adding
// feedback delay to the FC or smoothing body attitudes. A disarm is immediate.
namespace kiln {
class FlightHistory {
public:
    struct Pose {
        flight::Vec3 position;
        flight::Quat attitude;
    };
private:
    static constexpr int size=128;
    std::array<flight::Controls,size> sticks{};
    std::array<Pose,size> views{};
    int cursor=0, video=0, radio=0;
    bool wasArmed=false;
    int previous(int delay) const {return (cursor+size-delay)%size;}
public:
    void configure(int videoMs, int radioMs) {
        video=std::clamp(videoMs,0,size-1);
        radio=std::clamp(radioMs,0,size-1);
    }
    void reset(const flight::State& state) {
        cursor=0;
        views.fill({state.position,state.attitude});
        interrupt();
    }
    void interrupt() {
        sticks.fill({});
        wasArmed=false;
    }
    flight::Controls command(flight::Controls rc) {
        cursor=(cursor+1)%size;
        if(!rc.armed) {
            if(wasArmed)interrupt();
            // The FC must also see throttle while disarmed for safety checks.
            return rc;
        }
        wasArmed=true;
        sticks[cursor]=rc;
        auto sample=sticks[previous(radio)];
        sample.armed=true;
        return sample;
    }
    void record(const flight::State& state) {
        views[cursor]={state.position,state.attitude};
    }
    // Read the same post-contact samples as the camera, without advancing
    // either queue. reset() fills any pre-launch portion with the pad pose.
    const Pose& pose(int ms) const {return views[previous(std::clamp(ms,0,size-1))];}
    const Pose& camera() const {return pose(video);}
    int videoMs() const {return video;}
    int radioMs() const {return radio;}
};
}
