"""Overpass. A split parking deck above a freight court, +Z south."""
from math import cos, pi, sin
from random import Random

from mesh import add

CHALK = 'fff3cf'
SLATE = '324452'
AMBER = 'ffad29'
POOL = '27ced2'
CORAL = 'ff5036'


def _mark(site, x, y, z, w, d, color=CHALK):
    a, b = w/2, d/2
    site.face([(x-a, y+.009, z+b), (x+a, y+.009, z+b),
               (x+a, y+.009, z-b), (x-a, y+.009, z-b)], 'paint', color, False)


def _turn(site):
    """A continuous half turn, with open ends tangent to both aisles."""
    steps = 36

    def point(i, radius, dy=0):
        angle = pi*i/steps
        return (-36-radius*sin(angle), 6*i/steps+dy, radius*cos(angle))

    for i in range(steps):
        # Triangulate the twisting surface so each face has its own normal.
        a, b = point(i, 11), point(i+1, 11)
        c, d = point(i+1, 19), point(i, 19)
        for tri in ((a, b, c), (a, c, d)):
            site.face(tri, 'floor')
            site.face([add(p, (0, -.4, 0)) for p in reversed(tri)], 'wall')
        for p, q in ((a, b), (c, d)):
            site.face([p, add(p, (0, -.4, 0)), add(q, (0, -.4, 0)), q], 'wall')
        for r in (11.2, 18.8):
            site.beam(point(i, r, .21), point(i+1, r, .21), .4, .45,
                      'paint', AMBER if i % 4 else SLATE)
        if i % 2 == 0:
            site.face([point(i, 14.84, .025), point(i+1, 14.84, .025),
                       point(i+1, 15.16, .025), point(i, 15.16, .025)], 'paint', CHALK, False)
        if i in (6, 12, 24, 30):
            x, y, z = point(i, 15)
            site.tube((x, 0, z), (x, y-.25, z), .65, 'wall')


def _deck(site):
    # Two light wells open directly into the low run.
    for z in (-13.5, 13.5):
        site.box((0, 5.65, z), (72, .7, 17), 'floor')
    for x, width in ((-29, 14), (0, 28), (29, 14)):
        site.box((x, 5.65, 0), (width, .7, 10), 'floor')
    for sign in (-1, 1):
        x = 18*sign
        for side in (-1, 1):
            # Freestanding fins frame each drop from both directions.
            z = side*5.5
            site.box((x, 8, z), (8, 4, .6), 'wall')
            site.box((x, 10.4, z), (8, .8, .6), 'paint', POOL)
            site.label((x, 8, z+side*.32), '01' if sign < 0 else '02',
                       2.3, 0 if side > 0 else 180, SLATE)
            _mark(site, x+side*4.25, 6, 0, .38, 10, POOL)
        for z in (-19, -8, 8, 19):
            for u in (8, 18, 32):
                site.box((sign*u, 2.65, z), (.95, 5.3, .95), 'wall')
                site.box((sign*u, 1.6, z), (.98, .75, .98), 'paint', AMBER)
                site.box((sign*u, 5, z), (2.2, .6, 1.5), 'wall')
        for u in range(-33, 34, 3):
            _mark(site, u, 6, sign*19, .105, 5)
            if abs(u) > 6 and (sign > 0 or abs(u) not in (21, 24, 27)):
                site.box((u, 6.32, sign*21.65), (2.9, .64, .55), 'wall')
        for u in range(-34, 35, 4):
            _mark(site, u, 6, sign*15, 2, .19, AMBER)
            site.box((u, 5.22, sign*12), (2.4, .16, .24), 'lamp', CHALK)
        for z in range(-38, 41, 4):
            _mark(site, sign*4, 0, z, .22, 2)
    # Broken turquoise guide on the roof. Leave the crossover unpainted.
    for i in range(96):
        angle = i*pi/48
        x, z = 30*sin(angle), 13*sin(2*angle)
        if abs(x) > 3:
            _mark(site, x, 6, z, .45, .45, POOL)
    site.box((0, 5.35, 22.15), (13, 1.3, .34), 'paint', SLATE)
    site.label((0, 5.35, 22.34), 'OVERPASS', 1.05)


def _arches(site):
    for x in (-9, 9, 27):
        for sign in (-1, 1):
            z = sign*1.34
            site.box((x, 2.65, z), (1.1, 5.3, .88), 'wall')
            site.box((x, 1, z), (1.14, 2, .92), 'paint', CORAL)
            site.beam((x, 1.2, sign*.96), (x, 1.84, sign*.32), .8, .24, 'paint', CORAL)
            for side in (-1, 1):
                site.box((x+side*.58, .8, sign*1.06), (.04, 1.45, .1), 'lamp', CHALK)
        site.box((x, 2.04, 0), (1.14, .5, 1.82), 'paint', CORAL)
        for side in (-1, 1):
            site.box((x+side*.58, 1.93, 0), (.04, .1, 1.28), 'lamp', CHALK)
    for x in range(-42, 49, 3):
        _mark(site, x, 0, 0, 1.5, .2, CORAL)


