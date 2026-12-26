// Win64 simulation-only bridge to the libfpv-patched SimITL Betaflight target.
// The game owns the rigid body, powertrain, collisions and outer 1 ms clock.
// This translation unit never starts SimITL's physics or input polling.
#include "bf_flight.h"
#include "bf_import.h"
#include "core/bf_bridge.h"
#include "config/bf_config.h"
#include "osd/osd.h"
#include "sim/bf.h"
#include "util/log.h"

#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <memory>
#include <string>
#include <thread>
#include <vector>

extern "C" {
void sim_read_settings(bf_settings *);
void sim_read_telemetry(bf_output *);
void sim_read_rates(unsigned index, bf_settings *);
int sim_max_cell_voltage(void);
void sim_disarm(void);
void sim_select_level_mode(int mode);
void sim_reset_tpa_fade(void);
void sim_reset_takeoff_guard(void);
void sim_reset_throttle_filter(void);
void sim_reset_stick_filters(void);
int sim_layout_size(void);
void sim_get_layout(void *);
void sim_put_layout(const void *);
uint8_t *sim_eeprom(void);
int sim_eeprom_size(void);
bool sim_eeprom_valid(void);
}

#if defined(KILN_EXPERIMENTAL_STATIC_CLEANUP)
// Experimental final unload only. This exact MinGW package statically links
// its private libstdc++ with a dynamically allocated exception reserve.
// The cleanup symbol is specific to this toolchain, not a portable ABI.
#if !defined(__MINGW64__) || !defined(__SEH__) || defined(__clang__) || \
    __GNUC__ != 16 || __GNUC_MINOR__ != 2 || __GNUC_PATCHLEVEL__ != 0 || \
    __MINGW64_VERSION_MAJOR != 14 || __MINGW64_VERSION_MINOR != 0 || \
    __GLIBCXX__ != 20260807 || _GLIBCXX_RELEASE != 16 || __GXX_ABI_VERSION != 1021
#error Requalify the private runtime cleanup for this toolchain before enabling it.
#endif
namespace __gnu_cxx { void __freeres() noexcept; }
#endif

