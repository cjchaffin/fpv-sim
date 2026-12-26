"""A small deterministic mesh compiler. Metre-space geometry is shared by render and CCD."""
import math
import json
import struct
from collections import defaultdict
from array import array
from functools import lru_cache
from math import cos,sin,tau,sqrt

X=(1.,0.,0.)
Y=(0.,1.,0.)
Z=(0.,0.,1.)
def add(a,b): return (a[0]+b[0],a[1]+b[1],a[2]+b[2])
def sub(a,b): return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def mul(a,k): return (a[0]*k,a[1]*k,a[2]*k)
def dot(a,b): return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def length(a):return sqrt(dot(a,a))
def norm(a):return mul(a,1./max(length(a),1e-10))
def lerp(a,b,t):return add(a,mul(sub(b,a),t))
def basis(axis):
    v=norm(cross(axis,Y if abs(axis[1])<.98 else Z))
    return v,cross(axis,v)
def yaw(t):return (cos(t),0,-sin(t)),Y,(sin(t),0,cos(t))

@lru_cache(maxsize=1024)
def rgb(h):
    if isinstance(h,tuple):return h
    return tuple((int(h[j:j+2],16)/255.)**2.2 for j in (0,2,4))

class Batch:
    __slots__=('p','n','uv','colors','solid','decor')
    def __init__(self):
        self.p=array('f');self.n=array('f');self.uv=array('f');self.colors=array('f')
        self.solid=array('i');self.decor=array('i')
    def put(self,points,normal,color,solid,uv=None,normals=None):
        start=len(self.p)//3
        idx=self.solid if solid else self.decor
        if len(points)==3: idx.extend((start,start+2,start+1))
        else: idx.extend((start,start+2,start+1,start,start+3,start+2))
        r,g,b=rgb(color)
        if uv is None:
            i=max(range(3),key=lambda j:abs(normal[j]))
            u,v=(2,1) if i==0 else ((0,2) if i==1 else (0,1))
        for k,q in enumerate(points):
            self.p.extend(q)
            self.n.extend(normal if normals is None else normals[k])
            self.uv.extend((q[u],-q[v]) if uv is None else uv[k])
            self.colors.extend((r,g,b,1.0))

class Site:
    def __init__(self):
        self.chunks=defaultdict(Batch)
        self.labels=[];self.lights=[];self.pads=[];self.tests=[];self.views=[]
    def batch(self,p,mat):
        return self.chunks[math.floor((p[0]+32)/64),math.floor((p[2]+32)/64),mat]
    def face(self,points,mat,color='ffffff',solid=True,uv=None,normals=None):
        a,b,c=points[:3];n=norm(cross(sub(b,a),sub(c,a)))
        self.batch(a,mat).put(points,n,color,solid,uv,normals)
    def box(self,p,size,mat='iron',color='ffffff',solid=True,axes=(X,Y,Z)):
        half=[mul(v,l*.5) for v,l in zip(axes,size)]
        m=self.batch(p,mat)
        for i in range(3):
            u,v=half[(i+1)%3],half[(i+2)%3]
            for sign in (1,-1):
                q=add(p,mul(half[i],sign))
                a=mul(u,sign)
                m.put((sub(sub(q,a),v),sub(add(q,a),v),add(add(q,a),v),add(sub(q,a),v)),
                      mul(axes[i],sign),color,solid)
    def beam(self,a,b,width,height=None,mat='iron',color='ffffff',solid=True):
        d=sub(b,a);axis=norm(d);u,v=basis(axis)
        self.box(lerp(a,b,.5),(width,height or width,length(d)),mat,color,solid,(u,v,axis))
    def tube(self,a,b,r,mat='iron',color='ffffff',solid=True,sides=12,r2=None,caps=True,inside=False):
        length_=length(sub(b,a))
        if length_<.00001:return
        r2=r if r2 is None else r2
        axis=norm(sub(b,a));u,v=basis(axis)
        m=self.batch(lerp(a,b,.5),mat)
        dirs=[add(mul(u,cos(i*tau/sides)),mul(v,sin(i*tau/sides))) for i in range(sides)]
        start=[add(a,mul(d,r)) for d in dirs];end=[add(b,mul(d,r2)) for d in dirs]
        ns=[norm(add(d,mul(axis,(r-r2)/length_))) for d in dirs]
        for i in range(sides):
            j=(i+1)%sides;s0=i*tau*r/sides;s1=(i+1)*tau*r/sides
            pts=(start[i],start[j],end[j],end[i])
            uv=((s0,0),(s1,0),(s1,-length_),(s0,-length_))
            normals=(ns[i],ns[j],ns[j],ns[i])
            if inside:
                pts=pts[::-1];uv=uv[::-1];normals=tuple(mul(q,-1.) for q in normals[::-1])
            m.put(pts,ns[i],color,solid,uv,normals)
            if caps:
                m.put((a,start[j],start[i]),mul(axis,-1),color,solid)
                m.put((b,end[i],end[j]),axis,color,solid)
    def label(self,p,s,h,yaw_deg=0,col='ede5c8'):
        self.labels.append([*p,s,h,yaw_deg,col])
    def test(self,name,a,b,r=.19,clear=True):
        self.tests.append([name,*a,*b,r,clear])
    def save(self,path,seed):
        meta=json.dumps(dict(seed=seed,labels=self.labels,lights=self.lights,pads=self.pads,tests=self.tests,views=self.views),
                        ensure_ascii=False,separators=(',',':')).encode('utf8')
        with open(path,'wb') as out:
            out.write(b'KFP3')
            out.write(struct.pack('<I',len(meta)));out.write(meta)
            out.write(struct.pack('<I',len(self.chunks)))
            nt=nv=nc=0
            for (i,j,mat),batch in sorted(self.chunks.items()):
                name=mat.encode();out.write(struct.pack('<I',len(name)));out.write(name)
                n=len(batch.p)//3
                ni=len(batch.solid)+len(batch.decor)
                out.write(struct.pack('<III',n,ni,len(batch.solid)))
                assert len(batch.n)==n*3 and len(batch.uv)==n*2 and len(batch.colors)==n*4
                for a in (batch.p,batch.n,batch.uv,batch.colors,batch.solid,batch.decor):
                    a.tofile(out)
                nt+=ni//3;nv+=n;nc+=len(batch.solid)//3
        print(f'{path.stem} {seed} | {len(self.chunks)} batches, {nv} vertices, {nt} faces, {nc} collision, {len(self.tests)} probes, {path.stat().st_size} bytes')
