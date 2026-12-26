"""Check terminal shutdown on one trusted Win64 image and disposable virtual profiles."""
import argparse
from contextlib import contextmanager
import ctypes as ct
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp
from threading import Thread

from verify import Input, Output

OK, INVALID, OFFLINE, BUSY, IO = 0, -1, -2, -3, -4
# Bind only to the sibling dependencies and Windows runtime expected by this test.
SEARCH_LOCAL = 0x100 | 0x800
HANDLE = ct.c_void_p


def kernel(name, result, *params):
    method = getattr(ct.WinDLL("kernel32", use_last_error=True), name)
    method.restype = result
    method.argtypes = params
    return method


load = kernel("LoadLibraryExW", HANDLE, ct.c_wchar_p, HANDLE, ct.c_uint32)
resident = kernel("GetModuleHandleW", HANDLE, ct.c_wchar_p)
release = kernel("FreeLibrary", ct.c_int, HANDLE)
symbol = kernel("GetProcAddress", HANDLE, HANDLE, ct.c_char_p)


class Counters(ct.Structure):
    _fields_ = [("size", ct.c_uint32), ("faults", ct.c_uint32), ("peak_rss", ct.c_size_t),
                ("rss", ct.c_size_t), ("other", ct.c_size_t * 6), ("private", ct.c_size_t)]


process = kernel("GetCurrentProcess", HANDLE)()
memory = kernel("K32GetProcessMemoryInfo", ct.c_int, HANDLE, ct.POINTER(Counters), ct.c_uint32)
handles = kernel("GetProcessHandleCount", ct.c_int, HANDLE, ct.POINTER(ct.c_uint32))


def resources():
    c, n = Counters(), ct.c_uint32()
    c.size = ct.sizeof(c)
    if not memory(process, ct.byref(c), c.size) or not handles(process, ct.byref(n)):
        raise ct.WinError(ct.get_last_error())
    return n.value, c.private // 1024, c.rss // 1024


class Image:
    """No CDLL reference or persistent function address survives a successful teardown."""

    def __init__(self, ref):
        def bind(name, result=ct.c_int, *params):
            address = symbol(ref, ("bf_" + name).encode("ascii"))
            if not address:
                raise ValueError("Missing virtual export bf_" + name)
            return ct.CFUNCTYPE(result, *params)(address)

        assert bind("abi", ct.c_uint32)() == 1
        self.can_reload = bind("can_reload")
        self.preview = bind("preview", ct.c_int, ct.c_char_p, ct.c_void_p, ct.c_uint32)
        self.apply = bind("apply", ct.c_int, ct.c_char_p, ct.c_void_p, ct.c_uint32)
        self.open = bind("open", ct.c_int, ct.c_char_p, ct.c_int)
        self.reset = bind("reset")
        self.step = bind("step_mode", ct.c_int, ct.POINTER(Input), ct.POINTER(Output), ct.c_int)
        self.port = bind("port")
        self.close = bind("close", None)
        self.shutdown = bind("shutdown")


def acquire(dll):
    if resident(dll) or resident("bf_flight.dll"):
        raise RuntimeError("Refusing to borrow a resident controller")
    ref = load(dll, None, SEARCH_LOCAL)
    if not ref:
        raise ct.WinError(ct.get_last_error())
    assert resident(dll) == ref
    return ref, Image(ref)


@contextmanager
def controller(dll):
    ref, api = acquire(dll)
    try:
        yield api
    finally:
        api.close()
        result = api.shutdown()
        if result != OK:
            raise RuntimeError(f"Shutdown refused ({result}), retaining the module")
        vars(api).clear()
        if not release(ref):
            raise ct.WinError(ct.get_last_error())
        assert not resident(dll), "A second reference retained the controller"


def fingerprint(folder):
    return {f.name: (f.stat().st_mtime_ns, sha256(f.read_bytes()).digest())
            for f in folder.iterdir() if f.is_file()}


def report(method, text, capacity=65537):
    buffer = ct.create_string_buffer(capacity)
    status = method(text, buffer, capacity)
    return status, buffer.value


def imports(api):
    # BOM, repeated blank lines, CRLF and a final unterminated command.
    rows = [b"\xef\xbb\xbf# copy", b"", b"", b"profile 4;", b"set p_roll = 42", b"profile 0",
            b"rateprofile nope", b"set roll_expo = 28", b"rateprofile 0", b"set roll_expo = 25"]
    result = report(api.preview, b"\n".join(rows))
    assert result[0] == OK
    for sep in (b"\n", b"\r\n"):
        for tail in (b"", sep, sep + sep):
            assert report(api.preview, sep.join(rows) + tail) == result
    for fragment in (b"L4 skipped  malformed or non-setting line", b"L5 skipped  unavailable PID profile",
                     b"L7 skipped  rateprofile outside", b"L8 skipped  unavailable rate profile",
                     b"L10 apply  set roll_expo = 25"):
        assert fragment in result[1], result
    assert report(api.preview, b"\r\n\r\n")[0] != OK
    assert report(api.preview, b"set roll_expo = 25\rset p_roll = 35")[0] != OK
    assert report(api.preview, b"set roll_expo = 25", 8)[0] != OK


