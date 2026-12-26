"""Drydock. Working graving dock, heavy repair yard and launch island.

Local coordinates in metres. The north entrance faces the Estuary. Water,
road links, pad and cameras are supplied by the host layout.
"""
from math import cos, sin, tau, ceil
from random import Random

from estuary import (Frame, Line, NAVY, OCHRE, CHALK, COPPER, ALLOY, SLATE,
                     RUBY, FOAM, WAVE, _windows)
from estuary_port import _boat, _cab, _cargo, _forklift, _reel


# Royal blue above the boot stripe and oxide primer below the waterline.
BLUE, OXIDE, VERMILION, DEEP = '243e57', 'a53c30', 'ed5627', '1c2c37'


def lines(q):
    """Four stations per line. The last pair locates an overhead obstruction."""
    # Axis, transverse coordinate, elevation, four stations, radius, obstruction.
    lanes = (
        ('Propeller run', 'z', 200, 6.5, (980, 793, 709, 560), 5.5, 750, 21),
        ('Transfer road', 'z', -200, 6.5, (560, 706, 785, 980), 5.5, 746, 18),
        ('Pilot channel', 'z', 0, 6.5, (567, 825, 892, 987), 5.5, 860, 19),
        ('Pipe bridge', 'x', 860, 22, (-152, -73, 73, 149), 3., 0, 31),
        ('Shift change', 'x', 746, 20.6, (-355, -305, -98, -46), 2.8, -200, 29),
        ('Keel blocks', 'z', 365, 3.7, (611, 655, 907, 963), 2.9, 795, 10),
        ('Cargo hold', 'z', 365, 17, (609, 663, 897, 958), 3.7, 780, 30),
        ('Fore hatch', 'x', 722, 17, (285, 321, 409, 445), 3., 365, 30),
        ('Engine room', 'x', 826, 17, (280, 324, 412, 488), 3., 365, 30),
        ('Promenade', 'z', 365, 34.5, (755, 808, 878, 944), 3.4, 846, 45),
        ('Sky crane', 'x', 750, 88, (112, 162, 478, 528), 3., 365, 98),
        ('Diving bell', 'z', 402, 5.6, (612, 660, 904, 960), 2.4, 764, 17),
        ('Wheel trucks', 'z', 264, 5.4, (620, 713, 787, 893), 3., 750, 17),
        ('Plate yard', 'z', 92, 6., (602, 638, 714, 786), 3.1, 677, 16),
        ('Shear line', 'x', 677, 5.5, (25, 55, 129, 166), 2.4, 92, 16),
        ('Forge track', 'z', -410, 7., (603, 641, 777, 842), 3.2, 686, 20),
        ('Casting aisle', 'x', 699, 7., (-534, -503, -322, -269), 3., -410, 21),
        ('Flux recovery', 'z', -341, 14., (601, 640, 773, 816), 2.8, 669, 28),
        ('Test shaft', 'x', 873, 17., (-529, -488, -310, -259), 3.3, -429, 30),
        ('Inspection pit', 'z', -396, 4., (805, 844, 903, 951), 2.1, 873, 18),
        ('Steam gallery', 'x', 926, 34., (-529, -483, -320, -273), 2.6, -396, 45),
        ('Tank farm', 'z', -78, 5., (602, 644, 794, 835), 2.4, 676, 15),
        ('Intake', 'x', 676, 5., (-167, -130, -48, -18), 2., -78, 15),
        ('Pump room', 'z', -117, 5., (779, 836, 918, 969), 2.5, 900, 16),
        ('Skeleton bow', 'z', 787, 11., (607, 674, 842, 882), 3.6, 728, 26),
        ('Bulkhead', 'x', 768, 11., (662, 734, 840, 905), 3.4, 787, 26),
        ('Boat hoist', 'z', 886, 5., (635, 701, 834, 895), 2.8, 724, 15),
        ('Sheerlegs', 'z', 664, 8., (608, 661, 800, 864), 3.4, 686, 19),
        ('Rigging loft', 'x', 910, 7., (618, 678, 898, 956), 3., 787, 18),
        ('Crows nest', 'x', 686, 37., (610, 642, 700, 742), 2.2, 664, 46),
    )
    for name, axis, v, y, stations, radius, at, top in lanes:
        def point(s, h):
            return q.p(s, h, v) if axis == 'x' else q.p(v, h, s)
        yield Line('Drydock '+name, tuple(point(s, y) for s in stations), radius,
                   (point(at, y), point(at, top)))


def _apron(q):
    """Tiles with no internal walls. The two finger piers enclose open water."""
    lots = ((-531, -273, 616, 959), (-273, -157, 600, 975),
            (-157, -29, 619, 951), (29, 149, 614, 894),
            (149, 247, 600, 975), (247, 494, 621, 946),
            (494, 530, 676, 833), (621, 717, 630, 939),
            (717, 854, 856, 939), (854, 947, 669, 939))
    xs = sorted({v for lot in lots for v in lot[:2]})
    zs = sorted({v for lot in lots for v in lot[2:]})
    for left, right, front, back in lots:
        nx, nz = ceil((right-left)/60), ceil((back-front)/60)
        w, d = (right-left)/nx, (back-front)/nz
        for i in range(nx):
            for j in range(nz):
                q.stripe(left+(i+.5)*w, front+(j+.5)*d, w, d, 'b9ab94', 0, 'asphalt', True)
        # Trace external edges clockwise. Leave the two road abutments open.
        for x, side in ((left, -1), (right, 1)):
            for a, b in zip(zs, zs[1:]):
                if front <= a and b <= back and not any(
                        l < x+.1*side < r and f <= a and b <= t for l, r, f, t in lots):
                    _wall(q, x, b if side > 0 else a, x, a if side > 0 else b)
        for z, side in ((front, -1), (back, 1)):
            for a, b in zip(xs, xs[1:]):
                if not (left <= a < b <= right):
                    continue
                if z == 600:
                    mid = 200 if a > 0 else -200
                    _wall(q, mid-13, z, a, z)
                    _wall(q, b, z, mid+13, z)
                else:
                    _wall(q, a if side > 0 else b, z, b if side > 0 else a, z)


