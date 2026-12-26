"""Working waterfronts for Estuary. All dimensions in metres, Y up."""
from estuary import (Frame, ALLOY, CHALK, COPPER, FOAM, GLAZE, JADE, NAVY, OCHRE,
                     PALETTE, RUBY, SLATE, WAVE, _windows)


def _cab(f, x, y, z, w, h, d, tone):
    """An occupied control room with glazing on all sides and a projecting roof."""
    f.box(x, y, z, w, h, d, tone)
    f.box(x, y+h/2+.13, z, w+.78, .26, d+.78, FOAM)
    room = f.at(x, z)
    for width, depth in ((w, d), (d, w)):
        for s in (-1, 1):
            _windows(room, 0, y+.12*h, s*(depth/2+.03), width-.32, .52*h, s,
                     max(2, round(width/2)), NAVY)
        room = room.at(0, 0, 1)


def _crane(f):
    """Foundry. Portal running gear, riveted legs, slewing ring and stayed jib."""
    for s in (-1, 1):
        f.box(0, .18, 6*s, 22.3, .36, .65, SLATE)
        for t in (-1, 1):
            x, z = 8*t, 6*s
            f.box(x, 1.2, z, 5.8, 1.7, 2.45, NAVY)
            f.box(x, 2.3, z, 6.1, .5, 2.6, OCHRE)
            f.beam((x, 2.52, z), (4*t, 15, 4*s), 1.86, COPPER)
            f.beam((x, 5, z), (0, 14, 4*s), .67, RUBY)
            # Gussets on both water and land faces, with raised heads.
            f.box(x, 3.34, z, 2.66, 1.7, 2.4, RUBY)
            for dx in (-.84, .84):
                f.box(x+dx, 3.44, z+1.21*s, .33, .33, .18, CHALK)
        f.beam((8*s, 5, -6), (4*s, 14, 4), .65, COPPER)
        f.beam((8*s, 5, 6), (4*s, 14, -4), .65, COPPER)
    f.box(0, 14.65, 0, 14, 2.2, 12, RUBY)
    f.tube((0, 15.75, 0), (0, 17.45, 0), 5.7, NAVY, 12)
    f.box(0, 18.2, 3, 10.5, 1.5, 25, COPPER)
    _cab(f, 3.1, 21, -6.5, 4, 4.1, 5, OCHRE)
    for j in range(3):
        f.box(0, 19.65+1.4*j, 12, 9.6, 1.39, 6.2, SLATE if j < 2 else CHALK)
    for s in (-1, 1):
        f.box(2.2*s, 21.65, 0, .88, 5.4, 1.9, RUBY)
        apex = (s*2.2, 39, 3)
        for z in (-2, 8):
            f.beam((s*3.7, 18.8, z), apex, 1.04, RUBY)
        for z in (-35, -17, 14):
            f.beam(apex, (s*2.2, 29, z), .22, NAVY)
        f.box(s*2.2, 24.82, -10, .82, 1.12, 52, COPPER)
        f.box(s*2.2, 29, -10, .72, .7, 52, RUBY)
        for j in range(13):
            z = 16-4*j
            a, b = (25, 29) if j % 2 else (29, 25)
            f.beam((2.2*s, a, z), (2.2*s, b, z-4), .47, COPPER)
    f.box(0, 39, 3, 5.64, 1, 1.6, FOAM)
    for z in range(-36, 17, 8):
        f.box(0, 25, z, 4.6, .7, .52, RUBY)
    f.box(0, 24, -29, 6, 1.2, 4, SLATE)
    for s in (-1, 1):
        f.beam((1.84*s, 23.6, -29), (.92*s, 12, -29), .15, NAVY)
    f.box(0, 12, -29, 3.2, 1.78, 1.54, OCHRE)
    f.box(0, 11.54, -29, 3.3, .35, 1.64, NAVY)
    f.beam((0, 11.4, -29), (-.5, 10, -29), .39, NAVY)
    f.beam((-.65, 10, -29), (.8, 10.4, -29), .39, NAVY)


