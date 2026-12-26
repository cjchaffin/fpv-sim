"""Southwest switchyard. Coordinates are metres in the common Northbank frame.

The steelwork, electrical islands and openings are fixed. Seeded detail is
confined to paint, missing pickets and weeds at the foot of equipment.
"""
from math import cos, pi, sin, tau
from random import Random

from mesh import X, Y, Z, add, cross, length, lerp, mul, norm, sub
from works import CHALK, CREAM, DARK, OXIDE, SAFETY, STEEL
from botany import _mound


COAL = '252d30'
SLATE = '445c60'
ZINC = 'bbcac9'
RUST = '954c34'
BRASS = 'd99b4f'
SCARLET = 'de4b29'
SHELL = '85a499'
CELADON = 'a5ddca'
COCOA = '975643'
SIDES = (-1, 1)


def build(site, seed):
    """Build the station around the three resident groves and add its routes."""
    rng = Random(seed ^ 0x53574954)
    _fence(site, rng)
    _entrance(site)
    _tower(site)
    _portal(site, (-145,0,108), Z, (0,20), 16.7)
    _feed(site)
    _portal(site, (-143,0,113.7), X, (0,13,25,38), 11.4)
    _portal(site, (-143,0,151), X, (0,13,25,38), 8.7)
    for number, x in enumerate((-136,-112),1):
        _transformer(site, x, 143.1, number)
        _breakers(site, x, number)
    _reclamation(site,rng)
    _lines(site)


def _warning(s, at, face, h):
    """Double-border enamel warning triangle with an inset lightning bolt."""
    right = cross(Y, face)
    def point(x,y,depth):
        return add(at,add(mul(face,depth),add(mul(right,x*h),mul(Y,h*y))))
    def triangle(size, depth, color):
        s.face([point(-.57*size,-.45*size,depth),point(.57*size,-.45*size,depth),
                point(0,.55*size,depth)],'paint',color,False)
    triangle(1.,0.,COAL)
    triangle(.86,.006,'ffcc36')
    for a,b,c in [((-.14,-.09),(.024,-.09),(.065,.25)),
                  ((-.14,-.09),(.158,-.03),(.035,.052)),
                  ((-.052,-.33),(.158,-.03),(.032,-.03))]:
        s.face([point(*q,.013) for q in (a,b,c)],'paint',COAL,False)


def _porcelain(s, a, b, radius, count, color=CELADON):
    """A continuous ribbed profile. Each shed has a skirt and a shallow top."""
    start, end = lerp(a,b,.061), lerp(a,b,.939)
    s.tube(a,start,radius*.67,'iron',SLATE,True,9)
    s.tube(end,b,radius*.69,'iron',ZINC,True,9)
    for i in range(count):
        p = lerp(start,end,i/count)
        r = radius*.49
        # The glaze is on the shared glass finish. The metal terminal hides
        # the two uncapped ends, so there are no internal triangles per rib.
        for fraction, scale in ((.33,.49),(.49,1.),(1.,.49)):
            q = lerp(start,end,(i+fraction)/count)
            s.tube(p,q,r,'glass',color,True,9,radius*scale,caps=False)
            p, r = q, radius*scale


def _jumper(s,a,b,sag,radius=.075,spans=8,markers=False):
    """Extrude a continuous cable along a parabola through both terminals."""
    chord = sub(b,a)
    side = norm(cross(chord,Y))
    prior = None
    distance = 0.
    for i in range(spans+1):
        t = i/spans
        q = add(lerp(a,b,t), (0,-4.*t*(1.-t)*sag,0))
        normal = cross(norm(add(chord,(0,-4.*sag*(1.-2.*t),0))),side)
        ring = [add(mul(side,cos(j*tau/8)),mul(normal,sin(j*tau/8))) for j in range(8)]
        points = [add(q,mul(d,radius)) for d in ring]
        if prior is not None:
            p, last, rim = prior
            end = distance + length(sub(q,p))
            for j in range(8):
                k = (j+1)%8
                left, right = j*radius*tau/8, (j+1)*radius*tau/8
                s.face((rim[j],rim[k],points[k],points[j]),'iron',COAL,True,
                       ((left,distance),(right,distance),(right,end),(left,end)),
                       (last[j],last[k],ring[k],ring[j]))
            distance = end
        prior = q, ring, points
        if markers and i%3==2:
            # Two-tone aluminium warning spheres crimped onto the long spans.
            r = .42 if i%2 else .35
            for j in range(6):
                u, v = j*pi/6., (j+1)*pi/6.
                s.tube(add(q,(0,-r*cos(u),0)), add(q,(0,-r*cos(v),0)),
                       max(.017,r*sin(u)), 'paint', SCARLET if j<3 else CHALK, True,9,
                       max(.017,r*sin(v)),caps=j in (0,5))


