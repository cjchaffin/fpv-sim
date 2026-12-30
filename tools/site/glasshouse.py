"""Glasshouse. Open winter garden, orchid walk and citrus court (+Z south)."""
from math import cos, pi, sin, tau
from random import Random

import botany

JADE = '10bda5'
CORAL = 'ff5846'
GOLD = 'ffb51a'
IVORY = 'fff1cf'
INK = '174452'


def _grounds(site, rng):
    # The tiled garden gives way to a rolling wooded bowl beyond the lawns.
    def point(x, z):
        rise = max(0, max(abs(x), abs(z)) - 120)
        return x, rise * (.18 + .07*sin(x*.042) + .06*cos(z*.071)), z

    for x in range(-260, 260, 10):
        for z in range(-260, 260, 10):
            paved = abs(x+5) < 90 and abs(z+5) < 80
            corners = [point(x, z+10), point(x+10, z+10), point(x+10, z), point(x, z)]
            for a, b in ((1, 2), (2, 3)):
                site.face([corners[0], corners[a], corners[b]],
                          'floor' if paved else 'rock', 'f4e8cd' if paved else '96bc86')
    for side in (-1, 1):
        for i in range(-10, 11):
            for x, z in ((side*105, i*10), (i*10, side*105)):
                botany._tree(site, rng, x+rng.uniform(-4, 4), z+rng.uniform(-4, 4),
                             rng.uniform(9, 21), rng.randrange(4))


def _bed(site, rng, x, z, color, height=1.2):
    """Flared ceramic pot with a coloured lip and a fan of foliage."""
    site.tube((x, 0, z), (x, height, z), 1.15, 'wall', IVORY, sides=12, r2=1.65)
    site.tube((x, height, z), (x, height+.24, z), 1.72, 'paint', color)
    for i in range(7):
        a = i*tau/7
        botany._shrub(site, rng, x+cos(a), z+sin(a), rng.uniform(.8, 1.65),
                      i % 4, y=height+.2)


def _arch(site, x, z, radius, spring, color, width):
    for side in (-1, 1):
        u = x+side*radius
        site.box((u, spring/2, z), (width, spring, width), 'paint', color)
        site.box((u, .66, z), (width+.45, 1.32, width+.45), 'wall', IVORY)
    crown = [(x+radius*cos(i*pi/12), spring+radius*sin(i*pi/12), z) for i in range(13)]
    for a, b in zip(crown, crown[1:]):
        site.beam(a, b, width, width, 'paint', color)


def _atrium(site, rng):
    for z in range(-30, 31, 10):
        if z:
            _arch(site, 0, z, 16, 8, JADE, .8)
    for s in (-1, 1):
        # Opaque frosted clerestories only above the side entrances.
        site.box((16*s, 9.5, 0), (.28, 3, 60), 'glass', 'acd5dc')
        for y in (8, 11):
            site.box((16*s, y, 0), (.65, .42, 61), 'paint', INK)
        for z in range(-30, 31, 5):
            site.box((16*s, 9.5, z), (.48, 3, .34), 'paint', JADE)
        for z in (-25, -15, 15, 25):
            _bed(site, rng, 11*s, z, JADE, 2)
        for x, y in ((8, 21.86), (13.86, 16)):
            site.box((s*x, y, 0), (.38, .44, 60), 'paint', IVORY)
        site.box((s*12, 7.8, 0), (8, .4, 60), 'wall', IVORY)
        site.box((s*8, 8.45, 0), (.3, 1.1, 60), 'paint', JADE)
        site.box((0, 7.8, 20*s), (16, .4, 4), 'paint', JADE)
        site.box((0, 8.58, 21.8*s), (16, 1.16, .28), 'paint', INK)
        site.box((0, 24, 16.5*s), (.5, .5, 27), 'paint', IVORY)
    site.label((0, 8.56, 21.96), 'PALM  HOUSE', .91)
    # A stacked square skylight suspended between crown and balcony.
    for y in (24, 15, 8):
        for s in (-1, 1):
            site.box((s*3, y, 0), (.54, .56, 6.54), 'paint', GOLD)
            site.box((0, y, s*3), (5.46, .56, .54), 'paint', GOLD)
            site.box((s*5.5, y, 0), (4, .36, .38), 'paint', JADE)
    for x in (-3, 3):
        for z in (-3, 3):
            site.box((x, 16, z), (.32, 16, .32), 'paint', INK)
    # Connect the upper shaft to the adjacent arches and middle to the haunches.
    for s in (-1, 1):
        site.beam((7.5*s, 24, 0), (8*s, 21.86, 0), .4, .4, 'paint', JADE)
        site.beam((7.5*s, 15, 0), (13.86*s, 16, 0), .4, .4, 'paint', JADE)
        site.box((7.75*s, 8, 0), (.55, .36, .38), 'paint', JADE)
    for x in (-4, 4):
        for z in (-49, -41):
            site.box((x, 13, z), (.74, 26, .74), 'paint', JADE)
    for y in (10, 18, 25.7):
        site.box((0, y, -45), (9, .6, 9), 'paint', GOLD if y > 20 else IVORY)


