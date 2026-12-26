"""Check the baked Estuary field, or exercise the CPU baker against a prior release."""
import argparse
from hashlib import sha256
from math import cos, sin, sqrt
import os
from pathlib import Path
import struct
import subprocess
import tempfile

MAPS = ('Northbank', 'Tideway', 'Mesa', 'Meridian', 'Violet')
SIDE, LEVELS, FINE = 512, 40, 2048
VOLUME = SIDE * SIDE * LEVELS
HEADER = struct.pack('<4sIII', b'KL02', SIDE, LEVELS, FINE)


def require(ok, message):
    if not ok:
        raise ValueError(message)


class Field:
    def __init__(self, path):
        raw = path.read_bytes()
        require(raw.startswith(HEADER), f'{path.name} has a different KL02 header')
        self.pixels = memoryview(raw)[len(HEADER):]
        require(len(self.pixels) == VOLUME + 2 * FINE**2, f'{path.name} has an invalid size')
        print(path.name, sha256(raw).hexdigest()[:16], flush=True)

    def sky(self, x, z, layer):
        # Horizontal centres occur at odd metres. Layer y samples height y + 0.5.
        i, k = (x + 512) // 2, (z + 512) // 2
        return self.pixels[(layer * SIDE + k) * SIDE + i]

    def floor(self, x, z, contact=False):
        i, k = int((x + 512) * 2), int((z + 512) * 2)
        return self.pixels[VOLUME + int(contact) * FINE**2 + k * FINE + i]


def check_estuary(path):
    field = Field(path)
    # Walk the same features in all four districts. Each set crosses the old
    # 256 m limit on a different side of the volume.
    for quarter in range(4):
        def at(x, z):
            for _ in range(quarter):
                x, z = -z, x
            return x, z

        shop = at(-335, 109)
        boat = at(-337, 27)
        channel = at(-10, -390)
        require(field.sky(*shop, 4) < 64 and field.sky(*shop, 22) > 200,
                f'Workshop at {shop} should have shade below the roof and daylight above')
        require(field.floor(*shop) < 40 and field.floor(*shop, contact=True) > 220,
                f'Workshop at {shop} should shade the floor without touching it')
        require(field.floor(*boat) < 16 and field.floor(*boat, contact=True) < 16,
                f'Boat at {boat} should appear on both floor planes')
        require(field.floor(*channel) > 220 and field.sky(*channel, 4) > 220,
                f'Channel at {channel} should be clear')
        require(field.floor(*at(-468, 115)) < 16, 'Missing outer quay building')
        require(field.sky(*at(-492, 492), 0) > 200, 'Unexpected shadow in open corner')
    require(field.floor(0, 0) == field.sky(0, 0, 0) == 255, 'Central basin should be clear')


def fixture(path, plates):
    # Positions and solid indices are the only KFP3 arrays consumed by the baker.
    vertices = []
    indices = []
    for x, y, z, w, d in plates:
        indices.extend(len(vertices) + k for k in (0, 1, 2, 2, 3, 0))
        vertices.extend((x + i*w, y, z + j*d) for i, j in ((-1,-1), (1,-1), (1,1), (-1,1)))
    payload = struct.pack('<4sI2sII4sIII', b'KFP3', 2, b'{}', 1, 4, b'wall',
                          len(vertices), len(indices), len(indices))
    payload += b''.join(struct.pack('<fff', *p) for p in vertices) + bytes(36 * len(vertices))
    path.write_bytes(payload + struct.pack(f'<{len(indices)}I', *indices))