def _fence(s,rng):
    # An interrupted palisade follows the old concrete cable trench. The
    # gap at the west end of the cross road is offset towards the pylon.
    runs = [
        ((-145,0,107), X, 16.7), ((-119.7,0,107), X,16.7),
        ((-145,0,156), X, 16.7), ((-119.7,0,156), X,16.7),
        ((-103,0,107), Z,21.7), ((-103,0,137.3), Z,18.7),
        ((-145,0,107), Z,6.7), ((-145,0,122.3), Z,11.2), ((-145,0,142.), Z,14.)
    ]
    posts = set()
    for base, u, width in runs:
        def at(t,h):
            return add(base,add(mul(u,t),mul(Y,h)))
        sections = round(width/3.44)
        for i in range(sections+1):
            p = at(i*width/sections,0.)
            if p in posts:
                continue
            posts.add(p)
            s.box(add(p,(0,1.35,0)),(.162,2.7,.162),'iron',SLATE)
            s.box(add(p,(0,.27,0)),(.35,.54,.35),'wall',CREAM)
        for y in (.62, 2.17):
            s.beam(at(0.,y),at(width,y),.058,.087,'iron',SLATE)
        s.beam(at(0.,.169),at(width,.169),.32,.338,'wall','c6c2a8')
        count = sections*10
        for i in range(count):
            if rng.random() < .071:
                continue
            t = width*(i+.5)/count
            s.beam(at(t,.33),at(t,2.53+rng.uniform(-.034,.034)),.046,.062,'iron',
                   rng.choice((SLATE,SLATE,STEEL,RUST)))
        # Clinging weeds are decorative. Nothing grows in the gate thresholds.
        for i in range(22):
            q = add(at(rng.uniform(.27,width-.27),0),mul(cross(u,Y),rng.uniform(.22,.6)))
            _mound(s,rng,q[0],q[2],rng.uniform(.14,.58),rng.random()<.34,i%5==0)
    # One collapsed fence bay at the overgrown edge leaves a diagonal exit.
    for y in (.23,.62,2.17):
        s.beam((-145,y,133.5),(-146.73,y*.52,135.8),.088,.107,'iron',RUST)
    for i in range(1,9):
        t = i/8
        p = (-145.-t*1.73,0.,133.5+t*2.3)
        s.beam(add(p,(0,.18*(1.-.48*t),0)),add(p,(0,2.48*(1.-.48*t),0)),
               .062,.066,'iron',STEEL if i%3 else RUST)
    s.box((-146.73,.644,135.8),(.127,1.288,.124),'iron',SLATE)
    for x,z,u in [(-145,118,Z),(-103,133,Z),(-124,156,X)]:
        for d in SIDES:
            p = add((x,0,z),mul(u,d*4.3))
            s.box(add(p,(0,1.82,0)),(.58,3.64,.58),'wall',CREAM)
            s.box(add(p,(0,3.69,0)),(.66,.12,.66),'paint',SAFETY)
            for h in (1.31,2.18):
                s.box(add(p,(0,h,0)),(.61,.27,.61),'paint',COAL)
    for x,z in [(-102.927,139.2),(-145.09,124.85)]:
        s.box((x,1.47,z),(.194,1.64,1.72),'iron',ZINC)
    _warning(s,(-102.81,1.47,139.2),X,1.26)
    _warning(s,(-145.21,1.42,124.85),mul(X,-1),1.26)


