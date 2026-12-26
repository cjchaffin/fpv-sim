"""Red Mesa. Metre-scale sandstone, a narrow-gauge ore line and a cliff road.

The seed changes the ground, scrub and talus. Stone silhouettes, structures
and the flight paths through them stay fixed.
"""
from math import cos, exp, pi, sin, tau
from random import Random

from mesh import add, cross, lerp, mul, norm, rgb, sub


SAND = 'f1bc87'
CAP = 'ef9b67'
SHALE = 'b4573a'
BEDS = ('d47851', 'e4895b', 'cc6547', 'dc8151', 'b3523a', 'cf6d47',
        'f1a576', 'dd8454', 'ba5a3f', 'ca714a', 'df8054', 'ee9b63')
TIMBER = 'a47752'
TAR = '67483b'
STEEL = '898083'
SAGE = '81b3a4'
CREAM = 'fee3aa'


def surface(site, a, b, c, d, tint, solid=True):
    # Split twists explicitly so the normal always follows the contact plane.
    site.face((a, b, c), 'rock', tint, solid)
    site.face((a, c, d), 'rock', tint, solid)


def desert(site, seed):
    """One continuous ground grid, level through the boundary and coarser beyond.

    Vertex colours follow a dry wash. The sand runs through both arches,
    under the rails and out between the needles.
    """
    rng = Random(seed ^ 0x51A7)
    far = [269, 288, 317, 354, 406, 475, 550, 633, 707, 780, 854, 934,
           1020, 1120, 1230, 1350]
    ticks = [-n for n in reversed(far)] + list(range(-256, 257, 4)) + far
    rows = []
    for z in ticks:
        row = []
        for x in ticks:
            d = max(abs(x), abs(z))
            if d <= 256:
                h = 0.
                wash = x + 10*sin(z*.054) + 6*cos(z*.034)
                t = .64*exp(-.0027*wash**2) + .14*sin(z*.044+x*.053)
                t += .16*cos(x*.11-z*.024) + rng.uniform(-.13, .13)
                shade = lerp(rgb('da8957'), rgb('ffdcaa'), .34+.66*t)
            else:
                height = 109 + 58*cos(x*.015+z*.007) + 32*sin(z*.012-x*.021)
                h = min(1, (d-256)/405)*(height+rng.uniform(-17, 35))
                shade = rgb(BEDS[rng.randrange(len(BEDS))])
            row.append(((x, h, z), shade))
        rows.append(row)
    for j in range(len(ticks)-1):
        for i in range(len(ticks)-1):
            cell = (rows[j][i], rows[j+1][i], rows[j+1][i+1], rows[j][i+1])
            solid = all(max(abs(x), abs(z)) <= 256 for (x, _, z), _ in cell)
            # Group the distant hills into larger render batches.
            center = cell[0][0]
            batch = site.batch(center if solid else mul(center, .22), 'rock')
            for indices in ((0, 1, 2), (0, 2, 3)):
                pts = tuple(cell[k][0] for k in indices)
                normal = norm(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))
                batch.put(pts, normal, SAND, solid)
                colors = batch.colors
                for k, n in enumerate(indices):
                    for ch in range(3):
                        colors[-12+4*k+ch] = cell[n][1][ch]


# Fractional height and radius. Thin projecting sills alternate with steep
# flutes and a pile of fallen stone at the foot of each stack.
BLUFF = ((0, 1.04), (.16, .84), (.29, .76), (.32, .81), (.37, .77),
         (.55, .68), (.58, .63), (.61, .67), (.76, .63), (.82, .57),
         (.93, .56), (.95, .60), (.98, .58), (1, .51))
NEEDLE = ((0, 1), (.15, .75), (.21, .8), (.26, .64), (.48, .5), (.51, .54),
          (.82, .38), (.86, .32), (.89, .44), (.96, .41), (1, .32))
SCREE = ((0, 1.), (.35, .88), (.87, .66), (1., .35))


