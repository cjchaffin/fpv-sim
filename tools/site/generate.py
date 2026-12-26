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
import cooling
import switchyard
import processing
import dispatch
import grounds
import reclamation

class Northbank(Works):
    def terrain(self,seed):
        for ix in range(-13,13):
            for iz in range(-13,13):
                x,z=ix*20+10,iz*20+10
                self.face([(x-10,0,z+10),(x+10,0,z+10),(x+10,0,z-10),(x-10,0,z-10)],'yard')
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
        cooling.build(self,seed)
        switchyard.build(self,seed)
        processing.build(self,seed)
        dispatch.build(self,seed)
        reclamation.build(self,seed)
        grounds.details(self,seed)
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
    grounds.bake(district,args.output.with_name('Northbank-ground.site'))
    botany.bake_canopy(args.output.with_name('Northbank-canopy.png'))
    print(f'{time.monotonic()-start:.3f}s')
