"""Sea gate. A bascule station, pressure galleries and a tidal lock.

Metres, Y up. Build in the western frame. All passages are two way.
"""
from math import cos, pi, sin, tau
from random import Random

from estuary import FOAM, ALLOY, SLATE, NAVY, COPPER, OCHRE, RUBY, TIDE, Line, _surface
from mesh import lerp

AQUA, DEEP, MIST, CONCRETE = '18a9ad', '116375', 'b9e0d8', 'c1bbaa'
SILVER, SUN, INK = 'e2e6d9', 'ffbd43', '183344'
BOTH = (-1, 1)


def lines(q):
    """Stations run along local Z, or along X when transverse."""
    def run(name, lane, y, stations, radius, probe, ceiling, transverse=False):
        def point(t, h=y):
            return q.p(t, h, lane) if transverse else q.p(lane, h, t)
        return Line('Sea '+name, tuple(point(t) for t in stations), radius,
                    (point(probe), point(probe, ceiling)))

    yield run('gate', 200, 6.5, (980, 825, 675, 590), 5.5, 750, 18)
    yield run('penstock', -200, 6.5, (590, 650, 815, 979), 5.5, 703, 21)
    yield run('channel', 0, 7, (586, 622, 666, 811), 5.2, 644, 21)
    yield run('glazing', 200, 27, (848, 781, 719, 650), 4, 750, 37)
    yield run('trunnion', 145, 8, (646, 702, 796, 861), 4, 766, 22)
    yield run('crosshead', 750, 6.5, (90, 126, 274, 310), 4.4, 165, 19, True)
    yield run('header', -200, 30, (600, 682, 778, 835), 4, 703, 43)
    yield run('siphon', 730, 7, (-314, -274, -126, -82), 4.3, -140, 19, True)
    yield run('governor', -256, 7, (608, 668, 792, 850), 3.5, 757, 19)
    yield run('rotor hall', -404, 8, (608, 656, 824, 865), 5, 740, 22)
    yield run('coil loft', -477, 14, (607, 655, 825, 865), 3.7, 740, 23)
    yield run('armature', 740, 7, (-536, -494, -314, -278), 4.2, -445, 22, True)
    yield run('skylight', 703, 29, (-535, -490, -318, -289), 2.9, -380, 43, True)
    for name, x in (('outfall', 344), ('spillway', 404), ('sluice', 464)):
        yield run(name, x, 5.5, (600, 654, 816, 863), 4, 679, 15)
    for name, x in (('overflow', 374), ('tailrace', 434)):
        yield run(name, x, 25, (600, 667, 803, 858), 4, 783, 36)
    yield run('weir', 735, 6, (274, 313, 495, 535), 3.4, 377, 20, True)
    yield run('winches', -416, 5, (838, 877, 943, 981), 3.6, 910, 14)
    yield run('tackle', 910, 5, (-537, -488, -344, -286), 3.2, -462, 15, True)
    yield run('swell', 416, 7, (842, 882, 938, 982), 4.6, 910, 18)
    yield run('hinges', 910, 7, (291, 348, 484, 532), 3.2, 440, 19, True)
    yield run('inlet', -88, 5, (813, 854, 950, 983), 3.4, 900, 15)
    yield run('outlet', 900, 5, (23, 54, 122, 155), 3, 88, 15, True)

    # The two lock leaves part above the channel. A second crossing passes
    # directly below the interconnecting pressure main between surge tanks.
    yield run('lock', 790, 6, (614, 672, 928, 974), 4.8, 690, 18)
    yield run('riser', 790, 34, (672, 760, 840, 941), 4, 800, 47)
    yield run('low tank', 700, 8, (693, 759, 841, 908), 4.5, 800, 20)
    yield run('high tank', 880, 23, (687, 762, 838, 912), 4, 800, 35)
    yield run('turbines', 800, 7, (605, 658, 923, 974), 4.4, 880, 20, True)
    yield run('mitre', 690, 5, (665, 731, 849, 918), 3.3, 741, 15, True)
    yield run('pintle', 910, 5, (668, 731, 849, 924), 3.3, 839, 15, True)
    yield run('screens', 650, 6, (610, 650, 950, 989), 3.8, 690, 20)
    yield run('baffles', 930, 6, (989, 950, 650, 610), 3.8, 910, 20)


def _pier(f, a, b, c, d, *, walls='nesw', color=CONCRETE):
    """Panelled deck and exposed walls only. Neighbouring slabs meet at Y=0."""
    _surface(f, a, b, c, d, 0, 'floor', color)
    corners = ((a, c), (b, c), (b, d), (a, d), (a, c))
    for side, (x, z), (u, v) in zip('nesw', corners, corners[1:]):
        if side in walls:
            f.s.face([f.p(x, 0, z), f.p(u, 0, v), f.p(u, TIDE-.3, v), f.p(x, TIDE-.3, z)],
                     'paint', SLATE)


