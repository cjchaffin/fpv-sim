"""Check a second game instance with a synthetic hangar under the local work directory."""
import argparse
import hashlib
from pathlib import Path
from subprocess import run
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'/'profiles'))
from check import Child


def check(work,helper,tag,exe,gui):
    if not work.is_absolute() or work.name!='work' or work.resolve().is_relative_to(ROOT):
        raise ValueError("Use an absolute local work directory")
    if not tag.replace('-','').isalnum() or not helper.resolve().is_relative_to(work):
        raise ValueError("Use a new test tag and the isolated Owner.cpp executable")
    home=work/(tag+'-profile')
    user=home/'roaming'/'KilnFPV'
    home.mkdir()
    pilot=user/'aircraft'/'k5'
    pilot.mkdir(parents=True)
    (user/'hangar-v1.json').write_text('{"version":1,"test":"leave intact"}',encoding='utf8')
    (pilot/'controller.eeprom').write_bytes(bytes(range(256))*128)
    (pilot/'hd.osd').write_bytes(bytes(172))

    def snapshot():
        return {str(p.relative_to(user)):(hashlib.sha256(p.read_bytes()).digest(),p.stat().st_mtime_ns)
                for p in user.rglob('*') if p.is_file() and p.suffix in ('.json','.osd','.eeprom')}

    def start(name,blocked,visual=False,other=False):
        test=tag+'-'+name
        who=tag+'-other' if other else home.name
        if (work/test).exists():raise FileExistsError(test)
        args=[sys.executable,'-B',ROOT/'tools'/'run.py',work,test,'--user',who]
        if exe:args+=['--exe',exe,'--clean-path']
        if not visual:args+=['--headless']
        args+=['--','--checks','--require-bf']
        result=run(args,cwd=work,capture_output=True,timeout=60)
        body=(work/test/'session.log').read_text(encoding='utf8',errors='replace')
        expected='KILN_PROFILE_BLOCKED This hangar is already open' if blocked else 'KILN_CHECK PASS'
        if expected not in body or result.returncode!=(9 if blocked else 0) or 'ERROR:' in body:
            raise RuntimeError(f"Unexpected {name} result {result.returncode}\n{body[-600:]}")
        if blocked and ('KILN_BOOT' in body or 'KILN_READY' in body):raise AssertionError('Started while locked')
        if visual and not (work/test/'blocked.png').exists():raise AssertionError('No conflict image')
        print(test,expected,flush=True)

    before=snapshot()
    with Child(helper,'hold',user) as owner:
        if owner.read()!='ACQUIRED':raise RuntimeError('Profile guard is not available')
        start('second',True)
        if gui:start('notice',True,True)
        start('independent',False,other=True)
        if snapshot()!=before:raise AssertionError('Denied launch changed pilot files')
        owner.tell('release')
        owner.exit(0)
    start('reopen',False)
    # The successful --checks launch creates its own checks/<tick>/controller.eeprom.
    after={k:v for k,v in snapshot().items() if Path(k).parts[0]!='checks'}
    if after!=before:raise AssertionError('Verification modified the synthetic profile')
    print('HANGAR_PROCESSES PASS',len(before),'pilot files and modification times preserved')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    parser.add_argument('helper',type=Path)
    parser.add_argument('tag')
    parser.add_argument('--exe',type=Path)
    parser.add_argument('--gui',action='store_true')
    args=parser.parse_args()
    check(args.work,args.helper,args.tag,args.exe,args.gui)
