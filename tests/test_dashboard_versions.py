"""Offline Tk tests. Pass --scratch with a local directory under work."""
import argparse
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'outputs'))
loader = SourceFileLoader('dashboard', str(ROOT/'outputs/Dashboard.pyw'))
dashboard = module_from_spec(spec_from_loader(loader.name, loader))
loader.exec_module(dashboard)
CHECKPOINT = '2026-12-26 05:43 UTC · Test checkpoint'


def fixture():
    versions = []
    for key, state in [('0.4.2-maps','Delivered'), ('0.4.3','Active'), ('0.5','Next'), ('1.0','Next')]:
        versions.append(dict(version=key, title='Release '+key, state=state, summary='Fly '+key,
                             checks=[[state, 'Check '+key]]))
    versions[1]['checks'] = [['Tested','Verify contact'], ['Tested','Repeat launch'], ['Active','Package']]
    return dict(checkpoint=CHECKPOINT, as_of='26 Dec 2026  •  05:43 UTC', tasks=[],
                stages=['Baseline','Loop','Play','Setup','Workshop','World'], delivered=6, versions=versions)


class Data(unittest.TestCase):
    def test_milestone_order_and_fallbacks(self):
        versions = dashboard.roadmap_versions(fixture())
        self.assertEqual('0.4.3', dashboard.current_milestone(versions))
        versions[1]['state'] = 'Tested'
        self.assertEqual('0.4.3', dashboard.current_milestone(versions))
        versions[1]['state'] = 'Delivered'
        self.assertEqual('0.5', dashboard.current_milestone(versions))
        for v in versions:
            v['state'] = 'Delivered'
        self.assertEqual('1.0', dashboard.current_milestone(versions))
        self.assertIsNone(dashboard.current_milestone([]))

    def test_bad_entries_never_imply_delivery(self):
        self.assertEqual([], dashboard.roadmap_versions({}))
        item = fixture()['versions'][0]
        for entry in (None, 'bad', [None], [item, item], [dict(item, checks=[['Delivered']])],
                      [dict(item, state='Done')], [dict(item, checks=[['Done','Launch']])],
                      [dict(item, title=' ')], [dict(item, version=0.5)]):
            with self.subTest(entry=entry):
                self.assertIsNone(dashboard.roadmap_versions({'versions':entry}))


