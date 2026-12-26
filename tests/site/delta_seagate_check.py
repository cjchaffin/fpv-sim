"""Offline geometry regression for the western district. Python 3.10+."""
from math import cos, dist, pi, sin, sqrt
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'tools/site')]

import delta_seagate
import estuary
from estuary_check import mesh_check
from example_bay_check import check, index, snapshot
from mesh import add, cross, dot, mul, norm, sub
from works import Works


def make(seed):
    site = Works()
    assert delta_seagate.build(estuary.Frame(site, 1, 0, 0), seed) is None
    estuary._group(site)
    return site


def west(x, y, z):
    # Independent of Frame.p, including the sign of the turn.
    return -z, y, x


def parcels(site):
    """Conservative triangle bounds also catch a visual intrusion without collision."""
    assert not (site.views or site.tests or site.pads or site.lights)
    assert len(site.labels) <= 12
    for b in site.chunks.values():
        for indices in (b.solid, b.decor):
            for face in zip(*[iter(indices)]*3):
                x, y, z = zip(*((b.p[3*i+2], b.p[3*i+1], -b.p[3*i]) for i in face))
                assert 600 <= min(z) <= max(z) <= 980, z
                assert -540 <= min(x) <= max(x) <= 540 or 600 <= min(x) <= max(x) <= 980, x
                assert estuary.TIDE-1 <= min(y) and max(y) <= 183, y
                if min(x) <= 18 and max(x) >= -18:
                    assert min(y) > 14, ('shipping', x, y, z)
                for lane in (-200, 200):
                    if max(y) > 0 and max(z) >= 845:
                        assert min(x) > lane+40 or max(x) < lane-40, ('turn', x, y, z)
                    if min(y) <= 6.5 <= max(y):
                        assert min(x) > lane+10 or max(x) < lane-10, ('fast', x, y, z)


def deck(site):
    """Prove the full 26 m strip stays supported even between point probes."""
    panels = []
    for (_, _, material), batch in site.chunks.items():
        if material != 'floor':
            continue
        assert len(batch.solid) % 6 == 0
        for i, j, k, a, b, c in zip(*[iter(batch.solid)]*6):
            # Two triangles meeting along the diagonal of an axis-aligned panel.
            assert i == a and j == c
            points = [(batch.p[3*u+2], batch.p[3*u+1], -batch.p[3*u]) for u in (i, k, j, b)]
            x, y, z = map(set, zip(*points))
            assert len(set(points)) == 4 and y == {0.} and len(x) == len(z) == 2
            assert points[0][0] != points[2][0] and points[0][2] != points[2][2]
            panels.append((min(x), max(x), min(z), max(z)))
    for lane in (-200, 200):
        edge = 600
        for start, end in sorted((u, v) for a, b, u, v in panels if a <= lane-13 and b >= lane+13):
            assert start <= edge, ('deck gap', lane, edge, start)
            edge = max(edge, end)
        assert edge >= 970, ('short deck', lane, edge)


def density(routes):
    """Apply Estuary's line density criteria in the outer 2 km footprint."""
    assert 25 <= len(routes) <= 38
    assert len({r.name for r in routes}) == len(routes)
    previous = []
    for name, points, radius, (anchor, stop) in routes:
        a, b, c, d = points
        assert name.startswith('Sea ') and radius >= 1, name
        assert all(max(abs(x), abs(z)) <= 1000-radius and 0 < y <= 183-radius for x, y, z in points)
        assert min(dist(a, b), dist(c, d)) >= 25 and dist(b, c) >= 20, name
        assert abs(dist(b, anchor)+dist(anchor, c)-dist(b, c)) < .001, name
        assert anchor[::2] == stop[::2] and 0 < stop[1]-anchor[1] < 16, name
        direction = norm(sub(c, b))
        for other, v, p, q in previous:
            if abs(dot(direction, v)) < .99:
                continue
            lo, hi = sorted(dot(sub(u, b), direction) for u in (p, q))
            offset = cross(sub(p, b), direction)
            assert dot(offset, offset) >= 25 or lo >= dist(b, c) or hi <= 0, (name, other)
        previous.append((name, direction, b, c))
        for p, q in zip(points, points[1:]):
            yield name, *p, *q, radius, True
        yield name+' ceiling', *anchor, *stop, .09, False


def access():
    for x in (-200, 200):
        # Overlapping lateral sweeps cover +/-10 m at Y=6.5.
        for u in (x-4.5, x, x+4.5):
            yield 'fast', *west(u, 6.5, 560), *west(u, 6.5, 984), 5.5, True
        for u in (x-13, x, x+13):
            for z in range(600, 971):
                yield 'deck', *west(u, .05, z), *west(u, -.05, z), 0, False
        # Both 34 m radius turns. Inflating by the sagitta covers the arcs.
        dt = pi/32
        for i in range(64):
            def point(t):
                return west(x+34*cos(t), 6.5, 900+34*sin(t))
            yield 'turn', *point(i*dt), *point((i+1)*dt), 5.5+34*(1-cos(dt/2)), True
    for x in (-12, 0, 12):
        yield 'shipping', *west(x, 6.5, 560), *west(x, 6.5, 1000), 5.5, True
    yield 'pad support', *west(200, .072, 900), *west(200, -.048, 900), 0., False
    yield 'pad hull', *west(200, .08, 900), *west(200, 1.53, 900), .073, True
    for base in (.215, .225, .235, .242):
        arm = base/sqrt(8)
        for x in (200-arm, 200+arm):
            for z in (900-arm, 900+arm):
                yield 'pad rotor', *west(x, .072, z), *west(x, 1.522, z), .06604, True
    # The surrounding water is supplied by the integrator. Check actual walls
    # below the coping on each side of the channel and both island shores.
    for x in (-28, 28, 620, 764, 816, 960):
        yield 'quay', *west(x-1, -2.35, 835), *west(x+1, -2.35, 835), .01, False
    for camera, target in (((220, 21, 873), (200, 42, 750)),
                           ((-95, 66, 614), (-252, 25, 744)),
                           ((907, 94, 612), (774, 49, 798))):
        a, b = west(*camera), west(*target)
        yield 'camera', *a, *add(a, mul(norm(sub(b, a)), 10)), .18, True


def verify(seed):
    site = make(seed)
    assert snapshot(site) == snapshot(make(seed)), 'unstable seed'
    assert len(site.chunks) <= 170, len(site.chunks)
    triangles, size = mesh_check(site)
    assert 35000 <= triangles <= 65000, triangles
    parcels(site)
    deck(site)
    routes = list(delta_seagate.lines(estuary.Frame(None, 1, 0, 0)))
    grid, _, solids, _ = index(site, validate=False)
    probes = [*density(routes), *access()]
    check(grid, probes)
    print(f'PASS Sea gate {seed}, {len(routes)} lines, {2*len(probes)} sweeps, '
          f'{triangles} triangles, {solids} solid, {len(site.chunks)} batches, '
          f'{len(site.labels)} labels, {size} bytes')


if __name__ == '__main__':
    for seed in (198604, 42):
        verify(seed)
