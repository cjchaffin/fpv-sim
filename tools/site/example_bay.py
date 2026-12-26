"""Header 07, a standalone pipe bridge. Northbank does not import this example."""
from random import Random

from works import CREAM, DARK, OXIDE, SAFETY, STEEL, TEAL

# Metres in a right-handed world. Fly north from +Z toward -Z. East (+X)
# is on your right, +Y is up. The inside faces of the shoes set the gap.
WIDTH = 5.0
HEIGHT = 3.6
DEPTH = 4.8                     # centre to centre of the two portals
PIPE_X = 1.62
PIPE_RADIUS = .25


def build(site, seed, x=0., z=0.):
    """Place a bay centred at (x, z) on an existing level apron at Y = 0."""
    def p(east, up, south):
        return x + east, up, z + south

    rng = Random(seed ^ 707)     # change the paint, never the flight line
    half = WIDTH / 2
    front = DEPTH / 2
    pipe_y = HEIGHT + .48 + .10 + PIPE_RADIUS
    for end in (-1, 1):
        row = end * front
        for side in (-1, 1):
            # box takes a centre and full X, Y, Z dimensions. Both the
            # concrete shoe and steel post stop at X = +/- WIDTH / 2.
            foot = side * (half + .4)
            post = side * (half + .2)
            site.box(p(foot, .45, row), (.8, .9, .94), 'wall', CREAM)
            site.box(p(post, (.9 + HEIGHT) / 2, row), (.4, HEIGHT - .9, .5),
                     'iron', rng.choice((OXIDE, 'a35336', 'bc6442')))
            # Flush hazard marks are paint. The shoe behind them is solid.
            site.box(p(foot, .44, row + end * .473), (.73, .67, .006),
                     'paint', DARK, solid=False)
            for y in (.20, .47):
                face = row + end * .48
                site.beam(p(foot - .31, y, face), p(foot + .31, y + .21, face),
                          .006, .113, 'paint', SAFETY, solid=False)
            # An amber marker on each corner gives a cue from either direction.
            site.box(p(post, HEIGHT + .24, row + end * .20), (.38, .21, .33), 'iron', DARK)
            site.box(p(post, HEIGHT + .24, row + end * .38), (.29, .12, .03), 'lamp', SAFETY)
            site.box(p(side * PIPE_X, HEIGHT + .535, row), (.56, .11, .53), 'plate', DARK)

        # The bottom flange sets the ceiling. The sign sits in the web.
        y = HEIGHT + .24
        site.ibeam(p(-half - .8, y, row), p(half + .8, y, row), .60, .48, TEAL)
        site.box(p(0, y, row + end * .09), (1.82, .37, .1), 'plate', DARK)
        site.label(p(0, y, row + end * .145), 'HEADER   07', .21, 0 if end > 0 else 180)

    for side in (-1, 1):
        # The braces and both flanged pipes can stop the quad.
        upright = side * (half + .2)
        site.beam(p(upright, 1.03, -front), p(upright, HEIGHT - .13, front),
                  .13, .16, 'iron', STEEL)
        pipe = side * PIPE_X
        site.pipe(p(pipe, pipe_y, -front - .8), p(pipe, pipe_y, front + .8),
                  PIPE_RADIUS, OXIDE if side < 0 else STEEL, rings=3)

    # Each probe sweeps a sphere from the pilot's side to the far side.
    # Keep the reference lines fixed when experimenting with the geometry.
    def probe(name, east, up, radius, clear):
        site.test('header07 ' + name, p(east, up, 7), p(east, up, -7), radius, clear)

    probe('centre',       0., 1.80, 1.70, True)
    probe('right lane', 2.15, 1.60,  .30, True)
    probe('jamb clip',  2.15, 1.60,  .40, False)
    probe('lintel',       0., 3.84,  .15, False)
    probe('high line',    0., 4.43,  .29, True)
    probe('pipe',       1.62, 4.43,  .16, False)

    # A camera suggestion for a later renderer review. No pad or map edit.
    site.views.append(['header07_entry', *p(-1.65, 1.35, 9), *p(0, 2.2, 0), 56])
