"""CPU-only Longshore Gardens geometry checks. Run with python -B."""
from math import cos, pi, sin, sqrt
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'tools/site')]

import sound_gardens
from estuary import Frame, _group
from estuary_check import check, density, index, mesh_check, snapshot
from mesh import add, mul, norm, sub
from works import Works

VIEWS = (
    ((200, 16, 1666), (200, 48, 1490)),
    ((923, 135, 1475), (721, 64, 1280)),
    ((-1212, 38, 1135), (-1231, 33, 1294)),
    ((-818, 66, 1655), (-755, 24, 1467)),
    ((-200, 25, 1163), (-200, 58, 1360)),
    ((861, 82, 1428), (724, 67, 1285)),
    ((-795, 21, 1607), (-753, 12, 1453)),
    ((-1648, 86, 1460), (-1736, 53, 1287)),
)
GATES = {-200: (1336, 1384, 16), 200: (1458, 1522, 15.5)}


def make(seed):
    site = Works()
    sound_gardens.build(Frame(site, 2, 0, 0), seed)
    _group(site)
    return site


def bounds(site):
    """Inspect all triangles, including decorations. Rotate back independently."""
    def inside(x, y, z):
        assert -1970 <= x <= 970 and 1090 <= z <= 1970, ('parcel', x, y, z)
        assert -12 < y < 183, ('height', x, y, z)

    assert not (site.tests or site.views or site.pads or site.lights)
    assert len(site.labels) <= 30
    for x, y, z, *_ in site.labels:
        inside(-x, y, -z)
    above = {x: [] for x in GATES}
    for key, b in site.chunks.items():
        assert key[2] != 'water'
        pts = [(-x, y, -z) for x, y, z in zip(*[iter(b.p)]*3)]
        for p in pts:
            inside(*p)
        for indices in (b.solid, b.decor):
            for i, j, k in zip(*[iter(indices)]*3):
                xs, ys, zs = zip(pts[i], pts[j], pts[k])
                west, east = min(xs), max(xs)
                if east < -250 or west > 250:
                    continue
                if east >= -20 and west <= 20:
                    assert min(ys) > 16, ('shipping', xs, ys, zs)
                if max(zs) >= 1890:
                    assert max(ys) <= 0, ('rear turn', xs, ys, zs)
                for x in GATES:
                    if max(zs) >= 1770 and east >= x-50 and west <= x+50:
                        assert max(ys) <= 0, ('launch', xs, ys, zs)
                    if east < x-10 or west > x+10:
                        continue
                    assert max(ys) < 6.5 or min(ys) > 6.5, ('road width', xs, ys, zs)
                    if west <= x <= east and min(ys) > 6.5:
                        above[x].append((min(zs), max(zs), min(ys)))
    for x, extent in GATES.items():
        near, far, low = zip(*above[x])
        assert (min(near), max(far), min(low)) == extent, ('landmark', x, min(near), max(far), min(low))


