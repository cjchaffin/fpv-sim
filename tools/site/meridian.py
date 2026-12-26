"""Meridian Plaza. Metres, +Z south. The pilot enters from the south.

The tower slot, walkways, sculpture and garage are hand placed. The seed
changes the surrounding skyline, curtain wall panels and landscaping.
"""
from math import cos, sin, tau
from random import Random

import botany
from mesh import Z, cross, length, lerp, norm, sub


WHITE = 'f4efda'
ALLOY = 'b6cad0'
INK = '343e49'
SUN = 'ff7138'
GOLD = 'ffb935'
MINT = '4ed5bc'
PANE = ('a2becb', 'eef9ff', 'bce7df', 'd8d6cd')


def _stripe(site, x, y, z, width, depth, color=WHITE):
    """Paint sits above a solid pavement, never a second collider."""
    site.face([(x-width/2, y+.009, z+depth/2), (x+width/2, y+.009, z+depth/2),
               (x+width/2, y+.009, z-depth/2), (x-width/2, y+.009, z-depth/2)],
              'paint', color, False)


def _planter(site, rng, x, y, z, length, style=0):
    site.box((x, y+.34, z), (2.3, .68, length), 'wall', WHITE)
    site.box((x, y+.69, z), (1.98, .045, length-.32), 'floor', '664838')
    for i in range(int(length)):
        botany._shrub(site, rng, x+rng.uniform(-.35, .35), z+i-length/2+.5,
                      rng.uniform(.72, 1.45), style, y=y+.68)


def _roof(site, rng, x, z, y, w, d):
    """A setback with paired air handlers, a stair core and exhaust grilles."""
    site.box((x, y+.17, z), (w+.5, .34, d+.5), 'wall', ALLOY)
    site.box((x, y+2, z-d*.21), (w*.52, 3.44, d*.29), 'wall', WHITE)
    site.box((x, y+3.81, z-d*.21), (w*.53, .18, d*.30), 'iron', INK)
    for q in (-1, 1):
        a, b = x+q*w*.18, z+d*.18
        site.box((a, y+1.1, b), (4.5, 1.54, 3), 'clad', rng.choice((WHITE, ALLOY)))
        for u in (-1.07, 1.07):
            site.tube((a+u, y+1.87, b), (a+u, y+2, b), .89, 'iron', INK, sides=10)
        site.beam((a, y+.84, b), (a, y+.84, z-d*.14), .38, .38, 'iron', ALLOY)


def _office(site, rng, x, z, w, d, h, *, base=0, accent=WHITE, detail=False):
    """Continuous glazed core with slab bands and vertical sun fins."""
    site.box((x, (base+h-.08)/2, z), (w, h-base-.08, d), 'glass', rng.choice(PANE))
    for i, y in enumerate(range(base+4, h+1, 4)):
        bold = i % 5 == 4
        extra = 1.2 if bold else .42
        site.box((x, y-.34, z), (w+extra, .52 if bold else .28, d+extra),
                 'paint', accent if bold else ALLOY)
    for s in (-1, 1):
        for side in (False, True):
            n = round((d if side else w) / (3.2 if detail else 6.5))
            for j in range(n+1):
                deep = j in (0, n)
                t = j/n-.5
                a = x+(s*w/2 if side else t*w)
                b = z+(t*d if side else s*d/2)
                extent = 1.45 if deep else .56
                width = .63 if deep else .14
                dims = (extent, h-base-.07, width) if side else (width, h-base-.07, extent)
                site.box((a, (base+h-.07)/2, b), dims, 'paint', accent if deep else WHITE)
            if detail:
                # Irregular blinds break up the repeated storeys on the twin towers.
                for y in range(base, h-3, 4):
                    j = rng.randrange(n)
                    t = (j+.5)/n-.5
                    a = x+(s*(w/2+.02) if side else t*w)
                    b = z+(t*d if side else s*(d/2+.02))
                    width = (d if side else w)/n-.18
                    dims = (.02, 3.26, width) if side else (width, 3.26, .02)
                    site.box((a, y+1.87, b), dims, 'glass', rng.choice(PANE), False)
    site.box((x, h-.09, z), (w+.78, .18, d+.78), 'floor', WHITE)


