"""Decorative coastline for Estuary. Bearings clockwise from north, metres, Y up."""
from math import atan2, cos, floor, radians, sin, tau
from random import Random

from mesh import Site, Y, cross, dot, lerp, mul, norm, rgb, sub, yaw

# bearing, tidal line radius, near shoulder, middle ridge and distant divide.
# The low north-east valley holds the town. The west channel opens to the sea.
_PROFILE = (
    (0, 949, 29, 111, 148), (13, 767, 48, 93, 173), (23, 814, 30, 60, 118),
    (37, 931, 46, 79, 132), (48, 956, 38, 102, 128), (59, 844, 53, 87, 166),
    (70, 717, 31, 63, 172), (83, 943, 11, 58, 131), (102, 974, 9, 36, 76),
    (119, 818, 28, 55, 100), (135, 923, 43, 109, 159), (143, 980, 36, 81, 140),
    (161, 745, 29, 68, 87), (172, 721, 10, 37, 71), (185, 928, 11, 28, 52),
    (208, 747, 42, 89, 116), (221, 936, 36, 66, 98), (235, 922, 17, 42, 47),
    (266, 973, 15, 40, 60), (293, 726, 19, 45, 57), (306, 891, 42, 96, 110),
    (324, 920, 88, 126, 207), (342, 729, 62, 114, 162), (360, 949, 29, 111, 148)
)
# Ordered points on a cross section through shingle, scrub, fields and ridges.
# Independent envelopes let each ridge recede behind the next.
_TRANSECT = (
    (-9, 0, 0, 0), (0, 0, 0, 0), (4, 0, 0, 0), (10, .08, 0, 0),
    (21, .19, 0, 0), (37, .29, 0, 0), (57, .48, 0, 0), (82, .69, 0, 0),
    (108, .84, 0, 0), (136, 1, 0, 0), (161, .91, 0, 0), (192, .66, 0, 0),
    (228, .42, .18, 0), (266, .27, .46, 0), (312, .08, .83, 0),
    (359, 0, 1, 0), (394, 0, .89, 0), (430, 0, .68, 0), (484, 0, .52, .12),
    (530, 0, .37, .44), (598, 0, .18, .78), (651, 0, 0, 1),
    (710, 0, 0, .84), (782, 0, 0, .39), (844, 0, 0, 0)
)
_SECTORS = 16
_SPOKES = 576
_INK, _ZINC, _LINEN = '293e46', '788889', 'cfc9ab'
_CARGO = ('904b37', '3d626b', 'b88242', '617567', 'a39a82')


def _fade(t):
    t = min(1., max(0., t))
    return t*t*(3-2*t)


def _profile(deg):
    for a, b in zip(_PROFILE, _PROFILE[1:]):
        if deg < b[0]:
            t = _fade((deg-a[0]) / (b[0]-a[0]))
            return tuple(x+(y-x)*t for x, y in zip(a[1:], b[1:]))


class _Coast(Site):
    """Index by bearing so each material has at most sixteen culling patches."""
    def __init__(self, target):
        self.target = target
        self.centres = [(1160*sin(a), 0, -1160*cos(a))
                        for a in ((i+.5)*tau/_SECTORS for i in range(_SECTORS))]

    def batch(self, p, mat):
        k = floor(atan2(p[0], -p[2])*_SECTORS / tau) % _SECTORS
        return self.target.batch(self.centres[k], mat)


class _Noise:
    def __init__(self, seed):
        rng = Random(seed ^ 0x6857)
        self.grid = [[rng.uniform(-1, 1) for _ in range(64)] for _ in range(64)]

    def __call__(self, x, z):
        i, j = floor(x), floor(z)
        u, v = _fade(x-i), _fade(z-j)
        a, b = self.grid[j % 64], self.grid[(j+1) % 64]
        return ((a[i % 64]*(1-u) + a[(i+1) % 64]*u)*(1-v)
                + (b[i % 64]*(1-u) + b[(i+1) % 64]*u)*v)


