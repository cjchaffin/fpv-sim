"""Highland. Longshore's eastern range, from the tide mills to the cable summit.

Coordinates are local to the eastern shore. Positive Z leads inland, Y is
height above the harbour apron. All apertures are part of the solid mesh.
"""
from math import ceil, cos, pi, sin, tau
from random import Random

from estuary import Line, TIDE
from mesh import lerp, rgb

SPRUCE, PINE, TEAL = '214941', '337065', '3c7874'
WALNUT, IRON, OAK = '563e35', '2f4143', '996039'
SAND, LIMESTONE, LINEN = 'cb9767', 'd8c49f', 'f4e5bf'
TILE, APRICOT, BRASS = 'b75535', 'e3884e', 'efb345'
PANES = '53828a'
STRATA = ('926849', 'a67a53', 'ba885f', 'c3976f', 'd3a779', 'd8b585')
TURF = ('546346', '616d45', '53644a', '66764d', '707b50')

# Mouth, local centre, quarter turns, length, flank, clear half-throat,
# arch, crest and the shape of the upper rock.
CAVES = (
    ('Partridge', -1860,1220,0,143,43, 8,15,88,'well'),
    ('Amber drift',-1482,1227,0,145,51,10,18,78,'window'),
    ('Needle',    -1873,1445,0,151,55, 7,19,142,'well'),
    ('Juniper',   -1506,1465,1,118,56,13,22,98,'ledge'),
    ('Millstone', -1870,1800,0,205,50,10,17,112,'window'),
    ('Lantern pot',-1460,1801,0,191,77,12,22,143,'well'),
    ('Plover',    -1230,1282,0,208,65,12,18,112,'window'),
    ('Barrel',     -834,1225,1,136,65, 7,13,61,'ledge'),
    ('Oyster cut',-1041,1713,1,190,59,10,19,70,'well'),
    ('Almond',     -666,1701,0,177,45, 8,15,110,'window'),
    ('Red slip',   -539,1218,1,119,54, 9,17,96,'ledge'),
    ('Nutmeg',     -440,1564,0,136,46, 8,16,71,'well'),
    ('Needlefish',  -83,1195,0,134,37, 7,15,80,'window'),
    ('Lookout',      79,1837,0,140,36, 8,13,67,'ledge'),
    ('Shingle',     398,1213,0,154,68,10,22,102,'well'),
    ('Sun shaft',   527,1456,0,200,76,12,18,138,'well'),
    ('Dawn fissure',610,1830,0,177,53,10,20,108,'window'),
    ('Parhelion',   843,1213,1,147,71,11,17,92,'ledge'),
    ('Gull stack',  862,1450,0,200,53, 9,19,123,'window'),
    ('Eel pool',    877,1835,0,176,48,11,14,79,'well'),
    ('Oil wick',  -1290,1735,0,150,46, 8,16,109,'ledge'),
    ('Capstan',     325,1830,0,158,41, 7,14,81,'well'),
)

# Crossing, local centre and orientation, length, apron height,
# transverse openings in the viaduct, form of the superstructure.
SPANS = (
    ('Bell Viaduct', -200,1328,0,266,19.5,(-96,0,96),'bell'),
    ('Tern crossing',-1660,1595,0,408,36,(-138,51,132),'bow'),
    ('Ochre gorge', -1376,1410,1,322,57,(-88,60),'bents'),
    ('Fish lane',    -525,1400,0,334,22,(-105,65),'shed'),
    ('Lantern sound',    0,1636,0,246,25,(-74,0,74),'pagoda'),
    ('Rime crossing', 639,1635,0,473,78,(-152,-52,147),'rope'),
    ('High sail',     685,1326,1,316,45,(-86,27,107),'sail'),
    ('Mill race',   -1060,1860,0,330,32,(-103,68),'flume'),
)

# Fishing plots. Timber piles support a lower market lane and side houses.
# Some join across a second covered storey or carry a rooftop net loft.
YARDS = (
    ('Salt quay',   -1010,1204,0,109, 'inn'),
    ('Boat yard',    -691,1191,1, 91, 'slip'),
    ('Quince',       -343,1164,0,105, 'loft'),
    ('Fish smoke',   -311,1548,1, 86, 'inn'),
    ('Tide lodge',    -86,1844,0,103, 'loft'),
    ('Shrimp wharf', -466,1839,1,139, 'slip'),
    ('Yellow moss',  -842,1708,0,120, 'inn'),
    ('Cider pier',    -82,1463,0,111, 'slip'),
    ('Copper stairs',  83,1291,0,122, 'loft'),
    ('Ferry house',   314,1667,0,106, 'inn'),
    ('Bank street',   564,1181,1,114, 'loft'),
    ('East quay',     747,1827,1, 94, 'slip'),
    ('Oar makers',    445,1854,1,108, 'inn'),
    ('Chalk ferry',   94,1157,0, 86, 'slip'),
    ('Pine market',  -820,1900,1, 86, 'loft'),
)


def _run(f, title, axis, offset, y, start, end, radius, at, roof, reach=35):
    """One passage with its own entry, overhead control and recovery."""
    def point(t, h):
        return f.p(t,h,offset) if axis == 'x' else f.p(offset,h,t)
    sign = 1 if end > start else -1
    stations = start-reach*sign, start, end, end+reach*sign
    return Line('Highland / '+title, tuple(point(t,y) for t in stations),
                radius, (point(at,y),point(at,roof)))


