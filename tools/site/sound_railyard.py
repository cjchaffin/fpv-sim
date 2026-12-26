"""Longshore. A coastal terminus, working quays and an incline railway.

Coordinates are metres in the western frame, with the sea toward positive Z.
Each neighbourhood describes its passages in its own construction frame.
"""
from math import atan, cos, hypot, pi, sin, tau
from random import Random

from estuary import ALLOY, FOAM, NAVY, SLATE, TIDE, Frame, Line, _surface
from mesh import Y, lerp, sub

BLUE, INK, GOLD = '195b91', '173247', 'f1ad38'
VERDIGRIS, BRASS, IVORY = '3c998d', 'c78748', 'fff0c8'
RUST, WINE, ICE, STEEL = 'be5335', '753f38', 'a5cbd3', '596d76'
STONE, LIME, LAMP = 'b2a493', 'ded6bd', 'fff4c8'
BOTH = (-1, 1)


def _line(f, name, lane, y, stations, radius, probe, roof, cross=False):
    def point(z, h=y):
        return f.p(z, h, lane) if cross else f.p(lane, h, z)
    return Line('Rail '+name, tuple(point(z) for z in stations), radius,
                (point(probe), point(probe, roof)))


def _pier(q, x0, x1, z0, z1, color=STONE):
    """Panelled coping and walls on all four sides, down below low water."""
    _surface(q, x0, x1, z0, z1, 0, 'floor', color)
    corners = ((x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0))
    walls = []
    for a, b in zip(corners, corners[1:]):
        # The linkspan apron shares both ends with its adjacent quays.
        if a[1] == b[1] and a[1] in (1340, 1606) and x0 > 0:
            if x0 != 459:
                lo, hi = sorted((459, 555), reverse=a[0] > b[0])
                walls.extend(((a, (lo, a[1])), ((hi, a[1]), b)))
        else:
            walls.append((a, b))
    for a, b in walls:
        n = int(hypot(a[0]-b[0], a[1]-b[1])/80)+1
        for i in range(n):
            x, z = (u+(v-u)*i/n for u, v in zip(a, b))
            s, t = (u+(v-u)*(i+1)/n for u, v in zip(a, b))
            q.s.face([q.p(x, 0, z), q.p(s, 0, t), q.p(s, TIDE-.45, t), q.p(x, TIDE-.45, z)],
                     'paint', STEEL)


def _land(q):
    for s in BOTH:
        a, b = sorted((s*32, s*392))
        _pier(q, a, b, 1090, 1970, 'c2baaa')
    for x0, x1, z0, z1 in (
            (443, 945, 1107, 1340), (459, 555, 1340, 1606), (441, 960, 1606, 1946),
            (-931, -424, 1112, 1346), (-750, -426, 1548, 1945), (-1080, -808, 1522, 1926),
            (-1390, -1114, 1104, 1342), (-1748, -1412, 1113, 1350),
            (-1942, -1780, 1133, 1525), (-1948, -1735, 1614, 1943),
            (-1700, -1444, 1733, 1958), (-1406, -1118, 1545, 1928)):
        _pier(q, x0, x1, z0, z1)


class _Track:
    """A horizontal tangent frame for radial sheds and rolling stock."""
    def __init__(self, f, x, z, angle):
        self.s, self.base = f.s, f.p(x, 0, z)
        c, s = cos(angle), sin(angle)
        self.u = sub(f.p(c, 0, s), f.p(0, 0, 0))
        self.v = sub(f.p(-s, 0, c), f.p(0, 0, 0))

    def p(self, x, y, z):
        return (self.base[0]+self.u[0]*x+self.v[0]*z, y,
                self.base[2]+self.u[2]*x+self.v[2]*z)

    def box(self, x, y, z, w, h, d, color, mat='paint', solid=True):
        self.s.box(self.p(x, y, z), (w, h, d), mat, color, solid, (self.u, Y, self.v))

    def tube(self, a, b, radius, color, sides=10, top=None):
        self.s.tube(self.p(*a), self.p(*b), radius, 'paint', color, sides=sides, r2=top)


def _rails(f, start, end, z, y=0, stops=False):
    """Ballast, exposed sleepers and a dark pair of steel rails. Y is grade."""
    x, w = (start+end)/2, end-start
    f.box(x, y+.13, z, w, .26, 4.55, STEEL)
    for s in BOTH:
        f.box(x, y+.56, z+s*1.41, w-.2, .28, .22, INK)
        if stops:
            for u in (start+1, end-1):
                f.box(u, y+1.1, z+s*1.41, 1.7, 1.8, .65, RUST)
                f.box(u, y+2, z+s*1.41, 2, .32, .76, GOLD)
    for i in range(int(w/3.4)):
        f.box(start+i*3.4+1.6, y+.32, z, .53, .2, 3.9, WINE)


def _car(f, x, y, z, tint, kind='coach'):
    """A 22 m vehicle on two two-axle bogies. Y is top of rail."""
    for side in BOTH:
        f.box(x+side*7, y+1.14, z, 5.6, .9, 3.1, INK)
        for end in BOTH:
            u = x+side*7+end*1.74
            f.tube((u, y+.78, z-1.82), (u, y+.78, z+1.82), .79, STEEL, 8)
    f.box(x, y+1.8, z, 22, .8, 4.28, INK)
    f.box(x, y+2.28, z, 21.8, .26, 4.44, GOLD)
    if kind == 'tank':
        f.tube((x-9.5, y+4.37, z), (x+9.5, y+4.37, z), 2.14, tint, 12)
        for u in (-7, 7):
            f.tube((x+u-.3, y+4.37, z), (x+u+.3, y+4.37, z), 2.25, IVORY, 12)
        f.box(x, y+6.6, z, 3.5, .59, 1.9, NAVY)
    elif kind == 'wagon':
        f.box(x, y+4.05, z, 20.6, 3.4, 4.3, tint)
        for i in range(-9, 10, 3):
            f.box(x+i, y+4.1, z, .29, 3.65, 4.55, BRASS)
        f.box(x, y+5.9, z, 21.2, .42, 4.6, INK)
    elif kind == 'engine':
        f.box(x, y+3.4, z, 20.7, 2, 4.13, tint)
        f.box(x-6, y+5.5, z, 7, 2.8, 4.35, IVORY)
        f.box(x-6, y+5.79, z, 6.3, 1.18, 4.51, INK)
        f.box(x-6, y+7, z, 7.7, .46, 4.8, tint)
        f.tube((x-3, y+4.9, z), (x+10.25, y+4.9, z), 1.84, NAVY, 12)
        for u in (-1, 4, 9):
            f.tube((x+u-.22, y+4.9, z), (x+u+.22, y+4.9, z), 1.97, BRASS, 12)
        f.tube((x+7, y+6, z), (x+7, y+9.45, z), .92, INK, 10, 1.3)
        f.tube((x+7, y+9, z), (x+7, y+9.5, z), 1.52, GOLD, 10)
        f.box(x+10.56, y+4.92, z, .63, 1.1, 1.18, LAMP, 'lamp', False)
    else:
        f.box(x, y+4.47, z, 21, 4.2, 4.21, tint)
        f.box(x, y+5.55, z, 20.85, 1.45, 4.28, IVORY)
        for i in range(-8, 9, 2):
            f.box(x+i, y+5.55, z, 1.58, 1.09, 4.41, INK)
        for s in BOTH:
            f.box(x+9.73*s, y+4.34, z, .86, 3.65, 4.43, BRASS)
        f.box(x, y+6.72, z, 21.35, .55, 4.75, ALLOY)
        f.box(x, y+7.13, z, 15, .3, 2.6, STEEL)


def _band(f, x, y, z, w, h, depth, tint, panes):
    f.box(x, y, z, w, h, depth, tint)
    f.box(x, y+h/2, z, w+1.4, .66, depth+1.4, IVORY)
    f.box(x, y-h/2, z, w+1.2, .74, depth+1.2, GOLD)
    for i in range(panes):
        u = x+(i+.5-panes/2)*w/panes
        f.box(u, y, z, w/panes-.5, h*.61, depth+.18, '426d82' if i%4 else '618a97')


def _truss(f, a, b, z, y, h, tint, count=8):
    """Open Warren girder along X. Y is the centre of its lower chord."""
    f.box((a+b)/2, y, z, b-a, 1.1, 1.4, tint)
    f.box((a+b)/2, y+h, z, b-a+.4, 1.06, 1.38, GOLD)
    for i in range(count):
        u, v = a+(b-a)*i/count, a+(b-a)*(i+1)/count
        f.beam((u, y+h*(i%2), z), (v, y+h*(1-i%2), z), .84, IVORY)


def _arch(f, x, y, z, r, depth, height, color, steps=16):
    """Elliptical ring or vault with separate extrados, soffit and reveals."""
    def end(i, outer, side):
        a = i*pi/steps
        return f.p(x+(r+outer)*cos(a), y+(height+outer)*sin(a), z+side*depth/2)
    for i in range(steps):
        a, b, c, d = (end(i, j, k) for j, k in ((0, -1), (2, -1), (2, 1), (0, 1)))
        u, v, w, t = (end(i+1, j, k) for j, k in ((0, -1), (2, -1), (2, 1), (0, 1)))
        f.s.face((a, d, t, u), 'paint', IVORY)
        f.s.face((b, v, w, c), 'paint', color)
        f.s.face((a, u, v, b), 'paint', GOLD)
        f.s.face((d, c, w, t), 'paint', GOLD)