def _wall(f, x, z, u, v):
    """From coping to below tide, broken into leaves for spatial culling."""
    n = ceil((abs(x-u)+abs(z-v))/60)
    for j in range(n):
        a, b = x+(u-x)*j/n, z+(v-z)*j/n
        c, d = x+(u-x)*(j+1)/n, z+(v-z)*(j+1)/n
        f.s.face([f.p(a, -2.6, b), f.p(c, -2.6, d), f.p(c, 0, d), f.p(a, 0, b)],
                 'paint', SLATE)


def _truss(f, a, b, y, z, h, n, tone, width=.65):
    """A Warren girder with separate upper and lower chords."""
    step = (b-a)/n
    f.box((a+b)*.5, y, z, b-a+.24, width*1.52, width*1.72, tone)
    f.box((a+b)*.5, y+h, z, b-a+.24, width*1.52, width*1.72, tone)
    for j in range(n):
        low, high = (y, y+h) if j%2 else (y+h, y)
        f.beam((a+step*j, low, z), (a+step*(j+1), high, z), width, tone)


def _stairs(f, x, z, steps, width, rise, run, color):
    for j in range(steps):
        height = rise*(j+1)
        f.box(x, height*.5, z+run*j, width, height, abs(run), color if j%2 else SLATE)


def _gallery(f, half, bottom, h, tone, panels, tube=False):
    """Through-gallery spanning X. The two sides remain separated by 11 m."""
    f.box(0, bottom, 0, half*2, 1.7, 13.46, SLATE)
    f.box(0, bottom+h, 0, half*2, 1.42, 13.2, CHALK)
    for s in (-1, 1):
        _truss(f, -half, half, bottom+.35, 6*s, h-.35, panels, tone, .82)
        f.box(0, bottom+1.22, 6*s, half*2, .52, 1.4, FOAM)
        if tube:
            f.box(0, bottom+.7*h, 6.71*s, half*2, h*.58, .33, NAVY)
            _windows(f, 0, bottom+.7*h, 6.93*s, half*2, h*.42, s, panels*2)
        else:
            f.tube((-half, bottom+3, 6*s), (half, bottom+3, 6*s), .83, CHALK, 8)
        for j in range(0, panels+1, 2):
            f.box(-half+j*2*half/panels, bottom+.5*h, 6*s, .87, h, 1.06, tone)


def _crossings(q):
    for x, z, half, floor, h, tone, posts, name in (
            (0, 860, 75, 16.4, 11.4, VERMILION, (-60, -34, 34, 60), 'PILOT CUT'),
            (-202, 746, 104, 15.1, 11.8, CHALK, (-97, -50, 50, 97), 'SHIFT  03')):
        f = q.at(x, z)
        _gallery(f, half, floor, h, tone, 20, x < 0)
        for u in posts:
            for s in (-1, 1):
                f.box(u, floor*.5, 5*s, 2.8, floor, 3.2, SLATE)
                f.box(u, 1.7, 5*s, 4., 3.4, 4.2, tone)
                for a in (-1, 1):
                    f.beam((u, floor-6, 5*s), (u+6*a, floor-.6, 5*s), 1.35, tone)
                f.box(u, floor+.36, 6.55*s, 4, 1.06, 1, NAVY)
        for s in (-1, 1):
            f.box(0, floor+.24, 6.84*s, 24, 2.62, .84, NAVY)
            f.sign(0, floor+.24, 7.32*s, name, 1.72, s)


def _propeller(f, height, radius, blades):
    """Broad, swept bronze blades with a different pitch at the root and tip."""
    outline = ((.12, -.08), (.31, -.18), (.62, -.17), (.86, -.04),
               (.97, .17), (.91, .32), (.75, .39), (.52, .28), (.26, .14))
    for blade in range(blades):
        theta = blade*tau/blades+.21
        c, s = cos(theta), sin(theta)

        def vertex(r, u, side):
            return f.p(radius*(r*c-u*s), height+radius*(r*s+u*c),
                       radius*(u*.28+(1.2-r)*side*.068))
        fore = [vertex(r, u, -1) for r, u in outline]
        aft = [vertex(r, u, 1) for r, u in outline]
        for j in range(len(fore)):
            f.s.face([fore[j], fore[j-1], vertex(.57, .06, -1)], 'paint', 'f5ac42')
            f.s.face([aft[j-1], aft[j], vertex(.57, .06, 1)], 'paint', 'e19034')
            f.s.face([fore[j-1], fore[j], aft[j], aft[j-1]], 'paint', '9e5226')
    for s in (-1, 1):
        f.tube((0, height, s*.05), (0, height, s*3), radius*.26, OCHRE, 16, radius*.22)
        f.tube((0, height, s*3), (0, height, s*4), radius*.19, ALLOY, 16, radius*.15)


def _cradle(f):
    # The pilot looks through the three heavy lifting members northbound.
    _propeller(f, 32, 14.35, 5)
    f.tube((0, 32, -28), (0, 32, 28), 1.83, SLATE, 16)
    for z in (-32, 0, 32):
        f.box(0, 16.5, z, 35, 2, 2.25, VERMILION)
        for s in (-1, 1):
            f.box(12*s, 16.24, z, 4.48, 1.24, 2.36, CHALK)
    for s in (-1, 1):
        _truss(f.at(16*s, 0, 1), -32, 32, 16.46, 0, 4, 12, RUBY)
        f.box(0, 16.62, 33.19*s, 18, 2.82, .18, DEEP)
        f.sign(0, 16.63, 33.32*s, 'DRYDOCK', 1.87, s)
        f.tube((0, 32, 23*s), (0, 32, 26*s), 3.35, ALLOY, 12)
        f.tube((0, 32, 26*s), (0, 32, 27*s), 3.73, RUBY, 16)
        f.box(0, 16.9, 24.5*s, 33, 1.56, 1.97, NAVY)
        f.box(0, 29, 24.5*s, 9.8, 1.72, 3.77, NAVY)
        for t in (-1, 1):
            f.beam((11*t, 17, 24.5*s), (2*t, 29, 24.5*s), 1.18, COPPER)
            f.beam((15*t, 20, 30*s), (12*t, 55, 4*s), .41, DEEP)
            f.box(15*t, 20, 30*s, 3.16, 2.86, 3.68, OCHRE)
            f.box(12*t, 68, 4*s, .47, 27.7, .47, DEEP)
        f.box(0, 54.9, 4*s, 29, 2.8, 2.9, CHALK)
        f.box(0, 55.54, 5.45*s, 20, .73, .32, RUBY)
    f.box(0, 81, 0, 30, 3.46, 19, RUBY)
    _cab(f, 11, 76.24, 6, 8.72, 6.1, 7.46, OCHRE)