def _walk(site, z, y, tint):
    """Open bridge. The middle bay has no diagonal, leaving a lateral gate."""
    site.box((0, y-.34, z), (24, .68, 5), 'wall', WHITE)
    site.box((0, y+4.76, z), (24, .48, 5.5), 'paint', tint)
    for s in (-1, 1):
        b = z+2.35*s
        site.box((0, y+.49, b), (24, .98, .16), 'paint', tint)
        site.box((0, y+1.06, b), (24, .17, .26), 'iron', WHITE)
        for x in (-8, -3, 3, 8):
            site.box((x, y+2.32, b), (.25, 4.64, .32), 'paint', WHITE)
        for q in (-1, 1):
            site.beam((q*3, y+1, b), (q*8, y+4.6, b), .28, .25, 'paint', WHITE)
            site.beam((q*8, y+4.6, b), (q*12, y+1, b), .28, .25, 'paint', WHITE)
        site.box((0, y+4.52, z+s*1.58), (17, .06, .08), 'lamp', WHITE, False)


def _towers(site, rng):
    for s, h, color in [(-1, 112, SUN), (1, 128, MINT)]:
        x = s*26
        # A full-width pass between the lobby and the curtain wall.
        _office(site, rng, x, -32, 28, 40, 24, accent=color, detail=True)
        _office(site, rng, x, -32, 28, 40, h, base=32, accent=color, detail=True)
        site.box((x, 32, -32), (29.6, .7, 41.6), 'paint', color)
        for u in (-12, 12):
            for b in (-50, -40, -24, -14):
                site.tube((x+u, 24, b), (x+u, 32, b), .68, 'wall', WHITE)
        for b in (-49, -15):
            _planter(site, rng, x, 24, b, 4, 2)
        for b in (-46, -18):
            _planter(site, rng, x, h, b, 7, 3)
        # Sun screens stand clear of the roof launch.
        for u in range(-14, 15, 4):
            site.box((x+11*s, h+2.7, -32+u), (.47, 5.4, .47), 'wall', WHITE)
        for u in range(5):
            site.box((x+(11-u*.82)*s, h+5.55, -32), (.36, .31, 30), 'paint', color)
        for b in (-46, -18):
            site.box((x+9.4*s, h+5.23, b), (4, .36, .5), 'wall', WHITE)
        # Portal signs and framed entrances face the southern approach.
        site.box((x, 9, -11), (23, 4.6, 1.56), 'paint', INK)
        site.label((x, 9, -10.18), 'MERIDIAN   /   '+('W' if s < 0 else 'E'), 1.55, 0, WHITE)
        for u in (-10, 10):
            site.box((x+u, 3.42, -10.8), (.82, 6.84, .82), 'paint', color)
        for u in (-6, -2, 2, 6):
            site.box((x+u, 2.4, -11.84), (.16, 4.8, .35), 'iron', ALLOY)
        for u in (-9, 0, 9):
            site.box((x+u, 6.63, -11), (2.5, .12, .15), 'lamp', WHITE, False)
    for b in (-45, -19):
        for y, color in ((14, GOLD), (50, SUN), (88, MINT)):
            _walk(site, b, y, color)
    # A slim double frame outlines the 18 m wide dive from altitude.
    for b in (-42, -22):
        site.box((0, 107, b), (24, .52, .94), 'paint', GOLD)
        for s in (-1, 1):
            site.beam((s*7, 107, b), (s*12, 102, b), .55, .5, 'paint', WHITE)
        site.box((0, 107.29, b), (5, .08, .15), 'lamp', WHITE, False)
    for s in (-1, 1):
        site.box((s*9.1, 107, -32), (.54, .56, 20), 'paint', GOLD)


def _hoop(site, z, y, rx, ry, angle, tint, cx=0):
    """Two elliptical steel arcs tied across the depth of the sculpture."""
    def point(t, depth):
        x, h = rx*cos(t), ry*sin(t)
        return cx+x*cos(angle)-h*sin(angle), y+x*sin(angle)+h*cos(angle), z+depth

    for i in range(36):
        t, u = i*tau/36, (i+1)*tau/36
        for s in (-1, 1):
            site.beam(point(t, s*.47), point(u, s*.47), .42, .46, 'paint', tint)
        a, b = point(t, 0), point(u, 0)
        tangent = norm(sub(b, a))
        site.box(lerp(a, b, .5), (1.02, .21, length(sub(b, a))+.06), 'iron',
                 WHITE, axes=(Z, cross(tangent, Z), tangent))
        if not i % 3:
            site.beam(point(t, -.47), point(t, .47), .39, .4, 'paint', GOLD)