def _quays(q):
    for side in BOTH:
        def pier(a, b, c, d, walls, color=CONCRETE):
            if side < 0:
                a, b = -b, -a
                walls = walls.translate(str.maketrans('ew', 'we'))
            _pier(q, a, b, c, d, walls=walls, color=color)

        # The straight road apron runs to within 4 m of the back sea wall.
        pier(28, 290, 600, 974, 'nsw')
        pier(290, 522, 626, 838, 'ne', 'a1aeaa')
        for a, b in ((290, 390), (442, 522)):
            pier(a, b, 838, 954, 'es' if a == 290 else 'esw')
        for a, b, c, d in ((290, 290, 600, 626), (290, 290, 954, 974), (442, 390, 838, 838)):
            if side < 0:
                a, b, c, d = -b, -a, d, c
            q.s.face([q.p(a, 0, c), q.p(b, 0, d), q.p(b, TIDE-.3, d), q.p(a, TIDE-.3, c)],
                     'paint', SLATE)
        for z in (618, 677, 746, 819, 898, 959):
            q.box(side*29, .36, z, 2.2, .72, 9, MIST)
            q.box(side*28.9, .81, z, 1.55, .19, 7.5, OCHRE)
    for x in (692, 888):
        _pier(q, x-72, x+72, 627, 967, color='a2aba5')


def _window(f, x, y, z, w, h, depth, panes):
    """Recessed continuous glazing with a deep white parasol."""
    f.box(x, y, z, w, h, depth, DEEP)
    f.box(x, y+h*.5, z, w+2, .75, depth+2, FOAM)
    f.box(x, y-h*.5, z, w+1, .54, depth+1, MIST)
    for side in BOTH:
        for i in range(panes):
            cx = x+(i+.5-panes*.5)*w/panes
            f.box(cx, y, z+side*depth*.5, w/panes-.42, h-.94, .16, '38798a' if i%3 else '508d99',
                  'glass', False)


def _wheel(f, x, y, z, r, color, spokes=6):
    """Open, spoke-braced handwheel in the XY plane."""
    def rim(i):
        return x+r*cos(i*tau/16), y+r*sin(i*tau/16), z
    for i in range(16):
        f.beam(rim(i), rim(i+1), r*.132, color)
    for i in range(spokes):
        a = i*tau/spokes
        f.beam((x, y, z), (x+r*cos(a), y+r*sin(a), z), r*.095, color)
    f.tube((x, y, z-.22*r), (x, y, z+.22*r), .2*r, NAVY, 8)


def _ram(f, a, b, radius):
    for lo, hi, scale, color in ((0, .66, 1, DEEP), (.64, .69, 1.16, SUN),
                                 (.69, .98, .67, SILVER), (.97, 1, 1.2, COPPER)):
        f.tube(lerp(a, b, lo), lerp(a, b, hi), radius*scale, color, 10)


