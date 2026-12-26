"""Grandstand. A race weekend on two piers and a sheltered regatta island.

Coordinates are in the northern district's own frame before rotation.
The caller supplies the sea, the two road approaches, and final batching.
"""
from math import cos, pi, sin, tau
from random import Random

from estuary import CHALK, FOAM, NAVY, SLATE, TIDE, Line, _surface
from mesh import lerp

BLUE, ICE, RED = '1263f3', '6bdbff', 'fb482d'
INK, METAL, SKY = '122c46', '8f9da5', '558eae'
SIDES = (-1, 1)


def _deck(f, left, right, front, back, color, joins=()):
    """Omit the vertical end faces where one deck continues into another."""
    _surface(f, left, right, front, back, 0, 'asphalt', color)
    for side, a, b, z, turn in (
        ('front', left, right, front, 0), ('back', left, right, back, 2),
        ('left', front, back, left, 3), ('right', front, back, right, 1),
    ):
        edge = f.at(z, 0, turn) if turn % 2 else f.at(0, z, turn)
        cuts = [a]
        for name, lo, hi in joins:
            if name == side:
                cuts.extend((lo, hi))
        cuts.append(b)
        for start, end in zip(cuts[::2], cuts[1::2]):
            if start == end:
                continue
            sign = -1 if turn >= 2 else 1
            x, stop = sorted((start*sign, end*sign))
            while x < stop:
                u = min(stop, x+56)
                edge.s.face([edge.p(x, 0, 0), edge.p(u, 0, 0),
                             edge.p(u, TIDE-.2, 0), edge.p(x, TIDE-.2, 0)], 'paint', SLATE)
                x = u


def _rim(f, start, end):
    """Recessed quay edge rub strips, rounded bollards and waterline fenders."""
    for x in range(start+10, end-9, 22):
        f.stripe(x, 1.4, 18, .4, FOAM)
        f.box(x, -1.07, -.34, 1.1, 2.35, .86, INK)
        f.box(x, .17, .52, 1.66, .34, 2, METAL)
        f.tube((x, .3, .65), (x, 1.12, .65), .34, NAVY, 8)
        f.tube((x, 1.1, .65), (x, 1.36, .65), .56, RED, 8)


def _bank(f, side):
    left, right = sorted((side*28, side*512))
    road = side*200
    _deck(f, left, right, 600, 974, 'c6c4b7' if side > 0 else 'b7bab0',
          [('front', road-13, road+13)])
    _rim(f.at(side*28, 0, -side), *sorted((-894*side, -608*side)))
    _rim(f.at(side*512, 0, side), *sorted((608*side, 966*side)))
    for a, b in ((left+4, road-27), (road+27, right-4)):
        _rim(f.at(0, 600.8), a, b)
    for x in (road-17, road+17):
        for z in (620, 656, 692, 792, 828):
            f.box(x, .56, z, .82, 1.12, 14, FOAM)
            f.box(x, 1.18, z, .86, .14, 14.05, BLUE)
            for k in (-5, 0, 5):
                f.box(x, .61, z+k, .85, .73, 1.6, RED)


def _pylon(f, x, z, h, color=BLUE):
    """A bank of event floodlights on a tapered mast."""
    f.box(x, .72, z, 2.35, 1.44, 2.35, NAVY)
    f.tube((x, 1.4, z), (x, h, z), .7, FOAM, 8, .32)
    f.box(x, h, z, 6.65, 3, .82, color)
    for k in range(-2, 3):
        f.box(x+k*1.26, h, z+.43, .91, 2.14, .31, CHALK, 'lamp')


def _arc_strip(f, points, width, depth, color):
    for a, b in zip(points, points[1:]):
        f.beam(lerp(a, b, -.008), lerp(a, b, 1.008), width, color, depth=depth)


def _ribbon(f):
    """Twin drifting arches over the fast line. The upper eye is flyable too."""
    f.box(0, 16, 0, 164, 2, 32, FOAM)
    f.box(0, 17.25, 0, 163.9, .5, 31.8, SKY)
    for side in SIDES:
        for x in (-75, -25, 25, 75):
            toe = x, 0, side*12
            cap = x+5*(1 if x > 0 else -1), 15.2, side*12
            f.beam(toe, cap, 3.4, BLUE, depth=3.8)
            if abs(x) == 25:
                # High-contrast bands wrap the two sides of the fast lane.
                for lo, hi in ((.17, .36), (.61, .8)):
                    f.beam(lerp(toe, cap, lo), lerp(toe, cap, hi), 3.66, FOAM, depth=4)
            f.box(x, .54, side*12, 5.8, 1.08, 5.6, NAVY)
        f.box(0, 18.7, 15.3*side, 163, 3, 1.16, BLUE)
        f.box(0, 20.29, 15.3*side, 163.2, .26, 1.25, ICE)
        # Keep the leading edge inside the original 32 m timing span.
        f.box(0, 20.45, 15*side, 41.8, 6.4, 1.94, INK)
        f.box(0, 23.68, 15*side, 42, .34, 1.98, ICE)
        for x in (-18.6, 18.6):
            f.box(x, 20.45, 15.79*side, 1.6, 4.58, .41, RED)
        f.sign(0, 20.45, side*16.14, 'RIBBON SPAN', 4.6, side)
        for x in (-67, -57, -47, -37, 37, 47, 57, 67):
            f.box(x, 18.8, side*15.9, 6.1, 1.18, .16, FOAM)
        # The bright fins arc in opposing directions. Leave a wide opening
        # above the roadway and keep all bracing within the deck envelope.
        def point(t):
            return (-74+148*t+side*12*sin(pi*t), 17+sin(pi*t)*(58+6*side),
                    side*(12.9-8*sin(pi*t)))
        curve = [point(j/28) for j in range(29)]
        _arc_strip(f, curve, 4, 3.5, RED if side > 0 else BLUE)
        _arc_strip(f, [(x, y+1.9, z) for x, y, z in curve], 4.1, .5, FOAM)
        for j in (*range(2, 10, 2), *range(20, 28, 2)):
            a = curve[j]
            x = a[0]
            if abs(x) > 15:
                f.tube((x, 17.45, 12.8*side), a, .35, FOAM, 6)
    for i in range(6, 23, 4):
        t = pi*i/28
        x, y, z = -74+148*i/28, 17+58*sin(t), 12.9-8*sin(t)
        f.beam((x-12*sin(t), y-6*sin(t), -z), (x+12*sin(t), y+6*sin(t), z), 1.15, NAVY)
    for x in (-76, 76):
        for z in (-8, 8):
            f.box(x, 7.45, z, 6, 15.2, 5, SKY)
            f.box(x, 7.63, z, 6.4, 14.9, 2, INK)


