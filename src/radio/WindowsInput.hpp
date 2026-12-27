#pragma once

#include "Input.hpp"
#include <chrono>
#include <cwchar>
#include <vector>

#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef DIRECTINPUT_VERSION
#define DIRECTINPUT_VERSION 0x0800
#endif
#include <windows.h>
#include <joystickapi.h>
#include <dinput.h>
#if defined(_MSC_VER)
#pragma comment(lib, "winmm.lib")
#pragma comment(lib, "dinput8.lib")
#pragma comment(lib, "dxguid.lib")
#pragma comment(lib, "user32.lib")
#endif

namespace fpv::radio {

namespace detail {

inline double now() noexcept {
    using namespace std::chrono;
    return duration<double>(steady_clock::now().time_since_epoch()).count();
}

template<std::size_t N>
inline std::string product(const wchar_t (&name)[N]) {
    int len = 0;
    while (len < static_cast<int>(N) && name[len]) ++len;
    char text[4 * N]{};
    int size = WideCharToMultiByte(CP_UTF8, 0, name, len, text, static_cast<int>(sizeof(text)),
                                   nullptr, nullptr);
    if (size <= 0) return "USB joystick";
    for (int i = 0; i < size; ++i)
        if (static_cast<unsigned char>(text[i]) < 32) text[i] = ' ';
    return std::string(text, size);
}

inline std::string guidKey(const GUID& g) {
    std::string s;
    const auto* p = reinterpret_cast<const unsigned char*>(&g);
    for (std::size_t i = 0; i < sizeof(g); ++i) {
        s += "0123456789abcdef"[p[i] >> 4];
        s += "0123456789abcdef"[p[i] & 15];
    }
    return s;
}

struct Device {
    Raw sample;
    int slot = -1;  // negative denotes DirectInput
    JOYCAPSW caps{};
    GUID instance{};
    std::array<double, axisCount> lo{}, hi{};

    bool normalize(int i, double v) noexcept {
        if (!sample.has(i)) return true;
        if (!(hi[i] > lo[i]) || v < lo[i] || v > hi[i]) return false;
        sample.axes[i] = static_cast<float>(2.0 * (v - lo[i]) / (hi[i] - lo[i]) - 1.0);
        return true;
    }

