"""Pure-Python checks of Dispatch 12. Run with python -B from any directory.

The mesh never leaves memory. Distances are an independent geometric check,
not a substitute for the packaged flight controller or the native CCD suite.
"""
import argparse
from hashlib import sha256
from math import cos, floor, isfinite, pi, sin
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/site'))
import dispatch
from mesh import add, sub, mul, cross, dot, norm, length, lerp, Y, Z
from works import Works


def clamp(x):
    return min(1., max(0., x))


def sq(a):
    return dot(a, a)


def edge_sq(p, q, a, b):
    """Squared closest distance of finite segments, including parallel pairs."""
    u, v, w = sub(q, p), sub(b, a), sub(p, a)
    uu, vv, uv = sq(u), sq(v), dot(u, v)
    uw, vw = dot(u, w), dot(v, w)
    det = uu*vv-uv*uv
    t = clamp((uv*vw-vv*uw)/det) if det > 1e-13*uu*vv else 0.
    s = clamp((uv*t+vw)/vv)
    if s == 0 or s == 1:
        t = clamp((s*uv-uw)/uu) if uu else 0.
    return sq(sub(add(w, mul(u, t)), mul(v, s)))


def capsule_hits(p, q, r, a, b, c):
    # Closest approach to a triangle occurs either on an edge, at an endpoint
    # projected inside its face, or where the segment crosses the face.
    n = cross(sub(b, a), sub(c, a))
    rr = r*r
    d, e = dot(sub(p, a), n), dot(sub(q, a), n)
    if d*e > 0 and min(d*d, e*e) > rr*sq(n):
        return False
    edges = ((a, b), (b, c), (c, a))

    def inside(t):
        return all(dot(cross(sub(v, u), sub(t, u)), n) >= -1e-12 for u, v in edges)

    if d*e < 0 and inside(add(p, mul(sub(q, p), d/(d-e)))):
        return True
    if d*d <= rr*sq(n) and inside(p) or e*e <= rr*sq(n) and inside(q):
        return True
    return any(edge_sq(p, q, u, v) <= rr for u, v in edges)


def cells(tri, r=0):
    a, b, c = tri
    for i in range(floor((min(a[0], b[0], c[0])-r)/4), floor((max(a[0], b[0], c[0])+r)/4)+1):
        for j in range(floor((min(a[2], b[2], c[2])-r)/4), floor((max(a[2], b[2], c[2])+r)/4)+1):
            yield i, j


def index(site, validate=True):
    grid = {}
    count = solids = 0
    digest = sha256()
    seen = set()
    for key, b in sorted(site.chunks.items()):
        if validate:
            assert key[2] in ('wall', 'iron', 'paint', 'glass', 'clad', 'plate', 'lamp',
                              'brick', 'floor', 'crack', 'red', 'green', 'tuft', 'ivy'), key
            digest.update(repr(key).encode())
            assert len(b.p) == len(b.n) == len(b.colors)//4*3 == len(b.uv)//2*3
            for values in (b.p, b.n, b.uv, b.colors, b.solid, b.decor):
                digest.update(values)
                assert all(map(isfinite, values))
            assert min(b.p[::3]) >= 142 and max(b.p[::3]) < 208
            assert min(b.p[2::3]) >= 118 and max(b.p[2::3]) < 184
            assert max(b.p[1::3]) <= 30
        for indices in ((b.solid, b.decor) if validate else (b.solid,)):
            for i, j, k in zip(*[iter(indices)]*3):
                # Godot wants clockwise front faces. Reverse back for the
                # independent normal test.
                tri = tuple(tuple(b.p[3*l:3*l+3]) for l in (i, k, j))
                count += 1
                if validate:
                    a, v, c = tri
                    n = cross(sub(v, a), sub(c, a))
                    assert sq(n) > 1e-16, (key, tri)
                    # Leaf cards use artistic two-sided normals (cull_disabled).
                    if key[2] not in ('tuft', 'ivy'):
                        for l in (i, k, j):
                            assert dot(n, b.n[3*l:3*l+3]) > 0, (key, tri)
                        face = (tuple(sorted(tri)), tuple(b.n[3*i:3*i+3]))
                        assert face not in seen, ('coincident triangles', key, tri)
                        seen.add(face)
                if indices is b.solid:
                    solids += 1
                    for cell in cells(tri):
                        grid.setdefault(cell, []).append(tri)
    if validate:
        assert 20000 < solids <= count < 70000, (solids, count)
        assert len(site.pads) == 1 and len(site.views) == 5
        assert len(set(v[0] for v in site.views)) == len(site.views)
        assert len(set(t[0] for t in site.tests)) == len(site.tests)
        for data in (site.pads, site.tests, site.labels, site.views):
            digest.update(repr(data).encode())
    return grid, count, solids, digest.hexdigest()


def hit(grid, p, q, r):
    low, high = min(p[1], q[1])-r, max(p[1], q[1])+r
    for cell in cells((p, q, q), r):
        for tri in grid.get(cell, ()):
            a, b, c = tri
            if min(a[1], b[1], c[1]) > high or max(a[1], b[1], c[1]) < low:
                continue
            if capsule_hits(p, q, r, *tri):
                return tri


def extra_checks():
    # Retain the low scanner pass in the exported probes. The recommended
    # recovery line below has more margin and returns to the same cross aisle.
    return [
        ['high catch', 179, 4.4, 126, 168, 4.4, 130.54, 1.25, True],
        ['high return', 168, 4.4, 130.54, 158, 2.4, 138, .88, True],
        ['high dive', 179, 42, 126, 179, 4.4, 126, 2.0, True],
        ['high catch near miss', 179, 4.4, 126, 168, 4.4, 130.54, 1.36, False],
        ['low catch near miss', 179, 3.8, 126, 168, 3.8, 130.54, .76, False],
        ['trailer rim', 169, 2.44, 175, 169, 2.44, 138, 1.22, False],
        ['glass approach', 159, 8.2, 154, 159, 8.2, 158, 1.4, True],
        ['broken edge', 159, 8.2, 154, 159, 8.2, 158, 1.79, False],
    ]


