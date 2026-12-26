// MSVC test executable consumes the exported ABI exactly as the Windows host does.
#include "bf_flight.h"
#include "../../src/flight/Flight.hpp"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <string>
#include <thread>
#include <vector>

namespace fs = std::filesystem;
static_assert(sizeof(bf_input) == 120 && sizeof(bf_output) == 68 && sizeof(bf_canvas) == 1328);
namespace {
int checks = 0, ticks = 0;
[[noreturn]] void failed(const char* expr, int line) {
    std::cerr << "Controller test line " << line << " failed: " << expr
              << " / " << bf_last_error() << " / " << bf_arm_reason() << '\n';
    bf_close();
    std::exit(1);
}
#define CHECK(expr) do { ++checks; if (!(expr)) failed(#expr, __LINE__); } while (false)
bf_input rest() {
    bf_input i{};
    i.attitude[3] = 1;
    i.accel[1] = 9.80665f;
    i.open_volts = i.volts = 25.2f;
    i.cells = 6;
    return i;
}
bf_output run(const bf_input &in, int n) {
    bf_output o{};
    for (int k = 0; k < n; ++k) {
        if (bf_step(&in, &o) != BF_OK) failed("bf_step", __LINE__);
        for (float m : o.motor) {
            if (!(m >= 0 && m <= 1) || ((!in.arm || !o.armed || o.failsafe) && m != 0))
                failed("motor limit or disarm", __LINE__);
        }
        ++ticks;
    }
    return o;
}
bf_settings settings() {
    bf_settings s{};
    CHECK(bf_get_settings(&s) == BF_OK);
    return s;
}
std::string glyphs(bool hd = false) {
    bf_canvas c{};
    CHECK(bf_osd(&c) == BF_OK);
    CHECK(c.cols == (hd ? 53 : 30) && c.rows == (hd ? 20 : 16));
    return {reinterpret_cast<const char*>(c.cells), sizeof c.cells};
}
void checkRaster(bool hd) {
    const int w = hd ? 1280 : 960, h = 720, stride = w * 4 + 16;
    std::vector<uint8_t> pixels(stride * h + 16, 0xA5);
    CHECK(bf_render(pixels.data(), w, h, w * 4 - 1) == BF_INVALID);
    CHECK(bf_render(pixels.data(), w, h, stride) == BF_OK);
    int coverage = 0, clear = 0;
    for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
        const auto alpha = pixels[y * stride + x * 4 + 3];
        coverage += alpha > 100;
        clear += alpha == 0;
    }
    CHECK(coverage > 600 && clear > w * h / 2);
    CHECK(std::all_of(pixels.end() - 16, pixels.end(), [](uint8_t b){ return b == 0xA5; }));
    std::cout << (hd ? "HD " : "Analog ") << w << "x" << h << ", " << coverage << " foreground pixels\n";
}
void verifyWarning(float volts, int expected, const std::string &warning) {
    auto in = rest();
    in.volts = volts;
    int visible = 0;
    for (int sample = 0; sample < 10; ++sample) {
        const auto o = run(in, 220);
        if (sample > 3) CHECK(o.battery_state == expected);
        if (glyphs().find(warning) != std::string::npos) ++visible;
    }
    CHECK(visible > 0 && visible < 10);
}
std::string fileBytes(const fs::path &path) {
    std::ifstream f(path, std::ios::binary);
    CHECK(f.good());
    return {std::istreambuf_iterator<char>(f), {}};
}

