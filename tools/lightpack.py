"""Lossless per-plane storage for the large Estuary R8 light bake."""
from pathlib import Path
import struct
import zlib

RAW = struct.pack('<4sIII', b'KL02', 2048, 40, 8192)
PACKED = b'KL03' + RAW[4:]
SIZES = (2048**2,) * 40 + (8192**2,) * 2


def exact(stream, size):
    data = stream.read(size)
    if len(data) != size:
        raise ValueError('Truncated light field')
    return data


def decode_plane(stream, size):
    length, = struct.unpack('<I', exact(stream, 4))
    if not 0 < length <= size + size // 100 + 64:
        raise ValueError('Invalid light plane length')
    decoder = zlib.decompressobj()
    try:
        data = decoder.decompress(exact(stream, length), size + 1)
    except zlib.error as exc:
        raise ValueError('Invalid light plane') from exc
    if len(data) != size or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
        raise ValueError('Invalid light plane dimensions or trailing bytes')
    return data


def unpack(stream):
    """Yield a KL02 header and 42 planes with a bounded inflate per plane."""
    if exact(stream, 16) != PACKED:
        raise ValueError('Expected a packed Estuary light field')
    yield RAW
    for size in SIZES:
        yield decode_plane(stream, size)
    if stream.read(1):
        raise ValueError('Unexpected data after the final light plane')


def pack(source: Path, destination: Path):
    """Leave the development bake untouched. Only export a verified copy."""
    with source.open('rb') as src:
        if exact(src, 16) != RAW:
            raise ValueError('Unexpected Estuary light bake')
        with destination.open('xb') as dst:
            dst.write(PACKED)
            for size in SIZES:
                encoded = zlib.compress(exact(src, size), 6)
                dst.write(struct.pack('<I', len(encoded)))
                dst.write(encoded)
            if src.read(1):
                raise ValueError('Trailing bytes in the light bake')
        src.seek(0)
        with destination.open('rb') as packed:
            for plane in unpack(packed):
                if plane != exact(src, len(plane)):
                    raise ValueError('Light plane changed during export')
