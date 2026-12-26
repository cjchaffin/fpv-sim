#include "Sound.hpp"
#include "audio/Pass.hpp"
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <limits>
#include <vector>

namespace {
using Frame = std::array<float, 2>;
using Buffer = std::vector<Frame>;
constexpr int rate = 48000;
int checks = 0, failures = 0;

void expect(bool ok, const char* what) {
    ++checks;
    if (!ok) {
        ++failures;
        std::printf("FAILED  %s\n", what);
    }
}

struct Levels {
    double sum{}, square{}, peak{}, left{}, right{};
    int n{};
    void add(Frame a) {
        ++n;
        for (double x : a) {
            sum += x;
            square += x * x;
            peak = (std::max)(peak, std::abs(x));
        }
        left += double(a[0]) * a[0];
        right += double(a[1]) * a[1];
    }
    double mean() const { return sum / (2. * n); }
    double rms() const { return std::sqrt(square / (2. * n)); }
};

Levels levels(const Buffer& a) {
    Levels result;
    for (const auto& frame : a) result.add(frame);
    return result;
}

// Test the phase-coherent part of a known frequency. The broad wash, motor
// flutter, and adjacent blade orders should not match an isolated reference.
double harmonic(const Buffer& a, int sampleRate, double hz) {
    double sine = 0., cosine = 0., phase = 0.;
    for (const auto& frame : a) {
        const double mono = .5 * (frame[0] + frame[1]);
        sine += mono * std::sin(phase);
        cosine += mono * std::cos(phase);
        phase += 2. * flight::pi * hz / sampleRate;
    }
    return 2. * std::hypot(sine, cosine) / double(a.size());
}

Buffer sample(const flight::Model& craft, int hz = rate) {
    kiln::Rotors sound;
    Buffer frames;
    for (int i = 0; i < hz / 10; ++i) sound.next(craft, hz, true);
    for (int i = 0; i < hz / 5; ++i) frames.push_back(sound.next(craft, hz, true));
    return frames;
}

void spectra() {
    flight::Model m;
    m.state.rpm[0] = 12000.;
    for (int blades : {2, 3, 4, 5}) {
        m.config.blades = blades;
        const auto frames = sample(m);
        const double bpf = blades * 200.;
        const double fundamental = harmonic(frames, rate, bpf);
        const double adjacent = harmonic(frames, rate, bpf + 65.);
        const auto a = levels(frames);
        expect(fundamental > .015 && fundamental > 8. * adjacent, "blade count changes blade frequency");
        expect(harmonic(frames, rate, 200.) > .006, "shaft order audible");
        expect(a.right > 1.6 * a.left, "rear right on right");
        std::printf("%d blades, %.0f Hz fundamental %.5f, adjacent %.5f\n",
            blades, bpf, fundamental, adjacent);
    }
    m.config.blades = 3;
    m.state.rpm = {0., 0., 0., 12120.};
    const auto left = sample(m);
    const auto a = levels(left);
    expect(a.left > 1.6 * a.right, "front left on left");
    expect(harmonic(left, rate, 606.) > 2. * harmonic(left, rate, 600.), "one percent rotor speed change");

    // At 30k RPM, 5 blades, the fourth blade harmonic would fold from
    // 10 kHz down to 6 kHz at a 16 kHz sample rate without bandwidth control.
    m.config.blades = 5;
    m.state.rpm[3] = 30000.;
    const auto low = sample(m, 16000);
    const double fold = harmonic(low, 16000, 6000.);
    const double pole = harmonic(low, 16000, 2500.);
    expect(pole > .02 && fold < .09 * pole, "high blade order rejected before folding");
    std::printf("16 kHz path, 2500 Hz %.5f, folded bin %.5f\n", pole, fold);
}

void airAndLoad() {
    flight::Model m;
    expect(levels(sample(m)).peak == 0., "silent cold controller");
    m.state.velocity = {0., 0., -10.};
    const auto breeze = levels(sample(m));
    m.state.velocity.z = -38.;
    const auto wind = levels(sample(m));
    expect(wind.rms() > 4. * breeze.rms() && breeze.rms() > .003, "speed-dependent mic pressure");
    expect(std::abs(wind.mean()) < .003, "wind high pass");
    m.state.velocity = {};
    m.state.wash = 1.;
    expect(levels(sample(m)).peak == 0., "unpowered wake silent");
    m.state.wash = 0.;
    m.state.rpm.fill(12000.);
    auto plain = levels(sample(m));
    m.state.wash = 1.;
    auto wake = levels(sample(m));
    expect(wake.rms() > plain.rms() * 1.25, "wash adds turbulence at equal speed and RPM");
    std::printf("wind %.4f / %.4f, four rotors %.4f / wake %.4f RMS\n",
        breeze.rms(), wind.rms(), plain.rms(), wake.rms());
    m.state.wash = 0.;
    m.state.rpm = {0., 12000., 0., 0.};
    auto noLoad = sample(m);
    m.state.phaseA[1] = 28.;
    auto load = sample(m);
    expect(harmonic(load, rate, 1400.) > 1.6 * harmonic(noLoad, rate, 1400.),
           "electrical order increases with current at equal RPM");
    m.state.phaseA[1] = -28.;
    expect(harmonic(sample(m), rate, 2800.) > 1.25 * harmonic(load, rate, 2800.),
           "braking timbre differs from acceleration at equal RPM");
    m.config.propInches = 4.;
    const auto small = levels(sample(m));
    m.config.propInches = 6.;
    expect(levels(sample(m)).rms() > 1.3 * small.rms(), "larger tip speed changes pressure");
}

void transients() {
    flight::Model base;
    base.state.rpm[1] = 12000.;
    kiln::Rotors steady;
    for (int i = 0; i < 8000; ++i) steady.next(base, rate, true);
    kiln::Rotors fine = steady, loaded = steady;
    base.state.tick += 16;
    auto nudge = base, current = base;
    nudge.state.rpm[1] += 120.;
    current.state.phaseA[1] = 25.;
    Levels start, end, onset;
    for (int i = 0; i < 768; ++i) {
        const auto a = steady.next(base, rate, true);
        const auto b = fine.next(nudge, rate, true);
        const auto c = loaded.next(current, rate, true);
        const Frame d{b[0] - a[0], b[1] - a[1]};
        if (i < 8) start.add(d);
        if (i > 650) end.add(d);
        if (i >= 96 && i < 240) onset.add({c[0] - a[0], c[1] - a[1]});
    }
    std::printf("1%% RPM nudge, initial delta %.7f end %.6f, current step %.6f RMS\n",
        start.peak, end.rms(), onset.rms());
    expect(start.peak < .00008 && end.rms() > .002, "interpolated 16 ms RPM endpoint");
    expect(onset.rms() > .003, "motor current heard in first 5 ms without pitch change");
}

void impulse() {
    flight::Model m;
    auto hit = [&](double severity) {
        kiln::Rotors audio;
        for (int i = 0; i < 5000; ++i) audio.next(m, rate, true);
        audio.strike(severity);
        Levels attack, body, tail;
        for (int i = 0; i < 24000; ++i) {
            const auto a = audio.next(m, rate, true);
            if (i < 480) attack.add(a);
            if (i >= 960 && i < 2400) body.add(a);
            if (i >= 22500) tail.add(a);
        }
        expect(attack.peak >= body.rms() && body.rms() >= tail.rms() && tail.peak < .0003,
            "contact decays to silence");
        return attack.peak;
    };
    const double hard = hit(14.), soft = hit(1.2);
    std::printf("impact peak soft %.3f / hard %.3f\n", soft, hard);
    expect(hard < .94 && hard > .35 && soft < .4 * hard && soft > .03, "contact dynamics");
    expect(hit(-1.) == 0. && hit(std::numeric_limits<double>::quiet_NaN()) == 0., "reject invalid impact");
}

// Preserve the original 1 ms physics smoke fixture and muted-tail threshold.
void smoke() {
    flight::Model m;
    m.reset({0, 50, 0});
    kiln::Rotors audio;
    Levels normal, hit, muted;
    for (int i = 0; i < 144000; ++i) {
        if (i % 48 == 0) m.step({.23, 0, 0, .43, true});
        if (i == 72000) audio.strike(15.);
        const auto a = audio.next(m, rate, i < 96000);
        if (i < 48000) normal.add(a);
        if (i >= 72000 && i < 73500) hit.add(a);
        if (i > 122000) muted.add(a);
    }
    std::printf("smoke rms %.6f peak %.3f impact %.3f muted %.3g\n",
        normal.rms(), normal.peak, hit.peak, muted.peak);
    expect(normal.rms() > .012 && normal.peak < .94 && muted.peak < 1e-6 &&
           hit.peak >= .3 && std::isfinite(hit.rms()), "flight and mute smoke");
}

Buffer flightPass(kiln::Rotors& audio, int block) {
    bench::Pass pass;
    Buffer samples;
    samples.reserve(bench::Pass::milliseconds * 48);
    for (int start = 0; start < bench::Pass::milliseconds; start += block) {
        const int end = (std::min)(start + block, bench::Pass::milliseconds);
        for (int k = start; k < end; ++k) {
            pass.advance(k);
            if (k == bench::Pass::hit) audio.strike(7.);
        }
        for (int n = 0; n < (end - start) * 48; ++n)
            samples.push_back(audio.next(pass.craft, rate, true));
    }
    return samples;
}

void repeat() {
    kiln::Rotors s;
    const Buffer first = flightPass(s, 16);
    s.reset();
    expect(first == flightPass(s, 16), "all 326400 stereo frames identical after reset");
    for (int block : {1, 8, 16, 33}) {
        s.reset();
        const auto a = levels(flightPass(s, block));
        std::printf("6.8 s synthetic pass %d ms, rms %.5f peak %.5f mean %.6f\n",
            block, a.rms(), a.peak, a.mean());
        expect(a.n == 326400 && a.rms() > .045 && a.rms() < .18 &&
               std::abs(a.mean()) < .0002 && a.peak < .94, "finite full flight at host cadence");
    }
    flight::Model m;
    m.config.blades = 5;
    m.state.velocity = {0, 0, -80};
    m.state.wash = 1.;
    m.state.rpm = {72000., 73500., 80640., 80200.};
    m.state.phaseA = {88., -55., -22., 51.};
    for (int hz : {16000, 22050, 44100, 48000, 96000}) {
        Levels a;
        for (int i = 0; i < hz / 2; ++i) {
            if (i % 480 == 0) s.strike(90.);
            a.add(s.next(m, hz, true));
        }
        expect(std::isfinite(a.rms()) && a.peak < .94 && a.rms() > .05, "soft limiter and rate change");
    }
    m.state.rpm.fill(std::numeric_limits<double>::quiet_NaN());
    m.state.wash = std::numeric_limits<double>::infinity();
    m.state.velocity.x = std::numeric_limits<double>::quiet_NaN();
    expect(std::isfinite(levels(sample(m)).rms()), "invalid telemetry guarded");
    expect(s.next(m, 0, true) == Frame{}, "zero sample rate guarded");
}

// Report wall clock separately from assertions to avoid machine-dependent failures.
void timing() {
    flight::Model m;
    m.state.rpm = {23655, 24240, 20900, 24080};
    m.state.thrustN = {7, 7.3, 6, 7.1};
    m.state.phaseA = {16, 21, 14, 20};
    m.state.velocity = {1, -6, -31};
    m.state.wash = .8;
    std::array<double, 5> times{};
    double checksum = 0.;
    using Clock = std::chrono::steady_clock;
    for (double& elapsed : times) {
        kiln::Rotors s;
        auto begin = Clock::now();
        for (int i = 0; i < rate * 3; ++i) {
            if ((i % 48) == 0) ++m.state.tick;
            if ((i % 12000) == 0) s.strike(12.);
            const auto v = s.next(m, rate, true);
            checksum += v[0] + v[1];
        }
        elapsed = std::chrono::duration<double, std::nano>(Clock::now() - begin).count() / (3. * rate);
    }
    std::sort(times.begin(), times.end());
    std::printf("48k stereo median %.1f ns/frame, %.3f ms/800, %.2f%% of one thread, checksum %.6f\n",
        times[2], times[2] * .0008, times[2] * .0048, checksum);
}
} // namespace

int main() {
    spectra();
    airAndLoad();
    transients();
    impulse();
    smoke();
    repeat();
    timing();
    std::printf("Audio tests %d checks, %d failed\n", checks, failures);
    return failures != 0;
}
