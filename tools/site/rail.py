"""West siding. Deterministic dressing on an authored rail and hoist layout.

All dimensions in metres. Keep the through road, maintenance aisle, transfer
door at Z=-38, overhead crane bore and the roof cut clear of random dressing.
"""
from math import pi, sin, cos
from random import Random

from mesh import add, yaw
from works import STEEL, OXIDE, CREAM, SAFETY, DARK, TEAL, CHALK


COAL = "33383a"
RUST = "9b5539"
CRANE = "ec9e2d"
CHROME = "c3c7c1"
BLACK = "1c2223"
SLATE = "607478"
WINDOW = "77929a"
TRACKS = (-176, -166, -146)
ROAD = -82.5


def build(site, seed):
    """Add the west rail precinct to a Works instance without modifying the terrain."""
    rng = Random(seed + 7007)
    for x in TRACKS:
        _track(site, x, rng)
    _crossing(site)
    _gantry(site)
    _shed(site, rng)
    _freight(site, rng)
    _forklift(site, -135.12, -43.34)
    _crates(site, rng)
    _boxcar(site, -166, -38, "NW 614", "red", False)
    _boxcar(site, -166, 43, "NW 207", "green", True)
    _tank_car(site, -146, 28, "4172", STEEL)
    _tank_car(site, -146, 44, "4173", CREAM)
    _hopper(site, -166, -56)
    _water_tower(site, -199, -109)
    _probes(site)


def _track(s, x, rng):
    # 1.435 m gauge between inner faces. Keep the low deck real for skimming.
    z0, z1 = (-122, 69) if x != -146 else (-114, 61)
    length = z1 - z0
    middle = (z0 + z1) / 2
    s.box((x, 0.016, middle), (3.62, 0.046, length + 1.2), "crack", "8b8984")
    for i in range(int(length / 0.69)):
        z = z0 + 0.33 + i*0.69
        if abs(z - ROAD) < 4.4:
            continue
        offset = rng.uniform(-0.045, 0.045)
        tint = rng.choice(["775d51", "68564c", "78675c", "695447", "584a43"])
        s.box((x + offset, 0.083, z), (2.69, 0.127, 0.235), "bark", tint,
              axes=yaw(rng.uniform(-0.012, 0.012)))
        # Steel chairs at the exposed rail ends and by the boxcar loading bay.
        if (x==-176 and z>56) or (x==-166 and abs(z+38)<4.8):
            for side in [-1,1]:
                s.box((x+side*0.755,0.164,z),(0.342,0.048,0.179),"iron",COAL)
    for sign in (-1, 1):
        rail = x + sign * 0.755
        for h, w, thick, color in [(0.156, 0.157, 0.023, RUST), (0.213, 0.028, 0.10, RUST),
                                   (0.281, 0.075, 0.039, CHROME)]:
            s.box((rail, h, middle), (w, thick, length), "iron", color)
        for z in range(z0+7, z1, 14):
            s.box((rail, 0.213, z), (0.089, 0.112, 0.71), "iron", COAL)
    # End buffers leave room for the launch approach at the main south siding.
    for z, sign in [(z0, -1), (z1, 1)]:
        if sign == 1 and x == -176:
            continue
        for side in (-1, 1):
            p = x + side * 0.755
            s.beam((p, 0.27, z), (p, 1.21, z - sign*1.18), 0.19, 0.21, "iron", RUST)
            s.beam((p, 0.27, z-sign*2.46), (p, 1.24, z - sign*1.18), 0.19, 0.21, "iron", RUST)
        s.box((x, 1.27, z-sign*1.18), (2.47, 0.43, 0.26), "paint", SAFETY)
        for side in (-1, 1):
            s.box((x + side*0.755, 1.27, z-sign*1.34), (0.41, 0.42, 0.23), "iron", COAL)


