"""Hearth House. Real-scale residential interior, porches, garage, and yard.

Plan coordinates are authored in inches (+X east, +Z south, Y up) and converted
to metres with 0.0254, centred near the origin. Door and window openings stay
clear for indoor-to-outdoor flight.
"""
from math import cos, sin, tau
from random import Random

import botany
from mesh import cross, dot, sub


INCH = 0.0254
CX_IN = 496.25
CZ_IN = 455.5
FLOOR_Y = 0.12
PAD_Y = FLOOR_Y + 0.072
WALL_H_IN = 121.125
FRONT_PORCH_H_IN = 144.0

# Warm residential palette using existing World.gd materials.
EXTERIOR = 'dfd6c7'
INTERIOR = 'f0ebe0'
GARAGE_WALL = 'dcd8cf'
TRIM = 'eae4d7'
CEILING = 'f2ede3'
ROOF = '4c545c'
WOOD_FLOOR = 'd6c4a9'
PATIO_FLOOR = 'c7bfb1'
GARAGE_FLOOR = 'bab7b0'
DRIVEWAY = '8a8d8e'
WALKWAY = 'c9c3b8'
LAWN = '6e8554'
LAWN_FAR = '647a4c'
FENCE_POST = '6f5e4d'
FENCE_RAIL = '8b7660'
WOOD_DARK = '7a5940'
WOOD_MID = '9c7858'
SOFA_FABRIC = '74828b'
PORCH_FABRIC = '8d8578'
BED_LINEN = 'd8d4ca'
LAMP_WARM = 'fff0d4'

# Non-overlapping axis-aligned floor rectangles in inches: (x0, z0, x1, z1).
INTERIOR_RECTS = (
    (0.0, 0.0, 558.0, 72.0),
    (718.5, 0.0, 980.5, 72.0),
    (0.0, 72.0, 980.5, 181.0),
    (0.0, 181.0, 992.5, 316.5),
    (185.5, 316.5, 992.5, 360.0),
    (185.5, 360.0, 638.5, 509.5),
    (185.5, 509.5, 614.5, 600.0),
    (185.5, 600.0, 540.5, 684.0),
    (0.0, 684.0, 540.5, 911.0),
)
GARAGE_RECTS = (
    (540.5, 600.0, 992.5, 911.0),
)
REAR_PORCH_RECTS = (
    (0.0, 316.5, 185.5, 684.0),
)
FRONT_PORCH_RECTS = (
    (638.5, 360.0, 758.5, 509.5),
    (614.5, 509.5, 758.5, 600.0),
)
SIDE_PORCH_RECTS = (
    (558.0, 0.0, 718.5, 72.0),
)

