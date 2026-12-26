"""Test the launcher's result gate with synthetic log text and isolated folders."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import run


class LauncherTests(unittest.TestCase):
    def test_known_modes(self):
        successes = {
            '--checks': 'KILN_CHECK PASS',
            '--tour': 'KILN_TOUR COMPLETE',
            '--drive': 'KILN_DRIVE PASS',
            '--app-session': 'KILN_SESSION PASS',
            '--app-check': 'KILN_APP_REOPEN seen=true  rates=(70, 70, 70)  closed=true',
            '--test-maps': 'KILN_MAPS 553 checks PASS',
            '--test-light': 'KILN_LIGHT 1 checks PASS',
            '--test-delay': 'KILN_DELAY 69185 checks PASS',
            '--test-lines': 'KILN_LINES 142 checks PASS',
            '--benchmark': 'KILN_LINES 44 checks PASS',
            '--film': 'KILN_FILM 720 frames, 576000 stereo samples, peak 0.95 PASS',
            '--shots': 'SHOT pad-2 (1920, 1080) 0',
            '--models': 'SHOT build-side (1920, 1080) 0',
            '--video': 'KILN_SETUP 26 checks, PASS',
            '--settings-write': 'KILN_SETUP 41 checks, PASS',
            '--settings-read': 'KILN_SETUP 65 checks, PASS',
            '--app-read': 'KILN_SETUP 24 checks, PASS',
        }
        self.assertEqual(set(successes),set(run.COMPLETIONS))
        for flag,line in successes.items():
            with self.subTest(flag=flag):
                self.assertEqual(run.missing_results(['--',flag], 'Header\n'+line+'\nDone\n'), [])
                for other in ('KILN_READY 1.0.0',line+' incomplete','not '+line,'NORTHBANK | 0 failed'):
                    self.assertEqual(run.missing_results([flag],other), [flag])

    def test_correct_profile_phase(self):
        for fixture in ('practice','controller','parts'):
            flag = '--test-'+fixture
            save = 'KILN_'+fixture.upper()+' save 77 checks PASS'
            restart = save.replace('save','restart')
            args = [flag,'--restore-'+fixture]
            self.assertFalse(run.missing_results([flag],save))
            self.assertFalse(run.missing_results(args,restart))
            self.assertEqual(run.missing_results(args,save),[flag])
            self.assertEqual(run.missing_results([flag],restart),[flag])
            self.assertEqual(run.missing_results(args,'KILN_SETUP 7 checks, PASS'),[flag])

    def test_failure_and_partial_cases(self):
        for flag,line in (
            ('--app-check','KILN_APP_REOPEN seen=true  rates=(70, 70, 70)  closed=false'),
            ('--drive','KILN_DRIVE FAIL'),
            ('--video','KILN_SETUP 0 checks, PASS'),
            ('--video','KILN_READY 1.0.0\nKILN_SETUP 24 checks, FAIL'),
            ('--shots','SHOT hd (1920, 1080) 7'),
            ('--film','KILN_FILM 0 frames, 0 stereo samples, peak 0 PASS'),
            ('--benchmark','KILN_BENCH {}\nROUTE {}')):
            self.assertEqual(run.missing_results([flag],line),[flag])
        self.assertFalse(run.missing_results(['--location=Estuary'],'ESTUARY | 0 failed'))
        self.assertEqual(run.missing_results(['--drive','--checks'],'KILN_CHECK PASS'),['--drive'])

    def test_capture_cannot_reuse_logs(self):
        with tempfile.TemporaryDirectory() as tmp:
            work=Path(tmp).resolve()
            tag=work/'legacy'
            tag.mkdir()
            (tag/'session.log').write_text('KILN_DRIVE PASS')
            with self.assertRaises(FileExistsError):
                run.reserve_output(tag)
            self.assertEqual((tag/'session.log').read_text(),'KILN_DRIVE PASS')
            self.assertFalse((tag/'stdout.log').exists())
            tag=work/'profile'
            (tag/'roaming').mkdir(parents=True)
            with run.reserve_output(tag) as first:
                first.write(b'keep')
                with self.assertRaises(FileExistsError):
                    run.reserve_output(tag)
            with self.assertRaises(FileExistsError):
                run.reserve_output(tag)
            self.assertEqual((tag/'stdout.log').read_bytes(),b'keep')


if __name__ == '__main__':
    unittest.main()
