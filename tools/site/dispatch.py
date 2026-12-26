"""Dispatch 12. Metres in Northbank axes, +Z toward the loading court.

All primary surfaces are solid. Flat paint, lettering, leaves and flush trim
are cosmetic. Route clearances never depend on the scatter seed.
"""
from math import cos, sin, tau, pi
from random import Random

from mesh import X, Y, Z, add, sub, mul, cross, lerp, yaw
from works import CREAM, DARK, STEEL, SAFETY, OXIDE, CHALK
from botany import _strip

RED = 'c3462b'
REED = '557777'
INK = '263537'
ZINC = 'b5c1bd'
GLAZE = ('688696', '839a9f', '6f878d', '98a6a2')
ROWS = (120, 132, 144, 156)
BAYS = (149, 159, 169, 179, 189, 199)


def prism(s, points, depth, mat, color):
    """A triangular extrusion with two draw faces and actual colliding edges."""
    a, b, c = points
    if sum(i*j for i, j in zip(cross(sub(b, a), sub(c, a)), depth)) < 0:
        points = (a, c, b)
    far = [add(q, depth) for q in points]
    s.face(points[::-1], mat, color)
    s.face(far, mat, color)
    for i in range(3):
        s.face([points[i-1], points[i], far[i], far[i-1]], mat, color)


def sash(s, rng, x, y, z, width, height, side, gap):
    """Fixed central break. Teeth of remaining glass belong to the mesh."""
    u, normal = (Z, mul(X, -1)) if side else (X, Z)
    axes = (u, Y, normal)

    def pt(dx, dy, dn=0):
        return add((x, y+dy, z), add(mul(u, dx), mul(normal, dn)))

    def slat(dx, dy, w, h, depth=.116, mat='iron', tint=INK):
        s.box(pt(dx, dy), (w, h, depth), mat, tint, axes=axes)

    w, h = width/4, height/2
    for j in (-2, -1, 0, 1, 2):
        if gap and j == 0:
            continue
        slat(j*w, 0, .092, height, .168)
    for sign in (-1, 1):
        slat(0, sign*h, width, .125, .204)
    for j in range(4):
        dx = (j-1.5)*w
        if gap and j in (1, 2):
            # Glass points inside this half-metre perimeter only.
            for sign in (-1, 1):
                prism(s, [pt(dx-w/2, sign*h, -.021), pt(dx+w/2, sign*h, -.021),
                          pt(dx+sign*.31*w, sign*(h-.38), -.021)],
                      mul(normal, .042), 'glass', GLAZE[2])
            continue
        slat(dx, 0, w, .072)
        for sign in (-1, 1):
            if j in (0, 3) and sign > 0 and rng.random() < .34:
                prism(s, [pt(dx-w*.5, 0, -.021), pt(dx+w*.5, 0, -.021),
                          pt(dx-w*.5, h, -.021)], mul(normal, .042), 'glass', GLAZE[1])
            else:
                slat(dx, sign*h/2, w-.038, h-.038, .042, 'glass', rng.choice(GLAZE))


def shell(s, rng):
    # A cross aisle runs between the two banks of machinery at z = 138.
    s.box((174, .041, 138), (60.5, .118, 36.5), 'floor', 'ebe8da')
    for x in range(144, 205, 10):
        for z in ROWS:
            if (x, z) == (204, 156):
                continue
            s.box((x, .76, z), (.8, 1.52, .8), 'wall', CREAM)
            s.box((x, 1.29, z), (.813, .24, .813), 'paint', SAFETY, False)
            s.ibeam((x, 1.48, z), (x, 10.74, z), .39, .46, REED)
            s.box((x, 10.42, z), (.53, .44, .52), 'iron', OXIDE)
    for sign, z in ((-1, 120), (1, 156)):
        for i, x in enumerate(BAYS):
            if sign > 0 and i == 5:
                continue
            if i in (1, 4) or (sign > 0 and i == 2):
                for j in (-1, 1):
                    s.box((x+j*4.39, 2.97, z), (1.12, 5.95, .33), 'brick')
                    s.box((x+j*3.77, 2.85, z), (.17, 5.7, .48), 'iron', RED)
                s.box((x, 5.68, z), (7.48, .57, .39), 'clad', STEEL)
                s.tube((x-3.82, 5.57, z-.39*sign), (x+3.82, 5.57, z-.39*sign),
                       .29, 'iron', ZINC, sides=10)
            else:
                s.box((x, 3, z), (9.79, 6, .32), 'brick')
                s.box((x, .66, z), (9.85, 1.29, .4), 'wall', ZINC)
            s.box((x, 6.08, z), (10, .38, .54), 'wall', CREAM)
            sash(s, rng, x, 8.2, z, 9.76, 3.88, False, i in (1, 3, 4))
            s.box((x, 10.39, z), (10, .5, .49), 'clad', REED)
    for x in (144, 204):
        for i, z in enumerate((126, 138, 150)):
            if x == 204 and i == 2:
                continue
            if i != 1:
                s.box((x, 3, z), (.32, 6, 11.85), 'brick')
            else:
                for sign in (-1, 1):
                    s.box((x, 3, z+sign*4.93), (.32, 6, 2.02), 'brick')
                    s.box((x, 3, z+sign*3.91), (.53, 6, .17), 'iron', RED)
            s.box((x, 6.04, z), (.6, .45, 12), 'wall', CREAM)
            sash(s, rng, x, 8.2, z, 11.72, 3.88, True, i != 0)
            s.box((x, 10.39, z), (.52, .5, 12), 'clad', REED)
            prism(s, [(x-.09, 10.6, z-6), (x-.09, 14.64, z-6),
                      (x-.09, 10.6, z+6)], (.18, 0, 0), 'clad', REED)


