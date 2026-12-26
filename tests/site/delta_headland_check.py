"""Check the Headland district on its own, including the two connecting roads."""
import argparse
from math import cos, dist, radians, sin, tan, tau
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'tools/site')]
from estuary_check import mesh_check
from example_bay_check import snapshot, check, index
from mesh import add, cross, dot, mul, norm, sub
from works import Works
from estuary import Frame, TIDE, _group
from delta import VIEWS, link
import delta_headland as headland


# Launch, split dome, island and Black bell. Aim through or just short
# of the landmarks in the actual inspection views.
SIGHTS = (
    ((200,7,689), (200,16,768), (189,16,768), (211,16,768), (200,55,761)),
    ((390,52,750), (383.5,71,750), (396.5,71,750), (390,22,717), (390,7,705)),
    ((661,6,656), (744,9,668), (831,8,651), (905,6,648),
     (786,124,681), (894,138,903), (894,83,891)),
    ((-477,5,777), (-469.4,3.72,647.5), (-484.6,3.72,647.5), (-477,8,648)),
)


def views():
    for view, marks in zip(VIEWS[3], SIGHTS, strict=True):
        yield view[:3], view[3:6], view[6], marks


def cameras():
    """Vertical field of view, 16:9 inspection stills. Reserve the first 10 m."""
    for eye, aim, fov, marks in views():
        front = norm(sub(aim,eye))
        right = norm(cross(front,(0,1,0)))
        up = cross(right,front)
        slope = tan(radians(fov)*.5)
        for mark in marks:
            v = sub(mark,eye)
            h = dot(v,front)*slope
            assert abs(dot(v,right)) < h*16/9*.93 and abs(dot(v,up)) < h*.93, (eye,mark)
        end = add(eye,mul(front,10))
        corners = [eye]
        for i in (-1,1):
            for j in (-1,1):
                corners.append(add(end,add(mul(right,i*10*slope*16/9),mul(up,j*10*slope))))
        yield tuple((min(axis),max(axis)) for axis in zip(*corners))


def make(seed):
    site = Works()
    headland.build(Frame(site, 3, 0, 0), seed)
    assert not any((site.pads, site.views, site.tests, site.lights))
    assert len(site.labels) <= 12
    _group(site)
    return site


def bounds(site):
    # Quarter 3 maps (x, y, z) to (z, y, -x). A common side for every
    # vertex keeps the whole triangle in its parcel, even across corners.
    windows = list(cameras())
    for batch in site.chunks.values():
        points = [(-x,y,z) for z,y,x in zip(*[iter(batch.p)]*3)]
        for x, y, z in points:
            assert 600 <= z <= 980 and (-540 <= x <= 540 or 600 <= x <= 980), (x,y,z)
        for buf in (batch.solid, batch.decor):
            for i,j,k in zip(*[iter(buf)]*3):
                tri = points[i], points[j], points[k]
                x,y,z = zip(*tri)
                left, right = min(x), max(x)
                # Conservative bounds also catch decorative faces right in
                # front of the camera, which a collision sweep cannot see.
                for (a,b),(c,d),(e,f) in windows:
                    if left <= b and right >= a and min(z) <= f and max(z) >= e:
                        assert max(y) < c or min(y) > d, ('camera near field', tri)
                assert right <= 540 or left >= 600, ('parcel gap', tri)
                assert right <= -18 or left >= 18 or min(y) >= 14, ('shipping', tri)
                for lane in (-200, 200):
                    if max(z) >= 845 and max(y) > 0:
                        assert right <= lane-40 or left >= lane+40, ('turn pocket', tri)
                    if min(y) <= 6.5 <= max(y):
                        assert right <= lane-10 or left >= lane+10, ('lane edge', tri)


def density(lines, verbose):
    # The original site's density test uses half-width 500. Check the outer
    # stations against the new 1000 m half-width and retain its other limits.
    assert len({row.name for row in lines}) == len(lines) >= 25
    previous = []
    for name, stations, radius, (anchor, stop) in lines:
        start, a, b, end = stations
        assert name.startswith('Headland / ') and radius >= 1., name
        assert all(max(abs(x),abs(z)) <= 1000-radius and 0 < y <= 183-radius
                   for x,y,z in stations), name
        assert dist(start,a) >= 25 and dist(a,b) >= 20 and dist(b,end) >= 25, name
        assert abs(dist(a,anchor)+dist(anchor,b)-dist(a,b)) < .001, name
        assert 0 < dist(anchor,stop) < 16 and stop[1] > anchor[1], name
        direction = norm(sub(b,a))
        for old, d, p, q in previous:
            if abs(dot(d,direction)) < .99:
                continue
            lo, hi = sorted(dot(sub(v,a),direction) for v in (p,q))
            lateral = cross(sub(p,a),direction)
            assert not (dot(lateral,lateral) < 25 and lo < dist(a,b) and hi > 0), (name,old)
        previous.append((name,direction,a,b))
        if verbose:
            print(f'{name:28} {dist(start,a):.0f} m in, {dist(a,b):.0f} m through, '
                  f'{dist(b,end):.0f} m out, radius {radius:.2f} m')
        for p,q in zip(stations, stations[1:]):
            yield (name,*p,*q,radius,True)
        yield (name+' ceiling',*anchor,*stop,.09,False)


