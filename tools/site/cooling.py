"""Northbank heat rejection and water reclamation district. Metres, +Y up.

The tower's two concrete skins, service decks and equipment are all open meshes
where the drawings leave openings. Variations stay out of both transfer axes.
"""
from math import cos, sin, pi, tau, sqrt, hypot
from random import Random

from mesh import X, Y, Z, add, cross, mul, norm, yaw
from works import CHALK, CREAM, DARK, OXIDE, SAFETY, STEEL, TEAL


TOWER = (-44., -155.)
CLARIFIER = (24., -175.8)
BASE_Y, BASE_R = 9., 32.25
THROAT_Y, THROAT_R = 71., 17.5
TOP_Y = 94.5
K = (BASE_R**2 - THROAT_R**2) / (THROAT_Y - BASE_Y)**2
SIDES = 112
LIFTS = 32
INK = "383e3e"
WEED = "747e64"
PATINA = "698e89"
RUST = "964829"
OCHRE = "eda843"
SLATE = "747b78"
CHROME = "b1b9ac"


def build(site, seed):
    _shell(site, Random(seed ^ 0x21BC))
    _intake(site)
    _access(site)
    _fill(site, Random(seed ^ 0x1D8))
    _clarifier(site)
    _beds(site)
    _pumps(site)
    _headers(site)
    _return(site)
    _routes(site)
    _grid_paint(site, Random(seed ^ 0xA7C))


def radius(h):
    """Outside radius of a single-sheet hyperboloid at height h."""
    return sqrt(THROAT_R**2 + K * (h - THROAT_Y)**2)


def thickness(h):
    return .18+.33*((TOP_Y-h)/(TOP_Y-BASE_Y))**3


def _q(t,h,r,center=TOWER):
    return (center[0] + r*sin(t), h, center[1] + r*cos(t))


def _ring(s,center,ro,ri,base,top,mat,tint,sides=64,solid=True):
    """Annulus with a continuous bore. No cylinder caps across an opening."""
    for i in range(sides):
        t,u = tau*i/sides, tau*(i+1)/sides
        for r,reverse in [(ro,False),(ri,True)]:
            pts=[_q(t,base,r,center),_q(u,base,r,center),_q(u,top,r,center),_q(t,top,r,center)]
            uv=[(r*t,-base),(r*u,-base),(r*u,-top),(r*t,-top)]
            if reverse:
                pts.reverse()
                uv.reverse()
            s.face(pts,mat,tint,solid,uv)
        for h,reverse in [(top,False),(base,True)]:
            pts=[_q(t,h,ro,center),_q(u,h,ro,center),_q(u,h,ri,center),_q(t,h,ri,center)]
            s.face(pts[::-1] if reverse else pts,mat,tint,solid)


