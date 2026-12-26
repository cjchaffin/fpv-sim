"""Northbank's east rolling mill, receiving dock and north coil shed.

Y is up. The sawtooth roofs flank a raised crane nave. Both longitudinal
aisles, the east transfer, dive holes and dock doors are authored in metres.
Seeded dressing stays on the margins of those corridors.
"""
from math import cos, hypot, pi, sin, tau
from random import Random

from mesh import Z, add, lerp, mul, norm, sub, yaw
from botany import _creeper
from works import CREAM, DARK, OXIDE, SAFETY, STEEL, TEAL

BAYS = range(-61, 10, 10)
BENTS = range(-66, 15, 10)
AISLES = (-51, -31, -11)
PALE = "ded5b9"
SOOT = "393936"
COAL = "292f2e"
RED = "c05a3e"
SEA = "4f837f"
GALV = "b0b7ac"
YELLOW = "ffb335"
GLAZING = ("8b9d9a", "839294", "7d918e", "81999e")
SHEETS = ("c6c9bc", "b7c2ba", "adb9b2", "c6bba7", "aaa992", "a0a89f")


def build(site, seed):
    rng = Random(seed + 17731)
    _mill(site, rng)
    _sawteeth(site, rng)
    _dock(site, rng)
    _mezzanines(site, rng)
    _crane(site)
    _rollers(site)
    _ruin(site, rng)
    _coil_shed(site, rng)
    _bridge(site)
    _extraction(site)
    _dressing(site, rng)
    _age(site, Random(seed+507))
    _routes(site)


def _pipe(s,a,b,r,c,rings):
    # Octagonal flanges intersect the larger cylinder all around the rim.
    u=norm(sub(b,a))
    s.tube(a,b,r,"iron",c,True,12)
    for j in range(rings):
        center=lerp(a,b,(j+.5)/rings)
        v=mul(u,.071)
        s.tube(sub(center,v),add(center,v),r*1.12,"iron",DARK if j%2 else OXIDE,
               True,8)


def _roof(s, x0, y0, x1, y1, z, depth, color, mat="clad", thick=.16):
    """Pitch a corrugated sheet along X with a real underside and leading edge."""
    w = hypot(x1 - x0, y1 - y0)
    u = ((x1 - x0) / w, (y1 - y0) / w, 0)
    v = (-u[1], u[0], 0)
    s.box(((x0+x1)/2, (y0+y1)/2, z), (w, thick, depth), mat, color, True, (u, v, Z))


def _strip(s, x0, z0, x1, z1, y, width=.12, color=SAFETY):
    # Paint on the floor has no collision. Raised steel sill plates do.
    dx, dz = x1-x0, z1-z0
    k = width * .5 / hypot(dx, dz)
    u, v = -dz*k, dx*k
    s.face([(x0+u,y,z0+v), (x1+u,y,z1+v),
            (x1-u,y,z1-v), (x0-u,y,z0-v)], "paint", color, False)


def _hazard(s, x, y, z, width, height, count, color=YELLOW):
    """Cut-off diagonal safety stripes on the +Z face of a solid beam."""
    w = (width - height*.48) / count
    for i in range(count):
        a = x-width/2 + i*w
        b = a+w*.5
        s.face([(a,y,z), (b,y,z), (b+height*.48,y+height,z), (a+height*.48,y+height,z)],
               "paint", color, False)


def _mill(s, rng):
    s.box((144,.035,-26), (72,.11,80), "floor", "e0dbcf")
    # Shared concrete bents carry each raised crane runway. At a transfer
    # the whole lower portion of the exterior wall is physically absent.
    for edge in (108,180):
        sign = -1 if edge == 108 else 1
        for z in BENTS:
            s.box((edge,5.95,z), (.63,11.9,.67), "wall", CREAM)
            s.box((edge,1.14,z), (.92,2.28,.99), "wall", "a89e87")
            s.box((edge+sign*.328,5.5,z), (.11,6.8,.16), "iron", OXIDE)
        for z in BAYS:
            if z not in AISLES:
                s.box((edge,1.72,z), (.38,3.44,9.43), "brick")
                s.box((edge,4.33,z), (.31,1.77,9.43), "green", GALV)
                s.box((edge,.45,z), (.48,.86,9.4), "wall", "ada895")
            s.box((edge,5.35,z), (.52,.32,9.49), "wall", CREAM)
            if edge == 180 and z in (-51,-31,-21):
                # Upper gallery links the dismantled bay and main hall.
                s.beam((edge,5.51,z-4.7), (edge,10.6,z-3.03), .18,.16,"iron",OXIDE)
            else:
                s.window((edge,8.02,z),9.33,4.96,True,rng)
            s.box((edge,11.16,z), (.3,1.19,9.49), "clad", rng.choice(SHEETS))
            if edge == 108 and z in AISLES:
                s.box((107.71,5.64,z),(.18,.61,9.59),"iron",RED)
                s.label((107.58,5.66,z), "TRANSFER   " + str(AISLES.index(z)+1), .47, -90)
        s.box((edge,11.87,-26), (.47,.26,80.65), "iron", DARK)
    for x, sign in ((132,1),(156,-1)):
        for z in BENTS:
            s.box((x,8.8,z), (.52,17.6,.63), "iron", OXIDE)
            s.box((x,1.08,z), (.92,2.16,1.05), "wall", "afafa0")
            s.box((x,2.35,z), (.6,.46,.72), "paint", SAFETY)
            s.beam((x,9.54,z), (x+sign*1.82,12.45,z), .37,.43,"iron",STEEL)
            s.box((x+sign*.95,12.33,z), (2.38,.37,.67), "iron", OXIDE)
        s.ibeam((x+sign*1.7,12.94,-66),(x+sign*1.7,12.94,14),.62,.98,STEEL)
        s.box((x+sign*1.7,13.52,-26),(.13,.18,80),"iron",SOOT)
        s.box((x,14.12,-26),(.22,.48,80.45),"clad",STEEL)
        for z in BAYS:
            for offset in (-2.47,2.47):
                if (z,offset) in [(-11,2.47),(-51,-2.47)]:
                    continue
                s.box((x,15.76,z+offset),(.08,2.9,4.82),"glass",rng.choice(GLAZING))
            s.box((x,15.74,z),(.19,3.26,.115),"iron",DARK)
        s.box((x,17.34,-26),(.44,.36,80.45),"iron",OXIDE)
    # Brick end walls, overhead shutter head and ribbed sectional doors.
    for z, sign in ((14,1),(-66,-1)):
        for x in (109.75,130.25,157.75,178.25):
            s.box((x,3.66,z),(3.1,7.32,.45),"brick",CREAM)
        for x in (119.9,168.1):
            s.box((x,3.55,z),(1.23,7.1,.47),"wall","b8b59f")
        for x in (115.35,124.7,163.3,172.65):
            # Of eight loading positions three retain their steel shutters.
            shut = (z > 0 and x == 124.7) or (z < 0 and x in (115.35,172.65))
            bottom = .14 if shut else (5.85 if x < 130 else 5.52)
            s.box((x,(7.28+bottom)/2,z), (8.03,7.28-bottom,.19), "clad", SEA if shut else GALV)
            s.box((x,bottom,z+sign*.13), (8.08,.17,.28), "iron", DARK)
            if shut:
                for h in (1.65,3.24,4.83):
                    s.box((x,h,z+sign*.119),(7.96,.074,.087),"iron",STEEL)
            for side in (-1,1):
                s.box((x+side*3.94,3.56,z+sign*.265),(.16,7.12,.17),"iron",OXIDE)
        for x in (120,168):
            s.box((x,7.48,z),(23.95,.53,.51),"wall",CREAM)
            if x==168 and sign<0:
                # Bridge portal. Keep its sight line and its collision clear.
                for a,w in ((158.15,3.95),(167.27,1.38)):
                    s.box((a,9.62,z),(w,3.67,.31),"green",SEA)
            else:
                s.window((x-5.94,9.62,z),11.59,3.64,False,rng)
            s.window((x+5.94,9.62,z),11.59,3.64,False,rng)
            s.box((x,11.7,z),(24,.5,.44),"iron",STEEL)
        for side in (-1,1):
            x=144+side*9.95
            s.box((x,4.72,z),(3.93,9.44,.55),"brick")
            s.box((x,1.22,z),(4.1,2.44,.72),"wall","c6b8a0")
            s.box((144+side*8,4.74,z+sign*.21),(.41,9.48,.54),"iron",OXIDE)
            for y in (1.2,2.05,2.9):
                s.box((144+side*8,y,z+sign*.27),(.48,.39,.52),"paint",SAFETY,False)
        s.box((144,10.68,z),(23.54,2.56,.52),"brick")
        s.box((144,9.37,z+sign*.19),(16.31,.54,.47),"iron",DARK)
        s.box((144,10.63,z+sign*.36),(19.2,2.17,.18),"green",SEA)
        s.label((144,10.68,z+sign*.485),"E A S T    M I L L      /      0 4",1.29,0 if sign==1 else 180)
        for x in (136.1,144,151.9):
            s.window((x,14.52,z),7.54,4.69,False,rng)
        s.box((144,17.18,z),(24,.6,.4),"iron",OXIDE)
        for side in (-1,1):
            x=144+side*12
            # Paired triangles give the gable an inside and outside lining.
            tri=[(x,17.45,z),(144,17.45,z),(144,20.53,z)]
            for face in (tri,tri[::-1]):
                s.face(face,"clad",rng.choice(SHEETS))
            s.beam((x,17.45,z+sign*.32),(144,20.56,z+sign*.32),.31,.23,"iron",OXIDE)