def _entrance(s):
    # The pair of ochre and graphite gate piers frame the lower truss,
    # distant transformers and the open central escape over the south gate.
    for d in SIDES:
        x = -124+d*4.35
        s.box((x,.43,106.97),(1.33,.86,1.65),'wall',CREAM)
        s.box((x,2.64,106.97),(.86,4.88,1.12),'iron',COAL)
        s.box((x,2.84,106.36),(.94,4.72,.15),'paint',SAFETY)
        s.box((x,2.84,107.59),(.94,4.72,.15),'paint',SAFETY)
        for j in range(5):
            y = 1.14+j*.758
            for z in (106.267,107.68):
                stripes = [(x-.47,y-.23*d-.145,z),(x+.47,y+.23*d-.145,z),
                           (x+.47,y+.23*d+.145,z),(x-.47,y-.23*d+.145,z)]
                s.face(stripes if z>107 else stripes[::-1],'paint',COAL,False)
        s.box((x,5.64,106.97),(1.32,1.41,1.35),'iron',SLATE)
        _warning(s,(x,5.69,106.27),mul(Z,-1),1.05)
        s.box((x,6.4,106.97),(1.46,.21,1.41),'iron',STEEL)
        s.tube((x,6.48,106.97),(x,6.72,106.97),.226,'iron',DARK,True,10)
        s.tube((x,6.72,106.97),(x,7.01,106.97),.18,'glass',SCARLET,True,10,.14)
        # Sliding leaves on the inside of the two fence returns.
        mid = x+d*2.4
        s.box((mid,.72,107.63),(4.1,.6,.086),'red',SLATE)
        for h in (.34,2.75):
            s.box((mid,h,107.66),(4.25,.139,.137),'iron',STEEL)
        for i in range(11):
            s.box((mid-2.08+i*.416,1.53,107.66),(.068,2.42,.068),'iron',STEEL)
        s.beam((mid-d*2.1,.42,107.73),(mid+d*2.1,2.68,107.73),.081,.098,'iron',RUST)
        # Weathered lane markers continue into the yard.
        for z in range(103,155,5):
            if z not in (118,133):
                s.box((-124+d*3.12,.012,z),(.147,.011,3.08),'paint',SAFETY,False)
    s.box((-124,5.66,106.97),(7.85,1.43,.89),'iron',SLATE)
    for z in (106.51,107.43):
        s.box((-124,5.66,z),(7.71,1.18,.043),'paint','263f45')
        for y in (5.07,6.25):
            s.box((-124,y,z),(7.79,.065,.075),'paint',SAFETY)
    s.label((-124,5.72,106.46),'SWITCHYARD',.896,180,'ffedb4')
    s.label((-124,5.72,107.48),'WEST   /   33 kV',.72,0,'ffedb4')
    # Old freestanding switchboard and three steel conduits just inside.
    s.box((-115.6,.24,109.36),(5.52,.48,1.57),'wall',CREAM)
    s.box((-115.6,1.66,109.36),(5.11,2.51,1.03),'green',STEEL)
    for i in range(4):
        x = -117.46+i*1.23
        s.box((x,1.71,109.91),(1.17,2.28,.08),'iron',SHELL)
        s.box((x-.46,1.8,109.97),(.066,.34,.11),'iron',COAL)
        s.box((x,2.37,109.969),(.53,.25,.06),'glass',COAL)
        for j in range(5):
            s.box((x,.89+.082*j,109.968),(.86,.04,.066),'iron',DARK)
        if i != 1:
            s.tube((x,2.86,109.41),(x,3.33,109.41),.085,'iron',BRASS,True,7)
        _warning(s,(x,1.82,109.99),Z,.64)