// Fly a symmetric 670 g test airframe without ground contact. The body
// supplies the next tick's IMU, pose and motor feedback, as in KilnCore.
// The angle controller changes PID targets downstream of getSetpointRate,
// so compare the body's motion rather than just the displayed stick curve.
struct Motion {
    double peakRate = 0, peakTilt = 0, finalTilt = 0;
};
Motion flyMode(int mode, int axis, int direction) {
    CHECK(bf_reset() == BF_OK && bf_port() == 0);
    auto in = rest();
    run(in, 300);
    in.arm = 1;
    CHECK(run(in, 120).armed);
    flight::Model model;
    model.reset({0, 50, 0});
    model.primeHover();
    Motion motion;
    for (int k = 0; k < 1800; ++k) {
        const auto &s = model.state;
        const auto rates = model.ratesDps();
        for (int j = 0; j < 3; ++j) {
            in.gyro_dps[j] = float(rates[j]);
            in.accel[j] = float(s.specificForce[j]);
            in.position[j] = float(s.position[j]);
            in.velocity[j] = float(s.velocity[j]);
        }
        in.attitude[0] = float(s.attitude.x);
        in.attitude[1] = float(s.attitude.y);
        in.attitude[2] = float(s.attitude.z);
        in.attitude[3] = float(s.attitude.w);
        for (int j = 0; j < 4; ++j) in.rpm[j] = float(s.rpm[j]);
        in.volts = float(s.voltage);
        in.open_volts = float(model.openCircuit());
        in.amps = float(s.current);
        in.mah = float(s.usedMah);
        in.throttle = .254f;
        const float stick = (k >= 300 && k < 550) ? .39f * float(direction) : 0;
        in.roll = axis == 0 ? stick : 0;
        in.pitch = axis == 1 ? stick : 0;
        bf_output o{};
        if (bf_step_mode(&in, &o, mode) != BF_OK || !o.armed || o.failsafe || o.clients ||
            (k >= 8 && (o.modes & 3u) != unsigned(mode)))
            failed("virtual level mode", __LINE__);
        ++ticks;
        flight::Motors motors{};
        std::copy_n(o.motor, 4, motors.begin());
        model.config.propsOut = o.props_out != 0;
        model.step({in.roll, in.pitch, 0, in.throttle, true}, {}, &motors);
        const double rate = model.ratesDps()[axis] * direction;
        const double up = s.attitude.rotate({0, 1, 0}).y;
        if (!std::isfinite(rate) || !std::isfinite(up)) failed("finite flight response", __LINE__);
        motion.finalTilt = std::acos(std::clamp(up, -1., 1.)) * flight::radToDeg;
        motion.peakTilt = std::max(motion.peakTilt, motion.finalTilt);
        motion.peakRate = std::max(motion.peakRate, rate);
    }
    std::cout << "Virtual mode " << mode << ", axis " << axis << ", sign " << direction
              << ", peak deg/s " << motion.peakRate << ", peak tilt " << motion.peakTilt
              << ", final tilt " << motion.finalTilt << '\n';
    return motion;
}
void verifyLevelModes() {
    for (int axis : {0, 1}) for (int sign : {-1, 1}) {
        const auto acro = flyMode(BF_MODE_ACRO, axis, sign);
        const auto angle = flyMode(BF_MODE_ANGLE, axis, sign);
        const auto horizon = flyMode(BF_MODE_HORIZON, axis, sign);
        CHECK(acro.peakRate > 80 && acro.finalTilt > 15);
        CHECK(angle.peakRate > 10 && angle.peakTilt > 2 && angle.finalTilt < 3);
        CHECK(horizon.peakRate > 10 && horizon.peakTilt > 2 && horizon.finalTilt < 3);
        CHECK(horizon.peakTilt > angle.peakTilt + 1 && acro.peakTilt > horizon.peakTilt + 1);
    }
    CHECK(bf_reset() == BF_OK && !run(rest(), 20).armed);
}