def _crossing(s):
    # Rubber crossing panels fit between the rail heads.
    for a, b in [(-183,-176.84),(-176.69,-175.31),(-175.16,-166.84),
                 (-166.69,-165.31),(-165.16,-146.84),(-146.69,-145.31),(-145.16,-140)]:
        s.box(((a+b)*0.5, 0.137, ROAD), (b-a, 0.30, 9.16), "asphalt", "beb8a8")
        for side in (-1,1):
            s.box(((a+b)*0.5, 0.292, ROAD+side*4.23), (b-a,0.01,0.095), "paint", CREAM, False)
    for x, sign in [(-183,-1),(-140,1)]:
        s.beam((x,0.14,ROAD),(x+sign*4, -0.14, ROAD), 9.16,0.29,"asphalt","beb8a8")
        # Old crossing gates with stiff arms held up. No moving hazards.
        z = ROAD + sign*5.24
        p = x + 0.75*sign
        s.box((p,0.44,z),(1.1,0.88,0.98),"wall",STEEL)
        s.box((p,1.25,z),(0.76,0.92,0.73),"iron",SAFETY)
        s.tube((p,1.68,z),(p,5.68,z),0.073,"iron",CHROME,True,8)
        for a in [-1,1]:
            s.beam((p,4.33,z+a*0.92),(p,5.52,z-a*0.92),0.09,0.21,"paint",CREAM)
            s.tube((p-0.19,3.6,z+a*0.38),(p+0.19,3.6,z+a*0.38),0.331,"iron",BLACK,True,10)
            s.tube((p+sign*0.17,3.6,z+a*0.38),(p+sign*0.21,3.6,z+a*0.38),
                   0.192,"paint","c74026",False,10)
        s.beam((p,3.6,z-0.55),(p,3.6,z+0.55),0.1,0.11,"iron",COAL)
        for k in range(9):
            a = (p+0.30,1.45+0.78*k,z-0.23*sign*k)
            s.beam(a,add(a,(0,0.782,-0.231*sign)),0.125,0.154,"paint",CHALK if k%2 else "c34d35")
    # Wayside signal bridge north of the crossing. The truss is open end to end.
    for x in [-181,-141]:
        for z in [-99.6,-97.4]:
            s.box((x,0.39,z),(0.9,0.78,0.92),"wall",STEEL)
            s.ibeam((x,0.72,z),(x,7.55,z),0.28,0.36,STEEL)
        for k in range(3):
            d=1 if k%2 else -1
            s.beam((x,0.78+k*2.17,-98.5+d*1.1),(x,2.95+k*2.17,-98.5-d*1.1),
                   0.13,0.15,"iron",STEEL)
    s.catwalk(-161,-98.5,7.72,42.4,2.43)
    for z in [-99.6,-97.4]:
        for y in [6.15,7.38]:
            s.beam((-181,y,z),(-141,y,z),0.183,0.17,"iron",OXIDE)
        for k in range(20):
            x=-181+k*2
            y=6.15 if k%2==0 else 7.38
            s.beam((x,y,z),(x+2,13.53-y,z),0.12,0.114,"iron",STEEL)
    for x in TRACKS:
        s.box((x,7.86,-97.12),(0.88,2.43,0.27),"iron",BLACK)
        for y,col in [(7.25,"6c9964"),(7.90,SAFETY),(8.55,"c42c21")]:
            s.tube((x,y,-96.985),(x,y,-96.94),0.228,"paint",col,False,10)
            s.box((x,y+0.24,-96.827),(0.56,0.05,0.42),"iron",DARK)
    s.ladder(-181,-97.04,0,8.7)
    # Relay cabinet and the cable channel to the crossing.
    s.box((-183.41,0.27,-99.45),(2.64,0.54,1.38),"wall",CREAM)
    s.box((-183.41,1.47,-99.45),(2.51,2.18,1.12),"green",CREAM)
    for dx in [-0.6,0.6]:
        s.box((-183.41+dx,1.47,-98.86),(1.1,1.88,0.136),"iron",STEEL)
        for k in range(5):
            s.box((-183.41+dx,1.91+k*0.078,-98.77),(0.83,0.029,0.062),"iron",DARK)
    s.box((-183.61,0.071,-92.81),(0.45,0.16,10.24),"wall",CREAM)


def _gantry(s):
    # Yellow twin-girder straddle crane on a short independent runway.
    for x, side in [(-192,-1),(-126,1)]:
        s.box((x,0.062,19),(1.76,0.124,42),"floor","c7beb1")
        s.box((x,0.181,19),(0.172,0.134,42),"iron",CHROME)
        s.ibeam((x,0.92,5.0),(x,0.92,24),0.94,0.82,CRANE)
        for d in [-1,1]:
            z = 14.5 + 8*d
            s.box((x,0.68,z),(1.43,0.57,2.73),"iron",DARK)
            for dz in [-0.76,0.76]:
                s.tube((x-0.46,0.57,z+dz),(x+0.46,0.57,z+dz),0.366,"iron",COAL,True,9)
            bottom = (x,1.25,z)
            top = (x-2.7*side,14.22,14.5+3.5*d)
            s.ibeam(bottom,top,1.04,1.27,CRANE)
            s.beam((x,1.82,z),(x-4.81*side,14.33,14.5+3.5*d),0.29,0.45,"iron",OXIDE)
            s.box((x-2.7*side,14.05,14.5+3.5*d),(2.72,0.79,1.54),"iron",CRANE)
            s.box((x-0.29*side,2.07,z+0.25*d),(1.41,1.31,0.34),"iron",DARK)
            for k in range(4):
                s.box((x-0.29*side,1.65+k*0.28,z+0.431*d),(1.34,0.15,0.049),"paint",
                      COAL if k%2 else SAFETY,False)
        s.beam((x-side*1.3,7.48,8.58),(x-side*1.3,7.48,20.42),0.36,0.47,"iron",CRANE)
        s.beam((x-side*1.3,7.48,8.58),(x-side*2.7,14.1,18),0.19,0.24,"iron",CRANE)
        s.beam((x-side*1.3,7.48,20.42),(x-side*2.7,14.1,11),0.19,0.24,"iron",CRANE)
    for z in [11,18]:
        # Open diagonal web with cap plates at alternate welds.
        s.ibeam((-196,14.49,z),(-122,14.49,z),0.82,0.78,CRANE)
        s.ibeam((-196,17.73,z),(-122,17.73,z),0.53,0.47,CRANE)
        for i in range(25):
            x = -196 + 74*i/24
            if i%2==0:
                s.box((x,16.04,z),(0.24,3.25,0.27),"iron",CRANE)
                s.box((x,14.98,z),(0.64,0.63,0.43),"iron",CRANE)
            if i < 24:
                h=14.8 if i%2==0 else 17.63
                s.beam((x,h,z),(x+74/24,32.43-h,z),0.214,0.202,"iron",CRANE)
    for i in range(13):
        x=-196+74*i/12
        for h in [14.42,17.76]:
            s.beam((x,h,11),(x,h,18),0.3,0.25,"iron",CRANE)
        if i<12:
            z=11 if i%2==0 else 18
            s.beam((x,17.78,z),(x+74/12,17.78,29-z),0.18,0.17,"iron",OXIDE)
        if i in [0,1,11,12]:
            for z in [11,18]:
                s.box((x,18.07,z),(0.17,0.22,0.21),"lamp",SAFETY,False)
    s.catwalk(-159,18.95,14.74,73.5,1.16)
    for i in range(11):
        x=-194+i*7
        s.beam((x,13.43,11),(x,14.26,11),0.07,0.07,"iron",COAL)
        s.box((x,13.42,11),(0.89,0.25,0.58),"iron",COAL)
        s.box((x,13.28,11),(0.82,0.05,0.5),"lamp" if i%4==0 else "glass",CREAM,False)
    s.box((-176,16.52,18.21),(10.23,2.19,0.14),"paint",COAL)
    s.label((-176,16.63,18.304),"W E S T    /    07",1.38)
    s.box((-128.85,16.52,18.22),(4.8,2.19,0.14),"paint",CRANE)
    s.label((-128.85,16.63,18.315),"42  T",1.39,0,BLACK)
    # The bridge has an open centre lane even with the trolley over it.
    s.box((-155,18.36,14.5),(7.8,0.58,8.25),"iron",OXIDE)
    for x in [-157.4,-152.6]:
        s.box((x,19.22,14.5),(1.85,1.4,4.5),"green",CREAM)
        for z in [11,18]:
            s.tube((x,18.18,z-0.26),(x,18.18,z+0.26),0.254,"iron",COAL,True,10)
        for z in [12.1,16.9]:
            s.tube((x-0.92,18.92,z),(x+0.92,18.92,z),0.58,"iron",DARK,True,12)
            for side in [-1,1]:
                s.beam((x+side*0.51,18.92,z),(x+side*0.32,7.31,z),0.052,0.052,"iron",COAL)
            s.box((x,7.29,z),(1.3,0.66,0.57),"iron",CRANE)
        s.beam((x,7.12,12.1),(x,7.12,16.9),0.34,0.49,"iron",CRANE)
    for z in [12.1,16.9]:
        s.ibeam((-158.2,7.05,z),(-151.8,7.05,z),0.39,0.52,CRANE)
    s.beam((-157.4,7.21,12.1),(-152.6,7.21,16.9),0.16,0.18,"iron",OXIDE)
    s.beam((-157.4,7.21,16.9),(-152.6,7.21,12.1),0.16,0.18,"iron",OXIDE)
    # A suspended operator booth on the west end.
    s.box((-185,12.79,18),(3.44,1.18,2.94),"paint",CRANE)
    s.box((-185,13.79,18),(3.39,0.91,2.83),"glass",WINDOW)
    for dx in [-1.7,0,1.7]:
        for dz in [-1.4,1.4]:
            s.box((-185+dx,13.79,18+dz),(0.14,1.05,0.15),"iron",OXIDE)
    s.box((-185,14.19,18),(3.72,0.17,3.11),"iron",DARK)
    s.catwalk(-189.94,20.03,7.62,2.37,1.91,False)
    for x in [-190.73,-189.21]:
        s.beam((-190.68,7.41,18.13),(x,7.41,20.94),0.18,0.24,"iron",CRANE)
    s.ladder(-190.58,21.03,0,8.61)
    s.ladder(-189.3,19.69,7.62,15.7)


