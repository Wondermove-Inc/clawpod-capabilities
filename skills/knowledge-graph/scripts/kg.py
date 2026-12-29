#!/usr/bin/env python3
"""Knowledge graph over a pile of documents. `kg.py` alone prints the commands. Python standard library only."""
import argparse
import csv
import os
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kglib import search as S, text as T, view  # noqa: E402
from kglib.store import Graph  # noqa: E402

HOME = Path(os.environ.get('KG_HOME') or ('/workspace/knowledge' if Path('/workspace').is_dir() else 'knowledge'))


def folder(name):
    p = Path(name)
    return p if p.is_absolute() or (p / 'graph.db').is_file() else HOME / name


def body(path):
    return sys.stdin.read() if path == '-' else Path(path).read_text(encoding='utf-8')


def count(log):
    return ', '.join(f'{k} {v:,}' for k, v in log.items() if v) or '바뀐 것 없음'


def source(g, passage):
    r = g.q('select d.name, d.date, p.place, p.heading from passages p join docs d on d.id=p.doc where p.id=?', passage)[0]
    return ' · '.join(x for x in (r['name'], r['place'] or r['heading'].split(' > ')[-1]) if x) + f' [p{passage}]'


def line(net, f, quote=True, more=2):
    x = net.facts[f]
    g = net.g
    when = x['start'] + (f"~{x['until']}" if x['until'] else '')
    out = f"f{f} {net.name(x['subject'])} — {x['relation']} → {net.name(x['object']) if x['object'] else x['value']}"
    out += f' · {when}' if when else ''
    out += f" · ({x['nature']})" if x['nature'] else ''
    said = g.q('select e.*, d.date from evidence e join passages p on p.id=e.passage join docs d on d.id=p.doc where fact=? order by found desc, d.date, passage', f)
    if said and quote:
        out += f"\n     「{said[0]['quote']}」" + ('' if said[0]['found'] else ' ← 이 문장을 원문에서 못 찾음') + f" {source(g, said[0]['passage'])}"
        if len(said) > 1:
            out += ' / 같은 내용: ' + ', '.join(source(g, r['passage']) for r in said[1:1 + more]) + (f' 외 {len(said) - 1 - more}곳' if len(said) > 1 + more else '')
    elif said:
        out += f" · {source(g, said[0]['passage'])}" + (f' 외 {len(said) - 1}곳' if len(said) > 1 else '')
    return out


def root(g):
    """The folder every document name starts with, left out of long lists."""
    if not hasattr(g, 'root'):
        tops = {r['name'].split('/')[0] for r in g.q('select name from docs')}
        g.root = tops.pop() + '/' if len(tops) == 1 else ''
    return g.root


def short(g, name):
    top = root(g)
    return re.sub(r'(^|\()' + re.escape(top), r'\1', name) if top else name


def brief(net, f):
    """One short line, for lists."""
    x = net.facts[f]
    when = x['start'] + (f"~{x['until']}" if x['until'] else '')
    where = net.g.q('select d.name, e.passage from evidence e join passages p on p.id=e.passage join docs d on d.id=p.doc where fact=? order by found desc, passage limit 1', f)
    cut = lambda n: short(net.g, n)
    return f"{cut(net.name(x['subject']))} — {x['relation']} → {cut(net.name(x['object'])) if x['object'] else x['value']}" + (f' · {when}' if when else '') + (f" · ({x['nature']})" if x['nature'] else '') + (f" [{Path(where[0]['name']).stem[:28]} p{where[0]['passage']}]" if where else '')


def head(net, t):
    x = net.things[t]
    also = [r['shown'] for r in net.g.q('select shown from names where thing=? and shown<>?', t, x['name'])]
    return f"{x['name']}" + (f" ({x['kind']})" if x['kind'] else '') + (f" = {', '.join(also[:8])}" if also else '') + (f" — {x['note']}" if x['note'] else '')


def pick(g, name):
    t = g.thing(name, create=False)
    if t is None and root(g):                                    # as the short lists print it: without the top folder
        t = g.thing(re.sub(r'\((?=[^()]*/)', '(' + root(g), name) if '(' in name else root(g) + name, create=False)
    if t is None:
        near = S.named(g, name) or {r['thing']: 1 for r in g.q('select distinct thing from names where norm like ? limit 8', f'%{T.key(name)}%')}
        raise SystemExit(f'"{name}" 이름이 없습니다.' + (' 비슷한 이름: ' + ', '.join(g.one('select name from things where id=?', x) for x in list(near)[:8]) if near else ' `find`로 찾아보세요.'))
    same = [h for h in g.lookup(name) if h['id'] != t]
    if same:
        print(f"참고: 같은 이름이 더 있습니다: {', '.join(h['name'] + ' T' + str(h['id']) for h in same)}")
    return t


def left(g):
    n = {r['state']: (r['n'], r['w'] or 0) for r in g.q('select state, count(*) n, sum(length(text)) w from passages group by state')}
    total = sum(v[0] for v in n.values())
    done = n.get(2, (0, 0))[0]
    return total, done, n.get(1, (0, 0))[0], sum(v[1] for k, v in n.items() if k != 2)


def progress(g):
    total, done, out, chars = left(g)
    s = f'읽은 문단 {done:,}/{total:,}' + (f', 나눠 준 문단 {out:,}' if out else '')
    if total - done:
        tokens = sum(T.weight(r['text']) for r in g.q('select text from passages where state<2'))
        s += f', 남은 분량 약 {tokens:,}토큰 = 묶음 약 {max(1, round(tokens / 7300)):,}개'
    return s


