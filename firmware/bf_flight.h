// Virtual Betaflight adapter. One instance per process. Call from one simulation
// thread. There is no device discovery, serial port, or hardware write path.
#pragma once
#include <stdint.h>

#if defined(BF_STATIC) || !defined(_WIN32)
#define BF_API
#elif defined(BF_BUILD)
#define BF_API __declspec(dllexport)
#else
#define BF_API __declspec(dllimport)
#endif

#ifdef __cplusplus
extern "C" {
#endif

enum {
    BF_OK = 0, BF_INVALID = -1, BF_OFFLINE = -2, BF_BUSY = -3,
    BF_IO = -4, BF_REJECTED = -5, BF_PORT_BUSY = -6,
    BF_RATE_BETAFLIGHT = 0, BF_RATE_ACTUAL = 3,
    BF_MODE_ACRO = 0, BF_MODE_ANGLE = 1, BF_MODE_HORIZON = 2,
    BF_OSD_COLS = 60, BF_OSD_ROWS = 22, BF_ABI = 1
};

typedef struct bf_input {
    float roll, pitch, yaw;             // -1..1, positive right bank, nose down, right yaw
    float throttle;                     // 0..1
    int32_t arm;                        // 0 or 1, virtual AUX1
    float gyro_dps[3];                  // measured roll, pitch, yaw, same signs as sticks
    float attitude[4];                  // xyzw body to world, +X right +Y up -Z forward
    float accel[3];                     // body specific force m/s², rest {0,9.80665,0}
    float position[3], velocity[3];      // world metres, m/s in the same coordinates
    float rpm[4];                       // rear right, front right, rear left, front left
    float volts, open_volts, amps, mah; // sagged / open-circuit pack, total draw, used
    int32_t cells;                      // 1..8, defaults to 6
} bf_input;

typedef struct bf_output {
    float motor[4];         // [0,1] in RPM order. Zero until the firmware arms
    float setpoint_dps[3];  // firmware command RPY, pilot signs
    float gyro_dps[3];      // filtered firmware gyro RPY, pilot signs
    int32_t armed, failsafe, props_out, clients;
    uint32_t arming_disabled, modes;
    int32_t battery_state;   // 0 OK, 1 warning, 2 critical, 3 absent
} bf_output;

typedef struct bf_canvas {
    int32_t cols, rows;                     // analog 30×16 or HD 53×20
    uint8_t cells[BF_OSD_ROWS * BF_OSD_COLS]; // row stride BF_OSD_COLS, raw firmware glyphs
} bf_canvas;

typedef struct bf_settings {
    int32_t rate_profile, pid_profile, rates_type;
    // Roll, pitch, yaw. Raw Betaflight CLI integers. ACTUAL uses 10 deg/s per unit
    // for rc_rate (centre) and srate (max), BETAFLIGHT uses hundredths, expo uses %.
    int32_t rc_rate[3], srate[3], expo[3], rate_limit[3];
    int32_t p[3], i[3], d[3], f[3];
    int32_t warning_cv, critical_cv;     // centivolts per cell
    int32_t vbat_pos, warnings_pos;      // native packed OSD position words
    int32_t hd, props_out;
} bf_settings;

BF_API uint32_t bf_abi(void);
BF_API const char *bf_version(void);
BF_API const char *bf_last_error(void);
BF_API const char *bf_arm_reason(void); // empty when no inhibit flags

// Open an isolated profile directory (absolute UTF-8), or switch while disarmed.
// hd=0 for analog, hd=1 for HD. Each profile stores both layouts and a shared tune.
// Use the exact token ":demo:" for a fresh memory-only stock controller.
// A demo never writes an EEPROM or layout, accepts no settings imports, and
// cannot start Configurator. bf_close discards it. Re-open the normal profile
// to restore pilot settings. bf_reset keeps the active profile mode.
// All int functions return BF_OK on success unless documented otherwise.
BF_API int bf_open(const char *profile_dir, int hd);
// If the final EEPROM write failed, bf_open refuses profile changes with BF_IO.
// Keep the original profile locked. After restoring write access the owner can
// call bf_close again to retry that write, then inspect bf_shutdown for BF_OK.
BF_API void bf_close(void);
// Optional terminal operation for the sole loader owner on the same simulation
// thread. Finish all callbacks, close Configurator and call bf_close first.
// BF_BUSY if still active, servicing or on another thread. BF_IO if unsaved.
// On error retain the module and state. On success make no further API
// calls before releasing your module reference. No file I/O or implicit close.
#define BF_HAS_SHUTDOWN 1
BF_API int bf_shutdown(void);
// Constant build capability. Check before attempting any cold reload. Only
// the opt-in, pinned static build returns 1. This grants no loader ownership.
BF_API int bf_can_reload(void);
BF_API int bf_reset(void); // disarm, clear controller history and settle virtual sensors
BF_API int bf_step(const bf_input *in, bf_output *out); // exactly 1 ms, eight 125 µs slices
// Optional per-tick virtual switch for normal flight. Pass BF_MODE_* only.
// It never drives an RC channel. out->modes & 3 reflects the firmware's
// actual level mode after RX processing, which may lag the request.
// Use bf_step for ordinary bindings, demos and Configurator.
#define BF_HAS_VIRTUAL_MODES 1
BF_API int bf_step_mode(const bf_input *in, bf_output *out, int mode);
BF_API int bf_osd(bf_canvas *out);
// Straight-alpha RGBA. A 960×720 analog or 1280×720 HD texture is a good start.
BF_API int bf_render(uint8_t *rgba, int width, int height, int stride_bytes);
BF_API int bf_get_settings(bf_settings *out);
// Read-only whitelist preview, using the active layout and actual saved rate
// families. Check the return code before offering Apply. No firmware CLI runs.
// The host must reject embedded NULs in file bytes before converting to a C string.
// Supply a report buffer for preview. 65537 bytes suffice for a full report.
// Reduced reports flag omitted skips. An import with too many accepted commands
// to show is rejected. bf_last_error() also explains a too-small caller buffer.
BF_API int bf_preview(const char *text, char *report, uint32_t capacity);
// Apply only supported CLI settings from a local copy. Hardware commands, out of
// range values, and unsupported settings are skipped and reported. The caller
// owns the report buffer. For a short override, NULL and 0 omit the report.
BF_API int bf_apply(const char *text, char *report, uint32_t capacity);
// Port 0 closes. Nonzero opens only on 127.0.0.1 while disarmed. Keep calling
// bf_step() with a stationary disarmed state for MSP to run. No default listener.
BF_API int bf_configurator(int port);
BF_API int bf_port(void); // 0 when closed

#ifdef __cplusplus
}
#endif