def _shed(s, rng):
    # Repair hall. West sawtooth kept intact except for the marked dive bay.
    # Two storm-damaged east bays expose folded rafters and slumped roofing.
    for i in range(9):
        z=-66+8*i
        for x in [-186,-155]:
            s.box((x,0.83,z),(1.04,1.66,0.94),"wall",CREAM)
            s.ibeam((x,1.47,z),(x,10.49,z),0.42,0.51,OXIDE)
            s.box((x,2.59,z),(0.63,0.24,0.67),"paint",SAFETY)
        if i == 6:
            s.ibeam((-186,9.51,z),(-171,9.51,z),0.34,0.40,OXIDE)
            s.beam((-171,9.51,z),(-161,1.07,z+2.6),0.43,0.3,"iron",OXIDE)
            s.beam((-161,1.07,z+2.6),(-155,10.0,z),0.44,0.29,"iron",OXIDE)
        else:
            s.ibeam((-186,9.51,z),(-155,9.51,z),0.34,0.40,OXIDE)
        for x in [-186,-171]:
            if x == -171 and i==6:
                continue
            w=15 if x==-186 else 16
            s.beam((x,10.21,z),(x+w,13.42,z),0.32,0.33,"iron",OXIDE)
            for k in range(5):
                q = x+k*w/5
                s.beam((q,9.6,z),(q+w/5,10.14+(k+1)*0.64,z),0.132,0.134,"iron",STEEL)
                s.beam((q+w/5,9.6,z),(q+w/5,10.14+(k+1)*0.64,z),0.135,0.13,"iron",STEEL)
        if i==8:
            continue
        mid=z+4
        for x in [-155,-186]:
            if i==3 or (x==-155 and i in [0,5,6]):
                # Full-height broken side passage aligned with the open boxcar.
                s.box((x,9.51,mid),(0.37,1.45,7.92),"clad",SLATE)
                continue
            s.box((x,2.11,mid),(0.31,4.22,7.99),"brick")
            s.window((x,6.44,mid),7.33,4.27,True,rng,i%3!=0)
            s.box((x,9.53,mid),(0.27,1.93,7.99),"clad",STEEL)
        if i != 3:
            tone=[SLATE,"73847e","6a736f",SLATE,"667673","7f7264",SLATE,"697774"][i]
            s.beam((-186.6,10.34,mid),(-170.8,13.69,mid),8.03,0.17,"clad",tone)
        else:
            s.beam((-186.6,10.34,mid),(-182.5,11.21,mid),8.03,0.17,"clad",SLATE)
            s.beam((-172.11,13.39,mid),(-170.8,13.69,mid),8.03,0.17,"clad",SLATE)
            for x,y in [(-182.5,11.33),(-172.11,13.52)]:
                s.box((x,y,mid),(0.17,0.37,7.99),"paint",SAFETY)
                for j in range(8):
                    s.box((x,y+0.185,z+0.25+j),(0.181,0.016,0.447),"paint",COAL,False)
        # Raised seams and rusted gutters interrupt the long sheet runs.
        s.beam((-186.6,10.45,z),(-170.8,13.80,z),0.146,0.086,"iron",RUST)
        s.box((-186.54,10.42,mid),(0.19,0.24,7.96),"iron",DARK)
        if i in [5,6]:
            # Rib plates crumple against the east wall and stay out of the west lane.
            s.beam((-171.09,9.91,z),(-169,8.38,z),0.34,0.33,"iron",OXIDE)
            s.beam((-169,8.38,z),(-169,8.38,z+8),0.46,0.47,"iron",OXIDE)
            s.beam((-160.95,0.56,z),(-160.95,0.56,z+8),0.59,0.59,"iron",RUST)
            for dz in [0.84,4.56]:
                s.box((-160.95,0.23,z+dz),(1.4,0.46,1.32),"wall",STEEL)
            for j in range(4):
                z1=z+1.0+2*j
                a=(-169.0+rng.uniform(-0.12,0.1),8.51+rng.uniform(-0.21,0.14),z1)
                b=(-160.95,0.72+rng.uniform(-0.18,0.16),z1)
                s.beam(a,b,1.74,0.127,"clad",rng.choice([SLATE,"b39070",STEEL]))
                s.beam(add(a,(0,-0.15,0)),add(b,(0,-0.15,0)),0.14,0.28,"iron",RUST)
                if j%2==0:
                    s.beam(b,(-153.65,3.4+j*1.1,z1),1.73,0.14,"clad","a28f7b")
            for k in range(9):
                x=-158+rng.uniform(-2.5,5.2)
                s.box((x,0.23,mid+rng.uniform(-3.2,3.2)),(rng.uniform(0.33,1.5),0.46,0.59),
                      "wall",STEEL,axes=yaw(rng.uniform(0,pi)))
        else:
            s.beam((-171.1,10.21,mid),(-154.6,13.54,mid),8.024,0.17,"clad","8f9c98")
            s.beam((-171.1,10.32,z),(-154.6,13.65,z),0.148,0.085,"iron",OXIDE)
            for x in [-171,-155]:
                broken=(x==-171 and i==4) or (x==-155 and i==2)
                if broken:
                    for dz in [-2.98,2.98]:
                        s.box((x,11.88,mid+dz),(0.15,3.23,1.95),"glass",WINDOW)
                else:
                    s.box((x,11.88,mid),(0.15,3.23,7.9),"glass",WINDOW)
                for dz in [-2,0,2]:
                    if not broken or dz:
                        s.box((x,11.78,mid+dz),(0.22,3.35,0.121),"iron",OXIDE)
        for x in [-176,-166]:
            if i!=3 and (x==-176 or i<5):
                s.box((x,9.24,z),(0.084,0.31,0.126),"iron",COAL)
                s.box((x,9.09,z),(0.49,0.21,1.56),"iron",COAL)
                s.box((x,8.956,z),(0.42,0.067,1.38),"lamp" if i%3!=1 else "glass",CREAM,False)
    for x in [-186,-171,-155]:
        s.ibeam((x,9.9,-66.34),(x,9.9,-1.64),0.35,0.46,STEEL)
    # Weathered extractors on the low side, outside the roof dive.
    for z in [-61.71,-45.32,-31.36,-14.67]:
        s.box((-184.28,10.89,z),(1.73,0.73,2.17),"iron",OXIDE)
        s.tube((-184.28,11.23,z),(-184.28,11.64,z),0.69,"iron",COAL,True,10)
        s.tube((-184.28,11.64,z),(-184.28,11.78,z),0.79,"iron",STEEL,True,10,0.47)
        for d in [-1,1]:
            s.box((-184.28,11.08,z+1.079*d),(0.96,0.113,0.057),"iron",DARK)
    # Wide open double doors on both ends. The roof angles match the sawtooth.
    for z, side in [(-66,-1),(-2,1)]:
        for x,w in [(-182.6,6.8),(-171,3.6),(-158.9,7.8)]:
            s.box((x,3.6,z),(w,7.2,0.44),"brick",CHALK)
            if w>5:
                s.box((x,3.42,z+side*0.27),(w-0.76,5.79,0.12),"green",CREAM)
        for x in [-179.2,-172.8,-169.2,-162.8]:
            s.box((x,3.56,z),(0.21,7.12,0.74),"paint",SAFETY)
        s.box((-170.5,8.79,z),(31.4,3.19,0.48),"clad",SLATE)
        s.box((-170.5,7.06,z),(31.4,0.31,0.92),"iron",OXIDE)
        for x,w in [(-186,15),(-171,16)]:
            gable=[(x,10.35,z),(x+w,10.35,z),(x+w,13.46,z)]
            s.face(gable,"clad",SLATE)
            s.face(gable[::-1],"clad",SLATE)
        s.box((-171,8.69,z+side*0.31),(19.7,2.34,0.17),"paint",COAL)
        s.label((-171,8.69,z+side*0.413),"R A I L   S H O P    /    07",1.48,0 if side>0 else 180)
    # Inspection decks and a protected slit along the left side.
    for z, direction in [(-52,1),(-21,-1)]:
        s.box((-182.55,0.67,z),(4.94,1.34,25.66),"wall",CREAM)
        s.box((-180.10,1.37,z),(0.19,0.082,25.66),"paint",SAFETY)
        s.pipe((-185.51,3.2,z-12.3),(-185.51,3.2,z+12.3),0.22,TEAL,3)
        deck=z+direction*2.9775
        s.catwalk(-183.59,deck,5.14,2.45,17.655)
        for dz in [-8,-3,3,8]:
            s.beam((-185.9,2.12,deck+dz),(-182.89,4.88,deck+dz),0.15,0.19,"iron",OXIDE)
            s.beam((-185.96,3.2,z+dz),(-185.51,3.2,z+dz),0.28,0.34,"iron",STEEL)
    s.stairs(-183.59,-9.25,1.34,20,-1,1.86)
    s.stairs(-183.59,-63.75,1.34,20,1,1.86)
    # Axles separated from their bogies, left beside the through road.
    for z in [-29.14,-28.12,-27.1]:
        s.tube((-171.91,0.43,z),(-169.97,0.43,z),0.136,"iron",RUST,True,8)
        for x in [-171.7,-170.18]:
            s.tube((x-0.13,0.43,z),(x+0.13,0.43,z),0.44,"iron",RUST,True,12)
    for z in [-53.6,-21.6]:
        # Service lockers on the raised inspection platform.
        s.box((-182.02,1.88,z),(0.96,1.08,3.72),"green",CHALK)
        s.box((-182.02,2.46,z),(1.11,0.12,3.9),"iron",DARK)
        for j in range(3):
            t=z+j*1.195-1.195
            s.box((-181.50,1.89,t),(0.103,0.87,1.121),"iron",TEAL)
            s.box((-181.43,2.18,t),(0.089,0.083,0.65),"iron",CHROME)
        s.tube((-182.12,2.51,z),(-182.12,2.97,z),0.36,"iron",OXIDE,True,12)


