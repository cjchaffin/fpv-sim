"""Northbank process works. Manifolds share the rack end coordinates in generate.py.

The principal clearances are swept in _checks. Seed variations only affect
staining, loose paint and the condition of the machinery.
"""
from math import acos, cos, pi, sin, tan, tau
from random import Random

from mesh import X, Y, Z, add, basis, cross, dot, length, lerp, mul, norm, sub
from works import CREAM, DARK, OXIDE, SAFETY, STEEL, TEAL

SEAL = '423d37'
VERDIGRIS = '63887d'
GRIME = '856650'
WHITE = 'e9dfca'
OCHRE = 'd79d47'
RED = 'bc412b'
PIT = '5f625a'
# Ordered from northern to southern line on each rack.
LINES = ((.46, TEAL), (.23, SAFETY), (.32, STEEL), (.41, OXIDE))
SOUTH = ((42., 5.82), (53.2, 4.35))
NORTH = ((-55.58, 8.18), (-42.8, 7.38))


def build(site, seed):
    """Populate the hall and rack framework before planting the yard."""
    rng = Random(seed ^ 0x504D50)
    _returns(site)
    for index, (x, outward, rack) in enumerate((
        (-85., -1, SOUTH[0]), (-85., -1, SOUTH[1]),
        (-68., -1, NORTH[0]), (89., 1, NORTH[1])
    )):
        _station(site, x, outward, rack, index, rng)
    _turbine(site)
    _tank_farm(site, rng)
    _hoppers(site)
    _scrubbers(site, rng)
    _checks(site)


def _offset(p, axis, distance):
    return add(p, mul(axis, distance))


def _band(s, p, axis, r, tint=SEAL, depth=.1, sides=10, solid=True):
    a = _offset(p, axis, -.5 * depth)
    b = _offset(p, axis, .5 * depth)
    s.tube(a, b, r, 'iron', tint, solid, sides)


def _sweep(s, path, radius, tint, sides=12):
    """Continuous pipe wall, with UV distance and shared normals at each bend."""
    ring = [(cos(tau * i / sides), sin(tau * i / sides)) for i in range(sides)]
    circumference = tau * radius
    u = basis(path[0][1])[0]
    distance = 0.
    previous = None
    for center, tangent in path:
        # Carry the transverse frame around the bend. A fresh basis() here
        # would flip the seam on nearly vertical sections.
        u = norm(sub(u, mul(tangent, dot(tangent, u))))
        v = cross(tangent, u)
        normals = [add(mul(u, c), mul(v, sn)) for c, sn in ring]
        current = [_offset(center, n, radius) for n in normals]
        if previous:
            end = distance + length(sub(center, last))
            if end - distance < .00001:
                continue
            for i in range(sides):
                j = (i + 1) % sides
                a, b = i * circumference / sides, (i + 1) * circumference / sides
                s.face((previous[i], previous[j], current[j], current[i]), 'iron', tint, True,
                       ((a, -distance), (b, -distance), (b, -end), (a, -end)),
                       (prior_n[i], prior_n[j], normals[j], normals[i]))
            distance = end
        previous, prior_n, last = current, normals, center


def _run(s, points, radius, tint, bend=1.05, steps=5, sides=12):
    """Round each turn in a polyline at its true tangent points."""
    segments = [sub(b, a) for a, b in zip(points, points[1:])]
    directions = [norm(v) for v in segments]
    path = [(points[0], directions[0])]
    for i, p in enumerate(points[1:-1]):
        a, b = directions[i:i+2]
        angle = acos(max(-1., min(1., dot(a, b))))
        if angle < .0001:
            continue
        cut = min(bend * tan(angle * .5), .48 * length(segments[i]), .48 * length(segments[i + 1]))
        curve = cut / tan(angle * .5)
        assert curve > radius, (p, curve, radius)
        inside = norm(cross(cross(a, b), a))
        center = add(_offset(p, a, -cut), mul(inside, curve))
        for j in range(steps + 1):
            t = angle * j / steps
            radial = sub(mul(a, sin(t)), mul(inside, cos(t)))
            tangent = add(mul(a, cos(t)), mul(inside, sin(t)))
            path.append((_offset(center, radial, curve), tangent))
    path.append((points[-1], directions[-1]))
    _sweep(s, path, radius, tint, sides)


def _wheel(s, center, axis, r, tint=RED):
    # The rim and spokes both take hits. Coarse facets keep the valve readable
    # through the goggles without high-frequency wires or transparent cutouts.
    u, v = basis(axis)
    rim = []
    for i in range(13):
        a = i * tau / 12
        normal = add(mul(u, cos(a)), mul(v, sin(a)))
        tangent = sub(mul(v, cos(a)), mul(u, sin(a)))
        point = _offset(center, normal, r)
        rim.append((point, tangent))
        if i % 3 == 0 and i < 12:
            s.beam(center, point, r * .115, r * .105, 'iron', tint)
    _sweep(s, rim, .092 * r, tint, 5)
    _band(s, center, axis, r * .22, DARK, r * .42, 8)