def _tower(s):
    # A four-leg tapered transmission tower. All four faces of the lattice
    # surround a real unobstructed vertical throat, open right down to the turf.
    x, z = -192., 118.
    levels = ((.96,5.2),(7.91,4.28),(13.63,3.27),(19.42,2.42),
              (23.12,1.96),(26.22,1.85),(30.47,2.61),(32.13,2.73))
    def leg(dx,dz,i):
        h,half = levels[i]
        return x+dx*half, h, z+dz*half
    for dx in SIDES:
        for dz in SIDES:
            p = leg(dx,dz,0)
            s.box((p[0],.55,p[2]),(1.52,1.1,1.52),'wall',CREAM)
            s.box((p[0],1.149,p[2]),(.92,.131,.92),'iron',RUST)
            for side in SIDES:
                s.box((p[0]+side*.34,1.23,p[2]),(.149,.18,.74),'iron',SLATE)
            for k in range(1,len(levels)):
                a,b = leg(dx,dz,k-1),leg(dx,dz,k)
                w = .382 if k<3 else .258
                s.beam(a,b,w,.312,'iron',ZINC)
                s.box(b,(w+.15,.5,w+.15),'iron',SCARLET if k%3==1 else STEEL)
                for along in (X,Z):
                    c = leg(0 if along==X else dx,0 if along==Z else dz,k)
                    s.beam(b,c,.176,.214,'iron',SLATE)
                    if k==1:
                        # Haunches above the four lower fly-through openings.
                        s.beam(lerp(a,b,.48),lerp(b,c,.72),.164,.191,'iron',STEEL)
                    else:
                        # Slender Warren diagonals alternate with X-braced bays.
                        s.beam(a,c,.134,.159,'iron',ZINC)
                        if k in (2,3,6):
                            mid = leg(0 if along==X else dx,0 if along==Z else dz,k-1)
                            s.beam(mid,b,.118,.137,'iron',RUST if k==2 else STEEL)
            # Two horn pairs and broken aviation red and white bands.
            a = leg(dx,dz,len(levels)-1)
            b = (x+dx*1.73,36.72,z+dz*3.42)
            for j in range(4):
                s.beam(lerp(a,b,j*.25),lerp(a,b,(j+1)*.25),.21,.226,
                       'paint',SCARLET if j%2 else CHALK)
            s.tube(b,add(b,(0,1.04,0)),.108,'iron',SLATE,True,7,.04)
            s.beam(a,(x+dx*1.73,36.72,z-dz*3.42),.121,.114,'iron',ZINC)
            if dx==1:
                s.beam(b,(x-1.73,36.72,z+dz*3.42),.215,.189,'iron',SCARLET)
    # Two triangular crossarms support the outside phases. The center
    # phase hangs from the shorter and higher cantilever on the east side.
    for axis,side,h,root,tip in [
            (Z,X,26.22,1.85,10.34), (mul(Z,-1),X,26.22,1.85,10.34),
            (X,Z,30.47,2.61,5.92)]:
        def joint(t,y,d):
            return add((x,y,z),add(mul(axis,root+t*(tip-root)),mul(side,d*(1.45-.98*t))))
        for d in SIDES:
            s.beam(joint(0,h,d),joint(1,h,d),.231,.254,'iron',ZINC)
            s.beam(joint(0,h-2.96,d),joint(1,h,d),.211,.169,'iron',STEEL)
            for j in range(5):
                a,b = j*.2,(j+1)*.2
                s.beam(joint(a,h if j%2 else h-2.96*(1-a),d),
                       joint(b,h-2.96*(1-b) if j%2 else h,d),.127,.144,'iron',RUST)
        for t in (.19,.54,.82,1.):
            s.beam(joint(t,h,-1),joint(t,h,1),.17,.21,'iron',SCARLET if t==1. else STEEL)
    s.beam((x+2.1,27.51,z-2.09),(x+2.1,27.51,z+2.09),.185,.184,'iron',STEEL)
    for d in SIDES:
        s.beam((x+2.08,27.51,z+d*1.45),(x+2.66,27.51,z+d*1.45),.18,.186,'iron',STEEL)
    s.box((x+4.38,7.99,z),(.21,1.62,1.72),'iron',ZINC)
    _warning(s,(x+4.53,7.99,z),X,1.32)


def _portal(s,base,u,stations,height):
    """Laced truss with a clear central tunnel between the two side webs."""
    v = cross(u,Y)
    def local(t,h,d=0.):
        return add(base,add(mul(u,t),add(mul(Y,h),mul(v,d))))
    for t in stations:
        s.box(local(t,.38),(1.35,.76,2.89),'wall',CREAM,axes=(u,Y,v))
        for d in SIDES:
            s.ibeam(local(t,.75,.86*d),local(t,height,.86*d),.31,.37,SLATE)
            s.box(local(t,1.34,.86*d),(.44,.258,.46),'paint',SAFETY)
            s.box(local(t,1.61,.86*d),(.44,.258,.46),'paint',COAL)
            for y in (height,height+2.13):
                s.box(local(t,y,.86*d),(.56,.48,.39),'iron',OXIDE)
        steps = round((height-.86)/2.55)
        for i in range(steps):
            a,b = .86+(height-.86)*i/steps, .86+(height-.86)*(i+1)/steps
            d = .86 if i%2 else -.86
            s.beam(local(t,a,d),local(t,b,-d),.115,.151,'iron',STEEL)
        for h in (height,height+2.13):
            s.beam(local(t,h,-.86),local(t,h,.86),.186,.229,'iron',STEEL)
    for d in SIDES:
        for y in (height,height+2.13):
            s.ibeam(local(-.45,y,d*.86),local(stations[-1]+.45,y,d*.86),.258,.31,ZINC)
        for a,b in zip(stations,stations[1:]):
            count = 2*round((b-a)/4.4)
            for j in range(count):
                t = a+(b-a)*j/count
                y = height if j%2==0 else height+2.13
                s.beam(local(t,y,d*.86),local(t+(b-a)/count,2*height+2.13-y,d*.86),
                       .133,.144,'iron',STEEL if j%2 else RUST)
    # Identification panels on the near web leave the inside flyable.
    if u==X:
        for dx in (-1.93,1.93):
            s.box(local(19.+dx,height+1.065,-.942),(.113,2.16,.229),'iron',SLATE)
        s.box(local(19.,height+1.04,-1.07),(4.8,1.05,.082),'paint',SLATE)
        s.label(local(19.,height+1.07,-1.143),'BUS   01' if height>10. else 'BUS   02',.64,180)


