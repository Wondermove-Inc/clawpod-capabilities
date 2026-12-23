#!/usr/bin/env python3
"""A drawing someone sent: say what is in it, tidy a copy, put it on a proper sheet, convert it. The original is only read.

  cadread.py report  FILE [--at 회의실 | --at X,Y]… [--gaps] [--off LAYER,…] [--units mm|cm|m|inch] [--scale N] [--png OUT.png]
      what the file holds and what is wrong with it; --at: area around that point or text, clear width and depth there
      --gaps: clear distances (aisles) between the closed shapes and to the walls
      --off: ignore these layers (furniture) when measuring; grid, dimension, text and hatch layers are ignored anyway
      --units: when the file doesn't say its unit and the guess is wrong; --scale: only for a PDF
  cadread.py tidy    FILE OUT.dwg [--units mm|cm|m] [--from mm|cm|m|inch] [--font] [--true-dims]
      copy without duplicates, texts/dimensions/hatches off layer 0, unused layers and blocks removed
      --units: converts the drawing to this unit (sizes included) when its own is known or given by --from, else only records it
      --font: all text styles to 맑은 고딕;  --true-dims: typed-over dimensions show the real length again
  cadread.py sheet   FILE OUT --title 창고평면도 [--project …] [--no A-101] [--paper A3] [--portrait] [--scale N] [--company …] [--author …] [--note …]… [--color] [--from UNIT] [--room "MEETING=회의실"]…
      the tidied drawing on a Korean sheet with title block at a real scale, dimensions and fonts in the style of the kit: OUT.dwg, OUT.dxf, OUT.pdf, PNG
      always brought to mm (from the file's own unit, or --from inch); --room: writes the Korean name with the measured area in place of that text
      (the old text stays small under it) and adds a 실별 면적표; --room 회의실 only adds the area
  cadread.py convert FILE OUT.(dwg|dxf|pdf|png) [--paper A3] [--scale N] [--color] [--version 2010] [--page N]
      a PDF as FILE needs --scale (drawn at 1/100 -> 100) to come out in real mm
"""
import argparse
import math
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from canvas import area, bounds, flat, inside, text_width                                                                            # noqa: E402
from engine import CadError, Engine, join_pdf, to_png                                                    # noqa: E402

PAPER = {'A4': (297, 210), 'A3': (420, 297), 'A2': (594, 420), 'A1': (841, 594), 'A0': (1189, 841)}
UNITS = {0: '지정 안 됨', 1: '인치', 2: '피트', 4: 'mm', 5: 'cm', 6: 'm'}
MM = {1: 25.4, 2: 304.8, 4: 1, 5: 10, 6: 1000}
KIND = {'Line': '선', 'Polyline': '폴리선', 'Circle': '원', 'Arc': '호', 'Text': '문자', 'MText': '여러 줄 문자', 'Dimension': '치수', 'Hatch': '해치', 'Block Reference': '블록', 'Spline': '곡선',
        'Ellipse': '타원', 'Leader': '지시선', 'Multileader': '지시선', 'Table': '표', 'Image': '그림', 'Viewport': '뷰포트', 'Wipeout': '가림', 'Point': '점', 'Solid': '채움', 'Donut': '채움', 'Attribute Definition': '속성'}
STANDARD_NAME = {'Text': 'G-ANNO-TEXT', 'MText': 'G-ANNO-TEXT', 'Multileader': 'G-ANNO-TEXT', 'Leader': 'G-ANNO-TEXT', 'Dimension': 'G-ANNO-DIMS', 'Hatch': 'G-PATT'}


def load(E, path, scale=None, page=1):
    p = Path(path).resolve()
    if not p.exists():
        sys.exit(f'파일이 없습니다: {p}')
    if p.suffix.lower() == '.pdf':
        E('new', metric=True)
        r = E('pdfimport', path=str(p), page=page, scale=scale or 1)
        if not r['imported']:
            sys.exit('이 PDF에는 선이 없습니다(스캔 이미지). DWG로 바꿀 수 없으니 치수를 읽어 새로 그려야 합니다.')
        return r
    try:
        return E('open', path=str(p))
    except CadError as e:
        try:
            r = E('recover', path=str(p))
            print('손상된 파일이라 복구해서 열었습니다.')
            return r
        except CadError:
            sys.exit(f'열지 못했습니다: {e}')


def entities(E, **q):
    out = []
    while True:
        r = E('entities', limit=5000, offset=len(out), **q)
        out += r['entities']
        if not r['returned'] or len(out) >= r['count']:
            return out


def xy(p):
    return p['x'], p['y']


UNIT = {'inch': 25.4, 'mm': 1, 'cm': 10, 'm': 1000}


def unit_mm(E, ext, given=None):
    """(mm per drawing unit, how we know)"""
    if given:
        return UNIT[given], f'{given} (지정한 단위)'
    u = E('getvar', name='INSUNITS')['value']
    size = max(ext[1][0] - ext[0][0], ext[1][1] - ext[0][1])
    if u in MM and not (u in (1, 2) and size > 3000):            # imperial flag on a drawing that is plainly mm
        return MM[u], f'{UNITS[u]} (파일에 적힌 단위)'
    guess = 1 if size > 2500 else 1000 if size < 120 else 0
    doors = [e['geometry']['radius'] for e in entities(E, type='Arc')]
    for b in E('blocks.list')['blocks'] if not guess else []:
        doors += [90] if re.search('door|문', b['name'], re.I) and size < 2500 else []
    if not guess:                                                # between: a door leaf is 60 to 120 cm or 24 to 48 inches
        guess = 10 if any(55 <= q <= 125 for q in doors) else 25.4 if any(22 <= q <= 50 for q in doors) else 1
        if guess == 1 and any(re.search('실|방|홀|창고|복도|room|office', q['text'], re.I) for q in E('texts', limit=300)['texts']):      # rooms: which unit makes round lengths?
            L = [math.dist(*q) for q in segments(entities(E))[:400]]
            guess = max((10, 25.4), key=lambda k: sum(abs(q * k / 10 - round(q * k / 10)) < .02 for q in L))
    name = {v: k for k, v in UNIT.items()}[guess]
    return guess, f"{name}로 추정 (파일의 단위: {UNITS.get(u, u)}, 전체 크기 {size:,.0f}; 다르면 --units로 지정)"