def c_list(a):
    found = sorted(HOME.glob('*/graph.db')) if HOME.is_dir() else []
    for f in found:
        g = Graph(f.parent)
        print(f"{f.parent.name}: 문서 {g.one('select count(*) from docs'):,}, 이름 {g.one('select count(*) from things'):,}, 사실 {g.one('select count(*) from facts'):,}, {progress(g)}")
        if g.meta('about'):
            print('   ' + g.meta('about'))
    if not found:
        print(f'아직 없습니다 ({HOME}). 새로 만들기: kg.py add 이름 자료폴더')


def c_add(a):
    g = Graph(folder(a.graph), create=True)
    if a.about:
        g.meta('about', a.about)
    log, failed, notes, gone = g.add(a.sources)
    print(f"{g.dir}: {count(log)}")
    why_ = defaultdict(list)
    for name, why in failed:
        why_[why].append(name)
    for why, names in sorted(why_.items(), key=lambda x: len(x[1]))[:30]:
        print(f"  못 읽음 {len(names)}개 — {why}: " + ', '.join(names[:6]) + (' …' if len(names) > 6 else ''))
    for name, why in notes[:20]:
        print(f'  참고 {name}: {why}')
    if len(notes) > 20:
        print(f'  … 참고 외 {len(notes) - 20}개')
    if gone:
        print(f"  폴더에서 사라진 문서 {len(gone)}개 (빼려면 remove): {', '.join(gone[:10])}")
    print(progress(g) + '\n원문 검색은 지금부터 됩니다.')


def c_remove(a):
    out, unsure = Graph(folder(a.graph)).remove(a.documents)
    print('뺀 문서: ' + (', '.join(out) or '없음'))
    for n, hits in unsure:
        print(f'  "{n}": ' + (f'문서가 {len(hits)}개라 빼지 않았습니다. 온전한 이름으로: ' + ', '.join(hits[:20]) if hits else '그런 문서가 없습니다'))


def c_plan(a):
    g = Graph(folder(a.graph))
    if a.file:
        g.plan(body(a.file))
    print(g.meta('plan') or '아직 정하지 않았습니다. references/plan.md를 보고 적어 `kg.py plan 이름 파일`')


def c_read(a):
    g = Graph(folder(a.graph))
    if a.again:
        g.db.execute('update passages set state=0 where state=1')
    if a.sample:
        for r in g.sample():
            where = ' · '.join(x for x in (r['place'], r['heading']) if x)
            print(f"# 문서: {r['doc_name']}" + (f" · {r['doc_date']}" if r['doc_date'] else '') + (f' · {where}' if where else '') + f"\n{r['text']}\n")
        print('계획을 세우기 위한 견본입니다. 읽은 것으로 치지 않습니다. ' + progress(g))
        return
    if a.passages:
        ids = [int(x) for x in re.findall(r'\d+', ' '.join(a.passages))]
        rows = g.q(f"select p.*, d.name doc_name, d.date doc_date from passages p join docs d on d.id=p.doc where p.id in ({','.join(map(str, ids)) or 0}) order by p.doc, p.ord")
        made = g.hand_out(rows, fresh=False)
    else:
        made = g.batches(a.batches, a.about or '', a.docs)
    if not made or not made[0][2]:
        print('읽을 문단이 없습니다. ' + progress(g))
        return
    if len(made) == 1 and not a.quiet:
        print(made[0][1].read_text())
    for i, f, rows in made[:60]:
        print(f"묶음 {f.resolve()} · 문단 {len(rows)}개 · 약 {sum(T.weight(r['text']) for r in rows):,}토큰")
        if len(made) <= 12:
            names = list(dict.fromkeys(Path(r['doc_name']).stem for r in rows))
            print('    ' + ', '.join(names[:12]) + (f' 외 {len(names) - 12}개' if len(names) > 12 else ''))
    print(progress(g))


def c_learn(a):
    g = Graph(folder(a.graph))
    files = [Path(f) for f in a.files] if a.files else sorted((g.dir / 'read').glob('*.facts'))
    if not files:
        print('새로 넣을 .facts 파일이 없습니다. ' + progress(g))
        return
    log, odd, unfound, thin, joined = g.learn([(f.name, body(str(f))) for f in files])
    if not a.files:
        for f in files:
            f.replace(f.with_suffix('.done'))
    print(f"파일 {len(files)}개: {count(log)}. 전체 이름 {g.one('select count(*) from things'):,}, 사실 {g.one('select count(*) from facts'):,}")
    if joined:
        print(f"  자료가 같은 것이라고 밝혀 합친 이름 {len(joined)}개: " + ', '.join(f'{a} = {b}' for a, b in joined[:40]))
    for x in odd[:25]:
        print('  넣지 못한 줄: ' + x)
    if len(odd) > 25:
        print(f'  … 외 {len(odd) - 25}줄')
    bare = g.q("select name from things where kind='' and id in (select subject from facts union select object from facts) order by id desc")
    if bare:
        print(f'  종류 없는 이름 {len(bare)}개 (`+ 이름 | 종류` 줄이 없었음, fix의 `종류:`로): ' + ', '.join(r['name'] for r in bare[:25]))
    if unfound:
        net = S.Net(g)
        print(f'  근거 문장을 원문에서 못 찾은 사실 {len(unfound)}개 (잘못 읽었으면 지우고 다시 적기):')
        for f in unfound[:12]:
            print('    ' + line(net, f, quote=False))
    if thin:
        print('  이름이나 숫자가 많은데 사실이 적은 문단 (다시 볼 것): ' + ', '.join(f'p{p}' for p, _ in thin) + f'\n    → kg.py read {a.graph} --passages ' + ' '.join(f'p{p}' for p, _ in thin))
    print(progress(g))


