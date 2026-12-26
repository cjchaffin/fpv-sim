"""Headland. Coastal tunnels, the old dome and a radio outstation.
Bearings and parcels follow Estuary's quarter-turn frames, dimensions in metres.
"""
from math import cos, sin, pi, tau, ceil
from random import Random

from estuary import Frame, Line, FOAM, ALLOY, OCHRE, NAVY, SLATE, TIDE
from mesh import lerp, rgb

AMBER, MARINE, IRON, ORANGE = 'f6ad27', '46747b', '37434a', 'ca4b2e'
GLASS, LIME, PIER = '508ca3', 'dedbc7', '858581'
BASALT = ('36414a', '343a42', '444b58', '465059', '515454', '3a4953')
MOSS = ('475e44', '697344', '66795d', '737845', '626740', '475d43')


def lines(q):
    """Each row names one aperture and a ceiling point, all in the local frame."""
    def run(name, axis, fixed, height, stations, radius, at, roof):
        def point(v, y):
            return q.p(v, y, fixed) if axis == 'x' else q.p(fixed, y, v)
        return Line('Headland / '+name, tuple(point(v, height) for v in stations),
                    radius, (point(at, height), point(at, roof)))

    yield run('Storm arch', 'z', 200, 6.5, (962,767,733,603), 5.5, 750, 19)
    yield run('Basalt cut', 'z', -200, 6.5, (603,688,780,962), 5.5, 734, 21)
    yield run('Overlook', 'x', 750, 21.5, (108,168,232,292), 3., 200, 33)
    yield run('Relay vault', 'x', 734, 40.5, (-296,-228,-172,-104), 3., -200, 49)
    yield run('Black bell', 'z', -477, 4.5, (609,650,762,798), 2.55, 706, 14)
    yield run('Spray gash', 'z', -386, 6.8, (605,643,751,789), 2.45, 696, 19)
    yield run('Cliff road', 'x', 817, 7.5, (-532,-499,-331,-291), 3.4, -428, 18)
    yield run('Wick crossing', 'z', -430, 5.5, (769,805,829,859), 2.6, 817, 18)
    yield run('Rescue slip', 'z', -467, 4.1, (836,873,939,972), 2.3, 906, 13)
    yield run('Cradle bay', 'x', 915, 6., (-425,-387,-320,-277), 3., -354, 14)
    yield run('Seaward intake', 'x', 663, 4.6, (-151,-111,-69,-24), 2.35, -88, 13)
    yield run('Pump crown', 'z', -90, 15.8, (605,643,685,732), 2.2, 663, 24)
    yield run('Sound passage', 'z', 0, 6.5, (622,763,797,954), 4.5, 780, 20)
    yield run('Shroud walk', 'x', 780, 22, (-117,-67,67,117), 2.95, 0, 32)
    yield run('Rescue spit', 'z', -84, 4.5, (813,866,923,973), 2.7, 896, 15)
    yield run('Rotor deck', 'x', 898, 19., (-151,-106,-60,-21), 2.35, -84, 30)
    yield run('Wave plant', 'z', 85, 5.1, (605,644,686,732), 2.7, 663, 14)
    yield run('Pipe loom', 'x', 665, 15.6, (23,54,113,147), 2.15, 85, 24)
    yield run('Kelp notch', 'x', 902, 7.5, (23,59,121,154), 2.5, 89, 20)
    yield run('Lens arcade', 'x', 750, 7.4, (294,361,419,481), 3.2, 390, 16)
    yield run('Balcony', 'z', 390, 21.2, (675,723,777,824), 3.4, 750, 30)
    yield run('Split dome', 'z', 390, 51.2, (681,727,773,822), 3.1, 738, 65)
    yield run('Stair link', 'x', 650, 6.2, (307,341,490,530), 2.95, 418, 17)
    yield run('Eye of tide', 'z', 371, 7.5, (800,838,929,970), 2.8, 894, 20)
    yield run('Outer beacon', 'z', 474, 11.6, (810,858,938,973), 2.7, 898, 25)
    yield run('Foam throat', 'z', 661, 6.3, (610,656,779,814), 2.5, 715, 18)
    yield run('Shale fissure', 'z', 744, 9.4, (611,668,772,811), 2.3, 719, 22)
    yield run('Ridge road', 'x', 820, 17.5, (609,660,925,970), 3.25, 781, 28)
    yield run('Stack arch', 'z', 905, 6.2, (610,647,750,800), 2.5, 698, 17)
    yield run('Cable notch', 'z', 831, 7.3, (610,643,757,835), 3., 709, 17)
    yield run('Cable trench', 'x', 709, 25., (788,814,840,866), 3., 831, 35)
    yield run('Fin cave', 'x', 906, 6.5, (616,651,773,823), 2.4, 712, 17)
    yield run('Mast base', 'z', 894, 6.2, (846,879,931,971), 3.2, 907, 16)
    yield run('Radio floor', 'x', 906, 19.5, (798,868,920,973), 2.5, 894, 32)
    yield run('Trestle', 'z', 804, 35.2, (774,805,835,884), 2.5, 820, 47)