# Wall spans in inches: (vertical, k, a, b, thickness, exterior, openings).
# Each opening is (at, width, height, sill). Door openings have sill == 0.
WALLS = (
    # Exterior shell.
    (False, 0.0, 0.0, 558.0, 5.5, True,
     ((139.5, 36.0, 84.0, 18.0), (368.5, 36.0, 60.0, 36.0))),
    (True, 0.0, 5.5, 311.0, 5.5, True,
     ((17.5, 36.0, 84.0, 18.0), (173.5, 36.0, 84.0, 18.0))),
    (False, 311.0, 0.0, 191.0, 5.5, True, ()),
    (True, 185.5, 316.5, 684.0, 5.5, True,
     ((331.25, 36.0, 96.0, 0.0), (431.25, 36.0, 84.0, 18.0),
      (483.25, 36.0, 84.0, 18.0), (535.25, 36.0, 84.0, 18.0))),
    (False, 684.0, 0.0, 191.0, 5.5, True, ()),
    (True, 0.0, 689.5, 905.5, 5.5, True,
     ((701.5, 36.0, 84.0, 18.0), (857.5, 36.0, 84.0, 18.0))),
    (False, 905.5, 0.0, 540.5, 5.5, True,
     ((17.5, 36.0, 84.0, 18.0), (205.5, 36.0, 36.0, 72.0),
      (250.5, 36.0, 36.0, 72.0), (295.5, 36.0, 36.0, 72.0))),
    (False, 905.5, 540.5, 992.5, 5.5, True,
     ((546.5, 30.0, 96.0, 0.0), (591.5, 218.5, 96.0, 0.0),
      (834.0, 122.5, 96.0, 0.0))),
    (True, 987.0, 605.5, 905.5, 5.5, True,
     ((692.5, 36.0, 36.0, 60.0), (737.5, 36.0, 36.0, 60.0),
      (782.5, 36.0, 36.0, 60.0))),
    (False, 600.0, 614.5, 992.5, 5.5, True,
     ((675.0, 36.0, 96.0, 0.0),)),
    (True, 609.0, 507.5, 605.5, 5.5, True,
     ((533.75, 42.0, 96.0, 0.0),)),
    (False, 504.0, 614.5, 638.5, 5.5, True, ()),
    (True, 633.0, 360.0, 504.0, 5.5, True,
     ((406.0, 48.0, 84.0, 18.0),)),
    (False, 354.5, 633.0, 992.5, 5.5, True,
     ((692.5, 36.0, 96.0, 0.0),)),
    (True, 987.0, 186.5, 354.5, 5.5, True,
     ((230.0, 36.0, 72.0, 24.0), (275.0, 36.0, 72.0, 24.0))),
    (False, 181.0, 975.0, 992.5, 5.5, True, ()),
    (True, 975.0, 5.5, 181.0, 5.5, True, ()),
    (False, 0.0, 718.5, 980.5, 5.5, True, ()),
    (True, 718.5, 5.5, 72.0, 5.5, True, ()),
    (False, 72.0, 552.5, 724.0, 5.5, True,
     ((577.0, 36.0, 96.0, 0.0), (622.0, 36.0, 60.0, 38.0),
      (667.0, 36.0, 60.0, 38.0))),
    (True, 552.5, 5.5, 72.0, 5.5, True, ()),
    # Interior partitions.
    (True, 187.5, 5.5, 311.0, 3.5, False,
     ((55.5, 36.0, 96.0, 0.0), (179.5, 36.0, 96.0, 0.0),
      (251.0, 36.0, 96.0, 0.0))),
    (False, 221.5, 5.5, 187.5, 3.5, False,
     ((11.5, 36.0, 96.0, 0.0),)),
    (True, 77.5, 225.0, 311.0, 3.5, False, ()),
    (False, 122.0, 191.0, 263.0, 3.5, False,
     ((197.0, 36.0, 96.0, 0.0),)),
    (True, 261.0, 5.5, 122.0, 5.5, False, ()),
    (True, 263.0, 122.0, 173.5, 3.5, False,
     ((131.5, 36.0, 96.0, 0.0),)),
    (False, 173.5, 239.0, 485.5, 3.5, False, ()),
    (True, 239.0, 177.0, 201.0, 3.5, False, ()),
    (True, 410.5, 5.5, 173.5, 3.5, False,
     ((34.5, 36.0, 96.0, 0.0),)),
    (False, 76.5, 414.0, 485.5, 3.5, False,
     ((443.5, 36.0, 96.0, 0.0),)),
    (False, 72.0, 485.5, 552.5, 5.5, False, ()),
    (True, 485.5, 77.5, 504.0, 3.5, False,
     ((312.5, 36.0, 96.0, 0.0), (448.0, 48.0, 96.0, 0.0))),
    (False, 74.0, 724.0, 766.5, 3.5, False, ()),
    (True, 763.0, 77.5, 354.5, 3.5, False,
     ((273.0, 36.0, 96.0, 0.0), (324.5, 24.0, 96.0, 0.0))),
    (False, 99.5, 766.5, 975.0, 5.5, False,
     ((826.0, 36.0, 96.0, 0.0),)),
    (False, 183.0, 766.5, 975.0, 3.5, False,
     ((933.0, 36.0, 96.0, 0.0),)),
    (False, 263.5, 766.5, 795.0, 3.5, False, ()),
    (False, 315.0, 766.5, 795.0, 3.5, False, ()),
    (True, 791.5, 318.5, 354.5, 3.5, False, ()),
    (False, 257.5, 489.0, 516.5, 3.5, False, ()),
    (False, 303.0, 489.0, 516.5, 3.5, False, ()),
    (True, 513.0, 261.0, 303.0, 3.5, False,
     ((267.0, 30.0, 96.0, 0.0),)),
    (False, 354.5, 457.0, 485.5, 3.5, False, ()),
    (False, 354.5, 489.0, 633.0, 3.5, False, ()),
    (False, 431.0, 457.0, 485.5, 3.5, False, ()),
    (True, 457.0, 434.5, 504.0, 3.5, False, ()),
    (False, 504.0, 457.0, 614.5, 3.5, False,
     ((537.0, 48.0, 96.0, 0.0),)),
    (False, 602.0, 457.0, 535.0, 3.5, False,
     ((494.0, 36.0, 96.0, 0.0),)),
    (True, 485.5, 605.5, 647.5, 3.5, False,
     ((611.5, 30.0, 96.0, 0.0),)),
    (False, 647.5, 458.5, 489.0, 3.5, False, ()),
    (False, 695.0, 458.5, 535.0, 3.5, False,
     ((493.0, 36.0, 96.0, 0.0),)),
    (True, 535.0, 605.5, 905.5, 5.5, False,
     ((653.0, 36.0, 96.0, 0.0),)),
    (False, 602.0, 535.0, 609.0, 3.5, False, ()),
    (True, 455.0, 605.5, 905.5, 3.5, False,
     ((821.5, 36.0, 96.0, 0.0),)),
    (False, 659.0, 191.0, 455.0, 3.5, False,
     ((197.0, 36.0, 96.0, 0.0),)),
    (True, 173.5, 689.5, 905.5, 3.5, False,
     ((695.5, 36.0, 96.0, 0.0),)),
    (False, 746.5, 177.0, 251.5, 3.5, False,
     ((206.0, 36.0, 96.0, 0.0),)),
    (True, 248.0, 662.5, 746.5, 3.5, False, ()),
    (False, 776.5, 177.0, 203.0, 3.5, False, ()),
    (False, 662.5, 311.0, 360.0, 2.0, False, ()),
    (False, 746.5, 305.5, 360.0, 3.5, False,
     ((318.0, 36.0, 96.0, 0.0),)),
    (True, 360.0, 662.5, 905.5, 3.5, False,
     ((791.5, 36.0, 96.0, 0.0),)),
    (True, 724.0, 5.5, 74.0, 3.5, False, ()),
    (False, 902.0, 458.5, 535.0, 3.5, False, ()),
)