def _valve(s, p, axis, r, handle, tint=OXIDE, wheel_color=RED):
    for sign in (-1, 1):
        _band(s, _offset(p, axis, sign * r * 1.08), axis, 1.34 * r, tint, r * .24)
        s.tube(_offset(p, axis, sign * r), p, r, 'iron', tint, True, 10, r * 1.28, False)
    _band(s, p, handle, 1.04 * r, tint, 2.1 * r)
    _band(s, _offset(p, handle, 1.26 * r), handle, .78 * r, STEEL, r * .46)
    top = _offset(p, handle, 2.26 * r)
    s.tube(_offset(p, handle, 1.32 * r), top, r * .19, 'iron', DARK, True, 6)
    _wheel(s, top, handle, r * 1.02, wheel_color)


def _terminal(x, rack, line):
    z, h = rack
    return (x, h + LINES[line][0], z - 1.51 + .99 * line)


def _joint(s, p, axis, r, tint):
    _band(s, p, axis, 1.135 * r, tint, .24, 12)
    _band(s, p, axis, 1.21 * r, SEAL, .046, 12)


def _returns(s):
    # A four-wide S offset crosses the north refinery service road. The
    # outermost line must turn last so adjacent bends never swap order.
    for i, (r, tint) in enumerate(LINES):
        a, b = _terminal(22., NORTH[0], i), _terminal(27., NORTH[1], i)
        lane = 25.91 - .938 * i
        _run(s, (a, (lane, a[1], a[2]), (lane, b[1], b[2]), b), r, tint, .82)
        _joint(s, a, X, r, tint)
        _joint(s, b, X, r, tint)
        mid = (lane, *lerp(a, b, .5)[1:])
        _band(s, mid, Z, 1.19 * r, DARK)
        s.box((lane, 7.625, -49.2), (r * 1.47, .73, .39), 'iron', DARK)
    for x in (21.66, 27.14):
        s.box((x, .28, -49.2), (.88, .56, .93), 'wall', CREAM)
        s.ibeam((x, .48, -49.2), (x, 7.55, -49.2), .31, .36, OXIDE)
        s.beam((x, 5.98, -49.2), (x + (1.23 if x < 24 else -1.23), 7.31, -49.2),
               .13, .12, 'iron', STEEL)
    s.ibeam((21.29, 7.32, -49.2), (27.52, 7.32, -49.2), .36, .38, STEEL)
    s.box((24.4, 7.28, -48.97), (2.67, .61, .11), 'paint', SEAL)
    s.label((24.4, 7.28, -48.89), '6.8 m', .45, 0, WHITE)

    # South rack. The adjoining rack is lower and numbered in reverse.
    # Each hot line steps down through a concentric reducer into its return.
    for i, (r, tint) in enumerate(LINES):
        j = 3 - i
        r2, tint2 = LINES[j]
        a, b = _terminal(-19., SOUTH[0], i), _terminal(-19., SOUTH[1], j)
        lane = -10.83 - 1.035 * i
        corner_a = (lane, a[1], a[2])
        corner_b = (lane, b[1], b[2])
        m = lerp(corner_a, corner_b, .53)
        axis = norm(sub(corner_b, corner_a))
        left, right = _offset(m, axis, -.43), _offset(m, axis, .43)
        _run(s, (a, corner_a, left), r, tint, 1.3)
        _run(s, (right, corner_b, b), r2, tint2, 1.3)
        s.tube(left, right, r, 'iron', GRIME, True, 12, r2, False)
        _band(s, left, axis, 1.17 * r, SEAL)
        _band(s, right, axis, 1.17 * r2, SEAL)
        _joint(s, a, X, r, tint)
        _joint(s, b, X, r2, tint2)
        for z in (45.5, 49.9):
            target = lerp(corner_a, corner_b, (z - a[2]) / (b[2] - a[2]))
            h = target[1] - (r if z < 46 else r2)
            deck = 5.04 if z < 46 else 4.49
            s.box((lane, (deck + h) * .5, z), (.47, h - deck + .22, .42), 'iron', DARK)
    for z, h in ((45.5, 5.04), (49.9, 4.49)):
        for x in (-14.93, -9.83):
            s.box((x, .31, z), (.84, .62, .86), 'wall', CREAM)
            s.ibeam((x, .4, z), (x, h, z), .31, .39, OXIDE)
            for level, tint in ((1.19, DARK), (1.51, SAFETY), (1.83, DARK)):
                s.box((x, level, z), (.43, .32, .39), 'paint', tint, False)
        s.ibeam((-15.21, h - .15, z), (-9.56, h - .15, z), .36, .38, STEEL)
    # A narrow valve catwalk on the exposed side. The support frames do
    # double duty as an expert gate under the pipes.
    s.catwalk(-9.22, 47.67, 4.87, 1.27, 6.7, rail=False)
    s.railing((-8.62, 4.87, 44.36), (-8.62, 4.87, 50.98))
    s.railing((-9.8, 4.87, 44.36), (-8.62, 4.87, 44.36))
    for z, y in ((45.5, 5.04), (49.9, 4.49)):
        s.beam((-9.83, y - 1.62, z), (-8.68, 4.6, z), .17, .19, 'iron', OXIDE)
    s.ladder(-9.18, 51.04, .08, 5.68)
    _valve(s, (-10.83, 5.79, 45.13), norm((0, -1.52, 14.17)), .46, X, TEAL)
    _valve(s, (-10.83, 5.33, 49.35), norm((0, -1.52, 14.17)), .41, X, OXIDE, SAFETY)