def _rail(f, x, z, width, y, turn=0):
    """A continuous pipe rail with a lower guard and intermittent painted feet."""
    p = f.at(x, z, turn)
    p.box(0, y+1.28, 0, width, .13, .14, AMBER)
    p.box(0, y+.61, 0, width, .085, .09, OCHRE)
    count = ceil(width/6.8)
    for i in range(count+1):
        p.box((i/count-.5)*(width-.1), y+.61, 0, .105, 1.25, .12, AMBER)


def _ledge(f, x, z, w, d, h, tone=PIER, mat='wall'):
    f.box(x, (h-4.2)/2, z, w, h+4.2, d, tone, mat)


def _edge(f, z, half, y):
    for side in (-1, 1):
        f.box(side*half, (y-5)/2, z, .96, y+5, .99, IRON)
        f.box(side*half, y, z, .71, 3.5, .74, FOAM)
        f.box(side*half, y+1.07, z, .77, .79, .8, ORANGE)
        f.box(side*half, y+2.02, z, 1.05, .62, 1.07, AMBER, 'lamp')


def _cab(f, x, z, width, depth, y, h, color=MARINE):
    f.box(x, y+h/2, z, width, h, depth, color, 'clad')
    f.box(x, y+h+.16, z, width+.83, .32, depth+.82, FOAM)
    for k in (0, 1):
        p = f.at(x, z, k)
        w, d = (width, depth) if not k else (depth, width)
        for sign in (-1, 1):
            p.box(0, y+h*.6, sign*d*.5, w-.6, h*.54, .12, GLASS, 'glass')
            n = ceil(w/3.2)
            for j in range(n+1):
                p.box((j/n-.5)*(w-.65), y+h*.6, sign*(d*.5+.08), .12, h*.57, .16, IRON)


def _tri(f, a, b, c, tint):
    f.s.face([f.p(*v) for v in (a,b,c)], 'rock', tint)


def _quad(f, a, b, c, d, tint):
    _tri(f, a,b,c, tint)
    _tri(f, a,c,d, tint)


def _stack(f, x, z, r, h, rng, depth=1., sides=6):
    """Fractured hexagonal columns, wet at the foot and turf-capped at the top."""
    drift = rng.uniform(-.21, .21)*r
    phase = rng.uniform(0, 1)
    profile = [(-4.7, 1.38, '242c32'), (.23, 1.18, '53605e'),
               (min(4.,h*.14), 1, rng.choice(BASALT)), (h*.68, .92, rng.choice(BASALT)),
               (h-1.25, .83, rng.choice(BASALT)), (h, .77, rng.choice(MOSS))]
    if sides == 6:
        # The smaller interlocking prisms need one continuous shaft.
        del profile[3]
    ring = []
    for y, scale, color in profile:
        previous, ring = ring, []
        for i in range(sides):
            t = tau*i/sides+phase
            size = scale*r*rng.uniform(.95, 1.05)
            tilt = min(r*.18,h*.033)*sin(t+phase) if y > h*.8 else 0.
            ring.append((x+size*cos(t)+drift*y/h, y+tilt, z+size*depth*sin(t)))
        if previous:
            for i in range(sides):
                _quad(f, previous[i-1], ring[i-1], ring[i], previous[i], color)
    for i in range(sides):
        _tri(f, (x+drift, h+.15, z), ring[i], ring[i-1], color)


def _shelves(q, points):
    """Shallow, wave-cut aprons gather the outcrops into headlands.
    Alternate dark wet scree and a higher seam, leaving the channels open.
    """
    for x,z,w,d,h in points:
        toe, rim = [], []
        for i in range(9):
            a = tau*i/9 + x*.27
            r = .93 + .08*cos(5*a+z) + .09*sin(3*a+x)
            dx,dz = w*r*cos(a),d*r*sin(a)
            toe.append((x+dx,TIDE-1.2,z+dz))
            k = .66+.1*sin(a*4+z*.43)
            rim.append((x+k*dx,h*(.49+.26*cos(3*a-z)),z+k*dz))
        for i in range(9):
            _quad(q, toe[i-1],rim[i-1],rim[i],toe[i], '344043')
            _tri(q, (x,h,z),rim[i],rim[i-1], '62655b' if i%3 else '535e5b')


