"""Violet City. A night market, station, observatory and two flight boulevards.

Positions are metres, +Z south. Buildings share a street grid. The seed changes
the skyline and windows, never the launch pads or the structures on a line.
"""
from math import cos, sin, sqrt, tau
from random import Random


CYAN = '34e5ff'
PINK = 'ff389d'
VIOLET = 'ad67ff'
GOLD = 'ffac56'
FROST = 'e4f8ff'
INK = '253054'
STEEL = '6b769a'
PEARL = 'c2cbeb'
INDIGO = '534980'
GLASS = ('718dc1', '95aecf', '8483c3', '8c91bc')
# The lamp shader reads linear RGB. Window panes sit well below the luminous
# tubes in the foreground. Dark panes are simply the underlying glass.
WINDOWS = ('6e94c1', '496c9f', '9a7d95', '7064a3', '608896', '9b806f')
AVENUES = (-240, -184, -104, -48, 0, 40, 88, 136, 192, 240)
STREETS = (-240, -178, -94, 0, 36, 100, 174, 240)


def _paint(site, x, z, w, d, color, *, y=0., material='paint'):
    """A flush road marking, inlay or wet patch. No duplicate contact plane."""
    site.face([(x-w/2, y+.009, z+d/2), (x+w/2, y+.009, z+d/2),
               (x+w/2, y+.009, z-d/2), (x-w/2, y+.009, z-d/2)], material, color, False)


def _panel(site, x, y, z, w, h, color, *, side=False, sign=1, material='lamp'):
    """Thin facade details. Face outward with normals along X or Z."""
    u = w*.5*sign
    a, b = y-h*.5, y+h*.5
    if side:
        face = [(x, a, z+u), (x, a, z-u), (x, b, z-u), (x, b, z+u)]
    else:
        face = [(x-u, a, z), (x+u, a, z), (x+u, b, z), (x-u, b, z)]
    site.face(face, material, color, False)


def _windows(site, rng, x, z, w, d, bottom, top, *, distant=False):
    """Break lit floors into runs of adjacent offices, with occasional blinds."""
    for side in (False, True):
        span = d if side else w
        cells = max(3, round(span/(7.5 if distant else 3.8)))
        pitch = (span-1.5)/cells
        for s in (-1, 1):
            if distant and (x if side else z)*s > 0:
                continue
            for row in range(int((top-bottom)/4)):
                if (distant and not row % 3) or rng.random() < .17:
                    continue
                y = bottom+row*4+1.95
                tint = rng.choice(WINDOWS)
                i = rng.randint(0, 1)
                while i < cells:
                    n = min(cells-i, rng.choice((1, 1, 2, 3)))
                    u = (i+.5*n-.5*cells)*pitch
                    a = x+(s*(w*.5+.026) if side else u)
                    b = z+(u if side else s*(d*.5+.026))
                    _panel(site, a, y, b, n*pitch-.44, rng.choice((1.15, 1.85, 2.1)),
                           tint, side=side, sign=s)
                    i += n+rng.randint(1, 3)


def _tower(site, rng, x, z, w, d, base, top, accent, *, near=False):
    """Continuous opaque shell, inset lights, slab bands and a flat solid roof."""
    site.box((x, (base+top-.3)/2, z), (w, top-base-.3, d), 'glass', rng.choice(GLASS))
    _windows(site, rng, x, z, w, d, base, top)
    site.box((x, top-.15, z), (w+.46, .3, d+.46), 'floor', PEARL)
    for k in range(1, int((top-base)/4)):
        y = base+4*k
        if near or not k % 3:
            site.box((x, y, z), (w+.22, .27, d+.22), 'paint', STEEL)
        if not k % 6:
            site.box((x, y+.22, z), (w+.24, .14, d+.24), 'lamp', accent)
    for s in (-1, 1):
        for t in (-1, 1):
            a, b = x+s*(w/2-.12), z+t*(d/2-.12)
            site.box((a, (top+base)/2, b), (.76, top-base, .76), 'paint', PEARL)
            if near:
                site.box((a, (top+base)/2, b+t*.41), (.18, top-base, .10), 'lamp', accent)
        if near:
            for offset in (-.29, -.12, .12, .29):
                site.box((x+w*offset, (base+top)/2, z+s*d*.5),
                         (.18, top-base, .48), 'paint', INK)


