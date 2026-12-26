"""Stranded cleanup equipment for the central turbine hall.

World metres, +Z south. Keep each installation on its own reserved floor
patch. No objects depend on a launch pad, camera or flight-controller state.
"""
from math import cos, sin, tau
from random import Random

from mesh import add
from works import CREAM, DARK, OXIDE, SAFETY, STEEL

FLOOR = .102
INK = '242c30'
RUBBER = '222322'
FIRE = 'd55529'
GOLD = 'ed9b2f'
SALT = 'f0e8ca'
AQUA = '497372'
SEA = '35706f'
DUST = '998669'
SMOKE = '625e54'
MAROON = '9d3a2e'
ZINC = 'a7b6b9'


def wheel(s, x, z, side, r):
    for lo, hi, ratio, color in ((-.167, .157, 1, RUBBER), (.157, .192, .62, DARK),
                                 (.192, .225, .47, GOLD), (.225, .261, .207, INK)):
        s.tube((x+side*lo, FLOOR+r, z), (x+side*hi, FLOOR+r, z), r*ratio,
               'paint', color, sides=12)
    for i in range(5):
        a = i*tau/5
        y = FLOOR+r+r*.334*sin(a)
        dz = r*.334*cos(a)
        s.tube((x+side*.224, y, z+dz), (x+side*.244, y, z+dz),
               .026, 'iron', ZINC, sides=6)


