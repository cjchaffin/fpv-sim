// Standalone synthetic-input test. Exclude this file from the app target.
#include "Demo.hpp"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>

static void check(bool ok,const char* what) {
    if (!ok) {
        std::fprintf(stderr,"PilotCheck failed: %s\n",what);
        std::exit(1);
    }
}

static PilotState hold(int ms,int arm,float throttle=0,float roll=0,float pitch=0,float yaw=0) {
    PilotState s{};
    while (ms > 0) {
        int n = ms > 50 ? 50 : ms;
        s = pilot_frame(n*.001,roll,pitch,yaw,throttle,arm);
        check(!s.error && s.speed >= 0 && s.volts > 0,"model health");
        ms -= n;
    }
    return s;
}

static void pad(PilotState s) {
    check(!s.error && !s.ticks && !s.ready && !s.armed && !s.throttle &&
          s.x==0 && s.z==0 && s.y==.065f && s.speed==0 && s.qw==1,"disarmed pad");
}

static PilotState fly(int hz) {
    pilot_reset();
    const double frame = 1.0/hz;
    PilotState s{};
    for (int i=0; i<2*hz; ++i) {
        const bool arm = i>=3*hz/10;
        const float throttle = i<hz/2 ? 0.f : i<8*hz/10 ? .45f : .27f;
        const bool turn = i>=hz && i<12*hz/10;
        s = pilot_frame(frame,turn ? .12f : 0.f,turn ? .18f : 0.f,turn ? .1f : 0.f,throttle,arm);
        check(!s.error && s.ticks==(i+1)*1000/hz,"fractional cadence");
        if (i>=hz/2) check(s.armed && s.throttle==throttle,"firmware arm and command");
    }
    const float norm = s.qx*s.qx+s.qy*s.qy+s.qz*s.qz+s.qw*s.qw;
    check(s.y>1 && s.x>0 && s.z<0 && s.speed>0 && std::abs(norm-1)<1e-5,"takeoff and turn");
    std::printf("%d Hz ticks=%d position=%.5f %.5f %.5f speed=%.4f volts=%.4f\n",
                hz,s.ticks,s.x,s.y,s.z,s.speed,s.volts);
    return s;
}

static void demo(int hz) {
    pilot_reset();
    Demo run;
    bool request = false;
    float throttle = 0;
    PilotState s = pilot_frame(0,0,0,0,0,0);
    while (run.advance(1./hz,s,request,throttle)) {
        s = pilot_frame(1./hz,0,0,0,throttle,request);
        check(!s.error, "demo health");
    }
    check(run.armed && !s.armed && run.peak > 1 && s.ticks >= 2800 && s.ticks <= 3000,"demo");
    std::printf("Demo %d Hz ticks=%d peak=%.4f disarmed\n",hz,s.ticks,run.peak);
    pilot_reset();
    pad(pilot_frame(0,0,0,0,0,0));
}

int main() {
    check(pilot_open()==1,"open :demo:");
    pad(pilot_frame(0,0,0,0,0,0));
    check(!hold(400,1).armed,"held high at start");
    pilot_frame(.0009,.2f,0,0,0,0);
    hold(199,0);
    check(!pilot_frame(.0002,0,0,0,0,0).ready,"partial off-centre tick");
    pilot_reset();
    check(!hold(199,0).ready,"premature ready");
    check(!hold(200,1).armed,"early edge");
    check(!hold(300,0,.051f).ready && !hold(300,0,0,0,.06f).ready,"off-centre");
    check(hold(200,0,.05f).ready,"ready");
    check(!hold(300,1,.25f).armed && !hold(300,1).armed,"high throttle edge");
    check(hold(200,0).ready && hold(100,1).armed,"fresh edge");
    const auto off = pilot_frame(.00025f,0,0,0,.7f,0);
    check(!off.armed && !off.throttle && !off.ready,"subtick disarm");
    check(!hold(300,1).armed,"held switch after disarm");
    auto a = fly(60);
    auto b = fly(120);
    check(a.x==b.x && a.y==b.y && a.z==b.z && a.qx==b.qx && a.qy==b.qy &&
          a.qz==b.qz && a.qw==b.qw && a.speed==b.speed && a.volts==b.volts,"cadence match");
    check(pilot_frame(.100,0,0,0,.27f,1).ticks==2100,"100 ms allowed");
    pad(pilot_frame(.1001,0,0,0,.27f,1));
    check(!hold(400,1).armed,"stale arm after stall");
    check(hold(200,0).ready && hold(100,1).armed,"re-arm after stall");
    pilot_reset();
    pad(pilot_frame(0,0,0,0,0,1));
    check(!hold(400,1).armed,"stale arm after reset");
    check(hold(200,0).ready && hold(100,1).armed,"re-arm after reset");
    pad(pilot_frame(.01,0,0,0,std::numeric_limits<float>::quiet_NaN(),1));
    demo(30);
    demo(60);
    demo(120);
    pilot_close();
    check(pilot_frame(.01,0,0,0,0,1).error && !pilot_open(),"terminal close");
    std::puts("PilotCheck PASS");
}
