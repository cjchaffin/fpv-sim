"""Win64 isolated replay diagnostic. Never load this into a running simulator."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import ctypes as ct
import gc
from hashlib import sha256
import json
import math
from math import ceil
import os
from pathlib import Path
from random import Random
from statistics import median
import subprocess
import sys
from tempfile import mkdtemp
from time import perf_counter_ns

from modes import ACRO, snapshots, tick
from verify import Canvas, Controller, Input, Output


class ResidentError(RuntimeError):
    """A reference outside the test still owns this controller."""


def kernel(name, result, *arguments):
    fn = getattr(ct.WinDLL('kernel32', use_last_error=True), name)
    fn.restype = result
    fn.argtypes = arguments
    return fn


if os.name != 'nt' or ct.sizeof(ct.c_void_p) != 8:
    raise SystemExit('Requires Win64 Python')

HANDLE = ct.c_void_p
load = kernel('LoadLibraryExW', HANDLE, ct.c_wchar_p, HANDLE, ct.c_uint32)
resident = kernel('GetModuleHandleW', HANDLE, ct.c_wchar_p)
release = kernel('FreeLibrary', ct.c_int, HANDLE)
symbol = kernel('GetProcAddress', HANDLE, HANDLE, ct.c_char_p)
SEARCH_LOCAL = 0x100 | 0x800  # DLL's own directory and System32
EXPORTS = ('abi apply arm_reason can_reload close configurator get_settings last_error open osd '
           'port preview render reset shutdown step step_mode version').split()
SEEDS = (41, 73, 114, 193, 205, 311)


class Counters(ct.Structure):
    # Win32 PROCESS_MEMORY_COUNTERS_EX
    _fields_ = [('size', ct.c_uint32), ('faults', ct.c_uint32),
                ('basic', ct.c_size_t * 8), ('private', ct.c_size_t)]


process = kernel('GetCurrentProcess', HANDLE)()
memory = kernel('K32GetProcessMemoryInfo', ct.c_int, HANDLE, ct.POINTER(Counters), ct.c_uint32)
handles = kernel('GetProcessHandleCount', ct.c_int, HANDLE, ct.POINTER(ct.c_uint32))


def resources():
    gc.collect()
    counters, count = Counters(), ct.c_uint32()
    counters.size = ct.sizeof(counters)
    if not memory(process, ct.byref(counters), counters.size) or not handles(process, ct.byref(count)):
        raise ct.WinError(ct.get_last_error())
    return count.value, counters.private


def loader_only(dll):
    """No profile. Honor checked shutdown even on an otherwise unused image."""
    baseline = resources()
    for i in range(1, 257):
        assert not resident(dll)
        image = load(dll, None, SEARCH_LOCAL)
        if not image:
            raise ct.WinError(ct.get_last_error())
        fc = Image(image)
        fc.bf_close()
        if fc.shutdown():
            raise RuntimeError('Shutdown refused, keeping image mapped')
        vars(fc).clear()
        if not release(image):
            raise ct.WinError(ct.get_last_error())
        assert not resident(dll)
        if i % 64 == 0:
            current = resources()
            print(f'{i} cycles, {current[0] - baseline[0]:+} handles, '
                  f'{(current[1] - baseline[1]) / 1024:+.0f} KiB private')


class Image(Controller):
    """One caller. Resolve each symbol anew. No implicit CDLL ownership."""

    def __init__(self, handle):
        addresses = {name: symbol(handle, ('bf_' + name).encode()) for name in EXPORTS}
        if not all(addresses.values()):
            raise RuntimeError('Incomplete virtual controller exports')
        self.abi = ct.CFUNCTYPE(ct.c_uint32)(addresses['abi'])
        if self.abi() != 1:
            raise RuntimeError('Unsupported virtual controller ABI')
        if ct.CFUNCTYPE(ct.c_int)(addresses['can_reload'])() != 1:
            raise RuntimeError('Controller did not opt in to repeated loading')
        self.bf_last_error = ct.CFUNCTYPE(ct.c_char_p)(addresses['last_error'])
        self.bf_open = ct.CFUNCTYPE(ct.c_int, ct.c_char_p, ct.c_int)(addresses['open'])
        self.bf_close = ct.CFUNCTYPE(None)(addresses['close'])
        self.bf_port = ct.CFUNCTYPE(ct.c_int)(addresses['port'])
        self.bf_osd = ct.CFUNCTYPE(ct.c_int, ct.POINTER(Canvas))(addresses['osd'])
        self.bf_render = ct.CFUNCTYPE(ct.c_int, ct.c_void_p, ct.c_int, ct.c_int, ct.c_int)(addresses['render'])
        self.bf_step_mode = ct.CFUNCTYPE(ct.c_int, ct.POINTER(Input), ct.POINTER(Output),
                                        ct.c_int)(addresses['step_mode'])
        self.reset = ct.CFUNCTYPE(ct.c_int)(addresses['reset'])
        self.shutdown = ct.CFUNCTYPE(ct.c_int)(addresses['shutdown'])
        self.finished = False
        self.o = Output()
        self.reset_ns = []

    @property
    def d(self):
        return self

    def bf_reset(self):
        start = perf_counter_ns()
        code = self.reset()
        self.reset_ns.append(perf_counter_ns() - start)
        return code

    def display(self):
        canvas = Canvas()
        self.ok(self.bf_osd(ct.byref(canvas)))
        assert (canvas.cols, canvas.rows) == (53, 20)
        pixels = (ct.c_uint8 * (1280 * 720 * 4))()
        self.ok(self.bf_render(pixels, 1280, 720, 1280 * 4))
        digest = sha256(pixels).digest()
        assert any(pixels)
        return bytes(canvas), digest


def exclusive(dll, elapsed, callback, dedicated):
    # This is a standalone process with one loader and one caller per image.
    # GetModuleHandle is an observation and grants no reference to release.
    if resident(dll):
        raise ResidentError('Virtual controller already loaded')
    start = perf_counter_ns()
    handle = load(dll, None, SEARCH_LOCAL)
    if not handle:
        raise ct.WinError(ct.get_last_error())
    # If validation or shutdown fails, leave the image mapped until this
    # short-lived test process exits. Never try to unload a legacy image.
    ready = False
    last_call = start

    def invoke():
        nonlocal ready, last_call
        if resident(dll) != handle:
            raise RuntimeError('Unexpected module')
        fc = Image(handle)
        elapsed['load'] = perf_counter_ns() - start
        try:
            return callback(fc)
        finally:
            close_start = perf_counter_ns()
            if not fc.finished:
                assert fc.bf_port() == 0
                fc.bf_close()
                # No calls into the library after successful final shutdown.
                status = fc.shutdown()
                if status:
                    raise RuntimeError(f'Shutdown refused ({status}), keeping image mapped')
            # Discard all callable addresses before relinquishing ownership.
            vars(fc).clear()
            ready = True
            last_call = perf_counter_ns()
            elapsed['close'] = last_call - close_start

    try:
        if dedicated:
            # The executor joins this one owner before FreeLibrary.
            with ThreadPoolExecutor(max_workers=1) as owner:
                return owner.submit(invoke).result()
        return invoke()
    finally:
        if ready:
            if not release(handle):
                raise ct.WinError(ct.get_last_error())
            if resident(dll):
                raise ResidentError('Controller stayed mapped after releasing our reference')
            elapsed['unload'] = perf_counter_ns() - last_call


def start_image(fc, profile, elapsed, hd=1):
    start = perf_counter_ns()
    fc.ok(fc.bf_open(str(profile).encode('utf-8'), hd))
    elapsed['open'] = perf_counter_ns() - start
    assert fc.bf_port() == 0


def guards(dll, work, dedicated):
    def unexpected(_):
        raise AssertionError('Borrowed a busy or missing image')

    try:
        exclusive(str(work / 'absent.dll'), {}, unexpected, dedicated)
    except OSError as error:
        assert error.winerror == 126  # ERROR_MOD_NOT_FOUND
    damaged = work / 'damaged'
    damaged.mkdir()
    (damaged / 'controller.eeprom').write_bytes(b'invalid virtual image')
    before = snapshots(damaged)
    def invalid(fc):
        assert fc.bf_open(str(damaged).encode(), 1) == -4
        assert fc.reset() == -2 and fc.bf_port() == 0

    exclusive(dll, {}, invalid, dedicated)
    assert snapshots(damaged) == before
    # Simulate a second owner without starting a service or using a device.
    second = None

    def retain(_):
        nonlocal second
        second = load(dll, None, SEARCH_LOCAL)
        assert second

    try:
        try:
            exclusive(dll, {}, retain, dedicated)
            raise AssertionError('Expected to detect a remaining reference')
        except ResidentError:
            assert second and resident(dll) == second
        try:
            exclusive(dll, {}, unexpected, dedicated)
        except ResidentError:
            pass
    finally:
        if second:
            assert release(second)
    assert not resident(dll)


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


def compare(dll, work, seed, dedicated):
    profile = work / f'seed-{seed}'
    elapsed = {}
    times = []
    def record(fc):
        start_image(fc, profile, elapsed)
        reference = mixed_flight(fc, seed, 2305)
        display = fc.display()
        assert fc.bf_open(str(profile).encode(), 1) == -3  # still armed
        status = fc.shutdown()
        fc.finished = status == 0
        assert status == -3  # refusal while armed
        return reference, display

    reference, display = exclusive(dll, elapsed, record, dedicated)
    before = snapshots(profile)
    assert 'controller.eeprom' in before
    for run in range(13):
        prior = elapsed
        elapsed = {}

        def retry(fc):
            start_image(fc, profile, elapsed)
            trial = mixed_flight(fc, seed, 2305)
            elapsed['reset'] = fc.reset_ns[0]
            elapsed['total'] = (prior['close'] + prior['unload'] + elapsed['load']
                                + elapsed['open'] + elapsed['reset'])
            for ms, (actual, expected) in enumerate(zip(trial, reference, strict=True), 1):
                assert actual == expected, (seed, run + 1, ms, 'controller output differed')
            assert fc.display() == display, (seed, run + 1, 'OSD differed')
            if run < 12:
                mixed_flight(fc, seed * 100 + run, 1300 + run % 4, run % 3)

        exclusive(dll, elapsed, retry, dedicated)
        assert snapshots(profile) == before
        times.append(elapsed)
        if run == 0:
            initial = resources()
    final = resources()
    return dict(sha256=sha256(b''.join(reference)).hexdigest(), times=times,
                handles=final[0] - initial[0], private=final[1] - initial[1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dll', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--dedicated', action='store_true', help='Join one owner thread before each unload')
    parser.add_argument('--loader-only', action='store_true', help='Measure 256 load and unload cycles without a profile')
    parser.add_argument('--seed', type=int, choices=SEEDS, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('Run without optimization to enable assertions')
    for path in (args.work, args.dll):
        if not path.is_absolute() or str(path).startswith('\\\\'):
            parser.error('Use absolute local paths')
    work = args.work.resolve(strict=True)
    dll = args.dll.resolve(strict=True)
    if 'work' not in work.parts or str(work).startswith('\\\\'):
        parser.error('Use an absolute local work directory')
    if not dll.is_file() or str(dll).startswith('\\\\'):
        parser.error('Use a trusted absolute local DLL path')
    assert (ct.sizeof(Input), ct.sizeof(Output)) == (120, 68)
    os.chdir(work)
    if args.loader_only:
        loader_only(str(dll))
        return
    run = Path(mkdtemp(prefix='cold-', dir=work))
    if args.seed is not None:
        if args.seed == SEEDS[0]:
            guards(str(dll), run, args.dedicated)
        print(json.dumps(compare(str(dll), run, args.seed, args.dedicated)))
        return
    digest = sha256(dll.read_bytes()).hexdigest()
    print('Controller SHA256', digest)
    # One short-lived process per seed bounds the cost of leaked resources
    # on older DLLs. The same worker and file perform all 13 retries.
    results = []
    times = []
    for seed in SEEDS:
        child = subprocess.run([sys.executable, '-B', str(Path(__file__).resolve()), '--dll',
                                str(dll), '--work', str(run), '--seed', str(seed),
                                *(['--dedicated'] if args.dedicated else [])],
                               env=dict(os.environ, TEMP=str(run), TMP=str(run)), cwd=run,
                               stdout=subprocess.PIPE, text=True, timeout=90, check=True,
                               creationflags=subprocess.CREATE_NO_WINDOW)
        row = json.loads(child.stdout)
        print(f"Seed {seed} SHA256 {row['sha256']}, 12 cycles {row['handles']:+} handles "
              f"{row['private'] / 1024:+.0f} KiB private", flush=True)
        times.extend(row['times'])
        results.append(row)
    assert sha256(dll.read_bytes()).hexdigest() == digest
    print(len(times), 'matched OSDs,', len(times) * 2305, 'exact 68-byte controller outputs')
    for name in ('close', 'unload', 'load', 'open', 'reset', 'total'):
        ms = sorted(row[name] / 1e6 for row in times)
        print(f'{name:7} median {median(ms):.3f}  p95 {ms[ceil(.95 * len(ms)) - 1]:.3f}  max {max(ms):.3f} ms')
    if any(row['handles'] > 0 for row in results):
        raise SystemExit('Process handles grew during repeated unload. Investigate before host use.')
    print('Handle checks passed. Inspect private memory growth separately with --loader-only.')


if __name__ == '__main__':
    main()