def _loading(site, rng):
    # Sawtooth canopy with a through lane behind the front posts.
    for i, x in enumerate(range(-40, 41, 10)):
        site.box((x, 5, -58), (10, 10, 16), 'wall')
        site.box((x, 2.45, -49.9), (6, 4.9, .2), 'clad', SLATE)
        site.box((x, 5.5, -49.8), (7, 1.2, .4), 'paint', AMBER)
        site.label((x, 5.5, -49.57), 'B %02d' % (i+1), .85, col=SLATE)
        site.beam((x-5, 7, -46), (x+5, 9, -46), 8, .3, 'clad', CHALK)
        site.box((x-4.85, 3.55, -43), (.3, 7.1, .3), 'iron', SLATE)
        site.box((x+4.9, 8, -46), (.2, 2, 8), 'glass', POOL)
        for sign in (-1, 1):
            _mark(site, x+sign*3.4, 0, -44, .18, 11, AMBER)
            site.box((x+sign*2.7, .42, -49.6), (.45, .84, .54), 'iron', SLATE)
        if i % 3 != 1:
            for j in range(rng.randint(1, 3)):
                site.box((x+1, .7+j*1.4, -38), (2, 1.4, 2), 'plate', rng.choice((SLATE, AMBER)))
    # A second crossing above the yard with two open passages below.
    for x in (-25, 25):
        site.beam((x, 5.7, -22), (x, 7.7, -42), 5, .6, 'floor')
        for side in (-1, 1):
            edge = x+side*2.3
            site.beam((edge, 6.4, -22), (edge, 8.4, -42), .4, .8, 'paint', POOL)
            site.box((x+side*2, 3.25, -32), (.55, 6.5, .55), 'iron', SLATE)


def _surrounds(site, rng):
    site.box((0, -.5, 0), (540, 1, 540), 'asphalt')
    # Low perimeter depots leave a continuous recovery apron around the court.
    for side in (-1, 1):
        # Striped hardstands bracket the approach without closing it off.
        for x in range(12, 61, 4):
            _mark(site, side*x, 0, 51, .13, 10)
            _mark(site, side*x, 0, 70, .13, 10)
        for x in (16, 44):
            site.box((side*x, .4, 60), (10, .8, .7), 'wall')
            site.box((side*x, .82, 60), (10, .04, .7), 'paint', AMBER)
            site.tube((side*x, .84, 60), (side*x, 9, 60), .15, 'iron', SLATE)
            site.box((side*x, 9, 60), (5, .26, .45), 'lamp', CHALK)
        for i in range(-3, 4):
            for x, z in ((side*94, i*26), (i*26, side*105)):
                h = rng.uniform(7, 17)
                site.box((x, h/2, z), (21, h, 21), 'clad', rng.choice((CHALK, '9eafae', 'c59c84')))
                site.box((x, h-.9, z), (21.2, 1.4, 21.2), 'glass', SLATE)
                site.box((x, h+.85, z), (6, 1.7, 4), 'plate', SLATE)
        for z in (-26, 26):
            for x in range(42, 74, 6):
                site.box((side*x, 1.4, z), (5.8, 2.8, 2.5), 'clad', rng.choice((POOL, CORAL, SLATE)))
                for offset in (-2.8, 2.8):
                    site.box((side*x+offset, 1.4, z), (.14, 2.85, 2.6), 'iron', CHALK)


def build(site, seed):
    rng = Random(seed)
    _surrounds(site, rng)
    _loading(site, rng)
    _deck(site)
    _arches(site)
    _turn(site)
    site.pads.extend([
        ['apron', 'South apron', 0, .072, 52, 0, 'OPEN AISLE',
         'Follow the white lane underneath.', 'Turn out before the loading bays.', 0],
        ['turn', 'Amber bend', -8, .072, 15, 270, 'RAMP',
         'Climb the amber curve to the roof.', 'Level out over the parking stalls.', 2],
        ['roof', 'Twin wells', 23, 6.072, -12, 245, 'FIGURE EIGHT',
         'Cross between the blue fins.', 'Wrap each well in opposite turns.', -6],
        ['slot', 'East slot', 57, .072, 0, 270, 'LOW ARCHES',
         'Thread the three red openings.', 'Stay low under the ramp to exit.', -2],
    ])
    site.views.extend([
        ['overpass', -73, 41, 61, -4, 3, -5, 64],
        ['bend', -54, 4, 9, -49, 6, -11, 78],
        ['wells', 32, 16, -20, -10, 6, 1, 70],
        ['arches', 35, 1, 0, 9, 1, 0, 76],
    ])
    for name, a, b, radius in (
        ('white aisle', (0, 2, 52), (0, 2, -39), 1.8),
        ('loading apron', (-62, 3, -29), (62, 3, -29), 1.5),
        ('canopy', (-51, 3, -46), (51, 3, -46), 1.5),
        ('amber entry', (-8, 2, 15), (-36, 2, 15), 1.5),
        ('amber exit', (-36, 8, -15), (54, 8, -15), 1.5),
        ('roof crossing', (23, 8, -12), (-23, 8, 12), 1.1),
        ('red slots', (57, .86, 0), (-66, .86, 0), .6),
        ('high bypass', (49, 3.7, 0), (-34, 3.7, 0), .8),
        ('blue link', (25, 7.5, -19), (25, 11, -43), 1.1),
        ('west well', (-18, 13, 0), (-18, 2.5, 0), 2),
        ('east well', (18, 13, 0), (18, 2.5, 0), 2),
    ):
        site.test(name, a, b, radius)
    for name, a, b in (
        ('slab', (0, 4, 0), (0, 7, 0)),
        ('bend', (-51, 6, 0), (-51, 1, 0)),
        ('lintel', (30, 2, 0), (24, 2, 0)),
        ('jamb', (12, 1, 1.3), (6, 1, 1.3)),
        ('fin', (-18, 8, 0), (-18, 8, 9)),
        ('bridge', (25, 5, -28), (25, 10, -28)),
        ('shutter', (0, 2, -45), (0, 2, -52)),
    ):
        site.test(name, a, b, .2, False)
