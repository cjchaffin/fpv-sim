"""Estuary. Four quays, two tidal cuts and one 1 km square flight site.

Metres, Y up, Z south. Headings clockwise from north. Each bridge serves
both directions along its span and a perpendicular shipping lane.
"""
from math import cos, sin, tau, pi, ceil
from random import Random
from typing import NamedTuple

import estuary_coast


TIDE = -2.4
CHALK, FOAM, ALLOY = 'f5e3bd', 'f5f4df', 'a2ab9f'
SLATE, NAVY, GLAZE = '465966', '203b4d', '739da9'
COPPER, WAVE, OCHRE, JADE, RUBY = 'd96336', '308eaf', 'f1b32f', '339488', 'c63937'
PALETTE = (COPPER, WAVE, OCHRE, JADE)
PAD_NAMES = ('Foundry quay', 'Sail loft', 'Beacon steps', 'Sluice house')
IDS = ('foundry', 'loft', 'beacon', 'sluice')
BRIDGES = ('Copper span', 'Fan bridge', 'Beacon lock', 'Tide lift')
UNIT = ((1, 0), (0, 1), (-1, 0), (0, -1))


class Frame:
    """Build each quay in its launch frame. Positive Z points back inland."""
    def __init__(self, site, quarter, x, z):
        self.s = site
        self.k = quarter % 4
        self.c, self.t = UNIT[self.k]
        self.x, self.z = x, z
        self.tint = PALETTE[self.k]

    def p(self, x, y, z):
        return self.x+self.c*x-self.t*z, y, self.z+self.t*x+self.c*z

    def at(self, x, z, turn=0):
        a, _, b = self.p(x, 0, z)
        return Frame(self.s, self.k+turn, a, b)

    def box(self, x, y, z, w, h, d, color, mat='paint', solid=True):
        self.s.box(self.p(x, y, z), (d, h, w) if self.t else (w, h, d), mat, color, solid)

    def beam(self, a, b, width, color, mat='paint', depth=None):
        self.s.beam(self.p(*a), self.p(*b), width, width if depth is None else depth, mat, color)

    def tube(self, a, b, r, color, sides=10, top=None, mat='paint'):
        self.s.tube(self.p(*a), self.p(*b), r, mat, color, sides=sides, r2=top)

    def stripe(self, x, z, w, d, color, y=.012, mat='paint', solid=False):
        self.s.face([self.p(x-w/2, y, z+d/2), self.p(x+w/2, y, z+d/2),
                     self.p(x+w/2, y, z-d/2), self.p(x-w/2, y, z-d/2)], mat, color, solid)

    def sign(self, x, y, z, text, size, side=1, color=FOAM):
        self.s.label(self.p(x, y, z), text, size, (180 if side < 0 else 0)-90*self.k, color)


class Line(NamedTuple):
    """One distinct path with an approach, constrained section and recovery."""
    name: str
    points: tuple
    radius: float
    contact: tuple


def lines():
    for i in range(4):
        f = Frame(None, i, 0, 0).at(-200, 0)
        yield Line(BRIDGES[i], tuple(f.p(0, 6.5, z) for z in (160, 104, -104, -160)),
                   4.8, (f.p(0, 6.5, 0), f.p(0, 21, 0)))
        for name, frame, x, height, stations, radius, target in _district_lines(i, f.at(0, 200)):
            stations = tuple(frame.p(x, height, z) for z in stations)
            yield Line(name, stations, radius, (frame.p(x, height, target[2]), frame.p(*target)))
    for i, name in enumerate(('North cut', 'East cut')):
        f = Frame(None, i, 0, 0)
        yield Line(name, tuple(f.p(0, 6.5, z) for z in (430, 222, -222, -430)),
                   4.8, (f.p(0, 6.5, 200), f.p(0, 21, 200)))


def _surface(f, xa, xb, za, zb, height, mat, color):
    nx, nz = ceil((xb-xa)/80), ceil((zb-za)/80)
    w, d = (xb-xa)/nx, (zb-za)/nz
    for i in range(nx):
        for j in range(nz):
            f.stripe(xa+(i+.5)*w, za+(j+.5)*d, w, d, color, height, mat, True)


def _basin(s, *, offshore=False):
    f = Frame(s, 0, 0, 0)
    _surface(f, -560, 560, -44, 44, TIDE, 'water', WAVE)
    for side in (-1, 1):
        near, far = sorted((44*side, 560*side))
        _surface(f, -44, 44, near, far, TIDE, 'water', WAVE)
    for i in range(4):
        q = Frame(s, i, 0, 0)
        _surface(q, -560, -44, 44, 560, 0, 'asphalt' if i in (0, 3) else 'floor',
                 ('968f7f', 'e7d4ae', 'ded8bf', '91a99e')[i])
        for k in range(8):
            a, b = 44+64.5*k, 44+64.5*(k+1)
            for x, z, u, v in ((-b, 44, -a, 44), (-44, a, -44, b)):
                s.face([q.p(x, 0, z), q.p(u, 0, v), q.p(u, TIDE, v), q.p(x, TIDE, z)],
                       'wall', ALLOY)
        for u in (-484, -426, -368, -310, -252, -148, -96, -55):
            for x, z in ((u, 43.1), (-43.1, -u)):
                q.box(x, -.46, z, 1.8, 3.84, 1.8, SLATE)
                q.box(x, 1.56, z, 1.86, .24, 1.86, q.tint)
        for z in range(54, 493, 16):
            if abs(z-200) > 24:
                q.stripe(-z, 45.4, 10.8, .33, CHALK)
                q.stripe(-45.4, z, .33, 10.8, CHALK)
        # Outside the reset box each strip ends exactly at the next one.
        if not offshore:
            q.stripe(-680, 1240, 2480, 1360, WAVE, TIDE, 'water')