def _split(f):
    """A cantilevered broadcast control room over two open timing floors."""
    # The west core joins both levels. Opposite it, a narrow splayed leg
    # leaves a long clear view into the stage from either side.
    f.box(-48, 37, 0, 16, 74, 23, FOAM)
    f.box(-48, 36.5, 0, 19, 73, 10, INK)
    for s in SIDES:
        f.box(-43, 38, s*11.51, 3.3, 70, 1.1, RED)
        for y in range(4, 73, 6):
            f.box(-51, y, s*11.49, 6, 3.4, .52, SKY)
        f.beam((34, 0, s*12), (22, 34, s*12), 4.2, BLUE, depth=5.8)
        f.beam((27, 15, s*12), (57, 0, s*12), 3.3, FOAM, depth=4)
        f.box(34, 1, s*12, 9.4, 2, 8, SLATE)
    for y, x, w, d in ((16.5, -7, 96, 36), (35.5, -12, 87.7, 34)):
        f.box(x, y, 0, w, 3, d-.36, NAVY)
        for s in SIDES:
            f.box(x, y+1.61, s*(d/2-1.25), w+.4, .72, 1.7, RED)
            f.box(x, y-.36, s*(d/2-.3), w-.25, 1.3, .6, FOAM)
    f.box(-9, 42, 0, 78, 10, 29, SKY, 'glass')
    f.box(-9, 47.33, 0, 82, 1.1, 33, FOAM)
    for s in SIDES:
        for x in range(-37, 31, 6):
            f.box(x, 42, 14.6*s, .86, 10.2, 1.25, INK)
        f.box(0, 42, 15.5*s, 37, 8.2, 1, BLUE)
        f.sign(0, 42, 16.1*s, 'SPLIT', 5.65, s)
    f.box(-48, 75, 0, 31, 4, 29, NAVY)
    f.box(-48, 81, 0, 28, 8, 25, SKY, 'glass')
    f.box(-48, 85.4, 0, 33, 1.1, 30, RED)
    f.tube((-48, 85.9, 0), (-48, 107, 0), 1.7, FOAM, 8, .52)
    f.tube((-48, 106, 0), (-48, 108, 0), .74, RED, 8, mat='lamp')
    for y in (90, 94, 98):
        f.tube((-48, y, 0), (-48, y+1, 0), 3.8-(y-90)/5, BLUE, 12)


def _concourse(f):
    """A pedestrian ring and crosswalks with breaks at all four gates."""
    # Decals sit slightly above the apron. All stay outside the reserved
    # road shoulders, including the full launch and turning area.
    pale, height = 'e1d9bd', .032

    def arc(i, j, inner, outer, color):
        def p(t, r):
            a = tau*t/96
            return f.p(r*cos(a), height, 1.06*r*sin(a))
        f.s.face([p(i, inner), p(j, inner), p(j, outer), p(i, outer)], 'paint', color, False)

    for i in range(96):
        if 2 <= i % 24 < 22:
            arc(i, i+1, 111.6, 112.7, pale)
            arc(i+.12, i+.77, 121.5, 122.55, 'b3d6e3')
    for turn in range(4):
        g = f.at(0, 0, turn)
        scale = 1 if turn % 2 else 1.06
        for x in range(-12, 13, 3):
            g.stripe(x, 117*scale, 1.55, 10*scale, pale, height)
    for side in SIDES:
        # Short service bays on the pit apron, clear of the rear circuit.
        for i in range(7):
            f.stripe(side*(77+i*6), 125, .44, 11.6, pale, height)
        f.stripe(side*95, 118.94, 36.44, .46, pale, height)