def roof(s, rng):
    # Each north light is four metres high. The repeated tooth is interrupted
    # by the lift, two missing sheets and a failure over the last loading bay.
    for j, z in enumerate(ROWS[:-1]):
        for i, x in enumerate(BAYS):
            if (i, j) in ((3, 0), (5, 2)):
                continue
            open_skin = (i, j) in ((1, 1), (4, 2))
            s.ibeam((x-5, 10.51, z), (x+5, 10.51, z), .33, .53, REED)
            s.box((x, 14.67, z), (10.2, .29, .31), 'iron', RED)
            sash(s, rng, x, 12.63, z, 9.85, 3.81, False, open_skin)
            # A shared truss is owned by its eastern bay, except beside
            # the tower and the collapsed corner where that bay is absent.
            for dx in (-5, 5):
                if dx > 0 and i != 5 and (i, j) not in ((2, 0), (4, 2)):
                    continue
                a, b = (x+dx, 14.6, z), (x+dx, 10.6, z+12)
                s.ibeam(a, b, .21, .39, RED)
                s.ibeam((a[0], 10.51, z), a, .2, .23, REED)
                s.beam((a[0], 10.51, z), b, .18, .24, 'iron', REED)
                for k in (0, 1, 2):
                    p = (a[0], 10.55, z+k*4)
                    top = lerp(a, b, (k+.5)/3)
                    s.beam(p, top, .11, .12, 'iron', OXIDE)
                    s.beam(top, add(p, (0, 0, 4)), .11, .12, 'iron', OXIDE)
            for dx in (-4, -2, 0, 2, 4):
                if open_skin and abs(dx) < 4:
                    continue
                a, b = (x+dx, 14.81, z), (x+dx, 10.81, z+12)
                s.beam(a, b, 1.998, .105, 'clad', rng.choice((REED, STEEL, '87a499')))
                s.beam(add(a, (.935, .08, 0)), add(b, (.935, .08, 0)),
                       .078, .094, 'iron', ZINC)
            for d in (1, 6, 11):
                if open_skin and d == 6:
                    continue
                s.beam((x-5, 14.59-d/3, z+d), (x+5, 14.59-d/3, z+d),
                       .15, .19, 'iron', STEEL)
            if j == 2:
                s.ibeam((x-5, 10.48, 156), (x+5, 10.48, 156), .38, .54, REED)
            if not open_skin:
                for dx in (-1.22, 1.22):
                    s.beam((x+dx, 12.64, z+6), (x+dx, 9.64, z+6), .043, .043, 'iron', INK)
                s.box((x, 9.55, z+6), (2.95, .21, .52), 'iron', INK)
                s.box((x, 9.43, z+6), (2.76, .06, .42), 'lamp' if (i+j)%4 == 0 else 'plate', CREAM)


def tower(s):
    """Open parcel lift. Both pairs of windows at the head line up."""
    for x in (174, 184):
        for z in (120, 132):
            s.ibeam((x, 10.6, z), (x, 27.4, z), .53, .56, RED)
            s.box((x, 27.58, z), (.64, .52, .64), 'iron', INK)
    # Narrow north and side skirts join directly to the missing roof bay.
    s.box((179, 12.67, 120), (9.87, 4.27, .24), 'clad', ZINC)
    for x in (174, 184):
        prism(s, [(x-.076, 14.78, 120), (x-.076, 14.78, 132),
                  (x-.076, 10.77, 132)], (.152, 0, 0), 'clad', REED)
    for side in (True, False):
        for sign in (-1, 1):
            start = (179+sign*5, 0, 126) if side else (179, 0, 126+sign*6)
            width = 12 if side else 10
            axis = Z if side else X
            axes = (Z, Y, mul(X, -1)) if side else (X, Y, Z)

            def panel(y, w, h, thickness, mat, color, dx=0):
                q = add(add(start, (0, y, 0)), mul(axis, dx))
                s.box(q, (w, h, thickness), mat, color, axes=axes)

            panel(16.92, width-.07, 4.30, .214, 'red', 'f5dad1')
            panel(25.3, width-.07, 3.62, .214, 'paint', RED)
            for j in (-1, 1):
                panel(21.28, (width-5)/2, 4.46, .21, 'clad', ZINC, j*(width+5)/4)
                panel(21.28, .21, 4.46, .35, 'iron', INK, j*2.5)
            for y in (14.83, 19.05, 23.5, 27.1):
                panel(y, width+.36, .26, .52, 'iron', INK)
            panel(18.55, width, .36, .239, 'paint', CREAM)
            panel(27.32, width+.58, .22, .75, 'clad', ZINC)
            p = (179+5.15*sign, 25.31, 126) if side else (179, 25.31, 126+6.15*sign)
            s.label(p, '12', 3.57, sign*90 if side else (0 if sign > 0 else 180), CHALK)
            if not side:
                s.label((179, 16.76, 126+6.145*sign), 'D I S P A T C H', 1.37,
                        0 if sign > 0 else 180, CREAM)
    # Maintenance balconies stop short of both the horizontal line and shaft.
    for x in (175.35, 182.65):
        s.box((x, 18.85, 126), (2.65, .21, 11.82), 'plate', STEEL)
        for z in (121, 126, 131):
            s.beam((174 if x < 179 else 184, 16.54, z),
                   (176.63 if x < 179 else 181.37, 18.79, z), .19, .18, 'iron', INK)
        rail_x = 176.56 if x < 179 else 181.44
        s.railing((rail_x, 18.96, 120.2), (rail_x, 18.96, 131.8))
    # A rectangular ring leaves a five by seven metre skylight.
    for dx in (-1, 1):
        s.box((179+dx*3.75, 27.33, 126), (2.5, .2, 11.82), 'plate', STEEL)
        s.box((179, 27.33, 126+dx*4.75), (5, .2, 2.5), 'plate', STEEL)
        s.box((179+dx*2.48, 27.58, 126), (.19, .39, 7.14), 'paint', SAFETY)
        s.box((179, 27.58, 126+dx*3.49), (5.1, .39, .19), 'paint', SAFETY)
        s.railing((179+dx*4.86, 27.42, 120.17), (179+dx*4.86, 27.42, 131.83), RED)
        s.railing((174.12, 27.42, 126+dx*5.85), (183.88, 27.42, 126+dx*5.85), RED)
    for x in (174.29, 183.71):
        s.tube((x, 27.45, 120.31), (x, 29.49, 120.31), .11, 'iron', INK, sides=8)
        s.tube((x, 29.49, 120.31), (x, 29.79, 120.31), .18, 'lamp', RED, sides=8)