def _ring(f, x, y, z, r, color, width, *, horizontal=False, count=24):
    def p(n):
        a = tau*n/count
        u, v = r*cos(a), r*sin(a)
        return (x+u, y, z+v) if horizontal else (x+u, y+v, z)
    for n in range(count):
        f.beam(p(n), p(n+1), width, color)


def _crossing_details(f, i):
    """Service lights, bridge joints and speed cues beside the open flight tube."""
    for s in (-1, 1):
        # Recess the dark name plate between the gantry and its raised lettering.
        f.box(0, 16.47, s*101.109, 11.9, 1.48, .022, NAVY, solid=False)
        for t in (-1, 1):
            # Shoulder floodlights are tucked against the beam, outside the clear span.
            f.box(7.68*t, 16.36, 101.07*s, 2.38, .94, .21, SLATE)
            f.box(7.68*t, 16.36, 101.19*s, 1.72, .32, .07, CHALK, 'lamp', False)
            f.box(10.66*t, 13.48, 12.97*s, 2.28, .36, 1.13, NAVY)
            f.box(10.66*t, 13.25, 12.97*s, 1.72, .14, .67, FOAM, 'lamp', False)
            f.stripe(8.7*t, 21.98*s, .25, 43.94, FOAM, .013)
            for z in (57, 104):
                # Painted shoulder bars identify the two covered approaches.
                for n in range(6):
                    at = (z+1.35*n)*s
                    f.stripe(7.58*t, at, 1.56, .46, CHALK if n%2 else f.tint, .017)
            for z in (39, 93):
                f.stripe(5.1*t, z*s, 3.83, .23, CHALK, .016)
                f.stripe(6.96*t, (z+1.60)*s, .21, 3.12, CHALK, .016)
        for z in (43.7, 44.3):
            f.stripe(0, s*z, 18.4, .29, SLATE, .009)
        # White runway studs frame the two sectors through the underpass.
        for z in range(-40, 41, 10):
            f.stripe(s*8.02, z, .17, .42, FOAM, .019, 'lamp')
        if i==0:
            # The lower cable ends transfer into sockets on the pier or quay.
            for t in (-1, 1):
                for j in range(6):
                    z=t*(24+12*j)
                    x=13.98*s
                    f.box(x, .38, z, 1.84, .76, 2.19, ALLOY, 'wall')
                    f.box(x, .89, z, 1.46, .33, 1.77, COPPER)
                    f.box(x, 1.13, z, .86, .21, 1.29, NAVY)
        if i==3:
            # Backstays tie into A frames outside the two counterweights.
            for t in (-1, 1):
                for dz in (-5, 5):
                    f.beam((s*13, .42, t*(45+dz)), (s*13, 14, t*45), .83, JADE)
                    f.box(s*13, .31, t*(45+dz), 1.6, .62, 1.85, ALLOY, 'wall')
                f.box(s*13, 13.98, t*45, 1.38, 1., 1.4, RUBY)
                f.beam((s*13, 8, t*42.44), (s*13, 8, t*47.56), .4, SLATE)


