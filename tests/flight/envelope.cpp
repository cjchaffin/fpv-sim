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
int failures{};
void check(bool ok, const char* reason) {
    if (ok) return;
    if (++failures<=8) std::fprintf(stderr,"%s %s\n",label.c_str(),reason);
}
struct Summary {
    Range mass,hover,rpm,trim,drift,residual,punch,cost,peakCurrent,sag,brake,spin,spinEnd;
    Range rebound,roll,driftGround,bladeDrop,bladeRecovery,packRecovery;
    Range hardImpact,restAccel,restRate,restSpeed;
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
        roll.print("settled rate dps");
        driftGround.print("settled speed m/s");
        bladeDrop.print("FR strike loss %");
        bladeRecovery.print("FR recovery to 90% ms");
        hardImpact.print("hard impact m/s");
        restAccel.print("supported force g");
        restRate.print("supported rate dps");
        restSpeed.print("supported speed mm/s");
        if (restSamples) std::printf("hard drop tail RMS speed %.6f mm/s (%d samples)\n",
                                    1000*std::sqrt(restVelocity2/restSamples),restSamples);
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
    summary.rpm.put(mean(s.rpm));
    for (int tick=0; tick<1000; ++tick) m.step({0,0,0,h,true});
    summary.trim.put(m.ratesDps().length());
    summary.drift.put(s.velocity.y);
    check(std::abs(s.velocity.y)<.20 && m.ratesDps().length()<1.5, "hover trim");

    m.reset();
    m.primeHover();
    double error=0, peak=0, drop=0, consumed=0, low=0;
    for (int tick=0; tick<500; ++tick) {
        const double v0=m.openCircuit()-s.polarization;
        const double r=c.resistanceOhm*(.82+.30*sq(1-s.soc));
        m.step({0,0,0,tick<200?1.:0.,true});
        error=(std::max)(error,std::abs(s.voltage+r*s.current-v0));
        peak=(std::max)(peak,s.current);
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
}

void hardDrop(const Config& c, const World& floor, Summary& summary) {
    Model m(c);
    State& s=m.state;
    m.reset({0,.38,0});
    s.velocity.y=-12;
    double impact=0;
    for (int t=0; t<3000; ++t) {
        const Vec3 p=s.position;
        const Quat q=s.attitude;
        m.step({});
        impact=(std::max)(impact,floor.resolve(m,p,q));
        check(s.position.y>.03 && std::isfinite(s.velocity.length()),"floor penetration after hard drop");
        if (t<2000) continue;
        summary.restAccel.put(s.specificForce.length()/gravity);
        summary.restSpeed.put(1000*s.velocity.length());
        summary.restRate.put(m.ratesDps().length());
        summary.restVelocity2+=s.velocity.lengthSq();
        ++summary.restSamples;
        // A free 1 ms gravity step reaches 9.81 mm/s. A supported craft
        // repeatedly crossing that threshold is unloading between contacts.
        check(s.velocity.length()<gravity*dt,"support unloads between steps");
    }
    summary.hardImpact.put(impact);
    check(impact>12 && impact<12.5,"abrupt floor impact");
}

void contact(const Config& c, Summary& summary, bool testHardDrop) {
    World floor;
    floor.add({-6,0,-6},{6,0,-6},{6,0,6});
    floor.add({6,0,6},{-6,0,6},{-6,0,-6});
    floor.bake();
    if (testHardDrop) hardDrop(c,floor,summary);
    Model m(c);
    State& s=m.state;
    m.reset({0,.38,0});
    double peak=0;
    for (int tick=0; tick<1000; ++tick) {
        const Vec3 p=s.position;
        const Quat q=s.attitude;
        m.step({});
        peak=(std::max)(peak,floor.resolve(m,p,q));
    }
    summary.rebound.put(peak);
    summary.roll.put(m.ratesDps().length());
    summary.driftGround.put(s.velocity.length());
    check(peak>2 && peak<3 && s.position.y>.055 && s.position.y<.10,"floor contact");
    check(s.velocity.length()<gravity*dt && m.ratesDps().length()<5,"rest after drop");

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
    if (!in || c.massKg<=0 || c.rotorInertia<=0) {
        std::fprintf(stderr,"Bad fixture %s\n",label.c_str());
        std::exit(1);
    }
    return c;
}
}

int main(int argc, char** argv) {
    if (argc!=2) {
        std::fprintf(stderr,"Pass the fixture list from envelope.gd\n");
        return 2;
    }
    std::ifstream input(argv[1]);
    std::string row;
    std::set<std::string> labels;
    Summary result;
    while (std::getline(input,row)) {
        const Config c=parse(row);
        check(labels.insert(label).second,"duplicate fixture");
        air(c,result);
        // Stride across the matrix so all five powertrain axes vary between
        // the longer drop tests. The 1 s drop still runs on every aircraft.
        contact(c,result,(labels.size()-1)%11==0);
    }
    check(labels.size()==2592,"catalog coverage changed, check fixture matrix");
    result.print();
    std::printf("ENVELOPE %s %zu catalog builds, %d failures\n",
                failures?"FAIL":"PASS",labels.size(),failures);
    return failures?1:0;
}