def length(g):
    """The real length of a dimension from its points; the stored value may be missing."""
    kind, a, b = g['kind'], xy(g['p13']), xy(g['p14'])
    if isinstance(kind, dict) and 'linear' in kind:
        t = kind['linear'].get('rotation') or 0                  # radians
        return abs((b[0] - a[0]) * math.cos(t) + (b[1] - a[1]) * math.sin(t))
    if 'aligned' in kind:
        return math.dist(a, b)
    if 'angular' in str(kind):
        return math.degrees(g['measurement'])
    return g['measurement']


# lines that are no walls, whoever drew them
NOT_WALL = re.compile(r'GRID|CENTER|CNTR|CEN$|AXIS|DIM|HATCH|PATT|TEXT|중심|통심|치수|문자|해치|VIEWPORT|DEFPOINTS', re.I)


# feet, inches, fraction: 40'-0", 25', 12'-6 1/2", 6", 3/4"
FEET = re.compile(r'''(?:(\d+(?:\.\d+)?)\s*'(?!'))?\s*-?\s*(?:(\d+(?:\.\d+)?)(?![\d./]))?(?:[\s-]*(\d+)/(\d+))?\s*(?:"|'')?''')


def says(t, real, mm=1):
    """Whether a typed dimension text can mean this real length: any number in it (or the total of 2-6000, 1500x4, 3EA@2000), in the drawing's unit, mm, cm or m."""
    L = real * mm
    imp = [q for q in FEET.finditer(t) if q[1] or q[2] or q[3]]
    if imp and re.search("['\"]", t):                            # 12'-6 1/2", 25', 6", 3/4"
        inch = [float(q[1] or 0) * 12 + float(q[2] or 0) + (float(q[3]) / float(q[4]) if q[3] and float(q[4]) else 0) for q in imp]
        if any(abs(v * 25.4 - L) <= max(1.6, L * .002) for v in inch):      # 1/16" is about what such texts are rounded to
            return True
    t = re.sub(r'(?<=\d),(?=\d{3})', '', t)
    num = [float(q) for q in re.findall(r'\d+(?:\.\d+)?', t)]
    if not num:
        return True
    cand = list(num)
    for a, b in re.findall(r'(\d+(?:\.\d+)?)\s*(?:-|x|X|×|\*|@|EA\s*@|개\s*[x×@]?)\s*(\d+(?:\.\d+)?)', t):
        cand += [float(a) * float(b)]
    if len(num) > 1:
        cand += [sum(num)]
    return any(abs(v * k - L) <= max(.6 if L > 50 else .05, L * .002) for v in cand for k in {1, 10, 1000, mm})


def dims_wrong(ents, mm=1):
    """(how many are typed over, [(typed text, measured, position, handle)] where the text disagrees with the length)."""
    out, typed = [], 0
    for e in ents:
        g = e['geometry']
        t = re.sub(r'\\S(\d+)[/#^](\d+);', r' \1/\2', g.get('text') or '')      # stacked fractions
        t = re.sub(r'\\[A-Za-z][^;\\]*;|[{}]', '', t).strip().replace('′', "'").replace('″', '"').replace('’', "'").replace('”', '"')
        if not t or '<>' in t:
            continue
        typed += 1
        real = length(g)
        if real and not says(re.sub(r'%%[a-zA-Z]', ' ', t), real, 1 if 'angular' in str(g['kind']) else mm):
            out.append((t, real, xy(g['textMid']), e['handle']))
    return typed, out


def segments(ents):
    out = []
    for e in ents:
        g = e['geometry']
        if g['type'] == 'line':
            out.append((xy(g['a']), xy(g['b'])))
        elif g['type'] == 'lwPolyline':
            pts = flat([(*xy(v['p']), v['bulge']) for v in g['vertices']], g['closed'])
            out += list(zip(pts, pts[1:])) + ([(pts[-1], pts[0])] if g['closed'] else [])
    return out


def shapes(ents):
    """Closed axis-aligned rectangles: [(x0, y0, x1, y1)]; four loose lines don't count."""
    out = []
    for e in ents:
        g = e['geometry']
        if g['type'] == 'lwPolyline' and (g['closed'] or g['vertices'][0]['p'] == g['vertices'][-1]['p']):
            pts = [xy(v['p']) for v in g['vertices']]
            b = bounds(pts)
            if len(pts) in (4, 5) and abs(abs(area(pts)) - (b[2] - b[0]) * (b[3] - b[1])) < 1e-6 * max(1, abs(area(pts))) and area(pts):
                out.append(b)
    return out