def _shell(s,rng):
    # A smooth meridian and continuous circumferential texture coordinates.
    # Slight casting variation, runoff and a darker intake distinguish the lifts.
    levels=[BASE_Y+(TOP_Y-BASE_Y)*j/LIFTS for j in range(LIFTS+1)]
    variation=[rng.uniform(-.042,.018) for _ in range(SIDES)]
    drains=[rng.randint(3,17) if rng.random()<.13 else 0 for _ in range(SIDES)]
    for j,(lo,hi) in enumerate(zip(levels,levels[1:])):
        lift=rng.uniform(-.022,.019)
        for i in range(SIDES):
            a,b=tau*i/SIDES,tau*(i+1)/SIDES
            bright=.78 + lift + variation[i] + rng.uniform(-.014,.014)
            if j<4:
                bright -= .17*(4-j)/4
            if j>=29:
                bright -= .036*(j-28)
            if drains[i]:
                bright -= .108*max(0.,1.-(LIFTS-1-j)/drains[i])
            for inside in [False,True]:
                points,uv,normals=[],[],[]
                for t,h in [(a,lo),(b,lo),(b,hi),(a,hi)]:
                    outer=radius(h)
                    points.append(_q(t,h,outer-thickness(h) if inside else outer))
                    slope=K*(h-THROAT_Y)/outer
                    if inside:
                        slope+=.99*(TOP_Y-h)**2/(TOP_Y-BASE_Y)**3
                    n=norm((sin(t),-slope,cos(t)))
                    normals.append(mul(n,-1) if inside else n)
                    # 44 whole textures around the shell keep the UV seam closed.
                    uv.append((t/tau*44*3.45,-h))
                color=(bright,bright*.96,bright*.86)
                if inside:
                    points.reverse()
                    uv.reverse()
                    normals.reverse()
                    color=(bright*.78,bright*.84,bright*.79)
                s.face(points,"wall",color,True,uv,normals)
    # Concrete stiffening rings close the shell ends. A rusted maintenance
    # gallery projects over the crown, with a completely open throat below.
    r=radius(TOP_Y)
    _ring(s,TOWER,r+.28,r-.57,94.19,95.16,"wall",CREAM,SIDES)
    _ring(s,TOWER,r+1.06,r+.14,94.68,94.89,"plate",STEEL,SIDES)
    _ring(s,TOWER,32.91,31.29,8.31,9.42,"wall","c7beac",SIDES)
    for i in range(48):
        t,u=tau*i/48,tau*(i+1)/48
        s.beam(_q(t,94.85,r+.97),_q(t,95.99,r+.97),.059,.058,"iron",OXIDE)
        for h in [95.41,95.97]:
            s.beam(_q(t,h,r+.97),_q(u,h,r+.97),.067,.069,"iron",OCHRE)
        if i%2==0:
            s.beam(_q(t,94.75,r+.91),_q(t,93.81,r-.09),.13,.17,"iron",OXIDE)
        if i%12==0:
            s.tube(_q(t,95.13,r-.18),_q(t,95.71,r-.18),.193,"iron",RUST,True,8)
            s.tube(_q(t,95.71,r-.18),_q(t,96.18,r-.18),.157,"lamp","fc5d38",False,8)
            s.tube(_q(t,96.18,r-.18),_q(t,96.28,r-.18),.192,"iron",INK,True,8)
    # Narrow poured joints, a faded high band and two curved identification
    # stencils follow the taper. These thin markings have no physical thickness.
    for h in levels[3:-1:5]:
        _stripe(s,0,tau,h,h+.073,"484434",SIDES)
    _stripe(s,0,tau,89.16,90.51,"b56b4b",SIDES)
    _stripe(s,0,tau,90.85,91.19,"b56b4b",SIDES)
    # Faded paint marks the dismantled mist eliminator ring above the fill.
    # Four pairs of sloped stencils flank the exits, legible during a dive.
    _stripe(s,0,tau,13.57,14.27,"503e34",SIDES,inside=True)
    for i in range(4):
        for d in [-1,1]:
            t=i*pi*.5
            for j in range(3):
                a=t+d*(.081+.089*j)
                pts=[]
                for offset,h in [(0,14.55),(.041,14.55),(.084,16.84),(.043,16.84)]:
                    pts.append(_q(a+offset*d,h,radius(h)-thickness(h)-.038))
                s.face(pts[::-1] if d==1 else pts,"paint",OCHRE,False)
    for facing in (0,pi):
        for x,segments in [(-2.48,"abcdef"),(2.48,"abcdefg")]:
            strokes={"a":(-1.77,6.64,1.77,7.5),"g":(-1.77,3.37,1.77,4.18),
                     "d":(-1.77,0,1.77,.85),"b":(1.10,4.29,1.99,6.53),
                     "f":(-1.99,4.29,-1.1,6.53),"c":(1.1,.96,1.99,3.26),
                     "e":(-1.99,.96,-1.1,3.26)}
            for letter in segments:
                x0,y0,x1,y1=strokes[letter]
                _stripe(s,facing+(x+x0)/28,facing+(x+x1)/28,16+y0,16+y1,"944731",5)


def _stripe(s,a,b,y0,y1,tint,steps,inside=False):
    for i in range(steps):
        lo,hi=a+(b-a)*i/steps,a+(b-a)*(i+1)/steps
        pts=[_q(t,h,radius(h)+(-thickness(h)-.041 if inside else .043))
             for t,h in [(lo,y0),(hi,y0),(hi,y1),(lo,y1)]]
        s.face(pts[::-1] if inside else pts,"paint",tint,False)


def _intake(s):
    x,z=TOWER
    # Raised collection basin. Ground under the district is a continuous apron.
    s.tube((x,0,z),(x,.19,z),34.52,"crack","aeaa94",True,SIDES)
    _ring(s,TOWER,34.91,33.97,.02,1.43,"wall",CREAM,SIDES)
    _ring(s,TOWER,34.97,33.93,1.32,1.53,"wall",SLATE,SIDES)
    count=32
    for i in range(count):
        t=tau*(i+.5)/count
        s.box(_q(t,1,34.27),(1.48,1.92,1.63),"wall","b4ad95",axes=yaw(t))
        for d in [-1,1]:
            # A full span remains open between piers on each cardinal axis.
            a=_q(t,1.75,34.27)
            b=_q(t+d*pi/count,8.72,32.09)
            s.beam(a,b,.74,.81,"wall","dbcdb4")
        if i%8 in (0,7):
            s.box(_q(t,1.63,35.11),(1.38,.37,.081),"paint",OCHRE,False,yaw(t))
        if i%4==2:
            s.box(_q(t,1.45,34.98),(1.51,1.32,.25),"iron",STEEL,axes=yaw(t))
            s.beam(_q(t,.06,36.68),_q(t,1.39,34.89),.47,.54,"iron",PATINA)
    for i in range(4):
        t=tau*i/4
        s.box(_q(t,8.94,32.96),(5.46,1.13,.21),"paint",INK,axes=yaw(t))
        s.label(_q(t,8.94,33.095),"C T    /    0 8",.76,90*i)
        for d in [-1,1]:
            u=t+d*.103
            s.box(_q(u,8.28,32.58),(.47,.19,.38),"iron",INK,axes=yaw(u))
            s.box(_q(u,8.17,32.58),(.42,.05,.32),"lamp",CREAM,False,yaw(u))
    # Decommissioned drainage points at the bottom of the basin.
    for d in [-1,1]:
        s.box((x+17*d,.219,z),(1.62,.065,13.52),"plate",DARK)
        for j in range(14):
            s.box((x+17*d,.27,z+j-6.5),(1.34,.052,.099),"iron",STEEL)


