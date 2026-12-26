"""Headless folder-button tests. Supply --scratch with a local directory under work."""
import argparse
from functools import partial
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
import json
from pathlib import Path
import stat
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'outputs'))
loader = SourceFileLoader('dashboard', str(ROOT/'outputs/Dashboard.pyw'))
dashboard = module_from_spec(spec_from_loader(loader.name, loader))
loader.exec_module(dashboard)

HEADING = '## Current playable · Kiln FPV '
VERSION = '0.4.2-maps'
CHECKPOINT = '2026-12-26 04:52 UTC · Stage review'
LOG = ('# FPV Sim · build ledger\n\n'+HEADING+VERSION+'\n\n### '+CHECKPOINT+'\n\n'
       'Candidate 1.0.0 is in testing. Current playable 0.4.0 unchanged in an older note.\n')


class Heading(unittest.TestCase):
    def test_version_from_release_heading_only(self):
        self.assertEqual(VERSION, dashboard.playable_version(LOG))
        self.assertEqual('12.15.103', dashboard.playable_version(HEADING+'12.15.103\r\n'))
        self.assertEqual(CHECKPOINT, dashboard.latest_heading(LOG))
        for text in ('Current playable 1.2.3', '### Current playable · Kiln FPV 0.4.0',
                     LOG+HEADING+'1.2.3', '## Current playable · Other 1.2.3'):
            self.assertEqual('', dashboard.playable_version(text))

    def test_reject_partial_numbers_paths_and_ledger_links(self):
        for value in ('', '0.4', '0.4.2.', 'v0.4.2', '0.4.2.x', '0.4.2-maps  ',
                      '0.4.2-Maps', '0.4.2-foo-bar', '0.4.2-maps/', '0.4.2-maps#',
                      '０.４.２', '.', '..', '../0.4.0', r'0.4.0\..\other', r'C:\Other',
                      r'\\remote\share', 'https://example.invalid/', '[Run](Play/1.2.3/Kiln.exe)'):
            with self.subTest(value=value):
                self.assertEqual('', dashboard.playable_version(HEADING+value))
                with patch.object(Path, 'lstat', side_effect=AssertionError('unexpected access')):
                    self.assertIsNone(dashboard.playable_folder(ROOT, value))


class Play(unittest.TestCase):
    scratch = None

    def setUp(self):
        if self.scratch is None:
            self.skipTest('Run tests/test_dashboard_play.py with --scratch')
        temp = tempfile.TemporaryDirectory(prefix='desk-', dir=self.scratch)
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)/'outputs'
        self.base.mkdir()
        self.ledger = self.base/'Build-Status.md'
        self.ledger.write_text(LOG, encoding='utf-8-sig')
        (self.base/'Board.json').write_text(json.dumps({'checkpoint': CHECKPOINT, 'tasks': []}), encoding='utf8')
        self.folder = self.base/'Play'/VERSION
        self.marker = self.folder/'Kiln.exe'
        self.desk = SimpleNamespace(base=self.base, signature=None, cloud=([], [], 'Offline', 0),
                                    draw=Mock(), after=Mock(), watch=Mock(), box=Mock(return_value=7),
                                    link=Mock(), label=Mock(), fit=Mock())
        self.desk.reveal_build = partial(dashboard.Desk.reveal_build, self.desk)
        start = patch.object(dashboard.os, 'startfile', create=True)
        info = patch.object(dashboard.messagebox, 'showinfo')
        self.opened, self.info = start.start(), info.start()
        self.addCleanup(start.stop)
        self.addCleanup(info.stop)

    def install(self):
        self.folder.mkdir(parents=True)
        self.marker.write_bytes(b'synthetic marker')

    def test_tile_opens_exact_folder_on_click_only(self):
        self.install()
        d = self.desk
        dashboard.Desk.watch(d)
        self.assertFalse(d.stale)
        self.assertEqual(VERSION, d.version)
        dashboard.Desk.build_tile(d)
        x, y, w, h = d.box.call_args.args[:4]
        self.assertTrue(x >= 32 and y >= 85 and x+w < 223 and y+h < 189)
        self.assertIn('Open game folder', [call.args[2] for call in d.label.call_args_list])
        self.opened.assert_not_called()
        d.link.call_args.args[1]()
        self.opened.assert_called_once_with(str(self.folder), 'explore')
        self.info.assert_not_called()

    def test_source_only_and_new_folder_refresh(self):
        d = self.desk
        dashboard.Desk.watch(d)
        dashboard.Desk.build_tile(d)
        self.assertIn('No local build', [call.args[2] for call in d.label.call_args_list])
        d.link.assert_not_called()
        self.install()
        dashboard.Desk.watch(d)
        self.assertEqual(self.folder, d.playable)
        self.marker.unlink()
        dashboard.Desk.watch(d)
        self.assertIsNone(d.playable)
        self.opened.assert_not_called()

    def test_wrong_folder_no_fallback(self):
        for parent in (self.base/'Play'/'0.4.2', self.base/'Play'/'9.0.0', self.base/'stage'/VERSION):
            parent.mkdir(parents=True)
            (parent/'Kiln.exe').touch()
        self.desk.reveal_build(VERSION)
        self.folder.mkdir()
        self.desk.reveal_build(VERSION)
        self.marker.mkdir()
        self.desk.reveal_build(VERSION)
        self.opened.assert_not_called()

    def test_recheck_on_click(self):
        self.install()
        self.desk.reveal_build('0.4.2')
        self.ledger.write_text(HEADING+'0.4.3', encoding='utf8')
        self.desk.reveal_build(VERSION)
        self.ledger.unlink()
        self.desk.reveal_build(VERSION)
        self.opened.assert_not_called()

    def test_no_junctions_or_file_links(self):
        self.install()
        original = Path.lstat
        for blocked in (self.folder.parent, self.folder, self.marker):
            def attributes(path):
                actual = original(path)
                if path == blocked:
                    return SimpleNamespace(st_mode=actual.st_mode, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
                return actual
            with patch.object(Path, 'lstat', attributes):
                self.desk.reveal_build(VERSION)
        self.opened.assert_not_called()

    def test_explorer_unavailable(self):
        self.install()
        self.opened.side_effect = OSError('unavailable')
        self.desk.reveal_build(VERSION)
        self.info.assert_called_once()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scratch', type=Path, required=True)
    args = parser.parse_args()
    scratch = args.scratch.resolve(strict=True)
    if (not args.scratch.is_absolute() or not scratch.is_dir() or 'work' not in scratch.parts
            or scratch.is_relative_to(ROOT) or scratch.drive.startswith('\\')):
        parser.error('Use an absolute local scratch directory under work, outside the checkout')
    Play.scratch = scratch
    unittest.main(argv=[sys.argv[0]])
