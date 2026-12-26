#include "bf_import.h"

#include <algorithm>
#include <array>
#include <charconv>
#include <cctype>
#include <set>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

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
constexpr size_t reportLimit = 65536;
constexpr const char *axes[] = { "roll", "pitch", "yaw" };

// Keep a source-ordered report even for large dumps. Only skipped/device
// details may be shortened. Reserve the larger preview/apply wording so
// the same capacity works for both calls on unchanged controller settings.
struct Report {
    struct Row { bool command; std::string text; };
    std::vector<Row> rows;
    size_t required = 0, optional = 0;
    bool omitted = false;

    void add(int lineNo, const std::string &category, const std::string &message, bool command) {
        if (!command && omitted) return;
        std::string row = "L" + std::to_string(lineNo) + " " + category + "  " + message + "\n";
        if (command) {
            required += row.size();
            if (category == "apply") required += 2; // applied
            if (category == "translate") ++required; // translated
        } else {
            if (optional + row.size() > reportLimit) {
                omitted = true;
                return;
            }
            optional += row.size();
        }
        rows.push_back({command, std::move(row)});
    }

    void finish(BfImport &plan, const std::string &summary, bool preview, size_t budget) const {
        constexpr std::string_view shortened = "Shortened report. Only skipped or hardware-specific lines omitted.\n";
        size_t fixed = summary.size() + required + (preview ? 0 : 3);
        const bool shrink = omitted || fixed + optional > budget;
        if (shrink) fixed += shortened.size();
        if (fixed > budget) {
            plan.error = budget < reportLimit ? "Report buffer too small to show every command."
                                              : "Too many commands for a complete preview. Use a shorter copy.";
            return;
        }
        plan.report = summary;
        if (shrink) plan.report += shortened;
        size_t left = budget - fixed;
        for (const auto &row : rows) {
            if (!row.command) {
                if (row.text.size() > left) continue;
                left -= row.text.size();
            }
            plan.report += row.text;
        }
    }
};

const std::set<std::string> elements{
    "vbat", "avg_cell_voltage", "warnings", "current", "mah_drawn", "wh_drawn", "crosshairs",
    "ah", "ah_sbar", "flymode", "throttle", "craft_name", "tim_1", "tim_2", "g_force", "gps_speed",
    "gps_sats", "home_dir", "home_dist", "flight_dist", "compass_bar", "altitude", "disarmed",
    "pid_roll", "pid_pitch", "pid_yaw", "flip_arrow", "motor_diag", "battery_usage"
};
} // namespace

