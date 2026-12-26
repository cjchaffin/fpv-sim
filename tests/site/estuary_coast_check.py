"""Verify Estuary's decorative coast and optionally compare an earlier KFP3 export."""
import argparse
from hashlib import sha256
import json
from math import atan2, degrees, hypot
from pathlib import Path
from struct import iter_unpack, pack, unpack
from unittest.mock import patch

from estuary_check import mesh_check
from example_bay_check import snapshot
from works import Works
import estuary_coast
from locations import make_site


def coast(seed):
    s = Works()
    estuary_coast.build(s, seed)
    return s


def playable(site):
    """Hash the material and ordered position bytes of every indexed solid."""
    h = sha256()
    for (_, _, material), batch in sorted(site.chunks.items()):
        if batch.solid:
            h.update(material.encode()+pack('<I', len(batch.solid)))
            xyz = batch.p.tobytes()
            for i in batch.solid:
                h.update(xyz[12*i:12*i+12])
    return h.hexdigest()


def compare_previous(path, site, seed):
    h = sha256()
    with path.open('rb') as f:
        def u32():
            return unpack('<I', f.read(4))[0]

        assert f.read(4) == b'KFP3'
        meta = json.loads(f.read(u32()))
        assert meta == dict(seed=seed, labels=site.labels, lights=site.lights,
                            pads=site.pads, tests=site.tests, views=site.views)
        for _ in range(u32()):
            material = f.read(u32())
            n, count, solid = u32(), u32(), u32()
            assert n and solid <= count and solid % 3 == 0
            xyz = f.read(12*n)
            f.seek(36*n, 1)
            if solid:
                h.update(material + pack('<I', solid))
                for (i,) in iter_unpack('<I', f.read(4*solid)):
                    assert i < n
                    h.update(xyz[12*i:12*i+12])
            f.seek(4*(count-solid), 1)
        assert f.tell() == path.stat().st_size
    assert playable(site) == h.hexdigest(), 'Collision geometry or material order changed'
    print('Prior site matches all metadata and ordered solids', h.hexdigest()[:16])


def clearance(s):
    """Each entire triangle must be separated from the square on a common axis."""
    closest = float('inf')
    for batch in s.chunks.values():
        assert not batch.solid
        for i, j, k in zip(*[iter(batch.decor)]*3):
            x = [batch.p[v*3] for v in (i, j, k)]
            z = [batch.p[v*3+2] for v in (i, j, k)]
            limit = max(min(x), -max(x), min(z), -max(z))
            assert limit > 555, (x, z)
            closest = min(closest, limit)
    return closest


def skyline(s):
    """Measure the banks and the western opening from the channel junction."""
    heights = [-100.]*72
    layers = [set() for _ in heights]
    for (_, _, mat), batch in s.chunks.items():
        assert mat in ('rock', 'paint')
        if mat == 'rock':
            for x, y, z in zip(*[iter(batch.p)]*3):
                angle = int(degrees(atan2(x, -z)) % 360 / 5)
                heights[angle] = max(heights[angle], y)
                if y > 3:
                    radius = hypot(x, z)
                    layers[angle].add(0 if radius < 1100 else 1 if radius < 1350 else 2)
    assert min(heights[:44]+heights[60:]) > 12, 'Missing bank away from the mouth'
    assert max(heights[50:55]) < -2.4, 'Western sea opening blocked'
    assert max(heights[62:68]) > 130, 'Missing northwestern divide'
    assert sum(len(d) == 3 for d in layers) >= 45, 'Missing depth layers'


def verify(seed, previous):
    standalone = coast(seed)
    arrays, *metadata = snapshot(standalone)
    assert not any(metadata), 'Scenery must not add labels, pads, probes, lights or views'
    assert snapshot(standalone) == snapshot(coast(seed)), 'Seed failed to repeat'
    assert 0 < len(arrays) <= 32
    triangles, payload = mesh_check(standalone)
    assert payload < 4*1024**2
    closest = clearance(standalone)
    skyline(standalone)

    with patch.object(estuary_coast, 'build', return_value=None):
        plain = make_site('Estuary', seed)
    complete = make_site('Estuary', seed)
    base, *before = snapshot(plain)
    full, *after = snapshot(complete)
    assert before == after and base.keys() < full.keys()
    assert all(full[key] == value for key, value in base.items()), 'Existing batch changed'
    # Consolidation must retain exactly the coast's original vertices,
    # normals, UVs, colours and decorative indices at their new cell keys.
    scenery = {(x//2, z//2, mat): value for (x, z, mat), value in arrays.items()}
    assert len(scenery) == len(arrays)
    assert scenery == {key: full[key] for key in full.keys()-base.keys()}
    assert playable(plain) == playable(complete)
    if previous:
        compare_previous(previous, complete, seed)
    print(f'PASS coast seed {seed}, {triangles} decorative triangles, {len(arrays)} batches, '
          f'{payload} geometry bytes, minimum axis separation {closest:.1f} m')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=198604)
    parser.add_argument('--previous', type=Path, help='Earlier Estuary.site with the same seed, quays and equipment')
    args = parser.parse_args()
    verify(args.seed, args.previous)