def _dial(f, side):
    """Two opposed dials with dark raised hands at ten past ten."""
    for radius, z, tint in ((23, 22, INK), (21.6, 23, BRASS),
                            (20.1, 23.6, IVORY), (18.7, 23.9, LAMP)):
        f.tube((0, 95, side*(z-1.45)), (0, 95, side*z), radius, tint, 40,
               mat='lamp' if radius < 19 else 'paint')
    for i in range(12):
        a = i*tau/12
        r = 14.5 if i%3 == 0 else 15.9
        f.beam((r*sin(a), 95+r*cos(a), 24.13*side), (18*sin(a), 95+18*cos(a), 24.13*side),
               .62, BLUE, depth=1.36)
    for a, r in ((pi/3, 14.2), (-11*pi/36, 11.3)):
        f.beam((0, 95, 25*side), (side*r*sin(a), 95+r*cos(a), 25*side), .75, INK, depth=1.9)
    f.tube((0, 95, 23.9*side), (0, 95, 26*side), 2.1, GOLD, 12)


def _terminus(f):
    if f.s is None:
        return [
            _line(f, 'Terminus clock', 0, 6.5, (443, 190, -180, -450), 5.5, 0, 20),
            _line(f, 'ticket hall', 0, 31, (155, 63, -63, -148), 5, 0, 44),
            _line(f, 'belfry', 0, 59, (-143, -47, 47, 152), 5.5, 0, 73),
            _line(f, 'arcade', 0, 6, (-189, -145, 145, 188), 4.1, 0, 20, True),
            _line(f, 'transfer', 0, 30, (-160, -97, 97, 160), 3.6, -25, 44, True),
            _line(f, 'arrivals', -101, 6.2, (-109, -61, 61, 128), 4.2, 0, 19),
            _line(f, 'departures', 101, 6.2, (-114, -61, 61, 122), 4.2, 0, 19)]
    # The road passes through a 16 m-high elliptical vault. A transverse aisle
    # splits the piers. Two further galleries pass below the clock and balcony.
    for side in BOTH:
        z = side*37
        _arch(f, 0, 6, z, 30, 10, 10, BLUE)
        for s in BOTH:
            x = 38*s
            f.box(x, 10, z, 17, 20, 15, LIME)
            f.box(x, 2.7, z, 18, 5.4, 16, INK)
            f.box(x, 10.5, z+side*7.62, 10, 9.3, .48, BLUE)
            for i in range(3):
                f.box(x, 7.5+3*i, z+side*7.93, 6.7, 1.2, .34, IVORY)
            f.box(x, 30, z, 13, 24, 12, BLUE)
            f.box(x, 29.5, z+side*6.1, 8, 16.32, .55, VERDIGRIS)
            for i in (-3, 0, 3):
                f.box(x+i, 29, z+side*6.46, .93, 17, .36, GOLD)
        f.box(0, 20, z+side*6, 60, 5.36, 2.7, INK)
        f.sign(0, 20, z+side*7.45, 'T E R M I N U S', 3.15, side)
        for s in BOTH:
            f.box(s*25, 20, z+side*7.48, 6.2, 1, .38, LAMP, 'lamp', False)
            for a in (64, 139):
                f.box(a*s, 8.5, z, 12, 17, 12.74, IVORY)
                f.box(a*s, 2.3, z, 13, 4.6, 14, SLATE)
                f.box(a*s, 9, z+side*6.7, 8, 9.2, .7, BLUE)
            _arch(f, 101.5*s, 6, z, 31.5, 9, 8.5, IVORY)
            f.box(s*103, 16, z, 89, 3.6, 13, BLUE)
            _truss(f, s*101-42, s*101+42, z, 19, 6, VERDIGRIS)
    f.box(0, 19.2, 0, 129, 4.2, 87, BLUE)
    f.box(0, 21.5, 0, 132, 1.1, 88, IVORY)
    f.box(0, 41.2, 0, 90, 4, 85, VERDIGRIS)
    f.box(0, 43.6, 0, 91, 1.35, 86, BRASS)
    for s in BOTH:
        f.box(s*101, 16, 0, 88, 3.6, 61, BLUE)
        f.box(s*101, 18.3, 0, 89.8, 1.5, 86.6, IVORY)
        f.box(s*101, 39.9, 0, 119, 3.5, 25, BLUE)
        _band(f, 104*s, 45, 0, 110, 6.8, 22, VERDIGRIS, 18)
        for t in BOTH:
            f.box(s*139, 28, 10*t, 9, 20, 6, BLUE)
            f.box(s*139, 49.5, 10*t, 10, 2.7, 6.5, GOLD)
            f.box(s*139, 55, 10*t, 5.2, 11, 5.1, VERDIGRIS)
            f.tube((s*139, 60, 10*t), (s*139, 68, 10*t), 4.7, BRASS, 8, .6)
            x, z = s*25, t*20
            f.box(x, 56, z, 9.5, 24, 10, IVORY)
            f.box(x, 48, z, 11, 5, 11, BRASS)
            f.box(x, 65, z, 10.5, 4, 11, BLUE)
        _arch(f, 0, 55, s*20, 21, 8, 13, BLUE)
        _dial(f, s)
    f.box(0, 69.6, 0, 64, 4.4, 55, VERDIGRIS)
    f.box(0, 95, 0, 51, 48, 43, BLUE)
    for s in BOTH:
        f.box(s*26, 95, 0, 6, 50, 48, LIME)
        for t in BOTH:
            f.box(s*26, 96, 24*t, 4, 51.65, 4, BRASS)
    f.box(0, 120, 0, 62, 3, 53, IVORY)
    # Flared copper cupola atop the clock.
    for a, b, r, top, tint in ((121, 129, 35, 22, VERDIGRIS), (129, 136, 22, 20, BLUE),
                               (136, 138, 23, 23, GOLD), (138, 151, 22, 5, VERDIGRIS),
                               (151, 156, 5, 4, BRASS), (156, 167, 1, .7, INK)):
        f.tube((0, a, 0), (0, b, 0), r, tint, 12, top)
    f.tube((0, 166, 0), (0, 168, 0), 1.5, GOLD, 8, mat='lamp')



def _curve(x):
    return 1490-(x+500)**2/1200


def _ribbon(f, low, high, offset, width, tint):
    """Continuous curved strip. No internal end faces at the chord joints."""
    def section(x):
        z = _curve(x)+offset
        return [f.p(x, low, z-width/2), f.p(x, high, z-width/2),
                f.p(x, high, z+width/2), f.p(x, low, z+width/2)]
    # Overlapping raised fillets stop a few centimetres short of the main cap.
    trim = .12 if tint == GOLD else 0.
    prev = section(-1100+trim)
    f.s.face(prev[::-1], 'paint', tint)
    for x in range(-1080, 101, 20):
        curr = section(x-trim if x == 100 else x)
        for i in range(4):
            f.s.face((prev[i-1], prev[i], curr[i], curr[i-1]), 'paint', tint)
        prev = curr
    f.s.face(prev, 'paint', tint)


def _crescent(q):
    if q.s is None:
        routes = []
        names = ('mole', 'breakwater', 'sailmakers', 'coal point', 'broadwater', 'tides',
                 'ropewalk', 'high pier', 'Crescent viaduct', 'canal steps', 'channel')
        for i, name in enumerate(names):
            x = -1000+100*i
            z = _curve(x)
            stations = (1080, 1190, 1600, 1980) if x == -200 else (z-66, z-27, z+27, z+66)
            if x == 0:
                stations = (1090, 1190, 1400, 1960)
            routes.append(_line(q, name, x, 6.5 if x else 8, stations, 5.5, z, 19))
        routes.append(_line(q, 'gold chord', -200, 48, (1310, 1384, 1446, 1525), 5, 1415, 62))
        return routes
    _ribbon(q, 17.5, 21, 0, 32, BLUE)
    _ribbon(q, 21, 22, 0, 33, IVORY)
    for side in BOTH:
        _ribbon(q, 19, 20, side*16.31, .8, GOLD)
        _ribbon(q, 22, 23.45, side*15, 1.6, VERDIGRIS)
        _ribbon(q, 22, 22.34, side*6.5, 5.7, STEEL)
        for rail in BOTH:
            _ribbon(q, 22.34, 22.66, side*6.5+rail*1.6, .28, INK)
    for x in range(-1050, 51, 100):
        z = _curve(x)
        q.box(x, 7, z, 13, 20.2, 27, LIME)
        q.box(x, .3, z, 17, 6.7, 31, SLATE)
        q.box(x, 16.5, z, 19, 3.35, 35, VERDIGRIS)
        for side in BOTH:
            q.box(x, 9.2, z+side*13.7, 7, 9, 1.3, BRASS)
            for u in BOTH:
                if abs(x+u*24) > 24:
                    q.beam((x, 5, z+side*8), (x+u*28, 19, _curve(x+u*28)+side*8),
                           3.8, IVORY, depth=4.5)
    # Through arch rising over the road. Crown beams link the two ribs.
    for i in range(17):
        x = -350+i*18.75
        y = 23.4+37*sin(pi*i/16)
        q.beam((x, y, _curve(x)-14), (x, y, _curve(x)+14), 1.69, BRASS)
        for s in BOTH:
            z = _curve(x)+s*13
            if i:
                u = x-18.75
                q.beam((u, 23.4+37*sin(pi*(i-1)/16), _curve(u)+s*13),
                       (x, y, z), 3.5, GOLD, depth=3.1)
            if i not in (0, 8, 16):
                q.beam((x, y, z), (x, 21.8, z), .97, VERDIGRIS)
    for side in BOTH:
        for x in (-1050, -850, -650, -450, 50):
            z = _curve(x)+side*14
            q.box(x, 28.3, z, 2.4, 12.2, 2.4, BLUE)
            q.box(x, 34, z, 3, 1, 3, IVORY)
            q.box(x, 35.34, z, 1.8, 1.9, 1.8, LAMP, 'lamp')
    # Arc-length spacing places the carriages on the track tangents.
    for x, side, n in ((-785, 1, 8), (-555, -1, 6), (-278, 1, 6)):
        for i in range(n):
            gradient = -(x+500)/600
            t = _Track(q, x, _curve(x)+side*6.5, atan(gradient))
            tint = RUST if x > -300 else (BLUE if side == 1 else WINE)
            _car(t, 0, 22.66, 0, tint,
                 'engine' if i == n-1 else ('coach' if side == 1 else 'wagon'))
            x += 23.6/hypot(1, gradient)
    for x in (-1100, 100):
        z = _curve(x)
        q.box(x, 7.8, z, 15, 21.5, 30, STEEL)
        for side in BOTH:
            q.box(x, 24.1, z+side*6.5, 2.4, 3.6, 6.4, RUST)