void verifyInput(const std::string &path) {
    auto in = rest();
    CHECK(!run(in, 60).armed && !*bf_arm_reason());
    in.arm = 1;
    in.throttle = .78f;
    CHECK(!run(in, 140).armed && std::strstr(bf_arm_reason(), "THROTTLE"));
    in.throttle = 0;
    CHECK(!run(in, 140).armed && std::strstr(bf_arm_reason(), "ARM_SWITCH"));
    in.arm = 0;
    CHECK(!run(in, 90).armed && !*bf_arm_reason());
    in.arm = 1;
    // Elapsed wall time must never advance the emulated gyro or radio clock.
    using namespace std::chrono_literals;
    run(in, 1);
    std::this_thread::sleep_for(35ms);
    run(in, 2);
    std::this_thread::sleep_for(28ms);
    const auto idle = run(in, 65);
    CHECK(idle.armed && !idle.failsafe && idle.motor[0] > 0 && idle.motor[0] < .08f);
    CHECK(bf_open(path.c_str(), 1) == BF_BUSY);
    CHECK(bf_preview("set roll_expo = 0", nullptr, 0) == BF_BUSY);
    CHECK(bf_apply("set roll_expo = 0", nullptr, 0) == BF_BUSY);
    CHECK(bf_configurator(5761) == BF_BUSY && bf_port() == 0);
    in.throttle = .23f;
    for (int sec = 0; sec < 3; ++sec) {
        const auto o = run(in, 999 - sec % 2);
        CHECK(o.armed && !o.failsafe && o.motor[1] > .2f);
        std::this_thread::sleep_for(32ms);
    }
    CHECK(glyphs().find("00:03") != std::string::npos);
    CHECK(bf_reset() == BF_OK);
    in = rest();
    CHECK(!run(in, 80).armed);
    const auto canvas = glyphs();
    CHECK(canvas.find("STATS") == std::string::npos && canvas.find("00:00") != std::string::npos);
    CHECK(canvas.find("25.2") != std::string::npos);
    for (int axis = 0; axis < 3; ++axis) {
        CHECK(bf_reset() == BF_OK);
        in = rest();
        run(in, 15);
        in.arm = 1;
        CHECK(run(in, 60).armed);
        in.throttle = .25f;
        std::fill_n(in.rpm, 4, 9000.f);
        run(in, 45);
        const float target = axis == 2 ? 560.f : 700.f;
        float *sticks[] = {&in.roll, &in.pitch, &in.yaw};
        *sticks[axis] = 1;
        const auto o = run(in, 32);
        CHECK(o.armed && std::abs(o.setpoint_dps[axis] - target) < 1);
        // RR FR RL FL. Roll lifts the left pair, pitch the rear pair,
        // right yaw the front-right and rear-left pair with props in.
        const int high[] = {12, 5, 6};
        for (int motor = 0; motor < 4; ++motor)
            CHECK((o.motor[motor] > .45f) == ((high[axis] & (1 << motor)) != 0));
        in.gyro_dps[axis] = 100;
        const auto feedback = run(in, 75);
        CHECK(std::abs(feedback.gyro_dps[axis] - 100) < 1.f);
        // A motor command with no corresponding motion should trip
        // Betaflight's own runaway guard in this deliberately stalled rig.
        CHECK(!run(in, 220).armed && std::strstr(bf_arm_reason(), "RUNAWAY"));
        in.arm = 0;
        CHECK(!run(in, 60).armed);
    }
    CHECK(bf_reset() == BF_OK);
    in = rest();
    in.roll = in.throttle = in.gyro_dps[1] = in.attitude[3] = std::numeric_limits<float>::quiet_NaN();
    const auto safe = run(in, 120);
    CHECK(!safe.armed && std::isfinite(safe.gyro_dps[1]) && std::abs(safe.setpoint_dps[0]) < 1);
}
void verifyPowerCycle() {
    // Begin before any stick input has crossed the low-throttle TPA threshold.
    // A one-tick roll disturbance exposes the first low-throttle derivative
    // response. Reset after a punch with pitch reversal and replay exactly.
    auto takeoff = []() {
        CHECK(bf_reset() == BF_OK);
        auto in = rest();
        run(in, 300);
        in.arm = 1;
        CHECK(run(in, 100).armed);
        in.throttle = .43f;
        std::vector<float> commands;
        commands.reserve(480 * 4);
        for (int k = 0; k < 480; ++k) {
            in.gyro_dps[0] = k == 1 ? 18.25f : 0.f;
            auto out = run(in, 1);
            for (float m : out.motor) commands.push_back(m);
        }
        return commands;
    };
    const auto cold = takeoff();
    CHECK(cold[4] > cold[6] && cold[4] > .1f);
    auto in = rest();
    in.arm = 1;
    in.throttle = .86f;
    for (int k = 0; k < 950; ++k) {
        in.pitch = k < 340 ? .42f : (k < 680 ? -.42f : 0.f);
        const auto out = run(in, 1);
        if (!out.armed) failed("in-flight reset fixture disarmed", __LINE__);
        in.gyro_dps[1] = out.setpoint_dps[1];
    }
    const auto warm = takeoff();
    CHECK(warm == cold);
    CHECK(bf_reset() == BF_OK);
    std::cout << "Power cycle reproduced all " << cold.size() << " first-launch motor commands\n";
}