def _access(s):
    # Maintenance run follows the hyperbola in short sections. Return landings
    # project out from the shell. The rails start at a concrete foot outside it.
    t=-pi*.25
    def rail(h,offset):
        r=radius(max(BASE_Y,h))+.47 + (.33*(BASE_Y-h) if h<BASE_Y else 0)
        return add(_q(t,h,r),(offset*cos(t),0,-offset*sin(t)))
    s.box(rail(.24,0),(1.67,.48,1.92),"wall",SLATE,axes=yaw(t))
    for i in range(36):
        h=.42+i*2.65
        for d in [-.36,.36]:
            s.beam(rail(h,d),rail(h+2.65,d),.063,.078,"iron",OXIDE)
        if h>9:
            s.beam(rail(h+.28,0),_q(t,h+.28,radius(h+.28)-.03),.71,.094,"iron",STEEL)
        for j in range(7):
            k=h+.21+.378*j
            s.beam(rail(k,-.36),rail(k,.36),.05,.038,"iron",SAFETY)
        if i in (3,10,17,24,31):
            p=add(rail(h,1.74),(sin(t)*.48,0,cos(t)*.48))
            s.box(p,(2.63,.21,1.91),"plate",STEEL,axes=yaw(t))
            for sign in [-1,1]:
                top=add(rail(h,1.74+sign),(sin(t)*1.29,0,cos(t)*1.29))
                s.beam(top,rail(h-2.29,1.74+sign),.16,.18,"iron",RUST)
                s.beam(top,add(top,Y),.067,.068,"iron",SAFETY)
            for y in [.58,1.]:
                a=add(rail(h,.74),(sin(t)*1.29,y,cos(t)*1.29))
                b=add(rail(h,2.74),(sin(t)*1.29,y,cos(t)*1.29))
                s.beam(a,b,.052,.056,"iron",SAFETY)


def _fill(s,rng):
    x,z=TOWER
    # Surviving outer distribution grids on independent foundations. The
    # missing centre bays leave a vertical bore and room to pull out south.
    for sign in (-1,1):
        edges=set()
        posts=set()
        for i in range(1,5):
            for j in range(-4,5):
                if (i==1 and abs(j)<2) or hypot((i+1)*5.5, (abs(j)+.5)*5.6)>30:
                    continue
                a=x+sign*i*5.5
                b=x+sign*(i+1)*5.5
                c=z+(j-.5)*5.6
                d=z+(j+.5)*5.6
                corners=[(a,c),(b,c),(b,d),(a,d)]
                posts.update(corners)
                for k in range(4):
                    edges.add(tuple(sorted((corners[k-1],corners[k]))))
                mid=(a+b)*.5
                bay=(c+d)*.5
                if (i,j,sign) in [(2,-1,-1),(2,1,1),(3,2,-1),(3,-2,1)]:
                    # Collapsed louvers cling to a twisted joist.
                    for k in range(6):
                        t=c+.49+k*.916
                        s.beam((a,6.85,t),(b,.31+rng.uniform(0,.37),t),.75,.155,
                               "clad",rng.choice([RUST,SLATE,"888373"]))
                    s.beam((a,6.73,bay),(b,.51,bay),.33,.35,"iron",RUST)
                elif (i+j+sign)%5:
                    # A damp core with separated slats, leaving the ends open.
                    s.box((mid,7.75,bay),(5.21,1.53,5.38),"clad",rng.choice([WEED,SLATE,"777268"]))
                    for k in range(6):
                        t=c+.43+.94*k
                        s.box((mid,8.62,t),(5.46,.25,.47),"bark","9e8970")
                    s.box((mid,9.39,bay),(.29,.38,5.76),"green",STEEL)
                    for k in [-1,1]:
                        s.box((mid,8.93,bay+k*1.56),(.13,.61,.13),"iron",DARK)
                else:
                    s.beam((a,7.09,c),(b,8.76,d),.17,.24,"iron",OXIDE)
        for a,b in sorted(edges):
            s.beam((a[0],6.68,a[1]),(b[0],6.68,b[1]),.34,.59,"wall",STEEL)
            s.beam((a[0],9.31,a[1]),(b[0],9.31,b[1]),.22,.31,"iron",OXIDE)
        for a,b in sorted(posts):
            s.box((a,.55,b),(.91,.72,.91),"wall",SLATE)
            s.box((a,5.09,b),(.373,9.19,.373),"wall","bcb8ab")
            s.box((a,1.86,b),(.403,.26,.403),"paint",OCHRE,False)
        a=x+sign*16.5
        s.pipe((a,9.92,z-19.6),(a,9.92,z+19.6),.51,PATINA,5)
        for dz in [-19.6,19.6]:
            s.pipe((a,.22,z+dz),(a,9.98,z+dz),.51,PATINA,2)
        for dz in [-14,-2.8,8.4,14]:
            span=24.89 if abs(dz)>10 else 27.53
            s.beam((x+sign*5.52,9.67,z+dz),(x+sign*span,9.67,z+dz),.41,.45,"green",CREAM)