def stack(site, x, z, rx, rz, h, profile=BLUFF, n=19, solid=True):
    rng = Random(round(x*1577 + z*177 + h*491))
    turn = rng.random()*tau
    tilt = rng.uniform(-.22, .22)
    skip = rng.randrange(len(BEDS))
    columns = []
    for i in range(n):
        a = turn + tau*(i+rng.uniform(-.25, .25))/n
        reach = rng.uniform(.82, 1.09)
        columns.append((reach*cos(a), reach*sin(a), rng.uniform(-.018, .018)))
    for k, (level, radius) in enumerate(profile):
        ring = []
        for u, v, ripple in columns:
            r = radius*rng.uniform(.95, 1.04)
            y = (level + ripple + .034*v*tilt + rng.uniform(-.007, .007))*h
            ring.append((x + rx*(u*r+level*tilt), y if k else -.24, z + rz*v*r))
        if k:
            shade = BEDS[(k+skip) % len(BEDS)]
            for i in range(n):
                surface(site, last[i-1], ring[i-1], ring[i], last[i], shade, solid)
        last = ring
    for i in range(n):
        site.face(((x+rx*tilt, 1.015*h, z), ring[i], ring[i-1]), 'rock', CAP, solid)


def bridge_rock(site, z, scale):
    """Wind-cut span joining the eroded cheeks of a former fin."""
    def p(x, y, depth):
        return (scale*x, scale*y, z+scale*depth)

    for s in (-1, 1):
        stack(site, s*28*scale, z, 15*scale, 13*scale, (38+s*3)*scale)
        stack(site, s*39*scale, z+s*5*scale, 17*scale, 15*scale, (30-s*5)*scale)
    rng = Random(round(z))
    steps, sides = 36, 20
    for col in range(steps+1):
        t = col*2/steps-1
        lower = 24 - 4*t*t - 15*t**6 + sin(t*5)
        upper = 33 + 2*sin(5*t) + 1.2*cos(8*t)
        ring = []
        for i in range(sides):
            a = i*tau/sides
            h = lower+(upper-lower)*(.5+.5*cos(a))
            d = (6.8+4.8*t*t)*sin(a)*(1+.12*cos(a*6))
            ring.append(p(28*t, h+rng.uniform(-.44, .44), d+sin(5*t)+rng.uniform(-.35, .35)))
        if col:
            for i in range(sides):
                bed = int(4.8*(1+cos((i-.5)*tau/sides)))
                surface(site, prev[i-1], prev[i], ring[i], ring[i-1], BEDS[bed])
        if col in (0, steps):
            for i in range(sides):
                end = (p(28*t, (upper+lower)/2, sin(5*t)), ring[i-1], ring[i])
                site.face(end if col else end[::-1], 'rock', SHALE)
        prev = ring


def chimney(site):
    """An unbroken annular rim above a pair of opposing east-west windows."""
    n = 40
    cx, cz = 96., -136.
    rng = Random(416)
    flutes = [rng.uniform(.93, 1.09) for _ in range(n)]
    jambs = {4, 16, 24, 36}
    for j, (y, r) in enumerate(((-.2, 23), (4, 21), (11, 17), (14, 18),
                                (17, 19), (18, 17), (24, 16), (26, 16.8),
                                (34, 15.5), (38, 14.5), (40, 16), (42, 15))):
        def rim(radius, i):
            a = i*tau/n
            radius *= flutes[i]*rng.uniform(.965, 1.035)
            h = y + (sin(a*3)*1.24+.66*cos(a*8))*j/11
            return (cx+cos(a)*radius, h, cz+sin(a)*radius)
        inner = [rim(6.8+.48*sin(.42*y), i) for i in range(n)]
        outer = [rim(r, i) for i in range(n)]
        if j:
            for i in range(n):
                opening = abs(sin((i-.5)*tau/n)) < .59
                if j <= 2 and opening:
                    if j == 2:
                        surface(site, inner[i-1], outer[i-1], outer[i], inner[i], SHALE)
                else:
                    surface(site, prev_out[i-1], outer[i-1], outer[i], prev_out[i], BEDS[j])
                    surface(site, prev_in[i], inner[i], inner[i-1], prev_in[i-1], BEDS[j])
                if j <= 2 and i in jambs:
                    plane = (prev_in[i], inner[i], outer[i], prev_out[i])
                    surface(site, *(plane if i in (4, 24) else plane[::-1]), BEDS[j])
                if j == 11:
                    surface(site, inner[i], outer[i], outer[i-1], inner[i-1], SAND)
        prev_in, prev_out = inner, outer


