"""One SQLite file holds everything: passages with their place, names, facts and the sentence each fact came from."""
import hashlib
import json
import re
import shutil
import sqlite3
import time
from collections import Counter, defaultdict
from pathlib import Path

from . import code, readers, text as T

SCHEMA = """
create table if not exists meta(key text primary key, value text);
create table if not exists docs(id integer primary key, path text unique, name text, sha text, date text, note text, added text, code integer default 0);
create table if not exists passages(id integer primary key, doc integer, ord integer, place text, heading text, text text, sha text, state integer default 0, batch integer);
create table if not exists things(id integer primary key, name text, kind text default '', note text default '', kinds text default '{}', theme integer);
create table if not exists names(shown text, norm text, thing integer, scanned integer default 0, quiet integer default 0, primary key(shown, thing));
create table if not exists facts(id integer primary key, subject integer, relation text, object integer, value text default '', number real, start text default '', until text default '', nature text default '', auto integer default 0);
create table if not exists evidence(fact integer, passage integer, quote text, found integer, primary key(fact, passage));
create table if not exists mentions(thing integer, passage integer, n integer, primary key(thing, passage)) without rowid;
create table if not exists themes(id integer primary key, name text default '', summary text default '', members text);
create index if not exists i1 on passages(doc); create index if not exists i2 on names(norm); create index if not exists i3 on facts(subject);
create index if not exists i4 on facts(object); create index if not exists i5 on evidence(passage); create index if not exists i6 on mentions(passage);
create virtual table if not exists look_passages using fts5(grams, content='', contentless_delete=1);
create virtual table if not exists look_facts using fts5(grams, content='', contentless_delete=1);
create table if not exists dropped(subject text, relation text, object text, primary key(subject, relation, object));
create table if not exists single(relation text primary key);
drop view if exists now; drop view if exists dated; drop view if exists fact; drop view if exists thing; drop view if exists passage;
create view fact as select f.id, s.name subject, s.kind subject_kind, f.relation, coalesce(o.name, f.value) object, coalesce(o.kind, '') object_kind, f.value, f.number, f.start, f.until, f.nature,
 (select count(*) from evidence e where e.fact = f.id) sources, (select d.name from evidence e join passages p on p.id = e.passage join docs d on d.id = p.doc where e.fact = f.id order by e.found desc, p.id limit 1) doc
 from facts f join things s on s.id = f.subject left join things o on o.id = f.object;
create view dated as select f.id, f.subject, f.relation, f.nature, coalesce(nullif(f.start, ''), (select max(d.date) from evidence e join passages p on p.id = e.passage join docs d on d.id = p.doc where e.fact = f.id), '') day from facts f;
create view now as select a.* from fact a join dated x on x.id = a.id where a.nature = '' and not (x.day <> '' and (x.relation in (select relation from single) or not exists (select 1 from single)) and exists
 (select 1 from dated y where y.subject = x.subject and y.relation = x.relation and y.nature = '' and y.day > x.day));
create view thing as select t.id, t.name, t.kind, t.note, (select count(*) from facts f where f.subject = t.id or f.object = t.id) facts, (select count(*) from mentions m where m.thing = t.id) passages,
 (select group_concat(n.shown, ', ') from names n where n.thing = t.id and n.shown <> t.name) other_names, (select x.name from themes x where x.id = t.theme) theme from things t;
create view passage as select p.id, d.name doc, d.date, p.place, p.heading, p.text, case p.state when 2 then 1 else 0 end read from passages p join docs d on d.id = p.doc;
"""
# words a document uses for a side of its own: useless and harmful as another name
ROLE = set('갑 을 병 정 당사 회사 본사 우리 저희 귀사 고객 고객사 공급자 공급사 수급인 도급인 발주자 발주처 수주자 계약자 양사 양측 당사자 상대방 본인 담당자 팀장 대표 대표이사 위원장 이사 그 그녀 그들 이들 작성자 참석자 매도인 매수인 임대인 임차인 위탁자 수탁자 company we us they he she it customer client supplier vendor buyer seller party parties licensor licensee contractor employer employee author'.split()) | {'the company', 'the customer', 'the supplier', 'party a', 'party b'}
NATURES = {'계획': '계획', '예정': '계획', 'plan': '계획', 'planned': '계획', '주장': '주장', '의견': '주장', 'claim': '주장', 'claimed': '주장', 'opinion': '주장', '추측': '추측', '추정': '추측', '가능성': '추측', 'guess': '추측', 'inferred': '추측', '부정': '부정', '아님': '부정', 'not': '부정', 'denied': '부정', '사실': '', 'fact': '', '': ''}