# Recessed interior bath wall solids in inches: (x0, z0, x1, z1, low, high).
NICHE_SOLIDS = (
    # Bath 2 partition.
    (499.0, 5.5, 504.5, 11.5, 0.0, WALL_H_IN),
    (499.0, 35.5, 504.5, 42.0, 0.0, WALL_H_IN),
    (499.0, 11.5, 504.5, 35.5, 0.0, 40.0),
    (499.0, 11.5, 504.5, 35.5, 58.0, WALL_H_IN),
    (499.0, 11.5, 500.5, 35.5, 40.0, 58.0),
    # Bath 3 partition.
    (814.5, 105.0, 820.0, 114.0, 0.0, WALL_H_IN),
    (814.5, 138.0, 820.0, 147.0, 0.0, WALL_H_IN),
    (814.5, 114.0, 820.0, 138.0, 0.0, 40.0),
    (814.5, 114.0, 820.0, 138.0, 58.0, WALL_H_IN),
    (818.5, 114.0, 820.0, 138.0, 40.0, 58.0),
    # Primary bath wet-wall partitions.
    (305.5, 662.5, 311.0, 676.5, 0.0, WALL_H_IN),
    (305.5, 700.5, 311.0, 716.5, 0.0, WALL_H_IN),
    (305.5, 740.5, 311.0, 746.5, 0.0, WALL_H_IN),
    (305.5, 716.5, 311.0, 740.5, 0.0, 40.0),
    (305.5, 716.5, 311.0, 740.5, 58.0, WALL_H_IN),
    (309.0, 716.5, 311.0, 740.5, 40.0, 58.0),
    (305.5, 676.5, 311.0, 700.5, 0.0, 40.0),
    (305.5, 676.5, 311.0, 700.5, 58.0, WALL_H_IN),
    (309.0, 676.5, 311.0, 700.5, 40.0, 58.0),
    (287.5, 744.5, 291.75, 750.0, 0.0, WALL_H_IN),
    (303.5, 744.5, 305.5, 750.0, 0.0, WALL_H_IN),
    (291.75, 744.5, 303.5, 750.0, 0.0, 40.0),
    (291.75, 744.5, 303.5, 750.0, 58.0, WALL_H_IN),
    (291.75, 748.0, 303.5, 750.0, 40.0, 58.0),
)

# Porch posts in inches: (cx, cz, width, height).
POSTS = (
    (5.75, 500.25, 10.0, WALL_H_IN),
    (751.5, 372.0, 12.0, FRONT_PORCH_H_IN),
    (751.5, 480.0, 12.0, FRONT_PORCH_H_IN),
    (751.5, 588.0, 12.0, FRONT_PORCH_H_IN),
    (563.5, 5.5, 8.0, WALL_H_IN),
    (713.0, 5.5, 8.0, WALL_H_IN),
)

# Simplified furniture obstacles in inches: (kind, cx, cz, w, d, h, back_side).
# back_side is 'n', 's', 'e', 'w', or '' for tables/consoles.
FURNITURE = (
    ('table', 326.25, 388.0, 82.0, 39.0, 30.0, ''),      # Dining table
    ('table', 326.25, 549.0, 52.0, 27.0, 17.0, ''),      # Coffee table
    ('console', 326.25, 646.0, 93.0, 20.0, 20.0, ''),    # Media console
    ('sofa', 326.25, 475.0, 102.0, 36.0, 32.0, 'n'),     # Great room sofa
    ('sofa', 238.25, 549.0, 36.0, 38.0, 32.0, 'w'),      # Great room chair
    ('bed', 50.0, 797.5, 85.0, 80.0, 26.0, 'w'),         # Primary bed
    ('bed', 329.0, 49.0, 63.0, 85.0, 26.0, 'n'),         # Bedroom 2 bed
    ('bed', 884.0, 310.0, 63.0, 85.0, 26.0, 's'),        # Bedroom 3 bed
    ('desk', 561.0, 431.0, 62.0, 30.0, 30.0, ''),        # Study desk
    ('sofa', 650.0, 163.28, 36.0, 73.0, 32.0, 'e'),      # Guest suite sofa
    ('porch_sofa', 81.0, 605.0, 85.0, 36.0, 32.0, 's'),  # Rear porch sofa
    ('table', 81.0, 556.0, 49.0, 28.0, 17.0, ''),        # Rear porch table
)