def _walk(site, z, start, end, color):
    """Open sides, alternating solid sun shades and slots of daylight."""
    for x in range(start, end+1, 8):
        for side in (-1, 1):
            if color == GOLD and x in (34, 66) and side*z < 0:
                continue  # Wide inside corners for the courtyard circuit.
            site.box((x, 3, z+side*5), (.5, 6, .5), 'paint', color)
            site.beam((x, 4, z+side*5), (x, 6, z+side*3), .32, .32, 'paint', color)
        site.box((x, 6, z), (.52, .46, 11), 'paint', color)
        if x < end:
            site.box((x+4, 6.33, z), (6, .2, 10.8), 'glass', 'c7e6de')
    for s in (-1, 1):
        site.box(((start+end)/2, 6, z+s*5), (end-start, .5, .44), 'paint', IVORY)


def _courts(site, rng):
    for s in (-1, 1):
        _walk(site, s*40, 10, 66, GOLD)
        _walk(site, s*40, -44, -12, JADE)
        for z in range(-24, 25, 8):
            _bed(site, rng, 52+12*s, z, GOLD)
            _bed(site, rng, -28, z, CORAL)
        for x in (-74, -28, 28, 74):
            botany._tree(site, rng, x, 57*s, 13, 1, close=True)
        for z in range(-30, 31, 12):
            botany._tree(site, rng, 84*s, z, rng.uniform(8, 14), 2)
    # Inlaid route dashes continue through the roof shadows.
    for s in (-1, 1):
        for z in range(-30, 31, 5):
            site.box((52+22*s, .008, z), (.32, .01, 2.2), 'paint', GOLD, False)
        for x in range(37, 68, 5):
            site.box((x, .008, 40*s), (2.2, .01, .32), 'paint', GOLD, False)
        for x in (-66, -38, 14, 50):
            for z in (62, 71):
                _bed(site, rng, x, z*s, JADE, 1.8)
    # Citrus court centrepiece: six upward curling petals around a specimen tree.
    botany._tree(site, rng, 52, 0, 17, 1, close=True)
    for i in range(6):
        a = tau*i/6

        def petal(r, y):
            return (52+r*cos(a), y, r*sin(a))

        site.beam(petal(3, 0), petal(8, 6), .65, .65, 'paint', GOLD)
        site.beam(petal(8, 6), petal(7, 9), .65, .65, 'paint', GOLD)
        _bed(site, rng, 52+7*cos(a), 19+7*sin(a), GOLD)
    for z in (-24, 0, 24):
        for x in (30, 74):
            _arch(site, x, z, 6, 3, GOLD, .5)
    # Tie the west walk to a lower row of nursery hoops along the lawn.
    for z in range(-40, 41, 10):
        _arch(site, -73, z, 4, 2, JADE, .36)
    for x in (-77, -69):
        site.box((x, 2, 0), (.32, .32, 80), 'paint', IVORY)
    # The orchid walk has two continuous outer lanes and an alternating inner lane.
    for i, z in enumerate(range(48, -49, -12)):
        _arch(site, -52, z, 9, 4, CORAL, .56)
        if i % 2:
            x = -52 + (2 if i % 4 == 1 else -2)
            site.box((x, 4, z), (1, 8, 1), 'paint', CORAL)
            site.box((-52, 8, z), (16.2, .48, .64), 'paint', IVORY)
            for s in (-1, 1):
                _bed(site, rng, x, z+s*1.6, CORAL)
        else:
            for s in (-1, 1):
                _bed(site, rng, -52+s*7, z, CORAL)
    for s in (-1, 1):
        site.box((-52+s*9, 4, 0), (.4, .42, 96), 'paint', INK)
        site.box((-52+s*6.36, 10.36, 0), (.32, .38, 96), 'paint', IVORY)
    site.box((-52, 13, 0), (.4, .4, 96), 'paint', CORAL)