def _grid_paint(s,rng):
    """Worn safety paint on the upper flanges around the missing fill bays."""
    x,z=TOWER

    def band(a,b,top,width,bars,hand):
        dx,dz=b[0]-a[0],b[1]-a[1]
        length=hypot(dx,dz)
        dx,dz=dx/length,dz/length
        # Leave a narrow rim of oxidised steel. Each diagonal shares its
        # boundary with the adjacent yellow panel, even where paint has worn.
        half=width*.5-.008
        yellow=rng.choice(("ffe082","ffda68","f9ce59","f5cc6a"))
        cuts=[(0.,0)]
        for i in range(bars):
            t=(i+.5)*length/bars
            cuts.extend(((t-.14,hand),(t+.14,hand)))
        cuts.append((length,0))
        for i,(t,slope) in enumerate(cuts):
            edge=[]
            for side in (-1,1):
                wear=rng.uniform(.018,.046) if rng.random()<.14 else 0.
                across=side*(half-wear)
                along=t+slope*across
                edge.append((a[0]+dx*along-dz*across,top+.004,a[1]+dz*along+dx*across))
            if i:
                s.face((last[0],last[1],edge[1],edge[0]),"paint",yellow if i%2 else INK,False)
            last=edge

    for side in (-1,1):
        # Turn the line out one bay at the central break. Leave the concrete
        # post caps exposed between sections of the 220 mm steel beams.
        for j in range(-4,5):
            lip=x+side*(5.5 if abs(j)>=2 else 11.)
            mid=z+j*5.6
            band((lip,mid-2.56),(lip,mid+2.56),9.465,.22,4,side)
        band((x+side*5.74,z-8.4),(x+side*10.76,z-8.4),9.465,.22,4,side)
        # The higher cross members carry the opposite return and a projecting
        # end over the break. Mark their real extent, leaving the slot empty.
        for dz in (-14.,-2.8,8.4,14.):
            long=abs(dz)<10.
            tip=x+side*5.55
            end=x+side*(10.98 if long else 7.45)
            band((tip,z+dz),(end,z+dz),9.895,.41,4 if long else 2,side)


def _bridge(s,x0,x1,z,h,depth,bays,color):
    """The low chord supports the deck. A Warren truss guards each edge."""
    s.catwalk((x0+x1)/2,z,h,x1-x0,depth,False)
    length=(x1-x0)/bays
    for d in [-1,1]:
        t=z+d*(depth/2-.069)
        for y in [h+.09,h+1.23]:
            s.beam((x0,y,t),(x1,y,t),.162,.164,"iron",color)
        for i in range(bays):
            a=x0+length*i
            y=h+(.09 if i%2 else 1.23)
            s.beam((a,y,t),(a+length,2*h+1.32-y,t),.10,.105,"iron",color)
            if i%2==0:
                s.beam((a,h,t),(a,h+1.25,t),.109,.16,"iron",STEEL)
        s.beam((x1,h,t),(x1,h+1.25,t),.109,.16,"iron",STEEL)


def _clarifier(s):
    x,z=CLARIFIER
    # A sloping collection floor, circular overflow channel and central feed
    # well remain visible from above. No solid disk hides the rakes underneath.
    _ring(s,CLARIFIER,18.66,18.24,.02,4.36,"wall","dcd5bd")
    _ring(s,CLARIFIER,18.74,18.16,4.33,4.58,"wall",SLATE)
    _ring(s,CLARIFIER,18.3,17.1,3.54,3.73,"wall",CREAM)
    _ring(s,CLARIFIER,17.21,17.03,3.66,4.03,"iron",PATINA)
    s.tube((x,.04,z),(x,.39,z),1.83,"iron",DARK,True,24)
    for i in range(64):
        t,u=tau*i/64,tau*(i+1)/64
        pts=[_q(t,.35,1.74,CLARIFIER),_q(t,1.22,18.33,CLARIFIER),
             _q(u,1.22,18.33,CLARIFIER),_q(u,.35,1.74,CLARIFIER)]
        s.face(pts,"crack","999681" if i%3 else "a09d85")
        if i%2==0:
            s.box(_q(t,4.027,17.126,CLARIFIER),(.68,.216,.205),
                  "iron",STEEL,axes=yaw(t))
            s.box(_q(t,2.24,18.59,CLARIFIER),(.54,4.48,.78),"wall",CREAM,axes=yaw(t))
    s.tube((x,.24,z),(x,5.42,z),.84,"wall",STEEL,True,18)
    _ring(s,CLARIFIER,2.74,2.56,1.71,4.39,"green","c8c1a7",32)
    for i in range(6):
        t=tau*i/6
        s.beam(_q(t,4.78,.68,CLARIFIER),_q(t,4.18,2.66,CLARIFIER),.21,.18,"iron",OXIDE)
    _bridge(s,x-18.55,x+18.55,z,5.32,2.42,18,OXIDE)
    for sign in [-1,1]:
        edge=x+sign*18.39
        s.box((edge,4.87,z),(.52,.611,2.21),"wall",CREAM)
        # Tilting rake frame and low scrapers on each side of the centre.
        s.beam((x+sign*1.01,.51,z),(x+sign*16.6,1.31,z),.33,.28,"iron",RUST)
        s.beam((x+sign*1.01,1.69,z),(x+sign*16.6,2.54,z),.22,.17,"iron",OXIDE)
        for i in range(7):
            a=x+sign*(1.01+2.225*i)
            h=.51+.114*i
            s.beam((a,h,z),(a+sign*2.225,h+1.32,z),.104,.155,"iron",OXIDE)
            s.beam((a,h,z-.81),(a+sign*.6,h,z+.93),.142,.25,"iron",STEEL)
        for dx in [4.9,9.5,15.74]:
            s.beam((x+dx*sign,1.35,z),(x+dx*sign,5.16,z),.12,.18,"iron",DARK)
        for dz in [-.57,.57]:
            s.box((x+sign*1.37,5.74,z+dz),(.29,.89,.28),"iron",OCHRE)
    s.tube((x,5.28,z),(x,6.02,z),1.19,"iron",OXIDE,True,16)
    s.box((x,6.38,z),(1.66,.81,1.39),"green",CHALK)
    s.tube((x,6.72,z),(x,7.35,z),.47,"iron",TEAL,True,12)
    s.catwalk(x+19.65,z,5.32,2.94,2.46,False)
    s.stairs(x+20.09,z-9.48,0,28,1,1.61)
    for dz in [-.92,.92]:
        s.ibeam((x+20.69,0,z+dz),(x+20.69,5.17,z+dz),.22,.28,STEEL)
    # Perimeter drain and oversize identification panel facing the fire road.
    s.box((x,2.68,z+18.66),(8.19,1.58,.24),"paint",INK)
    s.label((x,2.68,z+18.804),"C L A R I F I E R",.84)


