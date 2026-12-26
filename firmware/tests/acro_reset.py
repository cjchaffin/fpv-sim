"""Win64 Acro reset regression on the memory-only stock virtual controller."""

import argparse
import ctypes as ct
import hashlib
from pathlib import Path

from verify import Controller, Input, Output


# 2,500 complete bf_output records from the 0.8 stock controller on first boot.
COLD = '3869fac90007d5dee9b38e81cf5cdf15a34fdf0848385a5e0acd732c1cba3825'


def probe(fc):
    fc.ok(fc.d.bf_reset())
    fc.i.rpy[:] = fc.i.gyro[:] = (0, 0, 0)
    trace = []
    for t in range(2500):
        fc.i.arm = t >= 300
        fc.i.throttle = .30 if t >= 400 else 0
        if t >= 500:
            # Independent synthetic gyro ramps exercise different motor rounding
            # boundaries with identical inputs regardless of earlier outputs.
            k = t - 500
            fc.i.throttle = .30 + (k // 43 % 50) * .001
            fc.i.gyro[:] = ((k % 201 - 100) * .3, (k % 151 - 75) * .3, (k % 101 - 50) * .3)
        fc.step(1)
        assert not fc.o.clients and not fc.o.failsafe and (fc.o.mode & 3) == 0
        if t >= 400:
            assert fc.o.armed
        trace.append(bytes(fc.o))
    assert fc.d.bf_port() == 0
    return trace


def check(fc):
    cold = probe(fc)
    assert hashlib.sha256(b''.join(cold)).hexdigest() == COLD, 'stock cold trace changed'
    # Interrupt powered Acro under different stick histories and RX phases.
    cases = [
        ((0, 0, -.75), 200),
        ((-.112, -.152, -.75), 201),
        ((1, 1, 1), 202),
        ((-.6, .5, .7), 203),
    ]
    for sticks, duration in cases:
        fc.i.rpy[:] = sticks
        fc.i.throttle = .341
        fc.i.gyro[:] = (0, 0, 0)
        fc.step(duration)
        assert fc.o.armed and not fc.o.failsafe and not fc.o.clients
        warm = probe(fc)
        if warm != cold:
            first = {}
            for t, (actual, expected) in enumerate(zip(warm, cold), 1):
                for name, kind in Output._fields_:
                    start = getattr(Output, name).offset
                    end = start + ct.sizeof(kind)
                    if actual[start:end] != expected[start:end]:
                        first.setdefault(name, t)
            raise AssertionError(f'After {sticks} for {duration} ms, first differing ticks {first}')
    print(f'PASS stock Acro, {len(cases)} armed resets, {len(cold)} exact ticks per probe')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dll', type=Path, required=True)
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run without optimization to enable assertions')
    if not args.dll.is_absolute() or str(args.dll).startswith('\\\\') or not args.dll.is_file():
        parser.error('Use a trusted absolute path to a local virtual controller DLL')
    assert (ct.sizeof(Input), ct.sizeof(Output)) == (120, 68)
    fc = Controller(args.dll, ':demo:')
    fc.ok(fc.d.bf_open(b':demo:', 1))
    try:
        assert fc.d.bf_port() == 0
        check(fc)
    finally:
        fc.d.bf_close()


if __name__ == '__main__':
    main()