namespace {
namespace fs = std::filesystem;
namespace hw = SimITL::BF;
using Bytes = std::vector<uint8_t>;

struct Controller {
    bool active = false;
    bool demo = false;
    int listener = 0;
    std::atomic<bool> servicing{false};
    std::unique_ptr<std::thread> sockets;
    std::unique_ptr<fpv::OsdRenderer> renderer;
    SimITL::SimState sim{};
    fs::path dir;
    Bytes image;
    // A recovery must still belong to the same on-disk generation. Never
    // substitute bytes from a subsequent open or a failed pending save.
    Bytes committed;
    bool pending = false;
    bool writeFailed = false;
    bool firstSave = false;
    std::string error, reason;
};
// The C API has a single simulation thread. Avoid a function-local C++
// initialization guard and never destroy a controller under the loader lock.
// Only the owner touches the instance. An accidental shutdown from another
// thread can check the published owner without dereferencing the controller.
Controller *instance = nullptr;
std::atomic<DWORD> owner{0};
Controller &controller() {
    if (!instance) {
        instance = new Controller;
        owner.store(GetCurrentThreadId());
    }
    return *instance;
}
int fail(int code, const char *why) {
    controller().error = why;
    return code;
}
void reportTo(char *out, uint32_t n, const std::string &text) {
    if (!out || !n) return;
    size_t count = std::min<size_t>(text.size(), n - 1);
    while (count && count < text.size() && (uint8_t(text[count]) & 0xC0) == 0x80) --count;
    std::memcpy(out, text.data(), count);
    out[count] = 0;
}
// Keep Windows paths wide all the way to the exact, fixed-size read.
// Narrow path conversions and standard streams can hold per-thread resources
// until the simulation thread exits, well beyond the lifetime of this DLL.
bool readBytes(const fs::path &file, Bytes &out, size_t n) {
    if (n > MAXDWORD) return false;
    out.resize(n);
    HANDLE h = CreateFileW(file.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING,
                           FILE_ATTRIBUTE_NORMAL, nullptr);
    if (h == INVALID_HANDLE_VALUE) return false;
    LARGE_INTEGER size{};
    DWORD got = 0;
    const bool ok = GetFileSizeEx(h, &size) && size.QuadPart == static_cast<LONGLONG>(n) &&
                    ReadFile(h, out.data(), static_cast<DWORD>(n), &got, nullptr) && got == n;
    CloseHandle(h);
    return ok;
}
bool saveBytes(const fs::path &file, const Bytes &b, bool replace = true,
               const Bytes *expected = nullptr) {
    const auto next = file.wstring() + L".new";
    // A leftover staging file might be the only recoverable copy.
    // Create a new file exclusively, and act only on that open handle.
    const auto destination = file.wstring();
    const size_t nameBytes = destination.size() * sizeof(wchar_t);
    std::vector<unsigned char> storage(sizeof(FILE_RENAME_INFO) + nameBytes, 0);
    auto *rename = reinterpret_cast<FILE_RENAME_INFO *>(storage.data());
    rename->ReplaceIfExists = replace;
    rename->FileNameLength = static_cast<DWORD>(nameBytes);
    std::memcpy(rename->FileName, destination.data(), nameBytes);
    Bytes observed;
    if (expected) observed.resize(expected->size());
    HANDLE h = CreateFileW(next.c_str(), GENERIC_WRITE | DELETE, 0, nullptr, CREATE_NEW,
                           FILE_ATTRIBUTE_NORMAL | FILE_FLAG_WRITE_THROUGH, nullptr);
    if (h == INVALID_HANDLE_VALUE) return false;
    DWORD n = 0;
    const bool wrote = WriteFile(h, b.data(), DWORD(b.size()), &n, nullptr) &&
                       n == b.size() && FlushFileBuffers(h);
    // Keep the hangar lock for the entire session. Recheck after flushing,
    // including on every retry following a blocked close or layout change.
    const bool matches = !expected || (readBytes(file, observed, expected->size()) &&
                                       observed == *expected);
    const bool moved = wrote && matches &&
        SetFileInformationByHandle(h, FileRenameInfo, rename, static_cast<DWORD>(storage.size()));
    if (!moved) {
        FILE_DISPOSITION_INFO discard{TRUE};
        SetFileInformationByHandle(h, FileDispositionInfo, &discard, sizeof(discard));
    }
    CloseHandle(h);
    return moved;
}
bool validImage(const Bytes &image) {
    if (image.size() != size_t(sim_eeprom_size())) return false;
    // Bound every record and its terminator before firmware reads packed fields.
    size_t at = 2;
    while (at + 4 <= image.size()) {
        unsigned size = image[at] | (unsigned(image[at+1]) << 8);
        if (!size) {
            auto *mem = sim_eeprom();
            Bytes old(mem, mem + image.size());
            std::memcpy(mem, image.data(), image.size());
            const bool valid = sim_eeprom_valid();
            std::memcpy(mem, old.data(), image.size());
            return valid;
        }
        if (size < 6) break;
        at += size;
    }
    return false;
}
int flush() {
    auto &c = controller();
    if (!c.pending) return BF_OK;
    c.writeFailed = false;
    if (!validImage(c.image))
        return fail(BF_IO, "Invalid virtual controller image. Previous file preserved.");
    if (!c.demo && !saveBytes(c.dir / L"controller.eeprom", c.image, !c.firstSave,
                              c.firstSave ? nullptr : &c.committed)) {
        c.writeFailed = true;
        return fail(BF_IO, "Could not commit the virtual controller image. Previous file preserved.");
    }
    if (!c.demo) c.committed = c.image;
    c.pending = c.firstSave = false;
    return BF_OK;
}
bool runCli(const std::string &script) {
    char *response = nullptr;
    int code = bfb_cli_run(script.c_str(), &response);
    std::string text(response ? response : "");
    bfb_free(response);
    const auto error = text.find("###ERROR");
    if (error != std::string::npos) {
        controller().error = text.substr(error, text.find_first_of("\n\r", error) - error);
        return false;
    }
    if (code != BFB_CLI_OK) {
        controller().error = "Virtual controller CLI is busy.";
        return false;
    }
    return true;
}
std::string defaultLayout(bool hd) {
    // Keep the horizon and most of the view clear. Positions are Betaflight
    // words, including the sixth X bit used by the HD canvas.
    const int cols = hd ? 53 : 30;
    const int rows = hd ? 20 : 16;
    std::string s;
    auto at = [&](const char *name, int x, int y) {
        int word = (x & 31) | ((x & 32) << 5) | (y << 5) | 2048;
        s += std::string("set osd_") + name + "_pos = " + std::to_string(word) + "\n";
    };
    at("vbat", 1, 1);
    at("flymode", cols - 6, 1);
    at("current", 1, rows - 2);
    at("tim_2", cols - 7, rows - 2);
    at("warnings", cols / 2 - 6, rows / 2 + 3);
    at("crosshairs", (cols - 3) / 2, rows / 2 - 1);
    return s;
}
fs::path layoutPath(bool hd) {
    return controller().dir / (hd ? L"hd.osd" : L"analog.osd");
}
bool switchLayout(bool hd, bool fresh) {
    bf_settings current{};
    sim_read_settings(&current);
    if (!fresh && current.hd == int(hd)) return true;
    Bytes positions(sim_layout_size());
    bool found = false;
    if (!fresh) {
        // Validate the incoming bank before changing its partner.
        const auto file = layoutPath(hd);
        found = fs::exists(file);
        if (found && !readBytes(file, positions, sim_layout_size())) {
            controller().error = "Stored OSD layout is damaged. Left unchanged.";
            return false;
        }
        Bytes outgoing(positions.size()), prior;
        sim_get_layout(outgoing.data());
        const auto previous = layoutPath(current.hd != 0);
        const bool exists = fs::exists(previous);
        if ((exists && !readBytes(previous, prior, outgoing.size())) ||
            !saveBytes(previous, outgoing, exists, exists ? &prior : nullptr)) {
            controller().error = "Could not save previous OSD layout.";
            return false;
        }
    }
    if (!found) std::fill(positions.begin(), positions.end(), 0);
    sim_put_layout(positions.data());
    bfb_osd_set_canvas_config(hd ? 53 : 30, hd ? 20 : 16);
    std::string script = hd ? "set vcd_video_system = HD\n" : "set vcd_video_system = PAL\n";
    if (!found) script += defaultLayout(hd);
    return runCli(script + "save noreboot");
}

float safe(float x, float lo, float hi, float d = 0) {
    return std::isfinite(x) ? std::clamp(x, lo, hi) : d;
}
void simulate(const bf_input &in) {
    auto &c = controller();
    auto &s = c.sim;
    float rc[16];
    std::fill_n(rc, 16, -1.f);
    // SimITL's RX driver consumes AETR followed by AUX channels.
    rc[0] = c.listener ? 0 : safe(in.roll, -1, 1);
    rc[1] = c.listener ? 0 : safe(in.pitch, -1, 1);
    rc[2] = c.listener ? -1 : 2 * safe(in.throttle, 0, 1) - 1;
    rc[3] = c.listener ? 0 : safe(in.yaw, -1, 1);
    rc[4] = in.arm && !c.listener ? 1.f : -1.f;
    hw::setRcData(rc);
    const float rad = 0.017453292519943295f;
    // SimITL uses +Z forward. Its generator maps (-Z, X, -Y) to the
    // firmware's (roll, pitch, yaw); Betaflight measures positive yaw left.
    s.gyro = {safe(in.gyro_dps[1], -1998, 1998)*rad, safe(in.gyro_dps[2], -1998, 1998)*rad,
             -safe(in.gyro_dps[0], -1998, 1998)*rad};
    s.acc = {safe(in.accel[0], -1000, 1000), safe(in.accel[1], -1000, 1000), -safe(in.accel[2], -1000, 1000)};
    float d = 0;
    for (float v : in.attitude) d += v * v;
    if (d > 1e-8f && std::isfinite(d)) {
        d = 1 / std::sqrt(d);
        s.rotation = {-in.attitude[0]*d, -in.attitude[1]*d, in.attitude[2]*d, in.attitude[3]*d};
    } else s.rotation = {0, 0, 0, 1};
    s.stateInput.gravity = {0, -9.80665f, 0};
    for (int k = 0; k < 4; ++k) s.motorsState[k].rpm = safe(in.rpm[k], 0, 100000);
    s.stateInit.quadBatCellCount = uint8_t(in.cells > 0 && in.cells <= 8 ? in.cells : 6);
    s.batteryState.batVoltageSag = safe(in.volts, 0, 50, 0);
    s.batteryState.batVoltage = safe(in.open_volts, 0, 50, s.batteryState.batVoltageSag);
    s.batteryState.amperage = safe(in.amps, 0, 500);
    s.batteryState.mAhDrawn = safe(in.mah, 0, 100000);
    const float x = safe(in.position[0], -50000, 50000), y = safe(in.position[1], -5000, 10000);
    const float z = safe(in.position[2], -50000, 50000);
    bfb_gps_update(x, -z, y, safe(in.velocity[0], -300, 300), -safe(in.velocity[2], -300, 300),
                   safe(in.velocity[1], -300, 300));
    bfb_baro_update(y);
    for (int slice = 0; slice < 8; ++slice) hw::update(125, s);
}
void settle() {
    auto &c = controller();
    sim_disarm();
    hw::resetRcData();
    hw::setRcFailsafe(false);
    hw::setRcPacketLossHook(nullptr);
    bfb_rx_recovered();
    bfb_battery_reset();
    bfb_flight_time_reset();
    bfb_osd_restart();
    bf_input rest{};
    rest.attitude[3] = 1;
    rest.accel[1] = 9.80665f;
    rest.open_volts = rest.volts = 25.2f;
    rest.cells = 6;
    // Advance the firmware through calibration and its boot screen while the
    // host is still stationary. The game's own simulation time never advances.
    // resetRcData() clears the channels but its private last-packet timestamp
    // survives an in-process reboot. Two stationary samples put it on the
    // same phase even at first boot, where zero is the "no packet" marker.
    hw::setRcPacketRate(1000);
    simulate(rest);
    simulate(rest);
    hw::setRcPacketRate(250);
    int k = 2;
    // Let stale RX samples drain before a cold throttle filter start. A PT3
    // approaching 1000 from above can otherwise settle a fraction of a PWM
    // count above the cold value, changing rounding during long replays.
    for (; k < 64; ++k) simulate(rest);
    sim_reset_throttle_filter();
    // An in-process reboot can carry the previous stick movement into the
    // feedforward average. Re-prime only after the old samples have drained,
    // leaving the last 400 ms of the existing boot interval at neutral.
    for (; k < 4000; ++k) simulate(rest);
    sim_reset_stick_filters();
    for (; k < 10000 && (k < 4400 || bfb_settling()); ++k) simulate(rest);
    for (; k % 4; ++k) simulate(rest);
    if (bfb_is_armed()) sim_disarm();
    // On reboot the last high-throttle input may briefly reach firmware
    // before neutral RC data. Restore power-on latches after settling.
    sim_reset_tpa_fade();
    sim_reset_takeoff_guard();
    c.reason.clear();
}
void stopListener() {
    auto &c = controller();
    if (!c.sockets) return;
    c.servicing = false;
    hw::cancelSerial();
    c.sockets->join();
    c.sockets.reset();
    hw::stopSerial();
    bfb_ws_set_enabled(0);
    c.listener = 0;
}
} // namespace

