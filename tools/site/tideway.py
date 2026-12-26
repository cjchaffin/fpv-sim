"""Tideway Docks. The tide is at zero. Quay, pier and freighter are at 4, 5 and 10 m.

The three long northbound lines have different escape routes. Cut east from
the stacks through a cross aisle, pass underneath a portal and climb over
the gunwale. The striped pier light marks the south end from offshore.
"""
from math import ceil, cos, dist, sin, tau
from random import Random

from mesh import lerp


FOAM = 'f5f2db'
SLATE = '415165'
INK = '243543'
OCEAN = '2e8eb1'
JADE = '41ad9c'
FLAME = 'fe6331'
LEMON = 'ffcb45'
RED = 'dc4133'
FREIGHT = (RED, OCEAN, JADE, 'b64a2a', '5a7ea6', FOAM, LEMON, 'e77439')


def container(s, x, y, z, color, across=False):
    """40 ft high cube. Local z is the long axis. y is the bottom casting."""
    def panel(u, h, v, w, t, d, material, tint, solid=False):
        if across:
            s.box((x+v, y+h, z-u), (d, t, w), material, tint, solid)
        else:
            s.box((x+u, y+h, z+v), (w, t, d), material, tint, solid)

    panel(0, 1.45, 0, 2.44, 2.9, 12.2, 'clad', color, True)
    for side in (-1, 1):
        panel(1.22*side, 2.8, 0, .026, .16, 12.2, 'paint', color)
        panel(1.22*side, 2.11, -4.94, .032, .58, 1.7, 'paint', FOAM)
        panel(1.22*side, 2.11, -4.94, .038, .23, 1.51, 'paint', color)
        panel(0, 1.43, side*6.1, 2.29, 2.59, .028, 'paint', color)
        for u in (-.83, 0, .83):
            panel(u, 1.43, side*6.13, .064, 2.70, .041, 'iron', FOAM)
        panel(.50, .75, side*6.12, .34, .45, .015, 'paint', LEMON)


def crane(s, z, number, hook_x, load_y):
    """Rail-mounted ship-to-shore crane with twin arched portals."""
    for side in (-1, 1):
        v = z+side*8
        for dx in (-1, 1):
            foot = -21+dx*16
            s.box((foot, 5.1, v), (2.02, 1.95, 7.8), 'paint', INK)
            for wheel in (-2.6, -.8, .8, 2.6):
                s.tube((foot-1.1, 4.99, v+wheel), (foot+1.1, 4.99, v+wheel),
                       .82, 'iron', SLATE)
            arch = [(foot, 5.86, v), (-21+dx*14, 15, v),
                    (-21+dx*10, 20, v), (-21+dx*6, 22, v), (-21, 22.7, v)]
            for a, b in zip(arch, arch[1:]):
                s.beam(a, b, 1.48, 1.91, 'paint', FLAME)
            for i in (1, 3, 5):
                s.beam(lerp(*arch[:2], i/12), lerp(*arch[:2], (i+.85)/12),
                       1.53, 1.96, 'paint', FOAM)
            s.beam(arch[1], (-15+dx*8, 37, v), 1.38, 1.43, 'paint', FLAME)
            s.beam(arch[2], (-15+dx*8, 37, v), .47, .67, 'paint', FLAME)
            s.beam((-15+dx*8, 38, v), (-12, 57, v), .98, 1.1, 'paint', FLAME)
            s.beam((-15+dx*8, 39, v), (-12, 47, v), .43, .5, 'paint', FOAM)
        s.box((-12, 57, v), (3, 2.2, 2.5), 'paint', FOAM)
        s.box((-12, 58.35, v), (.46, .52, .46), 'lamp', RED)
        for x in (-53, 19, 45, 59):
            s.beam((-12, 57, v), (x, 41.1, v), .18, .18, 'iron', SLATE)
        # Warren truss and the flat underside of the trolley rail.
        for y in (37.2, 41):
            s.box((2, y, v), (116, .68, .82), 'paint', FLAME)
        for i in range(29):
            h = 41 if i % 2 else 37.2
            s.beam((-56+i*4, h, v), (-52+i*4, 78.2-h, v), .35, .34, 'paint', FLAME)
        s.box((-15, 33, v), (10, 3.1, .86), 'paint', INK)
        s.label((-15, 33, v+side*.46), 'TIDE   /   %02d' % number,
                1.7, 0 if side > 0 else 180, FOAM)
    for x in (-37, -5):
        s.box((x, 6.6, z), (1.2, 1.45, 16.6), 'paint', FLAME)
        s.box((x, 5.7, z), (.66, .36, 16.2), 'iron', SLATE)
        s.beam((x, 7, z-8), (x, 11, z), .43, .43, 'paint', FLAME)
        s.beam((x, 11, z), (x, 7, z+8), .43, .43, 'paint', FLAME)
    for x in range(-55, 60, 6):
        s.box((x, 37.12, z), (.58, .52, 16.2), 'paint', FLAME)
    s.box((-12, 57, z), (1.48, 1.6, 16), 'paint', FLAME)
    s.box((-48, 39.92, z), (13.8, 5.2, 14.88), 'clad', FOAM)
    s.box((-48, 36.2, z), (14.2, 1.58, 14.78), 'paint', INK)
    for x in (-52, -48, -44):
        s.box((x, 42.91, z), (2, .9, 9.1), 'iron', SLATE)
    s.box((hook_x, 36, z), (6.4, 1.54, 15.3), 'paint', LEMON)
    for dx in (-1, 1):
        for dz in (-1, 1):
            s.beam((hook_x+dx*2.8, 36, z+dz*5.8), (hook_x+dx, load_y+3.2, z+dz*5.8),
                   .126, .126, 'iron', INK)
    s.box((hook_x, load_y+3.2, z), (2.8, .6, 12.5), 'paint', LEMON)
    container(s, hook_x, load_y, z, JADE)
    s.box((hook_x+2.25, 34, z+6), (2.1, 3.15, 3.2), 'paint', FOAM)
    s.box((hook_x+2.25, 34.2, z+6), (2.3, 1.88, 3.3), 'glass', 'a7ddee')