def _sawteeth(s, rng):
    # Roof strips are individual panels. Missing sheets leave clear openings
    # to ground level on both sides of the bridge crane.
    for z in BENTS:
        s.ibeam((132,15.85,z),(156,15.85,z),.28,.42,STEEL)
        for a,b in ((132,144),(144,156)):
            y0,y1 = (17.51,20.6) if a==132 else (20.6,17.51)
            s.ibeam((a,y0,z),(b,y1,z),.24,.36,OXIDE)
            for j in range(3):
                p=a+j*4
                y=y0+(y1-y0)*(j+.5)/3
                s.beam((p,15.93,z),(p+2,y,z),.12,.13,"iron",STEEL)
                s.beam((p+2,y,z),(p+4,15.93,z),.12,.13,"iron",STEEL)
        for a in (108,120,156,168):
            s.beam((a,11.68,z),(a+12,11.68,z),.31,.49,"iron",OXIDE)
            s.beam((a,11.82,z),(a+12,14.5,z),.23,.33,"iron",STEEL)
            s.beam((a+8,11.68,z),(a+12,14.5,z),.129,.14,"iron",DARK)
            s.box((a+12,13.12,z),(.17,2.87,.19),"iron",DARK)
    for z in BAYS:
        for side in (-1,1):
            holes = z in (-51,-11)
            def point(r):
                return (144+side*r,20.65-r*.26)
            if holes:
                xs=[point(8),point(12.36)]
                if side < 0: xs.reverse()
                _roof(s,*xs[0],*xs[1],z,9.99,rng.choice(SHEETS))
                # Torn panel ends at the lip of the opening.
                for j in range(5):
                    p=point(8.13)
                    end=point(rng.uniform(6.34,7.87))
                    za=z-4+j*2
                    s.beam((p[0],p[1],za),(end[0],end[1]-rng.uniform(.08,1.16),za),
                           1.94,.104,"clad",rng.choice(SHEETS))
            else:
                for r0,r1 in ((0,5.95),(5.97,12.36)):
                    xs=[point(r0),point(r1)]
                    if side < 0: xs.reverse()
                    _roof(s,*xs[0],*xs[1],z,9.98,rng.choice(SHEETS))
        for a in (108,120,156,168):
            if (a,z) not in ((108,-41),(120,-21),(156,-41),(168,-1)):
                _roof(s,a,11.97,a+11.98,14.65,z,9.98,rng.choice(SHEETS))
            if a in (120,168):
                if a == 168 and z not in (-31,-11,9):
                    s.box((180,13.32,z),(.18,2.87,9.97),"clad",rng.choice(SHEETS))
                continue
            for side in (-1,1):
                if (a,z,side) in ((108,-21,1),(156,-41,-1),(156,9,-1)):
                    continue
                s.box((a+12,13.33,z+side*2.49),(.07,2.62,4.85),"glass",rng.choice(GLAZING))
            s.box((a+12,13.34,z),(.12,2.88,.12),"iron",DARK)
        s.box((156,13.09,z),(.18,2.24,9.96),"clad",rng.choice(SHEETS))
    for a in (108,120,156,168):
        for z in (-66.24,14.24):
            tri=[(a,11.91,z),(a+12,11.91,z),(a+12,14.66,z)]
            for pts in (tri,tri[::-1]):s.face(pts,"clad",rng.choice(SHEETS))
            s.beam(tri[0],tri[2],.16,.15,"iron",OXIDE)
    for x in (120,168):
        s.box((x,14.63,-26),(.35,.23,80.6),"iron",STEEL)
    for z in (-60.9,-31,2.7):
        # Ridge ventilators with a dark reveal between their louvres.
        s.box((144,20.81,z),(3.61,1.21,7.5),"iron",SOOT)
        for sign in (-1,1):
            for h in (20.53,20.91,21.29):
                s.box((144+sign*1.95,h,z),(.43,.083,7.67),"clad",GALV)
        s.box((144,21.52,z),(4.51,.19,8),"clad",CREAM)


