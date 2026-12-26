// Closed-loop Win64 integration check. Supply a NEW absolute local scratch directory.
#include "../../src/flight/Flight.hpp"
#include "../../firmware/bf_flight.h"
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <string>

namespace {
using namespace flight;
void require(bool good, const char* reason) {
    if (good) return;
    std::fprintf(stderr, "FAIL %s | %s | arm: %s\n", reason,bf_last_error(),bf_arm_reason());
    bf_close();
    std::exit(1);
}
void put(float (&a)[3], Vec3 v) {
    a[0]=float(v.x); a[1]=float(v.y); a[2]=float(v.z);
}
bf_output tick(Model& m, Controls sticks) {
    State& s=m.state;
    bf_input in{};
    in.arm=sticks.armed;
    in.roll=float(sticks.roll); in.pitch=float(sticks.pitch); in.yaw=float(sticks.yaw);
    in.throttle=float(sticks.throttle);
    put(in.gyro_dps,m.ratesDps()); put(in.accel,s.specificForce);
    put(in.position,s.position); put(in.velocity,s.velocity);
    in.attitude[0]=float(s.attitude.x); in.attitude[1]=float(s.attitude.y);
    in.attitude[2]=float(s.attitude.z); in.attitude[3]=float(s.attitude.w);
    in.volts=float(s.voltage); in.open_volts=float(m.openCircuit());
    in.amps=float(s.current); in.mah=float(s.usedMah); in.cells=m.config.cells;
    for (int i=0;i<4;++i) in.rpm[i]=float(s.rpm[i]);
    bf_output out{};
    require(bf_step(&in,&out)==BF_OK,"firmware tick");
    Controls drive{};
    drive.armed=out.armed && in.arm && !out.failsafe;
    m.config.propsOut=out.props_out!=0;
    Motors motors{};
    for (int i=0;i<4;++i) motors[i]=out.motor[i];
    m.step(drive,{},&motors);
    if (s.position.y<0) {
        s.position.y=0;
        m.contact({0,-s.velocity.y,0});
        s.velocity.y=0;
    }
    return out;
}
void arm(Model& m) {
    m.reset();
    for(int i=0;i<80;++i) tick(m,{});
    bf_output status{};
    for(int i=0;i<120;++i) status=tick(m,{0,0,0,0,true});
    require(status.armed!=0 && !status.failsafe,"virtual arm");
}
void exercise(Model& m, int axis, bool verbose) {
    arm(m);
    const double request = axis==2?560:700;
    double peak=0, tracking=0, stop=0, unwanted=0;
    int count=0, first=0;
    for(int i=0;i<1850;++i) {
        const double stick=i<500?0:i<850?1:i<1200?-1:0;
        Controls c{0,0,0,i<300?0.45:0.315,true};
        if(axis==0)c.roll=stick;
        if(axis==1)c.pitch=stick;
        if(axis==2)c.yaw=stick;
        bf_output out=tick(m,c);
        const Vec3 gyro=m.ratesDps();
        if (verbose && (i%25==0 || !out.armed)) {
            std::printf("%4d set %6.1f gyro %7.1f %7.1f %7.1f read %7.1f motor %.2f %.2f %.2f %.2f height %.1f flags %u\n",
                i,out.setpoint_dps[axis],gyro.x,gyro.y,gyro.z,out.gyro_dps[axis],
                out.motor[0],out.motor[1],out.motor[2],out.motor[3],m.state.position.y,out.arming_disabled);
        }
        require(out.armed && !out.failsafe,"unexpected disarm");
        require(std::isfinite(gyro.length()),"nonfinite gyro");
        for (int j=0;j<3;++j) if(j!=axis) unwanted=(std::max)(unwanted,std::abs(gyro[j]));
        peak=(std::max)(peak,std::abs(gyro[axis]));
        if(i>=500 && gyro[axis]>0.5*request && first==0)first=i-500;
        if((i>=690 && i<850) || (i>=1040 && i<1200)){
            tracking+=sq(gyro[axis]-stick*request);
            ++count;
        }
        if(i>=1600)stop=(std::max)(stop,std::abs(gyro[axis]));
    }
    const double rms=std::sqrt(tracking/count);
    std::printf("axis %d, 50%% rise %d ms, peak %.1f, tracking RMS %.2f, centred peak %.2f, off-axis peak %.2f deg/s\n",
        axis, first,peak,rms,stop,unwanted);
    require(first>0 && first<150,"pitch/roll/yaw sign or rise time");
    require(peak<request*1.4 && rms<75,"closed-loop tracking");
    require(stop<40 && unwanted<100,"closed-loop settling and axis isolation");
    bf_output out{};
    for(int i=0;i<100;++i)out=tick(m,{});
    require(!out.armed,"disarm");
    require(bf_reset()==BF_OK,"firmware reset");
}

void endurance(Model& m, bool verbose) {
    arm(m);
    // A high test stand leaves room for a blind script with no altitude control.
    m.state.position.y=1200;
    double peak=0, err=0, volts=30, current=0;
    for(int i=0; i<30000; ++i) {
        const double t=i*dt;
        Controls c{0.88*std::sin(6.32*t),0.72*std::sin(4.19*t),0.67*std::sin(3.1*t),
                   0.35+0.28*std::sin(2.5*t),true};
        if (i%4000>3200)c.throttle=0;
        if (i%4000>=3000 && i%4000<=3200)c.throttle=0.94;
        const auto out=tick(m,c);
        const Vec3 rates=m.ratesDps();
        if (verbose && (i%1000==0 || !out.armed))
            std::printf("stress %5d, gyro %.1f %.1f %.1f, %.2f V, flags %u\n",
                       i,rates.x,rates.y,rates.z,m.state.voltage,out.arming_disabled);
        require(out.armed && !out.failsafe,"disarm during multi-axis flight");
        require(std::isfinite(rates.length()) && m.state.position.y>0,"multi-axis flight diverged");
        for (int j=0;j<3;++j) {
            peak=(std::max)(peak,std::abs(rates[j]));
            err+=sq(rates[j]-out.setpoint_dps[j]);
        }
        volts=(std::min)(volts,m.state.voltage);
        current=(std::max)(current,m.state.current);
    }
    std::printf("30s combined flight: peak %.1f dps, dynamic rms %.2f dps, min %.2fV, peak %.1fA, %.1fmAh\n",
        peak,std::sqrt(err/90000),volts,current,m.state.usedMah);
    require(peak<1200 && std::sqrt(err/90000)<100,"combined trace tracking");
    for(int i=0;i<100;++i)tick(m,{});
    require(bf_reset()==BF_OK,"combined trace reset");
}

// Supplement the cold-start host route with an identical entry state. The
// host deliberately offers no teleport/velocity setter in its game interface.
void coast(Model& m, const char* fixture) {
    auto& c=m.config;
    // Same order as replay.gd fixture(). Only the three stock-drive cases.
    std::ifstream f(fixture);
    f>>c.massKg>>c.cg.x>>c.cg.y>>c.cg.z
     >>c.inertia.x>>c.inertia.y>>c.inertia.z>>c.dragArea.x>>c.dragArea.y>>c.dragArea.z
     >>c.wheelbaseM>>c.kv>>c.propInches>>c.pitchInches>>c.blades>>c.cells
     >>c.capacityMah>>c.resistanceOhm>>c.escAmps>>c.windingOhm>>c.rotorInertia>>c.avionicsWatts;
    require(bool(f) && c.massKg>=.66 && c.massKg<=.73 && c.kv==1850 && c.cells==6 &&
            c.blades==3 && c.escAmps==50 && std::abs(c.propInches-5.1)<1e-6,"catalog fixture");
    arm(m);
    Model reference;
    reference.reset({0,20,0});
    reference.primeHover();
    // Simulate a rigid support for 350 ms so all firmware instances see
    // stationary level sensors and the same preceding throttle and RPM.
    for (int i=0; i<350; ++i) {
        m.state=reference.state;
        const auto out=tick(m,{0,0,0,.254,true});
        require(out.armed && !out.failsafe,"fixed-speed warmup");
    }
    m.state=reference.state;
    m.state.velocity={0,0,-18};
    double low=20, coastM=0, lossM=0;
    int arrest=0;
    for (int i=1; i<=1550; ++i) {
        const auto out=tick(m,{0,0,0,i<=800 ? 0.0 : 0.70,true});
        require(out.armed && !out.failsafe && m.state.position.y>0,"controlled flight");
        low=(std::min)(low,m.state.position.y);
        if (i==800) {
            require(m.state.velocity.y<0,"descent before catch");
            coastM=-m.state.position.z;
            lossM=20-m.state.position.y;
        }
        if (i>800 && arrest==0 && m.state.velocity.y>=0) arrest=i-800;
    }
    require(arrest>0 && arrest<500 && coastM>10 && coastM<14.4 && lossM>1.0,
            "fixed-speed recovery");
    std::printf("COAST {\"coast_m\":%.6f,\"loss_m\":%.6f,\"arrest_ms\":%d,"
                "\"total_loss_m\":%.6f,\"entry_rpm\":%.3f}\n",
                coastM,lossM,arrest,20-low,reference.state.rpm[0]);
}
}

int main(int argc,char**argv){
    if(argc<2 || !std::filesystem::path(argv[1]).is_absolute() || std::filesystem::exists(argv[1])) {
        std::fprintf(stderr,"Supply a NEW absolute scratch directory for this test.\n");
        return 2;
    }
    const bool controlled=argc==4 && std::string(argv[2])=="--coast";
    require(bf_open(argv[1],controlled ? 1 : 0)==BF_OK,"fresh profile");
    require(bf_port()==0,"no network listener");
    std::printf("%s\n",bf_version());
    flight::Model m;
    if(controlled) {
        coast(m,argv[3]);
        bf_close();
        return 0;
    }
    for(int i=0;i<3;++i) exercise(m,i,argc>2);
    endurance(m,argc>2);
    bf_close();
    std::printf("BF FLIGHT PASS\n");
}