def _underframe(s, x, z, length=15.2):
    s.box((x,1.295,z),(3.04,0.25,length),"plate",STEEL)
    for side in [-1,1]:
        s.box((x+1.28*side,1.09,z),(0.17,0.33,length),"iron",DARK)
        end=z+side*length/2
        s.box((x,1.035,end),(0.32,0.25,0.89),"iron",RUST)
        for offset in [-1.02,1.02]:
            s.box((x+offset,1.04,end),(0.29,0.276,0.38),"iron",COAL)
        for dz in [-0.9,0.9]:
            axle=z+side*(length/2-2.32)+dz
            s.tube((x-1.1,0.713,axle),(x+1.1,0.713,axle),0.1,"iron",DARK,True,6)
            for sign in [-1,1]:
                s.tube((x+sign*0.65,0.713,axle),(x+sign*0.87,0.713,axle),0.42,
                       "iron",COAL,True,12)
                s.tube((x+sign*0.885,0.713,axle),(x+sign*1.19,0.713,axle),0.16,
                       "iron",RUST,True,8)
        for sign in [-1,1]:
            pivot=z+side*(length/2-2.32)
            s.box((x+sign*1.03,0.889,pivot),(0.21,0.28,2.29),"iron",DARK)
            s.box((x+sign*1.03,0.709,pivot),(0.21,0.18,0.96),"iron",COAL)