def _bridge(f, i):
    """An elevated transverse opening also serves the ship lane below."""
    tint = f.tint
    f.box(0, -.73, 0, 29, 1.46, 88, ALLOY, 'wall')
    for s in (-1, 1):
        f.box(s*14.16, .23, 0, .68, .46, 88, FOAM)
        for z in (-32, 32):
            f.box(s*14.1, 1.12, z, .35, .42, 22, tint)
            for j in (-10, 0, 10):
                f.box(s*14.1, .8, z+j, .23, 1.1, .23, SLATE)
        for z in (-110, 110):
            f.stripe(s*8.7, z, .25, 130, FOAM)
        for z in range(-406, 407, 12):
            if abs(abs(z)-200) > 43:
                f.stripe(s*.23, z, .16, 6, CHALK)
        for z in (-100, -55, 55, 100):
            f.box(s*11.8, .6, z, 3.6, 1.2, 6, ALLOY, 'wall')
            f.beam((s*12, .8, z), (s*(10.1-i*.37), 14.4, z), 1.3, tint)
            f.beam((s*12, 1, z+2.54), (s*(10.1-i*.37), 14.4, z), .45, NAVY)
            for j in range(4):
                f.box(s*(11.8-j*.12), 2.1+.52*j, z, 1.57, .28, 1.55, FOAM)
        for z in (-13, 13):
            f.box(s*13, 7.2, z, 1.9, 14.4, 1.9, SLATE)
            f.box(s*13, 3, z, 2.1, 1.35, 2.1, tint)
        f.box(s*13, 14.82, 0, 1.9, 1.64, 27.6, tint)
        f.box(0, 14.82, s*13, 27.6, 1.64, 1.9, tint)
    f.box(0, 14.8, 0, 27.4, 1.3, 24.6, ALLOY, 'wall')
    for z in (-100, -55, 55, 100):
        h = 14.42 if abs(z) == 55 else 16.34
        f.box(0, h, z, 24.8, 1.85, 2.2, tint)
        f.box(0, h-.68, z, 24.5, .23, 2.28, FOAM)
        for x in (-10, 10):
            f.box(x, (14+h)*.5, z, 1.4, h-13.6, 1.41, tint)
    for s in (-1, 1):
        f.sign(0, 16.52, s*101.13, BRIDGES[i].upper(), 1.1, s)
        for z in (-36, 36):
            f.tube((s*13.1, -2.4, z), (s*13.1, .1, z), 1., NAVY, 8)
    if i == 0:
        for s in (-1, 1):
            for t in (-1, 1):
                f.beam((s*13, 15, t*13), (s*6, 68, t*5), 2.35, COPPER, depth=2.8)
                for j in range(6):
                    f.beam((s*(6.2+j*.29), 67-j*2.2, t*(5+j*.34)),
                           (s*13.98, .74, t*(24+12*j)), .235, CHALK)
                f.box(s*6, 68.4, t*5, 2.66, .8, 2.52, FOAM)
            f.box(0, 44.2, s*8.6, 17, 1.3, 1.58, SLATE)
    elif i == 1:
        for s in (-1, 1):
            for j in range(-4, 5):
                apex = (s*(9+abs(j)*1.5), 51-abs(j)*5.3, j*9)
                f.beam((s*12.65, 15, 0), apex, 1.12, WAVE if j%2 else FOAM, depth=2.1)
                if j > -4: f.beam(last, apex, .78, NAVY)
                last = apex
    elif i == 2:
        for s in (-1, 1):
            _ring(f, 0, 11.9, s*24, 11.35, OCHRE, 1.18)
            for t in (-1, 1):
                f.beam((s*12.95, 15, t*13), (s*7.5, 39, t*7.5), 1.7, FOAM)
                f.beam((s*10, .28, t*24), (s*8, 3.9, t*24), 1.34, SLATE)
        _ring(f, 0, 39, 0, 10.5, OCHRE, 1.55, horizontal=True)
        _ring(f, 0, 41, 0, 10.5, FOAM, .51, horizontal=True)
    else:
        for s in (-1, 1):
            for t in (-1, 1):
                f.box(s*13, 28, t*13, 2.07, 27, 2.07, JADE)
                f.tube((s*13-1.5, 40.5, t*13), (s*13+1.5, 40.5, t*13), 2.2, FOAM, 12)
                f.beam((s*13, 40, t*13), (s*13, 14, t*45), .32, NAVY)
                f.box(s*13, 28.8, t*8.17, 2.4, 9.7, 4.34, RUBY)
            f.box(0, 39.6, s*13, 25, 1.45, 2.15, SLATE)
            f.box(s*13, 39.6, 0, 1.63, 1.8, 26, JADE)
    for s in (-1, 1):
        f.stripe(s*2.4, 160, .21, 5.03, tint, .018)
        f.stripe(0, 160+s*2.42, 4.48, .18, tint, .018)
    f.stripe(0, 156.84, 2.7, .27, FOAM, .018)
    _crossing_details(f, i)


# Each district has an outer landmark, a shore workshop, an inner court,
# an open pier shed and a low perimeter passage. The routes use fixed
# coordinates. Seeded changes stay outside each of those volumes.
ROUTES = (
    ('Kiln tunnel', 'Blast gallery', 'Mould shop', 'Scrap hoists', 'Ladle court', 'Fuel line'),
    ('Keel run', 'Rigging deck', 'Canvas shop', 'Mast racks', 'Regatta court', 'Spar line'),
    ('Lantern walk', 'Watch passage', 'Rescue hall', 'Beach huts', 'Signal court', 'Lifeboat launch'),
    ('Wheel trench', 'Axle bore', 'Pump shop', 'Valve racks', 'Lock court', 'Siphon line'),
)


def _district_lines(i, q):
    names = ROUTES[i]
    yield BOATS[i], q.at(-137, -173, 1), 0, 3.6, (76, 39, -39, -76), 2.1, (0, 10, 0)
    yield HIGH[i], q.at(36, 145), 0, 16, (85, 40, -40, -85), 3.4, (0, 24, 0)
    heart = q.at(-135, 135)
    yield names[0], heart, 0, 6.5, (115, 58, -58, -109), 3.25, (0, 20, 48)
    # Fly across the centre of each tall structure at a different level.
    level = (21, 19, 24, 28)[i]
    yield names[1], heart.at(0, 0, 1), 0, level, (94, 41, -41, -96), 3.3, (0, level+9, 34)
    yield names[2], q.at(-135, -91, 1), 0, 4.4, (96, 50, -50, -91), 2.35, (0, 14, 0)
    yield names[3], q.at(91, 137), 0, 4., (108, 48, -48, -104), 2.1, (0, 13, 0)
    yield names[4], q.at(88, -88, 1), 0, 5.5, (55, 28, -28, -55), 2.35, (0, 16, 0)
    yield names[5], q.at(-245, 106), 0, 3.1, (103, 41, -41, -93), 1.4, (0, 10, 0)


