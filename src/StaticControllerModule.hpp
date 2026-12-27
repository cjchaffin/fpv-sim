#pragma once

// Statically linked ABI 1 bridge for an isolated process. A shutdown is
// terminal. Static storage cannot be refreshed by unloading a library.
#ifndef BF_STATIC
#error Compile the static controller and its host with BF_STATIC
#endif
#include <atomic>
#include "ControllerSession.hpp"

namespace kiln {
class StaticControllerLoader final {
    friend class ControllerSession<StaticControllerLoader>;
    inline static std::atomic_flag claimed_ = ATOMIC_FLAG_INIT;
    bool owned_ = false;

    int load(ControllerApi& api,const char*& why) noexcept {
        if (claimed_.test_and_set()) {
            why = "Static controller already claimed. Start a fresh process.";
            return BF_BUSY;
        }
        owned_ = true;
#define KILN_BF_LINK(symbol) api.symbol = &::symbol;
        KILN_BF_NAMES(KILN_BF_LINK)
#undef KILN_BF_LINK
        return BF_OK;
    }
    bool resident() const noexcept { return owned_; }
    // The static bridge never relies on DLL reload capability.
    bool accepts(const ControllerApi&) const noexcept { return true; }
    int unload(const char*&) noexcept { return BF_OK; }
};
using StaticControllerModule = ControllerSession<StaticControllerLoader>;
} // namespace kiln
