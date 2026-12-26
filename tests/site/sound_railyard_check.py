"""Longshore geometry, route and approach regression. Python 3.10+, in memory."""
from math import cos, pi, sin, sqrt
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'tools/site')]

import sound_railyard
import estuary
from estuary_check import density, mesh_check
from example_bay_check import check, index, snapshot
from mesh import add, mul, norm, sub
from works import Works


def west(x, y, z):
    return -z, y, x


def make(seed):
    site = Works()
    assert sound_railyard.build(estuary.Frame(site, 1, 0, 0), seed) is None
    estuary._group(site)
    return site


def corridors(site):
    """Test every triangle, including decoration, against the reserved volumes."""
    assert len(site.labels) <= 30 and not (site.lights or site.pads or site.tests or site.views)
    for u, y, x, *_ in site.labels:
        assert -1970 <= x <= 970 and 1090 <= -u <= 1970 and 0 < y < 183
    for b in site.chunks.values():
        for indices in (b.solid, b.decor):
            for tri in zip(*[iter(indices)]*3):
                x, y, z = zip(*((b.p[3*i+2], b.p[3*i+1], -b.p[3*i]) for i in tri))
                assert -1970 <= min(x) and max(x) <= 970, x
                assert 1090 <= min(z) and max(z) <= 1970, z
                assert estuary.TIDE-1 <= min(y) and max(y) <= 183, y
                if min(x) <= 20 and max(x) >= -20:
                    assert min(y) > 16, ('shipping lane', x, y, z)
                for lane in (-200, 200):
                    if max(y) > 0 and max(z) >= 1770:
                        assert min(x) > lane+50 or max(x) < lane-50, ('turn', x, y, z)
                    if min(y) <= 6.5 <= max(y):
                        assert min(x) > lane+10 or max(x) < lane-10, ('road', x, y, z)


def deck(site):
    """Require joined pairs of solid triangles along the entire 26 m strip."""
    panels = []
    for (_, _, material), batch in site.chunks.items():
        if material != 'floor':
            continue
        assert len(batch.solid) % 6 == 0
        for i, j, k, a, b, c in zip(*[iter(batch.solid)]*6):
            assert i == a and j == c
            pts = [(batch.p[3*u+2], batch.p[3*u+1], -batch.p[3*u]) for u in (i, k, j, b)]
            x, y, z = map(set, zip(*pts))
            assert len(set(pts)) == 4 and y == {0.} and len(x) == len(z) == 2
            assert pts[0][0] != pts[2][0] and pts[0][2] != pts[2][2]
            panels.append((min(x), max(x), min(z), max(z)))
    for lane in (-200, 200):
        edge = 1090
        for lo, hi in sorted((u, v) for a, b, u, v in panels if a <= lane-13 and b >= lane+13):
            assert lo <= edge, ('deck gap', lane, edge, lo)
            edge = max(edge, hi)
        assert edge == 1970, ('deck end', lane, edge)


def approaches():
    for x, bridge in ((-200, 1415), (200, 1530)):
        for u in (x-4.5, x, x+4.5):
            yield 'fast', *west(u, 6.5, 1080), *west(u, 6.5, 1980), 5.5, True
        for u in (x-13, x, x+13):
            for z in range(1090, 1971, 4):
                yield 'road support', *west(u, .06, z), *west(u, -.06, z), 0., False
        yield 'headroom', *west(x, 6.5, bridge), *west(x, 13.9, bridge), .05, True
        yield 'crossing', *west(x, 6.5, bridge), *west(x, 21, bridge), .05, False
        # Sagitta inflation encloses the entire turn between samples.
        dt = pi/32
        def point(t):
            return west(x+44*cos(t), 6.5, 1860+44*sin(t))
        for i in range(64):
            yield 'turn', *point(i*dt), *point((i+1)*dt), 5.5+44*(1-cos(dt/2)), True
    for x in (-14, 0, 14):
        yield 'waterway', *west(x, 7, 1090), *west(x, 7, 1970), 6, True
    yield 'pad', *west(200, .072, 1900), *west(200, -.048, 1900), 0., False
    yield 'body', *west(200, .08, 1900), *west(200, 1.53, 1900), .073, True
    for base in (.215, .225, .235, .242):
        arm = base/sqrt(8)
        for x in (200-arm, 200+arm):
            for z in (1900-arm, 1900+arm):
                yield 'rotor', *west(x, .072, z), *west(x, 1.522, z), .06604, True
    # The integrator supplies water, so these probes must hit actual walls.
    for x, z in ((-32, 1670), (32, 1670), (945, 1170), (-1390, 1210),
                 (-1700, 1825), (-1948, 1875), (960, 1830), (-1080, 1650)):
        yield 'quay', *west(x-1, -2.35, z), *west(x+1, -2.35, z), .01, False
    for eye, target in (((229, 44, 1755), (200, 67, 1530)),
                        ((-76, 74, 1570), (-390, 23, 1452)),
                        ((-1410, 88, 1692), (-1580, 70, 1382)),
                        ((919, 66, 1585), (692, 29, 1472)),
                        ((600, 92, 1080), (715, 4, 1240)),
                        ((-527, 63, 1420), (-665, 44, 1228))):
        a, b = west(*eye), west(*target)
        yield 'view', *a, *add(a, mul(norm(sub(b, a)), 10)), .18, True


def verify(seed):
    site = make(seed)
    assert snapshot(site) == snapshot(make(seed)), 'non-repeatable mesh'
    triangles, size = mesh_check(site)
    assert 110000 <= triangles <= 175000 and len(site.chunks) <= 550
    corridors(site)
    deck(site)
    routes = list(sound_railyard.lines(estuary.Frame(None, 1, 0, 0)))
    assert len(routes) >= 110 and all(r.name.startswith('Rail ') for r in routes)
    assert all(a[::2] == b[::2] for a, b in (r.contact for r in routes))
    probes = [*density(routes, False, half_width=2000), *approaches()]
    grid, _, solids, _ = index(site, validate=False)
    check(grid, probes)
    print(f'PASS Longshore {seed}, {len(routes)} lines, {2*len(probes)} sweeps, '
          f'{triangles} faces, {solids} solid, {len(site.chunks)} batches, '
          f'{len(site.labels)} labels, {size} bytes')


if __name__ == '__main__':
    for seed in (198604, 42):
        verify(seed)