void verifyGuardReset() {
    // The takeoff check deactivates after a controlled high-throttle flight.
    // A switch cycle should keep it deactivated. A power cycle restores it.
    auto armAndStall = []() {
        auto in = rest();
        CHECK(!run(in, 100).armed);
        in.arm = 1;
        CHECK(run(in, 100).armed);
        in.throttle = .25f;
        std::fill_n(in.rpm, 4, 9000.f);
        run(in, 45);
        in.roll = 1;
        run(in, 32);
        in.gyro_dps[0] = 100;
        return run(in, 295);
    };
    CHECK(bf_reset() == BF_OK);
    auto in = rest();
    in.arm = 1;
    CHECK(run(in, 100).armed);
    in.throttle = .86f;
    CHECK(run(in, 950).armed);
    CHECK(armAndStall().armed);
    CHECK(bf_reset() == BF_OK);
    CHECK(!armAndStall().armed && std::strstr(bf_arm_reason(), "RUNAWAY"));
    CHECK(bf_reset() == BF_OK);
    std::cout << "Takeoff guard stayed inactive after a switch cycle and returned on power cycle\n";
}

void verifyRxPhase() {
    // Changing the previous flight's length by one tick must never move the
    // first observable RC packet in a freshly reset 250 Hz receiver.
    float reference[16]{};
    for (int repetition = 0; repetition < 5; ++repetition) {
        CHECK(bf_reset() == BF_OK);
        auto in = rest();
        run(in, 100);
        in.roll = 1;
        for (int k = 0; k < 16; ++k) {
            const float actual = run(in, 1).setpoint_dps[0];
            if (!repetition) reference[k] = actual;
            else CHECK(std::abs(actual - reference[k]) < .01f);
        }
        CHECK(reference[15] > 699);
        run(rest(), 1 + repetition);
    }
    CHECK(bf_reset() == BF_OK);
}
void verifyDemo(const fs::path &root) {
    const auto source = root / "regular";
    const auto path = source.u8string();
    auto trace = []() {
        auto in = rest();
        run(in, 300);
        in.arm = 1;
        CHECK(run(in, 100).armed);
        std::vector<float> samples;
        for (int k = 0; k < 1100; ++k) {
            in.throttle = k < 590 ? .91f : 0.f;
            in.pitch = k >= 100 && k < 188 ? .45f : 0.f;
            const auto o = run(in, 1);
            if (!o.armed) failed("demo flight disarmed", __LINE__);
            for (float m : o.motor) samples.push_back(m);
            in.gyro_dps[1] = o.setpoint_dps[1];
        }
        return samples;
    };
    CHECK(bf_open(path.c_str(), 1) == BF_OK);
    const auto reference = settings();
    const auto stock = trace();
    CHECK(bf_open(":demo:", 1) == BF_BUSY);
    CHECK(bf_reset() == BF_OK);
    CHECK(bf_apply("set roll_srate = 91\nset p_pitch = 51\nset osd_vbat_pos = 3621", nullptr, 0) == BF_OK);
    CHECK(bf_open(path.c_str(), 0) == BF_OK);
    CHECK(bf_apply("set osd_vbat_pos = 2149", nullptr, 0) == BF_OK);
    bf_close();

    const auto config = source / "controller.eeprom";
    const auto layout = source / "hd.osd";
    const auto before = fileBytes(config), positions = fileBytes(layout);
    const auto first = fs::last_write_time(config), second = fs::last_write_time(layout);
    const auto cwd = fs::current_path();
    const auto empty = root / "no-demo-storage";
    CHECK(fs::create_directory(empty));
    fs::current_path(empty);
    CHECK(bf_open(":demo:other", 1) == BF_INVALID);
    for (int mode : {1, 0, 1}) {
        CHECK(bf_open(":demo:", mode) == BF_OK);
        const auto current = settings();
        if (mode) CHECK(std::memcmp(&reference, &current, sizeof current) == 0);
        CHECK(current.hd == mode && current.srate[0] == 70 && current.vbat_pos == 2081);
        CHECK(!glyphs(mode != 0).empty());
        CHECK(bf_port() == 0 && bf_configurator(5761) == BF_BUSY && bf_port() == 0);
        CHECK(bf_configurator(0) == BF_OK);
        char report[256]{};
        CHECK(bf_preview("set roll_srate = 85", report, sizeof report) == BF_BUSY && !*report);
        CHECK(bf_apply("set roll_srate = 85", nullptr, 0) == BF_BUSY);
        CHECK(trace() == stock);
        CHECK(bf_reset() == BF_OK && settings().srate[0] == 70);
        CHECK(trace() == stock);
        bf_close();
        CHECK(bf_reset() == BF_OFFLINE && bf_port() == 0);
    }
    fs::current_path(cwd);
    CHECK(fs::is_empty(empty));
    CHECK(fileBytes(config) == before && fileBytes(layout) == positions);
    CHECK(fs::last_write_time(config) == first && fs::last_write_time(layout) == second);
    CHECK(bf_open(path.c_str(), 0) == BF_OK);
    CHECK(settings().srate[0] == 91 && settings().vbat_pos == 2149);
    CHECK(bf_open(":demo:", 1) == BF_OK && settings().srate[0] == 70);
    CHECK(bf_open(path.c_str(), 1) == BF_OK);
    CHECK(settings().srate[0] == 91 && settings().p[1] == 51 && settings().vbat_pos == 3621);
    CHECK(bf_apply("set roll_srate = 86", nullptr, 0) == BF_OK && settings().srate[0] == 86);
    bf_close();
    std::cout << "Memory-only demos matched 4400 stock motor commands on each launch and restored both layouts\n";
}

