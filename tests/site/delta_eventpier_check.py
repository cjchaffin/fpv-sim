"""Grandstand parcel checks. Run python -B tests/site/delta_eventpier_check.py."""
from math import cos, dist, pi, sin, sqrt
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'tools/site')]

import delta_eventpier
from estuary import Frame, _group
from estuary_check import check, index, mesh_check, snapshot
from mesh import add, cross, dot, mul, norm, sub
from works import Works

VIEWS = (
    ((200, 14, 881), (200, 31, 748)),
    ((493, 119, 912), (328, 13, 737)),
    ((815, 23, 969), (780, 38, 810)),
)


def make(seed):
    site = Works()
    delta_eventpier.build(Frame(site, 2, 0, 0), seed)
    _group(site)
    return site


def parcels(site):
    """Check real vertices and broad-phase clearance, independently of Frame."""
    def parcel(x, y, z):
        if -540 <= x <= 540 and 600 <= z <= 980:
            return 'main'
        if 600 <= x <= 980 and 600 <= z <= 980:
            return 'island'
        raise AssertionError(('out of bounds', x, y, z))

    assert not (site.views or site.tests or site.pads or site.lights)
    assert len(site.labels) <= 12
    for x, y, z, *_ in site.labels:
        parcel(-x, y, -z)
    overhead = {-200: [], 200: []}
    for key, batch in site.chunks.items():
        assert key[2] != 'water'
        coords = [(-x, y, -z) for x, y, z in zip(*[iter(batch.p)]*3)]
        names = [parcel(*v) for v in coords]
        for group in (batch.solid, batch.decor):
            for i, j, k in zip(*[iter(group)]*3):
                assert names[i] == names[j] == names[k]
                if names[i] == 'island':
                    continue
                xs, ys, zs = zip(coords[i], coords[j], coords[k])
                left, right = min(xs), max(xs)
                # No triangle, even a long one, can cut across the canal.
                assert left >= 18 or right <= -18 or min(ys) > 14
                for x in (-200, 200):
                    if max(zs) >= 845 and right >= x-40 and left <= x+40:
                        assert max(ys) <= 0, ('obstructed turn', x, xs, ys, zs)
                    if right < x-10 or left > x+10:
                        continue
                    assert max(ys) < 6.5 or min(ys) > 6.5, ('narrow approach', x, xs, ys, zs)
                    if min(ys) > 6.5 and left <= x <= right:
                        overhead[x].extend(zs)
    # Timing markers in the stock approach must match the physical spans.
    assert [(min(z), max(z)) for z in overhead.values()] == [(720, 756), (732, 764)]


def routes(lines):
    """Estuary's line-density contract extended to a 2 km square."""
    assert 25 <= len(lines) <= 38
    assert len({r.name for r in lines}) == len(lines)
    previous = []
    for name, points, radius, (anchor, stop) in lines:
        a, entry, exit_point, b = points
        assert name.startswith('Pier ')
        assert all(max(abs(x), abs(z)) <= 1000-radius and 0 < y <= 183-radius
                   for x, y, z in points), name
        assert radius >= 1 and min(dist(a, entry), dist(exit_point, b)) >= 25, name
        length = dist(entry, exit_point)
        assert length >= 20, name
        assert abs(dist(entry, anchor)+dist(anchor, exit_point)-length) < .001, name
        assert 0 < dist(anchor, stop) < 16 and stop[1] > anchor[1], name
        assert anchor[::2] == stop[::2]
        direction = norm(sub(exit_point, entry))
        for other, axis, p, q in previous:
            if abs(dot(direction, axis)) < .99:
                continue
            lo, hi = sorted(dot(sub(v, entry), direction) for v in (p, q))
            lateral = cross(sub(p, entry), direction)
            assert dot(lateral, lateral) >= 25 or lo >= length or hi <= 0, (name, other)
        previous.append((name, direction, entry, exit_point))
        for u, v in zip(points, points[1:]):
            yield name, *u, *v, radius, True
        yield name+' overhead', *anchor, *stop, .09, False


def layout():
    # Input is local. Spell out the 180-degree rotation, including launch.
    def probe(name, a, b, radius, clear=True):
        x, y, z = a
        u, v, w = b
        return name, -x, y, -z, -u, v, -w, radius, clear

    for x in (-200, 200):
        yield probe('through lane', (x, 6.5, 560), (x, 6.5, 984), 5.5)
        for u in (x-12.98, x, x+12.98):
            for z in range(600, 971):
                yield probe('road surface', (u, .025, z), (u, -.025, z), .001, False)
    for x in (-17.98, 0, 17.98):
        yield probe('canal', (x, 0, 560), (x, 0, 1000), 2)
    # A chord enlarged by its sagitta conservatively encloses each bend.
    for side in (-1, 1):
        def point(t):
            return side*(165+35*cos(t)), 6.5, 917+35*sin(t)
        step = pi/32
        for i in range(16):
            yield probe('rear bend', point(i*step), point((i+1)*step), 5.5+35*(1-cos(step/2)))
    yield probe('rear straight', (-165, 6.5, 952), (165, 6.5, 952), 5.5)
    yield probe('pad support', (200, .072, 900), (200, -.048, 900), .001, False)
    yield probe('body', (200, .08, 900), (200, 1.53, 900), .073)
    for base in (.215, .225, .235, .242):
        d = base/sqrt(8)
        for x in (200-d, 200+d):
            for z in (900-d, 900+d):
                yield probe('5.2 inch rotor', (x, .072, z), (x, 1.522, z), 5.2*.0127)
    yield probe('departure', (200, .75, 900), (200, 6.5, 835), .66)
    for a, b in VIEWS:
        yield probe('camera', a, add(a, mul(norm(sub(b, a)), 10)), .18)
    for name, a, b in (
        ('span deck', (200, 15.5, 715), (200, 15.5, 778)),
        ('timing tower core', (-248, 7, 712), (-248, 7, 766)),
        ('stadium seats', (374, 11, 626), (374, 11, 704)),
        ('lookout mast', (-110, 6, 838), (-82, 6, 838)),
        ('regatta pier wall', (791, -1, 709), (791, -1, 699)),
        ('sailboat mast', (751, 12, 744), (759, 12, 744)),
        ('island floor', (903, 2, 699), (903, -.3, 699)),
    ):
        yield probe(name, a, b, .11, False)


def verify(seed):
    site = make(seed)
    assert snapshot(site) == snapshot(make(seed)), 'seed did not repeat'
    faces, size = mesh_check(site)
    assert 35000 <= faces <= 65000 and len(site.chunks) <= 170
    parcels(site)
    grid, _, solids, _ = index(site, validate=False)
    lines = list(delta_eventpier.lines(Frame(None, 2, 0, 0)))
    probes = [*routes(lines), *layout()]
    check(grid, probes)
    print(f'PASS event pier seed {seed}, {len(lines)} lines, {len(probes)*2} sweeps, '
          f'{faces} faces, {solids} solid, {len(site.chunks)} batches, {size} geometry bytes')


if __name__ == '__main__':
    for number in (198604, 42):
        verify(number)