def _station(s, x, sign, rack, index, rng):
    """Top discharge enters the volute, the intake drops into the sump.

    The other three lines sit in their own access pit alongside the machine.
    This geometry uses the same outlet positions as the existing steelwork.
    """
    axis = mul(X, sign)
    base = _terminal(x, rack, 0)
    fx = x + 1.86 * sign
    z = base[2]
    y = 1.55
    tint = (VERDIGRIS, '6f857f', OXIDE, '739395')[index]
    p = (fx, y, z)

    def part(u, h=0., w=0.):
        return fx + u * sign, y + h, z + w

    # Each station has a square utility trench and a separate pump plinth.
    s.box((fx, .14, z + 1.98), (2.03, .28, 3.42), 'wall', 'b6ac94')
    s.box((fx, .292, z + 1.98), (1.72, .058, 3.13), 'plate', PIT)
    for i, (r, color) in enumerate(LINES):
        origin = _terminal(x, rack, i)
        _, h, line_z = origin
        end = (fx, y if i == 0 else .27, line_z)
        _run(s, (origin, (fx, h, line_z), end), r, color, .86, 5, 12)
        _joint(s, origin, X, r, color)
        _band(s, (fx, h - 1.36, line_z), Y, 1.16 * r, DARK)
        if i:
            _band(s, (fx, .42, line_z), Y, r + .097, OXIDE, .19)
        if i == 1:
            _valve(s, (fx, 1.53, line_z), Y, r, axis, OCHRE, RED)
        if i == 3:
            # Failed insulation and a shut-off on the hot return.
            _valve(s, (fx, 1.65, line_z), Y, r, Z, OXIDE, SAFETY)
            _band(s, (fx, 2.61, line_z), Y, .451, CREAM, .49)
    for dz in (.45, 3.46):
        for dx in (-.81, .81):
            s.box((fx + dx, .32, z + dz), (.094, .064, .1), 'iron', SEAL, False)
    # Sump entry and bolted base.
    intake_x = x - 1.23 * sign
    _run(s, (part(-.15), (intake_x, y, z), (intake_x, .2, z)), .32, tint, .72)
    s.box((intake_x, .17, z), (1.48, .34, 1.47), 'wall', CREAM)
    _band(s, (intake_x, .411, z), Y, .525, GRIME, .17)
    _band(s, part(-1.16), X, .47, DARK, .2)
    s.box(part(1.71, -1.34), (5.27, .42, 2.03), 'crack', 'c9bda9')
    s.box(part(1.71, -1.062), (5.11, .15, 1.9), 'plate', DARK)
    for side in (-1., 1.):
        s.box(part(1.71, -.946, side * .71), (5.02, .16, .144), 'iron', GRIME)
        for u in (.0, 1.65, 3.28):
            s.box(part(u, -.76, side * .42), (.45, .47, .5), 'iron', tint)
        for u in (-.58, .66, 1.96, 4.02):
            s.box(part(u, -.858, side * .718), (.1, .094, .1), 'iron', STEEL, False)
    # The volute is offset upward towards the discharge. The exposed inlet
    # flange bolts and backward-tapering gland make the pump end asymmetric.
    s.tube(part(-.45), part(.25), .86, 'iron', tint, True, 16, .98)
    _band(s, part(.11), X, 1.017, GRIME, .105, 16)
    _band(s, part(-.449), X, .687, OXIDE, .22, 16)
    for i in range(8):
        a = tau * i / 8
        _band(s, part(-.572, .57 * cos(a), .57 * sin(a)), X, .059, STEEL, .075, 6, False)
    s.tube(part(.22), part(.64), .77, 'iron', STEEL, True, 12, .24, False)
    s.tube(part(.55), part(1.65), .115, 'iron', DARK, True, 8)
    for u in (.72, .94):
        _band(s, part(u), X, .257, OCHRE, .152)
    # One motor has been removed. The foundation, torn conduit and broken
    # flange remain in place and the open mounting plate has an oil shadow.
    if index != 2:
        s.tube(part(1.32), part(3.55), .745, 'green', CREAM, True, 16)
        for i in range(12):
            a = tau * i / 12
            n = (0, cos(a), sin(a))
            s.beam(_offset(part(1.51), n, .766), _offset(part(3.41), n, .766), .086, .09,
                   'iron', rng.choice((tint, tint, GRIME)), False)
        for u in (1.39, 3.52):
            _band(s, part(u), X, .821, tint, .14, 16)
        s.tube(part(3.53), part(3.86), .802, 'iron', tint, True, 14, .671)
        _band(s, part(3.86), X, .537, SEAL, .035, 14)
        for dz in (-.38, -.19, 0., .19, .38):
            s.box(part(3.895, 0., dz), (.044, 1.064 - abs(dz) * .66, .065), 'iron', STEEL, False)
        s.box(part(2.05, .646, -.35), (.74, .47, .67), 'iron', tint)
        s.box(part(2.05, .912, -.35), (.79, .074, .71), 'iron', DARK)
    else:
        s.box(part(2.43, -.983), (2.06, .013, 1.14), 'paint', SEAL, False)
        _band(s, part(2.64, -.895, -.12), Y, .56, GRIME, .154, 12)
        s.beam(part(2.09, -.76, -.48), part(2.91, -.48, .2), .084, .082, 'iron', OCHRE)
    # Isolation cabinet anchored outside the drive, with feed to the motor.
    s.box(part(3.25, -1.425, -1.69), (1.23, .25, .89), 'wall', CREAM)
    for u in (2.92, 3.58):
        s.box(part(u, -1., -1.69), (.095, .81, .088), 'iron', OXIDE)
    s.box(part(3.25, -.107, -1.69), (1.03, 1.286, .46), 'clad', STEEL)
    s.box(part(3.25, -.107, -1.94), (.95, 1.19, .075), 'paint', DARK)
    s.box(part(3.25, .24, -1.99), (.73, .24, .06), 'paint', WHITE, False)
    s.label(part(3.25, .24, -2.032), 'P - 0' + str(index + 1), .145, 180, SEAL)
    for k, color in enumerate((RED, TEAL, OCHRE)):
        _band(s, part(3.25 + (k - 1) * .22, -.03, -1.996), Z, .062, color, .07, 8, False)
    far = -.53 if index != 2 else -1.05
    _run(s, (part(3.25, -.65, -1.69), part(3.25, -1.22, -1.69),
             part(2.05, -1.22, -1.69), part(2.05, -1.22, far), part(2.05, .68, far)),
         .049, SEAL, .16, 3, 6)
    if index == 2:
        s.beam(part(2.05, .68, far), part(1.68, .53, -.76), .074, .077, 'iron', OCHRE)
    # The cut slab edge and weathered transit stripes are flush decoration.
    for k in range(7):
        s.box(part(-.52 + .72 * k, -1.539, -2.61), (.56, .011, .115), 'paint',
              rng.choice((WHITE, OCHRE, GRIME)), False)


