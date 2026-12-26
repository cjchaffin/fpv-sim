"""Kiln project desk. Run with Windows Python 3 and Tk."""
import argparse
import ctypes
import json
import os
import re
import stat
import sys
import time
import threading
import subprocess
import tkinter as tk
import team
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from tkinter import messagebox
from uuid import uuid4

BASE = Path(__file__).resolve().parent
BG, PANEL, TILE, LINE = '#10151d', '#19222e', '#202d3c', '#324255'
WHITE, GREY, LIME = '#f2f6fb', '#a6b8cb', '#c1f477'
COLORS = {'Next': '#b9c7dc', 'Active': '#ffb374', 'Tested': '#86caff', 'Delivered': LIME}
FONT = 'Segoe UI'
VERSION = re.compile(r'[0-9]+\.[0-9]+\.[0-9]+(?:-[a-z0-9]+)?')


def read(path):
    return path.read_text(encoding='utf-8-sig')


def playable_version(log):
    """Only the release heading identifies the playable, even during a new export."""
    headings = [line for line in log.splitlines() if line.startswith('## Current playable')]
    if len(headings) != 1:
        return ''
    version = headings[0].removeprefix('## Current playable · Kiln FPV ')
    return version if VERSION.fullmatch(version) else ''


def roadmap_versions(board):
    """Accept milestone labels like 0.5 separately from installable builds."""
    versions = board.get('versions', [])
    if not isinstance(versions, list):
        return None
    seen = set()
    for v in versions:
        if (not isinstance(v, dict) or not all(isinstance(v.get(k), str) and v[k].strip()
                for k in ('version', 'title', 'state', 'summary')) or v['version'] in seen
                or v['state'] not in COLORS or not isinstance(v.get('checks'), list)):
            return None
        seen.add(v['version'])
        for check in v['checks']:
            if (not isinstance(check, list) or len(check) != 2 or
                    not all(isinstance(s, str) and s.strip() for s in check) or check[0] not in COLORS):
                return None
    return versions


def current_milestone(versions):
    """Use the author's ordering. Check results cannot promote a release."""
    for state in ('Active', 'Tested', 'Next'):
        for v in versions:
            if v['state'] == state:
                return v['version']
    return versions[-1]['version'] if versions else None


def playable_folder(base, version):
    if not VERSION.fullmatch(version) or not base.is_absolute() or base.drive.startswith('\\'):
        return None
    play = base / 'Play'
    folder = play / version
    try:
        # Inspect each component before descending. Reject junctions and file
        # links as well as empty folders left by an unfinished promotion.
        for path, kind in ((play, stat.S_ISDIR), (folder, stat.S_ISDIR),
                           (folder/'Kiln.exe', stat.S_ISREG)):
            info = path.lstat()
            if not kind(info.st_mode) or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                return None
    except OSError:
        return None
    return folder


def report(base, args):
    board = json.loads(read(base / 'Board.json'))
    parser = argparse.ArgumentParser(description='Report a local project task update')
    parser.add_argument('agent')
    parser.add_argument('task', choices=[r[4] for r in board['tasks'] if r[0]!='Delivered'])
    parser.add_argument('state', choices=['Next','Active','Blocked','Tested'])
    parser.add_argument('note')
    a = parser.parse_args(args)
    if not a.agent.strip() or not a.note.strip():
        parser.error('Include an owner and a progress note.')
    folder = base / 'private/Activity'
    folder.mkdir(parents=True, exist_ok=True)
    event = dict(vars(a), checkpoint=board['checkpoint'])
    with (folder / f'{time.time_ns()}-{uuid4().hex}.json').open('x', encoding='utf8') as f:
        json.dump(event,f)


def source_times(root):
    """Watch only local project source metadata, including newly created files."""
    result = {}
    def record(path):
        try:
            result[path.relative_to(root).as_posix()] = path.stat().st_mtime_ns
        except FileNotFoundError:
            pass
    for name in ['AGENTS.md','README.md','CONTRIBUTING.md','outputs/Board.json',
                 'outputs/Build-Status.md','outputs/Build-Plan.md','outputs/Dashboard.pyw']:
        record(root/name)
    for name in ['game','src','firmware','tools','tests','docs']:
        for folder, dirs, files in os.walk(root/name):
            dirs[:] = [d for d in dirs if not d.startswith('.') and
                       d not in ('private','__pycache__','logs','saves','telemetry')]
            for file in files:
                if not file.startswith('.') and '.local.' not in file:
                    record(Path(folder)/file)
    return result