def _gantry(q):
    """Asymmetric full-width shipyard crane, repair trolley parked on the jib."""
    f = q.at(365, 750)
    for x, col in ((-101, VERMILION), (100, RUBY)):
        for t in (-1, 1):
            u = x+7.1*t
            f.box(u, .23, 0, 1.14, .46, 205, SLATE)
            f.box(u, .48, 0, .76, .15, 205, ALLOY)
            f.box(u, 13.5, 0, 2.34, 2.4, 68, col)
            for s in (-1, 1):
                z = s*30
                for j in (-4, 0, 4):
                    f.tube((u-1.56, 2.45, z+j), (u+1.56, 2.45, z+j), 1.9, DEEP, 12)
                    f.tube((u-1.71, 2.45, z+j), (u+1.71, 2.45, z+j), 1.12, ALLOY, 8)
                f.box(u, 4.5, z, 3.71, 2.84, 16, NAVY)
                f.box(u, 6.31, z, 4, .94, 16.42, OCHRE)
                f.beam((u, 6.6, z), (x+2.36*t, 82, s*6.6), 4.5, col, depth=5.34)
                f.beam((u, 17, s*27), (x+2*t, 61, -s*12.6), 1.23, CHALK)
                f.box(u, 9.6, 29*s, 5.13, 1.22, 6.05, CHALK)
        for z in (-26, 0, 26):
            f.box(x, 13.5, z, 16, 2.56, 3.28, NAVY)
        for s in (-1, 1):
            f.beam((x, 59, 13*s), (x-28, 82, 7*s), 2.7, col)
            f.beam((x, 63, 12*s), (x+18, 82, 7*s), 2.7, col)
            f.box(x, 81, s*6.6, 14, 4, 5.66, DEEP)
    f.box(-45, 82.5, 0, 340, 2.3, 17, NAVY)
    f.box(-45, 94, 0, 340, 2., 17, VERMILION)
    for s in (-1, 1):
        _truss(f, -215, 125, 83.1, 7.4*s, 10.8, 34, VERMILION, 1.53)
        f.box(-45, 92.38, s*8.55, 340, 1.2, .62, CHALK)
        f.box(-4, 88, s*8.83, 71, 10.1, 1.53, RUBY)
        f.sign(-4, 88, s*9.68, 'SLIP  04', 6, s)
    for x in (-206, 114):
        _cab(f, x, 99, 0, 15.82, 8, 13.8, CHALK)
        f.box(x, 107, 0, 1, 9.4, 1, NAVY)
        f.box(x, 111.7, 0, 2., 1.6, 2., RUBY)
    _cradle(q.at(200, 750))


# Transverse half-breadths. Each ring is a real bulkhead supporting both skins.
_FRAMES = ((-115, 10), (-104, 16), (-89, 22), (-70, 26), (-46, 29),
           (-28, 30), (-9, 30), (15, 30), (34, 29), (58, 28),
           (74, 27), (92, 25), (106, 21), (115, 17))


def _liner(f):
    """Open fore and aft facing cuts plus two lateral hatchways in the hold."""
    shell = ((8, .57, OXIDE), (10, .82, RUBY), (12, .94, COPPER),
             (13, .97, OXIDE), (23, 1., BLUE), (26, 1., FOAM), (28, 1., BLUE))
    for (a, w), (b, u) in zip(_FRAMES, _FRAMES[1:]):
        for y, scale, col in ((8, .57, DEEP), (10, .81, SLATE), (28, 1., ALLOY)):
            points = [f.p(-w*scale, y, a), f.p(w*scale, y, a),
                      f.p(u*scale, y, b), f.p(-u*scale, y, b)]
            f.s.face(points if y == 8 else points[::-1], 'paint', col)
            if y == 28:
                # Give the deck an underside visible from inside the hold.
                f.s.face([(x, 27.64, z) for x, _, z in points], 'paint', BLUE)
        for s in (-1, 1):
            for (y, r, _), (h, k, color) in zip(shell, shell[1:]):
                if a in (-70, 34) and y == 13:
                    continue
                for inward in (False, True):
                    gap = .28 if inward else 0
                    p = [f.p((w*r-gap)*s, y, a), f.p((w*k-gap)*s, h, a),
                         f.p((u*k-gap)*s, h, b), f.p((u*r-gap)*s, y, b)]
                    if (s < 0) != inward:
                        p.reverse()
                    f.s.face(p, 'paint', ALLOY if inward else color)
            f.beam((w*s, 29.53, a), (u*s, 29.53, b), .26, FOAM)
            for j in range(4):
                t = (j+.5)*.25
                z, x = a+t*(b-a), s*(w+t*(u-w))
                f.box(.995*x, 28.71, z, .32, 1.68, .32, SLATE)
                if a not in (-70, 34):
                    f.box(x, 24.53, z, .47, .95, 1.6, DEEP)
    for j, (z, width) in enumerate(_FRAMES):
        f.box(0, 26.4, z, 2*width+.64, 2.93, 1.13, NAVY)
        f.box(0, 25, z, 14.48, .34, 1.22, OCHRE)
        for s in (-1, 1):
            f.beam((s*width*.56, 8.6, z), (s*width*.95, 12.8, z), .87, RUBY)
            f.beam((s*width*.95, 12.8, z), (s*width, 27, z), .78, SLATE)
            f.beam((s*(width-.84), 19, z), (s*(width-5.2), 25.45, z), .77, ALLOY)
            if 1 <= j <= 12:
                f.box(s*7.7, 1.5, z, 4.9, 3, 5.3, SLATE)
                f.box(s*7.7, 4.9, z, 3.5, 3.8, 4.65, RUBY)
                f.box(s*7.7, 7.4, z, 4.28, 1.2, 4.92, CHALK)
            if j in (4, 5, 6, 7, 8, 10):
                f.box(s*14.1, 12.47, z+2, 8, 4.94, 3.3, (COPPER, CHALK, SLATE)[j%3], 'clad')
    for s, width in ((-1, 10), (1, 17)):
        f.box(0, 9, s*115, width*1.42, 2., .45, OXIDE)
        f.box(0, 26.89, s*115.62, width*1.96, 2.32, .27, BLUE)
        f.box(0, 26.74, s*115.83, 12.6, 1.77, .22, CHALK)
        f.sign(0, 26.74, s*115.98, 'MERIDIAN', 1.25, s, NAVY)
    # Raised foredeck and short bow beyond the forward section cut.
    for side in (-1, 1):
        a, b = f.p(side*10, 28, -115), f.p(0, 32, -132)
        p = [a, b, f.p(0, 28, -115)]
        f.s.face(p if side > 0 else p[::-1], 'paint', CHALK)
        p = [a, f.p(side*9, 24, -115), b]
        f.s.face(p if side > 0 else p[::-1], 'paint', BLUE)
        f.beam((side*10, 28.5, -115), (0, 32.46, -132), .73, RUBY)
        f.tube((side*11, 28, -91), (side*11, 33, -91), 2.46, SLATE, 10)
        f.tube((side*11, 33, -91), (side*11, 33.6, -91), 3.03, CHALK, 10)
        for z in (-46, -4):
            f.box(side*11.4, 29.44, z, 11, 2.88, 27, BLUE)
            f.box(side*11.4, 31.14, z, 11.5, .52, 27.5, CHALK)
            for j in (-10, -5, 0, 5, 10):
                f.box(side*11.4, 31.58, z+j, 11.25, .36, .32, SLATE)
    _bridge_house(f.at(0, 66))