def lines(q):
    f = q.at(200,1478)
    yield _run(f,'Ember Arch','z',0,6.5,43,-43,5.5,0,21,362)
    yield _run(f,'Arch window','z',0,96,-42,42,4.5,0,111,129)
    yield _run(f,'High balcony','x',76,30,-79,79,3.2,0,42,50)
    yield _run(f,'Ridge lodge','x',0,139,-34,34,3.,0,151,76)
    for name,x,z,k,length,w,gap,arch,crest,form in CAVES:
        f = q.at(x,z,k)
        yield _run(f,name,'z',0,arch*.43,-length/2,length/2,min(gap*.38,3.6),
                   length*.33,arch+1.5,29)
        if form=='window':
            h = .47*crest
            yield _run(f,name+' eye','z',0,h+8,-length*.41,length*.41,3.,0,h+21.5,48)
    for name,x,z,k,length,y,openings,form in SPANS:
        f = q.at(x,z,k)
        floor = 11 if form=='pagoda' else 5.6
        yield _run(f,name+' quay','x',0,floor,-length/2,length/2,2.65,0,floor+14.7,29)
        yield _run(f,name+' walk','x',0,y+6.4,-length/2,length/2,3.,0,y+18,29)
        for i,a in enumerate(openings):
            if form=='bell' and a==0:
                yield _run(f,name,'z',0,6.5,-16,16,5.5,0,20.5,211)
            else:
                yield _run(f,name+' / '+'ABC'[i],'z',a,y-11,-16,16,3.6,0,y,31)
    for name,x,z,k,width,kind in YARDS:
        f = q.at(x,z,k)
        yield _run(f,name+' piles','x',0,4.4,-width/2,width/2,2.45,0,11,26)
        yield _run(f,name+' street','z',0,15.8,-32,32,2.65,0,26,28)
        if kind!='slip':
            yield _run(f,name+' loft','x',0,32,-28,28,2.9,0,46,56)
    yield from _incline_lines(q)
    yield from _mill_lines(q)


def _face(f, points, color, mat='rock', solid=True):
    f.s.face([f.p(*p) for p in points],mat,color,solid)


def _strip(f,a,b,c,d,color):
    _face(f,(a,b,c),color)
    _face(f,(a,c,d),color)


def _plinth(f,x,z,w,d,h,col=LIMESTONE,mat='wall'):
    f.box(x,(h-4.2)*.5,z,w,h+4.2,d,col,mat)


def _lit(f,x,y,z,w=1.2,d=1.1):
    f.box(x,y,z,w,.61,d,BRASS,'lamp')


def _rail(f,x,z,width,y,k=0):
    p = f.at(x,z,k)
    p.box(0,y+1.02,0,width,.19,.22,BRASS)
    count = ceil(width/8)
    for i in range(count+1):
        p.box((i/count-.5)*(width-.17),y+.51,0,.16,1.08,.18,SPRUCE)


def _roof(f, width, length, base, pitch, color, ridge=True):
    """Pitched tiles along local X. Eaves and end grain close the underside."""
    half = length*.5
    for sign in (-1,1):
        f.beam((0,base,sign*half),(0,base+pitch,0),width,color,depth=.60)
        f.box(0,base-.16,sign*half,width+.12,.45,.59,WALNUT)
        if ridge:
            for i in (1,2,3,4):
                f.box(0,base+i*pitch*.2+.31,sign*half*(1-i*.2),
                      width+.033,.13,.17,APRICOT if i%2 else TILE)
    f.box(0,base+pitch+.19,0,width+.19,.58,.82,BRASS)


def _house(f,w,d,y,h,tone,roof,detail=True):
    """Gabled, glazed house with a recessed ribbon of mullioned windows."""
    f.box(0,y+h*.5,0,w,h,d,tone)
    y1 = y+h
    for sign in (-1,1):
        s = sign*d*.5
        f.box(0,y+h*.56,s,w*.82,h*.46,.22,PANES)
        for i in (-1,0,1):
            f.box(i*w*.30,y+h*.56,s+.14*sign,.23,h*.51,.28,LINEN)
        if detail:
            f.box(0,y+h*.31,s+.22*sign,w*.87,.31,.52,LINEN)
            f.box(0,y+.46,s,w+.17,.68,.31,WALNUT)
        face = [(sign*w*.5,y1-.06,sign*d*.5),(sign*w*.5,y1+3.45,0),
                (sign*w*.5,y1-.06,-sign*d*.5)]
        _face(f,face[::-1],tone,'paint')
        # Flush joinery on the short gable, visible down the stilt lanes.
        panels = [(.041,4.6,1.62,WALNUT)]
        if detail:
            panels.append((.069,4.19,1.33,TEAL))
        for inset,rise,span,col in panels:
            a = sign*(w*.5+inset)
            door = [(a,y+.04,-span),(a,y+rise,-span),(a,y+rise,span),(a,y+.04,span)]
            _face(f,door[::sign],col,'paint',False)
    _roof(f,w+2.4,d+1.8,y1,3.6,roof,detail)
    if detail:
        f.box(-w*.34,y1+2.9,d*.19,1.24,5.8,1.13,IRON)


def _pine(f,x,y,z,h,phase):
    """A clump of wind-shaped spruce. Both trunk and foliage are solid."""
    f.tube((x,y-2,z),(x,y+h*.7,z),.34,WALNUT,5,.19,'rock')
    for j in range(2):
        a = .24+.26*j
        top = (x+h*.048,y+h*(.79+.21*j),z+h*.011)
        skirt = []
        for i in range(6):
            t = i*tau/6+phase
            r = h*(.24-.06*j)*(.9+.1*sin(t*3+phase))
            skirt.append((x+cos(t)*r,y+h*(a+.036*cos(2*t)),z+sin(t)*r))
        for i in range(6):
            col = ('21423d','315948','355a48','42664e')[(i+j)%4]
            _face(f,(top,skirt[i],skirt[i-1]),col)
            _face(f,((x,y+h*(a+.02),z),skirt[i-1],skirt[i]),SPRUCE)


def _tor(f,x,z,rx,rz,h,seed, *, shelf=False, trees=0):
    """Flared sandstone spur with a wet apron and weathered grass lip."""
    rng = Random(seed)
    shift = rng.uniform(-.23,.23)*rx
    offset = rng.uniform(-.19,.19)*rz
    count = 10 if h>22 else 8
    angles = [tau*i/count+rng.uniform(-.09,.09) for i in range(count)]
    shape = [rng.uniform(.88,1.05) for _ in angles]
    levels = [(-4,1.),(.13,.94),(h*.26,.79),(h*.65,.71),(h*.86,.59),(h,.48)]
    if h<9:
        levels = [levels[0],(h*.44,.83),levels[-1]]
    ring = []
    for j,(y,r) in enumerate(levels):
        prev,ring = ring,[]
        for i,t in enumerate(angles):
            size = r*shape[i]*rng.uniform(.94,1.04)
            dy = 0. if j==0 or j==len(levels)-1 and shelf else min(3.,h*.05)*sin(3*t+x)
            ring.append((x+rx*size*cos(t)+shift*max(0,y/h),y+dy,
                         z+rz*size*sin(t)+offset*max(0,y/h)))
        if prev:
            tone = ('3e5651','78634b',STRATA[1],STRATA[3],STRATA[4],TURF[1])[j]
            for i in range(count):
                col = lerp(rgb(tone),rgb(rng.choice(STRATA)),.15)
                _strip(f,prev[i-1],ring[i-1],ring[i],prev[i],col)
    crown = (x+shift,h,z+offset)
    for i in range(count):
        _face(f,(crown,ring[i],ring[i-1]),rng.choice(TURF))
    for i in range(trees):
        a = tau*i/trees
        _pine(f,crown[0]+rx*.21*cos(a),h-.6,crown[2]+rz*.23*sin(a),rng.uniform(7,16),a)


