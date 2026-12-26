"""Independent checks of the highland shore. Pure Python, no map export."""
import argparse
from collections import defaultdict
from math import cos, floor, radians, sin, sqrt, tan, tau
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'tools/site')]
from estuary_check import density, grouping, mesh_check
from example_bay_check import check, index
from mesh import X, Y, Z, add, cross, mul, norm, sub
from works import Works
from estuary import Frame, TIDE, WAVE, _group, _surface
import longshore
import sound_highland as highland


VIEWS = longshore.VIEWS[3]


class SupportCheck(Works):
    """Conservative support screen on the native boxes, tubes and faces.

    A connected set of overlapping bounding boxes must reach the tide. This
    catches detached clusters, even when all pieces in a cluster touch. It
    does not prove that angled contacts bear load. Probe the decks as well.
    """
    def __init__(self):
        super().__init__()
        self.boxes = []
        self.parents = []
        self.cells = defaultdict(list)

    def root(self,i):
        while self.parents[i]!=i:
            self.parents[i] = self.parents[self.parents[i]]
            i = self.parents[i]
        return i

    def register(self,bounds):
        # Allow roundoff where a sill ends exactly on the platform.
        bounds = tuple((u-.00001,v+.00001) for u,v in bounds)
        i = len(self.boxes)
        self.boxes.append(bounds)
        self.parents.append(i)
        (x0,x1),_,(z0,z1) = bounds
        for ix in range(floor(x0/9),floor(x1/9)+1):
            for iz in range(floor(z0/9),floor(z1/9)+1):
                cell = self.cells[ix,iz]
                for j in cell:
                    owner = self.root(j)
                    if owner!=i and all(v>=a and b>=u for (u,v),(a,b)
                                        in zip(bounds,self.boxes[j])):
                        self.parents[owner] = i
                cell.append(i)

    def box(self,p,size,mat,color,solid=True,axes=(X,Y,Z)):
        if solid:
            extents = [sum(abs(size[j]*axes[j][i])*.5 for j in range(3)) for i in range(3)]
            self.register(tuple((a-r,a+r) for a,r in zip(p,extents)))

    def tube(self,a,b,r,mat,color,solid=True,sides=12,r2=None):
        if solid:
            axis = norm(sub(b,a))
            extents = [max(r,r2 or r)*sqrt(max(0.,1-v*v)) for v in axis]
            self.register(tuple((min(x,y)-d,max(x,y)+d) for x,y,d in zip(a,b,extents)))

    def face(self,points,mat,color,solid=True):
        if solid:
            self.register(tuple((min(axis),max(axis)) for axis in zip(*points)))

    def verify(self):
        supported = {self.root(i) for i,b in enumerate(self.boxes) if b[1][0] <= TIDE}
        for i,b in enumerate(self.boxes):
            assert self.root(i) in supported, ('unsupported group', b)


def bearing_checks(q):
    for name,x,z,k,width,_ in highland.YARDS:
        f = q.at(x,z,k)
        for s in (-1,1):
            a = s*(width-7)/2
            for side in (-1,1):
                for height in (0,8.6):
                    yield (name+' pile',*f.p(a-1.57,height,side*29),
                           *f.p(a,height,side*29),.05,False)
        yield (name+' floor',*f.p(0,11.5,0),*f.p(0,10.5,0),.02,False)
    for name,x,z,k,length,y,_,_ in highland.SPANS:
        f = q.at(x,z,k)
        for s in (-1,1):
            a = s*(length/2-7)
            for side in (-1,1):
                for height in (5.38,y-4):
                    yield (name+' pier',*f.p(a-4,height,12.4*side),
                           *f.p(a,height,12.4*side),.05,False)
        yield (name+' deck',*f.p(0,y+.55,0),*f.p(0,y-.52,0),.02,False)
    for z in (1180,1350,1510,1750):
        h = highland._grade(z)
        yield ('rail bed',*q.p(-1680,h+1,z),*q.p(-1680,h-1,z),.03,False)





def make(site,seed):
    highland.build(Frame(site,3,0,0),seed)


