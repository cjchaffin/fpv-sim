// Loaded only by the throwaway integration-test build, inside fpv::radio.
// These adapters replace OS enumeration, state reads and the sample clock.
namespace fixtures {

struct Joystick {
    int online = 1;
    float axes[6]{};
    unsigned buttons = 0;
    int remaining = -1;
};
inline Joystick devices[2];

inline bool isWindow(HWND) { return false; }
inline unsigned num() { return 2; }

inline void update(int slot, const std::string& packet) {
    if (slot < 0 || slot > 1) return;
    auto& d = devices[slot];
    std::istringstream in(packet);
    in >> d.online;
    for (float& axis : d.axes) in >> axis;
    in >> d.buttons;
    // Optional successful poll count. Use this to lose a receiver between
    // validation and sampling without racing a second thread.
    if (!(in >> d.remaining)) d.remaining = -1;
}

inline MMRESULT caps(UINT_PTR slot, JOYCAPSW* c, UINT size) {
    if (slot > 1 || !devices[slot].online || size != sizeof(*c)) return JOYERR_UNPLUGGED;
    *c = {};
    c->wMid = 48;
    c->wPid = static_cast<WORD>(880 + slot);
    c->wNumAxes = 6;
    c->wNumButtons = 8;
    c->wXmax = c->wYmax = c->wZmax = c->wRmax = c->wUmax = c->wVmax = 2000;
    c->wCaps = JOYCAPS_HASZ | JOYCAPS_HASR | JOYCAPS_HASU | JOYCAPS_HASV;
    return JOYERR_NOERROR;
}

inline MMRESULT pos(UINT slot, JOYINFOEX* s) {
    if (slot > 1 || !devices[slot].online) return JOYERR_UNPLUGGED;
    auto& d = devices[slot];
    if (d.remaining == 0) {
        d.online = 0;
        return JOYERR_UNPLUGGED;
    }
    if (d.remaining > 0) --d.remaining;
    auto axis = [&](int i) { return static_cast<DWORD>(std::round(1000 + 1000 * d.axes[i])); };
    s->dwXpos = axis(0);
    s->dwYpos = axis(1);
    s->dwZpos = axis(2);
    s->dwRpos = axis(3);
    s->dwUpos = axis(4);
    s->dwVpos = axis(5);
    s->dwButtons = d.buttons;
    return JOYERR_NOERROR;
}

inline double tick() {
    static double now = 20.0;
    return now += .01;
}
} // namespace fixtures