def _vault(f, length, span, gap, base, height, crest, seed,
           *, shaft=False, flat=False, road=False, upper=False):
    """One continuous arch skin, closed above, below and at both ends.
    Omitting the centre panels and lining the well gives a real vertical exit.
    """
    rng = Random(seed)
    steps = 12 if length>156 else 10
    prev = []
    for i in range(steps+1):
        t = i/steps
        z = length*(t-.5)
        r = gap*(1+.16*(2*t-1)**4+.046*sin(t*tau+seed))
        drift = (.05 if road else .12)*gap*sin(t*tau)
        ceiling = height if road else height+.58*sin(t*tau+seed*.67)
        width = max(r*1.17+6,span*(.91+.058*cos(5*t+seed*.4)))
        floor = base if upper else -4.6
        arch = [(-width,floor),(-r*1.17,floor),(-r,base+ceiling*.4),
                (-.87*r,base+ceiling*.69),(-.62*r,base+ceiling*.89),
                (0.,base+ceiling)]
        arch += [(-x,y) for x,y in arch[-2::-1]]
        row = []
        for j,(x,y) in enumerate(arch):
            outward = (2*t-1)**5
            toe = z+outward*(1.2*sin(.78*j+seed)+1.48*cos(.29*x))
            top = z+outward*(2.31*sin(j*.78+seed*.6)+1.37*cos(.1*x))
            u = abs(x/span)
            relief = .91+.045*sin(t*5+x*.069+seed)-.111*u*u
            h = crest if flat else max(base+height+3,base+(crest-base)*relief)
            # Erode the corners back from the sea face. The central
            # shelf above Ember Arch remains wide enough for the lodge.
            if road and upper:
                shoulder = (-39,-23,-16,-9,-1,0,-1,-6,-11,-19,-31)[j]
                h += shoulder + (2*t-1)**4*(5.1*sin(x*.13)-10.5)
                top -= outward*(4.8+3.2*cos(.11*x+seed))
            elif not road:
                edge = max(u-.29,0)*.29 + abs(2*t-1)**4*.071
                if not flat:
                    h -= edge*(crest-base)
                elif base<60:
                    h -= max(u-.65,0)*.31*(crest-base)
                top -= outward*length*.072*(.67+.3*cos(.12*x+seed))
                if shaft:
                    top += 2.25*cos(j*2.1+t*4.7)
            h = max(h,y+min(4.,(crest-base)*.13))
            taper = .72 if not road else .91
            row.append(((x+drift,y,toe),
                        (x*(1-(1-taper)*u*u)+drift,h,top)))
        if prev:
            for j in range(1,len(row)):
                (a,b),(c,d) = prev[j-1],prev[j]
                (e,g),(h,k) = row[j-1],row[j]
                rock = rng.choice(STRATA[:4])
                cap = rng.choice(TURF)
                if shaft and 4 <= i <= 7 and j in (5,6):
                    if i==4:
                        _strip(f,a,c,d,b,rock)
                    if i==7:
                        _strip(f,e,g,k,h,rock)
                    if j==5:
                        _strip(f,a,b,g,e,rock)
                    else:
                        _strip(f,c,h,k,d,rock)
                else:
                    _strip(f,a,c,h,e,rock)
                    _strip(f,b,g,k,d,cap)
            # Split the flank into bedding planes, splayed toward the tide.
            for n in (0,-1):
                a,b = prev[n]
                c,d = row[n]
                for j,(lo,hi) in enumerate(((0,.17),(.17,.47),(.47,.78),(.78,1))):
                    pts = (lerp(a,b,lo),lerp(c,d,lo),lerp(c,d,hi),lerp(a,b,hi))
                    _strip(f,*(pts if n==0 else pts[::-1]),STRATA[(j+1)%6])
        if i in (0,steps):
            for j in range(1,len(row)):
                (a,b),(c,d) = row[j-1],row[j]
                rock = lerp(rgb(SAND),rgb(rng.choice(STRATA)),.47)
                _strip(f,*((a,b,d,c) if not i else (a,c,d,b)),rock)
        prev = row


def _grotto(q, rng, name,x,z,k,length,w,gap,arch,crest,form):
    f = q.at(x,z,k)
    seed = rng.randrange(100000)
    twice = form=='window'
    _vault(f,length,w,gap,0,arch,.47*crest if twice else crest,seed,
           shaft=form=='well',flat=twice or form=='ledge')
    if twice:
        _vault(f,length*.82,w*.59,gap*1.35,.47*crest,20,crest,seed+1,upper=True)
    if form=='ledge':
        _house(f.at(0,-length*.14),24,15,crest-.18,8,SPRUCE,APRICOT)
        _house(f.at(0,length*.14),19,12,crest-.23,5.8,LINEN,TILE,False)
        _rail(f,0,length*.36,27,crest)
    for side in (-1,1):
        # Landing standards frame the navigable part of the flare.
        for s in (-1,1):
            a,b = side*gap*.89,s*(length*.5+2.8)
            f.box(a,.22,b,1.13,9.48,1.05,SPRUCE)
            f.box(a,3.1,b,1.3,1.43,1.22,BRASS)
            f.box(a,4.7,b,1.2,.87,1.31,LINEN)
        for j in range(5):
            t = (j-2)*length*.177
            side_x = w*(.82+.068*cos(t*.09+side))
            h = crest*rng.uniform(.29,.77)*(.83+.17*sin(j+side))
            _tor(f,side*side_x,t,w*rng.uniform(.24,.44),length*.17,
                 h,seed+side*8+j,trees=2 if j==2 else 0)
        _tor(f,side*w*.83,side*length*.29,w*.47,length*.23,
             3.7,seed-side*18)
    if form in ('well','window'):
        for s in (-1,1):
            a = s*length*.414
            f.box(0,arch+.11,a,.73,1.74,.88,IRON)
            _lit(f,0,arch-.72,a,gap*.69,1.33)