def _bascule(f):
    # Two gauges of pier, load-bearing crossheads and open galleries at grade.
    for side in BOTH:
        for x in (35, 74):
            for z in BOTH:
                u, v = side*x, z*25
                f.box(u, 8.9, v, 10, 17.8, 12, FOAM)
                f.box(u, 1.2, v, 11.3, 2.4, 13.5, SLATE)
                f.box(u, 10, v+z*6.13, 5.2, 12.4, .4, AQUA)
                for y in (5, 8, 11):
                    f.box(u, y, v+z*6.4, 3, .85, .28, MIST)
        f.box(53*side, 16.8, 0, 54, 3.6, 65, AQUA)
        f.box(53*side, 19.2, 0, 55, 1.2, 66, FOAM)
        for s in BOTH:
            f.beam((side*30, 6, s*25), (side*20, 16, s*25), 4, MIST, depth=3)
            f.beam((side*74, 11, s*25), (side*65, 16, s*25), 5, MIST, depth=2)
            f.box(37*side, 28, s*20, 11, 18, 10, DEEP)
            # Offset hinge drums and contrasting hub caps face both approaches.
            for r, end, color in ((9, 27, NAVY), (7.7, 28.6, FOAM), (5.7, 29.5, AQUA),
                                  (2.5, 30.6, SUN)):
                f.tube((side*37, 34, s*(end-3.5)), (side*37, 34, s*end), r, color, 16)
            for i in range(8):
                a = i*tau/8
                x, y = side*37+6.5*cos(a), 34+6.5*sin(a)
                f.tube((x, y, s*28.4), (x, y, s*28.95), .44, SLATE, 6)
            _ram(f, (side*74, 20, s*15), (side*52, 72, s*15), 2.38)
            f.box(side*74, 21, s*15, 7, 4, 8, NAVY)
        # Open truss leaves. The trailing ends support rows of cast ballast.
        def arm(t, rail, z):
            return (37+27*t+rail*(9-5*t))*side, 34+68*t, z
        for z in (-15, 15):
            for rail in (0, 1):
                f.beam(arm(-.18, rail, z), arm(1, rail, z), 3.8, FOAM, depth=2.9)
            for i in range(6):
                f.beam(arm(i/6, i%2, z), arm((i+1)/6, 1-i%2, z), 2, AQUA)
        for i in range(7):
            t = i/6
            f.beam(arm(t, 0, -16.28), arm(t, 0, 16.28), 1.75, MIST)
        f.beam(arm(.99, -.3, -17), arm(.99, -.3, 17), 3.1, SUN)
        for z in (-9, -3, 3, 9):
            f.box(side*36.5, 23, z, 16.2, 5.4, 5.15, COPPER)
        f.box(59*side, 21.8, 0, 16, 4, 19, NAVY)
        _window(f, 59*side, 27, 0, 18, 6.5, 21, 4)
    f.box(0, 16.4, 0, 52, 3.8, 56, NAVY)
    f.box(0, 18.7, 0, 54, 1, 58, MIST)
    f.box(0, 36.4, 0, 69, 3.2, 29, DEEP)
    for s in BOTH:
        f.box(s*32, 36.3, 0, 6.5, 3.7, 37, MIST)
    _window(f, 0, 41.5, 0, 59, 7.3, 25, 12)
    for side in BOTH:
        f.box(0, 16.56, 28.16*side, 45, 3.1, .43, AQUA)
        f.box(0, 36, 14.68*side, 41, 4.8, .55, NAVY)
        f.sign(0, 36, 15.02*side, 'SEA  GATE', 3.1, side)
        for t in BOTH:
            f.box(t*15.9, 16.54, 28.5*side, 6.7, .7, .4, 'adffff', 'lamp', False)
            for i in range(3):
                f.box(t*(23+i*2.45), 36, 14.66*side, 1.4, 2.48, .36, SUN)



def _conduit(f, a, b, r, color):
    f.tube(a, b, r, color, 12)
    for lo, hi, tint in ((.04, .08, NAVY), (.55, .58, MIST), (.90, .96, OCHRE)):
        f.tube(lerp(a, b, lo), lerp(a, b, hi), r*1.13, tint, 12)


def _header(f):
    # Pressure mains dip between the towers. The return lines pass overhead.
    for s in BOTH:
        _conduit(f, (-42, 18, 27*s), (42, 18, 27*s), 3.8, AQUA)
        _conduit(f, (-42, 42, 27*s), (42, 42, 27*s), 3.45, DEEP)
        for side in BOTH:
            u, v = side*42, s*27
            f.box(u, 14, v, 9, 28, 11, MIST)
            f.box(u, 2, v, 11, 4, 13, SLATE)
            f.box(61*side, 15, v, 42, 3.2, 12, DEEP)
            f.box(61*side, 17.1, v, 42.5, 1, 12.5, FOAM)
            f.box(79*side, 7, v, 10, 14, 11, ALLOY)
            f.beam((side*42, 6, v), (side*51, 15, v), 5, SLATE, depth=2)
            f.tube((u, 24, v), (u, 47, v), 6.1, AQUA, 12, 4.4)
            for y in (26, 38, 45):
                f.tube((u, y, v), (u, y+1.3, v), 6, FOAM, 12)
            _conduit(f, (u, 42, v), (side*79, 29, v), 3.35, AQUA)
            f.tube((side*79, 0, v), (side*79, 34.5, v), 6.2, FOAM, 12)
            for y in (12, 30, 34):
                f.tube((side*79, y, v), (side*79, y+1, v), 6.8, DEEP, 12)
            f.tube((side*79, 21, v), (side*79, 21, s*36), 4.25, NAVY, 12)
            _wheel(f, side*79, 21, s*36.1, 7.4, COPPER)
            _conduit(f, (side*79, 30, v), (side*109, 2, s*51), 2.65, DEEP)
            # The diagonal main enters a cast boot instead of ending on its rim.
            bx, bz = side*108, s*50.2
            f.tube((bx, 0, bz), (bx, 1.1, bz), 6.7, SLATE, 16)
            f.tube((bx, 1.1, bz), (bx, 4, bz), 5.1, DEEP, 16, 4.4)
            f.tube((bx, 3.8, bz), (bx, 4.45, bz), 5.2, MIST, 16)
            for i in range(8):
                x, z = bx+5.86*cos(i*tau/8), bz+5.86*sin(i*tau/8)
                f.tube((x, 1.1, z), (x, 1.55, z), .36, SUN, 6)
        f.box(0, 21.6, s*27, 78, 1.5, 10, FOAM)
        f.box(0, 22, s*32, 30, 3.3, .7, DEEP)
        f.sign(0, 22, s*32.42, 'RETURN', 2.1, s)
        for x in (-21, 21):
            f.box(x, 21.6, s*32.08, 7.4, 1.14, .32, NAVY)
            f.box(x, 21.6, s*32.33, 5.8, .61, .2, 'adffff', 'lamp', False)
    for s in BOTH:
        f.box(60*s, 16, 0, 5.4, 2.4, 44, NAVY)
        f.tube((s*42, 46, -27), (s*42, 46, 27), 2.65, SILVER, 12)
        f.tube((s*79, 31, -27), (s*79, 31, 27), 2.65, AQUA, 12)


