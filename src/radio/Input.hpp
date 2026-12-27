#pragma once

// Engine-neutral input and calibration. No device API, disk access or simulation ownership.
#include <algorithm>
#include <array>
#include <bitset>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <limits>
#include <locale>
#include <sstream>
#include <string>
#include <string_view>
#include <utility>

namespace fpv::radio {

inline constexpr int axisCount = 8;
inline constexpr int maxButtons = 128;
inline constexpr float defaultDeadband = 0.025f;
inline constexpr float minTravel = 0.36f;
inline constexpr float centerLimit = 0.40f;
inline constexpr const char* axisNames[] = {"X", "Y", "Z", "R", "U", "V", "S1", "S2"};

namespace detail {
inline bool finiteAxis(float x) noexcept {
    return std::isfinite(x) && x >= -1.f && x <= 1.f;
}
inline bool validKey(std::string_view key) noexcept {
    return !key.empty() && key.size() <= 160 &&
           key.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_.") ==
               std::string_view::npos;
}
inline bool validDeadband(float x) noexcept { return std::isfinite(x) && x >= 0 && x <= .20f; }
// Corruption detection for local saves only.
inline std::uint32_t checksum(std::string_view s) noexcept {
    std::uint32_t h = 2166136261u;
    for (char c : s) h = (h ^ static_cast<unsigned char>(c)) * 16777619u;
    return h;
}
inline std::string hexWord(std::uint32_t n) {
    std::string s(8, '0');
    for (int i = 7; i >= 0; --i, n >>= 4) s[i] = "0123456789abcdef"[n & 15];
    return s;
}
}  // namespace detail

// Timestamp is monotonic seconds at receipt, never a measurement of the radio's USB packet time.
struct Raw {
    bool online = false;
    std::string key, name;
    std::array<float, axisCount> axes{};
    unsigned mask = 0;
    std::bitset<maxButtons> buttons{};
    int buttonCount = 0;
    double timestamp = 0;

    bool has(int i) const noexcept {
        return online && i >= 0 && i < axisCount && (mask & (1u << i)) != 0;
    }
    bool valid() const noexcept {
        if (!online || !detail::validKey(key) || buttonCount < 0 || buttonCount > maxButtons ||
            mask >= (1u << axisCount) || !std::isfinite(timestamp) || timestamp < 0) return false;
        int n = 0;
        for (int i = 0; i < axisCount; ++i) if (has(i)) {
            if (!detail::finiteAxis(axes[i])) return false;
            ++n;
        }
        return n >= 4;
    }
};

// Positive roll banks right, positive pitch tips the nose down, positive yaw turns right.
struct Sticks {
    float roll = 0, pitch = 0, yaw = 0, throttle = 0;
    bool armBound = false, armOn = false;
    // Intermediate positions of a three-position switch count as neither ON nor safe OFF.
    bool armSafe = true;
    int modeUs = 0;  // Virtual AUX2. Zero leaves selection to the keyboard.
    double timestamp = 0;
    bool turtleBound = false, turtleOn = false, turtleSafe = true;
};

struct Channel {
    int axis = -1;
    float center = 0, positive = 0, negative = 0;
    bool valid() const noexcept {
        return axis >= 0 && axis < axisCount && detail::finiteAxis(center) &&
               std::abs(center) <= centerLimit &&
               detail::finiteAxis(positive) && detail::finiteAxis(negative) &&
               std::abs(positive - center) >= minTravel && std::abs(negative - center) >= minTravel &&
               (positive - center) * (negative - center) < 0;
    }
    float angular(float sample, float deadband) const noexcept {
        const float d = sample - center;
        const bool plus = d * (positive - center) >= 0;
        const float scale = (plus ? positive : negative) - center;
        const float amount = std::clamp((d / scale - deadband) / (1.f - deadband), 0.f, 1.f);
        return plus ? amount : -amount;
    }
    float power(float sample) const noexcept {
        // A non-centering throttle must have no mid-stick deadband or artificial hover detent.
        return std::clamp((sample - negative) / (positive - negative), 0.f, 1.f);
    }
};

struct ArmBinding {
    enum Kind { Keyboard, Button, Axis };
    Kind kind = Keyboard;
    int index = -1;
    float off = 0, on = 0;
    bool valid(unsigned usedMask) const noexcept {
        switch (kind) {
        case Keyboard: return index == -1 && off == 0 && on == 0;
        case Button: return index >= 0 && index < maxButtons &&
                            ((off == 0 && on == 1) || (off == 1 && on == 0));
        case Axis: return index >= 0 && index < axisCount && !(usedMask & (1u << index)) &&
                          detail::finiteAxis(off) && detail::finiteAxis(on) && std::abs(off - on) >= .55f;
        default: return false;
        }
    }
    bool overlaps(const ArmBinding& other) const noexcept {
        return kind != Keyboard && kind == other.kind && index == other.index;
    }
    bool present(const Raw& r) const noexcept {
        if (kind == Axis) return r.has(index);
        if (kind == Button) return index < r.buttonCount;
        return true;
    }
    float fraction(const Raw& r) const noexcept {
        const float value = kind == Axis ? r.axes[index] : (r.buttons[index] ? 1.f : 0.f);
        return (value - off) / (on - off);
    }
    std::string label() const {
        if (kind == Keyboard) return {};
        std::string s = kind == Button ? "B" + std::to_string(index + 1) : std::string(axisNames[index]);
        return s + (on > off ? '+' : '-');
    }
};

struct Profile {
    std::string key;
    // Wizard order lets the throttle stay at its low stop while learning the spring-loaded sticks.
    enum Index { Throttle, Yaw, Pitch, Roll };
    std::array<Channel, 4> channels{};
    float deadband = defaultDeadband;
    ArmBinding arm;
    ArmBinding mode, turtle;  // Same endpoint encoding as ARM. Keyboard means unassigned.

