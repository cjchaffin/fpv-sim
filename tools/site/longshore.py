"""Longshore. A 4 km resident Estuary with eight bridges over the outer tidal cut."""
from importlib import import_module

import delta
import estuary
from estuary import Frame, ALLOY, CHALK, FOAM, NAVY, SLATE, TIDE, WAVE, _surface

# The same frame rotates the two roads, the selected launch and its district.
# The older quays have different outer kerbs. Meet the actual last vertex.
DISTRICTS = (
    ('airfield', 'Airfield', 975, 'GULL TERMINAL',
     'Fly under the LONGSHORE sign.', 'Follow the runway toward Drydock.'),
    ('railyard', 'Terminus', 974, 'TERMINUS CLOCK',
     'Aim below the station clock.', 'Cross the channel to Sea gate.'),
    ('gardens', 'Gardens', 974, 'ORCHID GATE',
     'Pass through the garden canopy.', 'Follow the road to Grandstand.'),
    ('highland', 'Highland', 978, 'EMBER ARCH',
     'Aim through the stone arch.', 'Follow the ridge down to Headland.'),
)
VIEWS = (
    ((245, 29, 1718, 190, 28, 1540, 72),
     (-153, 56, 1228, -200, 36, 1380, 70),
     (665, 32, 1427, 600, 10, 1498, 73),
     (-1804, 43, 1634, -1762, 39, 1801, 71),
     (830, 81, 1377, 700, 27, 1231, 72),
     (740, 105, 1351, 835, 48, 1502, 68)),
    ((229, 44, 1755, 200, 67, 1530, 74),
     (-82, 65, 1640, -223, 30, 1410, 82),
     (-1410, 88, 1692, -1580, 70, 1382, 74),
     (919, 66, 1585, 692, 29, 1472, 75),
     (600, 92, 1080, 715, 4, 1240, 76),
     (-527, 63, 1420, -665, 44, 1228, 71),
     (212, 18, 1674, 200, 47, 1530, 76)),
    ((200, 16, 1666, 200, 48, 1490, 73),
     (923, 135, 1475, 721, 64, 1280, 75),
     (-1212, 38, 1135, -1231, 33, 1294, 75),
     (-818, 66, 1655, -755, 24, 1467, 74),
     (-200, 25, 1163, -200, 58, 1360, 72),
     (861, 82, 1428, 724, 67, 1285, 75),
     (-795, 21, 1607, -753, 12, 1453, 76),
     (-1648, 86, 1460, -1736, 53, 1287, 73)),
    ((200, 19, 1688, 200, 54, 1478, 68),
     (-200, 13, 1137, -200, 31, 1328, 60),
     (-1786, 102, 1325, -1673, 91, 1641, 67),
     (-1004, 42, 1268, -993, 26, 1477, 73),
     (-544, 29, 1734, -468, 12, 1824, 65),
     (329, 123, 1683, 386, 67, 1412, 68)),
)


def district(index):
    return import_module('sound_'+DISTRICTS[index][0])


def lines():
    yield from delta.lines()
    for i in range(4):
        yield from district(i).lines(Frame(None, i, 0, 0))


def link(q, axis, start):
    """A low deck joins the two piers. The lamps pick out each shore at dusk."""
    deck = q.at(axis, start)
    length = 1090-start
    deck.box(0, -.54, length*.5, 26, 1.08, length, ALLOY, 'wall')
    for side in (-1, 1):
        x = side*12.52
        deck.box(x, .16, length*.5, .92, .32, length, FOAM)
        deck.box(x, 1.21, length*.5, .21, .18, length, q.tint)
        deck.box(x, .73, length*.5, .12, .10, length, NAVY)
        for k in range(27):
            z = 1+(length-2)*k/26
            deck.box(x, .72, z, .22, .89, .22, NAVY)
        for z in (5, length*.33, length*.67, length-5):
            deck.box(x, 1.19, z, .66, 1.74, .66, SLATE)
            deck.box(x, 2.22, z, .71, .32, .71, FOAM, 'lamp')
            deck.box(x, 2.44, z, .78, .12, .78, q.tint)
            deck.box(side*10, -1.85, z, 1.8, 1.54, 1.8, NAVY)
        # Match the phase, axis and width of the original paint at z=970.
        for z in range(970, 1970, 40):
            q.stripe(axis+side*8.68, z+20, .26, 40, FOAM)
        for z in range(980, 1970, 12):
            if axis < 0 or abs(z-1900) > 8:
                q.stripe(axis+side*.23, z, .16, 6, CHALK)
        if axis > 0:
            q.stripe(axis+side*3, 1900, .31, 6, q.tint)
            for z in (1897, 1903):
                q.stripe(axis+side*2.2, z, 1.91, .28, FOAM, .016)
    for z in (.3, length-.3):
        deck.stripe(0, z, 24., .34, SLATE, .007)


def layout(site, seed):
    delta.layout(site, seed, offshore=True)
    delta.horizon(site, seed, 3.65)
    for i, (name, title, start, cue, entry, exit_tip) in enumerate(DISTRICTS):
        q = Frame(site, i, 0, 0)
        # Each rotation fills one L of navigable water. Scenery beyond
        # the reset box is a single non-colliding plane per quarter.
        _surface(q, -2040, 1040, 1040, 2040, TIDE, 'water', WAVE)
        q.stripe(-2480, 4520, 9040, 4960, WAVE, TIDE, 'water')
        for axis in (-200, 200):
            link(q, axis, start)
            key = name+(' in' if axis > 0 else ' out')
            site.test(key, q.p(axis, 6.5, 950), q.p(axis, 6.5, 1980), 5.5)
            for z in (start, 1040, 1090, 1900):
                site.test(key+str(z), q.p(axis, 1, z), q.p(axis, -.2, z), .08, False)
        district(i).build(q, seed)
        site.pads.append([name, title, *q.p(200, .072, 1900), i*90, cue, entry, exit_tip])
        for j, view in enumerate(VIEWS[i]):
            site.views.append([name if not j else name+'-'+str(j),
                               *q.p(*view[:3]), *q.p(*view[3:6]), view[6]])
        for route in district(i).lines(q):
            site.test(route.name, route.points[0], route.points[-1], route.radius)
            site.test(route.name+' edge', *route.contact, .09, False)


def build(site, seed):
    layout(site, seed)
    estuary._group(site)
