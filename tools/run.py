"""Isolated, bounded test of the real game or executable, writing only to thread work."""
from pathlib import Path
import argparse
import os
import re
import subprocess
import sys
from build import prepare

# A headless process can take the map-only exit before a requested UI fixture.
# Require the fixture's own final result in addition to a clean process exit.
COMPLETIONS = {
    '--checks': r'KILN_CHECK PASS',
    '--tour': r'KILN_TOUR COMPLETE',
    '--drive': r'KILN_DRIVE PASS',
    '--app-session': r'KILN_SESSION PASS',
    '--app-check': r'KILN_APP_REOPEN seen=true .+closed=true',
    '--test-maps': r'KILN_MAPS [1-9]\d* checks PASS',
    '--test-light': r'KILN_LIGHT [1-9]\d* checks PASS',
    '--test-delay': r'KILN_DELAY [1-9]\d* checks PASS',
    '--test-lines': r'KILN_LINES [1-9]\d* checks PASS',
    '--benchmark': r'KILN_LINES [1-9]\d* checks PASS',
    '--film': r'KILN_FILM [1-9]\d* frames, [1-9]\d* stereo samples, peak [0-9.eE+-]+ PASS',
    '--shots': r'SHOT .+ \(\d+, \d+\) 0',
    '--models': r'SHOT build-side \(\d+, \d+\) 0',
    **dict.fromkeys(('--settings-write','--settings-read','--app-read','--video'),
                    r'KILN_SETUP [1-9]\d* checks, PASS'),
}

def missing_results(args, body):
    patterns = COMPLETIONS.copy()
    for test in ('controller', 'practice', 'parts'):
        mode = 'restart' if '--restore-'+test in args else 'save'
        patterns['--test-'+test] = rf'KILN_{test.upper()} {mode} [1-9]\d* checks PASS'
    return [flag for flag, pattern in patterns.items()
            if flag in args and not re.search('^'+pattern+'$', body, re.MULTILINE)]

def reserve_output(output):
    output.mkdir(exist_ok=True)
    if output.resolve() != output:
        raise ValueError("Use a local capture folder directly under work")
    if (output/'session.log').exists():
        raise FileExistsError("Use a fresh capture tag. Keep --user for a restart test.")
    # Reserve before starting the child. Two simultaneous attempts cannot
    # replace one another's logs, even before Godot writes session.log.
    return (output/'stdout.log').open('xb')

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
    if cfg.exe:
        cfg.exe = cfg.exe.resolve()
    prepare(work)
    for key,folder in [('APPDATA','roaming'),('LOCALAPPDATA','local')]:
        d=work/cfg.user/folder
        d.mkdir(exist_ok=True,parents=True)
        os.environ[key]=str(d)
    output=work/cfg.tag
    os.environ['KILN_SHOTS']=str(output)
    logfile=output/'session.log'
    if cfg.exe:
        cmd=[cfg.exe]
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
    with reserve_output(output) as fd:
        res=subprocess.run(cmd,timeout=cfg.seconds,stdout=fd,stderr=fd,cwd=output,startupinfo=startup)
    console=(output/'stdout.log').read_text('utf8',errors='replace')
    body=logfile.read_text('utf8',errors='replace') if logfile.exists() else console
    print(body[:3500])
    if len(body)>3500:print('...',body[-780:])
    if res.returncode:
        sys.exit(res.returncode)
    if not body.strip() or any('ERROR:' in log or 'SCRIPT ERROR' in log for log in (body,console)):
        sys.exit(1)
    if re.search(r'^SHOT .+ \(\d+, \d+\) (?!0$)\d+$', body, re.MULTILINE):
        sys.exit('Capture write failed')
    missing = missing_results(extra, body)
    if missing:
        sys.exit('No completion message for '+', '.join(missing))
if __name__=='__main__': main()