def landscape(site):
    bridge_rock(site, 66, 1.)
    bridge_rock(site, -103, .51)
    chimney(site)
    for x, z, rx, rz, h in (
        (-68, 80, 34, 41, 56), (-101, 52, 25, 36, 39), (56, 42, 27, 32, 61),
        (-64, -112, 37, 29, 57), (-93, -148, 32, 40, 33), (48, -94, 28, 25, 44),
        (-185, -134, 29, 44, 69), (-133, -207, 46, 35, 51), (15, -221, 63, 29, 36),
        (151, -216, 42, 40, 62), (221, -101, 37, 63, 62), (178, 93, 43, 76, 55),
        (205, 135, 33, 49, 77), (126, 221, 39, 30, 38), (-94, 229, 49, 34, 50),
        (-212, 104, 38, 43, 60), (-207, 160, 33, 47, 44), (-165, -14, 39, 50, 49),
        (169, -16, 43, 41, 58), (-236, 22, 44, 62, 42), (238, -24, 33, 41, 33)
    ):
        stack(site, x, z, rx, rz, h, n=27)
    for x, z, width, h in (
        (-43, 104, 13, 49), (-29, 114, 8, 28), (40, 116, 16, 68), (57, 124, 12, 58),
        (51, 107, 7, 29), (-119, 173, 11, 55), (-132, 183, 9, 40), (62, 175, 9, 23),
        (-89, -66, 13, 42), (-55, -48, 8, 31), (-66, -43, 7, 27), (39, -62, 11, 42),
        (71, -72, 13, 63), (89, -68, 9, 35), (-28, -184, 14, 32), (-41, -174, 8, 43),
        (74, -184, 9, 53), (89, -172, 10, 32), (160, -90, 11, 42), (167, -104, 9, 35),
        (-175, 66, 11, 52), (-163, 54, 10, 41), (-138, -107, 12, 49), (-116, -117, 8, 25)
    ):
        stack(site, x, z, width, width*.86, h, NEEDLE)
    for j in range(29):
        a = j*tau/29
        d = 452+71*sin(a*9)
        stack(site, cos(a)*d, sin(a)*d, 89, 66, 112+43*cos(a*7), BLUFF, 16, False)


def ore_car(site, x, finish):
    # Track top is 22.35 m. Short two-axle cars leave the bridge centre open.
    site.box((x, 23.13, -16), (5.8, .33, 2.16), 'plate', TAR)
    site.box((x, 22.93, -16), (6.3, .23, .22), 'iron', STEEL)
    for axle in (x-1.84, x+1.84):
        site.tube((axle, 22.69, -17), (axle, 22.69, -15), .08, 'iron', TAR)
        for s in (-1, 1):
            site.tube((axle, 22.69, -16+s*.63), (axle, 22.69, -16+s*.82),
                      .34, 'iron', STEEL, sides=16)
            site.box((axle, 22.83, -16+s*.94), (.53, .44, .23), 'iron', TAR)
    for side in (-1, 1):
        z = -16+side
        site.box((x, 24.1, z), (5.67, 1.7, .09), 'plate', finish)
        site.box((x+side*2.79, 24.1, -16), (.10, 1.7, 2), 'plate', finish)
        for y in (23.4, 24.94):
            site.box((x, y, z), (5.71, .12, .19), 'iron', TAR)
        for i in range(-2, 3):
            site.box((x+i*1.36, 24.1, z+side*.055), (.11, 1.67, .12), 'iron', STEEL)
        site.label((x+.68*side, 24.2, z+side*.055), f'{abs(x):02d}', .52,
                   0 if side == 1 else 180, CREAM)


