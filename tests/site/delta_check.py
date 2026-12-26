"""Check the 2 km Estuary across district boundaries, including its packed mesh."""
import argparse
from itertools import pairwise, product
from pathlib import Path
from time import perf_counter

import estuary_check as central
from example_bay_check import check, index, snapshot
import delta
from works import Works

PADS = central.PADS + [
    ('drydock', 200, .072, 900, 0), ('seagate', -900, .072, 200, 90),
    ('eventpier', -200, .072, -900, 180), ('headland', 900, .072, -200, 270)
]


def make(seed):
    site = Works()
    delta.build(site, seed)
    return site


def water_tiles(site):
    """Find pairs of right triangles forming solid water rectangles."""
    for (_, _, material), batch in site.chunks.items():
        if material != 'water':
            continue
        assert len(batch.solid) % 6 == 0
        for pos in range(0, len(batch.solid), 6):
            corners = []
            for i in batch.solid[pos:pos+6]:
                x, y, z = batch.p[3*i:3*i+3]
                assert abs(y+2.4) < 1e-6
                corners.append((x, z))
            xs, zs = [set(axis) for axis in zip(*corners)]
            assert len(xs) == len(zs) == 2
            assert set(corners) == set(product(xs, zs))
            common = set(corners[:3]) & set(corners[3:])
            assert len(common) == 2
            a, b = common
            assert a[0] != b[0] and a[1] != b[1], 'shared side is not a diagonal'
            yield min(xs), max(xs), min(zs), max(zs)


def water_coverage(site, extent=1040.):
    """Resolve every break in either axis. Water fills each cell once except the original four quays."""
    tiles = list(water_tiles(site))
    boundaries = {-1040., -560., -44., 44., 560., 1040.}
    x = sorted(boundaries.union(*(t[:2] for t in tiles)))
    z = sorted(boundaries.union(*(t[2:] for t in tiles)))
    assert x[0] == z[0] == -extent and x[-1] == z[-1] == extent
    for a, b in pairwise(x):
        rows = [(lo, hi) for left, right, lo, hi in tiles if left <= a and b <= right]
        for c, d in pairwise(z):
            px, pz = abs((a+b)*.5), abs((c+d)*.5)
            water = max(px, pz) > 560 or min(px, pz) < 44
            count = sum(lo <= c and d <= hi for lo, hi in rows)
            assert count == int(water), ('water coverage', a, b, c, d, count)
    return len(tiles)


def crossings():
    # Check the continuous 1,968 m centreline both ways on all four axes.
    # The 4.8 m radius allows for the narrower hoops in the original quays.
    for swap in (False, True):
        def p(x, y, z):
            return (z, y, x) if swap else (x, y, z)

        for x in (-200, 200):
            yield ('full crossing', *p(x, 6.5, -984), *p(x, 6.5, 984), 4.8, True)
            for side in (-1, 1):
                for near in (560, 600):
                    for offset in (-10, 0, 10):
                        for t in (-2, -.1, -.005, 0, .005, .1, 2):
                            z = side*(near+t)
                            yield ('road seam', *p(x+offset, .025, z), *p(x+offset, -.025, z), .001, False)
                # An uninterrupted shaft of air above the surrounding water,
                # paired with a short vertical probe that must hit its surface.
                for z in (559.9, 560, 560.1, 599.9, 600, 600.1, 980):
                    yield ('water', *p(x/40, -2.36, side*z), *p(x/40, -2.44, side*z), .001, False)
                yield ('channel', *p(x/40, 5, side*560), *p(x/40, 5, side*980), 2., True)


def verify(seed, packed=None, verbose=False):
    start = perf_counter()
    site = make(seed)
    elapsed = (perf_counter()-start)*1000
    assert snapshot(site) == snapshot(make(seed)), 'seed did not repeat'
    if packed:
        central.packed_check(site, seed, packed)
    before = central.grouping(site, seed, delta.layout)
    faces, payload = central.mesh_check(site)
    tiles = water_coverage(site)
    for group in (site.tests, site.views):
        assert len({row[0] for row in group}) == len(group), 'duplicate name'
    lines = list(delta.lines())
    assert len(lines) >= 167
    grid, _, solids, _ = index(site, validate=False)
    probes = [*site.tests, *central.pad_checks(site, PADS, 2000), *central.seams(),
              *central.circuit(), *central.dives(), *crossings(), *central.density(lines, verbose, 1000)]
    check(grid, probes)
    print(f'PASS 2 km Estuary seed {seed}, {len(lines)} lines, {len(lines)/4:.2f} per square km, '
          f'{2*len(probes)} sweeps, {tiles} water tiles, {faces} faces, {solids} solids, '
          f'{before} -> {len(site.chunks)} batches, {payload} bytes, generation {elapsed:.1f} ms')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=198604)
    parser.add_argument('--packed', type=Path)
    parser.add_argument('--verbose', action='store_true')
    options = parser.parse_args()
    verify(options.seed, options.packed, options.verbose)