HOW = """문단마다 그 문단이 말하는 것을 모두 적어 파일로 저장한다. 다른 문단이나 상식으로 채우지 않는다.

```
## p12
+ GR-2025-007 물류로봇 공급 계약 | 계약 | GR-2025-007 | 한빛물류에 로봇 12대를 공급
+ 한빛물류 | 회사 | Hanbit Logistics, 한빛
GR-2025-007 물류로봇 공급 계약 | 발주한 곳 | 한빛물류 | 2025-03-02 | 다음과 같이 계약을 체결한다
GR-2025-007 물류로봇 공급 계약 | 금액 | = 3억 5천만 원 | 2025-03-02 | 계약 금액은 3억 5천만 원
한빛물류 | 담당하는 사람 | 김민수 | 2025-03~2025-09 | 김민수 과장이 맡아
한빛물류 | 해지하려 함 | GR-2025-007 물류로봇 공급 계약 | 2025-11 | 해지를 검토 중 | 계획
```

- `+ 이름 | 종류 | 다른 이름 | 한 줄 설명`: 처음 나오거나 다른 이름이 보일 때만. 다른 이름은 자료에 실제로 나온 별칭, 줄임말, 영문, 번호.
- `주어 | 관계 | 대상 | 때 | 근거 | 성격`: 대상이 숫자, 날짜, 상태면 `= 값`. 때는 그 일이 있던 날(YYYY-MM-DD, `시작~끝`)이고 문서를 쓴 날이 아니다. 모르면 비움. 근거는 원문에서 그대로 옮긴 몇 낱말. 성격은 확정된 사실이 아닐 때만 `계획` `주장` `추측` `부정`. 전해 들은 말, 묻는 말, 증언, 소송이나 협상에서 한쪽이 한 말은 `주장`이다.
- 이름은 어느 자료에서 읽어도 같은 온전한 이름으로 쓴다. "갑", "당사", "그", "이 계약", "민수 과장"은 실제 이름으로 바꿔 쓴다. 같은 이름의 다른 사람은 `김민수 (한빛물류)`처럼 가른다.
- 계약, 사고, 결정, 회의에서 정한 일처럼 여러 사람과 날짜와 금액이 얽힌 일은 그 일 자체를 이름으로 만들고 거기에 잇는다.
- 문단이 말한 만큼만 적는다. 제안한 돈은 준 돈이 아니고, 대리한 변호사는 그 회사 직원이 아니다. 누구인지, 어느 쪽인지 문단에 없으면 적지 않는다.
- 한 줄에 사실 하나. 표는 줄마다, 목록은 항목마다. 왜 그랬는지(이유), 무엇이 바뀌었는지(전 → 후)를 빠뜨리지 않는다.
- 되풀이되는 인사말과 일반 문구는 건너뛴다. 적을 것이 없는 문단은 `## p12`만 적는다.
- 다 적은 뒤 원문을 한 번 더 훑어 빠진 이름, 금액, 날짜, 이유를 더한다."""


def sha(s):
    return hashlib.sha256(s if isinstance(s, bytes) else s.encode()).hexdigest()[:24]