def freighter(s, rng):
    # Convex half sections narrow into a raked bow. Split at x=24 for
    # a continuous flat flight deck without an invisible spanning box.
    sections = [(-139, .8), (-131, 7), (-118, 12), (-98, 15), (77, 15), (87, 12)]
    for side in (-1, 1):
        for (z0, w0), (z1, w1) in zip(sections, sections[1:]):
            def edge(height, inset):
                return [(24+side*w*inset, height, z) for z, w in ((z0, w0), (z1, w1))]
            prev = edge(-.4, .86)
            for y, inset, tint in ((2.1, .94, RED), (8.83, 1, INK), (9.17, 1, FOAM),
                                   (10, 1, OCEAN), (10, 0, SLATE)):
                curr = edge(y, inset)
                face = [prev[0], curr[0], curr[1], prev[1]]
                s.face(face if side > 0 else face[::-1], 'paint', tint)
                prev = curr
            # The next section owns the shared post at the corner.
            a, b = edge(10, .99)
            count = ceil(dist(a, b)/2.8)
            for i in range(count+int(z1 == sections[-1][0])):
                x, _, z = lerp(a, b, i/count)
                s.box((x, 10.5, z), (.047, 1, .047), 'iron', FOAM)
            for y in (10.49, 11):
                s.beam(*edge(y, .99), .049, .049, 'iron', FOAM)
    for z, w, normal in ((-139, .8, -1), (87, 12, 1)):
        low, a = -.4, w*.86
        for high, b, tint in ((2.1, w*.94, RED), (8.83, w, INK),
                              (9.17, w, FOAM), (10, w, OCEAN)):
            s.face([(24-normal*a, low, z), (24+normal*a, low, z),
                    (24+normal*b, high, z), (24-normal*b, high, z)], 'paint', tint)
            low, a = high, b
    s.label((24, 6.7, 87.05), 'V E S P E R', 2.54, 0, FOAM)
    s.label((24, 4.18, 87.05), 'TIDEWAY', 1.08, 0, FOAM)
    for side in (-1, 1):
        x = 24+side*9
        for z in range(-93, 50, 13):
            for lane in range(3):
                for tier in range(rng.randrange(1, 5)):
                    container(s, x+(lane-1)*2.7, 10+tier*2.9, z, rng.choice(FREIGHT))
        # Bridge wings stand on separate deckhouses. Both the passage
        # under the wheelhouse and the slot above it lead into the aisle.
        s.box((x, 15.5, 66), (9.2, 11, 16), 'paint', FOAM)
        s.box((x, 16, 74), (9.3, 1.42, .16), 'paint', OCEAN)
        for i in range(6):
            for y in (13.6, 17.8):
                s.box((x-3.8+i*1.52, y, 74.12), (1, .89, .26), 'glass', SLATE)
        s.box((x, 21.65, 78), (3.2, 23.3, 5.1), 'paint', OCEAN)
        s.box((x, 31.8, 78), (3.3, 1.4, 5.2), 'paint', FOAM)
        for i in (-1, 1):
            s.tube((x, 33, 78+1.29*i), (x, 35.5, 78+1.29*i), .96, 'iron', INK, sides=16)
        for z in range(-89, 87, 11):
            s.tube((24+side*14.2, 6.22, z), (24+side*15.25, 6.22, z), .49, 'paint', SLATE)
        for z in (-115, -107, 83):
            s.tube((x, 10, z), (x, 11.6, z), .78, 'iron', SLATE)
            s.tube((x, 11.6, z), (x, 11.82, z), .96, 'paint', FOAM)
    s.box((24, 21.53, 66), (34, 1.06, 17), 'paint', FOAM)
    s.box((24, 23.95, 65), (31, 3.8, 9), 'paint', SLATE)
    for i in range(18):
        for z in (60.5, 69.5):
            s.box((9.55+i*1.7, 24.25, z), (1.49, 2.09, .24), 'glass', 'c1dfed')
    s.box((24, 26.12, 65), (32, .54, 10), 'paint', FOAM)
    s.tube((24, 26, 65), (24, 40, 65), .44, 'paint', FOAM, r2=.21)
    for y in (30, 34, 38):
        s.box((24, y, 65), (41-y, .23, .48), 'paint', FOAM)
    s.box((24, 40, 65), (.5, .63, .5), 'lamp', RED)
    s.tube((24, 10, -128), (24, 25, -128), .35, 'paint', FOAM, r2=.14)
    for side in (-1, 1):
        s.beam((24, 23, -128), (24+side*9, 10, -117), .1, .1, 'iron', INK)
        s.box((24+side*4, 10.013, -28), (.19, .02, 144), 'paint', LEMON, False)


