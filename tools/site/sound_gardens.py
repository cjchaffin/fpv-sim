"""Longshore Gardens. Marine botany, tide science and a floating flower market.

Build in the launch frame, with positive Z towards the open sea. Stations
and routes share one set of placements. The caller supplies water, road
links, the launch and batching.
"""
from math import ceil, cos, pi, sin, tau
from random import Random

from estuary import CHALK, FOAM, NAVY, SLATE, TIDE, Line
from mesh import add, lerp, mul, sub

JADE, MINT, PINE = '119878', '7bdfbe', '144a48'
LEMON, BERRY, PETAL = 'ffdc39', 'e02d68', 'ff9da0'
SEAGLASS, ICE, IRON = '5fadc1', 'c4ebd8', '233943'
LOAM, CLAY, REED = '694b40', 'b66d4e', 'c99c68'
GREENS = ('348954', '9ac95b', '1c7351', '66af55')
SIDES = (-1, 1)


def _run(f, name, x, y, z, half, radius, roof, *, across=False, at=0, lead=32, out=32):
    """One physical aperture and its overhead probe, in building coordinates."""
    g = f.at(x, z, 3 if across else 0)
    path = tuple(g.p(0, y, t) for t in (-half-lead, -half, half, half+out))
    return Line('Garden / '+name, path, radius, (g.p(0, y, at), g.p(0, roof, at)))


def _face(f, pts, color, mat='paint', solid=True):
    f.s.face([f.p(*p) for p in pts], mat, color, solid)


def _skin(f, a, b, c, d, color, *, inside=ICE, mat='paint', shift=(0, -.25, 0)):
    """Folded panels with a shaded inner skin and a diagonal on nonplanar bays."""
    for tri in ((a, b, c), (a, c, d)):
        _face(f, tri, color, mat)
        _face(f, [add(p, shift) for p in reversed(tri)], inside, mat)


def _coast(f, sections, tint, road=None):
    """Tessellate a ruled deck and drop its outside rim through the water."""
    def wall(a, b):
        _face(f, (a, b, add(b, (0, TIDE-.35, 0)), add(a, (0, TIDE-.35, 0))), SLATE)
        # Rub strips and capped piles describe the tide line at speed.
        # Avoid the two approach seams and the full width of the rear turn.
        x, _, z = lerp(a, b, .5)
        if min(a[2], b[2]) < 1093 or max(a[2], b[2]) > 1967:
            return
        if max(a[2], b[2]) >= 1770 and min(abs(a[0]), abs(b[0])) < 270:
            return
        if abs(b[0]-a[0])+abs(b[2]-a[2]) < 20:
            return
        f.beam(add(lerp(a, b, .09), (0, -.75, 0)), add(lerp(a, b, .91), (0, -.75, 0)),
               .93, PINE, depth=.78)
        if int(x+z) % 3 == 0:
            f.box(x, -1.08, z, 1.8, 3, 1.8, NAVY)
            f.box(x, .54, z, 1.88, .33, 1.88, LEMON)

    n = ceil(max(r-l for z, l, r in sections)/68)
    for (z, l, r), (u, a, b) in zip(sections, sections[1:]):
        count = ceil(max(u-z, abs(a-l), abs(b-r))/62)
        for k in range(count):
            v0, v1 = k/count, (k+1)/count
            p = lerp((l, 0, z), (a, 0, u), v0)
            q = lerp((r, 0, z), (b, 0, u), v0)
            s = lerp((l, 0, z), (a, 0, u), v1)
            t = lerp((r, 0, z), (b, 0, u), v1)
            wall(s, p)
            wall(q, t)
            for i in range(n):
                _face(f, (lerp(p, q, i/n), lerp(s, t, i/n), lerp(s, t, (i+1)/n),
                          lerp(p, q, (i+1)/n)), tint, 'asphalt' if road else 'floor')
    for k, (z, l, r) in enumerate((sections[0], sections[-1])):
        spans = ((l, road-13), (road+13, r)) if road and not k else ((l, r),)
        for a, b in spans:
            while a < b:
                end = min(b, a+64)
                p, q = (a, 0, z), (end, 0, z)
                wall(q, p) if k else wall(p, q)
                a = end


def _shore(q):
    # Inlets separate the laboratory wings. The outermost islands dogleg
    # around a sheltered berth and two floating flower quays.
    _coast(q, [(1090, 58, 307), (1140, 34, 425), (1250, 34, 451), (1370, 69, 421),
               (1450, 52, 445), (1580, 39, 445), (1640, 31, 406), (1700, 46, 460),
               (1860, 37, 448), (1930, 86, 431), (1970, 139, 304)], 'cbc5aa', 200)
    _coast(q, [(1090, -359, -45), (1160, -458, -38), (1270, -462, -35),
               (1350, -408, -74), (1450, -466, -65), (1570, -445, -30),
               (1675, -474, -42), (1820, -465, -32), (1910, -423, -62),
               (1970, -335, -121)], 'adb6ae', -200)
    _coast(q, [(1110, 603, 831), (1190, 529, 927), (1320, 516, 949), (1430, 584, 877),
               (1490, 533, 944), (1633, 544, 927), (1680, 653, 865), (1720, 572, 917),
               (1870, 522, 948), (1950, 649, 819)], 'cec9ac')
    _coast(q, [(1107, -1844, -1652), (1160, -1910, -1560), (1290, -1937, -1524),
               (1410, -1897, -1537), (1463, -1750, -1539), (1542, -1712, -1497),
               (1640, -1703, -1505), (1702, -1863, -1560), (1776, -1931, -1521),
               (1900, -1925, -1554), (1950, -1852, -1630)], '9db5af')
    _coast(q, [(1101, -1371, -1159), (1182, -1431, -1053), (1310, -1426, -1028),
               (1422, -1401, -1053), (1497, -1436, -1014), (1621, -1421, -1009),
               (1670, -1393, -1116), (1710, -1378, -1047), (1828, -1420, -1014),
               (1931, -1333, -1098)], 'cec0aa')
    _coast(q, [(1324, -881, -635), (1385, -971, -562), (1511, -941, -550),
               (1586, -904, -617), (1615, -786, -660)], 'e3d0ae')
    _coast(q, [(1105, -704, -590), (1150, -747, -546), (1250, -751, -534),
               (1292, -676, -551)], 'bfbc9c')
    _coast(q, [(1632, -909, -839), (1718, -974, -749), (1850, -952, -772),
               (1930, -869, -701), (1964, -754, -652)], 'b0b6a0')


def _gem(f, p, r, h, color, *, mat='paint', drift=(0, 0, 0)):
    """A faceted bud or pendant, flattened and bent along its growth axis."""
    top, base = add(p, add((0, h, 0), drift)), add(p, (0, -h*.62, 0))
    rim = [add(p, t) for t in ((r, 0, 0), (0, 0, r), (-r, 0, 0), (0, 0, -r))]
    for a, b in zip(rim, rim[1:]+rim[:1]):
        _face(f, (a, top, b), color, mat)
        _face(f, (a, b, base), color, mat)


def _sprout(f, x, y, z, size, rng, flower=None):
    phase = rng.random()*tau
    for i in range(4):
        t = phase+i*tau/4
        dx, dz = size*cos(t), size*sin(t)
        _gem(f, (x+.51*dx, y+.55*size, z+.51*dz), .6*size, .95*size,
             rng.choice(GREENS), drift=(dx*.53, -.36*size if i % 2 else 0, dz*.53))
    if flower:
        _gem(f, (x, y+size*1.21, z), .57*size, .79*size, flower)


def _bed(f, x, y, z, w, d, h, rng, flower=BERRY):
    """Curbed beds with a top layer of loam and staggered coastal plants."""
    f.box(x, y+h/2, z, w, h, d, CLAY)
    f.box(x, y+h, z, w+.3, .48, d+.3, CHALK)
    f.box(x, y+h+.25, z, w-.51, .23, d-.51, LOAM)
    n = max(1, int(max(w, d)/5.6))
    for i in range(n):
        t = (i+.5)/n-.5
        a, b = (t*w, 0) if w > d else (0, t*d)
        _sprout(f, x+a, y+h+.18, z+b, min(w*.45, d*.45, rng.uniform(2.4, 4.2)), rng,
                flower if i % 3 != 1 else None)


