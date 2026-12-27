"""Synthesize ABI 1 inputs. Verify exact Windows digests without distributing traces."""
import hashlib
import math
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "firmware/tests"))
from verify import Input

FROZEN = {
    "inputs": "86195ff902b660351877f737c4d58ab91a75dd8947fd6d33703c84e90565357e",
    "open": "2b1e93b73b4ec829ea56e991fbcaa5325c753862eeeb0b39ba7660fbf6b54d96",
    "0": "8a49dd11daadb1bf3a47d0a338ad809a961a19e01a8c6b712c36b4c06efdf8d7",
    "1": "3cb518056720d22cd332d902ae40ba8418804c7da559b042198455d9d8f8bde5",
    "2": "0a077b9feef5fb8a4607def74259c5de6a26ee51de01e1bcd2195bf2230e0be7",
}


def inputs():
    data = bytearray()
    for t in range(2000):
        i = Input()
        i.attitude[3], i.accel[1], i.cells = 1, 9.80665, 6
        i.volts = i.open_volts = 25.2
        i.arm = 300 <= t < 1900
        i.throttle = .32 if 450 <= t < 1850 else 0
        if 600 <= t < 1800:
            axis, phase = divmod(t - 600, 400)
            i.rpy[axis] = .25 if phase < 200 else -.25
            i.gyro[axis] = 30 * math.sin(phase * math.pi / 200)
        data.extend(bytes(i))
    return data


def check(case, data):
    closed = case != "open"
    row = struct.Struct("<I4fi24fi10f4iIIi" if closed else "<10f4iIIi")
    count, last, offset = (3000, 2816, 41) if closed else (2000, 1916, 10)
    if len(data) != count * row.size:
        raise ValueError(f"Expected {count} records")
    for t, fields in enumerate(row.iter_unpack(data)):
        armed, failsafe, _, clients = fields[offset:offset+4]
        if (closed and fields[0] != t) or armed != (305 <= t <= last) or failsafe or clients:
            raise ValueError(f"Unexpected tick or status at {t}")
    digest = hashlib.sha256(data).hexdigest()
    if digest != FROZEN[case]:
        raise ValueError(f"Windows mismatch for {case}: got {digest}, expected {FROZEN[case]}")
    print(f"PASS {case} ticks={count} armed=305..{last} failsafes=0 clients=0 sha256={digest}")


def regression(data):
    invalid = [data[:-1]]
    for offset, value in ((0, .004), (16, .2), (28, .2), (0, math.nan)):
        changed = bytearray(data)
        struct.pack_into("<f", changed, offset, struct.unpack_from("<f", data, offset)[0] + value)
        invalid.append(changed)
    changed = bytearray(data)
    changed[40] ^= 1
    invalid.append(changed)
    for sample in invalid:
        try:
            check("open", sample)
        except ValueError:
            continue
        raise RuntimeError("Accepted a corrupted trace")
    print("PASS rejected six invalid traces")


if __name__ == "__main__":
    case, filename = sys.argv[1:]
    path = Path(filename)
    if case == "inputs":
        data = inputs()
        if len(data) != 2000 * 120 or hashlib.sha256(data).hexdigest() != FROZEN[case]:
            raise ValueError("Input fixture mismatch")
        path.write_bytes(data)
        print("PASS input sha256=" + FROZEN[case])
    else:
        data = path.read_bytes()
        check(case, data)
        if case == "open":
            regression(data)