def pier_light(s):
    # A separate low line below the deck runs the whole length of the pier.
    s.box((86, 4.48, 145), (172, 1.04, 15), 'floor', FOAM)
    for side in (-1, 1):
        v = 145+side*5.7
        s.box((86, 4, v), (172, 1, .63), 'iron', FLAME)
        for x in range(8, 172, 10):
            s.tube((x, -.5, v), (x, 4, v), .74, 'wall', FOAM)
            s.tube((x, 2, v), (x, 2.69, v), .77, 'paint', FLAME)
            s.beam((x, 1, v), (x-3, 4, v), .37, .38, 'iron', SLATE)
        s.railing((0, 5, 145+7.3*side), (136, 5, 145+7.3*side), JADE)
        s.box((69, 5.016, 145+3.7*side), (136, .023, .18), 'paint', FOAM, False)
        for dx in (-1, 1):
            x = 151+dx*4.95
            s.box((x, 10.5, 145+4.95*side), (3.25, 11, 3.25), 'wall', FOAM)
            s.box((x, 8.4, 145+4.95*side), (3.34, 1.7, 3.34), 'paint', RED)
            s.beam((x, 11, 145+4.95*side), (x, 16, 145+1.41*side), .87, 1, 'iron', RED)
    # Each lip is a ring, never a solid cap. The tube on a +Y axis begins
    # on the east side and travels clockwise when viewed from below.
    n = 32

    def ring(y, r0, r1, up):
        def point(i, r):
            return (151+r*cos(i*tau/n), y, 145-r*sin(i*tau/n))
        for i in range(n):
            face = [point(i, r0), point(i, r1), point(i+1, r1), point(i+1, r0)]
            s.face(face if up else face[::-1], 'paint', FOAM)

    def shell(lo, hi, a, b, tint, inside=False):
        s.tube((151, lo, 145), (151, hi, 145), a, 'paint', tint, True,
               n, b, caps=False, inside=inside)

    ring(15.3, 5.8, 8.68, False)
    shell(15.3, 16, 8.68, 8.68, INK)
    ring(16, 7.5, 8.68, True)
    for i in range(5):
        shell(16+5*i, 21+5*i, 7.5-.5*i, 7-.5*i, RED if i%2 == 0 else FOAM)
    shell(15.3, 41.7, 5.8, 4.1, FOAM, True)
    ring(41, 5, 7, False)
    shell(41, 41.7, 7, 7, INK)
    ring(41.7, 4.1, 7, True)
    for i in range(16):
        a, b = i*tau/16, (i+1)*tau/16
        x, z = 151+6.7*cos(a), 145+6.7*sin(a)
        s.box((x, 42.38, z), (.12, 1.36, .12), 'iron', FOAM)
        s.beam((x, 43, z), (151+6.7*cos(b), 43, 145+6.7*sin(b)), .11, .11, 'iron', FOAM)
        if i%4 == 0:
            s.tube((x, 43, z), (x, 44.26, z), .41, 'lamp', LEMON)