class Window(unittest.TestCase):
    scratch = None

    def setUp(self):
        if self.scratch is None:
            self.skipTest('Run tests/test_dashboard_versions.py with --scratch')
        temp = tempfile.TemporaryDirectory(prefix='versions-', dir=self.scratch)
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)/'outputs'
        base.mkdir()
        self.data = fixture()
        self.board = base/'Board.json'
        self.board.write_text(json.dumps(self.data), encoding='utf8')
        (base/'Build-Status.md').write_text('## Current playable · Kiln FPV 0.4.2-maps\n### '+CHECKPOINT,
                                            encoding='utf8')
        offline = patch.object(dashboard.team, 'snapshot', side_effect=AssertionError('network'))
        self.snapshot = offline.start()
        self.addCleanup(offline.stop)
        self.errors = []
        self.desk = d = dashboard.Desk(base, online=False)
        self.addCleanup(d.destroy)
        self.addCleanup(lambda: d.after_cancel(d.poll))
        d.report_callback_exception = lambda _, exc, tb: self.errors.append(exc)
        d.overrideredirect(True)
        d.attributes('-alpha', 0.0)
        self.c = d.c
        self.resize(1180, 830)

    def tearDown(self):
        self.snapshot.assert_not_called()
        self.assertEqual([], self.errors)

    def resize(self, width, height):
        self.desk.geometry(f'{width}x{height}+0+0')
        self.desk.update()
        self.assertEqual((width, height), (self.c.winfo_width(), self.c.winfo_height()))

    def reload(self):
        self.board.write_text(json.dumps(self.data), encoding='utf-8-sig')
        d = self.desk
        d.after_cancel(d.poll)
        d.watch()
        d.update()
        self.assertIsNotNone(d.signature)

    def labels(self):
        return [(self.c.itemcget(i, 'text'), self.c.bbox(i))
                for i in self.c.find_all() if self.c.type(i)=='text']

    def shows(self, *wanted):
        names = {text for text, _ in self.labels()}
        for text in wanted:
            self.assertIn(text, names)

    def click(self, label):
        box = next(b for text,b in self.labels() if text == label)
        x = (box[0]+box[2])//2
        y = (box[1]+box[3])//2 - int(self.c.canvasy(0))
        self.assertTrue(0 <= y < self.c.winfo_height())
        for event in ('<Motion>', '<ButtonPress-1>', '<ButtonRelease-1>'):
            self.c.event_generate(event, x=x, y=y)
            self.desk.update()

    def test_active_selection_follows_board_unless_pinned(self):
        self.assertEqual('Agents', self.desk.page)
        self.click('Roadmap')
        self.shows('4 versions', '1 delivered', '0 tested', '1 active', '2 next',
                   'Fly 0.4.3', '3 checks', '2 tested    /    0 delivered', 'STAGES DELIVERED     6 / 6')
        versions = self.data['versions']
        versions[1]['state'] = 'Tested'
        versions[2]['state'] = 'Active'
        self.reload()
        self.shows('1 tested', '1 delivered', 'Fly 0.5', 'Check 0.5')
        self.click('Release 0.4.3')
        versions[1]['checks'][2] = ['Tested', 'Retested package']
        self.reload()
        self.shows('Retested package', '3 tested    /    0 delivered', 'Return to 0.5')
        self.click('Return to 0.5')
        self.shows('Fly 0.5')
        self.click('Release 1.0')
        versions.pop()
        self.reload()
        self.shows('Fly 0.5', '3 versions')
        self.assertEqual('0.4.2-maps', self.desk.version)
        self.assertIsNone(self.desk.playable)

    def test_old_board_and_recovery(self):
        versions = self.data.pop('versions')
        self.reload()
        for page in ('Kanban','Gantt','Ideas','Activity','Agents','Roadmap'):
            self.desk.switch(page)
        self.shows('This board has no version roadmap yet. See the build ledger for progress.')
        self.data['versions'] = [{'incomplete':True}]
        self.reload()
        self.shows('Check the version entries in Board.json.')
        self.data['versions'] = versions
        self.reload()
        self.shows('Fly 0.4.3')

    def test_live_refresh_releases_obsolete_bindings(self):
        self.desk.switch('Roadmap')
        old = self.desk.links.copy()
        self.data['versions'][1]['summary'] = 'New summary'
        self.reload()
        self.shows('New summary')
        # Tkinter can reuse a released command name for a new widget binding.
        active = {callback for _, _, callback in self.desk.links}
        for tag, event, callback in old:
            self.assertFalse(self.c.tag_bind(tag, event))
            if callback not in active:
                self.assertFalse(self.c.tk.call('info','commands',callback))
        self.click('Release 0.5')
        self.shows('Fly 0.5')

    def test_published_roadmap_layout_and_navigation(self):
        self.data['versions'] = json.loads(dashboard.read(ROOT/'outputs/Board.json'))['versions']
        self.reload()
        versions = self.data['versions']
        self.assertGreaterEqual(len(versions), 8)
        self.desk.switch('Roadmap')
        for width, height in ((900,540), (1180,830), (1620,940)):
            self.resize(width, height)
            self.desk.select_version(versions[0]['version'])
            for i, v in enumerate(versions):
                with self.subTest(width=width, version=v['version']):
                    if i:
                        self.desk.step_version(1)
                    self.shows(v['summary'], *(text for _,text in v['checks']))
                    top = self.c.canvasy(0)
                    chosen = self.c.bbox('selected_release')
                    self.assertTrue(top <= chosen[1] < chosen[3] <= top+height)
                    labels = self.labels()
                    for j, (name, (x,y,r,b)) in enumerate(labels):
                        self.assertTrue(0 <= x < r <= width, name)
                        for other, (xx,yy,rr,bb) in labels[:j]:
                            self.assertTrue(r <= xx or rr <= x or b <= yy or bb <= y, (name, other))
            self.desk.step_version(-1)
            self.shows(versions[-2]['summary'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scratch', type=Path, required=True)
    args = parser.parse_args()
    scratch = args.scratch.resolve(strict=True)
    if (not args.scratch.is_absolute() or not scratch.is_dir() or 'work' not in scratch.parts
            or scratch.is_relative_to(ROOT) or scratch.drive.startswith('\\')):
        parser.error('Use an absolute local scratch directory under work, outside the checkout')
    Window.scratch = scratch
    unittest.main(argv=[sys.argv[0]])