# Flush non-solid ceiling light panels in inches: (cx, cz, w, d).
CEILING_LAMPS = (
    (340.0, 420.0, 24.0, 24.0),   # Great room north
    (340.0, 560.0, 24.0, 24.0),   # Great room south
    (345.0, 250.0, 30.0, 18.0),   # Kitchen
    (535.0, 555.0, 18.0, 18.0),   # Entry
    (561.0, 431.0, 20.0, 20.0),   # Study
    (96.0, 112.0, 20.0, 20.0),    # Studio
    (338.0, 90.0, 20.0, 20.0),    # Bedroom 2
    (625.0, 215.0, 24.0, 24.0),   # Guest suite
    (875.0, 265.0, 20.0, 20.0),   # Bedroom 3
    (90.0, 795.0, 20.0, 20.0),    # Primary bedroom
    (270.0, 830.0, 20.0, 18.0),   # Primary bath
    (496.0, 795.0, 16.0, 24.0),   # Laundry
    (700.0, 755.0, 48.0, 14.0),   # Garage west bay
    (870.0, 755.0, 48.0, 14.0),   # Garage east bay
    (96.0, 440.0, 18.0, 18.0),    # Rear porch
)


def _mx(x_in):
    return (x_in - CX_IN) * INCH


def _mz(z_in):
    return (z_in - CZ_IN) * INCH


def _my(y_in):
    return FLOOR_Y + y_in * INCH


def _box_in(site, x0, z0, x1, z1, y0_in, y1_in, mat, color, solid=True):
    dx = (x1 - x0) * INCH
    dz = (z1 - z0) * INCH
    dy = (y1_in - y0_in) * INCH
    if dx <= 1e-5 or dz <= 1e-5 or dy <= 1e-5:
        return
    cx = _mx((x0 + x1) * 0.5)
    cz = _mz((z0 + z1) * 0.5)
    cy = _my((y0_in + y1_in) * 0.5)
    site.box((cx, cy, cz), (dx, dy, dz), mat, color, solid)


def _face(site, points, outward, mat, color, solid=True):
    a, b, c = points[:3]
    pts = list(points)
    if dot(cross(sub(b, a), sub(c, a)), outward) < 0.0:
        pts.reverse()
    site.face(pts, mat, color, solid)


def _gable_roof(site, x0_in, z0_in, x1_in, z1_in, eave_y, ridge_y, ridge_along_x):
    """Pitched gable roof volume sitting on top of the ceiling deck."""
    x0, x1 = _mx(x0_in), _mx(x1_in)
    z0, z1 = _mz(z0_in), _mz(z1_in)
    if ridge_along_x:
        zm = (z0 + z1) * 0.5
        a0, a1 = (x0, eave_y, z0), (x1, eave_y, z0)
        b0, b1 = (x0, eave_y, z1), (x1, eave_y, z1)
        r0, r1 = (x0, ridge_y, zm), (x1, ridge_y, zm)
        _face(site, (a0, a1, r1, r0), (0.0, 1.0, -0.5), 'clad', ROOF)
        _face(site, (b0, r0, r1, b1), (0.0, 1.0, 0.5), 'clad', ROOF)
        _face(site, (a0, r0, b0), (-1.0, 0.0, 0.0), 'wall', EXTERIOR)
        _face(site, (a1, b1, r1), (1.0, 0.0, 0.0), 'wall', EXTERIOR)
        site.box(((x0 + x1) * 0.5, ridge_y + 0.04, zm), (x1 - x0 + 0.08, 0.10, 0.20),
                 'iron', '3a4046')
    else:
        xm = (x0 + x1) * 0.5
        a0, a1 = (x0, eave_y, z0), (x0, eave_y, z1)
        b0, b1 = (x1, eave_y, z0), (x1, eave_y, z1)
        r0, r1 = (xm, ridge_y, z0), (xm, ridge_y, z1)
        _face(site, (a0, a1, r1, r0), (-0.5, 1.0, 0.0), 'clad', ROOF)
        _face(site, (b0, r0, r1, b1), (0.5, 1.0, 0.0), 'clad', ROOF)
        _face(site, (a0, r0, b0), (0.0, 0.0, -1.0), 'wall', EXTERIOR)
        _face(site, (a1, b1, r1), (0.0, 0.0, 1.0), 'wall', EXTERIOR)
        site.box((xm, ridge_y + 0.04, (z0 + z1) * 0.5), (0.20, 0.10, z1 - z0 + 0.08),
                 'iron', '3a4046')


