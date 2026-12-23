"""Advice after saving: things a colleague would point out. Never stops anything."""
import math

from arch import outline
from canvas import area, bounds, inside, paths, place, points, rect, text_box

LOOSE = ('chair', 'chair_office', 'stool', 'stage', 'screen', 'partition_screen')      # may stand under, on or against other things


def _shrunk(d, k=.12):
    b = text_box(d)
    cx, cy = sum(p[0] for p in b) / 4, sum(p[1] for p in b) / 4
    return [(p[0] + (cx - p[0]) * k, p[1] + (cy - p[1]) * k) for p in b]


def _cross(a, b, c, d):
    s = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])       # noqa: E731
    return s(a, b, c) * s(a, b, d) < 0 and s(c, d, a) * s(c, d, b) < 0


def _meet(p, q):
    """Two convex polygons overlap (separating axis)."""
    for poly in (p, q):
        for i, b in enumerate(poly):
            a = poly[i - 1]
            n = (a[1] - b[1], b[0] - a[0])
            u = [n[0] * r[0] + n[1] * r[1] for r in p]
            v = [n[0] * r[0] + n[1] * r[1] for r in q]
            if max(u) <= min(v) or max(v) <= min(u):
                return False
    return True


def _apart(a, b):
    return a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1]


def _texts(items):
    out = []
    for d in items:
        if d['k'] == 'text' and d['s'].strip():
            out.append((d, d))
        elif d['k'] == 'dim':
            out.append((d['label'], d))
    return out


def text_notes(items):
    """Texts on texts and lines through texts."""
    out = []
    T = [(t, o, _shrunk(t)) for t, o in _texts(items)]
    B = [bounds(q) for _, _, q in T]
    for i in range(len(T)):
        for j in range(i):
            if not _apart(B[i], B[j]) and _meet(T[i][2], T[j][2]) and T[i][0]['s'] != T[j][0]['s']:
                out.append(f"글자 겹침: '{T[j][0]['s']}' / '{T[i][0]['s']}'")
    lines = []
    for d in items:
        if d['k'] in ('text', 'fill', 'mask', 'raw', 'leader', 'under') or d.get('layer') in ('fill', 'base', 'above', 'route', 'zone') or d.get('ghost') or (d.get('lw') or 1) < .1:
            continue
        for ps, closed in paths(d):
            if ps:
                lines.append((bounds(ps), ps + ps[:1] if closed else ps, d))
    for (t, o, q), b in zip(T, B):
        if t.get('mask'):
            continue
        for lb, ps, d in lines:
            if d is o or _apart(b, lb) or (d['k'] == 'insert' and d.get('name') == 'light_panel'):
                continue
            if any(_cross(ps[k], ps[k + 1], q[m - 1], q[m]) for k in range(len(ps) - 1) for m in range(4)):
                out.append(f"글자 '{t['s'].splitlines()[0]}' 위로 선이 지나감 ({d.get('name') or d['layer']})")
                break
    return out


def _foot(d):
    x0, y0, x1, y1 = d['sym'].box
    m = 25
    return [place(p, *d['at'], d['rot'], d['sx'], d['sy']) for p in rect(x0 + m, y0 + m, x1 - x0 - 2 * m, y1 - y0 - 2 * m)]


