"""Outer harbour around the unchanged central Estuary approaches. Metres, Y up."""
from importlib import import_module

import estuary
import estuary_coast
from estuary import ALLOY, CHALK, FOAM, NAVY, SLATE, TIDE, WAVE, Frame, _surface
from mesh import Site

DISTRICTS = (
    ('drydock', 'Drydock', 'PROPELLER RUN', 'Pass under the propeller.', 'Fly north to Beacon lock.'),
    ('seagate', 'Sea gate', 'BASCULE', 'Fly between the white arms.', 'Line up with Tide lift.'),
    ('eventpier', 'Grandstand', 'RIBBON SPAN', 'Stay low beneath the ribbon.', 'Fly south to Copper span.'),
    ('headland', 'Headland', 'STORM ARCH', 'Pass under the red arch.', 'Fly west toward Fan bridge.'),
)
VIEWS = (
    ((181, 24, 868, 220, 39, 750, 70), (481, 83, 592, 351, 36, 778, 73),
     (830, 62, 631, 784, 19, 782, 73)),
    ((220, 21, 873, 200, 42, 750, 64), (-95, 66, 614, -252, 25, 744, 70),
     (907, 94, 612, 774, 49, 798, 74)),
    ((200, 14, 881, 200, 31, 748, 75), (493, 119, 912, 328, 13, 737, 76),
     (815, 23, 969, 780, 38, 810, 73)),
    ((200, 9, 874, 200, 22, 750, 74), (374, 79, 609, 390, 36, 750, 67),
     (752, 27, 550, 780, 29, 695, 80), (-477, 6, 613, -477, 5.3, 705, 66)),
)


def district(index):
    return import_module('delta_'+DISTRICTS[index][0])


def lines():
    yield from estuary.lines()
    for i in range(4):
        yield from district(i).lines(Frame(None, i, 0, 0))


def horizon(site, seed, scale=1.82):
    """Move the decorative skyline beyond the wider reset box, keeping sea level."""
    shore = Site()
    estuary_coast.build(shore, seed)
    for (x, z, mat), batch in shore.chunks.items():
        assert not batch.solid
        for i in range(0, len(batch.p), 3):
            batch.p[i] *= scale
            batch.p[i+1] = TIDE + (batch.p[i+1]-TIDE)*scale
            batch.p[i+2] *= scale
        # Sector batches are kept separate from nearby structures even if
        # their original culling centres fell on the new outlying islands.
        key = (x+512, z+512, mat)
        assert key not in site.chunks
        site.chunks[key] = batch


def link(q, axis):
    """A short, open bridge across each former outer edge."""
    a = q.at(axis, 580)
    a.box(0, -.48, 0, 26, .96, 40, ALLOY, 'wall')
    for side in (-1, 1):
        x = side*12.55
        a.box(x, .18, 0, .80, .36, 40, FOAM)
        a.box(x, 1.29, 0, .21, .18, 40, q.tint)
        for z in range(-18, 19, 4):
            a.box(x, .78, z, .22, .94, .22, NAVY)
        for z in (-17, 17):
            a.box(x, 1.7, z, .61, .89, .64, SLATE)
            a.box(x, 2.19, z, .56, .14, .59, FOAM, 'lamp')
        # Keep the same rhythm as the dashes on the four central quays.
        # Split shoulder paint by road segment for local draw bounds.
        for z in range(560, 970, 40):
            length = min(40, 970-z)
            q.stripe(axis+side*8.68, z+length*.5, .26, length, FOAM)
        for z in range(416, 971, 12):
            if axis < 0 or abs(z-900) > 8:
                q.stripe(axis+side*.23, z, .16, 6, CHALK)
        if axis > 0:
            q.stripe(axis+side*3, 900, .31, 6, q.tint)
            for z in (897, 903):
                q.stripe(axis+side*2.2, z, 1.91, .28, FOAM, .016)
        for z in (-9, 9):
            a.tube((x, TIDE, z), (x, -.4, z), .71, NAVY, 8)
    for z in (-19.8, 19.8):
        a.stripe(0, z, 24.2, .15, SLATE, .007)


def water(q, offshore=False):
    # Four non-overlapping L-shaped sectors fill the ring. The last strips
    # continue the water visually past every possible launch and turn.
    _surface(q, -1040, 560, 560, 1040, TIDE, 'water', WAVE)
    if not offshore:
        q.stripe(-1320, 2360, 4720, 2640, WAVE, TIDE, 'water')
    for side in (-1, 1):
        for i in range(8):
            a, b = sorted((side*(44+64.5*i), side*(44+64.5*(i+1))))
            q.s.face([q.p(a, 0, 560), q.p(a, TIDE, 560), q.p(b, TIDE, 560),
                      q.p(b, 0, 560)], 'wall', ALLOY)
        link(q, side*200)


def layout(site, seed, *, offshore=False):
    estuary._layout(site, seed, offshore=True)
    if not offshore:
        horizon(site, seed)
    for i, (name, title, cue, entry, exit_tip) in enumerate(DISTRICTS):
        q = Frame(site, i, 0, 0)
        water(q, offshore)
        district(i).build(q, seed)
        site.pads.append([name, title, *q.p(200, .072, 900), i*90, cue, entry, exit_tip])
        for suffix, view in zip(('', '-bay', '-island', '-cave'), VIEWS[i]):
            site.views.append([name+suffix, *q.p(*view[:3]), *q.p(*view[3:6]), view[6]])
        # Runtime checks include continuous approach corridors across the
        # joins as well as point contacts above the authored passages.
        for axis in (-200, 200):
            key = name+(' in' if axis > 0 else ' out')
            site.test(key, q.p(axis, 6.5, 420), q.p(axis, 6.5, 984), 5.5)
            for z in (560, 580, 600, 900):
                site.test(key+str(z), q.p(axis, 1, z), q.p(axis, -.2, z), .08, False)
        for route in district(i).lines(q):
            site.test(route.name, route.points[0], route.points[-1], route.radius)
            site.test(route.name+' edge', *route.contact, .09, False)


def build(site, seed):
    layout(site, seed)
    estuary._group(site)