def _cave(f, rng, length, span, gap, roof, height, *, cut=False, blowhole=False):
    """Join two rock faces around an open vault. Only the outside has columns.
    The same faceted skin bounds every mouth, valley and flare for collision.
    """
    steps = ceil(length/9)
    left = []
    for i in range(steps+1):
        t = i/steps
        z = (t-.5)*length
        r = gap*(1+.21*abs(2*t-1)**3+rng.uniform(-.04, .04))
        shift = sin(t*tau)*(.33 if cut else .98)
        edge = span*(.91+.08*sin(t*7)+rng.uniform(-.04,.04))
        ceiling = roof + rng.uniform(-.65, .65)
        section = [(-edge, -4.8), (-r*1.18, -4.8), (-r, .35*ceiling),
                   (-.87*r, .71*ceiling), (-.52*r, .91*ceiling), (0., ceiling)]
        section.extend([(-x,y) for x,y in section[-2::-1]])
        row = []
        for j, (x,y) in enumerate(section):
            # A broad saddle continues over the aperture. Keep fine
            # fracture detail on the basalt rather than on the turf.
            relief = (.86+.079*cos(.033*z+.054*x+.1*length)
                      +.026*sin(.064*x-.058*z)-.10*(x/span)**2)
            cap = height if cut else max(ceiling+4, height*(relief+rng.uniform(-.012,.012)))
            # Offset the foot and the eave independently at each portal.
            # Fractures bend the mouth without changing the usable aperture.
            toe = rim = z
            if not cut and i in (0, steps):
                outward = -1 if not i else 1
                toe += outward*(1.6*cos(.9*j+.4*height)+1.9*sin(.24*x+.37*length))
                rim += outward*(2.7*sin(.91*j+.18*length)+1.1*cos(.27*x+.18*height))
            row.append(((x+shift,y,toe), (x+shift,cap,rim)))
        if left:
            for j in range(1, len(row)):
                a,b = left[j-1]
                c,d = left[j]
                e,g = row[j-1]
                h,k = row[j]
                inner, upper = rng.choice(BASALT), rng.choice(MOSS)
                wash = .45+.33*sin(.054*z+.011*length)+.21*cos(.118*c[0])
                sod = lerp(rgb('526047'), rgb('777e4d'), wash)
                upper = lerp(sod, rgb(upper), .29)
                # The blowhole replaces three ceiling strips with a lined
                # shaft. All four interior faces of the well are solid.
                if blowhole and 3 <= i <= 5 and j in (5,6):
                    if i == 3:
                        _quad(f,a,c,d,b,inner)
                    if i == 5:
                        _quad(f,e,g,k,h,inner)
                    if j == 5:
                        _quad(f,a,b,g,e,inner)
                    else:
                        _quad(f,c,h,k,d,inner)
                else:
                    _quad(f,a,c,h,e,inner)
                    _quad(f,b,g,k,d,upper)
            (a,b), (c,d) = left[0], left[-1]
            (e,g), (h,k) = row[0], row[-1]
            _quad(f, a,e,g,b, rng.choice(BASALT))
            _quad(f, c,d,k,h, rng.choice(BASALT))
        if not i or i == steps:
            for j in range(1,len(row)):
                a,b = row[j-1]
                c,d = row[j]
                _quad(f, *( (a,b,d,c) if not i else (a,c,d,b) ), rng.choice(BASALT))
        if not cut and i in (2, steps-2):
            # Warm fixtures set into the roof show tunnel depth at dusk.
            f.box(shift, ceiling-.32, z, gap*.79, 1.11, 1.41, AMBER, 'lamp')
        left = row
    for sign in (-1, 1):
        for i in range(ceil(length/9.5)):
            z = -length/2+4+i*9.5
            h = height*(.42+.38*sin(tau*i/21+sign)**2+rng.uniform(-.12,.16))
            _stack(f, sign*(span+rng.uniform(-2.7,2.7)), z, rng.uniform(3.6,5.3), h, rng)
        if not cut:
            for i in range(5):
                z = rng.uniform(-.46,.46)*length
                _stack(f, sign*(span+7+i*.68), z, rng.uniform(3.1,4.4), height*rng.uniform(.12,.46)+6, rng)
        _edge(f, sign*(length/2+1.84), gap*.885, 1.7)