def _ship_bridge(f):
    # A low cable tray across open water. All lower works stay on the banks.
    for s in BOTH:
        x = 41*s
        f.box(x, 9, 0, 13, 18, 18, FOAM)
        f.box(x, 3, 0, 14, 6, 20, DEEP)
        f.box(x, 20, 0, 11.2, 5, 13.2, AQUA)
        _window(f, x, 25, 0, 14, 5.8, 16, 4)
        f.box(0, 19.4, s*5, 75, 1.4, 1.8, OCHRE)
        for i in range(12):
            f.beam((-36+6*i, 16+3*(i%2), s*5), (-30+6*i, 19-3*(i%2), s*5), .73, FOAM)
    f.box(0, 16.2, 0, 71, 1.6, 11, NAVY)


def _alternator(f, tint):
    for a, b, r, top, color in ((0, 3, 18, 18, SLATE), (3, 13, 15, 15, tint),
                                (13, 15, 16, 16, FOAM), (15, 19, 13, 9, ALLOY),
                                (19, 21, 8, 8, NAVY), (21, 22, 6.5, 6.5, SUN)):
        f.tube((0, a, 0), (0, b, 0), r, color, 16, top)
    for i in range(16):
        x, z = 14.9*cos(tau*i/16), 14.9*sin(tau*i/16)
        f.box(x, 8, z, 1.8, 8.42, 1.8, COPPER)
    for y in (4, 11):
        f.tube((0, y, 0), (0, y+.8, 0), 16.5, SUN, 16)


def _generator(f):
    # Cross aisles between the alternators and beneath the traveling cranes.
    for s in BOTH:
        for t in BOTH:
            _alternator(f.at(s*42, t*41), AQUA if t == s else DEEP)
        for z in (-77, -48, -18, 18, 48, 77):
            f.box(s*86, 19, z, 5, 38, 6, FOAM)
            f.box(s*86, 4, z, 6, 8, 7, DEEP)
            f.beam((s*86, 16, z), (s*77, 23, z), 2.5, ALLOY)
        f.box(s*86, 35.5, 0, 5.7, 5.4, 162, AQUA)
        f.box(s*86, 24.5, 0, 6, 2.7, 162.5, DEEP)
        f.box(s*86, 21.6, 0, 5.5, .73, 162.5, SUN)
        f.box(0, 21, s*77, 171.4, 3.5, 5.5, NAVY)
        f.box(0, 25, s*77, 172, 5.1, 5.8, FOAM)
        _window(f, 0, 31, s*77, 170, 7, 5.6, 24)
        f.box(0, 24.5, s*80, 49, 4.7, .5, DEEP)
        f.sign(0, 24.5, s*80.31, 'GENERATOR', 2.8, s)
        for x in (-86, 86):
            f.box(x, 14, s*80.12, 5.3, 5.9, .43, SUN)
            f.box(x, 16, s*80.34, 4, 5, .42, INK)
    f.box(0, 21.2, 0, 174, 3.25, 9, OCHRE)
    f.box(10, 18, 0, 12, 3.2, 10, NAVY)
    for x in (-58, 58):
        f.tube((x, 20, 0), (x, 14, 0), .64, NAVY, 8)
        f.box(x, 14, 0, 3.4, 2, 3.7, COPPER)
    # Sawtooth clerestories trap light over four turbine bays.
    for z in (-80, -40, 0, 40):
        f.beam((0, 37, z), (0, 50, z+32), 177.5, MIST, depth=1.6)
        f.beam((0, 50, z+32), (0, 37, z+40), 176.6, DEEP, depth=1.3)
        f.box(0, 37, z, 176, 2.2, 3, FOAM)
        for x in range(-84, 85, 14):
            f.beam((x, 37, z), (x, 50, z+32), .88, FOAM, depth=2.2)
            f.beam((x, 50, z+32), (x, 37, z+40), 1.02, AQUA, depth=2)
        for t in BOTH:
            f.box(t*84, 41, z+21, 3, 8, 1.4, SILVER)
    f.box(0, 37, 80, 176, 2, 3, FOAM)