def _floors(site):
    slab_low = -FLOOR_Y / INCH - 0.08 / INCH
    for rects, tint in (
        (INTERIOR_RECTS, WOOD_FLOOR),
        (GARAGE_RECTS, GARAGE_FLOOR),
        (REAR_PORCH_RECTS, PATIO_FLOOR),
        (FRONT_PORCH_RECTS, PATIO_FLOOR),
        (SIDE_PORCH_RECTS, PATIO_FLOOR),
    ):
        for x0, z0, x1, z1 in rects:
            _box_in(site, x0, z0, x1, z1, slab_low, 0.0, 'floor', tint)


def _walls(site):
    for vertical, k, a, b, thickness, exterior, openings in WALLS:
        tint = EXTERIOR if exterior else (GARAGE_WALL if vertical and k == 535.0 else INTERIOR)
        cursor = a
        for at, width, height, sill in openings:
            if at > cursor:
                if vertical:
                    _box_in(site, k, cursor, k + thickness, at, 0.0, WALL_H_IN, 'wall', tint)
                else:
                    _box_in(site, cursor, k, at, k + thickness, 0.0, WALL_H_IN, 'wall', tint)
            if sill > 0.0:
                if vertical:
                    _box_in(site, k, at, k + thickness, at + width, 0.0, sill, 'wall', tint)
                else:
                    _box_in(site, at, k, at + width, k + thickness, 0.0, sill, 'wall', tint)
            header = sill + height
            if header < WALL_H_IN:
                if vertical:
                    _box_in(site, k, at, k + thickness, at + width, header, WALL_H_IN, 'wall', tint)
                else:
                    _box_in(site, at, k, at + width, k + thickness, header, WALL_H_IN, 'wall', tint)
            cursor = at + width
        if cursor < b:
            if vertical:
                _box_in(site, k, cursor, k + thickness, b, 0.0, WALL_H_IN, 'wall', tint)
            else:
                _box_in(site, cursor, k, b, k + thickness, 0.0, WALL_H_IN, 'wall', tint)
    for x0, z0, x1, z1, low, high in NICHE_SOLIDS:
        _box_in(site, x0, z0, x1, z1, low, high, 'wall', INTERIOR)


def _porches_and_roof(site):
    # Porch posts.
    for cx, cz, width, height in POSTS:
        half = width * 0.5
        _box_in(site, cx - half, cz - half, cx + half, cz + half, 0.0, height, 'paint', TRIM)
        _box_in(site, cx - half - 1.5, cz - half - 1.5, cx + half + 1.5, cz + half + 1.5,
                0.0, 10.0, 'wall', PATIO_FLOOR)

    # Main ceiling deck (all regions except the taller front porch).
    ceil_top = WALL_H_IN + 8.0
    for rects in (INTERIOR_RECTS, GARAGE_RECTS, REAR_PORCH_RECTS, SIDE_PORCH_RECTS):
        for x0, z0, x1, z1 in rects:
            _box_in(site, x0, z0, x1, z1, WALL_H_IN, ceil_top, 'wall', CEILING)

    # Front porch raised ceiling, fascia beams and clerestory closure above entry/study walls.
    fp_top = FRONT_PORCH_H_IN + 8.0
    for x0, z0, x1, z1 in FRONT_PORCH_RECTS:
        _box_in(site, x0, z0, x1, z1, FRONT_PORCH_H_IN, fp_top, 'wall', CEILING)
    # Clerestory wall closing the step between main ceiling (121.125 in) and front porch (144 in).
    _box_in(site, 633.0, 354.5, 638.5, 509.5, WALL_H_IN, FRONT_PORCH_H_IN, 'wall', EXTERIOR)
    _box_in(site, 609.0, 504.0, 638.5, 509.5, WALL_H_IN, FRONT_PORCH_H_IN, 'wall', EXTERIOR)
    _box_in(site, 609.0, 509.5, 614.5, 605.5, WALL_H_IN, FRONT_PORCH_H_IN, 'wall', EXTERIOR)
    _box_in(site, 638.5, 354.5, 758.5, 360.0, WALL_H_IN, FRONT_PORCH_H_IN, 'wall', EXTERIOR)
    _box_in(site, 614.5, 600.0, 758.5, 605.5, WALL_H_IN, FRONT_PORCH_H_IN, 'wall', EXTERIOR)
    # Front porch header beam linking the three tall columns.
    _box_in(site, 746.5, 360.0, 758.5, 600.0, FRONT_PORCH_H_IN - 12.0, FRONT_PORCH_H_IN, 'paint', TRIM)
    # Rear and side porch outer edge beams.
    _box_in(site, 0.0, 316.5, 11.0, 684.0, WALL_H_IN - 10.0, WALL_H_IN, 'paint', TRIM)
    _box_in(site, 558.0, 0.0, 718.5, 10.0, WALL_H_IN - 10.0, WALL_H_IN, 'paint', TRIM)

    # Flush ceiling light fixtures (non-solid decor so indoor rooms read cleanly).
    for cx, cz, w, d in CEILING_LAMPS:
        _box_in(site, cx - w * 0.5, cz - d * 0.5, cx + w * 0.5, cz + d * 0.5,
                WALL_H_IN - 0.6, WALL_H_IN, 'lamp', LAMP_WARM, False)
    _box_in(site, 680.0, 470.0, 700.0, 490.0,
            FRONT_PORCH_H_IN - 0.6, FRONT_PORCH_H_IN, 'lamp', LAMP_WARM, False)

    # Pitched residential roof mass above the ceiling slabs.
    eave = _my(ceil_top)
    _gable_roof(site, -14.0, -14.0, 1006.5, 360.0, eave, eave + 2.05, True)
    _gable_roof(site, -14.0, 306.0, 638.5, 925.0, eave, eave + 2.30, False)
    _gable_roof(site, 532.0, 600.0, 1006.5, 925.0, eave, eave + 1.85, True)
    _gable_roof(site, 608.0, 354.0, 772.0, 606.0, _my(fp_top), _my(fp_top) + 1.35, True)