def _bowl(f, rng):
    """An open arena. Four concourses meet under the banked seating ring."""
    _concourse(f)
    # Circular ribs reserve a continuous swept tube through both turnstiles.
    n = 48

    def p(i, r, h):
        return (r*cos(i*tau/n), h, 1.06*r*sin(i*tau/n))

    def panel(i, j, r, h, u, y, color):
        pts = (p(i, r, h), p(j, r, h), p(j, u, y), p(i, u, y))
        f.s.face([f.p(*a) for a in pts], 'paint', color)

    for i in range(n):
        # A continuous concrete undercroft and stepped risers. Aisles are
        # visible from above and the raised parapet reads from both sides.
        j = i+1
        panel(i, j, 99, 9.5, 54, 9.5, METAL)
        panel(i, j, 54, 9.5, 54, 10.65, NAVY)
        panel(i, j, 99, 21.15, 99, 9.5, BLUE if i % 12 in (0, 11) else FOAM)
        for k in range(7):
            y, r = 10.65+1.5*k, 54+6*k
            panel(i, j, r, y, r+6, y, SLATE if i % 4 == 0 else FOAM)
            panel(i, j, r+6, y, r+6, y+1.5, NAVY)
            if i % 4:
                shade = rng.choice((RED, 'e53f2e', 'ff7058')) if k < 4 else BLUE
                f.beam(p(i+.06, r+4.5, y+.46), p(i+.94, r+4.5, y+.46), 1.94, shade, depth=.92)
        panel(i, j, 96, 21.15, 99, 21.15, FOAM)
        f.beam(p(i, 99, 20.7), p(j, 99, 20.7), 1.05, RED if (i//4)%2 else BLUE,
               depth=1.16 if i % 2 else .96)
        if i % 12 in (0, 1, 11):
            continue
        for r in (57, 94):
            f.beam(p(i, r-2, 0), p(i, r, 9.6), 2.4, NAVY)
        f.beam(p(i, 89, .35), p(i, 100, 21), 2.02, BLUE)
        f.beam(p(i, 99.4, 11), p(i, 101, 20), .71, NAVY)

    # A split, upswept rain cover leaves the short ends open to the water.
    for start in (-7, 17):
        def point(i, outer):
            a = (i-start-7)*pi/14
            return p(i, 104 if outer else 63, 34+7*cos(a)+(8 if outer else 0))

        for i in range(start, start+14):
            j = i+1
            a, b, c, d = point(i, 0), point(j, 0), point(j, 1), point(i, 1)
            # Split ruled panels on the diagonal. Both skins are visible.
            for tri in ((a, b, c), (a, c, d)):
                f.s.face([f.p(*v) for v in tri], 'paint', FOAM if i % 4 else BLUE)
                f.s.face([f.p(x, y-.34, z) for x, y, z in reversed(tri)], 'paint', SKY)
            f.beam(a, b, 1.41, BLUE)
            f.beam(d, c, 1.52, RED)
        for i in range(start, start+15):
            f.beam(point(i, 0), point(i, 1), 1.24, FOAM)
            if (i-start) % 2 == 0:
                f.beam(p(i, 96, 20.9), p(i, 105, point(i, 1)[1]+6), 1.86, BLUE)
                f.tube(p(i, 105, point(i, 1)[1]+6), point(i, 0), .22, FOAM, 6)

    f.stripe(0, 0, 61, 85, '27948b', .014)
    for s in SIDES:
        f.stripe(29*s, 0, .43, 82, FOAM, .037)
        f.stripe(0, 40.75*s, 57.5, .43, FOAM, .037)
        f.box(0, 19, 104*s, 40, 12, 2.8, INK)
        f.sign(0, 19, 105.51*s, 'SURGE', 7.8, s)
        f.box(0, 25.24, 104*s, 40.6, .88, 3.2, RED)
        for x in (-17, 17):
            f.box(x, 6.65, 104*s, 2.5, 13.3, 2.5, BLUE)
            f.box(x, 19, 104*s, 1.1, 9.1, 3.1, BLUE)
        for x in (-76, 76):
            _pylon(f, x, s*94, 46, RED)
    for x in (-21, 21):
        f.stripe(x, 0, 15.5, .41, FOAM, .038)
    for i in range(20):
        panel(i*n/20, (i+1)*n/20, 12.5, .037, 13, .037, FOAM)


def _stage(f):
    """Folded acoustic shell, lighting bridge, speaker stacks and pit."""
    # Shrinking sections towards the rear, each pleated along the crown.
    def point(j, i):
        theta = i*pi/20
        wave = (j % 2)*4
        return ((83-3.4*j)*cos(theta), 1+(79-4.1*j+wave)*sin(theta),
                26-11.6*j+11*sin(theta))

    for j in range(8):
        for i in range(20):
            a, b = point(j, i), point(j, i+1)
            f.beam(a, b, 2.1 if j == 0 else 1.2, RED if j % 2 == 0 else FOAM)
            if j == 7:
                continue
            c, d = point(j+1, i+1), point(j+1, i)
            for tri in ((a, c, b), (a, d, c)):
                color = (BLUE, SKY, FOAM, FOAM)[(i//2+j//2) % 4]
                f.s.face([f.p(*p) for p in tri], 'paint', color)
                f.s.face([f.p(.991*x, y-.42, z) for x, y, z in reversed(tri)], 'paint', METAL)
        for i in (0, 20):
            x, _, z = point(j, i)
            f.box(x, .82, z, 5, 1.64, 5, NAVY)
            if j < 7:
                f.beam(point(j, i), point(j+1, i), 2, BLUE)
    f.box(0, 7, -16, 104, 2, 65, FOAM)
    for x in (-49, -22, 22, 49):
        f.box(x, 3, -16, 4, 6, 64.7, NAVY)
    for x in (-36, 36):
        f.box(x, 22, -38, 22, 28, 6, INK)
        f.box(x, 23, -34.94, 19, 23, .25, BLUE)
        for i, h in enumerate((5, 9, 4, 11, 14, 6, 3)):
            f.box(x-7.2+i*2.4, 21, -34.64, 1.55, h, .48, ICE if i % 2 else RED)
    # A suspended array with alternating bright downlights.
    for z, rib in ((-20, 5), (5, 3), (30, 0)):
        f.box(0, 48, z, 85, 2.5, 2.3, NAVY)
        for x, i in ((-33, 13), (33, 7)):
            f.tube((x, 49, z), point(rib, i), .52, FOAM, 6)
        for x in range(-38, 39, 4):
            f.box(x, 46.21, z, 1.93, 1.45, 1.84, CHALK if x % 8 == 2 else BLUE, 'lamp')
    for x in (-61, 61):
        for d in SIDES:
            f.box(x+6*d, 17, 32, 2.6, 34, 19, METAL)
        f.box(x, 33, 32, 18, 3, 24, BLUE)
        f.box(x, 21.8, 26, 7, 21, 9, NAVY)
        for k in range(5):
            f.box(x, 12+4.2*k, 33, 9, 4, 18, INK)
            f.box(x, 12+4.2*k, 42.05, 7.8, 2.9, .19, SLATE)
        f.box(x, 34.91, 32, 18.4, 1.1, 24.2, RED)
        f.beam((x, 33, 29), (x*.6, 48, 30), 1.8, NAVY)
    f.box(0, 30, 32, 108, 1.8, 6, FOAM)
    f.box(0, 30, 35, 36, 5, 1.35, BLUE)
    f.sign(0, 30, 35.8, 'ECHO', 3.89)
    for s in SIDES:
        for i in range(7):
            f.box(s*43, 1+i*.71, 64+4*i, 65, 2+i*1.42, 3.96, FOAM if i % 2 else BLUE)
            f.box(s*43, 2.4+i*1.42, 64.7+4*i, 63.7, .8, 1.46, RED)
        _pylon(f, s*82, 86, 31)


def _garage(f, rng):
    """Two-way paddock garage with open switchback ramps at its ends."""
    for k in range(3):
        y, w = 8+k*9, 155-k*15
        f.box(0, y, 0, w, 1.4, 79, METAL)
        for s in SIDES:
            f.box(0, y, 39.47*s, w+.36, 1.73, .64, (BLUE, RED, NAVY)[k])
            for x in (-54, -19, 19, 54):
                f.box(x, y-4.5, 33*s, 2.5, 8.2, 3, FOAM)
                f.box(x, y-4.47, 33*s, 2.6, 3, 3.3, BLUE)
                f.box(x, y-4.52, 11*s, 2.7, 8.3, 2.7, SLATE)
            for i in range(-8, 9):
                x = i*6
                f.stripe(x, 26*s, .2, 8.6, FOAM, y+.73)
                if abs(i) <= 2 or i == 8 or rng.random() < .46:
                    continue
                # Small equipment trucks leave the two main aisles empty.
                f.box(x+3, y+1.04, s*25, 3.81, .71, 7.8, INK)
                f.box(x+3, y+2.12, s*25, 3.7, 1.5, 7.6, rng.choice((FOAM, RED, BLUE)))
                f.box(x+3, y+3.32, s*24, 3.54, 1, 4.78, SKY)
        # Alternate the uphill direction. The landing at the return end is
        # part of the deck at that level.
        for s in SIDES:
            x = 86*s
            front = 30 if k % 2 else -30
            y0 = 0 if k == 0 else y-9
            f.beam((x, y0, front), (x, y, -front), 15.9-.16*(k % 2), FOAM, depth=1.3)
            f.beam((x+7.61*s, y0+.94, front), (x+7.61*s, y+.94, -front),
                   .85+.13*(k % 2), RED, depth=1.33)
            f.box(s*(94+w/2)/2, y, -front*1.17, 94-w/2, 1.38, 10.1, FOAM)
            if k > 0:
                f.box(92*s, y*.5, -front*1.23, 2.3, y, 2.3, NAVY)
    f.box(0, 28.55, 39, 40, 6, 2.02, INK)
    f.sign(0, 28.5, 40.13, 'PADDOCK', 4.1)
    for s in SIDES:
        for z, h in ((-28, 5), (28, 8.3)):
            f.box(s*46, 26.5+h/2, z, 2, h, 2, BLUE)
        f.beam((s*46, 31, -31), (s*46, 35, 31), 22, BLUE, depth=.98)
        f.beam((s*57, 31, -31), (s*57, 35, 31), 1.13, FOAM, depth=1.24)


def _spiral(f):
    """Four turns up to the TV lookout. The void inside is a practice shaft."""
    def p(i, radius, dy=0):
        t = i*tau/32
        return (radius*sin(t), i*14/32+dy, -radius*cos(t))

    for i in range(128):
        j = i+1
        # Matching edges between all four surfaces avoid cracks at the bends.
        a, b, c, d = (p(i, 34), p(j, 34), p(j, 46), p(i, 46))
        e, g, h, k = (p(i, 34, -1), p(j, 34, -1), p(j, 46, -1), p(i, 46, -1))
        for face, color in (((a, b, c), FOAM), ((a, c, d), FOAM),
                            ((g, e, k), METAL), ((g, k, h), METAL),
                            ((c, h, k, d), BLUE), ((a, e, g, b), BLUE)):
            f.s.face([f.p(*v) for v in face], 'paint', color)
        f.beam(p(i, 45.7, .96), p(j, 45.7, .96), .66, RED if i < 64 else BLUE)
        f.beam(p(i, 34.3, .65), p(j, 34.3, .65), .48, NAVY)
        f.beam(p(i, 45.7, -.05), p(i, 45.7, 1), .5, NAVY)
        f.beam(p(i, 34.3, -.05), p(i, 34.3, .72), .39, NAVY)
    for i in (0, 8, 16, 24):
        x, _, z = p(i, 40)
        f.tube((x, 0, z), (x, 43+i*14/32, z), 1.84, SLATE, 8)
        f.beam((0, 53, 0), (x, 42+i*14/32, z), 2.3 if i < 16 else 2, BLUE)
    f.tube((0, 0, 0), (0, 59, 0), 7, NAVY, 16, 4.6)
    f.box(0, 55.25, -21, 11, 1.42, 38, FOAM)
    f.tube((0, 55, 0), (0, 57, 0), 16, RED, 24, 22)
    f.tube((0, 57, 0), (0, 64, 0), 17, SKY, 24, 18.5, 'glass')
    f.tube((0, 64, 0), (0, 65.25, 0), 22, FOAM, 24)
    for i in range(12):
        x, _, z = p(i*32/12, 18)
        f.beam((x*.94, 56.9, z*.94), (x*1.03, 64.2, z*1.03), .72, BLUE)
    for i in range(6):
        x, _, z = p(i*32/6, 11)
        f.tube((x, 65, z), (x, 71, z), .6, METAL, 8)
        f.tube((x, 71, z), (x, 72, z), .71, RED, 8, mat='lamp')


def _promenade(f):
    """A serpentine covered waterfront walk with alternating knee braces."""
    def p(i, edge):
        t = i*pi/9
        return (edge*22+12*sin(t), 15+4*cos(t)+edge*3*sin(t), i*7-63)
    for i in range(18):
        a, b, c, d = p(i, -1), p(i+1, -1), p(i+1, 1), p(i, 1)
        for tri in ((a, b, c), (a, c, d)):
            f.s.face([f.p(*v) for v in tri], 'paint', (BLUE, FOAM, FOAM)[i % 3])
            f.s.face([f.p(x, y-.32, z) for x, y, z in reversed(tri)], 'paint', METAL)
        for side in SIDES:
            f.beam(p(i, side), p(i+1, side), .94, RED)
    for i in range(0, 19, 2):
        f.beam(p(i, -1), p(i, 1), 1.24, FOAM)
        side = -1 if i % 4 == 0 else 1
        x, y, z = p(i, side)
        f.beam((x+6*side, 0, z), (x, y, z), 2.14, BLUE)
        f.beam((x+3*side, y/2, z), lerp(p(i, side), p(i, -side), .28), 1.09, NAVY)
        f.box(x+6*side, .9, z, 5, 1.8, 5, METAL)
    for x in (-6, 6):
        f.stripe(x, 0, .6, 138, FOAM)
        for z in range(-60, 61, 15):
            f.box(x*2.6, .5, z, 1.76, 1, 7.82, NAVY)
            f.box(x*2.6, 1.1, z, 1.84, .25, 8, RED)


def _hall(f):
    """Raised glass media hall. Broadcast vans tuck under the two balconies."""
    f.box(0, 10, 0, 87, 2, 77, FOAM)
    for side in SIDES:
        for x in (-37, -16, 16, 37):
            f.box(x, 4.5, side*29, 4, 9, 14, BLUE)
        f.box(0, 17, 28*side, 77, 12, 15, SKY, 'glass')
        for x in range(-36, 37, 8):
            f.box(x, 17, side*35.76, .88, 12.18, 1.3, INK)
        f.box(side*31, 17, 0, 15, 12, 41, NAVY)
        f.box(side*31, 23.4, 0, 19, 1.12, 75, RED)
        f.box(0, 23.4, side*29, 43, 1.16, 17.34, RED)
        for x in (-27, 27):
            f.box(x, 1.5, side*23, 6, 3, 13, FOAM)
            f.box(x, 3, side*23, 5.86, 1.4, 8, SKY)
            f.box(x, .79, side*23, 6.32, .87, 12.8, NAVY)
    f.box(0, 16.96, 35.57, 25, 6, 1.79, BLUE)
    f.sign(0, 17, 36.61, 'MEDIA', 4.2)
    for s in SIDES:
        f.tube((s*29, 24, 0), (s*29, 31, 0), .7, SLATE, 6)
        f.tube((s*29, 30, 0), (s*34, 34, 0), 1.8, FOAM, 14, 6.1)
        f.tube((s*33, 33, 0), (s*37, 36.4, 0), .4, INK, 6)


def _finish(f):
    """A stay bridge cut like a racing sail. Both shores have service spans."""
    f.box(0, 15.5, 0, 185, 2, 29, NAVY)
    f.box(0, 16.72, 0, 185.3, .74, 29.42, FOAM)
    for side in SIDES:
        f.box(0, 17.85, 14*side, 185, 1.77, .95, RED)
        for x in (-86, -56, 56, 86):
            f.box(x, 7.25, side*11.4, 3.6, 14.5, 3.6, FOAM)
            f.box(x, 2, side*11.4, 5, 4, 5, BLUE)
        for x in range(-78, 79, 13):
            f.box(x, 17.87, 14.5*side, 5.4, 1, .13, FOAM)
        # Two tapered masts lean towards each other in profile. Short backstays
        # anchor in the heavier heel of the bridge on the outer quay.
        toe, tip = (-56, 1, 11.4*side), (-25, 135, 5*side)
        f.tube(toe, tip, 3.76, FOAM, 12, 1.1)
        f.tube(tip, (-24.7, 136.9, 4.9*side), 1.17, RED, 8, mat='lamp')
        for i in range(8):
            a = lerp(toe, tip, .44+.076*i)
            b = (3+12*i, 17.1, 12.73*side)
            f.tube(a, b, .42, BLUE if side > 0 else RED, 6)
        for i in range(3):
            a = lerp(toe, tip, .62+.18*i)
            b = (-73-8*i, 17.1, 12.73*side)
            f.tube(a, b, .58, NAVY, 6)
        f.box(0, 20.7, 14*side, 39, 6, 1.24, BLUE)
        f.sign(0, 20.7, 14.75*side, 'FINISH', 4.67, side)
    for k in range(3):
        a = lerp((-56, 1, 11.4), (-25, 135, 5), .47+k*.24)
        f.beam(a, (a[0], a[1], -a[2]), 2.27, RED)


def _hangar(f):
    """Sailmakers' loft above an open, twin-bay boat shed."""
    for s in SIDES:
        x = 24*s
        for i in range(6):
            z = i*20-50
            for side in SIDES:
                if side == -1 and s == 1:
                    continue
                f.box(x+24*side, 10, z, 2.36, 20, 2.34, NAVY)
                f.beam((x+24*side, 15, z), (x+17*side, 24, z), 1.18, RED)
            f.box(x, 19.7, z, 47.76, 1.65, 2.3, FOAM)
            f.beam((x-24, 20, z), (x, 35, z), 1.16, BLUE)
            f.beam((x+24, 20, z), (x, 35, z), 1.28, BLUE)
        for side in SIDES:
            f.beam((x, 35.3, 0), (x+24*side, 20.36, 0), 105.1+.26*s+.13*side,
                   FOAM if side > 0 else BLUE, depth=.78)
        f.box(x, 35.85, 0, 1.45, 1.56, 106, RED)
        f.box(x, 26, -41, 19, 2, 18, METAL)
        for dx in SIDES:
            f.box(x+7*dx, 22, -41, 1.37, 7.17, 16, NAVY)
        f.box(x, 18.7, 51.09, 31, 4.8, 1.6, BLUE)
        for k in range(-4, 5):
            f.box(x+3*k, 18.7, 51.93, 1.57, 2.9, .28, RED if abs(k) < 3 else FOAM)
        for x0 in (12, 36):
            f.stripe(s*x0, 0, .56, 106, FOAM)
        for z in (-40, 40):
            f.box(s*42, 2, z, 5.2, 4, 13, BLUE)
            f.box(s*42, 4, z, 5.54, .57, 13.4, RED)
            for k in range(-4, 5):
                f.box(s*42, 2, z+k*1.28, 5.45, 2.9, .44, NAVY)
    # Mezzanine trusses have a real connecting floor and a visible edge.
    f.box(0, 19.7, 1, 95, 1.5, 102, METAL)
    for s in SIDES:
        f.box(0, 19.83, s*51.81, 97, 1.81, 1.4, RED)


def _terrace(f, color):
    """Raked spectator terraces, an open sightline below and a fabric roof."""
    for i in range(9):
        f.box(-26+6*i, 18-i*1.35, 0, 6, 2, 93, FOAM)
        f.box(-26+6*i, 19.36-i*1.35, 0, 2.67, .79, 92, color if i % 4 else BLUE)
        for z in (-38, -14, 14, 38):
            f.box(-26+6*i, 18.72-i*1.35, z, 5.37, 1.39, 3.1, NAVY)
    for z in (-44, -15, 15, 44):
        f.beam((-30, 17, z), (25, 4.5, z), 2.3, SLATE)
        f.box(18, 3, z, 2.8, 6.2, 3, NAVY)
        f.box(-25, 23, z, 2.22, 46, 2.25, NAVY)
        f.beam((-32, 30, z), (24, 38, z), 1.4, FOAM)
        f.tube((-25, 46, z), (22, 38, z), .35, RED, 6)
    for i in range(6):
        za = -45+15*i
        # Suspended scallops shade the audience while preserving the view.
        for j in range(4):
            a, b = za+3.75*j, za+3.75*(j+1)
            lo, hi = 2.5*sin(j*pi/4), 2.5*sin((j+1)*pi/4)
            pts = ((-32, 30-lo, a), (-32, 30-hi, b), (24, 38-hi, b), (24, 38-lo, a))
            f.s.face([f.p(*p) for p in pts], 'paint', FOAM if i % 2 else color)
            f.s.face([f.p(x, y-.29, z) for x, y, z in reversed(pts)], 'paint', SKY)
            f.beam(pts[2], pts[3], .72 if j % 2 else .6, BLUE)
        f.beam((-32, 30, za), (24, 38, za), .83, FOAM)


def _vessel(f, tint):
    """Slim twin-hulled hydrofoil and a battened racing sail, moored stern-to."""
    for s in SIDES:
        f.tube((s*5, TIDE+.2, -11), (s*5, TIDE+.6, -14), 1.68, FOAM, 8, .94)
        f.tube((s*5, TIDE+.2, 11), (s*5, TIDE+.6, 18), 1.48, FOAM, 8, .46)
        f.tube((s*5, TIDE+.2, -11), (s*5, TIDE+.2, 11), 1.72, tint, 8, 1.43)
        f.tube((s*5, -1.4, -13.5), (s*7, .1, -15.5), .14, NAVY, 6)
        f.box(0, -.44, 6*s, 11.16, .58, 1.3, NAVY)
    f.box(0, -.66, 0, 8.3, .42, 12, INK)
    f.tube((0, -.72, 0), (0, 27, 0), .36, NAVY, 6, .14)
    for i in range(5):
        h, w = 25-4.85*i, 1.3+1.51*i
        f.beam((0, h, .16), (0, h, w), .38, NAVY)
        a = ((0, h, 0), (0, h, w), (0, h-4.85, w+1.51), (0, h-4.85, 0))
        for s in SIDES:
            f.s.face([f.p(.13*s, y, z) for x, y, z in a[::s]], 'paint', tint if i % 3 else FOAM)
    f.tube((0, 24, 0), (0, -.35, -9), .13, RED, 6)
    f.beam((0, -.26, 0), (0, .08, 9), .5, NAVY)


def _regatta(q):
    _deck(q, 614, 742, 612, 964, 'd4cdb7', [('right', 612, 704)])
    _deck(q, 840, 968, 612, 964, 'c3c1b3', [('left', 612, 704)])
    _deck(q, 742, 840, 612, 704, 'c3c1b3', [('left', 612, 704), ('right', 612, 704)])
    _rim(q.at(742, 0, 1), 707, 959)
    _rim(q.at(840, 0, 3), -959, -707)
    _rim(q.at(0, 704, 2), -840, -742)
    _finish(q.at(791, 810))
    _hangar(q.at(903, 699))
    _terrace(q.at(666, 718), RED)
    _terrace(q.at(910, 891, 2), BLUE)
    for x in (638, 948):
        _pylon(q, x, 628, 41)
        _pylon(q, x, 948, 53, RED)
    for x, s in ((742, 1), (840, -1)):
        for i, z in enumerate((728, 874, 921)):
            q.box(x+s*12, -1.35, z, 26, 2.4, 4, NAVY)
            q.box(x+s*12.5, -.06, z, 25.36, .38, 4.31, FOAM)
            for dx in (4, 22):
                q.tube((x+s*dx, TIDE-.5, z), (x+s*dx, .62, z), .58, RED, 8)
            _vessel(q.at(x+s*13, z+16), RED if (i == 1) == (s < 0) else BLUE)
    # Boat hoist and trolley rail facing the open sea.
    f = q.at(667, 894)
    for x in (-34, 34):
        f.box(x*.7, 31, 0, 2.36, 2.36, 56, RED)
        for z in (-28, 28):
            f.beam((x, 0, z*1.25), (x*.7, 31, z), 3, BLUE)
            f.box(x, .9, z*1.25, 6, 1.8, 6, INK)
    for z in (-28, 28):
        f.box(0, 31, z, 64, 3.67, 4.27, FOAM)
        f.box(0, 32.92, z, 66, .83, 4.37, RED)
        f.box(10, 31, z, 9, 6, 5.6, NAVY)
        for x in (8, 12):
            f.tube((x, 28, z), (x, 15, z), .26, SLATE, 6)
        f.box(10, 14, z, 9, 2.2, 3, BLUE)
    f.box(10, 14, 0, 4, 2.72, 58, RED)
    for x in (-22, -13, -4, 5, 14, 23):
        f.stripe(x, 0, .42, 97, FOAM)


def _tickets(f):
    """A fan of folded sunshades over the entrance booths and queue lanes."""
    for x in (-32, 32):
        for z in (-24, 0, 24):
            f.box(x, 3.31, z, 15, 6.62, 17, NAVY)
            f.box(x, 4.1, z, 15.32, 2.37, 17.18, SKY, 'glass')
            f.box(x, 6.66, z, 17.14, .73, 18, RED)
            f.box(x, 10.7, z, 2.48, 8.5, 2.48, BLUE)
    for i in range(8):
        z = i*10-40
        for s in SIDES:
            f.beam((42*s, 14.6, z), (0, (22 if i % 2 else 15), z), 1.3+s*.08, BLUE)
            a = (42*s, 14.6, z)
            b = (42*s, 14.6, z+10)
            c = (0, 15 if i % 2 else 22, z+10)
            d = (0, 22 if i % 2 else 15, z)
            for tri in ((a, b, c), (a, c, d)):
                pts = tri[::(-s)]
                f.s.face([f.p(*v) for v in pts], 'paint', RED if i % 4 == 1 else FOAM)
                f.s.face([f.p(x, y-.26, z) for x, y, z in reversed(pts)], 'paint', METAL)
    for s in SIDES:
        f.box(42*s, 14.5, 0, 1.18, 1.76, 81, BLUE)
        f.box(32*s, 14.42, 0, 1.84, 1.86, 81, NAVY)
        f.beam((42*s, 14.6, 40), (0, 15, 40), 1.32+s*.08, BLUE)
        for x in range(12, 22, 4):
            f.box(x*s, .82, 0, .6, 1.64, 58, FOAM)
            f.box(x*s, 1.73, 0, .63, .28, 58.11, BLUE)
    f.box(0, 15, 40, 36, 5.4, 2, INK)
    f.sign(0, 15, 41.15, 'ENTRY', 3.97)


def _pitlane(f, rng):
    """Clear span in front of staggered doors at the arena's service quay."""
    for i in range(12):
        x = -88+16*i
        color = (BLUE, RED, NAVY)[i//4]
        f.box(x, 5, 25, 15.7, 10, 14, color)
        f.box(x, 3.5, 17.94, 12, 7, .39, SKY)
        for k in range(5):
            f.box(x, k*1.35+.55, 17.64, 12.12, .18, .34, METAL)
        f.box(x, 8.36, 17.71, 11, .5, .66, FOAM)
        f.box(x, 10.36, 25, 15.83, .74, 14.5, FOAM)
        f.beam((x, 10.63, 18), (x, 13.8+i%3, -13), 15.95, color, depth=.72)
        for side in SIDES:
            f.beam((x+6*side, 10.64, 20), (x+6*side, 13.8+i%3, -13), .51, FOAM)
        f.box(x, 13.8+i%3, -13, 15.98, 1.36, 1.2, FOAM)
        f.stripe(x+7.82, 13, .25, 9, FOAM)
        if i % 3 == 1:
            f.box(x, .54, 12, 8, 1.08, 3.96, NAVY)
            f.box(x, 1.54, 12, 7.6, 1.44, 4, rng.choice((RED, FOAM, BLUE)))
            f.box(x+.9, 2.54, 12, 4.1, 1.05, 3.96, SKY)
    for x in range(-96, 97, 32):
        f.box(x, 7.82, -12, 1.12, 15.64, 1.44, RED)
        f.box(x, 1, -12, 2, 2, 2.04, NAVY)
    f.stripe(0, -8, 199, .58, FOAM)


def build(q, seed):
    """Append both event parcels. Keep the deployment-specific data upstream."""
    rng = Random(seed)
    for s in SIDES:
        _bank(q, s)
    _ribbon(q.at(200, 748))
    _bowl(q.at(374, 748), rng)
    _tickets(q.at(87, 673))
    _promenade(q.at(94, 839))
    _pitlane(q.at(374, 914), rng)
    _split(q.at(-200, 738))
    _stage(q.at(-393, 740))
    _garage(q.at(-389, 909), rng)
    _spiral(q.at(-96, 838))
    _hall(q.at(-96, 665))
    _regatta(q)


def lines(q):
    """Each span has its own physical overhead, approach and clear recovery."""
    def run(name, x, y, z, a, b, r, h, *, cross=False, lead=30, out=30):
        f = q.at(x, z, 3 if cross else 0)
        return Line('Pier '+name, tuple(f.p(0, y, i) for i in (a-lead, a, b, b+out)),
                    r, (f.p(0, y, 0), f.p(0, h, 0)))

    yield run('Ribbon span', 200, 6.5, 748, -16, 16, 5.5, 16, lead=172, out=220)
    yield run('Ribbon eye', 200, 61, 748, -12, 12, 4, 76, lead=72, out=87)
    yield run('Ribbon feeder', 151, 7, 748, -16, 16, 5, 16)
    yield run('Split timing tower', -200, 6.5, 738, -18, 18, 5.5, 16, lead=160, out=228)
    yield run('Broadcast suite', -200, 26, 738, -17, 17, 5.5, 36, lead=62, out=72)
    yield run('Camera pit', -193, 6.5, 738, -12, 22, 4.8, 16, cross=True, lead=25)
    yield run('Surge pitch', 374, 5, 660, -17, 193, 4, 11, lead=29, out=30)
    yield run('Surge concourse', 296, 5, 748, -21, 177, 4, 11, cross=True)
    yield run('Upper gallery', 444, 30, 748, -25, 25, 4, 45)
    yield run('Turnstiles', 87, 6, 673, -40, 40, 5, 18, lead=26)
    yield run('Boardwalk', 94, 4.5, 839, -63, 63, 3.5, 13)
    yield run('Pit lane', 374, 6, 914, -96, 96, 4.5, 16, cross=True)
    yield run('Echo trapdoor', -393, 3, 724, -32, 32, 2.25, 8)
    yield run('Lighting grid', -393, 37, 745, -25, 25, 4, 49)
    yield run('Stage front', -393, 18, 772, -19, 19, 4.5, 32, cross=True, lead=25, out=25)
    yield run('Paddock aisle', -389, 4, 909, -39, 39, 2.9, 10)
    yield run('Paddock transfer', -389, 12.5, 909, -35, 35, 3, 18, cross=True)
    yield run('Paddock upper', -389, 21.5, 909, -39, 39, 3.3, 28)
    yield run('Spiral entry', -119, 4, 871, -66, 7, 2.4, 11)
    yield run('Spiral climb', -75, 24.5, 804, -6, 68, 2.3, 32)
    yield run('Press entrance', -96, 4.8, 665, -38, 38, 3.25, 11, lead=25)
    yield run('Van transfer', -96, 4.5, 665, -43, 43, 3.5, 11, cross=True)
    yield run('Finish', 791, 6.5, 810, -14, 14, 5.5, 16, lead=65, out=131)
    yield run('Race marshal', 862, 6.5, 810, -14, 14, 5, 16)
    yield run('Sail loft', 879, 8, 699, -51, 51, 5.5, 21)
    yield run('Slipway', 903, 8, 699, -48, 48, 5, 21, cross=True)
    yield run('Western bleachers', 666, 5, 718, -46, 46, 3.6, 14)
    yield run('Viewing bay', 910, 24, 891, -45, 45, 4, 37)
    yield run('Lift sling', 677, 6, 894, -28, 28, 4.8, 16)
    yield run('Hoist traverse', 677, 6, 894, -23, 17, 4.5, 16, cross=True)