def frustums():
    for x,y,z,u,v,w,fov in VIEWS:
        eye = x,y,z
        front = norm(sub((u,v,w),eye))
        right = norm(cross(front,(0,1,0)))
        up = cross(right,front)
        end = add(eye,mul(front,10))
        h = 10*tan(radians(fov)*.5)
        points = [eye]
        for i in (-1,1):
            for j in (-1,1):
                points.append(add(end,add(mul(right,i*h*16/9),mul(up,j*h))))
        yield tuple((min(axis),max(axis)) for axis in zip(*points))


def bounds(site):
    views = list(frustums())
    for batch in site.chunks.values():
        # Inverse of Frame(site,3,0,0). Check every solid and decorative face.
        points = [(-x,y,z) for z,y,x in zip(*[iter(batch.p)]*3)]
        for x,y,z in points:
            assert -1970 <= x <= 970 and 1090 <= z <= 1970 and y < 183, (x,y,z)
        for indices in (batch.solid,batch.decor):
            for i,j,k in zip(*[iter(indices)]*3):
                tri = points[i],points[j],points[k]
                xs,ys,zs = zip(*tri)
                a,b,lo,hi,p,r = min(xs),max(xs),min(ys),max(ys),min(zs),max(zs)
                assert a >= 20 or b <= -20 or lo > 16, ('tide',tri)
                for lane in (-200,200):
                    if hi>0 and r>=1770:
                        assert b <= lane-50 or a >= lane+50, ('turn',tri)
                    if lo <= 6.5 <= hi:
                        assert b <= lane-10 or a >= lane+10, ('lane',tri)
                for (x1,x2),(y1,y2),(z1,z2) in views:
                    if a <= x2 and b >= x1 and p <= z2 and r >= z1:
                        assert hi < y1 or lo > y2, ('camera',tri)


def approaches(q):
    for lane,z in ((200,1478),(-200,1328)):
        for dx in (0,10,-10):
            yield ('approach',*q.p(lane+dx,6.5,1080),*q.p(lane+dx,6.5,1980),
                   .01 if dx else 5.5,True)
        for x in (lane-13,lane,lane+13):
            for a in range(1090,1971):
                yield ('deck',*q.p(x,.033,a),*q.p(x,-.033,a),.001,False)
        yield ('overhead',*q.p(lane,6.5,z),*q.p(lane,13.99,z),.005,True)
        yield ('signature',*q.p(lane,14,z),*q.p(lane,21,z),.005,False)
        # Inflated chords enclose a continuous 43 m recovery orbit.
        angle = tau/40
        def turn(i):
            return q.p(lane+43*cos(i*angle),6.5,1870+43*sin(i*angle))
        for i in range(40):
            yield ('recovery',*turn(i),*turn(i+1),5.5+43*(1-cos(angle*.5)),True)
    for dx in (-.09,.09,0):
        for dz in (-.09,.09,0):
            yield ('pad',*q.p(200+dx,.072,1900+dz),*q.p(200+dx,9,1900+dz),.068,True)
            yield ('pad floor',*q.p(200+dx,.072,1900+dz),*q.p(200+dx,-.1,1900+dz),.01,False)
    for x in (-19,0,19):
        yield ('channel',*q.p(x,8,1090),*q.p(x,8,1970),.96,True)
        for z in range(1090,1971,8):
            yield ('tide',*q.p(x,TIDE+.04,z),*q.p(x,TIDE-.04,z),.005,False)
    for x,y,z,u,v,w,_ in VIEWS:
        a,b = q.p(x,y,z),q.p(u,v,w)
        yield ('view',*a,*add(a,mul(norm(sub(b,a)),10)),.18,True)


def dives(q):
    """Every deep well gets a continuous plunge, bend and low recovery."""
    for title,x,z,k,length,w,gap,arch,h,form in highland.CAVES:
        if form!='well':
            continue
        f = q.at(x,z,k)
        # All shafts include stations 3 through 7 inclusive. Start at
        # the midpoint of the actual cut, allowing for unequal cave lengths.
        steps = 12 if length>156 else 10
        station = (5/steps-.5)*length
        r = 1.6
        bend = .43*arch
        def curve(i):
            a = i*tau/64
            return f.p(0,bend*(2-sin(a)),station+bend*(1-cos(a)))
        yield (title+' dive',*f.p(0,176,station),*curve(0),r,True)
        for i in range(16):
            yield (title+' pullout',*curve(i),*curve(i+1),r+bend*(1-cos(tau/128)),True)
        yield (title+' recovery',*curve(16),*f.p(0,bend,length*.5+29),r,True)
        for side in (-1,1):
            yield (title+' side',*f.p(0,arch+6,station),
                   *f.p(side*(gap+3),arch+6,station),.05,False)