def _bridge_house(f):
    """Split accommodation, life rafts, wheelhouse, funnels and radar."""
    for s in (-1, 1):
        x = s*12
        f.box(x, 34.68, 0, 10, 13.36, 57, CHALK, 'clad')
        for z in (-26, 26):
            f.box(x, 35.67, z, 10.5, 11, 1.2, COPPER)
            _windows(f, x, 37, 28.54*(1 if z > 0 else -1), 8.32,
                     1.6, 1 if z > 0 else -1, 4, NAVY)
        for y in (32, 37):
            for side in (-1, 1):
                room = f.at(x, 0, 1)
                _windows(room, 0, y, 5.04*side, 55, 2.57, side, 16, BLUE)
                f.box(x+side*5.26, y-1.92, 0, .76, .41, 56.7, SLATE)
        for z in (-17, 10):
            launch = f.at(s*21.2, z)
            _boat(launch, 30.4, VERMILION)
            for v in (-5, 5):
                launch.box(0, 29.2, v, 6.7, 2.4, 1.23, SLATE)
                launch.beam((-3.8*s, 33, v), (-1*s, 40, v), .66, OCHRE)
                launch.beam((-1*s, 40, v), (1.53*s, 40, v), .7, OCHRE)
                launch.box(0, 36.62, v, .16, 6.5, .16, NAVY)
    f.box(0, 41.9, 0, 37, 1.11, 59, NAVY)
    f.box(0, 42.81, -18, 41, .71, 20, FOAM)
    _cab(f, 0, 46.82, -19, 39.5, 7.33, 15, CHALK)
    # Paired raked exhaust stacks and their caps.
    for s in (-1, 1):
        for start, end, r, col in ((0, 10, 6.2, RUBY), (10, 13, 6.22, FOAM),
                                   (13, 18, 6.28, DEEP)):
            f.tube((s*8, 42.4+start, 12+start*.28), (s*8, 42.4+end, 12+end*.28), r, col, 14)
    f.tube((0, 50.72, -19), (0, 68, -19), 1.16, SLATE, 10, .42)
    for j in range(3):
        f.box(0, 55+j*5, -19, 19-j*4, .84, 1.7, FOAM)
        for s in (-1, 1):
            f.box((9-j*2)*s, 56+j*5, -19, .74, 1.5, .74, RUBY)


def _graving_dock(q):
    """Raised watertight basin. The dock stays dry above the global tide."""
    f = q.at(365, 780)
    for s in (-1, 1):
        for j in range(3):
            h = 2.25*(j+1)
            f.box((46+4.6*j)*s, h*.5, 0, 4.6, h, 286, SLATE if j%2 else ALLOY)
        f.box(56*s, 7.08, 0, 1.72, .66, 285, OCHRE)
        for z in range(-132, 133, 24):
            f.box(49*s, 5.4, z, 2.67, 1.8, 4.31, DEEP)
            f.box(49*s, 6.55, z, 2.76, .5, 4.42, CHALK)
        for z in (-143, 143):
            f.box(22*s, 4.08, z, 21, 8.16, 3.14, RUBY)
            f.box(48*s, 4.14, z, 9.46, 8.28, 3.46, RUBY)
            f.box(11.5*s, 6.57, z, 2.12, 13.14, 4.48, NAVY)
            f.box(11.5*s, 13.38, z, 2.26, .52, 4.66, CHALK)
        for z in (-40, -16, 25):
            _truss(f, 23*s if s > 0 else -54, 54 if s > 0 else -23,
                   14.56, z, 3.9, 7, COPPER)
            f.box(38.5*s, 14.2, z, 31.5, .67, 4.4, SLATE)
            f.box(49*s, 9.27, z, 2.17, 9.54, 3.5, OCHRE)
            f.box(27*s, 12, z, 1.53, 4, 2.83, NAVY)
    for z in (-143, 143):
        f.box(0, 11.68, z, 21.3, 1.95, 3, RUBY)
        f.box(0, 11.06, z, 20.8, .31, 3.2, CHALK)
    _liner(f)


def _stack(f, x, z, h, r):
    """Tall kiln flues with a dark throat and broad visibility bands."""
    f.tube((x, 0, z), (x, h-13, z), r, OXIDE, 12, r*.73, 'brick')
    for y, col in ((13, CHALK), (9, RUBY), (5, FOAM)):
        f.tube((x, h-y, z), (x, h-y+4, z), r*.73, col, 12)
    f.tube((x, h-1, z), (x, h, z), r*.86, SLATE, 12)
    f.tube((x, h, z), (x, h+.1, z), r*.66, DEEP, 12)