def check_fixture(path):
    field = Field(path)
    require(field.floor(-447, -317, contact=True) == 0 and field.sky(-447, -317, 1) == 255,
            'Low plate should affect contact but leave the next layer clear')
    require(field.floor(377, -341, contact=True) == 255 and field.floor(377, -341) < 235,
            'High roof should only affect general floor visibility')
    require(field.sky(-341, 377, 4) == 255, 'X and Z appear reversed')
    # Analytic plane intersections avoid depending on the implementation's
    # sheared raster. The receiver can round by half a fine texel on each axis.
    slopes = []
    for i in range(64):
        angle = i * 2.39996322972865332
        slope = sqrt((i + .5) / (63.5 - i))
        slopes.append((cos(angle) * slope, sin(angle) * slope))
    for x, z in ((377,-341), (367,-335), (395,-341), (383,-353)):
        for level in (0, 6, 12, 18, 22, 23):
            distance = 23 - (level + .5)
            if distance <= 0:
                require(field.sky(x, z, level) == 255, 'Sky blocked above the roof')
                continue

            def visibility(margin):
                hits = sum(abs(x - 377 - dx * distance) <= 14 + margin and
                           abs(z + 341 - dz * distance) <= 9 + margin for dx, dz in slopes)
                return 255 - (255 * hits + 32) // 64

            value = field.sky(x, z, level)
            require(visibility(.251) <= value <= visibility(-.251),
                    f'Unexpected sky value {value} at {(x, level + .5, z)}')


def check_legacy(folder, reference):
    for name in MAPS:
        file = name + '-light.site'
        current = (folder / file).read_bytes()
        require(current == (reference / file).read_bytes(), f'{file} differs from the reference')
        print(file, sha256(current).hexdigest()[:16], 'identical', flush=True)


def run_bakes(tool, reference, site, scratch):
    with tempfile.TemporaryDirectory(dir=scratch) as root:
        work = Path(root)
        env = dict(os.environ, TEMP=root, TMP=root)

        def run(source, name, *args, reject=False):
            dest = work / (name + '-light.site')
            result = subprocess.run([tool, source, dest, *args], cwd=work, env=env,
                                    capture_output=True, text=True, timeout=300)
            if reject:
                require(result.returncode == 1 and not dest.exists(), f'Accepted invalid span {args}')
            else:
                result.check_returncode()
            return dest

        panel = work / 'Roof.site'
        fixture(panel, [(377, 23, -341, 14, 9), (-447, .8, -317, 7, 7)])
        for args in (('0',), ('-512',), ('1000',), ('1024x',), ('nan',), ('1024', '512')):
            run(panel, 'Invalid', *args, reject=True)
        check_fixture(run(panel, 'Roof', '1024'))
        # A 7 m half-width covers every 64-ray direction half a metre
        # below the plate. Cropping the most oblique rays leaks daylight.
        corners = [(x, z) for x in (-499, 499) for z in (-499, 499)]
        edge = work / 'Corners.site'
        fixture(edge, [(x, 40, z, 7, 7) for x, z in corners])
        high = Field(run(edge, 'Corners', '1024'))
        leaks = [high.sky(x, z, 39) for x, z in corners]
        require(leaks == [0] * 4, f'Grazing sky rays clipped near the map corners {leaks}')
        for name in MAPS:
            run(reference / (name + '.site'), name)
        check_legacy(work, reference)
        old = run(reference / 'Tideway.site', 'Explicit', '512')
        require(old.read_bytes() == (work / 'Tideway-light.site').read_bytes(), 'Explicit 512 changed output')
        first = run(site, 'Estuary', '1024')
        check_estuary(first)
        second = run(site, 'Repeat', '1024')
        require(first.read_bytes() == second.read_bytes(), 'Estuary bake was not deterministic')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--baked', type=Path, help='Folder containing Estuary-light.site')
    mode.add_argument('--tool', type=Path, help='Path to the compiled CPU baker')
    parser.add_argument('--reference', type=Path, help='Prior release with the five .site and -light.site pairs')
    parser.add_argument('--site', type=Path, help='Generated Estuary.site')
    parser.add_argument('--scratch', type=Path, help='Existing local folder for temporary tests')
    args = parser.parse_args()
    if args.baked:
        check_estuary(args.baked / 'Estuary-light.site')
        if args.reference:
            check_legacy(args.baked, args.reference)
    else:
        if not all((args.reference, args.site, args.scratch)):
            parser.error('--tool requires --reference, --site and --scratch')
        run_bakes(args.tool.resolve(), args.reference.resolve(), args.site.resolve(), args.scratch.resolve())
    print('Estuary light checks passed')


if __name__ == '__main__':
    main()