def _boxcar(s, x, z, serial, skin, open_ends):
    _underframe(s,x,z)
    for side in [-1,1]:
        edge=x+side*1.43
        s.box((edge,4.17,z),(0.17,0.24,15.2),"iron",RUST)
        s.beam((x,4.56,z),(x+side*1.55,4.28,z),15.25,0.106,"clad",STEEL)
        for dz in [-4.66,4.66]:
            s.box((edge,2.79,z+dz),(0.136,2.79,5.84),skin,CREAM)
            for j in range(6):
                s.box((edge,2.8,z+dz-2.82+j*1.13),(0.21,2.83,0.101),"iron",RUST)
        # Retracted sliding doors leave a 3.4 m broadside opening.
        s.box((edge+0.16*side,2.77,z+3.55),(0.164,2.65,3.45),"clad",SLATE)
        s.beam((edge+0.27*side,1.48,z+1.87),(edge+0.27*side,4.07,z+5.23),
               0.089,0.081,"iron",STEEL)
        for dz in [1.95,5.15]:
            s.box((edge+0.27*side,2.79,z+dz),(0.095,2.54,0.113),"iron",STEEL)
        for dy in [2.28,2.79]:
            s.box((edge+0.34*side,dy,z+2.19),(0.18,0.06,0.52),"iron",COAL)
        s.box((edge+0.422*side,2.54,z+2.4),(0.05,0.58,0.056),"iron",SAFETY)
        s.box((edge+0.19*side,4.12,z+1.86),(0.29,0.112,7.03),"iron",RUST)
        s.box((edge+0.132*side,3.25,z-4.85),(0.055,0.81,3.69),"paint",COAL)
        s.label((edge+0.171*side,3.24,z-4.85),serial,0.66,90*side)
        s.box((edge+0.106*side,1.36,z),(0.1,0.14,14.96),"paint",SAFETY)
        end=z+7.55*side
        if open_ends:
            for dx in [-1.23,1.23]:
                s.box((x+dx,2.8,end),(0.39,2.8,0.155),"iron",STEEL)
            s.box((x,4.05,end),(2.8,0.35,0.165),"paint",CRANE)
        else:
            s.box((x,2.79,end),(2.8,2.79,0.16),skin,CHALK)
            s.ladder(x-0.81,end+0.13*side,1.07,4.32)
        gable=[(x-1.49,4.22,end),(x+1.49,4.22,end),(x,4.56,end)]
        s.face(gable,"clad",RUST)
        s.face(gable[::-1],"clad",RUST,False)


