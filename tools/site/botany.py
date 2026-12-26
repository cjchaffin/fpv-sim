"""Northbank's windbreaks and volunteer plants. Geometry is in metres, Y up.

The four bough textures are original drawings, made from tapered branch paths
and individual folded leaves at bake time. They require no input images or
third-party Python packages. The photo textures used for the ground plants
are selected by the runtime material table.
"""
import math
from pathlib import Path
from random import Random
import struct
import zlib

from mesh import X, Y, Z, add, sub, mul, dot, norm, cross, lerp, length, rgb


def _chunk(kind, value):
    return struct.pack(">I", len(value)) + kind + value + struct.pack(">I", zlib.crc32(kind + value))


class _Atlas:
    """Small scanline rasterizer. Coordinates are local to one square tile."""

    def __init__(self, cell):
        self.cell = cell
        self.width = 2 * cell
        self.data = bytearray(bytes((68, 82, 47, 0)) * (self.width * self.width))
        self.offset = 0

    def polygon(self, points, color):
        # Work at pixel centers and use half-open spans so adjacent leaf
        # facets share exactly one boundary, even on thin foreshortened leaves.
        n = self.cell
        prev_x, prev_y = points[-1]
        edges = []
        for x, y in points:
            if abs(y - prev_y) > 1e-7:
                lo, hi = sorted((y, prev_y))
                lo = max(0, math.ceil(lo - .5))
                hi = min(n, math.ceil(hi - .5))
                if hi > lo:
                    dx = (x - prev_x) / (y - prev_y)
                    edges.append((lo, hi, x + (.5 - y) * dx, dx))
            prev_x, prev_y = x, y
        if len(edges) < 2:
            return
        buf = self.data
        stride = self.width
        base = self.offset
        pixel = bytes((*color, 255))
        for row in range(min(a[0] for a in edges), max(a[1] for a in edges)):
            xs = sorted(ax + d * row for lo, hi, ax, d in edges if lo <= row < hi)
            for i in range(0, len(xs)-1, 2):
                start = max(0, math.ceil(xs[i] - .5))
                end = min(n, math.ceil(xs[i+1] - .5))
                if end > start:
                    target = base + (row * stride + start) * 4
                    buf[target:target+(end-start)*4] = pixel * (end-start)

    def stroke(self, a, b, r, tip, color):
        x, y = b[1] - a[1], a[0] - b[0]
        size = math.hypot(x, y)
        if size < 1e-5:
            return
        x /= size
        y /= size
        self.polygon(((a[0]+r*x, a[1]+r*y), (b[0]+tip*x, b[1]+tip*y),
                      (b[0]-tip*x, b[1]-tip*y), (a[0]-r*x, a[1]-r*y)), color)

    def leaf(self, rng, origin, angle, size, width, color):
        x, y = origin
        dx, dy = math.cos(angle) * size, math.sin(angle) * size
        bend = rng.uniform(-.105, .105)
        tip = (x+dx-dy*bend, y+dy+dx*bend)
        middle = (x+dx*.54+dy*bend*.23, y+dy*.54-dx*bend*.23)
        # Different levels on the two planes suggest a fold along the midrib.
        # The skewed, slightly toothed outline survives side lighting close up.
        for side in (-1, 1):
            w = width * side * rng.uniform(.75, 1.13)
            half = [origin]
            for u, k in ((.14,.62),(.34,1),(.46,.87),(.52,1),(.81,.54)):
                f = k*w + bend*u*u
                half.append((x + dx*u - dy*f, y + dy*u + dx*f))
            half.extend((tip, middle))
            fac = 1.0 + .13 * side + rng.uniform(-.055, .055)
            self.polygon(half, tuple(min(248, int(c*fac)) for c in color))
        if size > self.cell * .029:
            self.stroke(origin, middle, .54, .26, tuple(c+14 for c in color))

    def branch(self, index):
        # Coordinates start at the stem base and increase toward the tip.
        # The four species vary in branch angle, density, leaf size and hue.
        rng = Random(0x4B494C4E + 79*index)
        n = self.cell
        self.offset = 4 * n * ((index % 2) + (index // 2)*self.width)
        palettes = ((99,115,56), (109,122,72), (79,101,55), (91,115,66))
        palette = palettes[index]
        wind = (0, .076, -.075, .015)[index]
        coverage = (.134, .155, .155, .137)[index]
        width = (.264, .18, .165, .31)[index]
        leaf_size = (.034, .030, .042, .036)[index]
        fullness = (26, 22, 29, 24)[index]
        stalk = (72, 60, 42)

        def xy(x, y):
            return (n*(.5+x+wind*y), n*(.99-y))

        def stem(p, q, r0, r1, strength, steps=4):
            result = [p]
            for i in range(1, steps+1):
                s = i / steps
                amount = n * strength * math.sin(math.pi*s)
                end = (p[0] + (q[0]-p[0])*s + rng.uniform(-amount, amount),
                       p[1] + (q[1]-p[1])*s + rng.uniform(-amount, amount))
                r = n*((1-s)*r0 + s*r1)
                before = r + n*(r0-r1)/steps
                self.stroke(result[-1], end, before, r, stalk)
                result.append(end)
            return result

        guide = [(0.,0.), (-.016,.12), (.024,.25), (-.035,.41),
                 (.007,.54), (-.05,.66), (.002,.82)]
        axis = [xy(x+rng.uniform(-.027,.027)*(y > 0), y) for x,y in guide]
        for i in range(len(axis)-1):
            stem(axis[i], axis[i+1], .013-.0018*i, .0112-.0018*i, .012)

        # Each cluster grows from a bent secondary leader. Staggering the
        # attachment heights leaves skylight gaps between neighboring fans.
        clusters = [(axis[-1], .94), (axis[-2], .72)]
        for sign in (-1, 1):
            for j, (dx, y) in enumerate(((.30,.28), (.19,.39), (.31,.54),
                                         (.15,.59), (.22,.73), (.105,.795))):
                x = sign * dx * rng.uniform(.8, 1.03) - wind*y*.74
                if index == 1 and j == 4:
                    x *= .68
                if index == 1 and j == 1:
                    x *= .28
                if index == 2 and j < 2:
                    x *= .74
                if index == 3 and j == 3:
                    x *= .28
                y += rng.uniform(-.054, .031)
                root = axis[(1, 2, 2, 3, 3, 4)[j]]
                path = stem(root, xy(x,y), .0058, .0018, .022, steps=6)
                clusters.append((path[-1], rng.uniform(.68, 1.08)))
                if j in (0, 2, 4):
                    tip = xy(x*.62, y - rng.uniform(.035,.103))
                    stem(path[2], tip, .0038, .0015, .009)
                    clusters.append((tip, rng.uniform(.56,.88)))
        if index != 1:
            clusters.append((axis[3], .61))
        if index in (2, 3):
            clusters.append((axis[4], .82))

        # Back sprays are painted first. Independent color on each shoot and
        # leaf preserves a broad value gradient without a flat wall of green.
        clusters.sort(key=lambda b: b[1])
        for (x, y), tone in clusters:
            reach = n * coverage * rng.uniform(.69, 1.17)
            kind = .75 - y/n
            for k in range(fullness):
                angle = (k*2.399963 + rng.uniform(-.34, .34))
                radius = reach * math.sqrt(rng.uniform(.13, 1.))
                droop = (.16, .35, -.4, .08)[index]
                vx, vy = math.cos(angle), (math.sin(angle)-droop)*.87
                end = (max(n*.042, min(n*.958, x + radius*vx)),
                       max(n*.042, min(n*.958, y + radius*vy)))
                path = stem((x,y), end, .00156, .00049, .014, steps=4)
                heading = math.atan2(vy, vx)
                light = (tone + .13*kind + rng.uniform(-.21,.23)) * (.82+.30*k/fullness)
                tint = rng.uniform(-13, 16)
                for i in range(11):
                    t = min(3.99, 1.12 + .271*i + rng.uniform(-.08,.08))
                    p, q = path[int(t)], path[int(t)+1]
                    at = (p[0]+(q[0]-p[0])*(t%1), p[1]+(q[1]-p[1])*(t%1))
                    a = heading + (-1 if i % 2 else 1) * rng.uniform(.47,1.47)
                    size = n * leaf_size * rng.uniform(.56,1.18)
                    # Keep a clear border so mip sampling cannot pick up the
                    # next tile, and let isolated leaves break the silhouette.
                    edge = min(at[0], at[1], n-at[0], n-at[1]) - .014*n
                    if edge < size:
                        continue
                    value = max(.27, light * rng.uniform(.77,1.25))
                    col = (max(13,min(218,round(palette[0]*value+tint))),
                           max(20,min(227,round(palette[1]*value))),
                           max(12,min(152,round(palette[2]*value-tint*.31))))
                    self.leaf(rng, at, a, size, width*rng.uniform(.38,1.13), col)

    def save(self, filename):
        stride = self.width * 4
        raw = b"".join(b"\0" + self.data[i:i+stride] for i in range(0, len(self.data), stride))
        ihdr = struct.pack(">IIBBBBB", self.width, self.width, 8, 6, 0, 0, 0)
        Path(filename).write_bytes(b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
                                    + _chunk(b"IDAT", zlib.compress(raw, 5)) + _chunk(b"IEND", b""))


def bake_canopy(filename):
    """Build one RGBA atlas in the staging area, alongside Northbank.site."""
    sheet = _Atlas(1024)
    for i in range(4):
        sheet.branch(i)
    sheet.save(filename)


def _horizontal(angle):
    return (math.cos(angle), 0., math.sin(angle))


def _batch(site, x, z, material):
    # 100 m cells contain enough vegetation to keep surface counts down,
    # while leaving most of the treeline outside the pilot's view frustum.
    return site.batch((x*.64, 0., z*.64), material)


def _wood(batch, points, radii, sides, tint, solid=False, roughness=0.0):
    """Transport one ring along a tapered, bent limb without cracks at joints."""
    prev = None
    u = None
    height = 0.
    circumference = radii[0]*math.tau*.84
    for j, center in enumerate(points):
        start = points[max(j-1, 0)]
        end = points[min(j+1, len(points)-1)]
        axis = norm(sub(end, start))
        if u is None:
            u = norm(cross(axis, Z if abs(axis[2]) < .94 else Y))
        else:
            u = norm(sub(u, mul(axis, dot(axis, u))))
        v = cross(axis, u)
        ring = []
        for i in range(sides):
            a = math.tau*i/sides
            d = add(mul(u, math.cos(a)), mul(v, math.sin(a)))
            flare = 1 + roughness * math.sin(3*a+.3) / (1+j*j)
            ring.append((add(center, mul(d, radii[j]*flare)), d))
        if prev is not None:
            top = height + length(sub(center, start))*.84
            for i in range(sides):
                k = (i+1) % sides
                s = i*circumference/sides
                t = (i+1)*circumference/sides
                batch.put((prev[i][0], prev[k][0], ring[k][0], ring[i][0]),
                          u, tint, solid, ((s,-height), (t,-height), (t,-top), (s,-top)),
                          (prev[i][1], prev[k][1], ring[k][1], ring[i][1]))
            height = top
        prev = ring


def _quad(batch, p, q, base, top, uv, tint, ns, occlusion, flexibility=0.):
    """Gradient-shaded foliage card. UV corners run from root to tip."""
    u0, v0, u1, v1 = uv
    batch.put((sub(p,base), add(p,base), add(q,top), sub(q,top)), Y, tint, False,
              ((u0,v0),(u1,v0),(u1,v1),(u0,v1)), ns)
    col = batch.colors
    for i in (-16,-12):
        for k in range(3):
            col[i+k] *= occlusion
        if flexibility:
            col[i+3] = 0.
    if flexibility:
        col[-1] = col[-5] = flexibility


def _spray(batch, rng, p, direction, span, roll, style, tint, light=1.):
    """A rooted bough, twisted around its leader, with radial crown normals."""
    axis = norm(direction)
    side = norm(cross(axis, Y if abs(axis[1]) < .995 else Z))
    across = cross(axis, side)
    u = add(mul(side, math.cos(roll)), mul(across, math.sin(roll)))
    width = mul(u, span*.5)
    end = add(p, direction)
    turn = rng.uniform(-.15, .15)
    bent = add(width, mul(cross(axis, width), turn))
    surf = norm(add(axis, mul(Y, 1.14)))
    left = norm(sub(surf, mul(u, .39)))
    right = norm(add(surf, mul(u, .39)))
    tile_x = .5*(style % 2)
    tile_y = .5*(style // 2)
    a, b = tile_x+.004, tile_x+.496
    if rng.random() > .5:
        a, b = b, a
    uv = (a,tile_y+.495,b,tile_y+.004)
    _quad(batch, p, end, width, bent, uv, mul(tint, light),
          (left, right, right, left), rng.uniform(.46, .68), min(1., span*.43))


_BARK = ('e6d9c2','eee5d0','ded5c8','cec5b4')
_TINT = ('faf8e9','f5f3e7','e5eddf','f5ebd9','ecefe7','ecdfbe')


def _tree(site, rng, x, z, height, style, close=False):
    """Forked volunteer trees close to the route, simpler leaders in the belt."""
    bark = _batch(site, x, z, 'bark')
    leaves = _batch(site, x, z, 'canopy')
    tint = rgb(rng.choice(_TINT))
    wood = rng.choice(_BARK)
    h = height
    radius = h * rng.uniform(.0128, .0183)
    thick = (1., .87, .81, 1.16)[style]
    az = rng.uniform(0., math.tau)
    tilt = mul(_horizontal(az), h*rng.uniform(.031,.12))
    p = (x, -.055, z)

    def at(v):
        # The low trunk leans slightly, then changes direction near the fork.
        sway = _horizontal(az+1.57)
        return add(add(add(p, mul(Y, v*h)), mul(tilt, v)),
                   mul(sway, h*.014*math.sin(v*6.8)))

    if close:
        levels = (0., .045, .19, .32, .46, .59, .72, .88)
        sizes = (1.67, 1.11, .94, .82, .63, .46, .24, .067)
        _wood(bark, list(map(at,levels)), [radius*s for s in sizes], 9, wood, True, .24)
        for i in range(5):
            angle = az+i*1.26+rng.uniform(-.28,.28)
            stem = at(.042)
            foot = add(p, mul(_horizontal(angle), radius*rng.uniform(2.5, 4.9)))
            _wood(bark, (stem, foot), (radius*.57, radius*.22), 5, wood)
    else:
        _wood(bark, (p, at(.39), at(.86)), (radius*1.22, radius*.74, radius*.1),
              5, wood, True, .12)

    # A golden-angle progression plus individual forks avoids flat layers
    # or the regular pairs of a Christmas-tree silhouette.
    count = rng.randrange(10,14) if close else 6
    base = rng.uniform(.21, .35)
    for i in range(count):
        v = i / (count-1)
        a = az + 2.39996*i + rng.uniform(-.28,.28)
        d = _horizontal(a)
        side = _horizontal(a+math.pi*.5)
        level = base + (.77-base)*v
        start = at(level)
        spread = h * (.134 + .07*math.sin(v*math.pi) - v*.076)
        spread *= thick * rng.uniform(.77,1.13)
        rise = h*rng.uniform(.07,.18)*(1.-.51*v)
        joint = add(add(start, mul(d, spread*.41)), mul(Y, rise*.77))
        joint = add(joint, mul(side, rng.uniform(-.23,.23)*spread))
        end = add(add(start, mul(d, spread)), mul(Y, rise))
        size = radius*(.45-.26*v)
        if close:
            _wood(bark, (start, joint, end), (size, size*.59, size*.12), 5, wood)
            for sign in (-1, 1):
                turn = a + sign*rng.uniform(.48,1.22)
                d2 = _horizontal(turn)
                fork = add(add(joint, mul(d2, spread*.54)), mul(Y, h*rng.uniform(.011,.078)))
                _wood(bark, (joint,fork), (size*.49, size*.12), 4, wood)
                for k in range(2):
                    up = rng.uniform(.33,.91) if k else rng.uniform(-.25,.36)
                    ray = norm(add(_horizontal(turn+k*sign*1.06), mul(Y, up)))
                    branch = h*rng.uniform(.104,.172)*(1-.2*v)
                    _spray(leaves, rng, fork, mul(ray, branch), branch*rng.uniform(.77,1.17),
                           rng.uniform(-1.46,1.46), style, tint, .83+.26*v)
        else:
            _wood(bark, (start,end), (size, size*.12), 3, wood)
        for k in range(3 if close else 2):
            branch = h*rng.uniform(.122,.198)*(1.-v*.16)
            if not close:
                branch *= 1.52
            ray = norm(add(_horizontal(a + (k-1)*1.25), mul(Y, rng.uniform(.26, 1.94))))
            if v > .8:
                ray = norm(add(ray, mul(Y, .89)))
            _spray(leaves, rng, end, mul(ray,branch), branch*rng.uniform(.85,1.38),
                   k*1.27+rng.uniform(-.86,.86), style, tint, .86+.34*v)
        # Fill the fork at a few different angles, with room for skylight.
        if close and i % 2 == 0:
            _spray(leaves, rng, joint, mul(Y, .212*h), .223*h,
                   a, 1 if style==1 else 3, tint, .87+.19*v)
    for i in range(4 if close else 2):
        ray = norm(add(Y, mul(_horizontal(az+2.4*i), rng.uniform(.1,.86))))
        _spray(leaves, rng, at(.82), mul(ray,h*.22), .203*h, i*1.86, style, tint, 1.14)


def _shrub(site, rng, x, z, height, style, count=6, y=-.04, exposure=1.):
    batch = _batch(site, x, z, 'canopy')
    az = rng.uniform(0, math.tau)
    tint = mul(rgb(rng.choice(_TINT)), exposure)
    for i in range(count):
        angle = az + 2.4*i
        slope = (.16 + i*.25) * rng.uniform(.58, 1.15)
        ray = norm(add(Y, mul(_horizontal(angle), slope)))
        h = height * rng.uniform(.82, 1.12)
        p = (x,y,z)
        _spray(batch, rng, p, mul(ray,h), h*rng.uniform(.64,1.15), az+i*2.08, style, tint,
               1.05-i*.044)


def _windbreak(site, seed):
    rng = Random(seed ^ 0x414C4445)
    # Retain the actual eroded heights, including the adjustments made by the
    # drainage pass. These distant sprays never generate collision triangles.
    banks = set()
    for (_,_,key), batch in site.chunks.items():
        if key != 'wild':
            continue
        for p in zip(batch.p[0::3],batch.p[1::3],batch.p[2::3]):
            x, y, z = p
            if 275 < max(abs(x),abs(z)) and x*x+z*z < 431**2:
                banks.add(p)
    outer = Random(seed ^ 0x4F555445)
    for x,y,z in sorted(banks):
        drift = math.sin(x*.068 + z*.032) + .82*math.cos(z*.083 - x*.024)
        belt = .87*math.cos(x*.019 - z*.078) + .91*math.sin(x*.037+z*.059)
        if outer.random() < .139 + drift*.12 + belt*.137:
            h = outer.uniform(7.,16.) + 1.38*drift
            _shrub(site, outer, x,z, h, outer.randrange(4), 3,
                   y-h*.19, outer.uniform(.41,.72))

    # Overlapping stands vary in width, height and age. Preserve gaps in the
    # boundary to show the foot of the hills beyond the last row of trunks.
    for side in range(4):
        normal = _horizontal(side*math.pi*.5)
        along = cross(Y,normal)
        for i in range(82):
            t = (i+rng.random())*5.82-238.62
            wave = .55*math.sin(.049*t+side*2.) + .48*math.sin(.117*t+.41*side)
            depth = 236 + rng.uniform(-12,10) + wave*6
            x,_,z = add(mul(normal,depth), mul(along,t))
            style = (i//7 + side) % 4 if rng.random()<.69 else rng.randrange(4)
            if rng.random() + wave*.23 > .06:
                _tree(site, rng, x,z, rng.uniform(9.,19.)+wave*3., style)
            for j in range(rng.randrange(1,4)):
                a = t + rng.uniform(-4.,4.)
                dist = max(217., min(253., depth + rng.uniform(-13.,13.)))
                x,_,z = add(mul(normal,dist), mul(along,a))
                _shrub(site, rng, x,z, rng.uniform(.86,4.8), style, 5)

    # Mid-distance groves sit outside the rail and mill reservations. Keep
    # the whole sight line north and south of the test-field launch open.
    groves = [(-191,-163),(-154,-188),(-66,-108),(-18,-108),
              (-7,-206),(58,-206),(178,-175),(184,101),(125,149),
              (74,131),(133,95),(86,78),(-87,111),(-164,145),(-116,181)]
    for gx,gz in groves:
        angle = rng.random()*math.tau
        count = rng.randrange(4,9)
        for i in range(count):
            az = angle + i*2.4
            # Keep the two small copses clear of the cooling-shell entry
            # and flatten the two northern groves against the back verge.
            spread = 2.22 if gz == -108 else 5.0
            depth = 1.0 if gz == -206 else spread
            x = gx + math.cos(az)*math.sqrt(i)*spread
            z = gz + math.sin(az)*math.sqrt(i)*depth
            if (abs(x)<67 and z>85) or (x<-92 and z<96 and z>-137):
                continue
            _tree(site, rng, x,z, rng.uniform(6.,15.), rng.randrange(4))
            for j in range(3):
                margin = 1.62 if gz in (-108,-206) else 4.
                _shrub(site, rng, x+rng.uniform(-margin,margin), z+rng.uniform(-margin,margin),
                       rng.uniform(.62,2.9), rng.randrange(4))


def _yard_trees(site, seed):
    rng = Random(seed ^ 0x59415244)
    # The central +/- 6 m approach, both open side bays, gaps between the
    # process drums, west rack line and launch pads stay free of woody growth.
    trees = [(-16.4,44.9,7.8,1),(-20.7,36.2,8.6,2),(-14.2,58.6,4.1,0),
             (20.4,35.9,7.45,0),(22.46,48.1,3.96,1),(22.,64.1,4.85,3),
             (-25.7,71.4,8.3,0),(-51.6,78.3,8.5,1),(-76.2,73.2,11.3,2),
             (-81.2,69.6,6.35,3),(-18.97,28.,5.2,1),(-20.35,-11.3,6.7,0),
             (20.6,27.4,5.7,1),(21.,-25.3,6.3,2),(-18.6,-36.9,7.8,3),
             (16.9,-37.4,6.4,0),(-30.6,-47.3,6.5,1),(36.6,-31.9,6.35,0),
             (73.8,32.8,8.4,3),(77.5,30.,5.8,1),(74.9,-28.5,9.2,0),
             (82.6,14.4,9.5,2),(-76.,-38.,9.9,0)]
    for x,z,h,style in trees:
        _tree(site, rng, x,z,h,style, True)
        for i in range(rng.randrange(3,8)):
            a = rng.uniform(0,math.tau)
            d = rng.uniform(.41,2.22)
            sx, sz = x + d*math.cos(a), z + d*math.sin(a)
            if abs(sx)<18.35 and abs(sz)<32.4:
                continue
            _shrub(site, rng, sx,sz, rng.uniform(.47,1.65), rng.choice((0,2,3)))


def _rect(x0,y0,x1,y1):
    return tuple(v / 1024. for v in (x0,y0,x1,y1))


# Isolated regions of the grass and nettle texture sheets. Several grass
# clumps have very different aspect ratios and root heights in the scan.
_GRASS = ((_rect(196,902,511,761), 2.17), (_rect(601,873,810,778), 2.02),
          (_rect(245,1007,504,914), 2.57), (_rect(588,1014,806,905), 1.78))
_REED = _rect(486,600,604,312)
_LEAF = (_rect(362,878,612,631), _rect(203,746,14,565), _rect(198,261,15,54))
_DRY = ('f4dda2','e1c686','faefc0','e9d29b')
_GREEN = ('dbdfb2','e0e8bf','dee2c7','d6dcad','eeebcd')


def _leaf(batch, rng, p, vec, side, scale, tint, facing):
    # Two of the scans point left instead of up. Exchange the texture axes
    # on those leaves to attach their short petioles to the growing stem.
    idx = rng.randrange(len(_LEAF))
    a,b,c,d = _LEAF[idx]
    q = add(p, vec)
    width = mul(norm(side), scale*.47)
    w = add(width, mul(facing, rng.uniform(-.12,.12)*scale))
    normal = norm(add(mul(facing, .84), mul(Y,.38)))
    points = (sub(p,width), add(p,width), add(q,w), sub(q,w))
    uv = ((a,b),(c,b),(c,d),(a,d)) if idx==0 else ((a,b),(a,d),(c,d),(c,b))
    batch.put(points, normal, tint, False, uv)


def _mound(site, rng, x, z, size, dry, dense=False):
    tuft = _batch(site,x,z,'tuft')
    tint = rgb(rng.choice(_DRY if dry else _GREEN))
    angle = rng.uniform(0, math.tau)
    p = (x, -.011-size*.03, z)
    for i in range(3 if dense else 2):
        uv, ratio = rng.choice(_GRASS)
        a = angle + i*(1.08 if dense else 1.57) + rng.uniform(-.18,.18)
        side = _horizontal(a)
        normal = _horizontal(a+1.57)
        h = size*rng.uniform(.74,1.18)
        spread = h*rng.uniform(.37,.57)*ratio
        tip = add(add(p, mul(Y,h)), mul(normal, h*rng.uniform(-.29,.26)))
        base = mul(side, spread*.82)
        end = add(mul(side,spread),mul(Y,h*rng.uniform(-.12,.12)))
        ns = (normal, normal, norm(add(normal, mul(Y,.73))), norm(add(normal,mul(Y,.73))))
        _quad(tuft, p,tip,base,end,uv,tint,ns,.35)
    if dense and rng.random() < .43:
        for j in range(3):
            a = angle + j*2.4
            h = size*rng.uniform(1.32,1.89)
            side = mul(_horizontal(a),h*.21)
            normal = _horizontal(a+1.57)
            end = add(add(p,mul(Y,h)),mul(side,rng.uniform(-.27,.78)))
            _quad(tuft,p,end,side,side,_REED,rgb('ffebc2'),(normal,)*4,.57)
    if dense and not dry and rng.random() < .45:
        ivy = _batch(site,x,z,'ivy')
        for i in range(7):
            d = _horizontal(angle+i*2.3999)
            side = cross(Y,d)
            h = size*rng.uniform(.34,.77)
            up = rng.uniform(.21,.91)
            growth = mul(norm(add(d,mul(Y,up))), h)
            _leaf(ivy,rng,p,growth,side,h,tint,norm(sub(Y,mul(d,up))))


def _strip(site, rng, x, z, x1, z1, width, height, count):
    """Seed clumps along joints and neglected wall edges, in patches."""
    dx, dz = x1-x, z1-z
    dist = math.hypot(dx,dz)
    ux, uz = dx/dist, dz/dist
    phase = rng.uniform(0,math.tau)
    for i in range(count):
        t = (i+rng.random())/count
        density = .58*math.sin(dist*t*.98+phase) + .42*math.sin(dist*t*.47-phase)
        if density < -.52 and rng.random() < .74:
            continue
        offset = (rng.uniform(-.86,.86) + .39*math.sin(dist*t*1.22-phase))*width
        cx = x + dx*t + uz*offset
        cz = z + dz*t - ux*offset
        dry = rng.random() < .29
        h = height * rng.uniform(.51,1.13) * (.91+.28*density)
        _mound(site,rng,cx,cz,h,dry,True)
        for j in range(rng.randrange(2,6)):
            a = rng.uniform(-1.,1.)
            b = rng.uniform(-.28,.28)*width
            d = a*min(.89,width+.19)
            _mound(site,rng,cx+ux*d+uz*b,cz+uz*d-ux*b,
                   h*rng.uniform(.23,.71)*(1.05-.35*abs(a)),dry)


def _ground(site, seed):
    rng = Random(seed ^ 0x52454544)
    # Each run follows a particular feature of the yard. Avoid random grass
    # across the floor of the hall, doorways or the center of launch pads.
    strips = [
        # Turbine apron, broken joints and the curb around the barrels.
        (-17.74,33.,-7.4,32.85,.53,.59,44), (7.5,32.84,17.77,33.12,.56,.56,40),
        (-8.65,35.32,-16.34,35.32,.14,.26,14), (10.14,35.32,17.,35.32,.15,.33,13),
        (-14.2,43.6,-16.81,46.4,1.2,.63,26), (-13.24,43.6,-11.61,43.58,.21,.3,8),
        (-20.,38.6,-17.2,39.6,.57,.54,13), (-16.85,47.1,-7.06,47.12,.11,.22,15),
        (17.,47.12,12.72,47.14,.14,.26,9), (15.6,50.7,21.,51.7,.47,.57,26),
        (22.4,48.,25.5,43.1,.97,.62,24), (25.6,41.28,27.96,41.58,.47,.38,12),
        (19.4,35.36,21.8,38.6,1.07,.64,23), (-21.,44.,-16.4,44.7,.82,.61,22),
        (-15.67,58.87,-8.35,58.87,.24,.37,19), (8.68,58.88,12.,58.88,.13,.23,8),
        (-14.12,65.14,-9.35,65.14,.1,.15,11), (10.96,65.14,13.87,65.14,.1,.17,9),
        (-22.2,53.4,-17.67,62.4,1.67,.65,31), (16.77,37.48,20.64,39.54,.75,.67,22),
        (-31.44,60.52,-31.25,72.6,.39,.47,38), (24.33,53.4,24.35,67.87,.36,.54,39),
        (-40.88,74.6,-36.7,76.78,.61,.57,12), (30.33,57.4,30.39,69.2,.31,.49,21),
        # Process stacks and the shadow under the pipe racks.
        (-83.,40.97,-51.,40.97,.88,.71,64), (-42.,40.95,-22.,40.95,.72,.64,37),
        (-83.,54.3,-51.,54.3,.74,.74,53), (-39.,54.3,-23.,54.3,.54,.66,36),
        (-30.,26.,-60.,26.,.78,.54,52), (-77.,24.,-84.7,22.,.8,.71,18),
        (-56.,-25.,-28.,-24.,.82,.48,41), (-50.,-13.,-36.,-13.,.65,.61,37),
        (-59.,-54.64,-15.,-54.64,.58,.54,52), (35.,-41.8,76.,-41.8,.88,.55,66),
        (34.,29.68,73.,29.68,.74,.72,72), (72.7,14.1,72.7,29.,.75,.62,27),
        (33.,13.,73.,13.,.38,.44,44), (73.65,7.6,73.65,-22.3,.7,.6,55),
        (34.7,-23.,73.,-23.,.68,.61,65), (34.6,7.47,34.6,-18.7,.4,.41,37),
        # West siding. The track centers and through route remain unobstructed.
        (-193.53,6.3,-190.6,7.56,.44,.42,11), (-193.63,22.6,-190.42,21.6,.6,.51,14),
        (-154.05,-25.,-154.12,-10.,.48,.66,38)]
    for x in (-178.1,-173.8,-168.2,-163.8):
        strips.append((x,40.,x,69.,.51,.38,44))
    for sign in (-1,1):
        # Only the solid side bays grow dense brush. Keep the three large
        # freight openings readable from either side at speed.
        for z in (-28.,-12.,-4.,12.,28.):
            strips.append((sign*18.92,z-3.2,sign*18.92,z+3.2,.53,.6,23))
        strips.append((sign*7.62,-32.91,sign*17.91,-32.86,.57,.61,28))
    for args in strips:
        _strip(site,rng,*args)
    # Water collects in the joint outside the cooling tower. Broken arcs
    # stop short of all four entrances and leave the cardinal lines clear.
    curb = Random(seed ^ 0x434F4F4C)
    for quadrant in range(4):
        for patch in range(4):
            center = quadrant*math.pi*.5 + .32 + .31*patch + curb.uniform(-.085,.085)
            dry = curb.random() < .43
            for i in range(curb.randrange(4,9)):
                offset = curb.uniform(-.08,.08)
                radius = curb.uniform(36.17,36.71)
                x = -44. + radius*math.cos(center+offset)
                z = -155. + radius*math.sin(center+offset)
                height = curb.uniform(.16,.48)*(1.-6.*abs(offset))
                _mound(site,curb,x,z,height,dry,i%3==0)


def _creeper(site, rng, base, outward, height, spread, strands):
    """Fan vines along a wall with a shallow woody stem and alternating leaves."""
    x, _, z = base
    side = cross(Y,outward)
    bark = _batch(site,x,z,'bark')
    ivy = _batch(site,x,z,'ivy')
    sign = math.copysign(1.,height)
    for j in range(strands):
        drift = (j+.5)*2/strands-1
        wave = rng.random()*6.28
        reach = height * rng.uniform(.69,1.) * (1.-.26*abs(drift))
        nodes = max(3, round(abs(reach)/.131))
        stem_tint = rng.choice(('c5c89c','c4ba89','bbac82'))
        green = rgb(rng.choice(('e7eabc','e4d59f','deedbf','f4efd7','caf1cf')))
        depth = rng.uniform(.009,.044)
        origin = add(add(base,mul(side,drift*spread*.4)),mul(outward,depth))
        p = origin
        for n in range(1,nodes+1):
            t = n/nodes
            sway = math.sin(wave+n*.32)*.104 + math.sin(wave*1.38+n*.84)*.025
            offset = drift*t*spread*.64 + sway
            q = add(add(origin, mul(Y,t*reach)), mul(side,offset))
            q = add(q,mul(outward, .008*math.sin(n*.37)))
            w = mul(side, .011*(1.-.68*t))
            quad = (sub(p,w), add(p,w), add(q,w), sub(q,w))
            if sign < 0:
                quad = quad[::-1]
            bark.put(quad,outward,stem_tint,False)
            scale = rng.uniform(.148,.27)*(1.-t*t*.34)
            for k in range(1+int(rng.random() < .64)):
                turn = 1. if (n+k)%2 else -1.
                axis = norm(add(mul(side,turn), mul(Y,rng.uniform(-1.24,.43))))
                vec = mul(axis,scale)
                vec = add(vec,mul(outward,rng.uniform(.021,.123)))
                at = lerp(p,q,rng.uniform(.32,.83))
                _leaf(ivy,rng,at,vec,cross(axis,outward),scale,
                      mul(green, rng.uniform(.51,.98) + .22*t),outward)
            p = q


def _walls(site, seed):
    rng = Random(seed ^ 0x495659)
    for face in (-1,1):
        front = mul(Z,face)
        for sign in (-1,1):
            # Brick piers between the fluted panels and corner buttresses.
            # Keep the turbine signs, windows and door jambs clear.
            established = sign != face
            _creeper(site,rng,(sign*16.66,.01,32.22*face),front,
                     7.91 if established else 4.3,.84,8)
            _creeper(site,rng,(sign*6.94,.01,32.23*face),front,
                     2.71 if established else 1.13,.59,5)
            if established:
                _creeper(site,rng,(sign*16.54,16.22,32.21*face),front,
                         -2.47,.88,6)
                for dx,reach in ((14.43,1.51), (13.36,1.08), (12.26,.62)):
                    _creeper(site,rng,(sign*dx,.02,32.22*face),front,reach,.66,5)
        side = mul(X,face)
        for z in (-28.6,-11.2,-4.5,11.8,29.):
            _creeper(site,rng,(face*18.23,.01,z),side,
                     rng.uniform(2.47,5.28),rng.uniform(.71,1.61),7)


def grow(site, seed):
    """Populate a completed Northbank site without adding solids to the routes."""
    _windbreak(site,seed)
    _yard_trees(site,seed)
    _ground(site,seed)
    _walls(site,seed)