def activity(base, board, sources, reports, remote=(), branches=()):
    events = [(ts,'File',name,'') for name,ts in sources.items()]
    updates = {}
    people = {}
    def add(ts,agent,where,title,state,note,current):
        events.append((ts,agent,f'{state}  /  {title}',note))
        key = (agent,where,title)
        if key not in people or ts > people[key][0]:
            people[key] = (ts,state,note,current)
        if current and title in titles and ts > updates.get(title,('', '', '',0))[3]:
            updates[title] = (agent,state,note,ts)
    titles = {r[4] for r in board['tasks'] if r[0]!='Delivered'}
    for path,ts in reports:
        try:
            item = json.loads(read(path))
            title, agent, state, note, checkpoint = (item[k] for k in
                ('task','agent','state','note','checkpoint'))
            if not all(isinstance(v,str) for v in item.values()) or state not in team.STATES:
                continue
        except (ValueError,TypeError,KeyError,AttributeError):
            continue
        add(ts,agent,'Local',title,state,note,checkpoint==board['checkpoint'])
    # A published summary cannot mark a local milestone delivered.
    match = re.match(r'(\d{4}-\d\d-\d\d \d\d:\d\d) UTC',board['checkpoint'])
    cutoff = (datetime.strptime(match[1],'%Y-%m-%d %H:%M').replace(
        tzinfo=timezone.utc).timestamp()*1e9 if match else float('inf'))
    for item in remote:
        ts = item['ts']
        add(ts,item['agent'],'GitHub · '+item['branch'],item['task'],item['state'],
            item['note'],ts>=cutoff)
    for ts,branch,sha,subject in branches:
        events.append((ts,'GitHub',branch+'  /  '+sha,subject))
        if branch in ('main',team.CHANNEL):
            continue
        # Keep branch evidence visible even for workers on older checkouts.
        # Never infer completion, authorship or current presence from a push.
        on_branch = [r for r in remote if r['branch']==branch]
        latest = max(on_branch,key=lambda r:r['ts'],default=None)
        if latest and latest['ts']>=ts:
            continue
        name = latest['agent'] if latest else branch
        state = 'Review' if subject.startswith(('PR #','Draft #')) else 'Commit'
        people[name,'GitHub · '+branch,'Branch update'] = (
            ts,state,sha+'  /  '+subject,True)
    for key,(ts,state,note,current) in list(people.items()):
        if key[0]=='Git review' and key[1]=='Local':
            # Historical repo observations were recorded as a role before Agents existed.
            del people[key]
    for row in board['tasks']:
        if row[4] in updates and row[0]!='Delivered':
            agent,state,note,ts = updates[row[4]]
            if state not in ('Paused','Handoff'):
                row[0] = state
            row[5] = f'{agent}   /   {state}   /   {stamp(ts)} UTC\n{note}\n\nCheckpoint\n{row[5]}'
    return sorted(events,reverse=True)[:60],updates,people


def stamp(ts):
    return datetime.fromtimestamp(ts/1e9,timezone.utc).strftime('%d %b  %H:%M:%S')


def latest_heading(log):
    day = next(iter(re.findall(r'^(\d{4}-\d\d-\d\d) ',log,re.M)), '')
    dated = []
    for title in re.findall(r'^#{2,3} (.+)$',log,re.M):
        match = re.match(r'(?:(\d{4}-\d\d-\d\d) )?(\d\d:\d\d) UTC',title)
        if match:
            dated.append((match[1] or day,match[2],title))
    return max(dated)[2] if dated else None


def submit(base, title, notes):
    title, notes = title.strip(), notes.strip()
    if not 1 <= len(title) <= 100 or len(notes) > 4000:
        raise ValueError('Use a title of 1–100 characters and up to 4,000 characters of notes.')
    folder = base / 'private/Ideas'
    folder.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    record = dict(created=now.isoformat(timespec='seconds'), title=title, notes=notes,
                  status='New', response='')
    path = folder / f'{now:%Y%m%d-%H%M%S}-{uuid4().hex[:10]}.json'
    with path.open('x', encoding='utf-8') as f:
        json.dump(record, f, ensure_ascii=False, indent=2)
    return path


