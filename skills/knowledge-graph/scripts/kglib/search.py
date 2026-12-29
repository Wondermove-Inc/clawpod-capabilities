"""Finding: text search and the graph together, because a graph alone misses what nobody extracted."""
import heapq
import math
import random
import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher

from . import text as T
from .store import Finder


TESTS = re.compile(r'(?:^|[(/_.-])(?:tests?|__tests__|spec|e2e|locales?|i18n|fixtures?|mocks?|generated)(?:[/_.)-]|$)')


class Net:
    """The whole graph in memory: things, facts between them, and the passages that mention them."""

    def __init__(self, g):
        self.g = g
        self.things = {r['id']: r for r in g.q('select * from things')}
        self.facts = {r['id']: r for r in g.q('select * from facts')}
        self.of = defaultdict(list)
        for f in self.facts.values():
            self.of[f['subject']].append(f['id'])
            if f['object']:
                self.of[f['object']].append(f['id'])
        self.support = {r['fact']: r['n'] for r in g.q('select fact, count(*) n from evidence group by fact')}
        self.at = defaultdict(set)
        self.said = defaultdict(set)
        for r in g.q('select thing, passage from mentions'):
            self.at[r['thing']].add(r['passage'])
        for r in g.q('select fact, passage from evidence'):
            f = self.facts.get(r['fact'])
            if f:
                self.said[r['fact']].add(r['passage'])
                for t in (f['subject'], f['object']):
                    if t:
                        self.at[t].add(r['passage'])
        self.inside = defaultdict(set)
        for t, ps in self.at.items():
            for p in ps:
                self.inside[p].add(t)
        self.total = g.one('select count(*) from passages') or 1

    def name(self, t):
        return self.things[t]['name'] if t in self.things else '?'

    def rare(self, t):
        return math.log(1 + self.total / (1 + len(self.at[t]))) + 0.1

    def walk(self, seeds, rounds=15, keep=0.5):
        """Personalised PageRank from the seeds over facts and mentions (HippoRAG 2, 2502.14802)."""
        total = sum(seeds.values()) or 1
        base = {k: v / total for k, v in seeds.items()}
        now = dict(base)
        links = {}

        def around(node):
            if node not in links:
                out = Counter()
                kind, i = node
                if kind == 't':
                    for f in self.of[i]:
                        x = self.facts[f]
                        other = x['object'] if x['subject'] == i else x['subject']
                        if other:
                            out[('t', other)] += 1 + math.log(self.support.get(f, 1))
                    for p in self.at[i]:
                        out[('p', p)] += 1 / math.sqrt(len(self.at[i]))
                else:
                    for t in self.inside[i]:
                        out[('t', t)] += self.rare(t)
                s = sum(out.values()) or 1
                links[node] = [(k, v / s) for k, v in out.items()]
            return links[node]

        for _ in range(rounds):
            nxt = defaultdict(float)
            for node, v in now.items():
                if v < 1e-6:
                    continue
                for k, w in around(node):
                    nxt[k] += keep * v * w
            for k, v in base.items():
                nxt[k] += (1 - keep) * v
            now = nxt
        return now


def named(g, question):
    """Names of the graph that stand in the question, also written a little differently."""
    found = {}
    for _, t in Finder([(r['shown'], r['thing']) for r in g.q('select shown, thing from names where quiet=0')])(question):
        found.setdefault(t, 1.0)
    known = defaultdict(set)
    for r in g.q('select norm, thing from names where quiet=0'):
        known[r['norm']].add(r['thing'])
    ws = [w for w in re.split(r'[\s,?!.]+', T.nfkc(question)) if w]
    for n in (3, 2, 1):
        for i in range(len(ws) - n + 1):
            k = T.key(' '.join(ws[i:i + n]))
            for cut in (k, T._josa.sub('', k)):
                if len(cut) > 1:
                    for t in known.get(cut, ()):
                        found.setdefault(t, 1.0)
    return found