void verifyPreviewSafety(const fs::path &dir) {
    const auto path = dir.u8string();
    const auto image = dir / "controller.eeprom";
    CHECK(bf_open(path.c_str(), 1) == BF_OK);
    char report[65537]{};
    const char *badHeaders =
        "rateprofile 1\nset roll_srate = 88\nrateprofile 4;\nset roll_srate = 93\n"
        "profile 1\nset p_roll = 55\nprofile +2\nset p_roll = 64\n"
        "rateprofile 1\nset rates_type = QUICK;\nset pitch_expo = 32\n"
        "set rates_type\nset yaw_expo = 42\nset rates_type = actual\nset roll_expo = 27";
    CHECK(bf_preview(badHeaders, report, sizeof report) == BF_OK);
    CHECK(!std::strstr(report, "93") && !std::strstr(report, "64"));
    CHECK(!std::strstr(report, "pitch_expo") && !std::strstr(report, "yaw_expo"));
    CHECK(std::strstr(report, "8 skipped") && std::strstr(report, "set roll_expo = 27"));
    CHECK(bf_apply(badHeaders, report, sizeof report) == BF_OK);
    auto s = settings();
    CHECK(s.rate_profile == 1 && s.pid_profile == 1 && s.p[0] == 55 && s.srate[0] == 88);
    CHECK(s.expo[0] == 27 && s.expo[1] != 32 && s.expo[2] != 42);
    const auto prior = fileBytes(image);
    CHECK(bf_preview("set osd_vbat_pos = 1023", report, sizeof report) == BF_REJECTED);
    CHECK(bf_preview("set roll_expo = 12", nullptr, 0) == BF_INVALID);
    CHECK(bf_apply("set roll_expo = 12", report, 12) == BF_REJECTED);
    CHECK(std::strstr(bf_last_error(), "buffer"));
    const char *conflict = "set roll_srate = 170\nset rates_type = BETAFLIGHT";
    CHECK(bf_preview(conflict, report, sizeof report) == BF_REJECTED);
    CHECK(std::strstr(report, "clamp roll_srate") && std::strstr(report, "profile 1"));
    CHECK(bf_apply(conflict, report, sizeof report) == BF_REJECTED && prior == fileBytes(image));

    // A family change must account for unmentioned axes on inactive profiles.
    CHECK(bf_apply("set roll_srate = 170\nrateprofile 2\nset rates_type = BETAFLIGHT\n"
                   "set yaw_rc_rate = 233\nrateprofile 0", nullptr, 0) == BF_OK);
    CHECK(bf_preview("rateprofile 1\nset rates_type = BETAFLIGHT\nrateprofile 0", report, sizeof report) == BF_REJECTED);
    CHECK(std::strstr(report, "clamp roll_srate"));
    CHECK(bf_preview("rateprofile 2\nset rates_type = ACTUAL", report, sizeof report) == BF_REJECTED);
    CHECK(std::strstr(report, "clamp yaw_rc_rate"));
    CHECK(bf_apply("rateprofile 1\nset rates_type = BETAFLIGHT\nset roll_srate = 99\n"
                   "rateprofile 2\nset rates_type = ACTUAL\nset yaw_rc_rate = 18", report, sizeof report) == BF_OK);
    CHECK(settings().rc_rate[2] == 18 && settings().rates_type == BF_RATE_ACTUAL);
    CHECK(bf_apply("rateprofile 1", nullptr, 0) == BF_OK);
    CHECK(settings().srate[0] == 99 && settings().rates_type == BF_RATE_BETAFLIGHT);

    // Large dumps keep every eligible command, including the last one.
    std::string many = "set pitch_expo = 21\n";
    for (int i = 0; i < 2300; ++i) many += "set not_in_report = 1\n";
    many += "set roll_srate = 97\nset yaw_rc_expo = 22";
    for (uint32_t capacity : { 512u, 65537u }) {
        CHECK(bf_preview(many.c_str(), report, capacity) == BF_OK);
        CHECK(std::strlen(report) < capacity && std::strstr(report, "Shortened report"));
        CHECK(std::strstr(report, "set pitch_expo = 21") && std::strstr(report, "set roll_srate = 97"));
        CHECK(std::strstr(report, "translate  set yaw_expo = 22") && !std::strstr(report, "not_in_report"));
    }
    CHECK(bf_apply(many.c_str(), report, 512) == BF_OK);
    CHECK(std::strstr(report, "Shortened report") && std::strstr(report, "translated  set yaw_expo = 22"));
    s = settings();
    CHECK(s.srate[0] == 97 && s.expo[1] == 21 && s.expo[2] == 22);
    const auto before = fileBytes(image);
    std::string over;
    for (int i = 0; i < 3000; ++i) over += "set roll_expo = 44\n";
    CHECK(bf_preview(over.c_str(), report, sizeof report) == BF_REJECTED);
    CHECK(std::strstr(report, "Too many commands"));
    CHECK(bf_apply(over.c_str(), nullptr, 0) == BF_REJECTED && before == fileBytes(image));
    bf_close();
}