def _windows(f, x, y, z, w, h, side, n=5, color=GLAZE):
    """Inset window lights on a solid facade, normal facing the street."""
    for i in range(n):
        c = x+(i-(n-1)*.5)*w/n
        a = .428*w/n*side
        f.s.face([f.p(c-a, y-h/2, z), f.p(c+a, y-h/2, z),
                  f.p(c+a, y+h/2, z), f.p(c-a, y+h/2, z)], 'glass', color, False)


def _loft(f, x, z, w, d, h, color, rng, mat='clad'):
    """A service building with a complete collision hull and a flat roof."""
    f.box(x, h*.5, z, w, h, d, color, mat)
    f.box(x, h+.33, z, w+1, .66, d+1, CHALK)
    for s in (-1, 1):
        edge = z+s*(d*.5+.028)
        for level in range(6, int(h)-1, 4):
            _windows(f, x, level, edge, w-2, 1.77, s, max(3, int(w/4)),
                     rng.choice((GLAZE, '97b7cc', '507087')))
        f.box(x-w*.21, 2.18, edge+s*.06, w*.39, 4.36, .23, SLATE)
        f.box(x-w*.21, 4.54, edge+s*.97, w*.42, .22, 2., color)
        f.box(x+w*.24, 1.48, edge+s*.03, 1.66, 2.96, .14, NAVY)
    f.box(x-w*.22, h+1.44, z, w*.28, 1.64, d*.39, ALLOY)
    f.box(x+w*.21, h+1.24, z+d*.17, 3.9, 1.16, 4.4, SLATE)


def _workshop(f, i, rng):
    """A cross-aisle with both ends open. The gull wings change by quay."""
    tone = PALETTE[i]
    y = (9.4, 8.9, 10.8, 11.6)[i]
    rise = 4.3 if i == 1 else .85
    for s in (-1, 1):
        _loft(f, s*23, 0, 23, 87, (16, 12, 20, 24)[i], tone, rng,
              'brick' if i == 0 else 'clad')
        for j in range(-3, 4):
            z = j*14
            f.box(s*9.34, y*.5, z, .68, y, .68, SLATE)
            f.box(s*9.34, 1.31, z, .91, 2.62, .92, tone)
            f.beam((s*9.34, y*.64, z), (s*5.52, y, z), .51, SLATE)
            f.beam((s*10.4, y, z), (0, y+rise, z), .68, CHALK)
            if s < 0 and (j == 0 or abs(j) == 3):
                f.box(0, y-.23, z, 21, .62, .87, tone)
            if j % 2:
                for n in range(4):
                    f.box(s*8.64, .51+n*1.01, z-3.6, 1.98, .96, 2.6,
                          rng.choice((ALLOY, CHALK, tone)))
        for j in range(6):
            z = j*14-35
            f.beam((s*10.4, y+.36, z), (s*.7, y+.36+.94*rise, z), 14.16, ALLOY, depth=.21)
        f.stripe(s*5.65, 0, .19, 111, tone)
    f.sign(0, y-.16, 42.46, ROUTES[i][2].upper(), .52)


def _shore(f, i, rng):
    """Stacking racks with four transverse escape aisles and five gantries."""
    tint = PALETTE[i]
    for s in (-1, 1):
        for j in range(-2, 3):
            z = j*21
            f.box(s*9, 4, z, .8, 8, .9, NAVY)
            f.box(s*9, 1, z, 1.3, 2, 1.3, OCHRE)
            f.beam((s*9, 4.94, z), (s*5, 8, z), .55, tint)
            if s < 0:
                f.box(0, 8.7, z, 21.6, 1.4, 1.5, tint)
                f.box(0, 8.15, z, 21, .25, 1.55, FOAM)
            if i in (0, 3):
                for n in range(3):
                    f.box(s*(14+n*4.8), 3.1, z, 4, 6.2, 12, rng.choice((tint, ALLOY, FOAM)), 'clad')
            elif i == 1:
                for n in range(3):
                    x = s*(15+n*5)
                    f.tube((x, 0, z), (x, rng.randint(14, 42), z), .44, FOAM, 7, .19)
                f.box(s*20, 1.41, z, 14, 2.82, 9, WAVE)
            else:
                _loft(f, s*21.8, z, 19, 12, 7, rng.choice((FOAM, OCHRE)), rng)
        f.box(s*9, 8.6, 0, 1., 1.28, 91, SLATE)
        f.stripe(s*6.21, 0, .18, 111, FOAM)
    if i == 0:
        for z in (-21, 21):
            f.box(0, 11.2, z, 5.4, 3.8, 4.2, OCHRE)
            f.box(0, 11.6, z, 5.56, 1.1, 4.4, NAVY)
    elif i == 3:
        for x in (-3.6, 3.6):
            f.tube((x, 11.35, -45), (x, 11.35, 45), 1.94, JADE, 12)
            for z in (-36, -13, 13, 36):
                f.tube((x, 11.35, z-.36), (x, 11.35, z+.36), 2.34, RUBY, 12)