def _dock(s,rng):
    # Dock lips, toe guards, roller shutters, sliding steel surrounds and
    # rain canopies on cantilevered frames. The centre bay is at grade.
    for x in (120,168):
        s.box((x,.57,17.55),(22.93,1.14,7.04),"wall","bcb7ac")
        s.box((x,1.177,17.59),(23.14,.085,7.11),"crack",PALE)
        s.box((x,1.079,21.14),(23.13,.24,.19),"iron",DARK)
        strips=[x-11.65+i*4.66 for i in range(6)]
        for a in strips:
            s.beam((a,6.11,14.22),(a,6.65,22.09),.15,.33,"iron",OXIDE)
            s.beam((a,8.14,14.12),(a,6.48,20.26),.092,.096,"iron",STEEL)
        for n,a in enumerate(strips[:-1]):
            if n==1 and x==120:
                # The last torn sheet hangs from the header.
                s.beam((a+2.33,6.29,14.25),(a+2.33,5.27,16.7),4.5,.125,"clad",GALV)
            else:
                s.beam((a+2.33,6.37,14.12),(a+2.33,6.91,22.17),
                       4.64,.128,"clad",rng.choice(SHEETS))
        s.box((x,6.7,22.11),(23.5,.37,.16),"iron",SEA)
        s.box((x,6.91,22.19),(23.63,.065,.13),"iron",GALV)
        for side in (-1,1):
            z=19.1
            s.box((x+side*11.42,1.27,z),(.22,.24,3.84),"iron",OXIDE)
            s.railing((x+side*11.42,1.27,16.3),(x+side*11.42,1.27,20.92))
        for k,d in enumerate((-4.7,4.7)):
            bay=x+d
            number=1+k+2*int(x>150)
            s.box((bay,1.23,19.91),(3.45,.07,2.37),"plate",STEEL)
            s.box((bay,1.106,21.245),(3.59,.25,.15),"iron",SOOT)
            _hazard(s,bay,.982,21.327,3.54,.244,8)
            s.box((bay,6.94,22.25),(2.16,1.25,.105),"paint",DARK)
            s.label((bay,6.94,22.321),f"D {number:02d}",.95)
            s.box((bay,6.145,16.27),(1.71,.145,.47),"iron",DARK)
            s.box((bay,6.063,16.27),(1.57,.04,.36),"lamp" if number==3 else "glass",CREAM,False)
            for sign in (-1,1):
                dx=bay+sign*2.03
                s.box((dx,.79,21.25),(.39,.81,.34),"iron",COAL)
                s.box((dx,1.01,21.435),(.32,.13,.05),"paint",YELLOW,False)
                # High steel bollard with a darker rubber band.
                s.tube((dx,1.16,16.3),(dx,2.4,16.3),.147,"iron",YELLOW,True,8)
                s.tube((dx,1.94,16.3),(dx,2.16,16.3),.152,"iron",DARK,False,8)
                _strip(s,dx,21.65,dx,34.62,.016,.112,PALE)
                _strip(s,dx,35.13,dx,37.6,.017,.111,PALE)
                _strip(s,dx,37.6,dx-sign*.86,37.6,.017,.111,PALE)
                _strip(s,dx,16.3,dx,20.61,1.23,.073,SAFETY)
            for n in range(6):
                _strip(s,bay-1.85+n*.58,21.66,bay-1.23+n*.58,22.35,.013,.27)
    # Entry guides taper out to the apron. Rounded turn protects the pad.
    for sign in (-1,1):
        _strip(s,144+sign*8.7,43,144+sign*6.33,14.62,.018,.173)
        for section in range(14):
            z0=13.87-section*5.693
            length=5.68 if section%4 else 4.72
            _strip(s,144+sign*6.33,z0,144+sign*6.33,z0-length,.104,.121,
                   SAFETY if section%3 else "d6a349")
        _strip(s,144+sign*2.26,41.43,144+sign*2.26,38.53,.016,.077,PALE)
        _strip(s,144+sign*2.26,38.53,144+sign*1.56,38.53,.016,.077,PALE)
        for n in range(9):
            _strip(s,144+sign*5.76,9.5-8.55*n,144+sign*5.76,5.16-8.55*n,.105,.093,CREAM)
    # Two high service lamp arms over the team numbers.
    for x in (137.3,150.7):
        s.beam((x,11.81,14.39),(x,12.55,15.83),.068,.07,"iron",OXIDE)
        s.box((x,12.56,15.85),(.92,.29,.45),"iron",DARK)
        s.box((x,12.406,15.85),(.79,.043,.38),"glass",CREAM,False)
    # A pitched pack ramp at the outside end of berth four.
    s.beam((178.15,1.14,21.28),(178.15,-.06,29.9),2.46,.18,"plate",STEEL)
    for x in (176.94,179.36):
        s.beam((x,1.26,21.24),(x,.089,29.9),.155,.22,"iron",OXIDE)


def _mezzanines(s,rng):
    # West picking gallery. A long slot in the rails is intentional so a
    # flight can enter the office, cross the deck, then dive under the stairs.
    s.catwalk(114.36,-26.12,5.32,11.84,60.2,False)
    for z in range(-56,5,10):
        for x in (109.12,119.8):
            s.box((x,2.58,z),(.23,5.17,.24),"iron",OXIDE)
        s.ibeam((108.36,4.8,z),(120.36,4.8,z),.23,.42,STEEL)
        s.beam((119.75,3.31,z),(117.87,4.84,z),.14,.19,"iron",STEEL)
    for a,b in ((-56,-34),(-28,-14),(-8,4)):
        s.railing((120.17,5.32,a),(120.17,5.32,b))
        s.box((120.22,5.37,(a+b)*.5),(.11,.14,b-a),"iron",YELLOW)
    for z in (-56.09,3.88):
        s.railing((108.5,5.32,z),(116.74 if z>0 else 120.1,5.32,z))
    s.stairs(118.16,12.24,0,28,-1,2.38)
    # Suspended service office, taken apart between two broken windows.
    for z in (-48.27,-35.93):
        s.box((114.2,5.87,z),(11.61,1.11,.16),"green",TEAL)
        s.window((114.2,7.66,z),11.36,2.39,False,rng)
        s.box((114.2,9.07,z),(11.71,.38,.19),"clad",CREAM)
    s.box((119.98,5.83,-43.59),(.18,1,9.52),"green",GALV)
    s.window((119.98,7.61,-43.59),9.43,2.45,True,rng)
    s.box((114.23,9.31,-44.61),(11.86,.19,7.94),"clad",GALV)
    s.beam((108.31,9.34,-37.92),(112.52,8.6,-37.92),4.1,.131,"clad",PALE)
    s.box((120.28,9.12,-41.94),(.22,.75,11.82),"green",SEA)
    s.label((120.43,9.15,-41.94),"DISPATCH",.53,90)
    s.box((110.58,5.83,-45.66),(1.4,1.01,3.35),"iron",STEEL)
    s.box((110.58,6.35,-45.66),(1.53,.08,3.51),"plate",PALE)
    s.ladder(111.9,-55.81,.12,5.61)
    # East gallery lands flush with the long bridge above the service road.
    s.catwalk(168.36,-52.63,7.6,15.92,26.82,False)
    for x in (160.63,176.11):
        for z in (-65.6,-56,-46,-39.4):
            s.box((x,3.74,z),(.31,7.49,.32),"iron",STEEL)
            s.beam((x,4.84,z),(x+(-1 if x>170 else 1)*2.09,7.21,z),.18,.18,"iron",OXIDE)
    for x in (160.54,176.18):
        for a,b in ((-65.7,-54.38),(-47.4,-39.3)):
            s.railing((x,7.6,a),(x,7.6,b))
    s.railing((160.56,7.6,-39.39),(171.6,7.6,-39.39))
    s.stairs(174,-27.42,0,40,-1,2.39)
    s.ladder(166.8,-39.03,.14,7.99)