def trestle(site):
    # A continuous low passage along the centreline of the timber bents.
    for x in range(-120, 121, 16):
        for s in (-1, 1):
            def leg(h):
                return (x, h, -16+s*(5.5-.177*h))
            site.box(leg(.48), (1.46, .96, 1.64), 'wall', CREAM)
            site.beam(leg(.55), leg(20.85), .58, .61, 'iron', TIMBER)
            for y in (1.3, 9.8, 20):
                site.box(leg(y), (.69, .43, .82), 'plate', STEEL)
            site.beam(leg(19.96), (x, 9.8, -16-s*3.72), .34, .38, 'iron', TAR)
            if x < 120:
                # The main gate is clear through the middle of the bridge.
                for a, b in ((1, 9.8), (9.8, 20)):
                    if x == -8:
                        break
                    site.beam(leg(a), add(leg(b), (16, 0, 0)), .31, .36, 'iron', TIMBER)
                    site.beam(leg(b), add(leg(a), (16, 0, 0)), .34, .33, 'iron', TIMBER)
        site.box((x, 9.8, -16), (.7, .46, 8.6), 'iron', TAR)
        site.box((x, 20.55, -16), (.84, .76, 5.15), 'iron', TIMBER)
    for s in (-1, 1):
        site.box((0, 21.27, -16+s), (308, .87, .65), 'iron', TAR)
        site.box((0, 22.25, -16+s*.72), (308, .2, .12), 'iron', STEEL)
        site.box((0, 21.98, -16+s*1.47), (308, .31, .21), 'iron', TIMBER)
        for side in (-1, 1):
            site.box((side*64, 9.84, -16+s*4.16), (112, .43, .29), 'iron', TAR)
        for x in range(-120, 121, 16):
            site.box((x, 21.27, -16+s*1.37), (.48, .82, .10), 'iron', STEEL)
            for dx in (-.15, .15):
                for y in (21.04, 21.5):
                    site.tube((x+dx, y, -16+s*1.41), (x+dx, y, -16+s*1.49), .054,
                              'iron', CREAM, sides=6)
        site.box((0, 20.51, -16+s*2.1), (9, 1.54, .18), 'paint', SAGE)
        site.label((0, 20.5, -16+s*2.2), 'RED  MESA    •    1912', .85,
                   0 if s == 1 else 180, CREAM)
    for i in range(-207, 208):
        site.box((i*.74, 21.94, -16), (.29, .44, 3.26), 'iron', TIMBER)
    for x in (-64, -58, -52, -46, 47, 53, 59, 65, 71):
        ore_car(site, x, (TAR, SAGE, SHALE)[x % 3])


def trail(site):
    """Three sloping runs, linked by level semicircles below a lookout."""
    # A narrow-gauge mine tramway on pilings with a stepped cut behind it.
    nodes = []
    for j, (x, z, y, sign) in enumerate(((90, 155, 28, -1), (106, 55, 20, 1),
                                         (122, 155, 12, -1))):
        for k in range(21):
            nodes.append((x, y-.4*k, z+5*k*sign, -sign, 0))
        if j < 2:
            for k in range(1, 16):
                a = pi*k/16
                nodes.append((x+8-8*cos(a), y-8, z+sign*(100+8*sin(a)),
                              -sign*cos(a), sin(a)))
    def pt(node, across, up):
        x, y, z, dx, dz = node
        return (x+dx*across, y+up, z+dz*across)
    for i, b in enumerate(nodes):
        # Closely spaced handrail posts around the two hairpins.
        post = i % 2 == 0
        frame = i % 2 == 0 if b[4] == 0 else i % 4 == 0
        for s in (-1, 1):
            if post:
                site.beam(pt(b, s*2.23, -.58), pt(b, s*2.23, 1), .14, .14, 'iron', TIMBER)
                site.beam(pt(b, s*2.23, .64), pt(b, s*2.23, .92), .15, .15, 'paint', CREAM)
            if frame:
                q = pt(b, s*1.86, -.57)
                site.beam(q, (q[0], 0, q[2]), .36, .36, 'iron', TIMBER)
                site.box((q[0], .35, q[2]), (.88, .7, .88), 'wall', SAND)
            if not i:
                continue
            a = nodes[i-1]
            site.beam(pt(a, s*2.23, 1.), pt(b, s*2.23, 1.), .13, .13, 'iron', TAR)
            site.beam(pt(a, s*1.85, -.47), pt(b, s*1.85, -.47), .3, .53, 'iron', TAR)
            site.beam(pt(a, s*.8, .055), pt(b, s*.8, .055), .105, .13, 'iron', STEEL)
        if frame:
            site.beam(pt(b, -2.35, -.71), pt(b, 2.35, -.71), .37, .39, 'iron', TIMBER)
            depth = min(b[1]/2, 6.)
            for s in (-1, 1):
                site.beam(pt(b, s*1.86, -.79), pt(b, -s*1.86, -depth), .22, .21, 'iron', TAR)
        if not i:
            continue
        corners = (pt(a, -2.23, 0), pt(a, 2.23, 0), pt(b, 2.23, 0), pt(b, -2.23, 0))
        site.face(corners, 'plate', TIMBER)
        base = [add(p, (0, -.25, 0)) for p in corners]
        site.face(base[::-1], 'plate', TAR)
        for j in (0, 2):
            site.face((corners[j], corners[j-1], base[j-1], base[j]), 'iron', TIMBER)
    site.box((90, 27.8, 161), (10, .4, 12), 'plate', TIMBER)
    for x in (86, 94):
        for z in (157, 165):
            site.box((x, 13.8, z), (.6, 27.6, .6), 'iron', TIMBER)
            site.beam((x, 1, z), (x, 13.8, 322-z), .28, .28, 'iron', TAR)
            site.beam((x, 13.8, z), (x, 27.6, 322-z), .28, .28, 'iron', TAR)
            site.beam((x, 13.8, z), (180-x, 27.6, z), .29, .29, 'iron', TAR)
        site.railing((x, 28, 155), (x, 28, 166), SAGE)
    site.railing((86, 28, 166), (94, 28, 166), SAGE)
    site.ladder(94.31, 165, .5, 28.9)
    # Short terminal ramp into the flats below the railway.
    site.beam((122, 3.85, 55), (122, -.2, 31), 4.45, .32, 'plate', TIMBER)
    for s in (-1, 1):
        site.beam((122+s*.8, 4.06, 55), (122+s*.8, -.02, 31), .1, .14, 'iron', STEEL)
        for k in (1, 2):
            h = 4-1.35*k
            site.box((122+s*1.85, .5*h, 55-8*k), (.38, h, .38), 'iron', TIMBER)