def neighbour_clearance():
    """Keep the outermost random buttress or spruce off every other line.

    A sandstone foot extends at most .888 + .44*1.05*1.04 of the
    half-width, or .354 + .17*1.05*1.04 of the tunnel length along it.
    Upper tiers and tree stems are inset. The low front shelves reach
    .83 + .47*1.05*1.04 and .29 + .23*1.05*1.04 respectively.
    """
    routes = list(highland.lines(Frame(None,0,0,0)))
    for title,x,z,k,length,w,_,_,crest,_ in highland.CAVES:
        rx,rz = 1.38*w,.55*length
        if k:
            rx,rz = rz,rx
        for name,points,r,contact in routes:
            if name in ('Highland / '+title, 'Highland / '+title+' eye'):
                continue
            xs,ys,zs = zip(*points)
            assert (min(xs)-r>x+rx or max(xs)+r<x-rx or
                    min(zs)-r>z+rz or max(zs)+r<z-rz or
                    min(ys)-r>crest+16), ('neighbour',title,name)


def joined(seed):
    """Both continuous Headland roads and the two production link spans."""
    import delta
    import delta_headland

    site = Works()
    q = Frame(site,3,0,0)
    delta.water(q,offshore=True)
    delta.water(Frame(site,2,0,0),offshore=True)
    delta_headland.build(q,seed)
    make(site,seed)
    _surface(q,-2040,1040,1040,2040,TIDE,'water',WAVE)
    for lane in (-200,200):
        longshore.link(q,lane,longshore.DISTRICTS[3][2])
    _group(site)
    mesh_check(site)
    grid,_,_,_ = index(site,False)
    probes = [*density(list(highland.lines(q)),False,2000),
              *density(list(delta_headland.lines(q)),False,2000)]
    for lane in (-200,200):
        probes.append(('Headland link',*q.p(lane,6.5,560),*q.p(lane,6.5,1980),5.5,True))
        for x in (lane-11,lane,lane+11):
            for z in range(960,1092):
                probes.append(('link deck',*q.p(x,.03,z),*q.p(x,-.03,z),.001,False))
    check(grid,probes)
    print(f'PASS Headland to Highland {seed}, {2*len(probes)} sweeps')



def verify(seed,verbose=False):
    supports = SupportCheck()
    make(supports,seed)
    supports.verify()
    del supports
    site = Works()
    make(site,seed)
    assert not any((site.tests,site.views,site.pads,site.lights))
    assert len(site.labels) <= 30
    _group(site)
    assert grouping(site,seed,make) >= len(site.chunks)
    bounds(site)
    triangles,payload = mesh_check(site)
    batches = len(site.chunks)
    assert 110000 <= triangles <= 175000 and batches <= 550, (triangles,batches)
    solids = sum(len(b.solid)//3 for b in site.chunks.values())
    q = Frame(site,3,0,0)
    routes = list(highland.lines(Frame(None,3,0,0)))
    assert 110 <= len(routes) <= 130
    assert all(r.name.startswith('Highland / ') for r in routes)
    # Count only the district. The lead supplies the contiguous water below.
    _surface(q,-1970,970,1090,1970,TIDE,'water','308eaf')
    grid,_,_,_ = index(site,False)
    probes = [*density(routes,verbose,half_width=2000),*approaches(q),*dives(q),*bearing_checks(q)]
    check(grid,probes)
    print(f'PASS Highland {seed}, {len(routes)} lines, {len(probes)*2} sweeps, '
          f'{triangles} triangles, {solids} solid, {batches} batches, {payload} bytes')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed',type=int,action='append')
    parser.add_argument('--verbose',action='store_true')
    parser.add_argument('--joined',action='store_true',help='Repeat on the two joined coastlines')
    args = parser.parse_args()
    neighbour_clearance()
    for seed in args.seed or (198604,42):
        verify(seed,args.verbose)
        if args.joined:
            joined(seed)
