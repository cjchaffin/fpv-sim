"""Check the southwest geometry, replay, swept openings and loop paths.

Run with Python -B. Supply the local thread scratch directory, the staged
native bin folder and the portable Godot console executable. --integrated
also checks the final Northbank generator, including every other district.
"""
import argparse
from hashlib import sha256
from math import isfinite
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools/site'))
import botany
import generate
from mesh import cross, dot, length, sub
import switchyard
from works import Works


SEEDS = (198604, 0, 1, 7, 42, 317, 4096, 644012)
MATERIALS = {'iron','green','wall','paint','glass','red','crack','tuft','ivy','bark','plate'}


def inspect(site):
    assert len(site.pads) == 1 and site.pads[0][0] == 'switchyard'
    assert len(site.views) >= 6
    assert len({probe[0] for probe in site.tests}) == len(site.tests) >= 24
    assert sum(not probe[-1] for probe in site.tests) >= 6
    assert len(site.chunks) <= 34
    triangles = collision = 0
    top = 0.
    for (_,_,key), b in site.chunks.items():
        assert key in MATERIALS
        assert all(isfinite(v) for a in (b.p,b.n,b.uv,b.colors) for v in a)
        p = list(zip(b.p[0::3],b.p[1::3],b.p[2::3]))
        n = list(zip(b.n[0::3],b.n[1::3],b.n[2::3]))
        assert len(p)==len(n) and len(b.uv)==len(p)*2 and len(b.colors)==len(p)*4
        assert all(-211<=x<=-77 and 100<=z<=196 for x,_,z in p)
        assert all(abs(length(v)-1)<.0001 for v in n)
        top = max(top,max(b.p[1::3]))
        collision += len(b.solid)//3
        for buf in (b.solid,b.decor):
            assert len(buf)%3 == 0 and all(0<=i<len(p) for i in buf)
            triangles += len(buf)//3
            for i,j,k in zip(buf[0::3],buf[1::3],buf[2::3]):
                normal = cross(sub(p[k],p[i]),sub(p[j],p[i]))
                assert length(normal)>1.e-9
                # The two-sided foliage shader bends the normals toward the sky.
                if key not in ('tuft','ivy'):
                    assert dot(normal,n[i])>0, (key,p[i])
    assert 37.<top<40. and 36000<collision<=triangles<65000
    return triangles,collision


def district(project,seed):
    site = Works()
    switchyard.build(site,seed)
    counts = inspect(site)
    if seed==SEEDS[0]:
        print('Switchyard',counts[0],'triangles,',counts[1],'solid,',len(site.chunks),'batches')
    # Include the real variable tree positions, with no editing or omissions
    # inside the new precinct. The surrounding terrain is flat here.
    botany._windbreak(site,seed)
    site.face([(-216,0,205),(-69,0,205),(-69,0,75),(-216,0,75)],'asphalt')
    path = project / f'yard-{seed}.site'
    site.save(path,seed)
    return path.name,sha256(path.read_bytes()).digest()


def check(args):
    scratch = args.scratch.resolve()
    if scratch.is_relative_to(ROOT):
        raise ValueError('Use an external local scratch directory.')
    scratch.mkdir(parents=True,exist_ok=True)
    project = Path(tempfile.mkdtemp(prefix='switchyard-',dir=scratch))
    env = dict(os.environ)
    for key in ('USERPROFILE','APPDATA','LOCALAPPDATA','TEMP','TMP'):
        child = project/key
        child.mkdir()
        env[key] = str(child)
    print('Staging',project)
    samples = [district(project,seed) for seed in SEEDS]
    assert samples[0]==district(project,SEEDS[0])
    assert len({digest for _,digest in samples})==len(SEEDS)
    filenames = [name for name,_ in samples]
    if args.integrated:
        world = generate.Northbank()
        world.create(SEEDS[0])
        pads = [p[0] for p in world.pads]
        assert pads.count('switchyard')==1 and len(set(pads))==len(pads)
        world.save(project/'combined.site',SEEDS[0])
        filenames.append('combined.site')
    (project/'bin').mkdir()
    (project/'.godot').mkdir()
    (project/'project.godot').write_text(
        'config_version=5\n[application]\nconfig/name="SwitchyardChecks"\n',encoding='ascii')
    (project/'.godot/extension_list.cfg').write_text('res://kiln.gdextension\n',encoding='ascii')
    shutil.copy2(ROOT/'game/kiln.gdextension',project)
    (project/'catalog').mkdir()
    for script in (ROOT/'game/catalog').glob('*.gd'):
        shutil.copy2(script,project/'catalog')
    shutil.copy2(Path(__file__).with_name('switchyard_ccd.gd'),project)
    for dll in ('bf_flight.dll','kiln.dll'):
        shutil.copy2(args.bin/dll,project/'bin')
    command = [str(args.godot.resolve()),'--headless','--path',str(project),
               '--log-file',str(project/'engine.log'),'--quit-after','4',
               '--script','res://switchyard_ccd.gd','--',*filenames]
    result = subprocess.run(command,cwd=project,env=env,capture_output=True,text=True,timeout=120)
    print(result.stdout,result.stderr)
    if result.returncode or 'ERROR:' in result.stderr or 'SWITCHYARD PASS' not in result.stdout:
        raise SystemExit('Switchyard did not pass the native sweep tests.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scratch',type=Path,required=True)
    parser.add_argument('--bin',type=Path,required=True)
    parser.add_argument('--godot',type=Path,required=True)
    parser.add_argument('--integrated',action='store_true')
    check(parser.parse_args())
