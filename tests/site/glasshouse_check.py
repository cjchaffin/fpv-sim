"""Independent route regressions. Also runs before shared map registration."""
from math import cos, sin, pi
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/site'))
from example_bay_check import check, index, snapshot
import glasshouse
from locations import LOCATIONS, make_site


def verify(seed):
    site = make_site('Glasshouse', seed)
    assert snapshot(site) == snapshot(make_site('Glasshouse', seed))
    assert [p[0] for p in site.pads] == [
        'Glasshouse/' + key for key in ('citrus', 'orchid', 'lantern', 'palm')]
    assert len(set(p[0] for p in site.tests)) == len(site.tests)
    grid, _, solids, _ = index(site, validate=False)
    probes = site.tests.copy()
    for name, _, x, y, z, *_ in site.pads:
        probes.append([name+' lift', x, y, z, x, y+2.5, z, .064, True])
        probes.append([name+' base', x, y, z, x, y-.12, z, .01, False])

    # Round off each diagonal at the four inner posts, using 15-degree chords.
    for sx in (-1, 1):
        for sz in (-1, 1):
            arc = [(52+sx*(14+8*cos(i*pi/12)), 3, sz*(32+8*sin(i*pi/12)))
                   for i in range(7)]
            for a, b in zip(arc, arc[1:]):
                probes.append(['citrus bend', *a, *b, 1.7, True])
    for x in (-57, -47):
        probes.append(['orchid outside', x, 4, 55, x, 4, -55, .95, True])
    # A 2.73 m half-opening should admit the inner sweep and catch the outer.
    for x, clear in ((2.35, True), (2.55, False)):
        probes.append(['rim edge', x, 28, 0, x, 4, 0, .3, clear])
    probes.append(['low recovery', 0, 3, 0, 0, 3, 76, 2.4, True])
    probes.append(['shut clerestory', 12, 10, 8, 19, 10, 8, .15, False])
    check(grid, probes)
    print(f'PASS Glasshouse {seed}, {solids} solid, {2*len(probes)} sweeps')


if __name__ == '__main__':
    LOCATIONS.setdefault('Glasshouse', glasshouse.__name__)
    for seed in (198604, 42):
        verify(seed)