def spiral(s):
    # Two pitches of the gravity chute. Segment boxes meet on the inner
    # edge. The opening in the middle is free all the way down.
    def point(k, radius, dy=0):
        angle = pi*.5+tau*k/32
        return 179+cos(angle)*radius, 1.14+k*.13+dy, 126+sin(angle)*radius

    for k in range(64):
        # The deck is a radial ruled surface. Split each sloping quad into
        # triangles so the shading and actual collision use identical planes.
        for dy, orientation in ((0, 1), (-.144, -1)):
            a, b = point(k, 2.19, dy), point(k+1, 2.19, dy)
            c, d = point(k+1, 3.81, dy), point(k, 3.81, dy)
            for tri in ([a, b, c], [a, c, d]):
                s.face(tri[::orientation], 'plate', 'b9b4aa' if dy == 0 else INK)
        for r, color in ((2.19, SAFETY), (3.81, RED)):
            s.beam(point(k, r, .11), point(k+1, r, .11), .13, .55, 'paint', color)
        if k % 2 == 0:
            s.tube(point(k, 2.22, .049), point(k, 3.8, .049), .051, 'iron', STEEL, sides=6)
        if k % 4 == 0:
            s.beam(point(k, 2.21, -.23), point(k, 4, -.23), .14, .21, 'iron', INK)
            s.beam(point(k, 4, -1.12), point(k, 2.62, -.24), .085, .11, 'iron', OXIDE)
        if k < 32 and k % 4 == 0:
            x, _, z = point(k, 4)
            s.box((x, 5.31, z), (.185, 10.53, .185), 'iron', INK)
            s.box((x, .43, z), (.49, .7, .49), 'wall', STEEL)
            s.beam(point(k, 4, 9.26-k*.13), point(k+4, 4, 9.26-(k+4)*.13),
                   .16, .23, 'iron', INK)
            if k % 8 == 4:
                s.beam((x, 10.4, z), (174 if x < 179 else 184, 10.4, 120 if z < 126 else 132),
                       .14, .18, 'iron', INK)
    for x in (171, 176):
        for dz in (-.73, .73):
            s.box((x, .56, 129+dz), (.15, 1.07, .15), 'iron', INK)
    belt(s, 169, 179, 1.08, 129, 1.63)
    # The broken upper feed projects from a damaged overhead support.
    belt(s, 179, 193, 9.42, 129, 1.63)
    for x in (184, 191):
        s.box((x, 9.09, 129), (.26, .33, 2.72), 'iron', OXIDE)
        for dz in (-1.23, 1.23):
            s.beam((x, 9.1, 129+dz), (x, 10.77, 129+dz), .107, .1, 'iron', INK)
    s.ibeam((184, 10.76, 129), (194, 10.76, 129), .24, .32, OXIDE)


def belt(s, x0, x1, y, z, width):
    mid, size = (x0+x1)*.5, x1-x0
    s.box((mid, y-.095, z), (size, .19, width), 'plate', INK)
    for side in (-1, 1):
        s.box((mid, y, z+side*width*.5), (size, .33, .095), 'iron', OXIDE)
    count = int(size/.43)
    for i in range(count):
        x = x0+(i+.5)*size/count
        s.tube((x, y+.016, z-width*.5), (x, y+.016, z+width*.5),
               .08, 'iron', STEEL if i%5 else DARK, sides=6)


def parcel(s, x, y, z, sizes, color='ab7747'):
    w, h, d = sizes
    s.box((x, y+h/2, z), sizes, 'paint', color)
    for j in (-1, 1):
        s.box((x+j*w*.31, y+h/2, z), (.05, h+.013, d+.013), 'paint', '473c34', False)
    s.box((x+.06, y+h*.66, z+d*.5+.006), (w*.21, h*.23, .009), 'paint', CREAM, False)