def _furniture(site):
    for kind, cx, cz, w, d, h, back in FURNITURE:
        x0, x1 = cx - w * 0.5, cx + w * 0.5
        z0, z1 = cz - d * 0.5, cz + d * 0.5
        if kind in ('table', 'desk'):
            top_t = 2.5
            leg = 3.0
            tint = WOOD_MID if kind == 'table' else WOOD_DARK
            _box_in(site, x0, z0, x1, z1, h - top_t, h, 'paint', tint)
            for lx in (x0 + leg, x1 - leg):
                for lz in (z0 + leg, z1 - leg):
                    _box_in(site, lx - leg * 0.5, lz - leg * 0.5,
                            lx + leg * 0.5, lz + leg * 0.5, 0.0, h - top_t, 'paint', WOOD_DARK)
        elif kind == 'console':
            _box_in(site, x0, z0, x1, z1, 0.0, h, 'paint', WOOD_DARK)
        elif kind in ('sofa', 'porch_sofa'):
            seat_h = min(17.0, h * 0.55)
            tint = PORCH_FABRIC if kind == 'porch_sofa' else SOFA_FABRIC
            _box_in(site, x0, z0, x1, z1, 0.0, seat_h, 'paint', tint)
            thick = 8.0
            if back == 'n':
                _box_in(site, x0, z0, x1, z0 + thick, seat_h, h, 'paint', tint)
            elif back == 's':
                _box_in(site, x0, z1 - thick, x1, z1, seat_h, h, 'paint', tint)
            elif back == 'w':
                _box_in(site, x0, z0, x0 + thick, z1, seat_h, h, 'paint', tint)
            elif back == 'e':
                _box_in(site, x1 - thick, z0, x1, z1, seat_h, h, 'paint', tint)
        elif kind == 'bed':
            _box_in(site, x0, z0, x1, z1, 0.0, 9.0, 'paint', WOOD_DARK)
            _box_in(site, x0 + 2.0, z0 + 2.0, x1 - 2.0, z1 - 2.0, 9.0, h, 'wall', BED_LINEN)
            hb_h = h + 16.0
            if back == 'w':
                _box_in(site, x0, z0, x0 + 4.0, z1, 0.0, hb_h, 'paint', WOOD_DARK)
            elif back == 'n':
                _box_in(site, x0, z0, x1, z0 + 4.0, 0.0, hb_h, 'paint', WOOD_DARK)
            elif back == 's':
                _box_in(site, x0, z1 - 4.0, x1, z1, 0.0, hb_h, 'paint', WOOD_DARK)