def lift(s):
    # The three scissor pairs rise in alternating tracks. Their centre pins
    # tie both side frames together and visibly mark the real obstructions.
    x, z = 8.63, 27.98
    s.box((x, .591, z), (1.52, .48, 3.46), 'paint', INK)
    s.box((x, .983, z), (1.923, .369, 3.69), 'paint', GOLD)
    s.box((x, 1.201, z), (1.887, .089, 3.54), 'plate', ZINC)
    for side in (-1, 1):
        for dz in (-1.24, 1.24):
            wheel(s, x+side*.904, z+dz, side, .396)
        s.box((x+side*.86, .657, z), (.288, .533, 1.47), 'paint', FIRE)
        s.box((x+side*1.02, .657, z), (.057, .381, 1.19), 'iron', INK)
        for k in range(6):
            s.box((x+side*1.057, .657, z-.465+k*.187), (.029, .311, .071), 'plate', ZINC)
        for j in range(4):
            s.box((x+side*.967, .989, z-1.37+j*.89), (.047, .139, .364),
                  'paint', SALT if j%2 else FIRE)
        s.box((x, .985, z+side*1.855), (1.22, .238, .066), 'paint', INK)
        for dx in (-.76, .76):
            s.box((x+dx, 1, z+side*1.863), (.15, .153, .063), 'paint', MAROON)
        # Sliding shoes run along each edge of the chassis.
        s.box((x+side*.683, 1.306, z), (.375, .16, 3.391), 'iron', SMOKE)
        s.box((x+side*.43, .778, z-1.929), (.065, .904, .068), 'iron', INK)
        for h in (.441, 1.13):
            s.box((x+side*.43, h, z-1.82), (.07, .072, .245), 'iron', INK)
    for h in (.381, .683, .985):
        s.box((x, h, z-1.933), (.887, .064, .131), 'plate', ZINC)
    for level in range(3):
        y = 1.401+level*1.46
        for side in (-1, 1):
            for direction in (-1, 1):
                u = x+side*(.67+.081*direction)
                a = (u, y, z-1.45*direction)
                b = (u, y+1.46, z+1.45*direction)
                s.beam(a, b, .143, .197, 'paint', FIRE)
            # Piston from the lower pivot to a lug on the opposite arm.
            # The middle pair deliberately leaves a slot between its braces.
            if level != 1:
                u = x+side*.859
                a, b = (u, y, z-1.45), (u, y+1.092, z-.719)
                s.tube(a, b, .047, 'plate', SALT, sides=8)
                s.tube(a, (u, y+.653, z-1.013), .094, 'iron', INK, sides=8)
                s.tube((x+side*.59, b[1], b[2]), (x+side*.959, b[1], b[2]),
                       .106, 'iron', ZINC, sides=8)
        for yy, dz in ((y, -1.45), (y, 1.45), (y+.73, 0)):
            s.tube((x-.878, yy, z+dz), (x+.878, yy, z+dz), .073,
                   'iron', INK, sides=8)
            for side in (-1, 1):
                s.tube((x+.793*side, yy, z+dz), (x+.887*side, yy, z+dz),
                       .122, 'paint', GOLD, sides=8)
    s.box((x, 5.819, z+.19), (2.08, .213, 4.022), 'plate', DARK)
    s.box((x, 5.942, z+.19), (2.13, .181, 4.063), 'paint', FIRE)
    # Two shoes on each side retain the upper ends of the linkage.
    for side in (-1, 1):
        for end in (-1, 1):
            s.box((x+.689*side, 5.691, z+end*1.45), (.421, .193, .503), 'iron', INK)
            s.tube((x+.564*side, 5.689, z+end*1.45),
                   (x+.944*side, 5.689, z+end*1.45), .118, 'paint', GOLD, sides=9)
    # End rails have a steel kick plate. An access chain sags across one end.
    for side in (-1, 1):
        xx = x+side*1.019
        s.box((xx, 6.122, z+.19), (.089, .258, 4.061), 'paint', GOLD)
        for dz in (-1.791, -.45, .89, 2.18):
            s.box((xx, 6.602, z+dz), (.074, 1.183, .074), 'iron', FIRE)
        for h in (6.568, 7.16):
            s.box((xx, h, z+.19), (.081, .076, 4.052), 'paint', FIRE)
        for h in (6.117, 6.568, 7.16):
            if side > 0:
                s.box((x, h, z+2.18), (2.1, .231 if h < 6.2 else .074, .079), 'paint', FIRE)
            s.box((x+.717*side, h, z-1.791), (.628, .231 if h < 6.2 else .074, .079),
                  'paint', FIRE)
        s.box((x+.413*side, 6.61, z-1.791), (.079, 1.119, .079), 'iron', FIRE)
        s.beam((x+.413*side, 6.81, z-1.791), (x, 6.65, z-1.791), .036, .039, 'iron', STEEL)
        s.box((xx+side*.07, 6.439, z-.22), (.08, .731, 1.69), 'paint', INK)
        s.label((xx+side*.129, 6.439, z-.22), 'LIFT   06', .408, 90*side, SALT)
    s.box((x+.804, 6.916, z+1.42), (.49, .316, .647), 'iron', INK)
    s.tube((x+.793, 7, z+1.446), (x+.793, 7.322, z+1.446), .049, 'paint', FIRE, sides=8)
    # A work light beside the chain access.
    s.box((x-.621, 7.122, z-1.842), (.437, .261, .188), 'paint', INK)
    s.box((x-.621, 7.122, z-1.946), (.375, .178, .047), 'plate', CREAM)
    # Chocks hold the wheels on the abandoned work platform.
    for side in (-1, 1):
        s.box((x+.903*side, .187, z-1.59), (.417, .17, .142), 'paint', GOLD)
        s.box((x+.903*side, .187, z+1.59), (.417, .17, .142), 'paint', GOLD)


