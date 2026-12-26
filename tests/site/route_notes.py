"""Check the free-flight guide on the combined site. Python 3.10+, no file output.

Run python -B tests/site/route_notes.py from the repository root.
All probes here are independent of the map author's exported site.tests.
"""
import argparse
from itertools import pairwise
from math import cos, dist, radians, sin, tan
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / 'tools/site')]
from dispatch_check import hit, index
from generate import Northbank
from mesh import add, dot, length, lerp, mul, norm, sub


# Metres, east/up/south. First point is directly above the named launch.
# Last point is a place to slow down and regain height.
ROUTES = {
    'apron': ((0, 3, 66), (0, 3, -82.5)),
    'boilers': ((-45.9, 2, 72), (-45.9, 2, 40), (-39.4, 3.5, 30),
                (-39.4, 3.5, 4), (-39.4, 18, 4)),
    'silos': ((26.85, 30, 36), (41, 30, 2), (41, 3, 2),
              (41, 3, 9), (43, 3, 13), (43, 3, 36)),
    'inside': ((0, 2, 21), (0, 2, 4), (25, 2, 4), (25, 2, 36)),
    'field': ((0, 2, 154), (0, 2, 83)),
    'roof': ((8.75, 20, 11.5), (0, 20, 12), (0, 3, 12), (0, 3, -12), (0, 22, -12)),
    'rail': ((-176, 2.5, 81), (-176, 2.5, -83)),
    'east': ((144, 4, 40), (144, 4, -146)),
    'cooling': ((-44, 3.5, -99), (-44, 3.5, -203)),
    'switchyard': ((-124, 2.5, 101.5), (-124, 2.5, 165)),
    'dispatch': ((158, 2.4, 178), (158, 2.4, 90)),
}
HEADINGS = {'silos': 17, 'roof': -75, 'switchyard': 180}  # Others face north.

# Near misses, tempting continuations and signs that mark a wall or beam.
BLOCKED = {
    'north pipe rack': ((0, 8.6, -51), (0, 8.6, -59)),
    'straight on to hopper 3': ((-45.9, 3.5, 31), (-45.9, 3.5, 18)),
    'straight out of silo into tank 01': ((41, 3, 9), (41, 3, 21)),
    'aiming for the pad from inside 06': ((41, 3, 2), (26.85, 3, 36)),
    'hall side pipe': ((14, 3.6, 4), (20, 3.6, 4)),
    'roof edge above crane': ((0, 19, 8), (0, 13, 8)),
    'rail shop middle pier': ((-171, 2.5, 2), (-171, 2.5, -5)),
    'coil store A': ((132, 4, -92), (132, 4, -97)),
    'coil store B': ((156, 4, -92), (156, 4, -97)),
    'cooling intake right pier': ((-41.5, 3.5, -117), (-41.5, 3.5, -127)),
    'switchyard sign': ((-124, 5.65, 103), (-124, 5.65, 111)),
    'sorter belt': ((158, 4, 155), (158, 4, 145)),
}

# Approach points and approximate sign positions. Several districts reuse
# the same numbers and have different signs on opposite sides of a wall.
SIGNS = (
    ((0, 3, 66), 'NORTHBANK/01', (0, 32)),
    ((-45.9, 2, 40), '3', (-43.5, 24)),
    ((-45.9, 2, 40), '2', (-35, 24)),
    ((26.85, 2, 36), '01', (38, 29)),
    ((26.85, 2, 36), '02', (48, 29)),
    ((26.85, 2, 36), '06', (41, 8)),
    ((0, 2, 21), 'SWL32t', (.6, 9)),
    ((-176, 2.5, 81), 'WEST/07', (-176, 18)),
    ((-176, 2.5, 26), 'RAILSHOP/07', (-171, -2)),
    ((144, 4, 40), 'EASTMILL/04', (144, 14)),
    ((144, 4, -75), 'COILSTORE', (144, -96)),
    ((144, 4, -75), 'A', (132, -96)),
    ((144, 4, -75), 'B', (156, -96)),
    ((-44, 3.5, -99), 'CT/08', (-44, -122)),
    ((-124, 2.5, 101.5), 'BUS01', (-124, 113)),
    ((-124, 2.5, 118), 'BUS02', (-124, 150)),
    ((158, 2.4, 178), 'D02', (159, 163)),
    ((158, 2.4, 178), 'SORT/1', (159, 150)),
)