def c_review(a):
    g = Graph(folder(a.graph))
    net = S.Net(g)
    pairs = S.twins(net)
    if pairs:
        print(f'## 같은 것일 수 있는 이름 {len(pairs)}쌍' + (f' 가운데 {a.limit}쌍 (--limit)' if len(pairs) > a.limit else '') + f' — 같으면 `남길 이름 <= 다른 이름`')
        for s, x, y, why in pairs[:a.limit]:
            u, v = sorted((x, y), key=lambda t: -len(net.of[t]))
            print(f"- {head(net, u)} [{len(net.of[u])}] ~ {head(net, v)} [{len(net.of[v])}] · {why}")
        print()
    rel = Counter(x['relation'] for x in net.facts.values())
    print(f'## 관계 이름 {len(rel)}가지 — 같은 뜻이면 `관계: 옛 말, 옛 말 => 남길 말`')
    print(', '.join(f'{r} {n}' for r, n in rel.most_common(150)) + '\n')
    kinds = defaultdict(list)
    for t, x in net.things.items():
        kinds[x['kind'] or '(종류 없음)'].append(t)
    print(f'## 이름 {len(net.things):,}개 — 글자는 달라도 같은 것이 있는지 읽어 보기 (예: Wondermove와 원더무브)')
    for k, ts in sorted(kinds.items(), key=lambda x: -len(x[1])):
        ts.sort(key=lambda t: -len(net.of[t]))
        print(f'### {k} {len(ts)}\n' + ', '.join(f"{net.name(t)}" for t in ts[:a.names]) + (f' … 외 {len(ts) - a.names}개 (--names {len(ts)})' if len(ts) > a.names else ''))
    single = g.single()
    c = S.clashes(net, single)
    if c:
        print(f'\n## 답이 여럿인 것 {len(c)}개 — 바뀐 것인지, 자료끼리 어긋난 것인지')
        for same, s, r, fs in c[:a.limit]:
            print(f"- {'어긋남?' if same else '바뀜'} {net.name(s)} — {r}:")
            for f in fs[:6]:
                print('    ' + line(net, f, quote=False))
    now = {(r['subject'], r['relation']): r['object'] for r in g.q('select subject, relation, object from now')}
    open_ = [f for f, x in net.facts.items() if x['nature'] in ('계획', '주장', '추측') and x['relation'] in single and now.get((net.name(x['subject']), x['relation'])) != (net.name(x['object']) if x['object'] else x['value'])]
    if open_:
        print(f'\n## 확정된 답과 다른 계획·주장·추측 {len(open_)}개 — 원문을 보고 확정된 것이면 `성격: f12, f13 => 사실`')
        for f in open_[:a.limit]:
            x = net.facts[f]
            print('- ' + line(net, f, quote=False) + f" ← 지금: {now.get((net.name(x['subject']), x['relation']), '없음')}")
    lost = g.q('select distinct fact from evidence where found=0 and fact not in (select fact from evidence where found=1)')
    if lost:
        print(f'\n## 근거 문장을 못 찾은 사실 {len(lost)}개')
        for r in lost[:a.limit]:
            print('- ' + line(net, r['fact'], quote=False))
    print('\n' + progress(g))


def c_fix(a):
    g = Graph(folder(a.graph))
    done, odd = g.fix(body(a.file))
    print(count(done) + f". 이름 {g.one('select count(*) from things'):,}, 사실 {g.one('select count(*) from facts'):,}. 되돌리기: kg.py undo {a.graph}")
    for x in odd:
        print('  알아듣지 못한 줄: ' + x)


def c_undo(a):
    Graph(folder(a.graph)).undo()
    print('마지막 fix 전으로 돌렸습니다')