// GNU ld redirects exactly the three file-storage hooks in the game DLL.
// The upstream standalone target retains its own test storage. An incomplete
// EEPROM write is never committed to the pilot's previous image.
extern "C" bool __wrap_loadEEPROMFromFile() {
    auto &c = controller();
    std::memcpy(sim_eeprom(), c.image.data(), c.image.size());
    return true;
}
extern "C" void __wrap_configUnlock() {}
extern "C" void __wrap_configLock() {
    auto &c = controller();
    std::memcpy(c.image.data(), sim_eeprom(), c.image.size());
    c.pending = true;
}

uint32_t bf_abi() { return BF_ABI; }
const char *bf_version() { return "Betaflight 2025.12.0 beta / SimITL / libfpv 1.13.3"; }
const char *bf_last_error() { return controller().error.c_str(); }
const char *bf_arm_reason() {
    auto &c = controller();
    if (!c.active) return "offline";
    if (c.listener) return "Configurator";
    const auto flags = bfb_arming_disable_flags();
    c.reason.clear();
    for (int n = 0; n < bfb_arming_disable_flag_count(); ++n) {
        if ((flags & (1u << n)) == 0) continue;
        if (!c.reason.empty()) c.reason += ", ";
        const auto *label = bfb_arming_disable_flag_name(n);
        c.reason += label ? label : "UNKNOWN";
    }
    return c.reason.c_str();
}

