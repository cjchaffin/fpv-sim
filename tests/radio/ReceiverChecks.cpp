// C++17, standard library only. No engine, platform adapter or device access.
#ifdef NDEBUG
#undef NDEBUG
#endif
#include "radio/Receiver.hpp"
#include <cassert>
#include <iostream>

using namespace fpv::radio;

namespace {
struct SyntheticInput {
    static constexpr const char* unavailable = "No fixtures";
    static inline std::array<Raw, 2> devices;
    static inline int active = -1;
    int count() const noexcept { return 2; }
    void scan(void*) {}
    void close() noexcept { releaseActive(); }
    void releaseActive() noexcept { active = -1; }
    const char* activate(int i) {
        active = i;
        return nullptr;
    }
    const Raw& sample(int i) const noexcept { return devices[i]; }
    const Raw* poll(int i) {
        assert(active == i);
        auto& frame = devices[i];
        frame.timestamp += .05;
        return frame.online ? &frame : nullptr;
    }
};
}  // namespace

int main() {
    auto& devices = SyntheticInput::devices;
    auto& pilot = devices[1];
    pilot.online = true;
    pilot.key = "pilot";
    pilot.mask = 15;
    pilot.buttonCount = 1;
    pilot.axes[0] = -1;
    pilot.timestamp = 1;
    devices[0] = pilot;
    devices[0].key = "other";

    Profile profile;
    profile.key = pilot.key;
    for (int i = 0; i < 4; ++i) profile.channels[i] = {i, 0, 1, -1};
    profile.arm = {ArmBinding::Button, 0, 0, 1};
    Receiver<SyntheticInput> rx;
    Interlock gate;
    Sticks sticks;
    assert(rx.refresh() && rx.selected() == 0 && !rx.calibrated());
    assert(rx.load(profile.encode()) && rx.selected() == 1);
    auto tick = [&] {
        assert(rx.poll() && rx.read(sticks));
        return gate.update(sticks, .05, false);
    };
    for (int i = 0; i < 5; ++i) assert(!tick());
    assert(gate.ready());
    pilot.buttons.set(0);
    assert(tick());

    pilot.online = false;
    assert(!rx.poll() && rx.selected() == -1 && SyntheticInput::active == -1);
    assert(!rx.connected() && !rx.read(sticks) && !sticks.armOn && sticks.timestamp == 0);
    gate.reset();  // The host observes the failed poll before resuming.
    pilot.online = true;
    assert(!rx.poll());
    std::swap(devices[0], devices[1]);
    assert(rx.refresh() && rx.selected() == 0 && rx.calibrated());
    for (int i = 0; i < 6; ++i) assert(!tick());
    assert(!gate.ready());
    devices[0].buttons.reset();
    for (int i = 0; i < 5; ++i) assert(!tick());
    assert(gate.ready());
    devices[0].buttons.set(0);
    assert(tick());
    std::cout << "Portable receiver passed profile selection, loss, reordered rescan and held-arm recovery\n";
}
