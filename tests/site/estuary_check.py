"""Estuary's deterministic mesh, six two-way seams and line density. Python 3.10+."""
import argparse
from collections import defaultdict
from math import cos, dist, isfinite, pi, sin, sqrt
from pathlib import Path
import json
import struct
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "tools/site")]
from example_bay_check import snapshot, check, index
from mesh import add, cross, dot, mul, norm, sub
from works import Works
import estuary

MATERIALS = {'paint', 'water', 'rock', 'wall', 'asphalt', 'floor', 'brick', 'clad', 'lamp', 'glass'}
PADS = [
    ('foundry', -200, .072, 160, 0), ('loft', -160, .072, -200, 90),
    ('beacon', 200, .072, -160, 180), ('sluice', 160, .072, 200, 270)
]


def make(seed):
    site = Works()
    estuary.build(site, seed)
    return site


def grouping(site, seed, layout=estuary._layout):
    """Compare every vertex attribute, face and collision flag before/after batching."""
    raw = Works()
    layout(raw, seed)
    offsets = defaultdict(lambda: [0, 0, 0])
    for (x, z, material), src in sorted(raw.chunks.items()):
        key = x//2, z//2, material
        dst = site.chunks[key]
        base, solid, decor = offsets[key]
        for name, stride in (('p', 3), ('n', 3), ('uv', 2), ('colors', 4)):
            values = getattr(src, name)
            start = base*stride
            assert values == getattr(dst, name)[start:start+len(values)], (key, name)
        for start, a, b in ((solid, src.solid, dst.solid), (decor, src.decor, dst.decor)):
            assert all(base+v == b[start+j] for j, v in enumerate(a)), key
        offsets[key] = base+len(src.p)//3, solid+len(src.solid), decor+len(src.decor)
    assert set(offsets) == set(site.chunks)
    for key, b in site.chunks.items():
        assert offsets[key] == (len(b.p)//3, len(b.solid), len(b.decor)), key
    assert snapshot(raw)[1:] == snapshot(site)[1:]
    return len(raw.chunks)


def mesh_check(site):
    # Match World.gd's KFP3 contract, KilnCore::surface, and Collision::add.
    assert 0 < len(site.chunks) <= 65536
    triangles = 0
    payload = 0
    seen = set()
    for key, batch in site.chunks.items():
        assert key[2] in MATERIALS, key
        n = len(batch.p)//3
        assert 3 <= n < 2**31
        for values, size in ((batch.p, 3), (batch.n, 3), (batch.uv, 2), (batch.colors, 4)):
            assert len(values) == n*size and all(map(isfinite, values)), key
        assert len(batch.solid)+len(batch.decor) >= 3
        payload += 48*n + 4*(len(batch.solid)+len(batch.decor))
        for indices in (batch.solid, batch.decor):
            assert not len(indices)%3 and len(indices) < 2**31
            if not indices: continue
            assert 0 <= min(indices) <= max(indices) < n, key
            for i, j, k in zip(*[iter(indices)]*3):
                # Restore conventional winding for the normal test.
                tri = tuple(tuple(batch.p[3*m:3*m+3]) for m in (i, k, j))
                normal = cross(sub(tri[1], tri[0]), sub(tri[2], tri[0]))
                assert dot(normal, normal) > 1e-17, ('degenerate', key, tri)
                for m in (i, j, k):
                    assert dot(normal, batch.n[3*m:3*m+3]) > 0, ('normal', key, tri)
                face = tuple(sorted(tri)), tuple(batch.n[3*i:3*i+3])
                assert face not in seen, ('duplicate', key, tri)
                seen.add(face)
                triangles += 1
    return triangles, payload


def packed_check(site, seed, path):
    """Read an optional actual export, including metadata, lengths and every byte."""
    with path.open('rb') as file:
        def u32():
            return struct.unpack('<I', file.read(4))[0]

        assert file.read(4) == b'KFP3'
        n = u32()
        assert 2 <= n <= 8*1024**2
        metadata = json.loads(file.read(n))
        pads = [['Estuary/'+p[0], *p[1:]] for p in site.pads]
        assert metadata == dict(seed=seed, labels=site.labels, lights=site.lights, pads=pads,
                                tests=site.tests, views=site.views)
        assert u32() == len(site.chunks)
        for (_, _, mat), b in sorted(site.chunks.items()):
            size = u32()
            assert 1 <= size <= 128 and file.read(size).decode() == mat
            assert (u32(), u32(), u32()) == (len(b.p)//3, len(b.solid)+len(b.decor), len(b.solid))
            for data in (b.p, b.n, b.uv, b.colors, b.solid, b.decor):
                assert file.read(len(data)*4) == data.tobytes()
        assert not file.read(1), 'unexpected bytes after final batch'


def pad_checks(site, pads=PADS, width=1000):
    assert [(p[0], *p[2:6]) for p in site.pads] == pads
    for i, (name, x, y, z, heading) in enumerate(pads):
        assert heading % 90 == 0
        for other in pads[:i]:
            assert dist((x, z), (other[1], other[3]))*652/width > 34
        yield (name+' support', x, y, z, x, y-.12, z, 0., False)
        yield (name+' body', x, y+.008, z, x, y+1.458, z, .073, True)
        # Any quarter-turn leaves the four motor positions unchanged.
        for base in (.215, .225, .235):
            arm = base/sqrt(8)
            for a in (x-arm, x+arm):
                for b in (z-arm, z+arm):
                    yield (name+' motor', a, y, b, a, y+1.45, b, 5.2*.0127, True)
    for name, x, y, z, a, b, c, fov in site.views:
        assert 35 <= fov <= 115
        p = (x, y, z)
        yield (name+' view', *p, *add(p, mul(norm(sub((a, b, c), p)), 10)), .18, True)


def _arc(name, point, turn_radius, clearance, segments=16):
    # A chord falls short of its arc by at most the sagitta. Inflating every
    # capsule by this amount encloses the entire turn between the samples.
    step = pi/(2*segments)
    r = clearance+turn_radius*(1-cos(step/2))
    for j in range(segments):
        yield (name, *point(step*j), *point(step*(j+1)), r, True)


def circuit():
    """A closed 1,539.9 m circuit that changes direction in each district."""
    for i in range(4):
        f = estuary.Frame(None, i, 0, 0).at(-200, 0)
        yield ('straight', *f.p(0, 6.5, 165), *f.p(0, 6.5, -165), 4.8, True)
        yield from _arc('35 m turn', lambda t: f.p(35-35*cos(t), 6.5, -165-35*sin(t)), 35, 4.8)


def dives():
    for i in range(4):
        f = estuary.Frame(None, i, 0, 0).at(-335, 335)
        yield ('shaft', *f.p(0, 158, 0), *f.p(0, 18.5, 0), 3., True)
        yield from _arc('pullout', lambda t: f.p(0, 18.5-12*sin(t), -12+12*cos(t)), 12, 3.)
        yield ('low exit', *f.p(0, 6.5, -12), *f.p(0, 6.5, -109), 3., True)


def seams():
    # Use independent world coordinates for the six axial corridors. Probe
    # every metre near a join, then sweep the entire line with no sampling gap.
    for x in (-200, 0, 200):
        for swap in (False, True):
            def point(t, h):
                return (t, h, x) if swap else (x, h, t)
            yield ('fast join', *point(-430, 6.5), *point(430, 6.5), 4.8, True)
            for t in range(-52, 53):
                surface = -2.4 if x == 0 else 0.
                yield ('join support', *point(t, surface+.04), *point(t, surface-.04), .001, False)
            if x:
                for t in (-100, -55, 0, 55, 100):
                    yield ('crossbar', *point(t, 6.5), *point(t, 18), .05, False)


def density(lines, verbose, half_width=500):
    """A reverse run or a subset of a parallel run cannot count twice."""
    previous = []
    assert len({route.name for route in lines}) == len(lines)
    for name, stations, radius, (anchor, stop) in lines:
        start, entry, exit_point, end = stations
        assert all(max(abs(x), abs(z)) <= half_width-radius and 0 < y <= 183-radius for x, y, z in stations)
        assert radius >= 1. and min(dist(start, entry), dist(exit_point, end)) >= 25., name
        assert dist(entry, exit_point) >= 20., name
        assert abs(dist(entry, anchor)+dist(anchor, exit_point)-dist(entry, exit_point)) < .001
        assert 0 < dist(anchor, stop) < 16 and stop[1] > anchor[1]
        direction = norm(sub(exit_point, entry))
        for old_name, old_direction, p, q in previous:
            if abs(dot(direction, old_direction)) < .99: continue
            lo, hi = sorted(dot(sub(v, entry), direction) for v in (p, q))
            lateral = cross(sub(p, entry), direction)
            if dot(lateral, lateral) < 25 and lo < dist(entry, exit_point) and hi > 0:
                raise AssertionError(('overlapping lanes', name, old_name))
        previous.append((name, direction, entry, exit_point))
        if verbose:
            print(f'{name:18}  {dist(start, entry):3g} m in   {dist(entry, exit_point):3g} m gap   '
                  f'{dist(exit_point, end):3g} m out   r {radius:.2f} m   {entry} -> {exit_point}')
        for a, b in zip(stations, stations[1:]):
            yield (name, *a, *b, radius, True)
        yield (name+' obstacle', *anchor, *stop, .09, False)


def verify(seed, packed=None, verbose=False):
    start = perf_counter()
    site = make(seed)
    elapsed = (perf_counter()-start)*1000
    assert snapshot(site) == snapshot(make(seed)), 'seed did not repeat'
    if packed: packed_check(site, seed, packed)
    before = grouping(site, seed)
    triangles, payload = mesh_check(site)
    assert len({p[0] for p in site.tests}) == len(site.tests)
    assert len({p[0] for p in site.views}) == len(site.views)
    grid, _, solids, _ = index(site, validate=False)
    loop = list(circuit())
    for a, b in zip(loop, loop[1:]+loop[:1]):
        assert dist(a[4:7], b[1:4]) < 1e-8, 'broken circuit'
    lines = list(estuary.lines())
    assert len(lines) >= 38
    probes = [*site.tests, *pad_checks(site), *loop, *dives(), *seams(), *density(lines, verbose)]
    check(grid, probes)
    print(f'PASS Estuary seed {seed}, {len(lines)} lines in 1 square km, {len(lines)} lines per square km, '
          f'{len(probes)*2} sweeps, {triangles} faces, {solids} solid, {before} -> {len(site.chunks)} batches, '
          f'{payload} geometry bytes, generation {elapsed:.1f} ms')


def profile(seed):
    """Measure the Python generator only. Keep allocation tracing out of timings."""
    from statistics import median
    import gc
    import tracemalloc

    times = []
    for _ in range(9):
        gc.collect()
        start = perf_counter()
        site = make(seed)
        times.append(1000*(perf_counter()-start))
        del site
    gc.collect()
    tracemalloc.start()
    site = make(seed)
    retained, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f'Python generation median {median(times):.1f} ms over {len(times)} runs, '
          f'allocated {retained} bytes, peak {peak} bytes in a separate traced run.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=198604)
    parser.add_argument('--packed', type=Path, help='Compare with an existing registered Estuary.site export')
    parser.add_argument('--verbose', action='store_true', help='Print the entry, exit and clearance for each line')
    parser.add_argument('--profile', action='store_true', help='Measure Python generation and allocations')
    args = parser.parse_args()
    verify(args.seed, args.packed, args.verbose)
    if args.profile:
        profile(args.seed)