int bf_open(const char *profile, int hd) try {
    auto &c = controller();
    c.error.clear();
    if (!profile || !*profile || (hd != 0 && hd != 1)) return fail(BF_INVALID, "Profile path or layout invalid.");
    if (!c.active && c.pending)
        return fail(BF_IO, "The previous virtual controller still has unsaved settings.");
    const bool demo = std::strcmp(profile, ":demo:") == 0;
    if (c.active && (bfb_is_armed() || c.listener)) return fail(BF_BUSY, "Disarm and close Configurator before switching.");
    if (demo && c.active && c.pending) return fail(BF_BUSY, "Close the current controller before a demo.");
    if (c.active && flush() != BF_OK) return BF_IO;
    fs::path dir;
    bool fresh = true;
    Bytes image(sim_eeprom_size(), 0);
    if (!demo) {
        // Reject malformed UTF-8 before creating a directory or opening any file.
        const int count = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, profile, -1, nullptr, 0);
        if (count <= 1) return fail(BF_INVALID, "Invalid profile encoding.");
        std::wstring wide(size_t(count), L'\0');
        if (MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, profile, -1, wide.data(), count) != count)
            return fail(BF_INVALID, "Invalid profile encoding.");
        wide.pop_back();
        dir = fs::path(std::move(wide));
        if (!dir.is_absolute() || dir.native().rfind(L"\\\\", 0) == 0)
            return fail(BF_INVALID, "A local absolute profile directory is required.");
        fs::create_directories(dir);
        const auto file = dir / L"controller.eeprom";
        fresh = !fs::exists(file);
        if (!fresh && (!readBytes(file, image, sim_eeprom_size()) || !validImage(image)))
            return fail(BF_IO, "Virtual controller file is invalid. It has not been overwritten.");
    }
    if (c.active) sim_disarm();
    c.active = false;
    c.demo = demo;
    c.dir = std::move(dir);
    c.committed = fresh ? Bytes{} : image;
    c.image = std::move(image);
    c.firstSave = fresh;
    c.pending = c.writeFailed = false;
    bfb_ws_set_enabled(0);
    hw::resetRcData();
    hw::init();
    if (fresh) {
        const std::string defaults = fpv::betaflightBaseDefaults() +
            "map AETR1234\nfeature AIRMODE\nset small_angle = 180\nset craft_name = FIVE\n"
            "set rates_type = ACTUAL\nset roll_rc_rate = 14\nset pitch_rc_rate = 14\nset yaw_rc_rate = 12\n"
            "set roll_srate = 70\nset pitch_srate = 70\nset yaw_srate = 56\n"
            "set roll_expo = 25\nset pitch_expo = 25\nset yaw_expo = 20\nset osd_tim2 = 1\n";
        if (!runCli(defaults)) return BF_REJECTED;
    }
    if (!switchLayout(hd != 0, fresh)) return BF_REJECTED;
    bfb_reboot();
    settle();
    if (flush() != BF_OK) return BF_IO;
    if (!c.renderer) c.renderer = std::make_unique<fpv::OsdRenderer>();
    if (!c.renderer->ok() || !c.renderer->hdOk()) return fail(BF_IO, "Embedded OSD fonts unavailable.");
    c.active = true;
    return BF_OK;
} catch (...) { return fail(BF_IO, "Could not open virtual controller profile."); }