def _platform(f, side):
    """One side of the two-track terminal. The middle path runs between cars."""
    name = 'North ' if side < 0 else 'South '
    if f.s is None:
        return [
            _line(f, name+'express', 0, 4.3, (-105, -78, 78, 115), 2.6, 0, 15),
            _line(f, name+'shelter', side*24, 5, (-108, -70, 70, 114), 3.4, 0, 18),
            _line(f, name+'crossing', 0, 4, (-70, -37, 37, 70), 2.45, 24, 17, True),
            _line(f, name+'ticket office', -side*56, 5, (-100, -51, 51, 99), 2.8, 0, 14)]
    for s in BOTH:
        x = 8*s
        t = f.at(x, 0, 1)
        _rails(t, -86, 86, 0, stops=True)
        for k in (-2, -1, 1, 2):
            _car(t, k*23, .7, 0, BLUE if s == 1 else VERDIGRIS, 'engine' if k == 2 else 'coach')
        f.box(s*24, .5, 0, 17, 1, 164, LIME)
        f.box(s*16, 1.05, 0, 1.6, .2, 164.2, GOLD)
        for z in (-68, -28, 28, 68):
            f.box(s*34, 8.5, z, 2.8, 17, 3.3, BLUE)
            f.beam((s*34, 10, z), (s*21, 15, z), 1.66, VERDIGRIS)
        f.beam((s*36, 17, 0), (s*2, 13.5, 0), 156, IVORY, depth=1.4)
        f.box(s*35, 17.2, 0, 3.1, 1.7, 157, BLUE)
        for z in range(-72, 73, 18):
            f.beam((s*36, 17.3, z), (s*2, 13.7, z), .68, GOLD, depth=1.88)
    f.box(0, 13.5, 0, 5, 1.78, 156.5, VERDIGRIS)
    for z in (-41, 41):
        for x in (-67, -45):
            f.box(x*side, 5.2, z, 6, 10.4, 7, SLATE)
    f.box(-56*side, 10.5, 0, 30, 2.5, 95, GOLD)
    _band(f, -56*side, 15, 0, 28, 6.7, 91, BLUE, 6)
    f.box(-56*side, 18.7, 0, 30, 1, 95, VERDIGRIS)


def _signals(f, name, high):
    if f.s is None:
        return [
            _line(f, name+' lever', 0, 5, (-90, -48, 48, 95), 3, 0, 14),
            _line(f, name+' relay', 0, 18, (-94, -40, 40, 91), 3, 0, 28),
            _line(f, name+' slot', 11, 5, (-87, -39, 39, 90), 3, 10, 15, True)]
    for s in BOTH:
        x = s*24
        for t in BOTH:
            f.box(x, 12, t*27, 8, 24, 9, STONE)
            f.box(x, 2, t*27, 10, 4, 11, NAVY)
            f.box(x, 18, t*27, 9, 3, 10, BLUE)
        f.box(x, 15, 0, 6, 30, 6, INK)
        for i in range(high):
            y = 30+8*i
            f.box(x, y+3, 0, 3.4, 9, 3.7, VERDIGRIS)
            f.beam((x, y, 0), (x+s*17, y+5*(i%2), 0), 2.2, RUST, depth=2.7)
            f.box(x+s*16, y+5*(i%2), 0, 3, 3.06, 2.7, IVORY)
            f.box(x+s*6, y+2, 0, 3.2, 3.2, 3.2, GOLD, 'lamp')
    f.box(0, 11.4, 0, 57, 2.65, 67, BLUE)
    f.box(0, 24.3, 0, 60, 2.2, 68, VERDIGRIS)
    _band(f, 0, 28, 0, 41, 6, 56, BLUE if high > 2 else RUST, 7)


def _parcels(f, name):
    if f.s is None:
        return [
            _line(f, name+' post', 0, 4.75, (-105, -64, 64, 108), 3.1, 0, 15),
            _line(f, name+' belts', 0, 4, (-75, -38, 38, 75), 2.8, 10, 15, True),
            _line(f, name+' pouches', 17.25, 4.5, (-104, -63, 63, 101), 1.35, 0, 15),
            _line(f, name+' sorting', -26, 17, (-98, -52, 52, 102), 2.2, 0, 25)]
    for side in BOTH:
        for x in (-47, -11, 13, 47):
            z = 48*side
            f.box(x, 5, z, 5, 10, 8, LIME)
            f.box(x, 1, z, 6.3, 2, 9, GOLD)
            f.box(x, 15, z, 4.7, 12, 6.2, VERDIGRIS)
        for x in (-26, 30):
            f.box(x, 5, side*48, 15, 10, 9, BLUE if x < 0 else GOLD)
        _truss(f, -53, 53, side*48, 20, 5, BLUE)
        _rails(f, -60, 60, side*25)
        for x in (-30, 30):
            _car(f, x, .7, side*25, WINE, 'wagon')
    f.box(0, 11, 0, 108, 2, 118, VERDIGRIS)
    f.box(0, 23.4, 0, 112, 2.8, 121, FOAM)
    f.box(23, 17, 0, 35, 10.1, 92, BLUE)
    for x in (-46, -23, 0, 23, 46):
        f.box(x, 26, 0, 10, 2.6, 96, STEEL)
        f.box(x, 27.35, 0, 9, .65, 97, GOLD)



def _roundhouse(f):
    # Radial service bays mate with the turntable. Open gaps are deliberate.
    bays = (0, 1, 2, 4, 5, 6, 7, 9, 10, 11)
    if f.s is None:
        routes = [
            _line(f, 'carriage pit', 0, 4, (-65, -32, 32, 65), 2.7, 0, 12),
            _line(f, 'turntable', 0, 5, (-66, -38, 38, 66), 3, 22, 13, True)]
        for i, name in zip((0, 2, 4, 9, 7, 10), ('wash', 'spares', 'coal', 'cinder', 'hose', 'brakes')):
            a = i*tau/12
            def point(r, h=5):
                return f.p(r*cos(a)-7*sin(a), h, r*sin(a)+7*cos(a))
            routes.append(Line('Rail '+name, tuple(point(r) for r in (36, 66, 107, 140)),
                               2.55, (point(90), point(90, 20.6))))
        return routes
    f.tube((0, 0, 0), (0, .68, 0), 62, STEEL, 48)
    f.tube((0, .68, 0), (0, 1, 0), 56, INK, 48)
    f.tube((0, 1, 0), (0, 1.3, 0), 52, VERDIGRIS, 48)
    for s in BOTH:
        for t in BOTH:
            f.box(42*s, 5, 15*t, 10, 8.5, 8, IVORY)
            f.box(42*s, 8, 15*t, 11, 3, 10, BLUE)
        _truss(f, -59, 59, s*15, 10, 6, BLUE)
    f.box(0, 10.1, 0, 118, 2.5, 29, BLUE)
    _rails(f, -59, 59, 0, 11.35)
    _car(f, 15, 12.05, 0, WINE, 'engine')
    _car(f, -9, 12.05, 0, INK, 'tank')
    for i in bays:
        a = i*tau/12
        t = _Track(f, 0, 0, a)
        h = 20.4 if i in (1, 5, 6, 9, 11) else (15, 17, 19)[i%3]
        tint = (VERDIGRIS, BLUE, WINE)[i%3]
        for s in BOTH:
            for x in (73, 103):
                t.box(x, h/2, s*14, 3, h, 3, LIME)
                t.box(x, 2, s*14, 4.1, 4, 4.1, NAVY)
            t.box(88, h+1, s*14, 40, 4.4, 3.28, tint)
            t.box(88, h+4, s*14, 41, 1.6, 3.6, GOLD)
        t.box(88, h, 0, 41, 2, 27.8, tint)
        t.box(88, h+2.4, 0, 38, 3, 22, FOAM)
        for x in range(72, 106, 7):
            t.box(x, h+4.4, 0, 4, 1.12, 18, STEEL)
        # The radial rails meet the swing bridge at the same level.
        t.box(83.5, 10.2, 0, 49, 2.3, 7.6, BLUE)
        for u in (73, 103):
            t.box(u, 4.6, 0, 5, 9.2, 6.7, STONE)
            t.box(u, 8.7, 0, 6, 1.5, 7.42, BRASS)
        _rails(t, 59, 108, 0, 11.35)
        if i in (1, 5, 6, 9, 11):
            _car(t, 87, 12.05, 0, tint, 'tank' if i%2 else 'coach')
        if i in (0, 1, 6, 7):
            t.tube((87, h+4, 2), (87, h+17, 2), 2.7, BRASS, 10, 1.8)
            t.tube((87, h+16, 2), (87, h+18, 2), 2.25, INK, 10)