def _beds(s):
    # Two empty rectangular settling cells. The south end of each long wall
    # was cut away below its top beam, lining up with the cooling tower piers.
    for x in (52,68,84):
        for a,b in [(-200,-158.73),(-151.27,-143)]:
            s.box((x,2.26,(a+b)/2),(.55,4.52,b-a),"wall",CREAM)
        s.box((x,4.32,-155),(.57,.4,7.47),"wall",STEEL)
        s.box((x,.34,-155),(.56,.68,7.47),"wall","acae98")
        s.box((x,4.67,-171.5),(.91,.3,57.54),"wall",STEEL)
        s.box((x,4.86,-171.5),(.115,.084,57.38),"iron",CHROME)
        for z in [-198,-192,-185,-178,-171,-164,-158.92,-151.08,-144]:
            s.box((x,2.23,z),(1.14,4.45,.62),"wall","b5b5a5")
            if -160<z<-150:
                for j in range(4):
                    s.box((x,1.09+j*.53,z),(1.156,.25,.637),"paint",
                          OCHRE if j%2 else INK,False)
    for sign,z in [(-1,-200),(1,-143)]:
        s.box((68,2.26,z),(32.29,4.52,.55),"wall",CREAM)
        s.box((68,4.61,z),(32.33,.23,.96),"wall",SLATE)
        for x in (60,76):
            s.box((x,2.27,z+sign*.34),(5.22,2.13,.21),"paint",PATINA)
            s.label((x,2.35,z+sign*.47),"0 8  /  A" if x==60 else "0 8  /  B",
                    1.02,0 if sign>0 else 180)
    for x in [60,76]:
        s.box((x,.12,-171.5),(15.54,.24,56.64),"crack","adab95")
        # Low hoppers under the moving scraper. The outer troughs are open.
        for d in [-1,1]:
            s.beam((x+1.36*d,.226,-171.5),(x+d*7.73,.61,-171.5),56.42,.121,"floor",WEED)
            for z in [-190.1,-178.1,-166.1]:
                s.box((x+6.28*d,3.41,z),(1.31,.23,11.92),"wall",SLATE)
                s.box((x+5.69*d,3.68,z),(.22,.62,11.89),"green",CREAM)
                for dz in [-4.5,0,4.5]:
                    s.beam((x+d*7.73,2.05,z+dz),(x+d*5.79,3.38,z+dz),.13,.21,"iron",STEEL)
            s.pipe((x+5.72*d,1.62,-198.17),(x+d*5.72,4.12,-198.17),.29,TEAL,2)
            s.beam((x+5.72*d,1.62,-198.17),(x+5.72*d,1.62,-199.93),.58,.58,"iron",PATINA)
        for i in range(6):
            q=x-4.51+i*1.804
            t=-196.24
            s.box((q,2.25,t),(1.56,3.76,.138),"green",STEEL)
            s.box((q,4.19,t),(1.57,.29,.27),"iron",RUST)
            s.box((q,3.09,t),(.087,4.8,.21),"iron",DARK)
        s.beam((x-7.86,4.31,-196.24),(x+7.86,4.31,-196.24),.32,.37,"iron",OXIDE)
        z=-185.42 if x==60 else -170.19
        _bridge(s,x-8.24,x+8.24,z,5.57,2.24,9,OCHRE)
        s.box((x,5.97,z),(2.22,.85,1.38),"green",CHALK)
        s.box((x,6.48,z),(2.56,.19,1.62),"iron",INK)
        for sign in [-1,1]:
            for dz in [-.81,.81]:
                axle=z+dz
                s.tube((x+7.59*sign,5.12,axle),(x+8.37*sign,5.12,axle),.24,"iron",DARK,True,10)
            s.beam((x+sign*5.01,5.42,z),(x+sign*4.7,1.23,z+.57),.165,.225,"iron",OXIDE)
        s.box((x,1.15,z+.57),(10.52,.61,.14),"iron",RUST)
        s.beam((x-4.85,1.35,z+.57),(x+5.,5.42,z),.132,.14,"iron",SLATE)
    s.catwalk(68,-147.43,4.95,33.8,1.93)
    s.stairs(85.54,-138.78,.0,26,-1,1.66)
    s.catwalk(85.89,-147.43,4.95,2.19,1.96,False)
    for x in [85.3,86.47]:
        s.box((x,2.39,-147.63),(.23,4.78,.24),"iron",STEEL)


