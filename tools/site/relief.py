"""Seeded, continuous Northbank foothills, eroded divides and distant ridges.

The first samples follow the square apron. Farther out the mesh gradually becomes
polar. The field is evaluated in Cartesian metres so it wraps without a seam.
"""
import math
from random import Random


_SPOKES = 640
_STEPS = 68
_SECTORS = 20
_NEAR = (244.5, 251.0, 256.0, 262.0, 270.0)
_FAR = 1500.0


def _ramp(value):
    t = max(0.0, min(1.0, value))
    return t * t * (3.0 - 2.0 * t)


class _Field:
    """Periodic gradient lattice with no dependence on Python's global RNG."""
    def __init__(self, seed):
        rng = Random(seed ^ 0x48494C4C)
        angles = [rng.random() * math.tau for _ in range(256)]
        self.grad = [(math.cos(a), math.sin(a)) for a in angles]
        keys = list(range(256))
        rng.shuffle(keys)
        self.key = keys * 2

    def noise(self, x, z):
        i, j = math.floor(x), math.floor(z)
        x -= i
        z -= j
        i &= 255
        j &= 255
        k = self.key
        g = self.grad
        left, right = k[i] + j, k[i + 1] + j
        ax, az = g[k[left]]
        bx, bz = g[k[right]]
        cx, cz = g[k[left + 1]]
        dx, dz = g[k[right + 1]]
        u = x * x * x * (x * (x * 6 - 15) + 10)
        v = z * z * z * (z * (z * 6 - 15) + 10)
        a = ax * x + az * z
        b = bx * (x - 1) + bz * z
        c = cx * x + cz * (z - 1)
        d = dx * (x - 1) + dz * (z - 1)
        return ((a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v) * 1.46

    def woodland(self, x, z, ny):
        """Broad stands broken into smaller clearings, shared with the tree bake."""
        broad = self.noise(x/156+11.1,z/153-9.4)
        wash = self.noise(x/64+1.3,z/48+29.)
        gaps = self.noise(x/24-17.,z/26+51.)
        # The first belt masks the lip of the level flying field. Thinner,
        # patchy stands break over the shoulders and fade out on the scree.
        edge = max(abs(x),abs(z))
        cover = .72 + .64*broad + .45*wash + .26*gaps
        cover += .27*(1.-_ramp((edge-265.)/93.))
        grade = .20+.80*_ramp((ny-.65)/.29)
        return _ramp(cover) * grade * (1.-_ramp((edge-408.)/340.))

    def ground(self, x, z, radius):
        n = self.noise
        dx, dz = abs(x) - 256.0, abs(z) - 256.0
        # Round the transition beyond the four corners. max(abs(x),abs(z))
        # alone would leave a visible diagonal crease extending into each hill.
        edge = math.hypot(dx, dz) if min(dx, dz) > 0 else max(dx, dz)
        if edge < 0.01:
            # Below the existing y=0 slab, then 16 mm above it at the shared lip.
            return 0.016 + edge * 0.11, 0.0

        # Broad folded bedrock. Warp the field before adding successively finer
        # strata so that the smaller gullies bend around the major landforms.
        bend = n(x/388 + 2.3, z/388 + 7.7)
        tilt = n(x/445 + 68.1, z/445 - 5.2)
        u = x + 122*bend + 24*n(x/131, z/131 + 19)
        v = z + 134*tilt + 17*n(x/97 - 2, z/97)
        broad = n(u/540, v/540)
        shoulders = n(u/234 + 13, v/234 - 4)
        folds = n((u + v*.43)/140, (v - u*.43)/197)
        crease = n(u/76 + 33, v/76)
        grain = n(u/43 - 61, v/43)
        # A lower saddle on the eastern approach leaves a way out to the next district.
        east = _ramp((x/radius - .66)/.27) * math.exp(-((z/radius + .11)/.35)**2)
        near = (38 + 20*shoulders + 14*folds) * math.exp(-((radius - 445 - 85*bend)/130)**2)
        middle = (94 + 40*broad + 42*shoulders + 15*folds) * math.exp(
            -((radius - 770 + 188*tilt + 64*shoulders)/177)**2)
        far = (174 + 62*broad + 42*shoulders + 25*folds) * math.exp(
            -((radius - 1185 - 209*bend + 121*tilt)/223)**2)
        relief = near + middle + far
        # Ridged octaves darken drainage cuts and split long, unbroken ridge lines.
        cuts = .61*abs(folds) + .30*abs(crease) + .09*abs(grain)
        relief *= (1.068 - .22*cuts) * (1 - .42*east)
        relief += (4.1 + 4.3*crease + 2.2*grain) * (1 + min(2, relief/90))
        if relief > 207:
            relief = 207 + 33*math.tanh((relief - 207)/33)
        # Avoid a visible wall behind the last tree row or a sheer outer edge at altitude.
        footing = _ramp(edge/112)
        turn_down = 1.0 - .74*_ramp((radius - 1400)/100)
        return .016 + max(.1, relief)*footing*turn_down, .52*shoulders + .32*crease + .16*grain


def _drain(x, h, z):
    """Accumulate downslope flow, incise channels gently and soften one-cell peaks."""
    n = _SPOKES
    first = len(_NEAR)
    cells = range(first*n, _STEPS*n)
    downhill = [-1] * len(h)
    slope = [0.] * len(h)
    runoff = [1.] * len(h)
    for i in cells:
        a = i - 1 if i % n else i + n - 1
        b = i + 1 if (i + 1) % n else i - n + 1
        for j in (a, b, i-n, i+n, a-n, a+n, b-n, b+n):
            if h[j] >= h[i]:
                continue
            grade = (h[i] - h[j]) / math.hypot(x[i]-x[j], z[i]-z[j])
            if grade > slope[i]:
                slope[i] = grade
                downhill[i] = j
    for i in sorted(cells, key=h.__getitem__, reverse=True):
        if downhill[i] != -1:
            runoff[downhill[i]] += runoff[i]
    for i in cells:
        incision = min(9.5, math.log(runoff[i])*min(2.05, 3.4*slope[i]))
        h[i] -= min(h[i]*.20, incision)
    for _ in range(2):
        before = h[:]
        for i in cells:
            a = i - 1 if i % n else i + n - 1
            b = i + 1 if (i + 1) % n else i - n + 1
            # The angular sample distance is shorter than the radial one.
            h[i] = (.57*before[i] + .15*(before[a] + before[b])
                    + .065*(before[i-n] + before[i+n]))
    return runoff


def ridge(site, seed):
    """Append indexed landscape sectors to a mesh.Site, with only the inner lip solid."""
    field = _Field(seed)
    n = _SPOKES
    x, h, z, tint = [], [], [], []
    directions = []
    for k in range(n):
        a = k*math.tau/n
        sx, sz = math.sin(a), math.cos(a)
        directions.append((sx, sz, 1/max(abs(sx), abs(sz))))
    for row in range(_STEPS + 1):
        t = max(0.0, (row - len(_NEAR) + 1) / (_STEPS - len(_NEAR) + 1))
        weight = t*(.49 + .51*t)
        for sx, sz, square in directions:
            if row < len(_NEAR):
                r = _NEAR[row]*square
            else:
                r = _NEAR[-1]*square*(1-weight) + _FAR*weight
            px, pz = r*sx, r*sz
            y, shade = field.ground(px, pz, r)
            x.append(px)
            h.append(y)
            z.append(pz)
            tint.append(shade)
    runoff = _drain(x, h, z)

    normals = []
    colors = []
    for i, height in enumerate(h):
        a = i - 1 if i % n else i + n - 1
        b = i + 1 if (i + 1) % n else i - n + 1
        c = i - n if i >= n else i
        d = i + n if i < _STEPS*n else i
        ux, uy, uz = x[d]-x[c], h[d]-h[c], z[d]-z[c]
        vx, vy, vz = x[b]-x[a], h[b]-h[a], z[b]-z[a]
        nx, ny, nz = uy*vz - uz*vy, uz*vx - ux*vz, ux*vy - uy*vx
        inv = 1.0/math.sqrt(nx*nx + ny*ny + nz*nz)
        normals.append((nx*inv, ny*inv, nz*inv))
        stone = _ramp((.97 - ny*inv)*3.8 + (height-78)*.004 + tint[i]*.41)
        grove = .95 + tint[i]*.42 - min(.26, math.log(runoff[i])*.066)
        # The site file expects linear colors. Let shoulders dry to warm stone,
        # while ravines remain cooler and darker beneath the distant haze.
        canopy = field.woodland(x[i],z[i],ny*inv) if max(abs(x[i]),abs(z[i])) < 748 else 0.
        colors.append(((.34 + .36*stone)*grove*(1.-.47*canopy),
                       (.438 + .19*stone)*grove*(1.-.33*canopy),
                       (.298 + .23*stone)*grove*(1.-.34*canopy), 1.0))

    # Share vertices inside each culling patch. Adjacent sectors reuse the same
    # height, normal, UV and tint samples at every border, including the wrap.
    width = n // _SECTORS
    stride = width + 1
    for first, last, mat in ((0, 4, 'grass'), (4, 29, 'wild'), (29, _STEPS, 'wild')):
        for sector in range(_SECTORS):
            start = sector*width
            k = ((first + last)//2)*n + start + width//2
            batch = site.batch((x[k], h[k], z[k]), mat)
            base = len(batch.p)//3
            indices = batch.solid if first == 0 else batch.decor
            for row in range(first, last+1):
                for offset in range(stride):
                    i = row*n + (start + offset) % n
                    batch.p.extend((x[i], h[i], z[i]))
                    batch.n.extend(normals[i])
                    batch.uv.extend((x[i], -z[i]))
                    batch.colors.extend(colors[i])
                    if row == last or offset == width:
                        continue
                    a = base + (row-first)*stride + offset
                    b, c, d = a+stride, a+stride+1, a+1
                    j = row*n + (start+offset+1) % n
                    # Select the gentler diagonal to avoid radial fans at the crests.
                    if abs(h[i] - h[j+n]) <= abs(h[i+n] - h[j]):
                        indices.extend((a,c,b, a,d,c))
                    else:
                        indices.extend((a,d,b, b,d,c))
