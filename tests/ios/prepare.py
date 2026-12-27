"""Stage a disposable static bridge from the pinned desktop sources. No fetch."""
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
fw = here.parents[1] / "firmware"
out = Path(sys.argv[1]).resolve()
if here.parents[1] in (out, *out.parents):
    raise SystemExit("Use a new directory outside the repository")
out.mkdir(parents=True, exist_ok=False)


def cut(source, start, stop):
    if source.count(start) != 1:
        raise ValueError(start)
    a = source.index(start)
    return source[a:source.index(stop, a + len(start))]


def write(name, content):
    (out / name).write_bytes(content.encode())


# The shared ABI header already selects static linkage on Apple.
write("bf_flight.h", (fw / "bf_flight.h").read_text(encoding="utf8"))
write("VirtualTune.hpp", (here / "VirtualTune.hpp").read_text(encoding="utf8"))
write("bf_access.c", (fw / "bf_access.c").read_text(encoding="utf8"))
write("replay.c", (here / "replay.c").read_text().replace("../../firmware/", ""))
s = (fw / "bf_flight.cpp").read_text(encoding="utf8")
bridge = r'''
#include "bf_flight.h"
#include "VirtualTune.hpp"
#include "core/bf_bridge.h"
#include "config/bf_config.h"
#include "sim/bf.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <string>
#include <vector>
''' + cut(s, 'extern "C" {', '#if defined(KILN_EXPERIMENTAL_STATIC_CLEANUP)') + r'''
namespace {
namespace hw = SimITL::BF;
using Bytes = std::vector<uint8_t>;
struct Controller {
    SimITL::SimState sim{};
    Bytes image;
    std::string error, reason;
    bool pending = false, active = false, used = false;
    static constexpr int listener = 0;
};
Controller &controller() { static Controller c; return c; }
int flush() { controller().pending = false; return BF_OK; }
''' + cut(s, "int fail(", "void reportTo(") + cut(s, "bool runCli(", "fs::path layoutPath") + r'''
bool switchLayout(bool hd, bool) {
    Bytes positions(sim_layout_size(), 0);
    constexpr bool found = false;
''' + cut(s, "    sim_put_layout(positions.data());", "void stopListener()") + r'''
}
''' + cut(s, 'extern "C" bool __wrap_loadEEPROMFromFile()', 'const char *bf_arm_reason()').replace('__wrap_', '') + r'''
int bf_open(const char *profile, int hd) try {
    auto &c = controller();
    if (c.used || !profile || std::strcmp(profile, ":demo:") || hd) return BF_INVALID;
    c.used = true;
    const bool fresh = true;
    c.image.assign(sim_eeprom_size(), 0);
''' + cut(cut(s, "int bf_open(", "void bf_close()"), "    bfb_ws_set_enabled(0);", "    if (!c.renderer)") + r'''
    c.active = true;
    return BF_OK;
} catch (...) { return BF_IO; }
void bf_close() {
    if (controller().active) sim_disarm();
    controller().active = false;
}
int bf_port() { return 0; }
''' + cut(s, "int bf_reset()", "int bf_osd(").replace("c.demo || c.listener", "c.listener") + r"""
// This process has only a virtual, memory-backed controller. Apply a fixed
// set of numeric controls while disarmed and roll back on a rejected value.
int northbank::apply_memory(const northbank::Tune &t) {
    auto &c=controller();
    if(!c.active || bfb_is_armed() || c.listener || !northbank::valid(t)) return BF_BUSY;
    const auto prior=c.image;
    if(runCli(northbank::commands(t)+"save noreboot") && bf_reset()==BF_OK) {
        bf_settings read{};
        sim_read_settings(&read);
        if(northbank::values(read)==t)return BF_OK;
    }
    c.image=prior;
    c.pending=false;
    bf_reset();
    return BF_REJECTED;
}
"""
for token in ("__wrap_", "fs::", "DWORD", "GetCurrentThreadId", "renderer", "windows.h"):
    if token in bridge:
        raise ValueError(token)
write("apple_bridge.cpp", bridge)
cm = (fw / "BfTargets.cmake").read_text(encoding="utf8")
write("patches.cmake", cut(cm, "  function(sim_replace_source", "  # libfpv's optional"))
print("Staged bridge and firmware patches", out)