def _ferry(f):
    if f.s is None:
        return [
            _line(f, 'packet', 0, 9, (-170, -120, 120, 179), 3.5, 0, 22, True),
            _line(f, 'starboard', -27, 8, (-172, -122, 122, 175), 2.65, 0, 21, True),
            _line(f, 'port', 27, 8, (-174, -122, 122, 177), 2.65, 0, 21, True),
            _line(f, 'saloon', 74, 8, (-78, -38, 38, 81), 2.7, 0, 22),
            _line(f, 'gangway', -74, 10, (-76, -38, 38, 76), 3.5, 0, 22),
            _line(f, 'funnel', 0, 29, (-78, -37, 37, 74), 4, 0, 44),
            _line(f, 'promenade', 0, 32, (-145, -88, 88, 148), 4, 0, 44, True)]
    # Hull slabs share an edge along each chine. The stern ramp leads into the
    # forward-facing vehicle deck, with an elevated promenade above.
    stations = ((-153, 37), (-120, 46), (92, 46), (133, 36), (160, 15), (171, 2))
    for (a, r), (b, t) in zip(stations, stations[1:]):
        f.s.face([f.p(a, 4, r), f.p(b, 4, t), f.p(b, 4, -t), f.p(a, 4, -r)], 'paint', LIME)
        for side in BOTH:
            def edge(h, wid):
                return f.p(a, h, side*wid*r), f.p(b, h, side*wid*t)
            for h, k, m, n, color in ((-3, .8, .88, .96, WINE), (.8, 3.1, .96, 1, BLUE),
                                      (3.1, 4, 1, 1, GOLD)):
                u, v = edge(h, m)
                w, x = edge(k, n)
                face = [u, v, x, w]
                f.s.face(face if side == 1 else face[::-1], 'paint', color)
    for s, (x, r) in zip(BOTH, (stations[0], stations[-1])):
        face = [f.p(x, -3, -r*.88), f.p(x, 4, -r), f.p(x, 4, r), f.p(x, -3, r*.88)]
        f.s.face(face if s == 1 else face[::-1], 'paint', INK)
    for side in BOTH:
        z = 37*side
        for x in (-116, -93, -55, -26, 26, 55, 93, 116):
            f.box(x, 11.75, z, 5, 14.9, 5, IVORY)
            f.box(x, 7, z, 6, 6, 6, BLUE)
            f.box(x, 27, 21*side, 4.3, 15, 4.3, INK)
        f.box(0, 18.4, z, 250, 4.2, 6, BLUE)
        f.box(0, 19.4, z+side*3.25, 62, 5, .71, INK)
        f.sign(0, 19.4, z+side*3.7, 'NIGHT  MAIL', 3.3, side)
        f.box(0, 35, 21*side, 241, 2.8, 5.5, BLUE)
        _rails(f, -144, 128, side*14, 4)
        for x in (-99, -35, 36, 105):
            _car(f, x, 4.7, side*14, WINE if side == 1 else VERDIGRIS,
                 'tank' if x < 0 else 'wagon')
    f.box(0, 19.4, 0, 246, 2.6, 74, VERDIGRIS)
    f.box(0, 38.4, 0, 227, 4.2, 49, IVORY)
    _band(f, 0, 44, 0, 181, 7.7, 45, BLUE, 24)
    _band(f, 91, 51, 0, 30, 8, 47, VERDIGRIS, 7)
    # Forward wheelhouse, relief boats, bulwarks and mooring drums.
    for i in range(-3, 4):
        f.box(106.11, 51.4, i*6.15, .4, 4.1, 5.6, INK)
    for s in BOTH:
        f.box(103, 54, s*23.6, 3, 1.2, 1.1, LAMP, 'lamp')
        for x in (-86, -42, 42, 86):
            f.box(x, 23.2, 33*s, 22, 3.5, 6, RUST)
            f.box(x, 25, 33*s, 21, .89, 6.35, IVORY)
            for t in BOTH:
                u = x+t*8
                f.beam((u, 20, 31*s), (u, 28, 35*s), .98, INK)
                f.box(u, 28, 33*s, 1.25, .96, 5, BRASS)
        # Gap at each cross-aisle. Both vehicle deck exits stay open.
        for x, w in ((-102, 39), (0, 116), (102, 39)):
            z = s*34.6
            f.box(x, 22, z, w, .5, .49, IVORY)
            for i in range(6):
                f.box(x+w*(i/5-.5), 21.2, z, .47, 1.87, .53, BLUE)
        for u in (121, 125):
            f.box(u, 5.1, 14*s, 1.42, 1.88, 4.7, GOLD)
        for x in (138, 147):
            z = s*10
            f.tube((x, 4, z), (x, 6, z), 2.3, BLUE, 12)
            f.tube((x, 6, z), (x, 6.7, z), 3, GOLD, 12)
        for j in range(2, len(stations)-1):
            a, r = stations[j]
            b, t = stations[j+1]
            f.beam((a, 4.49, (r-1)*s), (b, 4.49, (t-1)*s), .8, IVORY, depth=1.04)
    for x in (-60, 3):
        f.tube((x, 48, 0), (x, 76, 0), 10, WINE, 16, 7.8)
        f.tube((x, 70, 0), (x, 74, 0), 8.9, IVORY, 16)
        f.tube((x, 75, 0), (x, 78, 0), 8.7, INK, 16)
    f.tube((88, 54, 0), (88, 86, 0), .7, INK, 8)
    for y in (67, 79):
        f.box(88, y, 0, 1.6, 1.7, 16, GOLD)


def _linkspan(f):
    if f.s is None:
        return [
            _line(f, 'apron', 0, 9.3, (-100, -43, 43, 102), 3, 0, 24, True),
            _line(f, 'apron hoist', 0, 12, (-96, -44, 44, 95), 3.5, 0, 24),
            _line(f, 'tackle', 0, 32, (-106, -48, 48, 102), 4, 43, 45),
            _line(f, 'crossbeam', 0, 51, (-117, -49, 49, 107), 4.5, 22, 66, True)]
    f.box(-7.75, 2, 0, 99.5, 4, 72, STEEL)
    f.box(47, 2.9, 0, 10, 2.2, 72, VERDIGRIS)
    for s in BOTH:
        for t in BOTH:
            x, z = 23*s, 43*t
            f.box(x, 31, z, 9, 62, 9, NAVY)
            f.box(x, 6, z, 12, 12, 12, IVORY)
            f.box(x, 34, z, 9.8, 6, 9.8, GOLD)
            f.box(x, 61, z, 11, 4.42, 11, VERDIGRIS)
            f.tube((x-5, 65, z), (x+5, 65, z), 5.4, BRASS, 12)
            f.beam((x, 65, z), (x, 27, z*.67), .76, INK)
        f.box(0, 45, 43*s, 56, 5, 9.5, BLUE)
        f.box(s*23, 61, 0, 8, 4, 84, GOLD)
        _truss(f, -26, 26, 43*s, 48, 8, BLUE)
        _rails(f, -54, 51, s*14, 4)
    f.box(0, 23.5, 0, 49, 4, 86, BLUE)
    _band(f, 0, 63, 0, 44, 6, 27, VERDIGRIS, 7)


def _lifts(f):
    if f.s is None:
        return [
            _line(f, 'lift canyon', 0, 9, (-235, -175, 175, 244), 5, -85, 20, True),
            _line(f, 'goods deck', 0, 40, (-212, -152, 152, 221), 4, 85, 54, True),
            _line(f, 'chain drive', 85, 7, (-92, -42, 42, 94), 4, 0, 21),
            _line(f, 'slings', -85, 7, (-98, -42, 42, 90), 4, 0, 19),
            _line(f, 'haulage', 0, 48, (-92, -47, 47, 98), 4.5, 0, 63),
            _line(f, 'winch house', 0, 75, (-90, -39, 39, 95), 3, 0, 90)]
    for s in BOTH:
        u = s*85
        for t in BOTH:
            z = t*39
            for x in (u-48, u+48):
                f.box(x, 32, z, 8, 64, 12, VERDIGRIS)
                f.box(x, 6, z, 11, 12, 15, STEEL)
                for y in (19, 37, 54):
                    f.box(x, y, z, 9, 4, 13, IVORY)
            _truss(f, u-50, u+50, z, 60, 10, BLUE)
            f.box(u, 66, z, 103, 4, 6, BRASS)
        y = 17 if s < 0 else 19
        f.box(u, y, 0, 53, 4, 60, BLUE)
        for i in range(4):
            x = u+12*i-18
            f.box(x, y+6, 0, 11, 8, 39, (WINE, VERDIGRIS, GOLD, STEEL)[i])
            for z in (-14, 0, 14):
                f.box(x, y+6.2, z, 11.43, 8.3, 1.1, IVORY)
        for t in BOTH:
            x = u+t*23
            for z in (-26, 26):
                f.beam((x, y+2, z), (x, 65, z), 1.13, NAVY)
                f.tube((x-5, 65, z), (x+5, 65, z), 5.2, GOLD, 12)
            f.box(x, 52, 0, 4, 3.4, 82, BRASS)
        f.box(u, 53, 0, 57, 4, 7, BLUE)
        f.box(u, 62.5, 0, 105, 5, 76, NAVY)
        f.box(u, 66, 0, 106, 3, 75, LIME)
        _band(f, u, 72, 0, 66, 10, 52, BLUE, 11)
    f.box(0, 63, 0, 80, 4.5, 40, VERDIGRIS)
    for s in BOTH:
        f.box(s*36, 75, 0, 10, 25, 30, BLUE)
        _truss(f, -38, 38, s*17, 82, 9, BLUE)
    f.box(0, 86, 0, 83, 6, 32, GOLD)
    for s in BOTH:
        f.box(0, 86, s*17, 70, 6.7, 2.6, NAVY)
        f.sign(0, 86, s*18.39, 'LONGSHORE', 4.5, s)