def _roads(q, rng):
    for x in (-200,200):
        f = q.at(x, 0)
        _ledge(f, 0, 789, 32, 378, 0, '969082', 'asphalt')
        for sign in (-1,1):
            _ledge(f, sign*29, 908, 26, 132, -.025, ALLOY)
            for z in (619,655,805,831):
                f.box(sign*15.61, .55, z, .62, 2, 1.02, FOAM)
                f.box(sign*15.61, 1.13, z, .71, .47, 1.07, ORANGE)
            _rail(f, sign*15.6, 640, 36, 0, 1)
    # Road tunnel inside the lower face. Its roof carries the semaphore.
    f = q.at(-200,734)
    _cave(f, rng, 92, 39, 15.6, 16.3, 33.5, cut=True)
    for z in (-45,-22,0,22,45):
        for x in (-12.9,12.9):
            f.box(x, 6.46, z, 1., 12.92, 1.26, LIME)
            f.box(x, 3, z, 1.15, 1, 1.33, ORANGE)
            f.box(x*.922, 9, z, 1.45, .35, .74, AMBER, 'lamp', False)
        f.box(0, 13.86, z, 26.8, 1.48, 1.48, IRON)
        f.box(0, 13.34, z, 19., .57, 1.62, AMBER)
    f.box(0, 34.1, 0, 81, 1.5, 30, ALLOY, 'wall')
    for z in (-14,14):
        _rail(f, 0,z,79,34.85)
    for x in (-27,-11,0,16,29):
        for sign in (-1,1):
            f.box(x, 40.1, 9*sign, 1.5, 12, 1.52, ORANGE)
            f.beam((x, 41, 9*sign), (x, 46.4, 3*sign), .71, LIME)
        f.box(x, 46.62, 0, 1.7, 1.33, 20, ORANGE)
    for z in (-9,9):
        f.box(0, 47.46, z, 64, 1.12, 2.4, IRON)
    for sign in (-1,1):
        f.sign(0, 15.4, sign*46.2, 'BASALT CUT', 1.54, sign)
    _cab(f, 4, 23, 13, 9, 33.5, 6)

    # Two canted orange ribs carry a cliff walk. The upper gallery remains open.
    f = q.at(200,750)
    f.box(0, 16.25, 0, 133, 1.96, 34, LIME, 'wall')
    for sign in (-1,1):
        for x in (-57,-25,25,57):
            f.box(x, 6.5, 13*sign, 4.8, 21, 5.5, SLATE, 'wall')
            f.box(x, 14.5, 13*sign, 9, 2.6, 6.5, LIME)
        f.box(0, 16.1, 16.85*sign, 133.4, 2.2, 1.11, AMBER)
        _rail(f, 0,15.9*sign,129,17.23)
        arc = []
        for i in range(25):
            t = pi*i/24
            p = (57*cos(t), 16+38*sin(t), sign*(16.2-6.8*sin(t)))
            if i:
                f.beam(arc[-1], p, 2.3, ORANGE, depth=2.9)
            if i%2 == 0 and 0 < i < 24:
                f.beam(p, (p[0],17.1,sign*15), .38, FOAM)
            arc.append(p)
        f.box(0, 16.1, sign*17.44, 19.3, 2.13, .13, NAVY, solid=False)
        f.sign(0, 16.14, sign*17.60, 'STORM ARCH', 1.82, sign)
        for side in (-1,1):
            f.box(side*11, 16.1, sign*17.48, 2.32, .82, .21, AMBER, 'lamp', False)
        f.box(sign*8, 15.21, 0, .3, .24, 32.8, AMBER, 'lamp', False)
    for x in (-32,0,32):
        for sign in (-1,1):
            f.box(x, 23.2, 10.7*sign, .73, 12.8, .92, NAVY)
            f.beam((x,25.5,10.7*sign), (x,29,6*sign), .45, AMBER)
        f.box(x, 29.7, 0, 1.35, 1.3, 23.4, AMBER)
    for i in (6,9,12,15,18):
        x,y,z = arc[i]
        f.box(x,y,0,1.47,1.63,z*2,AMBER)
    for sign in (-1,1):
        x = sign*69
        _ledge(f,x,0,22,47,17.1,PIER)
        f.box(x,2.6,0,22.16,.61,47.15,LIME,solid=False)
        for side in (-1,1):
            for dx in (-7.5,7.5):
                f.box(x+dx,1.73,23.9*side,1.04,10.5,1.08,NAVY)
                band = [(x+dx+u,y,24.46*side) for u,y in
                        ((-.51,5.8),(.51,5.8),(.51,6.89),(-.51,6.89))]
                f.s.face([f.p(*v) for v in band[::side]], 'paint', AMBER, False)
        _cab(f,x,sign*14,13,10,17.1,6.2)
        _edge(f,sign*19,21,2.3)