def _bank(noise, k):
    theta = k*tau/_SPOKES
    x, z = sin(theta), -cos(theta)
    angle = k*360/_SPOKES
    shore, low, mid, far = _profile(angle)
    cove = noise(x*10, z*10)
    delta = noise(x*33, z*33)
    shore += cove*49 + delta*17 + noise(x*93, z*93)*5
    # Keep the tips out of the square even where the coast bends around it.
    shore = max(shore, 610/max(abs(x), abs(z)))
    sea = _fade((angle-227)/21)*_fade((291-angle)/15)
    previous = 0
    for j, (r, u, v, w) in enumerate(_TRANSECT):
        # Shoals follow the waterline. Inland, each ridge bends across it.
        a, b = x*(shore+r), z*(shore+r)
        wide = noise(a/176, b/176)
        fold = noise((a+.23*b)/78, (b-.36*a)/106)
        cut = noise(a/29, b/39)
        distance = shore + r + _fade(r/290)*(45*wide+12*fold)
        radius = max(previous+2, min(distance, 1870-9*(len(_TRANSECT)-1-j)))
        previous = radius
        # Ease all three profiles into the mouth of the estuary at different
        # speeds so they overlap on the way down to the waterline.
        relief = (low*u*(1-sea) + mid*v*(1-sea**2) + far*w*(1-sea**3))
        relief *= 1 + .16*wide + .14*fold - .11*abs(cut)
        height = (-7, -2.2, -.65)[j] if j < 3 else .14 + relief + (1.1*cut+fold)*_fade(r/22)
        if j == len(_TRANSECT)-1:
            height = -12
        height -= sea*8
        yield (radius*x, height, radius*z)


def _shade(noise, p, j, n):
    x, h, z = p
    stain = noise(x/51, z/43)
    gap = noise(x/165+31, z/137)
    if j < 3:
        return lerp(rgb('252f32'), rgb('7a7058'), (j/2)*(.75+stain*.24))
    wood = lerp(rgb('173f33'), rgb('83894d'), _fade(.41+.42*gap+.29*stain))
    rock = lerp(rgb('514f43'), rgb('777256'), .5+.35*stain)
    cover = lerp(wood, rock, _fade((.97-n[1])*4 + gap*.24))
    return lerp(cover, rgb('405260'), .68*_fade((j-12)/10))


def _terrain(s, seed):
    noise = _Noise(seed)
    cols = [list(_bank(noise, k)) for k in range(_SPOKES)]
    size = len(_TRANSECT)
    normals = []
    for k, col in enumerate(cols):
        left, right = cols[k-1], cols[(k+1) % _SPOKES]
        ns = []
        for j, p in enumerate(col):
            rise = sub(col[min(j+1, size-1)], col[max(j-1, 0)])
            ns.append(norm(cross(sub(right[j], left[j]), rise)))
        normals.append(ns)
    # A sharp valley can tilt an averaged normal behind one of its faces.
    # Lift only the affected normals, sharing the correction across seams.
    for k, col in enumerate(cols):
        following = (k+1) % _SPOKES
        other = cols[following]
        for j in range(size-1):
            a, c = (k, j), (following, j)
            d, e = (following, j+1), (k, j+1)
            if abs(col[j][1]-other[j+1][1]) < abs(other[j][1]-col[j+1][1]):
                tris = ((a,c,d), (a,d,e))
            else:
                tris = ((a,c,e), (c,d,e))
            for tri in tris:
                u, v, w = (cols[i][t] for i, t in tri)
                f = cross(sub(v, u), sub(w, u))
                for i, t in tri:
                    n = normals[i][t]
                    if dot(f, n) < .01*f[1]:
                        normals[i][t] = norm((n[0], n[1]+.02-dot(f, n)/f[1], n[2]))
    width = _SPOKES//_SECTORS
    for sector in range(_SECTORS):
        b = s.batch(s.centres[sector], 'rock')
        base = len(b.p)//3
        for offset in range(width+1):
            k = (sector*width+offset) % _SPOKES
            for j, p in enumerate(cols[k]):
                n = normals[k][j]
                x, y, z = p
                b.p.extend(p)
                b.n.extend(n)
                # Rotate the aerial scan and bend its metre coordinates along
                # the slope. Vertex tints handle broad changes in vegetation.
                b.uv.extend((x*.34-z*.24+5.6*noise(x/37, z/34),
                             x*.24+z*.34-y*.13+6.2*noise(x/42, z/31)))
                b.colors.extend((*_shade(noise, p, j, n), 1))
                if offset == width or j == size-1:
                    continue
                a = base+offset*size+j
                c, d, e = a+size, a+size+1, a+1
                other = cols[(k+1) % _SPOKES]
                if abs(p[1]-other[j+1][1]) < abs(other[j][1]-cols[k][j+1][1]):
                    b.decor.extend((a,d,c, a,e,d))
                else:
                    b.decor.extend((a,e,c, c,e,d))
    return cols