def _pendant(f, x, y, z, drop, rng, tint=LEMON):
    """Suspended, luminous seed pods with trailing vines."""
    h = y-drop
    f.box(x, (y+h)/2, z, .46, drop, .46, PINE)
    f.tube((x, h-2, z), (x, h, z), 1.85, JADE, 8, 3.6)
    _gem(f, (x, h-2.2, z), 1.53, 1.68, tint, mat='lamp')
    for i in range(5):
        a = i*tau/5
        u, v = x+3*cos(a), z+3*sin(a)
        _gem(f, (u, h-.62, v), 1.34, 2.18, rng.choice(GREENS))
        f.beam((u, h, v), (u+.66*cos(a), h-rng.uniform(3.1, 6), v+.66*sin(a)), .53, JADE)


def _tree(f, x, y, z, h, rng):
    # Root collars and irregular, overlapping crowns bring shade and scale
    # to the upper decks. Keep the shape inside the original planting radius.
    r = min(h*.29, 7.2)
    f.tube((x, y-.16, z), (x, y+1.13, z), r, REED, 8, r*1.05)
    f.tube((x, y+1.04, z), (x, y+1.27, z), r*.93, LOAM, 8)
    f.tube((x, y, z), (x, y+.82*h, z), .055*h, LOAM, 7, .026*h)
    for i in range(4):
        t = i*tau/4+.32+.44*sin(h)
        p = (x+.23*h*cos(t), y+(.7+.08*sin(t+h))*h, z+.23*h*sin(t))
        f.beam((x, y+.38*h, z), p, .051*h, CLAY)
        tint = rng.choice(GREENS)
        top = add(p, (h*.07*cos(t), h*.28, h*.07*sin(t)))
        low = add(p, (0, -.18*h, 0))
        rim = [add(p, _polar(k, h*(.28+.025*cos(k+t)), h*.07*sin(k+t), 6)) for k in range(6)]
        for a, b in zip(rim, rim[1:]+rim[:1]):
            _face(f, (a, top, b), tint)
            _face(f, (a, b, low), GREENS[2])
    _gem(f, (x, y+.86*h, z), .28*h, .22*h, GREENS[1])


def _board(f, x, y, z, title, width, size, side=1, tint=PINE):
    f.box(x, y, z, width, size*1.52, .8, tint)
    f.box(x, y+size*.76, z, width+.26, .36, .92, LEMON)
    f.sign(x, y, z+.54*side, title.upper(), size, side)


def _branch(f, points, width, color, depth=None):
    for a, b in zip(points, points[1:]):
        f.beam(lerp(a, b, -.008), lerp(a, b, 1.008), width, color, depth=depth)


def _orchid(f, rng, title):
    if rng is None:
        return [
            _run(f, title+' Gate', 0, 6.5, 0, 32, 5.5, 17, lead=378, out=458),
            _run(f, title+' petal throat', 0, 59, 0, 18, 5.3, 74, lead=95, out=90),
            _run(f, title+' nursery', -54, 7, 0, 32, 4.5, 17),
            _run(f, title+' east steps', 55, 7, 0, 32, 5.2, 17),
            _run(f, title+' undercroft', 0, 7, 0, 91, 4.8, 17, across=True),
        ]
    f.box(0, 17, 0, 186, 3, 64, FOAM)
    f.box(0, 18.65, 0, 185.5, .58, 63.8, PINE)
    for s in SIDES:
        for t in SIDES:
            for x in (28, 79):
                a, b = (x*s, 0, 23*t), ((x+6)*s, 16, 23*t)
                f.beam(a, b, 6, JADE, depth=5.4)
                f.box(x*s, 1, 23*t, 9, 2, 8, PINE)
                for k in (.18, .59):
                    f.beam(lerp(a, b, k), lerp(a, b, k+.18), 6.3, LEMON, depth=5.8)
            f.box(86*s, 12, 17*t, 13.6, 24, 15, SEAGLASS, 'glass')
            f.box(86*s, 24.8, 17*t, 15, 1.6, 16, PINE)
            _bed(f, 53*s, 18.9, 26*t, 35, 7, 2.4, rng)
            _pendant(f, 40*s, 15.6, 26*t, 4.6, rng)
        f.box(0, 20.4, s*31, 183, 3.4, 1.27, JADE)
        _board(f, 0, 22.3, s*31.5, title+' Gate', 56, 6.85, s)
        for x in (-75, -64, -53, 53, 64, 75):
            f.box(x, 20.4, s*31.7, 7, 1.85, .32, FOAM)

    # A folded corolla with a tall pink pair, a lower green pair and an
    # opening through the centre. The tips curve back towards the sea.
    for side in SIDES:
        for fore in SIDES:
            def vein(i, rib):
                t = i/16
                bulge = sin(pi*t)
                x = 20+(50 if fore > 0 else 80)*t+(21 if fore > 0 else 13)*rib*bulge
                y = 18.8+(112 if fore > 0 else 63)*t+(8 if fore > 0 else -7)*bulge
                z = fore*(18-10*t+7*bulge)-4*abs(rib)*bulge
                return (side*x, y, z)
            for i in range(16):
                for rib in (-1, 0):
                    a, b = vein(i, rib), vein(i+1, rib)
                    c, d = vein(i+1, rib+1), vein(i, rib+1)
                    if i == 0:
                        d = add(d, (.32*side, 0, 0))
                    if i == 15:
                        c = add(c, (.32*side, 0, 0))
                    color = (BERRY if rib else PETAL) if fore > 0 else (JADE if rib else MINT)
                    _skin(f, a, b, c, d, color, inside=color, shift=(0, 0, -.34))
            for rib in (-1, 0, 1):
                _branch(f, [vein(i, rib) for i in range(17)], 1.73 if rib else 2.4,
                        FOAM if rib else LEMON)
            f.beam((71*side, 19, 15*fore), vein(8, 1), 2.62, PINE)
        # The sepal truss ties into a small canopy above the centre line.
        f.beam((27*side, 19, 13), (8*side, 72, 5), 3.48, FOAM)
        f.beam((27*side, 19, -13), (8*side, 72, -5), 3.48, JADE)
        f.beam((8*side, 72, 5), (35.625*side, 60.45, 19.65), 2.8, LEMON)
    f.box(0, 72, 0, 21, 3.6, 14.7, PINE)
    f.tube((0, 73.7, 0), (0, 83.7, 0), 8, LEMON, 10, 3.5, 'lamp')
    _gem(f, (0, 88, 0), 6.6, 10.7, BERRY)


def _sunwheel(f, rng, title):
    if rng is None:
        return [
            _run(f, title, 0, 6.5, 0, 24, 5.5, 17, lead=256, out=596),
            _run(f, title+' lens', 0, 107, 0, 11, 5.5, 122, lead=84, out=100),
            _run(f, title+' collector', 0, 29.5, 0, 17, 3.6, 39),
            _run(f, title+' relay', -54, 27, 0, 16, 4.1, 40),
            _run(f, title+' dispatch', 56, 6.5, 0, 24, 4.7, 17),
            _run(f, title+' tram platform', 0, 7, 0, 84, 5.2, 17, across=True),
        ]
    f.box(0, 17.3, 0, 176, 2.6, 47.64, FOAM)
    f.box(0, 38.6, 0, 151, 2.9, 32, JADE)
    for side in SIDES:
        f.box(0, 19.4, 23*side, 174, 2.4, 1.16, LEMON)
        f.box(0, 17.31, side*23.91, 59.03, 2.62, .18, PINE)
        _board(f, 0, 20.63, 23.48*side, title, 59, 5.75, side)
        for x in (-80, -35, 35, 80):
            f.box(x, 8.1, 18*side, 6, 16.2, 5, PINE)
            f.box(x, 8, 18*side, 6.27, 4.8, 5.31, FOAM)
            f.beam((x, 18.5, 18*side), (x*.88, 38.5, 14*side), 3.9, IRON)
        for x in (-57, 57):
            _bed(f, x, 40, 10*side, 26, 6, 1.1, rng, LEMON)
            f.beam((72*side, 39, 12 if x > 0 else -12), (42*side, 74, x*.09), 2.85, FOAM)

    def p(i, r, z):
        t = tau*i/40
        return (r*cos(t), 78+r*sin(t), z)
    for i in range(40):
        j = i+1
        for z in (-9, 9):
            f.beam(p(i, 42, z), p(j, 42, z), 3.3, BERRY if z < 0 else LEMON, depth=2.5)
        f.beam(p(i, 42, -9), p(i, 42, 9), 1.48, FOAM)
        _skin(f, p(i, 42, -9), p(i, 42, 9), p(j, 42, 9), p(j, 42, -9),
              PINE, shift=(.27*cos(tau*i/40), .27*sin(tau*i/40), 0))
        if 23 <= i < 37:
            continue
        # Sun-tracking vanes with a dark leading edge and a luminous tip.
        extent = 65+7*sin(tau*i/8)
        a, b = p(i, 43, -6), p(j, 43, -6)
        c, d = p(j+1.3, extent, 8), p(i+1.3, extent, 8)
        _skin(f, a, b, c, d, JADE if i % 3 else MINT, inside=SEAGLASS)
        f.beam(a, d, 1.5, PINE)
        f.beam(d, c, 1.64, LEMON if i % 2 else FOAM)
        f.beam(b, p(j, 42, 8), 1.2, JADE)


