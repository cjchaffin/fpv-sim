#pragma once

#include "Receiver.hpp"
#if defined(_WIN32)
#include "WindowsInput.hpp"
#endif

namespace fpv::radio {

#if defined(_WIN32)
class Radio final : public Receiver<detail::WindowsInput> {};
#else
namespace detail {
struct UnavailableInput {
    static constexpr const char* unavailable = "Windows USB input unavailable.";
    int count() const noexcept { return 0; }
    void scan(void*) {}
    void close() noexcept {}
    const Raw& sample(int) const noexcept { return empty; }
    const char* activate(int) const noexcept { return unavailable; }
    const Raw* poll(int) const noexcept { return nullptr; }
    void releaseActive() noexcept {}
    Raw empty;
};
}  // namespace detail
class Radio final : public Receiver<detail::UnavailableInput> {};
#endif

}  // namespace fpv::radio