def _feed(s):
    for d in (-1,0,1):
        a = (-192.,26.22,118.+d*10.34) if d else (-186.08,30.47,118.)
        # The higher center phase lands one crossbeam bay south. This
        # leaves the western gate's center plane free for an overhead loop.
        b = (-145.86,16.66,118.+d*7.6 if d else 120.4)
        p = add(a,(0,-3.06,0))
        q = add(b,(0,-2.64,0))
        _porcelain(s,a,p,.348,10)
        _porcelain(s,b,q,.293,8)
        _jumper(s,p,q,5.76 if d else 6.91,.093,12,True)
        s.tube(add(p,(-.33,0,0)),add(p,(.62,0,0)),.157,'iron',BRASS,True,9)
        s.tube(add(q,(-.37,0,0)),add(q,(.24,0,0)),.135,'iron',BRASS,True,9)


def _fan(s,x,y,z):
    # Stopped, pitched impellers sit behind a protective grille on each
    # cooling bank. Their back plates and guards share the solid envelope.
    p = (x,y,z)
    s.box(add(p,(0,0,.127)),(1.74,1.69,.39),'iron',SLATE)
    for d in SIDES:
        s.box(add(p,(0,.76*d,.345)),(1.256,.111,.332),'iron',RUST)
        s.box(add(p,(d*.294,0,-.317)),(.048,1.59,.066),'iron',SLATE)
        for k in SIDES:
            s.box(add(p,(d*.294,.776*k,-.179)),(.12,.126,.32),'iron',STEEL)
    s.tube(p,add(p,(0,0,-.148)),.78,'iron',COAL,True,18,.748)
    for j in range(7):
        a = j*tau/7
        r = (cos(a),sin(a),0)
        t = (-.936*sin(a),.936*cos(a),.352)
        s.box(add(add(p,mul(r,.424)),(0,0,-.188)),(.522,.237,.06),
              'iron',STEEL,False,(r,t,cross(r,t)))
    s.tube(add(p,(0,0,-.14)),add(p,(0,0,-.289)),.208,'iron',OXIDE,True,10,.164)
    for i in range(-4,5):
        span = 1.53*(1.-(.216*i)**2)**.5
        s.box((x,y+i*.16,z-.329),(span,.043,.058),'iron',ZINC)