def _ribbon(site, rng):
    for i, z in enumerate((48, 36, 24)):
        _hoop(site, z, 6.6, 8.6, 5.6, (1-i)*.46, (SUN, GOLD, SUN)[i])
        # Paired stone plinths carry each tilted ring at its lower quadrants.
        for s in (-1, 1):
            site.box((s*6, .37, z), (3.4, .74, 3), 'wall', WHITE)
            angle = (1-i)*.46
            site.beam((s*6, .54, z), (s*8.6*cos(angle), 6.6+s*8.6*sin(angle), z),
                      .39, .54, 'paint', INK)
    for s in (-1, 1):
        site.box((s*25, .16, 36), (32, .32, 52), 'floor', WHITE)
        for z in range(16, 60, 10):
            _planter(site, rng, s*12, .32, z, 5)
            botany._tree(site, rng, s*17, z, rng.uniform(6, 10), 1, close=True)
        # Colonnaded retail frontage and continuous sidewalk awning.
        _office(site, rng, s*33, 36, 16, 44, 20, accent=WHITE)
        _roof(site, rng, s*33, 36, 20, 16, 44)
        site.box((s*22.5, 5.1, 36), (5.6, .36, 44), 'paint', SUN)
        for z in range(15, 58, 6):
            site.tube((s*20, .32, z), (s*20, 5, z), .17, 'iron', WHITE)
            site.box((s*23, 4.87, z), (2, .09, .28), 'lamp', WHITE, False)


def _garage(site):
    """Four levels around one open ramp well. Both end aisles go straight through."""
    for level, color in enumerate((GOLD, MINT, SUN, ALLOY)):
        y = level*4.25
        for x in (-139, -122, -110, -98, -86, -69):
            for z in (14, 32, 40, 58):
                site.box((x, y+2.1, z), (.67, 4.2, .67), 'wall', WHITE)
                site.box((x, y+1.04, z), (.72, .72, .72), 'paint', color)
                site.box((x, y+.56, z), (.71, .12, .71), 'paint', INK)
        top = y+4.25
        # Keep the well open over each ramp. Hook into either lane at the landing.
        for z in (23, 49):
            site.box((-104, top-.2, z), (72, .4, 20), 'floor', WHITE)
            for b in (z-7, z+7):
                for x in range(-137, -70, 3):
                    _stripe(site, x, top, b, .1, 5)
                for x in range(-137, -70, 6):
                    site.box((x, top-.47, b), (3.16, .14, .21), 'lamp', WHITE, False)
            for x in (-140, -68):
                site.box((x, top-.23, z), (.25, .63, 20.13), 'paint', color)
                site.box((x, top+.37, z-7), (.26, .76, 5.8), 'wall', WHITE)
                site.box((x, top+.37, z+7), (.26, .76, 5.8), 'wall', WHITE)
            for x in (-126, -82):
                edge = 13 if z < 36 else 59
                site.box((x, top+.42, edge), (27, .84, .36), 'wall', ALLOY)
                site.box((x, top+.86, edge), (27, .12, .4), 'paint', color)
        for x in (-131, -77):
            site.box((x, top-.2, 36), (18, .4, 6), 'floor', WHITE)
        site.beam((-122, y-.14, 36), (-86, top-.14, 36), 4.74, .28, 'floor', WHITE)
        for b in (33.65, 38.35):
            site.beam((-122, y+.12, b), (-86, top+.12, b), .24, .29, 'paint', color)
        if level < 3:
            for z in (23, 49):
                for x in (-116, -92):
                    _stripe(site, x, top, z, 4, .25, color)
    for x, sign in [(-139.9, -1), (-68.1, 1)]:
        site.box((x, 9, 36), (.72, 18, 6), 'wall', INK)
        site.label((x+sign*.4, 14, 36), 'P', 4, 90*sign, WHITE)
        for j, color in enumerate((GOLD, MINT, SUN, ALLOY)):
            site.box((x+sign*.37, j*2+1.5, 36), (.12, .46, 5.9), 'paint', color)