def find(g, questions, facts=25, passages=8):
    net = Net(g)
    seeds, fact_rank, page_rank = Counter(), Counter(), Counter()
    hits = {}
    for q in questions:
        for t in named(g, q):
            hits[t] = True
            seeds[('t', t)] += 1.0
        m = T.match(q)
        if not m:
            continue
        for i, r in enumerate(g.q('select rowid id, rank from look_facts where look_facts match ? order by rank limit 40', m)):
            if r['id'] in net.facts and net.facts[r['id']]['relation'] not in ('정의', '불러옴'):
                fact_rank[r['id']] += 1 / (10 + i)
                if i < 8:
                    f = net.facts[r['id']]
                    for t in (f['subject'], f['object']):
                        if t:
                            seeds[('t', t)] += 0.5 / (1 + i) * min(1, net.rare(t) / 3)
        for i, r in enumerate(g.q('select rowid id, rank from look_passages where look_passages match ? order by rank limit 60', m)):
            page_rank[r['id']] += 1 / (10 + i)
            seeds[('p', r['id'])] += 0.3 / (3 + i)
    if not seeds:
        return net, [], [], [], {}
    walk = net.walk(seeds)
    tests = {t for t, x in net.things.items() if x['kind'] in ('함수', '클래스', '파일') and TESTS.search(x['name'])}
    for f in list(fact_rank):
        if {net.facts[f]['subject'], net.facts[f]['object']} & tests:
            fact_rank[f] *= 0.3
    near = sorted((k[1] for k in walk if k[0] == 'p'), key=lambda p: -walk[('p', p)])[:60]
    for i, p in enumerate(near):
        page_rank[p] += 1 / (10 + i)
    close = Counter()
    for f, x in net.facts.items():
        if x['relation'] in ('정의', '불러옴'):                    # true of every file, and says little
            continue
        a, b = walk.get(('t', x['subject']), 0), walk.get(('t', x['object']), 0) if x['object'] else 0
        if a or b:
            close[f] = math.sqrt(a * b) + 0.35 * max(a, b) if x['object'] else 0.8 * a
    for i, (f, _) in enumerate(close.most_common(80)):
        fact_rank[f] += (0.3 if {net.facts[f]['subject'], net.facts[f]['object']} & tests else 1) / (12 + i)
    things = sorted({*hits, *(k[1] for k in walk if k[0] == 't')} & set(net.things), key=lambda t: (t in tests, t not in hits, -walk.get(('t', t), 0)))[:14]
    best = [p for p, _ in page_rank.most_common(passages)]
    picked = [f for f, _ in fact_rank.most_common(facts)]
    where = {r['id']: r['doc'] for r in g.q('select id, doc from passages')}
    share = defaultdict(list)                                    # which documents: their best passages, and the facts taken from them
    for p, v in page_rank.items():
        share[where[p]].append(v)
    docs = Counter({d: sum(sorted(v, reverse=True)[:4]) for d, v in share.items()})
    for f in [f for f, _ in fact_rank.most_common(40)]:
        for d in {where[p] for p in net.said[f]}:
            docs[d] += 0.03
    side = {r['id'] for r in g.q('select id, name from docs where code>0') if TESTS.search(r['name'])}
    for d in docs:                                               # tests and translations repeat the words of the code they belong to
        docs[d] *= 0.35 if d in side else 1
    return net, things, picked, best, docs


def paths(net, a, b, ways=3, avoid=()):
    """The cheapest ways between two things; busy hubs cost more. Standing in one passage counts only when no facts connect."""
    return _paths(net, a, b, ways, avoid, False) or _paths(net, a, b, ways, avoid, True)


def _paths(net, a, b, ways, avoid, together):
    used = Counter()
    out = []
    for _ in range(ways * 2):
        heap, done, back = [(0.0, a)], set(), {}
        best = {a: 0.0}
        while heap:
            d, t = heapq.heappop(heap)
            if t in done:
                continue
            done.add(t)
            if t == b:
                break
            steps = {}
            for f in net.of[t]:
                x = net.facts[f]
                o = x['object'] if x['subject'] == t else x['subject']
                if o and x['nature'] != '부정':
                    cost = 1 + 0.3 * math.log(1 + len(net.of[o])) + 2 * used[('f', f)] + (4 if x['relation'] in ('정의', '불러옴') else 0) + (3 if x['nature'] == '추측' else 0)
                    if o not in steps or cost < steps[o][0]:
                        steps[o] = (cost, ('f', f))
            if together and len(net.at[t]) <= 60:
                for p in net.at[t]:
                    if len(net.inside[p]) > 25:
                        continue
                    for o in net.inside[p]:
                        cost = 4 + 0.3 * math.log(1 + len(net.of[o])) + 2 * used[('p', p)]
                        if o != t and (o not in steps or cost < steps[o][0]):
                            steps[o] = (cost, ('p', p))
            for o, (cost, how) in steps.items():
                if o not in avoid and d + cost < best.get(o, 1e9) and d + cost < 24:
                    best[o] = d + cost
                    back[o] = (t, how)
                    heapq.heappush(heap, (d + cost, o))
        if b not in back:
            break
        way, t = [], b
        while t != a:
            p, how = back[t]
            way.append((p, how, t))
            used[how] += 1
            t = p
        way.reverse()
        if way not in out:
            out.append(way)
        if len(out) == ways:
            break
    return out


