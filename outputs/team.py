"""Private project status exchange. Only the explicit CLI publishes a report."""
import argparse
import base64
import hashlib
import json
import os
import subprocess
import time
from datetime import datetime

REPO = 'cjchaffin/fpv-sim'
CHANNEL = 'dashboard-live'
STATES = ('Active', 'Blocked', 'Tested', 'Next', 'Paused', 'Handoff')
QUERY = """
query {
  repository(owner:"cjchaffin",name:"fpv-sim") {
    isPrivate
    ref(qualifiedName:"refs/heads/dashboard-live") { name }
    object(expression:"dashboard-live:reports") {
      ... on Tree { entries { name oid object { ... on Blob { text } } } }
    }
    refs(refPrefix:"refs/heads/",first:100,orderBy:{field:TAG_COMMIT_DATE,direction:DESC}) {
      nodes { name target { ... on Commit { oid committedDate messageHeadline } } }
    }
  }
}"""


def run(*args):
    env = dict(os.environ, GH_PROMPT_DISABLED='1', GH_NO_UPDATE_NOTIFIER='1')
    return subprocess.run(args, capture_output=True, check=True, encoding='utf8',
                          env=env, timeout=12, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).stdout


def snapshot():
    data = json.loads(run('gh','api','--hostname','github.com','graphql','-f','query='+QUERY))
    repo = data['data']['repository']
    if not repo['isPrivate'] or not repo['ref']:
        raise ValueError('Private dashboard branch unavailable')
    branches = []
    for node in repo['refs']['nodes']:
        commit = node['target']
        if node['name'] != CHANNEL and commit and 'committedDate' in commit:
            ts = int(datetime.fromisoformat(commit['committedDate'].replace('Z','+00:00')).timestamp()*1e9)
            branches.append((ts,node['name'],commit['oid'][:8],commit['messageHeadline'][:240]))
    reports, blobs = [], {}
    for entry in (repo['object'] or {}).get('entries',[]):
        blobs[entry['name']] = entry['oid']
        try:
            item = json.loads(entry['object']['text'])
            if not all(isinstance(item[k],str) and 0<len(item[k])<=500 for k in
                       ('agent','task','state','branch','note')):
                continue
            if item['state'] not in STATES or not 0 < item['ts'] <= time.time_ns()+60_000_000_000:
                continue
            reports.append(item)
        except (ValueError,KeyError,TypeError):
            continue
    return reports, sorted(branches,reverse=True), blobs


def publish(args=None):
    parser = argparse.ArgumentParser(description='Share one project-only update on private dashboard-live')
    parser.add_argument('agent')
    parser.add_argument('task')
    parser.add_argument('state',choices=STATES)
    parser.add_argument('note')
    item = vars(parser.parse_args(args))
    origin = run('git','remote','get-url','origin').strip().removesuffix('.git').lower()
    if origin not in ('https://github.com/'+REPO,'git@github.com:'+REPO,'ssh://git@github.com/'+REPO):
        parser.error('Run from the Kiln FPV GitHub checkout.')
    item['branch'] = run('git','branch','--show-current').strip() or run('git','rev-parse','--short','HEAD').strip()
    if any(not s.strip() or len(s)>500 or '\n' in s for s in item.values()):
        parser.error('Use short, nonempty single-line project text (500 characters maximum).')
    name = hashlib.sha256(json.dumps([item[k] for k in ('agent','branch','task')]).encode()).hexdigest()+'.json'
    _,_,blobs = snapshot()
    item['ts'] = time.time_ns()
    payload = base64.b64encode(json.dumps(item).encode()).decode()
    args = ['gh','api','--hostname','github.com','--method','PUT',
            f'repos/{REPO}/contents/reports/{name}','-f','branch='+CHANNEL,
            '-f','message=Update project status [skip ci]','-f','content='+payload]
    if name in blobs:
        args.extend(['-f','sha='+blobs[name]])
    run(*args)
    print('Published to private dashboard-live.')


if __name__ == '__main__':
    try:
        publish()
    except (OSError,subprocess.SubprocessError,ValueError,KeyError,TypeError):
        raise SystemExit('Update unconfirmed. Check gh sign-in, repository write access and connectivity, then retry.')
