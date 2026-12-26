// Standalone catalog and contact audit. Input is the text export from envelope.gd.
#include "../../src/world/Collision.hpp"
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <set>
#include <sstream>
#include <string>

namespace {
using namespace flight;
using kiln::World;

struct Range {
    double lo{1e100}, hi{-1e100};
    void put(double x) {
        if (!std::isfinite(x)) {
            std::fprintf(stderr,"Nonfinite flight metric\n");
            std::exit(1);
        }
        lo = (std::min)(lo,x);
        hi = (std::max)(hi,x);
    }
    void print(const char* units) const {
        std::printf("%-30s %.9g .. %.9g\n",units,lo,hi);
    }
};

std::string label;
bool legacy{};
int failures{};
void check(bool ok, const char* reason) {
    if (ok) return;
    if (++failures<=8) std::fprintf(stderr,"%s %s\n",label.c_str(),reason);
}
struct Summary {
    Range mass,hover,rpm,trim,drift,residual,punch,cost,peakCurrent,sag,brake,spin,spinEnd;
    Range rebound,roll,driftGround,bladeDrop,bladeRecovery,packRecovery;
    Range hardImpact,restAccel,restRate,restSpeed;
    Range hoverDrive,cell,halfThrust,softLast,hardLast,padLast,softSpeed,softRate;
    Range padImpact,padOffset,padDrift,padSpan,padTilt,padSpeed,padVertical;
    int shortfalls{},fourShortfalls{},softMiss{},hardMiss{},hardTicks{},softSamples{},padSamples{};
    std::string weakest;
    double restVelocity2{};
    int restSamples{};
    void print() const {
        mass.print("mass kg");
        hover.print("hover command %");
        rpm.print("hover mean RPM");
        trim.print("hover rate magnitude dps");
        drift.print("hover vertical speed m/s");
        residual.print("max absolute bus residual V");
        punch.print("full step at 200 ms m/s");
        cost.print("500 ms use mAh");
        peakCurrent.print("peak pack current A");
        sag.print("peak instantaneous sag V");
        brake.print("mean RPM 300 ms after cut");
        packRecovery.print("300 ms voltage rebound V");
        spin.print("spin arrest ms");
        spinEnd.print("rate after recovery dps");
        rebound.print("ground impact m/s");
        roll.print(legacy?"settled rate dps":"1 s rate dps");
        driftGround.print(legacy?"settled speed m/s":"1 s speed m/s");
        bladeDrop.print("FR strike loss %");
        bladeRecovery.print("FR recovery to 90% ms");
        hardImpact.print("hard impact m/s");
        restAccel.print("supported force g");
        restRate.print("supported rate dps");
        restSpeed.print("supported speed mm/s");
        if (restSamples) std::printf("hard drop tail RMS speed %.6f mm/s (%d samples)\n",
                                    1000*std::sqrt(restVelocity2/restSamples),restSamples);
        if (legacy) return;
        hoverDrive.print("hover mean drive %");
        cell.print("min loaded V per cell");
        halfThrust.print("50% drive thrust/weight");
        std::printf("50%% drive below weight %d (%d on 4S), lowest ratio %s\n",
                    shortfalls,fourShortfalls,weakest.c_str());
        softLast.print("drop last excursion ms");
        hardLast.print("hard last excursion ms");
        softSpeed.print("drop tail speed mm/s");
        softRate.print("drop tail rate dps");
        std::printf("At 1 s %d misses, hard 2-3 s %d builds / %d ticks, drop tail %d samples\n",
                    softMiss,hardMiss,hardTicks,softSamples);
        padImpact.print("pad peak impact m/s");
        padOffset.print("pad 0-3 s offset mm");
        padDrift.print("pad 1-3 s drift mm");
        padSpan.print("pad 1-3 s height span mm");
        padTilt.print("pad 1-3 s tilt deg");
        padSpeed.print("pad 1-3 s speed mm/s");
        padVertical.print("pad 1-3 s abs vertical mm/s");
        padLast.print("pad last excursion ms");
        std::printf("Disarmed pad %d ticks\n",padSamples);
    }
};

double mean(const Motors& m) { return .25*(m[0]+m[1]+m[2]+m[3]); }

void air(const Config& c, Summary& summary) {
    Model m(c);
    State& s=m.state;
    const double h=m.hoverThrottle();
    summary.mass.put(c.massKg);
    summary.hover.put(h*100);
    m.primeHover();
    check(h>0 && h<1,"hover control authority");
    summary.hoverDrive.put(mean(s.motor)*100);
    summary.rpm.put(mean(s.rpm));
    for (int tick=0; tick<1000; ++tick) m.step({0,0,0,h,true});
    summary.trim.put(m.ratesDps().length());
    summary.drift.put(s.velocity.y);
    check(std::abs(s.velocity.y)<.20 && m.ratesDps().length()<1.5, "hover trim");

    m.reset();
    m.primeHover();
    double error=0, peak=0, drop=0, consumed=0, low=0, minVoltage=100;
    for (int tick=0; tick<500; ++tick) {
        const double v0=m.openCircuit()-s.polarization;
        const double r=c.resistanceOhm*(.82+.30*sq(1-s.soc));
        m.step({0,0,0,tick<200?1.:0.,true});
        error=(std::max)(error,std::abs(s.voltage+r*s.current-v0));
        peak=(std::max)(peak,s.current);
        minVoltage=(std::min)(minVoltage,s.voltage);
        drop=(std::max)(drop,v0-s.voltage);
        consumed+=s.current*dt/3.6;
        if (tick==199) {
            summary.punch.put(s.velocity.y);
            check(s.velocity.y>0,"climb after punch");
            low=s.voltage;
        }
        for (double amps : s.phaseA)
            check(amps>=-.55*c.escAmps && amps<=c.escAmps,"phase current bound");
        check(s.voltage>0 && s.current>=0 && s.voltage<=v0+1e-6,"loaded bus bounds");
    }
    summary.residual.put(error);
    summary.cell.put(minVoltage/c.cells);
    summary.peakCurrent.put(peak);
    summary.sag.put(drop);
    summary.cost.put(consumed);
    summary.brake.put(mean(s.rpm));
    summary.packRecovery.put(s.voltage-low);
    check(s.voltage>low,"voltage recovery after cut");
    check(error<1e-6 && std::abs(consumed-s.usedMah)<1e-8,"pack balance");

    // Deliberately upset all axes. Zero sticks command a rate arrest, with
    // no command or comparison to a level attitude.
    m.reset();
    m.primeHover();
    s.omega=degToRad*Vec3{450,900,-750};
    int last=0;
    for (int tick=0; tick<1200; ++tick) {
        m.step({0,0,0,h,true});
        if (m.ratesDps().length()>10) last=tick+1;
    }
    summary.spin.put(last);
    summary.spinEnd.put(m.ratesDps().length());
    check(last<1100 && m.ratesDps().length()<5,"spin arrest");
    if (legacy) return;

    // A deliberately low optional motor limit may leave too little thrust.
    // Report the deficit separately from the stock full-power flight gates.
    m.reset();
    const Motors half{.5,.5,.5,.5};
    for (int tick=0; tick<500; ++tick) {
        s.velocity={};
        s.omega={};
        s.attitude={};
        m.step({0,0,0,0,true},{},&half);
    }
    const double ratio=4*mean(s.thrustN)/(c.massKg*gravity);
    if (ratio<summary.halfThrust.lo) summary.weakest=label;
    summary.halfThrust.put(ratio);
    if (ratio<1) {
        ++summary.shortfalls;
        if (c.cells==4) ++summary.fourShortfalls;
    }
    check(ratio>0 && mean(s.motor)==.5,"invalid restrained motor test");
}

void hardDrop(const Config& c, const World& floor, Summary& summary) {
    Model m(c);
    State& s=m.state;
    m.reset({0,.38,0});
    s.velocity.y=-12;
    double impact=0;
    int last=0,misses=0;
    for (int t=1; t<=(legacy?3000:4000); ++t) {
        const Vec3 p=s.position;
        const Quat q=s.attitude;
        m.step({});
        const double hit=floor.resolve(m,p,q);
        impact=(std::max)(impact,hit);
        check(s.position.y>.03 && std::isfinite(s.velocity.length()),"floor penetration after hard drop");
        const bool slow=s.velocity.length()<gravity*dt;
        const bool stable=slow && m.ratesDps().length()<5 && hit>0;
        if (!stable) last=t;
        if (t>2000 && t<=3000 && !slow) ++misses;
        if (t<=(legacy?2000:3000)) continue;
        summary.restAccel.put(s.specificForce.length()/gravity);
        summary.restSpeed.put(1000*s.velocity.length());
        summary.restRate.put(m.ratesDps().length());
        summary.restVelocity2+=s.velocity.lengthSq();
        ++summary.restSamples;
        // Total speed alone cannot distinguish rolling from free fall.
        check(legacy?slow:stable,"unstable hard-drop tail");
    }
    if (!legacy && misses) {
        ++summary.hardMiss;
        summary.hardTicks+=misses;
        std::printf("TRANSIENT %s hard 2-3 s %d speed misses, last excursion %d ms\n",label.c_str(),misses,last);
    }
    summary.hardLast.put(last);
    summary.hardImpact.put(impact);
    check(impact>12 && impact<12.5,"abrupt floor impact");
}

void pad(const Config& c, const World& floor, Summary& summary) {
    Model m(c);
    m.reset({0,.072+(std::max)(0.,c.cg.y),0});
    State& s=m.state;
    Vec3 origin{};
    Range height;
    double peak=0;
    int last=0;
    for (int t=1;t<=3000;++t) {
        const Vec3 p=s.position;
        const Quat q=s.attitude;
        m.step({0,0,0,0,false});
        const double hit=floor.resolve(m,p,q);
        peak=(std::max)(peak,hit);
        ++summary.padSamples;
        check(s.motor==Motors{} && s.thrustN==Motors{} && s.rpm==Motors{} && s.duty==Motors{},
              "disarmed motor output");
        check(s.position.y>.06 && s.position.y<.09,"launch outside pad height");
        const double speed=s.velocity.length();
        if (hit<=0 || speed>=gravity*dt || m.ratesDps().length()>=5) last=t;
        summary.padOffset.put(1000*std::hypot(s.position.x,s.position.z));
        if (t==1000) origin=s.position;
        if (t<=1000) continue;
        check(hit>0,"disarmed pad support lost");
        height.put(s.position.y);
        summary.padSpeed.put(1000*speed);
        summary.padVertical.put(1000*std::abs(s.velocity.y));
        summary.padTilt.put(radToDeg*std::acos(bounded(s.attitude.rotate({0,1,0}).y,-1,1)));
        summary.padDrift.put(1000*std::hypot(s.position.x-origin.x,s.position.z-origin.z));
    }
    summary.padSpan.put(1000*(height.hi-height.lo));
    summary.padLast.put(last);
    summary.padImpact.put(peak);
    check(peak>0 && peak<.4 && height.hi-height.lo<.00001 && last<3000,"unstable launch");
    if (label=="standard/yard225/m1850/tri43/p1300/fifty" ||
        label=="loaded/light215/m1850/tri43/rl3/compact" ||
        label=="loaded/light215/m2020/hqv2/p4s1500/mini45") {
        for (int t=3001;t<=60000;++t) {
            const Vec3 p=s.position;
            const Quat q=s.attitude;
            m.step({});
            check(floor.resolve(m,p,q)>0 && s.motor==Motors{} && s.rpm==Motors{},"long pad support");
        }
        std::printf("PAD 60 s %s offset %.4f mm\n",label.c_str(),1000*std::hypot(s.position.x,s.position.z));
    }
}

void contact(const Config& c, Summary& summary, bool testHardDrop) {
    World floor;
    floor.add({-6,0,-6},{6,0,-6},{6,0,6});
    floor.add({6,0,6},{-6,0,6},{-6,0,-6});
    floor.bake();
    if (testHardDrop) hardDrop(c,floor,summary);
    if (!legacy) pad(c,floor,summary);
    Model m(c);
    State& s=m.state;
    m.reset({0,.38,0});
    double peak=0;
    int last=0;
    for (int t=1; t<=(legacy?1000:4000); ++t) {
        const Vec3 p=s.position;
        const Quat q=s.attitude;
        m.step({});
        const double hit=floor.resolve(m,p,q);
        peak=(std::max)(peak,hit);
        const double speed=s.velocity.length(),rate=m.ratesDps().length();
        const bool slow=speed<gravity*dt && rate<5;
        if (!slow || hit<=0) last=t;
        if (t==1000) {
            summary.roll.put(rate);
            summary.driftGround.put(speed);
            check(peak>2 && peak<3 && s.position.y>.055 && s.position.y<.10,"floor contact");
            if (legacy) check(slow,"rest after drop");
            else if (!slow) ++summary.softMiss;
        }
        if (t>3000) {
            check(slow && hit>0 && s.position.y>.055 && s.position.y<.10,"unstable drop tail");
            summary.softSpeed.put(1000*speed);
            summary.softRate.put(rate);
            ++summary.softSamples;
        }
    }
    if (!legacy && last>=1000)
        std::printf("TRANSIENT %s drop last excursion %d ms\n",label.c_str(),last);
    summary.softLast.put(last);
    summary.rebound.put(peak);

    World panel;
    panel.add({0,.96,-.12},{0,1.04,-.12},{0,1.04,-.04});
    panel.add({0,1.04,-.04},{0,.96,-.04},{0,.96,-.12});
    panel.bake();
    const double span=m.motorLocation(1).x+c.propInches*.0127-c.cg.x;
    for (bool out : {false,true}) {
        m.config.propsOut=out;
        m.reset({-span-.002,1,0});
        m.primeHover();
        s.velocity.x=4;
        const Vec3 p=s.position;
        const Quat q=s.attitude;
        const Motors drive=s.motor;
        m.step({0,0,0,0,true},{},&drive);
        const Motors before=s.rpm;
        const double contactSpeed=panel.resolve(m,p,q);
        check(contactSpeed>3.9 && contactSpeed<4.1,"front right rim panel contact");
        check(s.rpm[1]<before[1] && s.rpm[1]>=0,"blade slowdown");
        for (int j : {0,2,3}) check(s.rpm[j]==before[j],"other motors retain speed");
        summary.bladeDrop.put(100*(1-s.rpm[1]/before[1]));
        // Isolate drive recovery by releasing the panel and restraining the
        // frame in still air. All commanded motor duties remain unchanged.
        int ms=0;
        while (s.rpm[1]<.90*before[1] && ms<300) {
            s.velocity={};
            s.omega={};
            m.step({0,0,0,0,true},{},&drive);
            ++ms;
        }
        summary.bladeRecovery.put(ms);
        check(ms>0 && ms<300,"recovery after blade release");
    }
}

Config parse(const std::string& row) {
    std::istringstream in(row);
    Config c;
    label.clear();
    for (int i=0; i<6; ++i) {
        std::string word;
        in >> word;
        if (i) label+="/";
        label+=word;
    }
    in >> c.massKg >> c.cg.x >> c.cg.y >> c.cg.z >> c.inertia.x >> c.inertia.y >> c.inertia.z
       >> c.dragArea.x >> c.dragArea.y >> c.dragArea.z >> c.wheelbaseM >> c.kv
       >> c.rotorInertia >> c.windingOhm >> c.propInches >> c.pitchInches >> c.blades >> c.cells
       >> c.capacityMah >> c.resistanceOhm >> c.escAmps >> c.avionicsWatts >> c.xing5140Fit;
    std::string extra;
    if (!in || in>>extra || c.massKg<=0 || c.rotorInertia<=0 || (c.cells!=4 && c.cells!=6)) {
        std::fprintf(stderr,"Bad fixture %s\n",label.c_str());
        std::exit(1);
    }
    return c;
}
}