def generator(s):
    x, z = -8.86, 27.61
    # A tired generator set sits on two rails and four anti-vibration pads.
    for side in (-1, 1):
        s.ibeam((x+.799*side, .207, z-1.924), (x+.799*side, .207, z+1.924),
                .217, .21, OXIDE)
        for end in (-1, 1):
            s.box((x+.799*side, .374, z+end*1.286), (.27, .148, .261), 'paint', RUBBER)
            s.box((x+.909*side, 1.25, z+end*1.668), (.139, 1.616, .143), 'iron', SEA)
            # The chassis sits on thick rubber mounts, separate from its rails.
            s.box((x+.799*side, .325, z+end*1.286), (.319, .038, .33), 'plate', ZINC)
            s.tube((x+.799*side, .291, z+end*1.814),
                   (x+.799*side, .354, z+end*1.814), .063, 'iron', ZINC, sides=6)
        s.box((x+.917*side, 1.936, z), (.16, .17, 3.366), 'paint', SEA)
    s.box((x, .507, z), (1.928, .211, 3.441), 'iron', INK)
    s.box((x, 2.049, z), (2.024, .133, 3.523), 'clad', SEA)
    s.box((x, 1.257, z+1.648), (1.848, 1.361, .153), 'iron', AQUA)
    s.box((x-.856, 1.237, z), (.172, 1.422, 3.23), 'green', '96ab96')
    # The missing right cover exposes the longitudinal alternator and oil lines.
    s.tube((x, 1.14, z+.25), (x, 1.14, z+1.52), .447, 'iron', SEA, sides=14)
    for dx in (-.326, .326):
        for at in (-.849, -.121, .455, 1.311):
            s.box((x+dx, .679, z+at), (.295, .174, .213), 'iron', INK)
            if at > 0:
                s.box((x+dx, .765, z+at), (.161, .232, .166), 'iron', AQUA)
                s.tube((x+dx*1.319, .746, z+at), (x+dx*1.319, .804, z+at),
                       .039, 'plate', ZINC, sides=6)
    s.box((x+.312, 1.571, z+.895), (.489, .334, .659), 'iron', SEA)
    s.box((x+.569, 1.571, z+.895), (.059, .288, .611), 'paint', INK)
    for k in range(5):
        s.box((x+.602, 1.571, z+.686+.103*k), (.028, .177, .044), 'plate', ZINC)
    # Slack leads run from the terminal box to the back of the gauges.
    for k, color in enumerate((INK, FIRE)):
        pts = [(x+.414, 1.536+k*.094, z+1.19), (x+.632, 1.409+k*.094, z+1.29),
               (x+.66, 1.054+k*.094, z+1.396), (x+.431, 1.229+k*.094, z+1.61)]
        for a, b in zip(pts, pts[1:]):
            s.tube(a, b, .031, 'paint', color, sides=6)
    for i in range(8):
        h = z+.35+i*.15
        s.tube((x, 1.14, h), (x, 1.14, h+.065), .501, 'iron', ZINC if i%3 == 0 else DARK, sides=14)
    s.box((x, 1.079, z-.457), (1.093, .923, 1.403), 'iron', OXIDE)
    for j in range(4):
        q = z-.972+j*.318
        s.box((x+.045, 1.625, q), (.76, .234, .29), 'iron', INK)
        s.tube((x+.32, 1.433, q), (x+.698, 1.433, q), .095, 'iron', ZINC, sides=8)
        s.tube((x+.698, 1.448, q), (x+.698, .818, q), .083, 'iron', ZINC, sides=8)
    s.tube((x+.698, .818, z-1.16), (x+.698, .818, z+.714), .099, 'iron', OXIDE, sides=8)
    for dz in (-1.147, .191, .706):
        s.tube((x+.698, .818, z+dz-.044), (x+.698, .818, z+dz+.044),
               .136, 'iron', ZINC, sides=8)
    s.tube((x+.698, .818, z+.714), (x+.298, 1.05, z+.714), .081, 'iron', DARK, sides=8)
    s.box((x, 1.212, z-1.579), (1.751, 1.368, .237), 'paint', INK)
    for i in range(13):
        s.box((x-.762+i*.127, 1.221, z-1.706), (.042, 1.243, .095), 'iron', STEEL)
    # Control panel and a weather cover, legible when coming through the door.
    s.box((x+.211, 1.224, z+1.757), (1.06, .792, .121), 'plate', INK)
    s.box((x+.211, 1.663, z+1.836), (1.156, .087, .371), 'paint', SEA)
    for dx, needle in ((-.113, -.052), (.21, -.065), (.533, .019)):
        s.tube((x+dx, 1.395, z+1.81), (x+dx, 1.395, z+1.863), .128, 'iron', DARK, sides=12)
        s.tube((x+dx, 1.395, z+1.86), (x+dx, 1.395, z+1.871), .105, 'paint', SALT, sides=12)
        s.beam((x+dx, 1.395, z+1.882), (x+dx+needle, 1.46, z+1.882), .023, .022, 'paint', INK)
    for i, tint in enumerate((MAROON, FIRE, SALT, SAFETY, FIRE)):
        s.box((x-.159+.177*i, 1.087, z+1.837), (.124, .153, .061), 'paint', tint)
    s.box((x-.613, 1.228, z+1.751), (.333, 1.171, .105), 'paint', GOLD)
    # A detached panel leaning up against the far side.
    s.beam((x-1.436, .122, z), (x-.995, 1.454, z), 2.37, .122, 'clad', AQUA)
    s.tube((x-.416, 2.256, z-.94), (x-.416, 2.256, z+.676), .159, 'iron', INK, sides=10)
    for dz in (-.819, .544):
        s.tube((x-.416, 1.988, z+dz), (x-.416, 2.256, z+dz), .091, 'iron', OXIDE, sides=9)
    # Put the stencil in front of the beam's outer face at x+.997.
    s.label((x+1.014, 1.927, z), 'GEN  /  47', .164, 90, CREAM)