def _arch(f, x, y, z, r, depth, color):
    """Barrel shell including the curved soffit, outer skin and both reveals."""
    def point(i, rad, sign):
        return f.p(x+rad*cos(pi*i/12), y+rad*sin(pi*i/12), z+sign*depth/2)
    for i in range(12):
        a, b, c, d = (point(i, u, s) for u, s in ((r, -1), (r+2.4, -1), (r+2.4, 1), (r, 1)))
        e, g, h, j = (point(i+1, u, s) for u, s in ((r, -1), (r+2.4, -1), (r+2.4, 1), (r, 1)))
        f.s.face((a, d, j, e), 'paint', MIST)
        f.s.face((b, g, h, c), 'paint', color)
        f.s.face((a, e, g, b), 'paint', FOAM)
        f.s.face((d, c, h, j), 'paint', FOAM)


def _flood(f):
    # Staggered upper and lower galleries. Leave a cross-aisle at the weir.
    for s in BOTH:
        for x in (-60, 0, 60):
            _arch(f, x, 5, s*46, 9, 68, AQUA)
            for t in BOTH:
                f.box(x+t*10.2, 2.5, s*46, 2.4, 5, 68, DEEP)
                f.box(x+t*15, 8.5, s*46, 7, 17, 69, ALLOY)
                f.box(x+t*15, 9, s*80.65, 5, 13, .44, AQUA)
                for y in (5, 12):
                    f.box(x+t*15, y, s*80.92, 4, 1.6, .35, FOAM)
            for z in (22, 51, 75):
                f.box(x, 16.7, s*z, 22, 1.4, 2, NAVY)
        for x in (-30, 30):
            _arch(f, x, 24, s*39, 8, 54, DEEP)
            for t in BOTH:
                u = x+t*9.2
                f.box(u, 22, s*39, 2.4, 4, 54, AQUA)
                f.box(u, 23, s*66.2, 2.9, 5.8, .6, SUN)
                f.beam((u, 20, s*66), (x+t*17, 20, s*76), 1.35, FOAM)
        for x in (-60, 0, 60):
            f.box(x, 23, s*39, 14, 6, 51, DEEP)
            f.box(x, 26.4, s*39, 15, .8, 52, FOAM)
            for z in (25, 51):
                f.tube((x, 26.8, s*z), (x, 32.3, s*z), 5, AQUA, 12, 3.5)
                f.tube((x, 32, s*z), (x, 33, s*z), 4.1, SUN, 12)
            _wheel(f, x, 22.9, s*65, 4.6, COPPER)
        f.box(0, 18.47, s*81, 43, 3.7, .82, DEEP)
        f.sign(0, 18.47, s*81.48, 'OUTFALL', 2.3, s)
    f.box(0, 18.5, 0, 160, 3, 161.6, FOAM)
    for s in BOTH:
        f.box(79*s, 17, 0, 2.5, 3, 160, DEEP)
        f.box(79*s, 20.5, 0, 2.8, 1, 160, OCHRE)



def _slip(f, draw):
    """Two water cuts at the sea wall. One cable hoist and one radial gate."""
    y = 16 if draw else 12
    f.box(0, y, 0, 108, 2.8, 16, AQUA)
    for side in BOTH:
        x = 44*side
        f.box(x, y, 0, 19, 3.4, 70, MIST)
        for s in BOTH:
            z = 26*s
            f.box(x, .5*y, z, 11, y, 11, SLATE)
            f.box(x, 2, z, 13, 4, 13, DEEP)
            f.box(x, y*.67, z+5.6*s, 5, .45*y, .36, FOAM)
            f.beam((x, y*.45, z), (x, y, 12*s), 3, FOAM, depth=1.8)
            if draw:
                f.tube((x, y+2, z), (x, y+2, 38*s), 6.3, AQUA, 12)
                _wheel(f, x, y+2, 39*s, 5.9, SUN)
                _ram(f, (x, y+2, z), (27*side, 42, 15*s), 1.7)
                f.beam((x, y+1, z), (18*side, 46, 8*s), 4.5, FOAM, depth=2.7)
            else:
                f.box(x, 28, z, 6.3, 31, 6.3, AQUA)
                f.box(x, 36, z, 7, 4, 7, FOAM)
                f.beam((x, 19, z), (28*side, 41, z), 3, MIST, depth=2)
                f.tube((x-5, 18, 14*s), (x+5, 18, 14*s), 4.4, NAVY, 12)
                for offset in (-4, 0, 4):
                    f.tube((x+offset-.57, 18, 14*s), (x+offset+.57, 18, 14*s), 5, SUN, 12)
                f.beam((x, 18, 14*s), (x, 39, z), .87, INK)
        if draw:
            f.tube((18*side, 46, -9), (18*side, 46, 9), 4.6, DEEP, 12)
            f.beam((x, y+3, 0), (x, 30, 0), 3.6, FOAM)
            f.beam((x, 30, 0), (18*side, 46, 0), 3, SUN)
        else:
            f.box(0, 42, side*26, 102, 4, 10, OCHRE)
            f.box(0, 44.5, side*26, 104, 1.2, 11, FOAM)
            f.box(x, 42, 0, 9, 5, 50, NAVY)
    if draw:
        f.box(0, 45, 0, 35, 4, 13, AQUA)
        _window(f, 0, 49, 0, 28, 5.1, 11, 7)
    else:
        f.box(16, 44, 0, 12, 4, 50, SLATE)
        _window(f, 16, 48, 0, 15, 4.2, 16, 3)
        for x in (13, 19):
            f.beam((x, 44, 0), (x, 30, 0), .52, INK)
        f.box(16, 30, 0, 9, 2.1, 3, COPPER)