def _garden(site, rng):
    """The high line runs from the south terrace to the rooftop sculpture."""
    for z in (36, 119):
        _office(site, rng, 104, z, 54, 46, 24, accent=MINT)
        for s in (-1, 1):
            x = 104+19*s
            _office(site, rng, x, z-4, 14, 28, 48 if s == 1 else 36,
                    base=24, accent=WHITE)
            _roof(site, rng, x, z-4, 48 if s == 1 else 36, 14, 28)
            for b in (z-16, z-5, z+6, z+17):
                _planter(site, rng, 104+s*9, 24, b, 9, 1)
            for b in range(z-20, z+21, 5):
                _stripe(site, 104+s*4.2, 24, b, .17, 3, MINT)
    site.box((104, 23.54, 77.5), (12, .92, 37), 'floor', WHITE)
    for side in (-1, 1):
        site.railing((104+5.7*side, 24, 59), (104+5.7*side, 24, 96), MINT)
        for z in (61, 94):
            site.beam((104+side*4, 15, z+(-2 if z == 61 else 2)),
                      (104+side*4, 23.2, z+(7 if z == 61 else -7)), .54, .68, 'wall', WHITE)
        for z in (66, 77, 88):
            _planter(site, rng, 104+side*4, 24, z, 7, 2)
    for z in (114, 94, 74):
        for x in (101, 107):
            site.box((x, 26.37, z), (.27, 4.74, .42), 'paint', MINT)
            site.box((x, 28.76, z), (.32, .38, 6.2), 'paint', WHITE)
        for i in range(-4, 5):
            site.box((104, 29.02, z+i*.7), (8.5, .26, .27), 'paint', WHITE)
    # An oval sun dial and supporting piers sit across the northern terrace.
    for z in (31, 40):
        for x in (97, 111):
            site.box((x, 24.33, z), (1.34, .66, 6.53), 'wall', WHITE)
            site.beam((x, 24, z), (x, 30, z), .39, .47, 'iron', INK)
        _hoop(site, z, 29.4, 7, 5, 0, GOLD, 104)


def _metro(site):
    """Twin elevated tracks. A train on the north rail faces the plaza."""
    for z in (-78.7, -73.3):
        site.box((0, 10.48, z), (544, .87, 4.1), 'wall', WHITE)
        for s in (-1, 1):
            site.box((0, 11.03, z+s*.82), (544, .27, .13), 'iron', INK)
        for x in range(-270, 271, 2):
            site.box((x, 10.96, z), (.29, .12, 2.62), 'iron', ALLOY)
    for x in (*range(-261, 266, 18), -67, -39, 39, 67):
        if abs(x) in (45, 63, 153, 243):
            continue
        site.box((x, 3.8, -76), (1.56, 7.6, 1.78), 'wall', WHITE)
        for s in (-1, 1):
            site.beam((x, 7, -76), (x, 10, -76+s*3.7), 1.46, 1.26, 'wall', WHITE)
        site.box((x, 9.82, -76), (1.76, .68, 9.8), 'wall', WHITE)
        site.box((x, 2, -76), (1.61, .75, 1.82), 'paint', GOLD)
    for j in range(5):
        x = -30-19*j
        site.box((x, 13.15, -78.7), (18.56, 3.1, 3.36), 'paint', WHITE)
        site.box((x, 12.07, -78.7), (18.64, .49, 3.45), 'paint', SUN)
        site.box((x, 14.92, -78.7), (11, .48, 2.54), 'clad', ALLOY)
        if j:
            site.box((x+9.5, 13.32, -78.7), (.53, 2.54, 2.89), 'iron', INK)
        for s in (-1, 1):
            for u in (-8, -5, -2, 2, 5, 8):
                site.box((x+u, 13.38, -78.7+s*1.69), (2.2, 1.36, .06), 'glass', ALLOY)
            site.box((x+s*6, 11.38, -78.7), (3.45, .59, 2.86), 'iron', INK)
            site.box((x+s*9.3, 13.49, -78.7), (.13, 1.49, 2.84), 'glass', WHITE)
    for b in (-79.9, -77.5):
        site.box((-20.6, 12.45, b), (.14, .24, .41), 'lamp', WHITE, False)