class Desk(tk.Tk):
    def __init__(self, base=BASE, online=True):
        super().__init__()
        self.base = base
        self.title('Kiln FPV   /   Project dashboard')
        self.geometry(f'{min(1180,self.winfo_screenwidth()-70)}x{min(830,self.winfo_screenheight()-105)}')
        self.minsize(900, 540)
        self.configure(bg=BG)
        self.page = 'Agents'
        self.pinned_version = None
        self.links = []
        self.show_all = False
        self.cloud = ([], [], 'Connecting to GitHub…' if online else 'Offline', 0)
        self.stop = threading.Event()
        if online:
            threading.Thread(target=self.sync,daemon=True).start()
        self.signature = None
        self.c = tk.Canvas(self, bg=BG, highlightthickness=0)
        self.c.pack(fill='both', expand=True)
        self.c.bind('<Configure>', self.draw)
        self.c.bind('<MouseWheel>', lambda e: self.c.yview_scroll(-int(e.delta/120), 'units'))
        self.c.configure(yscrollincrement=32)
        self.bind('<Control-n>', lambda e: self.editor())
        self.bind('<Next>', lambda e: self.c.yview_scroll(1, 'pages'))
        self.bind('<Prior>', lambda e: self.c.yview_scroll(-1, 'pages'))
        self.bind('<Up>', lambda e: self.step_version(-1))
        self.bind('<Down>', lambda e: self.step_version(1))
        self.watch()

    def destroy(self):
        self.stop.set()
        super().destroy()

    def sync(self):
        while not self.stop.is_set():
            try:
                reports,branches,_ = team.snapshot()
                self.cloud = (reports,branches,'GitHub synced',time.time_ns())
            except (OSError,subprocess.SubprocessError,ValueError,KeyError,TypeError,AttributeError):
                old,branches,_,last = self.cloud
                self.cloud = (old,branches,'GitHub offline',last)
            self.stop.wait(15)

    def watch(self):
        try:
            board = self.base / 'Board.json'
            ledger = self.base / 'Build-Status.md'
            files = sorted((self.base / 'private/Ideas').glob('*.json'), reverse=True)
            sources = source_times(self.base.parent)
            reports = [(p,p.stat().st_mtime_ns) for p in
                       sorted((self.base/'private/Activity').glob('*.json'))]
            recent = {k:v for k,v in sources.items() if v > time.time_ns()-600_000_000_000}
            cloud = self.cloud
            sig = (sources,reports,recent,[(p,p.stat().st_mtime_ns) for p in [board,ledger,*files]],
                   cloud,int(time.time()/30))
            if sig != self.signature or self.playable != playable_folder(self.base, self.version):
                b = json.loads(read(board))
                log = read(ledger)
                remote,self.branches,self.connection,self.synced = cloud
                self.events,self.updates,self.people = activity(self.base,b,sources,reports,remote,self.branches)
                self.edits = {}
                for area, prefixes in b.get('paths',{}).items():
                    matches = [(ts,path) for path,ts in recent.items() if path.startswith(tuple(prefixes))]
                    if matches:
                        self.edits[area] = max(matches)
                self.ideas = []
                for path in files:
                    try:
                        item = json.loads(read(path))
                        self.ideas.append(tuple(str(item[k]) for k in
                                                ('title','notes','status','response','created')))
                    except (ValueError, KeyError, TypeError):
                        self.ideas.append((path.name,'Check the local JSON file.','Unreadable','',''))
                self.b, self.log = b, log
                self.versions = roadmap_versions(b)
                self.version = playable_version(log)
                self.playable = playable_folder(self.base, self.version)
                self.stale = latest_heading(log) != b['checkpoint']
                self.signature = sig
                self.draw()
        except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
            self.signature = None
            self.clear_view()
            self.label(30, 60, 'Retrying project files…  ' + str(exc), 16)
        self.poll = self.after(1000, self.watch)

    def label(self, x, y, text, size=15, color=WHITE, bold=False, anchor='w'):
        return self.c.create_text(x,y,text=text,anchor=anchor,fill=color,
                                  font=(FONT,-size,'bold' if bold else 'normal'))

    def box(self, x, y, w, h, fill=PANEL, r=10):
        return self.c.create_polygon(x+r,y,x+w-r,y,x+w,y,x+w,y+r,x+w,y+h-r,
            x+w,y+h,x+w-r,y+h,x+r,y+h,x,y+h,x,y+h-r,x,y+r,x,y,
            smooth=True,fill=fill)

    def link(self, shape, action, hover=TILE):
        c = self.c
        tag = f'click{shape}'
        for i in c.find_all():
            if i >= shape:
                c.addtag_withtag(tag, i)
        fill = c.itemcget(shape,'fill')
        def over(cursor, shade):
            c.configure(cursor=cursor)
            c.itemconfigure(shape, fill=shade)
        for event, callback in (('<Enter>', lambda e: over('hand2', hover)),
                                ('<Leave>', lambda e: over('',fill)),
                                ('<Button-1>', lambda e: action())):
            self.links.append((tag, event, c.tag_bind(tag, event, callback)))

    def clear_view(self):
        # Canvas.delete alone retains callbacks and their old data on each refresh.
        for binding in self.links:
            self.c.tag_unbind(*binding)
        self.links.clear()
        self.c.delete('all')
        self.c.configure(cursor='')

    def switch(self, page):
        self.page = page
        self.c.yview_moveto(0)
        self.draw()
        if page == 'Roadmap':
            self.show_selection()

    def reveal_build(self, version):
        # A new ledger or a moved release can arrive between draws.
        try:
            if playable_version(read(self.base/'Build-Status.md')) == version:
                folder = playable_folder(self.base, version)
                if folder:
                    os.startfile(str(folder), 'explore')
                    return
        except (OSError, UnicodeError):
            pass
        messagebox.showinfo('Playable build', 'Could not open the local build folder. Check the build ledger.',
                            parent=self)

    def build_tile(self):
        if self.playable:
            tile = self.box(42,94,165,86,'#223c34')
        self.label(54,111,'PLAYABLE',12,GREY,True)
        if len(self.version) > 10:
            self.fit(54,137,self.version,142)
        else:
            self.label(54,137,self.version or 'See ledger',23,WHITE,True)
        if self.playable:
            self.label(54,163,'Open game folder',14,LIME,True)
            self.label(195,163,'→',16,LIME,True,'e')
            self.link(tile, lambda v=self.version:self.reveal_build(v), '#315342')
        else:
            self.label(54,163,'No local build',14,GREY)

    def draw(self, event=None):
        if not self.signature:
            return
        c, b = self.c, self.b
        self.clear_view()
        w = c.winfo_width()-64
        if w < 800:
            return
        # Four rotors around a narrow crossed frame.
        for dx in (-9,9):
            c.create_line(51+dx,34,51-dx,52,fill=LIME,width=3)
            for y in (34,52):
                c.create_oval(45+dx,y-6,57+dx,y+6,outline=LIME,width=2)
        self.label(88,41,'Kiln FPV',27,WHITE,True)
        self.label(214,44,'/    Project dashboard',16,GREY)
        a = self.box(w-105,22,137,42,LIME)
        self.label(w-37,42,'＋  Add idea',16,BG,True,'center')
        self.link(a,self.editor,'#dbffa6')
        a = self.box(w-242,22,124,42)
        self.label(w-180,42,'Build ledger',15,WHITE,True,'center')
        self.link(a,lambda:self.detail('Build ledger',self.log))
        self.box(32,85,w,104)
        n = b['delivered']
        self.build_tile()
        self.label(223,112,f'STAGES DELIVERED     {n} / 6',12,GREY,True)
        step = (w-520)/6
        for i in range(6):
            self.box(223+i*step,143,step-6,12,LIME if i<n else LINE,5)
        self.label(w-267,112,'BOARD CHECKPOINT',12,GREY,True)
        self.label(w-267,141,b['as_of'],16,WHITE,True)
        self.label(w-267,168,'Ledger changed  •  Review board' if self.stale else 'Matches latest ledger entry',
                   13,COLORS['Active'] if self.stale else GREY)
        count = sum(i[2]=='New' for i in self.ideas)
        tabs = ('Kanban','Gantt','Roadmap','Ideas','Activity','Agents')
        pitch = min(120, (w-140)/len(tabs))
        for j, tab in enumerate(tabs):
            x = 32+j*pitch
            active = tab==self.page
            a = self.box(x,208,pitch-10,43,PANEL if active else BG)
            self.label(x+(pitch-10)/2,229,tab+(f'  {count}' if tab=='Ideas' else ''),16,LIME if active else GREY,True,'center')
            self.link(a,lambda t=tab:self.switch(t))
        a = self.box(w-99,208,131,43,BG)
        self.label(w-32,229,'Build plan  ↗',15,GREY,False,'center')
        self.link(a,lambda:self.detail('Build plan',read(self.base/'Build-Plan.md')))
        if self.page not in ('Activity','Agents','Roadmap'):
            ts,who,what,_ = self.events[0]
            a = self.box(32,263,w,38)
            self.label(46,281,'●  LIVE',13,LIME,True)
            self.label(123,281,stamp(ts)+' UTC',14,GREY)
            self.fit(301,281,f'{who}   /   {what}',w-301)
            self.link(a,lambda:self.switch('Activity'))
        end = {'Kanban':self.kanban,'Gantt':self.gantt,'Roadmap':self.roadmap,'Ideas':self.inbox,
               'Activity':self.feed,'Agents':self.agents}[self.page](w)
        c.configure(scrollregion=(0,0,w+64,max(end+30,c.winfo_height())))

    def fit(self,x,y,text,width,color=WHITE):
        t = self.label(x,y,' '.join(text.split())[:180],15,color)
        while self.c.bbox(t)[2] > x+width:
            self.c.itemconfigure(t,text=self.c.itemcget(t,'text')[:-4]+'…')

    def select_version(self, version):
        self.pinned_version = None if version == current_milestone(self.versions) else version
        self.draw()
        self.show_selection()

    def show_selection(self):
        # On a short display keep the chosen row and checklist heading in view.
        bounds = self.c.bbox('selected_release')
        if bounds:
            top = self.c.canvasy(0)
            # Round up because the canvas scrolls in whole increments.
            step = int(self.c.cget('yscrollincrement'))
            needed = (bounds[3] + 8 - self.c.winfo_height() + step-1) // step * step
            target = max(needed, min(top, 256))
            if top != target:
                self.c.yview_moveto(target / float(self.c.cget('scrollregion').split()[3]))

    def step_version(self, direction):
        if self.page == 'Roadmap' and self.versions:
            keys = [v['version'] for v in self.versions]
            selected = self.pinned_version or current_milestone(self.versions)
            self.select_version(keys[max(0, min(len(keys)-1, keys.index(selected)+direction))])

    def wrapped(self, x, y, width, text, size=15, color=WHITE, bold=False):
        item = self.label(x, y, text, size, color, bold, 'nw')
        self.c.itemconfigure(item, width=width)
        return self.c.bbox(item)[3]

    def roadmap(self, w):
        versions = self.versions
        if not versions:
            self.pinned_version = None
            message = ('Check the version entries in Board.json.' if versions is None else
                       'This board has no version roadmap yet. See the build ledger for progress.')
            self.box(32, 269, w, 95)
            self.label(52, 316, message, 16, GREY)
            return 364

        counts = Counter(v['state'] for v in versions)
        current = current_milestone(versions)
        if self.pinned_version not in {v['version'] for v in versions}:
            self.pinned_version = None
        selected = self.pinned_version or current
        self.box(32, 263, w, 42)
        self.label(48, 284, '1 version' if len(versions)==1 else f'{len(versions)} versions', 16, WHITE, True)
        for i, state in enumerate(('Delivered', 'Tested', 'Active', 'Next')):
            self.label(182+i*110, 284, f'{counts[state]} {state.lower()}', 14, COLORS[state], True)
        if selected != current:
            a = self.box(w-155, 268, 178, 32, TILE)
            self.label(w-66, 284, 'Return to '+current, 14, LIME, True, 'center')
            self.link(a, lambda: self.select_version(current), LINE)
        else:
            self.label(w+15, 284, 'Select a version   ↑  ↓', 14, GREY, False, 'e')

        left = min(490, max(380, round(w*.425)))
        y = 320
        for v in versions:
            key, state, checks = v['version'], v['state'], v['checks']
            chosen = key == selected
            color = COLORS[state]
            a = self.box(32, y, left, 52, TILE if chosen else PANEL)
            if chosen:
                self.c.addtag_withtag('selected_release', a)
                self.c.itemconfigure(a, outline=color, width=2)
                self.label(left+12, y+25, '→', 17, color, True, 'center')
                detail = v
            self.label(48, y+16, key, 15, WHITE, True)
            self.label(48, y+36, state, 13, color, True)
            self.fit(151, y+17, v['title'], left-154)
            step = (left-150) / max(1, len(checks))
            for i, (status, _) in enumerate(checks):
                self.box(151+i*step, y+35, step-min(4,step/3), 5, LINE if status=='Next' else COLORS[status], 2)
            self.link(a, lambda k=key: self.select_version(k), LINE)
            y += 58

        x, width = 32+left+18, w-left-18
        state, checks = detail['state'], detail['checks']
        self.label(x+21, 345, selected, 16, WHITE, True)
        self.label(x+width-21, 345, state, 15, COLORS[state], True, 'e')
        end = self.wrapped(x+20, 362, width-40, detail['title'], 23, WHITE, True)
        end = self.wrapped(x+20, end+8, width-40, detail['summary'], 16, GREY)
        statuses = Counter(status for status, _ in checks)
        self.label(x+20, end+30, '1 check' if len(checks)==1 else f'{len(checks)} checks', 15, WHITE, True)
        self.label(x+width-20, end+30, f"{statuses['Tested']} tested    /    {statuses['Delivered']} delivered",
                   14, GREY, False, 'e')
        end += 52
        for status, text in checks:
            self.c.create_line(x+20, end, x+width-20, end, fill=LINE)
            self.label(x+20, end+14, status, 14, COLORS[status], True, 'nw')
            end = self.wrapped(x+108, end+13, width-128, text) + 14
        bottom = max(end+9, y-6)
        self.c.tag_lower(self.box(x, 320, width, bottom-320))
        return bottom

    def toggle_tasks(self):
        self.show_all = not self.show_all
        self.draw()

    def agents(self,w):
        now = time.time_ns()
        healthy = self.connection == 'GitHub synced'
        status = self.connection
        if self.synced:
            status += '  ·  '+stamp(self.synced)[8:]+' UTC'
        self.label(32,281,status,15,LIME if healthy else COLORS['Active'],True)
        self.label(w+32,281,'Local 1s   /   GitHub 15s   /   Quiet after 10 min',14,GREY,False,'e')
        if not healthy and self.connection == 'GitHub offline':
            self.label(32,309,'Retrying automatically. Check gh sign-in and connectivity. Previous reports may be stale.',14,GREY)
            y = 338
        else:
            y = 310
        groups = {}
        for (who,where,title),(ts,state,note,current) in self.people.items():
            if current and state=='Active' and self.updates.get(title,('', '', '',0))[3]>ts and self.updates[title][1]=='Tested':
                current = False
            groups.setdefault((who,where),[]).append((ts,title,state,note,current))
        self.label(32,y+12,f'Agent reports   /   {len(groups)} sources',18,WHITE,True)
        self.label(285,y+12,'Select a row for the full update',14,GREY)
        a = self.box(w-127,y-4,159,33)
        self.label(w-48,y+12,'Show overview' if self.show_all else 'Show all tasks',14,LIME,True,'center')
        self.link(a,self.toggle_tasks)
        y += 40
        if not groups:
            self.label(32,y+16,'Waiting for the first agent report.',15,GREY)
            y += 48
        def priority(row):
            ts,_,state,_,current = row
            return (current, state=='Blocked', state=='Active' and now-ts<600e9, ts)
        for (who,where),rows in sorted(groups.items(),key=lambda g:max(map(priority,g[1])),reverse=True):
            rows.sort(key=priority,reverse=True)
            for i,(ts,title,state,note,current) in enumerate(rows if self.show_all else rows[:1]):
                age = max(0,int((now-ts)/60e9))
                quiet = age>=10 and state=='Active'
                badge = 'Previous' if not current else 'Quiet' if quiet else state
                color = {'Active':LIME,'Blocked':'#ff918e','Tested':'#86caff',
                         'Handoff':'#ffb374'}.get(badge,GREY)
                a = self.box(32,y,w,64,PANEL if not i else '#151e29')
                if not i:
                    extra = f'  +{len(rows)-1}' if len(rows)>1 and not self.show_all else ''
                    self.fit(48,y+21,who+extra,163,WHITE)
                    self.fit(48,y+45,where,163,GREY)
                self.label(231,y+21,badge,14,color,True)
                self.fit(325,y+21,title,w-475,WHITE)
                self.fit(231,y+45,note,w-222,GREY)
                self.label(w+15,y+21,stamp(ts)+' UTC',13,GREY,False,'e')
                body = f'{who}   /   {where}\n{stamp(ts)} UTC   /   {state}\n\n{title}\n\n{note}'
                if not self.show_all:
                    for t,task,st,msg,valid in rows[1:]:
                        body += f'\n\n{task}   /   {st if valid else "Previous"}   /   {stamp(t)} UTC\n{msg}'
                self.link(a,lambda s=body:self.detail('Agent report',s))
                y += 66
            y += 3
        self.label(32,y+22,'Latest commits by branch',18,WHITE,True)
        self.label(w+32,y+22,'Commit times do not indicate who is online.',14,GREY,False,'e')
        y += 49
        for ts,branch,sha,subject in self.branches:
            a = self.box(32,y,w,51)
            self.fit(48,y+25,branch,183,'#86caff')
            self.fit(245,y+25,subject,w-402)
            self.label(w+15,y+25,stamp(ts)+' UTC',13,GREY,False,'e')
            self.link(a,lambda s=f'{branch}   /   {sha}\n\n{subject}':self.detail('GitHub commit',s))
            y += 57
        return y

    def feed(self,w):
        self.label(32,281,'Local activity   /   Checks every second. File times show edits only. Select a report for details.',15,GREY)
        y = 310
        for ts,who,what,note in self.events:
            a = self.box(32,y,w,53 if not note else 76)
            self.label(46,y+25,stamp(ts)+' UTC',14,GREY)
            self.fit(227,y+25,who,128,LIME if note else GREY)
            self.fit(371,y+25,what,w-356)
            if note:
                self.fit(371,y+52,note,w-356,GREY)
                self.link(a,lambda s=what,n=note,u=who:self.detail('Agent report',f'{u}\n{s}\n\n{n}'))
            y += 61 if not note else 84
        return y

    def task(self, row):
        status,start,end,area,title,note = row
        if area in self.edits:
            ts,path = self.edits[area]
            note += f'\n\nRecent {area} edit   /   {stamp(ts)} UTC\n{path}'
        self.detail(title,f'{area}   /   {status}\n\n{note}\n\nTarget     Stage {end} · {self.b["stages"][end]}')

    def kanban(self,w):
        col = (w+16)/4
        bottom = 0
        for j,(state,color) in enumerate(COLORS.items()):
            x = 32+j*col
            rows = [t for t in self.b['tasks'] if t[0]==state or
                    (state=='Active' and t[0]=='Blocked')]
            rows.sort(key=lambda r:self.updates.get(r[4],('', '', '',0))[3],reverse=True)
            self.label(x,331,f'●   {state}',17,color,True)
            self.label(x+col-24,331,len(rows),16,GREY,True,'e')
            y = 360
            for row in rows:
                _,_,end,area,title,_ = row
                a = self.box(x,y,col-16,112)
                blocked = row[0]=='Blocked'
                self.label(x+16,y+23,'BLOCKED' if blocked else area.upper(),12,
                           '#ff918e' if blocked else color,True)
                self.label(x+col-32,y+23,f'S{end}',13,GREY,True,'e')
                t = self.label(x+16,y+36,title,17,WHITE,True,'nw')
                self.c.itemconfigure(t,width=col-46)
                if title in self.updates:
                    who,_,_,ts = self.updates[title]
                    self.fit(x+16,y+94,stamp(ts)[8:]+' UTC · '+who,col-44,GREY)
                elif area in self.edits and state!='Delivered':
                    ts,_ = self.edits[area]
                    self.fit(x+16,y+94,'Edit · '+stamp(ts)[8:]+' UTC',col-44,'#86caff')
                self.link(a,lambda r=row:self.task(r))
                y += 125
            bottom = max(bottom,y)
        return bottom

    def gantt(self,w):
        step = (w-218)/6
        for j,s in enumerate(self.b['stages']):
            x = 250+j*step
            self.label(x+step/2,318,f'S{j}',13,LIME if j<self.b['delivered'] else GREY,True,'center')
            self.label(x+step/2,340,s,13,WHITE,True,'center')
        self.label(39,332,'●  Area edit in last 10 min',14,'#86caff')
        y = 362
        for row in sorted(self.b['tasks'], key=lambda t:t[2]):
            status,start,end,_,title,_ = row
            a = self.box(32,y,w,34,PANEL)
            self.label(44,y+16,title,14,WHITE,True)
            if row[3] in self.edits and status!='Delivered':
                self.label(230,y+16,'●',14,'#86caff')
            for j in range(6):
                self.c.create_line(250+j*step,y,250+j*step,y+34,fill=LINE)
            self.box(255+start*step,y+5,(end-start+1)*step-10,24,COLORS.get(status,'#ff918e'),6)
            self.label(250+(start+end+1)*step/2,y+16,status,13,BG,True,'center')
            self.link(a,lambda r=row:self.task(r))
            y += 37
        return y

    def inbox(self,w):
        self.label(32,327,'Local inbox only. Share public ideas at github.com/cjchaffin/fpv-sim/issues',15,GREY)
        y = 356
        if not self.ideas:
            self.box(32,y,w,172)
            self.label(32+w/2,y+64,'What would you like to fly next?',23,WHITE,True,'center')
            self.label(32+w/2,y+109,'Use Add idea or press Ctrl+N to send a suggestion to the inbox.',16,GREY,False,'center')
            return y+172
        for title,notes,status,response,date in self.ideas:
            a = self.box(32,y,w,76)
            self.label(49,y+21,status+'    /    '+date[:10],13,LIME,True)
            t = self.label(49,y+49,title,16,WHITE,True)
            while self.c.bbox(t)[2] > w:
                self.c.itemconfigure(t,text=self.c.itemcget(t,'text')[:-4]+'…')
            body = f'{status}    /    {date}\n\n{title}\n\n{notes}\n\nCoordinator\n{response or "Awaiting review"}'
            self.link(a,lambda s=body:self.detail('Idea',s))
            y += 86
        return y

    def dialog(self,title,w,h):
        d = tk.Toplevel(self,bg=BG)
        d.title(title)
        d.transient(self)
        d.geometry(f'{w}x{h}+{self.winfo_rootx()+50}+{self.winfo_rooty()+25}')
        d.bind('<Escape>',lambda e:d.destroy())
        d.grab_set()
        tk.Label(d,text=title,bg=BG,fg=WHITE,font=(FONT,-22,'bold')).pack(anchor='w',padx=20,pady=16)
        return d

    def detail(self,title,body):
        d = self.dialog(title,730, min(630,self.winfo_height()-60) if len(body)>500 else 330)
        bar = tk.Scrollbar(d)
        bar.pack(side='right',fill='y')
        view = tk.Text(d,wrap='word',font=(FONT,-16),bg=PANEL,fg=WHITE,relief='flat',
                       padx=18,pady=15,yscrollcommand=bar.set)
        bar.configure(command=view.yview)
        view.pack(fill='both',expand=True,padx=20,pady=(0,20))
        view.insert('1.0',body)
        view.configure(state='disabled')
        view.focus_set()

    def editor(self):
        d = self.dialog('Add an idea',580,460)
        style = dict(bg=TILE,fg=WHITE,insertbackground=LIME,font=(FONT,-16),relief='flat')
        def prompt(text):
            tk.Label(d,text=text,bg=BG,fg=GREY,font=(FONT,-15)).pack(anchor='w',padx=20,pady=6)
        prompt('Title')
        title = tk.Entry(d,**style)
        title.pack(fill='x',padx=20,ipady=7)
        title.focus_set()
        prompt('What should change or feel different?   (optional)')
        notes = tk.Text(d,wrap='word',height=7,**style)
        notes.pack(fill='both',expand=True,padx=20)
        prompt('Saved on this PC only. Use GitHub Issues to share.')
        def save(event=None):
            try:
                submit(self.base,title.get(),notes.get('1.0','end'))
            except (OSError, ValueError) as exc:
                messagebox.showerror('Could not save idea',str(exc),parent=d)
                return
            d.destroy()
            self.after_cancel(self.poll)
            self.watch()
            self.switch('Ideas')
        d.bind('<Control-Return>',save)
        tk.Button(d,text='Save to inbox',bg=LIME,fg=BG,relief='flat',cursor='hand2',
                  font=(FONT,-16,'bold'),command=save).pack(side='right',padx=20,pady=16,ipadx=14,ipady=6)
        tk.Button(d,text='Cancel',bg=PANEL,fg=WHITE,relief='flat',font=(FONT,-16),
                  command=d.destroy).pack(side='right',ipadx=14,ipady=6)


if __name__ == '__main__':
    if len(sys.argv)>1:
        report(BASE,sys.argv[1:])
        sys.exit()
    ctypes.windll.user32.SetProcessDPIAware()
    Desk().mainloop()