def lockers(s, rng):
    # Set back against the east wall below both headers. The face of each
    # cabinet looks into the room. Two of the doors have been left ajar.
    x = 17.14
    for i in range(8):
        z = 9.686+.614*i
        paint = rng.choice((AQUA, SEA, '808a73', ZINC))
        s.box((x, .17, z), (.59, .136, .584), 'iron', INK)
        for y in (.261, 1.753, 2.143):
            s.box((x, y, z), (.68, .05, .61), 'iron', DARK)
        s.box((x+.324, 1.199, z), (.065, 1.899, .611), 'plate', INK)
        for sign in (-1, 1):
            s.box((x, 1.207, z+.294*sign), (.685, 1.88, .023), 'iron', ZINC)
        if i in (2, 6):
            s.beam((x-.367, 1.186, z-.294), (x-.873, 1.186, z+.027),
                   .059, 1.865, 'iron', paint)
            s.box((x, .429, z), (.451, .29, .481), 'paint', DUST)
            s.box((x, .613, z), (.42, .079, .447), 'plate', DARK)
            continue
        s.box((x-.359, 1.205, z), (.064, 1.857, .57), 'iron', paint)
        s.box((x-.402, 1.822, z), (.033, .134, .256), 'paint', INK)
        s.label((x-.433, 1.822, z), str(i+21), .119, -90, SALT)
        for k in range(4):
            s.box((x-.397, 1.663-k*.072, z), (.027, .032, .343), 'paint', INK, False)
        s.box((x-.423, 1.133, z+.185), (.089, .193, .067), 'iron', STEEL)
    # A low bench and a toolbox clear of the branch and valve assembly.
    for z in (9.61, 11.92):
        for x in (15.534, 15.942):
            s.box((x, .317, z), (.093, .43, .109), 'iron', INK)
    for x in (15.54, 15.737, 15.934):
        s.box((x, .56, 10.77), (.166, .094, 2.653), 'paint', DUST)
    toolbox(s, 15.73, .607, 10.91)


def toolbox(s, x, base, z):
    s.box((x, base+.168, z), (.421, .336, .794), 'paint', MAROON)
    s.box((x, base+.359, z), (.452, .061, .82), 'iron', FIRE)
    for side in (-1, 1):
        s.box((x, base+.437, z+side*.136), (.052, .134, .043), 'paint', INK)
        s.box((x-.226, base+.241, z+side*.212), (.05, .124, .058), 'plate', ZINC)
    s.box((x, base+.495, z), (.051, .054, .299), 'paint', INK)


def reels(s):
    # Two timber drums with differently coloured lengths of cable left on them.
    for x, z, r, width, cable in ((-8.652, -28.503, .946, 1.513, INK),
                                  (-8.126, -26.665, .68, 1.313, OXIDE)):
        h = FLOOR+r
        s.tube((x-width*.5, h, z), (x+width*.5, h, z), r*.697, 'paint', cable, sides=16)
        for i in range(12):
            dx = x+width*(i/12-.5)
            s.tube((dx, h, z), (dx+width*.064, h, z), r*.729,
                   'iron', cable, sides=16, caps=False)
        for side in (-1, 1):
            a = x+side*(width*.5-.012)
            b = a+side*.124
            s.tube((a, h, z), (b, h, z), r, 'paint', DUST, sides=16)
            s.tube((b, h, z), (b+.057*side, h, z), .247, 'iron', INK, sides=10)
            for j in range(8):
                ang = j*tau/8
                y, dz = h+.337*cos(ang), z+.337*sin(ang)
                s.tube((b, y, dz), (b+.036*side, y, dz), .037, 'iron', STEEL, sides=6)
            for direction in (-1, 1):
                s.box((a, .193, z+direction*r*.617), (.269, .182, .174), 'paint', GOLD)
    # A cable tail curls onto the floor, with its plug still attached.
    previous = (-9.246, .53, -28.091)
    for p in ((-9.508, .204, -27.93), (-9.764, .15, -27.773),
              (-10.075, .15, -27.44), (-10.146, .15, -26.873)):
        s.tube(previous, p, .048, 'paint', INK, sides=7)
        previous = p
    s.box((-10.14, .187, -26.758), (.152, .17, .305), 'paint', OXIDE)


