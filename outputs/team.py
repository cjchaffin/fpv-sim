"""Kiln task reporting. Only explicit assignments can start an edit monitor."""
import argparse
import base64
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from uuid import uuid4

REPO = 'cjchaffin/fpv-sim'
CHANNEL = 'dashboard-live'
STATES = ('Active', 'Blocked', 'Tested', 'Next', 'Paused', 'Handoff')
QUERY = """
query {
  repository(owner:"cjchaffin",name:"fpv-sim") {
    ref(qualifiedName:"refs/heads/dashboard-live") { name }
    object(expression:"dashboard-live:reports") {
      ... on Tree { entries { name oid object { ... on Blob { text } } } }
    }
    pullRequests(first:50,states:OPEN,orderBy:{field:UPDATED_AT,direction:DESC}) {
      nodes { number title headRefName headRefOid isDraft isCrossRepository updatedAt }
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
    if not repo.get('ref'):
        raise ValueError('Project dashboard branch unavailable')
    branches = []
    prs = {p['headRefName']:p for p in repo['pullRequests']['nodes'] if not p['isCrossRepository']}
    for pr in repo['pullRequests']['nodes']:
        if pr['isCrossRepository']:
            ts = int(datetime.fromisoformat(pr['updatedAt'].replace('Z','+00:00')).timestamp()*1e9)
            tag = 'Draft' if pr['isDraft'] else 'PR'
            branches.append((ts, f"fork #{pr['number']}", pr['headRefOid'][:8],
                             f"{tag} #{pr['number']} · {pr['title'][:240]}"))
    for node in repo['refs']['nodes']:
        commit = node['target']
        if node['name'] != CHANNEL and commit and 'committedDate' in commit:
            ts = int(datetime.fromisoformat(commit['committedDate'].replace('Z','+00:00')).timestamp()*1e9)
            subject = commit['messageHeadline'][:240]
            pr = prs.get(node['name'])
            if pr:
                tag = 'Draft' if pr['isDraft'] else 'PR'
                subject = f"{tag} #{pr['number']} · {pr['title']}  /  {subject}"
            branches.append((ts,node['name'],commit['oid'][:8],subject))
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


def branch():
    return run('git','branch','--show-current').strip() or run('git','rev-parse','--short','HEAD').strip()


def send(item, expected=None):
    origin = run('git','remote','get-url','origin').strip().removesuffix('.git').lower()
    if origin not in ('https://github.com/'+REPO,'git@github.com:'+REPO,'ssh://git@github.com/'+REPO):
        raise ValueError('Wrong origin')
    name = hashlib.sha256(json.dumps([item[k] for k in ('agent','branch','task')]).encode()).hexdigest()+'.json'
    _,_,blobs = snapshot()
    if expected and expected != blobs.get(name):
        return None
    payload = base64.b64encode(json.dumps(dict(item,ts=time.time_ns())).encode()).decode()
    args = ['gh','api','--hostname','github.com','--method','PUT',
            f'repos/{REPO}/contents/reports/{name}','-f','branch='+CHANNEL,
            '-f','message=Update project status [skip ci]','-f','content='+payload]
    if name in blobs:
        args.extend(['-f','sha='+blobs[name]])
    return json.loads(run(*args))['content']['sha']


AREAS = {'src':'simulation','game':'game','docs':'documentation','tests':'tests',
         'tools':'tools','firmware':'firmware'}


def scan(scopes):
    # Git limits the sample to project files and excludes ignored files and builds.
    files = run('git','--literal-pathspecs','ls-files','-coz','--exclude-standard','--',*scopes)
    result = {}
    for name in files.split('\0'):
        path = Path(name)
        if not path.parts or path.parts[0] not in AREAS or 'private' in path.parts:
            continue
        try:
            stat = path.lstat()
            result[name] = (stat.st_mtime_ns,stat.st_size)
        except FileNotFoundError:
            continue
    return result


def summary(changed):
    labels = sorted({AREAS[Path(name).parts[0]] for name in changed})
    count = len(changed)
    return f"Observed {count} file change{'s' if count!=1 else ''} in assigned " + ', '.join(labels) + '.'


def local(item,expected=None):
    root = Path('outputs')
    board = json.loads((root/'Board.json').read_text(encoding='utf-8-sig'))
    folder = root/'private/Activity'
    folder.mkdir(parents=True,exist_ok=True)
    if expected:
        for path in sorted(folder.glob('*.json'),reverse=True):
            if path.name == expected:
                break
            other = json.loads(path.read_text(encoding='utf-8-sig'))
            if other['agent']==item['agent'] and other['task']==item['task']:
                return None
        else:
            return None
        if json.loads(path.read_text(encoding='utf-8-sig'))['checkpoint'] != board['checkpoint']:
            return None
    path = folder/f'{time.time_ns()}-{uuid4().hex}.json'
    with path.open('x',encoding='utf8') as out:
        json.dump(dict(item,checkpoint=board['checkpoint']),out)
    return path.name


def watch(item,scopes,write,previous,token):
    changed = set()
    last = time.monotonic()
    next_send = last
    while token and time.monotonic()-last < 1800:
        time.sleep(10)
        if branch()!=item['branch']:
            return
        current = scan(scopes)
        delta = {k for k in previous.keys()|current.keys() if previous.get(k)!=current.get(k)}
        previous = current
        now = time.monotonic()
        if delta:
            last = now
            changed.update(delta)
        if changed and now>=next_send:
            next_send = now+60
            try:
                note = summary(changed)+' '+item['note']
                token = write(dict(item,note=note[:500]),token)
                changed.clear()
            except (OSError,subprocess.SubprocessError,ValueError,KeyError,TypeError):
                print('Status connection unavailable. Retrying in one minute.',flush=True)


def publish(args=None):
    parser = argparse.ArgumentParser(description='Report a project assignment from the checkout root')
    parser.add_argument('agent')
    parser.add_argument('task')
    parser.add_argument('state',choices=STATES)
    parser.add_argument('note')
    parser.add_argument('--local',action='store_true',help='Only write the lead PC inbox')
    parser.add_argument('--scope',action='append',help='Assigned repo-relative path, repeatable')
    parser.add_argument('--once',action='store_true',help='Skip monitoring for a one-off update')
    opts = parser.parse_args(args)
    item = {k:getattr(opts,k) for k in ('agent','task','state','note')}
    item['branch'] = branch()
    if any(not s.strip() or len(s)>500 or '\n' in s for s in item.values()):
        parser.error('Use short, nonempty single-line project text (500 characters maximum).')
    if run('git','rev-parse','--show-prefix').strip():
        parser.error('Run at the project root.')
    monitor = opts.state=='Active' and not opts.once
    if monitor and opts.local and not opts.scope:
        parser.error('Provide your assigned --scope in a shared checkout.')
    scopes = opts.scope or list(AREAS)
    for name in scopes:
        p = Path(name)
        if not p.parts or p.parts[0] not in AREAS or '..' in p.parts or 'private' in p.parts:
            parser.error('Use a path within a project source directory.')
    previous = scan(scopes) if monitor else None
    write = local if opts.local else send
    token = write(item)
    print('Local report saved.' if opts.local else 'Published to public dashboard-live.',flush=True)
    if monitor:
        print('Watching assignment until superseded, branch change or 30 minutes idle.',flush=True)
        watch(item,scopes,write,previous,token)


if __name__ == '__main__':
    try:
        publish()
    except (OSError,subprocess.SubprocessError,ValueError,KeyError,TypeError):
        raise SystemExit('Update unconfirmed. Check gh sign-in, repository write access and connectivity, then retry.')