def _barn(f):
    if f.s is None:
        return [
            _line(f, 'cutaway', 0, 5, (-230, -184, 184, 233), 3.5, -132, 20, True),
            _line(f, 'valance', 0, 23, (-237, -174, 174, 229), 3.2, -140, 36, True),
            _line(f, 'wheels', -128, 6, (-103, -47, 47, 101), 3, 0, 20),
            _line(f, 'treads', 127, 6, (-92, -47, 47, 104), 3, 0, 20),
            _line(f, 'tool room', 8, 7, (-99, -50, 50, 99), 4, 0, 21),
            _line(f, 'body shop', -28, 5, (-233, -186, 180, 229), 2.8, 0, 20, True)]
    for side in BOTH:
        for x in range(-180, 181, 45):
            f.box(x, 12, side*47, 4, 24, 5, BLUE)
            f.box(x, 2.5, side*47, 6.4, 5, 6.2, INK)
            f.box(x, 17, side*47, 4.8, 4, 6.8, GOLD)
        _truss(f, -183, 183, side*47, 21, 8, VERDIGRIS, 20)
        _rails(f, -192, 192, side*18)
        for x in (-163, -99, -69, -39, 53, 86, 161):
            _car(f, x, .7, side*18, BLUE if side == 1 else RUST,
                 'coach' if x < 0 else ('tank' if x < 100 else 'wagon'))
    for x in (-135, 0, 135):
        f.box(x, 16, 0, 17, 2.3, 96.5, NAVY)
        f.box(x, 17.7, 0, 19, 1.2, 94, GOLD)
    for x in (-180, -90, 45, 180):
        _arch(f.at(x, 0, 1), 0, 22, 0, 46, 3, 10.5, VERDIGRIS)
    for x in (-135, 112.5):
        width = 90 if x < 0 else 135
        for z in BOTH:
            f.beam((x, 23.7, 48*z), (x, 33, 0), width, VERDIGRIS, depth=1.7)
            f.beam((x, 33, 0), (x, 23.7, 48*z), width+1, BLUE, depth=.81)
    _band(f, -137, 23, 47, 85, 8, 8, BLUE, 13)
    f.sign(-137, 24, 51.2, 'CARRIAGE', 3.6)



def _exchange(f):
    if f.s is None:
        return [
            _line(f, 'exchange', 0, 29, (-109, -48, 48, 115), 4.5, 0, 42),
            _line(f, 'tram stop', -103, 5, (-106, -62, 62, 109), 3.8, 0, 16),
            _line(f, 'whistle', 103, 7.5, (-107, -57, 57, 110), 4.4, 0, 18),
            _line(f, 'conductor', 0, 6, (-173, -136, 136, 172), 4, 0, 20, True),
            _line(f, 'cable', 0, 28, (-178, -111, 111, 174), 4, 0, 43, True)]
    for s in BOTH:
        for x in (-138, -69, -29, 29, 69, 138):
            f.box(x, 19.5, s*26, 9, 39, 9, IVORY)
            f.box(x, 4, s*26, 10, 8, 10, BLUE)
            f.box(x, 22, s*26, 11, 5, 11, VERDIGRIS)
            f.box(x, 35, s*26, 10, 5, 10, BRASS)
        _truss(f, -145, 145, s*26, 38, 10, BLUE, 18)
        f.box(s*104, 14.6, 0, 77.5, 3, 117, VERDIGRIS)
        f.box(s*104, 16.48, 0, 78, .85, 118, GOLD)
        _band(f, s*104, 20, 0, 57, 6, 97, INK, 9)
        for t in BOTH:
            f.beam((29*s, 9, 26*t), (17*s, 18, 26*t), 4.1, BLUE)
    f.box(0, 18.4, 0, 136, 3, 62, BLUE)
    f.box(0, 20.2, 0, 137, 1.1, 62.72, IVORY)
    f.box(0, 38.3, 0, 295, 2.8, 47, VERDIGRIS)
    _rails(f, -143, 143, 0, 39.7, True)
    for i in range(-4, 4):
        _car(f, i*23, 40.4, 0, (BLUE, BRASS, VERDIGRIS)[i%3], 'engine' if i == 3 else 'wagon')
    for s in BOTH:
        f.box(0, 19, 31*s, 43, 4.5, 1.5, INK)
        f.sign(0, 19, 31.84*s, 'EXCHANGE', 2.8, s)


def _boilers(f):
    if f.s is None:
        return [
            _line(f, 'steam hall', 0, 6.5, (-230, -155, 155, 222), 4.4, 60, 21, True),
            _line(f, 'feed pipe', -63, 6, (-130, -78, 78, 129), 4, 51, 19),
            _line(f, 'firebox', 63, 6, (-134, -79, 79, 138), 4.2, -52, 19),
            _line(f, 'steam drum', 0, 26, (-217, -158, 158, 213), 4.6, -31, 40, True),
            _line(f, 'superheater', 0, 47, (-113, -58, 58, 128), 5.3, 0, 61),
            _line(f, 'stack', 0, 92, (-145, -64, 64, 141), 6.2, -49, 105)]
    for x in (-126, 0, 126):
        for s in BOTH:
            z = 49*s
            r = 25 if x else 29
            f.tube((x, 0, z), (x, 6, z), r+2, STEEL, 16)
            f.tube((x, 6, z), (x, 30, z), r, BLUE if x else VERDIGRIS, 16)
            f.tube((x, 30, z), (x, 41, z), r, BRASS, 16, 11)
            for y in (8, 23, 29):
                f.tube((x, y, z), (x, y+1.2, z), r+.6, IVORY, 16)
            for i in range(16):
                a = i*tau/16
                f.box(x+r*cos(a), 16, z+r*sin(a), 1.56, 25, 1.56, GOLD if i%4 == 0 else STEEL)
            if x:
                h = 86 if x*s > 0 else 70
                f.tube((x, 41, z), (x, h, z), 10.8, RUST, 16, 6.4)
                for y in (h-16, h-5):
                    f.tube((x, y, z), (x, y+3, z), 8.4, LIME, 16)
                f.tube((x, h, z), (x, h+1, z), 7.7, NAVY, 16)
    for s in BOTH:
        f.box(0, 17, 52*s, 260, 3, 14, VERDIGRIS)
        f.box(0, 36, 48*s, 266, 4, 11, BLUE)
        for x in (-63, 63):
            f.tube((x, 17.8, s*52), (x+40, 17.8, s*52), 2.65, BRASS, 10)
        f.box(s*63, 18.5, 0, 13, 3, 104, BLUE)
        f.box(s*63, 36.5, 0, 13, 3.53, 94, VERDIGRIS)
        # Each flue splits in two above the drum to leave a high cross passage.
        for t in BOTH:
            x, z = s*39, t*49
            f.tube((x, 0, z), (x, 105, z), 12, LIME, 16, 7)
            f.tube((x, 105, z), (x, 133, z), 7, WINE, 16, 6)
            for y in (51, 76, 104, 128):
                f.tube((x, y, z), (x, y+3, z), 11 if y < 80 else 8, GOLD, 16)
        f.box(39*s, 102, 0, 14, 4, 106, STEEL)
        _truss(f, -41, 41, 49*s, 101, 11, BLUE)
        f.box(0, 101, s*49, 81, 5, 11, NAVY)
    f.box(-31, 36, 0, 16, 3.2, 104, BLUE)
    f.box(0, 58, 0, 86, 4, 109, BLUE)
    _band(f, 0, 65, 0, 68, 10, 98, VERDIGRIS, 10)
    for s in BOTH:
        f.box(0, 64, s*49.28, 47, 6, 1.1, INK)
        f.sign(0, 64, s*49.98, 'STEAM', 4, s)


def _inspection(f):
    if f.s is None:
        return [
            _line(f, 'lift road', 0, 5, (-196, -121, 121, 198), 3.7, 70, 17),
            _line(f, 'underframe', -85, 5, (-192, -108, 108, 195), 3.15, -30, 13),
            _line(f, 'jacks', 85, 6, (-188, -108, 108, 190), 4.2, 47, 18),
            _line(f, 'bogies', 0, 5, (-154, -109, 109, 152), 3.7, -85, 14, True),
            _line(f, 'inspection', 0, 32, (-147, -105, 105, 152), 3.8, 0, 46, True),
            _line(f, 'catwalk', 0, 28, (-172, -50, 50, 170), 4, 0, 42)]
    for s in BOTH:
        x = 85*s
        h = 10 if s < 0 else 16
        t = f.at(x, 0, 1)
        for z in (-98, -62, -31, 31, 62, 98):
            for u in BOTH:
                f.box(x+u*17, h/2, z, 5, h, 6, BLUE)
                f.box(x+u*17, 1.8, z, 6, 3.6, 8, STEEL)
                f.box(x+u*17, h-2, z, 5.5, 2.3, 8.5, RUST)
            f.box(x, h, z, 41, 2.5, 5, BRASS)
        f.box(x, h+1, 0, 27, 3, 217, VERDIGRIS)
        _rails(t, -105, 105, 0, h+2.5, True)
        for i in range(-3, 4):
            _car(t, i*23, h+3.2, 0, (RUST, BLUE, VERDIGRIS)[i%3], 'coach' if s > 0 else 'tank')
        f.box(0, 14.5, s*72, 157, 2.7, 10, BLUE)
        f.box(0, 16.5, s*72, 140, 1.4, 9, LIME)
        for t in BOTH:
            f.box(s*122, 20, t*36, 10, 40, 10, STEEL)
            f.box(s*122, 40, t*36, 12, 4, 12, GOLD)
        f.box(s*122, 39, 0, 10.4, 5, 78, NAVY)
        _truss(f, -123, 123, s*36, 38, 12, BLUE, 14)
    f.box(0, 40.5, 0, 249, 3.54, 73, VERDIGRIS)
    _band(f, 0, 46, 0, 214, 9, 58, BLUE, 30)