int main(int argc, char** argv) {
    legacy=argc==3 && std::string(argv[2])=="--legacy";
    if (argc!=2 && !legacy) {
        std::fprintf(stderr,"Pass fixtures.txt or fixtures.txt.legacy --legacy from envelope.gd\n");
        return 2;
    }
    std::ifstream input(argv[1]);
    if (!input) return 2;
    std::string row;
    std::set<std::string> labels;
    Summary result;
    int standard=0,light=0,loaded=0,four=0,large=0;
    while (std::getline(input,row)) {
        const Config c=parse(row);
        check(labels.insert(label).second,"duplicate fixture");
        if (label.rfind("standard/",0)==0) ++standard;
        if (label.rfind("light/",0)==0) ++light;
        if (label.rfind("loaded/",0)==0) ++loaded;
        if (c.cells==4) ++four;
        if (c.propInches>5.1) ++large;
        air(c,result);
        // Stride across the matrix so all five powertrain axes vary between
        // the hard drop tests. The normal drop runs on every aircraft.
        contact(c,result,(labels.size()-1)%11==0);
    }
    check(input.eof(),"fixture read error");
    if (legacy) {
        check(labels.size()==2592 && standard==864 && light==864 && loaded==864 &&
              four==0 && large==0 && result.restSamples==236000,"legacy coverage");
    } else {
        check(labels.size()==18630 && standard==6086 && light==6458 && loaded==6086 &&
              four==3654 && large==1074,"catalog coverage");
        check(result.restSamples==1694000 && result.softSamples==18630000 &&
              result.padSamples==55890000,"time window coverage");
        check(result.padOffset.hi<4 && result.padDrift.hi<1.5 && result.padTilt.hi<1.5,
              "short-term pad displacement or tilt");
    }
    result.print();
    std::printf("ENVELOPE %s %zu catalog builds, %d failures\n",
                failures?"FAIL":"PASS",labels.size(),failures);
    return failures?1:0;
}
