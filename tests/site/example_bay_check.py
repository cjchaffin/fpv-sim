"""Run the contributor example in memory. Python 3.10+, standard library only."""
import argparse
from math import isfinite
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'tools/site')]
from dispatch_check import hit, index
import example_bay
from works import Works


def build(seed, x, z):
    scene = Works()
    example_bay.build(scene, seed, x, z)
    return scene


def snapshot(scene):
    # Array equality checks actual positions, normals, paint, UVs and collision.
    mesh = {key: (b.p, b.n, b.colors, b.uv, b.solid, b.decor)
            for key, b in scene.chunks.items()}
    return mesh, scene.tests, scene.views, scene.pads, scene.labels, scene.lights


def check(grid, probes, verbose=False):
    for name, x, y, z, u, v, w, radius, clear in probes:
        a, b = (x, y, z), (u, v, w)
        expected = 'open' if clear else 'blocked'
        for start, end in ((a, b), (b, a)):
            triangle = hit(grid, start, end, radius)
            if (triangle is None) != clear:
                found = 'an open line'
                if triangle is not None:
                    centre = tuple(round(sum(axis)/3, 2) for axis in zip(*triangle))
                    found = f'a solid triangle centred at {centre}'
                raise SystemExit(f'FAIL {name} from {start} to {end} at radius {radius:g} m. '
                                 f'Expected {expected}, found {found}.')
        if verbose:
            print(f'{name:22} {radius:.2f} m radius    {expected} both ways')


def preview(grid, x, z):
    # A front projection of the actual solids. No art, renderer or file export.
    print('Looking north. # marks steel or concrete. East is right.')
    for row in range(25, -1, -1):
        y = row / 5
        line = ''
        for column in range(-32, 33):
            east = x + column / 8
            blocked = hit(grid, (east, y, z + 7), (east, y, z - 7), .025)
            line += '#' if blocked else ' '
        print(f'{y:3.1f} |{line}|')


def check_location(bay, seed, x, z):
    # Conservatively reserve space through the approaches, allowing the level
    # Y=0 apron underneath. Even an untested brace can intrude on this box.
    import grounds
    from generate import Northbank
    left, right, near, far = x - 4, x + 4, z - 9, z + 9
    for batch in bay.chunks.values():
        if (min(batch.p[::3]) < left or max(batch.p[::3]) > right or
                min(batch.p[2::3]) < near or max(batch.p[2::3]) > far or
                min(batch.p[1::3]) < 0 or max(batch.p[1::3]) > 6):
            raise SystemExit('FAIL resized bay exceeds the reserved 8 x 18 x 6 m lot.')

    def overlaps(x0, z0, x1, z1):
        return left <= x1 and x0 <= right and near <= z1 and z0 <= far

    if max(map(abs, (left, right, near, far))) >= 245:
        raise SystemExit('FAIL proposed lot extends onto the boundary bank.')
    reserved = [('test field', -60, 90, 60, 180), ('turbine line', -8, -95, 8, 74),
                ('tower line', -56, -216, -32, -90)]
    for axis, centre, start, end, width in grounds.ROADS:
        lo, hi = centre - width/2, centre + width/2
        box = (start-1, lo, end+1, hi) if axis == 'x' else (lo, start-1, hi, end+1)
        reserved.append(('service road', *box))
    for label, *box in reserved:
        if overlaps(*box):
            raise SystemExit(f'FAIL proposed lot overlaps the {label}.')

    world = Northbank()
    world.create(seed)
    for (_, _, material), batch in world.chunks.items():
        for i, j, k in zip(*[iter(batch.solid)]*3):
            xs, ys, zs = zip(*(batch.p[3*n:3*n+3] for n in (i, j, k)))
            if max(ys) > .001 and min(ys) < 6 and overlaps(min(xs), min(zs), max(xs), max(zs)):
                raise SystemExit(f'FAIL proposed lot overlaps existing {material} geometry.')

    # Test the bay against the full scene as well as the existing routes
    # against the bay. The combined Northbank instance is never saved.
    example_bay.build(world, seed, x, z)
    grid, _, _, _ = index(world, validate=False)
    probes = list(world.tests)
    for pad, _, px, py, pz, _ in world.pads:
        probes.append((pad + ' takeoff', px, py, pz, px, py+1.45, pz, .064, True))
    check(grid, probes)
    print(f'Placement ({x:g}, {z:g}) passed {len(probes)*2} in-memory sweeps.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=198604)
    parser.add_argument('--preview', action='store_true', help='Draw a front view in the terminal')
    parser.add_argument('--at', nargs=2, metavar=('X', 'Z'), type=float,
                        help='Check a proposed location in a temporary in-memory Northbank')
    args = parser.parse_args()
    x, z = args.at or (0., 0.)
    if not all(isfinite(v) and abs(v) <= 256 for v in (x, z)):
        parser.error('Use finite coordinates inside the yard.')
    bay = build(args.seed, x, z)
    if snapshot(bay) != snapshot(build(args.seed, x, z)):
        raise SystemExit('FAIL same seed gave different geometry or metadata.')
    if {test[-1] for test in bay.tests} != {False, True}:
        raise SystemExit('FAIL include both an open line and an intentional obstruction.')
    grid, _, solids, _ = index(bay, validate=False)
    if args.preview:
        preview(grid, x, z)
    check(grid, bay.tests, verbose=True)
    if args.at:
        check_location(bay, args.seed, x, z)
    print(f'PASS  {solids} solid triangles, {len(bay.tests)*2} bay sweeps, seed {args.seed} repeated.')


if __name__ == '__main__':
    main()