def _transformer(s,x,z,number):
    ink = SHELL if number==1 else '9fa6a5'
    def p(dx,h,dz):
        return x+dx,h,z+dz

    # Oil containment basin, wheel tracks and a sill around the service pad.
    s.box(p(0,.106,0),(11.86,.212,10.57),'crack',CREAM)
    for d in SIDES:
        s.box(p(5.79*d,.311,0),(.27,.62,10.57),'wall',STEEL)
        s.box(p(0,.311,5.14*d),(11.43,.62,.27),'wall',STEEL)
        s.box(p(1.93*d,.29,0),(.26,.158,8.97),'iron',RUST)
        s.box(p(1.93*d,.728,0),(.503,.304,4.28),'iron',SLATE)
        s.tube(p(-2.35,.598,1.59*d),p(2.35,.598,1.59*d),.129,'iron',STEEL,True,8)
        for k in SIDES:
            s.box(p(5.74*d,.642,4.5*k),(.39,.081,1.04),'paint',SAFETY)
            s.tube(p(1.913*d-.21,.598,1.59*k),p(1.913*d+.21,.598,1.59*k),
                   .257,'iron',DARK,True,9)
            s.box(p(1.93*d,.54,2.19*k),(.462,.358,.272),'iron',RUST)
    s.box(p(0,.867,0),(6.98,.39,4.43),'iron',COAL)
    s.box(p(0,2.88,0),(6.63,3.71,4.16),'green',ink)
    for h in (1.16,4.68,4.91):
        s.box(p(0,h,0),(6.94,.157,4.55),'iron',STEEL if h>4.8 else SLATE)
    for i in range(-4,5):
        for d in SIDES:
            s.box(p(i*.772,2.9,2.1*d),(.146,3.47,.291),'iron',ink)
            s.tube(p(i*.772,4.96,2.18*d),p(i*.772,5.06,2.18*d),.075,'iron',SLATE,False,6)
    for d in SIDES:
        # Corrugated sheet radiators, fed by two offset flanged manifolds.
        for k in SIDES:
            for h in (1.67,4.08):
                s.tube(p(3.01*d,h,k*1.18),p(4.45*d,h,k*1.18),.156,'iron',SLATE,True,8)
                s.tube(p(3.53*d,h,k*1.18),p(3.67*d,h,k*1.18),.273,'iron',OXIDE,True,8)
                s.tube(p(4.38*d,h,k*1.18-1.08),p(4.38*d,h,k*1.18+1.08),.134,'iron',ink,True,8)
            for i in range(12):
                s.box(p(4.38*d,2.875,k*1.18-.954+i*.173),(1.21,2.53,.081),'iron',
                      STEEL if i%5 else SLATE)
            s.box(p(5*d,2.99,k*1.18),(.086,.111,2.09),'iron',RUST)
        _fan(s,x+d*4.36,2.91,z-2.52)
        # Rear brackets supporting the cylindrical conservator above the tank.
        s.beam(p(d*2.55,4.58,1.95),p(d*2.55,5.91,3.16),.18,.227,'iron',SLATE)
        s.beam(p(d*2.55,2.87,2.16),p(d*2.55,5.73,3.16),.19,.159,'iron',STEEL)
        s.box(p(d*2.55,5.435,3.07),(.37,.239,1.19),'iron',SLATE)
    s.tube(p(-3.38,6.03,3.06),p(3.38,6.03,3.06),.617,'iron',ink,True,16)
    for d in SIDES:
        s.tube(p(d*3.38,6.03,3.06),p(d*3.64,6.03,3.06),.617,'iron',STEEL,True,16,.38)
        s.tube(p(d*2.48,6.03,3.06),p(d*2.68,6.03,3.06),.675,'iron',SLATE,True,16)
        s.tube(p(d*3.63,6.03,3.06),p(d*3.71,6.03,3.06),.246,'glass',CELADON,True,10)
    s.tube(p(-1.57,6.03,3.1),p(-1.57,5.84,1.56),.117,'iron',RUST,True,8)
    s.tube(p(-1.57,5.84,1.56),p(-1.57,4.62,1.56),.116,'iron',RUST,True,8)
    # Low voltage side with three shorter bushings. The decommissioned high
    # voltage phases still have their overhead links to the isolating blades.
    for i in (-1,0,1):
        dx = i*2.33
        for dz in (-.91,1.06):
            s.box(p(dx,5.07,dz),(.94,.223,.94),'iron',SLATE)
        a = p(dx,5.15,-.91)
        b = p(dx,8.58,-1.53)
        _porcelain(s,a,b,.358,10,COCOA if number==1 else CELADON)
        s.tube(lerp(a,b,.94),lerp(a,b,.974),.25,'paint',(SCARLET,SAFETY,'608ab5')[i+1],True,9)
        s.tube(b,add(b,(0,.163,0)),.178,'iron',BRASS,True,8)
        _porcelain(s,p(dx,5.15,1.06),p(dx,6.46,1.35),.262,5,'efdec2')
        _jumper(s,b,(x+dx,6.32,125.46),1.91,.076)
    # Oil gauges and control box face the cross road.
    s.box(p(0,3.47,-2.331),(5.51,1.3,.223),'paint',SLATE)
    s.label(p(0,3.52,-2.475),'TX   0%d'%number,.88,180,'fff2c8')
    s.box(p(-1.86,1.923,-2.56),(1.65,1.67,.86),'green',STEEL)
    s.box(p(-1.86,1.923,-3.013),(1.55,1.5,.08),'iron',ZINC)
    _warning(s,p(-1.86,1.87,-3.079),mul(Z,-1),.836)
    for dx in (-2.31,-1.93,-1.55):
        s.tube(p(dx,.211,-2.62),p(dx,1.25,-2.62),.096,'iron',COAL,True,8)
        s.tube(p(dx,.81,-2.62),p(dx,1.13,-2.62),.138,'iron',BRASS,True,8)
    s.box(p(1.73,2.01,-2.214),(2.53,.913,.24),'iron',SLATE)
    for dx in (.91,1.73,2.55):
        s.tube(p(dx,1.39,-2.16),p(dx,2.88,-2.16),.078,'iron',BRASS,True,8)
        s.tube(p(dx,2.01,-2.18),p(dx,2.01,-2.56),.282,'iron',COAL,True,12)
        s.tube(p(dx,2.01,-2.56),p(dx,2.01,-2.585),.235,'paint',CHALK,False,12)
        s.beam(p(dx,2.01,-2.612),p(dx-.103,2.14,-2.612),.027,.033,'paint',SCARLET,False)


