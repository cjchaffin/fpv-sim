// Compile with BF_STATIC. This is an ABI fixture, with no firmware or devices.
#include "../../src/StaticControllerModule.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace {
int closes, shutdowns, resets, steps;
bool opened, wrong_abi, shutdown_error;
void check(bool ok, const char* name) {
    if (!ok) {
        std::fprintf(stderr,"STATIC_CONTROLLER FAIL %s\n",name);
        std::exit(1);
    }
}
}

extern "C" {
uint32_t bf_abi() { return wrong_abi ? BF_ABI+1u : BF_ABI; }
const char* bf_version() { return "fixture"; }
const char* bf_last_error() { return ""; }
const char* bf_arm_reason() { return ""; }
int bf_can_reload() { return 0; }
int bf_open(const char* path,int) {
    if (std::strcmp(path,":demo:")!=0) return BF_REJECTED;
    opened=true;
    return BF_OK;
}
void bf_close() { opened=false; ++closes; }
int bf_shutdown() {
    check(!opened && closes==1,"close before shutdown");
    ++shutdowns;
    return shutdown_error ? BF_IO : BF_OK;
}
int bf_reset() { ++resets; return opened ? BF_OK : BF_OFFLINE; }
int bf_step(const bf_input* in,bf_output* out) {
    if (!opened) return BF_OFFLINE;
    ++steps;
    out->armed=in->arm;
    return BF_OK;
}
int bf_step_mode(const bf_input* in,bf_output* out,int mode) {
    out->modes=uint32_t(mode);
    return bf_step(in,out);
}
int bf_configurator(int) { return BF_REJECTED; }
int bf_port() { return 0; }
int bf_osd(bf_canvas*) { return BF_OFFLINE; }
int bf_render(uint8_t*,int,int,int) { return BF_OFFLINE; }
int bf_get_settings(bf_settings*) { return BF_OFFLINE; }
int bf_preview(const char*,char*,uint32_t) { return BF_REJECTED; }
int bf_apply(const char*,char*,uint32_t) { return BF_REJECTED; }
}

int main(int argc,char** argv) {
    check(argc==2,"expected run, abi or shutdown");
    wrong_abi=std::strcmp(argv[1],"abi")==0;
    shutdown_error=std::strcmp(argv[1],"shutdown")==0;
    check(wrong_abi || shutdown_error || std::strcmp(argv[1],"run")==0,"argument");
    kiln::StaticControllerModule host,other;
    check(!host.ready() && host.bf_reset()==BF_OFFLINE && !resets,"idle");
    if (wrong_abi) {
        check(host.acquire()==BF_REJECTED && host.acquire()==BF_REJECTED,"incompatible ABI");
        check(host.release()==BF_REJECTED && !shutdowns && !closes,"no calls after rejection");
        check(other.acquire()==BF_BUSY,"quarantined claim");
    } else {
        check(host.acquire()==BF_OK && host.ready(),"acquire");
        check(host.acquire()==BF_BUSY && other.acquire()==BF_BUSY,"sole owner");
        check(host.bf_open(":demo:",1)==BF_OK && host.bf_reset()==BF_OK,"open and reset");
        std::thread foreign([&] {
            check(host.bf_reset()==BF_BUSY && host.release()==BF_BUSY,"wrong thread");
        });
        foreign.join();
        bf_input in{};
        bf_output out{};
        in.arm=1;
        check(host.bf_step(&in,&out)==BF_OK && out.armed,"step");
        check(host.bf_step_mode(&in,&out,BF_MODE_ANGLE)==BF_OK && out.modes==BF_MODE_ANGLE,"mode");
        check(host.bf_port()==0 && host.bf_configurator(1)==BF_REJECTED,"offline");
        const int result=shutdown_error ? BF_IO : BF_OK;
        check(host.release()==result && host.release()==result && !host.ready(),"terminal close");
        check(host.bf_reset()==BF_OFFLINE && host.bf_step(&in,&out)==BF_OFFLINE,"no stale calls");
        check(host.acquire()==(shutdown_error ? BF_IO : BF_BUSY) && other.acquire()==BF_BUSY,"no reload");
        check(steps==2 && resets==1 && closes==1 && shutdowns==1,"call counts");
    }
    std::printf("STATIC_CONTROLLER PASS %s\n",argv[1]);
}