def _turbine(s):
    # The two parallel headers in each aisle form a closed racetrack.
    # The centreline and the low east transfer remain completely open.
    for side in (-1, 1):
        x = 16.83 * side
        for z, end in ((-29.8, -1), (28., 1)):
            loop = []
            for step in range(11):
                angle = pi * step / 10
                center = (x, 4.07 - .47 * cos(angle), z + .47 * end * sin(angle))
                loop.append((center, (0., sin(angle), end * cos(angle))))
            _sweep(s, loop, .32, TEAL, 12)
            for h in (3.6, 4.54):
                _band(s, (x, h, z), Z, .38, DARK, .14, 12)
        for z in (-28., -12., -4., 12., 27.7):
            s.box((17.4 * side, 4.09, z), (.92, 1.46, .155), 'iron', GRIME)
            for h in (3.6, 4.54):
                _band(s, (x, h, z), Z, .378, DARK, .17, 12)
        for i, z in enumerate((-19., -5., 13.5)):
            h = 3.6 if i != 1 else 4.54
            s.tube((x, h, z), (11.87 * side, h, z), .267, 'iron', TEAL, True, 12, caps=False)
            _band(s, (12.48 * side, h, z), X, .347, STEEL)
            _band(s, (16.31 * side, h, z), X, .339, OXIDE)
            if i in (0, 2):
                _valve(s, (14.02 * side, h, z), X, .267, Z, VERDIGRIS, SAFETY)
            # Landing pad for the existing vertical return.
            _band(s, (11.87 * side, .23, z), Y, .61, GRIME, .26, 12)
            _band(s, (11.87 * side, .84, z), Y, .444, WHITE, .29)
            # Fit a nameplate inside the pedestal's edge, away from prop paths.
            s.box((6.206 * side, 1.29, z + 1.39), (.117, .62, 1.71), 'paint', PIT)
            s.label((6.133 * side, 1.29, z + 1.39), 'G - 0' + str(1 + i + (3 if side > 0 else 0)),
                    .376, -90 * side, WHITE)