def _tank_car(s,x,z,serial,tint):
    _underframe(s,x,z)
    s.tube((x,2.87,z-6.49),(x,2.87,z+6.49),1.43,"green",tint,True,18,caps=False)
    for side in [-1,1]:
        s.tube((x,2.87,z+side*6.49),(x,2.87,z+side*7.21),1.43,"green",tint,True,18,0.85)
        for offset in [1.63,5.88]:
            dz = offset*side+z
            s.tube((x,2.87,dz-0.085),(x,2.87,dz+0.085),1.477,"iron",COAL,True,18)
        s.box((x+side*1.435,2.94,z-3.75),(0.07,0.94,2.51),"paint",CREAM)
        s.label((x+1.48*side,2.95,z-3.75),serial,0.61,side*90,COAL)
        s.box((x+side*1.47,3.42,z-3.75),(0.075,0.15,2.49),"paint",CRANE,False)
    s.tube((x,4.22,z),(x,4.83,z),0.55,"iron",STEEL,True,12)
    s.tube((x,4.81,z),(x,4.98,z),0.66,"iron",COAL,True,12)
    s.catwalk(x, z, 4.42, 2.53, 3.42)
    s.ladder(x,z+1.79,4.05,5.46)
    for d in [-0.31,0.31]:
        s.box((x+1.59,2.75,z+d),(0.041,3.49,0.061),"iron",SAFETY)
        for h in [1.32,4.27]:
            s.box((x+1.4,h,z+d),(0.42,0.081,0.092),"iron",COAL)
    for i in range(10):
        s.box((x+1.595,1.24+0.34*i,z),(0.049,0.053,0.64),"iron",SAFETY)


def _hopper(s,x,z):
    _underframe(s,x,z,12.8)
    for d in [-1,1]:
        side=x+1.47*d
        s.box((side,2.45,z),(0.13,2.14,12.75),"red","dbc9b1")
        s.box((side,3.54,z),(0.23,0.1,12.78),"iron",DARK)
        for j in range(10):
            s.box((side,2.49,z-6.34+j*1.41),(0.25,2.16,0.15),"iron",RUST)
        s.box((x,2.45,z+6.31*d),(2.88,2.16,0.12),"iron",RUST)
        s.beam((x,3.42,z+d*6.29),(x,1.44,z+d*4.1),2.82,0.1,"iron",RUST)


def _freight(s,rng):
    # Freight office and concrete loading deck. Open east-west dispatch doors
    # line up with the shed and the broadside opening of the red boxcar.
    x=-113
    s.box((x,0.67,-38),(30.4,1.34,53.4),"floor",CREAM)
    for dx in (-15.13,15.13):
        s.box((x+dx,1.36,-38),(0.134,0.051,53.12),"paint",CRANE,False)
    s.box((x,7.24,-38),(22.56,0.38,52.1),"floor",STEEL)
    s.box((x,12.86,-38),(23.08,0.25,52.62),"clad",SLATE)
    for i in range(8):
        z=-63.9+i*7.4
        for side in [-1,1]:
            edge=x+side*11.08
            s.box((edge,6.87,z),(0.6,11.92,0.57),"wall",CREAM)
            if side==-1 and i==7:
                continue  # remove the final west eave where the stairs climb
            s.ibeam((edge,6.51,z),(x+side*16.3,6.51,z),0.24,0.39,OXIDE)
            s.beam((edge,4.21,z),(x+side*14.97,6.34,z),0.138,0.17,"iron",STEEL)
            if i==7:
                continue
            mid=z+3.7
            if i not in [1,3,5]:
                s.box((edge,4.12,mid),(0.42,5.8,7.27),"brick")
                s.box((edge+side*0.25,3.47,mid),(0.15,4.27,5.35),"clad",TEAL)
            s.box((edge,8.06,mid),(0.39,1.58,7.3),"brick")
            s.window((edge,10.52,mid),6.79,3.25,True,rng,i!=2)
            s.box((edge,12.44,mid),(0.35,0.59,7.28),"brick",CREAM)
        if i in [1,5]:
            for dx in [-3.4,3.4]:
                s.box((x+dx,4.12,z),(0.53,5.84,0.58),"wall",STEEL)
        if i%2==0:
            s.box((x+1.3,9.92,z),(0.47,5.5,0.53),"wall",STEEL)
    for sign in [-1,1]:
        cut=7.4 if sign==-1 else 0
        s.box((x+sign*13.79,6.79,-38-cut/2),(5.37,0.17,52.17-cut),"clad",STEEL)
        z=-38+25.9*sign
        for d in [-1,1]:
            s.box((x+d*7.4,4.14,z),(7.47,5.96,0.34),"brick")
            s.box((x+d*7.4,10.06,z),(7.47,5.58,0.31),"clad",STEEL)
        s.box((x,6.67,z),(7.96,1.28,0.45),"iron",RUST)
        s.box((x,12.17,z),(7.96,1.17,0.45),"iron",RUST)
        s.box((x,6.69,z+sign*0.26),(13.11,1.33,0.19),"paint",COAL)
        s.label((x,6.69,z+sign*0.371),"D I S P A T C H",0.92,0 if sign>0 else 180)
        s.stairs(x+8.42*sign,z+sign*2.84,0,7,-sign)
    # Twin-flight stair up the west face with a return landing.
    s.stairs(-127.28,-11.69,1.34,16,-1,1.62)
    s.catwalk(-126.29,-17.51,4.38,3.89,2.19,False)
    s.stairs(-125.35,-16.4,4.38,16,1,1.62)
    s.catwalk(-125.18,-10.48,7.42,2.42,2.47,False)
    s.catwalk(-117.98,-10.51,7.42,12.03,2.47,False)
    s.railing((-126.33,7.42,-9.31),(-111.98,7.42,-9.31))
    s.railing((-126.33,7.42,-9.31),(-126.33,7.42,-11.63))
    s.railing((-124.04,7.42,-11.68),(-116.79,7.42,-11.68))
    for x0 in [-125.87,-122.4,-116.81]:
        s.ibeam((x0,0,-10.43),(x0,7.23,-10.43),0.3,0.32,OXIDE)
    for x0 in [-127.96,-124.84]:
        s.ibeam((x0,1.34,-18.29),(x0,4.22,-18.29),0.25,0.28,OXIDE)
    # Hanging luminaires follow the clear central truck aisle.
    for j in range(6):
        z=-59.6+8.64*j
        s.ibeam((-124.05,6.79,z),(-101.95,6.79,z),0.23,0.24,STEEL)
        for dx in [-5.5,5.5]:
            s.box((x+dx,6.59,z),(1.37,0.19,0.53),"iron",DARK)
            s.box((x+dx,6.49,z),(1.23,0.04,0.4),"lamp" if j%3==1 else "glass",CREAM,False)
    # Upper level has an open aisle through to the far end. The side rooms
    # retain half-height walls, with roof heights visible from the broken glass.
    for x0 in [-119.02,-106.98]:
        for z in [-56.84,-44.24,-31.75,-19.16]:
            s.box((x0,8.19,z),(0.26,1.52,8.41),"brick",CREAM)
            s.box((x0,8.99,z),(0.33,0.11,8.58),"iron",DARK)
    for j in range(3):
        s.box((-115.64,9.18,-53.37+j*0.98),(1.17,3.5,0.94),"green",STEEL)
        s.box((-115.03,9.16,-53.37+j*0.98),(0.064,3.26,0.85),"paint",TEAL)
    for z in [-56.2,-49.3,-28.8,-20]:
        x0=-133 + rng.uniform(-0.68,0.68)
        for j in range(5):
            s.box((x0,0.181+0.29*j,z),(5.54,0.245,1.18),"iron",STEEL,axes=yaw(rng.uniform(-0.08,0.08)))
        for dx in [-1.9,1.9]:
            s.box((x0+dx,0.743,z),(0.076,1.49,1.39),"iron",COAL)