def curved_checks():
    """Check connected flight paths with tangent turns between the straight probes."""
    checks = []

    def line(name, p, q, clearance):
        checks.append([name, *p, *q, clearance, True])

    def arc(name, center, u, v, radius, steps, clearance):
        # Inflate the swept radius by the sagitta. The capsules then enclose
        # each whole circular segment, even midway between sampled points.
        angle = pi/24
        margin = radius*(1-cos(angle/2))
        first = prev = add(center, mul(u, radius))
        for j in range(1, steps+1):
            offset = add(mul(u, cos(j*angle)), mul(v, sin(j*angle)))
            point = add(center, mul(offset, radius))
            line(name, prev, point, clearance+margin)
            prev = point
        return first, prev

    # Two half circles and two opposing passes through D05. The inner turn
    # peaks near the cross aisle, the outer one clears the loading canopy.
    low_in, high_out = arc('loop rise', (189, 5.3, 141), mul(Y, -1), mul(Z, -1), 2.9, 24, 1.2)
    high_in, low_out = arc('loop drop', (189, 5.3, 168), Y, Z, 2.9, 24, 1.2)
    line('D05 low', low_out, low_in, 1.2)
    line('D05 high', high_out, high_in, 1.2)

    # Quarter circle out of the chute, then a cubic bend into D02. The
    # control polygon matches the entry and exit tangents at both ends.
    forward = norm((-11, 0, 4.54))
    center = add((179, 7.9, 126), mul(forward, 3.5))
    start, end = arc('dive pullout', center, mul(forward, -1), mul(Y, -1), 3.5, 12, .95)
    a = (168, 4.4, 130.54)
    b = add(a, mul(forward, 4))
    c, d = (158, 2.4, 142), (158, 2.4, 146)
    line('dive shaft', (179, 42, 126), start, .95)
    line('dive exit', end, a, .95)
    # A cubic's second derivative is linear. Its maximum norm is bounded
    # by the endpoints, so the chord error on a step h is at most M*h²/8.
    steps = 20
    second_bound = 6*max(length(sub(add(p, r), mul(q, 2))) for p, q, r in ((a, b, c), (b, c, d)))
    prev = a
    for j in range(1, steps+1):
        t = j/steps
        ab, bc, cd = lerp(a, b, t), lerp(b, c, t), lerp(c, d, t)
        point = lerp(lerp(ab, bc, t), lerp(bc, cd, t), t)
        line('D02 bend', prev, point, .95+second_bound/(8*steps**2))
        prev = point
    line('D02 home', d, (158, 2.4, 178), .95)
    return checks


def probes(site, validate=True):
    grid, count, solids, digest = index(site, validate)
    failed = []
    checks = list(site.tests) + extra_checks() + curved_checks()
    for name, _, x, y, z, _ in site.pads:
        checks.append([name+' launch', x, y, z, x, y+1.45, z, .064, True])
    for name, x, y, z, *_ in site.views:
        if name.startswith('dispatch_'):
            checks.append([name+' camera', x, y, z, x, y+.01, z, .09, True])
    for t in checks:
        for p, q in ((t[1:4], t[4:7]), (t[4:7], t[1:4])):
            tri = hit(grid, p, q, t[7])
            if (tri is None) != t[8]:
                failed.append((t[0], p, q, tri))
    print(f'{count} triangles, {solids} solid, {len(site.chunks)} batches, '
          f'{len(checks)*2} sweeps, {len(failed)} failures', flush=True)
    for problem in failed[::2]:
        print(problem)
    assert not failed
    return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full', action='store_true', help='Also check the combined site')
    parser.add_argument('--quick', action='store_true', help='Only the default seed')
    args = parser.parse_args()
    face = ((0, 0, 0), (0, 2, 0), (2, 0, 0))
    # Independent checks of face, edge, vertex and degenerate segment cases.
    assert capsule_hits((.1, .2, 4), (.1, .2, -4), 0, *face)
    assert capsule_hits((.5, .5, .25), (.5, .5, .25), .25, *face)
    assert not capsule_hits((.5, .5, .26), (.5, .5, .3), .25, *face)
    assert capsule_hits((-.125, -1, 0), (-.125, 3, 0), .125, *face)
    assert not capsule_hits((-.126, -1, 0), (-.126, 3, 0), .125, *face)
    assert capsule_hits((-.15, -.2, 0), (-3, -2, 0), .25, *face)
    assert not capsule_hits((-.15, -.21, 0), (-3, -2, 0), .25, *face)
    seeds = (198604,) if args.quick else (198604, 0, 1, 42, 777, 2026, 98765, 198604)
    results = {}
    for seed in seeds:
        site = Works()
        dispatch.build(site, seed)
        print('Dispatch', seed, end=' | ')
        digest = probes(site)
        if seed in results:
            assert results[seed] == digest
        results[seed] = digest
    assert len(set(results.values())) == len(results)
    print('Default mesh and metadata', results[198604])
    if args.full:
        from generate import Northbank
        site = Northbank()
        site.create(198604)
        if not any(pad[0] == 'dispatch' for pad in site.pads):
            dispatch.build(site, 198604)
            print('Dispatch added in memory for pre-integration checks')
        assert sum(pad[0] == 'dispatch' for pad in site.pads) == 1
        print('Combined solids', end=' | ')
        probes(site, False)


if __name__ == '__main__':
    main()
