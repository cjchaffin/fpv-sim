#pragma once

// One host owns a virtual controller on the simulation thread. The loader
// supplies a complete, approved function table and owns platform resources.
#include <thread>
#include "bf_flight.h"

#define KILN_BF_NAMES(X) \
    X(bf_abi) X(bf_apply) X(bf_arm_reason) X(bf_can_reload) X(bf_close) X(bf_configurator) \
    X(bf_get_settings) X(bf_last_error) X(bf_open) X(bf_osd) X(bf_port) X(bf_preview) \
    X(bf_render) X(bf_reset) X(bf_shutdown) X(bf_step) X(bf_step_mode) X(bf_version)

namespace kiln {
struct ControllerApi {
#define KILN_BF_FIELD(name) decltype(&::name) name{};
        KILN_BF_NAMES(KILN_BF_FIELD)
#undef KILN_BF_FIELD

    bool compatible() const noexcept {
#define KILN_BF_REQUIRED(symbol) if (!symbol) return false;
        KILN_BF_NAMES(KILN_BF_REQUIRED)
#undef KILN_BF_REQUIRED
        return bf_abi()==BF_ABI;
    }
};

template<class Loader>
class ControllerSession final {
    static_assert(BF_ABI==1 && sizeof(bf_input)==120 && sizeof(bf_output)==68 &&
                  sizeof(bf_settings)==132 && sizeof(bf_canvas)==1328, "Review controller ABI");

    const std::thread::id thread_ = std::this_thread::get_id();
    Loader loader_;
    ControllerApi api_{};
    enum class State { idle, busy, ready, failed };
    State state_ = State::idle;
    int failure_ = BF_OK;
    const char* message_ = "Virtual controller not loaded.";

    bool owner() const noexcept { return thread_==std::this_thread::get_id(); }
    int unavailable() const noexcept { return owner()? BF_OFFLINE : BF_BUSY; }
    int quarantine(int code) noexcept {
        // Leave the platform claim in place. Never call through stale
        // pointers, even if another owner releases its last reference.
        api_ = {};
        state_ = State::failed;
        failure_ = code;
        return code;
    }

public:
    ControllerSession() = default;
    ControllerSession(const ControllerSession&) = delete;
    ControllerSession& operator=(const ControllerSession&) = delete;
    // Never run firmware or platform cleanup under loader lock.
    ~ControllerSession() = default;

    bool ready() const noexcept { return owner() && state_==State::ready; }
    const char* reason() const noexcept { return owner()? message_ : "Wrong virtual controller thread."; }

    [[nodiscard]] int acquire() noexcept {
        if (!owner()) return BF_BUSY;
        if (state_==State::failed) return failure_;
        if (state_!=State::idle) return BF_BUSY;
        state_ = State::busy;
        ControllerApi candidate{};
        const int result = loader_.load(candidate,message_);
        if (result!=BF_OK) {
            if (loader_.resident()) return quarantine(result);
            state_ = State::idle;
            return result;
        }
        if (!candidate.compatible() || !loader_.accepts(candidate)) {
            message_ = "Unsupported virtual controller. Restart required.";
            return quarantine(BF_REJECTED);
        }
        api_ = candidate;
        message_ = "";
        state_ = State::ready;
        return BF_OK;
    }

    [[nodiscard]] int release() noexcept {
        if (!owner()) return BF_BUSY;
        if (state_==State::failed) return failure_;
        if (state_==State::idle) return BF_OK;
        if (state_!=State::ready) return BF_BUSY;
        state_ = State::busy;
        api_.bf_close();
        const int result = api_.bf_shutdown();
        api_ = {};
        if (result!=BF_OK) {
            message_ = "Controller shutdown failed. Restart required.";
            return quarantine(result);
        }
        const int unloaded = loader_.unload(message_);
        if (unloaded!=BF_OK) return quarantine(unloaded);
        message_ = "Virtual controller not loaded.";
        state_ = State::idle;
        return BF_OK;
    }

    uint32_t bf_abi() const { return ready()? api_.bf_abi() : 0; }
    const char* bf_version() const { return ready()? api_.bf_version() : "Unavailable"; }
    const char* bf_last_error() const { return ready()? api_.bf_last_error() : reason(); }
    const char* bf_arm_reason() const { return ready()? api_.bf_arm_reason() : reason(); }
    void bf_close() const { if (ready()) api_.bf_close(); }
    int bf_open(const char* path,int hd) const { return ready()? api_.bf_open(path,hd) : unavailable(); }
    int bf_reset() const { return ready()? api_.bf_reset() : unavailable(); }
    int bf_step(const bf_input* in,bf_output* out) const {
        return ready()? api_.bf_step(in,out) : unavailable();
    }
    int bf_step_mode(const bf_input* in,bf_output* out,int mode) const {
        return ready()? api_.bf_step_mode(in,out,mode) : unavailable();
    }
    int bf_osd(bf_canvas* out) const { return ready()? api_.bf_osd(out) : unavailable(); }
    int bf_render(uint8_t* data,int w,int h,int stride) const {
        return ready()? api_.bf_render(data,w,h,stride) : unavailable();
    }
    int bf_get_settings(bf_settings* out) const { return ready()? api_.bf_get_settings(out) : unavailable(); }
    int bf_preview(const char* text,char* report,uint32_t n) const {
        return ready()? api_.bf_preview(text,report,n) : unavailable();
    }
    int bf_apply(const char* text,char* report,uint32_t n) const {
        return ready()? api_.bf_apply(text,report,n) : unavailable();
    }
    int bf_configurator(int port) const { return ready()? api_.bf_configurator(port) : unavailable(); }
    int bf_port() const { return ready()? api_.bf_port() : 0; }
};
} // namespace kiln