def _crane(s):
    # Overhead twin girders carry a rolling trolley and hanging C hook.
    for z in (-27.31,-24.69):
        s.ibeam((133.29,14.22,z),(154.71,14.22,z),.65,1.06,YELLOW)
        s.box((144,14.86,z),(21.45,.13,.13),"iron",DARK)
        for x in (133.68,154.32):
            s.box((x,13.78,z),(.94,.51,1.46),"iron",STEEL)
            s.tube((x-.49,13.76,z),(x+.49,13.76,z),.23,"iron",DARK,True,10)
    s.box((144,14.23,-24.28),(6.32,.83,.12),"paint",DARK)
    s.label((144,14.23,-24.18),"SWL   25 t",.64)
    s.catwalk(143.93,-28.33,14.66,20.04,1.14)
    s.box((149.92,15.11,-26),(2.52,.38,3.77),"green",YELLOW)
    s.tube((149.1,15.55,-26),(150.8,15.55,-26),.43,"iron",STEEL,True,14)
    for x in (149.48,150.35):
        for z in (-26.31,-25.69):
            s.beam((x,15.11,z),(x,8.34,z),.054,.054,"iron",COAL)
    s.box((149.92,8.05,-26),(1.74,.85,1.15),"iron",DARK)
    _hazard(s,149.92,7.66,-25.409,1.71,.77,4)
    s.tube((149.92,7.64,-26),(149.92,7.01,-26),.19,"iron",STEEL,True,8)
    hook=[(149.92,7.08,-26),(149.47,6.74,-26),(149.45,6.27,-26),
          (149.79,5.95,-26),(150.33,5.98,-26),(150.65,6.47,-26)]
    for p,q in zip(hook,hook[1:]):s.beam(p,q,.25,.21,"iron",OXIDE)
    # Hanging operator cab and glazed corner posts.
    s.box((135.3,11.17,-25.94),(2.45,1.04,2.54),"green",YELLOW)
    s.box((135.3,12.37,-25.94),(2.33,1.39,2.45),"glass","759697")
    s.box((135.3,13.17,-25.94),(2.63,.28,2.76),"iron",OXIDE)
    for sign in (-1,1):
        for z in (-27.17,-24.71):
            s.box((135.3+sign*1.16,12.86,z),(.11,2.48,.13),"iron",DARK)


def _coil(s,x,y,z,r,inner,depth,tint):
    """Open centre with a physical inner surface and rims on both ends."""
    a,b=(x,y,z-depth/2),(x,y,z+depth/2)
    n=20
    s.tube(a,b,r,"iron",tint,True,n,caps=False)
    s.tube(a,b,inner,"iron",DARK,True,n,caps=False,inside=True)
    for sign in (-1,1):
        zz=z+sign*depth/2
        def pt(radius,j):
            return (x+cos(j*tau/n)*radius,y+sin(j*tau/n)*radius,zz)
        for j in range(n):
            face=[pt(inner,j),pt(r,j),pt(r,j+1),pt(inner,j+1)]
            s.face(face if sign==1 else face[::-1],"plate",tint)
        p=z+sign*depth*.295
        s.tube((x,y,p-.081),(x,y,p+.081),r+.022,"iron",SOOT,True,n,caps=False)
    for d in (-.48,.48):
        s.box((x+r*d,.25,z),(.48,.49,depth+.24),"iron",OXIDE)


def _rollers(s):
    # Decommissioned roll stands. The steel coils are hollow end-to-end.
    for x in (124.83,165.6):
        for z in (-46.75,-39.3) if x<130 else (-23.61,-17.55):
            s.box((x,.44,z),(7.32,.78,3.79),"wall","a19f93")
            for side in (-1,1):
                xx=x+side*2.82
                s.box((xx,3.54,z),(1.22,6.07,2.73),"green",TEAL)
                s.box((xx,2.1,z),(1.53,1.69,2.95),"iron",OXIDE)
                s.tube((xx,6.26,z),(xx,7.94,z),.55,"iron",STEEL,True,12)
                s.tube((xx,7.94,z),(xx,8.24,z),.73,"iron",DARK,True,12)
                s.box((xx,4.88,z+1.41),(1.03,1.04,.18),"iron",DARK)
            s.box((x,6.33,z),(7.67,.91,3.02),"green",STEEL)
            s.box((x,5.74,z+1.51),(6.71,.48,.2),"iron",DARK)
            _hazard(s,x,5.5,z+1.619,6.69,.46,12)
            for h in (1.89,4.77):
                s.tube((x-3.8,h,z),(x+3.8,h,z),.849,"plate",GALV,True,16)
                for side in (-1,1):
                    xx=x+side*3.9
                    s.tube((xx-.28,h,z),(xx+.28,h,z),.36,"iron",OXIDE,True,8)
    for k,z in enumerate((-11,-4.31,2.38)):
        _coil(s,125.44,2.47,z,2.33,1.21,4.08, (STEEL,GALV,OXIDE)[k])
    for x in (129.28,176.9):
        s.box((x,1.36,9.47),(2.41,2.72,1.23),"green",STEEL)
        for h in (1.88,2.04,2.2):
            s.box((x,h,10.108),(2.1,.07,.078),"iron",DARK)