def yard(s, rng):
    # Quay ends at x=0. The back of the terminal continues into the skyline.
    s.box((-240, 1.38, -20), (480, 4.76, 390), 'wall', FOAM)
    s.box((-240, 3.88, -20), (480, .24, 390), 'asphalt', FOAM)
    for x in (-37, -5):
        s.box((x, 4.07, -13), (.34, .14, 323), 'iron', SLATE)
        for dx in (-1, 1):
            s.box((x+1.73*dx, 4.017, -13), (.13, .027, 323), 'paint', LEMON, False)
        for z in (-174, 148):
            s.box((x, 4.9, z), (1.97, 1.8, 1.9), 'paint', FLAME)
    for z in range(-205, 169, 10):
        s.box((-.52, 4.014, z), (.79, .02, 5), 'paint', LEMON, False)
        s.box((.25, 1.8, z), (.74, 3.3, 1.63), 'iron', INK)
        for side in (-1, 1):
            s.tube((-1.72, 4, z+side*.47), (-1.72, 4.94, z+side*.47), .36, 'iron', SLATE)
            s.tube((-1.72, 4.94, z+side*.47), (-1.72, 5.13, z+side*.47), .49, 'paint', LEMON)
    for x in (-21, -72, -104, -155, -192, -232):
        for z in range(-202, 165, 8):
            s.box((x, 4.011, z), (.23, .018, 4), 'paint', FOAM, False)
    # Five courts, each with a northbound threading gap under a sideways
    # unit. End supports always match. Only outer stack heights vary.
    for bay, z in enumerate((110, 47, -16, -79, -142)):
        for x in (-55, -66.6, -77.4, -89, -118, -126, -135):
            for dz in (-13, 0, 13):
                h = 2 if x in (-66.6, -77.4) else rng.randrange(1, 5)
                for i in range(h):
                    container(s, x, 4+2.9*i, z+dz, rng.choice(FREIGHT))
        container(s, -72, 9.8, z, JADE if bay%2 else FLAME, True)
        s.label((-72, 11.13, z+1.27), 'B  /  %02d' % (bay+1), 1.21, 0, FOAM)
        for dx in (-1, 1):
            s.box((-72+dx*3.43, 4.015, z), (.28, .019, 48), 'paint', LEMON, False)
        for x in (-45, -144):
            s.tube((x, 4, z), (x, 27, z), .32, 'iron', SLATE, r2=.14)
            s.box((x, 27.3, z), (5.49, .79, 1), 'iron', SLATE)
            for dx in (-2, -1, 0, 1, 2):
                s.box((x+dx, 26.86, z), (.76, .19, .72), 'lamp', FOAM)
    # Bonded sheds. Open middle bay and intermittent skylights.
    for block, z in enumerate((-136, -17, 102)):
        for side in (-1, 1):
            x = -192+side*18
            for dz in range(-40, 41, 10):
                s.ibeam((x, 4, z+dz), (x, 18, z+dz), .54, .84, OCEAN)
                s.beam((x, 18, z+dz), (-192, 23, z+dz), .61, .53, 'paint', OCEAN)
                s.beam((x, 15, z+dz), (x-side*5, 19.41, z+dz), .43, .43, 'paint', OCEAN)
                if dz == 40:
                    continue
                if dz not in (-30, 10):
                    s.beam((x, 18.29, z+dz+5), (-192, 23.29, z+dz+5), 10, .26, 'clad', FOAM)
                if dz not in (-10, 0):
                    s.box((x, 11, z+dz+5), (.25, 14, 9.71), 'clad', 'a3bcc4')
                    s.box((x, 8, z+dz+5), (.34, 1.61, 9.74), 'paint', OCEAN)
                    s.box((x, 16, z+dz+5), (.36, 2.09, 9.74), 'glass', '86c6ce')
            for dz in (-31, -16, 17, 31):
                container(s, -192+side*12, 4, z+dz, rng.choice(FREIGHT))
            s.box((-192, 17, z+40*side), (36, 3, .52), 'paint', OCEAN)
            s.label((-192, 17, z+40.31*side), 'T I D E W A Y    /    S H E D   0%d' % (block+1),
                    1.95, 0 if side == 1 else 180, FOAM)