def _court(f, i):
    """Freestanding markers for the inside corners of the four quays."""
    tint = PALETTE[i]
    for z in (-22, 0, 22):
        for s in (-1, 1):
            f.box(s*10, .43, z, 3.1, .86, 5.3, SLATE, 'wall')
            f.beam((s*10, .72, z), (s*(7.3+i), 11.6, z), 1.33, tint)
        f.box(0, 12, z, 22.4, 1.02, 2., FOAM)
        if i == 0:
            f.tube((0, 12.5, z), (0, 18, z), 4.6, COPPER, 12, 6.)
            f.tube((0, 18, z), (0, 18.42, z), 6.2, SLATE, 12)
        elif i == 1:
            for s in (-1, 1):
                f.beam((0, 12, z), (s*13, 29, z+5), 1.1, WAVE)
                f.beam((s*9, 12, z), (s*13, 29, z+5), .64, CHALK)
        elif i == 2:
            _ring(f, 0, 20, z, 7.7, OCHRE, 1.2, count=16)
            f.beam((-5.4, 14.6, z), (5.4, 25.4, z), .88, RUBY)
        else:
            for s in (-1, 1):
                f.tube((s*7, 12, z), (s*7, 21, z), 1.35, JADE)
                f.box(s*7, 21.4, z, 5.3, .98, 4.1, RUBY)
    for s in (-1, 1):
        f.stripe(s*4.2, 0, .24, 64, tint)
        f.box(s*22, .45, 0, 4.3, .9, 52, CHALK, 'wall')
        for z in range(-22, 23, 11):
            f.box(s*22, 1.46, z, 2.4, 1.12, 7.6, ALLOY)
            f.box(s*22, 2.13, z, 2.63, .24, 8, tint)


def _perimeter(f, i):
    """Lowest route on each quay. Every frame has an escape to either side."""
    color = PALETTE[i]
    for j in range(-3, 4):
        z = j*12
        shift = (.84 if j%2 else -.84)*(1 if i%2 else -1)
        for s in (-1, 1):
            edge = shift+s*4.35
            f.box(edge, 3.01, z, .48, 6.02, .57, SLATE)
            f.box(edge, .55, z, .98, 1.1, 1.2, color)
            f.beam((edge, 3.36, z), (shift+s*2.1, 6, z), .36, CHALK)
        f.box(shift, 6.3, z, 11.3, .7, 1., color)
    for s in (-1, 1):
        f.tube((s*3.2, 7.52, -42), (s*3.2, 7.52, 42), .94, color)
        for z in (-34, -18, 18, 34):
            f.tube((s*3.2, 7.52, z-.45), (s*3.2, 7.52, z+.45), 1.25, ALLOY)
        f.stripe(s*2.2, 0, .14, 92, CHALK)


def _edges(q, i, rng):
    """Complete the perimeter and make the open radii at the corners readable."""
    tone = q.tint
    for s in (-1, 1):
        for z in (67, 132, 210, 266):
            q.stripe(s*8.7, z, .21, 40, CHALK)
            q.stripe(-z, s*8.7, 40, .21, CHALK)
    # Mid-rise service blocks frame the outer recovery pockets.
    for j, (x, z, w, d) in enumerate((
            (-268, -85, 40, 72), (-246, 248, 57, 36), (-182, 252, 27, 48),
            (-70, 251, 38, 53), (67, 251, 42, 44), (125, 254, 31, 38),
            (-45, 66, 24, 29), (-57, 170, 35, 31), (-49, -61, 25, 28))):
        h = 4*rng.randint(3, 9)
        _loft(q, x, z, w, d, h, rng.choice((tone, ALLOY, NAVY, FOAM)), rng,
              'brick' if i == 0 else 'clad')
        if j in (0, 4):
            q.box(x, h+12, z, w*.62, 24., d*.54, tone, "clad")
            q.box(x, h+24.35, z, w*.64, .7, d*.56, CHALK)
    for x in (-224, -206):
        for z in (-29, 35):
            h = rng.randint(7, 14)
            q.tube((x, 0, z), (x, h, z), 6.62, tone, 12)
            q.tube((x, h, z), (x, h+.4, z), 6.92, CHALK, 12)
    for x, z in ((121, 31), (137, 56), (-276, 169), (40, -128)):
        q.box(x, .84, z, 4., 1.68, 4., SLATE, 'wall')
        q.tube((x, 1.68, z), (x, 21, z), .42, NAVY, 8, .24)
        q.box(x, 20.84, z, 9., .62, .62, tone)
        for s in (-1, 1):
            q.box(x+3.4*s, 20.54, z, 1.94, .55, 1.62, FOAM)