def _roundhouse(site, x, z, height, accent):
    """Cylindrical hotel perched above an open porte-cochere."""
    site.tube((x, 0, z), (x, 8, z), 9, 'glass', WHITE, sides=24)
    site.tube((x, 8, z), (x, height, z), 20.5, 'glass', ALLOY, sides=36)
    for y in range(8, height+1, 4):
        site.tube((x, y-.42, z), (x, y+.06, z), 21.13, 'paint',
                  accent if y % 16 == 8 else WHITE, sides=36)
    for j in range(18):
        a, b = x+20.45*cos(tau*j/18), z+20.45*sin(tau*j/18)
        site.tube((a, 0, b), (a, 8, b), .51, 'wall', WHITE, sides=8)
        site.box((a, height/2+4, b), (.4, height-8, .4), 'paint', accent)
    site.tube((x, height, z), (x, height+4, z), 12.5, 'clad', ALLOY, sides=32)
    site.tube((x, height+4, z), (x, height+4.4, z), 13.2, 'paint', accent, sides=32)


def _skyline(site, seed):
    """Low shops near the plaza, hotels to the west and taller stepped blocks beyond."""
    rng = Random(seed+414)
    for x in (-200, -104, -26, 26, 104, 200):
        for z in (-204, -118, -34, 36, 119, 204):
            if (abs(x) == 26 and abs(z) < 40 or (x, z) in
                    [(-104, 36), (104, 36), (104, 119)]):
                continue
            accent = rng.choice((MINT, SUN, GOLD, ALLOY, WHITE))
            if (x, z) in [(-104, -118), (200, 36), (-200, 119), (104, -204)]:
                _roundhouse(site, x, z, 76 if x < 0 else 56, accent)
                continue
            w = 24 if abs(x) == 26 else rng.choice((44, 50, 54))
            d = rng.choice((36, 38, 42))
            h = (rng.randrange(4, 10) if abs(x) < 40 else rng.randrange(6, 21))*4
            _office(site, rng, x, z, w, d, h, accent=accent)
            if abs(x) >= 104:
                dx = rng.choice((-6, 6))
                roof = h+rng.randrange(3, 10)*4
                _office(site, rng, x+dx, z-3, w-20, d-12, roof, base=h, accent=WHITE)
                _roof(site, rng, x+dx, z-3, roof, w-20, d-12)
                for side in (-1, 1):
                    _planter(site, rng, x+side*(w/2-3), h, z, 8, 2)
            else:
                _roof(site, rng, x, z, h, w, d)
            # Awnings and lit strip above a recessed double entrance.
            edge = z+d/2
            site.box((x, 4.86, edge+1.66), (w*.84, .42, 3.56), 'paint', accent)
            site.box((x, 4.62, edge+3.3), (w*.78, .08, .13), 'lamp', WHITE, False)
            for s in (-1, 1):
                site.box((x+s*w*.39, 2.4, edge+3.12), (.34, 4.8, .34), 'wall', WHITE)
                site.box((x+s*1.28, 2.14, edge+.42), (2.42, 4.28, .25), 'glass', WHITE)
                site.box((x+s*.28, 1.36, edge+.61), (.08, 1.62, .14), 'iron', ALLOY)
    # Beyond the return boundary, a low-detail belt continues the street grid.
    # Start the first walls clear of the approach. Keep even these shells solid.
    for i in range(-8, 9):
        for j in range(-8, 9):
            if max(abs(i), abs(j)) < 4:
                continue
            x, z = 76*i+rng.randint(-11, 11), 76*j+rng.randint(-11, 11)
            h, w, d = rng.randrange(4, 31)*4, rng.randint(29, 47), rng.randint(31, 50)
            near = max(abs(i), abs(j)) <= 5
            site.box((x, h/2, z), (w, h, d), 'glass', rng.choice(PANE))
            site.box((x, h+.6, z), (w+.6, 1.2, d+.6), 'wall', ALLOY)
            site.box((x-2, h+3.5, z-4), (w*.54, 5, d*.6), 'wall', WHITE)
            if near:
                for y in range(4, h, 4):
                    site.box((x, y, z), (w+.74, .48, d+.74), 'wall', WHITE)