def _arc_roof(f,length,y,style):
    """Upper crossing through market stalls or under the open cable frames."""
    for x in (-length*.38,-length*.19,0,length*.19,length*.38):
        for side in (-1,1):
            f.box(x,y+7.4,side*10,1.62,15.2,1.74,SPRUCE)
            f.beam((x,y+8,side*10),(x,y+14,side*4),1.23,OAK)
        f.box(x,y+14.7,0,1.84,1.02,22.8,BRASS)
    if style in ('pagoda','shed','bell'):
        _roof(f,length*.8,24,y+15.21,5,TILE)
        for side in (-1,1):
            _rail(f,0,side*14.3,length-.4,y)
    else:
        for side in (-1,1):
            f.box(0,y+14.9,side*9.7,length*.79,1.33,1.36,OAK)
            f.box(0,y+.87,side*14.5,length,1.74,.84,BRASS)
    if style=='bow':
        for side in (-1,1):
            def point(i):
                t = pi*i/18
                return (length*.43*cos(t),y+1+54*sin(t),side*13.6)
            for i in range(18):
                f.beam(point(i),point(i+1),2.9,TILE)
                if i%2==1:
                    x,h,z = point(i)
                    f.beam((x,h,z),(x,y,z),.54,LINEN)
    if style in ('rope','sail'):
        for side in (-1,1):
            if style=='rope':
                for x in (-length*.29,length*.29):
                    f.box(x,y+32,side*11.6,4.2,68,4.2,LINEN)
                    if side==1:
                        f.box(x,y+63,0,4.5,3.1,26,APRICOT)
                xz = [(length*.58*(i/16-.5),y+18+47*(2*i/16-1)**2,side*11.6)
                      for i in range(17)]
                for i in range(16):
                    f.beam(xz[i],xz[i+1],1.05,SPRUCE)
                    x,h,z = xz[i]
                    if i:
                        f.beam((x,h,z),(x,y,z),.38,BRASS)
                for p in (xz[0],xz[-1]):
                    f.beam(p,(p[0]*1.66,y,side*11.6),1.06,SPRUCE)
            else:
                f.beam((-31,y,side*13),(22,y+81,side*10),3.3,LINEN)
                for i in range(5):
                    f.beam((21-i*3,y+80-i*4.5,side*10),
                           (length*(.48-i*.058),y,side*13),.59,BRASS)
                    f.beam((20-i*3,y+79-i*4.5,side*10),
                           (-length*(.47-i*.053),y,side*13),.48,IRON)
    if style in ('bell','pagoda'):
        for i in (-1,1):
            a = i*(57 if style=='bell' else 39)
            p = f.at(a,0)
            for j in (-1,1):
                for s in (-1,1):
                    p.box(j*14,y+13,s*12,2.5,26,2.5,SPRUCE)
                    p.box(j*14,y+3,s*12,3.2,6,3.15,LINEN)
            p.box(0,y+24,0,33,2,29,WALNUT)
            _roof(p,38,34,y+25,5.5,APRICOT)
            if style=='bell':
                _house(p,21,19,y+28,18,SPRUCE,APRICOT)
                for side in (-1,1):
                    p.tube((0,y+38,side*9.35),(0,y+38,side*10.6),
                           5.2,BRASS,18)
                    p.tube((0,y+38,side*10.51),(0,y+38,side*11),
                           4.6,LINEN,18)
                    for mark in range(12):
                        a = tau*mark/12
                        tick = [(4*cos(a)+u,y+38+4*sin(a)+v,side*11.027)
                                for u,v in ((-.2,-.2),(.2,-.2),(.2,.2),(-.2,.2))]
                        _face(p,tick[::side],SPRUCE if mark%3 else TILE,'paint',False)
                    p.beam((0,y+38,side*11.1),(1,y+41.9,side*11.1),.6,IRON)
                    p.beam((0,y+38,side*11.1),(-2.9,y+39,side*11.1),.63,IRON)
                p.tube((0,y+49,0),(0,y+70,0),2.1,BRASS,8,.33)
                _lit(p,0,y+70,0)
    if style=='flume':
        for side in (-1,1):
            f.box(0,y+3.4,side*10,length,1.,7,TEAL)
            for z in (7,13):
                f.box(0,y+4.72,side*z,length,2.33,.61,SPRUCE)


def _span(q,name,x,z,k,length,y,openings,form):
    f = q.at(x,z,k)
    f.box(0,y-1.52,0,length,3.04,31.4,LIMESTONE,'wall')
    for s in (-1,1):
        f.box(0,y-1.78,s*15.42,length+.13,3.44,1.28,SPRUCE)
        f.box(0,y-.26,s*16.1,length+.24,.64,.49,BRASS)
    stops = [-length/2+7]
    for a in openings:
        for p in (a-26,a+26):
            if p-stops[-1]>11 and p<length/2-16:
                stops.append(p)
    stops.append(length/2-7)
    foot = 18.5 if form=='pagoda' else 13.1
    for i,a in enumerate(stops):
        for side in (-1,1):
            z = 12.4*side
            f.box(a,(y-7)/2,z,4.96,y+3,5.67,SAND,'wall')
            f.box(a,.23,z,6.64,8.8,7.19,SPRUCE)
            f.box(a,3.7,z,6.94,1.55,7.55,BRASS)
            for v in (-1,1):
                if i==0 and v<0 or i==len(stops)-1 and v>0:
                    continue
                knee = 18.5 if form=='pagoda' else y*.55
                f.beam((a,knee,z),(a+v*13,y-2.8,z),2.92,SAND)
        if y>26:
            f.box(a,foot,0,4.4,1.45,26,OAK)
    if y>26:
        f.box(0,foot,0,length,1.04,5.81,SPRUCE)
    _arc_roof(f,length,y,form)
    if form in ('bell','pagoda','rope','bow','flume'):
        for s in (-1,1):
            f.box(0,y-1.7,s*16.19,31.2,3.38,.27,SPRUCE)
            f.sign(0,y-1.65,s*16.39,name.upper(),2.3,s)
            for v in (-1,1):
                _lit(f,v*17,y-1.77,s*16.34,2.1,.84)