def _groves(s, cols, rng):
    """Interlocking crowns rooted in the lower slopes and saddle clearings."""
    for _ in range(157):
        a = rng.randrange(_SPOKES)
        if 371 <= a <= 462 or 115 <= a <= 180:
            continue
        j = rng.choice((4, 5, 6, 7, 9, 11, 13))
        if 30 < a < 96 and j in (5, 7):
            continue
        pine = rng.random() < .53
        tone = rgb(rng.choice(('284033', '395637', '324e45') if pine else
                              ('607435', '78814a', '4e7037', '657849')))
        for i in range(rng.randint(5, 15)):
            k = (a+i//2) % _SPOKES
            row = j+rng.randrange(2)
            x, h, z = cols[k][row]
            if h < 1:
                continue
            x += rng.uniform(-3.6, 3.6)
            z += rng.uniform(-3.6, 3.6)
            # Root each cluster below its downhill edge, including on
            # escarpments that fall away between adjacent columns.
            root = min(cols[m % _SPOKES][t][1] for m in range(k-3,k+4)
                       for t in range(row-2,row+3))-6
            height = rng.uniform(6, 14) if pine else rng.uniform(5, 12)
            radius = rng.uniform(3.1, 5.5) if pine else rng.uniform(5.5, 8.2)
            b = s.batch((x, h, z), 'rock')
            base = len(b.p)//3
            color = mul(tone, rng.uniform(.66, 1.23))
            start = rng.random()*tau
            for ring in range(2):
                r = radius if not ring else radius*(.66 if pine else .95)
                y = root if not ring else h+height*(.40 if pine else .67)
                for m in range(5):
                    t = start + m*tau/5
                    dx, dz = cos(t), sin(t)
                    b.p.extend((x+r*dx, y, z+r*dz))
                    b.n.extend(norm((dx, .2 if not ring else .64, dz)))
                    b.uv.extend((x+r*dx, z+r*dz-y))
                    b.colors.extend((*mul(color, .52 if not ring else 1.), 1))
            b.p.extend((x-radius*.23, h+height, z+radius*.13))
            b.n.extend(Y)
            b.uv.extend((x, z-h-height))
            b.colors.extend((*mul(color, 1.3), 1))
            for m in range(5):
                q, r = base+m, base+(m+1) % 5
                b.decor.extend((q,r,q+5, r,r+5,q+5, q+5,r+5,base+10))


class _Parcel:
    """A local frontage looking back toward the water."""
    def __init__(self, s, origin, bearing):
        self.s, self.origin = s, origin
        self.axes = yaw(-bearing)

    def at(self, x, y, z):
        a, b, c = self.origin
        u, _, v = self.axes
        return a+x*u[0]+z*v[0], b+y, c+x*u[2]+z*v[2]

    def box(self, x, y, z, w, h, d, tint):
        self.s.box(self.at(x, y, z), (w, h, d), 'paint', tint, False, self.axes)

    def spar(self, a, b, width, tint, depth=None):
        self.s.beam(self.at(*a), self.at(*b), width, depth, 'paint', tint, False)

    def band(self, x, y, z, w, h, tint):
        self.s.face([self.at(x+i*w/2, y+j*h/2, z) for i,j in
                     ((-1,-1), (1,-1), (1,1), (-1,1))], 'paint', tint, False)


def _town(s, cols, rng):
    """Gabled streets follow the water. Taller blocks sit on two shoulders."""
    tile = ('733b2e', '884332', '765e4c', '393f43', '546064')
    render = ('887861', 'b5a282', '858984', '9a674a', '7b817e', 'ab8653')
    for j, begin, end in ((3,34,86), (5,28,91), (7,36,86), (9,49,74)):
        k = begin
        while k < end:
            if j == 7 and abs(k-55) < 2:
                k += 1
                continue
            frame = _Parcel(s, cols[k][j], tau*k/_SPOKES+rng.uniform(-.41, .34))
            w, d = rng.uniform(7, 12), rng.uniform(8, 13)
            h, roof = rng.choice((4, 6, 8, 11)), rng.choice(tile)
            frame.box(0, h*.5-5, 0, w, h+10, d, rng.choice(render))
            for sign in (-1, 1):
                frame.spar((0, h, sign*(d*.5+.6)), (0, h+2.8, 0), w+1, roof, .8)
            for y in range(h-2, 1, -3):
                frame.band(0, y, d*.5+.09, w*.71, 1.32, _INK)
            if rng.random() < .38:
                frame.box(w*.25, h+2.5, 0, 1.2, 4.4, 1.2, '77473b')
            k += rng.choice((1, 1, 2, 2, 3))

    # Two uneven groups frame the older waterfront. Mix glazed vertical bays,
    # continuous balconies and set-back roof terraces.
    blocks = ((23,6,16,19), (26,9,28,25), (29,8,33,20), (30,11,44,19),
              (32,6,17,22), (34,9,55,17), (37,10,34,24), (41,8,18,23),
              (47,10,16,28), (55,7,12,20), (67,12,16,18), (73,8,22,19),
              (75,10,19,27), (78,8,34,17), (81,10,23,21), (83,6,16,25),
              (88,7,25,16), (93,8,14,19))
    for k, j, h, w in blocks:
        f = _Parcel(s, cols[k][j], tau*k/_SPOKES+rng.uniform(-.52,.48))
        d = rng.uniform(12, 20)
        f.box(0, h*.5-8, 0, w, h+16, d, rng.choice(render))
        f.box(-w*.2, h+1.6, 0, w*.45, 3.2, d*.64, _ZINC)
        if k % 3 == 1:
            for i in (-1, 0, 1):
                f.band(w*.29*i, h/2, d/2+.1, w*.18, h*.88, '314c55')
        else:
            for y in range(h-3, 0, -4):
                f.band(0, y, d/2+.1, w*.78, 1.74, '415560')
            f.box(w*.42, .5*h, 0, .20*w, h+1, d+1, _ZINC)
        if h >= 25:
            f.box(-w*.62, h*.18, 0, w*.43, h*.63, d+4, '585742')

    # A sea wall follows the actual shoreline, interrupted by an inlet.
    for start, end in ((32,54), (58,86)):
        for k in range(start, end):
            def edge(i):
                x, _, z = cols[i][1]
                f = _Parcel(s, (x, 0, z), tau*i/_SPOKES)
                return f.at(0,-4,8), f.at(0,1,8), f.at(0,1,-5)
            a,b,c = edge(k)
            d,e,g = edge(k+1)
            s.face((a,d,e,b), 'paint', '555754', False)
            s.face((b,e,g,c), 'paint', '928877', False)

    # Two small ferry fingers extend from the irregular waterfront.
    for k, length in ((51, 46), (74, 32)):
        f = _Parcel(s, cols[k][1], tau*k/_SPOKES)
        f.box(0, 1.63, length/2, 8, 3.14, length+14, _ZINC)
        f.box(0, .7, length+6, 29, 1.4, 6, _INK)
        for side in (-1, 1):
            f.box(11*side, 1.4, length+9, 1.1, 6, 1.1, _LINEN)


def _crane(f, x, height, reach, color):
    for dx in (-8, 8):
        for z in (4, 28):
            f.spar((x+dx, 1.3, z), (x+dx*.50, 23, 16+(z-16)*.58), 2.2, color)
        f.spar((x+dx, 9, 8), (x+dx, 9, 24), 1.1, color)
    f.box(x, 23, 15, 14, 3, 21, _INK)
    f.box(x, 26, 15, 11, 3, 31, color)
    for dx in (-4, 4):
        f.spar((x+dx, 25, 24), (x+dx, height, 9), 1.6, color)
        f.spar((x+dx, 25, 1), (x+dx, height, 9), 1.6, color)
        for tip in (reach, 41, -17):
            f.spar((x+dx, height-1, 9), (x+dx, 28, tip), .32, _INK)
        f.box(x+dx, 28, (reach-21)/2, 1.8, 2.3, reach+21, color)
    f.box(x, height, 9, 11, 2.3, 2.3, _LINEN)
    f.box(x, 30, -14, 9, 4.6, 11, _ZINC)
    f.box(x, 25, 39, 6, 4, 6, _LINEN)
    for dx in (-2, 2):
        f.box(x+dx, 19, 52, .29, 17, .29, _INK)
    f.box(x, 10.5, 52, 11, 1.4, 2.2, color)


def _harbour(s, rng):
    f = _Parcel(s, (784, 0, 49), tau/4)
    f.box(0, -1, -47, 362, 5, 159, '555a55')
    f.box(0, .95, 32.7, 362, 1.1, 1.1, '958875')
    for x in range(-172, 175, 12):
        f.box(x, -.76, 33.4, 1.32, 5.1, 1.7, _INK)
    for x, height, reach, tint in ((-127, 45, 75, 'ae5d3d'), (-70, 51, 84, 'a95738'),
                                   (22, 39, 68, '53707c'), (129, 43, 76, '4a6876')):
        _crane(f, x, height, reach, tint)
    for i in range(5):
        x = -144+i*72
        h = rng.choice((11, 17, 21))
        f.box(x, h/2+1, -77, 62, h, 71, rng.choice(('998879', '7e908d', '7b8380')))
        f.band(x, h-2, -41.42, 57, 2.7, _INK)
        for sign in (-1, 1):
            f.spar((x,h+5,-77), (x,h+1, -77+sign*37), 64, _ZINC, 1.4)
        for off in (-20, 0, 20):
            f.band(x+off, 4, -41.39, 10, 5.3, '394451')
    for j in range(3):
        for i in range(24):
            if rng.random() < .28:
                continue
            x = i*14-161
            for n in range(rng.randint(1, 3)):
                f.box(x, 3+n*3, -6-11*j, 13.3, 2.92, 8.9, rng.choice(_CARGO))


def _ship(s, x, z, angle, length, rng):
    """A stern deckhouse, bow flare, cargo, rails and a mast."""
    f = _Parcel(s, (x, 0, z), radians(angle))
    h, w = length*.055, length*.106
    hull = rng.choice(('344c57', '3c5a5d', '583636'))
    f.box(-.06*length, h*.5-2.5, 0, .88*length, h+5, 2*w, hull)
    for side in (-1, 1):
        edge = [f.at(length*t, y, u*w*side) for t,y,u in
                ((.38, -4., 1), (.5, -4., .06), (.50, h, .06), (.38, h, 1))]
        s.face(edge if side > 0 else edge[::-1], 'paint', hull, False)
        f.box(-.06*length, h*.69, side*w, .88*length, .49, .23, 'a15439')
    s.face([f.at(length*t, h, u*w) for t,u in ((.38,1), (.5,.06), (.5,-.06), (.38,-1))],
           'paint', _ZINC, False)
    f.box(-.34*length, h*1.72, 0, w*1.47, h*1.56, w*1.53, _LINEN)
    f.box(-.34*length, 2.46*h, 0, w*1.54, 1.1, w*1.69, _INK)
    f.box(-.34*length, 2.46*h+.9, 0, w*1.6, .82, w*1.77, _LINEN)
    f.box(-.45*length, h*1.9, 0, 2.5, 2*h, 3.9, '914932')
    f.box(-.32*length, h*3, 0, .41, h*1.5, .51, _INK)
    f.box(-.32*length, h*3.45, 0, 4., .35, .35, _INK)
    for i in range(4):
        for j in range(1+(rng.random()<.44)):
            f.box((i*.15-.16)*length, h*(1.25+.5*j), 0, .145*length, h*.48, 1.79*w,
                  rng.choice(_CARGO))


def _windfarm(s, rng):
    """A small group of stationary turbines on shoals west of the town."""
    for x, z, h in ((-1392,-92,54), (-1511,-12,59), (-1290,74,51), (-1460,208,60)):
        f = _Parcel(s, (x, 0, z), -1.36)
        s.tube(f.at(0,-4,0), f.at(0,h,0), 2., 'paint', _ZINC, False, sides=7, r2=.85)
        f.box(0, h, 0, 2.3, 2.1, 5.2, _LINEN)
        angle = rng.random()*tau
        for j in range(3):
            a = angle+tau*j/3
            pts = [f.at(cos(a)*u-sin(a)*v, h+sin(a)*u+cos(a)*v, 3.2)
                   for u,v in ((0,-.33), (7,-1.6), (h*.47,-.3), (6,.6))]
            s.face(pts, 'paint', _LINEN, False)


def build(site, seed):
    s = _Coast(site)
    cols = _terrain(s, seed)
    _groves(s, cols, Random(seed+4))
    _town(s, cols, Random(seed+8))
    _harbour(s, Random(seed+38))
    rng = Random(seed+989)
    for ship in ((698,-31,90,121), (311,-645,4,71), (-63,641,171,84),
                 (-597,-183,-83,58), (-888,48,-110,91), (-1250,302,-15,123)):
        _ship(s, *ship, rng)
    _windfarm(s, rng)
