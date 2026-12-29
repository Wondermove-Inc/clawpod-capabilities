"""The map: one HTML file that opens anywhere, without the internet."""
import json
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path


def save_themes(g, groups):
    """Names given earlier stay with the group that kept most of its members."""
    old = [(r['name'], r['summary'], set(json.loads(r['members']))) for r in g.q("select * from themes where name<>''")]
    g.db.execute('delete from themes')
    g.db.execute('update things set theme=null')
    for i, ts in enumerate(groups, 1):
        mine = set(ts)
        best = max(old, key=lambda o: len(o[2] & mine) / len(o[2] | mine), default=None)
        keep = best and len(best[2] & mine) / len(best[2] | mine) > 0.4
        g.db.execute('insert into themes values(?,?,?,?)', (i, best[0] if keep else '', best[1] if keep else '', json.dumps(ts)))
        g.db.executemany('update things set theme=? where id=?', [(i, t) for t in ts])
        if keep:
            old.remove(best)
    g.db.commit()


def overview(net, weight, top):
    """The most connected names that also hang together: no lone dots, no group of one or two."""
    order = [t for t in sorted(net.things, key=lambda t: -weight[t]) if net.of[t]]
    if len(order) <= top:
        return order
    near = {t: {o for f in net.of[t] for o in (net.facts[f]['subject'], net.facts[f]['object']) if o and o != t} for t in order}
    group = {t: net.things[t]['theme'] for t in order}
    chosen = set(order[:top // 2])
    for _ in range(4):
        links = {t: len(near[t] & chosen) for t in order if t not in chosen}
        same = {t: sum(group[o] == group[t] for o in near[t] & chosen) for t in links}
        for t in sorted(links, key=lambda t: (-min(3, links[t] + same[t]), -weight[t]))[:top - len(chosen)]:
            chosen.add(t)
        size = Counter(group[t] for t in chosen)
        chosen = {t for t in chosen if near[t] & chosen and size[group[t]] >= 4}
    return [t for t in order if t in chosen]


def write(net, out, title, around=(), top=160, steps=2):
    g = net.g
    weight = {t: len(net.of[t]) + 0.15 * len(net.at[t]) for t in net.things}
    if around:
        chosen, ring = dict.fromkeys(around), list(around)
        for _ in range(steps):
            near = sorted({o for t in ring for f in net.of[t] for o in (net.facts[f]['subject'], net.facts[f]['object']) if o and o not in chosen}, key=lambda t: -weight[t])
            ring = near[:max(0, top - len(chosen))]
            chosen.update(dict.fromkeys(ring))
        chosen = list(chosen)
    else:
        chosen = overview(net, weight, top)
    index = {t: i for i, t in enumerate(chosen)}
    other = {}
    for r in g.q('select thing, shown from names'):
        other.setdefault(r['thing'], []).append(r['shown'])
    theme = {r['id']: t for t in chosen for r in g.q('select theme id from things where id=? and theme is not null', t)}
    names = {r['id']: r for r in g.q('select * from themes')}
    used = [i for i in names if i in theme]
    place = {i: k for k, i in enumerate(used)}
    plain = lambda t: net.name(t).split(' (')[0].split('/')[-1] if net.things[t]['kind'] in ('함수', '클래스', '파일') else net.name(t)
    nodes = [dict(n=plain(t), k=net.things[t]['kind'], a=[x for x in other.get(t, []) if x != plain(t)][:8], d=net.things[t]['note'], w=round(weight[t], 2),
                  g=place.get(net.g.one('select theme from things where id=?', t), -1), more=0) for t in chosen]
    facts = []
    for f, x in net.facts.items():
        s, o = index.get(x['subject']), index.get(x['object'])
        if s is None and o is None:
            continue
        if s is None or (o is None and not x['value']):
            nodes[s if s is not None else o]['more'] += 1          # leads to a name that is not on this map
            continue
        said = g.q('select e.quote, e.found, d.name, p.place, p.heading from evidence e join passages p on p.id=e.passage join docs d on d.id=p.doc where e.fact=? order by e.found desc, p.id limit 4', f)
        facts.append(dict(s=s, o=o, r=x['relation'], v=x['value'], t=x['start'] + ('~' + x['until'] if x['until'] else ''), m=x['nature'],
                          q=said[0]['quote'] if said else '', src=[' · '.join(y for y in (r['name'], r['place'] or r['heading'].split(' > ')[-1]) if y) for r in said], c=net.support.get(f, 0)))
    data = dict(title=title, nodes=nodes, facts=facts, themes=[dict(n=names[i]['name'] or ', '.join(plain(t) for t in json.loads(names[i]['members'])[:2] if t in net.things), d=names[i]['summary']) for i in used],
                total=dict(docs=g.one('select count(*) from docs'), things=len(net.things), facts=len(net.facts), read=g.one('select count(*) from passages where state=2'), passages=net.total))
    page = (Path(__file__).parent / 'map.html').read_text(encoding='utf-8')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page.replace('/*DATA*/null', json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')), encoding='utf-8')
    return len(nodes), sum(1 for f in facts if f['o'] is not None)


def picture(html):
    browser = next((b for b in ('chromium', 'chromium-browser', 'google-chrome', 'chrome') if shutil.which(b)), None)
    if not browser:
        return '그림을 만들 크로미움이 없습니다. HTML은 만들어졌습니다.'
    png = html.with_suffix('.png')
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([browser, '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', f'--user-data-dir={d}', '--window-size=1600,1000', '--force-device-scale-factor=2', '--virtual-time-budget=6000',
                        f'--screenshot={png.resolve()}', html.resolve().as_uri() + '#picture'], capture_output=True, text=True, errors='replace', timeout=120)
    return f'{png.resolve()}' if png.is_file() else '그림을 만들지 못했습니다. HTML은 만들어졌습니다. ' + (r.stderr.strip().splitlines() or [''])[-1][:200]
