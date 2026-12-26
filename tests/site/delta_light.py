"""Exercise the 2048 m CPU daylight bake or inspect a staged KL02 field."""
import argparse
from hashlib import sha256
from math import cos, sin, sqrt
import os
from pathlib import Path
import struct
import subprocess
import tempfile

from estuary_light import fixture, require

SIDE, LEVELS, FINE = 1024, 40, 4096
VOLUME = SIDE * SIDE * LEVELS
HEADER = struct.pack('<4sIII', b'KL02', SIDE, LEVELS, FINE)
PLANES = (('sky', SIDE, LEVELS), ('apron', FINE, 1), ('contact', FINE, 1))


def read(path):
    require(path.stat().st_size == len(HEADER) + VOLUME + 2 * FINE**2, f'{path.name} length')
    data = path.read_bytes()
    require(data.startswith(HEADER), f'{path.name} KL02 dimensions')
    print(path.name, sha256(data).hexdigest()[:16], flush=True)
    return data


def coverage(data):
    # Count samples outside the old 1024 m square and in each outer 24 m strip.
    # Corners belong to both strips. A single grazing ray can reach well beyond
    # the footprint of a building, so these are measurements, not collision data.
    offset = len(HEADER)
    for plane, side, layers in PLANES:
        quarter, pad = side // 4, 24 * side // 2048
        edges = [0] * 4
        outer = 0
        for _ in range(layers):
            for row in range(side):
                end = offset + side
                if row < quarter or row >= side - quarter:
                    outer += side - data.count(255, offset, end)
                else:
                    outer += quarter - data.count(255, offset, offset + quarter)
                    outer += quarter - data.count(255, end - quarter, end)
                edges[0] += pad - data.count(255, offset, offset + pad)
                edges[1] += pad - data.count(255, end - pad, end)
                if row < pad:
                    edges[2] += side - data.count(255, offset, end)
                if row >= side - pad:
                    edges[3] += side - data.count(255, offset, end)
                offset = end
        print(f'{plane} samples below 255 outside centre {outer}, edges [-X,+X,-Z,+Z] {edges}')
    require(offset == len(data), 'Unexpected trailing bytes')