def _elbow(s,c,a,b,bend,r,color,sides=12,steps=5):
    """Quarter-circle pipe bend. The radial basis vectors are orthonormal."""
    n=cross(a,b)
    bands=[]
    for i in range(steps+1):
        t=pi*.5*i/steps
        radial=add(mul(a,cos(t)),mul(b,sin(t)))
        center=add(c,mul(radial,bend))
        band=[]
        for k in range(sides):
            theta=tau*k/sides
            normal=add(mul(radial,cos(theta)),mul(n,sin(theta)))
            band.append((add(center,mul(normal,r)),normal))
        bands.append(band)
    for u,v in zip(bands,bands[1:]):
        for k in range(sides):
            points,normals=zip(u[k-1],v[k-1],v[k],u[k])
            s.face(points,"iron",color,True,None,normals)


def _motor(s,x,unit):
    # Concrete sill, resilient mounts, cooling fins and an exposed drive.
    s.box((x,.49,-125.77),(4.97,.72,9.25),"wall","bdb49f")
    s.box((x,.93,-125.77),(4.56,.19,8.97),"iron",STEEL)
    s.box((x,.54,-121.12),(2.62,.52,.095),"paint",INK)
    s.label((x,.54,-121.049),"P   /   0"+str(unit),.36)
    h=2.31
    for d in [-1,1]:
        s.box((x+d*.72,1.32,-123.79),(.37,.62,3.19),"iron",OXIDE)
        s.box((x+d*.94,1.31,-127.74),(.4,.63,1.81),"iron",RUST)
    s.tube((x,h,-125.36),(x,h,-122.12),1.09,"green",CHALK,True,20)
    for k in range(16):
        t=tau*k/16
        d=(sin(t),cos(t),0)
        s.beam(add((x,h,-125.21),mul(d,1.13)),add((x,h,-122.49),mul(d,1.13)),
               .094,.135,"iron",PATINA)
    s.tube((x,h,-122.53),(x,h,-121.92),1.18,"iron",PATINA,True,20)
    s.tube((x,h,-121.93),(x,h,-121.79),.97,"iron",DARK,True,20)
    for i in range(-3,4):
        w=sqrt(.97**2-(i*.227)**2)
        s.box((x,h+i*.227,-121.783),(w*2,.075,.061),"iron",STEEL)
    s.box((x+1.04,2.89,-123.34),(.56,.83,.92),"green",TEAL)
    s.tube((x,h,-126.98),(x,h,-125.23),.28,"iron",CHROME)
    for t in [-126.53,-125.76]:
        s.tube((x,h,t-.12),(x,h,t+.12),.57,"iron",OCHRE)
    # Volute, suction bell and gate valve. The discharge leaves tangentially
    # and connects to the high cooling header via a formed return.
    s.tube((x,h,-128.54),(x,h,-126.96),1.35,"green",TEAL,True,20)
    for t in [-128.43,-127.16]:
        s.tube((x,h,t-.06),(x,h,t+.06),1.43,"iron",RUST,True,20)
    s.tube((x,h,-128.43),(x,h,-129.35),1.02,"iron",PATINA,True,16,.62)
    s.pipe((x,h,-129.29),(x,h,-131.85),.62,PATINA,2)
    _elbow(s,(x,h-1.15,-131.85),Y,mul(Z,-1),1.15,.62,PATINA)
    s.tube((x,.16,-133),(x,h-1.15,-133),.62,"iron",PATINA)
    s.tube((x,2.42,-130.57),(x,3.58,-130.57),.44,"green",CREAM,True,12,.27)
    s.tube((x,3.51,-130.57),(x,4.07,-130.57),.088,"iron",CHROME,True,8)
    _ring(s,(x,-130.57),.54,.45,3.98,4.09,"iron",OXIDE,12)
    for t in [0,pi*.5]:
        s.beam(_q(t,4.04,.49,(x,-130.57)),_q(t+pi,4.04,.49,(x,-130.57)),
               .078,.082,"iron",OXIDE)
    q=x-1.04
    s.pipe((q,h,-127.76),(q,5.12,-127.76),.42,OCHRE,2)
    _elbow(s,(q,5.12,-128.82),Z,Y,1.06,.42,OCHRE)
    s.pipe((q,6.18,-128.82),(q,6.18,-139.4),.42,OCHRE,2)