def _boat(f, y, tone):
    """Chined rescue tender, closed bottom and deck. Bow points out to sea."""
    rim = [(-3.7, 9), (3.7, 9), (3.7, -5), (2.6, -8), (0, -11),
           (-2.6, -8), (-3.7, -5)]
    rings = []
    for scale, h, color in ((.64, 0, NAVY), (.97, 1.7, NAVY),
                            (1., 2.25, tone), (1.02, 2.54, CHALK)):
        ring = [f.p(scale*x, y+h, scale*z) for x, z in rim]
        for i in range(len(ring)):
            if rings:
                prev = rings[-1]
                f.s.face([prev[i-1], prev[i], ring[i], ring[i-1]], 'paint', color)
            else:
                f.s.face([ring[i], ring[i-1], f.p(0, y, 0)], 'paint', NAVY)
        rings.append(ring)
    for i in range(len(rim)):
        f.s.face([ring[i-1], ring[i], f.p(0, y+2.54, 0)], 'paint', ALLOY)
    _cab(f, 0, y+3.94, -.4, 5.2, 2.8, 6.6, FOAM)
    f.box(0, y+5.93, .3, 2.5, .65, 1.65, tone)
    f.box(0, y+7, .3, .17, 2.5, .17, NAVY)
    f.box(0, y+8.25, .3, 2, .18, .35, FOAM)
    for s in (-1, 1):
        f.box(s*1.32, y+2.74, 8.9, 1.48, 2.28, 1.66, SLATE)


def _travel_lift(f):
    """Loft. Pneumatic bogies and two open slings carrying a launch."""
    _boat(f, 3.3, WAVE)
    for s in (-1, 1):
        z = s*5
        f.box(0, 17.25, z, 17.5, 2.42, 2.32, WAVE)
        f.box(0, 17.85, z, 17.56, .3, 2.4, FOAM)
        f.box(0, 3.1, z, 9.3, .4, .68, OCHRE)
        f.box(7.2*s, 2.49, 0, 1.82, 1.32, 16.3, WAVE)
        for t in (-1, 1):
            x = t*7.2
            f.tube((x-1.18, 1.45, z), (x+1.18, 1.45, z), 1.45, NAVY, 12)
            f.tube((x-1.24, 1.45, z), (x+1.24, 1.45, z), .76, ALLOY, 8)
            f.box(x, 9.51, z, 1.62, 13.12, 1.72, WAVE)
            f.beam((x, 12, z), (3.44*t, 16.42, z), .68, FOAM)
            f.box(x, 5.3, z, 1.71, 1.03, 1.8, OCHRE)
            f.box(4.5*t, 15.8, z, 1.6, 1.2, 2.7, NAVY)
            f.box(4.5*t, 9.32, z, .3, 12.45, .68, OCHRE)
    _cab(f, -8.3, 5.33, 1.7, 3.4, 4.36, 3.8, WAVE)


def _rescue(f):
    """Beacon. A raised lookout, rooftop aerials and a covered tender cradle."""
    f.box(0, 4.4, 0, 17, 8.8, 14, CHALK, 'clad')
    f.box(0, 8.98, 0, 18.3, .36, 15.7, OCHRE)
    for s in (-1, 1):
        f.box(-2, 3, 7.05*s, 9.3, 6, .2, SLATE)
        f.box(5.24, 1.77, 7.05*s, 2, 3.54, .24, RUBY)
        _windows(f, -2, 5, 7.19*s, 9, .52, s, 4, GLAZE)
    f.box(-2, 11, 0, 9, 3.68, 9, OCHRE)
    f.box(-2, 12.94, 0, 14, .42, 12, SLATE)
    _cab(f, -2, 15.15, 0, 11.8, 4, 10.6, CHALK)
    f.tube((-4, 17.4, 0), (-4, 29, 0), .51, SLATE, 8, .16)
    for j in range(3):
        f.box(-4, 23+2*j, 0, 5.72-j*1.3, .31, .38, OCHRE)
    f.box(1, 18.4, 1, 1.5, 2, 1.7, RUBY)
    f.tube((1, 20, 1), (1, 19.5, -1), 1.12, NAVY, 10, 1.34)
    f.tube((1, 19.5, -1), (1, 19.47, -1.12), 1.2, FOAM, 10)
    _boat(f.at(17, -3), 1.2, RUBY)
    for s in (-1, 1):
        z = -3+5.5*s
        f.box(17, .6, z, 8, 1.2, 1.2, SLATE)
        f.box(11, 6, z, .94, 12, 1.1, OCHRE)
        f.beam((11, 11.6, z), (18.3, 14, z), .84, OCHRE)
        f.beam((11, 8.5, z), (15.2, 13, z), .42, RUBY)
        f.box(17, 9.36, z, .16, 8.72, .16, NAVY)
        f.box(17, 5, z, .91, 1, .91, RUBY)