def _forklift(s,x,z):
    """Stationary counterbalance lift, forks down toward the open transfer lane."""
    s.box((x,0.81,z),(1.71,0.78,3.14),"paint",CRANE)
    s.box((x,1.18,z-1.02),(1.77,0.82,1.24),"iron",OXIDE)
    s.box((x,1.52,z-1.24),(1.79,0.25,0.79),"paint",CRANE)
    for dz in [-1.03,1.06]:
        for d in [-1,1]:
            s.tube((x+0.66*d,0.445,z+dz),(x+1.045*d,0.445,z+dz),0.46,"iron",BLACK,True,12)
            s.tube((x+d,0.445,z+dz),(x+1.09*d,0.445,z+dz),0.233,"paint",CRANE,True,10)
            s.box((x+0.78*d,1.91,z+dz*0.59),(0.099,1.57,0.104),"iron",DARK)
    for d in [-1,1]:
        s.ibeam((x+0.65*d,0.18,z+1.65),(x+0.65*d,3.35,z+1.65),0.19,0.22,STEEL)
        s.box((x+0.38*d,0.52,z+1.91),(0.21,0.93,0.11),"iron",STEEL)
        s.box((x+0.38*d,0.12,z+2.88),(0.21,0.094,2.02),"iron",STEEL)
        s.box((x+0.85*d,1.13,z-0.07),(0.042,0.13,2.72),"paint",COAL)
    for h in [0.31,0.93,3.24]:
        s.box((x,h,z+1.74),(1.63,0.17,0.25),"iron",COAL)
    s.tube((x,0.91,z+1.71),(x,3.22,z+1.71),0.125,"iron",CHROME,True,8)
    s.box((x,2.68,z),(1.82,0.16,1.58),"paint",CRANE)
    s.tube((x-0.63,2.74,z-0.43),(x-0.63,2.96,z-0.43),0.108,"paint","de571d",True,8)
    s.box((x,1.4,z),(0.78,0.39,0.69),"iron",BLACK)
    s.box((x,1.77,z-0.33),(0.78,0.91,0.147),"iron",COAL)
    s.beam((x,1.21,z+0.91),(x,1.91,z+0.46),0.09,0.09,"iron",BLACK)
    s.tube((x,1.89,z+0.46),(x,1.94,z+0.43),0.26,"iron",BLACK,True,10)


def _crates(s,rng):
    # Stacked freight, banded in pairs. All placements are outside the aisle.
    for x,z,layers in [(-121,-58,2),(-121,-45,1),(-104.58,-31,2),(-104.58,-17,2),
                       (-126.23,-48.53,1),(-100.12,-57,1)]:
        for j in range(layers):
            y=1.34+j*1.47
            for d in [-1,1]:
                s.box((x+0.99*d,y+0.081,z),(0.23,0.162,1.9),"bark",CHALK)
            s.box((x,y+0.82,z),(2.86,1.32,1.91),"bark",rng.choice([CHALK,CREAM,"bc9376"]))
            for d in [-1,1]:
                s.box((x+0.72*d,y+0.817,z),(0.076,1.353,1.943),"iron",COAL)
                s.beam((x-1.35*d,y+0.26,z+d*0.982),(x+1.35*d,y+1.38,z+d*0.982),
                       0.075,0.117,"bark",CHALK)
    # A pair of discarded tie bundles on the launch approach.
    for x,z in [(-182.48,50.5),(-181.62,52.48)]:
        for i in range(4):
            for j in range(4 if i<3 else 2):
                s.box((x,0.103+i*0.2,z+j*0.363),(2.69,0.204,0.352),"bark",
                      "987c69" if j%2 else "846c54",axes=yaw(rng.uniform(-0.018,0.018)))
        for dx in [-0.83,0.83]:
            s.box((x+dx,0.319,z+0.54),(0.074,0.63,1.49),"iron",COAL)


