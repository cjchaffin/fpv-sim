"""Bake Northbank into the scratch staging area. Seed controls growth and weathering only."""
import argparse, math, time
from pathlib import Path
from random import Random
from mesh import *
from works import Works,STEEL,OXIDE,SAFETY,TEAL,DARK,CREAM
from relief import ridge
import rail
import botany
import east

class Northbank(Works):
    def terrain(self,seed):
        rng=Random(seed+9)
        for ix in range(-13,13):
            for iz in range(-13,13):
                x,z=ix*20+10,iz*20+10
                m='asphalt'
                if max(abs(x),abs(z))>=230 or (x>90 and z>85) or z>166:m='grass'
                if abs(x)<65 and abs(z)<65:m='crack' if rng.random()<.2 else 'floor'
                self.face([(x-10,0,z+10),(x+10,0,z+10),(x+10,0,z-10),(x-10,0,z-10)],m,rng.choice(['ededeb','f8f6e9','ffffff']))
        # Apron markings and broken expansion joints.
        for x in [-5.12,5.12]:
            for z in range(35,150,6):
                self.box((x,.006,z),(.16,.01,3.54),'paint',SAFETY,False)
        for z in (35.32,47.11,58.86,65.14,91.05):
            self.box((0,.005,z),(29,.006,.043),'paint','534f41',False)
        for i in range(12):
            self.box((7.56+i*3.32,.012,66.34),(.091,.005,6.2),'paint','dbceb4',False)
        for i in range(-10,11):
            self.box((i*22,.006,-82.5),(10.8,.009,.17),'paint',CREAM,False)
        ridge(self,seed)
    def growth(self,seed):
        rng=Random(seed+12)
        def grass(x,z,h):
            a=rng.random()*tau
            shade=rng.choice(['c8c77c','a6a876','ebce86','99ac68','a0a062'])
            for k in range(2):
                b=a+k*1.43;delta=(h*sin(b),0,h*cos(b))
                v=(rng.uniform(-.08,.08),h,0)
                t=(x,-.017,z);l=sub(t,delta);r=add(t,delta)
                self.face([l,r,add(r,v),add(l,v)],'tuft',shade,False,
                          [(.197,.88),(.489,.88),(.489,.755),(.197,.755)])
        def tree(x,z,h):
            p=(x,-.11,z)
            t=add(p,(h*rng.uniform(-.12,.12),h,h*rng.uniform(-.12,.12)))
            trunk=h*.021
            self.tube(p,t,trunk,'bark',CREAM,True,7,trunk*.22)
            for j in range(14):
                a=j*2.4
                s=lerp(p,t,.24+j*.047)
                radius=(.22-j*.011)*h
                end=add(s,(radius*cos(a),h*.165,radius*sin(a)))
                self.tube(s,end,trunk*.41,'bark','aaa38b',False,5,trunk*.12,False)
                for f in range(3):
                    b=a+f*2.0;mid=lerp(s,end,.83)
                    half=(sin(b)*radius*.9,0,cos(b)*radius*.9)
                    up=(cos(b)*h*.029,h*.22,sin(b)*h*.04)
                    l=sub(mid,half);r=add(mid,half)
                    self.face([l,r,add(r,up),add(l,up)],'twig',rng.choice(['aaa57e','858a62','9ba662','beb577']),False,
                              [(.035,.38),(.202,.38),(.202,.043),(.035,.043)])
        for i in range(188):
            a=tau*i/188
            r=rng.uniform(214.,265.)/max(abs(cos(a)),abs(sin(a)))
            tree(cos(a)*r,sin(a)*r,rng.uniform(6.,22.))
        for x,z in [(-19,26),(-19,22),(19,-21),(21,22),(24,17),(-30,32),(-13,45),(17,35),
                    (-17,34),(-30,51),(29,59),(-19,-40),(32,-10),(61,15),(72,31),(73,29),(-47,81)]:
            tree(x,z,rng.uniform(3.4,10.2))
        for x,z,rx,rz,count in [(-17,34,7,1.7,85),(16,34,6,1.65,78),(-14,58,8,22,110),(13,55,5,3,45),
                              (-21,0,2.1,31,147),(21,0,1.7,30,141),(0,-35,19,2,150),(48,-27,18,7,230),
                              (-62,38,28,2.4,162),(-62,46,28,1.85,132),(64,14,4,35,130),(34,19,12,3,130)]:
            for _ in range(count):grass(x+rng.uniform(-rx,rx),z+rng.uniform(-rz,rz),rng.uniform(.21,1.03))
        for _ in range(1700):
            x=rng.uniform(-236,236);z=rng.uniform(-236,236)
            if abs(x)<50 and abs(z)<100: continue
            grass(x,z,rng.uniform(.21,1.27))
        for x,z in [(8.6,34),(-12,59),(-6.5,42),(9,51),(12.6,63),(-13,65),(-34,41.5),(37,6),(-3,86)]:
            for _ in range(12):grass(x+rng.uniform(-1.,1.),z+rng.uniform(-.14,.14),rng.uniform(.08,.32))
    def process(self):
        for i,x in enumerate([41,54.1,67.2]):
            for j,z in enumerate([2,-16.27]):
                self.tank(x,z,5.61,24.35 if j==0 else 28.5,open_top=(i==0 and j==0))
        self.conveyor((13.,18.,-24.),(65.,33.,-16.))
        self.catwalk(58,8.85,24.52,27,2.35)
        for x in [44.6,57.6,71.3]:
            self.box((x,12.15,9.18),(.41,24.3,.51),'iron',OXIDE)
            self.beam((x,20.8,9.18),(x,24.42,6.14),.286,.32,'iron',STEEL)
        for z in (17.4,25.4):
            for x in (38,48,58,68):
                self.tube((x,.04,z),(x,7.2,z),3.68,'green','ffffff',True,24)
                self.tube((x,7.2,z),(x,7.74,z),3.68,'iron',STEEL,True,24,.93)
                self.tube((x,7.74,z),(x,8.56,z),.93,'iron',STEEL)
                self.tube((x,3,z),(x,3.68,z),3.71,'iron',CREAM,True,24)
            self.pipe((38,9.,z),(70,9.,z),.42,OXIDE,6)
        self.stack(-34,-19,65)
        self.stack(-48,-19,57)
        self.rack(-85,-19,42,5.82)
        self.rack(-85,-19,53.2,4.35)
        self.rack(27,89,-42.8,7.38)
        self.rack(-68,22,-55.58,8.18)
        self.test('under pipe racks',(-46,1.8,72),(-46,1.8,31))
        self.test('return off turbine',(0,3,-44),(0,4,42))
        for x in [-27,-35.25,-43.5,-51.75,-60]:
            for z in [11.4,21.4]:
                h=12.5
                self.tube((x,2.45,z),(x,h,z),2.68,'clad','dae1d8',True,24)
                self.tube((x,.82,z),(x,2.45,z),.72,'iron',OXIDE,True,24,2.68)
                self.tube((x,h,z),(x,h+1.44,z),2.7,'iron',OXIDE,True,24,.42)
                for dx in (-1.68,1.68):
                    for dz in (-1.68,1.68):
                        self.box((x+dx,1.94,z+dz),(.18,3.87,.17),'iron',STEEL)
            self.pipe((x,14,11.4),(x,14,21.4),.29,TEAL,3)
        self.catwalk(-44,16.5,10.21,40,2.4)
        self.stairs(-65.,30.36,0,54,-1)
        self.conveyor((-76,4.08,16.31),(-44,16.36,16.31))
        for i in (-1,1):
            self.box((-78+i*5.5,4.48,16.5),(.43,8.97,12.6),'red',CREAM)
        self.box((-78,9.1,16.5),(11.55,.28,12.8),'clad',OXIDE)
    def yard(self):
        self.pads.extend([
          ['apron','Turbine apron',0,.072,66,0],
          ['boilers','Boiler row',-45.9,.072,72,0],
          ['silos','Silo approach',26.85,.072,36,17],
          ['inside','Turbine hall',0,.174,21,0],
          ['field','Test field',0,.072,154,0],
          ['roof','Roof deck',8.75,16.307,11.5,-75]])
        self.views.extend([
            ['launch',0,.21,66,0,8,32,73],
            ['yard',-.41,3.38,55,0,6,20,66],
            ['hall',-.56,3.75,22,0,6,-12,75],
            ['exit',1,5.88,-27,3,4,-69,73],
            ['silo',35,29.5,12,41,13,2,88],
            ['inside_silo',41,3.7,2,41,2.5,13,75],
            ['roof',-2,25,10,1,4,12,83],
            ['overview',93,65,106,-4,8,-8,53],
            ['side',-63,4.5,63,-40,4,37,73],
            ['hero',47,12,68,0,9,8,48]])
        self.test('apron climb',(0,.3,66),(0,18,66))
        self.test('test field',(0,.3,154),(0,.3,86))
        for i in (1,-1):
            self.box((i*2.82,.011,66),(.053,.02,2.5),'paint',CREAM,False)
            self.box((i*2.35,.011,64.78),(.94,.02,.053),'paint',CREAM,False)
        for x,z in [(14,40),(-22,58),(27,-34),(-38,-41),(31,76),(-63,84)]:
            self.tube((x,0,z),(x,10.8,z),.125,'iron',STEEL,True,9,.083)
            self.tube((x,10.71,z),(x-1.54,10.85,z),.071,'iron',STEEL,True,8)
            self.box((x-1.77,10.86,z),(.78,.24,.47),'iron',DARK)
            self.box((x-1.8,10.72,z),(.62,.056,.39),'lamp','ffd589',False)
            self.tube((x,0,z),(x,.75,z),.34,'wall',CREAM)
        for x,z in [(-13,43),(17,50),(20,51.1),(-21,-34),(29,14)]:
            self.box((x,.64,z),(2.45,1.28,.73),'wall','e0dec7')
            for i in range(5):
                self.box((x-1.1+i*.5,1,z+.37),(.22,.46,.029),'paint',SAFETY if i%2==0 else DARK,False)
        for x,z in [(-19,39),(-12,57),(26,42),(-44,-42)]:
            for j in range(3):
                self.tube((x+j*.63,0,z),(x+j*.63,.93,z),.302,'iron',[OXIDE,STEEL,TEAL][j],True,14)
                for h in [.24,.7]: self.tube((x+j*.63,h,z),(x+j*.63,h+.035,z),.317,'iron',DARK,False,14)
        for x,z in [(26,60),(32,63),(-33,67),(-39,70)]:
            self.box((x,1.32,z),(2.48,2.64,11.7),'red',STEEL if x>0 else CREAM)
            for sign in [-1,1]:
                self.box((x,1.32,z+sign*5.86),(2.42,2.53,.068),'clad',TEAL if x>0 else STEEL)
                for dx in [-.89,-.21,.21,.89]:
                    self.box((x+dx,1.34,z+sign*5.95),(.061,2.37,.072),'iron',CREAM)
                self.box((x+sign*1.24,2.64,z),(.1,.122,11.71),'iron',DARK)
    def create(self,seed):
        self.terrain(seed)
        self.hall()
        self.process()
        self.yard()
        rail.build(self,seed)
        east.build(self,seed)
        botany.grow(self,seed)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    parser.add_argument('--seed',type=int,default=198604)
    args=parser.parse_args()
    start=time.monotonic()
    district=Northbank()
    district.create(args.seed)
    district.save(args.output,args.seed)
    botany.bake_canopy(args.output.with_name('Northbank-canopy.png'))
    print(f'{time.monotonic()-start:.3f}s')