def _pumps(f):
    """Sluice. Different tank heights, banded shells and a forked manifold."""
    for x, h in ((-7, 18), (7, 13)):
        f.tube((x, 0, 0), (x, 1.5, 0), 6.33, SLATE, 12)
        f.tube((x, 1.5, 0), (x, h, 0), 5.63, CHALK, 12)
        for top in (3.8, h-2):
            f.tube((x, top-1.3, 0), (x, top, 0), 5.73, JADE, 12)
        f.tube((x, h, 0), (x, h+2.2, 0), 5.82, SLATE, 12, 2.3)
        f.tube((x, h+2.2, 0), (x, h+2.6, 0), 2.34, JADE, 12)
        f.tube((x, h+2.6, 0), (x, h+4, 0), .77, ALLOY, 8)
        f.tube((x, 6, 4.7), (x, 6, 10.6), 1.04, JADE, 8)
        f.tube((x, 6, 7.4), (x, 6, 8.16), 1.4, RUBY, 8)
        f.tube((x, 6, 7.8), (x, 8.52, 7.8), .26, SLATE, 6)
        f.tube((x, 8.52, 7.8), (x, 8.8, 7.8), 1.23, RUBY, 8)
    f.tube((-14, 6, 10.4), (14, 6, 10.4), 1.12, JADE, 8)
    for x in (-13, 13):
        f.tube((x, 0, 10.4), (x, 6, 10.4), 1.13, JADE, 8)
        f.tube((x, 0, 10.4), (x, 1, 10.4), 1.62, SLATE, 8)


def _plate(f, x, y, z, w, h, side, color):
    """Paint fields on a load-bearing solid. Kept flush, like workshop panes."""
    a = side*w/2
    f.s.face([f.p(x-a, y-h/2, z), f.p(x+a, y-h/2, z),
              f.p(x+a, y+h/2, z), f.p(x-a, y+h/2, z)], 'paint', color, False)


def _cargo(f, tone, tiers):
    """Twelve-metre ribbed containers. Locks, latch bars and ID plates are paint."""
    for tier in range(tiers):
        y = 1.35+2.7*tier
        color = tone if tier == 0 else CHALK
        f.box(0, y, 0, 12.2, 2.7, 2.54, color, 'clad')
        doors = f.at(0, 0, 1)
        for s in (-1, 1):
            for offset in (-.54, .54):
                _plate(doors, offset, y, s*6.125, .99, 2.39, s, SLATE if tier else NAVY)
                _plate(doors, offset, y, s*6.15, .11, 2.25, s, ALLOY)
                _plate(doors, offset, y-.54, s*6.175, .55, .16, s, OCHRE)
            _plate(f, 0, y+1.22, s*1.295, 12.2, .23, s, ALLOY)
            _plate(f, 0, y-1.22, s*1.295, 12.2, .23, s, NAVY)
            _plate(f, -5.1*s, y+.53, s*1.295, 1.41, .45, s, NAVY)
            _plate(f, -5.1*s, y+.53, s*1.32, 1.12, .14, s, FOAM)