def _kiln(f):
    """Four tapered furnaces. A square throat stays open between the flues."""
    for s in (-1, 1):
        for t in (-1, 1):
            x, z = s*29, t*28
            top = 88 if s*t > 0 else 62
            f.tube((x, 0, z), (x, 34, z), 13.2, 'b37c58', 16, 10.4, 'brick')
            f.tube((x, 34, z), (x, top, z), 10.4, COPPER, 14, 5.4)
            for y, r in ((10, 12.84), (25, 11.5), (34, 11.2), (top, 5.86)):
                f.tube((x, y, z), (x, y+1.02, z), r, CHALK, 14)
            f.tube((x, top+1.03, z), (x, top+1.37, z), 4.87, NAVY, 14)
            f.beam((s*15, 9, t*15), (s*10, 82, t*10), 1.75, SLATE)
            f.beam((x, 46, z), (s*12, 36, t*12), 2.4, ALLOY)
        for j in range(6):
            y, u = 16+j*13, 15-j
            f.box(0, y, s*u, u*2.12, 1.14, 1.37, COPPER)
            f.box(s*u, y, 0, 1.37, 1.14, u*2.12, COPPER)
        for z in (-36, 36):
            f.beam((s*43, 0, z), (s*29, 30, z), 2.1, NAVY)


def _sails(f):
    """Open keel shed with alternating folded ribs and deep canvas panels."""
    for j, z in enumerate((-46, -31, -16, 16, 31, 46)):
        h = (34, 51, 69, 64, 47, 33)[j]
        for s in (-1, 1):
            toe = (s*43, .9, z)
            knee = (s*24, 28, z)
            peak = (s*3, h, z)
            f.beam(toe, knee, 1.64, WAVE)
            f.beam(knee, peak, 1.38, NAVY)
            f.beam((s*39, 10, z), (s*2.6, h-3.3, z), .57, ALLOY)
            f.box(s*43, 1.01, z, 4.61, 2.02, 5, ALLOY, 'wall')
            # This upper section is a physical sail, with a gap between panels.
            if abs(z) != 16:
                f.beam((s*24, 28, z+4.94), (s*3, h, z+4.94), 9.42, FOAM, depth=.42)
            f.beam((s*24, 28, z), (s*14, 1.2, z), .95, CHALK)
            f.box(s*14, .63, z, 3.6, 1.26, 3.6, NAVY)
        f.box(0, h, z, 7, 1.44, 1.44, WAVE)
    for s in (-1, 1):
        f.box(s*24, 28, 0, 1.45, 1.48, 96.3, WAVE)
        for x in (17, 30):
            f.beam((s*x, 8, -16), (s*x, 8, 16), .74, ALLOY)
    _ring(f, 0, 65, 0, 15.7, WAVE, 1.18, horizontal=True)


def _beacon(f):
    """A four-legged open lighthouse with a striped dive well and viewing deck."""
    for s in (-1, 1):
        for t in (-1, 1):
            f.beam((s*22, 0, t*22), (s*10.5, 114, t*10.5), 4.2, FOAM, depth=3.6)
            for n in range(4):
                v = 19.47-2.4*n
                y = 25+24*n
                f.beam((s*v, y, t*v), (s*(v-.87), y+8.6, t*(v-.87)), 4.38, RUBY, depth=3.82)
        for h in (31, 62, 93, 114):
            w = 22-h*.10
            f.box(0, h, s*w, 2*w, 1.8, 2.6, CHALK)
            f.box(s*w, h, 0, 2.6, 1.8, 2*w, CHALK)
        for z in (-37, 37):
            f.box(s*18, 5, z, 14, 10, 9, FOAM, 'wall')
            f.box(s*18, 10.3, z, 15, .6, 10, OCHRE)
    for height, radius, width, tone in ((111, 14.2, 2.44, NAVY), (114, 14, 1.3, RUBY),
                                       (124, 14, 1.67, OCHRE), (127, 12.8, 2., FOAM)):
        _ring(f, 0, height, 0, radius, tone, width, horizontal=True, count=20)
    for i in range(10):
        a = tau*i/10
        x, z = 14*cos(a), 14*sin(a)
        f.tube((x, 111, z), (x, 127, z), .66, NAVY, 6)
        f.tube((x, 116, z), (x, 122, z), .88, OCHRE, 8, mat='lamp')


def _wheels(f):
    """The two paddle wheels are static. Their open hubs align east to west locally."""
    cross = f.at(0, 0, 1)
    for side in (-1, 1):
        z = side*24
        _ring(cross, 0, 28, z, 24, JADE, 2.35)
        _ring(cross, 0, 28, z, 7.6, RUBY, 1.88)
        for j in range(16):
            angle = j*tau/16
            a, b = cos(angle), sin(angle)
            cross.beam((a*8, 28+b*8, z), (a*24, 28+b*24, z), 1.26, FOAM)
            cross.beam((a*25, 28+b*25, z-4.2), (a*25, 28+b*25, z+4.2), 2.3, RUBY, depth=2.35)
        for s in (-1, 1):
            cross.beam((s*17, 0, z), (s*6.5, 27, z), 2.2, NAVY)
            cross.box(s*17, .9, z, 7, 1.8, 7, ALLOY, 'wall')
    for z in (-34, 34):
        f.box(0, 26, z, 57, 1.2, 6, ALLOY, 'wall')
        for s in (-1, 1):
            f.box(s*22, 13, z, 3, 26, 4, SLATE)
            f.box(s*22, 30, z, 14, 7, 6, JADE, 'clad')