def _cottage_bank(f,rng,width,y):
    count = max(2,int(width/22))
    run = (width-3)/count
    for i in range(count):
        p = f.at((i-(count-1)*.5)*run,0)
        _house(p,run-2.6,rng.uniform(12,15),y,rng.uniform(7,11),
               rng.choice((PINE,LINEN,TEAL,LIMESTONE)),
               rng.choice((TILE,APRICOT)),i%3==0)


def _yard(q,rng,name,x,z,k,width,kind):
    """Piled ribbon of houses over a wet slip. The cross street is raised."""
    f = q.at(x,z,k)
    shade = {'inn':TILE,'loft':PINE,'slip':APRICOT}[kind]
    f.box(0,10,0,width,2,65,LIMESTONE,'wall')
    for sign in (-1,1):
        for i in range(5):
            u = (i-2)*(width-7)/4
            for v in (12,29):
                f.box(u,2.5,sign*v,1.68,14.1,1.74,SPRUCE)
                f.box(u,1.7,sign*v,1.97,1.39,2.04,shade)
            f.beam((u,2,sign*12),(u,9.1,sign*6),1.22,OAK)
        f.box(0,9.71,sign*32.4,width+.4,1.48,.61,shade)
        f.box(0,10.7,sign*32.68,width+.49,.42,.5,BRASS)
        for side in (-1,1):
            w = width*.5-11
            block = f.at(sign*(w*.5+10.6),side*20.2)
            _cottage_bank(block,rng,w,11)
            f.box(sign*9.19,18,side*17,2.03,14,2.19,OAK)
            f.beam((sign*9,18,side*17),(sign*4.4,23,side*17),1.14,shade)
            if kind!='slip':
                f.box(sign*23,18.04,side*9,2.23,14.2,2.37,PINE)
    for z in (-17,17):
        f.box(0,23.83,z,21,1.36,1.65,shade)
    f.box(0,24.37,0,61,1.7,38,SPRUCE)
    for side in (-1,1):
        f.box(0,25.09,side*18.67,61.21,.63,1.04,BRASS)
    if kind=='slip':
        # Dual travelling hoists above the seaward end.
        for x in (-18,18):
            for side in (-1,1):
                f.box(x,31.2,side*9,1.06,12.1,1.04,shade)
            f.box(x,37.34,0,1.21,1.34,21.4,BRASS)
            f.box(x+6,37.5,0,13,1.35,2.2,PINE)
        _house(f,13,15,25.2,7.1,TEAL,TILE)
        _rail(f,0,18.26,60,25.41)
    else:
        for side in (-1,1):
            _house(f.at(0,side*13),49,10.4,25.2,12.8,
                   PINE if kind=='inn' else LINEN,APRICOT,False)
        for x in (-22,0,22):
            f.box(x,37.76,0,1.33,1.77,22,shade)
        _roof(f,54,20,38,5.3,APRICOT if kind=='inn' else TILE)
        if kind=='loft':
            for x in (-19,16):
                f.tube((x,38,0),(x,53,0),.52,WALNUT,7,.26)
                f.box(x,51,0,7,.44,.51,BRASS)
    if kind in ('inn','loft'):
        s = 1 if width>100 else -1
        f.box(0,24,s*19.18,20,2.76,.53,SPRUCE)
        f.sign(0,24,s*19.53,name.upper(),1.5,s)
    for side in (-1,1):
        _lit(f,side*8.85,19.2,18.25,1.41,.78)


def _roads(q):
    for lane in (-200,200):
        f = q.at(lane,0)
        # A level deck can be split for culling without breaking the route.
        for i in range(11):
            _plinth(f,0,1130+80*i,31,80,0,'988c79','asphalt')
        for s in (-1,1):
            _plinth(f,s*32.8,1867,34.6,206,-.037,LIMESTONE)
            for z in (1110,1131,1391,1424,1557,1718,1747):
                f.box(s*14.88,.85,z,.92,1.77,1.05,SPRUCE)
                f.box(s*14.88,1.48,z,.97,.45,1.12,BRASS)
            for z in (1168,1579,1690):
                _rail(f,s*14.72,z,38,0,1)
            for z in (1280,1540):
                f.box(s*15,.5,z,1.08,2.2,1.46,LINEN)
                _lit(f,s*15,1.84,z,1.06,1.44)


def _ember(q):
    f = q.at(200,1478)
    # Two different apertures. The little road vault carries the footings
    # of a much taller stone window. One can climb straight up the face.
    _vault(f,86,97,19.8,0,17.2,22.3,34,flat=True,road=True)
    _vault(f,78,80,50.8,22.1,82,132,71,flat=True,upper=True,road=True)
    for s in (-1,1):
        _tor(f,s*91,0,41,72,113 if s>0 else 83,631+s,trees=3)
        _tor(f,s*116,17*s,35,65,61,457+s,trees=4)
        _tor(f,s*83,-54,37,44,28,804+s,trees=3)
        for side in (-1,1):
            f.box(s*16,7.1,side*45.1,3.74,21.9,4.8,SPRUCE)
            f.box(s*16,6.7,side*45.1,3.97,3.,5.12,BRASS)
            f.box(s*16,15.84,side*45.1,6.9,2.55,6.8,SAND)
            _lit(f,s*14.1,12.7,side*47.3,1.13,.67)
        _tor(f,s*72,19*s,21,31,119 if s<0 else 137,728+s,trees=3)
        _tor(f,s*84,-29*s,23,32,105 if s<0 else 124,928+s,trees=2)
    f.box(0,130.14,0,73,4.19,40,LIMESTONE,'wall')
    # Forecourt carved into the sea wall under the upper lookout.
    p = f.at(0,76)
    p.box(0,22.5,0,183,2.5,25,LIMESTONE,'wall')
    for s in (-1,1):
        for x in (-84,-53,-23,23,53,84):
            p.box(x,9.1,s*9.6,3.5,26.8,4.04,SAND)
            p.box(x,20.41,s*9.6,6.2,3.14,5.26,SPRUCE)
            p.box(x,5.76,s*9.6,3.8,1.73,4.29,BRASS)
        for x in (-70,-35,0,35,70):
            p.box(x,30,s*10,1.21,13,1.28,WALNUT)
            p.beam((x,32,s*10),(x,36,s*6),1.14,BRASS)
            if s==1:
                p.box(x,36.5,0,1.4,1.6,24,PINE)
        _rail(p,0,s*11.9,180,23.75)
        p.box(0,22.42,s*12.48,183.2,2.75,.83,TILE)
        p.box(0,22.52,s*12.99,41.2,3.65,.71,SPRUCE)
        p.sign(0,22.5,s*13.47,'EMBER ARCH',2.94,s)
        for x in (-23,23):
            _lit(p,x,22.41,s*13.2,2.7,.68)
    _roof(p,147,22,37,4.7,APRICOT)
    for s in (-1,1):
        p = f.at(0,13*s)
        _house(p,69,12,131.7,13.7,LINEN,TILE)
        f.tube((s*24,144,s*13),(s*24,164,s*13),.74,SPRUCE,8,.31)
        _lit(f,s*24,164,s*13)
    for x in (-30,0,30):
        f.box(x,145,0,1.54,1.44,22.1,PINE)
    _roof(f,68,22,146,6.5,APRICOT)


