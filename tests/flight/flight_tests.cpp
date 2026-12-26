// Run from an arbitrary working directory. No files, display, controller or firmware required.
#include "../../src/flight/Flight.hpp"
#include <chrono>
#include <cstdio>
#include <cstdlib>

namespace {
using namespace flight;
int checks = 0;
void check(bool ok, const char* label) {
    ++checks;
    if (!ok) {
        std::fprintf(stderr, "FAIL: %s\n", label);
        std::exit(1);
    }
}
bool near(double x, double y, double eps = 1e-9) { return std::abs(x-y) <= eps; }
void advance(Model& m, int ms, Controls c = {}, Environment e = {}) {
    for (int i=0; i<ms; ++i) m.step(c,e);
}
Controls level(double throttle) { return {0,0,0,throttle,true}; }
double normSq(Quat q) { return q.w*q.w + q.x*q.x + q.y*q.y + q.z*q.z; }

void ratesTest() {
    Config c;
    const Controls half{0.5,-0.5,0.5,0.2,true};
    Vec3 v = commandDps(c, half);
    check(near(v.x,177.1875) && near(v.y,-177.1875), "Actual midpoint reference");
    check(near(commandDps(c,{1,1,-1}).z,-560), "Actual end stop");
    c.maxDps.x = 900;
    check(near(commandDps(c,{1}).x,900), "rate change");
    c.rateLimitDps.x = 750;
    check(near(commandDps(c,{1}).x,750), "rate cap");
    c.rateType = RateType::Betaflight;
    v = commandDps(c, half);
    check(near(v.x,78.125/0.65), "Betaflight midpoint");
    c.rcRate.x = 2.1; c.superRate.x = 0;
    check(near(commandDps(c,{1}).x,710.8), "Betaflight RC rate above two");
    c.superRate.x = 0.99;
    check(near(commandDps(c,{1}).x,750), "Betaflight high rate limit");
    for (RateType type : {RateType::Actual, RateType::Betaflight}) {
        c.rateType = type;
        double last = 0;
        for (int i=0; i<=1000; ++i) {
            const double x = i/1000.0;
            v = commandDps(c,{0,x,-x});
            check(v.y >= last && near(v.y,-commandDps(c,{0,-x,0}).y), "rate symmetry and monotonicity");
            last = v.y;
        }
    }
}

void geometryTest() {
    Model m;
    const Vec3 front{0,0,-1}, up{0,1,0}, right{1,0,0};
    const Quat q = Quat::yaw(pi/2);
    check((q.rotate(front)-right).length() < 1e-9, "right yaw rotates nose east");
    check((q.inverseRotate(right)-front).length() < 1e-9, "world-to-body transform");
    check(near((m.motorLocation(0)-m.motorLocation(3)).length(),m.config.wheelbaseM), "wheelbase");
    const double h = m.hoverThrottle();
    for (int i=0; i<3; ++i) {
        m.reset(); m.primeHover();
        Controls c = level(h);
        if (i==0) c.roll=1;
        if (i==1) c.pitch=1;
        if (i==2) c.yaw=1;
        advance(m,130,c);
        const Quat a = m.state.attitude;
        if (i==0) check(a.rotate(up).x > 0.6, "roll positive banks right");
        if (i==1) check(a.rotate(front).y < -0.6, "pitch positive points nose down");
        if (i==2) check(a.rotate(front).x > 0.6, "yaw positive turns right");
        check(std::abs(m.ratesDps()[i] - m.state.targetDps[i]) < 43, "gyro follows command");
        advance(m,350,level(h));
        const Vec3 stopped = m.state.attitude.rotate(up);
        check(m.ratesDps().length() < 8, "stop on centre");
        advance(m,700,level(h));
        check((stopped-m.state.attitude.rotate(up)).length() < 0.05, "bank held without auto-level");
    }
    m.reset(); m.primeHover();
    advance(m,285,{1,0,0,h,true});
    check(m.state.attitude.rotate(up).y < -0.95, "Acro inversion");
    m.reset();
    m.config.dragArea = {};
    advance(m,1000);
    check(near(m.state.position.y,-gravity/2) && near(m.state.velocity.y,-gravity), "one-second ballistic gravity");
    check(near(m.state.specificForce.length(),0), "freefall accelerometer");
    m.contact({0,gravity*dt,0});
    check(near(m.state.specificForce.y,gravity), "support reaction in accelerometer");
}

void plantTest() {
    Model m;
    const double h = m.hoverThrottle();
    m.primeHover();
    advance(m,3000,level(h));
    std::printf("primed hover %.3f %%, delta Y %.4f m, %.0f rpm, %.2f A, %.3f V\n",
        100*h,m.state.position.y,m.state.rpm[0],m.state.current,m.state.voltage);
    check(std::abs(m.state.position.y)<0.1 && m.state.velocity.length()<0.1, "static hover");
    check(m.state.voltage < m.openCircuit() && m.state.usedMah > 0 && m.state.soc < 1, "sag and discharge");
    m.reset();
    const Motors equal{0.4,0.4,0.4,0.4};
    m.step({1,-1,1,0,true},{},&equal);
    const double firstRpm = m.state.rpm[0];
    check(firstRpm > 0 && firstRpm < 1000, "loaded motor cannot jump to speed");
    for (int i=0; i<200; ++i) m.step({1,-1,1,0,true},{},&equal);
    check(m.state.rpm[0] > firstRpm*8 && near(m.state.omega.length(),0), "external motors bypass local controller");
    const double spinning = m.state.rpm[0];
    m.step({},{},&equal);
    check(m.state.motor[0]==0 && m.state.rpm[0]<spinning && m.state.rpm[0]>0, "disarm coast-down");
    for (const bool propsOut : {false,true}) {
        m.config.propsOut = propsOut;
        for (int i=0; i<4; ++i) {
            m.reset(); Motors single{}; single[i] = 1;
            for (int j=0; j<35; ++j) m.step(level(0),{},&single);
            const Vec3 v = m.ratesDps();
            check((v.x>0)==(i>=2), "external roll sign");
            check((v.y>0)==(!(i&1)), "external pitch sign");
            check((v.z>0)==((i==1||i==2)!=propsOut), "external yaw spin convention");
        }
    }
    m=Model{}; m.config.cg={0.01,0,-0.012}; m.primeHover();
    for (int j=0; j<25; ++j) m.step(level(0),{},&equal);
    check(m.ratesDps().x>0 && m.ratesDps().y>0, "displaced centre changes torque");
    m.reset(); m.primeHover(); advance(m,900,level(h));
    check(m.ratesDps().length()<1.5, "internal trim balances offset weight");
    m=Model{};
    m.step({1,-1,-1,2,true});
    check(m.state.saturated && m.state.phaseA[0] <= m.config.escAmps, "ESC limits");
    for (double d : m.state.motor) check(d>=0 && d<=1, "mixer saturation");
    m=Model{}; m.config.capacityMah=2;
    advance(m,600,level(1));
    check(m.state.soc==0 && m.state.usedMah==2 && m.state.motor[0]==0, "empty pack cuts motor drive");
    m=Model{};
    double mah = 0;
    for (int j=0; j<1000; ++j) {
        m.step(level(1));
        mah += m.state.current*dt/3.6;
    }
    check(near(m.state.usedMah,mah), "mAh integral");
    check(m.state.motorC[0]>28 && m.state.motorC[0]<120, "drive heats");
    const double hot = m.state.motorC[0];
    advance(m,1000);
    check(m.state.motorC[0] < hot, "drive cools");
    m.reset(); m.primeHover(); m.step(level(h),{{},0.055,0});
    check(m.state.groundGain>1 && m.state.velocity.y>0, "ground effect near floor");
    m.reset(); m.state.attitude=Quat::axisAngle({1,0,0},pi); m.primeHover(); m.step(level(h),{{},0.055,0});
    check(near(m.state.groundGain,1), "no floor boost inverted");
    m.reset(); m.primeHover(); m.state.velocity={0,-6,0};
    advance(m,100,level(h));
    check(m.state.wash>0.3 && std::abs(m.state.thrustN[0]-m.state.thrustN[2])>0.001, "powered descent wake");
    m.reset(); m.state.velocity={0,-6,0}; advance(m,100);
    check(m.state.wash==0, "no wake when rotors stopped");
    m.reset(); advance(m,100,{},{{10,0,0}});
    check(m.state.velocity.x>0.05, "wind adds drift");
}

void envelopeTest() {
    for (double capacity : {1300.0,1550.0}) {
        Config c;
        c.initialSoc=0.053;
        c.capacityMah=capacity;
        Model m(c);
        m.state.usedMah=c.initialSoc*capacity-1e-7;
        m.step(level(1));
        check(m.state.soc==0 && m.state.usedMah==capacity*c.initialSoc, "exact partial pack cutoff");
        m.step(level(1));
        check(m.state.current==0 && m.state.motor[0]==0, "empty fractional pack stays cut");
    }
    Model brake;
    brake.state.rpm.fill(30000);
    const Motors off{};
    brake.step(level(0),{},&off);
    check(brake.state.saturated && near(brake.state.phaseA[0],-0.55*brake.config.escAmps),
          "brake current reports saturation");
    check(brake.state.rpm[0]<30000 && brake.state.current>0 && brake.state.current<1,
          "braking slows rotors without fictitious pack recharge");

    // Remove airframe drag. Divide out midpoint rotor speed to isolate the
    // propeller terms from load-induced changes in RPM during the step.
    const auto crossflow=[](Config c) {
        c.dragArea={};
        Model m(c);
        m.state.velocity={12,0,0};
        m.state.rpm.fill(18000);
        m.step({});
        const double n=(18000+m.state.rpm[0])/120;
        return -m.state.specificForce.x*c.massKg/(4*n*12);
    };
    Config c;
    const double ref=crossflow(c);
    check(near(ref,0.000045,1e-14),"baseline lateral rotor resistance");
    c.blades=2;
    check(near(crossflow(c)/ref,0.79),"two blade lateral resistance follows solidity");
    c.propInches=5.0;
    check(near(crossflow(c)/ref,0.79*std::pow(5.0/5.1,3)),"lateral force diameter scaling");
    c.airDensity=1;
    check(near(crossflow(c)/ref,0.79*std::pow(5.0/5.1,3)/1.225),"density scales lateral force");
    const auto normalized=[](double pitch, double climb) {
        Config spec;
        spec.pitchInches=pitch;
        Model m(spec);
        m.state.velocity.y=climb;
        m.state.rpm.fill(18000);
        m.step({});
        const double n=(18000+m.state.rpm[0])/120;
        return m.state.thrustN[0]/(n*n);
    };
    const auto inflow=[&](double pitch, double climb){return normalized(pitch,climb)/normalized(pitch,0);};
    check(near(inflow(4.3,20),1-0.94*20/(300*5.1*0.0254+1)),"stock forward inflow");
    check(inflow(3.5,20)<inflow(4.3,20) && inflow(4.3,20)<inflow(4.66,20),
          "positive advance unloads low pitch earlier");
    check(near(inflow(3.5,-8),inflow(4.3,-8)),"descent retains common wake law");
}

void strikeTest() {
    for (bool reversed : {false,true}) for (int j=0; j<4; ++j) {
        Config c;
        c.cg={.002,.005,-.004};
        c.propsOut=reversed;
        Model m(c);
        m.primeHover();
        State& s=m.state;
        const double sign=((j==1 || j==2)!=reversed)?1.:-1.;
        const double radius=c.propInches*.0127;
        const auto velocity=[&](){return s.attitude.inverseRotate(s.velocity);};
        const auto momentum=[&](){
            return Vec3{c.inertia.x*s.omega.x,c.inertia.y*s.omega.y+
                        sign*c.rotorInertia*s.rpm[j]*2*pi/60,c.inertia.z*s.omega.z};
        };
        const auto energy=[&](){
            return .5*(c.massKg*s.velocity.lengthSq() + c.inertia.x*sq(s.omega.x) +
                       c.inertia.y*sq(s.omega.y) + c.inertia.z*sq(s.omega.z) +
                       c.rotorInertia*sq(s.rpm[j]*2*pi/60));
        };
        s.attitude=Quat::axisAngle(Vec3{1,-2,3}.normalized(),1.4);
        s.velocity={1,-2,3};
        s.omega={-1,2,3};
        const Motors rpm=s.rpm;
        const Vec3 P=c.massKg*velocity(), L=momentum();
        const double E=energy();
        const Vec3 n=Vec3{1,.02,.03}.normalized();
        check(m.rotorContact(j,s.attitude.rotate({0,1,0}),.3)==.3 && s.rpm==rpm,
              "level floor is outside the blade band");
        check(m.rotorContact(j,s.attitude.rotate({0,-1,0}),.3)==.3 && s.rpm==rpm,
              "ceiling is outside the blade band");
        const double remaining=m.rotorContact(j,s.attitude.rotate(n),.03);
        const Vec3 impulse=c.massKg*velocity()-P;
        const Vec3 arm=m.motorLocation(j)-c.cg-radius*n;
        check(remaining>=0 && remaining<.03 && near(remaining+impulse.length(),.03),
              "one shared friction budget");
        check(std::abs(n.dot(impulse))<1e-10 && energy()<E,"blade impulse is tangential and dissipative");
        check((momentum()-L-arm.cross(impulse)).length()<1e-10,"angular impulse shared by frame and rotor");
        check(s.rpm[j]>0 && s.rpm[j]<rpm[j],"glancing strike slows selected rotor");
        for (int i=0;i<4;++i) if (i!=j) check(s.rpm[i]==rpm[i],"other rotors unaffected");
        check(s.motor[0]>0,"strike preserves drive request");
        const double hit=s.rpm[j];
        const Motors drives=s.motor;
        for (int t=0;t<100;++t) m.step(level(0),{},&drives);
        check(s.rpm[j]>hit && s.rpm[j]>.9*rpm[j],"powered rotor spools after release");
        m.reset();
        check(s.rpm[j]==0 && m.rotorContact(j,n,.03)==.03,"stopped blade cannot add spin");
        m.primeHover();
        s.velocity={0,0,-100*sign};
        check(m.rotorContact(j,{1,0,0},.3)==.3 && s.rpm==rpm,"reverse slip cannot create energy");
        s.velocity={};
        const double unused=m.rotorContact(j,{1,0,0},100);
        check(unused>99 && s.rpm[j]>=0 && s.rpm[j]<.02*rpm[j],"hard strike capped by slip and spin");
    }
}

struct Metrics { double hover, coast, fall, catchTime, sag, climb, reversal; };
Metrics compare(const char* title, const Config& cfg) {
    Model m(cfg);
    const double h = m.hoverThrottle();
    m.state.velocity={0,0,-18}; m.primeHover();
    advance(m,800,level(0));
    const double coast = -m.state.position.z;
    const double fall = -m.state.position.y;
    int catchMs = 0;
    while (m.state.velocity.y<0 && catchMs<2000) { m.step(level(0.70)); ++catchMs; }
    check(catchMs<1000 && catchMs>20 && fall>1.8, "chop then catch");
    m.reset(); m.primeHover();
    advance(m,250,level(0.82));
    const double climb = m.state.velocity.y;
    const double sag = m.openCircuit() - m.state.voltage;
    m.reset(); m.primeHover();
    advance(m,250,{0.85,0,0,0.35,true});
    int reversal = 0;
    while (m.ratesDps().x>0 && reversal<500) { m.step({-0.85,0,0,0.35,true}); ++reversal; }
    check(reversal>0 && reversal<100, "roll reversal");
    std::printf("%-12s %5.1fg hover %6.3f%% coast %7.4fm fall %6.4fm catch %3dms sag %5.3fV climb %6.3fm/s reverse %2dms\n",
        title,1000*cfg.massKg,100*h,coast,fall,catchMs,sag,climb,reversal);
    return {h,coast,fall,double(catchMs),sag,climb,double(reversal)};
}

void compareTest() {
    Config cfg;
    const Metrics baseline = compare("baseline", cfg);
    cfg.massKg+=0.05;
    const Metrics ballast = compare("CG +50g", cfg);
    check(ballast.hover>baseline.hover && ballast.coast>baseline.coast &&
          ballast.catchTime>baseline.catchTime && ballast.climb<baseline.climb, "ballast separates mass from available power");
    check(std::abs(ballast.reversal-baseline.reversal)<2, "point ballast retains near-identical reversal");
    cfg = Config{};
    cfg.massKg += 0.040; cfg.capacityMah=1550; cfg.resistanceOhm=0.0195;
    cfg.inertia += Vec3{0.000065,0.000042,0.000041};
    const Metrics pack = compare("6S 1550", cfg);
    check(pack.hover>baseline.hover && pack.sag<baseline.sag && pack.coast>baseline.coast, "larger pack gives less sag at higher mass");
    cfg=Config{}; cfg.pitchInches=3.5;
    const Metrics prop = compare("lower pitch",cfg);
    check(prop.sag<baseline.sag && prop.hover>baseline.hover, "lower prop loading");
    cfg=Config{}; cfg.escAmps=18;
    check(compare("18A cap",cfg).climb<baseline.climb,"limited drive current alters performance");
}

Controls scripted(std::uint64_t tick) {
    const double t = tick*dt;
    return {0.8*std::sin(6.3*t),0.62*std::sin(3.1*t),0.5*std::cos(3.6*t),0.33+0.23*std::sin(t),true};
}
void traceStep(Model& m) { m.step(scripted(m.state.tick),{{1.3,0,-0.4},5,0.75}); }
void compareTrace(const State& a,const State& b) {
    check(a.tick==b.tick && (a.position-b.position).length()==0 &&
          (a.velocity-b.velocity).length()==0 && (a.omega-b.omega).length()==0 &&
          a.attitude.w==b.attitude.w && a.attitude.x==b.attitude.x &&
          a.attitude.y==b.attitude.y && a.attitude.z==b.attitude.z &&
          a.voltage==b.voltage && a.rpm==b.rpm && a.usedMah==b.usedMah, "trace divergence");
}
void determinismTest() {
    Model oracle,subject;
    State halfway;
    for (int i=0; i<10000; ++i) {
        traceStep(oracle);
        if (i==4999) halfway=oracle.state;
    }
    subject.state=halfway;
    for(int i=0; i<5000; ++i) traceStep(subject);
    compareTrace(subject.state,oracle.state);
    for (int fps : {30,60,120,144}) {
        subject.reset();
        int debt = 0, dropped = 0;
        for (int frame=0; frame<10*fps; ++frame) {
            debt += 1000;
            const int due = debt/fps;
            debt %= fps;
            if (due>100) dropped+=due-100;
            for(int i=0; i<due && i<100; ++i) traceStep(subject);
        }
        compareTrace(subject.state,oracle.state);
        check(dropped==0 && debt==0, "nominal schedule dropped ticks");
        std::printf("scheduled %d Hz: %llu ticks, %d dropped, %.9f m drift\n",fps,
            static_cast<unsigned long long>(subject.state.tick), dropped, (subject.state.position-oracle.state.position).length());
    }
    const auto start = std::chrono::steady_clock::now();
    for (int i=0; i<100000; ++i) traceStep(subject);
    const double elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
    check(near(normSq(subject.state.attitude),1) && std::isfinite(subject.state.velocity.length()), "long finite trace");
    std::printf("100000 armed/scripted ticks %.3f s (%.3f us/tick), %.3f m/s end speed\n",
        elapsed,10*elapsed,subject.state.velocity.length());
    subject.reset();
    check(subject.state.tick==0 && subject.state.voltage==subject.openCircuit() &&
          subject.state.soc==1 && subject.state.motorC[0]==25 && subject.state.rpm[0]==0, "reset clears transient state");
    for (int i=0; i<10000; ++i) traceStep(subject);
    compareTrace(subject.state,oracle.state);
}

void dynoTest() {
    // Cold source held at 24 V, prescribed motor temperature, no pack/ESC wiring sag.
    for (const double pitch : {4.0,4.66}) {
        for (const double duty : {0.5,1.0}) {
            Config cfg;
            cfg.kv=1855; cfg.pitchInches=pitch;
            cfg.avionicsWatts=0; cfg.resistanceOhm=0;
            cfg.capacityMah=1e9;
            cfg.initialSoc=0.8+(4-3.915)/1.425;
            Model m(cfg);
            const Motors bench{duty,duty,duty,duty};
            for (int i=0; i<500; ++i) {
                m.state.velocity={};
                m.state.motorC.fill(pitch<4.1?56.0:55.0);
                m.step(level(0),{},&bench);
            }
            std::printf("estimated dyno %4.2f pitch, %.0f%% ESC, %.0f rpm, %.0f gf, %.2f A per motor\n",
                pitch,100*duty,m.state.rpm[0],1000*m.state.thrustN[0]/gravity,m.state.current/4);
            check(near(m.state.voltage,24,1e-5) && m.state.thrustN[0]>0, "static dyno operating point");
        }
    }
    struct Row { double command, amps, gf; bool heldOut; };
    const Row reference[] = {
        {0.5, 7.53, 713, false}, {0.6, 10.56, 909, false}, {0.7, 15.36, 1081, true},
        {0.8, 20.30, 1231, false}, {0.9, 26.13, 1334, true}, {1.0, 33.53, 1436, false},
    };
    Config matched{};
    matched.xing5140Fit=true; matched.kv=1855; matched.pitchInches=4;
    Model hover(matched);
    hover.primeHover();
    advance(hover,2000,level(hover.hoverThrottle()));
    check(std::abs(hover.state.position.y)<0.1,"bench-fit hover inverse");
    matched.avionicsWatts=0; matched.resistanceOhm=0;
    matched.capacityMah=1e9; matched.initialSoc=0.8+(4-3.915)/1.425;
    for (const auto row : reference) {
        Model m(matched);
        Motors all{};
        all.fill(row.command);
        for (int i=0; i<600; ++i) {
            m.state.velocity={}; m.state.motorC.fill(56.0);
            m.step(level(0),{},&all);
        }
        const double gf = 1000*m.state.thrustN[0]/gravity;
        const double amps = m.state.current/4;
        std::printf("XING2 5140 %s %.0f%%: %.2f gf (%+.2f%%) %.3f A (%+.2f%%)\n",
            row.heldOut?"held out":"fit",row.command*100,gf,100*(gf/row.gf-1),amps,100*(amps/row.amps-1));
        const double tolerance = row.heldOut ? 0.05 : 0.001;
        check(std::abs(gf/row.gf-1) < tolerance, "matched drive static thrust");
        check(std::abs(amps/row.amps-1) < tolerance, "matched drive static current");
    }
}
} // namespace

int main() {
    ratesTest(); geometryTest(); plantTest(); compareTest(); determinismTest(); dynoTest();
    envelopeTest(); strikeTest();
    std::printf("FLIGHT PASS %d checks\n", checks);
}
