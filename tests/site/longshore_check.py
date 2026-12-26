"""Check the 4 km Estuary routes, road decks, water coverage and KFP3 output."""
import argparse
from pathlib import Path
from time import perf_counter

import delta_check as harbour
import estuary_check as central
from example_bay_check import check, index, snapshot
import longshore
from works import Works


PADS = harbour.PADS + [
    ('airfield', 200, .072, 1900, 0), ('railyard', -1900, .072, 200, 90),
    ('gardens', -200, .072, -1900, 180), ('highland', 1900, .072, -200, 270),
]


def make(seed):
    site = Works()
    longshore.build(site, seed)
    return site


def links():
    # All four axes can be flown end to end. Both directions are tested.
    for swap in (False, True):
        def p(x, y, z):
            return (z, y, x) if swap else (x, y, z)

        for x in (-200, 200):
            yield ('end to end', *p(x, 6.5, -1980), *p(x, 6.5, 1980), 4.8, True)
    for i, (name, _, end, *_) in enumerate(longshore.DISTRICTS):
        p = longshore.Frame(None, i, 0, 0).p
        for x in (-200, 200):
            for join in (end, 1090):
                for offset in (-10, 0, 10):
                    for dz in (-1, -.1, -.002, 0, .002, .1, 1):
                        z = join+dz
                        yield (name+' bridge support', *p(x+offset, .016, z),
                               *p(x+offset, -.016, z), .001, False)
            # A centred path above a flat surface must pass just clear
            # of the road, including both joints of the bridge.
            for offset in (-8, 0, 8):
                yield (name+' deck', *p(x+offset, .061, end-1),
                       *p(x+offset, .061, 1091), .055, True)
            for dx in (-8, 0, 8):
                for y in (6.5, 11.5):
                    yield (name+' turn', *p(x+dx, y, 1771), *p(x+dx, y, 1963), 5.3, True)
        for x in (-8, 0, 8):
            yield (name+' channel', *p(x, 5, 970), *p(x, 5, 1990), 3., True)
            for z in (1039.9, 1040, 1040.1, 1090, 1200, 1600, 1980, 2004):
                yield (name+' tide', *p(x, -2.36, z), *p(x, -2.44, z), .001, False)


def verify(seed, packed=None, verbose=False):
    start = perf_counter()
    site = make(seed)
    elapsed = (perf_counter()-start)*1000
    assert snapshot(site) == snapshot(make(seed)), 'seed did not repeat'
    if packed:
        central.packed_check(site, seed, packed)
    before = central.grouping(site, seed, longshore.layout)
    faces, payload = central.mesh_check(site)
    tiles = harbour.water_coverage(site, 2040.)
    for group in (site.tests, site.views):
        assert len({row[0] for row in group}) == len(group), 'duplicate name'
    lines = list(longshore.lines())
    assert len(lines) >= 38*16
    grid, _, solids, _ = index(site, validate=False)
    assert solids <= 1_000_000, 'recheck the native contact harness budget'
    probes = [*site.tests, *central.pad_checks(site, PADS, 4000), *central.seams(),
              *central.circuit(), *central.dives(), *harbour.crossings(), *links(),
              *central.density(lines, verbose, 2000)]
    check(grid, probes)
    print(f'PASS 4 km Estuary seed {seed}, {len(lines)} lines, {len(lines)/16:.2f} per square km, '
          f'{2*len(probes)} sweeps, {tiles} water tiles, {faces} faces, {solids} solids, '
          f'{before} -> {len(site.chunks)} batches, {payload} bytes, generation {elapsed:.1f} ms')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=198604)
    parser.add_argument('--packed', type=Path)
    parser.add_argument('--verbose', action='store_true')
    options = parser.parse_args()
    verify(options.seed, options.packed, options.verbose)