def _forklift(f, tone, lift):
    """Unattended battery lift. The carriage carries a single strapped crate."""
    for x in (-1.37, 1.37):
        for z in (-1.6, 1.67):
            f.tube((x-.37, .8, z), (x+.37, .8, z), .8, NAVY, 8)
            f.tube((x-.42, .8, z), (x+.42, .8, z), .4, ALLOY, 8)
        f.box(x, 3, 1.3, .15, 2.6, .15, SLATE)
        f.beam((x, 1.7, -.68), (x, 4.3, -.39), .15, SLATE)
        f.box(.73*x, 2.82, -2.64, .32, 5.26, .37, NAVY)
        f.box(.73*x, lift, -3.88, .31, .18, 2.4, SLATE)
        f.box(.51*x, lift+1.08, -3.84, .12, 2.06, 2.1, NAVY)
    f.box(0, 1.18, 0, 2.65, 1.42, 4.94, tone)
    f.box(0, 1.13, 2.42, 2.73, 1.73, .87, SLATE)
    f.box(0, 2.3, 1.91, 2.76, .81, 1.69, tone)
    f.box(0, 2.31, .29, 1.32, .87, 1.21, NAVY)
    f.box(0, 2.93, .81, 1.32, .74, .29, NAVY)
    f.box(0, 4.36, .48, 3.1, .26, 2.38, tone)
    f.box(0, 4.65, 1.1, .44, .34, .44, OCHRE)
    f.box(0, lift+.64, -2.67, 2.46, 1.49, .31, SLATE)
    f.box(0, 5.25, -2.64, 2.48, .41, .43, ALLOY)
    f.box(0, lift+1.09, -3.84, 2.49, 2, 2, CHALK, 'clad')


def _steel(f, tone):
    """Nested steel sections on timber cribbing with two cinch bands."""
    for x in (-4, 4):
        f.box(x, .24, 0, 1, .48, 5.1, CHALK)
    for j in range(3):
        for k in range(3-j):
            z = 1.49*(k-1+.5*j)
            y = 1.22+1.27*j
            f.tube((-6, y, z), (6, y, z), .74, ALLOY if j else SLATE, 8)
            for s in (-1, 1):
                # Dark inset on a capped cylinder. No false through-hole.
                f.tube((6*s, y, z), (6.05*s, y, z), .54, NAVY, 8)
    for x in (-3.4, 3.4):
        f.box(x, .53, 0, .34, .15, 4, tone)
        for s in (-1, 1):
            f.beam((x, .5, s*2.68), (x, 4.65, s*.45), .32, tone, depth=.14)
        f.box(x, 4.63, 0, .33, .18, 1.1, tone)


def _reel(f, tone):
    """Cable wound around a horizontal drum, with split chocks."""
    for s in (-1, 1):
        f.box(0, .38, s*1.54, 5.4, .76, .76, SLATE)
        f.tube((s*1.91, 2.46, 0), (s*2.2, 2.46, 0), 2.46, tone, 12)
        f.tube((s*2.2, 2.46, 0), (s*2.32, 2.46, 0), 1.13, CHALK, 8)
        f.tube((s*2.32, 2.46, 0), (s*2.4, 2.46, 0), .49, SLATE, 8)
    f.tube((-1.91, 2.46, 0), (1.91, 2.46, 0), 2.06, NAVY, 12)
    for x in (-1.04, .54):
        f.tube((x, 2.46, 0), (x+.24, 2.46, 0), 2.13, ALLOY, 12)


def _ladder(f, tone):
    """Face the water. The ladder and buffers bolt to the vertical quay wall."""
    for s in (-1, 1):
        f.box(3.1*s, -.87, -.47, 1.1, 2.87, .94, NAVY)
        f.box(3.1*s, .64, -.47, 1.2, .15, 1.04, OCHRE)
        f.box(.48*s, -.46, -.53, .15, 3.54, .16, ALLOY)
        f.box(.48*s, .94, .44, .15, 1.88, .16, tone)
        f.beam((.48*s, 1.28, -.53), (.48*s, 1.88, .44), .16, tone)
    for j in range(7):
        f.box(0, -2.1+j*.4, -.53, 1, .11, .11, CHALK)


def _bitts(f, tone):
    f.box(0, .19, 0, 4, .38, 2.33, SLATE)
    for s in (-1, 1):
        f.tube((1.1*s, .38, 0), (1.1*s, 1.5, 0), .56, NAVY, 8)
        f.tube((1.1*s, 1.5, 0), (1.1*s, 1.81, 0), .75, tone, 8)