def _cab(site, x, z, color):
    site.box((x, .65, z), (1.94, .79, 4.76), 'paint', color)
    site.box((x, 1.23, z+.19), (1.76, .57, 2.69), 'glass', ALLOY)
    site.box((x, 1.56, z+.19), (1.82, .14, 2.76), 'paint', color)
    for s in (-1, 1):
        site.box((x+.87*s, 1.22, z+.44), (.11, .66, .15), 'paint', color)
        site.box((x+.68*s, .72, z-2.4), (.46, .17, .08), 'lamp', WHITE, False)
        site.box((x+.68*s, .72, z+2.4), (.46, .17, .08), 'paint', SUN, False)
        for a in (-1, 1):
            site.tube((x+.73*s, .37, z+1.48*a), (x+1.01*s, .37, z+1.48*a),
                      .37, 'paint', INK, sides=12)
            site.tube((x+1.01*s, .37, z+1.48*a), (x+1.03*s, .37, z+1.48*a),
                      .22, 'iron', WHITE, sides=8)


def _streets(site, seed):
    rng = Random(seed+973)
    streets = (-244, -155, -52, 0, 52, 155, 244)
    avenues = (-244, -162, -76, 0, 76, 162, 244)
    # Smaller faces on the flyable ground keep native triangle bounds local.
    for x in range(-288, 288, 32):
        for z in range(-288, 288, 32):
            site.face([(x, 0, z+32), (x+32, 0, z+32), (x+32, 0, z), (x, 0, z)], 'asphalt')
    for s in (-1, 1):
        a, b = 288*s, 1100*s
        site.face([(a, 0, b), (b, 0, b), (b, 0, -b), (a, 0, -b)], 'asphalt')
        site.face([(-a, 0, b), (a, 0, b), (a, 0, a), (-a, 0, a)], 'asphalt')
    for x0, x1 in zip(streets, streets[1:]):
        for z0, z1 in zip(avenues, avenues[1:]):
            if z0 == 0 and x0 in (-52, 0):
                continue  # sculpture court
            a, b = (x0+x1)/2, (z0+z1)/2
            site.box((a, .079, b), (x1-x0-18, .16, z1-z0-18), 'floor', WHITE)
            for x in (x0+11, x1-11):
                for z in (z0+13, z1-13):
                    botany._tree(site, rng, x, z, rng.uniform(5.3, 9.5), rng.randrange(4))
                site.tube((x, .16, b), (x, 7.12, b), .105, 'iron', INK, sides=8)
                arm = 2.8 if x > a else -2.8
                site.beam((x, 7, b), (x+arm, 7.5, b), .13, .16, 'iron', WHITE)
                site.box((x+arm, 7.5, b), (1.3, .21, .42), 'iron', ALLOY)
                site.box((x+arm, 7.39, b), (1.18, .08, .34), 'lamp', WHITE, False)
            if abs(a) > 75 and (x0, z0) != (-155, 0):
                for z in range(z0+19, z1-17, 8):
                    if rng.random() < .44:
                        _cab(site, x0+7, z, rng.choice((WHITE, SUN, GOLD, MINT, ALLOY)))
    for x in streets:
        for z0, z1 in zip(avenues, avenues[1:]):
            b, length_ = (z0+z1)/2, z1-z0-21
            for s in (-1, 1):
                _stripe(site, x+s*7.98, 0, b, .18, length_)
                _stripe(site, x+s*.13, 0, b, .1, length_, GOLD)
                for z in range(z0+15, z1-12, 7):
                    _stripe(site, x+s*3.65, 0, z, .14, 3.2)
            if abs(x) <= 155:
                for i in range(-6, 7):
                    _stripe(site, x+i*1.19, 0, z0+8, .54, 3.2)
                    _stripe(site, x+i*1.19, 0, z1-8, .54, 3.2)
    for z in avenues:
        for x0, x1 in zip(streets, streets[1:]):
            a, length_ = (x0+x1)/2, x1-x0-22
            for s in (-1, 1):
                _stripe(site, a, 0, z+s*7.93, length_, .17)
            for x in range(x0+14, x1-12, 7):
                _stripe(site, x, 0, z, 3.6, .16, GOLD)


