#include "radio/Radio.hpp"

#include <cstdlib>
#include <iostream>
#include <numeric>

using namespace fpv::radio;

namespace {
int checks = 0;
void check(bool ok, const char* expression, int line) {
    ++checks;
    if (ok) return;
    std::cerr << "FAIL radio:" << line << "  " << expression << '\n';
    std::exit(EXIT_FAILURE);
}
#define REQUIRE(condition) check(bool(condition), #condition, __LINE__)

bool almostEqual(float a, float b) { return std::abs(a - b) <= .00001f; }
using Order = std::array<int, 4>;
const Order defaultOrder = {2, 3, 1, 0};

Raw centered() {
    Raw r;
    r.online = true;
    r.mask = 255;
    r.name = "Virtual radio";
    r.key = "fixture-01";
    r.buttonCount = maxButtons;
    for (int i = 0; i < axisCount; ++i) r.axes[i] = float(i - 3) * .032f;
    r.timestamp = 10;
    return r;
}

bool capture(Session& rx, Raw& r) {
    r.timestamp += .15;
    REQUIRE(rx.feed(r));
    return rx.capture();
}

Profile autocalibrate(Session& rx, const Order& axes = defaultOrder, int inversions = 0) {
    Raw r = centered();
    const Raw neutral = r;
    REQUIRE(!capture(rx, r));
    REQUIRE(rx.step() == 1);
    for (int j = 0; j < 4; ++j) {
        const int i = axes[j];
        const float sign = (inversions & (1 << j)) ? -1.f : 1.f;
        r.axes[i] = sign * (.74f + .025f * float(j));
        REQUIRE(!capture(rx, r));
        REQUIRE(rx.step() == j * 2 + 2);
        r.axes[i] = -sign * (.93f - .016f * float(j));
        REQUIRE(capture(rx, r) == (j == 3));
        if (j) r.axes[i] = neutral.axes[i];
    }
    REQUIRE(rx.step() == 0 && rx.calibrated());
    Profile p;
    REQUIRE(Profile::decode(rx.save(), p));
    REQUIRE(p.valid());
    for (int i = 0; i < 4; ++i) {
        const auto& c = p.channels[i];
        REQUIRE(c.axis == axes[i]);
        REQUIRE(almostEqual(c.center, neutral.axes[c.axis]));
        REQUIRE((c.positive < c.negative) == bool(inversions & (1 << i)));
    }
    return p;
}

void permutations() {
    int cases = 0, winMM = 0;
    for (int a = 0; a < axisCount; ++a) for (int b = 0; b < axisCount; ++b)
    for (int c = 0; c < axisCount; ++c) for (int d = 0; d < axisCount; ++d) {
        if (std::bitset<8>((1 << a) | (1 << b) | (1 << c) | (1 << d)).count() != 4) continue;
        const Order order{a, b, c, d};
        for (int inv = 0; inv < 16; ++inv) {
            Session rx, restored;
            const Profile p = autocalibrate(rx, order, inv);
            Raw r = centered();
            REQUIRE(restored.feed(r));
            REQUIRE(restored.load(rx.save()));
            REQUIRE(restored.save() == rx.save());
            Sticks u;
            // Independently vary each output. A signed axis swap must fail even at the endpoints.
            for (float x : {-1.f, -.60f, -.01f, 0.f, .01f, .60f, 1.f}) {
                const float y = x, pitch = -.5f * x, roll = x * .8f;
                const float t = .5f + x * .5f;
                auto setAxis = [&](int k, float request) {
                    const auto& ch = p.channels[k];
                    const float endpoint = request >= 0 ? ch.positive : ch.negative;
                    r.axes[order[k]] = ch.center + std::abs(request) * (endpoint - ch.center);
                };
                const auto& power = p.channels[0];
                r.axes[a] = power.negative + (power.positive - power.negative) * t;
                setAxis(1, y);
                setAxis(2, pitch);
                setAxis(3, roll);
                auto scaled = [](float v) {
                    const float f = std::abs(v);
                    if (f <= defaultDeadband) return 0.f;
                    return std::copysign((f - defaultDeadband) / (1.f - defaultDeadband), v);
                };
                r.timestamp += .008;
                REQUIRE(restored.feed(r) && restored.read(u));
                REQUIRE(almostEqual(u.throttle, t));
                REQUIRE(almostEqual(u.roll, scaled(roll)) && almostEqual(u.pitch, scaled(pitch)) && almostEqual(u.yaw, scaled(y)));
                REQUIRE(!u.armBound && u.timestamp == r.timestamp);
            }
            for (int i : order) r.axes[i] = std::copysign(1.f, r.axes[i]);
            REQUIRE(restored.feed(r) && restored.read(u));
            REQUIRE(u.throttle == 1 && u.roll == 1 && u.pitch == -1 && u.yaw == 1);
            ++cases;
            if ((std::max)({a, b, c, d}) < 6) ++winMM;
        }
    }
    REQUIRE(cases == 26880 && winMM == 5760);
    std::cout << cases << " virtual axis orders and reversals (" << winMM << " six-axis subset)\n";
}

void wizard() {
    Session rx;
    Sticks out;
    REQUIRE(!rx.capture() && !rx.calibrated() && !rx.read(out));
    Raw r = centered();
    r.mask = 15;
    r.axes[1] = .99f;
    REQUIRE(!capture(rx, r) && !rx.calibrating());
    r = centered();
    r.axes[6] = -1.f;  // Unused auxiliary channel at an endpoint.
    REQUIRE(!capture(rx, r) && rx.step() == 1);
    r.axes[2] = .95f;
    r.axes[1] = .85f;
    REQUIRE(!capture(rx, r) && rx.step() == 1);
    r.axes[1] = centered().axes[1];
    REQUIRE(!capture(rx, r) && rx.step() == 2);
    REQUIRE(!capture(rx, r) && rx.step() == 2);
    r.axes[1] = -.90f;
    r.axes[2] = -.85f;
    REQUIRE(!capture(rx, r) && rx.step() == 2);
    r.axes[1] = centered().axes[1];
    REQUIRE(!capture(rx, r) && rx.step() == 3);
    REQUIRE(!capture(rx, r) && rx.step() == 3);
    r.axes[6] = 1;
    REQUIRE(!capture(rx, r) && rx.step() == 3);
    rx.cancel();
    REQUIRE(rx.step() == 0 && rx.save().empty());
    const Profile p = autocalibrate(rx);
    REQUIRE(rx.setDeadband(.04f));
    REQUIRE(!rx.setDeadband(-1) && !rx.setDeadband(.21f));
    REQUIRE(!rx.setDeadband(std::numeric_limits<float>::quiet_NaN()));
    REQUIRE(almostEqual(rx.deadband(), .04f));
    const std::string good = rx.save();
    r = centered();
    REQUIRE(!capture(rx, r) && !rx.calibrated() && !rx.read(out));
    r.axes[2] = 1;
    r.timestamp += .01;
    REQUIRE(rx.feed(r) && !rx.capture() && rx.step() == 1);  // mid-motion
    REQUIRE(!capture(rx, r) && rx.step() == 2);
    rx.cancel();
    REQUIRE(rx.save() == good && rx.read(out));
    // Capture a stationary center with small alternating jitter and verify averaging.
    r = centered();
    for (int i = 0; i < 10; ++i) {
        r.axes[2] = p.channels[0].center + ((i & 1) ? .01f : -.01f);
        r.timestamp += .003;
        REQUIRE(rx.feed(r));
    }
    REQUIRE(!rx.capture() && rx.step() == 1);
    for (int i = 0; i < 4; ++i) {
        const auto& ch = p.channels[i];
        r.axes[ch.axis] = ch.positive;
        REQUIRE(!capture(rx, r));
        r.axes[ch.axis] = ch.negative;
        REQUIRE(capture(rx, r) == (i == 3));
    }
    REQUIRE(good == rx.save());
    REQUIRE(!capture(rx, r) && rx.step() == 1);
    REQUIRE(!rx.feed({}) && !rx.connected() && rx.step() == 0);
    REQUIRE(!rx.read(out) && out.throttle == 0 && out.yaw == 0 && out.pitch == 0 && out.roll == 0);
    REQUIRE(rx.save() == good);
    r = centered();
    r.key = "fixture-02";
    REQUIRE(rx.feed(r) && !rx.load(good) && !rx.read(out));
    r = centered();
    r.mask &= ~(1u << 2);
    REQUIRE(rx.feed(r) && !rx.read(out));
    r = centered();
    REQUIRE(rx.feed(r) && rx.load(good) && rx.read(out));
    for (float x : {1.4f, -1.4f, std::numeric_limits<float>::infinity(),
                    std::numeric_limits<float>::quiet_NaN()}) {
        r.axes[0] = x;
        REQUIRE(!rx.feed(r) && !rx.read(out));
    }
}

void timedWizard() {
    // No confirm events. A hold lasts two seconds of consecutive samples, even with jitter.
    for (int hz : {20, 30, 60, 120, 144, 240, 1000}) {
        Session rx;
        Raw r = centered();
        r.axes[6] = -1;
        const auto neutral = r.axes;
        REQUIRE(rx.feed(r) && rx.startCalibration());
        for (int step = 0; step < 9; ++step) {
            const int channel = step ? (step - 1) / 2 : 0;
            const int axis = defaultOrder[channel];
            r.axes = neutral;
            if (channel) r.axes[defaultOrder[0]] = .83f;  // Keep inverted throttle low.
            float target = step % 2 ? -.78f : .83f;
            if (!step) target = neutral[axis];
            for (int i = 0; i <= 2 * hz; ++i) {
                r.axes[axis] = target + (i % 2 ? .008f : -.008f);
                r.timestamp += 1. / hz;
                REQUIRE(rx.feed(r));
                REQUIRE(rx.advanceHold() == (step == 8 && i == 2 * hz));
                if (i < 2 * hz) {
                    REQUIRE(rx.step() == step && rx.calibrating() && rx.save().empty());
                    REQUIRE(std::abs(rx.heldSeconds() - double(i) / hz) < 1e-8);
                }
            }
            REQUIRE(rx.heldSeconds() == 0);
        }
        Profile p;
        REQUIRE(!rx.calibrating() && rx.calibrated() && Profile::decode(rx.save(), p));
        for (int i = 0; i < 4; ++i) {
            const auto& c = p.channels[i];
            REQUIRE(c.axis == defaultOrder[i]);
            REQUIRE(std::abs(c.center - neutral[c.axis]) < .01f);
            REQUIRE(std::abs(c.positive + .78f) < .01f && std::abs(c.negative - .83f) < .01f);
        }
    }
    std::cout << "Hands-free calibration passed at 20-1000 Hz\n";
}

void interruptedHolds() {
    Session rx;
    Sticks output;
    REQUIRE(!rx.startCalibration() && !rx.calibrating());
    autocalibrate(rx);
    const auto saved = rx.save();
    Raw r = centered();
    r.timestamp = 100;
    auto poll = [&](int count, double dt = .05) {
        for (int i = 0; i < count; ++i) {
            r.timestamp += dt;
            REQUIRE(rx.feed(r) && !rx.advanceHold());
        }
    };
    poll(50);
    REQUIRE(rx.calibrated() && !rx.calibrating());
    REQUIRE(rx.startCalibration() && !rx.read(output) && !rx.calibrated());
    poll(32);
    REQUIRE(rx.heldSeconds() > 1.5);
    poll(1, .3);  // A stalled frame cannot count toward a hold.
    REQUIRE(rx.heldSeconds() == 0);
    poll(24);
    poll(1, -.25);
    REQUIRE(rx.heldSeconds() == 0);
    poll(24);
    poll(60, 0);
    REQUIRE(rx.heldSeconds() == 0 && rx.step() == 0);
    poll(40);
    REQUIRE(rx.step() == 1);
    r.axes[2] = .55f;
    poll(60);
    REQUIRE(rx.step() == 1 && rx.heldSeconds() == 0);  // Not near the stop.
    r.axes[2] = .81f;
    poll(35);
    r.axes[2] = .95f;
    poll(20);
    REQUIRE(rx.step() == 1 && rx.heldSeconds() < 1.);
    r.axes[3] = .9f;
    poll(43);
    REQUIRE(rx.step() == 1 && rx.heldSeconds() == 0);  // Two possible axes.
    r.axes[3] = centered().axes[3];
    poll(85);
    REQUIRE(rx.step() == 2 && rx.heldSeconds() == 0);  // Same stop held past two windows.
    r.axes[2] = centered().axes[2];
    r.axes[3] = -.97f;
    poll(50);
    REQUIRE(rx.step() == 2 && rx.heldSeconds() == 0);  // Opposite end of wrong axis.
    r.axes[3] = centered().axes[3];
    r.axes[2] = -.95f;
    poll(25);
    REQUIRE(rx.startCalibration() && rx.step() == 0 && rx.heldSeconds() == 0);
    REQUIRE(rx.save() == saved && !rx.calibrated());
    rx.cancel();
    REQUIRE(rx.calibrated() && rx.read(output));
    REQUIRE(rx.startCalibration());
    poll(20);
    r.key = "other-device";
    poll(50);
    REQUIRE(!rx.calibrating() && !rx.calibrated() && rx.save() == saved);
    REQUIRE(rx.startCalibration());
    poll(10);
    REQUIRE(!rx.feed({}) && !rx.calibrating() && rx.heldSeconds() == 0 && rx.save() == saved);
}

void persistence() {
    Session rx;
    const Profile good = autocalibrate(rx);
    const std::string original = rx.save();
    for (size_t i = 0; i < original.size(); ++i) {
        std::string damaged = original;
        damaged[i] ^= 1;
        REQUIRE(!rx.load(damaged) && rx.save() == original);
        REQUIRE(!rx.load(original.substr(0, i)) && rx.save() == original);
    }
    REQUIRE(!rx.load(std::string(3000, '0')));
    REQUIRE(!rx.load(original + "\nmalformed"));
    auto rejectMalformed = [&](std::string body) {
        const auto line = body + " " + detail::hexWord(detail::checksum(body));
        REQUIRE(!rx.load(line) && rx.save() == original);
    };
    const std::string body = original.substr(0, original.size() - 9);
    rejectMalformed("FPVR2 " + body.substr(6));
    rejectMalformed("FPVR1 bad/key " + body.substr(body.find(" 0.")));
    rejectMalformed(body + " 1");
    rejectMalformed(body + "\n");
    rejectMalformed("FPVR1 fixture-01 nan 1");
    for (int i = 0; i < 10; ++i) {
        Profile p = good;
        switch (i) {
        case 0: p.channels[3].axis = -1; break;
        case 1: p.channels[3].axis = 8; break;
        case 2: p.channels[0].axis = 1; break;
        case 3: p.channels[0].positive = p.channels[0].negative; break;
        case 4: p.channels[0].center = .6f; break;
        case 5: p.channels[0].positive = p.channels[0].center; break;
        case 6: p.deadband = .23f; break;
        case 7: p.arm = {ArmBinding::Axis, 2, -1, 1}; break;
        case 8: p.arm = {ArmBinding::Button, 128, 0, 1}; break;
        case 9: p.arm = {ArmBinding::Axis, 7, 0, .35f}; break;
        }
        REQUIRE(!p.valid() && p.encode().empty());
    }
}

void switches() {
    Session rx;
    autocalibrate(rx);
    Sticks s;
    REQUIRE(!rx.bindArm());
    Raw r = centered();
    r.axes[2] = -1;
    r.buttons[127] = true;
    r.buttons[8] = true;
    REQUIRE(rx.feed(r) && !rx.bindArm());  // Ambiguous.
    r.buttons[8] = false;
    REQUIRE(rx.feed(r) && rx.bindArm() && rx.read(s));
    REQUIRE(s.armBound && s.armOn && !s.armSafe);
    REQUIRE(rx.mapping().find("B128+") != std::string::npos);
    REQUIRE(rx.load(rx.save()) && !rx.bindArm());
    REQUIRE(rx.markArmOff());
    r.buttons[127] = false;
    REQUIRE(rx.feed(r) && rx.bindArm() && rx.read(s) && s.armOn);
    REQUIRE(rx.mapping().find("B128-") != std::string::npos);
    r.buttonCount = 8;
    REQUIRE(rx.feed(r) && !rx.read(s));
    r.buttonCount = 128;
    REQUIRE(rx.feed(r));
    rx.clearArm();
    REQUIRE(rx.read(s) && !s.armBound);
    for (int i = 4; i < 8; ++i) for (float sign : {-1.f, 1.f}) {
        r.axes[i] = -sign;
        REQUIRE(rx.feed(r) && rx.markArmOff());
        r.axes[i] = sign;
        REQUIRE(rx.feed(r) && rx.bindArm() && rx.load(rx.save()) && rx.read(s));
        REQUIRE(s.armOn && s.armBound && !s.armSafe);
        r.axes[i] = .01f;
        REQUIRE(rx.feed(r) && rx.read(s) && !s.armOn && !s.armSafe);
        r.axes[i] = -.89f * sign;
        REQUIRE(rx.feed(r) && rx.read(s) && !s.armOn && s.armSafe);
    }
}

Raw atRest(const Profile& p) {
    Raw r = centered();
    r.timestamp = 20.;
    for (const auto& c : p.channels) r.axes[c.axis] = c.center;
    const auto& throttle = p.channels[Profile::Throttle];
    r.axes[throttle.axis] = throttle.negative;
    return r;
}

void deflect(Raw& r, const Channel& c, float amount) {
    const float endpoint = amount < 0 ? c.negative : c.positive;
    r.axes[c.axis] = c.center + std::abs(amount) * (endpoint - c.center);
}

void usbModes() {
    Session rx;
    Sticks s;
    REQUIRE(!rx.markModeLow() && !rx.bindMode() && !rx.clearMode());
    const Profile p = autocalibrate(rx);
    Raw r = atRest(p);
    auto send = [&]() {
        r.timestamp += .02;
        return rx.feed(r);
    };
    REQUIRE(send() && rx.markArmOff());
    r.buttons[7] = true;
    REQUIRE(send() && rx.bindArm() && !rx.markModeLow());
    r.buttons[7] = false;
    const auto original = rx.save();
    REQUIRE(original.find("FPVR1 ") == 0);
    REQUIRE(send() && rx.markModeLow() && rx.modePending() && !rx.bindMode());
    REQUIRE(!rx.modePending() && rx.save() == original);
    REQUIRE(send() && rx.markModeLow());
    r.buttons[7] = true;
    REQUIRE(send() && !rx.bindMode() && !rx.modePending());
    r.buttons[7] = false;
    REQUIRE(send() && rx.markModeLow());
    r.axes[4] = r.axes[5] = 1;
    REQUIRE(send() && !rx.bindMode() && rx.save() == original);
    r.axes[5] = .064f;
    r.buttons[5] = true;
    REQUIRE(send() && !rx.bindMode() && rx.save() == original);
    r.buttons[5] = false;
    r.axes[0] = 1;
    REQUIRE(send() && !rx.bindMode() && !rx.modePending());
    r.axes[0] = p.channels[Profile::Roll].center;
    r.axes[2] = .3f;
    REQUIRE(send() && !rx.markModeLow());
    r = atRest(p);
    r.axes[4] = .95f;
    REQUIRE(send() && rx.markModeLow());
    r.axes[4] = .62f;
    REQUIRE(send() && !rx.bindMode() && rx.modePending());
    r.axes[4] = -.96f;
    REQUIRE(send() && rx.bindMode() && rx.modeBound() && !rx.modePending());
    const auto v2 = rx.save();
    REQUIRE(v2.find("FPVR2 ") == 0 && rx.modeMapping().back() == '-');
    REQUIRE(rx.load(v2) && rx.save() == v2 && rx.read(s));
    REQUIRE(s.modeUs == 2000 && s.armBound && !s.armOn && s.armSafe);
    r.axes[4] = .01f;
    REQUIRE(send() && rx.read(s) && s.modeUs == 1500);
    r.axes[4] = .87f;
    REQUIRE(send() && rx.read(s) && s.modeUs == 1000);
    REQUIRE(rx.markArmOff());
    r.axes[4] = -.96f;
    REQUIRE(send() && !rx.bindArm() && rx.save() == v2);
    Profile parsed;
    REQUIRE(Profile::decode(v2, parsed));
    Profile bad = parsed;
    bad.mode = bad.arm;
    REQUIRE(!bad.valid() && bad.encode().empty());
    bad.mode = {ArmBinding::Axis, 0, 1, -1};
    REQUIRE(!bad.valid());
    bad.mode = {ArmBinding::Axis, 7, 0, .01f};
    REQUIRE(!bad.valid());
    bad.mode = {ArmBinding::Axis, axisCount, -1, 1};
    REQUIRE(!bad.valid());
    bad.mode = {ArmBinding::Button, maxButtons, 0, 1};
    REQUIRE(!bad.valid());
    REQUIRE(!rx.load(v2 + " ") && rx.save() == v2);
    std::string corrupt = v2;
    corrupt[4] = '1';
    REQUIRE(!rx.load(corrupt) && rx.save() == v2);
    REQUIRE(rx.markModeLow());
    r.mask &= ~(1u << 6);
    REQUIRE(send() && !rx.modePending() && !rx.bindMode() && rx.save() == v2);
    r.mask = 255;
    REQUIRE(send() && rx.markModeLow());
    --r.buttonCount;
    REQUIRE(send() && !rx.modePending() && !rx.bindMode() && rx.save() == v2);
    ++r.buttonCount;
    REQUIRE(send() && rx.markModeLow());
    r.timestamp += .3;
    REQUIRE(send() && !rx.modePending() && !rx.bindMode() && rx.save() == v2);
    REQUIRE(rx.markModeLow());
    REQUIRE(!rx.feed({}) && !rx.modePending() && !rx.read(s) && s.modeUs == 0);
    REQUIRE(send() && !rx.bindMode() && rx.save() == v2);
    r.mask &= ~(1u << 4);
    REQUIRE(send() && !rx.read(s) && !rx.calibrated() && !s.armOn && s.modeUs == 0);
    r.mask = 255;
    REQUIRE(send() && rx.load(v2) && rx.markModeLow());
    rx.cancelMode();
    REQUIRE(!rx.modePending() && rx.status().empty() && rx.save() == v2);
    REQUIRE(rx.clearMode() && rx.save() == original && !rx.modeBound());
    REQUIRE(rx.read(s) && s.armBound && s.modeUs == 0);
    r.buttons[127] = true;
    REQUIRE(send() && rx.markModeLow());
    r.buttons[127] = false;
    REQUIRE(send() && rx.bindMode() && rx.modeMapping() == "B128-");
    REQUIRE(rx.read(s) && s.modeUs == 2000 && !s.armOn);
    r.buttons[127] = true;
    REQUIRE(send() && rx.read(s) && s.modeUs == 1000);
    r.buttonCount = 10;
    REQUIRE(send() && !rx.read(s) && s.modeUs == 0);
    r.buttonCount = maxButtons;
    REQUIRE(send() && rx.load(rx.save()));
    rx.clearArm();
    REQUIRE(rx.read(s) && !s.armBound && s.modeUs == 1000);
    REQUIRE(rx.markModeLow() && rx.startCalibration() && !rx.modePending());
    rx.cancel();
    REQUIRE(rx.modeBound());
    autocalibrate(rx);
    REQUIRE(!rx.modeBound() && rx.read(s) && s.modeUs == 0 && !s.armBound);
}

void centerChecks() {
    // Exercises asymmetric end stops, signed movement on both sides and a nonstandard axis order.
    for (int inv = 0; inv < 16; ++inv) for (int hz : {20, 30, 60, 144, 240}) {
        Session rx;
        const auto p = autocalibrate(rx, {4, 6, 0, 7}, inv);
        REQUIRE(rx.setDeadband(.20f));
        const std::string before = rx.save();
        Raw r = atRest(p);
        REQUIRE(rx.feed(r) && rx.startCenterCheck());
        for (int i = 1; i <= 2 * hz; ++i) {
            REQUIRE(rx.centerChecking() && !rx.centerComplete() && rx.centerSuggestion() == 0);
            r.timestamp += 1. / hz;
            const float sign = i % 2 ? -1.f : 1.f;
            deflect(r, p.channels[Profile::Roll], .012f * sign);
            deflect(r, p.channels[Profile::Pitch], -.018f * sign);
            deflect(r, p.channels[Profile::Yaw], i == hz ? .023f : -.004f);
            REQUIRE(rx.feed(r) && rx.advanceCenterCheck());
            Sticks live;
            REQUIRE(rx.read(live) && live.roll == 0 && live.pitch == 0 && live.yaw == 0 && live.throttle == 0);
            REQUIRE(std::abs(rx.centerSeconds() - double(i) / hz) < 1.e-7);
        }
        REQUIRE(!rx.centerChecking() && rx.centerComplete() && !rx.advanceCenterCheck());
        REQUIRE(almostEqual(rx.centerRoll(), .012f) && almostEqual(rx.centerPitch(), .018f));
        REQUIRE(almostEqual(rx.centerYaw(), .023f) && almostEqual(rx.centerPeak(), .023f));
        REQUIRE(almostEqual(rx.centerSuggestion(), .030f) && rx.save() == before);
        REQUIRE(rx.setDeadband(0) && !rx.centerComplete() && rx.centerSuggestion() == 0);
        Sticks live;
        REQUIRE(rx.read(live) && almostEqual(live.roll, .012f) && almostEqual(live.pitch, -.018f));
    }

    Session rx;
    const Profile p = autocalibrate(rx);
    const auto before = rx.save();
    for (int step = 0; step <= 9; ++step) {
        Raw r = atRest(p);
        deflect(r, p.channels[Profile::Yaw], -step / 200.f);
        REQUIRE(rx.feed(r) && rx.startCenterCheck());  // First sample counts toward the peak.
        deflect(r, p.channels[Profile::Yaw], 0);
        for (int i = 0; i < 40; ++i) {
            r.timestamp += .05;
            REQUIRE(rx.feed(r) && rx.advanceCenterCheck());
        }
        REQUIRE(rx.centerComplete() && almostEqual(rx.centerSuggestion(), (step + 1) / 200.f));
        REQUIRE(rx.save() == before);
        rx.cancelCenterCheck();
        REQUIRE(!rx.centerComplete() && rx.centerPeak() == 0 && !*rx.centerHint());
    }

    // Keep the same peak but change the time spent there. Extra polls during the quiet
    // part cannot conceal a sustained deflection. Opposite signs cannot cancel it either.
    for (int active : {10, 30}) {
        Raw r = atRest(p);
        REQUIRE(rx.feed(r) && rx.startCenterCheck());
        for (int i = 0; i < active; ++i) {
            r.timestamp += .05;
            deflect(r, p.channels[Profile::Pitch], i % 2 ? .035f : -.035f);
            REQUIRE(rx.feed(r) && rx.advanceCenterCheck());
        }
        const int quiet = (40 - active) * 10;
        deflect(r, p.channels[Profile::Pitch], 0);
        for (int i = 1; i <= quiet; ++i) {
            r.timestamp += .005;
            REQUIRE(rx.feed(r));
            REQUIRE(rx.advanceCenterCheck() == (i < quiet || active == 10));
        }
        REQUIRE(!rx.centerChecking() && rx.centerComplete() == (active == 10));
        REQUIRE(almostEqual(rx.centerSuggestion(), active == 10 ? .04f : 0.f));
        REQUIRE(rx.save() == before);
    }
    // The edges of the diagnostic range are inclusive. A sustained excursion just past
    // the drift limit is rejected after 250 ms even when the saved deadband hides it.
    for (float sign : {-1.f, 1.f}) for (float offset : {.02f, .0201f}) {
        Raw r = atRest(p);
        deflect(r, p.channels[Profile::Roll], sign * offset);
        REQUIRE(rx.feed(r) && rx.startCenterCheck());
        const bool held = offset > .02f;
        const int ticks = held ? 5 : 40;
        for (int n = 1; n <= ticks; ++n) {
            r.timestamp += .05;
            REQUIRE(rx.feed(r) && rx.advanceCenterCheck() == (!held || n < ticks));
        }
        REQUIRE(!rx.centerChecking() && rx.centerComplete() != held);
        REQUIRE(almostEqual(rx.centerSuggestion(), held ? 0.f : .025f) && rx.save() == before);
    }
    // Only an explicit edit changes the preset. The exact proposed step survives a reload.
    Raw r = atRest(p);
    REQUIRE(rx.feed(r) && rx.startCenterCheck());
    for (int i = 1; i <= 60; ++i) {
        r.timestamp += .0335;
        deflect(r, p.channels[Profile::Yaw], i == 60 ? .021f : 0.f);
        REQUIRE(rx.feed(r) && rx.advanceCenterCheck());
    }
    REQUIRE(rx.centerComplete() && almostEqual(rx.centerSuggestion(), .030f) && rx.save() == before);
    REQUIRE(rx.setDeadband(rx.centerSuggestion()) && !rx.centerComplete() && rx.save() != before);
    Session restarted;
    REQUIRE(restarted.feed(r) && restarted.load(rx.save()) && almostEqual(restarted.deadband(), .030f));
    REQUIRE(!restarted.centerComplete() && !restarted.centerChecking() && !*restarted.centerHint());
    std::cout << "Center check passed at 20-240 Hz across all axis reversals and 10 recommendation steps\n";
}

void centerInterruptions() {
    Session rx;
    REQUIRE(!rx.startCenterCheck() && !rx.centerChecking() && !rx.centerComplete());
    REQUIRE(rx.feed(centered()) && !rx.startCenterCheck() && *rx.centerHint());
    Profile p = autocalibrate(rx);
    const Raw low = atRest(p);
    auto begin = [&]() {
        REQUIRE(rx.feed(low) && rx.load(p.encode()) && rx.startCenterCheck());
        REQUIRE(rx.centerChecking() && !rx.centerComplete() && rx.centerSeconds() == 0);
    };
    auto stopped = [&]() {
        REQUIRE(!rx.centerChecking() && !rx.centerComplete() && !rx.advanceCenterCheck());
        REQUIRE(rx.centerSuggestion() == 0);
    };
    for (double gap : {-20., -.01, 0., .101, .5}) {
        begin();
        Raw r = low;
        r.timestamp += gap;
        REQUIRE(rx.feed(r) && !rx.advanceCenterCheck() && *rx.centerHint());
        stopped();
    }
    begin();
    Raw r = low;
    for (int i = 0; i < 25; ++i) {
        r.timestamp += .08;
        REQUIRE(rx.feed(r) && rx.advanceCenterCheck() == (i < 24));
    }
    stopped();  // Two seconds with too few samples.
    begin();
    r = low;
    for (int i = 0; i < 220; ++i) {
        r.timestamp += .01;
        Sticks s;
        REQUIRE(rx.feed(r) && rx.read(s) && rx.centerSeconds() == 0);
    }
    REQUIRE(rx.centerChecking() && !rx.advanceCenterCheck());
    stopped();  // A polling loop cannot advance the focused setup timer.
    for (int issue = 0; issue < 12; ++issue) {
        begin();
        r = low;
        r.timestamp += .01;
        switch (issue) {
        case 0: rx.cancel(); break;  // Focus loss or navigation.
        case 1: rx.cancelCenterCheck(); break;
        case 2: REQUIRE(rx.load(p.encode())); break;
        case 3: REQUIRE(!rx.load("bad")); break;
        case 4: REQUIRE(rx.setDeadband(.015f)); break;
        case 5: REQUIRE(rx.markArmOff()); break;
        case 6: REQUIRE(rx.startCalibration() && !rx.startCenterCheck() && rx.calibrating()); break;
        case 7: r.key = "other"; REQUIRE(rx.feed(r)); break;
        case 8: r.mask = 15; REQUIRE(rx.feed(r)); break;
        case 9: --r.buttonCount; REQUIRE(rx.feed(r)); break;
        case 10: r.timestamp = std::numeric_limits<double>::quiet_NaN(); REQUIRE(!rx.feed(r)); break;
        case 11: r.axes[0] = std::numeric_limits<float>::infinity(); REQUIRE(!rx.feed(r)); break;
        }
        stopped();
    }
    p.arm = {ArmBinding::Axis, 6, 0.f, 1.f};
    r = low;
    r.axes[6] = 0;
    for (int issue = 0; issue < 5; ++issue) {
        REQUIRE(rx.feed(r) && rx.load(p.encode()) && rx.startCenterCheck());
        Raw bad = r;
        bad.timestamp += .01;
        if (issue == 0) bad.axes[2] = 0;  // Raised throttle.
        if (issue == 1) bad.axes[6] = .5f;  // Intermediate is not OFF.
        if (issue == 2) bad.axes[6] = 1;
        if (issue == 3) deflect(bad, p.channels[Profile::Yaw], -.0451f);
        if (issue == 4) deflect(bad, p.channels[Profile::Roll], .40f);
        REQUIRE(rx.feed(bad) && !rx.advanceCenterCheck() && *rx.centerHint());
        stopped();
        REQUIRE(!rx.startCenterCheck() && rx.save() == p.encode());
        stopped();
    }

    // Model the host clearing the gate on loss. A canceled check never grants arming.
    REQUIRE(rx.feed(r) && rx.startCenterCheck() && !rx.feed({}));
    stopped();
    REQUIRE(!rx.connected() && !rx.startCenterCheck());
    Interlock gate;
    Sticks s;
    auto tick = [&](bool on) {
        r.timestamp += .01;
        r.axes[6] = on ? 1.f : 0.f;
        REQUIRE(rx.feed(r) && rx.read(s));
        return gate.update(s, .01, false);
    };
    for (int i = 0; i < 25; ++i) REQUIRE(!tick(true) && !gate.ready());
    for (int i = 0; i < 20; ++i) REQUIRE(!tick(false));
    REQUIRE(gate.ready() && tick(true) && gate.armed());
    REQUIRE(!tick(false) && !gate.armed() && rx.save() == p.encode());
}

void gates() {
    // A fresh 100 Hz packet arrives once per five 500 Hz game polls.
    // Only full intervals between confirmed centered samples count.
    for (int polls : {2,5,10}) {
        Interlock link;
        Sticks packet;
        packet.armBound = true;
        packet.timestamp = 1;
        const double dt = .010 / polls;
        for (int i = 0; i <= 20 * polls; ++i) {
            if (i && i % polls == 0) packet.timestamp += .010;
            REQUIRE(!link.update(packet, dt, false));
            REQUIRE(link.ready() == (i == 20 * polls));
        }
        packet.armSafe = false;
        packet.armOn = true;
        REQUIRE(!link.update(packet, dt, false)); // stale switch edge
        packet.timestamp += .010;
        REQUIRE(!link.update(packet, dt, false)); // held high
        packet.armOn = false;
        packet.armSafe = true;
        for (int i = 0; i < 20 * polls; ++i)
            REQUIRE(!link.update(packet, dt, false) && !link.ready());
        packet.timestamp += .210;
        REQUIRE(!link.update(packet, dt, false) && !link.ready());
    }
    int cases = 0;
    for (int hz : {20, 24, 30, 60, 90, 120, 144, 180, 240, 500, 1000})
    for (bool useSwitch : {false, true}) for (bool stamped : {false, true}) {
        Interlock gate;
        Sticks s;
        s.armBound = useSwitch;
        const double dt = 1.0 / hz;
        auto tick = [&](bool arm = false) {
            if (stamped) s.timestamp += dt;
            s.armOn = arm && useSwitch;
            s.armSafe = !s.armOn;
            return gate.update(s, dt, arm && !useSwitch);
        };
        auto waitReady = [&] {
            for (int i = 0; i < hz && !gate.ready(); ++i) REQUIRE(!tick());
            REQUIRE(gate.ready() && !gate.armed());
        };
        for (int i = 0; i < hz; ++i) REQUIRE(!tick(true));  // Held at startup.
        REQUIRE(!gate.armed());
        gate.reset();
        s.throttle = .25f;
        for (int i = 0; i < hz; ++i) REQUIRE(!tick() && !gate.ready());
        s.throttle = .02f;
        for (int i = 0; i < hz; ++i) {
            REQUIRE(!tick());
            REQUIRE(gate.ready() == ((i + 1) * dt + 1e-9 >= .20));
        }
        for (float* axis : {&s.roll, &s.pitch, &s.yaw}) {
            *axis = -.08f;
            REQUIRE(!tick(true) && !gate.ready());
            *axis = 0;
            waitReady();
        }
        REQUIRE(tick(true) && gate.armed());
        s.throttle = 1.f;
        s.yaw = -1;
        for (int i = 0; i < hz; ++i) REQUIRE(tick(useSwitch));
        REQUIRE(!tick(!useSwitch) && !gate.armed());
        s.throttle = 0;
        s.yaw = 0;
        waitReady();
        REQUIRE(tick(true));
        gate.reset();  // pause, reset or unplug
        REQUIRE(!gate.armed() && !gate.ready() && !tick(true));
        for (int i = 0; i < hz; ++i) REQUIRE(!tick(true));
        waitReady();
        // Key can emergency-disarm a bound switch even if it stays ON.
        REQUIRE(tick(true));
        REQUIRE(tick(useSwitch));
        REQUIRE(!gate.update(s, dt, true) && !gate.armed());
        gate.reset();
        REQUIRE(!gate.update(s, 2, true) && !gate.ready());
        if (!useSwitch) {
            // The host sends independent, non-repeating key-down events.
            // A second press on the very next sample must always cut power.
            waitReady();
            REQUIRE(tick(true) && gate.armed());
            REQUIRE(!tick(true) && !gate.armed() && !gate.ready());
        }
        ++cases;
    }
    Interlock gate;
    Sticks s;
    s.timestamp = 10;
    for (int i = 0; i < 100; ++i) REQUIRE(!gate.update(s, .01, false) && !gate.ready());
    for (int i = 0; i < 25; ++i) {
        s.timestamp += .01;
        REQUIRE(!gate.update(s, .01, false));
    }
    REQUIRE(gate.ready());
    REQUIRE(!gate.update(s, .01, true));  // No rising edge accepted on stale data.
    for (int i = 0; i < 20; ++i) {
        s.timestamp += .01;
        REQUIRE(!gate.update(s, .01, false));
    }
    REQUIRE(gate.ready());
    s.timestamp += .01;
    REQUIRE(gate.update(s, .01, true));
    for (int i = 0; i < 27; ++i) gate.update(s, .01, false);
    REQUIRE(!gate.armed() && !gate.ready());
    s.timestamp = 0;
    s.throttle = -1;
    REQUIRE(!gate.update(s, .1, true));
    s.throttle = std::numeric_limits<float>::quiet_NaN();
    REQUIRE(!gate.update(s, .1, true));
    std::cout << cases << " interlock schedules at 20-1000 Hz, including unplug, pause, reset and held arm\n";
}

#if defined(_WIN32)
void windowsFixtures() {
    JOYCAPSW c{};
    c.wNumAxes = 4;
    c.wNumButtons = 40;
    c.wXmin = 100;
    c.wXmax = 1100;
    c.wYmax = 65535;
    c.wRmax = 200;
    c.wVmax = 1024;
    c.wCaps = JOYCAPS_HASR | JOYCAPS_HASV;
    detail::Device mm;
    REQUIRE(mm.configureMM(4, c));
    REQUIRE(mm.sample.mask == 43 && mm.sample.buttonCount == 32);
    JOYINFOEX j{};
    j.dwXpos = 600;
    j.dwYpos = 65535;
    j.dwRpos = 0;
    j.dwVpos = 768;
    j.dwButtons = 1u << 31;
    REQUIRE(mm.readMM(c, j));
    REQUIRE(mm.sample.buttons[31] && mm.sample.axes[0] == 0 && mm.sample.axes[1] == 1 &&
            mm.sample.axes[3] == -1 && mm.sample.axes[5] == .5f);
    detail::Device other;
    REQUIRE(other.configureMM(5, c) && other.sample.key != mm.sample.key);
    c.wPid++;
    REQUIRE(!mm.readMM(c, j));
    c.wPid--;
    c.wVmax++;
    REQUIRE(!mm.readMM(c, j));
    c.wVmax--;
    j.dwXpos = 0;
    REQUIRE(!mm.readMM(c, j));
    c.wCaps = JOYCAPS_HASR;
    REQUIRE(!other.configureMM(2, c));
    detail::Device di;
    di.sample = centered();
    di.lo.fill(-100);
    di.hi.fill(100);
    DIJOYSTATE2 state{};
    state.lX = -100;
    state.lY = 75;
    state.lZ = 50;
    state.lRz = 25;
    state.lRx = -25;
    state.lRy = -50;
    state.rglSlider[0] = -75;
    state.rglSlider[1] = 100;
    state.rgbButtons[127] = 128;
    REQUIRE(di.readDI(state));
    const std::array<float, 8> expected = {-1, .75f, .5f, .25f, -.25f, -.5f, -.75f, 1};
    REQUIRE(di.sample.axes == expected && di.sample.buttons[127]);
    state.lX = 101;
    REQUIRE(!di.readDI(state));
    std::cout << "WinMM and DirectInput synthetic packet conversion passed\n";
}
#endif
}  // namespace

int main(int argc, char** argv) {
    wizard();
    timedWizard();
    interruptedHolds();
    persistence();
    switches();
    usbModes();
    centerChecks();
    centerInterruptions();
    gates();
    permutations();
#if defined(_WIN32)
    windowsFixtures();
#endif
    if (argc > 1 && std::string_view(argv[1]) == "--probe") {
        Radio rx;
        const bool online = rx.refresh();
        std::cout << "WinMM joystick candidates: " << rx.count() << '\n';
        if (online) {
            REQUIRE(rx.connected() && !rx.calibrated());
            REQUIRE(rx.poll());
        } else {
            REQUIRE(!rx.connected() && !rx.poll());
        }
    }
    std::cout << "RADIO PASS  " << checks << " assertions\n";
}