def _grade(z):
    return 17+(z-1180)*.218


def _incline_lines(q):
    f = q.at(-1680,0)
    # The car occupies the uphill track. Dive or climb on the other rail.
    points = tuple(f.p(-7,_grade(z)+6.8,z) for z in (1110,1180,1770,1818))
    yield Line('Highland / Cable climb',points,2.7,
               (f.p(-7,_grade(1475)+6.8,1475),f.p(-7,_grade(1475)+17,1475)))
    for name,z in (('Tow head',1180),('Slope cut',1280),('Wire cut',1398),
                   ('Larch',1510),('Upper trestle',1650)):
        yield _run(f,name,'x',z,_grade(z)-9,-17,17,2.45,0,_grade(z)+1,61)
    yield _run(f,'Summit tunnel','x',1823,76,-82,82,3.3,0,90,28)
    yield _run(f,'Tea terrace','x',1849,149,-54,54,2.85,0,163,52)


def _incline(q):
    f = q.at(-1680,0)
    _plinth(f,0,1180,82,103,.6,SAND)
    for s in (-1,1):
        for t in (-1,1):
            _house(f.at(s*31,1180+t*31,1),35,16,.6,12,SPRUCE,APRICOT)
        _rail(f,s*40,1180,98,.6,1)
        for z in (1150,1209):
            f.box(s*15,8,z,3.74,17.1,4.42,PINE)
            f.beam((s*15,9,z),(s*11.5,14,z),2.5,SAND)
    # Open grade above the water, carried by split timber bents.
    stops = (1144,1180,1233,1327,1380,1475,1558,1622,1700,1770,1810)
    for j,z in enumerate(stops):
        y = _grade(z)
        for s in (-1,1):
            f.box(s*14,y+7.6,z,1.24,16.7,1.41,PINE)
            f.beam((s*14,y+10,z),(s*9,y+15,z),.92,TILE)
            if 1<j<9:
                f.box(s*11,(y-6)/2,z,4.27,y+1,4.52,SAND,'wall')
                f.box(s*11,3,z,5.18,14,5.78,SPRUCE)
                f.box(s*11,8,z,5.45,2.1,6.17,BRASS)
                for direction in (-1,1):
                    f.beam((s*11,y-20,z),(s*11,y-3,z+direction*12),2.15,OAK)
        f.box(0,y+15.5,z,31.3,1.54,1.8,BRASS)
        if j>=len(stops)-1:
            continue
        end = stops[j+1]
        h = _grade(end)
        f.beam((0,y-1.55,z),(0,h-1.55,end),32.5,OAK,depth=3.1)
        for s in (-1,1):
            f.beam((s*15.7,y+.84,z),(s*15.7,h+.84,end),.74,BRASS,depth=1.92)
            for x in (s*4.8,s*9.2):
                f.beam((x,y+.16,z),(x,h+.16,end),.45,IRON,depth=.49)
            f.beam((s*7,y+14.8,z),(s*7,h+14.8,end),.29,IRON)
        for i in range(ceil((end-z)/5)):
            a = z+i*5+1
            f.box(0,_grade(a)+.045,a,25,.17,.67,WALNUT)
    for z in (1180,1770):
        y = _grade(z)
        f.box(0,y+15.1,z-1.18,29,2.38,.71,SPRUCE)
        f.sign(0,y+15,z-1.64,'HIGH LINE',1.71,-1)
        for s in (-1,1):
            _lit(f,s*12,y+15,z-1.71,2.,.56)
    for j in range(4):
        z = 1410+j*6.3
        y = _grade(z)
        f.box(7,y+4,z,10,6.1,6.22,TILE)
        f.box(7,y+5.38,z,10.23,2.43,6.32,PANES,'glass')
        f.box(7,y+7.4,z,10.69,.8,6.4,LINEN)
        for x in (4.8,9.2):
            f.tube((x-.43,y+1,z),(x+.43,y+1,z),.83,IRON,8)
    # A solid upper crag, bored across the grade, supports both station
    # platforms and a high passage beneath the glazed tea room.
    p = f.at(0,1823,1)
    _vault(p,164,102,13,67,18,139,227,flat=True)
    for s in (-1,1):
        _tor(f,95*s,1757,58,44,114,s+15,trees=4)
        _tor(f,74*s,1906,70,49,74,s+13,trees=2)
        _house(f.at(43*s,1801,1),55,23,138.7,15,SPRUCE,TILE)
        _house(f.at(0,1849+s*16),112,14,138.61,19,LINEN,APRICOT)
        _rail(f,s*63,1825,121,139,1)
    for x in (-48,-24,0,24,48):
        f.box(x,157.6,1849,1.5,1.9,22.4,OAK)
    for s in (-1,1):
        for z in (1771,1803):
            f.box(s*13,(_grade(z)+138)/2,z,3.5,_grade(z)-138,3.7,OAK)
        f.box(s*20,152.7,1809,7.7,2.4,27,LIMESTONE)
        for j in range(17):
            h = 153.9-j*.89
            f.box(s*20,h-.56,1821+j*1.27,7.8,1.12,1.31,SPRUCE)
        for side in (-1,1):
            x = s*20+3.73*side
            f.beam((x,154.9,1821),(x,140.5,1841),.28,BRASS)
            f.beam((x,152.8,1821),(x,138.4,1841),1.16,OAK)
        f.box(s*21,146.2,1817,2.9,14.1,3.3,PINE)
        f.box(s*21,146.2,1801,2.9,14.1,3.3,PINE)
    _roof(f.at(0,1849),116,24,158,6,TILE)
    for s in (-1,1):
        _house(f.at(s*41,1897),26,19,138.5,20,TEAL,TILE)
        f.tube((s*41,158,1897),(s*41,171,1897),.94,WALNUT,8,.34)
        _lit(f,s*41,171,1897)


