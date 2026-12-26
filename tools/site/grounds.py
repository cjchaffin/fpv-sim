"""Authored yard footprints, service roads and contact dirt in world metres.

The binary ground sheet contains scalar weights, never rendered pixels.
Rebuild it with the meshes. The ground stays at Y zero for the fixed step
collision model. Grates and paint stand only millimetres above that datum.
"""

import math
import struct
from pathlib import Path
from random import Random

# X, Z, width and length limits for the irregular areas of reclaimed pavement.
HARD = [
    (-91,-61,93,63), (-82,28,47,78), (-54,32,84,68),
    (-56,-116,-21,-78), (-90,-133,93,-101), (-88,-183,63,-115),
    (-73,-191,-16,-169), (6,-201,92,-112), (-66,-212,-8,-180),
    (-204,-82,-106,33), (-189,-126,-131,39), (-201,-22,-143,90),
    (-148,-36,-90,55), (-202,-17,-177,41),
    (103,-88,209,50), (117,-129,203,34), (92,-69,180,16),
    (141,-141,210,-75), (123,32,178,62),
    (-150,100,-100,160), (-208,103,-144,133), (-199,124,-174,141),
    (139,113,212,186), (170,124,217,177),
    (-11,65,12,168), (-21,126,20,165),
]
SLABS = [
    (-20,-33,19,61), (23,-32,76,11), (31,12,78,32),
    (-63,7,-21,26), (-66,-40,-23,-9), (8,41,47,74),
    (-181,-97,-127,-12), (-187,6,-162,32),
    (113,-60,205,38), (143,114,207,159),
    (-201,108,-176,131), (-145,108,-104,157),
    (-85,-190,-12,-118), (3,-193,88,-125),
    (-51,-127,72,-97), (-91,28,-60,59),
    (-16,128,15,165),
]
# [axis, centre, start, end, full width]. Link each district with the arterial
# on the north. Negative Z is north and the +X road runs to the expansion edge.
ROADS = [
    ('x',-82.5,-244,258,12.6), ('x',83,-213,213,10.5),
    ('z',-98,-151,133,10.2), ('z',96,-144,174,10.2),
    ('z',-212,-82.5,85,9.8), ('z',213,-85,174,9.8),
    ('z',-124,42,122,9.2), ('x',118,-207,-144,8.6),
    ('x',133,-112,-61,8.8), ('z',-62,76,133,8.4),
    ('x',174,95,205,9.8), ('z',158,39,131,9.6),
    ('x',-134,86,211,8.9), ('x',-148,-171,-82,8.8),
    ('z',-174,-151,-81,7.8), ('z',-45,-111,-82,9.7),
    ('z',-176,14,88,9.6), ('z',144,11,91,8.7),
    ('z',0,-84,157,10.9), ('x',34,-116,139,9.8),
    ('x',-35,-101,104,7.2), ('x',-108,-83,100,8.9),
    ('z',77,-96,92,8.4), ('z',-46,22,87,7.1),
    ('x',-203,-43,81,8.7), ('z',-85,-181,-98,8.2),
    ('z',-44,-203,-183,8.4), ('z',63,-206,-181,10.8)
]
# Hand-authored quieter patches interrupt the large pavement islands.
SOIL = [(-73,-24,7,6), (-37,72,5,3), (-21,51,5,6), (78,57,7,3.2),
        (86,-7,5,19), (-68,-101,6,3), (-120,67,7,3.1),
        (-76,-175,3.1,9.6), (130,-97,7,3), (108,48,4,5), (-74,10,3,2)]
SCALE = 4
N = 512*SCALE
DARK = "353939"
CREAM = "d9cba9"
GOLD = "d4a945"


def index(m):
    return round((m+256)*SCALE)


def fade(x):
    return max(0,min(255,int(x*255)))


def rectangle(field, coords, softness=1.5, corner=2.0):
    x0,z0,x1,z1=coords
    dx=(x1-x0)*.5
    dz=(z1-z0)*.5
    cx=(x0+x1)/2
    cz=(z0+z1)/2
    lo=max(0,index(x0-softness))
    hi=min(N,index(x1+softness))
    if hi<=lo:return
    xd=[abs((i+.5)/SCALE-256-cx)-dx for i in range(lo,hi)]
    ramp=bytes(fade(.5-x/softness) for x in xd)
    for j in range(max(0,index(z0-softness)),min(N,index(z1+softness))):
        z=abs((j+.5)/SCALE-256-cz)-dz
        if z<-corner:
            span=ramp
        else:
            zz=max(0,z+corner)**2
            span=bytes(fade(.5-(math.sqrt(max(0,x+corner)**2+zz)-corner)/softness) for x in xd)
        start=j*N+lo
        old=field[start:start+hi-lo]
        if not old.count(0)==len(old):
            span=bytes(map(max,old,span))
        field[start:start+hi-lo]=span


def patch(field, x,z,rx,rz,amount=255, carve=False):
    # Smooth signed ellipse. Contact marks and roots feather into the soil.
    lo=max(0,index(x-rx))
    hi=min(N,index(x+rx))
    if hi<=lo:return
    columns=[(((i+.5)/SCALE-256-x)/rx)**2 for i in range(lo,hi)]
    for j in range(max(0,index(z-rz)),min(N,index(z+rz))):
        y=1.-(((j+.5)/SCALE-256-z)/rz)**2
        base=j*N+lo
        for k,d in enumerate(columns):
            if d>=y:continue
            weight=int((y-d)*amount)
            if carve:
                if field[base+k]>255-weight:field[base+k]=255-weight
            elif field[base+k]<weight:
                field[base+k]=weight