    bool valid() const noexcept {
        if (!detail::validKey(key) || !detail::validDeadband(deadband)) return false;
        unsigned used = 0;
        for (const auto& c : channels) {
            if (!c.valid() || (used & (1u << c.axis))) return false;
            used |= 1u << c.axis;
        }
        return arm.valid(used) && mode.valid(used) && turtle.valid(used) &&
               !arm.overlaps(mode) && !arm.overlaps(turtle) && !mode.overlaps(turtle);
    }
    bool matches(const Raw& r) const noexcept {
        if (!r.valid() || key != r.key || !valid()) return false;
        for (const auto& c : channels) if (!r.has(c.axis)) return false;
        return arm.present(r) && mode.present(r) && turtle.present(r);
    }
    bool read(const Raw& r, Sticks& out) const noexcept {
        out = {};
        if (!matches(r)) return false;
        auto value = [&](Index i) { return channels[i].angular(r.axes[channels[i].axis], deadband); };
        out.roll = value(Roll);
        out.pitch = value(Pitch);
        out.yaw = value(Yaw);
        out.throttle = channels[Throttle].power(r.axes[channels[Throttle].axis]);
        out.timestamp = r.timestamp;
        out.armBound = arm.kind != ArmBinding::Keyboard;
        if (out.armBound) {
            const float x = arm.fraction(r);
            out.armOn = x >= .80f;
            out.armSafe = x <= .20f;
        }
        out.turtleBound = turtle.kind != ArmBinding::Keyboard;
        if (out.turtleBound) {
            const float x = turtle.fraction(r);
            out.turtleOn = x >= .80f;
            out.turtleSafe = x <= .20f;
        }
        if (mode.kind != ArmBinding::Keyboard) {
            const float position = mode.fraction(r);
            out.modeUs = position <= .325f ? 1000 : position >= .675f ? 2000 : 1500;
        }
        return true;
    }
    std::string encode() const {
        if (!valid()) return {};
        std::ostringstream os;
        os.imbue(std::locale::classic());
        const bool hasTurtle = turtle.kind != ArmBinding::Keyboard;
        const char* version = hasTurtle ? "FPVR3 " : mode.kind != ArmBinding::Keyboard ? "FPVR2 " : "FPVR1 ";
        os << std::setprecision(std::numeric_limits<float>::max_digits10)
           << version << key << ' ' << deadband;
        for (const auto& c : channels)
            os << ' ' << c.axis << ' ' << c.center << ' ' << c.positive << ' ' << c.negative;
        os << ' ' << int(arm.kind) << ' ' << arm.index << ' ' << arm.off << ' ' << arm.on;
        if (hasTurtle || mode.kind != ArmBinding::Keyboard)
            os << ' ' << int(mode.kind) << ' ' << mode.index << ' ' << mode.off << ' ' << mode.on;
        if (hasTurtle)
            os << ' ' << int(turtle.kind) << ' ' << turtle.index << ' ' << turtle.off << ' ' << turtle.on;
        const std::string body = os.str();
        return body + " " + detail::hexWord(detail::checksum(body));
    }
    static bool decode(std::string_view s, Profile& destination) {
        if (s.size() < 20 || s.size() > 1024 || s[s.size() - 9] != ' ' ||
            s.find_first_of("\r\n\t") != std::string_view::npos) return false;
        const auto body = s.substr(0, s.size() - 9);
        if (s.substr(s.size() - 8) != detail::hexWord(detail::checksum(body))) return false;
        std::istringstream is{std::string(body)};
        is.imbue(std::locale::classic());
        std::string magic;
        Profile p;
        int kind = -1;
        if (!(is >> magic >> p.key >> p.deadband) || (magic != "FPVR1" && magic != "FPVR2" && magic != "FPVR3")) return false;
        for (auto& c : p.channels) if (!(is >> c.axis >> c.center >> c.positive >> c.negative)) return false;
        if (!(is >> kind >> p.arm.index >> p.arm.off >> p.arm.on) ||
            kind < ArmBinding::Keyboard || kind > ArmBinding::Axis) return false;
        p.arm.kind = static_cast<ArmBinding::Kind>(kind);
        if (magic != "FPVR1") {
            // FPVR3 always includes a mode slot, even with keyboard flight modes.
            const auto minimum = magic == "FPVR2" ? ArmBinding::Button : ArmBinding::Keyboard;
            if (!(is >> kind >> p.mode.index >> p.mode.off >> p.mode.on) ||
                kind < minimum || kind > ArmBinding::Axis) return false;
            p.mode.kind = static_cast<ArmBinding::Kind>(kind);
        }
        if (magic == "FPVR3") {
            if (!(is >> kind >> p.turtle.index >> p.turtle.off >> p.turtle.on) ||
                kind < ArmBinding::Button || kind > ArmBinding::Axis) return false;
            p.turtle.kind = static_cast<ArmBinding::Kind>(kind);
        }
        if (!is.eof() || !p.valid()) return false;
        destination = std::move(p);
        return true;
    }
    std::string mapping() const {
        if (!valid()) return "No calibration";
        std::string s;
        static constexpr const char* labels[] = {"Thr ", "Yaw ", "Pitch ", "Roll "};
        for (int i = 0; i < 4; ++i) {
            if (i) s += "  ";
            const auto& c = channels[i];
            s += labels[i];
            s += axisNames[c.axis];
            s += c.positive > c.negative ? '+' : '-';
        }
        s += "  Arm ";
        if (arm.kind == ArmBinding::Keyboard) s += "key";
        else s += arm.label();
        return s;
    }
};

// Feed complete samples, never deltas. A failed read clears all stick outputs. Calibration edits
// are transactional, so cancellation or a disconnect cannot overwrite the last good profile.
class Session {
public:
    const Raw& raw() const noexcept { return raw_; }
    const std::string& name() const noexcept {
        static const std::string missing("No USB radio");
        return raw_.online ? raw_.name : missing;
    }
    bool connected() const noexcept { return raw_.online; }
    bool calibrated() const noexcept { return !calibrating() && saved_.matches(raw_); }
    bool calibrating() const noexcept { return calibrating_; }
    int step() const noexcept { return step_; }
    static constexpr double holdSeconds = 2.0;
    double heldSeconds() const noexcept { return hold_.last - hold_.start; }
    const std::string& status() const noexcept { return status_; }
    std::string mapping() const { return calibrated() ? saved_.mapping() : "No active calibration"; }
    bool turtlePending() const noexcept { return pending_ == Pending::Turtle; }
    bool turtleBound() const noexcept { return calibrated() && saved_.turtle.kind != ArmBinding::Keyboard; }
    std::string turtleMapping() const { return turtleBound() ? saved_.turtle.label() : std::string{}; }
    bool modePending() const noexcept { return pending_ == Pending::Mode; }
    bool modeBound() const noexcept { return calibrated() && saved_.mode.kind != ArmBinding::Keyboard; }
    std::string modeMapping() const { return modeBound() ? saved_.mode.label() : std::string{}; }
    float deadband() const noexcept { return saved_.deadband; }
    bool setDeadband(float fraction) {
        if (!calibrated() || !detail::validDeadband(fraction)) return false;
        cancelSwitch();
        cancelCenterCheck();
        saved_.deadband = fraction;
        return true;
    }
    const char* prompt() const noexcept {
        static constexpr const char* prompts[] = {
            "Center all sticks including throttle. Set arm switch off.",
            "Hold throttle fully up.", "Hold throttle fully down.",
            "Hold yaw fully right.", "Hold yaw fully left.",
            "Hold pitch fully forward.", "Hold pitch fully back.",
            "Hold roll fully right.", "Hold roll fully left."
        };
        return connected() ? prompts[step_] : "Connect a USB joystick and rescan.";
    }
    bool read(Sticks& out) const noexcept {
        if (calibrating()) { out = {}; return false; }
        return saved_.read(raw_, out);
    }
    std::string save() const { return saved_.encode(); }
    bool load(std::string_view line) {
        cancelCenterCheck();
        Profile p;
        if (!Profile::decode(line, p)) return reject("Invalid radio profile. Calibrate the radio.");
        if (!p.matches(raw_)) return reject("Saved radio unavailable. Reconnect and rescan.");
        cancel();
        saved_ = std::move(p);
        armReference_ = {};  // A saved device may have reconnected with its switch ON.
        status_ = "Calibration loaded. Verify the live channels.";
        return true;
    }
    bool feed(const Raw& s) {
        if (!s.valid()) {
            cancel();
            raw_ = {};
            armReference_ = {};
            historySize_ = 0;
            return reject("Radio disconnected. Reconnect and rescan.");
        }
        if (s.key != raw_.key || s.mask != raw_.mask || s.buttonCount != raw_.buttonCount) {
            cancel();
            armReference_ = {};
            historySize_ = 0;
        }
        if (pending_ != Pending::None && (s.timestamp <= raw_.timestamp || s.timestamp - raw_.timestamp > .25))
            cancelSwitch();
        if (raw_.timestamp >= s.timestamp || !s.timestamp) {
            historySize_ = 0;
            hold_ = {};
        }
        raw_ = s;
        if (s.timestamp > 0) {
            history_[historyHead_] = {s.axes, s.timestamp};
            historyHead_ = (historyHead_ + 1) % history_.size();
            if (historySize_ < history_.size()) ++historySize_;
        }
        return true;
    }
    void cancel() {
        cancelCenterCheck();
        cancelSwitch();
        calibrating_ = false;
        hold_ = {};
        centerMask_ = 0;
        step_ = 0;
        center_ = {};
        draft_ = {};
        status_.clear();
    }
    // The focused setup page explicitly samples after each fresh poll. Neither polling nor
    // reading flight controls advances this timer. Advice never edits the saved mapping.
    void cancelCenterCheck() noexcept { check_ = {}; }
    bool centerChecking() const noexcept { return check_.running; }
    bool centerComplete() const noexcept { return check_.suggestion > 0; }
    double centerSeconds() const noexcept {
        return centerComplete() ? holdSeconds : (std::min)(holdSeconds, check_.last - check_.start);
    }
    float centerRoll() const noexcept { return check_.peak[0]; }
    float centerPitch() const noexcept { return check_.peak[1]; }
    float centerYaw() const noexcept { return check_.peak[2]; }
    float centerPeak() const noexcept { return (std::max)({centerRoll(), centerPitch(), centerYaw()}); }
    float centerSuggestion() const noexcept { return check_.suggestion; }
    const char* centerHint() const noexcept { return check_.hint; }
    bool startCenterCheck() noexcept {
        cancelSwitch();
        cancelCenterCheck();
        check_.running = true;
        check_.hint = "Release the sticks. Keep throttle low and arm off.";
        return advanceCenterCheck();
    }
    bool advanceCenterCheck() noexcept {
        if (!centerChecking()) return false;
        Sticks s;
        if (!connected()) return check_.stop("Reconnect and rescan the radio.");
        if (!read(s)) return check_.stop("Complete calibration first.");
        if (s.throttle > .05f) return check_.stop("Lower throttle and retry.");
        if (!s.armSafe || s.armOn) return check_.stop("Switch arm to OFF and retry.");
        const double dt = check_.samples ? s.timestamp - check_.last : 0.;
        if (s.timestamp <= 0 || (check_.samples && (dt <= 0 || dt > .1 + 1e-9)))
            return check_.stop("Input interrupted. Retry the check.");

        // Normalize each side using its measured travel before the saved deadband hides drift.
        constexpr Profile::Index axes[] = {Profile::Roll, Profile::Pitch, Profile::Yaw};
        constexpr float epsilon = .000001f;  // Rounding near calibrated half-percent steps.
        constexpr float driftLimit = .02f + epsilon;
        for (std::size_t i = 0; i < check_.peak.size(); ++i) {
            const Channel& ch = saved_.channels[axes[i]];
            const float value = ch.angular(raw_.axes[ch.axis], 0.f);
            const float amount = std::abs(value);
            const float previous = check_.previous[i];
            check_.peak[i] = (std::max)(check_.peak[i], amount);
            // A time average avoids bias toward busy frames. Absolute values avoid cancellation.
            check_.area[i] += .5 * dt * (std::abs(previous) + amount);
            // A short deliberate hold can pass a two-second average. Reject it separately.
            if (amount > driftLimit && std::abs(previous) > driftLimit && previous * value > 0)
                check_.held[i] += dt;
            else check_.held[i] = 0.;
            check_.previous[i] = value;
        }
        if (!check_.samples) check_.start = s.timestamp;
        ++check_.samples;
        check_.last = s.timestamp;
        if (centerPeak() > .045f + epsilon) return check_.stop("Too much movement. Center the sticks and retry.");
        for (double held : check_.held)
            if (held + 1e-9 >= .25) return check_.stop("Stick held off center. Release and retry.");
        const double elapsed = check_.last - check_.start;
        if (elapsed + 1e-9 < holdSeconds) return true;
        if (check_.samples < 41) return check_.stop("Too few samples. Retry the check.");
        for (double area : check_.area)
            if (area > driftLimit * elapsed) return check_.stop("Center drift too high. Retry or recalibrate.");

        // Round the worst peak up to 0.5 percentage points and allow one extra step.
        const int steps = static_cast<int>(std::ceil((centerPeak() - epsilon) * 200.f)) + 1;
        check_.suggestion = std::clamp(steps, 1, 10) / 200.f;
        check_.running = false;
        check_.hint = "Check complete. Deadband unchanged.";
        return true;
    }
    bool startCalibration() {
        cancel();
        if (!connected()) return reject("Connect a USB joystick and rescan.");
        calibrating_ = true;
        if (saved_.matches(raw_))
            for (const auto& c : saved_.channels) centerMask_ |= 1u << c.axis;
        return true;
    }
    // Called after a fresh poll only while the focused setup page is listening.
    // Elapsed receipt time counts, never frame count or time spent away.
    bool advanceHold() {
        if (!calibrating() || !connected()) return false;
        int axis = -1;
        const char* issue = poseIssue(raw_, axis);
        // On an unknown transmitter a centered auxiliary can hide a low throttle.
        // Its first movement tells us which axis must be centered. Retry hands-free.
        if (step_ == 1 && axis >= 0 && std::abs(center_.axes[axis]) > centerLimit) {
            startCalibration();
            centerMask_ |= 1u << axis;
            return reject("Center the stick you just moved.");
        }
        if (step_ == 0) {
            for (int i = 0; i < axisCount; ++i)
                if ((centerMask_ & (1u << i)) && std::abs(raw_.axes[i]) > centerLimit)
                    issue = "Center all four axes, including throttle.";
        }
        // Manual capture still supports radios that report a shortened OS range.
        if (!issue && axis >= 0 && std::abs(raw_.axes[axis]) < .72f)
            issue = "Move farther, or press Enter at the physical stop.";
        if (issue || raw_.timestamp <= 0 || raw_.timestamp <= hold_.last) {
            hold_ = {};
            return reject(issue ? issue : "Waiting for fresh radio input.");
        }
        status_.clear();
        bool restart = !hold_.start || raw_.timestamp - hold_.last > .25 ||
                       raw_.buttons != hold_.buttons;
        for (int i = 0; i < axisCount; ++i)
            if (raw_.has(i) && std::abs(raw_.axes[i] - hold_.axes[i]) > .05f) restart = true;
        if (restart) hold_ = {raw_.axes, raw_.buttons, raw_.timestamp, raw_.timestamp};
        hold_.last = raw_.timestamp;
        return heldSeconds() + 1e-9 >= holdSeconds && capture();
    }
    // A steady hold or a deliberate manual confirmation can commit the same pose.
    // True signals the complete 9-step commit, never an intermediate capture.
    bool capture() {
        cancelSwitch();
        cancelCenterCheck();
        hold_ = {};
        if (!connected()) return reject("Connect a USB joystick and rescan.");
        Raw sample = raw_;
        if (!stable(sample)) return reject("Hold the sticks still.");
        int candidate = -1;
        if (const char* issue = poseIssue(sample, candidate)) return reject(issue);
        status_.clear();
        if (step_ == 0) {
            calibrating_ = true;
            center_ = sample;
            draft_ = {};
            draft_.key = sample.key;
            if (saved_.matches(sample)) draft_.deadband = saved_.deadband;
            ++step_;
            return false;
        }
        auto& c = draft_.channels[(step_ - 1) / 2];
        if (step_ % 2) {
            c.axis = candidate;
            c.center = center_.axes[candidate];
            c.positive = sample.axes[candidate];
            ++step_;
            return false;
        }
        c.negative = sample.axes[candidate];
        if (step_ < 8) { ++step_; return false; }
        if (!draft_.matches(sample)) {
            cancel();
            return reject("Invalid stick ranges. Center and start again.");
        }
        saved_ = draft_;
        armReference_ = center_;
        cancel();
        status_ = "Calibration complete. Lower throttle and verify channels.";
        return true;
    }
    bool markArmOff() {
        cancelSwitch();
        cancelCenterCheck();
        if (!calibrated()) return reject("Calibrate the sticks first.");
        armReference_ = raw_;
        status_ = "Move just the arm switch to ON, then bind.";
        return true;
    }
    bool bindArm() {
        cancelSwitch();
        cancelCenterCheck();
        if (!calibrated()) return reject("Calibrate the sticks first.");
        if (!armReference_.online || armReference_.key != raw_.key)
            return reject("Record the OFF position first.");
        const auto b = movedSwitch(armReference_);
        if (b.kind == ArmBinding::Keyboard) return reject("Move exactly one unused axis or button.");
        if (b.overlaps(saved_.turtle))
            return reject("That switch controls Turtle. Choose another.");
        if (b.overlaps(saved_.mode))
            return reject("That switch selects flight modes. Choose another.");
        saved_.arm = b;
        status_ = "Switch bound. Return it to OFF before arming.";
        return true;
    }
    void clearArm() {
        cancelSwitch();
        cancelCenterCheck();
        if (!calibrated()) return;
        saved_.arm = {};
        status_ = "Keyboard arming selected.";
    }