def _ruin(s,rng):
    """Part of the sheet mill has fallen toward the former east wall."""
    s.box((192.48,.028,-31),(25.02,.101,70),"crack","c4bca2")
    for z in range(-66,5,10):
        # Each rafter was independently fractured rather than scaled down.
        s.box((180.7,8.99,z),(1.56,.51,.6),"iron",OXIDE)
        if z<=-36:
            s.box((205,5.19,z),(.64,10.39,.69),"wall","c8c0aa")
            s.ibeam((180.56,9.48,z),(205,10.64,z),.37,.51,OXIDE)
            s.beam((180.3,8.73,z),(205,8.76,z),.19,.19,"iron",STEEL)
            for j in range(6):
                x=181+j*4
                h=9.61+j*.192
                s.beam((x,8.77,z),(x+2,h,z),.083,.13,"iron",STEEL)
                s.beam((x+2,h,z),(x+4,8.77,z),.083,.13,"iron",STEEL)
        elif z==-26:
            s.ibeam((180.3,9.3,z),(196.5,6.36,z),.4,.64,OXIDE)
            s.ibeam((196.5,6.36,z),(205.05,1.95,z+.87),.37,.61,STEEL)
            s.beam((181,8.67,z),(196,5.72,z),.19,.18,"iron",DARK)
            for j in range(6):
                s.beam((181+j*2.5,8.68-j*.487,z),(182+j*2.5,9.07-j*.46,z),.093,.13,"iron",STEEL)
        elif z==-16:
            s.ibeam((180.3,9.49,z),(188.35,4.87,z-.35),.37,.62,OXIDE)
            s.ibeam((197.4,1.22,z+5.25),(204,3.07,z-1.6),.43,.61,STEEL)
            s.beam((206.43,.11,z),(203.34,6.13,z+1.41),.63,.81,"wall",CREAM)
        elif z==-6:
            s.ibeam((180.3,9.5,z),(189.45,1.19,z+3.2),.36,.61,STEEL)
            s.ibeam((196.4,.42,z+1.5),(205.8,7.42,z+3.4),.32,.62,OXIDE)
            s.box((205.11,3.75,z),(.72,7.51,.63),"wall","aca497")
        else:
            s.box((205.11,4.64,z),(.82,9.29,.74),"wall",CREAM)
            s.ibeam((180.22,9.34,z),(205.22,8.87,z),.26,.53,OXIDE)
        s.box((205,.88,z),(1.13,1.79,1.15),"wall","b7b2a4")
    for z in (-61,-51,-41):
        _roof(s,180.12,9.72,186.37,10.03,z,9.97,GALV)
        _roof(s,199.48,10.64,205.43,10.92,z,9.97,rng.choice(SHEETS))
        if z!=-51:
            _roof(s,186.38,10.04,199.46,10.64,z,9.97,rng.choice(SHEETS))
        if z!=-51:
            s.box((205,2.52,z),(.41,5.07,9.49),"brick","c8b9a1")
        s.window((205,7.43,z),9.38,4.54,True,rng)
        s.box((205,10.16,z),(.34,.91,9.6),"green",STEEL)
    # The downturned last strips grow shorter as they approach the break.
    for k in range(15):
        x=180.95+k*1.647
        length=rng.uniform(3.4,8.66) if 187<x<200 else rng.uniform(6.74,12.1)
        top=9.89+(x-180)*.05
        drop=(1.24+max(0,x-185)*.37)*length/10
        s.beam((x,top,-35.94),(x,top-drop,-35.94+length),1.636,.135,"clad",rng.choice(SHEETS))
    # A remnant brick wall dissolves into individual loose courses and blocks.
    # The transfer opening at -31 and a three-metre gate at -11 remain clear.
    for z0,z1,h in ((-26,-16,3.6),(-7,4,7.46)):
        n=14
        dz=(z1-z0)/n
        for j in range(n):
            z=z0+(j+.5)*dz
            height=max(.39,round((h*((j+.38)/n)+rng.uniform(-.8,1.05))/.19)*.19)
            s.box((205,height/2,z),(.42,height,dz-.005),"brick",rng.choice((PALE,CREAM,"bda693")))
            if j%2:
                s.box((205,height+.091,z),(.41,.185,dz*.59),"brick",CREAM,True,yaw(rng.uniform(-.14,.14)))
    # At the front, dismantled machine-bay gates frame the giant ring.
    for x,w,h in ((183.7,7.17,6.1),(201.32,7.31,4.19)):
        s.box((x,h/2,4),(w,h,.44),"brick","cabca4")
        s.box((x,.59,4),(w+.2,1.11,.63),"wall",GALV)
        for j in range(7):
            t=1.76*(abs(j-3)/3)+rng.uniform(.2,.73)
            s.box((x+(j-3)*w/7,h+t*.5,4),(w/7-.009,t,.46),"brick","c2bca8")
    s.box((192.39,8.97,4.34),(11.44,.81,.18),"paint",SOOT)
    s.label((192.39,8.97,4.45),"MILL DRIVE",.63)
    for x in (187.44,197.48):
        s.box((x,4.42,4),(.42,8.9,.52),"iron",OXIDE)
        s.beam((x,6.48,4),(x+(1.68 if x<191 else -1.68),8.93,4),.24,.22,"iron",STEEL)
    # Broken east and west roof shoulders leave a vertical slot over the drive.
    for k,(z,lo,hi) in enumerate(((-21,188,197),(-11,186.36,199.01),(-1,187.74,199.84))):
        _roof(s,180.34,9.61,lo,5.12-k*1.44,z,9.94,rng.choice(SHEETS))
        _roof(s,hi,1.21+k,205.12,2.39+k*2.41,z,9.83,"98826e")
    # The steel drive ring has a genuine opening across the full depth.
    _coil(s,192.34,4.42,-17.32,4.02,2.79,1.74,OXIDE)
    for k in range(32):
        a=k*tau/32
        axes=((cos(a),sin(a),0),(-sin(a),cos(a),0),Z)
        s.box((192.34+4.16*cos(a),4.42+4.16*sin(a),-17.32),(.41,.39,1.27),"iron",
              STEEL if k%4 else OXIDE,True,axes)
    # An old split flange. Bolts and two surviving painted sectors explain
    # the machinery without putting anything across the circular gap.
    for side in (-1,1):
        z=-17.32+side*.877
        for j in range(20):
            a,b=tau*j/20,tau*(j+1)/20
            def point(angle,r):
                return (192.34+cos(angle)*r,4.42+sin(angle)*r,z)
            face=[point(a,3.04),point(a,3.78),point(b,3.78),point(b,3.04)]
            color=YELLOW if j in (2,3,12) else ("a74825" if j%3 else "834732")
            s.face(face if side>0 else face[::-1],"iron",color,False)
            p=point((a+b)*.5,3.44)
            if side>0:
                s.tube(p,add(p,(0,0,.119)),.126,"iron",DARK,False,6)
    for x in (189.19,195.49):
        s.box((x,1.08,-17.32),(1.53,2.14,3.01),"wall","b7ae97")
        s.tube((x,2.17,-18.85),(x,2.17,-15.83),.5,"iron",DARK,True,10)
    # North-facing cut and overhead transfer shaft.
    for x in (184.07,200.91):
        s.box((x,4.97,-66),(7.8,9.95,.35),"green",STEEL)
    s.box((192.51,8.53,-66),(9.44,3.02,.4),"iron",OXIDE)
    for i in range(3):
        _pipe(s,(180.24,7.9,-62.8+i*1.17),(205,7.9,-62.8+i*1.17),.26+(i==0)*.16,STEEL,2)
    # Collapsed panels and individual chunks collect at the base of the wall.
    for x,z,rx,rz,n in ((184,-8,3.06,7,31),(201,-18,3.56,7.4,51),(203,.1,2.67,3.3,27)):
        for _ in range(n):
            length=rng.uniform(.21,1.88)
            height=length*rng.uniform(.16,.47)
            p=(x+rng.uniform(-rx,rx),rng.uniform(.08,.49)+height*.25,z+rng.uniform(-rz,rz))
            axes=yaw(rng.uniform(-pi,pi))
            bend=rng.uniform(-.54,.54)
            u,v,w=axes
            tilt=(u,add(mul(v,cos(bend)),mul(w,sin(bend))),sub(mul(w,cos(bend)),mul(v,sin(bend))))
            s.box(p,(length,height,length*rng.uniform(.31,.83)),rng.choice(("brick","wall","crack")),
                  rng.choice(("bbbbac","cdc5b0","b8b199")),True,tilt)
    # Bent lengths of exposed steel along the original front footing.
    for x in (185.1,186.4,199.04,202.44):
        h=rng.uniform(5.1,6.29) if x>190 else rng.uniform(7,8.56)
        s.beam((x,h-.75,4),(x+.24,h+.74,4.13),.046,.046,"iron",OXIDE)
        s.beam((x+.24,h+.74,4.13),(x-.59,h+1.12,4.28),.048,.048,"iron",OXIDE)