def sorting(s):
    # Mezzanine reached from the south wall, with its landing set back from
    # the through lane. The sign is readable from the launch point.
    s.box((149, 4.04, 151.5), (9.7, .22, 8.83), 'plate', ZINC)
    for x in (145, 153.5):
        for z in (147.4, 154.8):
            s.box((x, 2.02, z), (.26, 4.03, .26), 'iron', REED)
            s.beam((x, 2.79, z), (x, 3.99, z+(1.48 if z < 150 else -1.48)),
                   .14, .18, 'iron', OXIDE)
    s.stairs(148, 140.9, .14, 21, 1, 1.83)
    for a, b in ((144.3, 147.1), (148.94, 153.7)):
        s.railing((a, 4.15, 147.19), (b, 4.15, 147.19))
    s.railing((153.77, 4.15, 149.97), (153.77, 4.15, 155.76))
    s.box((149, 4.4, 153.61), (2.94, .52, 1.86), 'iron', REED)
    s.box((149, 4.92, 154.2), (2.92, .65, .51), 'iron', INK)
    for i in range(9):
        s.box((147.88+.28*i, 4.95, 153.93), (.136, .21, .052),
              'lamp' if i == 5 else 'paint', (SAFETY, ZINC, RED)[i%3])
    belt(s, 153.89, 193, 4.29, 149, 1.59)
    s.box((173.45, 4.035, 147.46), (39.22, .22, 1.31), 'plate', ZINC)
    s.railing((153.91, 4.15, 146.85), (193, 4.15, 146.85))
    for x in (154, 164, 174, 184, 193):
        for z in (146.87, 149.82):
            s.box((x, 2.08, z), (.216, 4, .216), 'iron', REED)
            s.box((x, .4, z), (.47, .65, .47), 'wall', CREAM)
        s.ibeam((x, 3.78, 146.68), (x, 3.78, 150), .17, .29, RED)
        if x < 193:
            s.beam((x, 2.57, 149.82), (x+1.1, 3.77, 149.82), .128, .17, 'iron', INK)
    for x in (159, 169, 189):
        s.box((x, 3.96, 149.9), (3.76, .59, .099), 'paint', REED)
        s.label((x, 3.96, 149.97), 'S O R T   /   '+str((x-149)//10), .49)
    for x in (155.2, 156.1, 163.7, 171.3, 180.55, 188.51):
        parcel(s, x, 4.386, 149, (.65, .48, .46))
    # Twin sorter housings and their chutes flank the outbound line.
    for x in (166, 172):
        s.box((x, 1.67, 150), (1.68, 3.23, 2.17), 'green', 'b5b9a9')
        s.box((x, 3.34, 150), (1.93, .29, 2.38), 'paint', SAFETY)
        s.beam((x, 4.39, 149.76), (x, 1.04, 155.14), 1.37, .24, 'plate', STEEL)
        for dx in (-.74, .74):
            s.beam((x+dx, 4.55, 149.75), (x+dx, 1.2, 155.14), .125, .51, 'iron', RED)
            s.box((x+dx, .59, 154.91), (.113, 1.03, .115), 'iron', DARK)


def collapse(s, rng):
    # A folded roof and a kinked eastern portal slipped down the remnant
    # column together. Keep daylight between the two hanging strips.
    s.box((204, .71, 156), (.81, 1.4, .81), 'wall', CREAM)
    knee = (202.6, 3.05, 155.65)
    s.ibeam((204, 1.36, 156), knee, .4, .46, RED)
    s.ibeam(knee, (199.65, .25, 152.84), .4, .46, RED)
    s.ibeam((194, 10.64, 156), knee, .34, .53, RED)
    s.ibeam((204, 10.64, 144), knee, .31, .52, DARK)
    for x, fall in ((195.15, 5.1), (197.5, 2.67), (202.78, .24)):
        a = (x, 14.73, 144)
        b = (x-.62, fall, 154.2)
        s.beam(a, b, 2.08, .14, 'clad', REED)
        s.beam(add(a, (-.84, -.23, 0)), add(b, (-.84, -.23, 0)), .16, .33, 'iron', RED)
    s.ibeam((194, 14.71, 144), (204, 14.71, 144), .31, .34, OXIDE)
    s.ibeam((204, 10.54, 144), (204, 14.76, 144), .31, .34, OXIDE)
    for k in range(4):
        s.box((203.9, .43+k*.77, 145.88-k*.34), (.32, .77, 3.76-k*.68), 'brick')
    for k in range(5):
        s.box((195.72-.27*k, .43+k*.77, 156), (3.52-k*.54, .77, .32), 'brick')
    for j in range(68):
        x = rng.uniform(194.68, 206.3)
        z = rng.uniform(148.36, 161.46)
        w = rng.uniform(.17, .96)
        h = rng.uniform(.14, .49)
        floor_y = .1 if x < 204.25 and z < 156.25 else 0
        s.box((x, floor_y+h*.48, z), (w, h, w*.45),
              'brick' if j%3 else 'crack', rng.choice((CREAM, 'c9bcb4', STEEL)),
              axes=yaw(rng.random()*pi))
    for j in range(3):
        s.beam((204.21, .09+j*.11, 151+j), (205.1+j*.62, .16, 158+j),
               .16, .23, 'iron', OXIDE)


def van(s):
    # A stripped semitrailer backed into the middle bay, open at both ends.
    # Landing jacks remain at the abandoned tractor end.
    s.box((169, 1.08, 163.5), (2.64, .19, 12.2), 'plate', STEEL)
    s.box((169, 3.97, 163.5), (2.64, .11, 12.2), 'clad', CREAM)
    for sign in (-1, 1):
        x = 169+sign*1.28
        s.box((x, 2.56, 163.5), (.08, 2.81, 12.2), 'clad', 'bdc2ae')
        s.box((x+sign*.043, 2.13, 163.5), (.02, .35, 12.17), 'paint', RED, False)
        s.box((x, 1, 163.5), (.135, .32, 12.26), 'iron', INK)
        s.box((169+sign*.76, .51, 167.12), (.19, .98, .21), 'iron', INK)
        s.box((169+sign*.76, .06, 167.12), (.37, .12, .44), 'iron', DARK)
        for z in (158.25, 159.3, 160.35):
            s.tube((169+sign*.67, .49, z), (169+sign*1.24, .49, z), .49, 'paint', '252421', sides=14)
            s.tube((169+sign*1.24, .49, z), (169+sign*1.28, .49, z), .245, 'iron', STEEL, sides=10)
        for j in range(13):
            s.box((x+sign*.069, 2.56, 157.54+j*1.0), (.065, 2.77, .057), 'iron', ZINC)
        for z in (157.45, 169.54):
            s.box((x, 2.55, z), (.14, 3, .15), 'iron', RED)
            s.box((x, .99, z), (.169, .16, .19), 'paint', SAFETY)


def court(s, rng):
    for x in (144, 154, 164, 174, 184, 194):
        s.box((x, .5, 162), (.59, 1, .59), 'wall', CREAM)
        s.ibeam((x, .99, 162), (x, 5.93, 162), .27, .32, REED)
        s.ibeam((x, 6.23, 156), (x, 5.89, 163), .28, .31, REED)
        s.beam((x, 4.18, 162), (x, 6.16, 159.57), .135, .173, 'iron', OXIDE)
        for j in range(3):
            s.box((x, .32+.21*j, 162), (.61, .21, .61), 'paint',
                  SAFETY if j != 1 else INK, False)
    for i, x in enumerate(BAYS[:-1]):
        s.beam((x, 6.42, 156), (x, 6.08, 163), 9.99, .13, 'clad', ZINC)
        s.box((x, 5.88, 162.96), (10, .58, .23), 'paint', RED)
        s.label((x, 5.9, 163.104), 'D 0'+str(i+1), .527)
        s.box((x, 5.92, 159.2), (2.24, .16, .42), 'iron', DARK)
        s.box((x, 5.81, 159.2), (2.09, .085, .34), 'lamp' if i == 1 else 'plate', CREAM)
        for dx in (-1, 1):
            s.box((x+dx*.91, 6.09, 159.2), (.06, .33, .06), 'iron', DARK)
    # Lifted enamel letters on a warehouse marquee.
    s.box((169, 7.36, 162.98), (14.64, 2.21, .24), 'paint', INK)
    s.box((169, 8.49, 162.98), (14.97, .12, .38), 'paint', ZINC)
    s.label((169, 7.39, 163.13), 'D I S P A T C H   /   1 2', 1.57, 0, CREAM)
    for x in (162.5, 169, 175.5):
        s.beam((x, 6.18, 160.53), (x, 8.45, 162.84), .12, .157, 'iron', STEEL)
        s.box((x, 6.19, 162.95), (.13, .49, .16), 'iron', STEEL)
    van(s)
    for x, z, levels in ((149, 159, 2), (151, 158, 1), (150.4, 161, 1),
                         (177.6, 158.7, 2), (180.4, 158.9, 3), (182.33, 161, 1),
                         (196.4, 127, 2), (198.62, 127.46, 1), (198.9, 125, 2)):
        for level in range(levels):
            y = (.1 if z < 156 else 0)+level*1.35
            for dx in (-.76, 0, .76):
                s.box((x+dx, y+.095, z), (.126, .19, 1.42), 'paint', '825636')
            for j in range(6):
                s.box((x, y+.22, z-.6+j*.24), (1.9, .06, .196), 'paint', 'c89259')
            parcel(s, x, y+.25, z, (1.78, 1.1, 1.32), rng.choice(('c79965', 'bfa879', 'ad8053')))
    # Court markings, narrow curb islands and a rusted goods scale.
    for x in (159, 169, 189):
        for sign in (-1, 1):
            for j in range(4):
                s.box((x+sign*2.04, .007, 158.2+j*3.52), (.124, .009, 3.21),
                      'paint', SAFETY, False)
    for x in (158, 189):
        for z in range(122, 155, 4):
            for sign in (-1, 1):
                s.box((x+sign*2.22, .106, z), (.103, .009, 3.55), 'paint', CREAM, False)
    for dx in (-1, 1):
        s.box((158+dx*2.17, .008, 178), (.111, .01, 3.01), 'paint', CREAM, False)
        s.box((158+dx*1.81, .008, 176.5), (.83, .01, .109), 'paint', CREAM, False)
    for x in (144.24, 205.76):
        for z in (165, 181):
            s.box((x, .14, z), (2.21, .28, 4.7), 'crack', STEEL)
            s.tube((x, .28, z), (x, 1.29, z), .32, 'wall', CREAM, sides=9)
            s.tube((x, 1.29, z), (x, 9.72, z), .142, 'iron', REED, sides=9, r2=.084)
            dx = 1.47 if x < 150 else -1.47
            s.beam((x, 9.62, z), (x+dx, 10.17, z), .095, .124, 'iron', INK)
            s.box((x+dx, 10.16, z), (.87, .18, .55), 'iron', INK)
            s.box((x+dx, 10.05, z), (.77, .07, .45), 'plate', CREAM)
    for z in (166, 169):
        s.box((198, .094, z), (10.35, .188, .47), 'wall', ZINC)
        for j in range(10):
            s.box((193.44+j, .194, z), (.49, .018, .49),
                  'paint', INK if j%2 else SAFETY, False)
    s.box((198, .061, 167.5), (10.35, .122, 2.54), 'plate', DARK)
    for x, z, xx, zz in ((144, 119.54, 153, 119.54), (144, 156.73, 151, 156.73),
                         (174, 156.7, 182, 156.7), (195, 156.2, 204, 158.8),
                         (204.6, 122, 204.6, 132), (143.35, 122, 143.35, 132),
                         (192, 169.65, 204, 169.65), (203.8, 145, 205, 155)):
        _strip(s, rng, x, z, xx, zz, .54, .48, 18)


def services(s, rng):
    """Rainwater goods and a redundant pneumatic line connect the bays."""
    for x in (144, 204):
        out = -1 if x == 144 else 1
        for z in (132, 144):
            q = x+out*.57
            s.box((q, 10.55, z), (.72, .64, .94), 'clad', STEEL)
            s.tube((q, .44, z), (q, 10.37, z), .137, 'iron', REED, sides=9)
            s.tube((q, .44, z), (q+out*.38, .26, z), .13, 'iron', REED, sides=9)
            s.box((q+out*.35, .044, z), (.82, .088, .73), 'plate', INK)
            for h in (1.23, 3.96, 6.35, 9.92):
                s.box((q-out*.22, h, z), (.46, .12, .21), 'iron', OXIDE)
                s.tube((q, h-.052, z), (q, h+.052, z), .167, 'iron', ZINC, sides=10)
    for x in (149, 169, 199):
        # Louver banks, drip hoods and brackets on the unbroken north bays.
        s.box((x, 3.61, 119.53), (4.66, 2.32, .72), 'iron', REED)
        s.box((x, 3.61, 119.14), (4.36, 2.01, .11), 'paint', INK)
        for j in range(10):
            s.beam((x-2.17, 2.74+j*.192, 119.052), (x+2.17, 2.74+j*.192, 119.052),
                   .18, .081, 'clad', ZINC)
        for dx in (-2.06, 0, 2.06):
            s.box((x+dx, 3.61, 118.93), (.082, 2.16, .119), 'iron', OXIDE)
            s.beam((x+dx, 1.75, 119.88), (x+dx, 2.46, 119.28), .12, .12, 'iron', DARK)
        s.box((x, 4.84, 119.35), (5.19, .14, 1.28), 'clad', STEEL)
    for x in (149, 169, 199):
        s.box((x, 3.61, 120.34), (4.41, 1.94, .49), 'iron', DARK)
        for dx in (-1.03, 1.03):
            s.tube((x+dx, 3.61, 120.61), (x+dx, 3.61, 120.72), .847, 'paint', INK, sides=14)
            s.tube((x+dx, 3.61, 120.73), (x+dx, 3.61, 120.89), .182, 'iron', RED, sides=9)
            for k in range(6):
                a = k*pi/3+.28
                p = (x+dx, 3.61, 120.749)
                s.beam(add(p, (.15*cos(a), .15*sin(a), 0)),
                       add(p, (.78*cos(a+.38), .78*sin(a+.38), 0)), .057, .164, 'iron', ZINC)
            for j in range(-4, 5):
                s.box((x+dx, 3.61+j*.19, 120.93), (1.77, .039, .049), 'iron', INK)
        s.box((x, 2.31, 120.27), (1.47, .42, .12), 'paint', '9c3929')
        s.label((x, 2.32, 120.348), 'KEEP CLEAR', .265, 0, CREAM)
    for h, r, color in ((5.18, .163, RED), (5.56, .098, INK)):
        s.pipe((144, h, 120.58), (204, h, 120.58), r, color, 15)
        # Drop to a pair of utility cabinets near the west end.
        tap = 152.35 if color == RED else 151.72
        s.tube((tap, 1.74, 120.58), (tap, h, 120.58), r, 'iron', color, sides=10)
    for x in range(144, 205, 10):
        s.box((x, 4.9, 120.54), (.105, .131, .95), 'iron', STEEL)
        s.box((x, 5.28, 120.88), (.099, .86, .11), 'iron', STEEL)
    for x, z in ((151.68, 120.64), (165.28, 120.64), (185.24, 144.19)):
        s.box((x, .24, z), (1.94, .29, 1.01), 'wall', CREAM)
        s.box((x, 1.13, z), (1.78, 1.6, .81), 'green', '9fa599')
        for sign in (-1, 1):
            u = x+sign*.43
            s.box((u, 1.13, z+.428), (.808, 1.52, .074), 'iron', REED)
            s.box((u-sign*.287, 1.19, z+.509), (.058, .316, .091), 'iron', INK)
            for k in range(4):
                s.box((u, .59+.095*k, z+.476), (.588, .03, .024), 'paint', INK, False)
            s.box((u, 1.66, z+.476), (.341, .19, .024), 'paint', SAFETY, False)
    # A chain of abandoned return trolleys. Open steel frames and real casters.
    for i, (x, z) in enumerate(((191, 121.76), (191.12, 123.51), (193.12, 125.7),
                                (155.46, 143.28), (151.37, 131.74))):
        s.box((x, .36, z), (1.23, .11, 1.32), 'plate', REED)
        for dx in (-.58, .58):
            for dz in (-.61, .61):
                s.box((x+dx, 1.23, z+dz), (.074, 1.81, .074), 'iron', STEEL)
                s.tube((x+dx-.062, .214, z+dz), (x+dx+.062, .214, z+dz),
                       .114, 'paint', INK, sides=7)
            for y in (.67, 1.43, 2.12):
                s.box((x+dx, y, z), (.055, .059, 1.24), 'iron', OXIDE)
        for y in (.67, 1.43, 2.12):
            s.box((x, y, z-.61), (1.19, .059, .055), 'iron', OXIDE)
        if i%2 == 0:
            for j in range(i%3+1):
                parcel(s, x, .42+.42*j, z, (.92, .42, .92), rng.choice(('b9864d', 'b29b76')))
    # Strips of worn paint mark the direction of the low pass and apron lane.
    for x in (158, 189):
        for z in (168.42, 133.88):
            y = .013 if z > 156 else .113
            for sign in (-1, 1):
                s.beam((x, y, z-.79), (x+sign*.77, y, z+.09),
                       .158, .009, 'paint', CREAM, False)
            s.box((x, y, z+.61), (.172, .009, .95), 'paint', CREAM, False)
    for z in (135.54, 140.49):
        for x in range(145, 204, 2):
            s.box((x, .116, z), (rng.uniform(.34, 1.93), .009, .114), 'paint', SAFETY, False)
    for k in range(24):
        a = k*tau/24
        b = a+tau/26
        s.beam((179+4.58*cos(a), .11, 126+4.58*sin(a)),
               (179+4.58*cos(b), .11, 126+4.58*sin(b)), .23, .012,
               'paint', SAFETY if k%2 else INK, False)
    # A painted triangle points out of the shaft along the protected exit.
    s.face([(176.02, .112, 127.22), (177.95, .112, 127.15),
            (177.44, .112, 125.92)], 'paint', SAFETY, False)
    for x in (168.08, 169.92):
        for j in range(7):
            s.box((x+rng.uniform(-.02, .02), .006, 160.43+1.54*j),
                  (.331, .007, rng.uniform(1., 1.54)), 'paint', '423e38', False)


def forklift(s, x, z, angle):
    """Compact counterbalance lift truck. Local front faces minus Z."""
    axes = yaw(angle)
    origin = (x, .1, z)
    gold, black = 'e39b2c', '202525'

    def at(dx, y, dz):
        return add(add(add(origin, mul(axes[0], dx)), mul(axes[2], dz)), (0, y, 0))

    def block(dx, y, dz, w, h, d, tint, mat='paint'):
        s.box(at(dx, y, dz), (w, h, d), mat, tint, axes=axes)

    block(0, .454, .03, 1.35, .46, 2.33, black)
    block(0, .74, .36, 1.39, .44, 1.82, gold)
    block(0, .88, .976, 1.31, .534, .76, gold)
    block(0, .73, 1.34, 1.18, .23, .11, INK)
    block(0, .416, 1.245, 1.34, .28, .17, RED)
    # Stripped cab and overhead guard.
    block(0, 1.03, .155, .61, .15, .61, INK)
    block(0, 1.29, .438, .608, .48, .115, black)
    block(0, 1.56, .478, .403, .155, .13, INK)
    block(0, .805, -.822, 1.16, .69, .222, DARK)
    block(0, 1.17, -.788, 1.24, .109, .355, black)
    s.tube(at(-.12, 1.18, -.78), at(-.12, 1.42, -.49), .043, 'iron', INK, sides=7)
    for k in range(9):
        a, b = tau*k/9, tau*(k+1)/9
        s.beam(at(.192*cos(a)-.12, 1.42, -.49+.192*sin(a)),
               at(.192*cos(b)-.12, 1.42, -.49+.192*sin(b)), .035, .035, 'paint', black)
    block(-.12, 1.42, -.49, .383, .027, .037, INK)
    block(0, 2.19, .59, 1.31, .113, .21, black)
    block(0, 2.19, -.79, 1.31, .113, .21, black)
    for i in range(7):
        block(-.58+i*.193, 2.19, -.1, .079, .078, 1.42, INK)
    s.tube(at(.39, 2.2, .59), at(.39, 2.38, .59), .102, 'paint', SAFETY, sides=9)
    # Counterweight grille, hydraulic cylinder and lift carriage.
    for k in range(5):
        block(0, .854+k*.054, 1.364, .84, .034, .02, black)
    s.tube(at(0, .33, -1.129), at(0, 1.22, -1.129), .104, 'iron', INK, sides=9)
    s.tube(at(0, 1.22, -1.129), at(0, 2.074, -1.129), .056, 'plate', CHALK, sides=9)
    for y in (.17, .63, 2.06):
        block(0, y, -1.249, 1.19, .107, .19, black)
    for side in (-1, 1):
        for dz, radius in ((-.76, .4), (.81, .332)):
            for a, b, r, tint in ((.531, .84, radius, black), (.84, .875, radius*.55, STEEL),
                                  (.875, .903, radius*.34, OXIDE), (.903, .938, .06, DARK)):
                s.tube(at(side*a, radius, dz), at(side*b, radius, dz),
                       r, 'paint', tint, sides=12)
        block(.71*side, .872, -.63, .371, .106, .974, gold)
        block(.707*side, .786, .791, .363, .103, .862, gold)
        block(.72*side, .37, .04, .239, .069, .655, ZINC, 'plate')
        block(.705*side, .64, .103, .043, .231, .614, INK)
        block(.708*side, .86, .145, .055, .115, .437, CREAM)
        block(.603*side, 1.566, .59, .092, 1.33, .099, INK)
        s.beam(at(side*.604, .814, -.898), at(side*.604, 2.21, -.79), .09, .11, 'iron', INK)
        block(.489*side, 1.976, -.86, .191, .158, .137, INK)
        block(.489*side, 1.976, -.941, .164, .111, .032, CREAM)
        block(.523*side, 1.122, -1.249, .115, 2.04, .177, INK, 'iron')
        block(.395*side, 1.106, -1.243, .067, 1.956, .098, ZINC, 'plate')
        block(.374*side, .372, -1.366, .132, .629, .082, black)
        block(.374*side, .087, -1.964, .138, .062, 1.242, STEEL, 'iron')
        block(.526*side, .88, 1.346, .197, .12, .053, RED)


def backlog(s, rng):
    forklift(s, 166.15, 143.25, pi*.35)
    # Taped cartons and abandoned totes just ahead of the forks.
    for x, z in ((162.54, 142.28), (161.5, 141.81), (161.7, 142.67),
                 (174.92, 141.39), (176.08, 142.4), (151.3, 129.11)):
        parcel(s, x, .1, z, (.84, .69, .736), rng.choice(('ddac6d', 'bc965a', 'a68c66')))
    for x, z in ((161.52, 141.82), (174.97, 141.44)):
        parcel(s, x, .79, z, (.56, .41, .59), 'b09772')
    # Failed return belt in the west pocket. Only part of its side guard
    # remains. Loose rollers lie on the slab beside it.
    for x in (145.2, 150):
        for z in (124.32, 125.68):
            s.box((x, .812, z), (.15, 1.414, .157), 'iron', REED)
            s.box((x, .221, z), (.371, .24, .39), 'iron', OXIDE)
    belt(s, 144.83, 150.18, 1.59, 125, 1.47)
    for dz in (-.72, .72):
        s.beam((150.21, 1.61, 125+dz), (154.87, .263, 125+dz),
               .142, .324, 'iron', RED)
    for j in (0, 1, 2, 4, 6, 7, 9, 10):
        x = 150.41+j*.42
        h = 1.59-(x-150.21)*.289
        s.tube((x, h, 124.29), (x, h, 125.71), .099, 'plate', ZINC, sides=8)
    for j, heading in enumerate((.35, .16, .63, .29)):
        a = (151.83+j*.71, .197, 126.42+(j%2)*.22)
        s.tube(a, add(a, (-sin(heading)*1.46, 0, cos(heading)*1.46)),
               .097, 'iron', STEEL, sides=8)
    s.beam((151.14, .16, 128.28), (154.22, .16, 128.01), .19, .115, 'iron', RED)
    for k in range(5):
        parcel(s, 145.54+k*.89, 1.686, 125, (.69, .41+.105*(k%3), .767))
    # Labeled removable belt guard cassettes. A conspicuous gap at the
    # damaged end exposes the bare rollers. Keep walk-through clearance.
    for x in (155.5, 161.5, 164.5, 167.5, 170.5, 176.5, 179.5, 185.5):
        s.box((x, 4.54, 148.1), (2.89, .718, .093), 'iron', REED)
        s.box((x, 4.94, 148.1), (2.924, .094, .124), 'paint', SAFETY)
        for j in (-1, 1):
            s.box((x+j*1.369, 4.51, 148.076), (.109, .751, .145), 'iron', ZINC)
        for j in range(6):
            s.box((x-.913+j*.36, 4.514, 148.046), (.119, .336, .024), 'paint', INK, False)
    for x in (166, 172):
        s.box((x, 2.38, 148.88), (1.44, .91, .12), 'iron', ZINC)
        s.box((x, 2.38, 148.81), (1.24, .655, .057), 'paint', INK)
        for i in range(5):
            s.box((x-.44+.22*i, 2.42, 148.77), (.13, .28, .034), 'paint',
                  (RED, CREAM, SAFETY, INK, OXIDE)[i])
        for j in range(6):
            s.box((x, .631+j*.136, 148.873), (1.14, .069, .132), 'iron', INK)
    for x in (169.84, 170.65, 172.34, 176.17):
        parcel(s, x, 1.176, 129, (.68, .42, .69), 'c4995a')
    # A matching scanner arch with a rubber curtain. The spacing
    # between strips is deliberately too small to read as a flying gap.
    for z in (128.09, 129.91):
        s.box((171.47, 1.44, z), (.54, 2.67, .232), 'iron', RED)
        s.box((171.47, .18, z), (.77, .16, .55), 'iron', INK)
        s.box((171.47, 2.39, z), (.57, .167, .242), 'paint', CHALK)
    s.box((171.47, 2.78, 129), (.78, .54, 2.19), 'paint', SAFETY)
    for k in range(10):
        s.box((171.47, 2.282, 128.275+.161*k), (.045, .551, .133), 'paint', INK)


def routes(s):
    s.pads.append(['dispatch', 'Dispatch hall', 158, .072, 178, 0])
    s.views.extend([
        ['dispatch_court', 149.1, 6.55, 184.9, 173, 8.4, 147, 62],
        ['dispatch_sort', 143, 2.9, 138, 172, 5, 138, 74],
        ['dispatch_lift', 174.9, 3.17, 136.8, 179, 5.4, 126, 77],
        ['dispatch_drop', 178.65, 30, 126.92, 179, 2.7, 126, 83],
        ['dispatch_breach', 210, 6.14, 163.1, 194.5, 4.53, 149.7, 73],
    ])
    clear = [
        ('straight', (158, 2.4, 181), (158, 2.4, 80), .85),
        ('aisle', (140, 2.6, 138), (211, 2.6, 138), 1.12),
        ('upper aisle', (140, 8.2, 138), (211, 8.2, 138), .76),
        ('van', (169, 2.44, 175), (169, 2.44, 138), .81),
        ('dive', (179, 42, 126), (179, 3.8, 126), 1.38),
        ('dive catch', (179, 3.8, 126), (168, 3.8, 130.54), .72),
        ('dive return', (168, 3.8, 130.54), (158, 2.4, 138), .72),
        ('tower east', (151, 21.4, 126), (208, 21.4, 126), 1.02),
        ('tower north', (179, 21.4, 164), (179, 21.4, 118), 1.02),
        ('roof to floor', (159, 26, 138), (159, 2.4, 138), 1.15),
        ('over bridge', (189, 28, 152.6), (189, 2.4, 152.6), .92),
        ('under bridge', (189, 2.4, 152.6), (189, 2.4, 132), .85),
        ('outbound', (189, 2.4, 132), (189, 2.4, 180), .85),
        ('north light', (159, 12.63, 131.44), (159, 12.63, 137), .67),
        ('upper loading', (159, 8.2, 139), (159, 8.2, 166), .91),
        ('stair chase', (148, 1.36, 140.9), (148, 5.38, 147.25), .52),
        ('over forklift', (159, 3.5, 142.35), (174, 3.5, 142.35), .77),
        ('loop rise', (189, 2.4, 138), (189, 8.2, 138), 1.04),
        ('loop return', (189, 8.2, 138), (189, 8.2, 171), .85),
        ('loop descent', (189, 8.2, 171), (189, 2.4, 171), .85),
        ('roof catch', (158, 2.4, 138), (158, 2.4, 179), .92),
        ('breach', (207, 1.64, 149), (189, 1.64, 149), .55),
    ]
    for name, a, b, radius in clear:
        s.test('dispatch '+name, a, b, radius)
    for name, a, b in (
        ('sill', (159, 6.1, 145), (159, 6.1, 158)),
        ('broken shard', (158, 9.9, 154), (158, 9.9, 158)),
        ('jamb', (161.44, 8.2, 154), (161.44, 8.2, 158)),
        ('pane', (163, 7.2, 154), (163, 7.2, 158)),
        ('helix', (182, 8, 126), (182, .81, 126)),
        ('conveyor', (158, 4.21, 145), (158, 4.21, 151)),
        ('trailer side', (169, 2.37, 165), (171, 2.37, 165)),
        ('roof slot edge', (162.16, 24, 138), (162.16, 6, 138)),
        ('fallen beam', (201, 12, 156), (201, 1, 155.44)),
        ('apron lamp', (142, 3, 165), (148, 3, 165)),
        ('forklift', (166.15, 1, 140), (166.15, 1, 145)),
        ('scanner', (171.47, 2.79, 132), (171.47, 2.79, 126)),
        ('damaged return', (154, .47, 123), (154, .47, 127)),
    ):
        s.test('dispatch '+name, a, b, .15, False)


def build(site, seed):
    rng = Random(seed ^ 0x44535054)
    shell(site, rng)
    roof(site, rng)
    tower(site)
    spiral(site)
    sorting(site)
    collapse(site, rng)
    court(site, rng)
    services(site, rng)
    backlog(site, rng)
    routes(site)