def _pumps(s):
    s.box((37,.118,-126),(57.92,.24,16.73),"floor","b9b59f")
    for i,x in enumerate([19,37,55]):
        _motor(s,x,i+1)
    # Open-sided monitor shed with an interrupted strip of clerestory fins.
    # Alternate bays have shed their roof sheet or entire supporting members.
    for x in [10,28,46,64]:
        for z,h in [(-131,7.4),(-120,8.38)]:
            s.box((x,.88,z),(.96,1.31,.95),"wall",SLATE)
            s.ibeam((x,1.44,z),(x,h,z),.37,.51,PATINA)
            for dx in [-1,1]:
                if 10<=x+dx<=64:
                    s.beam((x,h-1.85,z),(x+dx*1.94,h-.21,z),.16,.21,"iron",OXIDE)
        s.ibeam((x,7.16,-134),(x,8.55,-118),.35,.49,OXIDE)
        s.box((x,6.72,-120),(.41,.31,.83),"iron",DARK)
        s.box((x,6.55,-119.89),(.31,.071,.57),"lamp",CREAM,False)
    for z,h in [(-131,7.4),(-120,8.38)]:
        s.ibeam((9,h-.21,z),(65,h-.21,z),.41,.52,STEEL)
    for j in range(18):
        x=10+j*3
        if j%6:
            s.beam((x,7.29,-134),(x,8.68,-118),.167,.225,"iron",PATINA)
        if j not in (0,3,9,10,11,15):
            s.beam((x+1.5,7.42,-134),(x+1.5,8.81,-118),2.998,.135,
                   "clad",PATINA if j%3 else STEEL)
        if j not in (5,6,8,10,14):
            for k in range(4):
                s.beam((x+1.5,6.03+.374*k,-131.54),(x+1.5,6.35+.374*k,-131.12),
                       2.996,.099,"clad",STEEL if j%3 else OXIDE)
    for j in range(19):
        x=10+j*3
        s.box((x,6.63,-131.3),(.11 if j%3 else .21,1.93,.33),"iron",RUST)
    s.beam((10,5.83,-131.3),(64,5.83,-131.3),.29,.15,"iron",STEEL)
    s.box((37,8.46,-118),(55.26,.66,.23),"green",SLATE)
    s.box((37,8.46,-117.82),(13.82,1.64,.17),"paint",INK)
    s.label((37,8.46,-117.7),"L I F T    H O U S E   /   0 8",1.07)
    # Two freestanding electrical kiosks leave a central access lane.
    for x in [18,56]:
        s.box((x,.22,-108.7),(12.52,.44,5.12),"wall","a29983")
        s.box((x,2.31,-108.7),(11.93,3.76,4.59),"clad",SLATE)
        s.box((x,4.26,-108.7),(12.26,.24,5.09),"iron",OXIDE)
        for i in range(6):
            q=x+(i-2.5)*1.91
            s.box((q,2.19,-106.33),(1.79,3.35,.191),"green",CHALK)
            s.box((q+.63,1.92,-106.19),(.19,.42,.101),"iron",DARK)
            s.box((q,3.36,-106.226),(.95,.394,.043),"paint",INK,False)
            for j in range(3):
                s.box((q,1.04+j*.136,-106.21),(1.29,.08,.123),"iron",STEEL)


def _headers(s):
    h,z=6.18,-139.4
    s.pipe((-26.19,h,z),(76.13,h,z),.58,PATINA,12)
    _elbow(s,(-26.19,h,z+1.31),mul(Z,-1),mul(X,-1),1.31,.58,PATINA)
    s.pipe((-27.5,h,z+1.31),(-27.5,h,-135.4),.58,PATINA,1)
    for x in [-6.6,4.8,14.9,27.6,39.85,49.9,62,74]:
        s.box((x,.39,z),(1.68,.78,3.21),"wall",SLATE)
        s.box((x,3.12,z),(.61,4.69,.81),"wall","d1c8b5")
        s.ibeam((x,5.37,z-1.46),(x,5.37,z+1.53),.52,.46,OXIDE)
        for direction in [-1,1]:
            s.beam((x,4.09,z),(x,5.31,z+direction*1.14),.21,.22,"iron",STEEL)
        s.box((x,1.49,z),(.623,.38,.823),"paint",OCHRE,False)
    # The line to the feed well spans the eastbound passage overhead.
    for x,t in [(24,-160.7),(60,-145.3),(76,-145.3)]:
        s.pipe((x,h,z),(x,h,t+1.13),.387,PATINA,3 if x==24 else 1)
        _elbow(s,(x,h-1.13,t+1.13),Y,mul(Z,-1),1.13,.387,PATINA)
        s.pipe((x,h-1.13,t),(x,1.26,t),.387,PATINA,2)
    s.box((24,2.61,-149.41),(.43,5.22,.47),"wall",CREAM)
    s.box((24,5.45,-149.41),(1.79,.636,.82),"iron",RUST)