def _tank_farm(s, rng):
    # The return header collects both rows of low vessels, rounds the far
    # corner and joins the hot line of the NE rack. Keep x=76.3 clear below.
    trunk = 79.1
    z0 = -41.34
    high = 7.79
    _run(s, ((trunk, high, z0), (trunk, high, 25.4), (trunk, 9., 25.4),
             (70., 9., 25.4)), .41, OXIDE, .88)
    _run(s, ((70., 9., 17.4), (trunk, 9., 17.4), (trunk, high, 17.4)), .41, OXIDE, .78)
    for z in (-40.58, -32., -21., -11., -1., 9., 18.42, 23.85):
        _band(s, (trunk, high, z), Z, .5, DARK, .17)
    for i, z in enumerate((-34., -23., -12., -1., 10., 22.)):
        s.box((trunk, .325, z), (1.23, .65, 1.18), 'wall', CREAM)
        s.ibeam((trunk, .46, z), (trunk, 7.27, z), .345, .43, OXIDE if i % 2 else GRIME)
        s.box((trunk, 7.31, z), (1.19, .28, .52), 'iron', DARK)
        for sign in (-1, 1):
            s.box((trunk + sign * .48, 7.67, z), (.18, .52, .396), 'iron', VERDIGRIS)
    for z in (-16.27, 2.):
        s.tube((72.52, high, z), (trunk, high, z), .35, 'iron', TEAL, True, 10, caps=False)
        _band(s, (73., high, z), X, .52, GRIME)
        _band(s, (78.46, high, z), X, .414, DARK)
        _valve(s, (75.31, high, z), X, .35, Y, VERDIGRIS)
    # Closed blind flange, four vent sockets and satellite shutoffs.
    for z in (17.4, 25.4):
        _band(s, (38., 9., z), X, .538, DARK, .19, 12)
        _band(s, (37.84, 9., z), X, .463, GRIME, .146, 12)
        _joint(s, (70., 9., z), X, .42, OXIDE)
        for x in (38., 48., 58., 68.):
            _band(s, (x, 8.57, z), Y, .74, VERDIGRIS, .184, 12)
            _band(s, (x, 8.79, z), Y, .446, OXIDE, .54, 12)
            # Outlet foot and drain cut through the bottom of the steel skirt.
            _band(s, (x, .134, z), Y, 3.76, PIT, .268, 24)
            s.box((x, .32, z + 3.738), (1.04, .64, .68), 'wall', GRIME)
            _band(s, (x, .63, z + 3.769), Y, .262, STEEL, .123)
            if z > 20:
                s.box((x, 4.57, z + 3.68), (1.39, 1.1, .117), 'paint', VERDIGRIS)
                s.label((x, 4.58, z + 3.757), '0' + str((int(x) - 28) // 10), .84)
                for k in range(4):
                    # Bare vertical stains below the seams of the data plate.
                    dx = rng.uniform(-.47, .47)
                    h = rng.uniform(.14, .67)
                    s.box((x + dx, 4.04 - h * .5, z + 3.691 - abs(dx) * .126),
                          (.035, h, .022), 'paint', GRIME, False)
    # Two bridges put the high gallery in contact with the tank roofs.
    for x in (54.1, 67.2):
        s.catwalk(x - 2.1, 7.04, 24.52, 1.52, 3.49, rail=False)
        s.beam((x - 2.1, 22.28, 7.11), (x - 2.1, 24.21, 8.58), .17, .16, 'iron', OXIDE)
    # An enclosed belt head sits over the tall NE silo. It turns the loose
    # conveyor end into a chute without putting a cap over the dive silo.
    end = (65., 33., -16.)
    axis = norm((52., 15., 8.))
    sideways = norm(cross(axis, Y))
    _band(s, _offset(end, Y, .52), sideways, .62, DARK, 3.54, 14)
    for sign in (-1, 1):
        p = _offset(end, sideways, sign * 1.63)
        s.beam(p, _offset(p, Y, 3.29), .18, .21, 'iron', OXIDE)
        _band(s, _offset(p, Y, .52), sideways, .28, OCHRE, .55, 10)
    s.box((66.33, 32.68, -16.14), (3.23, .55, 3.67), 'iron', GRIME)
    s.tube((67.2, 31.25, -16.27), (66.67, 32.72, -16.19), .83, 'clad', STEEL, True, 12, 1.38)
    _band(s, (67.2, 31.55, -16.27), Y, 1.41, SEAL, .21, 16)
    for x, z, h in ((54.1, 2., 27.45), (67.2, 2., 27.45), (54.1, -16.27, 31.6), (41., -16.27, 31.6)):
        _band(s, (x, h, z), Y, 1.43, GRIME, .31, 16)
        s.tube((x, h + .1, z), (x, h + .72, z), .74, 'iron', DARK, True, 12)
        s.tube((x, h + .53, z), (x, h + .94, z), 1.26, 'clad', CREAM, True, 12, .33)


def _hoppers(s):
    # The two banks feed a pair of covered screw troughs. Hopper skirts
    # terminate in knife gates and adapter boots instead of open air.
    xs = (-27., -35.25, -43.5, -51.75, -60.)
    for z in (11.4, 21.4):
        s.box((-43.5, .194, z), (36.02, .388, 1.27), 'wall', PIT)
        s.box((-43.5, .42, z), (35.83, .16, 1.16), 'iron', OXIDE)
        for i, x in enumerate(xs):
            _band(s, (x, .704, z), Y, .61, DARK, .53, 10)
            _band(s, (x, .809, z), Y, .783, STEEL, .106, 12)
            s.box((x, .71, z + .662), (.82, .134, 1.13), 'iron', GRIME)
            s.box((x, .724, z + 1.199), (.54, .24, .15), 'paint', OCHRE)
            _band(s, (x, 13.92, z), Y, .453, GRIME, .27)
            _band(s, (x, 14., z), Z, .331, DARK, .18)
            if z > 20:
                s.box((x, 7.38, z + 2.688), (1.4, 1.36, .123), 'paint', SEAL)
                s.label((x, 7.38, z + 2.761), str(i + 1), .94)
        for i in range(4):
            x = (xs[i] + xs[i + 1]) * .5
            for dx in (-2., 0., 2.):
                s.box((x + dx, .514, z), (1.93, .063, 1.078), 'plate', STEEL)
    for x in xs:
        for sign in (-1, 1):
            # Suspend the service landing from the hopper saddles.
            s.beam((x, 8.31, 16.4 + sign * 2.58), (x, 9.97, 16.4 + sign * .99),
                   .185, .232, 'iron', OXIDE)
    # Conveyor head and a small steel transfer hopper with two feed ducts.
    head = (-44., 16.36, 16.31)
    _band(s, _offset(head, Y, .534), Z, .613, DARK, 3.62, 14)
    for direction in (-1, 1):
        z = head[2] + direction * 1.622
        s.beam((head[0], head[1], z), (-44., 19.68, z), .17, .19, 'iron', OXIDE)
        _band(s, (-44., 16.894, z), Z, .233, OCHRE, .56)
        s.beam((-43.26, 16.51, 16.39 + .53 * direction), (-43.5, 13.75, 16.4 + 5 * direction),
               .87, .68, 'clad', OXIDE)
    s.box((-43.17, 16.45, 16.31), (1.62, .77, 2.33), 'iron', VERDIGRIS)
    s.box((-43.17, 16.81, 16.31), (1.77, .09, 2.5), 'iron', DARK)
    # The low feed shed is open at both ends. A full belt drive is visible
    # on the short side with a guarded spindle on the long side.
    _band(s, (-76., 4.49, 16.31), Z, .638, TEAL, 3.53, 14)
    for sign in (-1, 1):
        z = 16.31 + sign * 1.59
        s.box((-76., 2.07, z), (.355, 4.14, .311), 'iron', STEEL)
        _band(s, (-76., 4.49, z), Z, .278, OCHRE, .57)
        s.box((-76., .255, z), (.76, .51, .78), 'wall', CREAM)
    s.box((-76., 3.85, 18.82), (1.4, .21, 1.42), 'plate', GRIME)
    s.tube((-76., 4.47, 18.), (-76., 4.47, 19.43), .477, 'green', CREAM, True, 12)
    s.beam((-76.48, 2.61, 17.88), (-76.48, 3.78, 19.35), .12, .136, 'iron', OXIDE)
    # The bare shed roof bears on two trussed headers.
    for z in (10.31, 22.69):
        s.ibeam((-83.39, 8.63, z), (-72.68, 8.63, z), .44, .89, GRIME)
        for x, d in ((-83.32, 1), (-72.68, -1)):
            s.beam((x, 5.77, z), (x + 2.6 * d, 8.4, z), .156, .183, 'iron', STEEL)


def _annulus(s, x, y, z, outer, inner, depth, tint, count=24):
    """Hollow flanges use the same bore on the visible and collision meshes."""
    def p(i, r, sign):
        a = tau * i / count
        return (x + r * cos(a), y + r * sin(a), z + sign * depth * .5)
    for i in range(count):
        j = i + 1
        for sign in (-1, 1):
            pts = (p(i, outer, sign), p(j, outer, sign), p(j, inner, sign), p(i, inner, sign))
            s.face(pts if sign == 1 else pts[::-1], 'iron', tint)
        for r, inside in ((inner, True), (outer, False)):
            pts = (p(i, r, -1), p(j, r, -1), p(j, r, 1), p(i, r, 1))
            s.face(pts[::-1] if inside else pts, 'iron', tint)


def _scrubbers(s, rng):
    # Pressurised scrubbers piggyback on the high northern steam main
    # and join the rear walls of the two masonry stacks.
    for i, x in enumerate((-48., -34.)):
        h = 5.64
        y = 8.59
        _run(s, ((x, y, -54.12), (x, y, -47.31), (x, h, -47.31), (x, h, -43.9)),
             .41, OXIDE, 1.12)
        _band(s, (x, y, -53.48), Z, .55, DARK)
        _valve(s, (x, 7.01, -47.31), Y, .41, X, OXIDE, SAFETY)
        _band(s, (x, h, -44.85), Z, .86, SEAL, .43, 14)
        s.tube((x, h, -44.82), (x, h, -43.66), .65, 'iron', STEEL, True, 18, 2.21)
        s.tube((x, h, -43.66), (x, h, -32.17), 2.21, 'green', CREAM, True, 24)
        s.tube((x, h, -32.17), (x, h, -30.61), 2.21, 'iron', GRIME, True, 20, 1.31)
        s.tube((x, h, -30.65), (x, h, -21.83), 1.31, 'clad', STEEL, True, 18)
        for z in (-30.62, -27.96, -25.3, -22.58):
            _band(s, (x, h, z), Z, 1.437, GRIME, .184, 18)
        for z in (-43.62, -41.52, -36.79, -33.93, -32.24):
            _band(s, (x, h, z), Z, 2.282, rng.choice((OXIDE, GRIME, SEAL)), .23, 20)
        for z in (-41.46, -33.91):
            s.box((x, .29, z), (5.41, .58, 1.61), 'wall', CREAM)
            s.ibeam((x - 2.46, 3.12, z), (x + 2.46, 3.12, z), .56, .71, STEEL)
            for sign in (-1, 1):
                sx = x + 1.88 * sign
                s.ibeam((sx, .32, z), (sx, 4.62, z), .38, .47, OXIDE)
                s.beam((sx, 1.55, z), (x, 3.11, z), .183, .194, 'iron', GRIME)
        # Visible condensate drain and inspection hatch.
        s.tube((x, .12, -37.7), (x, 4.07, -37.7), .33, 'iron', GRIME, True, 10)
        _valve(s, (x, 1.48, -37.7), Y, .33, X, VERDIGRIS)
        _band(s, (x, .24, -37.7), Y, .66, STEEL, .48)
        _band(s, (x + 2.11, h, -38.62), X, .766, DARK, .47, 14)
        _band(s, (x + 2.39, h, -38.62), X, .65, OXIDE, .13, 14)
        _wheel(s, (x + 2.54, h, -38.62), X, .49, OCHRE)
        for k in range(2):
            s.beam((x + 2.38, h - .48 + k * .96, -39.14),
                   (x + 2.386, h - .48 + k * .96, -38.1), .062, .071, 'iron', GRIME)
        s.box((x - 2.194, h, -38.54), (.094, 1.04, 2.61), 'paint', PIT)
        s.label((x - 2.264, h, -38.54), 'SCR   0' + str(i + 1), .54, -90)
    # The stripped casing was split for removal. Two concentric open shells
    # keep the axial run usable. The missing midsection forms a side exit.
    x, y = -58.7, 3.36
    for near, far in ((-47.31, -39.26), (-35.41, -26.14)):
        a, b = (x, y, near), (x, y, far)
        s.tube(a, b, 2.26, 'clad', 'c7b190', True, 24, caps=False)
        s.tube(a, b, 2.13, 'iron', PIT, True, 24, caps=False, inside=True)
        for z in (near, far):
            _annulus(s, x, y, z, 2.56, 2.018, .25, GRIME)
            for j in range(16):
                angle = tau * j / 16
                point = (x + 2.36 * cos(angle), y + 2.36 * sin(angle), z)
                if rng.random() > .21:
                    _band(s, point, Z, .089, STEEL, .343, 6, False)
        for z in (near + 1.32, far - 1.32):
            _annulus(s, x, y, z, 2.365, 2.156, .274, OXIDE)
            s.box((x, .286, z), (5.11, .572, 1.17), 'crack', CREAM)
            s.box((x, .814, z), (3.81, .542, .691), 'iron', VERDIGRIS)
            for d in (-1, 1):
                s.beam((x + d * 1.79, .79, z), (x + d * 1.56, 1.68, z), .34, .369, 'iron', GRIME)
        for angle in (.18, 2.29, 2.88, 5.56):
            anchor = (x + 2.24 * cos(angle), y + 2.24 * sin(angle), 0.)
            s.beam(add(anchor, (0, 0, near)), add(anchor, (0, 0, far)),
                   .13, .113, 'iron', rng.choice((OXIDE, GRIME, VERDIGRIS)))
    for dx in (-.86, .86):
        s.beam((x + dx, 5.52, -39.27), (x + dx, 5.52, -35.37), .18, .145, 'iron', OXIDE)
    # Detached end plate, still upright on its cradles, and the old
    # lifting gantry. The loose plate allows a lower second pass.
    x, z = -65.4, -31.7
    _annulus(s, x, 2.72, z, 2.51, 1.81, .461, OXIDE)
    for dx in (-1.59, 1.59):
        s.box((x + dx, .48, z), (.86, .96, 1.06), 'wall', CREAM)
    for dx in (-3.63, 3.63):
        s.box((x + dx, .33, z), (1.31, .66, 1.41), 'wall', CREAM)
        s.ibeam((x + dx, .47, z), (x + dx, 8.77, z), .33, .45, GRIME)
        s.beam((x + dx, 6.27, z), (x + dx * .41, 8.44, z), .164, .174, 'iron', OXIDE)
    s.ibeam((x - 4.32, 8.96, z), (x + 4.32, 8.96, z), .52, .735, OCHRE)
    s.box((x + 1.47, 8.48, z), (1.16, .62, .91), 'iron', VERDIGRIS)
    for dx in (1.26, 1.64):
        s.beam((x + dx, 8.27, z), (x + dx, 6.21, z), .053, .057, 'iron', SEAL)
    s.box((x + 1.44, 6.18, z), (.67, .36, .4), 'iron', SAFETY)


def _checks(s):
    # Check both the usable routes and likely strikes along their edges.
    s.test('pump filter bore', (-58.7, 3.36, -51.), (-58.7, 3.36, -22.), .72)
    s.test('pump casing exit', (-69., 3.36, -37.4), (-51., 3.36, -37.4), .54)
    s.test('pump casing lip', (-56.58, 3.36, -50.), (-56.58, 3.36, -45.), .18, False)
    s.test('pump gantry ring', (-65.4, 2.72, -39.5), (-65.4, 2.72, -21.), .46)
    s.test('pump gantry edge', (-63.36, 2.72, -35.), (-63.36, 2.72, -27.), .14, False)
    s.test('pump flue skim', (-68., 2.17, -25.), (-23., 2.17, -25.), .43)
    s.test('pump flue impact', (-43., 5.64, -25.), (-34., 5.64, -25.), .24, False)
    s.test('pump overhead turn', (24.22, 3.2, -66.), (24.22, 3.2, -38.), .67)
    s.test('pump rack sprint', (-89., 1.74, 47.57), (-7.47, 1.74, 47.57), .49)
    s.test('pump return gate', (-12.5, 2.37, 35.9), (-12.5, 2.37, 57.7), .44)
    s.test('pump valve platform', (-9.21, 2.1, 47.), (-9.21, 7.6, 47.), .16, False)
    s.test('pump transfer practice', (76.3, 3.4, -47.), (76.3, 3.4, 29.3), .46)
    s.test('pump battery slot', (43., 3.7, 11.6), (43., 3.7, 32.), .58)
    s.test('pump maintenance cross', (31., 2.88, 21.4), (76.3, 2.88, 21.4), .233)
    s.test('pump cut between hoppers', (-39.4, 3.5, 4.), (-39.4, 3.5, 30.), .57)
    s.test('pump shed tunnel', (-79.1, 2.71, 4.), (-79.1, 2.71, 31.), .51)
    s.test('pump sump riser', (-84.48, 2.4, 40.49), (-87.3, 2.4, 40.49), .19, False)
    s.test('pump hall connection', (14.14, 2.28, 13.5), (14.14, 5.4, 13.5), .18, False)
    s.views.extend([
        ['pump', -94.4, 3.66, 46.32, -87.61, 2.97, 41.35, 58],
        ['returns', -1.5, 10.3, 58.45, -14.8, 3.1, 46.61, 54],
        ['scrubbers', -76.1, 17.6, -51., -45.42, 6.96, -34., 55],
        ['casing', -55.92, 4.62, -18., -58., 3.67, -33., 55],
    ])