def _rooftop(site, x, z, w, d, top, color):
    """Air handlers and a screened stairwell leave a path down the centre."""
    site.box((x-w*.26, top+1.54, z), (w*.24, 3.08, d*.65), 'clad', STEEL)
    site.box((x-w*.26, top+3.17, z), (w*.24+.4, .18, d*.65+.4), 'paint', PEARL)
    for s in (-1, 1):
        a, b = x+w*.23, z+s*d*.2
        site.box((a, top+.7, b), (3.8, 1.4, 3.8), 'iron', PEARL)
        site.tube((a, top+1.4, b), (a, top+1.63, b), 1.34, 'paint', INK, sides=10)
        site.box((x, top-.58, z+s*(d*.5+.085)), (w*.78, .18, .17), 'lamp', color)


def _streets(site):
    for x in range(-288, 288, 32):
        for z in range(-288, 288, 32):
            site.face([(x, 0, z+32), (x+32, 0, z+32), (x+32, 0, z), (x, 0, z)], 'asphalt', '8896c2')
    # Continue the streets beneath the skyline beyond the reset boundary.
    for s in (-1, 1):
        a, b = 288*s, 980*s
        site.face([(a, 0, b), (b, 0, b), (b, 0, -b), (a, 0, -b)], 'asphalt', STEEL)
        site.face([(-a, 0, b), (a, 0, b), (a, 0, a), (-a, 0, a)], 'asphalt', STEEL)
    for x in AVENUES:
        for lo, hi in zip(STREETS, STREETS[1:]):
            mid = (lo+hi)*.5
            for s in (-1, 1):
                _paint(site, x+s*6.6, mid, .17, hi-lo-15, PEARL)
                # Wet patches follow the continuous asphalt material.
                for z in range(lo+11, hi-10, 7):
                    _paint(site, x+s*.15, z, .12, 3.2, GOLD)
            if abs(x) <= 136 and x not in (0, 88):
                for i in range(-5, 6):
                    _paint(site, x+i*1.1, lo+8, .56, 3.5, PEARL, y=.004)
    for z in STREETS:
        for left, right in zip(AVENUES, AVENUES[1:]):
            for s in (-1, 1):
                _paint(site, (left+right)*.5, z+s*6.6, right-left-15, .18, PEARL)
            for x in range(left+12, right-9, 8):
                _paint(site, x, z, 3.8, .22, GOLD)
    for x in (0, 88):
        for s in (-1, 1):
            for z in range(-170, 161, 6):
                if x == 88 and 52 <= z < 122:
                    continue
                color = '4d81a1' if s < 0 else '9b5079'
                _paint(site, x+s*5.7, z, .13, 4.45, color, y=.005, material='lamp')


def _awning(site, x, z, width, color):
    """Deep open sidewalk with recessed doors and a lit marquee."""
    site.box((x, 4.95, z+1.68), (width, .42, 3.8), 'paint', INDIGO)
    site.box((x, 4.92, z+3.65), (width-.2, .16, .16), 'lamp', color)
    for s in (-1, 1):
        site.box((x+s*(width*.5-.4), 2.45, z+3.15), (.38, 4.9, .38), 'paint', STEEL)
        site.box((x+s*1.16, 2.08, z+.18), (2.26, 4., .28), 'glass', PEARL)
        site.box((x+s*.28, 1.28, z+.38), (.08, 1.05, .13), 'iron', FROST)
        site.box((x+s*2.47, 2.18, z+.19), (.1, 4.3, .18), 'lamp', color)