def _coil_shed(s,rng):
    # Across the fire road, a low receiving shed frames the approach to
    # the mill. Corrugated panels and an open steel gable contrast the brick.
    s.box((144,.019,-114),(64,.118,36.12),"floor","dbd7c7")
    for x in (112,176):
        for z in range(-132,-95,9):
            s.box((x,6.03,z),(.53,12.05,.52),"iron",OXIDE)
            s.box((x,1.12,z),(.84,2.24,.84),"wall",STEEL)
        for z in (-127.5,-118.5,-109.5,-100.5):
            if z not in (-109.5,-127.5):
                s.box((x,3.56,z),(.28,7.12,8.66),"green",GALV)
                s.box((x,.61,z),(.41,1.21,8.67),"wall",PALE)
            s.window((x,9.28,z),8.58,4.03,True,rng)
            s.box((x,11.61,z),(.4,.72,8.82),"iron",TEAL)
        s.box((x,6.87,-114),(.38,.41,36.52),"iron",OXIDE)
    for z in (-132,-96):
        sign=-1 if z==-132 else 1
        for x in (114,128,136,152,160,174):
            s.box((x,5.87,z),(.42,11.76,.57),"iron",STEEL)
        for x,w in ((114,3.62),(132,7.87),(156,7.87),(172,7.91)):
            s.box((x,4.26,z),(w,8.52,.39),"clad",rng.choice(SHEETS))
            s.box((x,1.43,z),(w,2.86,.46),"brick",CREAM)
        # Left and centre rolling doors at grade. The south transfer door
        # above the right opening is level with the overhead bridge.
        s.box((122,7.8,z),(11.98,1.43,.32),"iron",OXIDE)
        s.box((144,7.8,z),(15.98,1.43,.32),"green",TEAL)
        s.label((144,7.89,z+sign*.194),"COIL  STORE",1.04,0 if sign==1 else 180)
        if z==-132:
            s.box((164,4.26,z),(8,8.52,.41),"green",STEEL)
            s.window((164,10.08,z),7.91,2.91,False,rng)
        else:
            s.box((164,3.68,z),(7.99,7.36,.41),"clad",STEEL)
            s.box((167.55,9.48,z),(1.21,4.18,.44),"clad",PALE)
        for x,w in ((120,15.4),(132,7.49),(144,15.4),(156,7.48),(172,7.46)):
            s.window((x,10.08,z),w,2.91,False,rng)
        s.box((144,11.81,z),(64.31,.54,.58),"iron",OXIDE)
        for x in (112,176):
            s.beam((x,11.99,z),(144,16.74,z),.38,.4,"iron",OXIDE)
            tri=[(x,12.07,z),(144,12.07,z),(144,16.71,z)]
            for face in (tri,tri[::-1]):s.face(face,"clad",GALV)
        for x in (132,156):
            s.box((x,4.28,z+sign*.227),(5.17,3.03,.13),"paint",DARK)
            s.label((x,4.31,z+sign*.314),"A" if x<144 else "B",2.58,0 if sign==1 else 180)
    for z in (-123,-114,-105):
        for side in (-1,1):
            x=144+side*16
            s.box((x,5.9,z),(.49,11.8,.52),"iron",OXIDE)
            s.box((x,.87,z),(.79,1.75,.82),"wall",GALV)
            s.ibeam((x,11.67,z),(144,11.67,z),.28,.51,STEEL)
            s.ibeam((x,14.26,z),(144,16.64,z),.26,.37,STEEL)
            s.beam((x,14.26,z),(x,11.56,z),.14,.15,"iron",STEEL)
            s.beam((144+side*32,11.94,z),(x,14.26,z),.27,.29,"iron",OXIDE)
            s.beam((144+side*32,11.66,z),(x,11.66,z),.27,.29,"iron",OXIDE)
            for j in range(4):
                d=side*j*4
                s.beam((144+d,11.72,z),(144+d+2*side,16.27-j*.6,z),.16,.17,"iron",DARK)
                s.beam((144+d+2*side,16.27-j*.6,z),(144+d+side*4,11.72,z),.16,.17,"iron",DARK)
        s.box((144,14.11,z),(.21,4.86,.19),"iron",OXIDE)
    for z in (-127.5,-118.5,-109.5,-100.5):
        for i in range(8):
            if (i in (3,4) and z==-118.5) or (i==6 and z==-100.5): continue
            x0=111.64+i*8.09
            x1=x0+8.073
            h=lambda x:16.93-abs(x-144)*.147
            _roof(s,x0,h(x0),x1,h(x1),z,8.97,rng.choice(SHEETS))
    for x in (164,169.34):
        s.box((x,3.73,-104.61),(.29,7.41,.29),"iron",STEEL)
    s.catwalk(166.24,-100.6,7.6,12.51,9.2,False)
    s.railing((172.43,7.6,-104.94),(172.43,7.6,-96.04))
    s.railing((163.36,7.6,-105.1),(172.43,7.6,-105.1))
    s.railing((160.1,7.6,-104.94),(160.1,7.6,-96.04))
    s.stairs(161.88,-116.94,0,40,1,2.34)
    for x,z,r in ((120,-103,2.88),(120,-111,2.88),(120,-119,2.88),
                  (132,-102.5,2.15),(132,-124,2.15),(156,-127,1.98),
                  (168,-124.5,2.34),(168,-117,2.34)):
        _coil(s,x,r+.1,z,r,r*.51,4.78,rng.choice((OXIDE,STEEL,GALV)))
    for x in (137.34,150.66):
        _strip(s,x,-131.72,x,-96.09,.095,.13,PALE)
    for x in (135.29,152.71):
        for z in (-75.27,-92.08):
            s.box((x,.48,z),(3.52,.94,.62),"wall","c2bcae")
            s.box((x,.69,z+.336),(3.52,.39,.07),"paint",DARK,False)
            _hazard(s,x,.51,z+.38,3.46,.36,8)


def _bridge(s):
    # No diagonal or cross tie pierces the lengthwise centre. Two open
    # panels on each side support banked entries from the street below.
    x=163.3
    s.catwalk(x,-81,7.6,5.39,30,False)
    for side in (-1,1):
        a=x+side*2.56
        for h in (7.22,11.1):
            s.ibeam((a,h,-96),(a,h,-66),.29,.53,OXIDE)
        for j in range(7):
            z=-96+5*j
            s.box((a,9.29,z),(.19,3.79,.22),"iron",STEEL)
            if j in (1,3,4):
                s.beam((a,7.55,z),(a,11.03,z+5),.16,.16,"iron",STEEL)
                s.beam((a,11.03,z),(a,7.55,z+5),.16,.16,"iron",STEEL)
                s.box((a+side*.123,8.04,z+2.5),(.108,1.03,4.97),"clad",GALV)
            if j in (1,5):
                s.box((a,3.71,z),(.36,7.31,.41),"iron",STEEL)
                s.box((a,.9,z),(.79,1.82,.81),"wall",CREAM)
                s.beam((a,4.49,z),(a,7.16,z+(2.63 if j==1 else -2.63)),.22,.28,"iron",OXIDE)
        _pipe(s,(a+side*.43,6.81,-96.27),(a+side*.43,6.81,-65.73),.31,TEAL,5)
        s.railing((a,7.62,-95.86),(a,7.62,-66.14))
    for z in range(-96,-65,5):
        s.box((x,7.19,z),(5.51,.34,.24),"iron",OXIDE)
        s.box((x,11.16,z),(5.51,.23,.24),"iron",OXIDE)
    for z in (-93.51,-88.51,-78.51,-73.51):
        s.box((x,11.44,z),(5.89,.18,4.98),"clad",GALV)
    for z in (-88.26,-73.87):
        s.box((160.51,10.46,z),(.16,1.25,4.41),"green",DARK)
        s.label((160.4,10.49,z),"04",.94,-90)


def _extraction(s):
    # Paired cyclone separators, access decks, twin trunking and a common
    # suction duct feed the north receiving shed. A vertical service gap
    # between the pedestal frames is large enough for the quad.
    for z in (-121.67,-105.41):
        x=194.36
        for dx in (-3.13,3.13):
            for dz in (-3.13,3.13):
                a,b=x+dx,z+dz
                s.box((a,6.31,b),(.36,12.66,.37),"iron",OXIDE)
                s.box((a,.93,b),(.84,1.86,.84),"wall",CREAM)
                s.beam((a,8.54,b),(x,12.33,b),.24,.28,"iron",STEEL)
                s.beam((a,8.54,b),(a,12.33,z),.24,.28,"iron",STEEL)
            s.ibeam((x+dx,12.32,z-3.33),(x+dx,12.32,z+3.33),.38,.67,STEEL)
        s.tube((x,3.47,z),(x,5.61,z),.72,"iron",OXIDE,True,12)
        s.tube((x,5.61,z),(x,12.64,z),.72,"green",GALV,True,22,3.67)
        s.tube((x,12.64,z),(x,20.3,z),3.67,"green",GALV,True,22)
        s.tube((x,20.3,z),(x,21.47,z),3.67,"iron",OXIDE,True,22,1.68)
        s.tube((x,21.47,z),(x,26.82,z),1.67,"iron",SEA,True,18)
        for h in (12.46,16.32,20.18):
            s.tube((x,h,z),(x,h+.22,z),3.79,"iron",DARK,True,22)
        for h in (22.13,25.98,26.71):
            s.tube((x,h,z),(x,h+.26,z),1.79,"iron",CREAM,True,18)
        for i in range(11):
            a=i*tau/11
            xx,zz=x+cos(a)*3.67,z+sin(a)*3.67
            s.box((xx,16.39,zz),(.12,7.8,.12),"iron",STEEL)
        _pipe(s,(176,10.79,z),(184.22,10.79,z),.97,STEEL,3)
        _pipe(s,(184.22,10.79,z),(184.22,18.77,z),.97,TEAL,2)
        _pipe(s,(184.2,18.77,z),(192.21,18.77,z),.97,STEEL,3)
        s.box((183.94,5.01,z),(.48,10.02,.49),"iron",OXIDE)
        s.beam((183.94,6.83,z),(180.57,10.11,z),.19,.22,"iron",STEEL)
    s.catwalk(200,-113.54,12.61,2.54,25.62)
    for z in (-125.7,-114.61,-101.31):
        s.box((200,6.22,z),(.31,12.44,.31),"iron",STEEL)
        s.beam((200,9.08,z),(197.46,12.21,z),.22,.25,"iron",OXIDE)
    s.ladder(200,-100.41,.1,13.29)
    _pipe(s,(194.36,24.7,-120.31),(194.36,24.7,-106.55),.77,OXIDE,5)


