"""Win64 startup check for isolated QA switches. Run with Python -B.

Provide --scratch <absolute path under work> and either --exe <Kiln.exe>
or --godot <editor.exe> --project <imported local copy of the game under work>.
Each hidden headless process gets a fresh synthetic home and an explicit log.
The positive control quits after the site build, before restoring any aircraft.
"""
import argparse
import ctypes
from hashlib import sha256
import os
from pathlib import Path
import stat
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SWITCHES = ('--test-maps', '--tour', '--drive', '--settings-write', '--film', '--video',
            '--benchmark', '--test-lines', '--test-delay', '--test-controller', '--test-light', '--test-parts', '--test-practice')
DENIED = 'KILN_QA_PROFILE_REQUIRED'


def local(path):
    if not path.is_absolute():
        raise ValueError('Use an absolute local work path')
    path = path.resolve(strict=True)
    if (not path.is_dir() or path.is_relative_to(ROOT) or path.drive.startswith('\\')
            or 'work' not in path.parts):
        raise ValueError('Use an isolated directory in the local work tree')
    return path


def synthetic(pilot):
    aircraft = pilot/'aircraft'/'k5'
    aircraft.mkdir(parents=True)
    for suffix, name in (('', 'Test'), ('.bak', 'Backup')):
        (pilot/('hangar-v1.json'+suffix)).write_text(
            '{"version":1,"options":{"active":"k5"},"airframes":['
            '{"id":"k5","controller":"acro","parts":{},"name":"'+name+'"}]}', encoding='utf8')
    (aircraft/'controller.eeprom').write_bytes(bytes(range(256))*128)
    (aircraft/'hd.osd').write_bytes(b'H'*172)
    (aircraft/'analog.osd').write_bytes(b'A'*172)


def snapshot(pilot):
    return {p.relative_to(pilot): (sha256(p.read_bytes()).digest(), p.stat().st_mtime_ns)
            for p in pilot.rglob('*') if p.is_file()}


def setup(folder, case):
    # In the wrong-root cases isolate root name and root identity separately.
    work = folder/('outside' if case == 'wrong-name' else 'work')
    home = work/'pilot'
    roaming = {'nested': home/'other'/'roaming', 'wrong-leaf': home/'other'}.get(case, home/'roaming')
    shots = (folder/'other'/'work' if case == 'wrong-root' else work)/'captures'
    pilot = roaming/'KilnFPV'
    synthetic(pilot)
    shots.mkdir(parents=True)
    (home/'local').mkdir()
    (folder/'temp').mkdir()
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('KILN_', 'GODOT_'))}
    system = os.environ['SystemRoot']
    env.update(APPDATA=str(roaming), LOCALAPPDATA=str(home/'local'), USERPROFILE=str(home),
               HOME=str(home), TEMP=str(folder/'temp'), TMP=str(folder/'temp'),
               PATH=system+r'\System32;'+system)
    if case != 'absent':
        env['KILN_SHOTS'] = str(shots)
    return pilot, shots, env


def check(cmd, folder, switch, case):
    pilot, shots, env = setup(folder, case)
    before = snapshot(pilot)
    log = folder/'engine.log'
    args = [*cmd, '--headless', '--audio-driver', 'Dummy', '--log-file', log, '--', switch]
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    result = subprocess.run(args, cwd=folder, env=env, timeout=60, startupinfo=startup,
                            creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS,
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    body = result.stdout.decode('utf8', 'replace')
    if log.is_file():
        body += '\n'+log.read_text(encoding='utf8', errors='replace')
    if snapshot(pilot) != before or any(shots.iterdir()):
        raise AssertionError(f'{switch} {case} touched the pilot or captured output')
    built = 'NORTHBANK ' in body and ' pads | 0 failed |' in body
    if case == 'valid':
        ok = result.returncode == 0 and built and DENIED not in body
    else:
        marker = 'KILN_DELAY Use tools/run.py' if switch == '--test-delay' else DENIED
        ok = result.returncode == 8 and marker in body and 'NORTHBANK ' not in body
    if not ok or any(s in body for s in ('ERROR:', 'KILN_PROFILE_BLOCKED', 'KILN_READY', 'KILN_BOOT')):
        raise AssertionError(f'{switch} {case} returned {result.returncode}\n{body[-900:]}')


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--scratch', type=Path, required=True)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument('--exe', type=Path)
    target.add_argument('--godot', type=Path)
    parser.add_argument('--project', type=Path)
    args = parser.parse_args()
    if os.name != 'nt' or bool(args.godot) != bool(args.project):
        parser.error('Use Win64 with --exe or both --godot and --project')
    scratch = local(args.scratch)
    cmd = [(args.exe or args.godot).resolve(strict=True)]
    if args.project:
        project = local(args.project)
        if not (project/'project.godot').is_file() or not (project/'Northbank.site').is_file():
            parser.error('Use an imported Kiln project with a baked site')
        cmd += ['--path', project]
    cases = [(s, c) for s in SWITCHES for c in ('absent', 'wrong-root', 'nested')]
    cases += [('--tour', 'wrong-name'), ('--tour', 'wrong-leaf'),
              ('--test-delay', 'existing'), ('--test-controller', 'existing'),
              ('--test-light', 'existing'), ('--test-parts', 'existing'), ('--test-practice', 'existing'),
              ('--test-lines', 'valid')]
    with tempfile.TemporaryDirectory(prefix='.qa-', dir=scratch) as directory:
        # A leading dot alone does not hide a temporary directory on Win64.
        root = Path(directory)
        attrs = root.stat().st_file_attributes | stat.FILE_ATTRIBUTE_HIDDEN
        if not ctypes.windll.kernel32.SetFileAttributesW(directory, attrs):
            raise ctypes.WinError()
        for i, (switch, case) in enumerate(cases):
            check(cmd, root/str(i), switch, case)
            print(switch, case, 'PASS', flush=True)
    print(f'KILN_ISOLATION PASS | {len(cases)-1} guarded starts, 1 valid site build, '
          f'{len(cases)*5} unchanged pilot files')


if __name__ == '__main__':
    main()