void bf_close() {
    const auto id = owner.load();
    if (id && id != GetCurrentThreadId()) return;
    auto &c = controller();
    if (!c.active) {
        // The same owner may retry only a previously failed write to the
        // original locked profile. Never commit an incomplete setup.
        if (c.writeFailed) flush();
        return;
    }
    stopListener();
    sim_disarm();
    flush();
    c.active = false;
    if (c.demo) {
        c.image.clear();
        c.pending = c.demo = false;
    }
}

int bf_can_reload() {
#if defined(KILN_EXPERIMENTAL_STATIC_CLEANUP)
    return 1;
#else
    return 0;
#endif
}

int bf_shutdown() {
    const auto id = owner.load();
    if (id && id != GetCurrentThreadId()) return BF_BUSY;
    if (instance) {
        if (instance->active || instance->listener || instance->sockets || instance->servicing.load())
            return BF_BUSY;
        // bf_close has no return value. Preserve an uncommitted image even
        // when the last atomic write failed during the first open.
        if (instance->pending) return BF_IO;
        delete instance;
        instance = nullptr;
    }
#if defined(KILN_EXPERIMENTAL_STATIC_CLEANUP)
    // The sole owner is about to release this image. Never run from a DLL
    // destructor, an ordinary close, or with any library callbacks in flight.
    static bool released = false;
    if (!released) {
        released = true;
        __gnu_cxx::__freeres();
    }
#endif
    owner.store(0);
    return BF_OK;
}

