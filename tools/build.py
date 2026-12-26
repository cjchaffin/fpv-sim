"""Stage an isolated Windows build. No editor or compiler intermediates enter the project."""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def prepare(work):
    if not work.is_absolute() or ROOT in work.parents or work.name != 'work':
        raise ValueError("Pass the absolute local thread work directory.")
    work.mkdir(exist_ok=True,parents=True)
    os.chdir(work)
    for key, folder in [('TEMP',''),('TMP',''),('APPDATA','test/roaming'),('LOCALAPPDATA','test/local'),
                       ('PYTHONPYCACHEPREFIX','pycache'),('PIP_CACHE_DIR','pip')]:
        target = work / folder
        target.mkdir(exist_ok=True,parents=True)
        os.environ[key] = str(target)
    os.environ['PYTHONPATH']=str(work/'pylibs')
    os.environ["GODOT_SILENCE_ROOT_WARNING"]="1"

def run(cmd,log,cwd=None,timeout=300):
    with open(log,'w',encoding='utf8') as dst:
        res = subprocess.run(cmd,stdout=dst,stderr=subprocess.STDOUT,cwd=cwd,timeout=timeout)
    out = Path(log).read_text('utf8',errors='replace')
    errors = [s for s in out.splitlines() if ('ERROR:' in s or 'SCRIPT ERROR' in s or 'error C' in s or 'fatal error' in s)]
    if res.returncode or errors:
        print('\n'.join(out.splitlines()[-34:]),flush=True)
        raise SystemExit(f'{Path(log).name} failed ({res.returncode}): {errors[:4]}')
    return out

def msvc():
    vswhere = Path(os.environ['ProgramFiles(x86)']) / 'Microsoft Visual Studio/Installer/vswhere.exe'
    path = subprocess.check_output([vswhere,'-latest','-products','*','-requires','Microsoft.VisualStudio.Component.VC.Tools.x86.x64','-property','installationPath'],text=True).strip()
    return Path(path)/'VC/Auxiliary/Build/vcvars64.bat'

def compile_native(work,project,firmware):
    cpp = work/'cpp'
    target = work/'obj'
    target.mkdir(exist_ok=True)
    (project/'bin').mkdir(exist_ok=True)
    lib=cpp/'bin/libgodot-cpp.windows.template_release.x86_64.lib'
    if not lib.exists():
        run([sys.executable,'-B','-m','SCons','platform=windows','target=template_release','arch=x86_64',
             'api_version=4.8','use_static_cpp=yes','disable_exceptions=no','build_profile='+str(ROOT/'tools/bindings.json'),'-j8'],
             work/'cpp.log',cpp,timeout=600)
    flags = ['/nologo','/EHsc','/std:c++17','/Zc:__cplusplus','/utf-8','/MT','/O2','/permissive-','/bigobj','/W3','/external:anglebrackets','/external:W0',
             '/DTYPED_METHOD_BIND','/DNOMINMAX','/DWINDOWS_ENABLED','/DTHREADS_ENABLED','/DNDEBUG','/DGDEXTENSION',
             '/I'+str(cpp/'include'),'/I'+str(cpp/'gen/include'),'/I'+str(ROOT/'src'),'/I'+str(ROOT/'firmware')]
    inputs = [str(ROOT/'src/Kiln.cpp'),str(lib)]
    if firmware:
        flags += ['/DKILN_BF']
        shutil.copy2(work/'firmware/b/bf_flight.lib',target)
        inputs += [str(target/'bf_flight.lib')]
        shutil.copy2(work/'firmware/b/bf_flight.dll',project/'bin')
    # ASCII response files are built in the object directory. cl runs under VS's own environment.
    args=flags+['/LD']+inputs+['/link','/INCREMENTAL:NO','/OPT:REF','/OPT:ICF','/OUT:'+str(project/'bin/kiln.dll')]
    (target/'build.rsp').write_text(subprocess.list2cmdline(args)+'\n',encoding='utf8')
    (target/'build.cmd').write_text(f'@call "{msvc()}" >nul || exit /b 1\n@cl @build.rsp\n',encoding='utf8')
    out=run(['cmd.exe','/D','/C','build.cmd'],work/'native.log',target)
    print(out[-700:],flush=True)

def sync(src,dst):
    for file in src.rglob('*'):
        if file.is_file():
            target=dst/file.relative_to(src)
            target.parent.mkdir(exist_ok=True,parents=True)
            if not target.exists() or file.stat().st_mtime_ns!=target.stat().st_mtime_ns or file.stat().st_size!=target.stat().st_size:
                shutil.copy2(file,target)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('work',type=Path)
    ap.add_argument('--export',metavar="ID")
    ap.add_argument('--firmware',action='store_true')
    ap.add_argument('--no-compile',action='store_true')
    ap.add_argument('--no-import',action='store_true')
    ap.add_argument('--world',action='store_true')
    options=ap.parse_args()
    work=options.work.resolve()
    prepare(work)
    engine=work/'engine'
    exe=engine/'Godot_v4.8-stable_win64_console.exe'
    project=work/('sim-bf' if options.firmware else 'sim')
    project.mkdir(exist_ok=True)
    sync(ROOT/'game',project)
    companion=work/'bf-app/Betaflight-App.zip'
    digest=hashlib.sha256(companion.read_bytes()).hexdigest() if options.firmware and companion.is_file() else ''
    (project/'BuildInfo.gd').write_text('extends RefCounted\nconst COMPANION="'+digest+'"\n',encoding='utf8')
    if not options.no_compile:
        compile_native(work,project,options.firmware)
    if options.world:
        run([sys.executable,'-B',ROOT/'tools/site/generate.py',work/'Northbank.site'],work/'site.log')
        print((work/'site.log').read_text()[-600:])
    for asset in ('Northbank.site','Northbank-canopy.png'):
        if (work/asset).is_file():
            shutil.copy2(work/asset,project)
    cfg=(ROOT/'tools/export.cfg').read_text().replace('@TEMPLATES@',(engine/'templates').as_posix())
    (project/'export_presets.cfg').write_text(cfg,encoding='utf8')
    if not options.no_import:
        run([exe,'--headless','--path',project,'--import'],work/'import.log',timeout=480)
    print("Ready",project,flush=True)
    if options.export:
        if not all(c.isalnum() or c in '.-_' for c in options.export) or options.export in ('.','..'):raise ValueError("Bad version")
        stage=work/'stage'/options.export
        stage.mkdir(exist_ok=False,parents=True)
        run([exe,'--headless','--path',project,'--export-release','Windows Desktop',stage/'Kiln.exe'],work/'export.log')
        if options.firmware:
            shutil.copy2(project/'bin/bf_flight.dll',stage)
            if digest:
                shutil.copy2(companion,stage)
                if hashlib.sha256((stage/companion.name).read_bytes()).hexdigest()!=digest:
                    raise RuntimeError("Companion changed during export")
        if (ROOT/'licenses').is_dir(): sync(ROOT/'licenses',stage/'Licenses')
        if options.firmware: sync(ROOT/'firmware/licenses',stage/'Licenses/Firmware')
        print('Exported',stage,[(p.name,p.stat().st_size) for p in stage.iterdir()])

if __name__=='__main__':main()