def guards(api, work):
    ascii_path = work / "test-plane"
    utf8_path = work / "test-\u03b1-\u98db-\U0001f6f8"
    assert api.open(None, 1) == INVALID
    assert api.open(b".", 1) == INVALID
    assert api.open(b"relative/profile", 1) == INVALID
    before = set(work.iterdir())
    assert api.open(str(utf8_path).encode("utf-8") + b"\xff", 1) == INVALID
    assert set(work.iterdir()) == before
    for path in (ascii_path, utf8_path):
        for hd in (1, 0, 1):
            assert api.open(str(path).encode("utf-8"), hd) == OK
            assert api.port() == 0
            imports(api)
            assert api.shutdown() == BUSY
            assert api.reset() == OK
            assert report(api.apply, b"set roll_expo = 25")[0] == OK
            api.close()
            assert api.reset() == OFFLINE
        assert (path / "controller.eeprom").stat().st_size == 32768
        assert all((path / name).stat().st_size == 172 for name in ("hd.osd", "analog.osd"))
    # All accesses are serialized. The nonowner may only request shutdown.
    status = []
    probe = Thread(target=lambda: status.append(api.shutdown()))
    probe.start()
    probe.join()
    assert status == [BUSY]
    assert api.port() == 0 and api.reset() == OFFLINE

    damaged = work / "damaged"
    damaged.mkdir()
    data = (ascii_path / "controller.eeprom").read_bytes()
    for invalid in (data[:-1], data + b"x", bytes(len(data))):
        (damaged / "controller.eeprom").write_bytes(invalid)
        before = fingerprint(damaged)
        assert api.open(str(damaged).encode("utf-8"), 1) == IO
        assert fingerprint(damaged) == before
    return utf8_path


def fault(dll, work):
    # The reserved name is a directory, so the first atomic write must fail.
    folder, other = work / "blocked", work / "other"
    blocked = folder / "controller.eeprom.new"
    saved = folder / "controller.eeprom"
    blocked.mkdir(parents=True)
    path = str(folder).encode("utf-8")
    ref, api = acquire(dll)
    assert api.open(path, 1) == IO
    api.close()
    assert api.shutdown() == IO and resident(dll) == ref
    for target in (str(other).encode("utf-8"), b":demo:", path):
        assert api.open(target, 0) == IO
        assert api.shutdown() == IO and api.reset() == OFFLINE
    assert not saved.exists() and not other.exists()
    blocked.rename(folder / "old-blocker")
    assert api.shutdown() == IO and not saved.exists()  # probes cannot retry a write
    worker = Thread(target=api.close)
    worker.start()
    worker.join()
    assert api.shutdown() == IO and not saved.exists()
    # A file appearing after a failed first save must survive a retry.
    saved.write_bytes(b"another writer")
    api.close()
    assert api.shutdown() == IO and saved.read_bytes() == b"another writer"
    saved.rename(folder / "other-writer")
    api.close()  # explicit recovery on the original owner
    assert saved.stat().st_size == 32768 and not other.exists()
    before = fingerprint(folder)
    assert api.open(path, 1) == OK and api.port() == 0
    api.close()
    assert fingerprint(folder) == before

    # Repeat with an established tune. A failed layout change must leave the
    # old EEPROM readable until the same owner restores the original path.
    assert api.open(path, 1) == OK
    assert report(api.apply, b"set roll_srate = 86")[0] == OK
    api.close()
    tuned = fingerprint(folder)[saved.name]
    # Reject an unreadable incoming bank before exporting the outgoing bank.
    incoming = folder / "analog.osd"
    assert not incoming.exists()
    incoming.write_bytes(b"bad")
    unchanged = fingerprint(folder)
    assert api.open(path, 0) == -5
    api.close()
    assert fingerprint(folder) == unchanged
    incoming.rename(folder / "damaged-layout")
    blocked.mkdir()
    assert api.open(path, 0) == IO
    api.close()
    assert api.shutdown() == IO and api.open(str(other).encode("utf-8"), 0) == IO
    assert fingerprint(folder)[saved.name] == tuned and not other.exists()
    blocked.rename(folder / "layout-blocker")
    assert api.shutdown() == IO and fingerprint(folder)[saved.name] == tuned
    # Simulate a missing, replaced and damaged source image during recovery.
    # An unexpected staged file also belongs to the user.
    backup = folder / "last-tune"
    saved.rename(backup)
    api.close()
    assert api.shutdown() == IO and not saved.exists() and not blocked.exists()
    altered = bytearray(backup.read_bytes())
    altered[-1] ^= 1
    for replacement in (b"different image", altered):
        saved.write_bytes(replacement)
        expected = fingerprint(folder)
        api.close()
        assert api.shutdown() == IO and fingerprint(folder) == expected
    saved.rename(folder / "external-image")
    backup.rename(saved)
    blocked.write_bytes(b"do not replace")
    expected = fingerprint(folder)
    api.close()
    assert api.shutdown() == IO and fingerprint(folder) == expected
    blocked.rename(folder / "unexpected-stage")
    api.close()
    committed = fingerprint(folder)
    assert committed[saved.name][1] != tuned[1]
    assert api.open(path, 0) == OK and api.port() == 0
    inputs, out = Input(), Output()
    inputs.attitude[3], inputs.accel[1], inputs.cells = 1, 9.80665, 6
    inputs.volts = inputs.open_volts = 25.2
    inputs.rpy[0] = 1
    for _ in range(200):
        assert api.step(ct.byref(inputs), ct.byref(out), 0) == OK
    assert not out.armed and not out.clients and abs(out.target[0] - 860) < 1
    api.close()
    assert fingerprint(folder) == committed and not other.exists()
    assert api.shutdown() == OK
    vars(api).clear()
    assert release(ref) and not resident(dll)
    print("Recovered first save and layout change, rejected wrong profile, retained tuned rate")