def _trestle(f, width, depth, y, stations, tone):
    """A high viaduct with a through line beneath and a cross lane between piers."""
    f.box(0,y-1,0,width,2,depth,LIME,'wall')
    for sign in (-1,1):
        z = (depth*.5-1.3)*sign
        f.box(0,y-1.8,z,width,3,1.64,tone)
        _rail(f,0,z,width-.3,y)
        for i,x in enumerate(stations):
            f.box(x,y*.5-2,z,2.4,y+4,2.7,PIER,'wall')
            f.box(x,y-3,z,6.3,2.3,3.9,tone)
            f.box(x,2.7,z,2.56,1.4,2.84,FOAM)
            f.beam((x,y*.45,z),(x+(-1 if i%2 else 1)*5.5,y-2,z),1.13,tone)
        f.stripe(0,sign*6, width-.4,.23,IRON,y+.023)
    for x in stations:
        f.box(x,y-2,0,1.7,2.1,depth,IRON)
    # The ends of the old transfer line still carry trolley buffers,
    # caution stripes and beacons high enough to pick up on approach.
    for side in (-1,1):
        x = side*(width*.5-2.2)
        f.box(x,y+1.5,0,1.46,1.18,17.4,ORANGE)
        for z in (-7.7,7.7):
            f.box(x,y+1.66,z,1.77,3.43,1.8,IRON)
            f.box(x,y+3.72,z,1.18,.75,1.24,AMBER,'lamp')
        for j in range(-3,4):
            f.stripe(x-side*2.8,j*2.3,3.23,1.16,AMBER,y+.039)


def _pier(f, width, depth, y, tint, mat='wall'):
    _ledge(f,0,0,width,depth,y,tint,mat)
    for sign in (-1,1):
        f.box(0,y-.32,sign*depth/2,width+.07,.65,.42,IRON)
        for i in (0,1,3,4):
            x = (i-2)*width*.215
            f.box(x,y-1.1,sign*(depth/2+.37),.65,4.3,.84,NAVY)
            f.box(x,y+.86,sign*(depth/2+.37),.68,.44,.88,AMBER)


def _west(q,rng):
    # The head of the cove is swept clean by the swell. Two entrances in
    # the same formation have quite different widths and approach angles.
    _cave(q.at(-477,706),rng,112,32,8.6,10.5,52)
    _cave(q.at(-386,697),rng,108,29,5.7,15.7,39)
    for x,z,r,h in ((-519,674,10,44),(-433,713,9,62),(-335,657,13,45),(-318,679,8,26),
                    (-339,698,9,52),(-321,727,15,23),(-415,750,8,32),(-519,745,9,28)):
        _stack(q,x,z,r,h,rng,1.37,8)
    _shelves(q, ((-516,695,20,53,2.7),(-432,706,24,58,3.7),
                 (-328,675,28,52,1.9),(-335,731,34,39,3.8)))
    # Cliff road carried over water. The narrow pedestrian gallery rises
    # from the last rock column to a lookout above the two sea caves.
    f=q.at(-417,817)
    _trestle(f,224,24,17.5,(-103,-61,-29,6,51,99),MARINE)
    for x in (-108,108):
        for sign in (-1,1):
            _ledge(f,x,sign*12,12,7,17.45)
    for i in range(9):
        f.stripe(i*21-84,0,11,.19,FOAM,17.53)
    f=q.at(-433,713)
    f.box(0,62.6,0,20,2.5,22,LIME,'wall')
    _cab(f,0,0,11,11,63.85,6.9,ORANGE)
    for sign in (-1,1):
        _rail(f,0,sign*10.4,19,63.85)
        f.beam((0,63,5*sign),(-44,54,5*sign),.47,AMBER)
    f.box(-44,35,0,9.2,37,9.2,PIER,'wall')
    f.box(-44,53.37,0,13.5,1.1,11.8,LIME)
    f.beam((0,62.7,0),(-44,53.7,0),9.8,SLATE,depth=.94)
    f.tube((0,70,0),(0,83,0),.39,FOAM,8,.24)
    f.box(0,80,0,6.3,.36,.36,ORANGE)

    # Open rescue boathouse. The recovered boat stays to port of the slip.
    f=q.at(-467,906)
    for side in (-1,1):
        f.box(side*18,-1.6,0,17,5,70,PIER,'wall')
        f.box(side*9.5,.94,0,.54,.44,70,AMBER)
        for z in range(-32,33,16):
            f.box(12*side,6.4,z,.8,12,.84,ORANGE)
            f.box(12*side,1.8,z,1.37,2.3,1.42,FOAM)
            f.beam((12*side,8,z),(7*side,12,z),.57,ORANGE)
            f.beam((13*side,12,z),(0,16,z),.73,LIME)
            if side>0:
                f.box(0,11.64,z,25,.91,1.25,MARINE)
        f.beam((13*side,12.56,0),(0,16.56,0),64.8,LIME,'clad',.51)
    f.sign(0,11.64,-32.71,'LIFEBOAT',.84,-1)
    _cab(f,20,0,10,27,.9,6,ORANGE)
    f.box(-18,2.2,-3,6.1,2.7,18,ORANGE)
    f.box(-18,3.64,-3,6.38,.49,18.3,IRON)
    _cab(f,-18,0,4.45,7,3.88,2.9,LIME)
    f.tube((-18,7,0),(-18,11,0),.17,IRON,6)
    f.box(-18,9,0,3.12,.29,.32,ORANGE)
    # A separate slip with a mobile hoist and two rails for the trolley.
    f=q.at(-354,915)
    _pier(f,91,57,.36,PIER)
    for side in (-1,1):
        f.box(0,.45,side*12,85,.19,.81,IRON)
        for x in (-34,-18,0,18,34):
            f.box(x,1.49,12*side,5.2,2.3,2.7,AMBER)
            f.beam((x,2,12*side),(x+3,12.4,9*side),1.4,ORANGE)
            if side == 1:
                f.box(x+3,12.3,0,2.1,1.6,21,AMBER)
        f.box(0,13.4,side*7,77,1.03,1.26,SLATE)
    f.box(0,12.9,0,13,1.15,6,IRON)
    _cab(f,23,-20,.9*18,11,.36,8)
    _rail(f,0,26,83,.36)


