"""Replay identical virtual flights after resetting in and out of assisted modes."""
import argparse
import hashlib
import math
import os
from pathlib import Path
from random import Random
import uuid

from modes import ACRO, ANGLE, HORIZON, check_warm_trace, snapshots, tick
from verify import Controller, Input, Output


def replay(fc, cold=None):
    fc.ok(fc.d.bf_reset())
    trace = []
    # Keep the stand level. Leave both sticks off centre while cycling modes.
    # These are 1 ms controller steps, with fresh RX packets at 250 Hz.
    for ms in range(1, 1401):
        fc.i.arm = int(ms >= 305)
        fc.i.throttle = .42 if ms >= 495 else 0
        fc.i.rpy[:] = (.08, -.04, .10) if ms >= 495 else (0, 0, 0)
        mode = ACRO if ms < 547 else ANGLE if ms < 933 else HORIZON
        observed = tick(fc, mode)
        if ms in (546, 932, 1400):
            assert observed == mode and fc.o.armed and all(fc.o.motors)
        trace.append(bytes(fc.o))
        if cold is not None:
            expected = Output.from_buffer_copy(cold[ms - 1])
            assert bytes(fc.o.motors) == bytes(expected.motors), (
                ms, 'ms', tuple(fc.o.motors), tuple(expected.motors))
    if cold is not None:
        check_warm_trace(trace, cold)
    return trace


def mixed_flight(fc, seed, duration, final=None):
    """Synthetic sensor and receiver inputs, independent of motor outputs."""
    rng = Random(seed)
    change = 355 + rng.randint(1, 35)
    switch = 400 + rng.randint(0, 64)
    mode = ACRO
    trace = []
    fc.i = Input()
    fc.i.attitude[3] = 1
    fc.i.accel[1] = 9.80665
    fc.i.volts = fc.i.open_volts = 25.2
    fc.i.cells = 6
    fc.ok(fc.d.bf_reset())
    for ms in range(1, duration + 1):
        fc.i.arm = int(ms >= 213)
        if ms == change:
            fc.i.rpy[:] = tuple(rng.uniform(-.32, .32) for _ in range(3))
            fc.i.throttle = rng.uniform(.32, .67)
            change += rng.randint(8, 148)
        if ms == switch:
            mode = (mode + rng.choice((1, 2))) % 3
            switch += rng.randint(5, 125)
        if final is not None and ms > duration - 30:
            mode = final
        if ms >= 412:
            # A small prescribed bank and pitch, angular rates in deg/s.
            u = ms - 412
            p, r = .02 * math.sin(u * .012), .03 * math.sin(u * .009)
            fc.i.attitude[:] = (math.sin(p) * math.cos(r), -math.sin(p) * math.sin(r),
                                math.cos(p) * math.sin(r), math.cos(p) * math.cos(r))
            fc.i.gyro[:] = (-31 * math.cos(u * .009), -27.5 * math.cos(u * .012),
                            11 * math.sin(ms * .014))
            fc.i.rpm[:] = tuple(13800 + 1450 * math.sin(ms * .05 + k) for k in range(4))
        observed = tick(fc, mode)
        if ms >= 420:
            assert fc.o.armed and not fc.o.blocked
        trace.append(bytes(fc.o))
    if final is not None:
        assert observed == final
    return trace


def stress(fc, seed):
    # Run in a new process per seed so the first trace starts with a fresh DLL.
    cold = mixed_flight(fc, seed, 2305)
    print('First flight SHA256', hashlib.sha256(b''.join(cold)).hexdigest())
    failures = []
    for run in range(13):
        if run:
            j = run - 1
            mixed_flight(fc, seed * 100 + j, 1300 + j % 4, j % 3)
        trace = mixed_flight(fc, seed, 2305)
        try:
            check_warm_trace(trace, cold)
        except AssertionError:
            changed = [ms for ms, (a, b) in enumerate(zip(trace, cold), 1)
                       if bytes(Output.from_buffer_copy(a).motors) != bytes(Output.from_buffer_copy(b).motors)]
            failures.append((run + 1, len(changed), changed[:3]))
    print(f'Seed {seed}, {len(failures)} of 13 retries differed')
    if failures:
        raise AssertionError(('retry, differing motor frames, first ms', failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dll', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--stress', type=int, metavar='SEED', help='Run the extended scheduler diagnostic instead')
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('Run without optimization to enable assertions')
    work = args.work.resolve(strict=True)
    if not args.work.is_absolute() or 'work' not in work.parts or str(work).startswith('\\\\'):
        parser.error('Use an absolute local work directory')
    if not args.dll.is_absolute() or not args.dll.is_file():
        parser.error('Use a trusted absolute DLL path')
    os.chdir(work)
    profile = work / ('level-' + uuid.uuid4().hex[:12])
    profile.mkdir()
    fc = Controller(args.dll, profile)
    before = None
    try:
        fc.ok(fc.d.bf_open(fc.profile, 1))
        assert fc.d.bf_port() == 0
        before = snapshots(profile)
        if args.stress is not None:
            stress(fc, args.stress)
            return
        cold = replay(fc)
        # Interrupt directly at 1400 ms, then vary both mode and packet phase
        # at the end of the preceding flight. No extra resets between runs.
        replay(fc, cold)
        for offset, mode in enumerate((ANGLE, HORIZON, ACRO), start=1):
            assert tick(fc, mode, 32 + offset) == mode and fc.o.armed
            replay(fc, cold)
        fc.i.arm = 0
        assert tick(fc, None, 80) == ACRO and not fc.o.armed
        replay(fc, cold)
        assert fc.d.bf_port() == 0
    finally:
        fc.d.bf_close()
        if before is not None:
            assert snapshots(profile) == before
    print('Five assisted retries, 7,000 exact motor frames and unchanged virtual profile')


if __name__ == '__main__':
    main()