def _plate_yard(q):
    """Electromagnet hangs over the handling line beside two roller beds."""
    f = q.at(92, 677)
    for s in (-1, 1):
        f.box(21*s, 1, 0, 4.8, 2, 76, SLATE)
        for z in (-33, -14, 14, 33):
            f.box(21*s, 10, z, 2.9, 19, 3.68, BLUE)
            f.box(21*s, 4, z, 3.53, 4, 4, VERMILION)
            f.beam((21*s, 10, z), (13*s, 19, z), 1.27, OCHRE)
            if s == 1:
                _truss(f, -22, 22, 19.6, z, 5.2, 7, BLUE)
        f.box(21*s, 24.65, 0, 2.75, 2., 71, CHALK)
        f.box(18*s, 16.62, 0, 2.68, 2.2, 69, VERMILION)
        for z in (14, 28):
            f.box(s*12.15, .73, z, 8.84, 1.46, 1.33, RUBY)
        for j in range(4):
            x = (9+j*2.1)*s
            f.tube((x, 2.2, 13), (x, 2.2, 29), 1., SLATE, 8)
        for z in (-25, -17):
            for j in range(5):
                f.box(12*s, .4+.8*j, z, 14, .77, 6.4, ALLOY if j%2 else NAVY)
        for z in (-5.5, 5.5):
            f.box(s*6, 18.55, z, .33, 6.84, .38, DEEP)
    f.box(0, 22, 0, 41, 3.26, 14, RUBY)
    f.tube((0, 12.72, 0), (0, 15.26, 0), 9, OCHRE, 16)
    f.tube((0, 11.25, 0), (0, 12.72, 0), 8.5, DEEP, 16)
    _cab(f, -20, 22.65, -2, 7.7, 6.2, 10, COPPER)
    # Bent plate stock, ordered from a flat sheet to a hard chine.
    for j in range(4):
        b = f.at((-42, -21, 21, 42)[j], 97)
        b.box(0, 1, 0, 15, 2, 25, SLATE)
        for s in (-1, 1):
            b.beam((0, 2.05, 0), (s*(9.4-j*1.2), 3+j*2.8, 0), 23.8, OXIDE, depth=.94)
    _forklift(f.at(34, 54, 2), OCHRE, 1.1)


def _forge(q):
    """Sawtooth plate mill. A travelling ladle runs perpendicular to the rails."""
    f = q.at(-410, 699)
    for x in (-78, -29, 33, 97):
        if x == 97:
            f.box(x, 22.5, -11, 2.12, 2.87, 98, OXIDE)
            f.box(x, 22.5, 68, 2.12, 2.87, 24, OXIDE)
        else:
            f.box(x, 22.5, 10, 2.12, 2.87, 140, OXIDE)
        for z in (-51, -20, 17, 48, 71):
            if x == 97 and z == 48:
                continue
            f.box(x, 11, z, 1.94, 22, 2.5, NAVY)
            f.box(x, 2.8, z, 3.77, 5.6, 4.73, COPPER)
            f.beam((x, 15, z), (x, 22, z-6), 1.2, CHALK)
    for j in range(5):
        z = -60+27.5*j
        f.beam((9, 24, z), (9, 32, z+26.5), 178, (BLUE, SLATE)[j%2], depth=1.13)
        f.box(9, 28.21, z+26.5, 178, 8.81, 1.07, OXIDE)
        _windows(f, 9, 28.48, z+27.09, 176, 5.68, 1, 36, CHALK)
        for x in (-79, 97):
            _truss(f.at(x, z, 1), 0, 26.5, 24, 0, 5.4, 5, RUBY)
            f.beam((x, 24, z), (x, 32, z+26.5), 1.65, CHALK)
        for x in (-75, -24, 35, 91):
            f.box(x, 31, z+20, 7, 3, 6, NAVY)
            f.box(x, 33, z+20, 8.5, 1, 7.46, ALLOY)
    # Chimneys run through the sawtooth slopes. The aprons below stay clear.
    for x, z, h in ((-57, -43, 67), (-42, -43, 83), (-58, 45, 56)):
        _stack(f, x, z, h, 5.3)
        f.box(x, 7.5, z, 14.5, 15, 17, SLATE, 'brick')
        f.box(x, 14.8, z, 16, .78, 18, CHALK)
    for x in (-52, 1, 68):
        for s in (-1, 1):
            f.box(x+4*s, .17, 5, .48, .34, 169, SLATE)
            f.box(x+4*s, .44, 5, .24, .2, 169, ALLOY)
        for j in range(24):
            f.box(x, .079, -77+j*7, 11, .158, .66, DEEP)
    for s in (-1, 1):
        f.box(0, 21.68, -6.5+9*s, 140, 2.21, 3.12, VERMILION)
        f.box(9*s, 19.5, -6.5, 1.38, 3.7, 17.84, NAVY)
    f.tube((0, 15.82, -6.5), (0, 19.3, -6.5), 9.6, SLATE, 16, 11.51)
    f.tube((0, 18.3, -6.5), (0, 19.4, -6.5), 11.72, OCHRE, 16)
    _cab(f, -17, 18.8, -4, 8, 4.4, 10, RUBY)
    for x in (51, 83):
        for z in (-36, 29, 57):
            f.box(x, 4.77, z, 12, 9.54, 17, BLUE, 'clad')
            f.box(x, 9.86, z, 12.8, .64, 17.7, VERMILION)
            for s in (-1, 1):
                _windows(f, x, 7, z+8.54*s, 10, 2.9, s, 4)
    # Loaded and empty ladle cars parked outside both through aisles.
    for x, z in ((-52, 69), (68, -27), (68, 49)):
        f.box(x, 2, z, 10.7, 2.48, 21, OXIDE)
        for s in (-1, 1):
            f.tube((x, 3.24, z+5*s), (x, 8, z+5*s), 3.83, SLATE, 10, 4.89)
            f.tube((x, 7.85, z+5*s), (x, 8.07, z+5*s), 4.46, DEEP, 10)
            for t in (-1, 1):
                f.tube((x+3.2*t, 1.6, z+7*s), (x+5.6*t, 1.6, z+7*s), 1.29, DEEP, 8)