def _fence_run(site, x0, z0, x1, z1, height=1.35):
    dx, dz = x1 - x0, z1 - z0
    span = (dx * dx + dz * dz) ** 0.5
    if span < 0.2:
        return
    steps = max(1, round(span / 3.0))
    for i in range(steps + 1):
        t = i / steps
        px, pz = x0 + dx * t, z0 + dz * t
        site.box((px, height * 0.5, pz), (0.14, height, 0.14), 'paint', FENCE_POST)
    cx, cz = (x0 + x1) * 0.5, (z0 + z1) * 0.5
    along_x = abs(dx) >= abs(dz)
    for rail_y, rail_h in ((0.30, 0.10), (height - 0.12, 0.10)):
        dims = (span, rail_h, 0.07) if along_x else (0.07, rail_h, span)
        site.box((cx, rail_y, cz), dims, 'paint', FENCE_RAIL)
    panel_dims = (span - 0.10, height - 0.24, 0.04) if along_x else (0.04, height - 0.24, span - 0.10)
    site.box((cx, height * 0.52, cz), panel_dims, 'paint', FENCE_RAIL)


def _yard(site, rng):
    # Inner solid lawn tiled into 32 m squares for local BVH bounds.
    for x in range(-288, 288, 32):
        for z in range(-288, 288, 32):
            site.face([(x, 0.0, z + 32.0), (x + 32.0, 0.0, z + 32.0),
                       (x + 32.0, 0.0, z), (x, 0.0, z)], 'rock', LAWN)
    # Non-solid horizon lawn beyond the flight boundary.
    for x0, x1, z0, z1 in (
        (-1400.0, 1400.0, -1400.0, -288.0),
        (-1400.0, 1400.0, 288.0, 1400.0),
        (-1400.0, -288.0, -288.0, 288.0),
        (288.0, 1400.0, -288.0, 288.0),
    ):
        site.face([(x0, 0.0, z1), (x1, 0.0, z1), (x1, 0.0, z0), (x0, 0.0, z0)],
                  'rock', LAWN_FAR, False)

    # South driveway apron leading from the garage doors out past the yard gate.
    site.box((6.95, 0.0, 21.0), (11.6, 0.06, 18.8), 'asphalt', DRIVEWAY)
    # Gentle concrete threshold strip at the garage apron.
    site.box((6.95, 0.035, 11.88), (11.5, 0.07, 0.62), 'floor', GARAGE_FLOOR)

    # Front walkway from the front porch east to the front gate and south to the driveway.
    site.box((15.8, 0.0, 2.2), (18.4, 0.06, 2.1), 'floor', WALKWAY)
    site.box((14.6, 0.0, 12.2), (2.2, 0.06, 22.0), 'floor', WALKWAY)
    # Porch step pads at rear and side porches.
    site.box((-13.15, 0.03, -1.1), (1.1, 0.06, 3.6), 'floor', PATIO_FLOOR)
    site.box((3.6, 0.03, -12.1), (3.8, 0.06, 1.1), 'floor', PATIO_FLOOR)

    # Low residential perimeter fence around the immediate 48 x 45 m yard.
    _fence_run(site, -24.0, -21.0, 24.0, -21.0)      # North
    _fence_run(site, -24.0, -21.0, -24.0, 24.0)      # West
    _fence_run(site, 24.0, -21.0, 24.0, 0.8)         # East north of walk gate
    _fence_run(site, 24.0, 3.8, 24.0, 24.0)          # East south of walk gate
    _fence_run(site, -24.0, 24.0, 0.8, 24.0)         # South west of driveway
    _fence_run(site, 16.0, 24.0, 24.0, 24.0)         # South east of driveway

    # Low ornamental yard shrubs near fence corners, clear of doors and views.
    for sx, sz in (
        (-21.5, -18.5), (-18.5, -19.2), (-21.8, 19.5), (-18.5, 21.2),
        (21.5, -18.5), (18.5, -19.0), (-15.0, -14.5), (-15.0, 14.5),
        (17.5, -12.0), (17.5, -6.5),
    ):
        botany._shrub(site, rng, sx + rng.uniform(-0.3, 0.3), sz + rng.uniform(-0.3, 0.3),
                      rng.uniform(0.9, 1.35), rng.randrange(4))

    # Wooded perimeter well outside the fenced lot and clear of the SE hero view.
    for i in range(68):
        angle = i * tau / 68.0 + rng.uniform(-0.04, 0.04)
        radius = rng.uniform(36.0, 148.0)
        tx = cos(angle) * radius
        tz = sin(angle) * radius
        if tx > 12.0 and tz > 12.0 and radius < 62.0:
            continue
        if abs(tx - 7.0) < 10.0 and tz > 20.0 and tz < 56.0:
            continue
        botany._tree(site, rng, tx, tz, rng.uniform(6.5, 13.5), rng.randrange(4),
                     close=radius < 54.0)