def aisles(boxes, segs, mm):
    """Clear distances between neighbouring shapes and to the lines around: {direction: {distance: count}}."""
    found = {'가로': {}, '세로': {}, '벽까지': {}}
    for i, a in enumerate(boxes):
        for name, k in (('가로', 0), ('세로', 1)):
            lo, hi = (1, 3) if k == 0 else (0, 2)
            near = [b[k] - a[k + 2] for j, b in enumerate(boxes) if j != i and b[k] >= a[k + 2] - 1e-6 and min(a[hi], b[hi]) - max(a[lo], b[lo]) > 0]
            if near:
                d = round(min(near) * mm)
                found[name][d] = found[name].get(d, 0) + 1
        cx, cy = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2
        for p, dx, dy in (((a[2], cy), 1, 0), ((a[0], cy), -1, 0), ((cx, a[3]), 0, 1), ((cx, a[1]), 0, -1)):
            t = ray(segs, *p, dx, dy)
            q = None if t is None else (p[0] + dx * t, p[1] + dy * t)
            if q and not any(b[0] - 1e-6 <= q[0] <= b[2] + 1e-6 and b[1] - 1e-6 <= q[1] <= b[3] + 1e-6 for b in boxes):
                d = round(t * mm)
                found['벽까지'][d] = found['벽까지'].get(d, 0) + 1
    return found


def loose_ends(segs, mm):
    """Corners that don't close: [(kind, (x, y), mm)], kind 'gap' (ends up to 200 mm short of the next line) or 'cross' (lines running past each other by up to 200 mm)."""
    segs = [s for s in segs if math.dist(*s) * mm > 400]
    out, near = [], 200 / mm

    def note(kind, p, d):
        if not any(k == kind and math.dist(p, q) < near for k, q, _ in out):
            out.append((kind, p, d))
    for i, (a, b) in enumerate(segs):
        L = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        touch, reach = [False, False], [None, None]
        for j, (c, d) in enumerate(segs):
            if i == j or max(min(a[0], b[0]) - max(c[0], d[0]), min(c[0], d[0]) - max(a[0], b[0]), min(a[1], b[1]) - max(c[1], d[1]), min(c[1], d[1]) - max(a[1], b[1])) > near:
                continue
            for k, p in enumerate((a, b)):
                touch[k] = touch[k] or to_seg(p, (c, d)) * mm < 1
            M = math.dist(c, d)
            vx, vy = (d[0] - c[0]) / M, (d[1] - c[1]) / M
            k = ux * vy - uy * vx
            if abs(k) < .3:
                continue
            t, s = ((c[0] - a[0]) * vy - (c[1] - a[1]) * vx) / k, ((c[0] - a[0]) * uy - (c[1] - a[1]) * ux) / k
            p = (a[0] + ux * t, a[1] + uy * t)
            over, past = min(t, L - t), min(s, M - s)            # how far the crossing lies inside both lines
            if j > i and 1 < over * mm < 200 and 1 < past * mm < 200:
                note('cross', p, max(over, past) * mm)
            if -near < over < -1 / mm and past > -near:
                e = 0 if t < 0 else 1
                reach[e] = min(reach[e] or 1e9, -over)
        for e, p in enumerate((a, b)):
            if reach[e] and not touch[e]:
                note('gap', p, reach[e] * mm)
    return out


def to_seg(p, s):
    (ax, ay), (bx, by) = s
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / ((dx * dx + dy * dy) or 1)))
    return math.dist(p, (ax + t * dx, ay + t * dy))


def ray(segs, x, y, dx, dy):
    best = None
    for (ax, ay), (bx, by) in segs:
        ex, ey = bx - ax, by - ay
        k = dx * ey - dy * ex
        if abs(k) < 1e-9:
            continue
        t = ((ax - x) * ey - (ay - y) * ex) / k
        s = ((ax - x) * dy - (ay - y) * dx) / k
        if t > 1e-6 and -1e-9 <= s <= 1 + 1e-9 and (best is None or t < best):
            best = t
    return best


def room_area(E, x, y, mm):
    """Area of the closed space around x, y in m²; a door swing on its edge is put right (the arc is not a wall)."""
    try:
        hs = E('boundary', points=[[x, y]])['handles']
    except (CadError, KeyError):
        return None
    best = None
    for e in entities(E):
        if e['handle'] in hs and e['geometry']['type'] == 'lwPolyline':
            p = [(*xy(v['p']), v['bulge']) for v in e['geometry']['vertices']]
            if best is None or abs(area(p)) > abs(area(best)):
                best = p
    E('erase', handles=hs)
    if not best:
        return None
    a, doors = without_swings(flat(best, step=7.5), mm)
    return a * mm * mm / 1e6, doors if abs(a - abs(area(best))) * mm * mm > 1e4 else 0, flat(best)


