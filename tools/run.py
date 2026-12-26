"""Isolated, bounded test of the real game or executable, writing only to thread work."""
from pathlib import Path
import argparse
import os
import subprocess
import sys
from build import prepare

def main():
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('work',type=Path)
    p.add_argument('tag')
    p.add_argument('--size',default='1600x900')
    p.add_argument('--exe',type=Path)
    p.add_argument('--headless',action='store_true')
    p.add_argument('--verbose',action='store_true',help='Include engine resource and exit diagnostics in the local log.')
    p.add_argument('--seconds',type=int,default=75)
    p.add_argument('--driver')
    p.add_argument('--position')
    p.add_argument('--real-audio',action='store_true')
    p.add_argument('--user',default='test')
    p.add_argument('--clean-path',action='store_true')
    cfg,extra=p.parse_known_args()
    work=cfg.work.resolve()
    for name in (cfg.user,cfg.tag):
        if not name.replace('-','').replace('_','').isalnum():raise ValueError("Name expected")
    prepare(work)
    for key,folder in [('APPDATA','roaming'),('LOCALAPPDATA','local')]:
        d=work/cfg.user/folder
        d.mkdir(exist_ok=True,parents=True)
        os.environ[key]=str(d)
    output=work/cfg.tag
    output.mkdir(exist_ok=True)
    os.environ['KILN_SHOTS']=str(output)
    logfile=output/'session.log'
    if cfg.exe:
        cmd=[cfg.exe.resolve()]
    else:
        cmd=[work/'engine/Godot_v4.8-stable_win64.exe','--path',work/'sim-bf']
    if cfg.clean_path:
        for k in ('PYTHONPATH','GODOT_PATH','GODOT_HOME','VIRTUAL_ENV'):
            os.environ.pop(k,None)
        os.environ['PATH']=os.environ['SystemRoot']+'\\System32;'+os.environ['SystemRoot']
    if cfg.verbose:cmd+=['--verbose']
    if cfg.headless:cmd+=['--headless']
    else:
        # An entirely obscured Vulkan swapchain is throttled by the desktop.
        position=cfg.position or str(10-int(cfg.size.split('x')[0]))+',120'
        cmd+=['--windowed','--resolution',cfg.size,'--position',position,'--disable-vsync']
        if not cfg.real_audio:cmd+=['--audio-driver','Dummy']
    if cfg.driver:cmd+=['--rendering-driver',cfg.driver]
    cmd+=['--log-file',logfile,'--']+[x for x in extra if x!='--']
    startup=subprocess.STARTUPINFO()
    startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow=subprocess.SW_HIDE
    with (output/'stdout.log').open('wb') as fd:
        res=subprocess.run(cmd,timeout=cfg.seconds,stdout=fd,stderr=fd,cwd=output,startupinfo=startup)
    body=logfile.read_text('utf8',errors='replace') if logfile.exists() else (output/'stdout.log').read_text('utf8',errors='replace')
    print(body[:3500])
    if len(body)>3500:print('...',body[-780:])
    if res.returncode or 'ERROR:' in body or 'SCRIPT ERROR' in body or not body:sys.exit(res.returncode or 1)
if __name__=='__main__': main()