def themes(net, seed=7):
    """Groups of things that belong together (Louvain on facts, plus shared passages for things without facts)."""
    w = defaultdict(Counter)
    for f, x in net.facts.items():
        if x['object'] and x['object'] != x['subject']:
            v = 1 + math.log(net.support.get(f, 1))
            w[x['subject']][x['object']] += v
            w[x['object']][x['subject']] += v
    for p, ts in net.inside.items():
        few = [t for t in ts if t in net.things]
        if 2 <= len(few) <= 15:
            v = 0.5 / len(few)
            for a in few:
                for b in few:
                    if a != b:
                        w[a][b] += v
    group = {t: t for t in w}
    member = {t: [t] for t in w}
    graph = {a: dict(c) for a, c in w.items()}
    rnd = random.Random(seed)
    for _ in range(6):
        m2 = sum(sum(c.values()) for c in graph.values()) or 1
        deg = {a: sum(c.values()) for a, c in graph.items()}
        com = {a: a for a in graph}
        tot = dict(deg)
        moved_any = False
        for _ in range(12):
            moved = 0
            order = sorted(graph)
            rnd.shuffle(order)
            for a in order:
                near = Counter()
                for b, v in graph[a].items():
                    if b != a:
                        near[com[b]] += v
                old = com[a]
                tot[old] -= deg[a]
                best, gain = old, near[old] - tot[old] * deg[a] / m2
                for c, v in near.items():
                    x = v - tot[c] * deg[a] / m2
                    if x > gain + 1e-9:
                        best, gain = c, x
                tot[best] += deg[a]
                com[a] = best
                moved += best != old
            moved_any |= moved > 0
            if not moved:
                break
        if not moved_any:
            break
        new = defaultdict(Counter)
        people = defaultdict(list)
        for a in graph:
            people[com[a]] += member[a]
            for b, v in graph[a].items():
                new[com[a]][com[b]] += v
        graph = {a: dict(c) for a, c in new.items()}
        member = dict(people)
    groups = sorted(member.values(), key=len, reverse=True)
    return [sorted(x, key=lambda t: -len(net.of[t])) for x in groups if len(x) >= 3]


def twins(net):
    """Names that are probably one thing, best first."""
    g = net.g
    shown = defaultdict(set)
    for r in g.q('select shown, norm, thing from names'):
        shown[r['thing']].add(r['norm'])
    out = {}

    def offer(a, b, why, score):
        k = (min(a, b), max(a, b))
        if a != b and a in net.things and b in net.things and score > out.get(k, (0,))[0]:
            out[k] = (score, why)

    by = defaultdict(set)
    for t, ks in shown.items():
        for k in ks:
            by[k].add(t)
    for k, ts in by.items():
        for a in ts:
            for b in ts:
                offer(a, b, '다른 이름이 같음', 0.95)
    pairs = defaultdict(set)
    for t, ks in shown.items():
        for k in ks:
            for x in set(T.bigrams(k)):
                pairs[x].add(t)
    close = Counter()
    for ts in pairs.values():
        if len(ts) <= 60:
            ts = sorted(ts)
            for i, a in enumerate(ts):
                for b in ts[i + 1:]:
                    close[(a, b)] += 1
    around = {t: {(net.facts[f]['relation'], net.facts[f]['object'] if net.facts[f]['subject'] == t else net.facts[f]['subject']) for f in net.of[t]} for t in net.things}
    for (a, b), n in close.items():
        ka, kb = net.things[a]['kind'], net.things[b]['kind']
        if ka and kb and ka != kb or re.sub(r'\D', '', net.name(a)) != re.sub(r'\D', '', net.name(b)):
            continue
        if '(' in net.name(a) + net.name(b):                      # somebody already told them apart
            continue
        for x in shown[a]:
            for y in shown[b]:
                short, long = sorted((x, y), key=len)
                if len(short) < 2 or re.sub(r'\D', '', x) != re.sub(r'\D', '', y):      # 1차 and 2차 are not one thing
                    continue
                s = SequenceMatcher(None, x, y).ratio()
                s -= 0.14 if s < 0.9 or not {x, y} & {T.key(net.name(a)), T.key(net.name(b))} else 0
                if re.search(r'\d', short) and short not in long:   # GF-200 and GC-200 are two products
                    continue
                if long.startswith(short) or long.endswith(short):
                    s = max(s, 0.62 + 0.3 * len(short) / len(long))
                s += 0.06 * min(3, len({p for p in around[a] & around[b] if p[1]}))
                if s >= (0.72 if len(short) > 7 or long.startswith(short) else 0.86):
                    offer(a, b, '이름이 비슷함', min(s, 0.94))
    initials = {}
    for t, x in net.things.items():
        ws = re.findall(r'[A-Za-z]+', x['name'])
        if len(ws) > 1:
            initials[''.join(w[0] for w in ws).lower()] = t
    for t, ks in shown.items():
        for k in ks:
            if k in initials:
                offer(t, initials[k], '머리글자', 0.85)
    return sorted(((s, a, b, why) for (a, b), (s, why) in out.items()), reverse=True)


def clashes(net, single=()):
    """One thing, one relation, several answers: something changed over time, or two sources disagree."""
    groups = defaultdict(list)
    for f, x in net.facts.items():
        if not x['nature'] and (x['relation'] in single if single else x['number'] is not None and len(x['value']) <= 24):
            groups[(x['subject'], x['relation'])].append(f)
    out = []
    for (s, r), fs in groups.items():
        answers = defaultdict(list)
        for f in fs:
            x = net.facts[f]
            answers[x['object'] or T.same(x['value'])].append(f)
        if len(answers) < 2:
            continue
        starts = [{net.facts[f]['start'] for f in v} for v in answers.values()]
        same_time = any(not a or not b or a & b or '' in a | b for i, a in enumerate(starts) for b in starts[i + 1:])
        out.append((same_time, s, r, sorted(fs, key=lambda f: net.facts[f]['start'])))
    return sorted(out, key=lambda x: (not x[0], -len(net.of[x[1]])))