    bool markModeLow() { return markLow(Pending::Mode); }
    bool bindMode() { return bindSwitch(Pending::Mode); }
    void cancelMode() noexcept { if (modePending()) cancelSwitch(); }
    bool clearMode() {
        cancelSwitch();
        if (!calibrated()) return reject("Calibrate the sticks first.");
        saved_.mode = {};
        status_ = "Keyboard flight modes selected.";
        return true;
    }
    bool markTurtleLow() { return markLow(Pending::Turtle); }
    bool bindTurtle() { return bindSwitch(Pending::Turtle); }
    void cancelTurtle() noexcept { if (turtlePending()) cancelSwitch(); }
    bool clearTurtle() {
        cancelSwitch();
        if (!calibrated()) return reject("Calibrate the sticks first.");
        saved_.turtle = {};
        status_ = "Keyboard Turtle selected.";
        return true;
    }

private:
    enum class Pending { None, Mode, Turtle };
    bool markLow(Pending target) {
        cancelCenterCheck();
        cancelSwitch();
        if (!switchCaptureSafe()) return false;
        armReference_ = {};
        pending_ = target;
        switchReference_ = raw_;
        status_ = target == Pending::Mode ? "Move only the mode switch to HIGH, then bind." :
                                            "Move only the Turtle switch to HIGH, then bind.";
        return true;
    }
    bool bindSwitch(Pending target) {
        if (pending_ != target) return reject("Record the LOW position first.");
        if (!switchCaptureSafe() || raw_.timestamp <= switchReference_.timestamp) {
            cancelSwitch();
            return reject("Lower throttle, switch arm OFF and record LOW again.");
        }
        const auto b = movedSwitch(switchReference_);
        if (b.kind == ArmBinding::Keyboard) return reject("Move exactly one unused axis or button.");
        if (b.overlaps(saved_.arm))
            return reject("That switch controls arming. Choose another.");
        if (target == Pending::Mode) {
            if (b.overlaps(saved_.turtle)) return reject("That switch controls Turtle. Choose another.");
            saved_.mode = b;
        } else {
            if (b.overlaps(saved_.mode)) return reject("That switch selects flight modes. Choose another.");
            saved_.turtle = b;
        }
        cancelSwitch();
        status_ = target == Pending::Mode ? "Mode switch bound. Verify the live positions." :
                                            "Turtle switch bound. Return it to LOW.";
        return true;
    }
    void cancelSwitch() noexcept {
        if (pending_ != Pending::None) status_.clear();
        pending_ = Pending::None;
        switchReference_ = {};
    }

protected:
    bool reject(std::string reason) { status_ = std::move(reason); return false; }
    bool switchCaptureSafe() {
        Sticks s;
        if (!read(s) || s.timestamp <= 0) return reject("Calibrate and check the receiver first.");
        if (!s.armSafe || s.armOn || s.throttle > .05f || std::abs(s.roll) > .055f ||
            std::abs(s.pitch) > .055f || std::abs(s.yaw) > .055f)
            return reject("Center sticks, lower throttle and switch arm OFF.");
        return true;
    }
    ArmBinding movedSwitch(const Raw& reference) const noexcept {
        int count = 0;
        ArmBinding b;
        for (int i = 0; i < raw_.buttonCount; ++i) if (reference.buttons[i] != raw_.buttons[i]) {
            b = {ArmBinding::Button, i, reference.buttons[i] ? 1.f : 0.f,
                 raw_.buttons[i] ? 1.f : 0.f};
            ++count;
        }
        for (int i = 0; i < axisCount; ++i) {
            if (!raw_.has(i) || std::abs(raw_.axes[i] - reference.axes[i]) < .55f) continue;
            bool used = false;
            for (const auto& c : saved_.channels) if (c.axis == i) used = true;
            if (used) continue;
            b = {ArmBinding::Axis, i, reference.axes[i], raw_.axes[i]};
            ++count;
        }
        return count == 1 ? b : ArmBinding{};
    }

private:
    struct CenterCheck {
        std::array<float, 3> peak{}, previous{};
        std::array<double, 3> area{}, held{};
        double start = 0, last = 0;
        std::size_t samples = 0;
        bool running = false;
        float suggestion = 0;
        const char* hint = "";
        bool stop(const char* reason) noexcept {
            running = false;
            hint = reason;
            return false;
        }
    } check_;
    const char* poseIssue(const Raw& sample, int& candidate) const noexcept {
        if (step_ == 0) {
            int centered = 0;
            for (int i = 0; i < axisCount; ++i)
                if (sample.has(i) && std::abs(sample.axes[i]) <= centerLimit) ++centered;
            return centered < 4 ? "Move all four stick axes to the middle." : nullptr;
        }
        const int n = (step_ - 1) / 2;
        for (int i = 0; i < axisCount; ++i) {
            if (!sample.has(i) || std::abs(sample.axes[i] - center_.axes[i]) < minTravel) continue;
            bool used = false;
            for (int j = 0; j < n; ++j) if (draft_.channels[j].axis == i) used = true;
            if (used) continue;
            if (candidate != -1) return "Move one new stick axis at a time.";
            candidate = i;
        }
        if (candidate < 0) return "Move the indicated stick to its stop.";
        if (std::abs(center_.axes[candidate]) > centerLimit)
            return "This axis was not centered. Restore switches or reset calibration.";
        const auto& c = draft_.channels[n];
        if (step_ % 2 == 0 && (candidate != c.axis ||
            (sample.axes[candidate] - c.center) * (c.positive - c.center) >= 0))
            return "Move the same stick to its opposite end.";
        return nullptr;
    }
    struct Hold {
        std::array<float, axisCount> axes;
        std::bitset<maxButtons> buttons;
        double start, last;
    };
    struct Reading { std::array<float, axisCount> axes; double timestamp; };
    // Average only stationary samples, never the flight path. Discard captures made mid-motion.
    bool stable(Raw& r) const noexcept {
        if (historySize_ < 2) return true;
        std::array<double, axisCount> sum{};
        int n = 0;
        for (std::size_t t = 0; t < historySize_; ++t) {
            const Reading& h = history_[(historyHead_ + history_.size() - t - 1) % history_.size()];
            if (r.timestamp - h.timestamp > .040) break;
            ++n;
            for (int i = 0; i < axisCount; ++i) if (r.has(i)) {
                if (std::abs(r.axes[i] - h.axes[i]) > .070f) return false;
                sum[i] += h.axes[i];
            }
        }
        if (n > 1) for (int i = 0; i < axisCount; ++i)
            if (r.has(i)) r.axes[i] = static_cast<float>(sum[i] / n);
        return true;
    }