def pumping_station(site):
    """A static farm windpump, a banded cistern and an open engine shed."""
    def tower(x, z, width, top, taper):
        for s in (-1, 1):
            for t in (-1, 1):
                def corner(y, dx=s, dz=t):
                    radius = width*(1.-taper*y/top)
                    return (x+dx*radius, y, z+dz*radius)
                site.box(corner(.33), (1, .66, 1), 'wall', CREAM)
                site.beam(corner(.4), corner(top), .36, .36, 'iron', TIMBER)
                for j in range(1, 4):
                    y = top*j/3
                    q = corner(y, -s, t) if s == t else corner(y, s, -t)
                    site.beam(corner(y), q, .24, .24, 'iron', TAR)
                    if j > 1:
                        site.beam(corner(y-top/3), q, .19, .19, 'iron', TIMBER)
    x, z = -121., 125.
    tower(x, z, 4., 15, .27)
    site.box((x, 15.2, z), (8.7, .42, 8.7), 'iron', TIMBER)
    site.tube((x, 15.4, z), (x, 22, z), 3.93, 'clad', SAGE, sides=32)
    for j in range(6):
        y = 15.56+j*1.24
        site.tube((x, y, z), (x, y+.14, z), 3.99, 'iron', TAR, sides=32)
    site.tube((x, 22, z), (x, 23.68, z), 4.6, 'red', CREAM, sides=32, r2=.35)
    site.ladder(x+3, z+4.41, .25, 16)
    site.box((x, 18.79, z+3.94), (4.4, 2, .18), 'paint', TAR)
    site.label((x, 18.79, z+4.04), 'R M   04', 1., 0, CREAM)

    x, z = -88., 151.
    tower(x, z, 3.45, 20.5, .87)
    site.box((x, 20.5, z), (1.3, .57, 1.3), 'iron', TIMBER)
    site.tube((x, 20.5, z-3), (x, 20.5, z+2.5), .26, 'iron', STEEL)
    site.tube((x, 20.5, z+1.58), (x, 20.5, z+2.21), .81, 'paint', SHALE)
    site.beam((x, 20.5, z-2.), (x, 21.7, z-8), .18, .18, 'iron', STEEL)
    site.box((x, 21.68, z-8), (.14, 2.22, 3.44), 'clad', CREAM)
    site.box((x, 21.68, z-9.25), (.17, 2.18, .57), 'paint', SHALE)
    for i in range(18):
        def rim(r, offset):
            a = (i+offset)*tau/18
            return (x+cos(a)*r, 20.5+sin(a)*r, z+1.94)
        site.beam(rim(.5, 0), rim(5.95, 0), .095, .095, 'iron', STEEL)
        for d in (2.65, 5.73):
            site.beam(rim(d, 0), rim(d, 1), .105, .105, 'iron', TAR)
        # Close each tapered vane on all sides, including the windward edge.
        front = (rim(2.8, 0), rim(6.35, 0), add(rim(6.35, .74), (0, 0, .42)),
                 add(rim(2.8, .58), (0, 0, .15)))
        rear = [add(p, (0, 0, -.08)) for p in front]
        tint = CREAM if i % 3 else SHALE
        site.face(front, 'paint', tint)
        site.face(rear[::-1], 'paint', tint)
        for j in range(4):
            site.face((front[j], front[j-1], rear[j-1], rear[j]), 'iron', STEEL)

    for x in (-161, -149):
        for z in range(104, 137, 8):
            site.box((x, 4.5, z), (.37, 9, .37), 'iron', TIMBER)
            site.box((x, .67, z), (.93, 1.34, .93), 'wall', CREAM)
            site.beam((x, 6, z), (-155, 10, z), .27, .27, 'iron', TAR)
            if x == -161:
                site.box((-155, 8.8, z), (12.5, .34, .33), 'iron', TAR)
            site.beam((x, 9, z), (-155, 12, z), .29, .3, 'iron', TIMBER)
        site.box((x, 8.84, 120), (.27, .41, 33), 'iron', TIMBER)
        for i in range(17):
            if x == -149 and i in (3, 4, 6, 11):
                continue
            z = 104+i*2
            site.beam((x, 9.18, z), (-155, 12.18, z), 1.99, .12, 'clad', SAGE)
    site.box((-155, 9.8, 136), (8.3, 1.43, .14), 'paint', SHALE)
    site.label((-155, 9.8, 136.08), 'P U M P   S H E D', .71, 0, CREAM)
    site.pipe((-147, .7, 125), (-127, .7, 125), .36, SAGE)
    site.pipe((-127, .7, 125), (-127, 16, 125), .34, SAGE)
    site.pipe((-127, 16, 125), (-124.5, 16, 125), .34, SAGE)