def _link(f, rng, title):
    """Botanic footbridge with a suspended garden above the shipping cut."""
    if rng is None:
        return [
            _run(f, title+' channel', 0, 7, 0, 19, 5.5, 20, lead=80, out=88),
            _run(f, title+' walkway', 0, 27, 0, 80, 4.3, 40, across=True),
            _run(f, title+' ferry', -76, 6.5, 0, 18, 4.6, 20),
            _run(f, title+' ferry roof', 68, 27, 0, 14, 3.8, 40),
        ]
    f.box(0, 19.8, 0, 205, 2.6, 38, FOAM)
    f.box(0, 39, 0, 179, 1.5, 28, JADE)
    for s in SIDES:
        f.box(0, 22, s*18.5, 204.6, 2.1, 1.3, PINE)
        for x in (-96, -56, 56, 96):
            f.box(x, 9.4, s*13, 4.6, 18.8, 5, SLATE)
            f.beam((x, 21, s*14), (x*.9, 40, s*12), 2.45, BERRY)
        for x in range(-75, 76, 15):
            _pendant(f, x, 38.6, 11.8*s, 5.4+2.1*cos(.12*x), rng)
        for x in (-53, 53):
            _bed(f, x, 39.7, 8*s, 65, 8, 1.2, rng)
    _board(f, 0, 40, 14.4, title, 49, 5.1)


def _polar(i, r, y, n, zscale=1):
    return (r*cos(i*tau/n), y, r*zscale*sin(i*tau/n))


def _band(f, r, outer, y, h, tint, n=24, zscale=1):
    """A walkable, closed annular slab with a true open centre."""
    for i in range(n):
        j = i+1
        a, b, c, d = (_polar(i, r, y, n, zscale), _polar(j, r, y, n, zscale),
                      _polar(j, outer, y, n, zscale), _polar(i, outer, y, n, zscale))
        u, v, w, t = [add(p, (0, h, 0)) for p in (a, b, c, d)]
        for face, color in (((d, c, b, a), SLATE), ((u, v, w, t), CHALK),
                            ((a, b, v, u), PINE), ((d, t, w, c), tint)):
            _face(f, face, color)


def _dome(f, rng, title):
    """An open meridian slit frames the long focus barrel."""
    if rng is None:
        return [
            _run(f, title+' colonnade', 0, 6.3, 0, 104, 5, 14, at=-68),
            _run(f, title+' service road', 0, 6.3, 0, 104, 5, 14, across=True, at=71),
            _run(f, title+' balcony', 21, 32, 0, 46, 4.2, 41),
            _run(f, title+' rotunda', 0, 27, 0, 73, 5, 41, across=True, at=-59),
            _run(f, title+' meridian', 0, 52, 0, 54, 4.5, 67),
        ]
    _band(f, 21, 105, 12, 3.6, JADE, 32)
    _band(f, 18, 76, 38.5, 4, BERRY, 32)
    for i in range(16):
        t = i+.5
        f.beam(_polar(t, 95, 0, 16), _polar(t, 92, 12.6, 16), 4.3, PINE)
        f.beam(_polar(t, 44, 0, 16), _polar(t, 44, 12.6, 16), 3, IRON)
        if i % 4 in (1, 2):
            f.beam(_polar(t, 64, 15.4, 16), _polar(t, 49, 39, 16), 4.5, FOAM)
            a, _, b = _polar(t, 87, 0, 16)
            _tree(f, a, 15.5, b, 17, rng)
        else:
            x, _, z = _polar(t, 83, 0, 16)
            _bed(f, x, 15.45, z, 13, 13, 2.4, rng, LEMON)
    for i in range(32):
        f.beam(_polar(i, 104, 17, 32), _polar(i+1, 104, 17, 32), 1.17, BERRY)
        f.beam(_polar(i, 104, 15.5, 32), _polar(i, 104, 17, 32), .8, PINE)
    # Two retractable halves leave the central sight line and its roof open.
    for side in SIDES:
        def p(i, j):
            t, a = i*pi/16, j*pi/14
            return (side*(15+49*sin(t)*cos(a)), 42+67*sin(a), -62*cos(t)*cos(a))

        for i in range(16):
            for j in range(6):
                a, b = p(i, j), p(i+1, j)
                c, d = p(i+1, j+1), p(i, j+1)
                if not (j < 3 and i in (6, 7, 8, 9)):
                    _skin(f, a, b, c, d, FOAM if j not in (1, 5) else SEAGLASS,
                          inside=ICE, shift=(-side*.33, -.34, 0))
                if j in (0, 1, 3, 5):
                    f.beam(a, b, 1.84, JADE if j else PINE)
                if i % 4 == 0:
                    f.beam(a, d, 1.41, FOAM)
            _face(f, (p(i, 6), p(i+1, 6), (15*side, 109, 0)), MINT)
        for i in (0, 16):
            _branch(f, [p(i, j) for j in range(7)]+[(15*side, 109, 0)], 2.2, BERRY)
        f.box(17*side, 55, -16, 6, 27, 23, IRON)
    f.tube((-19, 67, -16), (19, 67, -16), 3.3, LEMON, 12)
    f.tube((0, 66, -52), (0, 79, 84), 7.8, ICE, 20, 11)
    f.tube((0, 78.5, 78), (0, 79.6, 89), 12, BERRY, 20)
    f.tube((0, 79.6, 89), (0, 79.9, 91), 9.8, NAVY, 20, mat='glass')
    _board(f, 0, 18.5, 105.32, title, 45, 5.6)


def _dish(f, x, y, z, radius, side):
    def p(i, r):
        t = i*tau/16
        return (x+r*cos(t), y+.31*r+.29*side*r*cos(t), z+r*sin(t))
    base = (x, y, z)
    focus = (x-side*.12*radius, y+.71*radius, z)
    for i in range(16):
        a, b = p(i, radius), p(i+1, radius)
        _face(f, (base, b, a), ICE if i % 4 else MINT)
        _face(f, [add(v, (0, -.35, 0)) for v in (base, a, b)], PINE)
        f.beam(a, b, 1.6, LEMON)
        if i % 4 == 1:
            f.beam(a, focus, .7, FOAM)
    _gem(f, focus, 2.2, 3, BERRY, mat='lamp')


def _array(f, rng, title):
    """Ocean-colour satellite receivers on a high, asymmetric signal bridge."""
    if rng is None:
        return [
            _run(f, title+' wave tank', -68, 7, 0, 54, 5, 16),
            _run(f, title+' crossfeed', 0, 7, 0, 108, 5, 16, across=True),
            _run(f, title+' east receiver', 73, 29, 0, 40, 4, 42),
            _run(f, title+' data link', 0, 28, 0, 91, 4, 43, across=True),
            _run(f, title+' high baseline', 0, 54, 0, 22, 5, 68),
        ]
    f.box(0, 15, 0, 228, 3, 108, ICE)
    f.box(0, 40.5, 0, 209, 3.5, 80, JADE)
    f.box(0, 66, 0, 149, 3, 44, BERRY)
    for s in SIDES:
        for t in SIDES:
            for x in (31, 103):
                f.box(x*s, 6.85, 41*t, 6, 13.7, 7, PINE)
            f.beam((95*s, 16.3, 34*t), (85*s, 39.5, 34*t), 4.8, FOAM)
            f.box(30*s, 27, 24*t, 5, 24, 6, PINE)
            _pendant(f, s*44, 38.8, t*29, 7, rng, PETAL)
        height = 83+12*s
        f.tube((68*s, 42, 0), (68*s, height, 0), 14, SLATE, 12, 8)
        f.tube((68*s, height-6, 0), (68*s, height-2, 0), 14, LEMON, 16)
        _dish(f, 68*s, height, 0, 44+7*s, s)
        f.box(0, 19, s*51, 222, 6, 4, SEAGLASS, 'glass')
        for x in range(-102, 103, 12):
            f.box(x, 18.7, s*51, .8, 6.84, 4.59, NAVY)
        f.box(0, 22.33, s*51, 224, .89, 5.11, JADE)
    for x in (-31, -18, 18, 31):
        f.box(x, 57, 18, .78, 18, .8, PINE)
        _gem(f, (x, 49, 18), 3.48, 5.2, LEMON, mat='lamp')
    _board(f, 0, 19, 54.34, title, 51, 5.2)


