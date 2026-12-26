"""Check first-frame exit and preference recovery on an isolated Windows import."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=Path(__file__).with_suffix('.gd')


def local(path):
    if not path.is_absolute():
        raise ValueError('Use an absolute path')
    path=path.resolve(strict=True)
    if str(path).startswith('\\\\') or path.is_relative_to(ROOT) or 'work' not in path.parts:
        raise ValueError('Use a local workspace outside the checkout')
    return path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exercise(engine, project, folder, mode, reopen=False):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('KILN_','GODOT_','PYTHON'))}
    for key,leaf in [('APPDATA','roaming'),('LOCALAPPDATA','local'),('TEMP','temp'),('TMP','temp'),('USERPROFILE','u')]:
        target=folder/leaf
        target.mkdir(exist_ok=True)
        env[key]=str(target)
    env.update(KILN_SHOTS=str(folder),GODOT_SILENCE_ROOT_WARNING='1')
    env['PATH']=os.environ['SystemRoot']+'\\System32;'+os.environ['SystemRoot']
    label='load' if reopen else 'exit'
    log=folder/(label+'.log')
    cmd=[engine,'--path',project,'--script',SCRIPT,'--audio-driver','Dummy','--log-file',log]
    if reopen:
        cmd+=['--headless']
    else:
        cmd+=['--windowed','--resolution','1920x1080','--position','-1910,120','--disable-vsync']
    info=subprocess.STARTUPINFO()
    info.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    info.wShowWindow=subprocess.SW_HIDE
    with (folder/(label+'-stdout.log')).open('xb') as output:
        result=subprocess.run(cmd+['--',mode],env=env,cwd=folder,startupinfo=info,timeout=75,
                              stdout=output,stderr=output)
    body=log.read_text('utf8',errors='replace') if log.is_file() else ''
    if result.returncode or 'ERROR:' in body or 'WARNING:' in body:
        raise RuntimeError(f'{mode} {label} returned {result.returncode}. Check {log}')
    if reopen:
        if f'KILN_REOPEN {mode} PASS' not in body.splitlines():
            raise RuntimeError(f'Recovery was not verified in {log}')
        return
    mark=re.search(r'^KILN_EXIT sync_us=(\d+) queue_us=(\d+) result=0$',body,re.M)
    if not mark or f'KILN_CLOSE {mode} confirmed' not in body.splitlines():
        raise RuntimeError(f'Close path incomplete in {log}')
    print(mode,'exit OK, sync and queue times in us',*mark.groups(),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    parser.add_argument('--project',type=Path,required=True,help='Reviewed expanded project with native modules')
    args=parser.parse_args()
    base=local(args.work)
    project=local(args.project)
    if base.name!='work' or base.is_relative_to(project) or not (project/'project.godot').is_file():
        parser.error('Pass a local work directory and a separate imported project')
    engine=local(base/'engine/Godot_v4.8-stable_win64.exe')
    folder=Path(tempfile.mkdtemp(dir=base,prefix='q'))
    print('Exit checks in',folder,flush=True)
    trial=folder/'s'
    shutil.copytree(project,trial,ignore=shutil.ignore_patterns('editor','shader_cache'))
    modes=('button-hd','window-analog','button-analog','window-hd','retry-hd','discard-analog',
           'pause-hd','protected-hd','drafts-hd','conflict-analog','drop-hd')
    for mode in modes:
        # Keep the roaming path short enough for Windows' nested shader cache.
        user=Path(tempfile.mkdtemp(dir=base,prefix='u'))
        print(mode,'profile',user.name,flush=True)
        exercise(engine,trial,user,mode)
        save=user/'roaming/KilnFPV/hangar-v1.json'
        before=digest(save)
        exercise(engine,trial,user,mode,True)
        if before!=digest(save):
            raise RuntimeError('Reading the saved hangar changed it')
    print(f'KILN_CLOSE {len(modes)} exits and {len(modes)} restarts PASS')


if __name__=='__main__':
    main()
