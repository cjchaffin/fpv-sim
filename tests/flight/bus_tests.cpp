// Standalone 1 kHz battery and ESC balance checks. No files or hardware required.
#include "../../src/flight/Flight.hpp"
#include <cstdio>
#include <cstdlib>

namespace {
using namespace flight;

// The K5 used by contacts.py. Retain the stored single-precision moments
// because even small changes in the mixer can move a drive off its limit.
Config k5(int percent, int milliohm) {
    Config c;
    c.cg = {0, .005422986578196287, .0017537312814965844};
    c.inertia = {.002046846318989992, .002941739046946168, .0016493293223902583};
    c.dragArea = {.012000000104308128, .036000002175569534, .008999999612569809};
    c.rotorInertia = 5.500152899999999e-6;
    c.initialSoc = percent / 100.;
    c.resistanceOhm = milliohm / 1000.;
    return c;
}

int samples = 0;
double worst = 0;
const Motors full{1,1,1,1};
const Controls idle{0,0,0,0,true}, punch{0,0,0,1,true};

void verify(bool ok, const Model& m, const char* issue) {
    if (ok) return;
    std::fprintf(stderr, "FAIL %s at %.0f%% charge, %.0f mOhm, tick %llu (%.9f V, %.9f A)\n",
        issue, 100*m.config.initialSoc, 1000*m.config.resistanceOhm,
        static_cast<unsigned long long>(m.state.tick), m.state.voltage, m.state.current);
    std::exit(1);
}

void sample(Model& m, Controls in, const Motors* motors = nullptr) {
    const State before = m.state;
    const Config& c = m.config;
    const double source = m.openCircuit() - before.polarization;
    const double resistance = c.resistanceOhm * (.82 + .30*sq(1-before.soc));
    m.step(in, {}, motors);
    const State& s = m.state;
    const double error = std::abs(s.voltage + resistance*s.current - source);
    verify(s.voltage > 0 && s.voltage <= source && s.current >= 0, m, "bus bounds");
    verify(error <= 1e-7, m, "pack voltage balance");
    worst = (std::max)(worst, error);

    // Reconstruct electrical power from the delivered phase currents.
    // Braking dissipates energy locally. It never charges the pack.
    double amps = before.soc > 0 ? c.avionicsWatts / source : 0;
    for (int i = 0; i < 4; ++i) {
        const double emf = before.rpm[i]/c.kv;
        const double winding = c.windingOhm*(1+.0039*(before.motorC[i]-25));
        const double limit = c.escAmps * bounded((165-before.motorC[i])/45, .25, 1);
        const double requested = (s.duty[i]*s.voltage-emf)/winding;
        const double phase = in.armed && before.soc > 0 ? bounded(requested, -.55*limit, limit) : 0;
        verify(std::abs(phase - s.phaseA[i]) < 1e-9, m, "drive evaluated at wrong voltage");
        if (phase > 0) amps += phase*(emf+phase*winding)/(.965*s.voltage);
    }
    verify(std::abs(amps - s.current) < 1e-8, m, "pack and motor currents disagree");
    ++samples;
}

void coldStarts() {
    for (int percent = 10; percent <= 100; ++percent) {
        for (int milliohm = 3; milliohm <= 100; ++milliohm) {
            Model m(k5(percent, milliohm));
            for (int t = 0; t < 50; ++t) sample(m, punch, &full);
        }
    }
    std::printf("Cold sweep: %d ticks, worst error %.12g V\n", samples, worst);
}

void acroSteps() {
    // Single-tick failures in the old solver were at ticks 186 and 807.
    Model start(k5(95,85));
    for (int t = 0; t < 180; ++t) sample(start, idle);
    for (int t = 0; t < 50; ++t) sample(start, punch);
    Model catchDive(k5(43,62));
    catchDive.primeHover();
    for (int t = 0; t < 800; ++t) sample(catchDive, idle);
    for (int t = 0; t < 50; ++t) sample(catchDive, punch);
}

void loadLimits() {
    const Motors mixed{1, .1, .65, 0};
    for (int cells : {4,6}) for (double limit : {15.,100.}) {
        Config c = k5(10,100);
        c.cells = cells;
        c.windingOhm = .04;
        c.avionicsWatts = 40;
        c.escAmps = limit;
        Model m(c);
        m.state.motorC = {25,55,130,160};
        for (int t = 0; t < 60; ++t) sample(m, punch, &full);
        for (int t = 0; t < 60; ++t) sample(m, punch, &mixed);
        sample(m, {});
        verify(m.state.current > 0, m, "avionics on disarmed pack");
        m.state.usedMah = c.capacityMah*c.initialSoc - 1e-7;
        m.state.soc = 1e-7/c.capacityMah;
        sample(m, punch, &full);
        verify(m.state.soc == 0, m, "discharge ceiling");
        sample(m, punch, &full);
        verify(m.state.current == 0 && m.state.phaseA == Motors{}, m, "empty pack cutoff");
    }
}
} // namespace

int main() {
    coldStarts();
    acroSteps();
    loadLimits();
    std::printf("BUS PASS %d ticks, worst error %.12g V\n", samples, worst);
}
