// Standalone C++17, include src/. Synthetic controls, real site sweeps at 1 kHz.
#include "flight/Turtle.hpp"
#include "world/Collision.hpp"
#include <cstdio>
#include <cstdlib>

namespace {
using namespace flight;
unsigned checks = 0;
void check(bool ok,const char* label) {
    ++checks;
    if (!ok) {
        std::fprintf(stderr,"TURTLE FAIL %s\n",label);
        std::exit(1);
    }
}

struct Pad {
    kiln::World world;
    kiln::Turtle turtle;
    Model model;
    Environment air;
    double contact = 0;

    explicit Pad(bool fitted=false, bool drop=false) {
        world.add({-5,0,-5},{-5,0,5},{5,0,5});
        world.add({-5,0,-5},{5,0,5},{5,0,-5});
        check(world.bake()==2,"slab");
        // K5 mass properties from ClosedLoop. Also exercise the optional
        // fitted motor curve on this same body to stress the rate cutoff.
        auto& c = model.config;
        c.xing5140Fit = fitted;
        c.cg={0,0.00542298657819629,0.00175373128149658};
        c.inertia={0.00204684631898999,0.00294173904694617,0.00164932932239026};
        c.dragArea={0.01200000010430813,0.03600000217556953,0.00899999961256981};
        c.rotorInertia=.0000055001529;
        model.reset({0,drop ? .12 : .081-c.cg.y,0});
        model.state.attitude={0,0,0,1};
        for (int i=0;i<500;++i) tick();
        check(kiln::Turtle::eligible(model,air,contact),"settled inverted");
    }

    bool tick(double roll=0,double pitch=0,bool selected=false) {
        auto& s = model.state;
        const auto p = s.position;
        const auto q = s.attitude;
        const auto previous = s.tick;
        air.heightAboveSurface = world.height(p,.65);
        bool driven = false;
        if (selected) driven=turtle.step(model,air,roll,pitch,contact);
        else model.step({},air);
        contact=world.resolve(model,p,q);
        check(s.tick==previous+1 && (s.position-p).length()<.01 &&
              s.attitude.rotate({0,1,0}).dot(q.rotate({0,1,0}))>.999,"continuous 1 ms motion");
        if (!driven) check(s.motor==Motors{} && s.duty==Motors{},"immediate drive cutoff");
        return driven;
    }
};

void recover(int direction,bool fitted,bool drop) {
    Pad p(fitted,drop);
    auto& s=p.model.state;
    const double sign=(direction&1) ? -1. : 1.;
    const double roll=direction<2 ? sign : 0;
    const double pitch=direction>=2 ? sign : 0;
    int powered=0;
    double peak=0;
    for (int i=0;i<1700;++i) {
        const bool on=p.tick(roll,pitch,!p.turtle.stopped());
        if (on) {
            ++powered;
            check(s.reversing && s.specificForce.y<0,"reverse thrust");
            for (int j=0;j<4;++j) {
                const bool selected=roll ? ((j<2)==(roll>0)) : ((j%2==1)==(pitch>0));
                check(selected ? (s.motor[j]>0 && s.motor[j]<=.44) : s.motor[j]==0,"directional motor pair");
            }
        }
        peak=(std::max)(peak,s.position.y);
    }
    check(p.turtle.stopped() && powered>100 && powered<600,"bounded recovery");
    check(!s.reversing && s.attitude.rotate({0,1,0}).y>.99 && s.position.y<.09,"settled upright");
    check(peak>.12 && peak<.19 && s.usedMah>0,"physical pivot and charge use");
    check(!p.tick(roll,pitch,true),"held control after recovery");
    std::printf("%s %s axis %d powered %d ms peak %.3f m\n",
        fitted?"fit":"stock",drop?"drop":"stand",direction,powered,peak);
}

void interlocks() {
    Pad p;
    auto& s=p.model.state;
    check(!kiln::Turtle::eligible(p.model,p.air,0),"contact required");
    check(!kiln::Turtle::eligible(p.model,p.air,1),"impact");
    auto air=p.air;
    air.heightAboveSurface=.4;
    check(!kiln::Turtle::eligible(p.model,air,p.contact),"airborne");
    s.rpm[1]=1300;
    check(!kiln::Turtle::eligible(p.model,p.air,p.contact),"forward spin");
    s.rpm[1]=0;
    for (int i=0;i<3000;++i) check(!p.tick(.14,0,true),"neutral dwell");
    check(!p.turtle.stopped() && p.tick(1,0,true),"first demand");
    check(!p.tick(0,0,true) && !p.turtle.stopped(),"release");
    for (int i=2;i<1500;++i) p.tick(0,0,true);
    check(!p.tick(1,0,true) && p.turtle.stopped(),"timeout");
    check(!p.tick(1,0,true),"cutoff latched");
    p.turtle.reset();
    check(p.tick(1,0,true),"new attempt");
    s.soc=0;
    check(!p.tick(1,0,true) && p.turtle.stopped(),"depleted");
    Pad unsupported;
    check(unsupported.tick(-1,0,true),"start before loss");
    unsupported.world.clear();
    check(!unsupported.tick(-1,0,true) && unsupported.turtle.stopped(),"surface lost");
    Pad invalid;
    check(!invalid.tick(NAN,0,true) && invalid.turtle.stopped(),"invalid stick");
    Pad level;
    level.model.state.attitude={};
    check(!level.tick(1,0,true) && level.turtle.stopped(),"upright");
}

void ordinary() {
    Model normal,probe;
    kiln::Turtle t;
    for (int i=0;i<1000;++i) {
        const Controls stick{.13,-.08,.1,.4,true};
        normal.step(stick);
        check(!t.eligible(probe,{},0),"normal flight");
        probe.step(stick);
        check(!probe.state.reversing && normal.state.rpm==probe.state.rpm &&
              normal.state.position.y==probe.state.position.y &&
              normal.state.attitude.w==probe.state.attitude.w,"passive probe");
    }
}
} // namespace

int main() {
    for (int i=0;i<16;++i) recover(i%4,(i&4)!=0,(i&8)!=0);
    interlocks();
    ordinary();
    std::printf("TURTLE PASS %u checks\n",checks);
}