def _test_rig(q):
    """A hollow turbine casing split into flanges with room to dive between."""
    f = q.at(-396, 873, 1)
    for j, z in enumerate((-77, -54, -25, 13, 33, 65, 87)):
        r = (9, 13, 15, 13, 9, 11, 13)[j]
        color = (COPPER, OXIDE, SLATE)[j%3]
        for s in (-1, 1):
            f.box(s*10, 4.76, z, 5.68, 9.52, 10.43, SLATE)
            f.beam((s*11, 5, z), (r*s, 17, z), 2.36, CHALK, depth=4)
        def ring(k):
            a = k*tau/16
            return r*cos(a), 17+r*sin(a), z
        for n in range(16):
            f.beam(ring(n), ring(n+1), 7.82, color, depth=2.46)
            a, b, _ = ring(n)
            f.tube((a, b, z-4.2), (a, b, z+4.2), .52, CHALK, 6)
    # Cross the low inspection line at the open gap between two flanges.
    f.box(0, 10.5, 0, 28, 2, 13, RUBY)
    for s in (-1, 1):
        f.box(s*13, 5.25, 5, 1.33, 10.5, 2.8, NAVY)
    service = q.at(-396, 926)
    _gallery(service, 84, 28, 11, ALLOY, 16)
    for x in (-77, -30, 48, 77):
        for s in (-1, 1):
            service.box(x, 14, 5*s, 3, 28, 3, RUBY)
            service.beam((x, 16, 5*s), (x+8, 27, 5*s), 1.41, CHALK)
        service.box(x, 3.6, 0, 11, 7.2, 15, SLATE)
        service.box(x, 7.36, 0, 12, .48, 15.88, VERMILION)
    for x in (-52, 16):
        _stack(service, x, 20, 67, 6.57)


def _tank_farm(q):
    """Boiler water storage, intake headers and a twin-cylinder pump station."""
    f = q.at(-78, 676)
    for j, (x, z, h) in enumerate(((-55, -28, 22), (-26, -28, 31), (26, -28, 37),
                                    (-50, 28, 17), (-22, 28, 23), (26, 28, 19))):
        f.tube((x, 0, z), (x, 1.46, z), 12.38, SLATE, 12)
        f.tube((x, 1.46, z), (x, h, z), 11, CHALK if j%3 else ALLOY, 12)
        for y in (6, h-3):
            f.tube((x, y, z), (x, y+1.92, z), 11.1, BLUE, 12)
        f.tube((x, h, z), (x, h+2, z), 11.5, COPPER, 12, 3)
        f.tube((x, h+2, z), (x, h+3.46, z), 3.17, SLATE, 12)
        f.tube((x, 8.2, z), (x, 8.2, z*.48), 1.28, BLUE, 8)
        f.tube((x, 8.2, z*.48), (x, 12.3, z*.48), 1.31, BLUE, 8)
        f.tube((x, 11.8, z*.48), (x, 12, z*.48), 1.97, VERMILION, 8)
    for s in (-1, 1):
        f.tube((-65, 12, s*13.4), (35, 12, s*13.4), 1.31, BLUE, 8)
        f.tube((s*6, 11, -37), (s*6, 11, 128), 1.67, ALLOY, 10)
        for z in (-29, -9, 35, 79, 121):
            f.box(10*s, 5.2, z, 1.94, 10.4, 2.36, NAVY)
            f.box(10*s, 1.61, z, 2.72, 3.22, 3.19, RUBY)
            f.tube((s*6, 11, z-.84), (s*6, 11, z+.84), 2.01, RUBY, 10)
            if s < 0:
                f.box(0, 8.77, z, 22, 1.12, 3.56, SLATE)
    f.tube((-26, 12, 0), (26, 12, 0), 1.24, OCHRE, 10)
    for x in (-26, 26):
        f.tube((x, 12, -13.4), (x, 12, 0), 1.24, OCHRE, 10)
    for u in (-72, 6):
        f.tube((u, 11, 128), (u, 0, 128), 1.68, ALLOY, 10)
    f.tube((-72, 11, 128), (6, 11, 128), 1.67, ALLOY, 10)
    station = q.at(-117, 900)
    for s in (-1, 1):
        x = 18*s
        station.box(x, 6.7, 0, 17, 13.4, 45, OXIDE, 'brick')
        station.box(x, 14.19, 0, 18.3, 1.58, 46.3, FOAM)
        for side in (-1, 1):
            _windows(station, x, 7, 22.54*side, 15, 8, side, 5)
            station.tube((x, 15, side*10), (x, 22, side*10), 6.86, BLUE, 10)
            station.tube((x, 22, side*10), (x, 22.7, side*10), 7.19, CHALK, 10)
            station.box(x, 23.97, side*10, 7.43, 2.54, 5.32, VERMILION)
    station.box(0, 11.06, 0, 21, 1.6, 44, SLATE)
    for z in range(-21, 22, 7):
        station.box(0, 9.79, z, 19.2, 1.05, 1.22, CHALK)
    for x in (-145, -55):
        _reel(q.at(x, 835), OCHRE)