def bake(site, dest:Path):
    hard,concrete,road,settled=(bytearray(N*N) for _ in range(4))
    for box in HARD:rectangle(hard,box,2.7,3.45)
    for box in SLABS:rectangle(concrete,box,.74,1.1)
    for args in SOIL:patch(hard,*args,carve=True)
    bases={}
    roots=set()
    for (a,b,material),batch in site.chunks.items():
        if abs(a)>4 or abs(b)>4:continue
        if material not in {"iron","green","red","clad","wall","brick","bark","plate"}:continue
        p=batch.p
        for i in range(0,len(p),6):
            if p[i+1]<-.25 or p[i+1]>2.8:continue
            x,z=round(p[i]*1.6),round(p[i+2]*1.6)
            if material=="bark":roots.add((x,z))
            grade=207 if p[i+1]<.4 else (147 if p[i+1]<1.1 else 85)
            bases[x,z]=max(grade,bases.get((x,z),0))
    for x,z in sorted(roots):
        patch(hard,x/1.6,z/1.6,1.86,1.68,carve=True)
    for (x,z),v in bases.items():
        patch(settled,x/1.6,z/1.6,1.33,1.33,v)
    for axis,c,a,b,width in ROADS:
        half=width*.5
        dims=(a-1.,c-half,b+1.,c+half) if axis=='x' else (c-half,a-1.,c+half,b+1.)
        rectangle(hard,dims,1.18,.86)
        rectangle(road,dims,.69,.98)
        # Paired tyre sweeps in each lane. Darker than the aggregate.
        for sign in (-1,1):
            for lateral in (-.91,.91):
                offset=c+sign*(width*.238+lateral)
                left=max(0,index(a))
                right=min(N,index(b))
                for delta,value in [(-2,20),(-1,58),(0,84),(1,56),(2,14)]:
                    t=index(offset)+delta
                    start=t*N+left if axis=='x' else left*N+t
                    step=1 if axis=='x' else N
                    end=start+(right-left)*step
                    current=settled[start:end:step]
                    settled[start:end:step]=bytes(map(max,current,bytes([value])*len(current)))
    result=bytearray(N*N*4)
    for channel,values in enumerate([hard,concrete,road,settled]):result[channel::4]=values
    dest.write_bytes(struct.pack("<4sI",b"KG01",N)+result)
    print(f"Ground {N} x {N} | {len(bases)} contact points | {len(ROADS)} service road segments")


def stripe(s,x,z,sx,sz,color=CREAM,y=.008):
    x0,x1=x-sx*.5,x+sx*.5
    z0,z1=z-sz*.5,z+sz*.5
    s.face([(x0,y,z1),(x1,y,z1),(x1,y,z0),(x0,y,z0)],'paint',color,False)


def details(site,seed):
    rng=Random(seed^0x41535048)
    for axis,c,a,b,width in ROADS[:15]:
        # Leave crossing mouths open on both sides of the junctions.
        cuts=[a,b]
        for other,h,low,high,w in ROADS:
            if other!=axis and low-6<c<high+6 and a-7<h<b+7:cuts.append(h)
        for sign in (-1,1):
            pos=a+1
            while pos<b:
                d=rng.uniform(2.6,6.2)
                mid=pos+d*.5
                if min(abs(mid-x) for x in cuts)>6.7 and rng.random()>.09:
                    u=c+sign*(width/2-.53)
                    line=(mid,u,d,.108) if axis=='x' else (u,mid,.108,d)
                    stripe(site,*line,CREAM if rng.random()<.65 else "b3ada2")
                pos+=d+rng.uniform(.07,.32)
        if c!=-82.5:
            pos=a+3
            while pos<b:
                if min(abs(pos-k) for k in cuts)>6 and rng.random()>.17:
                    stripe(site,*((pos,c,3.7,.113) if axis=='x' else (c,pos,.113,3.7)),GOLD)
                pos+=7.5
    for x,z in [(-6.,53.4),(6.,41.6),(12.,-33.9),(53.7,29.6),(-13.,-77.25),(-67.,38.9),
                (-102.3,-34.),(-25.,87.3),(131.,78.7),(90.9,103.2),(211.,167.4),(-147.,113.8),
                (-125.,87.1),(179.,54.4),(-31.,-86.9),(-45.,-95.)]:
        stripe(site,x,z,1.08,.57,DARK,.013)
        for n in range(9):stripe(site,x-.45+.1115*n,z,.06,.46,"8f8977",.016)
        for v in [-.236,.236]:stripe(site,x,z+v,.994,.053,"6e716b",.018)
    # Opaque inspection ports, with crossed tread bars and a narrow lip.
    for x,z in [(-2.8,51.43),(92.53,50.2),(95.,-9.87),(25.6,-81.),(-115.,82.3),
                (-29.4,-42.6),(50.8,86.3),(143.,62.4),(151.3,174.4),(-207.,-45.7),(-70.2,132.)]:
        site.tube((x,.001,z),(x,.012,z),.415,'iron',DARK,False,18)
        site.tube((x,.012,z),(x,.016,z),.353,'plate','776859',False,18)
        for v in [-.124,.124]:stripe(site,x+v,z,.038,.58,'332e2a',.018)
    site.views.extend([
        ['south_link',115,26,199,158,7,139,62],
        ['canal_road',-1,1.05,-79,95,3,-84,63],
        ['central_yard',-10,1.85,53,20,4.5,27,66],
        ['apron_plan',-3,80,172,5,-28,50,58]])