def _vents(f, i):
    """Stepped monitors fitted to the seaward wing of the cross-aisle workshop."""
    floor = (16, 12, 20, 24)[i]+.66
    # Outer roof has no plant at the end of the parapet.
    for j in range(2+i%2):
        z = -5+5*j
        h = (2.3, 4, 2.9, 3.4)[i]
        f.beam((0, floor+.13, z-2), (0, floor+h, z+2), 13, ALLOY, depth=.27)
        f.box(0, floor+h*.5, z+1.92, 12.74, h, .28, SLATE)
        _windows(f, 0, floor+h*.57, z+2.1, 12.2, h*.57, 1, 6)
        for s in (-1, 1):
            end = [(6.37*s, floor, z-2), (6.37*s, floor+h, z+2),
                   (6.37*s, floor, z+2)]
            if s < 0:
                end.reverse()
            f.s.face([f.p(*point) for point in end], 'paint', PALETTE[i])


def _stations(i, seed):
    """Local X across the bridge, Z inland. A turn of 1 faces the second cut."""
    tint = PALETTE[i]
    paint = (RUBY, CHALK, WAVE, JADE, COPPER, OCHRE)
    cargo = paint[(seed+2*i) % len(paint)]
    other = paint[(seed+2*i+3) % len(paint)]

    # Signature yard with a different activity and silhouette at each front.
    if i == 0:
        yield -64.5, 61, 0, _crane
        yield 104, 60, 0, _steel, OCHRE
        yield 121, 60, 0, _steel, COPPER
        yield 116, 70, 0, _cargo, NAVY, 2
    elif i == 1:
        yield 97, 63, 0, _travel_lift
        yield -54, 62, 0, _reel, CHALK
        yield -54, 69, 0, _reel, WAVE
        yield -65, 64, 1, _cargo, other, 2
    elif i == 2:
        yield 92, 65, 0, _rescue
        yield -54, 58, 0, _cargo, RUBY, 1
        yield -46, 71, 1, _reel, OCHRE
    else:
        yield -59, 60, 0, _pumps
        yield 91, 58, 0, _steel, JADE
        yield 85, 67, 0, _reel, RUBY
        yield 104, 64, 1, _cargo, JADE, 2

    # Leave the through-lanes, the station signs and the pilot's sightline open.
    truck, depth, turn, lift = ((-42, 87, 1, 1.2), (41, 91, 3, .48),
                                (60, 61, 2, 2.2), (-33, 69, 1, .73))[i]
    yield truck, depth, turn, _forklift, tint, lift
    yield -26, (79, 65, 81, 94)[i], 1, _cargo, cargo, 1+i%2
    yield 27, (65, 82, 59, 75)[i], 1, _cargo, other, 2-i%2
    yield (-23, 28, -25, 22)[i], (107, 56, 63, 96)[i], 0, _reel, tint
    yield -26, 142-5*i, 1, _cargo, tint, 1
    yield -129+8*i, 59, 0, _cargo, other, 2
    yield -145+8*i, 59, 0, _cargo, cargo, 1
    yield -165, 86, 1, _vents, i

    # Inner basins, seen from the air and from both long shipping channels.
    yield 136, 64+i*3, i%2, _cargo, cargo, 2
    yield 143, 83+i*3, 1, _cargo, tint, 1
    yield 140, 139, 1, _steel if i in (0, 3) else _reel, tint
    yield 136, 277, 1, _cargo, other, 1
    yield 144, 293, 1, _cargo, tint, 2
    yield 141, 360, 0, _reel, cargo
    for x in (-92, -32, 31, 128):
        yield x, 44, 0, _ladder, tint
    for z in (77, 129, 265, 337):
        yield 156, z, 1, _ladder, tint
    for x in (-119, -82, 70):
        yield x, 48, 0, _bitts, OCHRE
    for z in (62, 155, 289):
        yield 152, z, 1, _bitts, tint


def build(site, seed):
    for i in range(4):
        quay = Frame(site, i, 0, 0).at(-200, 0)
        for x, z, turn, construct, *args in _stations(i, seed):
            construct(quay.at(x, z, turn), *args)