def _breakers(s,x,number):
    # A trestle with an open underside, two break contacts per phase and a
    # visible air gap at the raised knife blades on the isolated west bay.
    s.box((x,.123,123.92),(8.43,.246,5.24),'crack',CHALK)
    for d in SIDES:
        for z in (122.39,125.46):
            a = x+d*3.64
            s.box((a,.47,z),(.811,.94,.817),'wall',CREAM)
            s.ibeam((a,.95,z),(a,2.98,z),.32,.32,SLATE)
            s.beam((a,1.54,z),(a-.85*d,2.83,z),.151,.161,'iron',STEEL)
        s.box((x+d*3.64,2.91,123.92),(.29,.272,3.51),'iron',STEEL)
        s.box((x+d*3.64,1.682,122.03),(.76,1.133,.47),'green',STEEL)
        _warning(s,(x+d*3.64,1.72,121.773),mul(Z,-1),.571)
    for z in (122.39,125.46):
        s.ibeam((x-3.96,3.11,z),(x+3.96,3.11,z),.38,.363,STEEL)
    for i in (-1,0,1):
        a = x+i*2.33
        s.box((a,3.394,123.92),(.58,.237,3.63),'iron',RUST)
        for z in (122.39,125.46):
            _porcelain(s,(a,3.51,z),(a,6.16,z),.306,8,COCOA if number==1 else CELADON)
            s.box((a,6.257,z),(.49,.22,.715),'iron',BRASS)
            s.tube((a-.35,6.41,z),(a+.35,6.41,z),.156,'iron',SLATE,True,9)
        tip = (a,8.76,123.56) if number==1 else (a,6.41,125.46)
        for d in SIDES:
            off = (d*.175,0,0)
            s.beam(add((a,6.41,122.39),off),add(tip,off),.137,.176,'iron',ZINC)
        s.tube(add(tip,(-.312,0,0)),add(tip,(.312,0,0)),.136,'iron',OXIDE,True,8)
        # Bus blades hang on insulators from the near truss flange.
        delivery = (a,9.48,114.56)
        _porcelain(s,(a,11.42,114.56),delivery,.264,6,'c1e5d3')
        _jumper(s,delivery,(a,6.32,122.39),1.19,.076,6)


def _reclamation(s,rng):
    # Two weathered cable drums on their rims and a fallen spool on the
    # north shoulder. Preserve the low route between station and tower.
    for x,z,r,half in [(-156.,109.,1.91,1.13),(-160.1,110.,1.42,.96),(-163.5,108.,1.73,1.22)]:
        for d in SIDES:
            a = (x,r,z+d*half)
            b = (x,r,z+d*(half+.166))
            s.tube(a,b,r,'bark','ba8d66',True,15)
            s.tube(b,add(b,(0,0,d*.079)),r*.31,'iron',SLATE,True,11)
            for j in range(5):
                angle = tau*j/5
                s.tube(add(b,(cos(angle)*r*.59,sin(angle)*r*.59,0)),
                       add(b,(cos(angle)*r*.59,sin(angle)*r*.59,d*.088)),.079,'iron',ZINC,False,6)
            s.box((x+d*.973,.195,z),(.37,.39,half*2+.42),'bark','d3ae82')
        s.tube((x,r,z-half),(x,r,z+half),r*.68,'iron',COAL,True,14)
        for j in range(10):
            a = z+half*(j*.2-1.)
            s.tube((x,r,a),(x,r,a+.153),r*.729,'iron',DARK,True,14,caps=False)

    # Remnants of a blast enclosure inside the reclaimed copse. Crumbled
    # panels frame the south and form a separate low line behind the yard.
    for x, height in ((-178,3.8),(-173.5,2.9),(-169,4.7),(-160,2.2),(-155.5,4.7)):
        s.box((x,height*.5,164.),(4.51,height,.43),'wall',CREAM)
        s.box((x-2.12,height*.5,164.),(.47,height+.27,.85),'wall',STEEL)
        for i in range(4):
            a = (x-1.39+i*.73,height-.04,164.)
            b = add(a,(rng.uniform(-.26,.36),rng.uniform(.22,.81),rng.uniform(-.15,.18)))
            s.tube(a,b,.036,'iron',RUST,True,5)
    for cx,cz in [(-157,111),(-162,106.7),(-170,164.5),(-155.5,163.4),
                  (-187.22,112.72),(-197.15,123.26),(-136,148.7),(-112,137.59)]:
        for j in range(21):
            x = cx+rng.uniform(-1.69,1.69)
            z = cz+rng.uniform(-.49,.49)
            _mound(s,rng,x,z,rng.uniform(.16,.7),rng.random()<.38,j%5==0)


