"""Drydock geometry and two-way capsule checks. No game, pilot or map export."""
import argparse
from math import dist, isfinite

from estuary_check import Works, estuary, snapshot, mesh_check, check, index
from mesh import add, sub, mul, norm, dot, cross
import delta_drydock as dock


def _scene(seed):
    site = Works()
    dock.build(estuary.Frame(site, 0, 0, 0), seed)
    assert not any((site.pads, site.tests, site.lights, site.views))
    assert len(site.labels) <= 12
    return site


def _horizontal_cut(triangle, x):
    """Z extent of the triangle's intersection with a line of constant X."""
    values = []
    for j, (left, _, start) in enumerate(triangle):
        right, _, end = triangle[j-1]
        if left == x:
            values.append(start)
        if min(left, right) < x < max(left, right):
            values.append(start+(end-start)*(x-left)/(right-left))
    if values:
        return min(values), max(values)


def _reservations(site):
    """Check entire triangle bounds, including decorative faces and vertical spans."""
    sections = {(axis+offset): [] for axis in (-200, 200) for offset in (-10, 0, 10)}
    for (_, _, material), batch in site.chunks.items():
        for indices in (batch.solid, batch.decor):
            for tri in zip(*[iter(indices)]*3):
                points = [batch.p[3*v:3*v+3] for v in tri]
                xs, ys, zs = zip(*points)
                x, y, z = min(xs), min(ys), min(zs)
                u, v, w = max(xs), max(ys), max(zs)
                assert 600 <= z <= w <= 980, ('Z limits', points)
                assert -540 <= x <= u <= 540 or 600 <= x <= u <= 980, ('parcels', points)
                assert u <= -18 or x >= 18 or y > 14, ('shipping', points)
                for axis in (-200, 200):
                    if y <= 6.5 <= v:
                        assert u <= axis-10 or x >= axis+10, ('road width', points)
                    if w >= 845 and v > 0:
                        assert u <= axis-40 or x >= axis+40, ('turn or pad', points)
                if indices is batch.solid and y == v == 0 and material in ('asphalt', 'floor'):
                    for column, spans in sections.items():
                        cut = _horizontal_cut(points, column)
                        if cut:
                            spans.append(cut)
    for x, spans in sections.items():
        end = 600
        for a, b in sorted(spans):
            assert a <= end+.0001, ('deck gap', x, end, a)
            end = max(end, b)
        assert end >= 970, ('short deck', x, end)


def _density(routes):
    """Apply Estuary line criteria at the expanded 1,000 m world half-width."""
    assert 25 <= len(routes) <= 38
    assert len({r.name for r in routes}) == len(routes)
    seen = []
    for name, points, radius, (anchor, stop) in routes:
        assert name.startswith('Drydock '), name
        start, entry, exit_at, end = points
        assert all(map(isfinite, (*anchor, *stop, radius)))
        assert all(max(abs(x), abs(z)) <= 1000-radius and 0 < y <= 183-radius
                   for x, y, z in points), name
        length = dist(entry, exit_at)
        assert radius >= 1 and min(dist(start, entry), dist(end, exit_at)) >= 25, name
        assert length >= 20, name
        assert abs(dist(entry, anchor)+dist(anchor, exit_at)-length) < .001, name
        assert 0 < dist(anchor, stop) < 16 and stop[1] > anchor[1], name
        assert stop[::2] == anchor[::2], ('off-axis contact', name)
        direction = norm(sub(exit_at, entry))
        for previous, axis, a, b in seen:
            if abs(dot(direction, axis)) < .99:
                continue
            lo, hi = sorted(dot(sub(p, entry), direction) for p in (a, b))
            delta = cross(sub(a, entry), direction)
            assert not (dot(delta, delta) < 25 and lo < length and hi > 0), (previous, name)
        seen.append((name, direction, entry, exit_at))
        for a, b in zip(points, points[1:]):
            yield (name, *a, *b, radius, True)
        yield (name+' straight', *start, *end, radius, True)
        yield (name+' overhead', *anchor, *stop, .09, False)


def _approach():
    for x in (-200, 200):
        yield ('road tube', x, 6.5, 560, x, 6.5, 984, 5.5, True)
        for offset in (-9, 9):
            yield ('road shoulder', x+offset, 6.5, 560, x+offset, 6.5, 984, .96, True)
        for z in (600.01, 729, 845, 900, 970):
            yield ('road bearing', x, .18, z, x, -.12, z, 0., False)
        yield ('pad envelope', x, .08, 900, x, 9, 900, .073, True)
    yield ('launch', 200, .75, 900, 200, 6.5, 805, .66, True)
    for z in (782, 750, 718):
        yield ('propeller cradle', 200, 6.5, z, 200, 18, z, .13, False)
    for x in (-17, 0, 17):
        yield ('shipping height', x, 13, 560, x, 13, 1000, .98, True)
    # Hit all four raised fairlead caps, the cable leaving each roller and its
    # shore anchor. The overflight above the fixtures must remain open.
    for side, shore in ((-1, 715), (1, 856)):
        for z, dx in ((696, 23), (807, 25)):
            x = 787+side*dx
            yield ('fairlead cap', x, 7, z, x, 6.16, z, .04, False)
            u = x+.2*(shore-x)
            yield ('mooring cable', u, 5.2, z+2.4, u, 4.43, z+2.4, .04, False)
            yield ('shore anchor', shore, 3, z+12, shore, 1.6, z+12, .04, False)
            yield ('fairlead clearance', x-6, 7.6, z, x+6, 7.6, z, .66, True)
    for origin, target in (((181, 24, 868), (220, 39, 750)),
                           ((481, 83, 592), (351, 36, 778)),
                           ((830, 62, 631), (784, 19, 782))):
        nose = add(origin, mul(norm(sub(target, origin)), 10))
        yield ('view', *origin, *nose, .18, True)


def verify(seed):
    site = _scene(seed)
    assert snapshot(site) == snapshot(_scene(seed)), ('non-repeating seed', seed)
    _reservations(site)
    routes = list(dock.lines(estuary.Frame(None, 0, 0, 0)))
    assert routes == list(dock.lines(estuary.Frame(site, 0, 0, 0)))
    estuary._group(site)
    faces, payload = mesh_check(site)
    assert 35000 <= faces <= 65000 and len(site.chunks) <= 170, (faces, len(site.chunks))
    grid, _, solids, _ = index(site, validate=False)
    probes = [*_density(routes), *_approach()]
    check(grid, probes)
    print(f'PASS Drydock seed {seed}, {len(routes)} lines, {len(probes)*2} sweeps, '
          f'{faces} faces, {solids} solid, {len(site.chunks)} batches, {payload} geometry bytes')
    return {k: (b.p, b.n, b.uv, b.solid, b.decor) for k, b in site.chunks.items()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, action='append', help='default 198604 and 42')
    options = parser.parse_args()
    baseline = None
    for seed in options.seed or (198604, 42):
        result = verify(seed)
        if baseline is None:
            baseline = result
        assert result == baseline, (seed, 'only cargo colors may vary')
