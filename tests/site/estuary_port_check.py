"""Estuary working-quay collision, clearance and cost checks. Python 3.10+."""
import argparse
from collections import defaultdict
from math import floor, hypot
from unittest.mock import patch

from estuary_check import Works, estuary, snapshot, check, index, verify
import estuary_port as port

SEEDS = (198604, 42, 0, 1, 7, 99, 104729, 198605, 2147483647)


def _bounds(points):
    x, y, z = zip(*points)
    return min(x), min(y), min(z), max(x), max(y), max(z)


def _cells(box):
    for x in range(floor(box[0]/16), floor(box[3]/16)+1):
        for z in range(floor(box[2]/16), floor(box[5]/16)+1):
            yield x, z


def _reservations(site):
    """Reserve vertical columns above each existing face, including overhangs."""
    grid = defaultdict(list)
    for (_, _, mat), batch in site.chunks.items():
        for indices in (batch.solid, batch.decor):
            for tri in zip(*[iter(indices)]*3):
                box = _bounds(batch.p[3*v:3*v+3] for v in tri)
                if box[4] <= .03:  # quay, wall below it or flush pavement markings
                    continue
                for cell in _cells(box):
                    grid[cell].append((mat, box))
    return grid


def _station_bounds(seed):
    for i in range(4):
        for x, z, turn, builder, *args in port._stations(i, seed):
            station = Works()
            f = estuary.Frame(station, i, 0, 0).at(-200, 0)
            builder(f.at(x, z, turn), *args)
            name = f'{estuary.IDS[i]} {builder.__name__} at {x}, {z}'
            assert any(batch.solid for batch in station.chunks.values()), name
            points = (p for b in station.chunks.values() for p in zip(*[iter(b.p)]*3))
            yield name, _bounds(points)


def _clearance(name, box):
    x, y, z, u, v, w = box
    # Stay off both shipping lines and out of the outer high-speed turns.
    for lo, hi in ((x, u), (z, w)):
        assert max(abs(lo), abs(hi)) < 410, (name, box)
        assert hi <= -20 or lo >= 20, (name, box)
        for lane in (-200, 200):
            assert hi <= lane-12 or lo >= lane+12, (name, lane, box)
    # Conservatively protect the entire disk and a 12 m margin at each turn.
    for a in (-165, 165):
        for b in (-165, 165):
            distance = hypot(max(x-a, a-u, 0), max(z-b, b-w, 0))
            assert distance >= 47, (name, a, b, distance)
    assert y > estuary.TIDE and v < 45, (name, box)


def _overlap(grid, name, box):
    x, y, z, u, _, w = box
    # Touching the roof that supports the sawtooth monitors is intentional.
    # Reserve all space below the top of every other fixture.
    for cell in _cells(box):
        for other, (a, _, b, c, h, d) in grid[cell]:
            if h > y+.001 and a <= u and x <= c and b <= w and z <= d:
                raise AssertionError((name, box, other, (a, b, c, d, h)))
        grid[cell].append((name, box))


def _probes():
    for i, point in enumerate(((-64.5, 15, 61), (97, 17, 68), (90, 16, 65), (-66, 14, 60))):
        f = estuary.Frame(None, i, 0, 0).at(-200, 0)
        name = estuary.IDS[i]
        x, y, z = point
        yield (name+' equipment', *f.p(x, y+30, z), *f.p(x, y, z), .13, False)
        yield (name+' ladder', *f.p(-32, .3, 41), *f.p(-32, .3, 44), .09, False)
        yield (name+' cargo', *f.p(-26, 8, 142-5*i), *f.p(-26, 1, 142-5*i), .13, False)
        for aisle in (305.5, 326.5, 347.5, 368.5):
            yield (name+' cross aisle', *f.p(54, 4, aisle), *f.p(153, 4, aisle), 2.35, True)


def verify_port(seed):
    old = Works()
    with patch.object(port, 'build', return_value=None) as bypass:
        estuary._layout(old, seed)
        bypass.assert_called_once_with(old, seed)
    grid = _reservations(old)
    lots = list(_station_bounds(seed))
    for name, box in lots:
        _clearance(name, box)
        _overlap(grid, name, box)

    added = Works()
    port.build(added, seed)
    mesh, *metadata = snapshot(added)
    assert not any(metadata)
    faces = sum((len(solid)+len(decor))//3 for *_, solid, decor in mesh.values())
    assert 0 < faces < 35000, faces

    def keys(site):
        return {(x//2, z//2, material) for x, z, material in site.chunks}

    batches = len(keys(added)-keys(old))
    assert batches <= 32, batches
    probes = list(_probes())
    # Check the new solids on their own, then the full dock including the old racks.
    check(index(added, validate=False)[0], probes)
    port.build(old, seed)
    check(index(old, validate=False)[0], probes)
    print(f'PASS port seed {seed}, {len(lots)} placements, {4*len(probes)} sweeps, '
          f'+{faces} faces and +{batches} batches')
    return {k: (p, n, uv, solid, decor) for k, (p, n, _, uv, solid, decor) in mesh.items()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, help='test one seed instead of all nine')
    args = parser.parse_args()
    reference = None
    for seed in SEEDS if args.seed is None else (args.seed,):
        geometry = verify_port(seed)
        if reference is None:
            reference = geometry
        assert geometry == reference, (seed, 'cargo paint changed geometry or collision')
        verify(seed)
