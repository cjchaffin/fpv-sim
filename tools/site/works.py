"""Hand-authored Northbank modules. All measurements in metres, Y up."""
from mesh import *
from random import Random
import math

STEEL='939997'
OXIDE='b65a36'
CREAM='dedbc5'
SAFETY='ffc04a'
DARK='494948'
WEATHER='afaa9d'
TEAL='61928e'
RUST='d57643'
CHALK='eee7d7'

class Works(Site):
    def railing(self,a,b,color=SAFETY):
        n=max(1,math.ceil(length(sub(a,b))/2.8))
        for i in range(n+1):
            p=lerp(a,b,i/n)
            self.beam(p,add(p,Y),.047,.047,'iron',color)
        for h in (.49,1.0):
            self.beam(add(a,mul(Y,h)),add(b,mul(Y,h)),.049,.049,'iron',color)
    def ibeam(self,a,b,w=.25,h=.5,color=OXIDE):
        v=sub(b,a);axis=norm(v);u,t=basis(axis)
        self.beam(a,b,w*.15,h,'iron',color)
        for s in (-1,1):
            offset=mul(t,s*(h*.5-.024))
            self.beam(add(a,offset),add(b,offset),w,.048,'iron',color)
    def ladder(self,x,z,base,top):
        for s in (-.31,.31): self.box((x+s,(top+base)*.5,z),(.054,top-base,.062),'iron',SAFETY)
        for i in range(int((top-base)/.34)):
            self.box((x,base+.21+i*.34,z),(.64,.037,.046),'iron',STEEL)
    def flange(self,q,axis,r,color=OXIDE):
        self.tube(sub(q,mul(axis,.065)),add(q,mul(axis,.065)),r*1.23,'iron',color,True,16)
    def pipe(self,a,b,r=.3,c=STEEL,rings=4):
        v=norm(sub(b,a))
        self.tube(a,b,r,'iron',c,True,16)
        for i in range(rings):
            p=lerp(a,b,(i+.5)/rings)
            self.flange(p,v,r,DARK if i%3 else OXIDE)
    def catwalk(self,x,z,y,w,d,rail=True):
        self.box((x,y-.1,z),(w,.2,d),'plate',CREAM)
        self.box((x,y-.23,z),(w-.12,.15,d-.12),'iron',OXIDE)
        if not rail:return
        for s in [-1,1]:
            if w>d:self.railing((x-w*.5,y,z+s*(d*.5-.04)),(x+w*.5,y,z+s*(d*.5-.04)))
            else:self.railing((x+s*(w*.5-.04),y,z-d*.5),(x+s*(w*.5-.04),y,z+d*.5))
    def stairs(self,x,z,base,count,sign=1,w=1.8):
        h=.19;run=.295
        for i in range(count):
            self.box((x,base+(i+.5)*h,z+sign*(i+.5)*run),(w,.075,.316),'plate','c7bab2')
        for s in (-1,1):
            a=(x+s*w*.48,base-.15,z);b=(a[0],base+count*h-.15,z+sign*count*run)
            self.beam(a,b,.11,.22,'iron',OXIDE)
            self.railing(add(a,mul(Y,.15)),add(b,mul(Y,.15)))
    def window(self,p,width,height,side,rng,broken=True):
        axes=yaw(math.pi*.5) if side else (X,Y,Z)
        # Local damage doesn't consume the district random sequence. Keep
        # both faces and the 23 mm edge solid, including the sharp point.
        wear=Random(sum(round(k*100)*j for k,j in zip(p,(7517,31,1087))))
        def shard(points,tint):
            near=[add(add(add(p,mul(axes[0],u)),mul(Y,v)),mul(axes[2],-.0115)) for u,v in points]
            if dot(cross(sub(near[1],near[0]),sub(near[2],near[0])),axes[2])<0:
                near.reverse()
            far=[add(q,mul(axes[2],.023)) for q in near]
            self.face(near[::-1],'glass',tint)
            self.face(far,'glass',tint)
            for k in range(3):
                self.face([near[k-1],near[k],far[k],far[k-1]],'glass','d7e2c8')
        def slat(dx,dy,w,h,thickness,mat='iron',color=DARK,solid=True):
            q=add(add(p,mul(axes[0],dx)),mul(Y,dy))
            self.box(q,(w,h,thickness),mat,color,solid,axes)
        for s in (-1,1):
            slat(s*width/2,0,.125,height+.18,.24)
            slat(0,s*height/2,width+.2,.125,.24)
        cols,rows=4,3
        for i in range(1,cols):
            if broken and i==2: continue
            slat(width*(i/cols-.5),0,.057,height,.095)
        for j in range(1,rows):
            for i in range(cols):
                if broken and i in (1,2) and j==1:continue
                slat(width*((i+.5)/cols-.5),height*(j/rows-.5),width/cols,.055,.09)
        for j in range(rows):
            for i in range(cols):
                w,h=width/cols,height/rows
                u,v=width*((i+.5)/cols-.5),height*((j+.5)/rows-.5)
                edge=-1 if i<2 else 1
                if broken and j<=1 and i in (1,2):
                    if wear.random()<.74:
                        # Only the sill or lintel keeps teeth around a
                        # deliberately broken two-column flight corridor.
                        sign=2*j-1
                        a,b=u+edge*(w*.5-.015),v+sign*(h*.5-.018)
                        span=w*wear.uniform(.22,.76)
                        tip=wear.uniform(.072,.203)*min(1.,h)
                        shard([(a,b),(a-edge*span,b),(a-edge*span*.31,b-sign*tip)],'809898')
                    continue
                if rng.random()<.39:
                    sign=wear.choice([-1,1])
                    a,b=u+edge*(w*.5-.015),v+sign*(h*.5-.018)
                    if wear.random()<.78:
                        shard([(a,b),(a-edge*w*wear.uniform(.22,.93),b),
                               (a,b-sign*h*wear.uniform(.26,.88))],'8c9fa5')
                        if wear.random()<.56:
                            x,y=u-edge*(w*.5-.015),v-sign*(h*.5-.018)
                            shard([(x,y),(x+edge*w*.36,y),(x+edge*w*.1,y+sign*h*.21)],'667578')
                    continue
                slat(u,v,w-.045,h-.044,.029,'glass',rng.choice(['8c9fa5','87938d','728b93','859090']))
    def hall(self):
        rng=Random(628)
        # 36 x 64 m, 16 m eaves. Purposefully leave the main axis unobstructed.
        self.box((0,.041,0),(36.5,.122,64.5),'floor')
        for side in (-1,1):
            x=18*side
            for k in range(9):
                z=-32+k*8
                self.box((x,8,z),(.75,16,.75),'wall','cbc7bc')
                self.box((x,1.25,z),(1.05,2.5,1.08),'wall','aea891')
                self.box((x-side*.52,7.9,z),(.32,15.8,.46),'iron',OXIDE)
                self.box((x-side*.59,1.76,z),(.51,.31,.62),'iron',SAFETY,False)
                if k==8: continue
                mid=z+4
                if k not in (1,4,6):
                    self.box((x,2.7,mid),(.43,5.4,7.5),'brick')
                    if k%2:
                        self.box((x,7.02,mid),(.32,3.25,7.48),'clad',WEATHER)
                    else:
                        self.window((x,7.05,mid),7.34,3.22,True,rng)
                self.box((x,9.22,mid),(.51,1.2,7.55),'brick','d0c6b0')
                self.window((x,11.92,mid),7.35,4.1,True,rng,k%3!=1)
                self.box((x,15,mid),(.35,2,7.6),'clad','9c9e91')
            self.ibeam((x-side*.92,12.66,-32),(x-side*.92,12.66,32),.4,.73,OXIDE)
            self.box((x,16.1,0),(.88,.36,65.4),'iron','704435')
            for i in range(7):
                z=32*side
                mid=-18+(i+.5)*36/7.
                if i not in [2,3,4]:
                    self.box((mid,4.1,z),(36/7.+.004,8.2,.42),'brick')
                elif i!=3:
                    sign=1 if i==4 else -1
                    self.box((sign*6.66,4.1,z),(2.19,8.2,.45),'brick')
            for sx in [-1,1]:
                self.box((sx*5.52,4.5,z),(.58,9,.8),'wall','d3ccc0')
                self.box((sx*5.21,3.96,z),(.16,7.92,.95),'iron',SAFETY)
                self.box((sx*11.8,4.58,z+side*.244),(6.65,5.82,.07),'clad',TEAL)
                for k in range(4):
                    self.box((sx*11.8,1.71+k*.46,z+side*.287),(6.7,.045,.08),'iron',DARK)
                for dx in (8,15.38):
                    self.box((sx*dx,8.04,z),(.3,16.08,.81),'wall','b7b5ae')
            self.box((0,8.83,z),(36.36,1.34,.55),'brick')
            self.ibeam((-17.5,8.2,z+side*.3),(17.5,8.2,z+side*.3),.61,.53,OXIDE)
            for j in range(5):
                self.window(((j-2)*7.05,11.72,z),6.9,4.4,False,rng,j!=1)
            self.box((0,15.1,z),(36.2,2.35,.4),'clad',WEATHER)
            self.box((0,15.17,z+side*.24),(19.3,2.02,.12),'iron','313d40')
            self.label((0,15.17,z+side*.319),'N O R T H B A N K    /    01',1.42,180 if side<0 else 0)
            self.label((11.8,5.1,z+side*.32),'01',3.25,180 if side<0 else 0)
            self.label((-11.8,4.77,z+side*.32),'TURBINE',1.13,180 if side<0 else 0)
            self.box((0,8.03,z+side*.9),(11.12,.19,1.72),'iron',OXIDE)
            for s in (-1,1):
                self.box((s*4.97,7.66,z+side*.68),(.22,.53,.24),'lamp','ffd27e',False)
        # Roof deck with two clear dives between trusses. Metal battens trace the openings.
        for k in range(8):
            z=-28+k*8
            for s in [-1,1]:
                self.box((s*11.42,16.12,z),(13.54,.23,8.025),'clad',STEEL)
                self.box((s*4.64,16.31,z),(.29,.56,8.06),'iron',OXIDE)
            if k not in [2,5]:
                self.box((0,17.81,z),(9.64,.23,8.07),'clad',OXIDE)
                for sign in (-1,1):
                    self.box((sign*4.64,17,z),(.16,1.56,8.03),'glass','9aa9a7')
            else:
                for f in (-1,1):
                    self.box((0,17.04,z+f*3.96),(9.57,1.48,.15),'iron',OXIDE)
                self.test('roof dive '+str(k),(0,34,z),(0,1,z),.29)
        for k in range(9):
            z=-32+k*8
            for y in [14.15,15.87]:
                self.ibeam((-18,y,z),(18,y,z),.27,.27,OXIDE)
            for j in range(16):
                y=14.2 if j%2==0 else 15.8
                self.beam((-18+j*2.25,y,z),(-18+(j+1)*2.25,30.-y,z),.149,.15,'iron','9f5035')
            if k in [1,3,4,6,7]:
                for i in (-1,1):
                    self.box((9*i,13.76,z),(.52,.27,2.4),'iron',DARK)
                    self.box((9*i,13.61,z),(.42,.06,2.16),'lamp','ffe5a2',False)
        # Traveling crane, cable reels, stairs and suspended service gallery.
        for z in [6.25,8.22]:
            self.ibeam((-17.4,11.3,z),(17.4,11.3,z),.79,1.45,SAFETY)
        self.box((5.4,12.05,7.25),(4.2,.7,3.11),'iron',OXIDE)
        for x in [4.77,6.03]:
            self.tube((x,11.9,7.19),(x,6.5,7.19),.041,'iron',DARK,True,6)
        self.box((5.4,6.5,7.19),(1.72,.87,.68),'iron',SAFETY)
        self.hoist()
        self.catwalk(-14.71,-2,6.08,3.5,49)
        for z in [-24,-16,-8,0,8,16]:
            self.beam((-16.9,3.3,z),(-13.2,5.82,z),.23,.21,'iron',OXIDE)
        self.stairs(-14.7,31.94,.0,32,-1,2.18)
        for side in [-1,1]:
            for z in [-19.,-5.,13.5]:
                self.turbine(side*8.36,z,side)
            for h in [3.6,4.54]:
                self.pipe((side*16.83,h,-29.8),(side*16.83,h,28),.32,TEAL,8)
        # A demarcated concrete channel. Paint sits 3mm above the floor.
        for x in [-3.21,3.21]:
            self.box((x,.105,0),(.109,.005,62.55),'paint',SAFETY,False)
        self.test('central low pass',(0,.57,49),(0,.57,-43),.3)
        self.test('door left reveal',(-5.23,4,39),(-5.23,4,28),.18,False)
        self.test('side broken lights',(21,11.1,-28),(14,11.1,-28))
        self.test('roof sheet',(8,23,-12),(8,14,-12),.17,False)
        self.test('side transfer',(1,2.35,4),(35,2.35,4),.21)
        self.test('side pipe',(1,3.6,4),(35,3.6,4),.21,False)
        self.views.extend([
            ['broken_sash',5.9,10.86,40,-2,11.14,27,56],
            ['generator_end',5.22,3.19,22,8.46,3.4,15,55],
            ['crane_hook',2.9,5.34,14.86,5.4,7.29,7.2,66]])
    def hoist(self):
        for x in (4.77,6.03):
            self.tube((x,6.54,6.82),(x,6.54,7.56),.255,'iron',DARK)
            self.tube((x,6.54,6.77),(x,6.54,7.61),.11,'iron',STEEL)
        self.tube((5.4,5.74,7.19),(5.4,6.14,7.19),.156,'iron',DARK)
        self.tube((5.4,5.73,7.19),(5.4,5.84,7.19),.245,'iron',OXIDE)
        path=[(5.4,5.76),(5.4,5.62),(5.17,5.43),(5.1,5.21),(5.2,5.01),
              (5.4,4.92),(5.61,4.97),(5.73,5.12),(5.81,5.45)]
        for k,(a,b) in enumerate(zip(path,path[1:])):
            radius=.119 if k<6 else .096
            self.tube((*a,7.19),(*b,7.19),radius,'iron',DARK,True,8,.037 if k==7 else radius)
            if 0<k<7:
                self.tube((*a,7.087),(*a,7.293),radius,'iron',DARK,True,8)
        for s in [-1,1]:
            # Brake housing and drum wheels at the trolley.
            self.box((5.42+s*1.49,12.66,7.25),(.84,.71,2.43),'green',CREAM)
            self.tube((5.4+s*.33,12.71,7.25),(5.4+s*1.4,12.71,7.25),.39,'iron',STEEL)
            for h in (6.07,8.43):
                self.tube((5.4+s*1.52,11.88,h-.112),(5.4+s*1.52,11.88,h+.112),.28,'iron',DARK)
            for x in (-1.21,2.47):
                self.box((x,11.29,7.23+s*1.22),(.1,.49,.38),'iron',DARK)
            self.box((.62,11.29,7.23+s*1.41),(4.21,.7,.086),'paint','3c3930')
            self.label((.62,11.29,7.23+s*1.462),'S W L    32 t',.476,0 if s>0 else 180)
            for x in [-15.5,-10.2,-4.9,4.9,10.2,15.5]:
                self.box((x,11.3,7.23+s*1.098),(.083,1.38,.55),'iron','d38a27')
                for d in [-.51,0,.51]:
                    self.tube((x,11.3+d,7.23+s*1.371),(x,11.3+d,7.23+s*1.41),
                              .044,'iron',DARK,False,6)
        self.test('hung hook',(5.4,4.93,6.),(5.4,4.93,8.),.125,False)
        self.test('below hook',(5.4,4.2,5.4),(5.4,4.2,9.),.235)
    def turbine(self,x,z,side):
        self.box((x,.91,z),(4.25,1.72,8.48),'wall',WEATHER)
        self.box((x,1.85,z),(3.84,.43,8.11),'iron',DARK)
        self.tube((x,3.22,z-3.5),(x,3.22,z+3.52),1.35,'green',CREAM,True,24)
        for dz in [-3.46,-2.7,-1.3,0,1.3,2.7,3.49]:
            self.tube((x,3.22,z+dz-.093),(x,3.22,z+dz+.093),1.5,'iron',STEEL,True,24)
        for s in (-1,1):
            self.tube((x,3.22,z+s*3.4),(x,3.22,z+s*3.99),.85,'iron',OXIDE,True,16)
            self.tube((x,3.22,z+s*3.93),(x,3.22,z+s*4.07),.36,'iron',DARK)
            # Vent slots, split casing and service covers lie within the
            # swept body of the existing housings. The protruding shafts
            # and lubrication pipe have real contact faces.
            exposed=(z==-5. or side*s<0)
            for i in range(20):
                t=i*tau/20
                ex,ey=x+sin(t)*1.132,3.22+cos(t)*1.132
                axes=((cos(t),-sin(t),0),(sin(t),cos(t),0),Z)
                self.box((ex,ey,z+s*3.596),(.138,.335,.021),'paint',DARK,False,axes)
                self.tube((x+sin(t)*1.4,3.22+cos(t)*1.4,z+s*3.565),
                          (x+sin(t)*1.4,3.22+cos(t)*1.4,z+s*3.633),.055,'iron',DARK,False,6)
                if i%2==0:
                    self.tube((x+sin(t)*.741,3.22+cos(t)*.741,z+s*3.98),
                              (x+sin(t)*.741,3.22+cos(t)*.741,z+s*4.041),.064,'iron',STEEL,False,6)
            self.tube((x,3.22,z+s*4.031),(x,3.22,z+s*4.16),.247,'iron',STEEL,True,14)
            self.tube((x,3.22,z+s*4.137),(x,3.22,z+s*4.18),.131,'iron',DARK,True,12)
            for sign in (-1,1):
                self.box((x+sign*1.39,3.2,z+s*1.74),(.318,.162,3.43),'iron',STEEL)
                self.box((x+sign*1.47,2.39,z+s*2.76),(.41,.76,.37),'iron',DARK)
            if exposed:
                self.box((x+side*.94,2.58,z+s*3.86),(.273,1.07,.321),'iron',TEAL)
                self.tube((x+side*.96,3.094,z+s*3.83),(x+side*.48,3.094,z+s*3.83),.098,'iron',TEAL)
            else:
                for j in range(9):
                    self.box((x-.636+j*.159,3.218,z+s*4.205),(.027,1.49,.032),'iron',SAFETY)
                for dy in [-.754,.754]:
                    self.box((x,3.22+dy,z+s*4.21),(1.40,.092,.067),'iron',SAFETY)
                for sx in [-.664,.664]:
                    self.box((x+sx,1.99,z+s*4.09),(.18,.46,.44),'iron',DARK)
                    self.box((x+sx,2.98,z+s*4.2),(.065,2.01,.066),'iron',SAFETY)
        for z0 in [-2.3,1.82]:
            self.box((x-side*1.533,3.12,z+z0),(.214,.668,1.151),'iron','344944')
            for k in range(6):
                self.box((x-side*1.652,3.13,z+z0-.402+k*.162),(.04,.52,.036),'iron',STEEL,False)
        for s0 in [-2.886,0.,2.886]:
            self.box((x-side*2.13,.84,z+s0),(.107,1.58,.245),'iron','6f695d')
            for height in [.26,1.46]:
                self.box((x-side*2.21,height,z+s0),(.069,.12,.133),'iron',DARK,False)
        self.pipe((x,4.24,z),(x,5.7,z),.41,OXIDE,1)
        self.pipe((x,5.7,z),(x+side*3.51,5.7,z),.4,OXIDE,2)
        self.pipe((x+side*3.51,5.7,z),(x+side*3.51,.1,z),.4,OXIDE,3)
        self.box((x,4.72,z-2.23),(1.55,.62,1.35),'iron',TEAL)
    def tank(self,x,z,r,h,open_top=False):
        self.tube((x,0,z),(x,.62,z),r+.43,'wall','c9c1b3',True,36)
        if open_top:
            # True hollow wall with opposed ground-level portals.
            for i in range(36):
                t=i*tau/36
                level=5.4 if min(i,36-i,abs(i-18))<=2 else .5
                self.box((x+r*sin(t),(h+level)*.5,z+r*cos(t)),(2*r*math.tan(math.pi/36)+.049,h-level,.27),'wall',CREAM,True,yaw(t))
            self.test('silo centre',(x,h+6,z),(x,1.2,z),.35)
            self.test('silo cross bore',(x,2.64,z+r+3),(x,2.64,z-r-3),.33)
            self.test('silo wall',(x,6,z+r+3),(x,6,z-r-3),.19,False)
        else:
            self.tube((x,.55,z),(x,h,z),r,'wall','ddd7ca',True,36)
            self.tube((x,h,z),(x,h+1.73,z),r+.2,'clad',OXIDE,True,36,1.34)
            self.tube((x,h+1.69,z),(x,h+3.1,z),1.34,'iron',STEEL,True,18)
        for i in [0,1,2,3,4,5]:
            y=h-.21-i*.55
            if open_top:
                for j in range(36):
                    t=j*tau/36
                    self.box((x+(r+.16)*sin(t),y,z+(r+.16)*cos(t)),(r*.18,.29,.078),'iron',SAFETY if i%2==0 else OXIDE,False,yaw(t))
            elif i%2==0:self.tube((x,y-.43,z),(x,y+.15,z),r+.057,'iron',OXIDE,True,36)
        for i in range(24):
            a=i*tau/24;b=(i+1)*tau/24
            p=lambda t,ht:(x+(r-.09)*sin(t),ht,z+(r-.09)*cos(t))
            self.beam(p(a,h),p(a,h+1.13),.065,.065,'iron',SAFETY)
            self.beam(p(a,h+1.13),p(b,h+1.13),.063,.063,'iron',SAFETY)
        self.ladder(x+r*.73,z+r*.74,.1,h+1.12)
        self.label((x,h*.6,z+r+.19),'06' if open_top else 'N',r*.87,0,'763725')
    def stack(self,x,z,h):
        self.box((x,1.58,z),(9,3.16,9),'wall','c4c3b8')
        for j in range(12):
            r=3.65-j*.12
            mat='brick' if j<8 else 'wall'
            self.tube((x,h*j/12,z),(x,h*(j+1)/12,z),r,mat,('ffffff' if j<8 or j%2==0 else 'c94e29'),True,28,r-.12,False)
            self.tube((x,h*j/12,z),(x,h*(j+1)/12,z),r-.12,'wall',DARK,False,28,r-.24,False,True)
        # Only a rim at the top, with a real bore all the way down.
        for j in range(28):
            t=j*tau/28
            self.box((x+2.14*sin(t),h,z+2.14*cos(t)),(.51,.34,.31),'iron',DARK,True,yaw(t))
        for j in [2,5,8,11]:
            r=3.65-j*.12
            y=h*j/12
            for i in range(20):
                t=i*tau/20
                self.box((x+(r+.51)*sin(t),y,z+(r+.51)*cos(t)),((r+.99)*.321,.14,1.04),'iron',OXIDE,True,yaw(t))
                self.box((x+(r+1)*sin(t),y+.99,z+(r+1)*cos(t)),((r+1)*.32,.064,.071),'iron',SAFETY,True,yaw(t))
                self.box((x+(r+1)*sin(t),y+.49,z+(r+1)*cos(t)),(.075,.96,.075),'iron',OXIDE)
        self.test('stack well',(x,h+12,z),(x,4.35,z),.32)
    def rack(self,x1,x2,z,h):
        bays=math.ceil((x2-x1)/9)
        for j in range(bays+1):
            x=x1+(x2-x1)*j/bays
            for s in (-1,1):
                self.box((x,.46,z+2*s),(.76,.92,.76),'wall')
                self.ibeam((x,.66,z+2*s),(x,h,z+2*s),.31,.39)
                self.beam((x,h-1.71,z+2*s),(x,h-.28,z+.62*s),.16,.16,'iron',STEEL)
            self.ibeam((x,h-.21,z-2.5),(x,h-.21,z+2.5),.33,.38,STEEL)
        for i in range(4):
            p=z-1.51+i*.99
            r=[.46,.23,.32,.41][i]
            self.pipe((x1,h+r,p),(x2,h+r,p),r,[TEAL,SAFETY,STEEL,OXIDE][i],bays)
    def conveyor(self,a,b):
        # Open truss overhead bridge, including a fly-through above the belt.
        d=sub(b,a);axis=norm(d);u,v=basis(axis)
        n=math.ceil(length(d)/3.4)
        self.beam(a,b,3.27,.28,'plate',STEEL)
        for side in (-1,1):
            def q(t,h):return add(add(lerp(a,b,t),mul(u,1.62*side)),mul(Y,h))
            for h in (.22,3.32):self.beam(q(0,h),q(1,h),.21,.27,'iron',OXIDE)
            for i in range(n):
                self.beam(q(i/n,.3),q(i/n,3.32),.115,.12,'iron',STEEL)
                self.beam(q(i/n,.25),q((i+1)/n,3.3),.126,.13,'iron',OXIDE)
                if i%5==0:
                    x,y,z=q(i/n,0);self.box((x,y*.5,z),(.34,y,.34),'iron',STEEL)
        for i in range(n+1):
            p=add(lerp(a,b,i/n),mul(Y,3.3))
            self.beam(sub(p,mul(u,1.77)),add(p,mul(u,1.77)),.21,.22,'iron',OXIDE)