def _plant(f, tide):
    """Deck between the intake flumes. Service pipes loop over the upper line."""
    color = MARINE if tide else ORANGE
    _pier(f,90,56,.11,PIER)
    f.box(0,10.28,0,78,1.62,43,LIME,'wall')
    for sign in (-1,1):
        for x in (-34,-12,12,34):
            f.box(x,4.88,sign*13,1.7,10,1.67,IRON)
            f.beam((x,5,sign*13),(x,9.6,sign*8),.77,color)
            f.box(x,2.4,sign*13,1.83,.64,1.8,FOAM)
        _rail(f,0,sign*20,76,11.09)
        f.box(0,9.59,sign*18,78,1.36,.78,color)
        for i in range(3):
            x = sign*(19+i*7)
            f.tube((x,10.4,11),(x,20+i*.37,11),2.66,color,10)
            f.tube((x,17,11),(x,17.73,11),2.78,LIME,10)
    for x in (-29,-13,0,13,29):
        for sign in (-1,1):
            f.tube((x,11,sign*9),(x,21.7,sign*9),.71,color,8)
            f.tube((x,20.4,sign*9),(x,21,sign*9),.84,AMBER,8)
        f.tube((x,21.71,-9.5),(x,21.71,9.5),.76,color,8)
    _cab(f,0,-15,17,7,11.09,5.3,LIME)
    if tide:
        # Paired surge wheels mark the intake side.
        for x in (-24,24):
            f.tube((x,5.1,-27),(x,5.1,-22),1.,IRON,8)
            for i in range(10):
                a=tau*i/10
                f.beam((x,5.1,-24),(x+3.9*cos(a),5.1+3.9*sin(a),-24),.41,AMBER)


def _signal(f, remote=False):
    """Landing deck over a pair of raised laboratories with a clear atrium."""
    tint = MARINE if remote else ORANGE
    _pier(f,70,64,.34,PIER)
    f.box(0,13.6,0,60,1.85,56,LIME,'wall')
    f.box(0,26.7,0,54,1.56,49,LIME,'wall')
    for side in (-1,1):
        for x in (-25,25):
            f.box(x,6.5,side*21,3.5,13,3.5,SLATE)
            f.beam((x,6,side*21),(x*.57,13.2,side*21),1.85,tint)
        _cab(f,0,side*16,52,12,14.49,11.5,tint)
        _rail(f,0,side*23,52,27.48)
        f.box(0,13.6,side*28,61,1,.48,tint)
    f.tube((0,27.3,0),(0,27.6,0),19,SLATE,20)
    for i in range(20):
        a, b = tau*i/20, tau*(i+1)/20
        f.beam((14*cos(a),27.66,14*sin(a)),(14*cos(b),27.66,14*sin(b)),.65,AMBER,depth=.12)
    for x in (-4,4):
        f.stripe(x,0,1.5,13,FOAM,27.72)
    f.stripe(0,0,8,1.5,FOAM,27.73)


