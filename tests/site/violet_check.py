"""Check Violet City's pilot routes against the in-memory mesh. Python 3.10+."""
import argparse
from math import cos, pi, sin, sqrt, tau
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'tools/site')]
from example_bay_check import check, index
from locations import make_site
from mesh import add, cross, dot, mul, norm, rgb, sub


# Keep these clear volumes independent of the generator's own example sweeps.
# Each triangle's entire bounding box must miss the reserved volume.
RESERVED = {
    'drop': ((83, 93), (.03, 183), (-79, -47)),
    'chute': ((83, 93), (.03, 11.95), (-66, 52)),
    'braking area': ((71, 105), (.03, 183), (53, 122)),
    'lantern row': ((-177, -44), (.03, 5.55), (32, 40)),
}


def geometry(site):
    seen = set()
    for key, batch in site.chunks.items():
        for indices in (batch.solid, batch.decor):
            for i, j, k in zip(*[iter(indices)]*3):
                # Undo the mesh compiler's clockwise winding before checking normals.
                tri = tuple(tuple(batch.p[3*t:3*t+3]) for t in (i, k, j))
                normal = cross(sub(tri[1], tri[0]), sub(tri[2], tri[0]))
                for t in (i, j, k):
                    assert dot(normal, batch.n[3*t:3*t+3]) > 0, ('bad normal', key, tri)
                face = tuple(sorted(tri)), tuple(batch.n[3*i:3*i+3])
                assert face not in seen, ('coincident faces', key, tri)
                seen.add(face)
                if indices is batch.decor:
                    continue
                bounds = tuple((min(axis), max(axis)) for axis in zip(*tri))
                for name, box in RESERVED.items():
                    if all(a <= d and c <= b for (a, b), (c, d) in zip(bounds, box)):
                        raise SystemExit(f'FAIL {name} occupied by {key} at {tri}')
    return len(seen)


def launches(site):
    expected = [
        ('Violet/prism', 0, .072, 120, 0),
        ('Violet/spire', 74.35, 112.072, -64, 90),
        ('Violet/arcade', -178, .072, 36, 90),
        ('Violet/orbit', -104, 22.072, -104, 0),
    ]
    assert [(p[0], *p[2:6]) for p in site.pads] == expected
    for name, x, y, z, yaw in expected:
        yield (name+' support', x, y, z, x, y-.12, z, 0., False)
        yield (name+' body', x, y+.008, z, x, y+1.458, z, .073, True)
        # Both headings preserve the same four motor offsets. Exercise all
        # three frames with the largest frame-compatible prop diameter.
        assert yaw in (0, 90)
        for base in (.215, .225, .235):
            arm = base/sqrt(8)
            for a in (x-arm, x+arm):
                for b in (z-arm, z+arm):
                    yield (name+' motor', a, y, b, a, y+1.45, b, 5.2*.0127, True)
    assert [v[0] for v in site.views] == ['violet', 'prism', 'spire', 'bridge',
                                          'arcade', 'orbit', 'horizon']
    for name, x, y, z, u, v, w, _ in site.views:
        start = (x, y, z)
        end = add(start, mul(norm(sub((u, v, w), start)), 12))
        yield (name+' sightline', *start, *end, .12, True)


def gates(site):
    # Bracket the physical edges within a centimetre. Start just inside
    # the opening so another part farther along the axis cannot mask a miss.
    for z, height in ((-42, 13), (0, 12), (14, 13.5), (32, 13.5), (50, 13.5)):
        for delta, clear in ((-.01, True), (.01, False)):
            yield (f'ceiling Z={z}', 88, height-1, z, 88, height+delta, z, 0., clear)
            if z <= 0:
                continue
            for s in (-1, 1):
                yield (f'foot Z={z}', 88+s*6, .43, z, 88+s*(6.5+delta), .43, z, 0., clear)

    # The three overhead strips cue the exit sequence in the Neon chute guide.
    for z, color in ((14, '34e5ff'), (32, 'ff389d'), (50, 'ffac56')):
        corner = (78.6, 13.7, z-.56)
        colors = [b.colors[4*i:4*i+3] for (_, _, key), b in site.chunks.items()
                  if key == 'lamp' for i in b.solid
                  if abs(b.p[3*i]-corner[0]) < .001 and abs(b.p[3*i+1]-corner[1]) < .001
                  and abs(b.p[3*i+2]-corner[2]) < .001]
        assert colors, ('missing fin light', z)
        for found in colors:
            assert all(abs(a-c) < 1e-6 for a, c in zip(found, rgb(color))), z


def turns():
    # Inflate each chord by its sagitta so the entire bend fits, including
    # the portions between samples. Straight entries and exits share tangents.
    def curve(name, approach, point, sweep, radius, exit_point, clearance):
        steps = round(12*sweep/(pi/2))
        extra = radius*(1-cos(sweep/(2*steps)))
        a = point(0)
        yield (name+' in', *approach, *a, clearance, True)
        for n in range(1, steps+1):
            b = point(sweep*n/steps)
            yield (name, *a, *b, clearance+extra, True)
            a = b
        yield (name+' out', *a, *exit_point, clearance, True)

    yield from curve('south catch', (88, 116, -64),
                     lambda t: (88, 18.6-12*sin(t), -52-12*cos(t)),
                     pi/2, 12, (88, 6.6, 116), 4.5)
    yield from curve('gallery dive', (-104, 80, -146),
                     lambda t: (-97-7*cos(t), 18.4-7*sin(t), -146),
                     pi/2, 7, (-44, 11.4, -146), 3.5)
    yield from curve('market to station', (-178, 2.7, 36),
                     lambda t: (-108+4*sin(t), 2.7, 32+4*cos(t)),
                     pi/2, 4, (-104, 2.7, -93), 1.2)
    yield from curve('north arch loop', (0, 6.5, -60),
                     lambda t: (0, 14.5-8*cos(t), -103-8*sin(t)),
                     tau, 8, (0, 6.5, -158), 4.5)


def verify(seed):
    site = make_site('Violet', seed)
    faces = geometry(site)
    grid, _, solid, _ = index(site, validate=False)
    probes = [*site.tests, *launches(site), *gates(site), *turns()]
    check(grid, probes)
    print(f'PASS Violet seed {seed}, {faces} faces, {solid} solid, '
          f'{len(RESERVED)} clear volumes, {2*len(probes)} sweeps')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=198604)
    verify(parser.parse_args().seed)