def _hoppers(f):
    if f.s is None:
        return [
            _line(f, 'grain line', 0, 8, (-195, -118, 118, 194), 5, 0, 22),
            _line(f, 'spout', -60, 6, (-176, -104, 104, 183), 4, 72, 17),
            _line(f, 'ballast', 60, 6, (-190, -105, 105, 170), 4, -72, 17),
            _line(f, 'gauge', 0, 12.4, (-143, -99, 99, 141), 4.7, 35, 22, True),
            _line(f, 'bucket', 0, 33, (-135, -98, 98, 136), 5, 0, 45, True),
            _line(f, 'mill', 0, 57, (-160, -89, 89, 176), 5.5, 72, 70)]
    for s in BOTH:
        x = 60*s
        _rails(f.at(x+10, 0, 1), -144, 144, 0, stops=True)
        for z in (-72, 72):
            for i in BOTH:
                for j in BOTH:
                    f.box(x+22*i, 28, z+24*j, 6, 56, 6, VERDIGRIS)
                    f.box(x+22*i, 3, z+24*j, 7, 6, 7, NAVY)
                    f.box(x+22*i, 15, z+24*j, 7, 4, 7, GOLD)
            f.tube((x, 16, z), (x, 35, z), 7, BRASS, 12, 26)
            f.tube((x, 35, z), (x, 75, z), 26, IVORY, 12)
            f.tube((x, 75, z), (x, 84, z), 26, VERDIGRIS, 12, 4)
            for y in (40, 65, 74):
                f.tube((x, y, z), (x, y+1.65, z), 27, BLUE, 12)
            f.tube((x, 15, z), (x, 18, z), 8, INK, 12)
            f.tube((x, 84, z), (x, 88, z), 5, RUST, 12)
            _truss(f, x-29, x+29, z+25, 34, 5, INK, 6)
        for z in (-114, 0, 114):
            _car(f.at(x+10, z, 1), 0, .7, 0, WINE, 'wagon')
        f.box(0, 67, 72*s, 109, 5.8, 12, GOLD)
        _truss(f, -59, 59, 72*s, 69, 8, BLUE)
        f.box(x, 45, 0, 11, 3, 114, VERDIGRIS)
        f.box(x, 20.3, 0, 11, 3, 108, BLUE)
    f.box(0, 43, 0, 127, 3, 86, IVORY)
    f.box(0, 20, 0, 127, 3.8, 29, VERDIGRIS)
    _band(f, 0, 47, 0, 104, 6, 42, BLUE, 12)


def _water_stop(f):
    if f.s is None:
        return [
            _line(f, 'reservoir', 0, 6, (-151, -98, 98, 143), 4, 0, 20),
            _line(f, 'supply', 0, 28, (-143, -98, 98, 145), 4, 67, 43),
            _line(f, 'aqueduct', 0, 7, (-86, -36, 36, 92), 4, 0, 18, True),
            _line(f, 'reservoir roof', 57, 29, (-81, -36, 36, 86), 3, 0, 44, True)]
    for s in BOTH:
        z = 67*s
        for u in BOTH:
            for v in BOTH:
                f.box(22*u, 21, z+v*20, 6, 42, 6, LIME)
                f.box(22*u, 4, z+v*20, 7, 8, 7, BLUE)
            f.beam((20*u, 17, z-20), (20*u, 42, z+20), 3, GOLD)
        f.tube((0, 39, z), (0, 45, z), 32, BLUE, 16, 28)
        f.tube((0, 45, z), (0, 71, z), 28, VERDIGRIS, 16)
        f.tube((0, 71, z), (0, 80, z), 31, BRASS, 16, 5)
        for y in (46, 66):
            f.tube((0, y, z), (0, y+1.8, z), 29, IVORY, 16)
        for i in range(16):
            a = tau*i/16
            f.box(28*cos(a), 58, z+28*sin(a), 1.5, 25, 1.5, BLUE)
        f.tube((23*s, 16, -80), (23*s, 16, 80), 3.2, BRASS, 12)
        f.tube((23*s, 16, z), (23*s, 53, z), 3.2, IVORY, 12)
    f.box(0, 15.6, 0, 53, 3.8, 112, BLUE)
    f.box(0, 18, 0, 55, 1.38, 110, IVORY)



def _upper(f):
    if f.s is None:
        return [
            _line(f, 'summit tunnel', 0, 8, (-114, -72, 70, 112), 5.5, 0, 21),
            _line(f, 'west porch', -84, 9, (-114, -70, 70, 119), 5, 0, 20),
            _line(f, 'east porch', 84, 34, (-115, -72, 72, 136), 5, 0, 47),
            _line(f, 'underpass', 0, 7, (-166, -123, 123, 163), 4.5, -60, 22, True),
            _line(f, 'passenger hall', 0, 34, (-164, -121, 121, 156), 5.5, 50, 49, True),
            _line(f, 'observation', 0, 92, (-166, -123, 123, 166), 6.2, 0, 107, True),
            _line(f, 'top station', 0, 115, (-114, -69, 69, 112), 5.8, 0, 130)]
    for s in BOTH:
        for x in (-120, -52, 52, 120):
            z = s*48
            f.box(x, 52, z, 20, 104, 24, LIME)
            f.box(x, 9, z, 25, 18, 29, INK)
            f.box(x, 59, z+13*s, 12, 76, 4, VERDIGRIS)
            for y in (18, 42, 67, 100):
                f.box(x, y, z, 23, 4, 31, BRASS)
            for y in (31, 57, 85):
                f.box(x, y, z+15.5*s, 7, 13, 1.8, BLUE)
        _arch(f, 0, 64, s*48, 42, 12, 32, GOLD)
        _truss(f, -129, 129, 57*s, 99, 8, BLUE, 16)
        _truss(f, -129, 129, 49*s, 43, 11, VERDIGRIS, 16)
        for x in (-86, 86):
            f.box(x, 118, 49*s, 11, 26, 15, BLUE)
            f.box(x, 128, 49*s, 19, 5.42, 16, VERDIGRIS)
            f.tube((x, 130, s*49), (x, 153, s*49), 10, BRASS, 10, 1.2)
        f.box(s*48, 117, 0, 11, 24, 112, LIME)
        _band(f, 62*s, 122, 0, 23, 11, 113, BLUE, 5)
    for y, depth, tint in ((19, 119, VERDIGRIS), (45, 111, BLUE), (66, 103, NAVY), (103, 143, STEEL)):
        f.box(0, y, 0, 264, 4, depth, tint)
        f.box(0, y+2.36, 0, 265, .94, depth+.94, IVORY)
    f.box(0, 127, 0, 179, 3, 115, BLUE)
    _band(f, 0, 134, 0, 145, 11.5, 105, VERDIGRIS, 25)
    for s in BOTH:
        f.box(0, 133, 53*s, 80, 8, 1.2, INK)
        f.sign(0, 133, 53.73*s, 'HIGH  YARD', 5.1, s)
        _rails(f.at(s*18, 0, 1), -54, 72, 0, 105.83)
    for x in (-60, 60):
        f.box(x, 143, 0, 21, 8, 82, BLUE)
        f.box(x, 147, 0, 23, 1, 83, GOLD)


def _incline(f):
    """A pair of counterbalanced cars on a 440 m straight incline."""
    def height(z):
        return 57-z*49/220
    if f.s is None:
        routes = [_line(f, 'incline', 0, 5.35, (-235, -170, 181, 208), 3.1, 180, 17)]
        for z, name in zip((-150, -90, 30, 90, 150), ('summit', 'counterweight', 'midway', 'tow', 'foot')):
            h = height(z)-12
            routes.append(_line(f, name, z, h, (-94, -35, 35, 92), 4, 18, h+14, True))
        return routes
    for z in range(-180, 181, 60):
        h = height(z)
        for side in BOTH:
            x = 21*side
            f.box(x, (h-4)/2, z, 7.66, h+2, 11, LIME)
            f.box(x, .5, z, 11, 7, 14, STEEL)
            f.beam((x, h-18, z), (side*8, h-5, z), 3.5, GOLD)
            f.box(side*27.2, h, z, 4.2, 9.8, 6.3, VERDIGRIS)
            f.box(side*27.2, h+4.75, z, 4.7, 1.1, 7, GOLD)
            f.box(side*27.2, h+6, z, 1.6, 1.6, 2, LAMP, 'lamp')
        f.box(0, h-4, z, 59, 4, 12, NAVY)
        for y in range(23, int(h)-15, 21):
            _truss(f, -22, 22, z, y, 6, BLUE, 4)
    for s in BOTH:
        x = s*18
        for z in range(-220, 220, 40):
            a, b = height(z), height(z+40)
            f.beam((x, a-1.45, z), (x, b-1.45, z+40), 14, BLUE, depth=2.9)
            for side in BOTH:
                u = x+side*3.8
                f.beam((u, a+.4, z), (u, b+.4, z+40), .68, GOLD, depth=1.05)
                f.beam((x+side*6.6, a-4, z), (x+side*6.6, b-4, z+40), .9, VERDIGRIS)
            for i in range(4):
                v = z+10*i
                f.box(x, height(v)-.12, v, 14.5, .79, 1.2, STEEL)
        # Level cabins on a stepped chassis, with wheels following the gradient.
        z = s*71
        h = height(z)
        for i in range(-2, 3):
            v = z+8*i
            y = height(v)
            f.box(x, y+2.5, v, 11, 3.72, 8.3, INK)
            f.box(x, y+6, v, 11.7, 5, 7.9, WINE if s < 0 else BLUE)
            f.box(x, y+9.3, v, 11.4, 3.4, 7.7, ICE)
            f.box(x, y+11.3, v, 12, .75, 8.4, IVORY)
            for t in BOTH:
                f.box(x+5.75*t, y+8.9, v, .49, 4.53, .78, NAVY)
                f.box(x+5.82*t, y+7, v, .45, .72, 7.68, GOLD)
        f.beam((x, height(-220)+1.6, -220), (x, height(220)+1.6, 220), .37, INK)