def _vessel(f, rng, title):
    """Hydrographic survey vessel moored in the research cove."""
    if rng is None:
        return [
            _run(f, title+' moon pool', 0, 3.6, 0, 64, 3, 9),
            _run(f, title+' waterline', 0, 5.2, 0, 41, 1.8, 9, across=True),
            _run(f, title+' sample line', 0, 17.5, 0, 47, 4, 27),
            _run(f, title+' signal flags', 0, 17.5, 0, 38, 4, 27, across=True),
            _run(f, title+' lifting gear', 0, 40, -48, 13, 3.7, 54),
        ]
    f.box(0, 8.6, 0, 84, 2.6, 132, JADE)
    for s in SIDES:
        x = 30*s
        f.box(x, .1, 0, 16, 5.1, 132, PINE)
        f.box(x, 2.8, 0, 16.5, .57, 133, LEMON)
        f.tube((x, -.2, 63), (x, .5, 90), 5.9, ICE, 8, .98)
        for z in (-51, -22, 22, 51):
            f.box(x, 5.3, z, 11, 5.1, 8, IRON)
        for z in (-32, 32):
            f.box(x, 17.6, z, 12, 15.8, 17, FOAM)
            for j in (-4, 0, 4):
                f.box(x, 18+j, z, 12.44, 1.88, 17.49, NAVY)
        f.box(x, 30, -48, 4, 42, 4, BERRY)
        f.beam((x, 27, -33), (x, 50, -48), 3.7, FOAM)
        f.box(x, 10, 59, 11, 4, 7, LEMON)
        f.box(41*s, 10.84, 0, 1.15, 2.14, 131, FOAM)
    f.box(0, 26.38, 0, 77, 2.76, 88, FOAM)
    f.box(0, 31.5, 27, 52, 8.1, 29, SEAGLASS, 'glass')
    f.box(0, 36.2, 27, 57, 1.6, 32, BERRY)
    f.box(0, 51.6, -48, 68, 3.41, 26, LEMON)
    for x in (-17, 17):
        f.tube((x, 37, 28), (x, 53, 28), 1, NAVY, 8)
        _dish(f, x, 53, 28, 8, 1)
        f.box(x, 41, -48, .52, 19, .52, NAVY)
        _gem(f, (x, 32, -48), 1.84, 2.7, JADE)
    _board(f, 0, 30, 44.3, title, 48, 5.3)


def _tank(f, rng, title):
    """Twin tidal culture tanks and an open, overhead wave-testing gantry."""
    if rng is None:
        return [
            _run(f, title+' circulation', 0, 6, 0, 72, 4.8, 14),
            _run(f, title+' flow gates', 0, 6, -49, 74, 4.4, 14, across=True),
            _run(f, title+' gantry', 0, 27, 0, 46, 4.7, 39),
            _run(f, title+' spillway', 0, 25, 49, 67, 4, 39, across=True),
            _run(f, title+' roof vent', 0, 48, 0, 24, 5, 62),
        ]
    color = JADE if title == 'Current' else BERRY
    f.box(0, 13.5, 0, 153, 2.5, 144, ICE)
    f.box(0, 38.8, 0, 137, 3, 115, color)
    for s in SIDES:
        x = 42*s
        for z in (-64, -24, 24, 64):
            for u in (17*s, 66*s):
                f.box(u, 6.5, z, 5, 13, 6, PINE)
                f.box(u, 6, z, 5.33, 2.5, 6.27, LEMON)
        f.tube((x, -.5, 0), (x, 71, 0), 24, SEAGLASS, 16, 18, 'glass')
        for y in (9, 16, 25, 42, 54, 68):
            r = 25-y*.084
            f.tube((x, y, 0), (x, y+1.7, 0), r, FOAM if y % 2 else color, 16)
        for i in range(12):
            v = tau*i/12
            f.beam((x+24*cos(v), 0, 24*sin(v)), (x+18*cos(v), 71, 18*sin(v)), 1.85, JADE)
        f.tube((x, 70.5, 0), (x, 72, 0), 21, PINE, 16)
        f.tube((x, 72, 0), (x, 79, 0), 10, FOAM, 12, 6)
        for z in (-35, 35):
            f.box(s*61, 26.3, z, 3.2, 24, 3, IRON)
            _pendant(f, 22*s, 37.8, z, 9, rng)
        f.box(0, 15.45, 71*s, 151, 2.5, 1.26, color)
        _bed(f, s*39, 40.17, 46, 43, 10, 4, rng)
        _bed(f, s*39, 40.17, -46, 43, 10, 4, rng, LEMON)
        f.box(0, 60.5, 18*s, 74, 2.7, 3.4, PINE)
    f.box(0, 61, 0, 62, 1.5, 38, FOAM)
    _board(f, 0, 17.2, 72.4, title, 45, 5.4)


def _glasshouse(f, rng, title):
    """A broken vaulted roof, planted aviaries and a suspended orchid walk."""
    if rng is None:
        return [
            _run(f, title+' arcade', 0, 6.5, 0, 101, 5.3, 15, at=62),
            _run(f, title+' potting bay', 0, 6.5, 0, 116, 5, 15, across=True, at=70),
            _run(f, title+' mezzanine', 0, 25, 0, 90, 5.1, 39),
            _run(f, title+' frost door', 0, 25, 0, 126, 4.8, 39, across=True),
            _run(f, title+' clerestory', 0, 86, 0, 100, 4.6, 98),
            _run(f, title+' sunroom', 104, 49, 0, 90, 5, 64),
            _run(f, title+' crown walk', -52, 51, 0, 56, 4.7, 65),
        ]

    def p(i, j):
        a = pi*i/16
        return (133*cos(a), 5+90*sin(a), -105+14*j)

    for i in range(16):
        for j in range(15):
            a, b, c, d = p(i, j), p(i+1, j), p(i+1, j+1), p(i, j+1)
            # Clear the east/west service doors and several individual panes.
            if j == 7 and i in (0, 1, 14, 15):
                continue
            if (i+j*2) % 7 not in (0, 1) and (i not in (6, 9) or j in (0, 14)):
                _skin(f, a, b, c, d, SEAGLASS if i % 3 else MINT,
                      inside=ICE, mat='glass', shift=(-.33*cos(pi*(i+.5)/16), -.33, 0))
            f.beam(a, c, .93, CHALK)
            f.beam(a, d, 1.26, JADE)
            if j in (0, 3, 7, 8, 12, 14):
                f.beam(a, b, 2.3, LEMON if j in (0, 14) else FOAM)
        f.beam(p(i, 15), p(i+1, 15), 2.7, JADE)
    for side in SIDES:
        for t in SIDES:
            f.box(side*133, 3.9, t*57, 4, 7.8, 99, PINE)
        f.box(0, 13.5, 62*side, 228, 2.4, 75, ICE)
        f.box(71.5*side, 13.5, 0, 86, 2.5, 49.04, FOAM)
        for z in (-16, 16):
            f.box(75*side, 6.28, z, 3.7, 12.56, 4, PINE)
        for x in (-103, -65, -29, 29, 65, 103):
            f.box(x, 6.2, 89*side, 4, 12.4, 5.5, JADE)
            f.box(x, 6.2, 29*side, 4, 12.4, 5.5, PINE)
            if abs(x) < 100:
                _tree(f, x, 14.6, 78*side, rng.uniform(19, 31), rng)
        for x in (-75, 75):
            _bed(f, x, 14.65, 51*side, 59, 14, 2.8, rng, LEMON)
            _bed(f, x, 14.65, 33*side, 54, 12, 1.75, rng)
        f.box(64*side, 37, 0, 25, 3, 149, JADE)
        for t in SIDES:
            f.beam((74*side, 14, 66*t), (69*side, 36, 61*t), 4, PINE)
            f.beam((63*side, 38, 60*t), (51*side, 88.28, 56*t), 2.22, FOAM)
            _pendant(f, 58*side, 35.8, 24*t, 7.15, rng, PETAL)
            _bed(f, 71*side, 38.45, 37*t, 7.67, 55, 1.2, rng, BERRY)
    f.box(0, 37, 0, 104, 3.12, 36, JADE)
    for i in range(8):
        z = -56+16*i
        f.box(-52, 63, z, 23, 2.65, 14.25, FOAM)
        for x, top in ((-62, 84.4), (-42, 90.6)):
            f.box(x, (62+top)/2, z, .8, top-62, .69, LEMON)
            f.box(x, top, z, 2.1, 2.23, 1.52, JADE)
    for x in (-62, -42):
        f.box(x, 66.68, 0, .92, .95, 126.7, JADE)
        f.box(x, 64.9, 0, .79, .64, 126.8, FOAM)
    f.box(-52, 62, 0, 24, 1.5, 127, PINE)
    _board(f, 0, 75, 107, title, 61, 7, -1)
    for x in (-22, 22):
        f.beam((x, 78, 107), (x, 93, 105), 1.27, PINE)


