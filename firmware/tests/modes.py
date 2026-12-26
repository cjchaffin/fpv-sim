"""Virtual switch regression. Use a new synthetic profile under a local work directory."""
import argparse
import ctypes as ct
import os
from pathlib import Path
import socket
import uuid

from verify import Canvas, Controller, Input, Output, local_listeners


ACRO, ANGLE, HORIZON = range(3)
INVALID, OFFLINE, BUSY = -1, -2, -3


def request(fc, mode):
    if mode is None:
        return fc.d.bf_step(ct.byref(fc.i), ct.byref(fc.o))
    return fc.d.bf_step_mode(ct.byref(fc.i), ct.byref(fc.o), mode)


def tick(fc, mode=None, n=1):
    for _ in range(n):
        fc.ok(request(fc, mode))
        assert not fc.o.clients and not fc.o.failsafe
        assert all(0 <= duty <= 1 for duty in fc.o.motors)
        if not fc.i.arm or not fc.o.armed:
            assert not any(fc.o.motors)
        assert fc.o.mode & 3 != 3
    return fc.o.mode & 3


def rejected(fc, mode, code):
    # An invalid request must clear the caller's last throttle and mode bits.
    ct.memset(ct.byref(fc.o), 0x55, ct.sizeof(Output))
    assert request(fc, mode) == code
    assert bytes(fc.o) == bytes(Output())


def snapshots(directory):
    return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in directory.iterdir() if p.is_file()}


def interlocks(fc):
    for mode in (ANGLE, HORIZON, ACRO):
        fc.ok(fc.d.bf_reset())
        fc.i.arm = 0
        fc.i.throttle = 0
        assert tick(fc, mode, 60) == ACRO and not fc.o.armed
        fc.i.arm = 1
        fc.i.throttle = .78
        assert tick(fc, mode, 140) == ACRO and not fc.o.armed
        assert b'THROTTLE' in fc.d.bf_arm_reason()
        fc.i.throttle = 0
        assert tick(fc, mode, 140) == ACRO and not fc.o.armed
        assert b'ARM_SWITCH' in fc.d.bf_arm_reason()
        fc.i.arm = 0
        assert tick(fc, mode, 90) == ACRO and not fc.d.bf_arm_reason()
        fc.i.arm = 1
        assert tick(fc, mode, 80) == mode and fc.o.armed and all(fc.o.motors)
        fc.i.arm = 0
        assert tick(fc, mode, 80) == ACRO and not fc.o.armed


def transitions(fc):
    times = []
    for offset in range(4):
        fc.ok(fc.d.bf_reset())
        fc.i.throttle = 0
        fc.i.arm = 0
        tick(fc, None, 80)
        fc.i.arm = 1
        assert tick(fc, None, 80 + offset) == ACRO and fc.o.armed
        fc.i.throttle = .24
        for mode in (ANGLE, HORIZON, ACRO, HORIZON, ANGLE, None):
            start = fc.o.mode & 3
            target = ACRO if mode is None else mode
            assert start != target
            observed = []
            for _ in range(12):
                observed.append(tick(fc, mode))
                assert fc.o.armed and not fc.o.blocked
            elapsed = observed.index(target) + 1
            assert elapsed <= 5, observed
            assert observed == [start] * (elapsed - 1) + [target] * (13 - elapsed)
            times.append(elapsed)
        # A rejected mode must not leave a request on an ordinary step.
        assert tick(fc, ANGLE, 20) == ANGLE
        rejected(fc, 3, INVALID)
        assert tick(fc, None, 12) == ACRO and fc.o.armed
        assert tick(fc, HORIZON, 12) == HORIZON
        fc.ok(fc.d.bf_reset())
        fc.i.arm = 0
        fc.i.throttle = 0
        assert tick(fc, None, 20) == ACRO and not fc.o.armed
    print(f'{len(times)} armed transitions across four RX phases, {min(times)} to {max(times)} ms')


def link(fc):
    with socket.socket() as reserved:
        reserved.bind(('127.0.0.1', 0))
        port = reserved.getsockname()[1]
    fc.ok(fc.d.bf_configurator(port))
    try:
        assert local_listeners() == [('127.0.0.1', port)]
        fc.i.arm = 1
        fc.i.throttle = .79
        for mode in (ACRO, ANGLE, HORIZON):
            rejected(fc, mode, BUSY)
            assert tick(fc, None, 40) == ACRO and not fc.o.armed
            assert fc.d.bf_arm_reason() == b'Configurator'
    finally:
        fc.i.arm = 0
        fc.i.throttle = 0
        fc.ok(fc.d.bf_configurator(0))
    assert not local_listeners()


def display(fc, hd):
    fc.open(hd)
    fc.i.arm = 0
    fc.i.throttle = 0
    tick(fc, None, 200)
    fc.i.arm = 1
    tick(fc, ACRO, 120)
    fc.i.throttle = .255
    for mode, label in ((ACRO, b'AIR '), (ANGLE, b'ANGL'), (HORIZON, b'HOR '), (None, b'AIR ')):
        assert tick(fc, mode, 480) == (mode or ACRO) and fc.o.armed
        canvas = Canvas()
        fc.ok(fc.d.bf_osd(ct.byref(canvas)))
        assert (canvas.cols, canvas.rows) == ((53, 20) if hd else (30, 16))
        # Default fly-mode element, second row, six columns from the right.
        start = 60 + canvas.cols - 6
        assert bytes(canvas.glyphs)[start:start + 4] == label
    fc.d.bf_close()


