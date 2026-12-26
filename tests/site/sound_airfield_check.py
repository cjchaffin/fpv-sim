"""Longshore Airfield in isolation. Standard library only, no generated assets."""
import argparse
from collections import defaultdict
from math import dist, floor

from estuary_check import Works, estuary, snapshot, mesh_check, check, density, index
from mesh import add, mul, sub, norm
import sound_airfield as air


def _make(seed):
    site = Works()
    air.build(estuary.Frame(site, 0, 0, 0), seed)
    assert not any((site.tests, site.pads, site.views, site.lights))
    assert len(site.labels) <= 30
    for text, axis, z in (('LONGSHORE', 200, 1540), ('LIFT 09', -200, 1380)):
        signs = [s for s in site.labels if s[3] == text]
        assert len(signs) == 2 and {s[5] for s in signs} == {0, 180}
        assert all(s[0] == axis and 14 < s[1] < 21 and abs(s[2]-z) < 45 for s in signs)
        assert min(s[2] for s in signs) < z < max(s[2] for s in signs)
    return site


def _interval(pts, x):
    """Intersect one support triangle with a line of constant X."""
    cuts = []
    for i, (a, _, u) in enumerate(pts):
        b, _, v = pts[i-1]
        if x == a:
            cuts.append(u)
        elif min(a, b) < x < max(a, b):
            cuts.append(u+(v-u)*(x-a)/(b-a))
    if cuts:
        return min(cuts), max(cuts)


def _bounds(site):
    deck_grid = defaultdict(list)
    markings = set()
    deck = {x+offset: [] for x in (-200, 200) for offset in (-13, -8, 0, 8, 13)}
    for (_, _, mat), batch in site.chunks.items():
        for indices in (batch.solid, batch.decor):
            for tri in zip(*[iter(indices)]*3):
                pts = tuple(tuple(batch.p[v*3:v*3+3]) for v in tri)
                xs, ys, zs = zip(*pts)
                x, y, z = min(xs), min(ys), min(zs)
                u, v, w = max(xs), max(ys), max(zs)
                assert -1970 <= x <= u <= 970 and 1090 <= z <= w <= 1970, ('parcel', pts)
                assert u <= -20 or x >= 20 or y > 16, ('open channel', pts)
                for axis in (-200, 200):
                    if y <= 6.5 <= v:
                        assert u <= axis-10 or x >= axis+10, ('road width', pts)
                    if v > 0 and w >= 1770:
                        assert u <= axis-50 or x >= axis+50, ('approach', pts)
                if indices is batch.decor and 0 < y <= v < .05:
                    markings.update((a, c) for a, _, c in pts)
                if indices is batch.solid and mat in ('asphalt', 'floor') and y == v == 0:
                    for i in range(floor(x/64), floor(u/64)+1):
                        for j in range(floor(z/64), floor(w/64)+1):
                            deck_grid[i, j].append(pts)
                    for column, spans in deck.items():
                        if x <= column <= u:
                            cut = _interval(pts, column)
                            if cut:
                                spans.append(cut)
    for x, z in markings:
        cuts = (_interval(p, x) for p in deck_grid[floor(x/64), floor(z/64)])
        assert any(span and span[0]-.02 <= z <= span[1]+.02 for span in cuts), ('paint off deck', x, z)
    for column, spans in deck.items():
        end = 1090
        for a, b in sorted(spans):
            assert a <= end+.0001, ('gap', column, end, a)
            end = max(end, b)
        assert end >= 1970-.0001, ('short deck', column, end)


def _probes():
    for axis, z in ((-200, 1380), (200, 1540)):
        yield ('road', axis, 6.5, 1080, axis, 6.5, 1980, 5.5, True)
        for offset in (-9, 9):
            yield ('shoulder', axis+offset, 6.5, 1080, axis+offset, 6.5, 1980, .98, True)
        yield ('headroom', axis, 6.5, z, axis, 13.99, z, .001, True)
        yield ('overhead', axis, 14, z, axis, 21, z, .08, False)
        for at in (1090.01, 1250, 1660, 1770, 1900, 1969.99):
            yield ('road bearing', axis, .2, at, axis, -.2, at, 0., False)
    yield ('pad', 200, .08, 1900, 200, 6.5, 1900, .073, True)
    yield ('takeoff', 200, .75, 1900, 200, 6.5, 1820, .66, True)
    for x in (-19, 0, 19):
        yield ('waterway', x, 15, 1090, x, 15, 1970, .98, True)
    for start, target in (((245, 29, 1718), (190, 28, 1540)),
                          ((-153, 56, 1228), (-200, 36, 1380)),
                          ((665, 32, 1427), (600, 10, 1498)),
                          ((-1804, 43, 1634), (-1762, 39, 1801)),
                          ((830, 81, 1377), (700, 27, 1231)),
                          ((740, 105, 1351), (835, 48, 1502))):
        yield ('sightline', *start, *add(start, mul(norm(sub(target, start)), 10)), .18, True)


def verify(seed):
    site = _make(seed)
    before = snapshot(site)
    frame = estuary.Frame(site, 0, 0, 0)
    paths = list(air.lines(frame))
    assert paths == list(air.lines(estuary.Frame(None, 0, 0, 0)))
    assert before == snapshot(_make(seed)), ('non-deterministic layout', seed)
    del before
    _bounds(site)
    estuary._group(site)
    faces, payload = mesh_check(site)
    assert faces <= 175000 and len(site.chunks) <= 550, (faces, len(site.chunks))
    assert len(paths) >= 126 and all(p.name.startswith('Airfield ') for p in paths)
    probes = [*density(paths, False, half_width=2000), *_probes()]
    for name, points, radius, _ in paths:
        start, a, b, end = points
        assert abs(sum((dist(start, a), dist(a, b), dist(b, end)))-dist(start, end)) < .001, name
        probes.append((name+' complete', *start, *end, radius, True))
    grid, _, solids, _ = index(site, validate=False)
    assert solids <= 111958, ('collision budget', solids)
    check(grid, probes)
    print(f'PASS Airfield seed {seed}, {len(paths)} lines, {2*len(probes)} sweeps, '
          f'{faces} faces, {solids} solid, {len(site.chunks)} batches, {payload} geometry bytes')
    return {k: (v.p, v.n, v.uv, v.solid, v.decor) for k, v in site.chunks.items()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, action='append', help='default 198604 and 42')
    args = parser.parse_args()
    baseline = None
    for seed in args.seed or (198604, 42):
        current = verify(seed)
        if baseline is None:
            baseline = current
        assert current == baseline, (seed, 'palette variation changed flyable geometry')