void verifyProfiles(const fs::path &profile) {
    const auto eeprom = profile / "controller.eeprom";
    const auto profilePath = profile.u8string();
    const auto before = fileBytes(eeprom);
    CHECK(before.size() == 32768);
    char report[4096]{};
    CHECK(bf_preview(nullptr, report, sizeof report) == BF_INVALID && !*report);
    CHECK(bf_preview(std::string(1024*1024 + 1, 'x').c_str(), report, sizeof report) == BF_INVALID);
    CHECK(bf_preview("set roll_srate = bad;save\nset manufacturer_id = NOT_FOR_REPORT\n"
                     "set pilot_name = NOT_FOR_REPORT", report, sizeof report) == BF_REJECTED);
    CHECK(!std::strstr(report, "not_for_report") && !std::strstr(report, "NOT_FOR_REPORT"));
    CHECK(bf_preview("set vbat_warning_cell_voltage = 200", report, sizeof report) == BF_REJECTED);
    CHECK(std::strstr(report, "blocked"));
    CHECK(bf_preview("# NOT_FOR_REPORT\r\nrateprofile 3\nset rates_type = 0\nset roll_srate = 99\n"
                     "profile 2\nset p_pitch = 100\nset osd_vbat_pos = 2149\nset roll_rc_expo = 24\n"
                     "set motor_pwm_protocol = NOT_FOR_REPORT\nset pilot_name = NOT_FOR_REPORT",
                     report, sizeof report) == BF_OK);
    CHECK(std::strstr(report, "5 to apply, 2 to translate, 1 skipped, 1 hardware-specific"));
    CHECK(!std::strstr(report, "not_for_report") && !std::strstr(report, "NOT_FOR_REPORT"));
    CHECK(std::strstr(report, "set rates_type = BETAFLIGHT") && std::strstr(report, "set roll_expo = 24"));
    CHECK(bf_preview("set roll_expo = 1", report, 1) == BF_REJECTED && report[0] == 0);
    CHECK(settings().rate_profile == 0 && settings().pid_profile == 0 && settings().expo[0] == 25);
    CHECK(settings().srate[0] == 70 && settings().vbat_pos == 2081 && fileBytes(eeprom) == before);
    CHECK(bf_apply("serial 0 1\nresource MOTOR 1 B10\nset motor_pwm_protocol = PWM\nsave", report, sizeof report) == BF_REJECTED);
    CHECK(std::strstr(report, "3 hardware-specific") && fileBytes(eeprom) == before);
    CHECK(bf_apply("set vbat_warning_cell_voltage = 310\nset vbat_min_cell_voltage = 370", report, sizeof report) == BF_REJECTED);
    CHECK(std::strstr(report, "rolled back") && fileBytes(eeprom) == before);
    CHECK(bf_apply("# local copy\nset rates_type = 3\nset roll_srate = 81\nset roll_rc_expo = 31\nset p_pitch = 50\n"
                   "set vbat_warning_cell_voltage = 360\nset osd_vbat_pos = 2149\nset yaw_motors_reversed = 1\n"
                   "set pitch_expo = 101\nset osd_crosshairs_pos = 3104\nset debug_mode = GYRO_RAW\n"
                   "serial 0 1\nset motor_pwm_protocol = PWM\nsave", report, sizeof report) == BF_OK);
    CHECK(std::strstr(report, "3 translated") && std::strstr(report, "4 skipped") && std::strstr(report, "2 hardware-specific"));
    const auto a = settings();
    CHECK(a.srate[0] == 81 && a.expo[0] == 31 && a.expo[1] == 25 && a.p[1] == 50);
    CHECK(a.warning_cv == 360 && a.vbat_pos == 2149 && a.props_out && !a.hd);
    CHECK(glyphs().substr(3 * BF_OSD_COLS + 6, 4) == "25.2");
    CHECK(bf_apply("rateprofile 3\nset rates_type = BETAFLIGHT\nset roll_rc_rate = 110\nset roll_srate = 70\n"
                   "set roll_expo = 20\nprofile 3\nset p_pitch = 56\nset f_roll = 350", nullptr, 0) == BF_OK);
    const auto b = settings();
    CHECK(b.rates_type == BF_RATE_BETAFLIGHT && b.rate_profile == 3 && b.pid_profile == 3);
    CHECK(b.p[1] == 56 && b.f[0] == 350);
    auto cmd = rest();
    cmd.roll = 1;
    CHECK(std::abs(run(cmd, 200).setpoint_dps[0] - 733.3333f) < 1.f);
    CHECK(bf_apply("profile 0\nrateprofile 0", nullptr, 0) == BF_OK);
    CHECK(bf_apply("rateprofile 3\nset roll_srate = 180\nrateprofile 7\nset roll_expo = 61\nprofile 5\nset p_roll = 89", report, sizeof report) == BF_OK);
    CHECK(std::strstr(report, "5 skipped") && settings().srate[0] == 70 && settings().expo[0] == 20);
    CHECK(bf_apply("profile 0\nrateprofile 0", nullptr, 0) == BF_OK);
    CHECK(settings().p[1] == 50 && settings().srate[0] == 81);
    CHECK(bf_open(profilePath.c_str(), 1) == BF_OK && settings().hd && settings().srate[0] == 81);
    CHECK(glyphs(true).substr(BF_OSD_COLS + 2, 4) == "25.2");
    CHECK(bf_apply("set osd_vbat_pos = 3621", nullptr, 0) == BF_OK);
    CHECK(glyphs(true).substr(17 * BF_OSD_COLS + 38, 4) == "25.2");
    checkRaster(true);
    CHECK(bf_open(profilePath.c_str(), 0) == BF_OK && settings().vbat_pos == 2149);
    CHECK(bf_open(profilePath.c_str(), 1) == BF_OK && settings().vbat_pos == 3621);
    bf_close();
    CHECK(bf_open((profile.parent_path() / "fresh").u8string().c_str(), 0) == BF_OK);
    CHECK(settings().srate[0] == 70 && !settings().props_out && settings().vbat_pos == 2081);
    CHECK(bf_open(profilePath.c_str(), 0) == BF_OK && settings().srate[0] == 81);
    CHECK(std::abs(run(cmd, 200).setpoint_dps[0] - 810) < 1.f);

    // A directory at the temporary file name forces the atomic write to fail.
    const auto committed = fileBytes(eeprom);
    CHECK(fs::create_directory(profile / "controller.eeprom.new"));
    CHECK(bf_apply("set roll_srate = 99", report, sizeof report) == BF_IO);
    CHECK(fileBytes(eeprom) == committed && settings().srate[0] == 81);
    const auto bad = profile.parent_path() / "broken";
    CHECK(fs::create_directory(bad));
    const auto damaged = bad / "controller.eeprom";
    std::ofstream(damaged, std::ios::binary) << "not a controller";
    CHECK(bf_open(bad.u8string().c_str(), 0) == BF_IO);
    CHECK(fileBytes(damaged) == "not a controller" && settings().srate[0] == 81);
    auto badCrc = committed;
    badCrc[12] ^= 1;
    std::ofstream(damaged, std::ios::binary) << badCrc;
    CHECK(bf_open(bad.u8string().c_str(), 0) == BF_IO && fileBytes(damaged) == badCrc);
    bf_close();
}
} // namespace

