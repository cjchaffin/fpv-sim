"""Check 4096 m CPU daylight or inspect a staged light field."""
import argparse
import filecmp
from hashlib import sha256
from math import cos, sin, sqrt
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib

from estuary_light import fixture, require

SIDE, LEVELS, FINE = 2048, 40, 8192
VOLUME = SIDE * SIDE * LEVELS
HEADER = struct.pack('<4sIII', b'KL02', SIDE, LEVELS, FINE)
LENGTH = len(HEADER) + VOLUME + 2 * FINE**2


def read(path):
    with path.open('rb') as stream:
        if stream.read(4) == b'KL03':
            import sys
            sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
            from lightpack import unpack
            stream.seek(0)
            data = b''.join(unpack(stream))
        else:
            require(path.stat().st_size == LENGTH, f'{path.name} length')
            data = path.read_bytes()
    require(data.startswith(HEADER), f'{path.name} KL02 dimensions')
    print(path.name, sha256(data).hexdigest()[:16], flush=True)
    return data


def inspect(path):
    data = read(path)
    encoder = zlib.compressobj(6, wbits=-15)
    size = sum(len(encoder.compress(data[i:i+2**20])) for i in range(0, LENGTH, 2**20))
    size += len(encoder.flush())
    print(f'{LENGTH} raw bytes, {size} raw DEFLATE level 6 bytes')
    start = len(HEADER)
    for name, side, count in (('sky', SIDE, LEVELS), ('apron', FINE, 1), ('contact', FINE, 1)):
        stride = side * side
        end = start + count * stride
        shaded = end - start - data.count(255, start, end)
        require(0 < shaded < end-start, f'{name} must include shade and open air')
        # For a 4 km square, the last 48 m on each side form the margin.
        # Corner texels contribute to both adjoining strips.
        quarter, margin = side // 4, 48 * side // 4096
        inner = west = east = north = south = 0
        for layer in range(start, end, stride):
            north += side*margin - data.count(255, layer, layer+side*margin)
            south += side*margin - data.count(255, layer+stride-side*margin, layer+stride)
            for z in range(side):
                row = layer + z*side
                west += margin - data.count(255, row, row+margin)
                east += margin - data.count(255, row+side-margin, row+side)
                if quarter <= z < side-quarter:
                    inner += side//2 - data.count(255, row+quarter, row+side-quarter)
        print(f'{name} below 255 total {shaded}, outside centre {shaded-inner}, '
              f'edges [-X,+X,-Z,+Z] {[west, east, north, south]}')
        start = end