def _skip(s,x,z,rng):
    # Trapezoidal scrap bin with an open top and bent sheet cutoffs.
    s.box((x,.145,z),(2.41,.23,4.27),"iron",DARK)
    for side in (-1,1):
        s.box((x+1.16*side,1.14,z),(.119,1.88,4.38),"green",SEA)
        s.box((x+1.16*side,2.12,z),(.22,.19,4.66),"iron",OXIDE)
        for off in (-1.84,-.93,0,.93,1.84):
            s.box((x+1.237*side,1.1,z+off),(.114,1.79,.136),"iron",STEEL)
        s.beam((x,.208,z+2.08*side),(x,2.12,z+2.31*side),2.41,.095,"green",TEAL)
        s.box((x,2.13,z+side*2.32),(2.5,.16,.17),"iron",STEEL)
    s.box((x,1.01,z+2.27),(2.37,.47,.09),"iron",DARK)
    _hazard(s,x,.8,z+2.325,2.31,.42,6)
    for _ in range(10):
        zz=z+rng.uniform(-1.63,1.63)
        s.beam((x-.97,rng.uniform(.39,2.27),zz),(x+.93,rng.uniform(.61,2.3),zz+.26),
               rng.uniform(.31,.88),.12,"clad",rng.choice(SHEETS))


def _utility(s):
    # Cooling-water mains feed the two outer aisles above the west transfers.
    for z in (-58,-46,-36,-26,-16,-6,4):
        for x in (100.8,106.1):
            s.box((x,2.94,z),(.26,5.96,.28),"iron",STEEL)
            s.box((x,.66,z),(.62,1.33,.68),"wall","adab9b")
            s.beam((x,4.11,z),(103.6,5.92,z),.15,.18,"iron",OXIDE)
        s.ibeam((100.2,6.03,z),(106.71,6.03,z),.27,.46,OXIDE)
    for x,r,c in ((101.52,.51,SEA),(103.23,.78,GALV),(105.14,.35,OXIDE)):
        y=6.28+r
        _pipe(s,(x,y,-58),(x,y,4.49),r,c,4)
        for z,sign in ((-58,-1),(4.49,1)):
            a=(x,y,z)
            for j in range(1,5):
                t=j*pi/8
                b=(x,y-1.68*(1-cos(t)),z+sign*1.68*sin(t))
                s.tube(a,b,r,"iron",c,True,10)
                a=b
            _pipe(s,a,(x,.22,z+sign*1.68),r,c,1)
            s.box((x,.17,z+sign*1.68),(1.68,.35,1.74),"wall",CREAM)
    # Retained electrical trunk and ceramic cable insulators on the facade.
    for x in (109.68,130.21,157.86,178.56):
        s.tube((x,.23,14.61),(x,5.81,14.61),.114,"iron",STEEL,True,8)
        for y in (8,8.72,9.44):
            s.box((x,y,14.43),(.09,.084,.59),"iron",OXIDE)
            s.tube((x,y+.03,14.69),(x,y+.25,14.69),.089,"iron",CREAM,True,6)
    for left,right in ((109.68,130.21),(157.86,178.56)):
        for y in (8.12,8.84,9.56):
            a=(left,y,14.69)
            for j in range(1,9):
                t=j/8
                b=(left+(right-left)*t,y-1.19*4*t*(1-t),14.69)
                s.beam(a,b,.038,.038,"iron",COAL)
                a=b