    bool configureMM(int index, const JOYCAPSW& c) {
        if (index < 0 || index >= 16 || c.wNumAxes < 4) return false;
        slot = index;
        caps = c;
        const UINT low[] = {c.wXmin, c.wYmin, c.wZmin, c.wRmin, c.wUmin, c.wVmin};
        const UINT high[] = {c.wXmax, c.wYmax, c.wZmax, c.wRmax, c.wUmax, c.wVmax};
        constexpr UINT bits[] = {0, 0, JOYCAPS_HASZ, JOYCAPS_HASR, JOYCAPS_HASU, JOYCAPS_HASV};
        sample = {};
        sample.online = true;
        sample.buttonCount = static_cast<int>((std::min)(c.wNumButtons, 32u));
        const auto model = product(c.szPname);
        sample.name = model + " / USB " + std::to_string(slot + 1);
        std::string identity = model;
        for (int i = 0; i < 6; ++i) {
            if ((bits[i] && !(c.wCaps & bits[i])) || high[i] <= low[i]) continue;
            sample.mask |= 1u << i;
            lo[i] = low[i];
            hi[i] = high[i];
            identity += "." + std::to_string(low[i]) + "." + std::to_string(high[i]);
        }
        // Legacy slots cannot disambiguate identical products occupying the same slot.
        sample.key = "mm." + std::to_string(index) + "." + std::to_string(c.wMid) + "." +
                     std::to_string(c.wPid) + "." + std::to_string(c.wNumButtons) + "." +
                     std::to_string(sample.mask) + "." + hexWord(checksum(identity));
        return sample.valid();
    }
    bool readMM(const JOYCAPSW& c, const JOYINFOEX& state) noexcept {
        // Compare defined fields rather than ABI padding or unused bytes in string buffers.
        if (caps.wMid != c.wMid || caps.wPid != c.wPid ||
            caps.wNumButtons != c.wNumButtons || caps.wCaps != c.wCaps ||
            caps.wNumAxes != c.wNumAxes ||
            std::wcsncmp(caps.szPname, c.szPname, MAXPNAMELEN) != 0) return false;
        const UINT low[] = {c.wXmin, c.wYmin, c.wZmin, c.wRmin, c.wUmin, c.wVmin};
        const UINT high[] = {c.wXmax, c.wYmax, c.wZmax, c.wRmax, c.wUmax, c.wVmax};
        const DWORD pos[] = {state.dwXpos, state.dwYpos, state.dwZpos,
                             state.dwRpos, state.dwUpos, state.dwVpos};
        for (int i = 0; i < 6; ++i) if (sample.has(i)) {
            if (low[i] != lo[i] || high[i] != hi[i] || !normalize(i, pos[i])) return false;
        }
        sample.buttons = std::bitset<maxButtons>(state.dwButtons);
        sample.timestamp = now();
        return true;
    }
    bool pollMM() noexcept {
        JOYCAPSW c{};
        JOYINFOEX state{};
        state.dwSize = sizeof(state);
        state.dwFlags = JOY_RETURNX | JOY_RETURNY | JOY_RETURNZ | JOY_RETURNR |
                        JOY_RETURNU | JOY_RETURNV | JOY_RETURNBUTTONS;
        return joyGetDevCapsW(slot, &c, sizeof(c)) == JOYERR_NOERROR &&
               joyGetPosEx(slot, &state) == JOYERR_NOERROR && readMM(c, state);
    }
    bool configureDI(const DIDEVICEINSTANCEW& instanceInfo, IDirectInputDevice8W* source) {
        DIDEVCAPS info{};
        info.dwSize = sizeof(info);
        if (FAILED(source->SetDataFormat(&c_dfDIJoystick2)) ||
            FAILED(source->GetCapabilities(&info)) || info.dwAxes < 4) return false;
        slot = -1;
        instance = instanceInfo.guidInstance;
        sample = {};
        sample.online = true;
        sample.name = product(instanceInfo.tszInstanceName) + " / DirectInput";
        sample.buttonCount = static_cast<int>((std::min)(info.dwButtons, DWORD(maxButtons)));
        const DWORD offsets[] = {DIJOFS_X, DIJOFS_Y, DIJOFS_Z, DIJOFS_RZ, DIJOFS_RX, DIJOFS_RY,
                                 DIJOFS_SLIDER(0), DIJOFS_SLIDER(1)};
        for (int i = 0; i < axisCount; ++i) {
            DIPROPRANGE range{};
            range.diph.dwSize = sizeof(range);
            range.diph.dwHeaderSize = sizeof(range.diph);
            range.diph.dwObj = offsets[i];
            range.diph.dwHow = DIPH_BYOFFSET;
            if (FAILED(source->GetProperty(DIPROP_RANGE, &range.diph)) ||
                range.lMin == DIPROPRANGE_NOMIN || range.lMax == DIPROPRANGE_NOMAX ||
                range.lMax <= range.lMin) continue;
            sample.mask |= 1u << i;
            lo[i] = range.lMin;
            hi[i] = range.lMax;
        }
        sample.key = "di." + guidKey(instance) + "." + guidKey(instanceInfo.guidProduct) + "." +
                     std::to_string(sample.mask) + "." + std::to_string(info.dwButtons);
        return sample.valid();
    }
    bool readDI(const DIJOYSTATE2& state) noexcept {
        const LONG pos[] = {state.lX, state.lY, state.lZ, state.lRz, state.lRx, state.lRy,
                            state.rglSlider[0], state.rglSlider[1]};
        for (int i = 0; i < axisCount; ++i) if (!normalize(i, pos[i])) return false;
        for (int i = 0; i < sample.buttonCount; ++i)
            sample.buttons[i] = (state.rgbButtons[i] & 0x80u) != 0;
        sample.timestamp = now();
        return true;
    }
};

// WinMM works without a window. A foreground game HWND also enables DirectInput.
class WindowsInput {
public:
    static constexpr const char* unavailable = "No four-axis joystick. Connect in USB joystick mode and rescan.";
    WindowsInput() = default;
    ~WindowsInput() { close(); }
    WindowsInput(const WindowsInput&) = delete;
    WindowsInput& operator=(const WindowsInput&) = delete;