def overlap(old, large):
    # Both bakes use the same 0.8.1 geometry. Only the former unfiltered
    # floor perimeter now has neighbours for the five-tap filter.
    require(old.startswith(struct.pack('<4sIII', b'KL02', 1024, LEVELS, 4096)), 'Reference dimensions')
    a = b = len(HEADER)
    for name, side, count in (('sky', SIDE, LEVELS), ('apron', FINE, 1), ('contact', FINE, 1)):
        width = side // 2
        changed = peak = 0
        for layer in range(count):
            for z in range(width):
                start = b + (layer * side + z + side // 4) * side + side // 4
                before, after = old[a:a+width], large[start:start+width]
                a += width
                if before == after:
                    continue
                for x, (v, w) in enumerate(zip(before, after)):
                    if v != w:
                        require(name == 'apron' and (x in (0, width-1) or z in (0, width-1)),
                                f'{name} drift at {(x, layer, z)} from {v} to {w}')
                        changed += 1
                        peak = max(peak, abs(v-w))
        print(f'{name} {changed}/{width**2 * count} changed, peak {peak}')
        require(peak <= 3, 'Former Estuary apron perimeter changed by over three levels')
        b += side * side * count
    require(a == len(old) and b == len(large), 'Overlap field length')


def perimeter():
    # Every ray should land on a plate when sampling 0.5 m below it.
    for layer in range(LEVELS):
        along = 80 * layer - 1559
        for edge in (-2047, 2047):
            yield edge, layer, along
            yield along, layer, edge
    for x in (-2047, 2047):
        for z in (-2047, 2047):
            yield x, 39, z


FEET = [(x, z) for x in (-2047.75, .25, 2047.75) for z in (-2047.75, .25, 2047.75)
        if x != .25 or z != .25]


def check_edges(data):
    def sky(x, layer, z):
        q = (layer * SIDE + (z+2048)//2) * SIDE + (x+2048)//2
        return data[len(HEADER) + q]

    def floor(x, z):
        q = len(HEADER) + VOLUME + int((z+2048)*2) * FINE + int((x+2048)*2)
        return data[q], data[q+FINE**2]

    for x, layer, z in perimeter():
        require(sky(x, layer, z) == 0, f'Grazing ray lost at {(x, layer, z)}')
    for x, z in FEET:
        require(floor(x, z) == (0, 0), f'Missing ground occlusion at {(x,z)}')
    for edge in (-2047, 2047):
        for x, z in ((edge, 401), (401, edge)):
            require(sky(x, 39, z) == 255 and floor(x, z)[1] == 255, f'Unexpected shade at {(x,z)}')
    require(floor(-1597, 1073)[0] < 235 and floor(-1597, 1073)[1] == 255, 'Apron/contact order')
    require(sky(1073, 4, -1597) == 255, 'Transposed shadow')
    # Direct intersections allow half a fine texel of horizontal rounding.
    rays = []
    for i in range(64):
        angle, slope = i * 2.39996322972865332, sqrt((i + .5) / (63.5 - i))
        rays.append((cos(angle) * slope, sin(angle) * slope))
    for x, z in ((-1597, 1073), (-1607, 1079), (-1579, 1073), (-1591, 1061)):
        for layer in (0, 6, 12, 18, 22, 23):
            distance = 23 - (layer + .5)

            def visibility(tolerance):
                hits = sum(distance > 0 and abs(x + 1597 - dx * distance) <= 14 + tolerance
                           and abs(z - 1073 - dz * distance) <= 9 + tolerance for dx, dz in rays)
                return 255 - (255 * hits + 32) // 64

            value = sky(x, layer, z)
            require(visibility(.251) <= value <= visibility(-.251),
                    f'Unexpected visibility {value} at {(x, layer, z)}')
    print('Perimeter, floor and independent roof checks passed')


def exercise(tool, reference, scratch, site, baked):
    with tempfile.TemporaryDirectory(dir=scratch) as root:
        folder = Path(root)
        env = dict(os.environ, TEMP=root, TMP=root)

        def bake(source, label, *args, reject=False):
            dest = folder / (label + '-light.site')
            result = subprocess.run([tool, source, dest, *args], cwd=folder, env=env,
                                    capture_output=True, text=True, timeout=600)
            if reject:
                require(result.returncode == 1 and not dest.exists(), f'Accepted {args}')
            else:
                require(result.returncode == 0, f'{label} failed: {result.stderr.strip()}')
            return dest

        panel = folder / 'Longshore.site'
        plates = [(x, layer+1, z, 7, 7) for x, layer, z in perimeter()]
        plates += [(x, .8, z, 9, 9) for x, z in FEET]
        fixture(panel, plates + [(-1597, 23, 1073, 14, 9), (10000, 40, -10000, 7, 7)])
        for args in (('4096x',), ('4096.0',), ('-4096',), ('4096 ',), ('8192',), ('4096', '512')):
            bake(panel, 'Invalid', *args, reject=True)
        check_edges(read(bake(panel, 'Perimeter', '4096')))
        original = reference / 'Estuary.site'
        baseline = bake(original, 'Old', '2048')
        require(filecmp.cmp(baseline, reference / 'Estuary-light.site', shallow=False),
                '2048 m reference drift')
        trial = bake(original, 'Full', '4096')
        overlap(baseline.read_bytes(), read(trial))
        require(filecmp.cmp(trial, bake(original, 'Repeat', '4096'), shallow=False),
                '4096 m repeat drift')
        if site:
            actual = bake(site, 'New', '4096')
            inspect(actual)
            require(filecmp.cmp(actual, bake(site, 'New-repeat', '4096'), shallow=False),
                    'New scene repeat drift')
            if baked:
                require(read(actual) == read(baked), 'Staged field differs from CPU bake')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, help='Compiled sky.exe')
    parser.add_argument('--reference', type=Path, help='Expanded 0.8.1 A with Estuary.site and its light field')
    parser.add_argument('--scratch', type=Path, help='Existing private local work folder outside the checkout')
    parser.add_argument('--site', type=Path, help='Also bake a new 4 km site twice')
    parser.add_argument('--baked', type=Path, help='Staged 4 km light file to inspect or compare')
    args = parser.parse_args()
    if args.tool:
        if not args.scratch or not args.reference or (args.baked and not args.site):
            parser.error('--tool needs --scratch and --reference. Include --site to compare --baked.')
        exercise(args.tool.resolve(), args.reference.resolve(), args.scratch.resolve(),
                 args.site.resolve() if args.site else None, args.baked)
    elif args.baked and not any((args.reference, args.scratch, args.site)):
        inspect(args.baked)
    else:
        parser.error('Use --baked alone for inspection or --tool for CPU regression.')
    print('Longshore daylight checks passed')


if __name__ == '__main__':
    main()