def _archive(f, rng, title):
    """Open cylindrical seed library with staggered cold-store racks."""
    if rng is None:
        return [
            _run(f, title+' intake', 0, 5, 0, 69, 4, 13, at=43),
            _run(f, title+' locker aisle', 39, 4.9, 0, 50, 3.8, 12),
            _run(f, title+' service lift', 0, 22, 0, 59, 4.7, 34, across=True, at=-43),
            _run(f, title+' catwalk', -31, 42, 0, 31, 4, 55),
            _run(f, title+' viewing slot', 0, 64, 0, 42, 4.2, 76, at=8),
        ]
    accent = BERRY if title == 'Seed' else LEMON
    for j, (radius, y) in enumerate(((70, 10.6), (62, 31), (52, 51.5), (44, 73))):
        _band(f, 15, radius, y, 3.15, accent if j % 2 else JADE, 20)
        for i in range(20):
            if i % 5 in (0, 4):
                continue
            x, _, z = _polar(i+.5, radius-5, 0, 20)
            if j == 2 and -39 < x < -24:
                continue
            if j == 0 and 30 < x < 49:
                continue
            bottom = (0, 13.7, 34.05, 54.6)[j]
            f.box(x, (y+bottom)/2, z, 6, y-bottom+.21, 6, PINE)
            for k in range(3):
                f.box(x, bottom+(y-bottom)*(k+.5)/3, z, 8, (y-bottom)/4, 8,
                      SEAGLASS if k == 1 else ICE)
            if j == 3:
                _sprout(f, x, y+3.1, z, 4.1, rng, accent)
        for i in (2, 7, 12, 17):
            f.beam(_polar(i+.5, radius, y+.83, 20), _polar(i+.5, radius, y+5, 20), 1, FOAM)
    for side in SIDES:
        f.box(0, 74.5, side*11, 55, 3.45, 18, JADE)
        f.box(side*27, 86, 0, 3.4, 20.56, 4.1, PINE)
    f.beam((-31, 95, 0), (31, 95, 0), 12, accent, depth=3)
    _gem(f, (0, 98, 0), 6, 9, accent, mat='lamp')
    _board(f, 0, 14, 70.3, title, 36, 4.7)
    for x in (-14, 14):
        f.box(x, 12.56, 68, 1.6, 3.4, 4.24, PINE)


def _pods(f, rng, title):
    """Rain collectors inspired by the fluted undersides of mushrooms."""
    if rng is None:
        return [
            _run(f, title+' inlet', -68, 10, -28, 26, 4.8, 25),
            _run(f, title+' outlet', 64, 9, 28, 29, 4.4, 24),
            _run(f, title+' cistern', 0, 9, 0, 71, 5.4, 24, across=True, at=35),
            _run(f, title+' veil', 0, 36.2, 0, 14, 3.4, 47),
        ]
    tint = BERRY if title == 'Morel' else JADE
    for side in SIDES:
        x, z = 41*side, 28*side
        core = f.at(x, z)
        core.tube((0, 0, 0), (0, 19, 0), 8.6, PINE, 12, 5.7)
        core.tube((0, 14, 0), (0, 20, 0), 6.7, LEMON, 12, 11)
        core.tube((0, 19, 0), (0, 48, 0), 5, FOAM, 10, 3.2)
        for y, radius, color in ((17.6, 42, JADE), (42, 31, tint)):
            for i in range(20):
                j = i+1
                a, b = _polar(i, 5, y, 20), _polar(j, 5, y, 20)
                c = _polar(j, radius, y+7+(j%2)*2, 20)
                d = _polar(i, radius, y+7+(i%2)*2, 20)
                _skin(core, a, b, c, d, color if i % 5 else MINT, inside=CHALK)
                core.beam(a, d, 1.38, FOAM)
                core.beam(c, d, 1.7, LEMON if y > 30 else PINE)
                if i % 5 == 0:
                    u, h, v = d
                    _sprout(core, u, h, v, 3.65, rng, PETAL)
        for i in range(6):
            a = i*tau/6
            _gem(core, (9*cos(a), 2, 9*sin(a)), 3.6, 5, rng.choice(GREENS))
    f.box(0, 45, 0, 84, 2.59, 28, FOAM)
    for side in SIDES:
        f.beam((41*side, 39, 28*side), (35*side, 45, 0), 3.24, JADE)
        _bed(f, 0, 46.1, 9*side, 71, 6, 1, rng, BERRY)
    _board(f, 0, 45, 14.38, title, 39, 5.2)


def _terrace(f, rng, title):
    """Public stairs rise to a lookout above five separate planting terraces."""
    if rng is None:
        return [
            _run(f, title+' root cellar', 0, 6, 0, 85, 4.6, 14, at=-68),
            _run(f, title+' service passage', -44, 6.3, 0, 85, 4.3, 14, at=-68),
            _run(f, title+' first terrace', 0, 10, -34, 74, 5, 20, across=True),
            _run(f, title+' high terrace', 0, 31, 68, 69, 5.1, 42, across=True),
            _run(f, title+' crown', 0, 58, 68, 48, 3.7, 66, across=True),
        ]
    tint = LEMON if title == 'Nectar' else BERRY
    for i in range(5):
        z, y = (i-2)*34, 13+7*i
        width = 177-5*i
        f.box(0, y, z, width, 2.6, 33.82, JADE if i % 2 else FOAM)
        f.box(0, y-.4, z-16.85, width+.24, .84, .86, tint)
        for x in (-66, -21, 21, 66):
            f.box(x, y*.5, z+11, 4.3, y, 4.4, PINE)
            f.beam((x, 0, z-12), (x, y, z-8), 3.9, SLATE)
            f.box(x, 2.59, z+11, 4.64, 5.2, 4.64, FOAM)
        for s in SIDES:
            _bed(f, 39*s, y+1.23, z-7.9, 50, 9, 2, rng, tint)
            _bed(f, 39*s, y+1.26, z+5, 44, 9.3, 3.7, rng, LEMON if i % 2 else PETAL)
            if i < 4:
                _tree(f, s*68, y+1.2, z, 13+i, rng)
        if i < 4:
            for k in range(9):
                f.box(0, y+1+k*.78, z+3.3+k*1.63, 17.6, 2.02, 1.59, CHALK)
            for x in (-8, 8):
                f.beam((x, y+2.68, z+2.3), (x, y+9.33, z+17.13), .62, PINE)
    f.box(0, 64.4, 68, 114, 2.16, 26, FOAM)
    for s in SIDES:
        for x in (-52, 52):
            f.box(x, 55.41, 68+10*s, 2, 18.4, 2.76, PINE)
            f.beam((x, 55, 68+10*s), (x*.73, 64, 68+10*s), 1.6, JADE)
    _board(f, 0, 63, 81.37, title, 48, 5.4)


def _stall(f, color, rng):
    f.box(0, 1.1, 0, 11, 2.2, 9, REED)
    f.box(0, 2.4, 0, 12.4, .53, 10, CHALK)
    for x in (-4, 0, 4):
        _sprout(f, x, 2.51, 0, 1.86, rng, rng.choice((PETAL, LEMON, BERRY)))
    for s in SIDES:
        f.box(5*s, 4.7, -3.5, .65, 9.4, .78, PINE)
        f.beam((5*s, 8, -3.5), (5*s, 9, 5), .76, JADE)
    f.box(0, 8.01, -3.5, 14.24, .6, .73, JADE)
    f.box(0, 9.39, 5, 14.31, .65, .64, PINE)
    for i in range(5):
        x = (i-2)*2.8
        f.beam((x, 7.8, -5), (x, 10, 7), 2.75, color if i % 2 == 0 else FOAM, depth=.55)