def _sound(q,rng):
    _plant(q.at(-90,663,1),True)
    _plant(q.at(85,665),False)
    _signal(q.at(-84,898))
    _cave(q.at(90,902,3),rng,62,24,6.7,15.5,39)
    f=q.at(0,780)
    f.box(0,16.7,0,184,2.14,34,LIME,'wall')
    for sign in (-1,1):
        z=sign*15.5
        _rail(f,0,z,181,17.77)
        f.box(0,16.2,z,185,1.31,2.84,MARINE)
        for x in (-84,-54,54,84):
            f.tube((x,-4,z),(x,16,z),2.41,PIER,9,2.24,'wall')
            f.tube((x,1,z),(x,3,z),2.56,AMBER,9)
        for x in (-54,54):
            f.beam((x,16,z),(x,47,z*.59),2.27,FOAM)
            for dx in (25,44,-26):
                f.beam((x,45,z*.63),(x-dx*(1 if x>0 else -1),17,z),.31,IRON)
        for x in (-62,-31,0,31,62):
            f.box(x,23.5,sign*7,1.23,12.6,1.26,MARINE)
            f.beam((x,25,sign*7),(x,29,sign*4),.66,AMBER)
        f.box(0,29,sign*7,137,1.08,.91,FOAM)
        f.sign(0,16.7,sign*17.12,'DEEP SOUND',1.38,sign)
    for x in (-62,-31,0,31,62):
        f.box(x,29.2,0,1.42,1.1,15.3,AMBER)
    for x in (-54,54):
        f.box(x,47,0,3.71,2.1,20.7,ORANGE)
        f.box(x,48.19,0,2.66,.35,2.65,FOAM,'lamp',False)


def _dome(f):
    """Two open shell halves. Girders mark a clear overhead tracking slot."""
    radius = 31
    for sign in (-1,1):
        # A revolving shutter leaves a 12 m clear slot down the meridian.
        for i in range(10):
            rings = []
            for step in (i,i+1):
                t = step*.1
                x = sign*(6.4+24.1*sin(t*pi*.5))
                r = (radius**2-x*x)**.5
                rings.append([(x, 40+r*sin(j*pi/24), r*cos(j*pi/24)) for j in range(25)])
            a,b = rings
            for j in range(24):
                pts = (a[j],a[j+1],b[j+1],b[j])
                # Radius points towards the sky on both halves.
                if sign > 0:
                    pts=pts[::-1]
                color = ('aeb6a6','c3c4af','c1c6bc','a8b4ab')[i%4]
                if j%6 == 0:
                    color='83938f'
                world = [f.p(*p) for p in pts]
                for ids in ((0,1,2),(0,2,3)):
                    tri = [world[k] for k in ids]
                    f.s.face(tri,'clad',color)
                    f.s.face(tri[::-1],'clad',SLATE,False)
            if i in (0,4,8):
                for j in range(24):
                    f.beam(a[j],a[j+1],.74,AMBER if not i else IRON)
        for x in (sign*19,):
            f.box(x,39.97,0,22,1.2,43,IRON)
        for j in (-1,1):
            f.box(sign*6.8,50.8,j*24,1.3,22.1,1.43,ORANGE)
    for z in (-12,12):
        f.box(0,62.7,z,19,1.27,1.5,AMBER)
        for x in (-8,8):
            f.beam((x,63,z),(x,67,z*.72),1.2,IRON)


def _observatory(q,rng):
    f=q.at(390,750)
    _pier(f,92,83,.84,SLATE)
    for sign in (-1,1):
        for x in (-26,-14,14,26):
            f.box(x,6.8,sign*24,3.35,14,3.35,PIER,'wall')
            f.beam((x,8.2,sign*24),(x*.7,13.7,sign*24),1.33,AMBER)
            f.box(x,3.6,sign*24,3.5,1.1,3.5,LIME)
        _cab(f,sign*27,0,13,48,14.82,12.8,MARINE)
    for y in (14,28):
        f.tube((0,y-1,0),(0,y+1,0),36,LIME,24)
        f.tube((0,y-.5,0),(0,y+.36,0),36.23,ORANGE,24)
    f.tube((0,28.85,0),(0,40.4,0),31.06,PIER,24,None,'wall')
    f.tube((0,32,0),(0,37,0),31.43,GLASS,24,None,'glass')
    for i in range(24):
        a=tau*i/24
        f.box(31.46*cos(a),34,31.46*sin(a),.64,10.42,.62,IRON)
    for y in (30,38):
        f.tube((0,y,0),(0,y+.83,0),32.53,AMBER,24)
    _dome(f)
    for side in (-1,1):
        f.sign(0,14,side*36.39,'HEADLAND OBSERVATORY',1.06,side)
    # Tide stair joins the north instrument deck by a steep series of landings.
    t=q.at(416,650)
    _trestle(t,174,25,16,(-78,-52,-16,17,43,78),AMBER)
    for sign in (-1,1):
        stair=t.at(78*sign,12.5,1)
        _ledge(stair,28,0,12,17,1.)
        for i in range(24):
            x=.5+i*.94
            h=15.87-.62*i
            stair.box(x,h-.35,0,1.,.7,11,PIER,'wall')
            if i%5==0:
                stair.box(x,h/2-2,0,.61,h+3.1,8,IRON)
        for z in (-5,5):
            stair.beam((0,17,z),(22,2.6,z),.23,AMBER)
            stair.beam((0,14.81,z),(22,.5,z),.94,MARINE)
    _cab(t,55,0,27,16,15.94,7.21,MARINE)
    _cave(q.at(371,883),rng,91,32,6.5,16,67,blowhole=True)
    _cave(q.at(474,898),rng,80,25,6.8,20.6,44)
    for x,z,r,h in ((304,907,14,33),(322,880,9,57),(418,892,10,81),
                    (436,869,8,38),(520,892,8,36),(308,948,13,14)):
        _stack(q,x,z,r,h,rng,1.2,8)
    _shelves(q, ((320,916,32,50,2.1),(423,886,28,49,3.7),(516,900,20,47,1.7)))
    _cab(q,418,892,13,12,80,7,ORANGE)
    q.tube((418,87,892),(418,106,892),.72,FOAM,7,.36)


