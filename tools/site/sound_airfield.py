"""Longshore Airfield, a chain of marine aviation works on the southern sound.

Metres, Y up. The host owns the water, both road abutments and launch pad.
Each building declares its through-lines in the same frame as its geometry.
"""
from math import ceil, cos, hypot, pi, sin, tau
from random import Random

from estuary import Frame, Line, ALLOY, CHALK, FOAM, NAVY, OCHRE, SLATE, TIDE, _windows


GREEN, SEA, ORANGE = '11796e', '4bbba7', 'fa6123'
BLUE, INK, LIGHT = '36697c', '183344', 'c2e8dd'
OXIDE, IVORY, GOLD = 'ac4126', 'f7f0d6', 'ffc54b'
BOTH = (-1, 1)


def _line(f, name, axis, u, height, stations, radius, at, top):
    def point(v, y):
        return f.p(v, y, u) if axis == 'x' else f.p(u, y, v)
    return Line('Airfield '+name, tuple(point(v, height) for v in stations),
                radius, (point(at, height), point(at, top)))


def _paint(f, a, b, width, color, y=.018):
    """Surface paint only. Match the direction of the berth or taxiway."""
    x, z = a
    u, v = b
    r = width*.5/hypot(u-x, v-z)
    dx, dz = (v-z)*r, (x-u)*r
    f.s.face([f.p(x-dx, y, z-dz), f.p(u-dx, y, v-dz),
              f.p(u+dx, y, v+dz), f.p(x+dx, y, z+dz)], 'paint', color, False)


def _wall(a, b, f):
    x, z = a
    u, v = b
    f.s.face([f.p(x, TIDE-.3, z), f.p(u, TIDE-.3, v),
              f.p(u, 0, v), f.p(x, 0, z)], 'paint', SLATE)
    length = hypot(u-x, v-z)
    if length < 12:
        return
    dx, dz = (u-x)/length, (v-z)/length

    def p(t, inset):
        return x+dx*t+inset*dz, z+dz*t-inset*dx

    # Keep open breaks at the abutments and the long launch run-outs.
    cx, cz = p(length*.5, 0)
    if abs(abs(cx)-200) < ((55 if max(z, v) >= 1770 else 17) + abs(u-x)*.5):
        return
    _paint(f, p(3, 1.8), p(length-3, 1.8), .52, GOLD)
    for j in range(3):
        d = length*(j+1)*.25
        _paint(f, p(d-2, 3.2), p(d+2, 3.2), .66, IVORY)
    # Inset T-head mooring bitts alternate with projecting rubber buffers.
    # The dark pile straddles the waterline and the cap catches a low sun.
    variant = (round(7*cx)+round(13*cz))%5
    if variant == 0 or cz in (1090, 1970):
        cx, cz = p(length*.5, 2.6)
        f.box(cx, .72, cz, 1.28, 1.44, 1.28, NAVY)
        f.box(cx, 1.61, cz, 2.23, .41, 2.23, ORANGE)
    else:
        m = length*.5
        h = 1.34 if variant == 1 else 3.13
        offset = .43 if variant == 1 else -.45
        a, b = p(m-h, offset), p(m+h, offset)
        f.beam((a[0], -.86, a[1]), (b[0], -.86, b[1]), 1.62,
               INK if variant != 1 else ALLOY, depth=3.34)
        _paint(f, a, b, 1.24, ORANGE if variant == 1 else OCHRE, .823)


def _shore(f, profile, road=None, color='c6c2ad'):
    """Loft two irregular shorelines together, tiling each bay for culling."""
    width = max(b-a for _, a, b in profile)
    n = ceil(width/65)
    for (z, a, b), (v, c, d) in zip(profile, profile[1:]):
        count = ceil(max(v-z, abs(c-a), abs(b-d))/65)
        for i in range(count):
            t, u = i/count, (i+1)/count
            lo, hi = z+(v-z)*t, z+(v-z)*u
            l, r = a+(c-a)*t, b+(d-b)*t
            m, s = a+(c-a)*u, b+(d-b)*u
            _wall((l, lo), (m, hi), f)
            _wall((s, hi), (r, lo), f)
            for j in range(n):
                x, y = j/n, (j+1)/n
                f.s.face([f.p(l+(r-l)*x, 0, lo), f.p(m+(s-m)*x, 0, hi),
                          f.p(m+(s-m)*y, 0, hi), f.p(l+(r-l)*y, 0, lo)],
                         'asphalt', color)
    for i, (z, a, b) in enumerate((profile[0], profile[-1])):
        cuts = [(a, b)] if i or road is None else [(a, road-13), (road+13, b)]
        for left, right in cuts:
            count = ceil((right-left)/65)
            for j in range(count):
                x = left+(right-left)*j/count
                y = left+(right-left)*(j+1)/count
                if i:
                    _wall((x, z), (y, z), f)
                else:
                    _wall((y, z), (x, z), f)


def _coast(q):
    _shore(q, ((1090, 151, 270), (1140, 144, 392), (1170, 38, 426),
               (1303, 28, 422), (1380, 73, 349), (1443, 43, 365),
               (1579, 32, 378), (1644, 41, 425), (1705, 83, 407),
               (1744, 34, 398), (1930, 30, 449), (1970, 136, 270)), 200)
    _shore(q, ((1090, -300, -156), (1124, -410, -137), (1174, -397, -32),
               (1284, -349, -28), (1361, -435, -54), (1419, -427, -36),
               (1480, -376, -41), (1530, -410, -55), (1700, -436, -61),
               (1778, -426, -34), (1932, -400, -38), (1970, -295, -136)), -200, 'b5b8ac')
    # Three distinct eastern waterfronts, looking out across the flight channel.
    _shore(q, ((1108, 529, 741), (1165, 494, 880), (1302, 503, 904),
               (1362, 571, 763)), color='abbbb4')
    _shore(q, ((1391, 773, 914), (1462, 735, 961), (1587, 738, 943),
               (1628, 801, 891)), color='cbc4a8')
    _shore(q, ((1647, 651, 853), (1691, 527, 943), (1845, 478, 961),
               (1920, 495, 951), (1956, 605, 858)))
    # Fuel head, power house and the repair slips beyond the flying boat basin.
    _shore(q, ((1101, -1026, -565), (1160, -1135, -492),
               (1320, -1135, -498), (1363, -1092, -555)), color='afafa7')
    _shore(q, ((1400, -906, -691), (1434, -975, -675),
               (1588, -942, -663), (1622, -896, -714)))
    _shore(q, ((1660, -1006, -644), (1700, -1088, -513), (1851, -1102, -477),
               (1933, -986, -497), (1951, -747, -621)), color='c7bfae')
    # The old field stands on a long barrier island cut by a tidal gut.
    _shore(q, ((1103, -1841, -1339), (1148, -1943, -1250),
               (1324, -1938, -1245), (1361, -1726, -1337)))
    _shore(q, ((1386, -1894, -1722), (1444, -1950, -1705),
               (1554, -1941, -1716), (1632, -1902, -1741)), color='bbb798')
    _shore(q, ((1406, -1476, -1292), (1453, -1503, -1212),
               (1587, -1503, -1210), (1636, -1442, -1250)))
    _shore(q, ((1660, -1814, -1323), (1710, -1916, -1225),
               (1852, -1956, -1211), (1936, -1910, -1283),
               (1960, -1723, -1435)), color='abbbb4')


def _girder(f, a, b, y, z, h, n, tone, w=.66):
    """A truss in the XY plane, following the current local frame."""
    f.box((a+b)/2, y, z, b-a+.27, w*1.74, w*1.52, tone)
    f.box((a+b)/2, y+h, z, b-a+.27, w*1.74, w*1.52, tone)
    for j in range(n):
        u = h if j%2 else 0
        f.beam((a+(b-a)*j/n, y+u, z), (a+(b-a)*(j+1)/n, y+h-u, z), w, tone)