def _pontoon(f, rng, title):
    """Two landscaped market boats separated by a covered water lane."""
    if rng is None:
        return [
            _run(f, title+' canal', 0, 6.6, 0, 54, 5.5, 16, at=-38),
            _run(f, title+' tea walk', 25, 6, 0, 60, 4, 16, at=38),
            _run(f, title+' landing', 0, 6.5, 38, 47, 5.2, 16, across=True),
        ]
    tint = BERRY if title == 'Anise' else LEMON
    for side in SIDES:
        x = side*39
        f.box(x, -1.5, 0, 48, 3, 153, PINE)
        f.box(x, -1.25, 0, 48.7, .71, 154, tint)
        for z in (-67, -10, 10, 67):
            _stall(f.at(side*48, z, side), tint, rng)
        for z in (-38, 38):
            f.box(x, 15, z, 48, 2.38, 30, JADE)
            for t in SIDES:
                for a in (17, 57):
                    f.box(a*side, 7, z+12*t, 3.1, 14, 3.1, FOAM)
                    f.box(a*side, 1.37, z+12*t, 4, 2.74, 4, tint)
            _bed(f, x, 16.1, z, 34, 8, 2.4, rng, LEMON)
        for z in range(-70, 71, 14):
            f.tube((side*62, -2.63, z), (side*62, .99, z), 1.06, IRON, 6, .66)
    for side in SIDES:
        f.box(0, 15.1, side*38, 30.1, 2.54, 29.49, FOAM)
        for i in range(7):
            z = side*38+(i-3)*4
            f.beam((-14.8, 16.3, z), (0, 26, z), 3.97, FOAM if i % 2 else tint, depth=.78)
            f.beam((14.8, 16.3, z), (0, 26, z), 3.82, FOAM if i % 2 else tint, depth=.87)
    _board(f, 0, 17, 52.90, title, 31, 4.4)


def _market(f, rng, title):
    """Cloth stretched from mast to mast above a long waterside bourse."""
    if rng is None:
        return [
            _run(f, title+' bazaar', 0, 13, 0, 79, 5.4, 27),
            _run(f, title+' cut flowers', -78, 10, 0, 67, 5, 25),
            _run(f, title+' spices', 76, 10, 0, 67, 5, 25),
            _run(f, title+' portico', 0, 12, 0, 123, 5.4, 27, across=True),
            _run(f, title+' loading dock', 0, 13, 62, 114, 4.3, 28, across=True),
            _run(f, title+' clock', 0, 33, 0, 16, 4, 48),
        ]
    for side in SIDES:
        for col in (39, 114):
            x = side*col
            f.box(x, 23.5, 16, 3.7, 47, 3.7, PINE)
            _gem(f, (x, 49, 16), 3.14, 6, LEMON, mat='lamp')
            for z in (-79, -26, 26, 79):
                f.box(x, 15, z, 2.4, 30, 2.4, FOAM)
            for z in (-43, -22, 22, 43):
                _stall(f.at(x-11*side, z, side), BERRY if col == 39 else LEMON, rng)
        f.box(0, 25, 62*side, 246, 2.7, 14, FOAM)
        for x in (-114, -39, 39, 114):
            f.beam((x, 15, 79*side), (x, 25, 62*side), 2.34, JADE)
        # Keep plants below the folded roofs and the open loading aisle.
        for x in (-111, -45, 45, 111):
            _bed(f, x, 0, 88*side, 28, 8, 1.66, rng)
            f.box(x, 1.15, 94*side, 21.4, 2.3, 2.1, PINE)
            f.box(x, 2.4, 94*side, 22, .52, 2.23, REED)
        for x in (-112, -37, 37, 112):
            f.box(x, 25.84, side*80, 19, 4.3, 2.13, PINE)
            for k in (-5, 0, 5):
                _gem(f, (x+k, 25.6, side*81.11), 1.54, 2.64, LEMON if k else PETAL)
        for x in (-28, 28):
            _stall(f.at(x, 78*side, 0 if side > 0 else 2), JADE, rng)
        for x in (-77, 0, 77):
            for j in range(5):
                f.stripe(x+3.5*(j-2), 91*side, 1.4, 9.6, CHALK, .027)
    f.box(0, 23.77, 0, 268, 3, 25, JADE)
    f.box(0, 46.3, 0, 89, 2.95, 33, BERRY)
    for x in (-119, -88, -52, 52, 88, 119):
        _pendant(f, x, 22.9, 11, 4.5, rng)
    for i in range(4):
        x = (i-1.5)*75
        if abs(x) < 40:
            span = (-81, -16, 16, 81)
        else:
            span = (-81, 0, 0, 81)
        for lo, hi in (span[:2], span[2:]):
            def sail(j, k):
                u, v = j/6, k/8
                return (x+66*(u-.5), 28+20*sin(pi*u)*sin(pi*v)+.7*cos(pi*k), lo+(hi-lo)*v)
            for j in range(6):
                for k in range(8):
                    _skin(f, sail(j, k), sail(j, k+1), sail(j+1, k+1), sail(j+1, k),
                          FOAM if j % 3 else (BERRY if i < 2 else LEMON))
            for j in (0, 3, 6):
                _branch(f, [sail(j, k) for k in range(9)], 1.34, PINE)
            for z in (lo, hi):
                if z != 0 or lo == 0:
                    f.box(x, 28, z, 66, 1.4, 1.24, JADE)
    _board(f, 0, 46, 16.88, title, 54, 6)


def _trellis(f, rng, title):
    """Planted galleries. The coastal forms range from flat to steep barrel roofs."""
    if rng is None:
        return [
            _run(f, title+' arbour', 0, 5.5, 0, 74, 4.1, 12, at=-38),
            _run(f, title+' crossway', 0, 5.5, 0, 39, 4.3, 12, across=True),
            _run(f, title+' bower', 0, 23.4, 0, 69, 4.5, 37),
        ]
    tint, rise = {'Climber': (MINT, 10), 'Iris': (PETAL, 7), 'Kelp': (LEMON, 3)}[title]
    f.box(0, 12, 0, 81, 2, 154, PINE)
    for s in SIDES:
        for z in (-65, -36, -14, 14, 36, 65):
            for x in (13, 36):
                f.box(x*s, 5.7, z, 2.63, 11.4, 2.36, JADE)
            f.beam((36*s, 13, z), (27*s, 29, z), 2, FOAM)
        for i in range(4):
            z = -54+i*36
            _bed(f, 30*s, 12.9, z, 9, 29.5, 1.71, rng, tint)
            f.beam((29*s, 28, z), (16*s, 29.75, z), 1.23, PINE)
            _pendant(f, 16*s, 29.75, z, 6+i%2, rng, tint)
        f.box(29*s, 28, 0, 2.3, 3.3, 151, JADE)
        # Garland draped from the side parapets, away from the centre aisle.
        for i in range(18):
            z = i*8-68
            f.box(39*s, 14.25, z, 1.1, 3.6, 1.1, PINE)
            _gem(f, (39.3*s, 15.5+.57*cos(i), z), 3.78, 2.7, rng.choice(GREENS))
        f.box(39*s, 15.7, 0, 1.34, 1.45, 149, tint)
    for z in range(-72, 73, 12):
        curve = [(33*cos(pi*i/8), 27+rise*sin(pi*i/8), z) for i in range(9)]
        _branch(f, curve, 1.38, JADE if z % 24 else tint)
    for i in range(1, 8):
        x, y = 33*cos(pi*i/8), 27+rise*sin(pi*i/8)
        f.box(x, y, 0, 1.7, 1.2, 149, FOAM)
    _board(f, 0, 14.22, 77.32, title, 34, 4.8)


def _tram(f, rng, title):
    """Elevated waterfront shuttle cars on two raised tracks."""
    if rng is None:
        return [
            _run(f, title+' station', 0, 6.5, 0, 71, 5.2, 15),
            _run(f, title+' transfer', 0, 6.5, 0, 38, 4.8, 16, across=True),
            _run(f, title+' express', 0, 22, 0, 44, 4.1, 33),
        ]
    tint = JADE if title == 'Ferry' else BERRY
    f.box(0, 14.3, 0, 77, 2.7, 146, ICE)
    for s in SIDES:
        x = 23*s
        for z in (-60, -29, 29, 60):
            f.beam((x, 0, z), (x+8*s, 14, z), 4.2, PINE)
            f.beam((x, 0, z), (x-8*s, 14, z), 3.3, JADE)
        f.box(x, 16.3, 0, 11.36, 1.95, 164, IRON)
        f.box(x, 31.4, 0, 2.4, 1.68, 112, tint)
        for z in (-47, 47):
            f.box(x, 23.7, z, 3, 14.7, 3, PINE)
        for z in (-21, 2, 25):
            f.box(x, 21.1, z, 12, 7.8, 22, tint)
            f.box(x, 22, z, 12.45, 3.5, 22.47, NAVY, 'glass')
            f.box(x, 25.53, z, 12.41, 1.3, 22.37, FOAM)
            for d in (-9, -4, 4, 9):
                f.box(x, 22, z+d, 12.8, 4.3, .55, FOAM)
        for z in (-32, 32):
            _bed(f, 35*s, 15.54, z, 5, 41, 1.42, rng)
        f.beam((0, 33, 0), (35*s, 29, 0), 108, tint, depth=1.4)
    _board(f, 0, 30, 54.39, title, 30, 4.01)