def _lower(f):
    if f.s is None:
        return [
            _line(f, 'boarding', 0, 15, (-127, -79, 68, 119), 4.5, 0, 29),
            _line(f, 'pulleys', 0, 18, (-135, -87, 87, 139), 3.6, 0, 30, True),
            _line(f, 'balance', 66, 5, (-125, -82, 69, 112), 3.8, 0, 16),
            _line(f, 'sand bin', -66, 6, (-124, -82, 68, 115), 4, 0, 18)]
    f.box(0, 4, -19, 88, 8, 198, BLUE)
    for s in BOTH:
        _rails(f.at(s*18, 0, 1), -118, 63, 0, 8)
        f.box(s*66, 11.8, 0, 47, 2.6, 149, VERDIGRIS)
        for t in BOTH:
            z = t*49
            for x in (42, 87):
                f.box(x*s, 12.5, z, 8, 25, 9, IVORY)
                f.box(x*s, 2, z, 9, 4, 10, INK)
                f.box(x*s, 19, z, 9, 6, 10, BRASS)
        f.box(0, 26, s*49, 193, 3.9, 11, BLUE)
        _arch(f, 0, 14, s*49, 38, 8, 11, GOLD)
        f.tube((s*18, 20, 56), (s*18, 20, 65), 12, WINE, 20)
        f.tube((s*18, 20, 65), (s*18, 20, 66), 9, IVORY, 20)
        f.tube((s*18, 20, 66), (s*18, 20, 67), 4.5, INK, 12)
    f.box(0, 26.1, 0, 179, 4.2, 92, VERDIGRIS)
    _band(f, 0, 34, 0, 152, 13, 86, BLUE, 22)
    f.box(0, 31, 44, 51, 5, 2.3, INK)
    f.sign(0, 31, 45.3, 'INCLINE', 3.2)


def _quarry(f):
    if f.s is None:
        return [
            _line(f, 'shale', 0, 6, (-185, -115, 115, 182), 4.6, 0, 18),
            _line(f, 'granite', 0, 33, (-170, -119, 119, 174), 5, 68, 48),
            _line(f, 'stone cutters', 0, 8, (-98, -55, 55, 96), 4.6, -21, 19, True),
            _line(f, 'ledge', -66, 8, (-98, -55, 55, 101), 4.1, 18, 20, True),
            _line(f, 'seam', 68, 35, (-102, -62, 62, 104), 4, -22, 49, True)]
    for i, z in enumerate((-116, -31, 32, 113)):
        for s in BOTH:
            x = s*45
            h = (87, 113, 65, 94)[i if s < 0 else 3-i]
            f.box(x, 11, z, 49, 22, 46, STEEL, 'rock')
            f.box(x, 49, z, 47, 55, 42, STONE, 'rock')
            f.box(x, 21.5, z, 51, 7, 49, WINE, 'rock')
            f.tube((x, 72, z), (x+2*s, h+20, z), 27, STONE, 7, 14+i, 'rock')
            f.tube((x, h+12, z), (x-3*s, h+25, z+i), 18, STEEL, 7, 13, 'rock')
            f.box(x-s*24, 39, z, 5, 13, 28, VERDIGRIS)
            for y in (12, 46, 64):
                f.box(x, y, z, 52, 3.7, 47, LIME, 'rock')
    f.box(0, 16.9, 0, 91, 4.1, 248, STONE, 'rock')
    f.box(0, 46, 0, 90, 5.5, 236, LIME, 'rock')
    for s in BOTH:
        _truss(f.at(47*s, 0, 1), -125, 125, 0, 65, 12, BLUE, 14)
        f.box(0, 17, s*124, 56, 5, 2, VERDIGRIS)
        f.box(0, 46, s*118, 63, 6, 1.6, NAVY)
        f.sign(0, 46, 118.92*s, 'STONE  CUT', 3.4, s)
    _rails(f.at(0, 0, 1), -107, 107, 0, 48.75, True)
    for i in range(-3, 4):
        _car(f.at(0, i*23, 1), 0, 49.45, 0, WINE, 'wagon')
    # The cutting plant straddles the shoulders of the quarry.
    for s in BOTH:
        for t in BOTH:
            x, z = 45*s, 31*t
            f.box(x, 108, z, 8, 65, 8, BLUE)
            f.box(x, 139, z, 13, 4, 13, BRASS)
            f.box(x, 145, z, 10, 8, 10, WINE)
        _truss(f, -48, 48, s*31, 139, 8, VERDIGRIS)
        f.box(s*45, 142, 0, 9, 6, 76, NAVY)
    f.box(0, 144, 0, 23, 5, 70, GOLD)
    _band(f, 0, 151, 0, 27, 10, 23, BLUE, 4)
    for x in (-6, 6):
        f.beam((x, 144, 0), (x, 112, 0), 1.05, INK)
    f.box(0, 111, 0, 19, 5, 12, RUST)
    f.tube((0, 96, 0), (0, 109, 0), 2, STEEL, 8, 7)



def _derrick(f):
    """Stationary steam derrick above a transfer table, load hanging clear."""
    if f.s is None:
        return [
            _line(f, 'hoist', 0, 7, (-160, -97, 97, 151), 4.2, 0, 22),
            _line(f, 'spindle', 0, 27, (-152, -75, 75, 150), 4.5, 0, 41),
            _line(f, 'cab', 0, 8, (-126, -76, 76, 124), 4.3, 0, 22, True),
            _line(f, 'derrick', 0, 54, (-124, -70, 70, 132), 6.3, 0, 68, True)]
    for s in BOTH:
        for t in BOTH:
            x, z = s*47, t*35
            f.box(x, 22, z, 14, 44, 14, LIME)
            f.box(x, 5, z, 18, 10, 18, STEEL)
            f.box(x, 35, z, 18, 4, 18, BLUE)
            f.beam((x, 40, z), (31*s, 67, 25*t), 7.5, VERDIGRIS)
            f.beam((x, 9, z), (18*s, 17, z), 4, GOLD)
        _truss(f, -50, 50, s*35, 38, 10, BLUE)
        f.box(s*47, 21, 0, 10, 8, 145, NAVY)
        for z in (-76, 76):
            f.box(47*s, 12, z, 14, 24, 10, BLUE)
            f.tube((s*47, 25, z-5.45), (s*47, 25, z+5.45), 6, BRASS, 14)
    f.box(0, 19, 0, 103, 3.4, 75, VERDIGRIS)
    f.box(0, 39, 0, 109, 3.7, 80, BLUE)
    f.tube((0, 65, 0), (0, 71, 0), 42, BRASS, 24)
    f.tube((0, 71, 0), (0, 74, 0), 34, INK, 24)
    _band(f, 0, 80, 0, 46, 12, 52, BLUE, 8)
    f.box(0, 92, -15, 36, 12, 48, VERDIGRIS)
    for s in BOTH:
        x = s*14
        f.beam((x, 85, 24), (x, 126, 131), 4, GOLD, depth=4)
        f.beam((x, 95, 17), (x, 134, 130), 3.1, BLUE, depth=3.1)
        f.beam((x, 91, -19), (x, 146, -8), 3.8, GOLD)
        f.beam((x, 146, -8), (x, 134, 130), .84, INK)
        f.beam((x, 146, -8), (x, 91, -38), 1.28, INK)
        f.beam((x, 130, 129), (x, 61, 129), .8, INK)
        for i in range(8):
            f.beam((x, 86+5*i, 24+13*i), (x, 99+4.9*i, 33+13*i), 1.7, IVORY)
    f.box(0, 130, 129, 34, 9, 6, BLUE)
    f.box(0, 60, 129, 37, 4, 19, GOLD)
    f.box(0, 51, 129, 33, 14, 15, WINE)
    for x in range(-15, 16, 5):
        f.box(x, 51, 129, .96, 14.4, 15.8, BRASS)


def _junction(f):
    if f.s is None:
        return [
            _line(f, 'headshunt', 0, 7, (-95, -61, 61, 150), 4.3, 0, 21),
            _line(f, 'arbour', -86, 7.5, (-97, -63, 63, 136), 4.5, 0, 20),
            _line(f, 'timetable', 0, 7, (-139, -100, 105, 135), 4.5, 25, 22, True),
            _line(f, 'tramway', 0, 33, (-97, -55, 55, 138), 4.7, 0, 48)]
    for s in BOTH:
        for x in (-118, -52, 52, 115):
            f.box(x, 10.75, s*41, 14, 21.5, 13, LIME)
            f.box(x, 4, s*41, 15, 8, 14, INK)
            f.box(x, 16, s*41, 16, 4, 15, VERDIGRIS)
        _arch(f, 0, 5, s*41, 45, 8, 12, BRASS)
        _arch(f, -85, 6, s*41, 26, 7, 10, BLUE)
        _arch(f, 83.5, 6, s*41, 24.5, 7, 10, BLUE)
        for x in (-36, 36):
            f.box(x, 31, s*38, 7, 21, 8, BLUE)
            f.box(x, 41.7, s*38, 9, 4.2, 10, BRASS)
        _truss(f, -45, 45, s*38, 43, 8, VERDIGRIS)
        f.box(0, 19, s*50, 43, 4.5, 2, INK)
        f.sign(0, 19, s*51.1, 'JUNCTION', 2.6, s)
    f.box(8, 19.5, 0, 282, 4.5, 100, BLUE)
    f.box(8, 21.5, 0, 282.4, 1, 101, IVORY)
    for z in (-6.5, 6.5):
        _rails(f, -130, 151, z, 22)
    for i in (-4, -3, -2, 2, 3, 4):
        _car(f, 24*i, 22.7, -6.5, RUST, 'tank')
    f.box(0, 44, 0, 92, 4.2, 77, NAVY)
    _band(f, 0, 51, 0, 79, 10, 74, VERDIGRIS, 10)
    f.tube((0, 56, 0), (0, 65, 0), 40, BLUE, 8, 12)


