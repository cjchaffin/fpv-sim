// Frozen K5 scenarios from 1.5.1-rc5 / 028abd3. Run one per process.
// Read no reference data. One firmware step and one external-motor step per ms.
#include "src/flight/Flight.hpp"
#ifdef BF_STATIC
#include "src/StaticControllerModule.hpp"
using Host = kiln::StaticControllerModule;
#else
#include "src/ControllerModule.hpp"
using Host = kiln::ControllerModule;
#endif
#ifdef KILN_APPLE_TRANSPORT
#include "tests/ios/network.h"
#endif
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <fstream>
#include <algorithm>
using namespace flight;
static_assert(sizeof(bf_input)==120 && sizeof(bf_output)==68 && BF_ABI==1);
static_assert(dt==0.001);
#include "K5.hpp"
static Controls pilot(int t, int scenario) {
    Controls c{};
    c.armed=t>=300 && t<2800;
    if (t<500 || !c.armed) return c;
    c.throttle=t<800 ? .45 : .27;
    auto pulse=[t](int a){return t<a || t>=a+320 ? 0 : t<a+160 ? 1 : -1;};
    if (scenario==1) {
        c.roll=.33*pulse(900); c.pitch=.31*pulse(1400); c.yaw=.38*pulse(1900);
    } else if (scenario==2) {
        c.pitch=.22*pulse(900); c.roll=-.18*pulse(1370);
        if (t>=1400 && t<1830) c.throttle=0;
        if (t>=1830 && t<2080) c.throttle=.57;
    }
    return c;
}
static void require(bool ok, int t, const char* what) {
    if (!ok) { std::fprintf(stderr,"FAIL tick %d: %s\n",t,what); std::exit(1); }
}
int main(int argc,char** argv) {
    if(argc!=3 || std::strlen(argv[1])!=1 || argv[1][0]<'0' || argv[1][0]>'2'){
        std::fprintf(stderr,"usage: closed_loop 0|1|2 NEW.bin\n"); return 2;
    }
    const int scenario=argv[1][0]-'0';
    require(!std::ifstream(argv[2],std::ios::binary).good(),-1,"output exists");
    std::ofstream trace(argv[2],std::ios::binary);
    Host host;
    require(host.acquire()==BF_OK,-1,"acquire");
    require(trace.good() && host.bf_abi()==1 && host.bf_open(":demo:",0)==BF_OK,-1,"open");
    require(host.bf_port()==0 && host.bf_reset()==BF_OK,-1,"reset or port");
#ifdef KILN_FLIGHT_ONLY
    bf_settings settings{};
    bf_input sample{};
    bf_output reply{};
    require(host.bf_get_settings(&settings)==BF_REJECTED &&
            host.bf_step_mode(&sample,&reply,BF_MODE_ANGLE)==BF_REJECTED &&
            host.bf_configurator(0)==BF_REJECTED && host.bf_port()==0,
            -1,"flight-only capabilities");
#endif
    Model m(k5()); constexpr double pad=.065;
    m.reset({0,pad,0});
    double top=0,minV=26, peak[3]{};
    int first=-1,last=-1;
    auto& s=m.state;
    for (int t=0;t<3000;t++) {
        const Controls rc=pilot(t,scenario);
        const auto rates=m.ratesDps();
        bf_input in{}; bf_output out{};
        in.roll=float(rc.roll); in.pitch=float(rc.pitch); in.yaw=float(rc.yaw);
        in.throttle=float(rc.throttle); in.arm=rc.armed;
        for(int i=0;i<3;i++){
            in.gyro_dps[i]=float(rates[i]); in.accel[i]=float(s.specificForce[i]);
            in.position[i]=float(s.position[i]); in.velocity[i]=float(s.velocity[i]);
            peak[i]=std::max(peak[i],std::abs(rates[i]));
        }
        in.attitude[0]=float(s.attitude.x); in.attitude[1]=float(s.attitude.y);
        in.attitude[2]=float(s.attitude.z); in.attitude[3]=float(s.attitude.w);
        for(int i=0;i<4;i++) in.rpm[i]=float(s.rpm[i]);
        in.volts=float(s.voltage); in.open_volts=float(m.openCircuit());
        in.amps=float(s.current); in.mah=float(s.usedMah); in.cells=m.config.cells;
        require(host.bf_step(&in,&out)==BF_OK,t,"firmware");
        require(!out.clients && !out.failsafe && !(out.modes&3) && !host.bf_port(),t,"status");
#ifdef KILN_APPLE_TRANSPORT
        require(check_transport(t),t,"transport");
#endif
        if(out.armed){if(first<0)first=t; last=t;}
        if(t>=500 && t<2800) require(out.armed,t,"disarmed during flight");
        Controls drive=rc; drive.armed=rc.armed && out.armed && !out.failsafe;
        m.config.propsOut=out.props_out!=0;
        Motors motors{};
        for(int i=0;i<4;i++){
            require(out.motor[i]>=0 && out.motor[i]<=1,t,"motor range");
            motors[i]=drive.armed ? out.motor[i] : 0.;
        }
        Environment env{}; env.heightAboveSurface=s.position.y;
        if(scenario==2 && t>=900 && t<2350) {
            env.wind={2.5,0,-1.0}; env.turbulence=.35;
        }
        m.step(drive,env,&motors);
        // Synthetic flat launch stand only. No game map, friction or renderer.
        if(s.position.y<pad) {
            s.position.y=pad;
            m.contact({0,-s.velocity.y,0}); s.velocity.y=0;
        }
        require(s.tick==unsigned(t+1) && std::isfinite(s.position.length()) &&
                std::isfinite(s.velocity.length()) && s.voltage>0,t,"state");
        top=std::max(top,s.position.y); minV=std::min(minV,s.voltage);
        const std::uint32_t index=std::uint32_t(t);
        trace.write(reinterpret_cast<const char*>(&index),4);
        trace.write(reinterpret_cast<const char*>(&in),sizeof in);
        trace.write(reinterpret_cast<const char*>(&out),sizeof out);
    }
#ifdef KILN_APPLE_TRANSPORT
    // Exercise the same resident firmware again after the frozen trace is complete.
    trace.flush();
    std::ifstream replay(argv[2],std::ios::binary);
    require(host.bf_reset()==BF_OK,3000,"warm reset");
    for(int t=0;t<600;++t){
        bf_input input{};
        bf_output result{};
        replay.seekg(t*(4+sizeof(input)+sizeof(result))+4);
        replay.read(reinterpret_cast<char*>(&input),sizeof(input));
        require(replay.good() && host.bf_step(&input,&result)==BF_OK,t,"warm step");
        require(!result.clients && !result.failsafe && !(result.modes&3) &&
                !host.bf_port() && check_transport(t),t,"warm status");
        if(t<300) require(!result.armed,t,"premature arm");
        if(t>=500) require(result.armed,t,"warm re-arm");
    }
    require(host.bf_reset()==BF_OK,3600,"reset armed");
#endif
    require(host.release()==BF_OK,3000,"shutdown");
#ifdef KILN_FLIGHT_ONLY
    require(host.acquire()==BF_BUSY && !host.ready(),3000,"static restart");
#endif
    trace.close();
    require(trace.good() && first>=300 && last<2999 && top>1 && s.usedMah>0,3000,"flight");
    if(scenario==1)require(peak[0]>20 && peak[1]>20 && peak[2]>20,3000,"axis motion");
    std::printf("case %d armed %d..%d peakY %.3f minV %.3f mAh %.3f rates %.1f %.1f %.1f\n",
        scenario,first,last,top,minV,s.usedMah,peak[0],peak[1],peak[2]);
}