int bf_reset() {
    auto &c = controller();
    if (!c.active) return fail(BF_OFFLINE, "No open virtual controller.");
    if (c.listener) return fail(BF_BUSY, "Close Configurator to reset.");
    sim_disarm();
    bfb_reboot();
    settle();
    return flush();
}

int bf_step(const bf_input *in, bf_output *out) {
    auto &c = controller();
    if (out) *out = {};
    if (!in || !out) return fail(BF_INVALID, "Input and output are required.");
    if (!c.active) return fail(BF_OFFLINE, "No open virtual controller.");
    simulate(*in);
    out->armed = bfb_is_armed() && !c.listener;
    out->failsafe = bfb_failsafe_active();
    out->props_out = bfb_yaw_motors_reversed();
    out->clients = bfb_ws_client_count();
    out->arming_disabled = bfb_arming_disable_flags();
    out->modes = bfb_flight_mode_flags();
    if (out->armed && in->arm && !out->failsafe)
        for (int k = 0; k < 4; ++k) out->motor[k] = safe(c.sim.motorsState[k].pwm, 0, 1);
    sim_read_telemetry(out);
    if (c.pending && flush() != BF_OK) { *out = {}; return BF_IO; }
    return BF_OK;
}

int bf_step_mode(const bf_input *in, bf_output *out, int mode) {
    if (out) *out = {};
    if (!in || !out || (in->arm != 0 && in->arm != 1) ||
        mode < BF_MODE_ACRO || mode > BF_MODE_HORIZON)
        return fail(BF_INVALID, "Expected virtual flight inputs and Acro, Angle or Horizon.");
    const auto &c = controller();
    if (!c.active) return fail(BF_OFFLINE, "No open virtual controller.");
    if (c.demo || c.listener) return fail(BF_BUSY, "Virtual switch unavailable during demo or Configurator.");
    if (!in->arm) return bf_step(in, out);
    // Serialize with the rest of the simulation API. A regular step must
    // never inherit this request, including on a failed persistence check.
    struct Scope {
        explicit Scope(int selected) { sim_select_level_mode(selected); }
        ~Scope() { sim_select_level_mode(-1); }
    } selected(mode);
    return bf_step(in, out);
}

