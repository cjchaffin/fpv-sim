"""Check Northbank's two terrain joins without launching the game.

python -B tests/site/horizon_check.py
Add --tower-6200 FILE for a 1920x1080 stock Tower Dive replay at 6.2 s.
Only the optional image check requires Pillow. It reads the supplied capture.
"""
import argparse
from pathlib import Path
import re
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools/site'))
import generate


def geometry(seed):
    site = generate.Northbank()
    site.terrain(seed)
    apron = 0
    crossings = []
    rings = {'grass': set(), 'wild': set()}
    for (_, _, key), b in site.chunks.items():
        if key == 'yard':
            apron = max(apron, max(map(abs, b.p)))
        if key not in rings:
            continue
        assert (b.solid and not b.decor) if key == 'grass' else (b.decor and not b.solid)
        for i in range(len(b.p)//3):
            x, y, z = b.p[3*i:3*i+3]
            if abs(max(abs(x), abs(z))-270) < .0001:
                rings[key].add((x, y, z, *b.n[3*i:3*i+3], *b.colors[4*i:4*i+3]))
        # Sample the actual interpolated triangle crossings at y=0. The
        # overlap starts before the last row of the flat collision surface.
        for i in range(0, len(b.solid), 3):
            tri = b.solid[i:i+3]
            for a, c in zip(tri, tri[1:]+tri[:1]):
                x, y, z = b.p[3*a:3*a+3]
                u, v, w = b.p[3*c:3*c+3]
                if y < 0 <= v:
                    f = y/(y-v)
                    crossings.append(max(abs(x+f*(u-x)), abs(z+f*(w-z))))
    assert len(rings['wild']) == 640 and rings['grass'] == rings['wild']
    assert len(crossings) == 1280 and 255 < min(crossings) <= max(crossings) < 256 <= apron
    print(f'{seed} | {len(crossings)} crossings at {median(crossings):.3f} m, '
          f'{len(rings["wild"])} matched positions, normals and colors at 270 m')
    return apron


def material(apron):
    # Check transition supports against the baked dimensions and clamp edges.
    # Both meshes at the first crossing must ignore their different attributes.
    world = (ROOT/'game/site/World.gd').read_text(encoding='utf8')
    assert re.search(r'if key in \["grass","wild"\]:\s*key="yard"', world)
    src = (ROOT/'game/site/Ground.gdshader').read_text(encoding='utf8')
    src = re.sub(r'\s+', '', src)

    def window(anchor):
        match = re.search(re.escape(anchor)+r'smoothstep\(([\d.]+),([\d.]+),', src)
        assert match, anchor
        return tuple(map(float, match.groups()))

    for anchor in ('COLOR.rgb,', 'slope,'):
        start, end = window(anchor)
        assert apron <= start < end
    assert window('exposed=')[1] <= 256
    road_start, road_end = window('paved=1.-')
    near, far = window('foothill=')
    warp = re.search(r'broken_edge=edge\+([\d.]+)\*\(wide-.5\)\+([\d.]+)\*\(clump-.5\)', src)
    assert warp
    radius = sum(map(float, warp.groups()))/2
    lower = float(re.search(r'if\(edge>([\d.]+)\)', src)[1])
    upper = float(re.search(r'if\(edge<([\d.]+)\)', src)[1])
    assert lower < near-radius and upper > far+radius
    assert 250 <= road_start < 256 < road_end < far-radius
    print(f'Ground blend spans {near-radius:g} to {far+radius:g} m, road ends by {road_end:g} m')


def capture(path):
    from PIL import Image

    # Unobstructed spans on both sides of the tower. Follow the projected
    # edge across the lens and allow two pixels of variation in either direction.
    spans = ((510,673), (1230,1335), (1410,1455), (1650,1700), (1770,1810))
    with Image.open(path) as image:
        assert image.size == (1920, 1080) and image.mode in ('RGB', 'RGBA')
        pixels = image.load()

        def luma(x, y):
            r, g, b = pixels[x, y][:3]
            return .213*r + .715*g + .072*b

        # Reject a blank frame or the earlier climb. The sunlit top of the
        # tower must be above its shaded inner wall in this camera.
        contrast = median(luma(x, 460)-luma(x, 618) for x in range(900, 1090))
        assert contrast > 24, 'Use the stock Tower Dive view at 6.2 s'

        rows = []
        for shift in range(-2, 3):
            differences = []
            for start, stop in spans:
                for x in range(start, stop):
                    y = round(412.9+.000021*(x-1063)**2) + shift
                    differences.append(abs(luma(x, y-2)-luma(x, y+2)))
            rows.append(median(differences))
    print(f'{path.name} | strongest median 4 px edge change {max(rows):.2f}/255')
    assert max(rows) < 12, 'Inspect the north apron join from Tower Dive'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=198604)
    parser.add_argument('--tower-6200', type=Path)
    args = parser.parse_args()
    material(geometry(args.seed))
    if args.tower_6200:
        capture(args.tower_6200)
