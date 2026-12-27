// Test adapter for the eight-symbol, memory-only Gate B bridge. Link only
// into a disposable probe with one :demo: session per process. Never link
// alongside a full firmware implementation or the production game.
#if !defined(BF_STATIC) || !defined(KILN_FLIGHT_ONLY)
#error Build this probe with BF_STATIC and KILN_FLIGHT_ONLY
#endif
#include "bf_flight.h"

extern "C" {
const char* bf_arm_reason() { return "Arm diagnostics unavailable in this probe."; }
int bf_can_reload() { return 0; }
// ControllerSession calls the bridge's bf_close first. That disarms the
// demo. Process exit reclaims static state. No reload or persistent profile.
int bf_shutdown() { return bf_port()==0 ? BF_OK : BF_BUSY; }
int bf_step_mode(const bf_input*,bf_output*,int) { return BF_REJECTED; }
int bf_osd(bf_canvas*) { return BF_REJECTED; }
int bf_render(uint8_t*,int,int,int) { return BF_REJECTED; }
int bf_get_settings(bf_settings*) { return BF_REJECTED; }
int bf_preview(const char*,char*,uint32_t) { return BF_REJECTED; }
int bf_apply(const char*,char*,uint32_t) { return BF_REJECTED; }
int bf_configurator(int) { return BF_REJECTED; }
}