def _blocks(site, seed):
    """Fixed city lots, random stepped crowns. Leave the hand-built blocks free."""
    rng = Random(seed+839)
    for col, (left, right) in enumerate(zip(AVENUES, AVENUES[1:])):
        for row, (near, far) in enumerate(zip(STREETS, STREETS[1:])):
            if ((col in (1, 2) and row in (1, 3, 4)) or
                    (col in (3, 4) and row in (0, 2, 3, 4)) or
                    (col in (5, 6) and row in (2, 3, 4))):
                continue
            x, z = (left+right)*.5, (near+far)*.5
            w, d = right-left-24, far-near-24
            if abs(x-88) < 26 and near == 100:
                w, d, z = 12, 36, 145  # wide turnaround beyond the last fin
            tint = rng.choice((CYAN, VIOLET, PINK, GOLD))
            top = 4*rng.randrange(5, 11 if abs(x) < 40 else 21)
            site.box((x, .095, z), (w+6, .19, d+6), 'floor', STEEL)
            _tower(site, rng, x, z, w, d, 0, top, tint)
            _awning(site, x, z+d*.5, min(w-.3, 20), tint)
            if (row+col) % 3 != 1:
                high = top+rng.randrange(2, 11)*4
                _tower(site, rng, x, z, w*.68, d*.7, top, high, tint)
                if w >= 20 and d >= 24:
                    _rooftop(site, x, z, w*.68, d*.7, high, tint)
            else:
                for s in (-1, 1):
                    site.box((x+s*w*.31, top+2.7, z), (1.2, 5.4, d*.72), 'paint', INDIGO)
                    site.box((x+s*w*.31, top+5.5, z), (1.3, .2, d*.74), 'lamp', tint)
    # A second and third rank of office silhouettes beyond the city limits.
    for i in range(-8, 9):
        for j in range(-8, 9):
            if max(abs(i), abs(j)) < 4:
                continue
            x, z = i*78+rng.randint(-10, 10), j*78+rng.randint(-10, 10)
            h = 4*rng.randrange(6, 33)
            w, d = rng.randint(22, 55), rng.randint(24, 52)
            site.box((x, h*.5, z), (w, h, d), 'glass', rng.choice(GLASS))
            site.box((x-2, h+3, z+2), (w*.58, 6, d*.64), 'paint', STEEL)
            if max(abs(i), abs(j)) <= 5:
                _windows(site, rng, x, z, w, d, 0, h, distant=True)
            if rng.random() < .62:
                site.box((x, h-.72, z), (w+.22, .54, d+.22), 'lamp', rng.choice(WINDOWS))
            if h > 100:
                site.box((x, h+12, z), (1.1, 12, 1.1), 'iron', STEEL)
                site.box((x, h+18, z), (1.26, .6, 1.26), 'lamp', PINK)


def _rim(site, a, b, color, *, side=False, width=.62):
    """A solid edge with thin luminous strips on both faces."""
    site.beam(a, b, width, width, 'paint', PEARL)
    for s in (-1, 1):
        delta = s*(width*.5+.025)
        u, v = (delta, 0.) if side else (0., delta)
        site.beam((a[0]+u, a[1], a[2]+v), (b[0]+u, b[1], b[2]+v),
                  width*.3, width*.3, 'lamp', color)


def _wheel(site, x, y, z, r, color, *, side=False):
    def point(i):
        u, v = cos(i*tau/36)*r, sin(i*tau/36)*r
        return (x if side else x+u, y+v, z+u if side else z)

    for i in range(36):
        _rim(site, point(i), point(i+1), color, side=side, width=.56)