def _landmark(f, i):
    tint = PALETTE[i]
    level = (21, 19, 24, 28)[i]
    for s in (-1, 1):
        f.box(0, 14, 48*s, 32, 2.8, 4.6, tint)
        f.sign(0, 14, 50.38*s, ROUTES[i][0].upper(), 1.67, s)
        f.box(34*s, level+6.4, 0, 5, 1.8, 20.4, tint)
        f.box(34*s, level-6.3, 0, 5.8, 1.7, 20.4, ALLOY)
        for t in (-1, 1):
            f.box(t*14, 7, 48*s, 1.74, 14, 3.6, SLATE)
            f.box(s*34, (level+6)*.5, t*9, 2, level+6, 2, SLATE)
        for j in range(-6, 7):
            f.stripe(6.2*s, j*12, .23, 8, tint)
    (_kiln, _sails, _beacon, _wheels)[i](f)


BOATS = ('Coal lighter', 'Race tender', 'Rescue barge', 'Turbine scow')
HIGH = ('Overhead pour', 'Sail frames', 'Semaphore', 'Upper gates')


def _workboat(f, i):
    """An open-deck vessel with three loading arches and an offset wheelhouse."""
    tone = PALETTE[i]
    f.box(0, -1.15, 0, 19, 3.5, 64, NAVY)
    for s in (-1, 1):
        f.box(0, -1.13, 34*s, 16, 3.46, 4, NAVY)
        f.box(0, -1.14, 37.2*s, 10.4, 3.48, 2.4, tone)
        f.box(9.5*s, .13, 0, .14, .34, 63.9, tone)
        f.box(9.3*s, 1.04, 0, .26, .88, 63.8, FOAM)
        for z in (-28, -16, -4, 8, 20, 28):
            f.tube((8.3*s, .55, z), (8.3*s, 1.63, z), .43, SLATE, 8)
        f.stripe(3.65*s, 0, .16, 60.4, OCHRE, .616)
    for z in (-22, 0, 22):
        for s in (-1, 1):
            f.box(5.45*s, 4.61, z, .63, 8, .84, tone)
            f.beam((5.45*s, 5.5, z), (2.5*s, 8.1, z), .47, FOAM)
        f.box(0, 8.54, z, 11.54, .97, 1.54, tone)
        f.box(0, 7.8, z, 2.65, .62, 1.58, OCHRE)
    x = -6.45
    f.box(x, 3.42, 12, 4.16, 5.7, 12, FOAM)
    f.box(x, 5.02, 12, 4.29, 1.74, 12.21, GLAZE, 'glass')
    f.box(x, 6.55, 12, 4.63, .46, 12.44, FOAM)
    f.box(x, 11, 12, .36, 9, .38, NAVY)
    f.box(x, 14.4, 12, 5.6, .34, .42, tone)
    for n in range(3):
        f.box(6.76, 1.72, n*6-15, 4., 2.24, 5.46, (CHALK, tone, SLATE)[n], 'clad')
    for s in (-1, 1):
        f.sign(0, 8.55, 22.82*s, BOATS[i].upper(), .68, s)
    # A pair of buoys in each direction points to the open deck.
    for z in (-60, 60):
        for s in (-1, 1):
            x = 8.3*s
            f.tube((x, TIDE-.26, z), (x, -.81, z), 1.29, RUBY if s < 0 else JADE, 8, .92)
            f.tube((x, -.81, z), (x, .7, z), .74, FOAM, 8, .26)


def _high(f, i):
    """A high lateral weave with a second continuous opening under the sill."""
    tone = PALETTE[i]
    for j, z in enumerate((-34, -17, 0, 17, 34)):
        offset = (2.2 if j%2 else -2.2)*(-1 if i%2 else 1)
        f.box(offset, 10., z, 19.1, 1.24, 1.8, SLATE)
        f.box(offset, 22., z, 19.1, 1.24, 1.8, tone)
        for s in (-1, 1):
            x = offset+8.8*s
            f.box(x, 10.85, z, 1.12, 21.7, 1.35, tone)
            f.box(x, 1., z, 2., 2., 3.78, ALLOY, 'wall')
            f.beam((x, 17.1, z), (x-4.2*s, 22, z), .58, CHALK)
            f.beam((x, 4, z), (x-4.2*s, 10, z), .62, SLATE)
            if i in (0, 2):
                f.beam((x, 22, z), (offset, 27.+j, z), .79, tone)
            else:
                f.box(x, 23.6+j*.5, z, .7, 4.4+j, .7, NAVY)
                f.box(x, 26+j, z, 1.3, .72, 1.3, CHALK)
        f.box(offset, 10.08, z, 4.8, .46, 1.84, FOAM)


