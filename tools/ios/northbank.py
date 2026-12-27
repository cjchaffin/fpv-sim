"""Compile the frozen Windows Northbank into a lossless geometry stream for K5.

Inputs are produced by tools/site/generate.py, tools/site/Skylight.cpp and
tools/ios/textures.gd. Only the asset host needs NumPy and the sun baker.
The Mac handoff carries the finished stream. See docs/iOS-Northbank.md.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import zlib

import numpy as np
from detail import distant, weld

ROOT = Path(__file__).resolve().parents[2]
# SHA-256 of the three actual 1.6.0 resources, verified in the frozen Win64 pack.
PINS = {
    "Northbank.site": "aae8b497e3236587aad1b475b3b2d4d684f06dc44fec4ff998c6276fe2a5f1cf",
    "Northbank-ground.site": "0b21ef0e7a1d21d6f7bd8c87e7d474c0b3fb9693de75456e1e2c6172686b156e",
    "Northbank-light.site": "2f284b5c21d8981941736eaa5a9e79310a501553851d6f605a8643e14e5c8b27",
}
# Render class, albedo texture layer / special shader ID, metres per tile.
# 0 buildings and equipment, 1 ground, 2 foliage, 3 short-lived ground cover.
MATERIALS = {
    "asphalt": (0, 0, 4.25), "floor": (0, 1, 5.34), "crack": (0, 3, 5.3),
    "brick": (0, 5, 1.88), "iron": (0, 6, 1.63), "green": (0, 7, 1.44),
    "wall": (0, 8, 3.45), "clad": (0, 9, 2.75), "plate": (0, 10, 1.12),
    "red": (0, 11, 2.7), "bark": (0, 12, 1.), "glass": (0, 16, 3.2),
    "lamp": (0, 17, 1.), "paint": (0, 18, 1.77),
    "yard": (1, 0, 1.), "grass": (1, 0, 1.), "wild": (1, 0, 1.),
    "ivy": (2, 13, 1.), "tuft": (3, 14, 1.), "canopy": (2, 15, 1.),
}
U32 = struct.Struct("<I")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def block(out, raw: bytes):
    data = zlib.compress(raw, 4)
    out.write(struct.pack("<II", len(raw), len(data)))
    out.write(data)


@dataclass
class Surface:
    xyz: np.ndarray
    normal: np.ndarray
    uv: np.ndarray
    color: np.ndarray
    layer_sky: np.ndarray
    indices: np.ndarray


def sky_at(sky, xyz, normal):
    # Sample the exact desktop KL02 light volume on the exposed side of the
    # face. Interpolate visibility over the facet instead of per pixel.
    p = xyz + normal * np.float32(.89)
    x = np.clip(np.floor(p[:, 0] + 256), 0, 511).astype(np.int32)
    y = np.clip(np.floor(p[:, 1]), 0, 39).astype(np.int32)
    z = np.clip(np.floor(p[:, 2] + 256), 0, 511).astype(np.int32)
    return sky[y, z, x].astype(np.float32) / 255


def read_site(folder, sky):
    solids, surfaces = [], defaultdict(list)
    with (folder / "Northbank.site").open("rb") as f, (folder / "casters.xyz").open("wb") as sun:
        def u32():
            return U32.unpack(f.read(4))[0]

        def data(count, width, kind="<f4"):
            return np.fromfile(f, kind, count * width).reshape((count, width))

        require(f.read(4) == b"KFP3", "Geometry header")
        metadata = json.loads(f.read(u32()))
        require(metadata["seed"] == 198604 and len(metadata["pads"]) == 11, "Unexpected map")
        require(u32() == 584, "Batch count")
        for _ in range(584):
            name = f.read(u32()).decode("ascii")
            group, layer, tile = MATERIALS[name]
            n, count, solid = u32(), u32(), u32()
            xyz, normal, uv, color = data(n, 3), data(n, 3), data(n, 2), data(n, 4)
            indices = data(count, 1, "<i4").ravel()
            require(indices.min() >= 0 and indices.max() < n and
                    count % 3 == solid % 3 == 0 and 0 <= solid <= count, "Invalid indices")
            # Match KilnCore.surface exactly. Do this BEFORE render regrouping.
            if solid:
                points = xyz[indices[:solid]]
                solids.append(points)
                if group == 0:
                    points.tofile(sun)
            attrs = np.empty((n, 2), dtype="<f4")
            attrs[:, 0] = layer
            attrs[:, 1] = sky_at(sky, xyz, normal) if group != 1 else 1.
            # Retain the desktop spatial granularity for frustum culling.
            # Group neighbouring yard tiles to avoid dozens of tiny draws.
            center = (xyz.min(axis=0) + xyz.max(axis=0)) * .5
            scale = 192 if group == 1 else 64
            x, z = np.floor(center[[0, 2]] / scale + .5).astype(int)
            surfaces[group, int(x), int(z)].append(Surface(xyz, normal, uv / tile, color, attrs, indices))
        require(not f.read(1), "Trailing site data")
    return metadata, np.concatenate(solids), surfaces


def atlas(folder):
    raw = np.fromfile(folder / "Northbank-ground.site", np.uint8, offset=8).reshape(2048, 2048, 4)
    light = np.fromfile(folder / "Northbank-light.site", np.uint8, offset=16)
    sky = light[:40*512*512].reshape(40, 512, 512)
    floor, contact = light[sky.size:].reshape(2, 2048, 2048)
    # Preserve the R/G grade masks. Fold roads into the apron channel, store
    # fine sky and contact directly. Preserve local grime around support feet.
    result = raw.copy()
    result[:, :, 1] = np.rint(raw[:, :, 1] * (1. - raw[:, :, 2] * (.92 / 255)))
    result[:, :, 2] = floor
    result[:, :, 3] = np.rint(contact * (1. - raw[:, :, 3] * (.58 / 255)))
    return sky, result


def geometry(out, surfaces):
    vertices = faces = saved = simplified = 0
    out.write(U32.pack(len(surfaces)))
    for (group, _, _), batches in sorted(surfaces.items()):
        n, indices = 0, []
        for b in batches:
            indices.append(b.indices + n)
            n += len(b.xyz)
        idx = np.concatenate(indices)
        rows = [np.concatenate([getattr(b, key) for b in batches])
                for key in ("xyz", "normal", "uv", "color", "layer_sky")]
        # Entirely separate from the unindexed collision prefix above.
        compact, base, remap = weld(rows, idx)
        saved += n-len(compact[0])
        lod = remap[distant(rows[0],idx)] if group == 0 else base
        if len(lod)*100 > len(base)*95:
            lod = np.array([], dtype="<i4")
        else:
            simplified += (len(base)-len(lod))//3
        out.write(struct.pack("<IIII", group, len(compact[0]), len(idx), len(lod)))
        for row in compact:
            block(out, row.tobytes())
        block(out, base.tobytes())
        if len(lod):
            block(out, lod.tobytes())
        vertices += n
        faces += len(idx) // 3
    require((vertices, faces) == (1463650, 760726), "Unexpected geometry size")
    print(f"Geometry {vertices} vertices, {faces} faces, {len(surfaces)} spatial batches")
    print(f"Deduplicated {saved} vertices. Distant tube reduction {simplified} triangles")


def bake(folder, sun):
    require(ROOT not in (folder, *folder.parents), "Use an external asset stage")
    for name, pin in PINS.items():
        require(sha(folder / name) == pin, "1.6.0 input mismatch for " + name)
    sky, grade = atlas(folder)
    metadata, collision, groups = read_site(folder, sky)
    require(collision.shape == (3 * 425480, 3), "Collision count")
    print("Collision XYZ", hashlib.sha256(collision).hexdigest(), flush=True)
    subprocess.run([sun, folder / "casters.xyz", folder / "sun.r8"], check=True)
    shadow = (folder / "sun.r8").read_bytes()
    require(len(shadow) == 4096 * 2048, "Shadow buffer")
    dest = folder / "Northbank.nbk"
    with dest.open("wb") as out:
        out.write(b"KNB2")
        block(out, json.dumps(metadata, ensure_ascii=False, separators=(",", ":")).encode())
        block(out, collision.tobytes())
        block(out, grade.tobytes())
        block(out, shadow)
        out.write((folder / "layers.bin").read_bytes())
        geometry(out, groups)
    digest = sha(dest)
    (folder / "NorthbankBuild.gd").write_bytes((
        'extends RefCounted\nconst SHA256 := "' + digest + '"\n'
        'const BYTES := ' + str(dest.stat().st_size) + '\n').encode())
    print("Northbank.nbk", digest, dest.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("sun", type=Path)
    args = parser.parse_args()
    bake(args.stage.resolve(), args.sun.resolve())