class Graph:
    def __init__(self, folder, create=False):
        self.dir = Path(folder)
        self.file = self.dir / 'graph.db'
        if not create and not self.file.is_file():
            raise SystemExit(f'그래프가 없습니다: {self.dir}\n있는 그래프는 `kg.py list`, 새로 만들 때는 `kg.py add 이름 자료폴더`')
        self.dir.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.file, timeout=120)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def q(self, sql, *args):
        return self.db.execute(sql, args).fetchall()

    def one(self, sql, *args):
        r = self.db.execute(sql, args).fetchone()
        return r[0] if r else None

    def meta(self, key, value=None):
        if value is None:
            return self.one('select value from meta where key=?', key)
        self.db.execute('insert or replace into meta values(?,?)', (key, value))

    def plan(self, body):
        """Keeps the plan and which of its relations have one answer at a time: marked [하나], several to a line too."""
        self.meta('plan', body)
        self.db.execute('delete from single')
        for piece in re.findall(r'([^\n]*?)\[하나\]', body):
            m = re.search(r'([^,;·•*()|:]+?)\s*(?:\([^)]*\))?\s*$', piece)
            if m:
                self.db.execute('insert or ignore into single values(?)', (re.sub(r'^\s*(?:[-*]|\d+[.)])\s*', '', m.group(1)).strip(),))
        self.db.commit()

    def single(self):
        return {r['relation'] for r in self.q('select relation from single')}

    def _newer(self):
        """What comes after a `fix` must not vanish with its undo."""
        (self.dir / 'graph.before.db').unlink(missing_ok=True)

    # ---- documents

    def add(self, sources):
        self._newer()
        log = Counter()
        failed, notes, seen, roots = [], [], set(), []
        for source in sources:
            source = Path(source).expanduser()
            if not source.exists():
                failed.append((str(source), '파일이나 폴더가 없습니다'))
                continue
            root = source.resolve() if source.is_dir() else source.resolve().parent
            roots += [root] if source.is_dir() else []
            for f in readers.files([source]):
                f = f.resolve() if not f.is_symlink() else f.absolute()
                if f in seen or self.dir.resolve() in f.parents:
                    continue
                seen.add(f)
                try:
                    name = str(f.relative_to(root.parent))                # with the folder that was given: 계약/GR-1.pdf
                except ValueError:
                    name = f.name
                try:
                    digest = sha(f.read_bytes())
                    old = self.q('select * from docs where path=?', str(f))
                    if old and old[0]['sha'] == digest:
                        log['그대로'] += 1
                        continue
                    twin = self.q('select * from docs where sha=?', digest)
                    if twin and not old:
                        if Path(twin[0]['path']).exists():
                            log['같은 내용이라 건너뜀'] += 1
                        else:                                  # the file was moved or renamed
                            self.db.execute('update docs set path=?, name=? where id=?', (str(f), name, twin[0]['id']))
                            log['옮긴 파일'] += 1
                        continue
                    body, when, note = readers.read(f)
                except readers.Unread as e:
                    failed.append((name, str(e)))
                    continue
                except Exception as e:                         # one broken file must not stop three hundred others
                    failed.append((name, f'{type(e).__name__}: {str(e)[:120]}'))
                    continue
                if note:
                    notes.append((name, note))
                self._document(old[0]['id'] if old else None, f, name, digest, when, note, body)
                log['바뀐 문서' if old else '새 문서'] += 1
        gone = [r['name'] for r in self.q('select * from docs') if any(root in Path(r['path']).parents for root in roots) and not Path(r['path']).exists()]
        self.structure()
        self.link()
        self.db.commit()
        return log, failed, notes, gone

    def _document(self, doc, path, name, digest, when, note, body):
        now = time.strftime('%Y-%m-%d')
        if doc is None:
            doc = self.db.execute('insert into docs(path,name,sha,date,note,added) values(?,?,?,?,?,?)', (str(path), name, digest, when, note, now)).lastrowid
        else:
            self.db.execute('update docs set name=?, sha=?, date=?, note=?, added=? where id=?', (name, digest, when, note, now, doc))
        is_code = readers.is_code(path)
        self.db.execute('update docs set code=? where id=?', (is_code, doc))
        self.changed = getattr(self, 'changed', False) or is_code == 1
        kept = defaultdict(list)
        for r in self.q('select id, sha from passages where doc=? order by ord', doc):
            kept[r['sha']].append(r['id'])
        for i, (place, heading, body_text) in enumerate(body):
            s = sha(heading + '\n' + body_text)
            if kept[s]:
                self.db.execute('update passages set ord=?, place=? where id=?', (i, place, kept[s].pop(0)))
                continue
            pid = self.db.execute('insert into passages(doc,ord,place,heading,text,sha,state) values(?,?,?,?,?,?,?)', (doc, i, place, heading, body_text, s, 2 if is_code else 0)).lastrowid
            self.db.execute('insert into look_passages(rowid, grams) values(?,?)', (pid, T.grams(f'{Path(name).stem} {heading} {body_text}')))
        self._forget([p for ids in kept.values() for p in ids])

    def structure(self):
        """Facts about source code, made new from all its files whenever one of them changed."""
        if not getattr(self, 'changed', False):
            return
        self.changed = False
        text, spans, sources = {}, defaultdict(list), []
        for r in self.q('select d.name, p.id, p.place, p.text from passages p join docs d on d.id=p.doc where d.code=1 order by d.id, p.ord'):
            a, b = (int(x) for x in re.findall(r'\d+', r['place'])[:2])
            spans[r['name']].append((a, b, r['id']))
            text.setdefault(r['name'], {}).update(enumerate(r['text'].split('\n'), a))
        for d in self.q('select name, path, sha from docs where code=1'):
            if d['name'] not in text:
                continue
            try:                                                 # the file itself: passages have their long lines cut
                raw = Path(d['path']).read_bytes()
                body = readers.decode(raw) if sha(raw) == d['sha'] else None
            except OSError:
                body = None
            ls = text[d['name']]
            sources.append(code.Source(d['name'], body if body is not None else '\n'.join(ls.get(i, '') for i in range(1, max(ls) + 1))))
        facts = code.structure(sources)
        mine = ','.join('?' * len(code.KINDS))
        have = {(r['kind'], r['shown']): r['thing'] for r in self.q(f'select t.kind, n.shown, n.thing from names n join things t on t.id=n.thing where t.kind in ({mine})', *code.KINDS)}
        given = {r['shown']: r['thing'] for r in self.q("select shown, thing from names where shown like '%(%/%)'")}     # renamed or joined by hand
        known = {r['id'] for r in self.q(f'select id from things where kind in ({mine})', *code.KINDS)}
        dropped = {tuple(r) for r in self.q('select * from dropped')}
        self.db.execute('delete from look_facts where rowid in (select id from facts where auto=1)')
        self.db.execute('delete from evidence where fact in (select id from facts where auto=1)')
        self.db.execute('delete from facts where auto=1')
        used, names, seen = {}, [], {}

        def thing(kind, name, short):
            k = (kind, name)
            if k not in used:
                used[k] = given.get(name) or have.get(k) or self.db.execute('insert into things(name, kind, kinds) values(?,?,?)', (name, kind, json.dumps({kind: 9}, ensure_ascii=False))).lastrowid
                for n in dict.fromkeys([name, *short]):
                    # only a name that cannot be an ordinary word is looked for in documents: charge_card, PaymentService, src/pay.py
                    plain = not (kind == '주소' and n.count('/') > 1 or re.search(r'\w[_./]\w|[a-z][A-Z]', n)) or len(n) < 5
                    names.append((n, T.key(n), used[k], int(plain or '(' in n)))
            return used[k]

        proof = []
        for s, rel, o, doc, line, guess in facts:
            if (s[1], rel, o[1]) in dropped:
                continue
            a, b = thing(*s), thing(*o)
            if a == b:
                continue
            at = next((p for x, y, p in spans[doc] if x <= line <= y), None)
            if at is None:
                continue
            k = (a, rel, b)
            if k not in seen:
                seen[k] = [self.db.execute('insert into facts(subject,relation,object,nature,auto) values(?,?,?,?,1)', (a, rel, b, '추측' if guess else '')).lastrowid, guess]
            elif seen[k][1] and not guess:
                seen[k][1] = False
                self.db.execute("update facts set nature='' where id=?", (seen[k][0],))
            proof.append((seen[k][0], at, text[doc][line].strip()[:300]))
        self.db.executemany('insert or ignore into evidence values(?,?,?,1)', proof)
        self.db.executemany('insert or ignore into names(shown,norm,thing,quiet) values(?,?,?,?)', names)
        self.db.executemany('insert into look_facts(rowid, grams) values(?,?)', ((v[0], T.grams(f'{self._word(a)} {r} {self._word(b)}')) for (a, r, b), v in seen.items()))
        gone = known - set(used.values())
        self.db.executemany('delete from mentions where thing=? and thing not in (select subject from facts) and thing not in (select object from facts where object is not null)', [(i,) for i in gone])
        self.sweep()

    def _word(self, t):
        if not hasattr(self, '_words'):
            self._words = {r['id']: r['name'] for r in self.q('select id, name from things')}
        return self._words.get(t) or self.one('select name from things where id=?', t)

    def _forget(self, passages):
        for p in passages:
            for t in ('evidence', 'mentions'):
                self.db.execute(f'delete from {t} where passage=?', (p,))
            self.db.execute('delete from look_passages where rowid=?', (p,))
            self.db.execute('delete from passages where id=?', (p,))
        if passages and not getattr(self, 'changed', False):      # with code changed, structure() sweeps when the new facts are in
            self.sweep()

    def sweep(self):
        """A fact lives as long as a passage says it, a name as long as something uses it."""
        for r in self.q('select id from facts where id not in (select fact from evidence)'):
            self._drop_fact(r['id'])
        self.db.execute('delete from things where id not in (select subject from facts) and id not in (select object from facts where object is not null) and id not in (select thing from mentions)')
        self.db.execute('delete from names where thing not in (select id from things)')

    def _drop_fact(self, fid):
        self.db.execute('delete from facts where id=?', (fid,))
        self.db.execute('delete from evidence where fact=?', (fid,))
        self.db.execute('delete from look_facts where rowid=?', (fid,))

    def remove(self, names):
        self._newer()
        out, unsure = [], []
        docs = self.q('select * from docs order by name')
        for n in names:
            hit = [d for d in docs if n in (d['name'], d['path'])] or [d for d in docs if Path(d['name']).name == n] or [d for d in docs if n in d['name']]
            if len(hit) != 1:
                unsure.append((n, [d['name'] for d in hit]))
                continue
            d = hit[0]
            docs.remove(d)
            self.changed = getattr(self, 'changed', False) or d['code'] == 1
            self._forget([r['id'] for r in self.q('select id from passages where doc=?', d['id'])])
            self.db.execute('delete from docs where id=?', (d['id'],))
            self.changed = getattr(self, 'changed', False) or d['code'] == 1
            out.append(d['name'])
        self.structure()
        self.db.commit()
        return out, unsure

    # ---- names

    def lookup(self, name):
        """Things that carry this name, the one it is the main name of first."""
        k = T.key(name)
        rows = self.q('select distinct t.* from names n join things t on t.id=n.thing where n.norm=?', k)
        return sorted(rows, key=lambda r: (T.key(r['name']) != k, r['id']))

    def thing(self, name, kind='', create=True):
        name = T.nfkc(name).strip(' "\'“”‘’*`')
        m = None if create else re.fullmatch(r'[tT](\d+)', name)       # in a document T1 is a terminal
        if create and (not name or name.lower() in ROLE or len(name) > 200):
            return None
        if m and self.one('select 1 from things where id=?', int(m.group(1))):
            return int(m.group(1))
        hits = self.lookup(name)
        if hits:
            main = [h for h in hits if T.key(h['name']) == T.key(name)]
            tid = next((h['id'] for h in hits if kind and h['kind'] == kind and h in (main or hits)), (main or hits)[0]['id'])
        elif create and name:
            tid = self.db.execute('insert into things(name) values(?)', (name,)).lastrowid
        else:
            return None
        if create:
            self.name(tid, name)
            if kind:
                votes = Counter(json.loads(self.one('select kinds from things where id=?', tid)))
                votes[kind] += 1
                self.db.execute('update things set kinds=?, kind=? where id=?', (json.dumps(votes, ensure_ascii=False), votes.most_common(1)[0][0], tid))
        return tid

    def name(self, tid, shown):
        shown = T.nfkc(shown).strip(' "\'“”‘’*`')
        if len(shown) >= 1 and shown.lower() not in ROLE and len(shown) <= 200:
            self.db.execute('insert or ignore into names(shown,norm,thing) values(?,?,?)', (shown, T.key(shown), tid))

    def merge(self, keep, others):
        for o in others:
            if o == keep:
                continue
            a, b = (self.q('select * from things where id=?', x)[0] for x in (keep, o))
            votes = Counter(json.loads(a['kinds'])) + Counter(json.loads(b['kinds']))
            self.db.execute('update things set kinds=?, kind=?, note=? where id=?', (json.dumps(votes, ensure_ascii=False), a['kind'] or b['kind'], a['note'] or b['note'], keep))
            self.db.execute('insert or ignore into names(shown, norm, thing, scanned, quiet) select shown, norm, ?, scanned, quiet from names where thing=?', (keep, o))
            self.db.execute('delete from names where thing=?', (o,))
            for r in self.q('select passage, n from mentions where thing=?', o):
                self.db.execute('insert into mentions values(?,?,?) on conflict do update set n=n+excluded.n', (keep, r['passage'], r['n']))
            self.db.execute('delete from mentions where thing=?', (o,))
            self.db.execute('update facts set subject=? where subject=?', (keep, o))
            self.db.execute('update facts set object=? where object=?', (keep, o))
            self.db.execute('delete from things where id=?', (o,))
        for r in self.q('select id from facts where subject=? and object=?', keep, keep):
            self._drop_fact(r['id'])
        self.fold(keep)

    def fold(self, tid=None):
        """Facts that became the same one after a merge keep all their sources."""
        groups = defaultdict(list)
        for f in self.q('select * from facts' + (' where subject=? or object=?' if tid else ''), *([tid, tid] if tid else [])):
            groups[(f['subject'], f['relation'], f['object'], T.same(f['value']), f['start'], f['until'], f['nature'])].append(f['id'])
        for ids in groups.values():
            for x in ids[1:]:
                self.db.execute('insert or ignore into evidence select ?, passage, quote, found from evidence where fact=?', (ids[0], x))
                self._drop_fact(x)
        for ids in groups.values():
            self._index(ids[0])

    def _index(self, fid):
        f = self.q('select f.*, s.name sname, o.name oname from facts f join things s on s.id=f.subject left join things o on o.id=f.object where f.id=?', fid)[0]
        quotes = ' '.join(r['quote'] for r in self.q('select quote from evidence where fact=? limit 3', fid))
        self.db.execute('delete from look_facts where rowid=?', (fid,))
        self.db.execute('insert into look_facts(rowid, grams) values(?,?)', (fid, T.grams(f"{f['sname']} {f['relation']} {f['oname'] or f['value']} {f['start']} {quotes}")))

    def link(self):
        """Finds every known name in every passage, also in passages nobody has read yet."""
        last = int(self.meta('linked') or 0)
        self.code_things = {r['id'] for r in self.q(f"select id from things where kind in ({','.join('?' * len(code.KINDS))})", *code.KINDS)}
        self.code_passages = {r['id'] for r in self.q('select p.id from passages p join docs d on d.id=p.doc where d.code=1')}
        # "Sam", another name of two people, says nothing about who is meant
        shared = {(r['norm'], r['thing']) for r in self.q('select n.norm, n.thing, t.name from names n join things t on t.id=n.thing where n.norm in (select norm from names group by norm having count(distinct thing) > 1)') if T.key(r['name']) != r['norm']}
        fresh = {(r['shown'], r['thing']) for r in self.q('select * from names where scanned=0 and quiet=0') if (r['norm'], r['thing']) not in shared}
        names = [(r['shown'], r['thing']) for r in self.q('select * from names where quiet=0') if (r['norm'], r['thing']) not in shared]
        top = self.one('select max(id) from passages') or 0
        if fresh:
            self._scan(self.q('select id, heading, text from passages where id<=?', last), fresh)
        if top > last:
            self._scan(self.q('select id, heading, text from passages where id>?', last), names)
        self.db.execute('update names set scanned=1')
        self.meta('linked', str(top))

    def _scan(self, passages, names):
        known = Finder([(n, t) for n, t in names if t not in self.code_things])
        everything = Finder(names)
        rows = []
        for p in passages:                                        # what code says about code is known already
            finder = known if p['id'] in self.code_passages else everything
            if finder.by:
                rows += [(tid, p['id'], n) for tid, n in Counter(t for _, t in finder(p['heading'] + '\n' + p['text'])).items()]
        self.db.executemany('insert into mentions values(?,?,?) on conflict do update set n=max(n, excluded.n)', rows)

    # ---- reading

    def batches(self, count=1, about='', docs=(), size=8000):
        """Groups of neighbouring unread passages, about 8,000 tokens each."""
        rows = self.q('select p.*, d.name doc_name, d.date doc_date from passages p join docs d on d.id=p.doc where p.state=0 order by d.name, p.ord')
        if docs:                                                     # in the order they were asked for
            rows = sorted((r for r in rows if any(x in r['doc_name'] for x in docs)), key=lambda r: next(i for i, x in enumerate(docs) if x in r['doc_name']))
        if about:
            rank = {r['rowid']: i for i, r in enumerate(self.q('select rowid from look_passages where look_passages match ? order by rank limit 2000', T.match(about)))} if T.match(about) else {}
            near, rows, w = sorted((r for r in rows if r['id'] in rank), key=lambda r: rank[r['id']]), [], 0
            for r in near:
                w += T.weight(r['text'])
                if rows and w > size * count:
                    break
                rows.append(r)
            rows.sort(key=lambda r: (r['doc'], r['ord']))
        return self.hand_out(rows, count, size)

    def hand_out(self, rows, count=10 ** 6, size=8000, fresh=True):
        out, buf, w = [], [], 0
        for r in rows:
            n = T.weight(r['text'])
            if buf and w + n > size:
                out.append(buf)
                buf, w = [], 0
                if len(out) == count and sum(T.weight(x['text']) for x in rows[rows.index(r):]) >= size / 4:
                    break
            buf.append(r)
            w += n
        if buf and out and w < size / 4 and len(out) <= count:
            out[-1] += buf                                          # a crumb goes with the last one
        elif buf and len(out) < count:
            out.append(buf)
        made = []
        folder = self.dir / 'read'
        folder.mkdir(exist_ok=True)
        for b in out:
            i = int(self.meta('batch') or 0) + 1
            self.meta('batch', str(i))
            if fresh:
                self.db.executemany('update passages set state=1, batch=? where id=?', [(i, r['id']) for r in b])
            f = folder / f'{i:04}.md'
            f.write_text(self.sheet(b, i))
            made.append((i, f, b))
        self.db.commit()
        return made

    def sample(self, size=8000):
        """Openings of documents spread over the whole pile, folder by folder, to plan with."""
        firsts = self.q('select p.*, d.name doc_name, d.date doc_date from passages p join docs d on d.id=p.doc group by p.doc having p.ord=min(p.ord) order by d.name')
        folders = defaultdict(list)
        for r in firsts:
            folders[(str(Path(r['doc_name']).parent), Path(r['doc_name']).suffix)].append(r)
        queues = [[v[i] for i in dict.fromkeys(int(k * len(v) / 12) for k in range(12))] for v in folders.values()]
        out, w = [], 0
        while any(queues):
            for q in queues:
                if q:
                    r = q.pop(0)
                    n = T.weight(r['text'])
                    if w + n <= size or not out:
                        out.append(r)
                        w += n
        return sorted(out, key=lambda r: r['doc_name'])

    def sheet(self, rows, i):
        ids = [r['id'] for r in rows]
        known = self.q(f"select t.id, t.name, t.kind, group_concat(distinct n.shown) shown from things t join names n on n.thing=t.id where t.id in (select thing from mentions where passage in ({','.join('?' * len(ids))})) group by t.id order by t.kind, t.name limit 150", *ids)
        lines = [f'# 읽기 묶음 {i:04}', '', f'적을 파일: {self.dir.resolve()}/read/{i:04}.facts', '', HOW, '']
        plan = self.meta('plan')
        if plan:
            lines += ['# 이 그래프에서 뽑을 것', plan.strip(), '']
        if known:
            lines += ['# 이미 아는 이름 (같은 것이면 이 이름 그대로)', *(f"- {k['name']}" + (f" ({k['kind']})" if k['kind'] else '') + (' = ' + ', '.join(x for x in k['shown'].split(',') if x != k['name']) if k['shown'] != k['name'] else '') for k in known), '']
        lines += ['# 원문', '']
        doc = None
        for r in rows:
            if r['doc'] != doc:
                doc = r['doc']
                lines += [f"# 문서: {r['doc_name']}" + (f" · {r['doc_date']}" if r['doc_date'] else ''), '']
            where = ' · '.join(x for x in (r['place'], r['heading']) if x)
            lines += [f"## p{r['id']}" + (f' · {where}' if where else ''), r['text'], '']
        return '\n'.join(lines)

    def learn(self, texts):
        """Lines of `+ 이름 | 종류 | 다른 이름 | 설명` and `주어 | 관계 | 대상 | 때 | 근거 | 성격` under `## p12` headings."""
        self._newer()
        log = Counter()
        odd, unfound, touched, new = [], [], set(), []
        current = None
        self.passage_cache = {}
        said = []                                                  # (thing, another name the document gives it)
        for source, body in texts:
            pending = []
            for raw in body.splitlines():
                line = raw.strip().strip('`').strip()
                m = re.match(r'#{1,6}\s*p\s*(\d+)\b', line) or re.fullmatch(r'\[?p(\d+)\]?:?', line)
                if m:
                    current = int(m.group(1))
                    if self.one('select 1 from passages where id=?', current):
                        touched.add(current)
                    else:
                        odd.append(f'{source}: p{current} 문단이 없습니다')
                        current = None
                    continue
                if not line or line.startswith(('#', '//', '|--', '```')) or line in ('-', '없음'):
                    continue
                pending.append((current, line))
            for wanted in ('+', ''):                               # names first: facts then find them whatever the order
                for at, line in pending:
                    if line.startswith('+') != bool(wanted):
                        continue
                    cells = [c.strip() for c in line.lstrip('+-• ').strip().strip('|').split('|')]
                    if at is None:
                        odd.append(f'{source}: 문단 번호(## p12) 없이 적힌 줄: {line[:80]}')
                    elif wanted:
                        cells += [''] * (4 - len(cells))
                        fresh = not self.lookup(cells[0])
                        tid = self.thing(cells[0], cells[1])
                        if tid is None:
                            odd.append(f'{source}: 이름으로 쓸 수 없음: {line[:80]}')
                            continue
                        log['이름'] += fresh
                        for alias in re.split(r'[,;、]', cells[2]):
                            if alias.strip():
                                self.name(tid, alias)
                                said.append((tid, alias))
                        if cells[3] and not self.one('select note from things where id=?', tid):
                            self.db.execute('update things set note=? where id=?', (cells[3], tid))
                    elif len(cells) < 3 or not cells[0] or not cells[1] or not cells[2]:
                        odd.append(f'{source}: {line[:100]}')
                    else:
                        fid, found, fresh = self.fact(at, cells + [''] * (6 - len(cells)), source, odd)
                        log['사실'] += fresh
                        log['되풀이된 사실'] += not fresh
                        if fid and not found:
                            unfound.append(fid)
                        new.append(fid)
        self.db.executemany('update passages set state=2 where id=?', [(p,) for p in touched])
        joined = self._join(said)
        self._kinds()
        self.link()
        alive = {r['id'] for r in self.q('select id from facts')}
        for f in alive & set(new):
            self._index(f)
        self.db.commit()
        log['읽은 문단'] = len(touched)
        return log, odd, [f for f in dict.fromkeys(unfound) if f in alive], self.thin(touched), joined

    def _kinds(self):
        """A name without a kind gets the one its neighbours in the same place of the same relation have."""
        place, open_ = defaultdict(Counter), defaultdict(Counter)
        for r in self.q('select f.relation, s.id s, s.kind sk, o.id o, o.kind ok from facts f join things s on s.id=f.subject left join things o on o.id=f.object'):
            for side, t, k in (('s', r['s'], r['sk']), ('o', r['o'], r['ok'])):
                if t and k:
                    place[(r['relation'], side)][k] += 1
                elif t:
                    open_[t][(r['relation'], side)] += 1
        for t, where in open_.items():
            votes = sum((place[w] for w in where), Counter()).most_common(1)
            if votes and votes[0][1] >= 3 and votes[0][1] >= 0.8 * sum(sum(place[w].values()) for w in where):
                self.db.execute('update things set kind=? where id=?', (votes[0][0], t))

    def _join(self, said):
        """'한빛물류(Hanbit Logistics)' in one document and 'Hanbit Logistics' alone in another are one company.
        Only when exactly one thing claims the name; people and short names are left to `review`."""
        out, moved = [], {}
        for tid, alias in said:
            while tid in moved:
                tid = moved[tid]
            k = T.key(alias)
            rows = self.lookup(alias)
            other = [r for r in rows if r['id'] != tid]
            me = next((r for r in rows if r['id'] == tid), None)
            if not me or len(other) != 1 or T.key(other[0]['name']) != k or len(k) < 4 or T.key(me['name']) == k:
                continue
            o = other[0]
            if '사람' in (me['kind'], o['kind']) or 'person' in (me['kind'].lower(), o['kind'].lower()) or (me['kind'] and o['kind'] and me['kind'] != o['kind']):
                continue
            self.merge(tid, [o['id']])
            moved[o['id']] = tid
            out.append((me['name'], o['name']))
        return out

    def fact(self, passage, cells, source, odd):
        subject, relation, obj, when, quote, nature = cells[:6]
        if len(cells) > 6:                                          # the quote itself had a bar in it
            quote, nature = ' | '.join(x for x in cells[4:-1] if x), cells[-1]
        role = [x for x in (subject, obj) if T.nfkc(x).lower() in ROLE]
        if role:
            odd.append(f'{source}: "{role[0]}" 대신 실제 이름으로 적으세요: {subject} | {relation} | {obj}'[:140])
            return None, True, False
        n = nature.strip('() ').lower()
        if n not in NATURES:
            quote, nature = quote or nature, ''
        else:
            nature = NATURES[n]
        s = self.thing(subject)
        value, o, num = '', None, None
        if obj.startswith('='):
            value = obj.lstrip('= ').strip()
            num = T.number(value) if not T.date(value) else None
        else:
            o = self.thing(obj)
        start, until = T.period(when)
        if s is None or (o is None and not value) or s == o:
            odd.append(f'{source}: {subject} | {relation} | {obj}'[:120])
            return None, True, False
        relation = re.sub(r'\s+', ' ', relation).strip(' <>-→')
        said = [r for r in self.q('select * from facts where subject=? and relation=? and object is ? and nature=?', s, relation, o, nature) if o or T.same(r['value']) == T.same(value)]
        row = [r for r in said if (r['start'], r['until']) == (start, until)] or [r for r in said if not start or not r['start']]
        if row:
            fid = row[0]['id']
            if start and not row[0]['start']:                       # now with its date
                self.db.execute('update facts set start=?, until=? where id=?', (start, until, fid))
        else:
            fid = self.db.execute('insert into facts(subject,relation,object,value,number,start,until,nature) values(?,?,?,?,?,?,?,?)', (s, relation, o, value, num, start, until, nature)).lastrowid
        sentence, found = self.locate(passage, quote, s, o, value)
        if not found and len(T.squash(quote)) >= 8:                  # a wrong passage number: the words stand somewhere else
            for r in self.q('select rowid id from look_passages where look_passages match ? order by rank limit 5', T.match(quote) or '"-"'):
                if T.squash(quote) in T.squash(self.one('select text from passages where id=?', r['id'])):
                    passage = r['id']
                    sentence, found = self.locate(passage, quote, s, o, value)
                    break
        self.db.execute('insert into evidence values(?,?,?,?) on conflict do update set quote=excluded.quote, found=max(found, excluded.found)', (fid, passage, sentence, int(found)))
        return fid, found, not row

    def locate(self, passage, quote, s, o, value):
        """The sentence of the passage that says it, in the passage's own words."""
        if passage not in self.passage_cache:
            t = self.one('select text from passages where id=?', passage)
            self.passage_cache[passage] = [(x, T.squash(x)) for x in T.sentences(t)]
        lines = self.passage_cache[passage]
        q = T.squash(re.sub(r'(\.{3}|…).*', '', quote)) or T.squash(quote)
        if q:
            whole = ''.join(b for _, b in lines)
            hits = [(a, b) for a, b in lines if q in b or (len(b) > 12 and b in q)]
            if hits:
                mine = [T.squash(r['shown']) for r in self.q('select shown from names where thing=?', s)]
                its = [T.squash(value)] if value else [T.squash(r['shown']) for r in self.q('select shown from names where thing=?', o)]
                has = lambda b, ns: any(len(n) > 1 and n in b for n in ns)
                if any(has(b, mine) for _, b in hits):
                    return next(a for a, b in hits if has(b, mine))[:300], True
                both = next((a for a, b in lines if has(b, mine) and has(b, its)), None)
                if both:                                            # the quote stands in another row: the row with both names is meant
                    return both[:300], True
                row = ' · ' in hits[0][0] and ': ' in hits[0][0]
                return hits[0][0][:300], not (row and any(has(b, mine) for _, b in lines))
            if q in whole:                                          # runs over two sentences
                at, k = whole.index(q), 0
                for i, (a, b) in enumerate(lines):
                    k += len(b)
                    if k > at:
                        return ' '.join(x for x, _ in lines[i:i + 2])[:300], True
        want = set(T.grams(quote).split())
        names = [T.squash(r['shown']) for t in (s, o) if t for r in self.q('select shown from names where thing=?', t)]
        target = {T.squash(r['shown']) for r in self.q('select shown from names where thing=?', o)} if o else {T.squash(value)}
        num = T.number(value) if value else None
        best, score = None, 0.0
        for a, b in lines:
            have = set(T.grams(a).split())
            hit = len(want & have) / len(want) if want else 0
            there = any(len(n) > 1 and n in b for n in target) or (num is not None and T.number(re.sub(r'^\D*?(?=\d)', '', a)) == num)
            if not want:                                            # no quote given: the sentence with the answer in it
                hit = 0.7 * there + 0.2 * any(len(n) > 1 and n in b for n in names if n not in target)
            if hit > score:
                best, score = a, hit
        return (best[:300], score >= 0.6) if best and score >= 0.4 else ((quote or '')[:300], False)

    def thin(self, passages):
        """Passages that were read but gave little although names, dates or amounts stand in them: worth a second look."""
        out = []
        for p in passages:
            r = self.q('select text from passages where id=?', p)[0]
            facts = self.one('select count(*) from evidence where passage=?', p)
            clues = (self.one('select count(*) from mentions where passage=?', p) or 0) + len(re.findall(r'\d+\s*(?:월|일|원|만|억|%|명|건|개월)|[$€£]\d', r['text']))
            if clues >= 4 and facts <= clues / 8 and T.weight(r['text']) > 150:
                out.append((clues / (facts + 1), p, facts))
        return [(p, f) for _, p, f in sorted(out, reverse=True)[:12]]

    def backup(self):
        self.db.commit()
        copy = sqlite3.connect(self.dir / 'graph.before.db')
        self.db.backup(copy)
        copy.close()

    def undo(self):
        old = self.dir / 'graph.before.db'
        if not old.is_file():
            raise SystemExit('되돌릴 것이 없습니다')
        self.db.close()
        for x in ('-wal', '-shm', '-journal'):
            Path(str(self.file) + x).unlink(missing_ok=True)
        shutil.copy2(old, self.file)
        self.__init__(self.dir)

    def fix(self, body):
        """남길 이름 <= 다른 이름, 또 다른 이름 / 관계: 옛 말, 옛 말 => 새 말 / 이름: 옛 이름 => 새 이름 / 종류: 이름 => 종류 / 성격: f12 => 사실 / 별명 빼기: 별명 @ 이름 / f12, f13 @ 이름 => 새 이름 / 지우기: f12, f13"""
        self.backup()
        done, odd = Counter(), []
        for raw in body.splitlines():
            line = raw.strip().lstrip('-• ').strip()
            if not line or line.startswith(('#', '//', '```')):
                continue
            head, _, rest = line.partition(':')
            old, arrow, new = (x.strip() for x in (rest if _ else line).partition('=>'))
            split = [x.strip() for x in old.split(',') if x.strip()]
            if '<=' in line:
                keep, _, others = line.partition('<=')
                k = self.thing(keep, create=False)
                ids = [self.thing(x, create=False) for x in self._names(others)]
                missing = [x for x, i in zip(self._names(others), ids) if i is None]
                if k is None and any(ids):                           # a better name that was not there yet
                    k = next(i for i in ids if i)
                    self.db.execute('update things set name=? where id=?', (T.nfkc(keep), k))
                    self.name(k, keep)
                if k is None:
                    odd.append(line)
                    continue
                for x in missing:
                    self.name(k, x)
                self.merge(k, [i for i in dict.fromkeys(ids) if i])
                done['합친 이름'] += len([i for i in ids if i and i != k])
            elif head.strip() in ('관계', 'relation') and arrow:
                for x in split:
                    done['고친 관계'] += self.db.execute('update facts set relation=? where relation=?', (new, x)).rowcount
                self.fold()
            elif head.strip() in ('이름', 'name') and arrow:
                t = self.thing(old, create=False)
                if t is None:
                    odd.append(line)
                    continue
                self.db.execute('update things set name=? where id=?', (T.nfkc(new), t))
                self.name(t, new)
                done['바꾼 이름'] += 1
            elif head.strip() in ('종류', 'kind') and arrow:
                for x in split:
                    t = self.thing(x, create=False)
                    if t is None:
                        odd.append(f'{x}: 없는 이름')
                        continue
                    self.db.execute('update things set kind=?, kinds=? where id=?', (new, json.dumps({new: 99}, ensure_ascii=False), t))
                    done['바꾼 종류'] += 1
            elif head.strip() in ('성격', 'nature') and arrow and new.lower() in NATURES:
                for x in re.findall(r'\bf(\d+)', old):
                    done['고친 성격'] += self.db.execute('update facts set nature=? where id=?', (NATURES[new.lower()], int(x))).rowcount
                self.fold()
            elif head.strip() in ('별명 빼기', 'not a name') and '@' in rest:
                shown, _, who = (x.strip() for x in rest.partition('@'))
                t = self.thing(who, create=False)
                done['뺀 별명'] += self.db.execute('delete from names where thing=? and norm=?', (t, T.key(shown))).rowcount if t else 0
                if not t:
                    odd.append(line)
            elif head.strip() in ('지우기', 'delete'):
                for x in re.findall(r'\bf(\d+)', rest):
                    for f in self.q('select s.id s, f.relation, o.id o from facts f join things s on s.id=f.subject join things o on o.id=f.object where f.id=? and f.auto=1', int(x)):
                        full = lambda t: [r['shown'] for r in self.q('select shown from names where thing=?', t)]
                        self.db.executemany('insert or ignore into dropped values(?,?,?)', [(a, f['relation'], b) for a in full(f['s']) for b in full(f['o'])])
                    self._drop_fact(int(x))
                    done['지운 사실'] += 1
                self.sweep()
            elif '@' in line and '=>' in line:                       # two people behind one name
                ids, _, names = line.partition('@')
                a, _, b = (x.strip() for x in names.partition('=>'))
                t = self.thing(a, create=False)
                if t is None:
                    odd.append(line)
                    continue
                other = next((h['id'] for h in self.lookup(b) if h['name'] == T.nfkc(b)), None) or self.db.execute('insert into things(name, kind, kinds) select ?, kind, kinds from things where id=?', (T.nfkc(b), t)).lastrowid
                self.name(other, b)
                for x in re.findall(r'\bf(\d+)', ids):
                    self.db.execute('update facts set subject=? where id=? and subject=?', (other, int(x), t))
                    self.db.execute('update facts set object=? where id=? and object=?', (other, int(x), t))
                    for r in self.q('select passage from evidence where fact=?', int(x)):
                        self.db.execute('insert or ignore into mentions values(?,?,1)', (other, r['passage']))
                    done['나눈 사실'] += 1
                self.fold(other)
            else:
                odd.append(line)
        self.link()
        self.db.commit()
        return done, odd

    def _names(self, s):
        """Splits at commas, but keeps 'Hanbit Co., Ltd.' whole when it is a known name."""
        out, parts_ = [], [x.strip() for x in s.split(',')]
        while parts_:
            for n in range(min(3, len(parts_)), 0, -1):
                cand = ', '.join(parts_[:n])
                if n == 1 or self.q('select 1 from names where shown=?', T.nfkc(cand)):
                    out.append(cand)
                    parts_ = parts_[n:]
                    break
        return [x for x in out if x]


