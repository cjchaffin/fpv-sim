"""Generate little-endian ABI 1 vectors or check a device output stream."""
import ctypes as c
import hashlib
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "firmware/tests"))
from verify import Input, Output

here = Path(__file__).resolve().parent
assert sys.byteorder == "little" and (c.sizeof(Input), c.sizeof(Output)) == (120, 68)


def capture(path):
    dll = c.CDLL(str(path.resolve()))
    assert dll.bf_abi() == 1 and dll.bf_open(b":demo:", 0) == 0
    inputs, outputs = bytearray(), bytearray()
    try:
        assert dll.bf_reset() == dll.bf_port() == 0
        for t in range(2000):
            i, o = Input(), Output()
            i.attitude[3], i.accel[1], i.cells = 1, 9.80665, 6
            i.volts = i.open_volts = 25.2
            i.arm = 300 <= t < 1900
            i.throttle = .32 if 450 <= t < 1850 else 0
            if 600 <= t < 1800:
                axis = (t - 600) // 400
                phase = (t - 600) % 400
                i.rpy[axis] = .25 if phase < 200 else -.25
                i.gyro[axis] = 30 * math.sin(phase * math.pi / 200)
            assert dll.bf_step(c.byref(i), c.byref(o)) == 0
            assert not (o.clients or o.failsafe or o.mode & 3)
            if 450 <= t < 1850:
                assert o.armed
            inputs.extend(bytes(i))
            outputs.extend(bytes(o))
        assert not o.armed and dll.bf_port() == 0
    finally:
        dll.bf_close()
    return inputs, outputs


def compare(actual):
    expected = (here / "desktop.bin").read_bytes()
    assert len(expected) == len(actual) == 2000 * 68
    peaks = [0.] * 3
    armed = []
    for j in range(0, len(actual), 68):
        a, b = [Output.from_buffer_copy(buf, j) for buf in (expected, actual)]
        assert expected[j+40:j+68] == actual[j+40:j+68], j // 68
        if a.armed:
            armed.append(j // 68)
        for k, name in enumerate(("motors", "target", "gyro")):
            for x, y in zip(getattr(a, name), getattr(b, name)):
                assert math.isfinite(x) and math.isfinite(y)
                peaks[k] = max(peaks[k], abs(x-y))
    print("armed ticks", min(armed), max(armed), "max motor, target, gyro", peaks)
    assert all(x <= limit for x, limit in zip(peaks, (.003, .1, .1)))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    _, action, filename = sys.argv
    path = Path(filename)
    if action == "compare":
        compare(path.read_bytes())
    else:
        assert action in ("record", "verify")
        print("DLL", hashlib.sha256(path.read_bytes()).hexdigest())
        inputs, outputs = capture(path)
        for name, data in zip(("inputs.bin", "desktop.bin"), (inputs, outputs)):
            print(name, hashlib.sha256(data).hexdigest())
            if action == "record":
                with (here / name).open("xb") as stream:
                    stream.write(data)
            assert (here / name).read_bytes() == data
        compare(outputs)