BfImport bf_parse_copy(const std::string &text, const bf_settings &current,
                       std::array<bf_settings, 4> rates, bool preview, uint32_t capacity) {
    BfImport plan;
    int lineNo = 0, skipped = 0, translated = 0, device = 0;
    Report details;
    const size_t budget = std::min<size_t>(reportLimit, capacity ? capacity - 1 : 0);
    auto note = [&](const std::string &category, const std::string &message) {
        details.add(lineNo, category, message, false);
    };
    auto skip = [&](const std::string &reason) {
        ++skipped;
        note("skipped", reason);
    };
    auto output = [&](const std::string &line, bool changed) {
        ++plan.accepted;
        if (changed) ++translated;
        const char *category = changed ? (preview ? "translate" : "translated") : (preview ? "apply" : "applied");
        details.add(lineNo, category, line, true);
        plan.script += line + "\n";
    };

    // A dump can switch between four PID and four rate profiles. A rejected
    // profile header must not redirect its settings into the previous profile.
    bool pidProfile = true;
    std::array<int, 4> family{};
    std::array<bool, 4> familySelected{};
    for (unsigned i = 0; i < family.size(); ++i) family[i] = rates[i].rates_type;
    int profile = current.rate_profile >= 0 && current.rate_profile < 4 ? current.rate_profile : -1;
    int warning = current.warning_cv, critical = current.critical_cv;
    // Split on LF just like getline. Preserve empty rows and a final
    // unterminated row without acquiring a stream's per-thread resources.
    std::string_view remaining(text);
    while (!remaining.empty()) {
        if (details.required > budget) break;
        const auto end = remaining.find('\n');
        std::string line(remaining.substr(0, end));
        remaining.remove_prefix(end == remaining.npos ? remaining.size() : end + 1);
        ++lineNo;
        if (lineNo == 1 && line.rfind("\xEF\xBB\xBF", 0) == 0) line.erase(0, 3);
        const auto comment = line.find('#');
        if (comment != line.npos) line.resize(comment);
        line = lower(trim(line));
        if (line.empty()) continue;
        // Invalidate the relevant context *before* the generic malformed-line
        // check. A bad "profile 4;" must never spill into the prior profile.
        const auto token = [](const std::string &s) {
            return s.substr(0, s.find_first_not_of("abcdefghijklmnopqrstuvwxyz_"));
        };
        const auto head = token(line);
        if (head == "profile") pidProfile = false;
        if (head == "rateprofile") profile = -1;
        if (head == "set" && profile >= 0 && token(trim(line.substr(3))) == "rates_type")
            family[profile] = -1;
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
            else skip(command + " outside 0–3");
            continue;
        }
        if (command != "set") {
            if (command == "defaults") skip("defaults ignored. Unlisted fields keep their saved values.");
            else if (hardware(command)) { ++device; note("hardware", "device command omitted"); }
            else skip("only supported virtual settings and profile selection are accepted");
            continue;
        }
        const auto eq = rest.find('=');
        if (eq == rest.npos) { skip("missing value"); continue; }
        const std::string key = trim(rest.substr(0, eq)), raw = trim(rest.substr(eq + 1));
        std::string name = key, value;
        int lo = 0, hi = -1;
        if (key == "osd_profile") {
            skip("osd_profile omitted. Use the App to select OSD profile 1, 2 or 3.");
            continue;
        }
        if (key == "vbat_max_cell_voltage") {
            skip("vbat_max_cell_voltage omitted. The saved cell maximum stays in effect.");
            continue;
        }
        // D boost and base D have different meanings across firmware versions.
        // Do not treat an old D-min command as current D-max or rewrite base D.
        if (key == "d_min_roll" || key == "d_min_pitch" || key == "d_min_yaw" ||
            key == "d_max_roll" || key == "d_max_pitch" || key == "d_max_yaw") {
            skip(key + " omitted. Review D and D Max in the Betaflight App.");
            continue;
        }
        if (key == "rates_type") {
            if (profile < 0) { skip("unavailable rate profile"); continue; }
            if (raw == "actual" || raw == "3") { value = "ACTUAL"; family[profile] = BF_RATE_ACTUAL; }
            else if (raw == "betaflight" || raw == "0") { value = "BETAFLIGHT"; family[profile] = BF_RATE_BETAFLIGHT; }
            else {
                family[profile] = -1;
                skip("unsupported rates_type, dependent rate fields ignored");
                continue;
            }
            rates[profile].rates_type = family[profile];
            familySelected[profile] = true;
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
        int rcAxis = -1, superAxis = -1;
        for (int i = 0; i < 3; ++i) {
            const std::string axis = axes[i];
            if (key == axis + "_rc_expo") name = axis + "_expo";
            if (name == axis + "_rc_rate") {
                rcAxis = i;
                lo = 1; hi = profile >= 0 && family[profile] == BF_RATE_BETAFLIGHT ? 255 : 200; rate = true;
            }
            if (name == axis + "_srate") {
                superAxis = i;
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
        if (osd) {
            const int x = (v & 31) | ((v & 1024) >> 5), y = (v >> 5) & 31;
            const int cols = current.hd ? 53 : 30;
            if (x >= cols || y >= (current.hd ? 20 : 16)) {
                skip(name + " outside active OSD canvas");
                continue;
            }
            // Both voltage strings occupy six cells with the icon and unit.
            // Bits 11–13 are independent visibility flags for OSD profiles 1–3.
            if ((key == "osd_vbat_pos" || key == "osd_avg_cell_voltage_pos") &&
                (v & 0x3800) && x + 6 > cols) {
                skip(name + " needs 6 cells. Use X 0–" + std::to_string(cols - 6) + ".");
                continue;
            }
        }
        if (rcAxis >= 0) rates[profile].rc_rate[rcAxis] = v;
        if (superAxis >= 0) rates[profile].srate[superAxis] = v;
        if (key == "vbat_warning_cell_voltage") warning = v;
        if (key == "vbat_min_cell_voltage") critical = v;
        output("set " + name + " = " + std::to_string(v), key != name);
    }
    // Betaflight validates all four profiles on save. A family change can
    // indirectly clamp an earlier command or an untouched stored axis.
    for (unsigned n = 0; n < rates.size(); ++n) {
        if (!familySelected[n]) continue;
        const auto &r = rates[n];
        const bool actual = r.rates_type == BF_RATE_ACTUAL;
        for (int axis = 0; axis < 3; ++axis) {
            const bool rc = r.rc_rate[axis] > (actual ? 200 : 255);
            const bool super = r.srate[axis] > (actual ? 200 : 100);
            if (rc || super) {
                plan.error = "Rate profile " + std::to_string(n) + " would clamp " + axes[axis] +
                    (rc ? "_rc_rate" : "_srate") + ". Set it within the chosen family's range.";
                return plan;
            }
        }
    }
    plan.warning_cv = warning;
    plan.critical_cv = critical;
    const auto summary = std::to_string(plan.accepted - translated) + (preview ? " to apply, " : " applied, ")
        + std::to_string(translated) + (preview ? " to translate, " : " translated, ")
        + std::to_string(skipped) + " skipped, " + std::to_string(device)
        + " hardware-specific\n";
    details.finish(plan, summary, preview, budget);
    return plan;
}