def without_swings(p, mm=1):
    """(area, number of door swings) of a loop: a quarter circle with a door's radius is no wall, so its sector is given back or taken off."""
    if area(p) < 0:
        p = p[::-1]
    n = len(p)
    edge = [(p[(i + 1) % n][0] - q[0], p[(i + 1) % n][1] - q[1]) for i, q in enumerate(p)]
    size = [math.hypot(*e) for e in edge]
    turn = [math.degrees(math.atan2(edge[i - 1][0] * edge[i][1] - edge[i - 1][1] * edge[i][0], edge[i - 1][0] * edge[i][0] + edge[i - 1][1] * edge[i][1])) for i in range(n)]
    same = [2 < abs(turn[i]) < 25 and (turn[i] > 0) == (turn[i - 1] > 0 if 2 < abs(turn[i - 1]) < 25 else turn[i] > 0) and size[i] > 0 for i in range(n)]
    out, doors, i = area(p), 0, 0
    start = next((i for i in range(n) if not same[i]), 0)
    while i < n:                                                 # runs of even, small turns are arcs
        k = (start + i) % n
        run = []
        while i < n and same[(start + i) % n]:
            run.append((start + i) % n)
            i += 1
        if len(run) >= 3:
            step = sorted(abs(turn[q]) for q in run)[len(run) // 2]
            r = sorted(size[q] for q in run)[len(run) // 2] / 2 / math.sin(math.radians(step / 2))
            sweep = step * (len(run) + 1)
            if 400 <= r * mm <= 1600 and 55 <= sweep <= 110:
                out -= math.copysign(math.pi * r * r * min(sweep, 90) / 360, turn[k])
                doors += 1
        i += 1
    return out, doors


def report(a):
    with Engine() as E:
        r = load(E, a.file, a.scale)
        i = E('drawing.inspect')
        ext = i['extents'] or [[0, 0], [0, 0]]
        mm, how = unit_mm(E, ext, a.units)
        if Path(a.file).suffix.lower() == '.pdf':
            how = f'PDF를 {"1/" + format(a.scale, "g") + "로 환산" if a.scale else "종이 위 mm로 읽음(실제 치수는 --scale 필요)"}'
        w, h = (ext[1][0] - ext[0][0]) * mm, (ext[1][1] - ext[0][1]) * mm
        n = i['entityCount']
        print(f'■ {Path(a.file).name}')
        print(f'- 크기: {w:,.0f} × {h:,.0f} mm, 단위 {how}')
        print(f"- 객체 {n:,}개: " + ', '.join(f'{KIND.get(k, k)} {v:,}' for k, v in sorted(i['counts'].items(), key=lambda t: -t[1])))
        print(f"- 배치(출력용 탭): {', '.join(i['layouts']) or '없음'}")
        notes = [*(r.get('warnings') or []), *(i.get('readNotes') or [])]
        if notes:
            print('- 읽을 때 빠진 것: ' + '; '.join(str(q) for q in notes[:5]))
        use = {q['name']: q for q in E('usage', type='layers', limit=2000)['items']}
        off = [q['name'] for q in i['layers'] if q['frozen'] or not q['on']]
        print(f"- 레이어 {len(use)}개: " + ', '.join(f"{k} {q['entities']}" for k, q in sorted(use.items(), key=lambda t: -t[1]['entities'])[:12] if q['entities']) + (f" / 꺼짐·동결: {', '.join(off)}" if off else ''))
        texts = E('texts', limit=5000)['texts']
        if texts:
            print(f'- 문자 {len(texts)}개: ' + ' | '.join(dict.fromkeys(q['text'].replace('\n', ' ') for q in texts[:40])))
        blocks = E('countlist')
        blocks = blocks.get('blocks') or {}
        if blocks:
            print('- 블록: ' + ', '.join(f'{k} {v}개' for k, v in sorted(blocks.items(), key=lambda t: -t[1])[:12]))

        if a.png:
            Path(a.png).parent.mkdir(parents=True, exist_ok=True)
            E('plot', path=str(Path(a.png).resolve()), layout='Model', device='CADCraft PNG', paper='A3', landscape=w >= h, plotArea='extents', fit=True)
            print('- 그림:', a.png)
        print('■ 확인할 점')
        ents = entities(E)
        bad = 0
        typed, wrong = dims_wrong([e for e in ents if e['type'] == 'Dimension'], mm)
        for t, real, p, _ in wrong[:20]:
            bad += 1
            print(f"- 치수 글자 '{t}'이 실제 길이 {real:,.1f}과 다름 (위치 {p[0]:,.0f}, {p[1]:,.0f})")
        if typed > len(wrong):
            print(f'- 손으로 쓴 치수 {typed - len(wrong)}개는 실제 길이와 맞음')
        on0 = use.get('0', {}).get('entities', 0)
        total = sum(q['entities'] for q in use.values())
        if total and on0 / total > .3:
            bad += 1
            print(f"- 객체 {on0:,}개({on0 / total:.0%})가 0번 레이어에 있음: 벽·가구·치수를 따로 끄거나 굵기를 줄 수 없음")
        odd = [f"{s['name']}({s['font']})" for s in E('style.list')['styles'] if s['name'] != 'Standard' and not s['trueType']]
        if odd:
            print(f"- 글꼴 {', '.join(odd[:6])}: 받는 컴퓨터에 이 글꼴이 없으면 글자 모양과 폭이 달라짐")
        lost = [q['name'] for q in E('image')['images'] if q['status'] != 'Loaded']
        if lost:
            bad += 1
            print(f"- 연결된 그림이 없음: {', '.join(lost)}")
        empty = [k for k, q in use.items() if q['unused'] and k not in ('0', 'Defpoints')]
        if empty:
            print(f"- 쓰지 않는 레이어 {len(empty)}개: {', '.join(empty[:8])}")
        hidden = set(off) | {q.strip() for q in (a.off or '').split(',') if q} | {k for k in use if NOT_WALL.search(k)}
        seen = [e for e in ents if e['layer'] not in hidden]
        segs, boxes = segments(seen), [b for b in shapes(seen) if 200 < min(b[2] - b[0], b[3] - b[1]) * mm and max(b[2] - b[0], b[3] - b[1]) * mm < 12000]
        plan = n < 20000 and 3000 < max(w, h) < 300000
        if plan:
            names = ' '.join([*blocks, *use])
            if not re.search('door|문|창호|sash|window', names, re.I) and not any(400 <= e['geometry']['radius'] * mm <= 1600 for e in ents if e['type'] == 'Arc') and w > 3000 and h > 3000:
                print('- 문과 창이 하나도 그려져 있지 않음(이름이나 문 열림 호로 찾음): 평면도라면 출입구 위치를 물어볼 것')
            same = {}
            for b in boxes:
                k = tuple(sorted((round((b[2] - b[0]) * mm), round((b[3] - b[1]) * mm)), reverse=True))
                same[k] = same.get(k, 0) + 1
            for (p, q), k in sorted(same.items(), key=lambda t: -t[1])[:4]:
                if k > 2:
                    print(f'- 같은 사각형 {p:,}×{q:,}이 {k}개: 랙·책상·장비로 보이나 이름이 없음')
            lines = [q for e in seen if e['type'] in ('Line', 'Polyline') and not (e['geometry'].get('closed')) for q in segments([e])]
            ends = loose_ends(lines, mm) if len(lines) < 1500 else []
            for kind in ('gap', 'cross'):
                q = [e for e in ends if e[0] == kind]
                if q:
                    bad += 1
                    what = '모서리에서 선이 서로 닿지 않음' if kind == 'gap' else '모서리에서 선이 서로 엇갈려 지나침'
                    print(f'- {what} {len(q)}곳: ' + ', '.join(f'({p[0]:,.0f}, {p[1]:,.0f}) {d:,.0f} mm' for _, p, d in q[:6]))
        if a.gaps:
            got = aisles(boxes, segs, mm)
            for name, q in got.items():
                if q:
                    print(f"- {'사각형 사이 ' + name + ' 간격' if name != '벽까지' else '사각형에서 벽·다른 선까지'}: " + ', '.join(f'{d:,} mm({k}곳)' for d, k in sorted(q.items())[:8]))
            if not boxes:
                print('- 간격을 잴 닫힌 사각형이 없음')
        if a.at:
            for name in hidden - set(off):
                E('layer.set', name=name, on=False)
        rooms = []
        for at in a.at or []:
            m = re.fullmatch(r'\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*', at)
            pts = [((float(m[1]), float(m[2])), at)] if m else [(q['at'], q['text'].split('\n')[0]) for q in texts if at in q['text']]
            if not pts:
                print(f"- '{at}' 글자가 도면에 없음")
            for (x, y), name in pts[:10]:
                got = room_area(E, x, y, mm)
                ew, ns = [(ray(segs, x, y, *d), ray(segs, x, y, -d[0], -d[1])) for d in ((1, 0), (0, 1))]
                span = [f'{t} {(q[0] + q[1]) * mm:,.0f}' for t, q in (('가로', ew), ('세로', ns)) if None not in q]
                s = f"- {name}: " + (f"면적 {got[0]:,.2f} ㎡" + (f' (문 열림 {got[1]}곳 보정)' if got[1] else '') if got else '닫힌 벽을 찾지 못해 면적을 못 구함') + (', 그 자리의 안쪽 치수 ' + ' × '.join(span) + ' mm' if span else '')
                print(s)
                if got:
                    twin = next((q for q, loop in rooms if inside((x, y), loop)), None)
                    if twin:
                        print(f"  ('{twin}' 자리와 벽 없이 이어진 한 공간: 면적을 더하지 말 것)")
                    rooms.append((name, got[2]))
        d = E('overkill')                                         # on the copy in memory
        if d['deleted']:
            bad += 1
            print(f"- 겹쳐 그린 선·객체 {d['deleted']:,}개(완전히 같은 것 {d['duplicates']:,}, 일부 겹침 {d['overlapping']:,}): 선이 굵게 찍히거나 재단기에서 두 번 잘림")
        if not bad:
            print('- 눈에 띄는 문제 없음')


def tidy(a):
    out = Path(a.out)
    if out.exists() and out.samefile(a.file):
        sys.exit('원본과 다른 이름으로 저장해 주세요.')
    out.parent.mkdir(parents=True, exist_ok=True)
    clean(a.file, out, a.units, a.source, a.font, a.true_dims)
    print('저장:', out)


def clean(src, out, units=None, source=None, font=False, true_dims=False, sort=False):
    """sort (used by sheet): trust the guessed unit, and give what lies on layer 0 layers of its own."""
    with Engine() as E:
        load(E, src)
        E('setvar', name='ISAVEBAK', value=0)
        d = E('overkill')
        print(f"- 겹친 객체 {d['deleted']:,}개 삭제")
        moved = {}
        for e in entities(E, layer='0'):
            if e['type'] in STANDARD_NAME:
                moved.setdefault(STANDARD_NAME[e['type']], []).append(e['handle'])
        have = {q['name'] for q in E('drawing.inspect')['layers']}
        for name, hs in moved.items():
            if name not in have:
                E('layer.new', name=name, color='7' if name != 'G-ANNO-DIMS' else '1', lineweight=.18 if name != 'G-PATT' else .09)
            E('properties.set', handles=hs, layer=name)
            print(f'- 0번 레이어의 객체 {len(hs):,}개를 {name}로 옮김')
        ext = E('drawing.inspect')['extents'] or [[0, 0], [0, 0]]
        if sort:
            sort_layers(E, unit_mm(E, ext, source)[0])
        if true_dims:
            _, wrong = dims_wrong(entities(E, type='Dimension'), unit_mm(E, ext, source)[0])
            if wrong:
                E('dimoverride', handles=[q[3] for q in wrong], text='')
            print(f'- 실제와 다른 치수 글자 {len(wrong)}개를 실제 길이로 되돌림')
        if sort and unit_mm(E, ext, source)[0] in (25.4, 304.8):      # 40'-0" on a sheet in mm: let the dimension show its length
            bad = {q[3] for q in dims_wrong(entities(E, type='Dimension'), unit_mm(E, ext, source)[0])[1]}
            hs = [e['handle'] for e in entities(E, type='Dimension') if re.search("['\"′″]", e['geometry'].get('text') or '') and e['handle'] not in bad]
            if hs:
                E('dimoverride', handles=hs, text='')
                print(f'- 피트·인치로 적힌 치수 {len(hs)}개를 mm로 표시')
        if sort and not true_dims:
            for t, real, *_ in dims_wrong(entities(E, type='Dimension'), unit_mm(E, ext, source)[0])[1]:
                print(f"- 치수 글자 '{t}'은 실제 길이 {real:,.1f}과 다르지만 그대로 둠(--true-dims로 실제 길이 표시)")
        if units:
            own = E('getvar', name='INSUNITS')['value']
            now, how = unit_mm(E, ext, source)
            f = (now if source or sort or own in MM else UNIT[units]) / UNIT[units]
            if now != UNIT[units] and f == 1:
                print(f"- 이 도면은 {next(k for k, v in UNIT.items() if v == now)}로 그린 것 같음: 크기까지 환산하려면 --from을 붙일 것")
            if abs(f - 1) > 1e-9:
                resize(E, f)
                print(f'- 전체를 {f:g}배로 바꿔 {units} 단위로 환산(치수 글자·축척 창 포함)')
            else:
                print(f'- 단위를 {units}로 기록(크기는 그대로)')
            E('units', insunits={'mm': 4, 'cm': 5, 'm': 6}[units])
        if font:
            for s in E('style.list')['styles']:
                E('style', name=s['name'], font='malgun.ttf', bigFont='')
            print('- 문자 스타일의 글꼴을 맑은 고딕으로 바꿈(글자 폭이 달라지니 한 번 볼 것)')
        n = E('purge')
        n = sum(len(v) if isinstance(v, list) else v for v in n.values() if isinstance(v, (int, list)) and not isinstance(v, bool)) if isinstance(n, dict) else 0
        print(f'- 쓰지 않는 레이어·블록·스타일 {n}개 정리')
        out.unlink(missing_ok=True)
        E('saveas', path=str(out.resolve()))


def sort_layers(E, mm):
    """Lines on layer 0 that run in pairs like a wall go to A-WALL, repeated closed shapes to A-EQPM; the rest stays."""
    ents = entities(E, layer='0')
    lines = [(e['handle'], xy(e['geometry']['a']), xy(e['geometry']['b'])) for e in ents if e['type'] == 'Line']
    walls = set()
    for i, (h, a, b) in enumerate(lines[:2000]):
        L = math.dist(a, b)
        if L * mm < 700:
            continue
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        for g, c, d in lines[i + 1:2000]:
            M = math.dist(c, d)
            if M * mm < 700 or abs((d[0] - c[0]) * uy - (d[1] - c[1]) * ux) > .01 * M:
                continue
            t = sorted(((q[0] - a[0]) * ux + (q[1] - a[1]) * uy) for q in (c, d))
            if 50 <= abs((c[0] - a[0]) * -uy + (c[1] - a[1]) * ux) * mm <= 450 and min(L, t[1]) - max(0, t[0]) > .5 * min(L, M):
                walls |= {h, g}
    boxes = [e['handle'] for e in ents if shapes([e])]
    for name, colour, lw, hs, what in (('A-WALL', '7', .5, sorted(walls), '벽으로 보이는 나란한 선'), ('A-EQPM', '6', .25, boxes if len(boxes) > 2 else [], '반복되는 사각형')):
        if hs:
            try:
                E('layer.new', name=name, color=colour, lineweight=lw)
            except CadError:
                pass
            E('properties.set', handles=hs, layer=name)
            print(f'- 0번 레이어의 {what} {len(hs)}개를 {name}로 옮김(모양으로 짐작한 것이니 볼 것)')


def resize(E, f):
    """Everything in the model f times larger; dimension sizes and the windows of the sheets follow."""
    E('layout.set', name='Model')
    E('scale', handles=[e['handle'] for e in entities(E)], base=[0, 0], factor=f)
    for name in E('dimstyle.list')['styles']:
        q = E('dimstyle.list', name=name)['variables']
        E('dimstyle', name=name, DIMSCALE=(q['DIMSCALE'] or 1) * f)
    for e in entities(E, type='Dimension'):                      # sizes set on single dimensions
        own = {k: v * f for k, v in (e['geometry'].get('overrides') or {}).items() if k in ('scale',) and v}
        if own:
            E('properties.set', handles=[e['handle']], **own)
    for q in E('layout.list'):
        if q['viewports']:
            E('layout.set', name=q['name'])
            for e in entities(E, type='Viewport'):
                g = e['geometry']
                if e['handle'] in q['viewports'] and g.get('viewCenter') and g.get('viewHeight'):
                    c = g['viewCenter']
                    c = [c['x'], c['y']] if isinstance(c, dict) else c
                    E('viewport.set', handle=e['handle'], center=[c[0] * f, c[1] * f], viewHeight=g['viewHeight'] * f)
            E('layout.set', name='Model')


def find_rooms(base, wanted):
    """For 'OPEN OFFICE=업무공간' or '회의실': takes that text out of the tidied file and measures the space around it.
    Returns [dict(name, was, at, loop, area)] and the boxes of what stands in the rooms."""
    out = []
    with Engine() as E:
        E('open', path=str(base))
        E('setvar', name='ISAVEBAK', value=0)
        texts = E('texts', limit=5000)['texts']
        form = {e['handle']: e['geometry'] for k in ('Text', 'MText') for e in entities(E, type=k)}
        for q in texts:
            q['geometry'] = form.get(q['handle'], {})
        for w in wanted:
            was, _, name = (q.strip() for q in w.partition('='))
            key = ' '.join(was.split()).lower()
            clean = [(' '.join(q['text'].split()).lower(), q) for q in texts]
            hit = [q for c, q in clean if c == key] or [q for c, q in clean if key in c]
            if not hit:
                print(f"- '{was}' 글자가 도면에 없음. 있는 글자: " + ', '.join(dict.fromkeys(q['text'].replace('\n', ' ') for q in texts[:20])))
            for q in hit:
                box = bounds(text_place(q))
                out.append(dict(name=name or was, was=was if name else '', at=((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), handle=q['handle']))
        gone = [q['handle'] for q in out]
        if gone:
            E('erase', handles=gone)
            E('saveas', path=str(base))
        ents = entities(E)
        keep = [bounds([tuple(p) for p in s]) for s in segments(ents)] + [bounds(text_place(q)) for q in texts if q['handle'] not in gone]
        keep += [(b[0], b[1], b[2], b[3]) for b in shapes(ents) if max(b[2] - b[0], b[3] - b[1]) < 3000]
        for q in E('drawing.inspect')['layers']:
            if NOT_WALL.search(q['name']) or re.search('FURN|EQPM|FIXT|가구|장비', q['name'], re.I):
                E('layer.set', name=q['name'], on=False)
        for q in out:
            got = room_area(E, *q['at'], 1)
            q['area'], q['loop'] = (got[0], got[2]) if got else (None, None)
            if not got:
                print(f"- {q['name']}: 닫힌 벽을 찾지 못해 이름만 적음")
    return out, keep


def text_place(q):
    """Two opposite corners of a text as `texts` lists it, by its attachment."""
    g, lines = q.get('geometry') or {}, q['text'].split('\n')
    h, w = q['height'], max(text_width(t, q['height']) for t in lines)
    H = h * (1.67 * len(lines) - .67)
    x, y = q['at']
    if q['type'] == 'MText':
        n = (g.get('attach') or 1) - 1
        x, y = x - w * (n % 3) / 2, y - H + H * (n // 3) / 2
    elif g.get('alignPt'):
        (x, y), k = xy(g['alignPt']), str(g.get('halign')).lower()
        x -= w / 2 if k in ('center', 'middle') else w if k == 'right' else 0
        y -= H / 2 if 'middle' in (k, str(g.get('valign')).lower()) else H if str(g.get('valign')).lower() == 'top' else 0
    return [(x, y), (x + w, y + H)]


def sheet(a):
    """The tidied drawing on a sheet of the kit."""
    from cadkit import Drawing
    out = Path(a.out).with_suffix('') if Path(a.out).suffix in ('.dwg', '.dxf', '.pdf') else Path(a.out)
    if Path(a.file).resolve() in (Path(f'{out}.dwg').resolve(), Path(f'{out}.dxf').resolve()):
        sys.exit('원본과 다른 이름으로 저장해 주세요.')
    with tempfile.TemporaryDirectory() as t:
        base = Path(t) / 'base.dwg'
        clean(a.file, base, 'mm', a.source, True, a.true_dims, sort=True)
        d = Drawing(out, project=a.project or '', company=a.company or '', author=a.author or '', plot='color' if a.color else 'mono')
        rooms, keep = find_rooms(base, a.room) if a.room else ([], [])
        s = d.sheet(a.no, a.title, paper=a.paper or 'A3', portrait=a.portrait)
        v = s.view(a.title, scale=a.scale, scalebar=True)
        v.underlay(base, pale=False)
        v.keep_off += keep
        for q in rooms:
            if not q['loop']:
                v.text(*q['at'], q['name'], 3.2, bold=True)
                continue
            twin = next((o for o in rooms if o is not q and o.get('done') and inside(q['at'], o['loop'])), None)
            room = v.room(q['name'], *q['at'], poly=twin['loop'] if twin else q['loop'], note=q['was'])
            room.area, q['done'] = q['area'], True
        if v.rooms:
            t = v.rooms_table(pyeong=True)
            if any(r.note for r in v.rooms):
                t['header'].insert(2, '원본 표기')
                for row, r in zip(t['rows'], [*v.rooms, None]):
                    row.insert(2, r.note if r else '')
            s.table(**t)
            a.note = (a.note or []) + ['면적은 벽 안쪽 기준으로 도면에서 잰 값이다.']
        s.notes(a.note or [])
        d.save()
        print(f'- 축척 1/{v.scale:g}, {s.paper}')


def convert(a):
    src, out = Path(a.file), Path(a.out)
    ext = out.suffix.lower()
    if ext not in ('.dwg', '.dxf', '.pdf', '.png'):
        sys.exit('dwg, dxf, pdf, png로 바꿀 수 있습니다.')
    if out.exists() and out.samefile(src):
        sys.exit('원본과 다른 이름으로 저장해 주세요.')
    out.parent.mkdir(parents=True, exist_ok=True)
    pdf_in = src.suffix.lower() == '.pdf'
    with Engine() as E:
        r = load(E, src, a.scale if pdf_in else None, a.page)
        i = E('drawing.inspect')
        E('setvar', name='ISAVEBAK', value=0)
        if pdf_in:
            print(f"- PDF {a.page}쪽(전체 {r['pages']}쪽)에서 객체 {r['imported']:,}개. " + (f'1/{a.scale:g} 도면으로 보고 실제 mm로 환산함' if a.scale else '종이 위 mm 그대로(1:1). 실제 치수로 바꾸려면 --scale'))
            if not any(k in i['counts'] for k in ('Text', 'MText')):
                print('- 글자는 윤곽선(모양)으로만 들어 있어 고칠 수 없음. 치수·블록·레이어 구분도 복원되지 않음')
        for w in r.get('warnings') or []:
            print('- 읽을 때 빠진 것:', w)
        if ext in ('.dwg', '.dxf'):
            out.unlink(missing_ok=True)
            E('export', path=str(out.resolve()), **({'version': a.version} if a.version else {}))
            print('저장:', out)
            return
        style = 'None' if a.color else 'monochrome.ctb'
        with tempfile.TemporaryDirectory() as t:
            parts = []
            for k, q in enumerate(E('layout.list')):
                if not q['viewports'] or a.model:
                    continue
                E('pagesetup', layout=q['name'], plotStyleTable=style)
                p = Path(t) / f'{k:03}.pdf'
                E('plot', path=str(p), layout=q['name'], **({'device': 'CADCraft PDF', 'paper': a.paper, 'fit': True} if q['page']['device'] == 'None' and a.paper else {}))
                parts.append(p)
            if not parts:                                        # nothing laid out for paper: plot the model
                (x0, y0), (x1, y1) = i['extents']
                E('pagesetup', layout='Model', plotStyleTable=style)
                p = Path(t) / 'm.pdf'
                scale = a.scale if not pdf_in else None
                w, h = x1 - x0, y1 - y0
                paper, wide = a.paper or 'A3', w >= h
                if scale:                                        # drawing units are taken as mm unless the file says otherwise
                    unit = unit_mm(E, i['extents'])[0]
                    need = sorted((w * unit / scale + 10, h * unit / scale + 10), reverse=True)
                    fits = [k for k, q in sorted(PAPER.items(), reverse=True) if need[0] <= q[0] and need[1] <= q[1]]
                    if a.paper and a.paper not in fits or not a.paper:
                        paper = 'A3' if 'A3' in fits else fits[0] if fits else 'A0'
                    if a.paper and paper != a.paper:
                        print(f'- 1/{scale:g}이면 {need[0] - 10:.0f} × {need[1] - 10:.0f} mm라 {a.paper}에 안 들어가 {paper}로 출력')
                    if not fits:
                        print(f'- 1/{scale:g}로는 A0도 넘침: 더 작은 축척으로')
                    E('plot', path=str(p), layout='Model', device='CADCraft PDF', paper=paper, landscape=wide, plotArea='extents', fit=False, scale=unit / scale)
                else:
                    E('plot', path=str(p), layout='Model', device='CADCraft PDF', paper=paper, landscape=wide, plotArea='extents', fit=True)
                parts = [p]
                print(f'- 배치 탭이 비어 있어 모형 전체를 {paper}에 ' + (f'1/{scale:g}로' if scale else '맞춰(축척 없음)') + ' 출력')
            whole = Path(t) / 'all.pdf'
            if len(parts) == 1:
                whole = parts[0]
            elif not join_pdf(parts, whole):
                sys.exit('여러 장을 합칠 qpdf나 pdfunite가 없습니다.')
            made = to_png(whole, out) if ext == '.png' else [out.write_bytes(whole.read_bytes()) and out]
        for p in made:
            print('저장:', p)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('report')
    p.add_argument('file')
    p.add_argument('--at', action='append')
    p.add_argument('--off')
    p.add_argument('--gaps', action='store_true')
    p.add_argument('--units', choices=list(UNIT))
    p.add_argument('--scale', type=float)
    p.add_argument('--png')
    p.set_defaults(fn=report)
    p = sp.add_parser('tidy')
    p.add_argument('file')
    p.add_argument('out')
    p.add_argument('--units', choices=['mm', 'cm', 'm'])
    p.add_argument('--font', action='store_true')
    p.add_argument('--true-dims', action='store_true')
    p.add_argument('--from', dest='source', choices=list(UNIT))
    p.set_defaults(fn=tidy)
    p = sp.add_parser('sheet')
    p.add_argument('file')
    p.add_argument('out')
    p.add_argument('--title', required=True)
    for k in ('--project', '--company', '--author', '--paper'):
        p.add_argument(k)
    p.add_argument('--no', default='A-101')
    p.add_argument('--scale', type=float)
    p.add_argument('--note', action='append')
    p.add_argument('--room', action='append', metavar='"MEETING=회의실"')
    p.add_argument('--units', choices=['mm'], help='always mm; what the file is drawn in is --from')
    p.add_argument('--from', dest='source', choices=list(UNIT))
    for k in ('--portrait', '--color', '--true-dims'):
        p.add_argument(k, action='store_true')
    p.set_defaults(fn=sheet)
    p = sp.add_parser('convert')
    p.add_argument('file')
    p.add_argument('out')
    p.add_argument('--paper')
    p.add_argument('--scale', type=float)
    p.add_argument('--color', action='store_true')
    p.add_argument('--model', action='store_true', help='plot the model even when the drawing has sheets')
    p.add_argument('--version', choices=['2000', '2004', '2007', '2010', '2013', '2018'])
    p.add_argument('--page', type=int, default=1)
    p.set_defaults(fn=convert)
    a = ap.parse_args()
    a.fn(a)


if __name__ == '__main__':
    main()