    std::array<Reading, 24> history_{};
    std::size_t historySize_ = 0, historyHead_ = 0;
    Pending pending_ = Pending::None;
    Raw raw_, center_, armReference_, switchReference_;
    Profile saved_, draft_;
    Hold hold_{};
    unsigned centerMask_ = 0;
    bool calibrating_ = false;
    int step_ = 0;
    std::string status_;
};

// One gate per active pilot. The host calls reset on pause, loss of focus or device, reset,
// calibration, change of profile and before resuming. Pass the key's pressed edge, never key repeat.
class Interlock {
public:
    bool armed() const noexcept { return armed_; }
    bool ready() const noexcept { return ready_; }
    const char* status() const noexcept { return message_; }
    void reset() noexcept { *this = Interlock{}; }
    bool update(const Sticks& s, double dt, bool keyEdge) noexcept {
        if (!std::isfinite(dt) || dt < 0 || dt > .25 ||
            !detail::finiteAxis(s.roll) || !detail::finiteAxis(s.pitch) || !detail::finiteAxis(s.yaw) ||
            !detail::finiteAxis(s.throttle) || s.throttle < 0 ||
            !std::isfinite(s.timestamp) || s.timestamp < 0) {
            reset();
            message_ = "Input interrupted. Recenter to arm.";
            return false;
        }
        if (s.armBound != bound_) {
            reset();
            bound_ = s.armBound;
        }
        if (lastTime_ > 0) {
            if (s.timestamp < lastTime_ || s.timestamp - lastTime_ > .25) {
                reset();
                message_ = "Input gap. Recenter to arm.";
                return false;
            }
            if (s.timestamp == lastTime_) {
                stale_ += dt;
                if (stale_ > .25) {
                    reset();
                    message_ = "Stale input. Recenter to arm.";
                    return false;
                }
                dt = 0;
            } else {
                // Several render frames can share a single wireless packet.
                // Count the intervening time only on a new, centered sample
                // during an existing hold. Never outrun either clock. The
                // usual per-sample cap and all switch vetoes still apply.
                const double elapsed = dt + (centered_ > 0 ? stale_ : 0.);
                dt = (std::min)(elapsed, s.timestamp - lastTime_);
                stale_ = 0;
            }
        }
        lastTime_ = s.timestamp;
        // The host has already filtered key repeat and reports press events.
        // A second distinct press may land on the immediately following frame.
        const bool switchEdge = s.armOn && !switchHeld_;
        switchHeld_ = s.armOn;
        if (armed_) {
            if (keyEdge || (bound_ && !s.armOn)) {
                armed_ = false;
                return hold("Disarmed. Lower throttle and recenter.");
            }
            return true;
        }
        if (s.throttle > .05f) return hold("Lower throttle to arm.");
        if (std::abs(s.roll) > .055f || std::abs(s.pitch) > .055f || std::abs(s.yaw) > .055f)
            return hold("Center roll, pitch and yaw.");
        if (ready_ && stale_ == 0 && (bound_ ? switchEdge && !keyEdge : keyEdge)) {
            armed_ = true;
            ready_ = false;
            centered_ = 0;
            message_ = "Armed";
            return true;
        }
        if (bound_ && (s.armOn || !s.armSafe)) return hold("Switch arm OFF first.");
        if (keyEdge) return hold("Release arm before centering.");
        centered_ += (std::min)(dt, .05);
        ready_ = centered_ + 1e-9 >= .20;
        message_ = !ready_ ? "Hold center and low throttle." :
                   bound_ ? "Ready. Switch arm ON." : "Ready. Press arm.";
        return false;
    }

private:
    bool hold(const char* why) noexcept {
        centered_ = 0;
        ready_ = false;
        message_ = why;
        return false;
    }
    bool armed_ = false, ready_ = false, bound_ = false, switchHeld_ = false;
    double centered_ = 0, lastTime_ = 0, stale_ = 0;
    const char* message_ = "Lower throttle and center sticks.";
};

}  // namespace fpv::radio