def _water_tower(s,x,z):
    # A vertical reference by the north crossing, with four open leg bays.
    for dx in [-1,1]:
        for dz in [-1,1]:
            point=(x+dx*3.61,0.78,z+dz*3.61)
            s.box((point[0],0.435,point[2]),(1.27,0.87,1.27),"wall",CREAM)
            s.ibeam(point,(x+dx*2.85,15.82,z+dz*2.85),0.41,0.46,STEEL)
        for m in range(3):
            h=0.83+4.89*m
            a=3.61-0.25*m
            b=a-0.25
            for d in [-1,1]:
                s.beam((x+dx*a,h,z+d*a),(x+dx*b,h+4.89,z-d*b),0.132,0.154,"iron",OXIDE)
                s.beam((x+d*a,h,z+dx*a),(x-d*b,h+4.89,z+dx*b),0.132,0.154,"iron",OXIDE)
            s.beam((x+dx*b,h+4.89,z+b),(x+dx*b,h+4.89,z-b),0.21,0.26,"iron",STEEL)
            s.beam((x+b,h+4.89,z+dx*b),(x-b,h+4.89,z+dx*b),0.21,0.26,"iron",STEEL)
    s.pipe((x+2.7,0.1,z+2.74),(x+2.7,16.48,z+2.74),0.27,TEAL,4)
    s.tube((x,15.72,z),(x,16.23,z),4.56,"iron",DARK,True,22)
    s.tube((x,16.23,z),(x,22.55,z),4.07,"clad",STEEL,True,22)
    for h in [16.41,17.86,19.39,20.97,22.52]:
        s.tube((x,h,z),(x,h+0.112,z),4.13,"iron",OXIDE,True,22,caps=False)
    s.tube((x,22.62,z),(x,24.67,z),4.43,"green",CHROME,True,22,0.58)
    s.tube((x,24.67,z),(x,25.07,z),0.59,"iron",DARK,True,12)
    # Offset the access ladder from the deck rim. The upper run is separate.
    s.ladder(x,z+4.76,0,17.28)
    for i in range(1,4):
        y=0.83+i*4.89
        a=3.61-i*0.25
        for side in [-1,1]:
            s.beam((x+side*1.24,y,z+a),(x+side*0.31,y,z+4.76),0.087,0.08,"iron",STEEL)
    s.ladder(x+1.86,z+3.84,16.17,23.23)
    def rim(i, height):
        a=2*pi*(i+0.5)/16
        return (x+4.43*sin(a),height,z+4.43*cos(a))
    for k in range(16):
        s.beam(rim(k,16.19),rim(k,17.3),0.06,0.056,"iron",SAFETY)
        if k<15:
            s.beam(rim(k,17.3),rim(k+1,17.3),0.068,0.062,"iron",SAFETY)


def _probes(s):
    s.pads.append(["rail","West siding",-176,0.072,81,0])
    s.views.extend([
        ["west_siding",-178.2,2.1,72.9,-163.5,8.6,18.1,63],
        ["shop_dive",-180,21.4,-36.7,-176,1.6,-38,75],
        ["freight_gap",-172.2,2.74,-37.85,-125,2.83,-38,76],
        ["west_crane",-135,17.1,42,-168.6,9.6,5,64],
    ])
    # Connected lap from the pad to the trough, up over the north gable,
    # through the breach and empty car, then through dispatch and home.
    s.test("west siding launch",(-176,0.24,81),(-176,10,81),0.21)
    s.test("west sleeper skim",(-176,0.83,80),(-176,0.83,-86),0.33)
    s.test("west crossing climb",(-176,0.96,-87),(-176,23,-87),0.31)
    s.test("west roof approach",(-176,21,-87),(-176,21,-38),0.35)
    s.test("west sawtooth dive",(-176,21,-38),(-176,2.81,-38),0.35)
    s.test("west cross dock",(-194,2.81,-38),(-94,2.81,-38),0.37)
    s.test("west dispatch aisle",(-113,3.4,-38),(-113,3.4,69),0.41)
    s.test("west crane return",(-113,10,63),(-176,10,63),0.42)
    s.test("west open car",(-166,2.59,55),(-166,2.59,30),0.46)
    s.test("west broken opening",(-158,5.59,-54),(-151,5.59,-54),0.31)
    s.test("west clerestory",(-177.6,11.76,-30),(-166.4,11.76,-30),0.24)
    s.test("west high side light",(-162,11.5,-46),(-152,11.5,-46),0.26)
    s.test("west upper dispatch",(-113,9.95,-70),(-113,9.95,-7),0.36)
    s.test("west water tower",(-206,1.98,-109),(-188,1.98,-109),0.31)
    s.test("west tower ladder",(-199,1.98,-98),(-199,1.98,-109),0.31,False)
    s.test("west signal bridge",(-176,4.15,-91),(-176,4.15,-114),0.44)
    s.test("west open hopper",(-166,8.42,-56),(-166,2.1,-56),0.24)
    s.test("west collapsed rafter",(-166,21,-16),(-166,2.1,-16),0.28,False)
    s.test("west empty cart wall",(-170,2.52,49),(-162,2.52,49),0.15,False)
    s.test("west lift fork",(-134.74,1.1,-40.3),(-134.74,0.1,-40.3),0.075,False)
    s.test("west crane beam lane",(-197,16.1,14.5),(-121,16.1,14.5),0.42)
    s.test("west power loop",(-176,5.2,28),(-176,5.2,4),0.46)
    s.test("west crane climb",(-176,4.4,6),(-176,22,6),0.32)
    s.test("west crane top",(-176,21.8,6),(-176,21.8,24),0.32)
    s.test("west crane finish",(-176,21.8,24),(-176,5.2,24),0.32)
    s.test("west mullion",(-190,6.44,-60.1675),(-182,6.44,-60.1675),0.26,False)
    s.test("west roof shoulder",(-183,21,-38),(-183,8,-38),0.22,False)
    s.test("west car reveal",(-171,2.72,-39.89),(-161,2.72,-39.89),0.19,False)
    s.test("west rail strike",(-176.755,0.75,30),(-176.755,0.21,30),0.14,False)
    s.test("west fuel tank",(-150,2.87,28),(-141,2.87,28),0.19,False)
    s.test("west truck edge",(-173,4.1,-1),(-173,4.1,-3),0.18,False)