def _mill_lines(q):
    f = q.at(-993,1477)
    for i,x in enumerate((-141,-47,47,141)):
        yield _run(f,('Weir','Strainer','Intake','Siphon')[i],
                   'z',x,6.1,-62,63,3.2,0,19,54)
        yield _run(f,('Travel','Winch','Headworks','Saw lane')[i],
                   'z',x,28,-35,36,2.9,0,41,46)
    yield _run(f,'Mill crossing','x',0,47,-181,181,3.1,0,60,48)
    yield _run(f,'Mill apron','x',82,7.5,-176,176,3.,0,18,44)
    for s in (-1,1):
        yield _run(f,('South wheel' if s<0 else 'North wheel'),
                   'z',226*s,8.7,-36,36,2.57,0,21,37)


def _mill(q):
    """Four working spill gates carry a transverse mill street.
    Each spillway has a sheltered upper track through its own winch room.
    """
    f = q.at(-993,1477)
    for x in (-188,-94,0,94,188):
        _plinth(f,x,0,54,121,4.6,SAND)
        _plinth(f,x,0,38,94,21,LIMESTONE)
        f.box(x,30.2,0,25,20.1,56,PINE)
        for s in (-1,1):
            f.box(x,7.1,s*48,37,7,11,SPRUCE)
            f.box(x,11,s*48,39,1.43,12.1,BRASS)
            f.box(x,31,s*28,24,8,.81,PANES)
            f.box(x,30,s*28.45,3.4,18,.95,TILE)
            f.box(x,27,s*15.5,41.8,1.72,2.82,APRICOT)
    for i,x in enumerate((-141,-47,47,141)):
        f.box(x,18,0,63,4,94,LIMESTONE,'wall')
        f.box(x,39,0,76,3.16,75,SPRUCE)
        for s in (-1,1):
            f.box(x+s*19.2,2,0,2.2,12.5,157,TEAL)
            f.box(x+s*19.2,8,0,2.36,.93,157.1,BRASS)
            _plinth(f,x+13*s,-56,3.6,9.5,19,SPRUCE)
            f.box(x+s*13,18,0,4.15,2.23,118,APRICOT)
            f.box(x+s*15,28.2,0,2.42,17,64,SAND)
            for z in (-29,0,29):
                f.box(x+s*8,28,z,1.9,17.1,2.41,OAK)
                f.beam((x+s*8,32,z),(x+s*3.5,37,z),1.,BRASS)
            f.box(x,39,s*36.96,46,3.37,1.27,TILE)
            f.box(x,17.5,s*50,35,2.17,2.83,SPRUCE)
            _lit(f,x,17.4,s*51.53,4.4,.87)
        f.box(x,15,-57,33,4.9,3.58,SPRUCE)
        for j in range(5):
            f.box(x+6*j-12,15.4,-59,2.46,5.4,.53,BRASS)
        for j in (-39,-19,3,27,48):
            f.box(x,.1,j,37,.83,1.23,TEAL)
    # The outflow still has a continuous crossing between the wheelhouses.
    f.box(0,16.51,80,428,2.3,26.4,LIMESTONE,'wall')
    for z in (68.7,91.3):
        f.box(0,16.77,z,429,1.96,1.61,SPRUCE)
        _rail(f,0,z,428,17.7)
        for x in (-188,-94,0,94,188):
            f.box(x,6.5,z,4.7,21.8,6.18,IRON)
    f.box(0,40,0,424,2.24,37,LIMESTONE)
    for x in (-188,-141,-94,-47,0,47,94,141,188):
        for s in (-1,1):
            f.box(x,48,s*13,2.72,14.2,2.3,SPRUCE)
            f.beam((x,47,s*13),(x,54,s*5),1.56,OAK)
        f.box(x,54.8,0,2.92,2.21,31,BRASS)
    _roof(f,422,33,56,6.45,APRICOT)
    for s in (-1,1):
        x = 226*s
        p = f.at(x,0)
        for t in (-1,1):
            for z in (-31,-12,12,31):
                p.box(t*12,7.6,z,3.1,23.2,3.2,PINE)
                p.beam((t*12,10,z),(t*7.9,17,z),2.1,OAK)
        p.box(0,18,0,37,2.94,82,SPRUCE)
        _house(p.at(0,0,1),69,28,19.36,16,LINEN,TILE)
        p.tube((16*s,14,0),(26*s,14,0),2.7,OAK,12)
        for j in range(16):
            a = tau*j/16
            b = tau*(j+1)/16
            for t in (20,26):
                p.beam((t*s,14,0),(t*s,14+15*cos(a),15*sin(a)),.74,OAK)
                p.beam((t*s,14+15*cos(a),15*sin(a)),
                       (t*s,14+15*cos(b),15*sin(b)),.99,BRASS)
            p.beam((19*s,14+15*cos(a),15*sin(a)),
                   (27*s,14+15*cos(a),15*sin(a)),2.65,PINE,depth=.42)
    f.box(0,53.27,-15.95,42,4.26,1.96,SPRUCE)
    f.sign(0,53.27,-17.06,'SHORE MILL',3,-1)