class Finder:
    """Known names in a text, longest first, at the start of a word; Korean endings may follow."""
    start = re.compile(rf'(?<![{T.CJK}])[{T.CJK}]|(?<![a-zA-Z0-9À-ɏ])[a-zA-Z0-9À-ɏ]')

    def __init__(self, names):
        self.by = defaultdict(list)
        for shown, tid in names:
            s = re.sub(r'^\W+', '', shown.lower())
            if len(s) < 2 or s in ROLE or s.replace('.', '').isdigit():
                continue
            # "Page" is Larry Page, "page" is not: one capitalised word is looked for with its capital
            self.by[s[:4]].append((s, tid, shown[:1].isupper() and shown[:1].isascii() and ' ' not in shown.strip()))
        for v in self.by.values():
            v.sort(key=lambda x: -len(x[0]))

    def __call__(self, text):
        raw = T.nfkc(text)
        s = raw.lower()
        exact = len(raw) == len(s)
        end = 0
        for m in self.start.finditer(s):
            i = m.start()
            if i < end:
                continue
            size = 0
            for name, tid, capital in (x for n in (4, 3, 2) for x in self.by.get(s[i:i + n], ())):
                if len(name) < size:
                    break
                if capital and exact and raw[i].islower():
                    continue
                j = i + len(name)
                if s.startswith(name, i) and not (name[-1].isascii() and name[-1].isalnum() and s[j:j + 1].isascii() and s[j:j + 1].isalnum()):
                    size, end = len(name), j
                    yield s[i:j], tid
