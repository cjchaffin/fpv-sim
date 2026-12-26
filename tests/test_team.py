"""Run with python -B tests/test_team.py. No network requests or disk writes."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'outputs'))
import team


class Reports(unittest.TestCase):
    item = dict(agent='Radio',task='Calibration',state='Active',branch='agent/radio',note='Checking holds')

    def test_superseded_remote_never_writes(self):
        with patch.object(team,'run',return_value='https://github.com/cjchaffin/fpv-sim.git') as cmd, \
             patch.object(team,'snapshot',return_value=([],[],{})):
            self.assertIsNone(team.send(self.item,'outdated'))
            cmd.assert_called_once_with('git','remote','get-url','origin')

    def test_assignment_monitor(self):
        change = {'game/example.gd':(100,32),'tests/something.py':(101,23)}
        write = Mock(return_value=None)
        with patch.object(team.time,'sleep'), patch.object(team,'branch',return_value='agent/radio'), \
             patch.object(team,'scan',side_effect=[{},change]):
            team.watch(self.item,['game','tests'],write,{},'token')
        write.assert_called_once()
        sent,token = write.call_args.args
        self.assertEqual('token',token)
        self.assertEqual(sent['state'],'Active')
        self.assertEqual(sent['note'],'Observed 2 file changes in assigned game, tests. Checking holds')
        self.assertNotIn('example',json.dumps(sent))

    def test_branch_change_stops(self):
        write = Mock()
        with patch.object(team.time,'sleep'), patch.object(team,'branch',return_value='main'):
            team.watch(self.item,['game'],write,{},'token')
        write.assert_not_called()

    def test_missing_channel(self):
        with patch.object(team,'run',return_value='{"data":{"repository":{"isPrivate":false}}}'):
            with self.assertRaises(ValueError):
                team.snapshot()

    def test_fork_pull_request(self):
        pr = dict(headRefName='main',headRefOid='123456789',title='New line',number=9,
                  isDraft=False,isCrossRepository=True,updatedAt='2026-12-26T00:00:00Z')
        repo = dict(ref={'name':team.CHANNEL},object=None,
                    pullRequests={'nodes':[pr]},refs={'nodes':[]})
        with patch.object(team,'run',return_value=json.dumps(dict(data=dict(repository=repo)))):
            _,branches,_ = team.snapshot()
        self.assertEqual(branches[0][1:3],('fork #9','12345678'))
        self.assertTrue(branches[0][3].startswith('PR #9'))

    def test_branch_without_reporter(self):
        commit = dict(oid='abcd1234',committedDate='2026-12-26T00:00:00Z',messageHeadline='Hold')
        pr = dict(headRefName='agent/radio',title='Calibration',number=4,isDraft=False,isCrossRepository=False)
        repo = dict(isPrivate=False,ref={'name':team.CHANNEL},object=None,
                    pullRequests={'nodes':[pr]},refs={'nodes':[dict(name='agent/radio',target=commit)]})
        with patch.object(team,'run',return_value=json.dumps(dict(data=dict(repository=repo)))):
            reports,branches,_ = team.snapshot()
        self.assertEqual(reports,[])
        self.assertTrue(branches[0][3].startswith('PR #4'))


if __name__ == '__main__':
    unittest.main()