def cart(s):
    # East turbine service cart with two shelves and a removable lid.
    x, z = 8.613, -11.59
    for side in (-1, 1):
        for dz in (-.699, .699):
            s.box((x+.39*side, .837, z+dz), (.072, 1.191, .069), 'iron', ZINC)
            s.tube((x+.317*side, .232, z+dz), (x+.455*side, .232, z+dz),
                   .13, 'paint', INK, sides=8)
        s.box((x+.414*side, 1.257, z), (.061, .216, 1.472), 'iron', FIRE)
        s.box((x+.425*side, .497, z), (.061, .236, 1.475), 'iron', FIRE)
        s.box((x, 1.432, z+side*.699), (.861, .069, .071), 'iron', ZINC)
    for h in (.416, 1.182):
        s.box((x, h, z), (.896, .117, 1.456), 'plate', DARK)
    toolbox(s, x, 1.241, z-.246)
    for k in range(4):
        s.tube((x-.331, .556, z-.454+k*.202), (x+.343, .556, z-.454+k*.202),
               .083, 'iron', OXIDE, sides=9)
    s.beam((x+.898, .124, z), (x+.449, .89, z), 1.36, .076, 'paint', FIRE)


def build(site, seed):
    rng = Random(seed ^ 0x5245434C)
    lift(site)
    generator(site)
    lockers(site, rng)
    reels(site)
    cart(site)
    for name, a, b, r in (
        ('low channel', (0, 2.7, 39), (0, 2.7, -39), 2.08),
        ('right door reveal', (4.24, 1.41, 36), (4.24, 1.41, 24), .63),
        ('left door reveal', (-4.24, 1.41, 36), (-4.24, 1.41, 24), .63),
        ('lift overpass', (8.63, 8.36, 30.48), (8.63, 8.36, 19), .86),
        ('scissor slot', (5.81, 3.59, 28.93), (11.54, 3.59, 28.93), .235),
        ('lift return', (0, 2.12, 20), (21.45, 2.12, 20), .76),
        ('locker access', (13.85, 1.31, 16), (13.85, 1.31, 8), .69),
        ('cart overpass', (5.34, 2.71, -11.59), (12.64, 2.71, -11.59), .75),
        ('reel return', (-11.8, 2.92, -28.1), (-3.67, 2.92, -28.1), .64),
    ):
        site.test('reclaim '+name, a, b, r)
    for name, a, b in (
        ('lift chassis', (6, .93, 28), (11, .93, 28)),
        ('cross pin', (6, 3.59, 27.98), (11, 3.59, 27.98)),
        ('basket rail', (6, 7.16, 27.98), (11, 7.16, 27.98)),
        ('generator housing', (-5, 1.36, 27.61), (-10.2, 1.36, 27.61)),
        ('locker', (14, 1.32, 9.686), (17.39, 1.32, 9.686)),
        ('drum', (-6, .981, -28.503), (-10, .981, -28.503)),
        ('tray', (6, 1.217, -11.59), (10, 1.217, -11.59)),
    ):
        site.test('reclaim '+name, a, b, .105, False)
    site.views.extend([
        ['reclaim_lift', 1.45, 2.88, 24, 8.63, 3.64, 27.98, 65],
        ['reclaim_skid', -5.07, 1.54, 30.64, -8.74, 1.11, 27.65, 56],
    ])