def fly(api, mode):
    assert api.port() == 0 and api.reset() == OK
    inputs, out = Input(), Output()
    inputs.attitude[3] = 1
    inputs.accel[1] = 9.80665
    inputs.cells = 6
    inputs.volts = inputs.open_volts = 25.2
    trace = sha256()
    for tick in range(520):
        inputs.arm = int(tick > 180)
        inputs.throttle = .35 if tick > 310 else 0
        assert api.step(ct.byref(inputs), ct.byref(out), mode) == OK
        trace.update(bytes(out))
    assert out.armed and out.clients == 0 and (out.mode & 3) == mode
    assert api.shutdown() == BUSY
    return trace.digest()


def repeat(dll, profile, cycles):
    expected = {}
    before = fingerprint(profile)
    path = str(profile).encode("utf-8")
    start = None
    for i in range(1, cycles + 1):
        with controller(dll) as api:
            assert api.can_reload() == 1 and api.open(path, 1) == OK
            imports(api)
            mode = i % 3
            digest = fly(api, mode)
            assert expected.setdefault(mode, digest) == digest, (i, "changed firmware output")
        assert fingerprint(profile) == before
        if i == 8:
            start = resources()
        if i in (1, 8, 32, cycles):
            print("load", i, "handles / private KiB / working set KiB", *resources(), flush=True)
    end = resources()
    assert end[0] <= start[0], (start, end, "handle growth")
    # The default static runtime retains an exception reserve per mapping.
    # A 2 MiB allowance excludes that steady growth over the 64-cycle run.
    assert end[1] <= start[1] + 2048, (start, end, "private commit growth")
    print("SHUTDOWN PASS", cycles, "single-image cycles,", 520 * cycles, "ticks, bounded")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dll", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--cycles", type=int, default=64)
    parser.add_argument("--bounded", action="store_true", help="Require the experimental bounded lifetime")
    parser.add_argument("--fault", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not __debug__ or ct.sizeof(HANDLE) != 8 or (ct.sizeof(Input), ct.sizeof(Output)) != (120, 68):
        parser.error("Requires 64-bit Windows Python with assertions enabled")
    if not (64 if args.bounded else 16) <= args.cycles <= 512:
        parser.error("Use 16 to 512 cycles or at least 64 with --bounded")
    for p in (args.dll, args.work):
        if not p.is_absolute() or str(p).startswith("\\\\"):
            parser.error("Use absolute local paths")
    dll, root = args.dll.resolve(strict=True), args.work.resolve(strict=True)
    if not dll.is_file() or dll.name.lower() != "bf_flight.dll" or str(dll).startswith("\\\\"):
        parser.error("Provide the trusted local bf_flight.dll")
    if "work" not in root.parts or not root.is_dir() or str(root).startswith("\\\\"):
        parser.error("Use a dedicated local work directory")
    work = Path(mkdtemp(dir=root, prefix="shutdown-"))
    if args.fault:
        fault(str(dll), work)
        return
    subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--dll", str(dll),
                    "--work", str(root), "--fault"], cwd=work, check=True, timeout=30,
                   creationflags=subprocess.CREATE_NO_WINDOW)
    with controller(str(dll)) as api:
        assert api.can_reload() == int(args.bounded), "Build capability differs from test selection"
        profile = guards(api, work)
        if not args.bounded:
            assert api.open(str(profile).encode("utf-8"), 1) == OK
            fly(api, 0)
            print("SHUTDOWN PASS resident controller, repeated loads disabled")
            return
    repeat(str(dll), profile, args.cycles)


if __name__ == "__main__":
    main()