int bf_get_settings(bf_settings *out) {
    if (!out) return fail(BF_INVALID, "Missing settings destination.");
    *out = {};
    if (!controller().active) return fail(BF_OFFLINE, "No open virtual controller.");
    sim_read_settings(out);
    out->props_out = bfb_yaw_motors_reversed();
    return BF_OK;
}
int bf_osd(bf_canvas *out) {
    if (!out) return fail(BF_INVALID, "Missing OSD destination.");
    *out = {};
    if (!controller().active) return fail(BF_OFFLINE, "No open virtual controller.");
    int stride = 0;
    const uint8_t *cells = nullptr;
    bfb_osd_canvas(&cells, &out->cols, &out->rows, &stride);
    if (!cells || out->cols < 1 || out->rows < 1 || out->cols > BF_OSD_COLS || out->rows > BF_OSD_ROWS ||
        stride < out->cols) return fail(BF_INVALID, "Invalid firmware OSD dimensions.");
    for (int y = 0; y < out->rows; ++y)
        std::memcpy(out->cells + y * BF_OSD_COLS, cells + y * stride, out->cols);
    return BF_OK;
}
int bf_render(uint8_t *rgba, int width, int height, int stride) try {
    if (!rgba || width < 64 || width > 8192 || height < 48 || height > 8192 ||
        stride < width * 4 || stride > 65536) return fail(BF_INVALID, "Invalid OSD buffer dimensions.");
    bf_canvas canvas{};
    const int code = bf_osd(&canvas);
    if (code != BF_OK) return code;
    fpv::OsdCanvas c{canvas.cells, canvas.cols, canvas.rows, BF_OSD_COLS};
    c.visibleRows = canvas.rows;
    controller().renderer->rasterize(c, rgba, width, height, stride);
    return BF_OK;
} catch (...) { return fail(BF_IO, "Could not rasterize firmware OSD."); }

