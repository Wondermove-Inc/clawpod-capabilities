"""Data and maps that stay true: heights start at zero and are proportional, values are written on them.

    from data3d import regions, rise, bars, tag, terrain, globe, arc, SOURCES

Everything that grows comes up through the floor at its finished size, so at the end every height is exact."""
import json
import math
import os
import urllib.request
from decimal import Decimal
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from nodes import Nodes, lin, shader

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
SOURCES = {'korea': '행정구역 경계: 통계청 SGIS(공공누리 제1유형), 가공 vuski/admdongkor(CC BY 4.0)', 'world': 'Natural Earth (public domain)',
           'terrain': 'Terrain Tiles on AWS (Mapzen): SRTM 외 공개 표고'}
SHORT = {'서울특별시': '서울', '부산광역시': '부산', '대구광역시': '대구', '인천광역시': '인천', '대전광역시': '대전', '울산광역시': '울산', '세종특별자치시': '세종', '경기도': '경기',
         '강원특별자치도': '강원', '충청북도': '충북', '충청남도': '충남', '전북특별자치도': '전북', '전남광주통합특별시': '전남광주', '경상북도': '경북', '경상남도': '경남', '제주특별자치도': '제주'}


# ---- outlines ----
def _areas(what):
    d = json.load(open(os.path.join(HERE, what + '.json'), encoding='utf-8'))
    out = []
    for a in d['areas']:
        polys = [[np.cumsum(np.array(r).reshape(-1, 2), 0) for r in p] for p in a[-1]]
        out.append((*a[:-1], polys))
    return out


