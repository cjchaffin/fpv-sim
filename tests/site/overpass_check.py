"""Exercise Overpass in isolation or through its integrated registry entry."""
from math import cos, pi, sin
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/site'))
from example_bay_check import check, index, snapshot
from locations import LOCATIONS, make_site
import overpass
from works import Works


def build(seed):
    if 'Overpass' in LOCATIONS:
        return make_site('Overpass', seed)
    site = Works()
    overpass.build(site, seed)
    return site


def paths():
    probes = []

    def trace(name, points, radius):
        for i, (a, b) in enumerate(zip(points, points[1:])):
            probes.append([f'{name} {i}', *a, *b, radius, True])

    # Interleave samples with ramp joints and test both sides of the lane.
    for r in (13, 15, 17):
        turn = [(-36-r*sin(i*pi/72), 1.6+i/12, r*cos(i*pi/72)) for i in range(73)]
        trace(f'curve {r}', [(-8, 1.6, 15), *turn, (32, 7.6, -15)], 1.1)
    trace('eight', [(30*sin(i*pi/80), 8, 13*sin(i*pi/40)) for i in range(161)], 1.2)
    for z in (-.42, 0, .42):
        trace(f'low {z}', [(57, .85, z), (-68, .85, z)], .35)
    for x in (-9, 9, 27):
        probes.append([f'clip {x}', x+3, .85, .62, x-3, .85, .62, .35, False])
    return probes


def verify(seed):
    site = build(seed)
    assert snapshot(site) == snapshot(build(seed))
    assert [p[0].split('/')[-1] for p in site.pads] == ['apron', 'turn', 'roof', 'slot']
    assert len({p[0] for p in site.tests}) == len(site.tests) >= 18
    assert sum(not p[-1] for p in site.tests) >= 7
    grid, _, _, _ = index(site, validate=False)
    probes = site.tests + paths()
    for name, _, x, y, z, *_ in site.pads:
        probes.append([name+' lift', x, y, z, x, y+1.45, z, .064, True])
        probes.append([name+' floor', x, y, z, x, y-.12, z, 0, False])
    check(grid, probes)
    print(f'PASS Overpass {seed}, repeated seed, {2*len(probes)} sweeps')
    return site


if __name__ == '__main__':
    a, b = verify(198604), verify(42)
    assert a.pads == b.pads and a.tests == b.tests
    assert snapshot(a) != snapshot(b)