def _wind(f, rng, title):
    """Helical wind harvester above a lit waiting room and lookout deck."""
    if rng is None:
        return [
            _run(f, title+' quay', 0, 6, 0, 51, 4.8, 13),
            _run(f, title+' lockers', 0, 6, 24, 37, 4, 14, across=True),
            _run(f, title+' lookout', 0, 24, 0, 31, 4.1, 36),
        ]
    color = LEMON if title == 'Jetty' else BERRY
    f.box(0, 13.73, 0, 78, 2.4, 105, JADE)
    f.box(0, 34, 0, 54, 2.87, 68, FOAM)
    for s in SIDES:
        for z in (-44, 0, 44):
            f.box(28*s, 6.3, z, 6.8, 12.6, 5, PINE)
            f.box(28*s, 6, z, 7, 2, 5.22, LEMON)
        f.box(22*s, 23.6, 0, 9, 17.7, 57, SEAGLASS, 'glass')
        for z in range(-27, 28, 9):
            f.box(22*s, 23.6, z, 9.68, 18, 1.37, PINE)
        for z in (-38, 38):
            _bed(f, 23*s, 14.88, z, 22, 10, 2, rng)
    f.tube((0, 35, 0), (0, 91, 0), 4.4, PINE, 10, 1.32)
    f.tube((0, 88, 0), (0, 95, 0), 3.3, color, 8, 1.7, 'lamp')
    for wing in range(3):
        def p(i, k):
            a = tau*wing/3+pi*i/13+k*.84
            r = 2+19*sin(i*pi/12)+2*k
            return (r*cos(a), 38+4.3*i, r*sin(a))
        for i in range(12):
            a, b, c, d = p(i, 0), p(i+1, 0), p(i+1, 1), p(i, 1)
            _skin(f, a, b, c, d, FOAM if wing else color, inside=MINT)
            f.beam(a, b, 1.27, JADE)
    _board(f, 0, 15.26, 52.87, title, 31, 4.1)


def _trees(f, rng, title):
    """Research walk winding among raised mangrove islands."""
    if rng is None:
        return [
            _run(f, title+' forest floor', 0, 5, 0, 65, 4, 12, at=38),
            _run(f, title+' root bridge', 0, 5, 0, 61, 4, 13, across=True, at=34),
            _run(f, title+' canopy', 0, 21, 0, 45, 4, 33, at=-38),
        ]
    for s in SIDES:
        f.box(0, 11.6, 38*s, 75, 2.1, 17, JADE)
        f.box(38*s, 11.6, 0, 17, 2.3, 58.92, FOAM)
        f.box(0, 31.1, 38*s, 79, 2.4, 21, PINE)
        _bed(f, 0, 32.15, 38*s, 52, 9, 1.23, rng)
        for t in SIDES:
            x, z = s*38, t*38
            f.tube((x, 11, z), (x, 14, z), 23, LOAM, 12, 28)
            f.tube((x, 13.75, z), (x, 15, z), 28.5, JADE, 12)
            for i in range(8):
                a = i*tau/8
                u, v = cos(a), sin(a)
                f.beam((x+28*u, 0, z+28*v), (x+13*u, 12, z+13*v), 2.64, CLAY)
                _sprout(f, x+21*u, 14.84, z+21*v, 5, rng, PETAL if i%2 else LEMON)
            _tree(f, x, 15, z, rng.uniform(40, 52), rng)
            f.box(x+13*s, 21.87, z, 1.47, 15.3, 1.24, PINE)
            f.beam((x+13*s, 27, z), (x, 31, z), 2.86, BERRY)


def _waterlab(f, rng, title):
    """Long suspended kelp beds and a visible pair of elevated flumes."""
    if rng is None:
        return [
            _run(f, title+' intake', 0, 6.5, 0, 81, 5.2, 16, at=51),
            _run(f, title+' sand filter', 0, 6.5, 0, 76, 5, 16, across=True, at=49),
            _run(f, title+' distillery', 0, 26, 0, 65, 5.1, 39, at=-51),
            _run(f, title+' weir', 0, 26, 0, 67, 2.35, 39, across=True, at=49),
            _run(f, title+' high flume', 0, 55, 0, 36, 6, 70),
        ]
    for s in SIDES:
        f.box(s*49, 15.3, 0, 60, 3.1, 167, PINE)
        f.box(0, 15.41, s*51, 38.18, 3, 33, FOAM)
        f.box(s*49, 38, 0, 41, 2.44, 137, JADE)
        f.box(0, 38.1, s*51, 57.1, 2.5, 17, LEMON)
        f.box(50*s, 65, 0, 33, 2.85, 95, ICE)
        f.box(s*54, 69.7, 0, 18, 9.71, 78, SEAGLASS, 'glass')
        for z in (-62, -29, 29, 62):
            f.box(29*s, 7, z, 6, 14, 7, FOAM)
            f.box(64*s, 7, z, 5, 14, 6, JADE)
        for z in (-45, -15, 15, 45):
            _bed(f, 72*s, 16.7, z, 7, 26, 1.73, rng)
            f.box(56*s, 25.3, z, 27, 17.12, 23, SEAGLASS, 'glass')
            for dx in (-12, 12):
                f.box(s*56+dx, 27, z, 2.6, 20.41, 24, JADE)
        for t in SIDES:
            f.beam((50*s, 39, t*59), (50*s, 66, t*24), 5.4, PINE)
            f.beam((50*s, 39, t*14), (50*s, 66, t*24), 3.95, FOAM)
            f.tube((73*s, 9, t*69), (73*s, 53, t*69), 3, BERRY, 8)
            f.tube((73*s, 52, t*69), (59*s, 52, t*69), 3.22, BERRY, 8)
            f.tube((59*s, 52, t*69), (59*s, 69, t*26), 3.07, JADE, 8)
        for z in (-32, -17, 0, 17, 32):
            _pendant(f, 37*s, 64.1, z, 8.2+3*cos(z), rng)
        for z in range(-35, 36, 10):
            f.box(54*s, 74.75, z, 18.42, 1.82, 2.92, LEMON)
        f.tube((-53, 73, s*31), (53, 73, s*31), 2.3, BERRY, 10)
    f.box(0, 68, 0, 97, 2.38, 13, JADE)
    _board(f, 0, 39, 59.84, title, 42, 5.64)