def _pumps(f, tint):
    # Low paired pumps form a four-way arcade near the launch apron.
    for side in BOTH:
        x = 23*side
        for t in BOTH:
            z = t*30
            f.box(x, 6, z, 11, 12, 11, MIST)
            f.box(x, 2, z, 12, 4, 12, DEEP)
            f.tube((x, 13, z), (x, 21, z), 8, tint, 12, 5.5)
            f.tube((x, 21, z), (x, 22, z), 6, NAVY, 12)
            f.beam((x, 5, z), (x*.5, 11, z), 3.8, ALLOY, depth=1.8)
        f.box(x, 11.7, 0, 18, 3.4, 80, DEEP)
        f.tube((x, 17, -30), (x, 17, 30), 3.5, tint, 12)
        for z in (-16, -2, 11):
            f.tube((x, 17, z), (x, 17, z+1.3), 4, FOAM, 12)
    f.box(0, 11.8, 0, 29, 2.8, 78, FOAM)
    f.box(0, 16.4, 0, 24, 6.5, 33, tint)
    _window(f, 0, 22, 0, 26, 5.3, 35, 6)


def _surge(f, height, tint):
    # Two stacked service galleries beneath a flared pressure vessel.
    for x in (-25, 25):
        for z in (-25, 25):
            f.box(x, 15, z, 11, 30, 11, MIST)
            f.box(x, 3, z, 13, 6, 13, SLATE)
            f.box(x, 15, z, 12, 3, 12, tint)
            sign = 1 if x > 0 else -1
            f.beam((x, 5, z), (11*sign, 15, z), 4, FOAM, depth=2)
            f.beam((x, 21, z), (14*sign, 31, z), 3.8, ALLOY, depth=2)
    f.box(0, 15.5, 0, 67, 3, 67, DEEP)
    f.box(0, 17, 0, 68, 1.1, 68, FOAM)
    f.box(0, 31.1, 0, 68, 4.2, 68, tint)
    f.box(0, 33.3, 0, 69, 1.5, 69, FOAM)
    collar = height-27
    for base, top, r, r2, color in (
            (34, 45, 33, 24, ALLOY), (45, collar, 24, 18, FOAM),
            (collar, height-14, 18, 30, tint), (height-14, height-2, 30, 30, DEEP),
            (height-2, height, 32, 32, FOAM), (height, height+7, 29, 10, MIST),
            (height+7, height+10, 10, 10, SLATE)):
        f.tube((0, base, 0), (0, top, 0), r, color, 24, r2)
    for i in range(16):
        a = tau*i/16
        x, z = cos(a), sin(a)
        f.beam((x*24, 45, z*24), (x*18, collar, z*18), 1.45, tint)
        f.beam((x*30, height-14.4, z*30), (x*30, height-1.7, z*30), 1.85, MIST)
        f.beam((x*18, collar, z*18), (x*30, height-14, z*30), 2.1, FOAM)
    f.tube((0, 44, 0), (0, 47, 0), 25.4, DEEP, 24)
    f.tube((0, height-16, 0), (0, height-13.6, 0), 31, SUN, 24)
    f.tube((0, height+10, 0), (0, height+25, 0), .74, NAVY, 8)
    f.tube((0, height+21, 0), (0, height+22, 0), 2.25, RUBY, 8)
    f.box(0, height+25, 0, 1.35, 1.6, 1.35, SUN, 'lamp', False)