def _lines(s):
    s.pads.append(['switchyard','Switchyard',-124,.072,101.5,180])
    s.views.extend([
        ['switch_gate',-124,.53,100.32, -124,4.63,113.64,72],
        ['switch_bay',-127.8,3.76,131., -136.6,4.68,143.1,62],
        ['switch_blades',-140.83,5.14,117.75, -134.,5.76,123.86,69],
        ['switch_tower',-150.3,6.9,129.6, -192.,15.7,118.,57],
        ['switch_dive',-191.83,42.6,117.97, -192.,2.8,118.72,67],
        ['switch_overview',-85.,41.,79., -147.,7.,132.,54]
    ])
    # The launch approaches from the north. The central road continues
    # under both bus frames to the south gate. East and west turns connect
    # to the test field and the through route under the transmission tower.
    def check(name,a,b,r=.36,clear=True):
        s.test('switch '+name,a,b,r,clear)
    check('pad',(-124,.24,101.5),(-124,9.5,101.5),.214)
    check('siding approach',(-124,2.4,85),(-124,2.4,161),.79)
    check('east road',(-77,2.67,133),(-141,2.67,133),.7)
    check('west line',(-124,2.82,118),(-208,2.82,118),.88)
    check('tower throat',(-192,48,118),(-192,2.82,118),1.22)
    check('tower cross',(-192,2.82,102),(-192,2.82,141),.8)
    check('feeder web',(-145,17.765,104),(-145,17.765,132),.57)
    check('bus 01 web',(-148,12.465,113.7),(-101,12.465,113.7),.57)
    check('bus 02 web',(-146,9.765,151),(-100,9.765,151),.57)
    check('bus 01 crest',(-124,18.14,106),(-124,18.14,121),.91)
    check('bus 02 crest',(-124,15.18,144),(-124,15.18,159),.91)
    check('central drop',(-124,39.,141),(-124,1.98,141),1.17)
    check('breaker dive',(-134.83,22,124),(-134.83,1.66,124),.42)
    check('breaker left',(-136,1.66,118),(-136,1.66,132),.58)
    check('breaker right',(-112,1.66,118),(-112,1.66,132),.58)
    check('porcelain pair',(-134.83,7.55,138),(-134.83,7.55,146),.45)
    check('blade slot',(-137.16,5.6,118),(-137.16,5.6,134),.41)
    check('firebreak',(-164.5,1.95,169),(-164.5,1.95,161),.48)
    # Closed-body checks include narrow conductors, steel braces and the
    # individual contact blades. An invisible collision hull would fail
    # the gap tests above. Missing collision would fail the strikes below.
    check('header',(-124,5.75,104),(-124,5.75,109),.14,False)
    check('core',(-136,3.2,138),(-136,3.2,144),.16,False)
    check('porcelain',(-137.13,7.45,141.78),(-135.24,7.45,141.78),.11,False)
    check('knife',(-137,7.51,122.94),(-135,7.51,122.94),.11,False)
    check('center cable',(-165.97,13.81,115),(-165.97,13.81,121),.15,False)
    check('truss',(-124,13.53,111),(-124,13.53,116),.18,False)
    check('base',(-199,1.,123.2),(-195.,1.,123.2),.16,False)