def _skiff(f,color):
    """A shallow fishing hull, working deck, wheelhouse and net derrick."""
    stern = ((13,0),(7,3.8),(0,4.5),(-11,4.3),(-12,3.4),
             (-12,-3.4),(-11,-4.3),(0,-4.5),(7,-3.8))
    ring = []
    for y,scale,tint in ((-3.44,.75,IRON),(-1.65,.95,TILE),
                         (.16,1,color),(.53,1.02,LINEN)):
        previous,ring = ring,[(x*scale,y,z*scale) for x,z in stern]
        if previous:
            for i in range(len(stern)):
                _face(f,(previous[i-1],ring[i-1],ring[i],previous[i]),tint,'paint')
    for i in range(len(stern)):
        _face(f,((0,.53,0),ring[i],ring[i-1]),OAK,'paint')
    f.box(4.5,2.5,0,7.9,4.1,6.5,LINEN)
    f.box(4.5,3.23,0,8.18,1.85,6.7,PANES,'glass')
    f.box(4.5,4.74,0,8.48,.65,7.2,color)
    for side in (-1,1):
        for x in (1.7,4.4,7.1):
            f.box(x,3.25,3.4*side,.21,2.2,.18,SPRUCE)
        f.beam((-8,.53,3.2*side),(-7,6.1,2.5*side),.39,TEAL)
        f.beam((-7,6.1,2.5*side),(-1,.53,3*side),.33,TEAL)
        f.box(-5,.73,3.91*side,11,.58,.42,color)
        f.beam((3.4,12.1,0),(-7,6.1,side*2.5),.094,IRON)
    f.box(-7,6.1,0,.46,.55,7.4,BRASS)
    f.tube((3.4,5,0),(3.4,13,0),.25,OAK,6,.11)
    f.box(3.4,12.4,0,.23,.19,4.8,SPRUCE)
    f.tube((-5,2,-2.4),(-5,2,2.4),1.57,APRICOT,9)


def _harbour(q):
    # Slipways are staggered on opposite sides of the village. Lines and
    # braced ladders tie the working water level to the upper market floor.
    for i,(name,x,z,k,w,kind) in enumerate(YARDS):
        if name not in ('Salt quay','Boat yard','Fish smoke','Cider pier',
                        'Shrimp wharf','East quay','Quince','Ferry house','Pine market'):
            continue
        f = q.at(x,z,k)
        side = -1 if name in ('Cider pier','Pine market','Fish smoke','Quince') else 1
        u = (w/2-21)*(-1 if i%3 else 1)
        p = f.at(u,side*40)
        _skiff(p.at(0,side*6.5,2*(i%2)),TILE if i%2 else PINE)
        p.box(0,-.61,-side,39,.92,4.45,WALNUT)
        for a in (-17,-5,5,17):
            p.box(a,-.64,-side,1.22,6.4,1.33,SPRUCE)
            p.box(a,2.14,-side,1.33,.61,1.41,BRASS)
        for a in (-9,8):
            p.beam((a,.53,side*3),(a*1.5,1,-side),.093,LINEN)
        for a in (-3.8,-1.8):
            p.box(a,5.5,-side*6.85,.23,11.37,.29,SPRUCE)
            p.beam((a,-.28,-side*4),(a,1.03,-side*7.23),.38,OAK)
        for j in range(15):
            p.box(-2.8,.53+j*.73,-side*6.87,2.12,.21,.33,BRASS)
        p.box(-2.8,-.33,side*-5.4,3.82,.34,4.7,OAK)


def _hillside(f, levels, pattern):
    """Two staggered streets climb the cliff, with switchback landings."""
    previous = None
    for i,h in enumerate(levels):
        x = (10 if i%2 else -10)+pattern
        z = -27*i
        _tor(f,0,z,31,23,h-1.25,912+i+pattern,shelf=True)
        f.box(0,h-1.01,z,57,2.02,29.1,LIMESTONE,'wall')
        for side in (-1,1):
            f.box(side*32,h-.89,z,14.3,1.78,9.7,OAK)
            f.box(0,h-.47,z+side*14.5,57.5,1.08,.79,WALNUT)
            for v in (-1,1):
                f.beam((side*13,h-12,z+v*5),(side*26,h-1,z+v*11),1.46,PINE)
        _house(f.at(x,z),26,17,h,8.2+i%3,
               (LINEN,OAK,PINE)[i%3],(TILE,APRICOT)[i%2])
        _rail(f,x,z+13,27,h)
        if previous is not None:
            # Each stair starts on the previous landing. Its side stringers
            # are continuous under all treads and anchored in both decks.
            side = 1 if x<0 else -1
            run = 18
            for j in range(run):
                y = h-(h-previous)*j/run
                f.box(side*34.5,y-.55,z+1.5+j*1.5,8.5,1.1,1.55,SPRUCE)
            for a in (30.5,38.5):
                f.beam((side*a,h-1,z+1.3),(side*a,previous-1,z+28.3),1.2,OAK)
                f.beam((side*a,h+1,z+1.3),(side*a,previous+1,z+28.3),.26,BRASS)
                for j in (1,6,11,16):
                    f.box(side*a,h-(h-previous)*j/run+.32,z+1.3+j*1.5,.24,1.62,.24,BRASS)
        previous = h
    f.box(0,levels[-1]-1,z+14.86,46,2.66,.54,SPRUCE)


def _terraces(q):
    # Sea-level tea rooms rise into the forest beneath the two high ridges.
    _hillside(q.at(391,1563),(12,27,43,61,78,96,114,129),0)
    _hillside(q.at(-609,1919),(9,19,31,43,58,74),2)
    # The suspended footpath reaches the crest of the stone window.
    for dz in (-4,4):
        q.beam((244,132,1456+dz),(369,129,1374+dz),.81,SPRUCE)
        q.beam((244,142,1456+dz),(369,139,1374+dz),.39,BRASS)
        for i in range(13):
            t = i/12
            q.box(244+125*t,137-3*t,1456+dz-82*t,.48,10.1,.48,WALNUT)
    q.beam((244,131.55,1456),(369,128.55,1374),8.8,OAK,depth=1.2)
    for x,y,z in ((244,132,1456),(369,129,1374)):
        q.box(x,y+9,z,1.06,.97,12,APRICOT)
    _harbour(q)



def build(q,seed):
    rng = Random(seed+611)
    _roads(q)
    _ember(q)
    for cave in CAVES:
        _grotto(q,rng,*cave)
    for span in SPANS:
        _span(q,*span)
    for yard in YARDS:
        _yard(q,rng,*yard)
    _incline(q)
    _mill(q)
    _terraces(q)
