"""Replay frozen bytes through the actual desktop controller in a fresh process."""
import ctypes as ct
import hashlib
import struct
import sys
from pathlib import Path

from parity import Input, Output, compare, here

if not __debug__:
    raise RuntimeError("Enable assertions")


def replay(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == (
        "9d0dfd22ec2c98214322c5c3b5901fd91330f17d1c18536e7e0ca25efda423be")
    dll = ct.CDLL(str(path))
    data = (here / "inputs.bin").read_bytes()
    assert len(data) == 2000 * ct.sizeof(Input)
    assert dll.bf_abi() == 1 and dll.bf_open(b":demo:", 0) == 0
    actual = bytearray()
    try:
        assert dll.bf_reset() == 0 and dll.bf_port() == 0
        for offset in range(0, len(data), ct.sizeof(Input)):
            i = Input.from_buffer_copy(data, offset)
            o = Output()
            assert dll.bf_step(ct.byref(i), ct.byref(o)) == 0
            assert not o.clients and not o.failsafe
            actual.extend(bytes(o))
        assert dll.bf_port() == 0
    finally:
        dll.bf_close()
    compare(actual)
    assert actual == (here / "desktop.bin").read_bytes()
    print("Exact desktop replay", hashlib.sha256(actual).hexdigest())


def reject(data):
    try:
        compare(data)
    except AssertionError:
        return
    raise RuntimeError("Comparator accepted invalid data")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        replay(Path(sys.argv[1]).resolve())
    reference = (here / "desktop.bin").read_bytes()
    compare(reference)
    reject(reference[:-1])
    for offset, value in ((0, .004), (16, .2), (28, .2), (0, float("nan"))):
        changed = bytearray(reference)
        initial = struct.unpack_from("<f", changed, offset)[0]
        struct.pack_into("<f", changed, offset, initial + value)
        reject(changed)
    changed = bytearray(reference)
    changed[40] ^= 1
    reject(changed)
    print("Rejected six invalid traces")
