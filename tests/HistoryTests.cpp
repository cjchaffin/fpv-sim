#include "FlightHistory.hpp"
#include <iostream>
#include <cmath>

int main() {
    int checked=0,failed=0;
    auto check=[&](bool pass){++checked; if(!pass)++failed;};
    for(int delay: {0,1,4,8,28,127}) {
        kiln::FlightHistory q;
        flight::State s{};
        q.configure(delay,delay);
        q.reset(s);
        for(int i=1;i<555;++i) {
            auto sample=q.command({i/600.,.1,.3,.2,true});
            s.position.x=i;
            q.record(s);
            int expected=i<delay?0:i-delay;
            check(sample.armed && std::abs(sample.roll-expected/600.)<1e-12);
            check(q.camera().position.x==expected);
        }
        check(!q.command({1,0,0,.91,false}).armed);
        q.command({0,0,0,0,false});
        check(q.command({0,0,0,0,true}).throttle==0.);
        s.position.x=-61.;
        q.reset(s);
        check(q.camera().position.x==-61.);
        check(q.command({0,0,0,0,true}).roll==0.);
    }
    std::cout<<"History "<<checked<<" assertions, "<<failed<<" failed\n";
    return failed?1:0;
}