def _ribs(f):
    """An unfinished cargo vessel afloat, with two open launch tunnels."""
    frames = ((-89, 7), (-75, 15), (-59, 24), (-42, 29),
              (-24, 31), (-8, 32), (10, 32), (36, 32), (54, 30), (76, 29))
    for j, (z, w) in enumerate(frames):
        for s in (-1, 1):
            f.beam((w*.57*s, 1.72, z), (w*s, 8.5, z), 1.67, OXIDE)
            f.beam((w*s, 8.5, z), (w*s, 25.5, z), 1.35, VERMILION)
            f.beam((w*s, 15, z), ((w-4)*s, 21, z), 1.03, CHALK)
            f.box(w*s, 25.6, z, 1.93, .84, 2.3, CHALK)
            if j:
                v, u = frames[j-1]
                f.beam((u*s, 25, v), (w*s, 25, z), 1.23, RUBY)
                f.beam((u*s, 19, v), (w*s, 19, z), .95, CHALK)
                if not (v == 10 or j % 3):
                    f.beam((u*s, 19, v), (w*s, 8, z), .94, OXIDE)
        f.box(0, 21, z, 2*w, 1.6, 1.37, OXIDE)
        if j%2:
            f.box(0, 20.25, z, 10, .27, 1.57, CHALK)
    for (z, w), (v, u) in zip(frames, frames[1:]):
        for s in (-1, 1):
            p = [f.p(w*.6*s, -3, z), f.p(w*.93*s, 3.6, z),
                 f.p(u*.93*s, 3.6, v), f.p(u*.6*s, -3, v)]
            f.s.face(p if s > 0 else p[::-1], 'paint', RUBY)
            f.beam((w*.91*s, 3.58, z), (u*.91*s, 3.58, v), 1.04, COPPER)
        deck = [f.p(-w*.93, 3.6, z), f.p(w*.93, 3.6, z),
                f.p(u*.93, 3.6, v), f.p(-u*.93, 3.6, v)]
        f.s.face(deck[::-1], 'paint', ALLOY)
        f.s.face([(x, 3.26, z) for x, _, z in deck], 'paint', OXIDE)
    for z, w in (frames[0], frames[-1]):
        cap = [f.p(-w*.6, -3, z), f.p(w*.6, -3, z),
               f.p(w*.93, 3.6, z), f.p(-w*.93, 3.6, z)]
        f.s.face(cap if z > 0 else cap[::-1], 'paint', OXIDE)
    # A lifting frame halfway down the ribs and one at the beam hatch.
    for z in (-17, 23):
        _truss(f, -32, 32, 19.54, z, 4.8, 12, RUBY, .92)
        for s in (-1, 1):
            f.box(s*30, 23.74, z, 4.21, 3.8, 4.68, BLUE)
    # The hull tapers toward the bow. Set each roller inside the deck edge
    # and seat the other end of its line in the centre of the quay bollard.
    for s, shore in ((-1, -72), (1, 69)):
        for z, offset in ((-49, 23), (62, 25)):
            x = s*offset
            f.box(x, 3.92, z, 2.38, .64, 3.22, NAVY)
            for side in (-1, 1):
                f.box(x, 5.22, z+1.1*side, 1.42, 2.06, .64, NAVY)
            f.tube((x, 5.54, z-1.12), (x, 5.54, z+1.12), .61, OCHRE, 10)
            f.box(x, 6.44, z, 1.82, .47, 3.02, CHALK)
            f.beam((x, 5.54, z), (shore, 1.76, z+12), .47, DEEP)
            f.box(shore, .96, z+12, 3.79, 1.92, 3.41, OCHRE)
            f.box(shore, 2.1, z+12, 4.26, .41, 3.87, NAVY)


def _sheerlegs(f):
    """A pair of A-frame masts, an observation gallery and a hanging hook."""
    for z, h in ((0, 69), (111, 49)):
        for s in (-1, 1):
            f.box(29*s, 1.88, z, 12.5, 3.76, 25.5, SLATE)
            for t in (-1, 1):
                foot = (29*s, 3.54, z+8.7*t)
                apex = (9*s, h, z+5*t)
                f.beam(foot, apex, 2.83, RUBY)
                f.beam(foot, (23*s, 26, z-7*t), 1.16, CHALK)
                f.beam(apex, (36*s, .67, z+47*t), .42, NAVY)
                f.box(36*s, .78, z+47*t, 6, 1.56, 5.64, SLATE)
            f.box(9*s, h, z, 5, 2.5, 16.04, CHALK)
            f.tube((9*s, h, z-7), (9*s, h, z+7), 3.85, SLATE, 12)
            f.tube((9*s, h, z-7.43), (9*s, h, z+7.43), 2.85, VERMILION, 12)
            target = 45 if z == 0 else 19
            f.beam((9*s, h, z), (4*s, target, z), .64, NAVY)
        f.box(0, h-1, z, 18, 2.12, 6.78, VERMILION)
        f.box(0, target, z, 12, 3.72, 6.43, OCHRE)
        f.box(0, target+.14, z, 12.42, 1.16, 6.79, DEEP)
    _gallery(f, 23, 31.42, 11.4, OCHRE, 7)
    for s in (-1, 1):
        f.beam((s*15, 30.66, 4), (s*8, 17, 0), .58, NAVY)
        f.box(s*8, 16.5, 0, 2.6, 3.9, 4.24, NAVY)
    f.box(0, 16.6, 0, 17, 2.13, 3.53, VERMILION)


def _boat_hoist(f):
    """Rescue launches hung from paired davits, one set of falls still empty."""
    for j, z in enumerate((-44, 0, 44)):
        if j != 1:
            _boat(f.at(0, z), 10.9, VERMILION)
        for s in (-1, 1):
            f.box(10*s, .78, z, 5.2, 1.56, 30, SLATE)
            for t in (-1, 1):
                u = z+5.5*t
                f.box(10*s, 10.8, u, 1.56, 20.4, 2.35, OCHRE)
                f.beam((10*s, 19, u), (2*s, 24, u), 1.42, RUBY)
                f.beam((10*s, 13, u), (5*s, 22, u), .83, CHALK)
                f.box(4.6*s, 17.51, u, .31, 14.33, .42, NAVY)
                if s > 0:
                    f.box(0, 10.41, u, 9.79, .98, 1.86, COPPER)
                    f.box(0, 24, u, 6, 1.66, 2.24, OCHRE)
        _cab(f, 13, 4, z+9, 4, 8, 6, CHALK)
    f.box(0, 9.68, -44, 8, .54, 12, SLATE)