    int count() const noexcept { return static_cast<int>(devices_.size()); }
    const Raw& sample(int i) const noexcept { return devices_[i].sample; }

    void scan(void* hwnd) {
        window_ = hwnd;
        const int slots = static_cast<int>((std::min)(joyGetNumDevs(), 16u));
        for (int i = 0; i < slots; ++i) {
            JOYCAPSW c{};
            Device d;
            if (joyGetDevCapsW(i, &c, sizeof(c)) == JOYERR_NOERROR && d.configureMM(i, c) &&
                d.pollMM()) devices_.push_back(std::move(d));
        }
        if (hwnd && IsWindow(static_cast<HWND>(hwnd)) &&
            SUCCEEDED(DirectInput8Create(GetModuleHandleW(nullptr), 0x0800, IID_IDirectInput8W,
                                         reinterpret_cast<void**>(&di_), nullptr))) {
            di_->EnumDevices(DI8DEVCLASS_GAMECTRL, &WindowsInput::enumerate, this, DIEDFL_ATTACHEDONLY);
        }
    }

    const char* activate(int i) {
        auto& d = devices_[i];
        if (d.slot < 0) {
            if (!di_ || FAILED(di_->CreateDevice(d.instance, &active_, nullptr)) ||
                FAILED(active_->SetCooperativeLevel(static_cast<HWND>(window_),
                                                    DISCL_FOREGROUND | DISCL_NONEXCLUSIVE)) ||
                FAILED(active_->SetDataFormat(&c_dfDIJoystick2)) || FAILED(active_->Acquire())) {
                releaseActive();
                return "DirectInput unavailable. Focus the game and rescan.";
            }
        }
        return nullptr;
    }

    const Raw* poll(int i) noexcept {
        auto& d = devices_[i];
        if (d.slot >= 0) {
            if (d.pollMM()) return &d.sample;
        } else if (active_) {
            DIJOYSTATE2 state{};
            if (SUCCEEDED(active_->Poll()) &&
                SUCCEEDED(active_->GetDeviceState(sizeof(state), &state)) && d.readDI(state))
                return &d.sample;
        }
        return nullptr;
    }

    void close() noexcept {
        releaseActive();
        if (di_) { di_->Release(); di_ = nullptr; }
        devices_.clear();
    }

    void releaseActive() noexcept {
        if (active_) {
            active_->Unacquire();
            active_->Release();
            active_ = nullptr;
        }
    }

private:
    static BOOL CALLBACK enumerate(LPCDIDEVICEINSTANCEW info, LPVOID context) {
        auto& self = *static_cast<WindowsInput*>(context);
        IDirectInputDevice8W* source = nullptr;
        if (SUCCEEDED(self.di_->CreateDevice(info->guidInstance, &source, nullptr))) {
            Device d;
            const bool usable = d.configureDI(*info, source);
            source->Release();
            if (usable) self.devices_.push_back(std::move(d));
        }
        return DIENUM_CONTINUE;
    }
    IDirectInput8W* di_ = nullptr;
    IDirectInputDevice8W* active_ = nullptr;
    std::vector<Device> devices_;
    void* window_ = nullptr;
};
}  // namespace detail
}  // namespace fpv::radio