def _area(r):
    x, y = r[:, 0].astype(float), r[:, 1].astype(float)
    return (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() / 2


def _dissolve(polys):
    """Neighbouring areas -> one: an edge that is used in both directions is an inner border."""
    edges = set()
    for p in polys:
        for i, r in enumerate(p):
            r = r if (_area(r) > 0) == (i == 0) else r[::-1]
            q = [tuple(map(int, v)) for v in r]
            for a, b in zip(q, q[1:] + q[:1]):
                if (b, a) in edges:
                    edges.discard((b, a))
                elif a != b:
                    edges.add((a, b))
    nxt = {}
    for a, b in edges:
        nxt.setdefault(a, []).append(b)
    rings = []
    while nxt:
        a = next(iter(nxt))
        ring, p = [a], a
        while True:
            q = nxt[p].pop()
            if not nxt[p]:
                del nxt[p]
            if q == a or q not in nxt:
                break
            ring.append(q)
            p = q
        if len(ring) > 2:
            rings.append(np.array(ring))
    outer, holes = [r for r in rings if _area(r) > 0], [r for r in rings if _area(r) < 0]
    out = [[r] for r in sorted(outer, key=lambda r: -_area(r))]
    for h in holes:
        for p in out:
            if _inside(h[0], p[0]):
                p.append(h)
                break
    return out


def _inside(p, ring):
    x, y = ring[:, 0], ring[:, 1]
    x2, y2 = np.roll(x, -1), np.roll(y, -1)
    c = (y > p[1]) != (y2 > p[1])
    with np.errstate(divide='ignore', invalid='ignore'):
        return bool((c & (p[0] < (x2 - x) * (p[1] - y) / (y2 - y) + x)).sum() % 2)


def _round(a, times=2):
    """Cut the corners of a line, ends stay: a drawn coast instead of teeth."""
    for _ in range(times if len(a) > 2 else 0):
        q, r = a[:-1] * .75 + a[1:] * .25, a[:-1] * .25 + a[1:] * .75
        a = np.concatenate([a[:1], np.stack([q, r], 1).reshape(-1, 2)[1:-1], a[-1:]])
    return a


def _simpler(areas, tol):
    """Fewer points; a shared border stays shared: it is cut at the points where three areas or the sea meet and each piece is thinned the same way from both sides."""
    near = {}
    for i, polys in enumerate(areas):
        for p in polys:
            for r in p:
                q = [tuple(map(int, v)) for v in r]
                for a, b, c in zip(q[-1:] + q[:-1], q, q[1:] + q[:1]):
                    near.setdefault(b, set()).update((a, c))
    knots = {k for k, v in near.items() if len(v) > 2}
    memo = {}

    def thin(line):
        key = (line[0], line[-1], len(line), min(line[1], line[-2]) if len(line) > 2 else 0)
        flip = (line[-1], line[-2]) < (line[0], line[1])
        a = np.array(line[::-1] if flip else line, float)
        key = tuple(a[[0, 1, -2, -1]].ravel()) + (len(a),)
        if key not in memo:
            keep, stack = {0, len(a) - 1}, [(0, len(a) - 1)]
            while stack:
                i, j = stack.pop()
                if j - i < 2:
                    continue
                d = a[j] - a[i]
                n = np.hypot(*d)
                w = a[i + 1:j] - a[i]
                e = np.abs(w[:, 0] * d[1] - w[:, 1] * d[0]) / n if n > 0 else np.hypot(w[:, 0], w[:, 1])
                k = int(e.argmax())
                if e[k] > tol:
                    keep.add(i + 1 + k)
                    stack += [(i, i + 1 + k), (i + 1 + k, j)]
            memo[key] = _round(a[sorted(keep)])
        r = memo[key]
        return r[::-1] if flip else r
    out = []
    for polys in areas:
        new = []
        for p in polys:
            rs = []
            for r in p:
                q = [tuple(map(int, v)) for v in r]
                k = [i for i, v in enumerate(q) if v in knots]
                if not k:                                             # an island: two far points
                    a = np.array(q, float)
                    k = sorted({int(a[:, 0].argmin()), int(a[:, 0].argmax())})
                parts = []
                for i, j in zip(k, k[1:] + [k[0] + len(q)]):
                    line = [q[m % len(q)] for m in range(i, j + 1)]
                    parts.append(thin(line)[:-1] if len(line) > 2 else np.array(line[:-1], float))
                r2 = np.concatenate(parts)
                if len(r2) > 2:
                    rs.append(r2)
                elif not rs:
                    break
            if rs:
                new.append(rs)
        out.append(new)
    return out


def _slab(s, name, polys, h, edge, inset, mat, at):
    """Outlines with thickness; rim rounded by hand, so that thousands of coast points stay clean."""
    v, f = [], []
    for p in polys:
        lines = []
        for i, r in enumerate(p):
            r = r if (_area(r) > 0) == (i == 0) else r[::-1]
            a, c = r - np.roll(r, 1, 0), np.roll(r, -1, 0) - r
            na, nc = (np.stack([-q[:, 1], q[:, 0]], 1) / (np.hypot(q[:, 0], q[:, 1])[:, None] + 1e-12) for q in (a, c))
            n = na + nc
            L = np.hypot(n[:, 0], n[:, 1])[:, None]
            n = np.where(L > .2, n / np.maximum(L, .2) * np.minimum(2 / np.maximum(L, .2), 1.6), 0)
            room = np.minimum(np.hypot(a[:, 0], a[:, 1]), np.hypot(c[:, 0], c[:, 1]))[:, None]
            lines.append((r, n, np.minimum(1., .9 * room / (edge + inset + 1e-12))))
        rings = []
        for off, z in ((0, 0), (0, h - edge), (.13 * edge, h - .5 * edge), (.5 * edge, h - .13 * edge), (edge, h)):
            row = []
            for r, n, k in lines:
                q = r + n * (inset * k + off * k)
                row.append(range(len(v), len(v) + len(q)))
                v += [(x, y, z) for x, y in q]
            rings.append(row)
        for lo, hi in zip(rings, rings[1:]):
            for a, b in zip(lo, hi):
                m = len(a)
                f += [(a[i], a[(i + 1) % m], b[(i + 1) % m], b[i]) for i in range(m)]
        top = [i for r in rings[-1] for i in r]
        n0, faces = 0, []
        for r in rings[-1]:
            faces.append(list(range(n0, n0 + len(r))))
            n0 += len(r)
        co, _, tris, orig, _, _ = delaunay_2d_cdt([Vector(v[i][:2]) for i in top], [], faces, 2, 1e-5)
        ids = []
        for q, o in zip(co, orig):                                     # a coast that crosses itself gets new points there
            ids.append(top[o[0]] if o else len(v))
            if not o:
                v.append((q.x, q.y, h))
        f += [tuple(ids[i] for i in t) for t in tris]
    c = np.array(v)
    big = max((np.array(p[0]) for p in polys), key=lambda r: abs(_area(r)))
    mid = _middle(big)
    ob = s.mesh(name, c - [*mid, 0], f, mat, (at[0] + mid[0], at[1] + mid[1], at[2]), smooth=50)
    return ob


def _middle(r):
    """A point well inside an outline (for labels): the grid point farthest from the border."""
    lo, hi = r.min(0), r.max(0)
    best, arg = -1, r.mean(0)
    for x in np.linspace(lo[0], hi[0], 24):
        for y in np.linspace(lo[1], hi[1], 24):
            d = np.hypot(r[:, 0] - x, r[:, 1] - y).min()
            if d > best and _inside((x, y), r):
                best, arg = d, np.array((x, y))
    return arg


def regions(s, height=400., within=None, detail=None, h=3., gap=.6, edge=.5, mat='plastic matt #DDE1E4', at=(0, 0, 0), islands=.02, names='short'):
    """Korea as separate solid pieces {name: object}, `height` studio units from north to south, upright on the picture (north = away from the camera).
    Without within: the 16 시·도 (borders of October 2026: 광주 and 전남 are one, 전남광주통합특별시). within='서울' (or a list, or 'all'): its 시·군·구, named '강남구', or '서울 중구' where a name exists twice.
    h: one thickness, or a function/dict name -> height (0 leaves the piece out). islands: smaller parts than this share of a piece are left out (they would become needles); base() shows them all, 독도 too."""
    rows = _areas('korea')
    short = lambda n: SHORT.get(n, n) if names == 'short' else n
    if within is None:
        groups = {}
        for c, n, p, pn, polys in rows:
            groups.setdefault(short(pn), []).extend(polys)
        groups = {k: _dissolve(v) for k, v in groups.items()}
    else:
        want = [within] if isinstance(within, str) else list(within)
        hit = [r for r in rows if want == ['all'] or r[3] in want or SHORT[r[3]] in want]
        if not hit:
            merged = any(str(w)[:2] in ('광주', '전남', '전라') for w in want)
            raise ValueError(f'unknown {within!r}; ' + ("since July 2026 both are one: within='전남광주'; its pieces are named by 시·군·구" if merged else 'one of ' + ', '.join(SHORT.values())))
        count = {}
        for r in hit:
            count[r[1]] = count.get(r[1], 0) + 1
        groups = {(r[1] if count[r[1]] == 1 else f'{SHORT[r[3]]} {r[1]}'): r[4] for r in hit}
    return _place(s, groups, height, detail, h, gap, edge, mat, at, islands)


def _place(s, groups, height, detail, h, gap, edge, mat, at, islands):
    big = np.concatenate([p[0] for v in groups.values() for p in v if abs(_area(p[0])) > .02 * max(abs(_area(q[0])) for q in v)])
    lo, hi = big.min(0).astype(float), big.max(0).astype(float)
    k = height / (hi[1] - lo[1])
    mid = (lo + hi) / 2
    keys = list(groups)
    small = _simpler([groups[q] for q in keys], (detail or height / 230) / k)
    out = {}
    s._map = lambda x, y: ((x - mid[0]) * k + at[0], (y - mid[1]) * k + at[1])
    for q, polys in zip(keys, small):
        z = h(q) if callable(h) else h.get(q, 0) if isinstance(h, dict) else h
        if not z or not polys:
            continue
        most = max(abs(_area(p[0])) for p in polys)
        polys = [[(r - mid) * k for r in p] for p in polys if abs(_area(p[0])) >= islands * most and abs(_area(p[0])) * k * k > (2 * gap) ** 2]
        out[q] = _slab(s, q, polys, z, min(edge, z * .45), gap / 2, mat, at)
    return out


def base(s, height=400., within=None, h=2., mat='plastic matt #F2F1ED', at=(0, 0, 0), islets=15.):
    """The whole country (or the part) as one thin plate, the ground on which regions() stand. Same place and scale as regions() with the same height.
    Islands under `islets` km² are left out because they turn into crumbs at this size; 울릉도 and 독도 always stay (독도 as a dot larger than true, it would vanish)."""
    rows = _areas('korea')
    if within:
        want = [within] if isinstance(within, str) else list(within)
        rows = [r for r in rows if SHORT[r[3]] in want or r[3] in want]
        if not rows:
            raise ValueError(f'unknown {within!r}; the same names as in regions()')
    by = {}
    for r in rows:
        by.setdefault(r[3], []).extend(r[4])
    one = _dissolve([p for r in rows for p in r[4] if r[1] == '울릉군' or abs(_area(p[0])) > islets * 1e4])
    # the frame must be the one of regions(): measured on the big parts of every piece
    groups = {k: _dissolve(v) for k, v in by.items()} if not within else {r[1] + r[0]: r[4] for r in rows}
    big = np.concatenate([p[0] for v in groups.values() for p in v if abs(_area(p[0])) > .02 * max(abs(_area(q[0])) for q in v)])
    lo, hi = big.min(0).astype(float), big.max(0).astype(float)
    k, mid = height / (hi[1] - lo[1]), (lo + hi) / 2
    one = _simpler([one], height / 300 / k)[0]
    for a in (next(r for r in rows if r[1] == '울릉군')[4] if any(r[1] == '울릉군' for r in rows) else []):
        c, w = a[0].mean(0), np.ptp(a[0], 0).max()
        if w * k < height / 160 and not any(_inside(c, p[0]) for p in one):    # 독도 would be smaller than a pixel: drawn as a small dot
            one.append([c + height / 320 / k * np.array([[math.cos(q), math.sin(q)] for q in np.linspace(0, 2 * math.pi, 14, endpoint=False)])])
    return _slab(s, '바탕 지도', [[(r - mid) * k for r in p] for p in one], h, h * .3, 0, mat, at)


def scale(values, tallest):
    """fn(value) -> height; zero is zero, the value farthest from zero is `tallest` long, negative values go down. The only scale a chart with columns may have."""
    top = max((abs(v) for v in (values.values() if isinstance(values, dict) else values)), default=0)
    return lambda v: v * tallest / top if top else 0.


def rise(s, things, time, each=.06, ease='land'):
    """Pieces or columns come up through the floor, one after the other, to their exact height. things: dict or list, in the order in which they should appear."""
    obs = list(things.values() if isinstance(things, dict) else things)
    for i, o in enumerate(obs):
        s.move(o, (time[0] + i * each, time[1] + i * each), frm=(0, 0, -s.bounds(o)[1][2] * 1.02), ease=ease)
    return obs


# ---- words in the scene ----
def tag(s, words, at, size=8., mat='flat #1B1F24', turn=0, tilt=0, font='Bold', depth=None, align='center', time=None):
    """Lettering that stands at a point and faces the camera (turn = the camera's turn, tilt = lean back, about the camera's up). time: comes up then."""
    ob = s.text(words, size, size * .06 if depth is None else depth, font, at, mat, align, track=-1)
    ob.rotation_euler = (-math.radians(tilt), 0, math.radians(turn))
    ob.visible_shadow = False
    if time is not None:
        s.grow(ob, (time, time + .5), ease='land')
    return ob


def ticks(top, n=4, low=0):
    """Round axis steps through zero: [0, 50, 100, 150], with low=-30 from below zero."""
    span = max(top, 0) - min(low, 0)
    if span <= 0:
        return [0.]
    raw = span / n
    e = 10. ** math.floor(math.log10(raw))
    step = next(m * e for m in (1, 2, 2.5, 5, 10) if m * e >= raw * .999)
    return [round(i * step, 12) for i in range(-math.ceil(-min(low, 0) / step - 1e-9), math.ceil(max(top, 0) / step - 1e-9) + 1)]


def decimals(values):
    """How many places the numbers have, so that none of them is written rounded: [3.2, 3.45, 7] -> 2."""
    return max((max(0, -Decimal(repr(round(float(v), 9))).normalize().as_tuple().exponent) for v in values), default=0)


def _ems(words):
    """Width of lettering in its own size, estimated: Hangul .9, figures and Latin .6."""
    return max(sum(.9 if ord(c) > 0x2E7F else .3 if c in ' .,\'|il' else .62 for c in line) for line in words.split('\n'))


def _lines(name, room, most=3):
    """A long name in up to `most` lines, broken between words only."""
    out = []
    for w in str(name).split():
        if out and (_ems(out[-1] + ' ' + w) <= room or len(out) == most):
            out[-1] += ' ' + w
        else:
            out.append(w)
    return '\n'.join(out)


def bars(s, rows, tallest=120., wide=22., pitch=34., deep=None, highlight=None, mat='plastic matt #C9CED6', accent='plastic matt #F0523D', below='plastic matt #6F7F96', unit='', size=8.,
         ink='#2A2F36', grid=True, fmt=None, turn=0, tilt=0, r=3., rises=None, font='Bold'):
    """A column chart: rows [('1분기', 128), ...]. Zero line, thin height lines behind with their numbers, the value on top of every column, one column in the strong colour (the largest, or highlight='name').
    The numbers are written as they are, all with the decimals the data need; fmt='{:,.0f}' only to round on purpose. Negative values hang under the zero line in the colour `below`, their number under them.
    Names stand upright in front, on a low plinth, so that no column hides them however low the camera is (tilt=55 and more, a view from above: they lie on the ground); beside negative columns they stand at the zero line.
    Long names break into lines, and the columns stand farther apart than `pitch` when names or numbers need it.
    turn/tilt: the camera's turn and up, so that the words face it. rises=(from, to): they come up then, the numbers after them. Gives {'bars': [...], 'zero': height of the zero line, 'all': group}."""
    rows = [(str(k), v) for k, v in rows]
    bad = [k for k, v in rows if not isinstance(v, (int, float, Decimal)) or v != v or abs(v) == math.inf]
    if not rows or bad:
        raise ValueError(f"no number for {', '.join(bad)}: leave a missing value out and say so in the picture, do not draw it as 0" if bad else 'no rows')
    vals = [float(v) for _, v in rows]
    deep, up, places = deep or wide, scale([max(vals + [0]) - min(vals + [0])], tallest), decimals(vals)
    write = (lambda v: fmt.format(v)) if fmt else lambda v: f'{v:,.{places}f}'
    best = max(vals) if max(vals) > 0 and (len(vals) == 1 or max(vals) > min(vals)) else None      # nothing stands out when all are the same
    hots = [k == highlight or (highlight is None and v == best) for (k, _), v in zip(rows, vals)]
    names = [_lines(k, pitch * .94 / size) for k, _ in rows]
    small = max(.8, min(.95, pitch * .94 / size / max(map(_ems, names))))                 # a little smaller first, then more room
    pitch = max(pitch, max(map(_ems, names)) * small * size / .94, *(_ems(write(v)) * size * (1.35 if h else 1.1) for v, h in zip(vals, hots)))
    names = [_lines(k, pitch * .94 / size / small) for k, _ in rows]                       # with the room there is now
    neg, most, flat_ = min(vals) < 0, max(k.count('\n') for k in names), not any(vals)
    high = (1.35 * most + 1.75) * small * size                              # a name with its air
    foot = 0. if neg or tilt >= 55 else high                                # the low plinth that carries the names
    zero = max(size * 2.1 - up(min(vals)), high + size * .3) if neg else foot
    n, out, words = len(rows), [], []
    x0, x1 = -(len(rows) / 2) * pitch, (len(rows) / 2) * pitch
    for i, ((name, _), v, hot, lines) in enumerate(zip(rows, vals, hots, names)):
        x, h = (i - (n - 1) / 2) * pitch, abs(up(v))
        paint = accent if hot else below if v < 0 else mat
        if v >= 0:
            e = min(.6 if neg else 1.2, h * .3)                         # the lower rounding lies in the floor or the zero plate: what is seen is exactly h
            b = s.box(name, wide, deep, max(h, .01) + e, (x, 0, zero - e), r=r, edge=e, mat=paint)
        else:                                                         # hangs, begins inside the zero plate
            long = max(h - .3, .01)
            b = s.put(s.box(name, wide, deep, long, r=r, edge=min(1.2, long * .3), mat=paint), (x, 0, zero - .3), (180, 0, 0))
        out.append(b)
        t = rises and rises[0] + i * .12
        big = size * (1.25 if hot else 1)
        words.append(tag(s, write(v), (x, -deep / 2 + 1, zero + up(v) + (size * .7 if v >= 0 else -big * 1.25)), big, f'flat {ink}', turn, tilt, 'ExtraBold' if hot else font, time=rises and t + (rises[1] - rises[0]) * .75))
        if neg:                                                       # on the free side of the zero line: below a column that rises, above one that hangs
            down = lines.count('\n') * 1.35 * small * size
            words.append(tag(s, lines, (x, -deep / 2 - 2.2, zero - 1.35 * small * size if v >= 0 else zero + .85 * small * size + down), size * small, f'flat {ink}', font='SemiBold'))
        elif foot:
            words.append(tag(s, lines, (x, -deep / 2 - 3.6, foot - 1.25 * small * size), size * small, f'flat {ink}', font='SemiBold'))
        else:
            words.append(tag(s, lines, (x + math.tan(math.radians(turn)) * (deep / 2 + size * 2.6), -deep / 2 - size * 2.6, .3), size * small, f'flat {ink}', turn, max(tilt, 55), 'SemiBold'))
        if rises and neg:
            s.grow(b, (t, rises[1] + i * .12), frm=(1, 1, .001), ease='land')
    if rises and not neg:
        rise(s, out, rises, .12)
    if foot:
        words.append(s.box('받침', x1 - x0, deep + 6, foot, edge=1., mat='plastic matt #F4F5F7'))
    if neg:
        words.append(s.box('영점', x1 - x0, deep + 3, .6, (0, 0, zero - .6), edge=.1, mat='plastic matt #F4F5F7'))
    if grid:
        marks = ticks(max(vals), low=min(vals))
        if flat_:                                                     # nothing but zeros: the empty field of a chart, without numbers that nobody measured
            for h in (.25, .5, .75):
                line = s.mesh('눈금', [(x0, 0, -.12), (x1, 0, -.12), (x1, 0, .12), (x0, 0, .12)], [(0, 1, 2, 3)], 'flat #B9BEC5', (0, deep / 2 + 5, zero + h * tallest), smooth=0)
                line.visible_shadow = False
                words.append(line)
        axis = decimals(marks)
        for v in marks:
            z = zero + up(v)
            if abs(up(v)) > tallest * 1.12 or z < 0:
                continue
            line = s.mesh('눈금', [(x0, 0, z - .12), (x1, 0, z - .12), (x1, 0, z + .12), (x0, 0, z + .12)], [(0, 1, 2, 3)], 'flat #7C838C' if v == 0 else 'flat #B9BEC5', (0, deep / 2 + 5, 0), smooth=0)
            line.visible_shadow = False
            words.append(line)
            words.append(tag(s, f'{v:,.{axis}f}' + (f' {unit}' if v == 0 and unit else ''), (x0 - 2, deep / 2 + 5, z - size * .3), size * .82, 'flat #666D76', turn, 0, 'Medium', align='right'))
    return {'bars': out, 'words': words, 'zero': zero, 'all': s.group('그래프', *out, *words, at=(0, 0, 0))}


# ---- the ground of the earth ----
def _tile(s, z, x, y):
    path = s.work('cache', f'terrarium_{z}_{x}_{y}.png')
    if not os.path.exists(path):
        with urllib.request.urlopen(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png', timeout=60) as r:
            data = r.read()
        with open(path, 'wb') as f:
            f.write(data)
    from output import pixels
    a = np.round(pixels(path)[..., :3] * 255)
    return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768


def heights(s, lat, lon, km, grid=700):
    """Metres above the sea on a grid of km (east-west, north-south) around a place: ((grid rows from the north), fn(lat, lon) -> (0..1, 0..1))."""
    w, d = km if isinstance(km, (tuple, list)) else (km, km)
    mpp = max(w, d) * 1000 / grid
    z = int(min(14, max(4, round(math.log2(156543 * math.cos(math.radians(lat)) / mpp)))))
    n = 256 * 2 ** z
    px = lambda lo: (lo + 180) / 360 * n
    py = lambda la: (1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * n
    m = 156543.034 * math.cos(math.radians(lat)) / 2 ** z                  # metres in one pixel here
    cx, cy, rx, ry = px(lon), py(lat), w * 500 / m, d * 500 / m
    x0, x1, y0, y1 = (int(v // 256) for v in (cx - rx, cx + rx + 1, cy - ry, cy + ry + 1))
    print(f'· terrain: {(x1 - x0 + 1) * (y1 - y0 + 1)} tiles at zoom {z}', flush=True)
    big = np.concatenate([np.concatenate([_tile(s, z, x, y) for x in range(x0, x1 + 1)], 1) for y in range(y0, y1 + 1)], 0)
    gx, gy = (grid, max(2, round(grid * d / w))) if w >= d else (max(2, round(grid * w / d)), grid)
    X, Y = np.meshgrid(np.linspace(cx - rx, cx + rx, gx) - x0 * 256 - .5, np.linspace(cy - ry, cy + ry, gy) - y0 * 256 - .5)
    X, Y = np.clip(X, 0, big.shape[1] - 2), np.clip(Y, 0, big.shape[0] - 2)
    i, j = X.astype(int), Y.astype(int)
    a, b = X - i, Y - j
    h = big[j, i] * (1 - a) * (1 - b) + big[j, i + 1] * a * (1 - b) + big[j + 1, i] * (1 - a) * b + big[j + 1, i + 1] * a * b
    return h, lambda la, lo: ((px(lo) - cx + rx) / (2 * rx), (py(la) - cy + ry) / (2 * ry))


class Ground:
    """A piece of land. at(lat, lon, lift) -> point on it in studio units; path([(lat, lon) ...]) -> points of a way lying on it."""

    def __init__(self, ob, h, uv, w, d, k, low, foot):
        self.ob, self.h, self.uv, self.w, self.d, self.k, self.low, self.foot = ob, h, uv, w, d, k, low, foot

    def z(self, u, v):
        n, m = self.h.shape
        x, y = min(m - 1.001, max(0, u * (m - 1))), min(n - 1.001, max(0, v * (n - 1)))
        i, j = int(x), int(y)
        a, b, h = x - i, y - j, self.h
        return (h[j, i] * (1 - a) + h[j, i + 1] * a) * (1 - b) + (h[j + 1, i] * (1 - a) + h[j + 1, i + 1] * a) * b

    def at(self, lat, lon, lift=0):
        u, v = self.uv(lat, lon)
        if not (0 <= u <= 1 and 0 <= v <= 1):
            raise ValueError(f'({lat}, {lon}) lies outside this piece of land: move its middle or make km larger')
        return ((u - .5) * self.w, (.5 - v) * self.d, self.foot + (self.z(u, v) - self.low) * self.k + lift)

    def path(self, points, lift=0, step=None):
        out = []
        for a, b in zip(points, points[1:]):
            n = max(2, int(math.dist(a, b) * 111 / (step or .03)))
            out += [self.at(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, lift) for i in range(n)]
        return out + [self.at(*points[-1], lift)]


LAND = {'model': [(0, '#F1EEE8'), (1, '#FBFAF7')], 'green': [(0, '#7FA06A'), (.25, '#5E8752'), (.55, '#6F7F55'), (.8, '#9A8F74'), (1, '#CFC8BA')],
        'relief': [(0, '#5F8F6B'), (.18, '#9DB580'), (.4, '#DCCB94'), (.65, '#BE8E62'), (.85, '#94705E'), (1, '#F3EFEA')], 'ink': [(0, '#101B2B'), (.5, '#1E3A57'), (1, '#6FA7C7')]}


def terrain(s, lat, lon, km, width=300., look='relief', exaggerate=1., sea=True, foot=14., grid=700, lines=0):
    """Real land around a place from open elevation data (fetched once): km = side, or (east-west, north-south). look: relief, green, model (white), ink, or [(0..1, colour) ...].
    exaggerate: how many times higher than true; say it in the picture when it isn't 1. lines: contour every so many metres. Gives a Ground."""
    h, uv = heights(s, lat, lon, km, grid)
    n, m = h.shape
    wk = km[0] if isinstance(km, (tuple, list)) else km
    k = width / (wk * 1000) * exaggerate
    d = width * (n - 1) / (m - 1)
    if sea:
        from perspective import blur
        land = blur((h > .5).astype(float), 2.) > .5                         # the shore in the data is a staircase with crumbs
        h = np.where(land, np.maximum(h, .4 / k), -.8 / k if not land.all() else h)
    low = float(min(0, h.min()) if sea and h.min() <= 0 else h.min())
    X, Y = np.meshgrid(np.linspace(-width / 2, width / 2, m), np.linspace(d / 2, -d / 2, n))
    Z = foot + (h - low) * k
    v = np.stack([X, Y, Z], -1).reshape(-1, 3)
    i = np.arange(n * m).reshape(n, m)
    f = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1).reshape(-1, 4)
    rim = np.concatenate([i[-1, :-1], i[:0:-1, -1], i[0, :0:-1], i[:-1, 0]])
    low_ring = v[rim].copy()
    low_ring[:, 2] = 0
    a, L = np.arange(len(rim)), len(rim)
    j = (a + 1) % L
    side = np.stack([len(v) + a, len(v) + j, rim[j], rim[a]], -1)
    ob = s.mesh('땅', np.concatenate([v, low_ring]), f.tolist() + side.tolist() + [tuple(range(len(v) + L - 1, len(v) - 1, -1))], None, smooth=0)
    fl = np.zeros(len(ob.data.polygons), bool)
    fl[:len(f)] = True
    ob.data.polygons.foreach_set('use_smooth', fl)
    stops = LAND[look] if isinstance(look, str) else look
    x = s.mat('backdrop', bump=1).copy()
    N = Nodes(x.node_tree)
    z = N('SeparateXYZ', Vector=N('TexCoord').outputs['Object']).outputs[2]
    metre = N.math('ADD', N.math('MULTIPLY', N.math('SUBTRACT', z, foot * s.u), 1 / (k * s.u)), low)
    col = N.ramp(N.map(metre, max(0, low), float(h.max()), 0, 1, False), stops)
    steep = N('SeparateXYZ', Vector=N('NewGeometry').outputs['Normal']).outputs[2]
    if look != 'model':
        col = N.mix(N.map(steep, .9, .5), col, N.mix(.45, col, '#6E6258'))
    if lines:
        q = N.math('FRACT', N.math('ADD', N.math('DIVIDE', metre, lines), .5))
        near = N.math('MULTIPLY', N.math('ABSOLUTE', N.math('SUBTRACT', q, .5)), lines * k)
        col = N.mix(N.math('MULTIPLY', N.map(near, .10, .22, 1, 0), .55), col, '#2B2B2B')
    cut = N.math('LESS_THAN', N.math('ABSOLUTE', steep), .02)
    strata = N.ramp(N('TexNoise', Vector=N('Mapping', Vector=N('TexCoord').outputs['Object'], Scale=(.1, .1, 1)).outputs[0], Scale=.35 / s.mm, Detail=3.).outputs[0], [(.35, '#8B7763'), (.5, '#A08C76'), (.65, '#75624F')])
    p = shader(x)
    N.put(p, 'Base_Color', N.mix(cut, col, strata if look not in ('model', 'ink') else N.mix(.5, col, stops[0][1])))
    N.put(p, 'Roughness', .85)
    ob.data.materials.append(x)
    g = Ground(ob, h, uv, width, d, k, low, foot)
    if sea and low < 0:
        z0 = foot + (0 - low) * k
        g.sea = s.plate('바다', [(-width / 2, -d / 2), (width / 2, -d / 2), (width / 2, d / 2), (-width / 2, d / 2)], z0 - .3, (0, 0, .15), 'acrylic gloss #2C6E8F' if look != 'model' else 'acrylic gloss #D5E1E6', edge=.05)
        g.sea.scale = (.9995, .9995, 1)
    return g


# ---- the whole earth ----
def _mask(w, h, codes=None):
    """Land (or some countries) as coverage 0..1 on a map of w x h, north on top, lon -180 at the left."""
    out = np.zeros((h, w), 'f')
    for iso, _, ko, polys in _areas('world'):
        if codes is not None and iso not in codes and ko not in codes:
            continue
        for p in polys:
            hit = np.zeros((h, w + 1), 'f')
            y_all = []
            for r in p:
                x, y = (r[:, 0] / 100 + 180) / 360 * w, (90 - r[:, 1] / 100) / 180 * h
                x2, y2 = np.roll(x, -1), np.roll(y, -1)
                for a, b, c, d in zip(x, y, x2, y2):
                    if b == d:
                        continue
                    sgn = 1 if d > b else -1
                    lo, hi = min(b, d), max(b, d)
                    rows = np.arange(max(0, math.ceil(lo - .5)), min(h - 1, math.ceil(hi - .5) - 1) + 1)
                    if len(rows):
                        q = np.clip(a + (rows + .5 - b) * (c - a) / (d - b), 0, w - .001)
                        i = q.astype(int)
                        np.add.at(hit, (rows, i), sgn * (1 - (q - i)))
                        np.add.at(hit, (rows, i + 1), sgn * (q - i))
                y_all += [y.min(), y.max()]
            a, b = max(0, int(min(y_all)) - 1), min(h, int(max(y_all)) + 2)
            out[a:b] = np.maximum(out[a:b], np.clip(np.abs(np.cumsum(hit[a:b], 1)[:, :w]), 0, 1))
    return out


def on_globe(d, lat, lon, lift=0.):
    """Point on (or lift above) a globe of diameter d, counted from the globe's middle: give what stands there the globe as parent, then it turns with it. lon 0 faces the camera, east is right."""
    a, b, r = math.radians(lat), math.radians(lon), d / 2 + lift
    return Vector((r * math.cos(a) * math.sin(b), -r * math.cos(a) * math.cos(b), r * math.sin(a)))


def globe(s, d=200., sea='#20405E', land='#E9E3D6', marked=None, accent='#F0523D', look='solid', picture=None, relief=.35):
    """The earth as an object with its middle as pivot: turn it with s.spin or put(turn=-127) to bring Korea (lon 127) to the front. marked: countries in the accent colour (ISO code or Korean name).
    look 'solid' (painted, land slightly raised) or 'dots'. picture: an equirectangular photo of the earth instead (NASA Blue Marble, public domain)."""
    a = np.linspace(-math.pi / 2, math.pi / 2, 181)
    ob = s.lathe('지구', [(d / 2 * math.cos(t), d / 2 * math.sin(t)) for t in a], (0, 0, d / 2), None, seg=360)
    x = s.mat('ceramic matt' if look == 'dots' else 'plastic soft #FFFFFF').copy()
    ob.data.materials.append(x)
    n, p = Nodes(x.node_tree), shader(x)
    if picture:
        img = bpy.data.images.load(os.path.abspath(picture), check_existing=True)
    else:
        w = 6144 if look == 'solid' else 1536
        m = _mask(w, w // 2)
        if look == 'dots':
            q = np.arange(26000) + .5
            la, lo = np.degrees(np.arcsin(1 - 2 * q / len(q))), (np.degrees(np.pi * (1 + 5 ** .5) * q) + 180) % 360 - 180
            hit = m[np.clip(((90 - la) / 180 * w / 2).astype(int), 0, w // 2 - 1), np.clip(((lo + 180) / 360 * w).astype(int), 0, w - 1)] > .5
            P = np.array([on_globe(d, a_, b_, .05) for a_, b_ in zip(la[hit], lo[hit])])
            from effects import swarm
            dot = s.cyl('점', d * .0068, d * .0012, mat=f'plastic matt {land}', edge=d * .0003)
            R = np.stack([np.zeros(hit.sum()), 90 - la[hit], lo[hit] - 90], 1)
            sw = swarm(s, '육지', dot, lambda t: (P, np.ones(len(P)), R))
            sw.parent, sw.location = ob, (0, 0, 0)
            n.put(p, 'Base_Color', lin(sea))
            return ob
        col = np.array(lin(sea)[:3]) * (1 - m[..., None]) + np.array(lin(land)[:3]) * m[..., None]
        if marked:
            k = _mask(w, w // 2, [marked] if isinstance(marked, str) else marked)[..., None]
            col = col * (1 - k) + np.array(lin(accent)[:3]) * k
        img = bpy.data.images.new('지구', w, w // 2, float_buffer=False)
        srgb = np.where(col <= .0031308, col * 12.92, 1.055 * np.maximum(col, 1e-9) ** (1 / 2.4) - .055)
        img.pixels.foreach_set(np.concatenate([srgb, m[..., None]], 2)[::-1].astype('f').ravel())
        img.alpha_mode = 'CHANNEL_PACKED'
        img.pack()
    v = n('SeparateXYZ', Vector=n('TexCoord').outputs['Object'])
    lon = n.math('ADD', n.math('DIVIDE', n.math('ARCTAN2', v.outputs[0], n.math('MULTIPLY', v.outputs[1], -1)), 2 * math.pi), .5)
    lat = n.math('ADD', n.math('DIVIDE', n.math('ARCSINE', n.math('DIVIDE', v.outputs[2], d / 2 * s.u, clamp=False)), math.pi), .5)
    tex = n('TexImage', Vector=n('CombineXYZ', X=lon, Y=lat).outputs[0], image=img, interpolation='Cubic', extension='EXTEND')
    n.put(p, 'Base_Color', tex.outputs[0])
    if not picture:
        n.put(p, 'Roughness', n.mixf(tex.outputs[1], .28, .6))
        if relief:
            n.put(p, 'Normal', n('Bump', Height=tex.outputs[1], Distance=relief * s.u * d / 200, Strength=1.).outputs[0])
    return ob


def arc(d, a, b, high=.22, n=64):
    """Points of the shortest way over a globe of diameter d from a=(lat, lon) to b, rising in the middle. For effects.draw() and effects.along(). Counted from the globe's middle: line.parent = globe."""
    p, q = (on_globe(2, *v) for v in (a, b))
    w = p.angle(q)
    lift = high * d / 2 * min(1.6, w / .9)
    out = []
    for t in np.linspace(0, 1, n):
        v = (p * math.sin((1 - t) * w) + q * math.sin(t * w)) / math.sin(w)
        out.append(tuple(v * (d / 2 + lift * 4 * t * (1 - t))))
    return out