def sightlines(labels):
    """Check sign centres and facing. Pixel visibility depends on the camera."""
    for eye, text, xz in SIGNS:
        matches = [s for s in labels if ''.join(s[3].split()) == text and dist(xz, s[:3:2]) < 1]
        if len(matches) != 1:
            raise AssertionError(f'Expected one {text} sign near {xz}')
        sign = matches[0]
        toward_eye = norm(sub(eye, sign[:3]))
        yaw = radians(sign[5])
        if dot(toward_eye, (sin(yaw), 0, cos(yaw))) <= 0:
            raise AssertionError(f'{text} faces away from {eye}')
        # Stop two centimetres short to avoid touching the sign's support.
        yield text, eye, add(sign[:3], mul(toward_eye, .02))


def bends(points):
    """Round each corner with a quadratic tangent to both tested straights."""
    steps = 6
    for a, b, c in zip(points, points[1:], points[2:]):
        before, after = dist(a, b), dist(b, c)
        trim = min(3., before * .5, after * .5)
        start, end = lerp(b, a, trim / before), lerp(b, c, trim / after)
        # For each chord of a quadratic Bezier the maximum deviation is
        # |start - 2*b + end| / (4 * steps**2). Cover the entire curve.
        margin = length(add(sub(start, b), sub(end, b))) / (4 * steps**2)
        p = start
        for i in range(1, steps + 1):
            t = i / steps
            q = lerp(lerp(start, b, t), lerp(b, end, t), t)
            yield p, q, margin
            p = q


def check(seed):
    site = Northbank()
    site.create(seed)
    guide = (ROOT / 'docs/Northbank.md').read_text(encoding='utf-8')
    titles = [f'### {n:02d} · {pad[1]}' for n, pad in enumerate(site.pads, 1)]
    guide_titles = [line for line in guide.splitlines() if line.startswith('### ')]
    if [pad[0] for pad in site.pads] != list(ROUTES) or titles != guide_titles:
        raise AssertionError('Check the map pin order, guide headings and route list')

    grid, _, solids, _ = index(site, validate=False)
    counts = {}

    def sweep(name, kind, p, q, radius):
        for a, b in ((p, q), (q, p)):
            triangle = hit(grid, a, b, radius)
            if (triangle is not None) != (kind == 'blocked'):
                result = f'hit {triangle}' if triangle else 'unexpectedly clear'
                raise AssertionError(f'{name} {kind} {a} -> {b}, r={radius:.3f} m: {result}')
            counts[kind] = counts.get(kind, 0) + 1

    for key, name, x, y, z, heading in site.pads:
        points = ROUTES[key]
        if points[0][::2] != (x, z) or heading != HEADINGS.get(key, 0):
            raise AssertionError(f'Check launch position and directions for {name}')
        # Start with a small probe for the spawn point just above the deck.
        # Widen it as soon as there is room above the ground for each sphere.
        sweep(name, 'launch', (x, y, z), (x, y + .25, z), .06)
        sweep(name, 'launch', (x, y + .25, z), (x, y + 1, z), .25)
        sweep(name, 'launch', (x, y + 1, z), points[0], 1.)
        for p, q in pairwise(points):
            sweep(name, 'line', p, q, 1.)
        for p, q, margin in bends(points):
            sweep(name, 'bend', p, q, 1. + margin)
        sweep(name, 'recovery', points[-1], add(points[-1], (0, 5, 0)), 1.6)

    for name, (p, q) in BLOCKED.items():
        sweep(name, 'blocked', p, q, .2)
    # Dropping straight down at the ridge on the pad's -75 degree bearing
    # grazes the crane with a half-metre probe. Centre the hole first.
    x, y, z = ROUTES['roof'][0]
    crossing = z + x / tan(radians(HEADINGS['roof']))
    sweep('roof off centre', 'blocked', (0, y, crossing), (0, 3, crossing), .5)
    for name, eye, target in sightlines(site.labels):
        sweep(name, 'sight', eye, target, .001)
    print(f'PASS Northbank seed {seed}, {solids:,} solid triangles, {len(ROUTES)} pads')
    print(f'{sum(counts.values())} static sweeps including both directions', counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=198604)
    check(parser.parse_args().seed)