def _lines(site):
    site.pads.extend([
        ['ribbon', 'South parade', 0, .072, 92, 0, 'ART WALK',
         'Thread the three tilted rings.', 'Stay low under both skybridges.'],
        ['crown', 'West crown', -13.65, 112.072, -32, 90, 'TOWER DIVE',
         'Drop inside the gold frame.', 'Turn south to exit at street level.', -22],
        ['depot', 'West garage', -154, .072, 23, 90, 'PARKING DECK',
         'Skim under the yellow fascia.', 'Climb and return one level up.'],
        ['terrace', 'High garden', 104, 24.072, 135, 0, 'ROOF WALK',
         'Trace the mint arches north.', 'Loop the twin suns on the roof.'],
    ])
    site.views.extend([
        ['meridian', 3, 9, 88, 0, 42, -25, 68],
        ['ribbon_pass', -.8, 4, 55, 0, 7, 18, 77],
        ['crown_drop', -12, 120, -32, 3, 94, -32, 86],
        ['garden_walk', 104, 26.1, 122, 104, 26.4, 63, 70],
        ['garage_row', -145, 1.5, 23, -91, 1.9, 25, 65],
        ['train', -9, 16, -96, -32, 13, -72, 69],
        ['skyline', 58, 95, 100, -9, 47, -17, 68],
    ])
    # Capsule radii include recovery room on each main line. Edge tests catch
    # reversed or missing collision faces on the visually important obstacles.
    for name, a, b, r in (
        ('parade takeoff', (0, .6, 92), (0, 6.6, 55), .46),
        ('three rings', (0, 6.6, 55), (0, 6.6, 9), 3),
        ('town centre', (0, 6.6, 9), (0, 6.6, -94), 2.6),
        ('crown approach', (-13.65, 115, -32), (0, 115, -32), 2),
        ('crown fall', (0, 115, -32), (0, 6.6, -32), 5.6),
        ('lobby transfer', (-50, 28, -32), (50, 28, -32), 2.85),
        ('lower bridge gates', (0, 16.7, -64), (0, 16.7, -8), 1.35),
        ('middle bridge gates', (0, 52.7, -64), (0, 52.7, -8), 1.35),
        ('upper bridge gates', (0, 90.7, -64), (0, 90.7, -8), 1.35),
        ('shop arcade', (22, 2.5, 8), (22, 2.5, 65), 1.42),
        ('garage outbound', (-154, 2, 23), (-56, 2, 23), 1.48),
        ('garage climb', (-56, 2, 23), (-56, 6.3, 23), 1.48),
        ('garage comeback', (-56, 6.3, 23), (-154, 6.3, 23), 1.48),
        ('garage ramp', (-121, 2, 36), (-87, 6, 36), 1.28),
        ('under garage ramp', (-99.5, 9.6, 6), (-99.5, 9.6, 68), .95),
        ('roof arches', (104, 26.5, 135), (104, 26.5, 64), 1.54),
        ('garden rise', (104, 26.5, 64), (104, 29.4, 46), 1.54),
        ('twin suns', (104, 29.4, 46), (104, 29.4, 12), 3),
        ('garden underpass', (56, 8, 77), (157, 8, 77), 4.1),
        ('express rail', (195, 15, -73), (-190, 15, -73), 2.95),
    ):
        site.test(name, a, b, r)
    for name, a, b in (
        ('gold ring', (0, 12.2, 46), (0, 12.2, 28)),
        ('dive rim', (9.1, 110, -32), (9.1, 100, -32)),
        ('glass wall', (0, 70, -32), (18, 70, -32)),
        ('bridge railing', (0, 15, -14), (0, 15, -25)),
        ('garage slab', (-105, 1, 25), (-105, 6, 25)),
        ('garage pillar', (-127, 1, 32), (-116, 1, 32)),
        ('pergola', (101, 26, 120), (101, 26, 109)),
        ('garden dial', (104, 34.4, 45), (104, 34.4, 33)),
        ('train body', (-34, 13, -84), (-34, 13, -74)),
    ):
        site.test(name, a, b, .18, False)


def build(site, seed):
    _streets(site, seed)
    _skyline(site, seed)
    _towers(site, Random(seed+113))
    _ribbon(site, Random(seed+197))
    _garage(site)
    _garden(site, Random(seed+337))
    _metro(site)
    _lines(site)