def probes():
    # All coordinates are local, with positive Z pointing out towards the sea.
    def path(name, a, b, radius, clear=True):
        x, y, z = a
        u, v, w = b
        return name, -x, y, -z, -u, v, -w, radius, clear

    for x, (near, far, ceiling) in GATES.items():
        yield path('straight', (x, 6.5, 1080), (x, 6.5, 1980), 5.5)
        for offset in (-12.99, 0, 12.99):
            for z in range(1090, 1971):
                yield path('support', (x+offset, .04, z), (x+offset, -.04, z), .001, False)
        for z in range(near+1, far, 4):
            yield path('ceiling below', (x, 6.5, z), (x, ceiling-.1, z), .04)
            yield path('ceiling contact', (x, 6.5, z), (x, ceiling+.1, z), .04, False)
    yield path('shipping lane', (0, 6.5, 1090), (0, 6.5, 1970), 5.5)
    for x in (-19.95, 19.95):
        yield path('canal waterline', (x, -2.4, 1090), (x, -2.4, 1970), .01)
    yield path('central bridge', (0, 6.5, 1609), (0, 21, 1609), .09, False)
    # A 35 m turn at each end joins the roads. Cover each curved segment by
    # adding the arc's sagitta to the chord's swept radius.
    step = pi/32
    for s in (-1, 1):
        def arc(t):
            return s*(165+35*cos(t)), 6.5, 1900+35*sin(t)
        for i in range(16):
            yield path('brake turn', arc(i*step), arc((i+1)*step), 5.5+35*(1-cos(step*.5)))
    yield path('rear circuit', (-165, 6.5, 1935), (165, 6.5, 1935), 5.5)
    yield path('pad', (200, .072, 1900), (200, -.048, 1900), .001, False)
    yield path('body', (200, .08, 1900), (200, 1.53, 1900), .073)
    for base in (.215, .225, .235, .242):
        arm = base/sqrt(8)
        for x in (200-arm, 200+arm):
            for z in (1900-arm, 1900+arm):
                yield path('rotor', (x, .072, z), (x, 1.522, z), 5.2*.0127)
    yield path('takeoff', (200, .75, 1900), (200, 6.5, 1800), .66)
    for a, b in VIEWS:
        yield path('view', a, add(a, mul(norm(sub(b, a)), 10)), .18)
    for x in (-200, 200):
        for side in (-1, 1):
            yield path('road shoulder', (x+side*10, 6.5, 1080), (x+side*10, 6.5, 1980), .15)
    for x, z in ((-1848, 1320), (-1726, 1804), (-1131, 1805), (-853, 1430),
                 (-652, 1200), (-891, 1782), (724, 1230), (822, 1568), (750, 1814)):
        yield path('island floor', (x, .05, z), (x, -.05, z), .001, False)
    for x in (-1474, -991, -505, 0, 489):
        yield path('inlet', (x, 1.9, 1100), (x, 1.9, 1950), 2.5)
    for name, p, q in (
        ('pier footing', (216, 1, 1513), (242, 1, 1513)),
        ('glasshouse rib', (-1231, 81, 1283), (-1231, 98, 1283)),
        ('survey pontoon', (-1801, 6, 1541), (-1801, -1, 1541)),
        ('market raft', (-910, 3, 1200), (-910, -2, 1200)),
        ('observatory lens', (-1736, 50, 1287), (-1736, 80, 1287)),
        ('garden backing', (-1210, 3, 1810), (-1210, -1, 1810)),
        ('gallery deck', (724, 20, 1197), (724, 5, 1197)),
        ('sampling kite', (731, 65, 1819), (731, 82, 1819)),
    ):
        yield path(name, p, q, .09, False)


def verify(seed):
    site = make(seed)
    assert snapshot(site) == snapshot(make(seed)), 'seed did not repeat'
    faces, size = mesh_check(site)
    assert 110000 <= faces <= 175000 and len(site.chunks) <= 550
    bounds(site)
    lines = list(sound_gardens.lines(Frame(None, 2, 0, 0)))
    assert len(lines) >= 110 and all(r.name.startswith('Garden / ') for r in lines)
    grid, _, solids, _ = index(site, validate=False)
    checks = [*density(lines, False, half_width=2000), *probes()]
    # Include a further 15 cm of clearance along each complete chord to
    # reveal plants that just graze a neighbouring aisle at their tallest.
    for name, points, radius, (p, q) in lines:
        checks.append((name, *points[0], *points[-1], radius+.15, True))
        checks.append((name+' tip', *p, *q, .13, False))
    check(grid, checks)
    print(f'PASS Gardens {seed}, {len(lines)} lines, {len(checks)*2} sweeps, '
          f'{faces} faces, {solids} solid, {len(site.chunks)} batches, {size} geometry bytes')


if __name__ == '__main__':
    # Seed zero puts tall foliage directly below the observatory balcony.
    for n in (198604, 42, 0):
        verify(n)
