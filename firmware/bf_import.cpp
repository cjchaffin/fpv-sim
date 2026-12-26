#include "bf_import.h"

#include <algorithm>
#include <array>
#include <charconv>
#include <cctype>
#include <set>
#include <sstream>
#include <string>

namespace {
std::string trim(std::string s) {
    const auto a = s.find_first_not_of(" \t\r");
    return a == s.npos ? "" : s.substr(a, s.find_last_not_of(" \t\r") - a + 1);
}
std::string lower(std::string s) {
    for (auto &c : s) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    return s;
}
bool integer(const std::string &s, int &out, int lo, int hi) {
    if (s.empty() || s.size() > 6) return false;
    const auto r = std::from_chars(s.data(), s.data() + s.size(), out);
    return r.ec == std::errc{} && r.ptr == s.data() + s.size() && out >= lo && out <= hi;
}
bool hardware(const std::string &s) {
    for (const auto prefix : {"serial", "resource", "dma", "timer", "vtx", "motor", "mixer", "rx", "gyro",
                              "acc_", "mag_", "align_", "baro", "gps_", "board", "manufacturer", "uart",
                              "dshot", "osd_displayport", "displayport", "blackbox", "beeper", "flash", "led"})
        if (s.rfind(prefix, 0) == 0) return true;
    return false;
}
const std::set<std::string> elements{
    "vbat", "avg_cell_voltage", "warnings", "current", "mah_drawn", "wh_drawn", "crosshairs",
    "ah", "ah_sbar", "flymode", "throttle", "craft_name", "tim_1", "tim_2", "g_force", "gps_speed",
    "gps_sats", "home_dir", "home_dist", "flight_dist", "compass_bar", "altitude", "disarmed",
    "pid_roll", "pid_pitch", "pid_yaw", "flip_arrow", "motor_diag", "battery_usage"
};
} // namespace