def plan_notes(v):
    """Furniture through walls or into each other, blocked doors, unnamed rooms."""
    out = []
    solid = [d for d in v.items if not callable(d) and d['k'] == 'insert' and not d['pscale'] and not d['ghost'] and d['layer'] in ('furn', 'equip', 'sanitary') and d['name'] not in LOOSE]
    feet = [(d, _foot(d)) for d in solid]
    at = lambda q: f"({sum(p[0] for p in q) / 4:.0f}, {sum(p[1] for p in q) / 4:.0f})"      # noqa: E731
    walls = [p for k, p, g in v._quads() if not g]
    for i, (d, q) in enumerate(feet):
        if any(_meet(q, w) for w in walls):
            out.append(f"{d['sym'].label} {at(q)}가 벽에 걸림")
        for e, r in feet[:i]:
            if _meet(q, r):
                out.append(f"{d['sym'].label} {at(q)}와 {e['sym'].label} {at(r)}가 겹침")
    for d in v.items:
        if callable(d) or d.get('name') != 'door' or 'leaf' not in d or d['ghost']:
            continue
        w, L = d['sym'].box[2] - d['sym'].box[0], d['leaf']
        x0 = d['sym'].box[0]
        sweep = [place((x0 + L * f * math.cos(a), L * f * math.sin(a)), *d['at'], d['rot'], d['sx'], d['sy']) for f in (.4, .7, .96) for a in (.1, .45, .8, 1.15, 1.5)]
        if L < w * .6:
            sweep += [place((x0 + w - L * f * math.cos(a), L * f * math.sin(a)), *d['at'], d['rot'], d['sx'], d['sy']) for f in (.4, .7, .96) for a in (.1, .45, .8, 1.15, 1.5)]
        hit = next((e for e, q in feet if any(inside(p, q) for p in sweep)), None)
        if hit:
            out.append(f"문 ({d['at'][0]:.0f}, {d['at'][1]:.0f})이 열릴 때 {hit['sym'].label}에 걸림")
    if v.rooms and v.walls:
        for s in v._spaces()[0]:
            a = abs(area(s)) / 1e6
            if a > 3 and not any(inside(((r.poly[0][0] + r.poly[1][0]) / 2, (r.poly[0][1] + r.poly[1][1]) / 2), s) or bounds(s) == bounds(r.poly) or all(inside(p, s) for p in r.poly[:1]) for r in v.rooms):
                b = bounds(s)
                out.append(f'이름 없는 공간 {a:.1f}㎡ (가운데 {(b[0] + b[2]) / 2:.0f}, {(b[1] + b[3]) / 2:.0f})')
    if any(o.get('off') for o in v.opens):
        out.append('문·창이 벽 끝을 벗어남: ' + ', '.join(f"({o['at'][0]:.0f}, {o['at'][1]:.0f})" for o in v.opens if o.get('off')))
    out += [f"'{r.name}'과 '{r.shared.name}'은 벽 없이 이어진 한 공간이라 면적을 한 번만 셈: 나누려면 v.divide(...)" for r in v.rooms if r.shared]
    sizes = {}
    for tag, kind, w, _ in v.doors:
        if tag:
            sizes.setdefault(tag, set()).add((kind, w))
    out += [f'창호 번호 {t}가 서로 다른 크기·종류에 쓰임' for t, q in sizes.items() if len(q) > 1]
    if v.walls and v.sheet.block != 'poster' and not v.levels and not any(callable(d) and d.__qualname__.startswith('View.dim.') for d in v.items) and not all(w['ghost'] for w in v.walls):
        out.append('전체 치수가 없음: v.dims(...)')
    return out


def advice(d):
    out = []
    for s in d.sheets:
        got = []
        for v in s.tight:
            q = v.rect
            need = f'({q[2]:.0f}×{q[3]:.0f} mm 필요)'
            got.append(f"'{v.title}'이 자리에 안 맞음{need}: " + ('도면을 두 장으로 나누거나 표를 다른 장으로 옮기거나 큰 용지' if v.nts else f'1/{v.scale:g}보다 작은 축척이나 큰 용지, 또는 표를 다른 장으로'))
        got += [f"'{v.title}'의 글자가 {h:.1f} mm로 작게 인쇄됨: 두 장으로 나누거나 큰 용지" for v, h in s.small]
        if s.hint and s.views[0].scale / s.hint > 1.19:
            got.append(f'표 일부를 다음 장으로 옮기면 1/{s.hint:g}로 더 크게 그릴 수 있음(지금 1/{s.views[0].scale:g})')
        if s.lost:
            got.append('표와 주기가 한 장에 다 들어가지 않음: 일부를 다음 장으로 옮길 것')
        got += text_notes([q for q in s.flat if q['layer'] != 'frame'])
        for v in s.views:
            got += [f"'{n}' 이름을 놓을 빈자리가 없음: 가구를 옮기거나 더 큰 축척, 또는 h=를 줄일 것" for n in v.crowd[v.U]] + text_notes(v.resolved(v.U)) + plan_notes(v)
            for q in v.resolved(v.U):
                if q['k'] == 'dim' and q['text'] and '<>' not in str(q['text']) and any(ch.isdigit() for ch in str(q['text'])):
                    got.append(f"치수 '{q['text']}'은 손으로 쓴 값(실제 길이와 연결 안 됨)")
        got = list(dict.fromkeys(got))
        out += [f'{s.number} {t}' for t in got[:10]] + ([f'{s.number} 외 {len(got) - 10}건'] if len(got) > 10 else [])
    return out