def tug(s, x, z, color):
    s.box((x, .97, z), (8, 2.98, 20), 'paint', INK)
    s.box((x, 2.59, z), (8.2, .26, 20.2), 'paint', color)
    s.box((x, 4.22, z-2), (5.4, 3, 8), 'paint', FOAM)
    s.box((x, 6.58, z-3), (6.3, 1.86, 5.3), 'glass', '87a4b2')
    s.box((x, 7.62, z-3), (6.6, .32, 5.6), 'paint', color)
    s.tube((x, 7.6, z-3), (x, 12, z-3), .12, 'iron', FOAM)
    s.box((x, 11, z-3), (3.7, .21, .22), 'iron', FOAM)
    s.box((x, 12, z-3), (.29, .3, .3), 'lamp', FOAM)
    for side in (-1, 1):
        s.tube((x+side*2.3, 2.7, z+3), (x+side*2.3, 8.4, z+3), .65, 'paint', color)
        s.tube((x+side*2.3, 8.4, z+3), (x+side*2.3, 9.42, z+3), .65, 'iron', INK)
        s.railing((x+side*3.93, 2.72, z-9.9), (x+side*3.93, 2.72, z+9.9), FOAM)
        for dz in range(-9, 10, 3):
            s.tube((x+side*4, 1.67, z+dz), (x+side*4.6, 1.67, z+dz), .87, 'iron', SLATE)


def coast(s, rng):
    # Extend the sea well beyond the flight box. Keep the inner collision
    # tessellation small so a shore pass doesn't query the entire harbor.
    for x in range(-320, 320, 32):
        for z in range(-320, 320, 32):
            s.face([(x, 0, z+32), (x+32, 0, z+32), (x+32, 0, z), (x, 0, z)], 'water')
    for x0, x1, z0, z1 in [(-1800, 1800, -1800, -320), (-1800, 1800, 320, 1800),
                           (-1800, -320, -320, 320), (320, 1800, -320, 320)]:
        s.face([(x0, 0, z1), (x1, 0, z1), (x1, 0, z0), (x0, 0, z0)], 'water', solid=False)
    # Low islands and shipyard skyline frame the open channel to the east.
    for cx, cz, rx, rz, h in [(-660, 0, 353, 847, 144), (66, -738, 693, 319, 86),
                               (630, -477, 317, 166, 54), (-97, 573, 684, 216, 85)]:
        n = 85
        prev = []
        for j in range(15):
            row = []
            for i in range(n):
                a = tau*i/n
                w = (1-.068*j)*(1+.09*sin(7*a)+rng.uniform(-.04, .04))
                y = h*(j/14*(.65+.34*cos(a*3+j*.13))+rng.uniform(-.07, .07)) if j else -7
                row.append((cx+rx*w*cos(a), y, cz+rz*w*sin(a)))
            if j:
                for i in range(n):
                    a, b, c, d = prev[i-1], row[i-1], row[i], prev[i]
                    s.face([a, b, c], 'wall', '547371', False)
                    s.face([a, c, d], 'wall', '547371', False)
            prev = row
        for i in range(n):
            s.face([prev[i-1], (cx, h, cz), prev[i]], 'wall', '547371', False)
    for x in (-454, -398, -324, -283):
        for z in range(-173, 139, 46):
            h = rng.uniform(10, 24)
            s.box((x, 4+h/2, z), (36, h, 40), 'clad', rng.choice((OCEAN, FOAM, SLATE)), False)
            s.box((x, 4+h, z), (37, .58, 41), 'paint', FOAM, False)
            if rng.random() < .4:
                s.tube((x, 4+h, z), (x, 38+h, z), 2, 'paint', RED, False, r2=1.27)
    tug(s, 74, 37, FLAME)
    tug(s, 122, -135, LEMON)
    for i in range(10):
        z = -198+42*i
        x = 174+24*sin(i*1.4)
        tint = JADE if i%2 else RED
        s.tube((x, -.52, z), (x, .83, z), 1.42, 'paint', tint, r2=1.2)
        s.tube((x, .83, z), (x, 2, z), 1.2, 'paint', FOAM, r2=.58)
        s.tube((x, 2, z), (x, 3, z), .58, 'paint', tint, r2=.24)
        s.tube((x, 3, z), (x, 3.42, z), .24, 'lamp', FOAM)


