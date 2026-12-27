#pragma once

#include "Input.hpp"

namespace fpv::radio {

// One receiver per pilot, owned and polled on one thread. The source owns the
// device list and returns complete Raw samples. A null poll signals device loss.
// Hosts reset their Interlock on loss and on any change of device or profile.
template<class Source>
class Receiver : public Session {
public:
    Receiver() = default;
    Receiver(const Receiver&) = delete;
    Receiver& operator=(const Receiver&) = delete;

    int selected() const noexcept { return selected_; }
    int count() const noexcept { return source_.count(); }

    bool refresh() { return refresh(window_); }
    bool refresh(void* window) {
        source_.close();
        selected_ = -1;
        feed({});
        window_ = window;
        source_.scan(window);
        if (!count()) return reject(Source::unavailable);
        for (int i = 0; i < count(); ++i)
            if (source_.sample(i).key == preferred_) return select(i);
        return select(0);  // Preview only. Profiles still require an exact device match.
    }
    bool cycle(int delta = 1) {
        cancelCenterCheck();
        if (!count()) return reject("Connect a USB joystick and rescan.");
        const int from = selected_ >= 0 ? selected_ : (delta > 0 ? -1 : 0);
        return select((from + (delta % count()) + count()) % count());
    }
    bool poll() {
        if (selected_ < 0 || selected_ >= count()) return false;
        const Raw* sample = source_.poll(selected_);
        if (sample) return feed(*sample);
        // Require explicit reselection after loss. Never substitute another device.
        source_.releaseActive();
        selected_ = -1;
        return feed({});
    }
    bool load(std::string_view line) {
        cancelCenterCheck();
        Profile p;
        if (!Profile::decode(line, p)) return reject("Invalid radio profile. Calibrate the radio.");
        for (int i = 0; i < count(); ++i) {
            if (!p.matches(source_.sample(i))) continue;
            if (i == selected_ ? !poll() : !select(i)) return false;
            return Session::load(line);
        }
        return reject("Saved radio unavailable. Reconnect and rescan.");
    }

private:
    bool select(int i) {
        if (i < 0 || i >= count()) return false;
        source_.releaseActive();
        feed({});
        selected_ = i;
        preferred_ = source_.sample(i).key;
        if (const char* error = source_.activate(i)) {
            selected_ = -1;
            return reject(error);
        }
        return poll();
    }

    Source source_;
    std::string preferred_;
    void* window_ = nullptr;
    int selected_ = -1;
};

}  // namespace fpv::radio