def _wayfinding(q, i):
    # Dashed 35 m turn and bands in the colour of the next bridge.
    for j in range(16):
        a, b = pi*j/32, pi*(j+.8)/32
        for r, w, tone in ((28, .32, CHALK), (35, .68, q.tint), (42, .32, CHALK)):
            points = [q.p(35-d*sin(t), .018, -35+d*cos(t))
                      for d, t in ((r, a), (r+w, a), (r+w, b), (r, b))]
            q.s.face(points[::-1], 'paint', tone, False)
    # The inside and outside arrows follow the bank. Each is a flat
    # paint layer on the road. The straight continuation stays flyable.
    for n in (2, 5, 8, 11, 14):
        theta = pi*n/32
        for radius in (30.5, 39.8):
            def point(forward, right):
                r = radius-right
                return q.p(35-r*sin(theta)+forward*cos(theta), .022,
                           -35+r*cos(theta)+forward*sin(theta))
            for side in (-1,1):
                points = [point(v, side*d) for v,d in ((-1.47,1.38),(-.60,1.38),(1.52,0),(.65,0))]
                q.s.face(points if side<0 else points[::-1], 'paint', q.tint, False)
    for s in (-1, 1):
        f = q.at(0, -200)
        f.box(s*16, 2.11, 116, 3.32, 4.22, .84, NAVY)
        f.box(s*16, 4.45, 116, 3.44, .46, 1.06, q.tint)
        f.sign(s*16, 2.18, 116.47, '%02d' % (i+1), 2.11)
        crossing = f.at(0, 0, 1)
        crossing.sign(0, 14.8, 14.04*s, 'NORTH CUT' if i%2 else 'EAST CUT', 1.1, s)


def _district(site, seed, i):
    q = Frame(site, i, 0, 0).at(-200, 200)
    rng = Random(seed+782+i)
    _workshop(q.at(-135, -91, 1), i, rng)
    _shore(q.at(91, 137), i, rng)
    _court(q.at(88, -88, 1), i)
    _perimeter(q.at(-245, 106), i)
    _landmark(q.at(-135, 135), i)
    _edges(q, i, rng)
    _workboat(q.at(-137, -173, 1), i)
    _high(q.at(36, 145), i)
    _wayfinding(q, i)


def _group(site):
    """Merge adjacent 64 m cells by material without changing a vertex."""
    groups = {}
    for (i, j, mat), b in sorted(site.chunks.items()):
        key = (i//2, j//2, mat)
        if key not in groups:
            groups[key] = b
            continue
        out = groups[key]
        offset = len(out.p)//3
        out.p.extend(b.p)
        out.n.extend(b.n)
        out.uv.extend(b.uv)
        out.colors.extend(b.colors)
        out.solid.extend(offset+n for n in b.solid)
        out.decor.extend(offset+n for n in b.decor)
    site.chunks.clear()
    site.chunks.update(groups)


def _layout(site, seed, *, offshore=False):
    _basin(site, offshore=offshore)
    if not offshore:
        estuary_coast.build(site, seed)
    site.views.extend([
        ['estuary', -95, 106, 113, 116, 18, -112, 68],
        ['confluence', -38, 29, 17, 164, 12, -19, 76],
        ['return', -200, 6.5, 127, -200, 8, -120, 74],
    ])
    approach = ('Stay under the copper cables.', 'Aim below the white ribs.',
                'Thread both yellow hoops.', 'Fly under the counterweights.')
    for i in range(4):
        f = Frame(site, i, 0, 0).at(-200, 0)
        _bridge(f, i)
        _district(site, seed, i)
        site.pads.append([IDS[i], PAD_NAMES[i], *f.p(0, .072, 160), i*90,
                          BRIDGES[i].upper(), approach[i],
                          'Turn right at the next quay.'])
        site.views.append([IDS[i], *f.p(-27, 20, 127), *f.p(0, 14, 0), 68])
        landmark = f.at(-135, 335)
        name = ('furnace', 'canvas', 'watch', 'paddle')[i]
        site.views.append([name, *landmark.p(-6, 35, 91), *landmark.p(0, 29, 0), 74])
        site.test(IDS[i]+' shaft', landmark.p(0, 158, 0), landmark.p(0, 6.5, 0), 3.0)
        site.test(IDS[i]+' express', f.p(0, 6.5, 430), f.p(0, 6.5, -430), 4.8)
        site.test(IDS[i]+' launch', f.p(0, .75, 160), f.p(0, 6.5, 116), .66)
        site.test(IDS[i]+' deck', f.p(0, 5, 0), f.p(0, -1, 0), .13, False)
    import estuary_port
    estuary_port.build(site, seed)
    site.test('water contact', (0, 4, 0), (0, -3, 0), .11, False)
    for route in lines():
        site.test(route.name, route.points[0], route.points[-1], route.radius)
        site.test(route.name+' edge', *route.contact, .13, False)


def build(site, seed):
    _layout(site, seed)
    _group(site)