def _timber(f):
    if f.s is None:
        return [
            _line(f, 'timber', 0, 6, (-174, -132, 132, 176), 4, 0, 20),
            _line(f, 'sawmill', -76, 6, (-181, -131, 131, 174), 4, 0, 20),
            _line(f, 'pit props', 76, 6, (-170, -130, 130, 177), 4, 0, 20),
            _line(f, 'skidway', 0, 6, (-147, -108, 108, 146), 4.5, 30, 20, True),
            _line(f, 'planks', 0, 33, (-136, -102, 102, 146), 4.4, 0, 46, True)]
    for s in BOTH:
        for x in (-110, -38, 38, 110):
            for z in (s*117, s*44):
                f.box(x, 13, z, 25, 26, 11, BRASS)
                f.box(x, 4, z, 26, 8, 12, LIME)
                f.box(x, 21, z, 26, 3, 13, BLUE)
            f.box(x, 8, s*81, 19, 16, 63, WINE)
            for i in range(-3, 4):
                u = x+i*2.7
                f.tube((u, 17.34, s*49), (u, 17.34, s*113), 1.35, BRASS, 8)
                if abs(i) < 3:
                    f.tube((u, 20, s*50), (u, 20, s*112), 1.34, LIME, 8)
            for z in (s*42, s*118):
                f.box(x, 35, z, 8, 21, 7.26, BLUE)
        f.box(0, 42, 42*s, 233, 5.2, 10, BLUE)
        _truss(f, -116, 116, s*118, 42, 11, VERDIGRIS, 12)
        f.box(0, 44, s*81, 240, 2.3, 80, INK)
        for i in range(-4, 5):
            f.beam((26*i, 45, s*40), (26*i, 54, s*83), 25.8, VERDIGRIS, depth=2)
            f.beam((26*i, 54, s*83), (26*i, 46, s*122), 25.5, BLUE, depth=2)
    f.box(0, 17.5, 0, 237, 4, 23, VERDIGRIS)
    f.box(0, 43, 0, 231, 3, 83, LIME)
    for x in (-110, -38, 38, 110):
        f.box(x, 20, 0, 12, 4, 90, BLUE)
    f.box(0, 20, 0, 176, 1.28, 24.6, GOLD)
    _band(f, 0, 48, 0, 160, 8, 70, BLUE, 17)



def _freight(f, tint, high):
    """Stacked pallets and a loaded 12 m freight case, secured to a plinth."""
    f.box(0, .38, 0, 16, .76, 9, STEEL)
    for layer in range(high):
        y = 2.78+4.04*layer
        f.box(0, y, 0, 13.5, 4.04, 6, tint if layer == 0 else BLUE)
        for x in (-6.4, -3.2, 0, 3.2, 6.4):
            f.box(x, y, 0, .42, 3.95, 6.37, BRASS if layer else LIME)
        f.box(0, y+1.8, 0, 13.9, .54, 6.51, NAVY)
    for s in BOTH:
        f.stripe(s*9, 0, .47, 10.6, GOLD)
        f.stripe(0, 5.7*s, 18.5, .46, IVORY)


def _sidings(q):
    # Two waiting trains frame the clock approach. The middle stays open.
    for s in BOTH:
        x = 200+s*66
        t = q.at(x, 1661, 1)
        _rails(t, -79, 77, 0, stops=True)
        for i in range(4):
            _car(t, i*23.6-44, .7, 0, BLUE if s < 0 else VERDIGRIS,
                 'engine' if i == 3 else 'coach')
        q.box(x+s*9, .58, 1660, 10, 1.16, 127, LIME)
        q.box(x+4.5*s, 1.16, 1660, .69, .26, 127.3, GOLD)
        for z in range(1610, 1711, 20):
            q.box(x+11*s, 4.3, z, .9, 7, .91, NAVY)
            q.box(x+11*s, 7.91, z, 5, .83, 1.63, BLUE)
            q.box(x+11*s, 7.49, z, 3.6, .57, 1.3, LAMP, 'lamp', False)
        for i in range(7):
            u = 200+39*s
            z = 1613+i*17
            q.stripe(u, z, 20, .29, IVORY)
            q.stripe(u+10*s, z+7.8, .42, 15, GOLD)
        for i in range(3):
            _freight(q.at(200+39*s, 1622+i*34), RUST if s > 0 else BLUE, 1+i%2)
        for i in range(4):
            _freight(q.at(700+s*(159+22*(i%2)), 1165+67*(i//2)), (RUST, BLUE, GOLD, VERDIGRIS)[i], 2-i%2)
        u = 700+s*207
        _rails(q.at(u, 1220, 1), -80, 80, 0, stops=True)
        for i in range(3):
            _car(q.at(u, 1180+i*24, 1), 0, .7, 0, WINE if s > 0 else BLUE,
                 'wagon' if i else 'tank')
        for z in (1142, 1180, 1197, 1215, 1252, 1270, 1288):
            q.stripe(700+s*181, z, 28, .56, IVORY)
        for i in range(3):
            _freight(q.at(-312+s*22, 1550+37*i), BRASS if s > 0 else WINE, 1+i%2)
    t = q.at(-279, 1630, 1)
    _rails(t, -86, 86, 0, stops=True)
    for x in (-48, -23, 2, 27, 52):
        _car(t, x, .7, 0, VERDIGRIS, 'tank')


def _waterfront(q, seed):
    """Small-scale mooring and signalling cues along the traversable shore."""
    rng = Random(seed)
    for x, z, n, sign in ((-32, 1115, 21, 1), (32, 1115, 21, -1),
                           (-391, 1131, 20, -1), (391, 1131, 20, 1),
                           (944, 1123, 6, 1), (959, 1629, 8, 1),
                           (-1079, 1540, 10, -1), (-809, 1545, 10, 1),
                           (-1119, 1568, 9, 1), (-1947, 1638, 8, -1),
                           (-1941, 1160, 9, -1), (-1413, 1132, 5, 1),
                           (-1445, 1746, 5, 1), (-1736, 1628, 8, 1)):
        for i in range(n):
            v = z+40*i
            tint = rng.choice((IVORY, GOLD, VERDIGRIS))
            q.box(x, -.9, v, 3, 2.4, 10, STEEL)
            q.box(x, .45, v, 3.2, .49, 11, tint)
            if i%3 == 0:
                u = x-sign*4
                q.box(u, .73, v, 4, 1.46, 6, NAVY)
                q.tube((u, 1.46, v), (u, 3, v), 1.27, BRASS, 8)
                q.tube((u, 3, v), (u, 3.56, v), 1.87, IVORY, 8)
    for x in (-200, 200):
        for s in BOTH:
            for z in (1118, 1150, 1376, 1634, 1685, 1721):
                u = x+17*s
                q.box(u, .6, z, 2.2, 1.2, 9, NAVY)
                q.box(u, 1.32, z, 2.4, .32, 9.2, GOLD)
                for t in BOTH:
                    q.box(u, 1.46, z+2.8*t, 2.22, .37, 1.56, IVORY)
    for x, z, n in ((-923, 1124, 12), (466, 1119, 12), (-725, 1932, 6),
                    (455, 1935, 13), (-1390, 1913, 7), (-1933, 1927, 5)):
        for i in range(n):
            u = x+37*i
            q.box(u, 1, z, 8, 2, 4.8, STEEL)
            q.box(u, 2.2, z, 8.3, .59, 5, GOLD)
            if i%4 == 0:
                q.box(u, 7, z, .86, 11, .86, NAVY)
                q.box(u, 12, z, 6, .75, .9, BRASS)
                for s in BOTH:
                    q.box(u+2*s, 12.6, z, 1.4, 1.3, 1.6, LAMP, 'lamp')


def _districts(q):
    yield _terminus, q.at(200, 1530), ()
    yield _crescent, q, ()
    for s in BOTH:
        yield _platform, q.at(200+104*s, 1320), (s,)
    yield _signals, q.at(92, 1840), ('yard', 4)
    yield _parcels, q.at(324, 1842), ('Royal',)
    yield _roundhouse, q.at(700, 1224), ()
    yield _ferry, q.at(715, 1480), ()
    yield _linkspan, q.at(510, 1480), ()
    yield _lifts, q.at(697, 1700), ()
    yield _barn, q.at(692, 1876), ()
    yield _exchange, q.at(-200, 1192), ()
    yield _boilers, q.at(-666, 1228), ()
    yield _inspection, q.at(-589, 1745), ()
    yield _hoppers, q.at(-945, 1728), ()
    yield _water_stop, q.at(-88, 1720), ()
    yield _signals, q.at(-324, 1844, 1), ('point', 2)
    yield _upper, q.at(-1572, 1218), ()
    yield _incline, q.at(-1572, 1510), ()
    yield _lower, q.at(-1572, 1848), ()
    yield _quarry, q.at(-1860, 1330), ()
    yield _derrick, q.at(-1841, 1770), ()
    yield _junction, q.at(-1254, 1190), ()
    yield _timber, q.at(-1260, 1735), ()


def lines(q):
    for builder, frame, args in _districts(Frame(None, q.k, q.x, q.z)):
        yield from builder(frame, *args)


def build(q, seed):
    _land(q)
    for builder, frame, args in _districts(q):
        builder(frame, *args)
    _waterfront(q, seed)
    _sidings(q)