def _lock(f):
    # Opposing chevron beams and a pair of splayed jack screws per leaf.
    for side in BOTH:
        x = side*48
        for s in BOTH:
            z = s*29
            f.box(x, 6.4, z, 13, 12.8, 12, SLATE)
            f.box(x, 3, z, 15, 6, 13, DEEP)
            f.box(x, 11, z, 14, 4, 14, FOAM)
            f.tube((x, 13, z), (x, 19, z), 6, AQUA, 12)
            f.tube((x, 19, z), (x, 20, z), 6.7, SUN, 12)
            _ram(f, (x, 17, z), (21*side, 19, 6*s), 1.5)
            f.beam((x, 13, s*16), (0, 13, 0), 5.5, MIST, depth=3.2)
            f.beam((x, 18, s*16), (0, 18, 0), 4, AQUA, depth=2.3)
            for i in range(5):
                f.beam((x*i/5, 13, s*16*i/5), (x*(i+1)/5, 18, s*16*(i+1)/5), 1.3, FOAM)
        f.box(x, 12, 0, 16, 3, 63, AQUA)
        f.box(x, 16, 0, 13, 7, 38, DEEP)
        f.tube((x, 19, 0), (x, 24, 0), 7.6, FOAM, 12)
        f.tube((x, 24, 0), (x, 25.5, 0), 5, SUN, 12)
    f.box(0, 16, 0, 7, 8, 9, OCHRE)


def _island(f):
    for side in BOTH:
        _surge(f.at(side*90, 0), 136 if side == 1 else 98, AQUA if side == 1 else DEEP)
        _lock(f.at(0, side*110, 2 if side < 0 else 0))
        _conduit(f, (-90, 46, side*10), (90, 46, side*10), 4.6, AQUA)
        f.box(0, 42.3, side*10, 139, 1.6, 13, FOAM)
        for x in range(-53, 54, 15):
            f.beam((x, 42, 16*side), (x+7.5, 51, 16*side), 1.1, NAVY)
            f.beam((x+7.5, 51, 16*side), (x+15, 42, 16*side), .94, MIST)
        f.box(0, 51, 16*side, 156, 1.9, 2, OCHRE)
        # Seat both top chords into the tank walls above the lower bearings.
        for end in BOTH:
            f.box(64*end, 42.4, 15.8*side, 5.4, 2.8, 3.85, NAVY)
            f.box(64*end, 46.65, 15.8*side, 2.35, 8.8, 2.5, MIST)
            f.beam((64*end, 42.3, 16*side), (73*end, 50.9, 16*side), 1.48, DEEP)
            f.box(74*end, 51, 16*side, 10.6, 3.3, 3.8, FOAM)
        f.box(0, 45.8, side*17, 49, 5.4, 1.3, NAVY)
        f.sign(0, 45.8, side*17.73, 'SURGE  LOCK', 3.5, side)
    f.box(0, 42.3, 0, 129, 1.8, 8, SLATE)


def _screens(f, tint):
    """Tilted intake screens spanning the two outside inspection lanes."""
    for end in BOTH:
        z = end*110
        for side in BOTH:
            x = side*10
            for k in BOTH:
                f.box(x, 8, z+k*32, 3, 16, 4, MIST)
                f.box(x, 2, z+k*32, 4, 4, 5, DEEP)
                f.beam((x, 8, z+k*32), (x, 16, z+k*22), 2.5, ALLOY, depth=1.8)
            f.box(x, 15, z, 3.5, 3.5, 73, tint)
            f.box(x, 20.5, z, 2.5, 7.5, 69, NAVY)
            f.box(x, 24.5, z, 3.8, 1.3, 72, FOAM)
        for i in range(-5, 6):
            u = z+i*6
            f.beam((0, 15.45, u-2), (0, 23, u+2), 20, MIST if i%2 else tint, depth=1.1)
            f.box(0, 23, u+2, 21, 1.2, 1.6, FOAM)
        for side in BOTH:
            f.box(0, 15.4, z+side*34.2, 20, 2.98, 2.7, SUN)
            for x in (-6, 6):
                f.box(x, 15.3, z+side*35.65, 4.8, 1.5, .38, NAVY)
    # Suspended header over the maintenance aisle between the screens.
    for x in (-6, 6):
        _conduit(f, (x, 17, -77), (x, 17, 77), 2.38, tint)
    for z in (-28, 28):
        f.box(0, 14, z, 21, 2, 5, DEEP)
        for side in BOTH:
            f.box(side*10, 7.3, z, 3, 14.6, 4, MIST)
            f.box(side*10, 9, z, 4, 3, 5, OCHRE)