def c_find(a):
    g = Graph(folder(a.graph))
    net, things, facts, passages, docs = S.find(g, a.words, a.facts, a.passages)
    if not things and not passages:
        print('찾은 것이 없습니다. 다른 말, 영어, 줄임말로 다시 찾아보세요.')
        return
    print('## 이름\n' + '\n'.join(f'- {head(net, t)} [사실 {len(net.of[t])}]' for t in things[:10]))
    if facts:
        print('\n## 사실')
        for f in facts:
            print('- ' + (line(net, f) if a.quotes else brief(net, f)))
    best = docs.most_common(1)[0][1] if docs else 0
    rank = [(d, n) for d, n in docs.most_common(20) if n >= best * 0.18]
    if rank:
        print('\n## 읽을 문서 — 답은 여기서: `open`에 이름의 일부를 주어 통째로')
        total = 0
        for d, n in rank:
            r = g.q('select d.name, d.date, sum(p.state=2) done, count(*) n from docs d join passages p on p.doc=d.id where d.id=?', d)[0]
            size = sum(T.weight(x['text']) for x in g.q('select text from passages where doc=?', d))
            total += size
            print(f"- {r['name']}" + (f" · {r['date']}" if r['date'] else '') + f" · 약 {size:,}토큰" + ('' if r['done'] else ' · 그래프로 안 읽음'))
        print(f'모두 약 {total:,}토큰. 이 밖에도 있을 수 있음: 빠짐없이는 scan')
    print('\n## 원문 조각')
    marks = [w for q in a.words for w in T.words(q)]
    for p in passages:
        r = g.q('select * from passages where id=?', p)[0]
        t = r['text']
        if len(t) > a.length:
            low = t.lower()
            at = [m.start() for w in marks for m in list(re.finditer(re.escape(w), low))[:20]]
            at = max(at, key=lambda i: sum(1 for j in at if i <= j < i + a.length * 0.8), default=0)
            i = max(0, at - a.length // 6)
            t = ('…' if i else '') + t[i:i + a.length] + '…'
        print(f"- {source(g, p)}{'' if r['state'] == 2 else ' (아직 안 읽음)'}\n{t}\n")


def c_open(a):
    g = Graph(folder(a.graph))
    for n in a.documents:
        m = re.fullmatch(r'p(\d+)(?:-p?(\d+))?', n)
        if m:
            rows = g.q('select p.*, d.name, d.date from passages p join docs d on d.id=p.doc where p.id between ? and ? order by p.doc, p.ord', int(m.group(1)), int(m.group(2) or m.group(1)))
        else:
            docs = g.q('select * from docs where name=?', n) or [d for d in g.q('select * from docs order by date, name') if n.lower() in d['name'].lower()]
            rows = [r for d in docs[:a.limit] for r in g.q('select p.*, d.name, d.date from passages p join docs d on d.id=p.doc where d.id=? order by p.ord', d['id'])]
            if len(docs) > a.limit:
                print(f'"{n}": 문서 {len(docs)}개 가운데 {a.limit}개 (--limit)')
            if not docs:
                print(f'"{n}": 그런 문서가 없습니다')
        now = None
        for r in rows:
            if r['name'] != now:
                now = r['name']
                print(f"\n# {now}" + (f" · {r['date']}" if r['date'] else ''))
            print(f"[p{r['id']}{' ' + r['place'] if r['place'] else ''}] {r['text']}")


def c_scan(a):
    """Every sentence with one of the words, over everything, read or not."""
    g = Graph(folder(a.graph))
    words = [w.lower() for w in a.words]
    also = [w.lower() for w in a.also]
    n, shown, where, told = 0, 0, Counter(), set()
    for r in g.q('select p.id, p.text, p.place, d.name, d.date from passages p join docs d on d.id=p.doc order by d.date, d.name, p.ord'):
        if a.docs and not any(x in r['name'] for x in a.docs) or not any(w in r['text'].lower() for w in words):
            continue
        for s in (r['text'].split('\n') if ' · ' in r['text'][:400] and ': ' in r['text'][:400] else T.sentences(r['text'])):
            low = s.lower()
            if any(w in low for w in words) and (not also or any(w in low for w in also)):
                n += 1
                if shown < a.limit:
                    if r['name'] not in told:
                        told.add(r['name'])
                        print(f"\n{r['name']}" + (f" · {r['date']}" if r['date'] else ''))
                    print(f"  p{r['id']} {s[:320]}")
                    shown += 1
                where[r['name']] += 1
    rest = [(d, c) for d, c in where.items() if d not in told]
    if rest:
        print('\n나머지 문서: ' + ', '.join(f'{short(g, d)} {c}' for d, c in sorted(rest, key=lambda x: -x[1])[:80]) + (f' … 외 {len(rest) - 80}개' if len(rest) > 80 else ''))
    print(f'\n문장 {n:,}개, 문서 {len(where):,}개' + (f' (앞의 {shown}개만. --limit {n}, 또는 --also로 좁히기)' if n > shown else ''))


def c_impact(a):
    """Everything that leans on a thing: who points at it, who points at those."""
    g = Graph(folder(a.graph))
    net = S.Net(g)
    ring = list(dict.fromkeys(pick(g, n) for n in a.names))
    seen, total, tests, start = set(ring), 0, Counter(), list(ring)
    guesses = 0
    files = any(net.things[t]['kind'] in ('파일', '패키지') for t in ring)      # who only imports the file of a function does not use it
    is_test = lambda t: bool(re.search(r'(?:^|[/(_.])(?:tests?|__tests__|spec|e2e)(?:[/._)]|$)', net.name(t))) and net.things[t]['kind'] in ('파일', '함수', '클래스')
    for step in range(1, a.steps + 1):
        nxt = {}
        for t in ring:
            for f in net.of[t]:
                x = net.facts[f]
                if x['object'] != t or x['subject'] in seen or x['nature'] == '부정' or x['relation'] == '정의' or x['relation'] == '불러옴' and not files:
                    continue
                if not a.relation or any(r in x['relation'] for r in a.relation):
                    nxt.setdefault(x['subject'], f)
            for f in net.of[t]:                                  # an address leans on the function that answers it
                x = net.facts[f]
                if x['subject'] == t and x['relation'] == '받는 주소' and x['object'] not in seen and net.things[t]['kind'] == '함수':
                    nxt.setdefault(x['object'], f)
        if not nxt:
            break
        total += len(nxt)
        seen |= set(nxt)
        show = {t: f for t, f in nxt.items() if a.tests or not is_test(t)}
        for t in nxt.keys() - show.keys():
            tests[short(g, re.sub(r'^.*\(|\)$', '', net.name(t)))] += 1
        print(f'\n## {step}걸음 {len(show)}개')
        for t, f in sorted(show.items(), key=lambda x: (net.facts[x[1]]['nature'] != '', net.things[x[0]]['kind'] != '주소', -len(net.of[x[0]])))[:a.limit]:
            print('- ' + brief(net, f))
        if len(show) > a.limit:
            print(f'  … 외 {len(show) - a.limit}개 (--limit {len(show)})')
        guesses += sum(net.facts[f]['nature'] == '추측' for f in nxt.values())
        ring = [t for t, f in nxt.items() if net.facts[f]['nature'] != '추측']      # nothing is built on a guess
    homes = {x['subject'] for t in seen if net.things[t]['kind'] in ('함수', '클래스') for f in net.of[t] for x in [net.facts[f]] if x['relation'] == '정의' and x['object'] == t}
    for h in homes | {t for t in seen if net.things[t]['kind'] == '파일' and not is_test(t)}:      # tests that load a file on the way
        for f in net.of[h]:
            x = net.facts[f]
            if x['relation'] == '불러옴' and x['object'] == h and is_test(x['subject']):
                tests[short(g, net.name(x['subject']))] += 1
    if tests:
        says = [r['shown'] for t in start for r in g.q('select shown from names where thing=?', t) if '(' not in r['shown']]
        text = {short(g, r['name']): r['t'] for r in g.q('select d.name, group_concat(p.text) t from passages p join docs d on d.id=p.doc where d.code=1 group by d.id')}
        direct = [n for n in tests if any(re.search(rf'\b{re.escape(x.split(".")[-1])}\b', text.get(n, '')) for x in says)]
        other = [n for n in tests if n not in direct]
        print(f'\n## 시험 파일: 이름을 직접 쓰는 것 {len(direct)}개\n' + (', '.join(direct[:a.limit]) or '없음'))
        if other:
            print(f'거쳐 가는 파일을 불러오기만 하는 것 {len(other)}개: ' + ', '.join(other[:a.limit]))
    ends = [t for t in seen if net.things[t]['kind'] == '주소']
    if ends:
        print(f'\n## 닿는 주소 {len(ends)}개\n' + ', '.join(sorted(net.name(t) for t in ends)[:120]))
        alone = [net.name(t) for t in ends if not any(net.facts[f]['relation'] == '부르는 주소' and net.facts[f]['object'] == t and not is_test(net.facts[f]['subject']) for f in net.of[t])]
        if alone:
            print('부르는 화면이나 서비스를 못 찾은 주소 (scan으로 확인): ' + ', '.join(sorted(alone)[:60]))
    for t in start:
        if net.things[t]['kind'] == 'DB 표':
            out = {net.name(net.facts[f]['object']) for f in net.of[t] if net.facts[f]['relation'] == '가리키는 표' and net.facts[f]['subject'] == t}
            into = {net.name(net.facts[f]['subject']) for f in net.of[t] if net.facts[f]['relation'] == '가리키는 표' and net.facts[f]['object'] == t}
            print(f"\n## 외래 키\n{net.name(t)}이(가) 가리키는 표: {', '.join(sorted(out)) or '없음'}\n{net.name(t)}을(를) 가리키는 표: {', '.join(sorted(into)) or '없음'}")
    kinds = Counter(net.things[t]['kind'] or '기타' for t in seen)
    print(f'\n영향이 닿는 이름 {total}개: ' + ', '.join(f'{k} {n}' for k, n in kinds.most_common(8)) + f' · {a.steps}걸음까지 (--steps)' + (f' · 이 가운데 추측 {guesses}개, 추측 너머는 따라가지 않음' if guesses else ''))
    if any(net.things[t]['kind'] in ('함수', '클래스', 'DB 표', '주소') for t in start):
        print('코드에서 못 보는 부름도 있습니다. 모두라고 답하기 전에 scan으로 이름을 훑으세요.')


def c_flow(a):
    """The way a request goes from here: what it calls, which address, which function answers, which tables."""
    g = Graph(folder(a.graph))
    net = S.Net(g)
    busy = Counter(x['object'] for x in net.facts.values() if x['relation'] == '부름')
    order = {}
    for r in g.q('select fact, min(passage) p from evidence group by fact'):
        order[r['fact']] = r['p']
    seen, printed = set(), 0

    def steps(t):
        out = []
        for f in net.of[t]:
            x = net.facts[f]
            if x['subject'] == t and x['object'] and x['relation'] in ('부름', '부르는 주소', '쓰는 표') and x['nature'] != '추측':
                out.append((order.get(f, 0), f, x['relation'], x['object']))
        if net.things[t]['kind'] == '주소' and not out:          # answered by a named function
            out = [(0, f, '답하는 함수', net.facts[f]['subject']) for f in net.of[t] if net.facts[f]['relation'] == '받는 주소' and net.facts[f]['object'] == t]
        return sorted(out)

    def walk(t, depth, label):
        nonlocal printed
        if printed >= a.limit:
            return
        printed += 1
        again = t in seen
        print('  ' * depth + (f'{label} ' if label else '') + short(g, net.name(t)) + (' (위에 나옴)' if again and steps(t) else ''))
        if again or depth >= a.steps:
            return
        seen.add(t)
        for _, f, rel, o in steps(t):
            if rel == '부름' and busy[o] > a.busy and depth:     # helpers everybody calls
                continue
            walk(o, depth + 1, {'부름': '→', '부르는 주소': '⇒', '쓰는 표': '▤', '답하는 함수': '←'}[rel])

    for n in a.names:
        walk(pick(g, n), 0, '')
    print(f"\n→ 부름, ⇒ 주소로 요청, ▤ 표. 여러 곳에서 부르는 도움 함수(부르는 곳 {a.busy}개 초과)는 뺐음 (--busy)" + (f' · {a.limit}줄에서 멈춤 (--limit)' if printed >= a.limit else ''))


def c_common(a):
    """Names that play a part in two or more stories. A story is the documents that are about its words: "FTX|Bankman-Fried"."""
    g = Graph(folder(a.graph))
    net = S.Net(g)
    words = []
    for n in a.names:
        w = [x.strip().lower() for x in n.split('|') if x.strip()]
        t = g.thing(n, create=False) if len(w) == 1 else None
        words.append(w + [r['shown'].lower() for r in g.q('select shown from names where thing=?', t or 0) if len(r['shown']) > 2 and r['shown'].lower() not in w])
    stories, seat = [set() for _ in words], {}
    text = defaultdict(str)
    for r in g.q('select id, doc, heading, text from passages'):
        text[r['doc']] += f"{r['heading']}\n{r['text']}\n".lower()
        seat[r['id']] = r['doc']
    for d, t in text.items():
        hits = [sum(t.count(w) for w in ws) for ws in words]
        top = max(hits)
        for i, h in enumerate(hits):
            if h >= 3 and h >= top * 0.5:                        # a digest that only touches a story is not part of it
                stories[i].add(d)
    title = {r['id']: r['name'] for r in g.q('select id, name from docs')}
    for n, ds in zip(a.names, stories):
        print(f"{n}: 문서 {len(ds)}개 — " + ', '.join(Path(title[d]).stem[:40] for d in list(ds)[:6]) + (' …' if len(ds) > 6 else ''))
    own = {w for ws in words for w in ws}
    rows = []
    for t, x in net.things.items():
        if x['kind'] in a.without or x['name'].lower() in own:
            continue
        where = [[p for p in net.at[t] if seat.get(p) in ds] for ds in stories]
        facts = [[f for f in net.of[t] if any(seat.get(p) in ds for p in net.said[f])] for ds in stories]
        n = sum(1 for w in where if w)
        if n >= 2:
            told = sorted((len(f) for f in facts), reverse=True)
            rows.append((sum(1 for f in facts if f), min(told[1], 6), n, net.rare(t), t, where, facts))
    rows.sort(key=lambda r: r[:4], reverse=True)
    for _, _, _, _, t, where, facts in rows[:a.limit]:
        print(f"\n- {head(net, t)}")
        for n, ps, fs in zip(a.names, where, facts):
            if fs:
                print(f'    {n}: ' + ' / '.join(brief(net, f) for f in sorted(fs, key=lambda f: -net.support.get(f, 1))[:3]))
            elif ps:
                print(f'    {n}: 사실 없이 {len(ps)}곳에 나옴 ' + ', '.join(f'p{p}' for p in sorted(ps)[:4]))
    print(f'\n{len(rows)}개 가운데 {min(a.limit, len(rows))}개 (--limit). 위에 있을수록 여러 이야기에서 맡은 일이 있는 이름')


def c_show(a):
    g = Graph(folder(a.graph))
    net = S.Net(g)
    for name in a.names:
        m = re.fullmatch(r'p(\d+)', name)
        if m:
            for r in g.q('select * from passages where id=?', int(m.group(1))):
                print(f"{source(g, r['id'])}\n{r['heading']}\n{r['text']}\n")
                for f in sorted(f for f in net.facts if r['id'] in net.said[f]):
                    print('- ' + line(net, f, quote=False))
            continue
        t = pick(g, name)
        print(f"# T{t} {head(net, t)}")
        seen, ring = {t}, [t]
        for step in range(1, a.steps + 1):
            nxt, shown = [], 0
            fs = sorted({f for x in ring for f in net.of[x]}, key=lambda f: (net.facts[f]['subject'] != t, net.facts[f]['relation'], net.facts[f]['start']))
            print(f'\n## {step}걸음' if a.steps > 1 else '')
            for f in fs:
                x = net.facts[f]
                if step > 1 and all(o in seen or o is None for o in (x['subject'], x['object'])):
                    continue
                if a.relation and not any(r in x['relation'] for r in a.relation):
                    continue
                shown += 1
                if shown <= a.limit:
                    print('- ' + line(net, f, quote=a.steps == 1))
                nxt += [o for o in (x['subject'], x['object']) if o and o not in seen]
            if shown > a.limit:
                print(f'  … 외 {shown - a.limit}개 (--limit {shown})')
            seen |= set(nxt)
            ring = list(dict.fromkeys(nxt))
        tied = {o for f in net.of[t] for o in (net.facts[f]['subject'], net.facts[f]['object'])}
        near = Counter(o for p in net.at[t] for o in net.inside[p] if o not in tied and o in net.things)
        if near:
            print('\n같은 문단에 함께 나오지만 사실로 이어지지 않은 이름: ' + ', '.join(f'{net.name(o)} {n}' for o, n in near.most_common(12)))
        where = Counter(g.one('select d.name from passages p join docs d on d.id=p.doc where p.id=?', p) for p in net.at[t])
        print(f'나오는 문서 {len(where)}개: ' + ', '.join(f'{d} {n}' for d, n in where.most_common(12)))


def c_path(a):
    g = Graph(folder(a.graph))
    net = S.Net(g)
    x, y = pick(g, a.start), pick(g, a.end)
    ways = S.paths(net, x, y, a.ways, {pick(g, n) for n in a.avoid})
    if not ways:
        print('이어지는 길을 찾지 못했습니다. 아직 안 읽은 문단이 있으면 읽고 다시 보세요. ' + progress(g))
    for i, way in enumerate(ways, 1):
        print(f'## 길 {i}: ' + ' → '.join([net.name(way[0][0]), *(net.name(s[2]) for s in way)]))
        for s, (kind, ref), o in way:
            print('- ' + (line(net, ref) if kind == 'f' else f'{net.name(s)} · {net.name(o)}: 같은 문단에 함께 나올 뿐, 관계는 원문에서 확인 {source(g, ref)}'))


def c_timeline(a):
    g = Graph(folder(a.graph))
    net = S.Net(g)
    ts = {pick(g, n) for n in a.names}
    fs = [f for f, x in net.facts.items() if x['start'] and (not ts or ts & {x['subject'], x['object']}) and x['start'] >= a.since and (not a.until or x['start'][:len(a.until)] <= a.until)]
    for f in sorted(fs, key=lambda f: (net.facts[f]['start'], f))[:a.limit]:
        print('- ' + net.facts[f]['start'] + ' ' + line(net, f, quote=False))
    print(f'날짜 있는 사실 {len(fs):,}개')


def c_sql(a):
    g = Graph(folder(a.graph))
    ro = sqlite3.connect(f'{g.file.resolve().as_uri()}?mode=ro', uri=True)
    try:
        cur = ro.execute(a.query)
    except sqlite3.Error as e:
        cols = {v: [r[1] for r in ro.execute(f'pragma table_info({v})')] for v in ('fact', 'now', 'thing', 'passage')}
        raise SystemExit(f'{e}\n' + '\n'.join(f"{v}({', '.join(c)})" for v, c in cols.items()))
    heads, rows = [d[0] for d in cur.description or []], cur.fetchall()
    if a.csv:
        with open(a.csv, 'w', newline='', encoding='utf-8-sig') as f:
            csv.writer(f).writerows([heads, *rows])
        print(f'{a.csv}: {len(rows):,}줄')
        return
    print(' | '.join(heads))
    for r in rows[:a.limit]:
        print(' | '.join('' if c is None else f'{c:,.0f}' if isinstance(c, float) and c == int(c) else str(c).replace('\n', ' ') for c in r))
    print(f'{len(rows):,}줄' + (f' 가운데 {a.limit}줄 (--limit)' if len(rows) > a.limit else ''))


def c_themes(a):
    g = Graph(folder(a.graph))
    if a.file:
        n = 0
        for l in body(a.file).splitlines():
            c = [x.strip() for x in l.strip().lstrip('-• ').split('|')]
            if len(c) > 1 and re.fullmatch(r'[mM]?\d+', c[0]):
                n += g.db.execute('update themes set name=?, summary=? where id=?', (c[1], c[2] if len(c) > 2 else '', int(re.sub(r'\D', '', c[0])))).rowcount
        g.db.commit()
        print(f'묶음 {n}개에 이름을 붙였습니다')
        return
    net = S.Net(g)
    groups = S.themes(net)
    view.save_themes(g, groups)
    print(f'묶음 {len(groups)}개. 이름과 요약을 `번호 | 이름 | 요약`으로 적어 `kg.py themes {a.graph} 파일`\n')
    for r in g.q('select * from themes order by id limit ?', a.limit):
        ts = groups[r['id'] - 1]
        inside = set(ts)
        fs = sorted((f for f in net.facts if net.facts[f]['subject'] in inside and (net.facts[f]['object'] in inside or not net.facts[f]['object'])), key=lambda f: -(net.support.get(f, 1) * 2 + len(net.of[net.facts[f]['subject']]) / 10))
        docs = Counter(g.one('select d.name from passages p join docs d on d.id=p.doc where p.id=?', p) for f in fs for p in net.said[f])
        print(f"## 묶음 {r['id']}" + (f" {r['name']}" if r['name'] else '') + f' · 이름 {len(ts)}개, 사실 {len(fs)}개, 문서 {len(docs)}개')
        if r['summary']:
            print(r['summary'])
        print('이름: ' + ', '.join(net.name(t) for t in ts[:18]))
        for f in fs[:a.facts]:
            print('- ' + brief(net, f))
        print('문서: ' + ', '.join(short(g, d)[:60] for d, _ in docs.most_common(4)) + '\n')


def c_map(a):
    g = Graph(folder(a.graph))
    net = S.Net(g)
    if not g.one('select count(*) from themes') or a.regroup:
        view.save_themes(g, S.themes(net))
    around = [pick(g, n) for n in a.around]
    out = Path(a.out) if a.out else g.dir / '지식그래프.html'
    n, m = view.write(net, out, a.title or a.graph, around, a.top, a.steps)
    print(f'{out.resolve()}: 이름 {n}개, 연결 {m}개')
    if a.png:
        print(view.picture(out))


def c_status(a):
    g = Graph(folder(a.graph))
    print(f"{g.dir.resolve()}\n문서 {g.one('select count(*) from docs'):,}, 이름 {g.one('select count(*) from things'):,}, 사실 {g.one('select count(*) from facts'):,}\n{progress(g)}")
    for r in g.q('select d.name, d.date, d.note, count(*) n, sum(p.state=2) done from docs d join passages p on p.doc=d.id group by d.id order by d.name limit ?', a.limit):
        print(f"- {r['name']}" + (f" · {r['date']}" if r['date'] else '') + f" · {r['done']}/{r['n']}" + (f" · {r['note']}" if r['note'] else ''))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', metavar='명령')

    def cmd(name, fn, text, graph=True):
        p = sub.add_parser(name, help=text, description=text)
        p.set_defaults(fn=fn)
        if graph:
            p.add_argument('graph')
        return p

    cmd('list', c_list, '있는 그래프', False)
    p = cmd('add', c_add, '자료 넣기, 바뀐 자료 다시 넣기')
    p.add_argument('sources', nargs='+')
    p.add_argument('--about', help='이 그래프가 무엇인지 한 줄')
    p = cmd('remove', c_remove, '문서 빼기')
    p.add_argument('documents', nargs='+')
    p = cmd('plan', c_plan, '무엇을 뽑을지 정하기')
    p.add_argument('file', nargs='?')
    p = cmd('read', c_read, '읽을 묶음 받기')
    p.add_argument('--batches', type=int, default=1)
    p.add_argument('--about', help='이 말과 가까운 문단부터')
    p.add_argument('--docs', nargs='+', default=[], help='이름에 이 말이 든 문서만: 계약서/ 변경합의')
    p.add_argument('--sample', action='store_true', help='계획용으로 자료 전체에서 고르게 보기만')
    p.add_argument('--passages', nargs='+', help='p12 p13')
    p.add_argument('--again', action='store_true', help='나눠 주고 답을 못 받은 묶음을 다시')
    p.add_argument('--quiet', action='store_true', help='묶음 하나도 파일로만')
    p = cmd('learn', c_learn, '적은 사실 넣기 (없으면 read 폴더의 .facts 모두)')
    p.add_argument('files', nargs='*')
    p = cmd('review', c_review, '같은 이름, 관계 이름, 어긋난 답 살피기')
    p.add_argument('--limit', type=int, default=40)
    p.add_argument('--names', type=int, default=150)
    p = cmd('fix', c_fix, '이름 합치기·나누기, 관계 이름 고치기')
    p.add_argument('file')
    cmd('undo', c_undo, '마지막 fix 되돌리기')
    p = cmd('find', c_find, '질문으로 찾기')
    p.add_argument('words', nargs='+')
    p.add_argument('--facts', '--limit', type=int, default=25)
    p.add_argument('--passages', type=int, default=5)
    p.add_argument('--length', type=int, default=450)
    p.add_argument('--quotes', action='store_true', help='사실마다 근거 문장도')
    p = cmd('open', c_open, '문서를 통째로 읽기 (이름의 일부, p12, p12-p20)')
    p.add_argument('documents', nargs='+')
    p.add_argument('--limit', type=int, default=5)
    p = cmd('scan', c_scan, '낱말이 든 문장을 전체 자료에서 빠짐없이')
    p.add_argument('words', nargs='+')
    p.add_argument('--also', nargs='+', default=[], help='이 말도 든 문장만')
    p.add_argument('--docs', nargs='+', default=[])
    p.add_argument('--limit', type=int, default=150)
    p = cmd('impact', c_impact, '이것에 기대는 모든 것 (바꾸거나 멈추면 닿는 곳)')
    p.add_argument('names', nargs='+')
    p.add_argument('--steps', type=int, default=4)
    p.add_argument('--relation', nargs='+')
    p.add_argument('--tests', action='store_true', help='시험 코드도 줄마다')
    p.add_argument('--limit', type=int, default=40)
    p = cmd('flow', c_flow, '코드: 여기서 시작해 어디까지 가나 (화면 → 주소 → 함수 → 표)')
    p.add_argument('names', nargs='+')
    p.add_argument('--steps', type=int, default=6)
    p.add_argument('--limit', type=int, default=120)
    p.add_argument('--busy', type=int, default=25)
    p = cmd('common', c_common, '여러 이야기에 걸친 이름: "FTX|Bankman-Fried" "OpenAI|Altman"')
    p.add_argument('names', nargs='+')
    p.add_argument('--without', nargs='+', default=[], help='뺄 종류')
    p.add_argument('--limit', type=int, default=25)
    p = cmd('show', c_show, '이름 하나(또는 문단 p12)의 모든 것')
    p.add_argument('names', nargs='+')
    p.add_argument('--steps', type=int, default=1)
    p.add_argument('--relation', nargs='+', help='이 관계만 따라가기')
    p.add_argument('--limit', type=int, default=60)
    p = cmd('path', c_path, '두 이름이 어떻게 이어지나')
    p.add_argument('start')
    p.add_argument('end')
    p.add_argument('--ways', type=int, default=3)
    p.add_argument('--avoid', nargs='+', default=[])
    p = cmd('timeline', c_timeline, '날짜 순서로')
    p.add_argument('names', nargs='*')
    p.add_argument('--since', default='')
    p.add_argument('--until', default='')
    p.add_argument('--limit', type=int, default=100)
    p = cmd('sql', c_sql, '세기, 더하기, 표 뽑기: fact, now(가장 나중 것만), thing, passage')
    p.add_argument('query')
    p.add_argument('--csv')
    p.add_argument('--limit', type=int, default=60)
    p = cmd('themes', c_themes, '전체를 묶음으로 보기, 묶음에 이름 붙이기')
    p.add_argument('file', nargs='?')
    p.add_argument('--limit', type=int, default=20)
    p.add_argument('--facts', type=int, default=7)
    p = cmd('map', c_map, '눌러 보는 지도 만들기')
    p.add_argument('--out')
    p.add_argument('--title')
    p.add_argument('--around', nargs='+', default=[], help='이 이름 둘레만')
    p.add_argument('--steps', type=int, default=2)
    p.add_argument('--top', type=int, default=160)
    p.add_argument('--png', action='store_true')
    p.add_argument('--regroup', action='store_true')
    p = cmd('status', c_status, '문서마다 어디까지 읽었나')
    p.add_argument('--limit', type=int, default=100)
    a = ap.parse_args()
    if not a.cmd:
        ap.print_help()
        return
    a.fn(a)


if __name__ == '__main__':
    try:
        main()
        sys.stdout.flush()
    except BrokenPipeError:                       # `| head`
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