def scrub(site, seed):
    rng = Random(seed ^ 0xD057)

    def cactus(x, z, h):
        def limb(a, b, r):
            site.tube(a, b, r, 'paint', '709660', sides=9, r2=r*.91)
            site.tube(b, add(b, (0, .73*r, 0)), r*.91, 'paint', 'b7bf74', sides=9, r2=.035)
        limb((x, 0, z), (x, h, z), .065*h)
        for s in (-1, 1):
            y = h*rng.uniform(.24, .61)
            q = (x+s*h*.21, y+.11*h, z+s*.3)
            site.tube((x, y, z), q, .044*h, 'paint', '709660', sides=9)
            limb(add(q, (0, -.03*h, 0)), add(q, (0, .17*h, 0)), .044*h)

    def bunch(x, z, h):
        # Low, soft, double-sided yucca leaves. The taller cacti are solid.
        for i in range(13):
            a = tau*i/13
            width = rng.uniform(.036, .088)
            left = (x-width*sin(a), -.024, z+width*cos(a))
            right = (x+width*sin(a), -.024, z-width*cos(a))
            reach = rng.uniform(.27, .87)*h
            tip = (x+reach*cos(a), h-reach*.67, z+reach*sin(a))
            tint = rng.choice(('c6b969', '8a994c', 'd0ae6c', '9f9859'))
            site.face((left, right, tip), 'paint', tint, False)
            site.face((right, left, tip), 'paint', tint, False)

    # The clusters sit clear of the full wash, chimney exit, pump station,
    # trestle and switchbacks. Seed variation stays within each safe parcel.
    plots = [(-16, 144), (12, 138), (-19, 96), (18, 84), (13, 62), (-16, 43),
             (16, 25), (-26, -37), (24, -43), (-16, -59), (-18, -133), (26, -161),
             (-119, -36), (-102, 8), (-75, -33), (68, -35), (108, 6), (118, -52),
             (152, -116), (131, -153), (73, -117), (46, -160), (96, -104),
             (82, 65), (78, 143), (124, 178), (131, 55), (-136, 135), (-109, 115)]
    for x, z in plots:
        cactus(x, z, rng.uniform(2.2, 5.6))
    for _ in range(520):
        x, z = rng.uniform(-236, 236), rng.uniform(-236, 236)
        if (abs(x) < 23 or abs(z+16) < 23 or (x > 0 and abs(z+136) < 26)
                or (75 < x < 137 and z > 20) or (-168 < x < -70 and 80 < z < 183)):
            continue
        plots.append((x, z))
    for x, z in plots:
        for _ in range(3):
            bunch(x+rng.uniform(-4, 4), z+rng.uniform(-4, 4), rng.uniform(.34, .83))
        for _ in range(3):
            r = rng.uniform(.18, 1.37)
            stack(site, x+rng.uniform(-3, 3), z+rng.uniform(-3, 3), r, r*.7,
                  r*rng.uniform(.42, 1.13), SCREE, n=7)