static int planImport(const char *text, char *report, uint32_t capacity, BfImport &plan, bool preview) {
    auto &c = controller();
    c.error.clear();
    reportTo(report, capacity, "");
    if (!c.active) return fail(BF_OFFLINE, "No open virtual controller.");
    if (c.demo) return fail(BF_BUSY, "The demonstration controller uses a read-only stock tune.");
    if (c.listener || bfb_is_armed()) return fail(BF_BUSY, "Disarm and close Configurator before importing settings.");
    if (!text || std::strlen(text) > 1024 * 1024) return fail(BF_INVALID, "A settings copy up to 1 MiB is required.");
    bf_settings current{};
    bf_get_settings(&current);
    const bool omitReport = !preview && !report && !capacity;
    if (!omitReport && (!report || !capacity))
        return fail(BF_INVALID, "Supply a report buffer for import preview.");
    std::array<bf_settings, 4> rates{};
    for (unsigned n = 0; n < rates.size(); ++n) sim_read_rates(n, &rates[n]);
    plan = bf_parse_copy(text, current, rates, preview, report ? capacity : UINT32_MAX);
    if (!plan.error.empty()) {
        reportTo(report, capacity, "Import blocked. " + plan.error);
        return fail(BF_REJECTED, plan.error.c_str());
    }
    reportTo(report, capacity, plan.report);
    if (!plan.accepted) return fail(BF_REJECTED, "No supported commands in copy.");
    // Betaflight resets both endpoints to factory defaults when the minimum
    // meets or exceeds the active maximum. A copied maximum is not imported.
    const int maximum = sim_max_cell_voltage();
    if (plan.critical_cv >= maximum) {
        const auto reason = "Critical voltage must be below the saved cell maximum (" +
            std::to_string(maximum) + " cV).";
        reportTo(report, capacity, "Import blocked. " + reason);
        return fail(BF_REJECTED, reason.c_str());
    }
    if (plan.warning_cv < plan.critical_cv) {
        const char *reason = "Battery warning must be at or above critical voltage.";
        reportTo(report, capacity, std::string(preview ? "Import blocked. " : "Import rolled back. ") + reason);
        return fail(BF_REJECTED, reason);
    }
    return BF_OK;
}

int bf_preview(const char *text, char *report, uint32_t capacity) try {
    BfImport plan;
    return planImport(text, report, capacity, plan, true);
} catch (...) { return fail(BF_IO, "Could not preview virtual settings."); }

int bf_apply(const char *text, char *report, uint32_t capacity) try {
    auto &c = controller();
    BfImport plan;
    const auto checked = planImport(text, report, capacity, plan, false);
    if (checked != BF_OK) return checked;
    const Bytes prior = c.image;
    bool ok = runCli(plan.script + "save noreboot");
    bf_settings after{};
    sim_read_settings(&after);
    if (ok && (after.warning_cv != plan.warning_cv || after.critical_cv != plan.critical_cv)) {
        c.error = "Controller could not retain the requested battery thresholds.";
        ok = false;
    }
    const auto result = ok && validImage(c.image) ? flush() : BF_REJECTED;
    if (result != BF_OK) {
        c.image = prior;
        c.pending = c.writeFailed = false;
        if (c.error.empty()) c.error = "Virtual controller rejected the settings.";
        reportTo(report, capacity, "Import rolled back. " + c.error);
        bfb_reboot();
        settle();
        return result;
    }
    bfb_reboot();
    settle();
    return flush();
} catch (...) { return fail(BF_IO, "Could not complete virtual settings import."); }

int bf_port() { return controller().listener; }
int bf_configurator(int port) try {
    auto &c = controller();
    c.error.clear();
    if (!c.active) return fail(BF_OFFLINE, "No open virtual controller.");
    if (c.demo && port) return fail(BF_BUSY, "Configurator is disabled during demonstrations.");
    if (port && (port < 1024 || port > 65535)) return fail(BF_INVALID, "Invalid virtual UART port.");
    if (c.listener == port) return BF_OK;
    if (c.listener) {
        stopListener();
        if (bf_reset() != BF_OK) return BF_IO;
    }
    if (!port) return BF_OK;
    if (bfb_is_armed()) return fail(BF_BUSY, "Disarm before enabling Configurator.");
    bfb_ws_set_base_port(port - 1);
    bfb_ws_set_enabled(1);
    hw::restartSerial();
    if (hw::activeSerialPorts() != 1) {
        hw::stopSerial();
        bfb_ws_set_enabled(0);
        return fail(BF_PORT_BUSY, "Could not bind the virtual UART to loopback.");
    }
    c.servicing = true;
    c.sockets = std::make_unique<std::thread>([&c]() {
        while (c.servicing) hw::updateSerial();
    });
    c.listener = port;
    return BF_OK;
} catch (...) {
    controller().servicing = false;
    hw::stopSerial();
    bfb_ws_set_enabled(0);
    return fail(BF_IO, "Could not start the Configurator service.");
}