def _return(s):
    # Buried return entering from the northwest, diverted over the drain.
    # A second branch feeds the west bank of the tower's distribution grid.
    x,h,z=-88.,6.18,-139.4
    s.pipe((x,h,-191.4),(x,h,-109.7),.68,STEEL,9)
    for t,sign in [(-191.4,-1),(-109.7,1)]:
        _elbow(s,(x,h-1.53,t),Y,mul(Z,sign),1.53,.68,STEEL)
        q=t+sign*1.53
        s.pipe((x,.26,q),(x,h-1.53,q),.68,STEEL,1)
        s.box((x,.31,q),(3.62,.62,3.73),"wall","c2bdab")
        s.box((x,.68,q),(2.58,.14,2.67),"plate",INK)
        for a in [-1,1]:
            for b in [-1,1]:
                pos=(x+a*1.39,.59,q+b*1.41)
                s.tube(pos,add(pos,Y),.11,"iron",OCHRE,True,8)
    # Shallow open culvert. Its interrupted parapets leave access across the
    # westward opening through the piers. A suspended slab crosses at each bent.
    s.box((x,.06,-150.55),(5.08,.12,79.85),"crack",INK)
    for d in (-1,1):
        for start,end in [(-190.45,-159),(-151,-110.65)]:
            s.box((x+d*2.37,.69,(start+end)/2),(.39,1.38,end-start),"wall",STEEL)
            s.box((x+d*2.37,1.39,(start+end)/2),(.54,.22,end-start),"wall",CREAM)
    for t in [-188,-176,-164,-151,-139.4,-126,-114]:
        s.box((x,1.6,t),(5.38,.38,1.36),"wall","aca993")
        s.ibeam((x-1.52,5.31,t),(x+1.52,5.31,t),.31,.38,OXIDE)
        for d in [-1,1]:
            u=x+1.43*d
            s.box((u,3.53,t),(.27,3.52,.37),"iron",STEEL)
            s.beam((u,4.09,t),(x+.44*d,5.26,t),.17,.18,"iron",RUST)
            s.box((u,2.21,t),(.29,.57,.39),"paint",OCHRE,False)
    s.pipe((x,h,z),(-61.81,h,z),.51,STEEL,3)
    _elbow(s,(-61.81,h,z+1.31),mul(Z,-1),X,1.31,.51,STEEL)
    s.pipe((-60.5,h,z+1.31),(-60.5,h,-135.4),.51,STEEL,1)
    s.box((-79.3,2.54,z),(.57,5.08,.67),"wall","d5d1bc")
    s.box((-79.3,5.35,z),(1.17,.64,2.08),"wall",SLATE)
    # Broken yellow approach markings pick out the south intake at speed.
    for d in [-1,1]:
        for i in range(4):
            s.box((-44+2.38*d,.007,-99.55-5.21*i),(.117,.012,3.53),"paint",OCHRE,False)
        for k in range(4):
            s.box((-44+d*(3.47+1.24*k),.013,-117.42),(.143,.014,1.71),
                  "paint",CHALK,False,yaw(pi*.23*d))


def _routes(s):
    s.pads.append(["cooling","Cooling tower",-44,.072,-99,0])
    s.views.extend([
        ["north_profile",33,29,-54,-28,39,-155,55],
        ["north_dive",-46,120,-145,-44,6,-155,77],
        ["north_intake",-44,3.58,-107,-44,5.25,-155,61],
        ["north_clarifier",57,15,-149,24,3,-175.8,64],
        ["north_pumps",69,4.65,-114.3,24,3.8,-126,65],
    ])
    s.test("north dive",(-44,124,-155),(-44,3.5,-155),2.5)
    s.test("north through piers",(-44,3.5,-98),(-44,3.5,-205),.58)
    s.test("north through cells",(-95,3.38,-155),(90,3.38,-155),.4)
    s.test("north throat",(-44,70,-155),(-44,70,-133),.19,False)
    s.test("north crown edge",(-23.4,104,-155),(-23.4,92,-155),.17,False)
    s.test("north pier edge",(-41.52,3.38,-114),(-41.52,3.38,-124),.19,False)
    s.test("north fill",(-24.75,35,-155),(-24.75,3.5,-155),.26,False)
    s.test("north under rake bridge",(35.65,3.34,-186),(35.65,3.34,-164),.32)
    s.test("north rake deck",(30,5.24,-180),(30,5.24,-171),.21,False)
    s.test("north cell wall",(48,3.38,-160.5),(58,3.38,-160.5),.24,False)
    s.test("north lift house",(-42,3.25,-116),(89,3.25,-116),.54)
    s.test("north under manifold",(33,3.1,-145),(33,3.1,-98),.46)
    s.test("north supply pipe",(33,6.1,-145),(33,6.1,-128),.27,False)
    s.test("north culvert run",(-88,3.09,-189),(-88,3.09,-113),.52)
    s.test("north culvert bent",(-88,1.58,-185),(-88,1.58,-171),.19,False)