def _outpost(q,rng):
    # Twin coastal inlets lead to a raised rail crossing behind the cliff.
    for x,z,length,span,gap,roof,height in (
            (661,717,123,28,8,13.7,49), (744,720,104,26,5.2,18,85),
            (905,699,103,21,7.8,13.7,31)):
        _cave(q.at(x,z),rng,length,span,gap,roof,height)
    _cave(q.at(712,906,3),rng,122,33,7.2,14.1,64)
    _trestle(q.at(789,820),316,31,27,(-141,-103,-70,-39,-9,57,93,142),ORANGE)
    # Transfer frame over the raised road. Both levels are clear.
    f=q.at(804,820)
    for sign in (-1,1):
        f.box(9*sign,35.9,0,2.1,18.2,30.6,IRON)
        for z in (-12,0,12):
            f.beam((9*sign,39,z),(4.5*sign,44.4,z),1.68,LIME)
            if sign==1:
                f.box(0,44.3,z,20.8,2,2,AMBER)
    # A second cable hut and narrow handling trench above a clear channel.
    f=q.at(831,709)
    _pier(f,51,111,.19,PIER)
    f.box(0,15,0,47,2,93,LIME,'wall')
    for sign in (-1,1):
        for z in (-42,-24,0,24,42):
            f.box(sign*16,7,z,2.8,15,3.1,SLATE)
            f.beam((sign*16,8,z),(sign*8,14,z),1.23,AMBER)
        _cab(f,0,sign*28,44,29,16,15,ORANGE)
        _rail(f,sign*22,0,24,16,1)
        f.box(sign*19,32,0,2.1,2.4,47,MARINE)
    f.box(0,32.6,0,42,1.1,3,AMBER)
    for x,z,r,h in ((619,742,6,32),(701,728,9,76),(706,698,7,42),
                    (773,709,7,97),(786,692,6,123),(950,648,13,56),
                    (959,701,9,38),(949,748,9,89),(966,724,6,52),
                    (634,855,8,37),(677,954,10,29),(757,957,9,71),
                    (804,940,12,61),(941,935,12,45),(961,961,7,19)):
        _stack(q,x,z,r,h,rng,1.26,8)
    _shelves(q, ((627,729,23,55,2.2),(698,704,29,68,3.5),
                 (780,698,26,62,2.7),(877,701,21,66,1.5),
                 (947,673,28,52,3.8),(947,742,29,38,3.1),
                 (677,945,50,24,2.5),(776,946,57,27,1.9),(946,946,27,26,1.6)))
    # Triangular lattice on a marine landing deck.
    f=q.at(894,906)
    _signal(f,True)
    rings=[]
    for i in range(10):
        ring=[]
        for j in range(3):
            a=tau*j/3+.31
            r=14-1.24*i
            ring.append((r*cos(a),27.5+9*i,r*sin(a)))
        for j in range(3):
            f.beam(ring[j-1],ring[j],.61,LIME)
            if rings:
                f.beam(rings[-1][j],ring[j],1.21,ORANGE if i%3 else LIME)
                f.beam(rings[-1][j],ring[j-1],.37,IRON)
                f.beam(rings[-1][j-1],ring[j],.37,IRON)
        rings.append(ring)
    for y in (56,83,109):
        f.tube((0,y-1.7,0),(0,y,0),11.4 if y<85 else 6.1,FOAM,12)
        f.box(0,y+2,0,16,1.34,1.41,IRON)
        for side in (-1,1):
            f.tube((side*8,y+3,0),(side*8,y+3,2),3.11,MARINE,10,4.5)
    f.tube((0,107,0),(0,137,0),.7,ORANGE,8,.27)
    f.tube((0,136,0),(0,138,0),.78,FOAM,8,None,'lamp')
    f.sign(0,13.5,28.33,'OUTSTATION',1.35)


def build(q, seed):
    rng = Random(seed+123)
    _roads(q,rng)
    _west(q,rng)
    _sound(q,rng)
    _observatory(q,rng)
    _outpost(q,rng)
