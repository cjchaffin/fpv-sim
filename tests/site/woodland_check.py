"""Check woodland budgets, road clearance, repeatability and authored flights.

Run with Python -B. Without arguments the checks are geometry-only. Supply
--work with the absolute local thread work directory to also build all eight
complete sites and exercise the native sweep and firmware replay paths.
"""
from hashlib import sha256
from math import isfinite
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/site'))
import botany
import generate
import grounds
import mesh
import relief

SEEDS = (198604,0,1,7,42,317,4096,644012)
# Original plant geometry only, without the unchanged foothill triangle count.
BASE = (129332,11018,117)
ROADS = [((lo-1,c-w/2,hi+1,c+w/2) if axis=='x' else (c-w/2,lo-1,c+w/2,hi+1))
         for axis,c,lo,hi,w in grounds.ROADS]


def clearance(x,z):
    return all(x<=a or x>=c or z<=b or z>=d for a,b,c,d in ROADS)


def inspect(seed):
    s = mesh.Site()
    relief.ridge(s,seed)
    botany.grow(s,seed)
    digest = sha256()
    visible = solid = batches = meadow = 0
    near,far = [0]*4,[0]*4
    for cell,b in sorted(s.chunks.items()):
        material = cell[2]
        for buf in (b.p,b.n,b.uv,b.colors,b.solid,b.decor):
            digest.update(buf)
        if material in ('grass','wild'):
            continue
        assert material in ('bark','canopy','tuft','ivy')
        assert all(map(isfinite,b.p)) and all(map(isfinite,b.n)) and all(map(isfinite,b.colors))
        assert len(b.p)==len(b.n) and len(b.uv)*3==len(b.p)*2 and len(b.colors)==2*len(b.uv)
        assert not b.solid or material=='bark'
        visible += (len(b.solid)+len(b.decor))//3
        solid += len(b.solid)//3
        batches += 1
        for i in set(b.solid):
            x,y,z = b.p[3*i:3*i+3]
            assert clearance(x,z), (seed,'road',x,y,z)
            assert abs(x)>60 or not 90<=z<=180
        if material!='canopy':
            continue
        assert min(b.uv)>=0 and max(b.uv)<=1
        # First edge of each card is its anchored end. Detect a lost or
        # shifted atlas row, holes on one hillside and intrusions into roads.
        for i in range(0,len(b.p),12):
            x = (b.p[i]+b.p[i+3])*.5
            z = (b.p[i+2]+b.p[i+5])*.5
            edge = max(abs(x),abs(z))
            u,v = b.uv[i//12*8:i//12*8+2]
            assert abs(x)>60 or not 90<=z<=180
            if edge>258:
                assert v>2/3
                counts = near if edge<385 else far
                side = 0 if x==edge else 1 if -x==edge else 2 if z<0 else 3
                counts[side]+=1
            elif u>.5 and v>.84:
                assert clearance(x,z), (seed,'meadow',x,z)
                meadow+=1
    added = tuple(a-b for a,b in zip((visible,solid,batches),BASE))
    assert 0<added[0]<90000 and 0<added[1]<5000 and added[2]<25, (seed,added)
    assert min(near)>1400 and min(far)>480 and meadow>6500, (seed,near,far,meadow)
    print(seed,'added faces, solids, batches',added,'crown planes by side',near,far,
          'grass planes',meadow,flush=True)
    return digest.digest()


# Reuse all installed probes, spawn tests, switchyard power loops and pylon
# dive checks. Replay both complete command tapes on each freshly baked site.
RUNNER = '''extends "res://switchyard_ccd.gd"

func check(filename: String) -> void:
    super(filename)
    var f=FileAccess.open("res://"+filename,FileAccess.READ)
    f.seek(4)
    var meta=JSON.parse_string(f.get_buffer(f.get_32()).get_string_from_utf8())
    f.close()
    for line in [preload("res://lines/TurbineRun.gd"),preload("res://lines/CoolingDive.gd")]:
        var spec=Catalog.spec({})
        core.configure(spec)
        if not core.controller("open",":demo:",1).active:
            errors+=1
            return
        var flown=false
        for pad in meta.pads:
            if pad[0]!=line.PAD:continue
            core.reset(Vector3(pad[2],pad[3]+maxf(0,spec.cg.y),pad[4]),deg_to_rad(pad[5]))
            flown=line.advance(core,0,line.DURATION_MS)
            var state=core.telemetry()
            if state.contacts or state.drops or state.tick!=line.DURATION_MS:flown=false
        core.controller("close","",0)
        if not flown:errors+=1
        print("WOODLAND LINE ",line.PAD," ",flown)
'''


def native(work):
    if not work.is_absolute() or work.name!='work' or work.resolve().is_relative_to(ROOT):
        raise ValueError('Pass the absolute local thread work directory.')
    work = work.resolve()
    engine = work/'engine/Godot_v4.8-stable_win64_console.exe'
    binary = work/'sim-bf/bin'
    if b':demo:' not in (binary/'bf_flight.dll').read_bytes():
        raise ValueError('Rebuild the staged game with isolated firmware demos first.')
    (work/'radio').mkdir(exist_ok=True)
    project = Path(tempfile.mkdtemp(prefix='woods-',dir=work/'radio'))
    print('Staging',project,flush=True)
    env = dict(os.environ)
    for key in ('USERPROFILE','APPDATA','LOCALAPPDATA','TEMP','TMP'):
        path = project/key
        path.mkdir()
        env[key] = str(path)
    (project/'.godot').mkdir()
    (project/'.godot/extension_list.cfg').write_text('res://kiln.gdextension\n',encoding='ascii')
    (project/'project.godot').write_text('config_version=5\n[application]\nconfig/name="WoodlandQA"\n',encoding='ascii')
    shutil.copy2(ROOT/'game/kiln.gdextension',project)
    (project/'bin').mkdir()
    for name in ('kiln.dll','bf_flight.dll'):
        shutil.copy2(binary/name,project/'bin')
    for folder in ('lines','catalog'):
        (project/folder).mkdir()
        for src in (ROOT/'game'/folder).glob('*.gd'):
            shutil.copy2(src,project/folder)
    shutil.copy2(Path(__file__).with_name('switchyard_ccd.gd'),project)
    (project/'woods.gd').write_text(RUNNER,encoding='utf8')
    for seed in SEEDS:
        s = generate.Northbank()
        s.create(seed)
        assert len(s.pads)>=11 and len(s.tests)>=203
        s.save(project/'combined.site',seed)
        result = subprocess.run([engine,'--headless','--path',project,'--script','res://woods.gd',
                                 '--quit-after','5','--','combined.site'],cwd=project,env=env,
                                capture_output=True,text=True,timeout=90)
        print(result.stdout,result.stderr,flush=True)
        if result.returncode or 'ERROR:' in result.stderr or 'SWITCHYARD PASS' not in result.stdout:
            raise SystemExit(f'Native woodland check failed on seed {seed}.')
        if result.stdout.count('WOODLAND LINE ')!=2:
            raise SystemExit(f'Missing replay evidence for seed {seed}.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path)
    args=parser.parse_args()
    values=[inspect(seed) for seed in SEEDS]
    assert len(set(values))==len(SEEDS) and values[0]==inspect(SEEDS[0])
    if args.work:
        native(args.work)
    print('WOODLAND PASS',len(SEEDS),'seeds')