def _room(f, y, w, h, d, color, n=6):
    """Full collision cabin, set-in blue windows, waist belt and sun visor."""
    f.box(0, y+h/2, 0, w, h, d, color)
    f.box(0, y+h+.28, 0, w+1.36, .56, d+1.36, IVORY)
    f.box(0, y+h*.29, 0, w+.48, .54, d+.48, GREEN)
    for side, width, depth in ((f, w, d), (f.at(0, 0, 1), d, w)):
        for s in BOTH:
            _windows(side, 0, y+h*.62, (depth*.5+.035)*s,
                     width-.52, h*.46, s, n if width >= depth else max(2, n//2), INK)


def _round(f, sections, tone, n=10):
    """Closed elliptical shell along local Z. Sections contain Z, Y, radii, paint."""
    previous = None
    for z, y, width, h, color in sections:
        ring = [f.p(width*cos(j*tau/n), y+h*sin(j*tau/n), z) for j in range(n)]
        for j in range(n):
            if previous:
                f.s.face([previous[j-1], previous[j], ring[j], ring[j-1]],
                         'paint', color if j <= n//2 and j else tone)
            else:
                f.s.face([ring[j], ring[j-1], f.p(0, y, z)], 'paint', tone)
        previous = ring
    for j in range(n):
        f.s.face([ring[j-1], ring[j], f.p(0, y, z)], 'paint', tone)


def _foil(f, rows, paint):
    """A tapered wing. Each section gives its centre, chord and thickness."""
    prev = None
    for x, y, z, chord, depth, color in rows:
        edge = [f.p(x, y+dy*depth, z+dz*chord) for dy, dz in
                ((0, -.5), (.51, -.27), (.36, .06), (0, .5), (-.49, -.21))]
        for j in range(5):
            if prev:
                f.s.face([prev[j-1], prev[j], edge[j], edge[j-1]],
                         'paint', color if j in (1, 2, 3) else paint)
            else:
                f.s.face([edge[j], edge[j-1], f.p(x, y, z)], 'paint', paint)
        prev = edge
    for j in range(5):
        f.s.face([edge[j-1], edge[j], f.p(x, y, z)], 'paint', paint)


def _plane(f, y, k, tone, twin=True):
    """A high-wing amphibian with swept tips, nacelles and separate stepped floats."""
    def body(frame, rows, lower, count=10):
        _round(frame, [(z*k, y+h*k, w*k, r*k, color)
                       for z, h, w, r, color in rows], lower, count)
    body(f, ((-34, 14.8, .82, .68, tone), (-30, 15, 3.3, 3.4, tone),
             (-25, 16, 4.2, 5., FOAM), (-20, 16, 4.65, 5.8, INK),
             (-6, 16, 4.9, 5.9, FOAM), (15, 16.6, 3.82, 4.1, FOAM),
             (21, 17.2, 3, 3.5, tone), (34, 19, 1, 1.4, FOAM)), BLUE, 12)
    for j in range(1, 6):
        a = tau*j/12
        f.beam((4.2*k*cos(a), y+(16+5*sin(a))*k, -25*k),
               (4.65*k*cos(a), y+(16+5.8*sin(a))*k, -20*k), .26*k, IVORY)
    for s in BOTH:
        wood = f.at(s*10*k, 0)
        body(wood, ((-28, 4.2, .35, .72, tone), (-22, 2.96, 1.86, 2.27, tone),
                    (-8, 2.1, 2.38, 2.1, FOAM), (9, 2.1, 2.38, 2.1, FOAM),
                    (12, 2.65, 2., 1.44, tone), (24, 3, 1.28, 1.09, FOAM)), INK, 12)
        for z in (-9, 8):
            f.beam((s*10*k, y+3*k, z*k), (s*2*k, y+13*k, z*k), .79*k, ALLOY)
            f.beam((s*10*k, y+3*k, z*k), (s*18*k, y+20*k, (z*.42-3)*k), .54*k, CHALK)
        f.beam((s*4*k, y+14*k, 0), (s*30*k, y+21.3*k, -3*k), .62*k, tone)
        for j in range(7):
            f.box(s*(4.68-.14*j)*k, y+(17+j*.04)*k, (-12+j*3.9)*k,
                  .47*k, 1.82*k, 1.84*k, NAVY)
    for z in (-10, 9):
        f.box(0, y+3.02*k, z*k, 20*k, .78*k, .67*k, ALLOY)
    tips = ((-49, 24, 1, 6, .72, tone), (-43, 22, -1, 9, 1.63, tone),
            (-8, 20.2, -4, 15, 2.8, FOAM), (8, 20.2, -4, 15, 2.8, FOAM),
            (43, 22, -1, 9, 1.63, FOAM), (49, 24, 1, 6, .72, tone))
    _foil(f, [(x*k, y+h*k, z*k, chord*k, d*k, color)
              for x, h, z, chord, d, color in tips], 'c5d4cd')
    _foil(f, [(x*k, y+h*k, z*k, chord*k, .93*k, tone)
              for x, h, z, chord in ((-16, 21, 32, 5), (0, 19, 27, 10), (16, 21, 32, 5))], tone)
    f.beam((0, y+19*k, 25*k), (0, y+32*k, 32*k), 1.34*k, tone, depth=7.4*k)
    f.beam((0, y+24*k, 27.67*k), (0, y+26*k, 28.76*k), 1.53*k, FOAM, depth=7.56*k)
    for x in ((-19, 19) if twin else (0,)):
        engine = f.at(x*k, 0)
        z, h = (-15., 20.5) if twin else (-36., 15.2)
        body(engine, ((z, h, 2.93, 2.93, tone), (z+3, h, 3.25, 3.25, tone),
                      (z+8, h, 3.12, 3.12, ALLOY), (z+13, h, 1.24, 1.24, FOAM)), INK)
        engine.tube((0, y+h*k, z*k), (0, y+h*k, (z-3)*k), 1.95*k, OCHRE, 10, .48*k)
        for j in range(3):
            a = tau*j/3+.35
            engine.beam((0, y+h*k, (z-1)*k), (sin(a)*6*k, y+(h+6*cos(a))*k, (z-1)*k),
                        .95*k, INK, depth=.45*k)
            engine.beam((sin(a)*6*k, y+(h+6*cos(a))*k, (z-1)*k),
                        (sin(a)*7*k, y+(h+7*cos(a))*k, (z-1)*k), .98*k, OCHRE, depth=.46*k)


def _gull(f):
    """Main terminal, with a deep butterfly canopy over the elevated concourse."""
    yield _line(f, 'Gull terminal', 'z', 0, 6.5, (440, 61, -61, -460), 5.5, 0, 20)
    yield _line(f, 'Baggage apron', 'z', -66, 5, (-164, -52, 52, 179), 3., 32, 18)
    yield _line(f, 'Airside taxis', 'z', 63, 6, (-155, -57, 54, 167), 3.8, -22, 19)
    yield _line(f, 'Boarding hall', 'x', 0, 24, (-174, -129, 129, 173), 3.7, 0, 35)
    yield _line(f, 'Ground handling', 'x', 13, 6, (-163, -131, 124, 177), 3., 41, 18)
    yield _line(f, 'Mezzanine', 'z', 61, 24, (-130, -46, 46, 120), 3., 0, 37)
    yield _line(f, 'Upper belvedere', 'x', 24, 39, (-166, -121, 126, 172), 2.65, 0, 54)
    if not f.s:
        return
    f.box(0, 16.84, 0, 269, 2.15, 78, GREEN)
    f.box(0, 18.04, 0, 270, .28, 79, CHALK)
    f.box(0, 32.05, 0, 269, 2.13, 76, IVORY)
    for s in BOTH:
        f.box(0, 17.62, s*39.41, 272, 1.42, .93, ORANGE)
        f.box(0, 17.72, s*40.37, 56, 5.06, 1.1, BLUE)
        f.sign(0, 17.8, s*41, 'LONGSHORE', 3.74, s)
        for x in range(-96, 97, 24):
            f.box(x, 15.74, s*31, 7, .56, 1.59, NAVY)
            f.box(x, 15.42, s*31, 6.29, .11, 1.11, LIGHT, 'lamp', False)
        for x in (-119, -90, -36, 36, 90, 119):
            f.box(x, 4.5, s*26, 7.4, 9, 6, NAVY)
            f.box(x, 1.52, s*26, 8.6, 3.04, 7.71, ORANGE)
            for t in BOTH:
                f.beam((x, 6, s*26), (x+12*t, 16.58, s*31), 2.98, FOAM, depth=3.8)
            f.box(x, 25, s*23, 3.52, 14.3, 4, GREEN)
            f.beam((x, 25, s*23), (x, 32, s*11), 1.36, SEA)
            f.box(x, 33.38, s*33, 4.11, 24.6, 3.93, IVORY)
            f.box(x, 21, s*33, 4.41, 6, 4.22, ORANGE)
        # Broken glazed bands leave the north-south transfer aisle open.
        for x, length in ((-77, 105), (0, 39), (42, 24), (98, 62)):
            f.box(x, 24.6, 36*s, length, 13.1, 1.68, NAVY)
            _windows(f, x, 25, 36.91*s, length-.76, 8.9, s, max(5, int(length/4)), '8ebec0')
            f.box(x, 30.83, 37.03*s, length+1.1, 1, 2.15, SEA)
        for x in (-120, -90, -60, -30, 0, 30, 60, 90, 120):
            f.beam((x, 43.69, 0), (x, 51.9, s*28), 2., CHALK, depth=1.43)
            f.beam((x, 51.9, s*28), (x, 65., s*57), 2., ORANGE, depth=1.65)
            if x != 120:
                f.beam((x+15, 44.12, 0), (x+15, 52.44, s*28), 29.88, IVORY, depth=.53)
                f.beam((x+15, 52.44, s*28), (x+15, 65.41, s*57), 29.88,
                       SEA if x in (-90, 60) else IVORY, depth=.53)
        f.box(0, 65, s*57, 243, 1.82, 1.47, GREEN)
        f.box(0, 51.57, s*28, 242, 1.23, 1.58, NAVY)
        f.box(0, 45.05, s*33, 244, 1.66, 2.48, GREEN)
        for x in (-120, -90, -36, 36, 90, 120):
            f.beam((x, 44.7, s*33), (x, 62.4, s*49), 2.12, FOAM)
            f.beam((x, 44.7, s*33), (x, 49.67, s*20), 1.76, FOAM)
        for x in (-110, 105):
            _room(f.at(x, s*54), 0, 27, 11, 20, SEA)
            f.box(x, 13.6, 43*s, 16, 4.56, 15, GREEN)
    for x in (-126, 126):
        f.box(x, 41.1, 0, 5, 17, 12, BLUE)
        f.box(x, 49.84, 0, 6, 1., 13.6, ORANGE)


def _cradle(f):
    """Sling lift presenting an entire amphibian over the maintenance road."""
    yield _line(f, 'Sky cradle', 'z', 0, 6.5, (-300, -80, 80, 600), 5.5, 0, 19)
    yield _line(f, 'Float inspection', 'z', 0, 26., (-153, -49, 43, 122), 2.25, 0, 39)
    yield _line(f, 'Starboard spar', 'z', 48, 31., (-125, -34, 35, 129), 3.3, -4, 46.5)
    yield _line(f, 'Sling rail', 'x', 0, 9., (-163, -80, 84, 150), 3.1, 0, 20)
    yield _line(f, 'Travelling hoist', 'x', 0, 66., (-146, -84, 85, 154), 3., 0, 77)
    if not f.s:
        return
    _plane(f, 17.4, 1.39, ORANGE)
    _girder(f, -87, 87, 73.86, 0, 5.1, 19, GREEN, .94)
    for z in (-32, 0, 32):
        f.box(0, 16.29, z, 77, 2.04, 2.1, GREEN)
        f.box(0, 15.88, z, 73.4, .34, 2.26, CHALK)
        for s in BOTH:
            f.box(13.9*s, 17.44, z, 5.3, .37, 2.74, OCHRE)
    for s in BOTH:
        f.box(13.9*s, 16.72, 0, 3.56, 1.5, 67, BLUE)
        f.box(0, 17.26, 33.33*s, 29.62, 4.11, .64, ORANGE)
        f.sign(0, 17.26, 33.71*s, 'LIFT 09', 2.95, s)
        for x in (-24, -18, 18, 24):
            f.box(x, 16.54, s*33.26, 3.61, .81, .64, NAVY)
            f.box(x, 16.48, s*33.61, 3.1, .44, .11, GOLD, 'lamp', False)
        for t in BOTH:
            x, z = 87*s, 32*t
            f.box(x, 2, z, 13, 4, 24, SLATE)
            for d in BOTH:
                f.beam((x, 4, z+d*9.3), (x, 73, z+d*2.2), 4.22, GREEN, depth=3.7)
            f.box(x, 9, z, 5.67, 1.89, 23, ORANGE)
            f.box(x, 75, z, 7.62, 8.31, 11.42, NAVY)
            f.box(s*34, 17.54, z, 5.7, 5, 6.56, ORANGE)
            for dz in BOTH:
                f.beam((s*34, 18, z+dz*2), (s*34, 73, z+dz*2), .56, INK)
            f.box(s*34, 72, z, 6.8, 4.6, 7.6, GOLD)
        f.box(87*s, 75, 0, 5.68, 4.29, 93, GREEN)
        _girder(f, -95, 95, 74, 32*s, 8.68, 22, ORANGE, 1.2)
        f.box(0, 83.24, 32*s, 191, 1.42, 4.7, FOAM)
        _room(f.at(86*s, 0), 77, 10, 7, 14, GOLD)


def _arrival(f):
    """Elevated glass promenade on a pair of tied arches spanning open water."""
    yield _line(f, 'Air ferry', 'z', 0, 7, (-170, -32, 32, 205), 5.5, 0, 21)
    yield _line(f, 'Passenger link', 'x', 0, 26., (-159, -96, 96, 157), 3.6, 0, 35)
    yield _line(f, 'Arch window', 'z', 0, 42., (-115, -21, 21, 104), 3., 10, 56)
    if not f.s:
        return
    f.box(0, 19, 0, 198, 2., 21, GREEN)
    f.box(0, 32.6, 0, 194, 1.26, 19, IVORY)
    for s in BOTH:
        f.box(0, 19.45, 10.68*s, 195, 1.31, 1.82, ORANGE)
        for x in (-93, -47, 47, 93):
            f.beam((x, 0, 11*s), (x, 19, 8*s), 5.2, NAVY)
            f.box(x, 1.3, 11*s, 8.25, 2.6, 8.3, ORANGE)
        for j in range(-8, 8):
            a, b = j*10, (j+1)*10
            y, h = 53-33*(j/8)**2, 53-33*((j+1)/8)**2
            f.beam((a, y, s*10), (b, h, s*10), 2.4, GREEN)
            if j and abs(j) < 8:
                f.box(a, (20+y)*.5, 10*s, .46, y-20, .46, ALLOY)
        for x in (-56, 56):
            f.box(x, 25.66, s*8.73, 73, 11.39, .93, INK)
            _windows(f, x, 26, s*9.23, 72., 7.71, s, 18, '81b4c7')
        f.box(s*92, 11, 0, 12, 14., 13, GREEN)
        f.box(s*92, 2, 0, 18, 4, 16, BLUE)
    f.box(0, 19.12, -11.9, 24, 2.79, .88, NAVY)
    f.sign(0, 19.12, -12.41, 'AIR  FERRY', 1.67, -1)


def _hangar(f, name, kind):
    """Open barrel vaults with a high inspection gallery and side service bays."""
    spring = (14, 20, 11)[kind]
    rise = (33, 21, 38)[kind]
    top = spring+rise
    tone = (GREEN, ORANGE, BLUE)[kind]
    for label, axis, u, h, length, width, z, stop in (
            ('cradle', 'z', 0, 10, 67, 4., -22, 24),
            ('parts', 'z', -53, 6, 63, 3., 0, 17),
            ('hoist', 'z', 53, 8, 63, 3., 20, 20),
            ('apron', 'x', 12, 6, 71, 3.3, -53, 19),
            ('crown', 'z', 17, top-10, 62, 2.9, 0, top+1)):
        yield _line(f, name+' '+label, axis, u, h, (-length-36, -length, length, length+36),
                    width, z, stop)
    if not f.s:
        return
    def arc(j):
        a = j*pi/14
        return -73*cos(a), spring+rise*sin(a)
    for j in range(14):
        x, y = arc(j)
        u, h = arc(j+1)
        for section in range(3):
            if kind == 2 and (j+section*2)%5 == 0:
                continue
            color = tone if j in (0, 13) or (j+2*kind)%5 == 0 else (LIGHT, IVORY, ALLOY)[kind]
            # Weather sheets sit outside the structural ribs.
            f.beam((x, y+1, 42*section-42), (u, h+1, 42*section-42), 41.9, color, depth=.66)
        for z in (-63, -42, -21, 0, 21, 42, 63):
            f.beam((x, y, z), (u, h, z), 1.32, tone if abs(z) == 63 else SLATE)
    for s in BOTH:
        for z in (-63, -42, -21, 0, 21, 42, 63):
            f.box(s*73, spring/2, z, 2.41, spring, 2.33, tone)
            f.box(s*73, 2.41, z, 3.7, 4.82, 3.4, ORANGE)
            f.box(s*39, 9, z, 2., 18., 1.7, SLATE)
            f.beam((s*39, 11, z), (s*31, 18.5, z), 1., SEA)
            f.beam((s*39, 11, z), (s*48, 15.64, z), 1., CHALK)
        f.box(s*39, 18.6, 0, 2.81, 2.43, 134, tone)
        f.box(s*73, spring, 0, 2.55, 1.76, 128, IVORY)
        f.box(s*55, 15.62, 0, 32, 1.3, 124, ALLOY)
        _girder(f, *sorted((38*s, 71*s)), 11.9, -22, 3, 6, ORANGE)
        f.box(s*64, 9.3, 47, 15.2, .56, 20, NAVY)
        _room(f.at(64*s, 47), 9.58, 13, 4.6, 16, ORANGE)
        for x in (60, 68):
            for z in (39, 55):
                f.box(x*s, 4.5, z, 1.36, 9., 1.36, tone)
        for z in (-53, -32, 31, 52):
            f.box(72*s, spring*.44, z, 1.65, spring*.88, 16, LIGHT)
            _windows(f.at(72*s, z, 1), 0, spring*.6, -.87*s, 14, spring*.31, -s, 4, INK)
        f.box(0, 26, 63*s, 78, 3.54, 2.31, tone)
        f.box(0, 26, 64.34*s, 43, 3.77, .48, NAVY)
        for t in BOTH:
            f.beam((27*t, 26, 63*s), (27*t, top-2, 63*s), 1.5, tone)
    f.sign(0, 26, 64.65, name.upper(), 2.26)
    for z in (-22, -12):
        _girder(f, -39, 39, 20.2, z, 5.1, 12, ORANGE, 1.)
    f.box(0, 19.4, -17, 14, 1.66, 12, BLUE)
    f.box(0, 18.1, -17, 10, 1., 8., GOLD)
    for j in range(-3, 4):
        f.box(0, top+1.53, j*18, 18, 1., 16, tone)
        f.box(0, top+2.29, j*18, 11, .65, 12, BLUE)
    # Offset inspection tools and engines in the working side of each bay.
    for s in BOTH:
        for j in range(4):
            z = -47+14*j
            side = s*33
            f.box(side, 1, z, 7, 2, 10.5, BLUE)
            if kind == 0:
                f.tube((side, 5, z-4), (side, 5, z+4), 3.1, IVORY, 10)
                f.tube((side, 5, z+4), (side, 5, z+4.25), 2.42, INK, 10)
            elif kind == 1:
                f.box(side, 3.68, z, 6, 3.36, 9, SEA)
                f.box(side, 5.72, z, 5.4, .72, 9.5, OCHRE)
            else:
                f.beam((side, 2, z), (side-11*s, 6, z), 8.65, CHALK, depth=1.)
                f.box(side-10*s, 6.25, z, 1.55, 1.97, 8.54, ORANGE)


def _station(f, name, style):
    """Control cab, weather balloon receiver and coastal search array."""
    h = (98, 77, 63)[style]
    color = (GREEN, ORANGE, SEA)[style]
    for label, axis, y, radius, ceiling in (
            ('base', 'z', 6.5, 3.6, 19), ('service', 'x', 7, 3., 20),
            ('lookout', 'x', 22, 3.43, 31), ('cabin', 'x', h-8, 3., h+2)):
        yield _line(f, name+' '+label, axis, 0, y, (-84, -28, 28, 84), radius, 0, ceiling)
    if not f.s:
        return
    for s in BOTH:
        for t in BOTH:
            x, z = s*23, t*23
            f.box(x, 2.4, z, 12, 4.8, 11, SLATE)
            f.beam((x, 4.5, z), (s*13, 29, t*13), 5.13, color, depth=6.2)
            f.box(21*s, 8, 21*t, 7.87, 2.14, 8.26, CHALK)
            f.beam((x, 4.5, z), (s*12, 14.92, t*5), 2.38, IVORY)
            f.beam((s*12, 29, t*12), (s*8, h-14.81, t*8), 3.13, CHALK)
        f.box(0, 20.72, s*22, 45, 9.45, 6, color)
        _windows(f, 0, 21, 25.04*s, 43, 5.11, s, 12, INK)
        f.box(0, h-7.43, s*16, 47, 13.66, 6, IVORY)
        _windows(f, 0, h-8.23, s*19.04, 45, 7.12, s, 11, INK)
        f.box(0, h-1.53, s*19.38, 49, 2., 1.42, color)
    for y, w, d, t, mat in (
            (15, 56, 54, 1.73, GREEN), (28, 51, 52, 2.14, FOAM),
            (h-15, 50, 45, 2.56, NAVY), (h, 55, 43, 2.1, color)):
        f.box(0, y, 0, w, t, d, mat)
        f.box(0, y+t*.5+.18, 0, w+1, .36, d+1, IVORY)
    f.tube((0, 29, 0), (0, h-15, 0), 13.5, BLUE, 12, 9.43)
    bands = 6 if style == 0 else 3
    for j in range(bands):
        y = 30+(h-47)*j/bands
        r = 14.16-j*4/bands
        f.tube((0, y, 0), (0, y+1.74, 0), r, ORANGE if j%2 == 0 else FOAM, 12)
    if style == 0:
        _room(f, h+1.41, 38, 13.32, 25, IVORY, 13)
        f.tube((0, h+15, 0), (0, h+33, 0), 1.47, NAVY, 10, .6)
        for j in range(3):
            f.box(0, h+20+j*6, 0, 19-j*5, .81, 2.47, ORANGE)
        f.box(-12, h+17, -6, 2., 4., 2., GOLD)
    elif style == 1:
        # Staggered diameter changes give the white radome a rounded profile.
        f.tube((0, h+1.41, 0), (0, h+6, 0), 12, GREEN, 14)
        for j in range(-3, 5):
            y, a, b = h+21, j*pi/10, (j+1)*pi/10
            f.tube((0, y+19*sin(a), 0), (0, y+19*sin(b), 0),
                   19*cos(a), IVORY if j%2 else LIGHT, 16, max(.52, 19*cos(b)))
    else:
        f.tube((0, h+1.41, 0), (0, h+18, 0), 4, NAVY, 10)
        f.box(0, h+19, 0, 63, 3, 5, color)
        for j in range(-8, 9):
            f.beam((3.7*j, h+13, -4), (3.7*j, h+27, 2.7), 1.33, FOAM)
        for dy in (-6, 1, 6):
            f.box(0, h+20+dy, dy*.47-.66, 65, 1.55, 1.42, ORANGE)
    f.box(0, 16, 27.34, 28, 3.45, 1.02, NAVY)
    f.sign(0, 16, 27.93, name.upper(), 2.1)


def _float(f, name, size, twin):
    """Three distinct openings under the parked aircraft, at near-water level."""
    baseline = -3.33
    for label, axis, u, h, extent, r, at, roof in (
            ('keel', 'z', 0, 7, 31, 1.81, 0, 12.6),
            ('spar', 'z', 30, 10, 18, 2.63, -3, 23),
            ('step', 'x', 2, 7.4, 31, 1.63, 0, 13)):
        yield _line(f, name+' '+label, axis, u*size, baseline+h*size,
                    (-extent*size-43, -extent*size, extent*size, extent*size+43),
                    r*size, at*size, baseline+roof*size)
    if not f.s:
        return
    _plane(f, baseline, size, ORANGE if twin else GREEN, twin)
    for side in BOTH:
        x, z = 31*side*size, 39*size
        f.tube((x, TIDE-.29, z), (x, -.36, z), 1.91, ORANGE, 10, 1.47)
        f.tube((x, -.36, z), (x, 1.2, z), .83, IVORY, 8, .46)
        f.beam((side*10*size, baseline+3*size, 22*size), (x, -.67, z), .26, NAVY)


def _tram(f, name, style):
    """Island rail transfer. Centre underpass, two waiting rooms and a skywalk."""
    yield _line(f, name+' platform', 'z', 0, 5., (-117, -66, 66, 117), 3.2, 0, 17)
    yield _line(f, name+' entry', 'x', 7, 5.1, (-82, -43, 42, 82), 2.8, 0, 15)
    yield _line(f, name+' transfer', 'x', -38, 18, (-84, -39, 39, 86), 2.4, 0, 29)
    yield _line(f, name+' tram', 'z', 19, 17, (-114, -62, 62, 107), 2.14, 0, 29)
    if not f.s:
        return
    color = ORANGE if style else GREEN
    f.box(0, 11.5, 0, 73, 2., 137, ALLOY)
    f.box(0, 12.6, 0, 74, .32, 138, SLATE)
    for s in BOTH:
        for j in range(-3, 4):
            z = 21*j-2
            f.box(28*s, 5.44, z, 3.1, 10.88, 2.78, BLUE)
            f.box(28*s, 1.8, z, 4.1, 3.6, 3.63, color)
            f.beam((28*s, 4, z), (17*s, 11.43, z), 1.37, IVORY)
            f.beam((28*s, 4, z), (34*s, 11.43, z), 1.37, IVORY)
            if j > -3:
                f.box(34*s, 19, z, 1.66, 13, 2.11, color)
                f.beam((34*s, 19, z), (24*s, 26.8, z), 1.33, FOAM)
                f.beam((34*s, 23, z), (42*s, 23.61, z), 1.05, BLUE)
        f.box(37*s, 11.82, 0, 1.53, 1.66, 138, color)
        f.box(0, 11.24, 68.78*s, 18, 1.8, 1.28, INK)
        _girder(f.at(32*s, 0, 1), -61, 61, 24.6, 0, 3.3, 16, color)
        for z in (-47, -24, -1, 22, 45):
            edge = 36 if style else 32
            y = 32 if style else 26
            f.beam((0, 25, z), (s*edge, y, z), 22.93, LIGHT if z == -1 else FOAM, depth=1.15)
            f.beam((s*edge, y, z), (42*s, 23.61, z), 22.92, color, depth=.77)
        # Limiting bars and rails stop before the transfer passage.
        for x in (6, 9):
            f.box(s*x, 13, 0, .44, .48, 137, INK)
        for j in range(13):
            b = f.at(27*s, -53+8*j)
            if j in (1, 2, 3):
                continue
            for u in BOTH:
                b.box(0, 13.57, u*2, .66, 1.68, .55, SLATE)
            b.box(0, 14.4, 0, 2.51, .47, 6.9, CHALK)
            b.box(s, 15.42, 0, .41, 2.17, 6.8, color)
    for x, start in ((-7.5, -12), (7.5, 18)):
        for j in range(2 if x > 0 else 3):
            z = start+j*19
            f.box(x, 14, z, 5.89, 1.69, 18.06, BLUE)
            _room(f.at(x, z), 14.83, 6, 4.56, 17, color, 6)
            for s in BOTH:
                f.box(x, 20.22, z+s*4, 4.5, .56, 4., ALLOY)
                f.box(x, 16.27, z+8.89*s, 2.67, 3.12, 1.36, SLATE)
    f.sign(0, 11.24, 69.51, name.upper(), 1.08)


def _tanks(f, name, style):
    """Bunded aviation fuel tanks. Two pipe trenches cross below the catwalk."""
    yield _line(f, name+' trunk', 'z', 0, 4.36, (-118, -67, 68, 113), 2.72, 0, 14)
    yield _line(f, name+' flange', 'x', 0, 4, (-135, -81, 80, 130), 2.22, 0, 14)
    yield _line(f, name+' bund', 'z', 70, 5.3, (-108, -63, 62, 110), 2.51, 0, 18)
    yield _line(f, name+' service', 'x', 0, 18, (-121, -80, 77, 124), 2.4, 0, 26)
    if not f.s:
        return
    color = GREEN if style else OXIDE
    f.box(0, 12.61, 0, 170, 1.97, 15.2, NAVY)
    f.box(0, 12.45, 0, 13.6, 1.48, 148, IVORY)
    f.box(0, 23.2, 0, 171, .95, 15.9, IVORY)
    for s in BOTH:
        _girder(f, -84, 84, 13.3, 7*s, 9.43, 21, color)
        f.tube((s*4.8, 9.43, -77), (s*4.8, 9.43, 77), 1.36, ALLOY, 10)
        for z in (-66, -36, 36, 66):
            f.box(7.61*s, 5.86, z, 1.63, 11.72, 2, SLATE)
            f.tube((s*4.8, 9.43, z-1), (s*4.8, 9.43, z+1), 1.79, ORANGE)
            f.tube((s*4.8, 9.43, z), (s*22, 9.43, z), .87, SEA, 8)
            if s < 0:
                f.box(0, 7.88, z, 17, .71, 2.84, BLUE)
        for j, x in enumerate((-57, -22, 20, 50, 82)):
            f.box(x, 6.48, s*6.4, 2.97, 12.96, 2.12, NAVY)
            f.box(x, 2.22, 6.4*s, 3.27, 4.44, 2.68, color)
            f.beam((x, 6.7, 6.4*s), (x+4, 12, 6.4*s), 1.52, ORANGE)
        for x in (38, 52):
            f.tube((s*x, 7.51, -72), (s*x, 7.51, 72), .95, SEA)
        for j, z in enumerate((-53, -21, 26, 61)):
            h = ((30, 17, 35, 21), (19, 39, 21, 35))[style][j if s > 0 else 3-j]
            x = 37*s
            f.tube((x, 0, z), (x, 2, z), 15.3, SLATE, 16)
            f.tube((x, 2, z), (x, h, z), 13.84, CHALK if s > 0 else LIGHT, 16)
            for y in (4.2, h-4):
                f.tube((x, y, z), (x, y+2.53, z), 13.94, color, 16)
            f.tube((x, h, z), (x, h+3, z), 14.53, ALLOY, 16, 3.5)
            f.tube((x, h+3, z), (x, h+4.33, z), 3.66, color, 10)
            f.tube((x, h+4.33, z), (x, h+5.87, z), 1.2, BLUE, 8)
            for t in BOTH:
                f.box(x+s*14, h*.5, z+t*.87, .37, h, .37, NAVY)
            for t in range(1, h, 2):
                f.box(x+s*14, t, z, .37, .23, 2, OCHRE)
            f.tube((x, 7.51, z), (s*52, 7.51, z), 1.16, BLUE, 8)
            f.box(s*52, 3.41, z, 2.18, 6.82, 3.52, color)
        for t in BOTH:
            f.box(s*60, 1.2, t*47, 2.13, 2.4, 77, SLATE)
            f.box(s*60, 2.57, t*47, 2.28, .34, 77, OCHRE)
    _room(f.at(-73, 32), 0, 16, 11, 20, SEA)


def _slip(f, name, style):
    """Paired marine railways, lifting yoke and workshops along the tracks."""
    color = (ORANGE, GREEN, BLUE)[style]
    yield _line(f, name+' recovery', 'z', 0, 6, (-107, -52, 51, 109), 3.21, 0, 18)
    yield _line(f, name+' pulley', 'x', 0, 6.1, (-90, -38, 40, 92), 2.8, 0, 19)
    yield _line(f, name+' loft', 'x', -35, 23, (-101, -47, 41, 94), 2.47, 0, 35)
    yield _line(f, name+' tendon', 'z', -26, 7, (-108, -55, 57, 109), 2.87, 0, 19)
    if not f.s:
        return
    for s in BOTH:
        f.box(14*s, .5, 0, 2.8, 1., 143, SLATE)
        f.box(14*s, 1.19, 0, 1.4, .38, 143, ALLOY)
        f.box(s*15, 17.16, 0, 2.86, 2.64, 117, color)
        for z in (-49, -22, 22, 49):
            f.box(s*14, 9, z, 2.41, 16, 2.91, NAVY)
            f.box(s*14, 4, z, 2.83, 5.43, 3.46, ORANGE)
            f.beam((s*14, 11, z), (s*6, 17, z), 1.04, CHALK)
            if s < 0:
                f.box(0, 17.23, z, 29, 1.85, 1.6, SLATE)
        f.box(41*s, 8.8, -35, 6.31, 17.6, 7.82, color)
        for x in (-41, 41):
            f.beam((x, 5, -35+17*s), (x, 33, -35+6*s), 1.88, BLUE)
            f.box(x, 3, -35+17*s, 4.76, 6, 5.6, SLATE)
        _girder(f, -46, 46, 18, -35+6*s, 12, 12, color)
        f.box(0, 29.68, -35+s*6, 95, 1.28, 2.18, color)
        f.beam((s*42, 29, -35), (s*5, 15, 0), .41, INK)
        f.box(s*31, 14.7, 0, 34, 1.76, 2.47, CHALK)
        f.box(s*31, 16.26, 0, 34, 1.48, 2.47, color)
        f.box(s*44, 14.62, -19, 2.46, 2, 40, NAVY)
        _room(f.at(43*s, 19), 0, 17, 11.33, 23, IVORY)
        f.box(s*44, 12.96, 16, 6.76, 2.68, 14.93, SEA)
    f.box(0, 14.27, 0, 33, 1.86, 7, color)
    f.tube((-8, 13, 0), (8, 13, 0), 1.6, GOLD, 10)
    for s in BOTH:
        f.stripe(s*11.3, 0, .79, 143, GOLD)
        for i in range(24):
            f.stripe(s*18, -69+6*i, 3.7, 1, color if i%2 else IVORY)
    f.box(0, 31.1, -35, 95, 2., 15, FOAM)
    for j in range(3):
        for t in BOTH:
            x = 26*t if t > 0 else 44*t
            z = 34+11*j
            f.box(x, 1.56, z, 7, 3.12, 8.41, color)
            for y in (1.6, 2.4):
                f.box(x, y, z+4.3, 6.5, .34, .29, CHALK)


def _workshop(f, name, style):
    """A serviceable aircraft in an engine shed. Fly beneath it and above its fin."""
    color = (ORANGE, GREEN, SEA)[style]
    yield _line(f, name+' trolley', 'z', 0, 4.1, (-107, -59, 59, 105), 2.65, 0, 15)
    yield _line(f, name+' jack', 'x', 0, 3.7, (-115, -72, 72, 114), 2.34, 0, 15)
    yield _line(f, name+' spares', 'z', -54, 6, (-96, -51, 51, 106), 2.43, 0, 17)
    yield _line(f, name+' truss', 'x', 0, 44, (-117, -74, 74, 124), 3.02, 0, 57)
    if not f.s:
        return
    _stand(f, 72, 141, GOLD)
    _plane(f, 9, .83, color, style != 1)
    f.box(0, 8.18, 0, 18, 1.66, 3.55, GREEN)
    for s in BOTH:
        f.box(8.3*s, 8.15, 0, 4.73, 1.82, 39, NAVY)
        f.box(8.3*s, 8.97, 0, 5.18, .47, 39.41, color)
        for t in BOTH:
            f.box(8.3*s, 3.94, t*15, 3., 7.88, 4.57, OCHRE)
            f.box(8.3*s, 1.23, t*15, 5.34, 2.46, 6.84, SLATE)
            for v in (-4, 4):
                f.tube((s*8.3, 3, t*15+v), (s*8.3, 8, t*15+v), .62, ALLOY, 8)
        for x in (46, 72):
            for z in (-55, -31, -13, 13, 31, 55):
                f.box(s*x, 7.6, z, 2.33, 15.2, 2.55, GREEN)
                f.box(s*x, 2.57, z, 3.25, 5.14, 3.73, color)
        f.box(59*s, 14.56, 0, 29.65, 1.34, 115, ALLOY)
        _room(f.at(59*s, 0), 15.23, 26, 12, 96, IVORY, 21)
        f.box(59*s, 29.64, 0, 29, 3.83, 110, color)
        for z in (-55, -30, -14, 14, 30, 55):
            f.beam((72*s, 30, z), (68*s, 52, z), 2.53, color)
            f.beam((49*s, 30, z), (68*s, 49, z), 1.53, CHALK)
        for j in range(5):
            z = j*22-44
            if style == 0:
                f.beam((0, 62, z), (76*s, 51, z), 21.9, IVORY, depth=1.1)
            elif style == 1:
                f.beam((0, 51, z), (76*s, 56, z), 21.9, color, depth=1.1)
            else:
                f.beam((0, 55, z), (76*s, 53, z), 21.9, 'b0ccd3', depth=1.1)
            f.box(s*68, 52.72, z, 2.87, 7.43, 1.89, color)
            f.box(s*68, 51.66, z, 4.38, 1.2, 22, NAVY)
        for z in (-55, 0, 55):
            if s == 1:
                _girder(f, -70, 70, 49.85, z, 4.12, 21, BLUE, .99)
        for z in (-44, 41):
            for j in range(3):
                f.box(s*63, 2.055+j*4.31, z, 9.5, 4.11, 19, color if j == 0 else SLATE)
                f.box(s*63, 4.16+j*4.31, z, 10.13, .22, 19.34, FOAM)
        f.box(0, 51, 56.07*s, 50, 5.74, 1.55, color)
        for j in range(6):
            f.box((j*9-22.5), 54.66, 56*s, 5.4, .87, 1.7, CHALK)
    f.sign(0, 51, 56.94, name.upper(), 3.4)


def _helicopter(f, tone):
    _round(f, ((-8, 5.1, .79, .73, FOAM), (-6, 5.1, 2.63, 2.6, BLUE),
               (-3, 5.6, 3.27, 3.14, INK), (2, 5.6, 3.27, 3.14, tone),
               (6, 6, 1.36, 1.79, IVORY), (16, 7.1, .52, .8, tone)), NAVY)
    f.box(0, 8.3, .6, 3.65, 1.72, 7.15, tone)
    f.tube((0, 8.8, 0), (0, 11.1, 0), .47, SLATE, 8)
    f.tube((0, 10.36, 0), (0, 10.94, 0), 1.83, ALLOY, 10)
    f.beam((0, 6.7, 14.5), (0, 11.62, 17), .66, tone, depth=2.88)
    f.tube((0, 9, 16), (1.27, 9, 16), .42, ALLOY, 8)
    for j in range(4):
        x, z = cos(j*pi/2+.54), sin(j*pi/2+.54)
        f.beam((0, 10.71, 0), (x*13, 10.79, z*13), 1.33, INK, depth=.18)
        f.beam((x*13, 10.79, z*13), (x*14.5, 10.81, z*14.5), 1.33, GOLD, depth=.19)
        f.beam((1, 9, 16), (1, 9+2.74*x, 16+2.74*z), .25, BLUE, depth=.53)
    for s in BOTH:
        f.box(s*2.8, 5.6, .5, 1.11, 3.13, 3.62, tone)
        f.box(s*3.38, 6.13, .57, .17, 1.56, 3.12, INK)
        f.tube((s*2.61, .29, -5.45), (s*2.61, .29, 5.31), .29, NAVY, 8)
        f.beam((s*2.61, .29, -5.45), (s*2.61, 1.26, -6.33), .5, NAVY)
        for z in (-2.22, 2.22):
            f.beam((s*2.61, .37, z), (s*1.61, 4.12, z), .53, ALLOY)


def _rescue(f, name, style):
    """Search and rescue apron beneath a gullwing weather shelter."""
    yield _line(f, name+' response', 'z', 0, 7, (-111, -55, 54, 103), 3.62, 0, 22)
    yield _line(f, name+' dispatch', 'x', 0, 6, (-77, -37, 38, 80), 3., 0, 21)
    yield _line(f, name+' bridge', 'x', -28, 26, (-83, -35, 33, 80), 2.7, 0, 37)
    if not f.s:
        return
    tone = (SEA, ORANGE, BLUE)[style]
    for s in BOTH:
        _helicopter(f.at(24*s, 26, style+s), ORANGE if s > 0 else FOAM)
        _mark_arc(f, 24*s, 26, 11.31, 0, tau, .68, tone, 24)
        f.stripe(24*s, 26, 6, .9, IVORY, .023)
        for side in BOTH:
            f.stripe(24*s+side*3, 26, .9, 8, IVORY, .026)
        for v in BOTH:
            f.stripe(24*s+9*v, 26, .32, 19, GOLD)
            f.stripe(24*s, 26+9*v, 17.62, .32, IVORY)
        for z in (-48, -15, 11, 43):
            f.box(36*s, 9.93, z, 2.42, 19.86, 3.45, GREEN)
            f.box(36*s, 1.36, z, 3.63, 2.72, 4.57, ORANGE)
            f.beam((36*s, 11, z), (24*s, 20, z), 1.96, tone)
        f.box(36*s, 19.37, 0, 2.45, 2.05, 103, tone)
        f.beam((0, 18, 18), (41*s, 22.12, 18), 66, CHALK, depth=1.03)
        f.beam((0, 17, 51), (41*s, 21.11, 51), 1.15, tone, depth=1.7)
        f.box(s*22, 19.81, -29, 27, 2.13, 28, tone)
        _room(f.at(21*s, -27), 0, 22, 17.47, 24, IVORY)
        for t in BOTH:
            f.box(s*28, 26, -29+9*t, 2, 13, 2.21, ALLOY)
    f.box(0, 20.62, -29, 65, 1.94, 24, NAVY)
    f.box(0, 32.69, -29, 73, 2.23, 25, tone)
    for s in BOTH:
        _girder(f, -31, 31, 21.5, -29+10*s, 10.54, 11, ORANGE)
    _room(f.at(0, -33), 33.81, 36, 6, 14, IVORY)
    f.box(0, 20.67, 0, 2.72, 4.48, 34, GREEN)


def _tanker(f):
    """Bunkering vessel with raised bows, a double pipeline and stern gantries."""
    yield _line(f, 'Bunker run', 'z', 0, 9, (-136, -95, 90, 139), 3., -21, 23)
    yield _line(f, 'Mooring crew', 'x', -21, 7.33, (-97, -27, 28, 97), 1.65, 0, 21)
    yield _line(f, 'Wheelhouse', 'z', 0, 24, (2, 41, 80, 114), 2.9, 60, 33)
    yield _line(f, 'Refuelling arm', 'z', 47, 5.4, (-104, -63, 45, 102), 2.87, -11, 19)
    if not f.s:
        return
    for s in BOTH:
        f.box(17*s, 3.33, 0, 1.3, 3.67, 163, IVORY)
        f.box(17*s, 5.17, 0, 1.44, .33, 163, ORANGE)
        for j in range(9):
            z = j*17-71
            if abs(z+21)<9:
                continue
            f.box(s*9, 6.34, z, 3, 5.68, 6.27, NAVY)
            f.tube((9*s, 9, z-3), (9*s, 9, z+3), 2.67, IVORY, 10)
        for x in (7, 13):
            f.tube((x*s, 10.51, -75), (x*s, 10.51, 30), 1.24, GREEN, 10)
            for z in (-57, -28, 14):
                f.tube((x*s, 10.51, z), (x*s, 10.51, z+2), 1.65, ORANGE, 10)
        for z in (-60, -32, -10, 17):
            f.box(15*s, 9.2, z, 2.32, 11.72, 2.13, ORANGE)
            if s > 0:
                _girder(f, -16, 16, 15.1, z, 5, 6, GREEN)
        f.box(s*10.5, 16.83, 59, 10.4, 26.66, 37, CHALK)
        _windows(f.at(s*10.5, 59, 1), 0, 20, 5.27*s, 29, 4.68, s, 5)
        for z in (43, 75):
            f.box(s*10, 14, z, 11.2, 1., 3.19, ORANGE)
        _windows(f, 10.5*s, 25, 77.55, 9, 6, 1, 4, BLUE)
    f.box(0, 16.23, -21, 32, 2.11, 25, IVORY)
    f.box(0, 17.45, 57, 30, 2.41, 36, NAVY)
    f.box(0, 30.6, 59, 35, 1.83, 41, BLUE)
    _room(f.at(0, 52), 31.52, 34, 7, 19, IVORY, 11)
    f.box(0, 44, 50, .74, 13.67, 1.35, NAVY)
    for j in range(3):
        f.box(0, 41.5+4*j, 50, 15-j*4, .78, .63, ORANGE)
    f.box(0, .36, 0, 34, 6.28, 167, BLUE)
    for z, depth, width in ((-87, 7, 29), (-94, 7, 21), (-101, 7, 12), (86, 5, 27)):
        f.box(0, .36, z, width, 6.28, depth, ORANGE if width == 12 else GREEN)
    for z in (-55, -11, 37):
        f.box(14, 13, z, 4., 19.2, 5.9, BLUE)
        _girder(f, 13, 63, 16.67, z, 5.19, 8, ORANGE)
        f.beam((14, 23, z), (60, 19, z), .76, ALLOY)
        f.box(62, 13.3, z, 3.75, 8, 3.38, OCHRE)
    f.sign(0, 17.3, 75.07, 'AVION', 1.63)


def _power(f):
    """District heat plant, insulated header and roof heat recovery coils."""
    for label, axis, u, y, span, radius, roof in (
            ('Firebox', 'z', 0, 6., 68, 3.5, 19),
            ('Feedwater', 'x', 0, 5., 94, 2.6, 19),
            ('Cold return', 'z', -69, 5., 61, 2.4, 18),
            ('Economiser', 'x', 0, 23., 95, 2.8, 33),
            ('Steam vent', 'z', 67, 6.5, 66, 3.2, 19)):
        yield _line(f, label, axis, u, y, (-span-43, -span, span, span+44), radius, 0, roof)
    if not f.s:
        return
    for s in BOTH:
        for j, x in enumerate((-88, -33, 33, 87)):
            z = s*43
            height = (39, 21, 28, 14)[j]
            f.box(x, height/2, z, 27, height, 62, OXIDE if j in (1, 3) else NAVY, 'brick')
            f.box(x, height+.43, z, 28.94, .86, 63.73, CHALK)
            side = f.at(x, z, 1)
            for t in BOTH:
                for y in range(7, height, 8):
                    _windows(side, 0, y, 13.54*t, 57, 5.14, t, 14, LIGHT)
                    side.box(0, y+2.86, t*14, 62, .86, 1.21, ORANGE)
                side.box(0, 2.4, t*14, 55, 4.8, 1.31, SLATE)
            for a in (-67, -41, -16):
                f.tube((x, height+.86, a*s), (x, height+4, a*s), 7.11, SLATE, 12)
                f.tube((x, height+4, a*s), (x, height+5.21, a*s), 7.38, SEA, 12)
                f.tube((x, height+5.21, a*s), (x, height+5.45, a*s), 6.52, INK, 12)
                for k in range(-2, 3):
                    f.box(x, height+5.71, a*s+k*1.84, 12-abs(k)*1.32, .57, .76, ALLOY)
        for x in (-86, 87):
            height = 115 if s < 0 else 78
            f.tube((x, 0, 27*s), (x, height-22, 27*s), 5.3, ALLOY, 14, 3.66)
            for j in range(4):
                y = height-22+j*5.5
                f.tube((x, y, s*27), (x, y+5.5, s*27), 3.7, ORANGE if j%2 else CHALK, 14)
            f.tube((x, height, s*27), (x, height+.43, s*27), 4.11, INK, 14)
        for x in (-55, 0, 53):
            f.box(x, 14, s*54, 22, 4.2, 17, SLATE)
            f.box(x, 16.48, s*54, 22.67, .76, 18, OCHRE)
            for t in BOTH:
                f.box(x+t*9, 6, s*54, 1.61, 12, 5, GREEN)
            f.tube((x, 15, s*53), (x, 15, s*8), 2, CHALK, 10)
        _girder(f, -97, 97, 16.9, s*8, 13.75, 17, GREEN, .97)
        f.box(0, 22.46, s*8, 192, 11.33, 1.52, NAVY)
        _windows(f, 0, 23.43, s*8.82, 190, 6.33, s, 36)
    f.box(0, 15.35, 0, 196, 2, 20, BLUE)
    f.box(0, 30, 0, 198, 2.82, 20, IVORY)
    for x in (-95, -43, 42, 87):
        f.box(x, 15.35, 0, 5, 5.12, 28, SEA)
    f.box(0, 30, 10.19, 68, 4.1, 2., ORANGE)
    f.sign(0, 30, 11.36, 'THERMAL', 2.66)


def _museum(f):
    """Old mail terminal. A plane suspended within a double shell of open arcs."""
    yield _line(f, 'Mail plane', 'z', 0, 10.2, (-140, -73, 73, 139), 4., 8, 24)
    yield _line(f, 'Parcel post', 'x', 0, 5.2, (-161, -117, 117, 164), 3.13, 83, 18)
    yield _line(f, 'Signal cabin', 'z', 82, 6, (-119, -62, 62, 118), 3., 0, 16)
    yield _line(f, 'Observation platform', 'z', -84, 21, (-112, -64, 64, 111), 2.7, 0, 32)
    yield _line(f, 'Spar gallery', 'x', 0, 59, (-149, -98, 98, 150), 3., 0, 74)
    if not f.s:
        return
    _plane(f, 19, 1.09, SEA, False)
    _girder(f, -79, 79, 65, 0, 6.7, 20, GREEN, 1.14)
    for z in (-8, 8):
        f.box(0, 19.08, z, 24, .88, 2.85, NAVY)
    for s in BOTH:
        for z in (-67, -27, 27, 67):
            for t in BOTH:
                f.box(s*85+11*t, 2.18, z, 7, 4.36, 9, SLATE)
                f.box(s*85+11*t, 8.98, z, 4.3, 11.24, 6.7, ORANGE)
                f.beam((s*85+11*t, 2.68, z), (s*85+7*t, 14, z), 1.33, IVORY)
            f.beam((104*s, 2, z), (78*s, 66, z), 3.94, SEA, depth=4.67)
            f.beam((66*s, 0, z), (78*s, 66, z), 3.14, IVORY)
            f.box(66*s, 2.33, z, 11, 4.66, 12, GREEN)
            f.box(s*83, 15, z, 33.42, 3.2, 9.22, GREEN)
        f.box(85*s, 14, 0, 37, 1.46, 143, NAVY)
        f.box(85*s, 29, 0, 41, 1.35, 147, CHALK)
        for x in (69, 100):
            _girder(f.at(s*x, 0, 1), -70, 70, 14.74, 0, 13.87, 16, GREEN)
        for z in (-49, -12, 12, 48):
            _room(f.at(84*s, z), 29.68, 26, 7, 19, IVORY)
        f.box(79*s, 65.53, 0, 6.11, 3.83, 147, ORANGE)
        for t in BOTH:
            f.beam((s*10.9, 21.81, 8*t), (s*25, 71.44, 27*t), .44, INK)
            f.box(s*10.9, 19.09, t*8, 6, .92, 3.78, ORANGE)
            f.beam((s*30.4, 41.5, -4), (s*36, 72, 27*t), .41, INK)
            _girder(f, -79, 79, 65, s*(27 if t < 0 else 67), 6.7, 20, ORANGE, 1.14)
    for j in range(14):
        def chord(i):
            return -83+166*i/14, 73.6+12*sin(i*pi/14)
        x, y = chord(j)
        u, h = chord(j+1)
        for z in (-52, 0, 52):
            f.beam((x, y, z), (u, h, z), 51.86, LIGHT if j%4 else SEA, depth=1.56)
            f.beam((x, y-1.13, z+25), (u, h-1.13, z+25), 1.5, CHALK)
    for x in range(-72, 73, 24):
        for z in (-67, -27, 27, 67):
            h = 73.6+12*cos(x*pi/166)-71
            f.box(x, 71+h/2, z, 2.23, h, 2.8, BLUE)
    for s in BOTH:
        f.box(0, 68.13, s*68.1, 57, 6.39, 2.14, ORANGE)
        f.sign(0, 68, s*69.29, 'AIR MAIL', 3.88, s)


def _beacon(f):
    """Coastal approach light, ring balcony and a high service wicket."""
    yield _line(f, 'Beacon base', 'x', 0, 8, (-110, -49, 49, 109), 4., 0, 20)
    yield _line(f, 'Beacon rise', 'z', 0, 6, (-116, -41, 41, 116), 3.3, 0, 20)
    yield _line(f, 'White balcony', 'z', 0, 32, (-108, -42, 41, 108), 4.3, 0, 46)
    yield _line(f, 'Lantern room', 'z', 0, 93, (-122, -24, 24, 122), 2.6, 0, 105)
    if not f.s:
        return
    for s in BOTH:
        for t in BOTH:
            f.box(30*s, 1.2, 30*t, 18, 2.4, 18, SLATE)
            f.beam((30*s, 2, 30*t), (16*s, 43, 16*t), 6.74, ORANGE)
            f.beam((30*s, 2, 30*t), (11*s, 19, 28*t), 2.89, IVORY)
            f.beam((28*s, 19, 11*t), (30*s, 2, 30*t), 2.91, GREEN)
            f.box(9*s, 92, 9*t, 3.5, 17, 3.5, NAVY)
            f.beam((14*s, 104, 14*t), (0, 116, 0), 1.41, IVORY)
        _room(f.at(s*30, 0), 20, 12, 13, 18, CHALK)
        for z in (-32, 32):
            f.tube((s*25, 16, z), (s*25, 29, z), 2.91, NAVY, 8)
            f.tube((s*25, 29, z), (s*25, 32, z), 3.31, OCHRE, 8)
    for y, h, r, w, tone in (
            (17, 3., 44, 44, GREEN), (42, 3., 34, 34, FOAM),
            (45, 16., 24, 18, GREEN), (61, 9., 18, 15, CHALK),
            (70, 12., 15, 13, ORANGE), (82, 3., 19, 19, NAVY), (100, 3., 18, 18, IVORY),
            (103, 1.4, 18, 18, ORANGE), (104.4, 12., 15.6, 2, GREEN)):
        f.tube((0, y, 0), (0, y+h, 0), r, tone, 22, w)
    f.tube((0, 116, 0), (0, 132, 0), 1., INK, 8, .31)
    for j in range(18):
        a = j*tau/18
        x, z = cos(a), sin(a)
        for y, r in ((20, 43), (85, 18)):
            f.box(x*r, y+1.2, z*r, .65, 2.4, .65, NAVY)
            f.beam((x*r, y+2.27, z*r), (r*cos(a+tau/18), y+2.27, r*sin(a+tau/18)), .43, CHALK)
    for side in BOTH:
        f.box(12*side, 93, 0, 5.72, 12, 13, GREEN)
        f.tube((12*side, 93, -6), (12*side, 93, -7.47), 3.92, GOLD, 12)
        f.tube((12*side, 93, 6), (12*side, 93, 7.47), 3.92, CHALK, 12)


def _tunnel(f):
    """The old wind tunnel. White converging bells, orange flanges and bypass ducts."""
    yield _line(f, 'Wind tunnel', 'z', 0, 25, (-117, -64, 66, 122), 4., 0, 38)
    yield _line(f, 'Traverse', 'x', 0, 5, (-109, -43, 41, 110), 3., 0, 19)
    yield _line(f, 'Recirculation', 'z', -39, 11.5, (-101, -52, 55, 98), 3., 0, 24)
    yield _line(f, 'Instrument rack', 'x', 0, 48, (-118, -59, 52, 102), 2.88, 0, 57)
    if not f.s:
        return
    profile = ((-70, 16), (-62, 18), (-42, 15.7), (-19, 9), (0, 8),
               (29, 9), (43, 14), (61, 15), (69, 15))
    for i, (z, r) in enumerate(profile):
        def point(j, gap=0):
            a = j*tau/20
            return (r+gap)*cos(a), 25+(r+gap)*sin(a), z
        inner = [point(j) for j in range(20)]
        outer = [point(j, 1.22) for j in range(20)]
        for j in range(20):
            if i in (0, len(profile)-1):
                p = [outer[j-1], outer[j], inner[j], inner[j-1]]
                f.s.face([f.p(*v) for v in (p if i else p[::-1])], 'paint', ORANGE)
            if i:
                a = [last_in[j], last_in[j-1], inner[j-1], inner[j]]
                b = [last_out[j-1], last_out[j], outer[j], outer[j-1]]
                f.s.face([f.p(*v) for v in a], 'paint', BLUE if i%3 else OCHRE)
                f.s.face([f.p(*v) for v in b], 'paint', IVORY if i%3 else SEA)
            f.beam(outer[j-1], outer[j], 1.81, ORANGE, depth=1.5)
        last_in, last_out = inner, outer
    for s in BOTH:
        for z in (-48, -24, 26, 50):
            f.box(12*s, 2.1, z, 11.43, 4.2, 9, SLATE)
            f.beam((s*11, 4, z), (s*9, 17, z), 4.65, GREEN)
        for z in (-41, 41):
            f.box(47*s, 12, z, 4, 24, 5.66, SLATE)
            f.beam((47*s, 16, z), (36*s, 20, z), 2.43, ORANGE)
        f.tube((38*s, 21, -46), (38*s, 21, 46), 4.6, ALLOY, 14)
        for z, r in ((-46, 16), (46, 14)):
            f.tube((38*s, 21, z), (s*r, 25, z), 4.17, BLUE, 12)
            f.tube((27*s, 23, z), (24*s, 23.44, z), 4.54, ORANGE, 12)
        for z in (-7, 7):
            f.box(49*s, 22, z, 3.88, 44, 2.71, GREEN)
            f.beam((49*s, 31, z), (31*s, 42.7, z), 1.89, CHALK)
        _girder(f, -51, 51, 43, s*7, 11, 12, ORANGE)
    f.box(0, 43, 0, 113, 1.66, 16, NAVY)
    f.box(0, 54.48, 0, 113, 1.77, 16, IVORY)
    _room(f.at(38, 0), 55.37, 28, 6, 13.21, GREEN)
    f.box(0, 43.24, -8.36, 24, 2.93, .98, BLUE)
    f.sign(0, 43.27, -8.92, 'TUNNEL', 1.75, -1)


def _depot(f):
    """Overland parcels. Stacked conveyors with high, windowside return paths."""
    yield _line(f, 'Freight sort', 'x', 0, 5.7, (-124, -83, 82, 128), 2.53, 0, 19)
    yield _line(f, 'Dispatch conveyor', 'z', -35, 4.5, (-93, -54, 54, 102), 2.32, 0, 19)
    yield _line(f, 'Customs', 'z', 41, 6, (-102, -52, 54, 102), 2.6, 0, 21)
    yield _line(f, 'Return belt', 'x', 0, 22.5, (-110, -71, 71, 107), 2.8, 0, 33)
    if not f.s:
        return
    f.box(0, 16, 0, 158, 2.44, 32, BLUE)
    for s in BOTH:
        _girder(f, -79, 79, 17.23, s*14, 14, 19, SEA)
        f.box(0, 31.63, s*9, 168, 1.44, 18, IVORY)
        f.box(0, 32.67, s*11, 166, .64, 8.64, GREEN)
        f.box(0, 12, s*13, 167, 1.01, 5.3, SLATE)
        for j in range(-7, 8):
            x = j*10
            f.box(x, 13.68, s*13, 7.12, 2.32, 4.2, CHALK if j%2 else ORANGE)
            f.box(x, 14, s*13, .58, 2.44, 4.47, NAVY)
        for x in (-66, -18, 20, 67):
            f.box(x, 8, s*9, 3.9, 16, 3.81, OXIDE)
            f.beam((x, 9, s*9), (x+8, 16, s*10), 1.76, ORANGE)
            f.box(x, 2.47, s*9, 4.28, 4.94, 4.36, SLATE)
            f.box(x, 4.81, s*36, 23, 9.62, 31, BLUE)
            f.box(x, 10, s*36, 24, .93, 32, ALLOY)
            _windows(f, x, 6, 51.55*s, 22, 3.71, s, 7, LIGHT)
        for x in (-35, 41):
            f.box(x, 11.6, 39*s, 35, 2.29, 24, OCHRE)
            _room(f.at(x, 39*s), 12.75, 27.7, 8, 18.4, GREEN)
            for u in (-14, 14):
                f.box(x+u, 15, s*26, 2.35, 5.6, 24, ORANGE)
    f.box(0, 31.75, 18.26, 33.58, 3.64, 1.16, NAVY)
    f.sign(0, 31.75, 18.96, 'FREIGHT', 2.58)


def _mark_arc(f, x, z, r, start, angle, width, color, count, y=.024):
    """A constant-width arc of taxi guidance or a compass rose."""
    def p(i, radius):
        a = start+i*angle/count
        return f.p(x+radius*cos(a), y, z+radius*sin(a))
    for i in range(count):
        f.s.face([p(i, r-width/2), p(i+1, r-width/2),
                  p(i+1, r+width/2), p(i, r+width/2)], 'paint', color, False)


def _hatch(f, n):
    """High-visibility exclusion area at a service bay."""
    width = 3*n+4
    f.stripe(0, 0, width, 6.4, '66453d', .027)
    for s in BOTH:
        f.stripe(0, s*3.08, width, .32, CHALK, .034)
    for i in range(n):
        x = 1.5+3*i-width/2
        _paint(f, (x, -2.81), (x+4, 2.81), .86, ORANGE, .034)


def _stand(f, wide, deep, tone):
    """Aircraft stand boundary, lead-in marks and wheel stops."""
    for s in BOTH:
        f.stripe(s*wide/2, 0, .43, deep-.43, IVORY, .022)
        f.stripe(0, s*deep/2, wide+.43, .43, IVORY, .022)
        for j in range(5):
            f.stripe(s*(wide*.5-1.6), -deep*.5+j*2.3+1.4, 2.44, .93, tone, .022)
    f.stripe(0, -deep*.11, .53, deep*.78, tone, .023)
    for i, w in enumerate((12, 7, 4)):
        f.stripe(0, deep*.28-3*i, w, .67, tone, .026)
    for s in BOTH:
        for i in range(4):
            f.stripe(s*wide*.25, deep*.5-2-2.5*i, .46, 1.87, IVORY, .023)


def _tug(f, color, trailer=True):
    """Low tow tractor pulling a pair of covered baggage dollies."""
    f.box(0, 1.14, 0, 4.1, 1.34, 7.66, color)
    f.box(0, .74, -3.65, 4.39, .72, 1.17, NAVY)
    f.box(0, 2.56, -.46, 3.61, 1.5, 3.62, INK)
    f.box(0, 3.47, -.46, 4.11, .34, 4.18, IVORY)
    f.box(1.32, 3.96, .61, .59, .73, .59, ORANGE)
    for s in BOTH:
        f.box(1.39*s, 1.31, -3.85, .68, .44, .17, LIGHT, solid=False)
        f.tube((-2.29, .77, 2.38*s), (2.29, .77, 2.38*s), .77, INK, 8)
    if trailer:
        for i in range(2):
            z = 9+8*i
            f.box(0, .83, z-4.3, .42, .42, 3.07, SLATE)
            f.box(0, .86, z, 4.21, .64, 6.3, ORANGE)
            f.box(0, 2.41, z, 3.91, 2.46, 5.96, IVORY if i == 0 else color)
            f.box(0, 2.55, z, 3.97, .64, 6.1, GREEN)
            f.tube((-2.32, .64, z), (2.32, .64, z), .64, INK, 8)


def _light(f, h):
    """Twin apron floods, with a folded pair of visors."""
    f.box(0, .83, 0, 2.1, 1.66, 2.1, ORANGE)
    f.box(0, h/2, 0, .6, h, .6, IVORY)
    f.box(0, h, 0, 6.44, .44, .68, NAVY)
    for s in BOTH:
        f.box(s*1.93, h-.1, .44, 2.73, 1.78, .86, SLATE)
        f.box(s*1.93, h-.2, .923, 2.34, 1.24, .12, CHALK, 'lamp', False)
        f.box(s*1.93, h+.81, .68, 2.96, .23, 1.8, NAVY)


def _windsock(f, h):
    f.box(0, .71, 0, 2.6, 1.42, 2.6, NAVY)
    f.box(0, h/2, 0, .48, h, .48, IVORY)
    f.box(0, h*.77, 0, .51, h*.12, .51, ORANGE)
    f.beam((0, h, 0), (3., h+1.33, 0), .21, SLATE)
    f.beam((0, h, 0), (3., h-1.33, 0), .21, SLATE)
    for i in range(5):
        f.tube((3.+2*i, h-.56*i, 0), (5.+2*i, h-.56*(i+1), 0),
               1.58-i*.18, ORANGE if i%2 == 0 else CHALK, 8, 1.4-i*.18)


def _weather(f, tone):
    """A compass calibration circle under the weather mast, clear on both axes."""
    for r, col, w in ((45, IVORY, .43), (47.6, tone, .76), (52, CHALK, .39)):
        _mark_arc(f, 0, 0, r, 0, tau, w, col, 48)
    for j in range(48):
        a = j*tau/48
        lo = 40 if j%3 else 34
        _paint(f, (lo*cos(a), lo*sin(a)), (44*cos(a), 44*sin(a)),
               .61 if j%3 else 1.69, tone if j%3 else FOAM)
    for k in range(4):
        side = f.at(0, 0, k)
        side.stripe(0, 68.5, .42, 28, GOLD)
        for s in BOTH:
            _paint(side, (0, 54), (s*4.1, 64), 1.38, IVORY, .025)
            side.stripe(s*6.2, 68.5, .48, 28, IVORY)
        side.stripe(0, 74.7, 10, .71, ORANGE, .021)
        _hatch(side.at(23, 33), 5)
    _room(f.at(52, -48), 0, 24, 6.1, 13, tone)
    for x in (47, 55):
        f.box(x, 7.31, -48, 6.6, 1.4, 7, BLUE)
        for i in range(-2, 3):
            f.stripe(x+i, -48, .36, 5.88, ALLOY, 8.025)
    # Radio hut mast and electrical cabinets on the four-footed plinth.
    f.box(60, 13.31, -48, .51, 13.5, .51, IVORY)
    for y in (14, 16, 18):
        f.box(60, y, -48, 7.2, .36, .44, ORANGE)
    for x in (43, 48, 53):
        f.box(x, 1.82, 53, 4.11, 3.64, 6.3, tone)
        f.box(x, 3.71, 53, 4.34, .28, 6.4, IVORY)
        for j in range(5):
            f.box(x, 1.41+j*.39, 49.79, 2.62, .16, .16, INK, solid=False)
    _light(f.at(35, -63), 18)
    _windsock(f.at(-44, 49, 2), 18)


def _hangar_apron(f, tone):
    """Parallel painted tow lines and maintenance marks at both open doors."""
    _stand(f, 66, 156, GOLD)
    for s in BOTH:
        f.stripe(s*53, 0, .54, 182, GOLD, .016)
        f.stripe(s*78, 0, .74, 149, IVORY)
        f.stripe(s*26, s*87, 96, .37, CHALK, .017)
        _hatch(f.at(-25*s, 84*s), 9)
        for t in BOTH:
            _mark_arc(f, s*23, 60*t, 23, (0 if s < 0 else pi) - (pi*.5 if s*t > 0 else 0),
                      pi*.5, .56, tone, 12)
            f.stripe(s*52, t*83, 58, .56, tone, .024)
        for j in range(7):
            f.stripe(s*8, -57+j*19, 1.44, 6, IVORY, .028)


def _service(q, seed):
    """Fixed placements. Seed changes vehicle paint only, never clearance."""
    rng = Random(seed)
    for x, z, turn, color in ((675, 1233, 0, GOLD), (-823, 1505, 1, ORANGE),
                              (-1399, 1220, 0, SEA)):
        _hangar_apron(q.at(x, z, turn), color)
    for x, z, turn, color in ((319, 1260, 0, SEA), (836, 1501, 0, ORANGE),
                              (-1830, 1500, 3, OCHRE)):
        _weather(q.at(x, z, turn), color)
    # Extra marshalling area along the sheltered side of Stratos.
    for x in (777, 817, 857):
        _stand(q.at(x, 1230), 38, 83, GOLD)
        _hatch(q.at(x, 1284), 8)
    _room(q.at(803, 1299), 0, 42, 7.7, 18, GREEN)
    _room(q.at(848, 1176), 0, 29, 9, 13, ORANGE)
    for x, z, k in ((761, 1280, 0), (840, 1288, 2), (577, 1168, 0),
                    (-716, 1542, 2), (-1494, 1141, 0), (-1880, 1866, 3)):
        _light(q.at(x, z, k), 15)
    _windsock(q.at(546, 1274), 21)
    for x, z, k, train in ((777, 1215, 0, True), (817, 1228, 0, False),
                           (780, 1443, 1, True), (369, 1324, 3, True),
                           (-1785, 1438, 1, False), (-1340, 1304, 3, False),
                           (151, 1620, 0, True), (235, 1687, 2, True),
                           (-239, 1273, 2, True), (-177, 1472, 0, False),
                           (-1713, 1704, 1, True), (-1809, 1894, 3, False),
                           (-735, 1558, 0, True)):
        _tug(q.at(x, z, k), rng.choice((SEA, ORANGE, OCHRE)), train)
    for x, z in ((200, 1540), (-200, 1380), (-1762, 1801)):
        f = q.at(x, z)
        for s in BOTH:
            for t in BOTH:
                _stand(f.at(s*44, t*98), 48, 55, GOLD)
                _light(f.at(s*72 if x == -1762 else s*77, t*101, 2 if t > 0 else 0), 14)
                _hatch(f.at(s*38, t*62), 9)
                for i in range(7):
                    f.stripe(15*s, t*(50+4*i), 5, 1.68, CHALK if i%2 else ORANGE)
                f.stripe(12*s, t*88, .39, 88, GOLD)
                for j in range(7):
                    f.stripe(11.3*s, t*(32+j*15), .71, 1.31, IVORY, .017, 'lamp')
    for x, z, k in ((294, 1689, 3), (555, 1773, 2), (-267, 1495, 1),
                    (-1873, 1758, 0), (829, 1275, 1), (-766, 1276, 2)):
        _tug(q.at(x, z, k), ORANGE, False)


def _plan(q):
    yield from _gull(q.at(200, 1540))
    yield from _tunnel(q.at(-1610, 1225))
    yield from _depot(q.at(-744, 1813))
    yield from _power(q.at(-958, 1229))
    yield from _museum(q.at(-1762, 1801))
    yield from _beacon(q.at(-1398, 1811))
    yield from _workshop(q.at(-306, 1638), 'Compass', 0)
    yield from _workshop(q.at(700, 1818, 1), 'Island', 1)
    yield from _workshop(q.at(-956, 1810, 2), 'Oriole', 2)
    yield from _rescue(q.at(-88, 1834), 'Rescue', 0)
    yield from _rescue(q.at(550, 1790, 3), 'Watch', 1)
    yield from _rescue(q.at(-586, 1812, 2), 'Medics', 2)
    yield from _tanker(q.at(-1070, 1508))
    yield from _tram(q.at(89, 1826), 'Coast tram', 0)
    yield from _tram(q.at(-1816, 1212, 1), 'Express', 1)
    yield from _tanks(q.at(-631, 1229), 'Kerosene', 0)
    yield from _tanks(q.at(-1356, 1518, 3), 'Refinery', 1)
    yield from _slip(q.at(-334, 1824), 'West slip', 0)
    yield from _slip(q.at(340, 1825), 'East slip', 1)
    yield from _slip(q.at(889, 1812, 2), 'Pontoon', 2)
    yield from _cradle(q.at(-200, 1380))
    yield from _arrival(q.at(0, 1222))
    yield from _station(q.at(319, 1260), 'Tower', 0)
    yield from _station(q.at(836, 1501), 'Radar', 1)
    yield from _station(q.at(-1830, 1500, 3), 'Search', 2)
    yield from _hangar(q.at(675, 1233), 'Stratos', 0)
    yield from _hangar(q.at(-823, 1505, 1), 'Founders', 1)
    yield from _hangar(q.at(-1399, 1220), 'Training', 2)
    yield from _float(q.at(606, 1496), 'Mistral', 1., True)
    yield from _float(q.at(-557, 1497, 2), 'Egret', .89, False)
    yield from _float(q.at(-1602, 1484, 1), 'Skimmer', 1.13, True)


def lines(q):
    # Never build geometry while the caller enumerates route metadata.
    yield from _plan(Frame(None, q.k, q.x, q.z))


def build(q: Frame, seed):
    _coast(q)
    for _ in _plan(q):
        pass
    _service(q, seed)