def _sun(site, rng):
    """A segmented sunset lightbox suspended across the north avenue."""
    for s in (-1, 1):
        _tower(site, rng, s*26, -212, 24, 26, 0, 80, VIOLET)
        for dx in (-4, 4):
            site.box((s*26+dx, 86, -212), (.9, 12, 2), 'paint', INK)
            site.box((s*26+dx, 92.24, -212), (1.1, .48, 2.2), 'lamp', PINK)
    site.box((0, 48.5, -197), (66, 63, 4.2), 'paint', INK)
    site.box((0, 17.8, -194.68), (65, .37, .44), 'lamp', CYAN)
    # Arc chords form a circular gradient. Slats open out at the lower limb.
    colors = ('ff258e', 'ff347f', 'ff5e69', 'ff8957', 'ffaf53', 'ffd375')
    for i in range(30):
        lo = -28.8+i*1.92
        hi = lo+1.92-(.065 if i >= 15 else .11+(15-i)*.062)
        a, b = sqrt(29**2-lo**2), sqrt(29**2-hi**2)
        site.face([(-a, 49+lo, -194.85), (a, 49+lo, -194.85),
                   (b, 49+hi, -194.85), (-b, 49+hi, -194.85)],
                  'lamp', colors[i//5], False)
    for s in (-1, 1):
        for i in range(4):
            _panel(site, s*(32-i*.84), 48.5, -194.83, .28, 55-i*7, VIOLET)


def _prism(site, seed):
    """Folded light portals opening onto a wheel and the sunset lightbox."""
    rng = Random(seed+7)
    _sun(site, rng)
    for s in (-1, 1):
        color = CYAN if s < 0 else PINK
        for z in (21, 55, 87):
            top = rng.choice((16, 24, 32))
            _tower(site, rng, s*22, z, 15, 24, 0, top, color, near=True)
            # Three deep shop passages below a continuous balcony.
            site.box((s*12, 5.6, z), (5.5, .62, 23), 'paint', INDIGO)
            site.box((s*9.18, 5.64, z), (.18, .22, 23), 'lamp', color)
            for u in (-10, 0, 10):
                site.box((s*9.72, 2.67, z+u), (.5, 5.34, .5), 'wall', PEARL)
            for u in (-8, -4, 4, 8):
                _panel(site, s*14.39, 2.46, z+u, 2.2, 2.95, '826aa4', side=True, sign=-s)
        _tower(site, rng, 23*s, -49, 23, 66, 0, 60 if s < 0 else 80, color, near=True)
        for k in range(6):
            site.box((s*11.18, 11+7*k, -49), (.66, 1.48, 7+6*k), 'lamp', color)
    for i, (z, color) in enumerate(((76, CYAN), (58, VIOLET), (40, PINK))):
        # Each fold leans the opposite way. The ridge stays well above the
        # normal stick tape, leaving a second narrow pass outside each foot.
        peak = (3 if i != 1 else -3, 15.8, z)
        for s in (-1, 1):
            foot = (s*8.1, .22, z)
            knee = (s*7, 8.4, z)
            site.box((foot[0], .27, z), (1.64, .54, 2.7), 'floor', PEARL)
            _rim(site, foot, knee, color, width=.88)
            _rim(site, knee, peak, color, width=.88)
            site.beam((s*8.12, .3, z-1.14), knee, .33, .37, 'iron', STEEL)
    _wheel(site, 0, 8.2, -46, 7.5, GOLD)
    for i in range(24):
        a = i*tau/24
        if sin(a) < -.64:
            continue
        radius = 10.35 if i % 3 == 0 else 9.34
        site.beam((7.65*cos(a), 8.2+7.65*sin(a), -46),
                  (radius*cos(a), 8.2+radius*sin(a), -46), .35, .21, 'lamp', PINK)
    for s in (-1, 1):
        site.beam((s*7.7, .18, -46), (s*5.3, 2.9, -46), .75, .75, 'paint', PEARL)
        site.box((s*7.7, .32, -46), (2.8, .64, 4), 'wall', PEARL)
        site.box((s*11.5, 7, -103), (1.4, 14, 3.4), 'paint', STEEL)
        site.box((s*11.5, 7, -101.2), (.4, 13.6, .2), 'lamp', CYAN)
    site.box((0, 14.4, -103), (26, 3.2, 4), 'paint', INDIGO)
    site.box((0, 13.1, -100.89), (25.74, .19, .22), 'lamp', PINK)
    site.label((0, 14.68, -100.89), 'V I O L E T     /     N O R T H', 1.27, 0, FROST)


def _bridge(site, z, floor, color):
    """Open pedestrian passage with a second, smaller flight slot at midspan."""
    site.box((88, floor-.54, z), (25.4, 1.08, 5.8), 'wall', STEEL)
    site.box((88, floor+5.4, z), (25.4, .46, 6.4), 'paint', INDIGO)
    for s in (-1, 1):
        edge = z+s*2.77
        # These flush strips are visible during the catch even when the
        # bridge fascia is above the goggles' upper edge. No new solid.
        y = floor-1.091
        for dx in (-8, 0, 8):
            site.face([(84.13+dx, y, edge-.18), (91.87+dx, y, edge-.18),
                       (91.87+dx, y, edge+.18), (84.13+dx, y, edge+.18)], 'lamp', color, False)
        site.box((88, floor+.48, edge), (25., .96, .22), 'paint', INK)
        site.box((88, floor+.97, edge), (25., .13, .25), 'lamp', color)
        site.box((88, floor-.56, edge+s*.2), (25., .22, .15), 'lamp', color)
        for sign in (-1, 1):
            x = 88+sign*4.1
            site.box((x, floor+2.8, edge), (.44, 5.3, .4), 'paint', PEARL)
            site.beam((x, floor+1, edge), (88+sign*11.8, floor+5.3, edge),
                      .38, .42, 'wall', PEARL)


def _spire(site, seed):
    """Two split-level towers, four bridges and an open 112 m drop."""
    rng = Random(seed+234)
    for s, top, tint in ((-1, 112, CYAN), (1, 140, PINK)):
        x = 88+s*24.5
        _tower(site, rng, x, -64, 25, 48, 0, 32, tint, near=True)
        _tower(site, rng, x, -64, 25, 48, 40, top, tint, near=True)
        for dx in (-10, 10):
            for z in (-85, -75, -53, -43):
                site.box((x+dx, 36, z), (1.14, 8., 1.14), 'wall', PEARL)
                site.box((x+dx, 37, z), (1.26, .46, 1.26), 'lamp', tint)
        # Recessed floor lights and a bank of descending V marks face into
        # the shaft. The central transfer at height 36 stays open laterally.
        inside = x-s*12.8
        for z in (-81, -47):
            for low, high in ((0, 32), (40, top)):
                site.box((inside, (low+high)*.5, z), (.88, high-low, 1.25), 'paint', INK)
                site.box((inside-s*.48, (low+high)*.5, z), (.16, high-low, .51), 'lamp', tint)
        for y in range(8, top-5, 12):
            if 31 <= y <= 40:
                continue
            for v in (-1, 1):
                site.beam((inside, y, -64), (inside, y+4.2, -64+v*7.2),
                          .42, .84, 'lamp', tint)
        for n in range(5):
            # Asymmetric spire scallops climb toward the outer corner.
            h = (n+1)*(2.1 if s < 0 else 3.8)
            a = x+s*(1+n*2.5)
            site.box((a, top+h*.5, -64), (1.28, h, 34-n*4), 'clad', INDIGO)
            site.box((a, top+h+.15, -64), (1.36, .3, 34-n*4), 'lamp', tint)
        site.box((x, 9, -39.56), (19, 4.2, .92), 'paint', INK)
        site.label((x, 9, -39.04), 'S P I R E    /    ' + ('01' if s < 0 else '02'), 1.95, 0, FROST)
        for z in (-68, -60):
            _paint(site, x-s*7.15, z, 10.3, .27, tint, y=top, material='lamp')
    for z, floor, tint in ((-42, 14.08, CYAN), (-42, 81, PINK),
                           (-84, 23, GOLD), (-84, 101, VIOLET)):
        _bridge(site, z, floor, tint)
    # Perimeter chevrons pick out the roof edge, even when facing down.
    for z in (-73, -70, -58, -55):
        _paint(site, 75.63, z, .74, 1.47, FROST, y=112, material='lamp')
    # The rail and the fins are deliberately different silhouettes. The
    # lower tips outline a clear rectangle 13 m wide by 13.5 m high.
    for i, (z, tint) in enumerate(((14, CYAN), (32, PINK), (50, GOLD))):
        for s in (-1, 1):
            x = 88+s*7.1
            site.box((x, .43, z), (1.2, .86, 2.4), 'wall', PEARL)
            _rim(site, (x, .35, z), (88+s*9.8, 14, z), tint, width=.8)
            _rim(site, (88+s*9.8, 14, z), (88+s*5.8, 17+i*2, z), tint, width=.8)
            _rim(site, (88+s*9.8, 14, z), (88+s*15, 6.5, z), tint, width=.51)
            site.box((88+s*15, 3.5, z), (.8, 7., .8), 'iron', STEEL)
        site.box((88, 14, z), (20., 1., .8), 'paint', INDIGO)
        site.box((88, 13.87, z-.48), (18.8, .34, .16), 'lamp', tint)
        site.box((88, 13.87, z+.48), (18.8, .34, .16), 'lamp', tint)
    for s in (-1, 1):
        # Open colonnade. The first portal has room behind each lower tip.
        _tower(site, rng, 88+24*s, 19, 13, 18, 0, 32, CYAN if s < 0 else GOLD)
        for z in (63, 82, 101, 120):
            x = 88+21*s
            site.box((x, 3.6, z), (.5, 7.2, .5), 'paint', STEEL)
            site.box((x, 7.3, z), (1.8, .44, 1.8), 'lamp', GOLD)


def _rail(site):
    """A raised single track. Thread the viaduct below or skim the rails."""
    for i in range(-8, 9):
        x = i*32
        site.box((x, 12.65, 0), (32, 1.3, 7.6), 'wall', STEEL)
        for s in (-1, 1):
            site.box((x, 13.42, s*1.17), (32, .24, .24), 'iron', PEARL)
            site.box((x, 12.74, s*3.9), (31.64, .23, .21), 'lamp', VIOLET)
            for dx in range(-14, 16, 4):
                _paint(site, x+dx, s*2.94, .35, 1.14, GOLD, y=13.3)
    for x in (-260, -225, -202, -162, -132, -91, -63, -26, -12, 12, 32,
              53, 71, 105, 120, 144, 169, 201, 219, 256):
        site.box((x, 5.95, 0), (1.25, 11.9, 1.77), 'wall', STEEL)
        site.box((x, 11.72, 0), (2.28, .56, 7.41), 'paint', PEARL)
        for s in (-1, 1):
            site.beam((x, 7.9, 0), (x, 11.65, s*3.4), 1.05, .84, 'wall', STEEL)
            site.box((x, 4., s*.954), (.52, 7.7, .14), 'lamp', CYAN)
    for j in range(4):
        # Static interurban cars on the west end, leaving both main lines open.
        x = -66-j*17.7
        site.box((x, 15.34, 0), (17.14, 3, 3.42), 'paint', INDIGO)
        site.box((x, 16.95, 0), (16.3, .28, 3.14), 'iron', PEARL)
        for s in (-1, 1):
            site.box((x, 14.48, s*1.79), (17.1, .19, .17), 'lamp', PINK)
            site.box((x+s*5.6, 13.76, 0), (2.2, .5, 2.71), 'iron', INK)
            for u in (-6, -3, 0, 3, 6):
                _panel(site, x+u, 15.72, s*1.75, 2.22, 1.38, '95adbf', sign=s)
            if j == 0:
                site.box((x+8.62, 14.8, s*1.12), (.16, .47, .57), 'lamp', FROST)
        if j:
            site.box((x+8.85, 15.26, 0), (.6, 2.47, 2.3), 'iron', INK)


def _market(site, seed):
    """Two rows of food stalls. Each cross aisle is also a way back outside."""
    rng = Random(seed+91)
    shops = ('PLUM', 'KESTREL', 'SIX', 'JUNIPER', 'MELON', 'LATE TEA', 'ZEST', 'LUMA', 'TARO')
    for s in (-1, 1):
        z = 36+s*9.6
        for n, x in enumerate(range(-158, -60, 12)):
            tint = (CYAN, VIOLET, GOLD, PINK)[(n+s) % 4]
            site.box((x, .11, z), (9, .22, 7.4), 'floor', PEARL)
            site.box((x, 1.98, z+s*2), (8.62, 3.56, 1.8), 'clad', INDIGO)
            site.box((x, .77, z-s*2), (6.89, 1.13, 1), 'paint', INK)
            site.box((x, 1.36, z-s*2), (7.1, .1, 1.15), 'plate', PEARL)
            site.box((x, 1.03, z-s*2.52), (6.73, .19, .065), 'lamp', tint)
            for u in (-3.96, 3.96):
                site.box((x+u, 1.96, z-s*2.16), (.24, 3.56, .24), 'paint', STEEL)
            site.box((x, 3.92, z), (9.06, .42, 6.72), 'paint', INK)
            site.box((x, 3.98, z-s*3.42), (9., .12, .17), 'lamp', tint)
            site.box((x, 3.24, z-s*2.67), (7.94, 1., .4), 'paint', INK)
            site.label((x, 3.21, z-s*2.92), shops[(n+2*s) % len(shops)],
                       .72, 180 if s > 0 else 0, FROST)
            for j in range(5):
                h = rng.choice((.18, .29, .35))
                site.box((x-2.7+j*.65, 1.41+h/2, z-s*2.24), (.42, h, .38), 'paint',
                         rng.choice((PINK, GOLD, CYAN, FROST)))
            # Bright menu slats face into each stall under an open awning.
            for j in range(4):
                _panel(site, x+1., 1.6+j*.35, z+s*1.07, 5.1-j*.59, .092, tint, sign=-s)
        for x, w in ((-146, 46), (-75, 27)):
            _tower(site, rng, x, 36+s*26, w, 12, 0, 32 if s < 0 else 20, VIOLET)
    for n, x in enumerate(range(-158, -60, 12)):
        tint = (PINK, GOLD, CYAN)[n % 3]
        for s in (-1, 1):
            z = 36+s*5.83
            site.box((x, 3.85, z), (.23, 7.7, .23), 'iron', STEEL)
            site.beam((x, 7.53, z), (x, 6.94, 36), .09, .09, 'iron', STEEL)
        for j in (-2, -1, 0, 1, 2):
            z, h = 36+2*j, 6.94+abs(j)*.2
            site.box((x, h-.21, z), (.075, .45, .075), 'iron', INK)
            site.tube((x, h-1.22, z), (x, h-.42, z), .35, 'lamp', tint, sides=8)
            site.box((x, h-1.26, z), (.45, .09, .45), 'paint', INDIGO)
    for x in (-169, -46):
        for s in (-1, 1):
            site.box((x, 4.31, 36+7.08*s), (.8, 8.62, .94), 'paint', STEEL)
        site.box((x, 8.71, 36), (1.44, 2.22, 15.54), 'paint', INK)
        site.box((x, 7.81, 36), (1.52, .21, 15.66), 'lamp', PINK)
        for s in (-1, 1):
            site.label((x+s*.78, 8.93, 36), 'N I G H T     M A R K E T', 1.05, s*90, FROST)


def _orbit(site, seed):
    """An open observatory with a vertical well linking perpendicular flights."""
    rng = Random(seed+114)
    _tower(site, rng, -104, -110, 30, 22, 0, 22, VIOLET)
    for s in (-1, 1):
        x = -104+12*s
        site.box((x, 22.49, -110), (.52, .98, 21.8), 'paint', STEEL)
        site.box((x, 23.02, -110), (.53, .11, 21.87), 'lamp', GOLD)
        _paint(site, -104+4.6*s, -110, .18, 20, GOLD, y=22, material='lamp')
        _wheel(site, -104, 29.5, -146+16*s, 7.68, CYAN if s < 0 else VIOLET)
        _wheel(site, -104+16*s, 11.4, -146, 7.18, GOLD, side=True)
        for t in (-1, 1):
            x, z = -104+s*12, -146+t*12
            site.tube((x, 0, z), (x, 23, z), 1.02, 'paint', INDIGO, sides=10)
            site.beam((x, 18, z), (-104+s*6.45, 25.42, -146+t*16), .79, .79, 'wall', PEARL)
            site.beam((x, 16, z), (-104+s*16, 11.4, -146+t*7.18), .7, .7, 'iron', STEEL)
            site.beam((x, 22, z), (-104+s*7.1, 43, -146+t*7.1), .74, .74, 'paint', PEARL)
        # A smaller public gallery outside the rings frames the low return.
        x = -104+s*43
        for t in (-1, 1):
            _tower(site, rng, x, -146+t*17, 19, 14, 0, 36, VIOLET)
        site.box((x, 23.66, -146), (16, 1.32, 21), 'wall', PEARL)
        site.box((x, 22.92, -146), (15, .16, 2.1), 'lamp', VIOLET)
    for i in range(40):
        def ring(j, radius, height):
            angle = j*tau/40
            return -104+radius*cos(angle), height, -146+radius*sin(angle)
        site.beam(ring(i, 10, 43), ring(i+1, 10, 43), .88, .84, 'paint', STEEL)
        site.beam(ring(i, 10, 43.52), ring(i+1, 10, 43.52), .44, .22, 'lamp', CYAN)
        if not i % 5:
            site.beam(ring(i, 10, 43), ring(i, 12, 43), .46, .46, 'lamp', PINK)


def _lines(site):
    site.pads.extend([
        ['prism', 'Prism Walk', 0, .072, 120, 0, 'LIGHT PORTALS',
         'Thread three folds of neon.', 'Duck under the rail to the halo.'],
        ['spire', 'Spire roof', 74.35, 112.072, -64, 90, 'ROOFTOP DIVE',
         'Drop between the towers.', 'Catch low and exit to the south.', -22],
        ['arcade', 'Night market', -178, .072, 36, 90, 'LANTERN ROW',
         'Skim below the lanterns.', 'Turn through a gap in the stalls.'],
        ['orbit', 'Orbit deck', -104, 22.072, -104, 0, 'OBSERVATORY',
         'Climb through the upper rings.', 'Dive the well and exit east.', 14],
    ])
    site.views.extend([
        ['violet', 7, 17, 111, 13, 28, -49, 71],
        ['prism', -1.7, 5.3, 92, 0, 7, 30, 75],
        ['spire', 75, 119, -63, 89, 66, -64, 86],
        ['bridge', 92, 6, -51, 88, 7, 25, 78],
        ['arcade', -173, 2.8, 36.6, -121, 3.5, 36, 68],
        ['orbit', -107, 27, -113, -104, 31, -146, 74],
        ['horizon', -34, 122, 128, 41, 52, -80, 73],
    ])
    for name, a, b, r in (
        ('prism liftoff', (0, .7, 120), (0, 6.5, 82), .55),
        ('light folds', (0, 6.5, 82), (0, 6.5, 29), 5.1),
        ('station underpass', (0, 6.5, 29), (0, 6.5, -32), 4.6),
        ('halo', (0, 6.5, -32), (0, 6.5, -56), 4.8),
        ('north exit', (0, 6.5, -56), (0, 6.5, -201), 5.1),
        ('west shop arcade', (-12, 2.5, 100), (-12, 2.5, 8), 1.62),
        ('spire takeoff', (74.35, 115, -64), (88, 115, -64), 2.2),
        ('neon chute', (88, 116, -64), (88, 6.6, -64), 5.7),
        ('spire crosshall', (44, 36, -64), (134, 36, -64), 3.1),
        ('bridge catch', (88, 6.6, -74), (88, 6.6, -6), 5.2),
        ('pedestrian slot', (88, 17.1, -53), (88, 17.1, -31), 1.65),
        ('spire rail', (88, 6.6, -6), (88, 6.6, 8), 4.95),
        ('three fins', (88, 6.6, 8), (88, 6.6, 56), 5.4),
        ('brake pocket', (88, 9, 60), (88, 9, 120), 7.8),
        ('market entry', (-178, 2.7, 36), (-43, 2.7, 36), 2.24),
        ('market cross aisle', (-104, 2.7, 19), (-104, 2.7, 53), 1.24),
        ('market to fins', (-43, 2.7, 36), (153, 2.7, 36), 1.65),
        ('lantern return', (-49, 8.8, 36), (-164, 8.8, 36), 1.11),
        ('orbit rise', (-104, 23, -104), (-104, 29.5, -126), .79),
        ('upper rings', (-104, 29.5, -125), (-104, 29.5, -174), 4.8),
        ('orbit dive', (-104, 80, -146), (-104, 11.4, -146), 6.1),
        ('gallery traverse', (-173, 11.4, -146), (-44, 11.4, -146), 4.9),
        ('express track', (-45, 17.2, 0), (214, 17.2, 0), 3.1),
    ):
        site.test(name, a, b, r)
    for name, a, b in (
        ('prism knee', (7, 8, 82), (7, 8, 71)),
        ('halo lip', (0, 15.7, -50), (0, 15.7, -40)),
        ('north arch', (2, 14, -107), (2, 14, -97)),
        ('sun screen', (0, 44, -185), (0, 44, -207)),
        ('spire pane', (88, 60, -60), (73, 60, -60)),
        ('bridge deck', (88, 8, -42), (88, 17, -42)),
        ('rail slab', (88, 9, 0), (88, 16, 0)),
        ('fin cap', (88, 12, 32), (88, 19, 32)),
        ('fin foot', (95.1, .45, 47), (95.1, .45, 55)),
        ('market lantern', (-160, 6.08, 36), (-156, 6.08, 36)),
        ('stall counter', (-122, 1, 36), (-122, 1, 46)),
        ('tram window', (-66, 15.8, -5), (-66, 15.8, 5)),
        ('orbit rim', (-94, 49, -146), (-94, 39, -146)),
        ('east ring', (-94, 18.58, -146), (-82, 18.58, -146)),
    ):
        site.test(name, a, b, .15, False)


def build(site, seed):
    _streets(site)
    _blocks(site, seed)
    _prism(site, seed)
    _spire(site, seed)
    _rail(site)
    _market(site, seed)
    _orbit(site, seed)
    _lines(site)