def _rainsong(f, rng, title):
    """An eight-leaf rainforest crown, open to the sky around its lantern."""
    if rng is None:
        return [
            _run(f, title+' nave', 0, 6.5, 0, 122, 5.5, 16, at=88),
            _run(f, title+' rambler', 0, 6.5, 0, 122, 5.5, 16, across=True, at=88),
            _run(f, title+' skywalk', 0, 28, 0, 96, 5, 43, across=True, at=64),
            _run(f, title+' tea room', -41, 28, 0, 76, 4.7, 43),
            _run(f, title+' heart', 0, 59, 0, 29, 5.4, 73),
            _run(f, title+' nectar', 0, 59, 0, 29, 5.4, 73, across=True),
        ]
    _band(f, 26, 124, 13.4, 3.44, JADE, 32)
    _band(f, 38, 98, 40.2, 3.33, BERRY, 32)
    _band(f, 19, 41, 70, 3.67, LEMON, 24)
    # An open lung down the centre leads to the specimen lantern.
    f.tube((0, 70.2, 0), (0, 73.3, 0), 20.23, PINE, 16)
    f.tube((0, 73, 0), (0, 87, 0), 13.7, ICE, 12, 5.8, 'glass')
    _gem(f, (0, 88, 0), 6.71, 12.4, LEMON, mat='lamp')
    for i in range(16):
        t = i+.5
        for r in (55, 114):
            f.beam(_polar(t, r, .01, 16), _polar(t, r-4, 13.7, 16), 4.83, PINE)
        if i % 4 in (0, 3):
            f.beam(_polar(t, 91, 16.45, 16), _polar(t, 83, 41.4, 16), 5.2, FOAM)
            a, b = _polar(t, 89, 40.7, 16), _polar(t, 78, 17, 16)
            f.beam(a, b, 2.31, JADE)
        else:
            x, _, z = _polar(t+.4 if i % 4 == 1 else t, 106, 0, 16)
            _tree(f, x, 16.65, z, 25+6*cos(i), rng)
    for i in range(8):
        # Petioles brace the inner gold crown from the outer visitor deck.
        f.beam(_polar(i+.5, 88, 43, 8), _polar(i+.5, 30, 71.1, 8), 4.69, JADE)
        f.beam(_polar(i+.5, 42, 43, 8), _polar(i+.5, 34, 71.1, 8), 3.1, FOAM)
        x, _, z = _polar(i+.5, 73, 0, 8)
        _bed(f, x, 43.45, z, 18, 12, 2.53, rng, PETAL)
        high = 138+14*cos(i*pi*.5)

        def p(j, rib):
            t = j/12
            r = 30+106*t
            angle = i+.5+.32*t+.4*rib*(.08+.92*sin(pi*t))
            h = 71+(high-71)*sin(t*pi*.87)-11*abs(rib)*sin(t*pi)
            return _polar(angle, r, h, 8)

        for j in range(12):
            for rib in (-1, 0):
                a, b, c, d = p(j, rib), p(j, rib+1), p(j+1, rib+1), p(j+1, rib)
                _skin(f, a, b, c, d, (MINT, JADE, ICE, JADE)[i % 4] if rib else FOAM,
                      inside=ICE if rib else SEAGLASS, shift=(0, -.39, 0))
                if j % 3 == 2:
                    f.beam(a, b, 1.24, PINE)
        for rib in (-1, 0, 1):
            _branch(f, [p(j, rib) for j in range(13)], 1.45 if rib else 2.54,
                    JADE if rib else (BERRY if i % 2 else LEMON))
        root = _polar(i+.77, 111, 16.4, 8)
        f.beam(root, p(11, 0), 2.62, PINE)
        for rib in (-1, 1):
            x, y, z = p(8, rib)
            _pendant(f, x, y, z, 11+3*rib, rng, PETAL if i % 2 else LEMON)
    # Separate radial public paths from the outer planting beds. The lifted
    # kerbs stop at the four open sight lines through the visitor decks.
    for i in range(32):
        if i % 8 not in (0, 7):
            for r, y, color in ((123, 18, JADE), (97, 44.8, BERRY)):
                f.beam(_polar(i, r, y, 32), _polar(i+1, r, y, 32), 1.27, color, depth=2.88)
            for r in (129, 141):
                _face(f, (_polar(i, r, .036, 32), _polar(i+.94, r, .036, 32),
                          _polar(i+.94, r+1.4, .036, 32), _polar(i, r+1.4, .036, 32)),
                      ICE if r == 129 else CHALK, solid=False)
    for s in SIDES:
        for t in SIDES:
            _bed(f, 109*s, 0, 104*t, 25, 10, 2.8, rng)
            _bed(f, 86*s, 0, 124*t, 17.6, 8, 1.2, rng, LEMON)
    _board(f, 0, 17, 124.36, title, 51, 6.1)


def _kite(f, rng, title):
    """Sea-air sampler. Twin wing fabric tensioned from a high launch cradle."""
    if rng is None:
        return [
            _run(f, title+' slip', 0, 7, 0, 89, 5.2, 17, at=-38),
            _run(f, title+' winch', 0, 7, 0, 93, 5.3, 17, across=True, at=60),
            _run(f, title+' tether', 0, 30, 0, 33, 5.1, 43),
            _run(f, title+' launch cradle', 0, 62, 0, 18, 5, 76, across=True),
        ]
    for s in SIDES:
        f.box(s*74, 15.6, 0, 71, 2.61, 174, JADE)
        f.box(0, 15.75, s*38, 77.1, 2.45, 32, ICE)
        f.box(0, 42, s*21, 174, 2.7, 25, FOAM)
        f.box(s*82, 41.9, 0, 16, 2.64, 16.88, PINE)
        for x in (-97, -47, 47, 97):
            for z in (19, 73):
                f.box(x, 7.31, s*z, 4.6, 14.62, 5.3, PINE)
        for x in (-77, 77):
            f.box(x, 29.76, s*29, 22, 26, 12, SEAGLASS, 'glass')
            _bed(f, x, 16.77, 60*s, 51, 11, 2.3, rng)
        f.beam((70*s, 43, -30), (87*s, 108, -32), 4.74, JADE)
        f.beam((70*s, 43, 30), (87*s, 108, 32), 4.74, JADE)
        f.box(87*s, 108, 0, 3.5, 2.7, 69, LEMON)
        f.beam((0, 75, 0), (87*s, 108, 0), 3.5, PINE)

        def corner(u, v):
            return (s*(u*8.7), 74+34*(u/10)**2+8*sin(pi*v/6), (v-3)*(6+u*.45))
        for u in range(10):
            for v in range(6):
                _skin(f, corner(u, v), corner(u+1, v), corner(u+1, v+1), corner(u, v+1),
                      FOAM if v % 3 else BERRY)
            for v in (0, 3, 6):
                f.beam(corner(u, v), corner(u+1, v), 1.22, LEMON)
    f.box(0, 42.11, 0, 148, 2.51, 17, JADE)
    f.box(0, 74, 0, 31, 2.58, 22, PINE)
    _board(f, 0, 43, 33.87, title, 63, 6.52)


def _verges(q, rng):
    """Frame the two long approaches with breaks at crosswalks and gates."""
    for x, stops, color in (
        (200, (1143, 1302, 1398, 1587, 1647, 1715), BERRY),
        (-200, (1156, 1259, 1458, 1553, 1669, 1740), LEMON),
    ):
        for z in stops:
            for s in SIDES:
                _bed(q, x+36*s, 0, z, 7, 19, 1.03, rng, color)
                q.box(x+31.5*s, .42, z, 1.51, .84, 19.4, PINE)
                q.box(x+31.5*s, .98, z, 1.63, .31, 19.65, ICE)


# Draw and probe the same local alignments, including the rotated piers.
_COLLECTIONS = (
    (_orchid, 'Orchid', 200, 1490, 0),
    (_sunwheel, 'Sunwheel', -200, 1360, 0),
    (_link, 'Fireflies', 0, 1609, 0),
    (_dome, 'Meridian', -1736, 1287, 0),
    (_array, 'Albatross', -1742, 1810, 2),
    (_vessel, 'Petrel', -1831, 1541, 0),
    (_tank, 'Current', -1591, 1552, 1),
    (_glasshouse, 'Citrine', -1231, 1283, 0),
    (_pods, 'Morel', -1330, 1554, 0),
    (_archive, 'Vault', -1113, 1554, 0),
    (_terrace, 'Nectar', -1210, 1810, 0),
    (_pontoon, 'Anise', -871, 1200, 0),
    (_wind, 'Gull', -633, 1204, 1),
    (_market, 'Flotilla', -759, 1467, 0),
    (_trees, 'Mangrove', -868, 1790, 0),
    (_pontoon, 'Saffron', -614, 1780, 1),
    (_trellis, 'Climber', -349, 1215, 1),
    (_tram, 'Ferry', -91, 1208, 0),
    (_archive, 'Seed', -362, 1497, 1),
    (_terrace, 'Dawn', -357, 1768, 3),
    (_tram, 'Ferns', -88, 1771, 2),
    (_tank, 'Tidepool', 345, 1220, 0),
    (_trellis, 'Iris', 92, 1225, 0),
    (_trellis, 'Kelp', 377, 1471, 2),
    (_wind, 'Jetty', 91, 1757, 0),
    (_waterlab, 'Brine', 357, 1768, 0),
    (_rainsong, 'Rainsong', 724, 1285, 0),
    (_trees, 'Canopy', 624, 1561, 0),
    (_pods, 'Lichen', 837, 1561, 2),
    (_kite, 'Sampler', 731, 1819, 2),
)


def build(q, seed):
    rng = Random(seed)
    _shore(q)
    for structure, title, x, z, turn in _COLLECTIONS:
        structure(q.at(x, z, turn), rng, title)
    _verges(q, rng)


def lines(q):
    for structure, title, x, z, turn in _COLLECTIONS:
        yield from structure(q.at(x, z, turn), None, title)