def build(site, seed):
    coast(site, Random(seed+481))
    yard(site, Random(seed+284))
    freighter(site, Random(seed+754))
    for number, (z, x, height) in enumerate([(54, -12, 13), (-24, 15, 26), (-96, -43, 16)], 1):
        crane(site, z, number, x, height)
    pier_light(site)
    site.pads.extend([
        ['tide_cranes', 'Crane rail', -21, 4.072, 115, 0, 'OPEN APPROACH',
         'Stay between the two rails.', 'Loop the last orange arch.'],
        ['tide_freight', 'Freight court', -72, 4.072, 155, 0, 'LOW PASS',
         'Thread five container bridges.', 'Turn right to reach the cranes.'],
        ['tide_ship', 'Vesper stern', 24, 10.072, 82, 0, 'SHIP DECK',
         'Go under the bridge and along', 'the deck. Climb over the bow.'],
        ['tide_light', 'South pier', 72, 5.072, 145, 90, 'VERTICAL DIVE',
         'Dive the striped light tower.', 'Exit east between the piers.', 14],
    ])
    site.views.extend([
        ['tideway', 96, 46, 142, -12, 18, -13, 52],
        ['portals', -21, 7, 84, -21, 18, 0, 73],
        ['containers', -72, 6, 136, -72, 9, 51, 68],
        ['deck', 24, 13, 82, 24, 15, -6, 69],
        ['pier', 191, 13, 188, 145, 19, 141, 60],
        ['lantern', 151, 53, 146, 151, 15, 145, 74],
    ])
    for label, start, end, radius in [
        ('quay run', (-21, 8, 115), (-21, 8, -161), 2.65),
        ('arch high line', (-21, 18, 115), (-21, 18, -161), 1.7),
        ('over last arch', (-21, 28, -73), (-21, 28, -119), 2.2),
        ('arch recovery', (-21, 28, -119), (-21, 8, -119), 2.2),
        ('crane shed', (-192, 9, 175), (-192, 9, -185), 4.2),
        ('container run', (-72, 6.8, 155), (-72, 6.8, -183), 2.3),
        ('cross aisle', (-163, 7, 78), (5, 7, 78), 1.6),
        ('ship channel', (5, 2.2, -147), (5, 2.2, 115), 1.3),
        ('bridge passage', (24, 14, 98), (24, 14, -108), 3.1),
        ('bow climb', (24, 14, -108), (24, 42, -147), 1.5),
        ('lamp descent', (151, 57, 145), (151, 10, 145), 3.24),
        ('lamp approach', (72, 8.5, 145), (151, 8.5, 145), 2.74),
        ('lamp exit', (151, 10, 145), (191, 10, 145), 2.51),
        ('underpier skim', (8, 2, 145), (201, 2, 145), 1.46),
    ]:
        site.test(label, start, end, radius)
    for label, start, end in [
        ('water contact', (102, 5, 0), (102, -1, 0)),
        ('pier underside', (81, 1, 145), (81, 7, 145)),
        ('lamp rim', (156, 54, 145), (156, 38, 145)),
        ('hull paint', (0, 6, 0), (21, 6, 0)),
        ('hatch cargo', (24, 11, 11), (34, 11, 11)),
        ('bridge deck', (24, 15, 66), (24, 25, 66)),
        ('portal crown', (-21, 19, 46), (-21, 25, 46)),
        ('hoisted unit', (-12, 14, 32), (-12, 14, 72)),
        ('container lintel', (-72, 11, 145), (-72, 11, 96)),
    ]:
        site.test(label, start, end, .19, False)