def _lines(site):
    site.pads.extend([
        ['citrus', 'Citrus court', 30, .072, 40, 0, 'GOLD LOOP',
         'Follow the gold arches north.', 'Turn right under the shades.'],
        ['orchid', 'Orchid walk', -52, .072, 66, 0, 'CORAL WEAVE',
         'Pass the first post on the left.', 'Alternate sides under the ribs.'],
        ['lantern', 'Lantern deck', 0, 26.072, -45, 180, 'SKYLIGHT',
         'Cross the ridge to the gold square.', 'Drop inside and exit south.', -6],
        ['palm', 'Palm house', 0, .072, 66, 0, 'LOW PASS',
         'Skim under both jade bridges.', 'Climb behind the lookout deck.'],
    ])
    site.views.extend([
        ['glasshouse', 68, 44, 96, 0, 9, 0, 70],
        ['orchids', -53, 4, 54, -52, 5, 0, 81],
        ['skylight', 0, 33, -4, 0, 8, 0, 83],
        ['petals', 71, 6, 37, 52, 6, 0, 72],
        ['palm_house', 0, 4, 34, 0, 6, 0, 78],
    ])
    for name, radius, points in (
        ('gold loop', 2.2, [(30, 3, 40), (30, 3, -32), (38, 3, -40),
                            (66, 3, -40), (74, 3, -32), (74, 3, 32),
                            (66, 3, 40), (38, 3, 40), (30, 3, 32)]),
        ('orchid weave', 1.45, [(-52, 4, 66), (-55, 4, 36), (-49, 4, 12),
                                (-55, 4, -12), (-49, 4, -36), (-52, 4, -74)]),
        ('lantern', 1.7, [(0, 29, -45), (0, 29, -6), (0, 26, 0), (0, 8, 0),
                          (0, 4, 3), (0, 4, 74)]),
        ('palm pass', 2.5, [(0, 4, 66), (0, 4, -72)]),
        ('cross garden', 1.25, [(-82, 6, 6), (34, 6, 6)]),
        ('nursery', 1.7, [(-73, 2.5, 48), (-73, 2.5, -48)]),
        ('balcony', 2, [(0, 12, 45), (0, 12, 6)]),
    ):
        for i, (a, b) in enumerate(zip(points, points[1:])):
            site.test(f'{name} {i+1}', a, b, radius)
    for name, a, b in (
        ('gold upright', (24, 2, 5), (24, 2, -5)),
        ('shade pane', (46, 4, 40), (46, 9, 40)),
        ('ceramic pot', (37, .7, 0), (43, .7, 0)),
        ('coral post', (-50, 4, 39), (-50, 4, 33)),
        ('orchid crown', (-52, 10, 0), (-52, 16, 0)),
        ('upper rim', (3, 27, 0), (3, 21, 0)),
        ('middle rim', (0, 18, 3), (0, 12, 3)),
        ('lower rim', (-3, 10, 0), (-3, 6, 0)),
        ('jade bridge', (0, 5, 20), (0, 11, 20)),
        ('high pane', (12, 9.5, 6), (20, 9.5, 6)),
    ):
        site.test(name, a, b, .16, False)


def build(site, seed):
    _grounds(site, Random(seed))
    _atrium(site, Random(seed+1))
    _courts(site, Random(seed+2))
    _lines(site)