def routes(site):
    site.pads.extend([
        ['wash', 'Sunset Arch', 0, .072, 148, 0, 'DOUBLE ARCH',
         'Fly low through the big arch.', 'Slip under the train to arch two.'],
        ['trestle', 'Ore line', -110, .072, -16, 90, 'TIMBER TUNNEL',
         'Stay below the first crossbeam.', 'Peel out at the middle span.'],
        ['lookout', 'Lookout deck', 90, 28.072, 161, 0, 'SWITCHBACKS',
         'Follow the rails downhill.', 'Bank right at the first hairpin.', -7],
        ['chimney', 'Eagle Window', 151, .072, -136, -90, 'CHIMNEY DIVE',
         'Climb above the sandstone rim.', 'Dive inside and exit to the west.', 16]
    ])
    site.views.extend([
        ['mesa_sun', -10, 11, 132, 3, 17, 47, 54],
        ['mesa_rail', 13, 13, 16, -9, 15, -20, 64],
        ['mesa_chimney', 112, 68, -139, 93, 22, -136, 64],
        ['mesa_trail', 78, 56, 139, 107, 13, 96, 66],
        ['mesa_pump', -103, 8, 180, -117, 11, 131, 60]
    ])
    for name, a, b, r in (
        ('arch approach', (0, 2, 148), (0, 6, 70), 1.7),
        ('bridge link', (0, 6, 70), (0, 6, -52), 3.8),
        ('keyhole', (0, 6, -52), (0, 5, -175), 2.6),
        ('ore line', (-110, 4, -16), (110, 4, -16), 2.8),
        ('ore turn', (-6, 4, -16), (0, 6, -32), 1.5),
        ('deck skim', (-35, 24, -16), (34, 24, -16), 1.22),
        ('tram descent', (90, 30, 161), (90, 22, 55), 1.2),
        ('tram return', (106, 22, 55), (106, 14, 155), 1.2),
        ('tram final', (122, 14, 155), (122, 4, 31), 1.2),
        ('tram underpass', (60, 2.1, 112), (133, 2.1, 112), .68),
        ('rim approach', (151, 47, -136), (96, 47, -136), 2.8),
        ('rim dive', (96, 68, -136), (96, 5, -136), 3.8),
        ('chimney pass', (151, 5, -136), (18, 5, -136), 3.4),
        ('wind pump', (-88, 2.5, 175), (-88, 2.5, 128), 1.7),
        ('tank base', (-121, 2.2, 146), (-121, 2.2, 99), 1.55),
        ('shed aisle', (-155, 4, 161), (-155, 4, 89), 2.2)
    ):
        site.test('Mesa '+name, a, b, r)
    for j, (x, z, sign, y) in enumerate(((98, 55, -1, 22), (114, 155, 1, 14))):
        p = (x-8, y, z)
        for i in range(1, 9):
            a = pi*i/8
            q = (x-8*cos(a), y, z+sign*8*sin(a))
            site.test(f'Mesa turn {j+1}.{i}', p, q, 1.27)
            p = q
    for name, a, b in (
        ('sand', (0, 5, 122), (0, -1, 122)),
        ('arch crown', (0, 16, 66), (0, 40, 66)),
        ('rim lip', (108, 52, -136), (108, 35, -136)),
        ('timber', (-110, 9.8, -16), (-98, 9.8, -16)),
        ('rail', (0, 18, -16.72), (0, 24, -16.72)),
        ('lookout', (90, 29, 161), (90, 20, 161)),
        ('tramway', (106, 25, 112), (106, 10, 112)),
        ('cistern', (-121, 18, 108), (-121, 18, 125))
    ):
        site.test('Mesa hit '+name, a, b, .18, False)


def build(site, seed):
    desert(site, seed)
    landscape(site)
    trestle(site)
    trail(site)
    pumping_station(site)
    scrub(site, seed)
    routes(site)