def overlap(baseline, large):
    # Both bakes use the same Estuary geometry. Integer window shifts must
    # preserve every common sample except the old unfiltered apron perimeter.
    a = b = len(HEADER)
    for plane, side, layers in PLANES:
        width = side // 2
        changed = peak = 0
        for layer in range(layers):
            for z in range(width):
                start = b + (layer * side + z + side // 4) * side + side // 4
                old, new = baseline[a:a+width], large[start:start+width]
                a += width
                if old == new:
                    continue
                for x, (first, second) in enumerate(zip(old, new)):
                    if first == second:
                        continue
                    require(plane == 'apron' and (x in (0, width-1) or z in (0, width-1)),
                            f'{plane} drift at {(x, layer, z)} from {first} to {second}')
                    changed += 1
                    peak = max(peak, abs(first - second))
        b += side * side * layers
        print(f'{plane} overlap {changed}/{width**2 * layers} changed, peak {peak}')
        require(peak <= 2, 'Estuary apron perimeter changed by more than two brightness levels')
    require(a == len(baseline) and b == len(large), 'Overlap did not consume both fields')


def perimeter():
    # At y+0.5 below a 7 m half-width plate every ray should hit, including
    # the most oblique ones. Test the first and last texel on both axes at
    # every height, including the split between centred passes.
    for layer in range(LEVELS):
        along = 40 * layer - 779
        for edge in (-1023, 1023):
            yield edge, layer, along
            yield along, layer, edge
    for x in (-1023, 1023):
        for z in (-1023, 1023):
            yield x, 39, z


def feet():
    for x in (-1023.75, .25, 1023.75):
        for z in (-1023.75, .25, 1023.75):
            if x != .25 or z != .25:
                yield x, z


def check_perimeter(data):
    def sky(x, layer, z):
        j, k = (x + 1024) // 2, (z + 1024) // 2
        return data[len(HEADER) + (layer * SIDE + k) * SIDE + j]

    def floor(x, z):
        j, k = int((x + 1024) * 2), int((z + 1024) * 2)
        q = len(HEADER) + VOLUME + k * FINE + j
        return data[q], data[q + FINE**2]

    for x, layer, z in perimeter():
        require(sky(x, layer, z) == 0, f'Clipped upper ray at {(x, layer, z)}')
    for x, z in feet():
        require(floor(x, z) == (0, 0), f'Clipped floor ray at {(x, z)}')
    for edge in (-1023, 1023):
        for x, z in ((edge, 401), (401, edge)):
            require(sky(x, 39, z) == 255 and floor(x, z)[1] == 255, f'Unexpected shade at {(x,z)}')
    require(floor(-535, 309)[0] < 235 and floor(-535, 309)[1] == 255, 'Apron/contact order')
    require(sky(309, 4, -535) == 255, 'Transposed shadow')
    # Independent ray/plane test on an asymmetric roof outside Estuary.
    # Allow half a fine texel of rounding in either horizontal projection.
    rays = []
    for i in range(64):
        angle, slope = i * 2.39996322972865332, sqrt((i + .5) / (63.5 - i))
        rays.append((cos(angle) * slope, sin(angle) * slope))
    for x, z in ((-535, 309), (-545, 315), (-517, 309), (-529, 297)):
        for layer in (0, 6, 12, 18, 22, 23):
            distance = 23 - (layer + .5)

            def visibility(tolerance):
                hits = sum(distance > 0 and abs(x + 535 - dx * distance) <= 14 + tolerance
                           and abs(z - 309 - dz * distance) <= 9 + tolerance for dx, dz in rays)
                return 255 - (255 * hits + 32) // 64

            value = sky(x, layer, z)
            require(visibility(.251) <= value <= visibility(-.251),
                    f'Unexpected visibility {value} at {(x, layer, z)}')
    print('Perimeter, floor planes and analytic roof passed')


def exercise(tool, reference, scratch, site, baked):
    with tempfile.TemporaryDirectory(dir=scratch) as root:
        work = Path(root)
        env = dict(os.environ, TEMP=root, TMP=root)

        def run(source, label, *args, reject=False):
            dest = work / (label + '-light.site')
            result = subprocess.run([tool, source, dest, *args], cwd=work, env=env,
                                    capture_output=True, text=True, timeout=300)
            if reject:
                require(result.returncode == 1 and not dest.exists(), f'Accepted {source.name} {args}')
                return
            require(result.returncode == 0, f'{label} failed: {result.stderr.strip()}')
            return dest.read_bytes() if args == ('1024',) else read(dest)

        panel = work / 'Perimeter.site'
        plates = [(x, layer+1, z, 7, 7) for x, layer, z in perimeter()]
        plates += [(x, .8, z, 9, 9) for x, z in feet()]
        plates += [(-535, 23, 309, 14, 9), (10000, 40, -10000, 7, 7)]
        fixture(panel, plates)
        for args in (('2048x',), ('2048.0',), ('-2048',), ('2048 ',), ('4097',), ('2048', '512')):
            run(panel, 'Invalid', *args, reject=True)
        bad = work / 'Malformed.site'
        for value in (float('nan'), float('inf'), -1.e30):
            fixture(bad, [(value, .8, 0, 1, 1)])
            run(bad, 'Malformed', '2048', reject=True)
        check_perimeter(run(panel, 'Perimeter', '2048'))
        estuary = reference / 'Estuary.site'
        legacy = run(estuary, 'Legacy', '1024')
        require(legacy == (reference / 'Estuary-light.site').read_bytes(), '1024 m reference drift')
        large = run(estuary, 'Estuary', '2048')
        overlap(legacy, large)
        coverage(large)
        require(large == run(estuary, 'Repeat', '2048'), '2048 m repeat drift')
        if site:
            del large
            result = run(site, 'Outer', '2048')
            coverage(result)
            require(result == run(site, 'Outer-repeat', '2048'), 'New site repeat drift')
            if baked:
                require(result == read(baked), 'Staged lighting differs from the CPU bake')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, help='Compiled sky.exe')
    parser.add_argument('--reference', type=Path, help='0.8.0 release with Estuary.site and Estuary-light.site')
    parser.add_argument('--scratch', type=Path, help='Existing private work folder outside the checkout')
    parser.add_argument('--site', type=Path, help='Also bake a new 2 km site twice')
    parser.add_argument('--baked', type=Path, help='Staged 2 km light file to inspect or compare')
    args = parser.parse_args()
    if args.tool:
        if not args.scratch or not args.reference or (args.baked and not args.site):
            parser.error('--tool needs --scratch and --reference. Include --site to compare --baked.')
        exercise(args.tool.resolve(), args.reference.resolve(), args.scratch.resolve(),
                 args.site.resolve() if args.site else None, args.baked)
    elif args.baked and not any((args.reference, args.scratch, args.site)):
        coverage(read(args.baked))
    else:
        parser.error('Use --baked alone for inspection or --tool for CPU regression.')
    print('Outer harbour light checks passed')


if __name__ == '__main__':
    main()