def custom_aircraft(fc, profile):
    # Keep the PAL and HD banks from display(). Change only a synthetic
    # aircraft, then verify its stored response with and without leveling.
    fc.open(1)
    fc.ok(fc.d.bf_apply(b'set roll_srate = 86', None, 0))
    fc.d.bf_close()
    tuned = snapshots(profile)
    assert {'controller.eeprom', 'analog.osd', 'hd.osd'} <= tuned.keys()
    for mode in (ANGLE, HORIZON, None):
        fc.open(1)
        fc.i.arm = 0
        fc.i.throttle = 0
        fc.i.rpy[0] = 1
        assert tick(fc, mode, 200) == ACRO and not fc.o.armed
        assert abs(fc.o.target[0] - 860) < 1
        fc.i.rpy[0] = 0
        tick(fc, mode, 200)
        fc.i.arm = 1
        assert tick(fc, mode, 120) == (mode or ACRO) and fc.o.armed
        fc.d.bf_close()
        assert snapshots(profile) == tuned
    print('Retained 860 deg/s roll tune, both OSD banks and all timestamps')


def tape(fc, mode=None):
    """A deterministic stand input, including the transition back to disarmed."""
    result = []
    fc.i.gyro[:] = (0, 0, 0)
    for t in range(1400):
        fc.i.arm = int(180 <= t < 1320)
        fc.i.throttle = .36 if 300 <= t < 1250 else 0
        fc.i.rpy[0] = .42 if 420 <= t < 520 else 0
        fc.i.rpy[1] = -.37 if 600 <= t < 710 else 0
        fc.i.rpy[2] = .55 if 810 <= t < 1110 else 0
        assert tick(fc, mode) == ACRO
        if 200 <= t < 1320:
            assert fc.o.armed
        result.append(bytes(fc.o))
        for i in range(3):
            fc.i.gyro[i] = fc.o.target[i]
    assert not fc.o.armed
    return result


def check_warm_trace(trace, cold):
    # The pinned firmware's RC filter can retain a binary32 subnormal on
    # a centered axis after warm reset. Report it explicitly. Compare every
    # motor, gyro, flag and nonzero target bit for bit.
    assert len(trace) == len(cold)
    residuals = []
    for actual, expected in zip(trace, cold):
        if actual == expected:
            continue
        a = Output.from_buffer_copy(actual)
        e = Output.from_buffer_copy(expected)
        for i in range(3):
            if a.target[i] != e.target[i]:
                assert e.target[i] == 0 and abs(a.target[i]) < 2 ** -126
                residuals.append(abs(a.target[i]))
                a.target[i] = e.target[i]
        assert bytes(a) == expected
    if residuals:
        print(f'Warm replay, {len(residuals)} subnormal targets, peak {max(residuals):.3g} deg/s')


def demo(fc, test_denial):
    fc.ok(fc.d.bf_open(b':demo:', 1))
    try:
        if test_denial:
            for mode in (ACRO, ANGLE, HORIZON):
                rejected(fc, mode, BUSY)
        return tape(fc)
    finally:
        fc.d.bf_close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dll', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, help='Optional trusted previous DLL for a stock trace')
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('Run without optimization to enable assertions')
    work = args.work.resolve(strict=True)
    if not args.work.is_absolute() or 'work' not in work.parts or str(work).startswith('\\\\'):
        parser.error('Use an absolute local work directory')
    if not args.dll.is_absolute() or not args.dll.is_file():
        parser.error('Use a trusted absolute DLL path')
    if args.baseline and (not args.baseline.is_absolute() or not args.baseline.is_file()):
        parser.error('Use a trusted absolute baseline DLL path')
    assert (ct.sizeof(Input), ct.sizeof(Output)) == (120, 68)
    os.chdir(work)
    profile = work / ('modes-' + uuid.uuid4().hex[:12])
    profile.mkdir()
    fc = Controller(args.dll, profile)
    try:
        rejected(fc, ANGLE, OFFLINE)
        fc.open(1)
        assert fc.d.bf_step_mode(None, ct.byref(fc.o), ANGLE) == INVALID
        assert fc.d.bf_step_mode(ct.byref(fc.i), None, HORIZON) == INVALID
        for value in (-2147483648, -1, 3, 1000, 2147483647):
            rejected(fc, value, INVALID)
        for value in (-1, 2):
            fc.i.arm = value
            rejected(fc, ANGLE, INVALID)
        fc.i.arm = 0
        before = snapshots(profile)
        assert 'controller.eeprom' in before
        stock = tape(fc)
        fc.ok(fc.d.bf_reset())
        warm = tape(fc, ACRO)
        check_warm_trace(warm, stock)
        interlocks(fc)
        transitions(fc)
        assert snapshots(profile) == before
        link(fc)
        assert tick(fc, None, 40) == ACRO and not fc.o.armed
        fc.d.bf_close()
        assert snapshots(profile) == before
        assert demo(fc, True) == warm
        fc.open(1)
        assert tape(fc) == warm
        fc.d.bf_close()
        assert snapshots(profile) == before and not local_listeners()
        if args.baseline:
            other = Controller(args.baseline, profile)
            assert other.d._handle != fc.d._handle
            assert demo(other, False) == stock
            print(f'Prior DLL stock trace matched all {len(stock)} ticks including four motor outputs')
        for hd in (0, 1):
            display(fc, hd)
        print('PAL and HD fly-mode glyphs matched AIR, ANGL, HOR and AIR')
        custom_aircraft(fc, profile)
        print('PASS virtual modes, arm and rearm, reset, closed listener, stock demo, unchanged profile')
    finally:
        fc.d.bf_close()


if __name__ == '__main__':
    main()