def approaches(q):
    for x in (-200, 200):
        yield ('fast run',*q.p(x,6.5,560),*q.p(x,6.5,984),5.5,True)
        for side in (-10,10):
            yield ('lateral space',*q.p(x+side,6.5,560),*q.p(x+side,6.5,984),.01,True)
        for side in (-11, 0, 11):
            for z in range(560,971):
                yield ('continuous deck',*q.p(x+side,.035,z),*q.p(x+side,-.035,z),.001,False)
        # Bound each curved sweep by adding the maximum chord error.
        step = tau/32
        def turn(i):
            return q.p(x+35*cos(i*step), 6.5, 900+35*sin(i*step))
        for i in range(32):
            yield ('turn',*turn(i),*turn(i+1),4.65+35*(1-cos(step*.5)),True)
    for x in (-17,0,17):
        yield ('shipping',*q.p(x,6.5,560),*q.p(x,6.5,1000),.88,True)
        for z in range(560,1001,5):
            yield ('tide level',*q.p(x,TIDE+.05,z),*q.p(x,TIDE-.05,z),.005,False)
    yield ('pad',*q.p(200,.072,900),*q.p(200,5.5,900),.061,True)
    yield ('pad floor',*q.p(200,.072,900),*q.p(200,-.1,900),.005,False)
    yield ('optical slot',*q.p(390,127,750),*q.p(390,51.2,750),3.,True)
    # Drop through the natural opening, bend through a quarter-circle
    # below the cliff and recover toward open water. Count no extra line.
    def pullout(i):
        angle = tau*i/64
        return q.p(371.6, 15.5-8*sin(angle), 870-8*cos(angle))
    yield ('blowhole',*q.p(371.6,130,862),*pullout(0),1.85,True)
    for i in range(16):
        yield ('blowhole pullout',*pullout(i),*pullout(i+1),1.85+8*(1-cos(tau/128)),True)
    yield ('blowhole exit',*pullout(16),*q.p(371.6,7.5,966),1.85,True)
    for side in (-1,1):
        yield ('shaft side',*q.p(371.6,25,862),*q.p(371.6+side*7,25,862),.09,False)
    for a,b,_,marks in views():
        point = q.p(*a)
        target = q.p(*b)
        yield ('camera',*point,*add(point,mul(norm(sub(target,point)),10)),.18,True)
        for mark in marks:
            yield ('sight line',*point,*q.p(*mark),.045,True)
    for x in (-469.4,-484.6):
        yield ('cave lamp',*q.p(x,3.72,647.5),*q.p(x,3.72,648.2),.04,False)
    for x,end in ((635,630), (943,948)):
        yield ('buffer stop',*q.p(x,28.5,820),*q.p(end,28.5,820),.08,False)


def verify(seed, verbose):
    site = make(seed)
    assert snapshot(site) == snapshot(make(seed)), 'Seed did not repeat'
    bounds(site)
    triangles,payload = mesh_check(site)
    batches = len(site.chunks)
    assert 35000 <= triangles <= 65000 and batches <= 170, (triangles,batches)
    solids = sum(len(b.solid)//3 for b in site.chunks.values())
    # Use the production links and two water planes after counting the district.
    q = Frame(site,3,0,0)
    for lane in (-200,200):
        link(q, lane)
    q.stripe(0,780,1080,440,'376975',TIDE,'water',True)
    q.stripe(790,790,380,380,'376975',TIDE,'water',True)
    grid,_,_,_ = index(site,validate=False)
    lines = list(headland.lines(Frame(None,3,0,0)))
    probes = [*density(lines,verbose),*approaches(q)]
    check(grid,probes)
    print(f'PASS Headland {seed}, {len(lines)} lines, {2*len(probes)} two-way sweeps, '
          f'{triangles} triangles, {solids} solid, {batches} batches, {payload} geometry bytes')


def linked(seed):
    """Repeat with the actual core and the two water sectors under these lots."""
    from delta import water
    from estuary import _layout

    site = Works()
    q = Frame(site,3,0,0)
    _layout(site, seed, offshore=True)
    water(q)
    water(Frame(site,2,0,0))
    headland.build(q,seed)
    _group(site)
    mesh_check(site)
    grid,_,_,_ = index(site,validate=False)
    probes = [*site.tests, *density(list(headland.lines(q)), False), *approaches(q)]
    for x in (-200,200):
        probes.append(('extended run',*q.p(x,6.5,420),*q.p(x,6.5,984),5.5,True))
        for z in range(420,979):
            probes.append(('joined deck',*q.p(x,.035,z),*q.p(x,-.035,z),.001,False))
    check(grid,probes)
    print(f'PASS Headland with central quays {seed}, {len(probes)*2} sweeps')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, action='append')
    parser.add_argument('--verbose', action='store_true')
    parser.add_argument('--joined', action='store_true', help='Also sweep the link to the central quays')
    args = parser.parse_args()
    for seed in args.seed or (198604,42):
        verify(seed,args.verbose)
        if args.joined:
            linked(seed)