def _pads_views_and_probes(site):
    # Four indoor and covered-porch launches on clear floor.
    # Optional 10th field pitches the scout camera slightly down into the room.
    site.pads.extend([
        ['great_room', 'Great room', round(_mx(415.0), 3), PAD_Y, round(_mz(550.0), 3), 0,
         'INDOOR LIVING', 'Fly north into the kitchen or', 'bank west toward the rear porch.', -4],
        ['kitchen', 'Kitchen', round(_mx(345.0), 3), PAD_Y, round(_mz(250.0), 3), 180,
         'OPEN PLAN', 'Sweep south across the great room', 'or slip east into the guest suite.', -4],
        ['garage', 'Garage', round(_mx(760.0), 3), PAD_Y, round(_mz(755.0), 3), 180,
         'WIDE BAY', 'Exit through the wide garage doors', 'or thread west into the mudroom.', -4],
        ['rear_porch', 'Rear porch', round(_mx(96.0), 3), PAD_Y, round(_mz(410.0), 3), 56,
         'INDOOR-OUTDOOR', 'Enter through the rear porch door', 'or climb out over the roof.', -4],
    ])

    site.views.extend([
        ['hearth', 22.0, 8.5, 22.0, 0.0, 2.2, 0.0, 54],
        ['great_room', round(_mx(415.0), 3), 1.75, round(_mz(585.0), 3),
         round(_mx(345.0), 3), 1.45, round(_mz(250.0), 3), 72],
        ['kitchen_hall', round(_mx(461.0), 3), 1.75, round(_mz(251.0), 3),
         round(_mx(140.0), 3), 1.45, round(_mz(395.0), 3), 72],
        ['garage_bay', round(_mx(662.0), 3), 1.80, round(_mz(660.0), 3),
         round(_mx(820.0), 3), 1.50, round(_mz(905.0), 3), 70],
        ['rear_porch', round(_mx(43.5), 3), 1.75, round(_mz(644.5), 3),
         round(_mx(190.0), 3), 1.50, round(_mz(350.0), 3), 68],
    ])

    # Clear fly-through probes across rooms, doorways, garage, and above the roof.
    for name, a_in, b_in, y, radius in (
        ('great room to kitchen', (415.0, 560.0), (415.0, 220.0), 1.35, 0.25),
        ('front door entry', (700.0, 554.75), (490.0, 554.75), 1.35, 0.25),
        ('entry to great room', (540.0, 555.0), (415.0, 555.0), 1.35, 0.25),
        ('entry to study', (561.0, 560.0), (561.0, 465.0), 1.35, 0.25),
        ('rear porch door', (100.0, 349.25), (260.0, 349.25), 1.35, 0.22),
        ('kitchen to guest suite', (420.0, 330.5), (560.0, 330.5), 1.35, 0.22),
        ('guest suite to bedroom 3', (700.0, 291.0), (820.0, 291.0), 1.35, 0.22),
        ('entry to mudroom and laundry', (511.5, 560.0), (511.5, 760.0), 1.35, 0.22),
        ('mudroom to garage', (505.0, 671.0), (640.0, 671.0), 1.35, 0.22),
        ('double garage door', (700.75, 740.0), (700.75, 1050.0), 1.40, 0.40),
        ('kitchen to studio', (220.0, 197.5), (100.0, 197.5), 1.35, 0.22),
        ('great room to primary hall', (215.0, 610.0), (215.0, 715.0), 1.35, 0.22),
    ):
        site.test(name, (_mx(a_in[0]), y, _mz(a_in[1])),
                  (_mx(b_in[0]), y, _mz(b_in[1])), radius, True)
    site.test('over roof flyover', (-20.0, 7.5, 0.0), (20.0, 7.5, 0.0), 0.50, True)

    # Blocked probes verifying solid walls, ceilings, headers, sills, posts, furniture, and fence.
    for name, a_in, b_in, y0, y1, radius in (
        ('front exterior wall', (600.0, 480.0), (680.0, 480.0), 1.35, 1.35, 0.18),
        ('great room ceiling', (415.0, 550.0), (415.0, 550.0), 2.00, 4.20, 0.18),
        ('rear door header', (150.0, 349.25), (220.0, 349.25), 2.85, 2.85, 0.15),
        ('rear window sill', (150.0, 449.25), (220.0, 449.25), 0.35, 0.35, 0.12),
        ('garage dividing wall', (500.0, 750.0), (580.0, 750.0), 1.35, 1.35, 0.18),
        ('front porch post', (720.0, 480.0), (785.0, 480.0), 1.50, 1.50, 0.15),
        ('great room sofa', (326.25, 440.0), (326.25, 510.0), 0.45, 0.45, 0.15),
    ):
        site.test(name, (_mx(a_in[0]), y0, _mz(a_in[1])),
                  (_mx(b_in[0]), y1, _mz(b_in[1])), radius, False)
    site.test('yard perimeter fence', (-21.0, 0.70, 0.0), (-27.0, 0.70, 0.0), 0.15, False)


def build(site, seed):
    _yard(site, Random(seed + 619))
    _floors(site)
    _walls(site)
    _porches_and_roof(site)
    _furniture(site)
    _pads_views_and_probes(site)