int wmain(int argc, wchar_t **argv) {
    if (argc != 2 || !fs::path(argv[1]).is_absolute() || fs::exists(argv[1])) {
        std::cerr << "Pass one new absolute test directory.\n";
        return 2;
    }
    const auto profile = fs::path(argv[1]) / L"Virtual FC \u03b1";
    const auto path = profile.u8string();
    CHECK(bf_abi() == BF_ABI);
    const int canReload = bf_can_reload();
    CHECK(canReload == 0 || canReload == 1);
    std::cout << bf_version() << '\n';
    CHECK(bf_open("relative", 0) == BF_INVALID);
    CHECK(bf_open(path.c_str(), 2) == BF_INVALID && !fs::exists(profile));
    CHECK(bf_reset() == BF_OFFLINE && bf_configurator(0) == BF_OFFLINE && bf_port() == 0);
    const auto idle = rest();
    bf_output modeCheck{};
    CHECK(bf_step_mode(&idle, &modeCheck, BF_MODE_ANGLE) == BF_OFFLINE);
    CHECK(bf_open(path.c_str(), 0) == BF_OK);
    CHECK(bf_shutdown() == BF_BUSY);
    CHECK(bf_step_mode(&idle, &modeCheck, 3) == BF_INVALID && !modeCheck.armed);
    CHECK(bf_step(nullptr, nullptr) == BF_INVALID && bf_get_settings(nullptr) == BF_INVALID);
    CHECK(bf_configurator(80) == BF_INVALID && bf_configurator(65536) == BF_INVALID);
    const auto s = settings();
    CHECK(s.rates_type == BF_RATE_ACTUAL && s.rc_rate[0] == 14 && s.rc_rate[1] == 14 && s.rc_rate[2] == 12);
    CHECK(s.srate[0] == 70 && s.srate[1] == 70 && s.srate[2] == 56);
    CHECK(s.expo[0] == 25 && s.expo[1] == 25 && s.expo[2] == 20);
    checkRaster(false);
    verifyLevelModes();
    verifyPowerCycle();
    verifyGuardReset();
    verifyInput(path);
    verifyRxPhase();
    verifyWarning(20.7f, 1, "LOW BATTERY");
    verifyWarning(18.8f, 2, "LAND NOW");
    CHECK(bf_reset() == BF_OK);
    verifyProfiles(profile);
    verifyPreviewSafety(profile.parent_path() / "import");
    verifyDemo(profile.parent_path());
    bf_close();
    CHECK(bf_reset() == BF_OFFLINE);
    CHECK(bf_can_reload() == canReload);
    CHECK(bf_shutdown() == BF_OK);
    std::cout << checks << " MSVC checks, " << ticks << " 1 ms controller ticks passed\n";
    return 0;
}