def _island(q):
    _ribs(q.at(787, 745))
    _sheerlegs(q.at(664, 686))
    _boat_hoist(q.at(886, 768))
    # Rigging shop. The long covered aisle is open to the water on all sides.
    f = q.at(787, 910)
    for j in range(5):
        x = 44*j-88
        for s in (-1, 1):
            f.box(x, 8.2, 13*s, 1.68, 16.4, 1.74, BLUE)
            f.box(x, 1.66, 13*s, 2.7, 3.32, 2.83, VERMILION)
            f.beam((x, 9, s*13), (x, 15, s*6), .96, CHALK)
            f.beam((x, 16, s*15), (x, 22, 0), 1.42, BLUE)
        f.box(x, 15.17, 0, 1.6, 1.76, 30, OXIDE)
        if j < 4:
            for s in (-1, 1):
                f.beam((x+22, 16.73, s*15.5), (x+22, 23, 0), 43.88, CHALK, depth=.62)
            _reel(f.at(x+12, -18), OCHRE)
            _reel(f.at(x+20, -18), COPPER)
    for s in (-1, 1):
        _truss(f, -90, 90, 12.56, 14*s, 3.87, 24, VERMILION)
        f.box(0, 11.4, 14*s, 180, .65, 2.33, NAVY)
    # Twin floating docks meet the spare hull at the stern.
    for s in (-1, 1):
        x = 38*s
        f.box(x, -.73, -92, 7, 3.45, 75, OXIDE)
        f.box(x, 1.33, -92, 7.46, .68, 75, ALLOY)
        f.beam((x, .30, -48), (x, 1.85, -62), 4.5, SLATE, depth=.68)
        for z in (-122, -106, -90, -74):
            f.tube((x+3*s, -3, z), (x+3*s, 3.3, z), .68, NAVY, 8)
            f.tube((x+3*s, 3.3, z), (x+3*s, 3.7, z), .75, CHALK, 8)


def _office(f, h, tone):
    """Hose tower, shaded rolling doors and a smaller cantilevered control room."""
    f.box(0, h*.5, 0, 27, h, 29, tone, 'clad')
    f.box(0, h+.43, 0, 28.72, .86, 30.7, SLATE)
    _cab(f, -5, h+4.36, 4, 15, 7., 20, FOAM)
    f.box(9.3, h+2.37, 8, 4.3, 3.02, 8, NAVY)
    for s in (-1, 1):
        f.box(-3, 4.76, 14.61*s, 15, 9.52, .45, SLATE)
        f.box(-3, 9.81, s*16.53, 17, .58, 4.28, VERMILION)
        f.box(9, 2.26, 14.7*s, 3.1, 4.52, .46, NAVY)
        _windows(f, -3, 6.38, 14.87*s, 14.23, 1.13, s, 5, CHALK)
        for y in range(13, h-1, 5):
            _windows(f, 0, y, 14.54*s, 25, 2.74, s, 7, NAVY)
            _windows(f.at(0, 0, 1), 0, y, 13.54*s, 27, 2.74, s, 7, NAVY)
    f.box(-6.4, h+11.43, 4, .48, 7.8, .48, NAVY)
    f.box(-6.4, h+15.21, 4, 2.1, .44, 2.1, OCHRE)


def _floods(f):
    f.box(0, 1.48, 0, 4, 2.96, 4, SLATE)
    f.tube((0, 2.92, 0), (0, 30, 0), 1., BLUE, 8, .46)
    f.box(0, 29.9, 0, 12.5, 5.3, 1.46, NAVY)
    for x in (-4.6, -1.5, 1.5, 4.6):
        for y in (28.7, 31):
            f.box(x, y, .84, 2.46, 1.65, .36, CHALK)


def _fittings(q, seed):
    """Keep variable cargo paint independent of the openings and all solid bounds."""
    rng = Random(seed+90341)
    for x, z, turn, height, tone in (
            (-271, 651, 1, 24, BLUE), (-265, 822, 1, 17, OXIDE),
            (-291, 893, 1, 16, CHALK), (290, 875, 3, 25, BLUE),
            (506, 703, 0, 16, RUBY), (921, 858, 3, 25, BLUE),
            (641, 868, 1, 13, COPPER)):
        _office(q.at(x, z, turn), height, tone)
    for x, z, turn in ((-156, 632, 1), (-233, 779, 3), (234, 812, 1),
                       (137, 724, 3), (478, 866, 3), (868, 688, 3)):
        _floods(q.at(x, z, turn))
    for x, z, turn in ((-449, 807, 0), (-254, 701, 1), (-133, 769, 0),
                       (163, 646, 1), (239, 674, 1), (166, 803, 1),
                       (269, 906, 0), (504, 795, 1), (685, 714, 0), (915, 817, 0)):
        f = q.at(x, z, turn)
        for j in range(3):
            _cargo(f.at(j*2.38, j*3.53), rng.choice((COPPER, BLUE, RUBY, CHALK, WAVE)),
                   (2, 2, 1)[j])
    for x, z, turn in ((-246, 717, 0), (168, 782, 2), (502, 775, 2), (685, 729, 0)):
        _forklift(q.at(x, z, turn), OCHRE, 1.43)
    for road in (-200, 200):
        for s in (-1, 1):
            x = road+16*s
            for z in (624, 661, 695, 799, 832):
                q.box(x, .71, z, 2.64, 1.42, 6.7, SLATE)
                q.box(x, 1.71, z, 2.47, .58, 6.53, FOAM)
                q.box(x, 2.27, z, 2.11, .54, 6.26, VERMILION)
        q.box(road+20, 5, 824, 8.34, 10, 1.44, BLUE)
        q.box(road+20, 10.42, 824, 9.12, .84, 1.95, VERMILION)
        q.sign(road+20, 5.6, 824.78, '04' if road > 0 else '03', 5, 1, CHALK)
    for x, z, turn in ((296.9, 710, 3), (433.1, 674, 1), (296.9, 808, 3),
                       (433.1, 797, 1), (433.1, 898, 1)):
        f = q.at(x, z, turn)
        _stairs(f, 0, 0, 9, 7, .75, 1.27, COPPER)
        for s in (-1, 1):
            f.beam((3.5*s, 2, .1), (3.5*s, 8, 10.26), .24, OCHRE)
            for j in (0, 4, 8):
                f.box(3.5*s, 1.32+.75*j, 1.27*j, .26, 1.4, .26, SLATE)


def build(q: Frame, seed):
    _apron(q)
    _crossings(q)
    _gantry(q)
    _graving_dock(q)
    _plate_yard(q)
    _forge(q)
    _test_rig(q)
    _tank_farm(q)
    _island(q)
    _fittings(q, seed)