def _screw(f, handed):
    """Open two-start screw pump on the quay. Each flight is a solid helix."""
    for z in (-36, 36):
        f.box(0, 5, z, 20, 10, 8, DEEP)
        f.box(0, 1, z, 23, 2, 11, SLATE)
        f.tube((0, 10, z-4.8), (0, 10, z+4.8), 8, AQUA, 16)
        f.tube((0, 10, z-5.2), (0, 10, z+5.2), 4.1, MIST, 12)
    f.tube((0, 10, -43), (0, 10, 43), 2.6, NAVY, 12)
    for side in BOTH:
        f.box(9*side, 3.3, 0, 2.5, 6.6, 65, MIST)
        f.box(9*side, 6.7, 0, 3, 1, 66, FOAM)
        _wheel(f, 0, 10, 43*side, 5.8, SUN)
    for start in (0, pi):
        def point(i, rad, dz):
            theta = start+handed*i*tau/16
            return f.p(rad*cos(theta), 10+rad*sin(theta), (i-24)*1.35+dz)
        for i in range(48):
            # Four outward-facing strips. Both ends terminate inside bearings.
            for (r, a), (s, b), color in (
                    ((2.4, -.43), (7.7, -.43), COPPER), ((7.7, -.43), (7.7, .43), SUN),
                    ((7.7, .43), (2.4, .43), COPPER), ((2.4, .43), (2.4, -.43), DEEP)):
                strip = [point(i, r, a), point(i+1, r, a), point(i+1, s, b), point(i, s, b)]
                if handed < 0:
                    strip.reverse()
                # Split twisted quads so each triangle has its own flat normal.
                f.s.face(strip[:3], 'paint', color)
                f.s.face((strip[0], strip[2], strip[3]), 'paint', color)


def _pilot_house(f, tint):
    """Harbour signal booth alongside each approach, clear of the roadway."""
    f.box(0, 4.2, 0, 14, 8.4, 15, MIST)
    f.box(0, 1.4, 0, 14.8, 2.8, 15.8, DEEP)
    f.box(0, 8.4, 0, 18.5, 1.8, 18.5, tint)
    _window(f, 0, 12, 0, 17, 5.5, 17, 4)
    f.tube((4, 14, 4), (4, 26, 4), .42, NAVY, 8)
    f.box(4, 23, 4, 6.2, .7, .7, SLATE)
    for side in BOTH:
        f.box(4+2.7*side, 23.75, 4, 1, 1.05, 1, SUN, 'lamp', False)
        f.box(0, 4.6, side*7.64, 8, 4.6, .48, NAVY)
        for h in range(4, 7):
            f.box(0, h, side*7.93, 7.3, .48, .3, ALLOY)


def _shore(q, seed):
    rng = Random(seed)
    for s in BOTH:
        _screw(q.at(60*s, 760), s)
        _pilot_house(q.at(129*s, 627), AQUA)
        _pilot_house(q.at(275*s, 934), DEEP)
        # Local floats and coloured rubbing strakes stop at the road turns.
        for x, z, n in ((28*s, 612, 12), (521*s, 641, 10), (790+s*171, 642, 10)):
            for i in range(n):
                v = z+30*i
                tint = rng.choice((FOAM, MIST, OCHRE))
                q.box(x, -1.34, v, 2.5, 1.75, 9, NAVY)
                q.box(x, -.23, v, 2.8, .57, 10, tint)
        # Twin breakwater bollards at each end of the pressure line.
        for x in (371*s, 480*s, 790+s*90):
            for z in (638, 946):
                for k in BOTH:
                    u = x+6*k
                    q.box(u, .4, z, 6, .8, 5.5, SLATE)
                    q.tube((u, .8, z), (u, 3, z), 1.55, DEEP, 8)
                    q.tube((u, 2.6, z), (u, 3.4, z), 2.3, SUN, 8)
        # Number-free safety stripes stay outside the automatic road paint.
        for x in (114*s, 286*s):
            for z in (667, 827, 959):
                for i in range(6):
                    q.stripe(x, z+i*1.65, 5.6, .68, FOAM if i%2 else OCHRE)
        for z in (650, 682, 813):
            for k in BOTH:
                x = 200*s+k*21
                q.box(x, .58, z, 2.7, 1.16, 10, ALLOY)
                q.box(x, 1.25, z, 2.4, .38, 9, SUN)
                for t in BOTH:
                    q.box(x, 1.33, z+2.5*t, 2.5, .44, 1.6, NAVY)


def build(q, seed):
    _quays(q)
    _ship_bridge(q.at(0, 644))
    _bascule(q.at(200, 750))
    _header(q.at(-200, 730))
    _generator(q.at(-404, 740))
    _flood(q.at(404, 735))
    for s in BOTH:
        _slip(q.at(416*s, 910), s > 0)
        _pumps(q.at(88*s, 900), DEEP if s < 0 else AQUA)
        _screens(q.at(790+s*140, 800), DEEP if s < 0 else AQUA)
    _island(q.at(790, 800))
    _shore(q, seed)
