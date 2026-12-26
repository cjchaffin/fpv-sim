"""Turbine hall reclamation checks, in memory with no project writes.

Run python -B tests/site/reclamation_check.py --full to check every registered
line against the combined site and compare with other hall geometry.
"""
import argparse
from hashlib import sha256
from math import isfinite, radians, tan

from dispatch_check import index, hit
from mesh import Y, sub, dot, cross, norm
from works import Works
import processing
import reclamation

# X bounds, Z bounds, max height. The central twelve metres stay completely
# clear. Keep the south side portals, the stairs and both roof dives untouched.
LOTS = ((7, 10.8, 25.6, 30.6, 7.5), (-11, -6.8, 25.6, 29.8, 2.45),
        (15.2, 17.5, 9, 14.8, 2.3), (-10.5, -6.8, -29.8, -25.7, 2.5),
        (7, 10, -13, -10.4, 2.1))


def framing(site):
    # The game uses vertical FOV for the 16:9 inspection views. Require a
    # five per cent border on every edge so tyres and guardrails stay visible.
    for view in site.views:
        eye = view[1:4]
        front = norm(sub(view[4:7], eye))
        right = norm(cross(front, Y))
        up = cross(right, front)
        extent = tan(radians(view[7]/2))
        points = []
        for batch in site.chunks.values():
            for vertex in zip(*[iter(batch.p)]*3):
                if vertex[2] < 25.6 or (vertex[0] < 0) != (view[0] == 'reclaim_skid'):
                    continue
                p = sub(vertex, eye)
                half_height = extent*dot(p, front)
                assert half_height > 0
                assert abs(dot(p, right))*9/16 <= half_height*.9
                assert abs(dot(p, up)) <= half_height*.9
                points.append(vertex)
        assert points and abs(min(p[1] for p in points)-reclamation.FLOOR) < .0001


def validate(seed):
    s = Works()
    reclamation.build(s, seed)
    digest = sha256()
    count = [0]*len(LOTS)
    solid = 0
    seen = set()
    for key, b in sorted(s.chunks.items()):
        assert key[2] in {'iron', 'paint', 'plate', 'green', 'clad'}, key
        assert len(b.p) == len(b.n) == len(b.uv)//2*3 == len(b.colors)//4*3
        digest.update(repr(key).encode())
        for values in (b.p, b.n, b.uv, b.colors, b.solid, b.decor):
            digest.update(values)
            assert all(map(isfinite, values))
        for indices in (b.solid, b.decor):
            for i, j, k in zip(*[iter(indices)]*3):
                tri = [tuple(b.p[3*t:3*t+3]) for t in (i, k, j)]
                normal = cross(sub(tri[1], tri[0]), sub(tri[2], tri[0]))
                assert dot(normal, normal) > 1.e-16
                for t in (i, j, k):
                    assert dot(normal, b.n[3*t:3*t+3]) > 0, tri
                face = (tuple(sorted(tri)), tuple(b.n[3*i:3*i+3]))
                assert face not in seen, tri
                seen.add(face)
                if indices is b.solid:
                    solid += 1
                for lot, (a, bnd, c, d, height) in enumerate(LOTS):
                    if all(a <= x <= bnd and c <= z <= d and .09 < y <= height for x, y, z in tri):
                        count[lot] += 1
                        break
                else:
                    raise AssertionError(('outside assigned lots', tri))
    digest.update(repr((s.views, s.labels, s.tests)).encode())
    assert not s.pads and len(s.views) == 2
    framing(s)
    assert len({t[0] for t in s.tests}) == len(s.tests)
    assert min(count) > 100 and 0 < solid <= sum(count) < 16000
    print('Seed', seed, 'triangles by lot', count, 'total', sum(count),
          'solid', solid, 'batches', len(s.chunks))
    return digest.hexdigest()


def clear_lots(s):
    # Reject even AABB overlaps with other equipment in the five lots.
    # Floor faces are allowed to make contact at the bottom of each asset.
    for key, layer in s.chunks.items():
        for i, j, k in zip(*[iter(layer.solid)]*3):
            tri = [tuple(layer.p[t*3:t*3+3]) for t in (i, j, k)]
            if max(v[1] for v in tri) <= reclamation.FLOOR+.001:
                continue
            for a, b, c, d, h in LOTS:
                if all(max(pts) > lo and min(pts) < hi for lo, hi, pts in
                       zip((a, reclamation.FLOOR+.001, c), (b, h, d), zip(*tri))):
                    raise AssertionError(('lot intrusion', key, tri))


def test_scene(s):
    grid, _, solid, _ = index(s, False)
    checks = list(s.tests)
    for name, _, x, y, z, _ in s.pads:
        checks.append([name+' launch', x, y, z, x, y+1.45, z, .064, True])
    for name, x, y, z, *_ in s.views:
        if name.startswith('reclaim_'):
            checks.append([name+' camera', x, y, z, x, y+.01, z, .115, True])
    assert sum(t[0] == 'reclaim cross pin' for t in checks) == 1
    for t in checks:
        for p, q in ((t[1:4], t[4:7]), (t[4:7], t[1:4])):
            tri = hit(grid, p, q, t[7])
            assert (tri is None) == t[8], (t[0], tri)
    print('Scene', solid, 'solid triangles,', len(checks)*2, 'two-way sweeps passed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full', action='store_true')
    args = parser.parse_args()
    digests = {}
    for seed in (198604, 0, 42, 777, 198604):
        digest = validate(seed)
        if seed in digests:
            assert digest == digests[seed]
        digests[seed] = digest
    assert len(set(digests.values())) == len(digests)
    print('Default mesh and metadata', digests[198604])
    hall = Works()
    hall.hall()
    processing._turbine(hall)
    clear_lots(hall)
    reclamation.build(hall, 198604)
    test_scene(hall)
    if args.full:
        from generate import Northbank
        full = Northbank()
        full.create(198604)
        if not any(t[0].startswith('reclaim ') for t in full.tests):
            print('Adding equipment in memory for pre-integration checks')
            reclamation.build(full, 198604)
        test_scene(full)


if __name__ == '__main__':
    main()