def _dressing(s,rng):
    _utility(s)
    for x,z in ((182.47,22.5),(186.01,19.61),(203.11,-74.69),(99.11,-103.82)):
        _skip(s,x,z,rng)
    # Offcut racks in the lower gallery. The middle aisle stays open.
    for z in (-44,-39,-16):
        x=109.63
        for a in (-.78,.78):
            for b in (-1.75,1.75):
                s.box((x+a,1.92,z+b),(.103,3.78,.103),"iron",STEEL)
        for i in range(3):
            y=.32+i*1.09
            s.box((x,y,z),(1.79,.14,3.73),"iron",OXIDE)
            for j in range(3):
                xx=x+(j-1)*.5
                s.tube((xx,y+.31,z-1.78),(xx,y+.31,z+1.78),.235,"iron",
                       rng.choice((OXIDE,GALV,STEEL)),True,8)
    # Low concrete wheel stops and old loading line revisions.
    for x,z in ((99.76,31.69),(102.53,31.69),(185.11,31.7),(203.5,31.73),(206.11,31.74)):
        s.box((x,.169,z),(1.94,.34,.51),"wall","cec9af")
        for k in (-.58,.58):
            s.box((x+k,.356,z),(.19,.044,.51),"paint",SAFETY,False)
    for i in range(10):
        _strip(s,109.02+i*2.19,40.28,109.02+i*2.19,41.52,.012,.13,PALE)
    # Stacked pallets at the shuttered berth, mixed with rusted bins.
    for x,z,n in ((122.49,16.39,6),(124.24,16.46,4),(127.33,18.21,3),(160.1,18.42,4)):
        for j in range(n):
            h=1.26+j*.182
            angle=rng.uniform(-.068,.068)
            axes=yaw(angle)
            for dx in (-.59,.59):
                s.box((x+dx,h+.014,z),(.146,.137,1.22),"wall","aa9169",True,axes)
            for dz in (-.48,-.16,.16,.48):
                s.box((x,h+.117,z+dz),(1.48,.067,.262),"wall","b19d76",True,axes)
    for x,z in ((162.76,-122.1),(126.79,-100.32),(154.58,-100.2),(114.1,-127.73)):
        for i in range(4):
            xx,zz=x+.71*(i%2),z+.71*(i//2)
            s.tube((xx,.071,zz),(xx,1.02,zz),.322,"red",rng.choice((OXIDE,STEEL,TEAL)),True,10)
            for h in (.27,.78):
                s.tube((xx,h,zz),(xx,h+.052,zz),.338,"iron",DARK,False,8,caps=False)
    # Exposure tears and vegetation are kept out of the remaining aperture.
    for x,z,rx,rz,n in ((109.16,26.53,.59,4.1,53),(179.56,31.42,1.76,3.2,39),
                        (100.16,-24.68,.46,13.39,61),(110.74,-72.31,4.3,1.59,29),
                        (181.94,-16.51,.84,14.9,66),(201.11,-21.56,2.73,7.7,82),
                        (199.39,.18,2.61,4.97,61),(194.34,-103.84,3.6,1.78,41),
                        (120.86,-134.82,8.61,1.11,28),(172.99,-122.14,1.94,7.54,40),
                        (106.41,12.28,1.57,2.36,57),(191.29,29.27,3.61,.31,35)):
        for _ in range(n):
            xx,zz=x+rng.uniform(-rx,rx),z+rng.uniform(-rz,rz)
            h=rng.uniform(.21,1.18)
            base=(xx,.037,zz)
            tilt=rng.uniform(-.17,.17)
            color=rng.choice(("939b5e","b0a972","7c8947","c8b678"))
            a=rng.uniform(0,pi)
            for direction in (a,a+pi/2):
                side=(sin(direction)*h*.72,0,cos(direction)*h*.72)
                left,right=sub(base,side),add(base,side)
                up=(tilt,h,.073)
                s.face([left,right,add(right,up),add(left,up)],"tuft",color,False,
                       [(.197,.88),(.489,.88),(.489,.755),(.197,.755)])


def _age(s,rng):
    # Ivy colonizes the joints and shaded edges. Keep signs and flying
    # gaps legible. These are the same plant cards used at the turbine hall.
    for x,y,z,h,w,n in ((133.11,.02,14.38,5.86,.96,5),(134.57,.02,14.38,1.87,.77,4),
                        (154.87,.02,14.38,3.18,.95,5),(130.72,6.79,22.23,-1.78,.65,4),
                        (159.05,6.76,22.21,-1.25,.68,4),(172.47,.01,-95.72,4.08,.83,4),
                        (184.23,.09,4.38,3.59,.79,4),(130.9,.09,-65.78,2.37,.79,4)):
        _creeper(s,rng,(x,y,z),Z,h,w,n)
    # Fallen brick, strapping and small scree gather near the column bases.
    for x,z in ((132,4),(156,-6),(132,-16),(156,-26),(132,-36),(156,-56)):
        for _ in range(5):
            a=rng.uniform(0,tau)
            radius=rng.uniform(.71,1.64)
            w=rng.uniform(.09,.38)
            s.box((x+radius*cos(a),.113,z+radius*sin(a)),(w,.071,w*rng.uniform(.3,.58)),
                  "brick",rng.choice((PALE,GALV,OXIDE)),True,yaw(a))
    # Differential settlement and repairs along the dock concrete.
    for side in (-1,1):
        x=144+side*11.34
        _strip(s,x,21.43,x+side*12.69,21.43,.012,.067,SOOT)
        for i in range(4):
            a=x+side*(i*2.94+.26)
            _strip(s,a,21.44,a+side*.25,21.17,.013,.052,DARK)
        for z in (30.02,34.91,36.84):
            a=x+side*rng.uniform(.5,6.19)
            for j in range(6):
                b=a+side*rng.uniform(.24,1.37)
                u=z+rng.uniform(-.31,.31)
                _strip(s,a,z,b,u,.012,.03,SOOT)
                a,z=b,u


def _routes(s):
    s.pads.append(["east","East mill",144,.072,40,0])
    s.views.append(["east",139.1,4.77,41.6,145.5,8.02,8.21,63])
    s.views.append(["east_inside",141.82,4.66,9.81,146.73,8.57,-30.71,73])
    s.views.append(["east_drive",192.41,3.83,8.1,192.29,4.27,-17.17,62])
    s.views.append(["east_link",174.7,13.38,-74.53,158.35,8.56,-92.76,68])
    # Real sphere sweeps through intentionally protected gaps. A hit is
    # required for the last group, to guard against missing collision faces.
    clear=[
        ("launch",(144,.21,40),(144,6,40),.19),
        ("long axis",(144,.59,43),(144,.59,-138),.35),
        ("long axis high",(144,6.47,43),(144,6.47,-138),.33),
        ("road",(96,2.54,-82.5),(209,2.54,-82.5),.44),
        ("west transfer",(96,2.16,-51),(209,2.16,-51),.39),
        ("stairs undercut",(96,1.16,-31),(209,1.16,-31),.28),
        ("picking gallery",(113.65,1.64,-55),(113.65,1.64,3),.29),
        ("office",(114.13,7.16,-51.71),(114.13,7.16,-34),.23),
        ("west loading dock",(115.35,2.21,33),(115.35,2.21,7),.28),
        ("east loading dock",(163.3,2.21,34),(163.3,2.21,-6),.28),
        ("roll stand A",(124.83,3.37,-53),(124.83,3.37,-36.5),.36),
        ("roll stand B",(165.6,3.37,-27),(165.6,3.37,-13),.33),
        ("triple coil",(125.44,2.47,12),(125.44,2.47,-29),.4),
        ("low crane",(144,4.2,10),(144,4.2,-60),.42),
        ("power up",(144,4.2,-51),(144,27,-51),.48),
        ("power crown",(144,27,-51),(144,27,-11),.48),
        ("power drop",(144,27,-11),(144,4.2,-11),.48),
        ("underside",(144,13.53,-49),(144,13.53,-32),.24),
        ("sawtooth exit",(127,8.7,-21),(127,23,-21),.42),
        ("broken glazing",(101,8.33,-31),(115,8.33,-31),.26),
        ("giant ring",(192.34,4.42,13),(192.34,4.42,-32),.41),
        ("ring drop",(192.34,20,-10.41),(192.34,1.72,-10.41),.35),
        ("ruptured mill",(192.34,21,-51),(192.34,2,-51),.36),
        ("link tunnel",(163.3,9.34,-56),(163.3,9.34,-107),.41),
        ("link drop",(163.3,22,-83.5),(163.3,8.59,-83.5),.36),
        ("link side",(147,9.62,-83.5),(173,9.62,-83.5),.36),
        ("north skylight",(144,21.81,-118.5),(144,2.29,-118.5),.4),
        ("north rolled stock",(120,2.98,-88),(120,2.98,-137),.45),
        ("cyclone legs",(194.36,1.49,-99),(194.36,1.49,-129),.34),
        ("cyclone gap",(194.36,21.11,-113.5),(194.36,2,-113.5),.42),
    ]
    stop=[
        ("water main",(103.23,8.83,-31),(103.23,6.46,-31)),
        ("gate cheek",(135.47,3,19),(135.47,3,9)),
        ("shutter",(124.7,3,18),(124.7,3,10)),
        ("dock plate",(115.36,3.19,19.7),(115.36,.77,19.7)),
        ("office window mullion",(111.36,7.12,-51),(111.36,7.12,-41)),
        ("roller",(124.83,1.89,-51),(124.83,1.89,-46.8)),
        ("coil rim",(123.55,2.47,6.21),(123.55,2.47,.98)),
        ("crane runner",(133.7,16.2,-11),(133.7,9.04,-11)),
        ("crane beam",(144,14.32,-19),(144,14.32,-29)),
        ("crane hook",(149.51,6.51,-19),(149.51,6.51,-29)),
        ("roof edge",(133.86,23,-51),(133.86,15,-51)),
        ("ring teeth",(188.91,4.42,-10),(188.91,4.42,-21)),
        ("wing rafter",(192.34,19,-26),(192.34,1,-26)),
        ("bridge rail",(159,8.61,-83.5),(163,8.61,-83.5)),
        ("stock end wall",(156,4.2,-92),(156,4.2,-99)),
        ("separator",(194.36,13,-98),(194.36,13,-106)),
    ]
    for name,a,b,r in clear:s.test("east "+name,a,b,r)
    for name,a,b in stop:s.test("east "+name,a,b,.17,False)