BfImport bf_parse_copy(const std::string &text, const bf_settings &current,
                       std::array<int, 4> family, bool preview) {
    BfImport plan;
    std::istringstream stream(text);
    int lineNo = 0, skipped = 0, translated = 0, device = 0;
    std::string details;
    auto note = [&](const std::string &category, const std::string &message) {
        if (details.size() < 65536)
            details += "L" + std::to_string(lineNo) + " " + category + "  " + message + "\n";
    };
    auto skip = [&](const std::string &reason) {
        ++skipped;
        note("skipped", reason);
    };
    auto output = [&](const std::string &line, bool changed) {
        ++plan.accepted;
        if (changed) ++translated;
        note(changed ? (preview ? "translate" : "translated") : (preview ? "apply" : "applied"), line);
        plan.script += line + "\n";
    };

    // A dump can switch between four PID and four rate profiles. A rejected
    // profile header must not redirect its settings into the previous profile.
    bool pidProfile = true;
    int profile = current.rate_profile;
    int warning = current.warning_cv, critical = current.critical_cv;
    for (std::string line; std::getline(stream, line);) {
        ++lineNo;
        if (lineNo == 1 && line.rfind("\xEF\xBB\xBF", 0) == 0) line.erase(0, 3);
        const auto comment = line.find('#');
        if (comment != line.npos) line.resize(comment);
        line = lower(trim(line));
        if (line.empty()) continue;
        if (line.size() > 160 || line.find_first_not_of("abcdefghijklmnopqrstuvwxyz0123456789_ \t=-.") != line.npos) {
            skip("malformed or non-setting line");
            continue;
        }
        const auto split = line.find_first_of(" \t");
        const auto command = line.substr(0, split);
        std::string rest = split == line.npos ? "" : trim(line.substr(split));
        if (command == "profile" || command == "rateprofile") {
            int value = 0;
            const bool valid = integer(rest, value, 0, 3);
            if (command == "profile") pidProfile = valid;
            else profile = valid ? value : -1;
            if (valid) output(command + " " + std::to_string(value), false);
            else skip("profile outside 0–3");
            continue;
        }
        if (command != "set") {
            if (hardware(command)) { ++device; note("hardware", "device command omitted"); }
            else skip("only supported virtual settings and profile selection are accepted");
            continue;
        }
        const auto eq = rest.find('=');
        if (eq == rest.npos) { skip("missing value"); continue; }
        const std::string key = trim(rest.substr(0, eq)), raw = trim(rest.substr(eq + 1));
        std::string name = key, value;
        int lo = 0, hi = -1;
        if (key == "rates_type") {
            if (profile < 0) { skip("unavailable rate profile"); continue; }
            if (raw == "actual" || raw == "3") { value = "ACTUAL"; family[profile] = BF_RATE_ACTUAL; }
            else if (raw == "betaflight" || raw == "0") { value = "BETAFLIGHT"; family[profile] = BF_RATE_BETAFLIGHT; }
            else {
                family[profile] = -1;
                skip("unsupported rates_type, dependent rate fields ignored");
                continue;
            }
            output("set rates_type = " + value, raw == "0" || raw == "3");
            continue;
        }
        if (key == "yaw_motors_reversed") {
            if (raw == "on" || raw == "1") value = "ON";
            else if (raw == "off" || raw == "0") value = "OFF";
            else { skip("yaw_motors_reversed expects ON or OFF"); continue; }
            output("set yaw_motors_reversed = " + value, raw == "0" || raw == "1");
            continue;
        }
        bool rate = false, pid = false;
        for (const std::string axis : {"roll", "pitch", "yaw"}) {
            if (key == axis + "_rc_expo") name = axis + "_expo";
            if (name == axis + "_rc_rate") {
                lo = 1; hi = profile >= 0 && family[profile] == BF_RATE_BETAFLIGHT ? 255 : 200; rate = true;
            }
            if (name == axis + "_srate") {
                hi = profile >= 0 && family[profile] == BF_RATE_BETAFLIGHT ? 100 : 200; rate = true;
            }
            if (name == axis + "_expo") { hi = 100; rate = true; }
            if (name == axis + "_rate_limit") { lo = 200; hi = 1998; rate = true; }
            if (name == "p_" + axis || name == "i_" + axis || name == "d_" + axis || name == "f_" + axis) {
                hi = name[0] == 'f' ? 1000 : 250; pid = true;
            }
        }
        if (rate && (profile < 0 || (family[profile] != BF_RATE_ACTUAL && family[profile] != BF_RATE_BETAFLIGHT))) {
            skip("unavailable rate profile or rate type");
            continue;
        }
        if (pid && !pidProfile) { skip("unavailable PID profile"); continue; }
        const bool osd = key.size() > 8 && key.rfind("osd_", 0) == 0 && key.substr(key.size() - 4) == "_pos"
                      && elements.count(key.substr(4, key.size() - 8));
        if (osd) hi = 65535;
        if (key == "vbat_warning_cell_voltage" || key == "vbat_min_cell_voltage") {lo = 100; hi = 500;}
        if (hi < 0) {
            if (hardware(name)) { ++device; note("hardware", "device parameter omitted"); }
            else skip("setting outside the supported subset");
            continue;
        }
        int v = 0;
        if (!integer(raw, v, lo, hi)) { skip(name + " outside " + std::to_string(lo) + "–" + std::to_string(hi)); continue; }
        if (osd && (v & 0x3800)) {
            const int x = (v & 31) | ((v & 1024) >> 5), y = (v >> 5) & 31;
            if (x >= (current.hd ? 53 : 30) || y >= (current.hd ? 20 : 16)) {
                skip(name + " outside active OSD canvas");
                continue;
            }
        }
        if (key == "vbat_warning_cell_voltage") warning = v;
        if (key == "vbat_min_cell_voltage") critical = v;
        output("set " + name + " = " + std::to_string(v), key != name);
    }
    plan.battery_valid = warning >= critical;
    plan.report = std::to_string(plan.accepted - translated) + (preview ? " to apply, " : " applied, ")
        + std::to_string(translated) + (preview ? " to translate, " : " translated, ")
        + std::to_string(skipped) + " skipped, " + std::to_string(device)
        + " hardware-specific\n" + details;
    return plan;
}
