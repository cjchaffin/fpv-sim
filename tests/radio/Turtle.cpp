#include "radio/Input.hpp"

#include <cassert>
#include <iostream>

using namespace fpv::radio;

int main() {
    Profile p;
    Raw r;
    p.key = r.key = "synthetic";
    for (int i = 0; i < 4; ++i) p.channels[i] = {i, 0, 1, -1};
    p.arm = {ArmBinding::Button, 0, 0, 1};
    r.online = true;
    r.mask = 255;
    r.buttonCount = maxButtons;
    r.axes[0] = -1;
    r.axes[5] = 1;
    r.timestamp = 1;
    Session rx;
    Sticks s;
    auto send = [&]() { r.timestamp += .02; return rx.feed(r); };

    assert(!rx.markTurtleLow() && !rx.bindTurtle() && !rx.clearTurtle());
    const auto v1 = p.encode();
    assert(send() && rx.load(v1) && rx.read(s) && !s.turtleBound && s.turtleSafe);
    p.mode = {ArmBinding::Axis, 4, -1, 1};
    const auto v2 = p.encode();
    assert(rx.load(v2) && rx.save() == v2 && !rx.turtleBound());
    assert(rx.markTurtleLow() && !rx.bindTurtle() && !rx.turtlePending());
    assert(rx.markTurtleLow() && rx.markModeLow() && !rx.turtlePending());
    assert(rx.markTurtleLow() && !rx.modePending());
    r.timestamp += .3;
    assert(send() && !rx.bindTurtle() && !rx.turtlePending());
    assert(rx.markTurtleLow());
    r.buttons[0] = true;
    assert(send() && !rx.bindTurtle() && !rx.markTurtleLow());
    r.buttons[0] = false;
    r.axes[0] = 0;
    assert(send() && !rx.markTurtleLow());
    r.axes[0] = -1;
    assert(send() && rx.markTurtleLow());
    r.axes[4] = 1;
    assert(send() && !rx.bindTurtle() && rx.save() == v2);
    r.axes[5] = -1;
    assert(send() && !rx.bindTurtle() && rx.turtlePending());
    r.axes[4] = 0;
    assert(send() && rx.bindTurtle() && !rx.turtlePending());
    assert(rx.turtleBound() && rx.turtleMapping() == "V-");
    assert(rx.read(s) && s.turtleBound && s.turtleOn && !s.turtleSafe && !s.armOn);
    const auto v3 = rx.save();
    assert(v3.find("FPVR3 ") == 0 && rx.load(v3) && rx.save() == v3);
    assert(!rx.load(v3 + " ") && rx.save() == v3);
    Profile saved;
    assert(Profile::decode(v3, saved));
    for (const auto& collision : {p.mode, p.arm, ArmBinding{ArmBinding::Axis, 2, -1, 1}}) {
        Profile bad = saved;
        bad.turtle = collision;
        assert(!bad.valid() && bad.encode().empty());
    }

    assert(rx.markArmOff());
    r.axes[5] = 0;
    assert(send() && rx.read(s) && s.turtleBound && !s.turtleSafe && !s.turtleOn);
    assert(!rx.bindArm() && rx.save() == v3);
    assert(rx.markModeLow());
    r.axes[5] = 1;
    assert(send() && !rx.bindMode() && rx.save() == v3);
    assert(rx.read(s) && s.turtleSafe && !s.turtleOn);
    assert(rx.markTurtleLow());
    r.mask &= ~(1u << 5);
    assert(send() && !rx.read(s) && !s.turtleOn && !rx.turtlePending() && rx.save() == v3);
    r.mask = 255;
    assert(send() && rx.load(v3) && rx.clearTurtle() && rx.save() == v2);
    assert(rx.load(v1) && rx.markTurtleLow());
    rx.cancelTurtle();
    assert(!rx.turtlePending() && !rx.bindTurtle());
    r.buttons[maxButtons - 1] = true;
    assert(send() && rx.markTurtleLow());
    r.buttons[maxButtons - 1] = false;
    assert(send() && rx.bindTurtle() && rx.turtleMapping() == "B128-");
    const auto button = rx.save();
    assert(rx.load(button) && rx.read(s) && s.turtleOn && !rx.modeBound());
    assert(!rx.feed({}) && !rx.read(s) && !s.turtleOn && rx.save() == button);
    --r.buttonCount;
    assert(send() && !rx.read(s) && !rx.load(button));
    ++r.buttonCount;
    assert(send() && rx.load(button) && rx.clearTurtle() && rx.save() == v1);
    std::cout << "USB Turtle synthetic binding, persistence and loss checks passed\n";
}
