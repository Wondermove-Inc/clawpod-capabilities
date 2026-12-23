"""Workshop drawings on SolidCraft sheets: picks views and scale, finds what has to be dimensioned, keeps text off the lines.

`d.drawing(part)` plans a sheet and returns it; add to it (s.dim, s.callout, s.note, s.section …) before d.save() draws it.
Directions are the workshop's: 'top' 평면도, 'front' 정면도, 'right' 우측면도, 'left', 'back', 'bottom' (third angle).
"""
import math
import re
from sckit import MATERIALS, P, SolidCraftError, ex, fmt, num, text_width

FONT = 'Noto Sans CJK KR'
PAPER = {'A4': (297, 210), 'A3': (420, 297), 'A2': (594, 420), 'A1': (841, 594)}
SCALES = [(10, 1), (5, 1), (3, 1), (2, 1), (1, 1), (1, 1.5), (1, 2), (1, 2.5), (1, 3), (1, 4), (1, 5), (1, 6), (1, 8), (1, 10), (1, 12), (1, 15), (1, 20), (1, 25), (1, 30), (1, 40), (1, 50), (1, 100)]
VIEW_KO = {'top': '평면도', 'front': '정면도', 'right': '우측면도', 'left': '좌측면도', 'back': '배면도', 'bottom': '저면도', 'iso': '입체도'}
UV = {'top': ((1, 0, 0), (0, 1, 0)), 'bottom': ((1, 0, 0), (0, -1, 0)), 'front': ((1, 0, 0), (0, 0, 1)), 'back': ((-1, 0, 0), (0, 0, 1)),
      'right': ((0, 1, 0), (0, 0, 1)), 'left': ((0, -1, 0), (0, 0, 1))}
# ISO 2768-1 linear: upper limit of the size range -> ± for f, m, c
TOL = [(3, .05, .1, .2), (6, .05, .1, .3), (30, .1, .2, .5), (120, .15, .3, .8), (400, .2, .5, 1.2), (1000, .3, .8, 2), (2000, .5, 1.2, 3), (4000, None, 2, 4)]
CAP = 3.0            # height of dimension text on paper, mm
EPS = 2e-3


def general_tolerance(grade, longest):
    """'일반공차 ISO 2768-m  ~6 ±0.1 / ~30 ±0.2 …' up to the part's own longest size."""
    i = 'fmc'.index(grade) + 1
    out = []
    for row in TOL:
        if row[i] is not None:
            if out and out[-1].endswith('±' + fmt(row[i])):         # two ranges with one tolerance read as one
                out.pop()
            out.append(f'~{row[0]} ±{fmt(row[i])}')
        if row[0] >= longest:
            break
    return f'ISO 2768-{grade}   ' + ' / '.join(out)


def scale_text(s):
    return f'{fmt(s[0])}:{fmt(s[1])}'


def limits(t):
    """(plus, minus) of '±0.1', '+0.1' (one-sided), '-0.1', '+0.2/-0.1' or (upper, lower); None for a fit such as 'H7'."""
    if isinstance(t, str):
        x = [(m[0], float(m[1:])) for m in re.findall(r'[±+\-−]\d*\.?\d+', t.replace(' ', ''))]
        if not x:
            return None
        up = max((v for g, v in x if g in '±+'), default=0.0)
        low = max((v for g, v in x if g in '±-−'), default=0.0)
        return up, low
    hi, lo = sorted((float(t[0]), float(t[1])), reverse=True)
    return hi, -lo


def limit_text(t):
    """A tolerance as it reads behind the size."""
    q = limits(t)
    if q is None:
        return t
    return f'±{fmt(q[0])}' if q[0] == q[1] else '/'.join(('+' if x > 0 else '-' if x < 0 else '') + fmt(abs(x)) for x in (q[0], -q[1]))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def key(x):
    return round(x, 2)


# ---------- plane geometry ----------
def seg_hits_box(p, q, b):
    """Does segment pq pass through box (x0, y0, x1, y1)?"""
    t0, t1, dx, dy = 0.0, 1.0, q[0] - p[0], q[1] - p[1]
    for d, lo, hi, o in ((dx, b[0], b[2], p[0]), (dy, b[1], b[3], p[1])):
        if abs(d) < 1e-9:
            if o <= lo or o >= hi:
                return False
        else:
            a, c = (lo - o) / d, (hi - o) / d
            a, c = min(a, c), max(a, c)
            t0, t1 = max(t0, a), min(t1, c)
            if t0 >= t1:
                return False
    return True


def boxes_meet(a, b, gap=0):
    return a[0] < b[2] + gap and b[0] < a[2] + gap and a[1] < b[3] + gap and b[1] < a[3] + gap


def arc_points(a, n=24):
    k = max(2, int(n * abs(a['sweep']) / 6.28) + 1)
    return [(a['center'][0] + a['radius'] * math.cos(a['start'] + a['sweep'] * i / k), a['center'][1] + a['radius'] * math.sin(a['start'] + a['sweep'] * i / k)) for i in range(k + 1)]


# ---------- what the part's faces and edges say ----------
class Shape:
    """Vertices, circles, arcs and holes of one body, from SolidCraft's own topology."""
    def __init__(self, part):
        t = part.topology()
        skip = [f'F{n}:' for n in getattr(part, 'lettering', [])]
        mine = lambda e: not any(x in e['name'] for x in skip)
        t = dict(edges=[e for e in t['edges'] if mine(e)], faces=[f for f in t['faces'] if mine(f)])
        self.part, self.holes = part, part.holes()
        self.lo, self.hi = part.bbox()
        self.faces, self.edges = t['faces'], t['edges']
        self.verts, self.circles, self.arcs, self.lines = [], [], [], []
        for e in t['edges']:
            a, m, b = e['start'], e['mid'], e['end']
            chord = math.dist(a, b)
            if chord < 1e-6:
                r = math.dist(a, m) / 2
                if r > 1e-6 and abs(e['length'] - 2 * math.pi * r) < 1e-3 * r + 1e-6:
                    self.circles.append(dict(c=[(x + y) / 2 for x, y in zip(a, m)], r=r, p=m, s=a, name=e['name']))
                continue
            self.verts += [a, b]
            if abs(e['length'] - chord) < 1e-6 * chord + 1e-7:
                self.lines.append(e)
            else:
                h = math.dist(m, [(x + y) / 2 for x, y in zip(a, b)])     # sagitta of an arc through a, m, b
                r = (chord * chord / 4 + h * h) / (2 * h)
                ang = 2 * math.asin(min(1, chord / 2 / r)) if h <= r else 2 * math.pi - 2 * math.asin(min(1, chord / 2 / r))
                if abs(e['length'] - r * ang) < 1e-3 * r:
                    mid = [(x + y) / 2 for x, y in zip(a, b)]
                    c = [y + (x - y) * r / h for x, y in zip(mid, m)]
                    self.arcs.append(dict(c=c, r=r, p=m, ang=ang, a=a, b=b, name=e['name']))
        pairs = [(a, b) for i, a in enumerate(self.arcs) for b in self.arcs[i + 1:] if math.dist(a['c'], b['c']) < 1e-3 and abs(a['r'] - b['r']) < 1e-3 and abs(a['ang'] + b['ang'] - 2 * math.pi) < 1e-3 and math.dist(a['p'], b['p']) > a['r']]
        for a, b in pairs:                       # sheet metal keeps a round hole as two half circles
            self.circles.append(dict(c=a['c'], r=a['r'], p=a['p'], name=a['name']))
        two = {id(x) for q in pairs for x in q}
        ends = [c['s'] for c in self.circles if 's' in c] + [x for a in self.arcs if id(a) in two or abs(a['ang'] - math.pi) < .02 for x in (a['a'], a['b'])]
        self.arcs = [a for a in self.arcs if id(a) not in two]
        self.verts = [p for p in self.verts if not any(abs(p[0] - q[0]) < 1e-3 and abs(p[1] - q[1]) < 1e-3 and abs(p[2] - q[2]) < 1e-3 for q in ends)]
        ch = []                                  # 45° chamfers are called out as C1; their corners get no size
        for e in self.lines:
            d = sorted(abs(x - y) for x, y in zip(e['start'], e['end']))
            if d[0] < 1e-4 and .15 < d[1] <= 6 and d[2] - d[1] < 1e-3:
                ch += [e['start'], e['end']]
        self.cones = []
        for f in self.faces:
            if f['surface_type'] == 'cone':
                c = [c for c in self.circles if f['name'] in c['name']]
                if len(c) == 2 and .15 < abs(c[0]['r'] - c[1]['r']) <= 6 and abs(abs(c[0]['r'] - c[1]['r']) - math.dist(c[0]['c'], c[1]['c'])) < .01 and c[0]['r'] != c[1]['r']:
                    self.cones.append((max(c, key=lambda c: c['r']), min(c, key=lambda c: c['r'])))
        rounds = [f['cylinder'] for f in self.faces if f.get('cylinder') and any(f['name'] in c['name'] and abs(c['r'] - f['cylinder']['radius']) < .01 for c in self.circles)]
        rounds += [dict(origin=h['center'], axis=h['axis'], radius=x / 2) for h in self.holes['holes'] for g in [next(g for g in self.holes['groups'] if self.holes['holes'].index(h) in g['holes'])]
                   for x in ((g.get('counterbore') or {}).get('diameter'), (g.get('countersink') or {}).get('diameter')) if x]

        def on_round(p):                         # a corner where something meets a hole's or a boss's wall says nothing by itself
            for c in rounds:
                d = [a - b for a, b in zip(p, c['origin'])]
                t = dot(d, c['axis'])
                if abs(math.sqrt(max(0, dot(d, d) - t * t)) - c['radius']) < .01:
                    return c['axis']
            return None
        self.raw = list(self.verts)
        self.soft = {}                           # where a round runs out into a flat: no size along the flat's own direction
        for a in self.arcs:
            for p in (a['a'], a['b']):
                for k in range(3):
                    if abs(p[k] - a['c'][k]) < 1e-3 and abs(a['p'][k] - a['c'][k]) > 1e-2:
                        self.soft.setdefault(tuple(round(x, 2) for x in p), set()).add(k)
        self._patterns(rounds)
        self.on_round = on_round
        self.verts = [p for p in self.verts if not on_round(p)]
        sunk = [(h['center'], h['axis'], g['countersink']['diameter'] / 2) for g in self.holes['groups'] if g.get('countersink') for i in g['holes'] for h in [self.holes['holes'][i]]]
        self.cones = [q for q in self.cones if not any(abs(q[0]['r'] - r) < .1 and math.dist(q[0]['c'], c) < .2 for c, _, r in sunk)]
        self.bevel = {tuple(round(x, 2) for x in p) for p in ch}
        for h in self.holes['holes']:
            g = next(g for g in self.holes['groups'] if self.holes['holes'].index(h) in g['holes'])
            h['g'] = g

    def _patterns(self, rounds):
        """Five or more alike grooves or scallops evenly round one axis: one callout instead of a size for each."""
        self.patterns, by = [], {}
        for f in self.faces:
            c = f.get('cylinder')
            if c and not any(f['name'] in x['name'] and abs(x['r'] - c['radius']) < .01 for x in self.circles):
                k = max(range(3), key=lambda i: abs(c['axis'][i]))
                if abs(c['axis'][k]) > .999:
                    at = tuple(round(x, 2) for i, x in enumerate(c['origin']) if i != k)
                    by.setdefault((k, round(c['radius'], 2)), {}).setdefault(at, c)
        for (k, r), at in by.items():
            if len(at) < 5:
                continue
            m = [sum(p[i] for p in at) / len(at) for i in (0, 1)]
            d = [math.dist(p, m) for p in at]
            if d[0] < .5 or max(d) - min(d) > .03:
                continue
            ang = sorted(math.atan2(p[1] - m[1], p[0] - m[0]) for p in at)
            gap = [(b - a) % (2 * math.pi) for a, b in zip(ang, ang[1:] + ang[:1])]
            if max(gap) - min(gap) > .01:
                continue
            mine = lambda a: any(math.dist([x for i, x in enumerate(a['c']) if i != k], p) < .02 for p in at)
            arcs = [a for a in self.arcs if mine(a) and abs(a['r'] - r) < .01]
            self.patterns.append(dict(n=len(at), r=r, pcd=2 * d[0], arcs=arcs, k=k))
            rounds += list(at.values())
            for a in self.arcs:                          # the outline between the grooves: one circle
                if math.dist([x for i, x in enumerate(a['c']) if i != k], m) < .02 and not any(abs(c['r'] - a['r']) < .01 and math.dist(c['c'], a['c']) < .02 for c in self.circles):
                    self.circles.append(dict(c=a['c'], r=a['r'], p=a['p'], name=a['name'], broken=True))
            self.arcs = [a for a in self.arcs if not mine(a) and math.dist([x for i, x in enumerate(a['c']) if i != k], m) >= .02]


def hole_text(g, n=1, extra=''):
    """'4×Ø3.4 관통', 'M5 탭 깊이 8', with a second line for a counterbore or countersink."""
    x = f'{n}×' if n > 1 else ''
    deep = '관통' if g.get('through') else f"깊이 {fmt(g['depth'])}"
    s = f"{x}{g['thread']} 탭 {deep}" if g.get('thread') else f"{x}Ø{fmt(g['diameter'])} {deep}"
    if g.get('counterbore'):
        s += f"\nØ{fmt(g['counterbore']['diameter'])} 자리파기 깊이 {fmt(g['counterbore']['depth'])}"
    if g.get('countersink'):
        c = g['countersink']
        ang = c.get('angle_deg') or math.degrees(c.get('angle', math.pi / 2))
        s += f"\n접시자리파기 Ø{fmt(c['diameter'])}×{fmt(ang)}°"
    return s + extra


class Spots(dict):
    """Points found again by place on the view, to about 0.06 mm."""
    def put(self, u, v, p, tag=0):
        self.setdefault((tag, math.floor(u * 10), math.floor(v * 10)), (u, v, p))

    def at(self, u, v, tag=0):
        a, b = math.floor(u * 10), math.floor(v * 10)
        hit = [q for i in (0, -1, 1) for j in (0, -1, 1) for q in [self.get((tag, a + i, b + j))] if q and abs(q[0] - u) < .06 and abs(q[1] - v) < .06]
        return min(hit, key=lambda q: abs(q[0] - u) + abs(q[1] - v))[2] if hit else None


class Corner(list):
    """A virtual corner: where two edges would meet without their round."""
    def __init__(self, p, a, b):
        super().__init__(p)
        self.edges = (a, b)


def _unit3(v):
    l = math.sqrt(dot(v, v)) or 1
    return [x / l for x in v]


class View:
    def __init__(self, sheet, name, id, scale=1.0):
        self.sheet, self.name, self.id = sheet, name, id
        self.sides = {k: [] for k in ('top', 'bottom', 'left', 'right')}      # dimension requests per side
        self.calls, self.section_sides, self.is_section, self.is_iso, self.occ = [], set(), False, False, sheet.path
        self.read()

    def read(self):
        """Frame, box and strokes of the view as it stands."""
        i = self.sheet.c('drawing.view.inspect', view=self.id)
        d = i['direction']
        self.x, self.y, self.o = d['x'], d['y'], d.get('origin', [0, 0, 0])
        self.k = self._factor(i['settings']['scale']['value'])
        self.box = (*i['boundary_mm']['min'], *i['boundary_mm']['max'])
        e = i['extents']
        self.c2 = [(a + b) / 2 for a, b in zip(e['min'], e['max'])]
        self.at = [(self.box[0] + self.box[2]) / 2, (self.box[1] + self.box[3]) / 2]
        self.half = [(b - a) / 2 for a, b in zip(e['min'], e['max'])]
        if getattr(self, 'region', None):             # a detail view: its circle
            self.c2, self.half = list(self.region[0]), [self.region[1]] * 2

    @staticmethod
    def _factor(t):
        a, b = t.split(':')
        return float(a) / float(b)

    def uv(self, p):
        q = [a - b for a, b in zip(p, self.o)]
        return dot(q, self.x), dot(q, self.y)

    def paper(self, p):
        u, v = self.uv(p)
        return self.at[0] + (u - self.c2[0]) * self.k, self.at[1] + (v - self.c2[1]) * self.k

    def strokes(self):
        """Visible model lines in view coordinates (model mm): ('line', a, b) and ('arc', centre, r, start, sweep)."""
        out = []
        f = lambda p: ((p[0] - self.at[0]) / self.k + self.c2[0], (p[1] - self.at[1]) / self.k + self.c2[1])
        for g in self.sheet.groups('view', self.id):
            for it in g['items']:
                if it['kind'] == 'stroke' and it.get('width_mm', 0) > .3 and not it.get('pattern'):
                    for s in it['path']:
                        out.append(('line', f(s['a']), f(s['b'])) if s['type'] == 'line' else ('arc', f(s['center']), s['radius'] / self.k, s['start'], s['sweep']))
        return out

    def sees(self, p, tol=.08):
        """Does a drawn line pass through this model point? (strokes are read in auto_dims)"""
        x, y = self.uv(p)
        for s in self.st:
            pts = [s[1], s[2]] if s[0] == 'line' else arc_points(dict(center=s[1], radius=s[2], start=s[3], sweep=s[4]), 48)
            for a, b in zip(pts, pts[1:]):
                l = math.dist(a, b) or 1e-9
                t = max(0, min(1, ((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / l / l))
                if math.hypot(a[0] + t * (b[0] - a[0]) - x, a[1] + t * (b[1] - a[1]) - y) < tol:
                    return True
        return False

    def faces_arc(self, a):
        return all(abs(math.dist(self.uv(a[k]), self.uv(a['c'])) - a['r']) < .01 for k in ('p', 'a', 'b'))

    def toward(self):
        """Unit vector from the part to the viewer."""
        return [self.x[1] * self.y[2] - self.x[2] * self.y[1], self.x[2] * self.y[0] - self.x[0] * self.y[2], self.x[0] * self.y[1] - self.x[1] * self.y[0]]

    def disc(self, circles):
        """The circle that makes the whole outline of this view, if one does (drawn extents are good to about 0.1 mm)."""
        if abs(self.half[0] - self.half[1]) > .25:
            return None
        return next((c for c in circles if abs(c['r'] - self.half[0]) < .25 and math.dist(self.uv(c['c']), self.c2) < .25), None)

    def world_axis(self, i):
        """(world axis index, sign) of paper axis i, or None for a turned view."""
        v = (self.x, self.y)[i]
        for k in range(3):
            if abs(abs(v[k]) - 1) < 1e-6:
                return k, (1 if v[k] > 0 else -1)
        return None

    # -- asking for dimensions; they are placed when the sheet is drawn
    def dim(self, a, b, along=None, side=None, text=None, tol=None, ref=False):
        """Distance between two points of the model ((x, y, z) of a corner, a hole's centre …) along 'h' or 'v' (default: the longer)."""
        pa, pb = self.uv(num(list(a))), self.uv(num(list(b)))
        along = along or ('h' if abs(pa[0] - pb[0]) >= abs(pa[1] - pb[1]) else 'v')
        i = 0 if along == 'h' else 1
        if side is None:
            mid = (pa[1 - i] + pb[1 - i]) / 2 - self.c2[1 - i]
            side = ('top' if mid >= 0 else 'bottom') if along == 'h' else ('left' if mid <= 0 else 'right')
        u = sorted((pa[i], pb[i]))
        told = [float(x) for x in re.findall(r'\d+(?:\.\d+)?', text or '')]
        if told and '{value}' not in text and not any(abs(x - (u[1] - u[0])) < .06 for x in told):
            self.sheet.d.say(f'{self.sheet.title}: the size written as "{text}" measures {fmt(u[1] - u[0])} between the points given; use {{value}} or check the points')
        instead = []
        for q in (('top', 'bottom'), ('left', 'right'))[i]:            # yours takes the place of the automatic one
            instead += [r for r in self.sides[q] if max(abs(x - y) for x, y in zip(r['u'], u)) <= .05]
            self.sides[q] = [r for r in self.sides[q] if max(abs(x - y) for x, y in zip(r['u'], u)) > .05]
        self.sides[side].append(dict(a=num(list(a)), b=num(list(b)), u=u, text=text, tol=tol, ref=ref, order=1, instead=instead))
        return self

    def overall(self, along, side=None):
        i = 0 if along == 'h' else 1
        side = side or ('bottom' if along == 'h' else 'left')
        self.sides[side].append(dict(overall='horizontal' if along == 'h' else 'vertical', u=[self.c2[i] - self.half[i], self.c2[i] + self.half[i]], text=None, tol=None, ref=False, order=9))
        return self

    def callout(self, at, text, edge=None, inside=False):
        """Words with a leader to the edge nearest the point `at`. edge: other places the leader may point at."""
        self.calls.append(dict(kind='note', spots=[num(list(p)) for p in ([at] + list(edge or []))], text=text, inside=inside))
        return self

    def radius(self, at, count=1, text=None):
        """R of the arc nearest the point `at`; count for '4×R5'."""
        a = min(self.sheet.shape.arcs, key=lambda a: math.dist(a['p'], num(list(at))))
        self.calls.append(dict(kind='arc', spots=[self.sheet._arc_spot(a, self)], text=text or (f'{count}×' if count > 1 else '') + f"R{fmt(a['r'])}", inside=False))
        return self


class Sheet:
    def __init__(self, d, title, no='', paper='A3', part=None, kind='part', portrait=False, scale=None, material=None, finish=None, mass=None, qty=None, tol='m', name=None):
        self.d, self.title, self.no, self.paper, self.part, self.kind = d, title, no, paper, part, kind
        self.W, self.H = PAPER[paper] if not portrait else PAPER[paper][::-1]
        self.views, self.notes, self.fixed_scale, self.tol, self.todo, self.done, self.path = {}, [], scale, tol, [], False, []
        self.material, self.finish, self.mass, self.qty = material, finish, mass, qty
        self.boxes, self.leads, self._scene, self.scale = [], [], None, scale or (1, 1)
        self.page, self.hidden, self.has_list = (1, 1), [], False
        first = not d.sheets
        if d.drawing_id is None:
            r = d.cmd('drawing.create', name=d.name, template='iso-a3-part', language='ko', font=FONT, text_height=CAP, reply='short', first_sheet_name=name or title,
                      first_sheet_paper=dict(size={'standard': paper.lower()}, orientation='portrait' if portrait else 'landscape', dpi=300), omit_first_sheet_title_block=True)
            d.drawing_id, self.id = r['id'], r['sheets'][0]['id']
            d.cmd('drawing.set', profile=dict(edition='ISO 129-1:2018', id='sckit', name='sckit', version=1, angle_decimals=1, length_decimals=2, tolerance_decimals=2, repeat='times',
                                              number=dict(groups=False, leading_zero=True, marker='point', ties='half_even', trailing_zeros=False)))
        else:
            self.id = d.cmd('drawing.sheet.add', name=name or title, size={'standard': paper.lower()}, orientation='portrait' if portrait else 'landscape', title_block=None, title_block_overrides={})['sheet']
        self.first = first
        d.sheets.append(self)
        self.tb = (self.W - 190, 10, self.W - 10, 56)

    def c(self, id, **kw):
        self._scene = None if not id.endswith(('inspect', 'scene')) else self._scene
        return self.d.cmd(id, **kw)

    # -- reading what is drawn
    def groups(self, kind, obj=None):
        if self._scene is None:
            self._scene = self.d.cmd('drawing.scene', sheet=self.id)
        n = None if obj is None else sum('0123456789abcdefghjkmnpqrstvwxyz'.index(x) << 5 * i for i, x in enumerate(reversed(obj)))
        return [g for g in self._scene['scene']['groups'] if g['kind'] == kind and n in (None, g['object'])]

    # -- views
    def _source(self):
        out = {'source': {'occurrences': [self.path]}} if self.path else {}
        if self.part and self.part.beside:                     # a received file keeps several bodies in one place
            out['hide_bodies'] = [{'path': self.path, 'body': b} for b in self.part.beside]
        if self.hidden:
            out['hide'] = [q for p in self.hidden for q in p.paths()]
        return out

    def leave_out(self, hide=(), only=None):
        """Which parts this sheet does without: hide=[…], everything but only=[…], and always the reference parts."""
        every = self.d.parts + self.d.screws
        self.hidden = [p for p in every if p in hide or (only is not None and p not in only) or getattr(p, 'reference', False)]
        return self

    def shown(self):
        return [p for p in self.d.parts + self.d.screws if p not in self.hidden]

    def bodies(self):
        """Measured bodies of the parts on this sheet."""
        names = {n for p in self.shown() for n in self.d.placed(p)}
        return [b for b in self.d.cmd('inspect.measure')['bodies'] if b['name'] in names]

    def view(self, name, at=None, scale=None, style=None, exploded=None, source=None):
        """Add 'top', 'front', 'right', 'left', 'back', 'bottom' or 'iso' (also 'iso_front_left', 'iso_back_right' …)."""
        iso = name.startswith('iso')
        kw = dict(view=name, scale=scale_text(scale or (1, 1)), position_mm=at or [self.W / 2, self.H / 2], visual_style=style or ('shaded_visible' if iso and not exploded else 'visible'))
        kw.update(source or self._source())
        if exploded:
            kw['exploded'] = exploded
        r = self.c('drawing.view.base', sheet=self.id, **kw)
        v = View(self, name, r['view'])
        v.is_iso, v.own_scale, v.fixed = iso, scale, at
        self.views[name] = v
        if not iso and not exploded:
            self.c('drawing.auto_center_mark.set', view=v.id, enabled=True)
        return v

    def section(self, y=None, x=None, z=None, of=None, name=None):
        """Cut the part at y (seen from the front), x (seen from the right) or z (seen from the top)."""
        y, x, z = num(y), num(x), num(z)
        if of is None:
            of = 'front' if y is None else 'top' if 'top' in self.views or 'bottom' not in self.views else 'bottom'
        if of not in self.views:
            self.view(of)
        p = self.views[of]
        (u0, v0), (u1, v1) = [(p.c2[0] - s * p.half[0], p.c2[1] - s * p.half[1]) for s in (1, -1)]
        if y is not None:
            line, arrows = ([[u0, y], [u1, y]], 'left') if self.views[of].y[1] > 0 else ([[u0, -y], [u1, -y]], 'right')
        elif x is not None and of == 'front':
            line, arrows = [[x, v0], [x, v1]], 'left'
        elif x is not None:
            line, arrows = [[x, v0], [x, v1]], 'left'
        else:
            line, arrows = [[u0, z], [u1, z]], 'right'
        r = self.c('drawing.view.section', parent=p.id, line=dict(kind='full', points=line, arrows=arrows), place=dict(at=[self.W / 2, self.H / 2]))
        letter = r['letter']
        nm = name or f'section {letter}'
        self.c('drawing.view.edit', view=r['view'], set=dict(label=dict(words='단면', scale_words='척도')))
        v = View(self, nm, r['view'])
        v.is_section, v.letter, v.parent, v.fixed, v.own_scale = True, letter, p, None, None
        v.line = (line, arrows)
        p.section_sides |= {'left', 'right'} if y is not None or z is not None else {'top', 'bottom'}
        self.views[nm] = v
        self.c('drawing.auto_center_mark.set', view=v.id, enabled=True)
        return v

    def detail(self, of, at, r, scale):
        """Enlarge the circle of radius r round the model point `at` of view `of` (its name or the view)."""
        p = self.views[of] if isinstance(of, str) else of
        q = self.c('drawing.view.detail', parent=p.id, boundary=dict(circle=dict(centre=list(p.uv(num(list(at)))), radius=num(r))), scale=scale_text(scale), place=dict(at=[self.W / 2, self.H / 2]))
        self.c('drawing.view.edit', view=q['view'], set=dict(label=dict(words='상세', scale_words='척도')))
        v = View(self, f"detail {q['letter']}", q['view'])
        v.is_detail, v.own_scale, v.fixed, v.letter, v.parent = True, scale, None, q['letter'], p
        v.region = (p.uv(num(list(at))), num(r))
        v.read()
        self.views[v.name] = v
        return v

    def note(self, *lines):
        self.notes += lines
        return self

    def drop(self, *texts):
        """Take out automatic sizes or callouts that read like this ('R2', '45'); what you add afterwards stays."""
        for t in map(str, texts):
            n = 0
            for v in self.views.values():
                keep = [c for c in v.calls if t not in c['text'].split('\n')[0]]
                n += len(v.calls) - len(keep)
                v.calls = keep
                for side, reqs in v.sides.items():
                    keep = [r for r in reqs if self._label(r, v) != t]
                    n += len(reqs) - len(keep)
                    v.sides[side] = keep
            if not n:
                self.d.say(f'{self.title}: nothing reads "{t}", so nothing was dropped')
        return self

    # ---------- choosing views ----------
    def auto_views(self, section='auto', views=None):
        """Views that show every hole face-on and every step once; a section where something is hidden."""
        sh = self.shape = Shape(self.part)
        self._looks = {}
        size = [b - a for a, b in zip(sh.lo, sh.hi)]
        seen_by = {(2, 1): 'top', (2, -1): 'bottom', (1, -1): 'front', (1, 1): 'back', (0, 1): 'right', (0, -1): 'left'}
        isos = [n for n in views or () if n.startswith('iso')] or ['iso']
        views = [n for n in views or () if not n.startswith('iso')]
        want = list(views) or None
        self.free_choice = not views
        if want is None:
            want = ['top', 'front']
            for h in sh.holes['holes']:
                a = max(range(3), key=lambda i: abs(h['axis'][i]))
                if abs(h['axis'][a]) < .999:
                    continue
                side = seen_by[(a, -1 if h['axis'][a] > 0 else 1)]
                if h['through'] and side in ('bottom', 'left', 'back'):        # drilled right through: the usual view sees it too
                    far = sh.hi[a] if h['axis'][a] > 0 else sh.lo[a]
                    end = h['center'][a] + h['axis'][a] * h['depth']
                    if abs(end - far) < .01:
                        side = {'bottom': 'top', 'left': 'right', 'back': 'front'}[side]
                other = {'top': 'bottom', 'front': 'back', 'right': 'left'}
                other.update({b: a for a, b in other.items()})
                if not self._hole_seen(side, h) and self._hole_seen(other[side], h):
                    side = other[side]
                if side not in want:
                    want.append(side)
            slim = [f for f in sh.faces if f['surface_type'] != 'plane' and f.get('cylinder') and abs(f['cylinder']['axis'][0]) > .999] or \
                   [f for f in sh.faces if f['surface_type'] == 'plane' and abs(f['plane_normal'][0]) < 1e-6 and min(abs(f['plane_normal'][1]), abs(f['plane_normal'][2])) > 1e-3]
            if slim and 'right' not in want and 'left' not in want:
                want.append('right')
            if self._only_from_below(sh) and 'bottom' not in want:
                want.append('bottom')
                top, low = self._look('top'), self._look('bottom')
                only_top = any(h['axis'][2] < -.999 and not h['through'] for h in sh.holes['holes']) or getattr(self.part, 'lettering', None)
                if not only_top and all(any(abs(x - y) < .02 for y in low[k]) for k in (0, 1) for x in top[k]):
                    want.remove('top')
        self.bend_views, bend_cut = self._bend_profile(sh, want) if self.part.sheetmetal else ([], None)
        if self.part.sheetmetal and (self.free_choice or not views):
            want += [n for n in self.bend_views if n not in want]
        hidden = self._hidden_levels(sh)
        cut = None
        if section == 'auto' and bend_cut and self.free_choice:
            cut = bend_cut
        elif section == 'auto':
            if self.part.sheetmetal:
                hidden = {}
            deep = [h for h in sh.holes['holes'] if abs(h['axis'][2]) > .999 and (not h['through'] or h['g'].get('counterbore') or h['g'].get('countersink'))]
            if hidden or deep:
                cut = dict(y=self._best_cut(sh, hidden))
        elif section:
            cut = section if isinstance(section, dict) else dict(y=section)
        need_front = any(abs(h['axis'][1]) > .999 for h in sh.holes['holes'])
        if cut and 'y' in cut and not need_front:             # the section stands in for the front view when it shows every level, not when a step lies in front of the cut
            tall = {}
            for f in sh.faces:
                if f['surface_type'] == 'plane' and abs(f['plane_normal'][2]) > .999 and f['area'] > 4:
                    z = key(f['point'][2])
                    tall[z] = max(tall.get(z, -1e9), self._face_span(sh, f['name'], 1)[1])
            need_front = any(y < cut['y'] - .01 for y in tall.values()) and not {'right', 'left'} & set(want)
        if cut and 'y' in cut and not views and not need_front:
            want.remove('front')
        for v in want:
            self.view(v)
        if cut:
            s = self.section(**cut)
            s.slot = 'front' if 'y' in cut and 'front' not in self.views else 'extra'
        for n in dict.fromkeys(isos):
            self.view(n)
        return size

    def _bend_profile(self, sh, want):
        """Views along the bend lines, where the folded shape, its thickness and its radius can be seen: (names, cut when walls hide it all)."""
        r, along = self.part.sheetmetal['r'], {}
        for f in sh.faces:
            if f.get('cylinder') and abs(f['cylinder']['radius'] - r) < .01:
                a = f['cylinder']['axis']
                k = max(range(3), key=lambda i: abs(a[i]))
                if abs(a[k]) > .999:
                    along[k] = along.get(k, 0) + 1
        names = []
        for k in along:
            for n in sorted({0: ('right', 'left'), 1: ('front', 'back'), 2: ('top', 'bottom')}[k], key=lambda n: n not in (want or ())):
                if any(abs(x[2] - r) < .05 for x in self._look(n)['arcs']):
                    names.append(n)
                    break
        if names or not along:
            return names, None
        k = max(along, key=along.get)
        if k == 2:
            return [], dict(z=(sh.lo[2] + sh.hi[2]) / 2)
        o = 1 - k                                               # cut across the longest bends, beside the holes rather than through them
        mid, span = (sh.lo[k] + sh.hi[k]) / 2, sh.hi[k] - sh.lo[k]
        holes = [(h['center'][k], h['g']['diameter'] / 2) for h in sh.holes['holes'] if abs(h['axis'][k]) < .5] + [(a['c'][k], a['r']) for a in sh.arcs]
        free = lambda x: min([abs(x - c) - q for c, q in holes], default=9)
        at = max((mid + span * j / 40 for j in range(-14, 15)), key=lambda x: (min(free(x), 2), -abs(x - mid)))
        return [], {'xyz'[k]: at}

    def _bend_sizes(self, sh, flat):
        """Thickness and inside radius on the view that shows the bends."""
        t, r = self.part.sheetmetal['t'], self.part.sheetmetal['r']
        for v in sorted(flat, key=lambda v: (v.name not in self.bend_views, not v.is_section)):
            ax = [v.world_axis(0), v.world_axis(1)]
            arcs = [a for a in sh.arcs if abs(a['r'] - r) < .01 and v.faces_arc(a) and v.sees(a['p'])]
            if None in ax or not arcs:
                continue
            v.calls.append(dict(kind='arc', spots=[self._arc_spot(a, v) for a in arcs], text=f'안쪽 R{fmt(r)}', inside=False))
            ends = []                                           # the cut end of a wall: a line as long as the sheet is thick
            for e in sh.lines:
                a, b = v.uv(e['start']), v.uv(e['end'])
                for i in (0, 1):
                    if abs(abs(a[i] - b[i]) - t) < .01 and abs(a[1 - i] - b[1 - i]) < .01 and v.sees(e['mid']):
                        ends.append((v.half[1 - i] - abs(a[1 - i] - v.c2[1 - i]), i, e, a))
            if ends:
                _, i, e, a = min(ends, key=lambda q: round(q[0], 2))
                up = a[1 - i] >= v.c2[1 - i]
                side = ('top' if up else 'bottom') if i == 0 else ('right' if up else 'left')
                v.sides[side].append(dict(a=e['start'], b=e['end'], u=sorted((v.uv(e['start'])[i], v.uv(e['end'])[i])), text='t{value}', tol=None, ref=False, order=0))
            return v

    def _look(self, name):
        """Coordinates of the visible straight lines from one side: {world axis: set of values}."""
        if name in self._looks:
            return self._looks[name]
        r = self.c('drawing.view.snapshot', view=name, scale='1:1', scene=False, **({'source': {'occurrences': [self.path]}} if self.path else {}))
        out = self._looks[name] = {}
        mv = [(r['extents']['min'][i] + r['extents']['max'][i]) / 2 - (r['boundary_mm']['min'][i] + r['boundary_mm']['max'][i]) / 2 for i in (0, 1)]
        out['arcs'] = [(q['center'][0] + mv[0], q['center'][1] + mv[1], q['radius']) for l in r['lines'] for p in l['pieces'] if p['visibility'] == 'visible' for q in p['path'] if q['type'] == 'arc']
        for i in (0, 1):
            k = max(range(3), key=lambda j: abs(UV[name][i][j]))
            sg = UV[name][i][k]
            c = (r['boundary_mm']['min'][i] + r['boundary_mm']['max'][i]) / 2
            m = (r['extents']['min'][i] + r['extents']['max'][i]) / 2
            out[k] = {key((q['a'][i] - c + m) * sg) for l in r['lines'] for p in l['pieces'] if p['visibility'] == 'visible' for q in p['path']
                      if q['type'] == 'line' and abs(q['a'][i] - q['b'][i]) < 1e-3 and abs(q['a'][1 - i] - q['b'][1 - i]) > .5}
        return out

    def _hole_seen(self, name, h):
        c = [dot(h['center'], a) for a in UV[name]]
        r = [x / 2 for x in (h['g']['diameter'], (h['g'].get('counterbore') or {}).get('diameter'), (h['g'].get('countersink') or {}).get('diameter')) if x]
        return any(math.hypot(x - c[0], y - c[1]) < .05 and any(abs(z - q) < .05 for q in r) for x, y, z in self._look(name)['arcs'])

    def _only_from_below(self, sh):
        """Upright walls that show from below but not from above (a lid's lip, a recess underneath)."""
        if self.part.sheetmetal:
            return False
        walls = {k: {key(f['point'][k]) for f in sh.faces if f['surface_type'] == 'plane' and abs(f['plane_normal'][k]) > .999 and f['area'] > 15} for k in (0, 1)}
        if not any(walls.values()):
            return False
        top = self._look('top')
        miss = {k: {x for x in walls[k] if not any(abs(x - y) < .02 for y in top[k])} for k in walls}
        if not any(miss.values()):
            return False
        low = self._look('bottom')
        return any(any(abs(x - y) < .02 for y in low[k]) for k in miss for x in miss[k])

    def _hidden_levels(self, sh):
        """Heights (z) of flat faces that the outside views from the front and the side do not show."""
        out = {}
        for f in sh.faces:
            if f['surface_type'] == 'plane' and abs(f['plane_normal'][2]) > .999 and f['area'] > 4:
                z = f['point'][2]
                if min(abs(z - sh.lo[2]), abs(z - sh.hi[2])) > .01:
                    out.setdefault(key(z), []).append(f)
        if not out:
            return {}
        shown = self._look('front')[2]
        return {z: f for z, f in out.items() if not any(abs(z - s) < .02 for s in shown)}

    def _best_cut(self, sh, hidden):
        """y of the cut that meets most hidden steps and kinds of hole, near the middle when equal."""
        mid = (sh.lo[1] + sh.hi[1]) / 2
        hs = [h for h in sh.holes['holes'] if abs(h['axis'][2]) > .999]
        span = {f['name']: self._face_span(sh, f['name'], 1) for fs in hidden.values() for f in fs}
        cand = sorted({key(mid)} | {key(h['center'][1]) for h in hs}, key=lambda y: abs(y - mid))

        def score(y):
            s = sum(1.5 for z, fs in hidden.items() if any(span[f['name']][0] < y < span[f['name']][1] for f in fs))
            kinds = {(h['g']['diameter'], h['g'].get('thread'), key(h['center'][2])) for h in hs if abs(h['center'][1] - y) < .01 and (not h['through'] or h['g'].get('counterbore') or h['g'].get('countersink'))}
            return s + len(kinds) * 1.2 + .4 * len({h['g']['diameter'] for h in hs if abs(h['center'][1] - y) < .01}) - (abs(y - mid) + .1 * (y > mid)) / (sh.hi[1] - sh.lo[1] + 1)
        return max(cand, key=score)

    @staticmethod
    def _face_span(sh, name, axis):
        v = [p[axis] for e in sh.edges if name in e['name'].split('|') or name in e['name'] for p in (e['start'], e['mid'], e['end'])]
        return (min(v), max(v)) if v else (0, 0)

    # ---------- finding what to dimension ----------
    def auto_dims(self):
        sh = self.shape
        lo, hi = sh.lo, sh.hi
        flat = [v for v in self.views.values() if not v.is_iso and not getattr(v, 'is_detail', False)]
        covered = {0: set(), 1: set(), 2: set()}
        # corners seen in each view: value on an axis -> (how much the line runs through the whole view, points)
        found = {0: {}, 1: {}, 2: {}}
        for v in flat:
            ax = [v.world_axis(0), v.world_axis(1)]
            if None in ax:
                continue
            v.st = v.strokes()
            near = Spots()
            for p in sh.verts:
                if tuple(round(x, 2) for x in p) not in sh.bevel:
                    near.put(*v.uv(p), p)
            rims = Spots()                                   # a round top seen edge-on has no corner: its outermost points stand in
            for c in sh.circles:
                if any(c is x for q in sh.cones for x in q):
                    continue
                a = self._axis_uv(c, v)
                i = None if a is None or math.hypot(*a) < .999 else 0 if abs(a[0]) > .999 else 1 if abs(a[1]) > .999 else None
                if i is not None:
                    d = (v.x, v.y)[1 - i]
                    for sg in (1, -1):
                        q = [x + sg * c['r'] * y for x, y in zip(c['c'], d)]
                        w = v.uv(q)
                        rims.put(*w, q, i)
            for s in v.st:
                if s[0] != 'line':
                    continue
                (x0, y0), (x1, y1) = s[1], s[2]
                for i, same, ln in ((0, abs(x0 - x1) < EPS, abs(y0 - y1)), (1, abs(y0 - y1) < EPS, abs(x0 - x1))):
                    if same and ln >= .4:
                        pts = [q for p in (s[1], s[2]) for q in [near.at(*p)] if q] or [q for p in (s[1], s[2]) for q in [rims.at(*p, i)] if q]
                        self._seen(found, v, ax[i][0], i, pts, 1 - min(1, ln / (2 * v.half[1 - i] + 1e-9)))
            for p in self._slants(sh, v):
                ax_r = None if isinstance(p, Corner) else sh.on_round(p)
                for i in (0, 1):
                    if ax_r and abs(dot(ax_r, (v.x, v.y)[i])) < .999:      # where a slope runs into a round wall: only its height means something
                        continue
                    self._seen(found, v, ax[i][0], i, [p], .9)
        self.floor_levels = set()
        self.told_depths = set()
        self._floors(found, sh, flat)
        if self.part.sheetmetal:
            self._sheet_levels(found, sh)
        # circles seen face on: holes, bosses, the outline
        self._told_floors = []
        self._round_things(sh, flat, covered)
        for k, z in self._told_floors:              # a long hole's floor is in its callout
            covered[k].add(z)
        # wall thickness that repeats
        for h in sh.holes['holes']:                 # a counterbore's or a blind hole's bottom is in its callout
            k = max(range(3), key=lambda i: abs(h['axis'][i]))
            for t in ((h['g'].get('counterbore') or {}).get('depth'), None if h['through'] else h['depth']):
                if t:
                    z = key(h['center'][k] + h['axis'][k] * t)
                    if not any(f['surface_type'] == 'plane' and abs(f['plane_normal'][k]) > .999 and abs(f['point'][k] - z) < .02 and f['area'] > 3.2 * (h['g'].get('counterbore') or h['g'])['diameter'] ** 2 for f in sh.faces):
                        r = max([h['g']['diameter']] + [(h['g'].get(n) or {}).get('diameter', 0) for n in ('counterbore', 'countersink')]) / 2
                        if not any(abs(c['c'][k] - z) < .02 and c['r'] > r + .05 and abs(c['p'][k] - z) < .02 for c in sh.circles):
                            covered[k].add(z)
        wall = None if self.part.sheetmetal else self._wall(sh)
        self.wall = wall
        if self.part.sheetmetal:
            m = self.part.sheetmetal
            shown = self._bend_sizes(sh, flat)
            self.profile = shown and shown.name
            self.notes.append(f"판 두께 {fmt(m['t'])}mm, 지시 없는 굽힘은 안쪽 반지름 R{fmt(m['r'])}로 한다.")
        for k in range(3):
            inner = {s: w for s, w in found[k].items() if lo[k] + .01 < s < hi[k] - .01 and s not in covered[k]}
            if wall:
                for o, s in wall[1].get(k, []) + [q for _, ps in self.ribs for q in ps.get(k, [])]:
                    inner.pop(s, None)
                    if abs(o + s - lo[k] - hi[k]) < .02:   # a rib on the centre line
                        inner.pop(o, None)
                        self._symmetric()
            by = {}
            for s, w in inner.items():
                best = max(w, key=lambda n: w[n][0])
                by.setdefault(best, []).append(s)
            for n, vals in by.items():
                self._steps(self.views[n], k, sorted(vals), found[k], lo, hi)
        for f in sh.faces:                          # keyways no view steps down into: said where the shaft is seen from its end
            k = next((i for i in range(3) if f['surface_type'] == 'plane' and abs(f['plane_normal'][i]) > .999), None)
            groove = k is not None and (k, key(f['point'][k])) not in self.told_depths and self._groove(k, key(f['point'][k]))
            if groove:
                a = max(range(3), key=lambda i: abs(groove[1][i]))
                views = sorted((v for v in flat if v.world_axis(0) and v.world_axis(1) and k in (v.world_axis(0)[0], v.world_axis(1)[0])), key=lambda v: a in (v.world_axis(0)[0], v.world_axis(1)[0]))
                along = [p[a] for p in groove[2:]]
                seen = all(key(x) in found[a] and min(x - lo[a], hi[a] - x) > .02 for x in (min(along), max(along)))      # a groove open at the end has its length in the words
                if views:
                    self.told_depths.add((k, key(f['point'][k])))
                    views[0].callout(groove[2], ('홈 ' if seen else f'홈 길이 {fmt(max(along) - min(along))}, ') + f'깊이 {fmt(groove[0])}', edge=groove[3:])
        if wall:
            self._wall_dim(found, wall, flat)
        self._overalls(flat, lo, hi, sh)
        self._radii(sh, flat, wall and wall[0])
        self._turned_rounds(sh, flat)
        if self.free_choice:                        # a side view that ends up saying nothing only takes room
            for n in [n for n in ('right', 'left', 'back', 'bottom') if n in self.views]:
                v = self.views[n]
                if not v.calls and not any(v.sides.values()) and not any(getattr(w, 'parent', None) is v for w in self.views.values()):
                    self.c('selection.delete', items=[dict(type='drawing', drawing=self.d.drawing_id, object=v.id)])
                    del self.views[n]

    def _groove(self, k, z):
        """[how far the floor of a keyway at level z lies below the round it is cut into (the step of the shaft it is on), the shaft's axis, points on the floor's edges], or None."""
        sh = self.shape
        best = None
        for f in sh.faces:
            if f['surface_type'] != 'plane' or abs(f['plane_normal'][k]) < .999 or abs(f['point'][k] - z) > .02:
                continue
            edges = [e for e in sh.edges if f['name'] in e['name'].split('|') and e in sh.lines]
            if not edges or all(sh.on_round(p) for e in edges for p in (e['start'], e['end'])):       # a flat milled on a pin gets its size across
                continue
            for c in sh.faces:                      # a real shaft goes most of the way round; a rounded edge does not
                y = c.get('cylinder')
                if not y or abs(y['axis'][k]) > 1e-3 or (z - y['origin'][k]) * f['plane_normal'][k] <= 0:
                    continue
                ends = [dot(q, y['axis']) for e in sh.edges if c['name'] in e['name'].split('|') for q in (e.get('start'), e.get('end')) if q]
                ends += [dot(q['c'], y['axis']) for q in sh.circles if c['name'] in q['name'].split('|') and abs(q['r'] - y['radius']) < .01]
                d = y['radius'] - abs(z - y['origin'][k])
                off = [p - q for p, q in zip(f['point'], y['origin'])]
                side = math.sqrt(max(0, dot(off, off) - dot(off, y['axis']) ** 2 - (z - y['origin'][k]) ** 2))
                if ends and c['area'] > 1.2 * math.pi * y['radius'] * (max(ends) - min(ends)) and min(ends) - .01 <= dot(f['point'], y['axis']) <= max(ends) + .01 and d > .05 and side < y['radius'] and (best is None or d < best[0]):
                    best = [d, y['axis']] + [[(x + y) / 2 for x, y in zip(e['start'], e['end'])] for e in edges]
        return best

    def _floors(self, found, sh, flat):
        """Flat floors whose corners all lie on a round wall (a keyway in a shaft, a flat milled on a pin): their level counts too."""
        for f in sh.faces:
            if f['surface_type'] != 'plane' or f['area'] < 4:
                continue
            k = max(range(3), key=lambda i: abs(f['plane_normal'][i]))
            z = f['point'][k]
            if abs(f['plane_normal'][k]) < .999 or key(z) in found[k] or not sh.lo[k] + .01 < z < sh.hi[k] - .01:
                continue
            pts = [p for e in sh.edges if f['name'] in e['name'].split('|') and e in sh.lines for p in (e['start'], e['end'])]
            mid = (sh.lo[k] + sh.hi[k]) / 2
            if not all(sh.on_round(p) for p in pts) or f['plane_normal'][k] * (z - mid) <= 0:      # a D-shaped hole's flat looks inwards: say that one yourself
                continue
            for v in sorted(flat, key=lambda v: not v.is_section):
                i = next((i for i in (0, 1) if v.world_axis(i) and v.world_axis(i)[0] == k), None)
                if pts and i is not None and any(q[0] == 'line' and abs(q[1][i] - q[2][i]) < EPS and abs(q[1][i] - v.uv(pts[0])[i]) < .03 for q in v.st):
                    found[k][key(z)] = {v.name: [.5, pts]}
                    self.floor_levels.add((k, key(z)))
                    break

    def _seen(self, found, v, k, i, pts, weight):
        pts = [p for p in pts if isinstance(p, Corner) or k not in self.shape.soft.get(tuple(round(x, 2) for x in p), ())]
        if pts:
            cur = found[k].setdefault(key(pts[0][k]), {}).setdefault(v.name, [0, []])
            cur[0] = max(cur[0], weight + (.05 if v.is_section else 0))
            cur[1] += pts

    def _slants(self, sh, v):
        """The two points that fix every sloping line seen in v: its ends, or where it would meet its neighbour if the corner were not rounded."""
        drawn = [s for s in v.st if s[0] == 'line' and min(abs(s[1][0] - s[2][0]), abs(s[1][1] - s[2][1])) > .3 and max(abs(s[1][0] - s[2][0]), abs(s[1][1] - s[2][1])) > 6]
        groups = []
        for e in sh.lines:
            a, b = v.uv(e['start']), v.uv(e['end'])
            if any(min(math.dist(a, s[1]) + math.dist(b, s[2]), math.dist(a, s[2]) + math.dist(b, s[1])) < .6 for s in drawn):
                d = _unit3([y - x for x, y in zip(e['start'], e['end'])])
                for g in groups:                         # pieces of one line, cut by a slot
                    f, h = g[0]
                    w = [y - x for x, y in zip(f['start'], e['start'])]
                    if abs(abs(dot(d, h)) - 1) < 1e-6 and math.sqrt(max(0, dot(w, w) - dot(w, h) ** 2)) < 1e-3:
                        g.append((e, h))
                        break
                else:
                    groups.append([(e, d)])
        out = []
        for g in groups:
            d = g[0][1]
            ends = sorted(((dot(p, d), p, e) for e, _ in g for p in (e['start'], e['end'])), key=lambda t: t[0])
            for _, p, e in (ends[0], ends[-1]):
                arc = next((a for a in sh.arcs if min(math.dist(a['a'], p), math.dist(a['b'], p)) < 1e-3 and abs(dot(d, _unit3([x - y for x, y in zip(a['c'], p)]))) < 1e-3), None)
                if not arc:
                    out.append(p)
                    continue
                q = arc['b'] if math.dist(arc['a'], p) < 1e-3 else arc['a']
                f = next((l for l in sh.lines if l is not e and min(math.dist(l['start'], q), math.dist(l['end'], q)) < 1e-3 and abs(dot(_unit3([y - x for x, y in zip(l['start'], l['end'])]), d)) < .9999
                          and abs(dot([y - x for x, y in zip(l['start'], l['end'])], v.toward())) < 1e-3), None)
                if f:                                    # the virtual corner of e and f
                    h = _unit3([y - x for x, y in zip(f['start'], f['end'])])
                    w = [y - x for x, y in zip(p, q)]
                    c = dot(d, h)
                    t = (dot(w, d) - c * dot(w, h)) / (1 - c * c)
                    out.append(Corner([x + t * y for x, y in zip(p, d)], e['mid'], f['mid']))
        return out

    def _sheet_levels(self, found, sh):
        """Keep the outer face of every wall; reliefs, corner gaps and inner faces are the bend rule's business."""
        t, r = self.part.sheetmetal['t'], self.part.sheetmetal['r']
        for k in range(3):
            mid = (sh.lo[k] + sh.hi[k]) / 2
            ok = {key(f['point'][k]) for f in sh.faces if f['surface_type'] == 'plane' and abs(f['plane_normal'][k]) > .999 and f['area'] > 12 * t}
            keep = []
            for s in sorted(found[k], key=lambda s: -abs(s - mid)):
                edge = min(abs(s - sh.lo[k]), abs(s - sh.hi[k]))
                if edge < .01 or (s in ok and edge > 2 * (t + r) + .5 and all(abs(s - q) > 2 * (t + r) + .5 for q in keep)):
                    keep.append(s)
            for s in list(found[k]):
                if s not in keep:
                    del found[k][s]

    def _anchor(self, found, val, name, side_axis, high):
        pts = found[val][name][1] if name in found[val] else next(iter(found[val].values()))[1]
        return max(pts, key=lambda p: p[side_axis] * (1 if high else -1))

    def _steps(self, v, k, vals, found, lo, hi):
        """Chain of steps along world axis k in view v, from the lower end; the last gap is left to the overall size."""
        i = 0 if v.world_axis(0)[0] == k else 1
        other = v.world_axis(1 - i)
        ends = [key(lo[k]), key(hi[k])]
        mid = (lo[k] + hi[k]) / 2
        for x in list(vals):                              # a keyway: its depth in words, from the round it is cut into
            groove = self._groove(k, x)
            if groove:
                vals = [y for y in vals if y != x]
                if (k, x) not in self.told_depths:
                    self.told_depths.add((k, x))
                    v.callout(groove[2], f'홈 깊이 {fmt(groove[0])}', edge=groove[3:])
        twins = [(x, y) for x in vals for y in vals if x < y and abs(x + y - 2 * mid) < .02]
        if twins and k < 2:
            vals = [x for x in vals if not any(x in t for t in twins) and abs(x - mid) > .02]
            self._symmetric()
        else:
            twins = []
        chain = [ends[0]] + vals + [ends[1]]
        if not vals:
            pairs = []
        elif len(vals) == 1:
            pairs = [(chain[0], chain[1])] if vals[0] - lo[k] <= hi[k] - vals[0] else [(chain[1], chain[2])]
        else:
            pairs = list(zip(chain, chain[1:]))[:-1] if vals[0] - lo[k] <= hi[k] - vals[-1] + .01 else list(zip(chain, chain[1:]))[1:]
        pairs += twins
        span = (lo[other[0]], hi[other[0]]) if other[1] > 0 else (-hi[other[0]], -lo[other[0]])

        def near_side(pair):
            """The side both ends lie nearer to, so that extension lines do not run across the part."""
            top = bottom = 0
            for x in pair:
                if x in found:
                    q = [p[other[0]] * other[1] for p in found[x].get(v.name, next(iter(found[x].values())))[1]]
                    top, bottom = top + span[1] - max(q), bottom + min(q) - span[0]
            return top - bottom
        whole = sum(near_side(q) for q in pairs)
        for a, b in pairs:
            d = near_side((a, b))
            high = d < 0 if abs(d) > .15 * (span[1] - span[0]) else whole <= 1e-6
            side = ('top' if high else 'bottom') if i == 0 else ('right' if high else 'left')
            try:
                pa, pb = (self._anchor(found, s, v.name, other[0], high == (other[1] > 0)) if s in found else self._corner(k, s, other[0], high == (other[1] > 0)) for s in (a, b))
            except SolidCraftError:                       # the part ends on a round side: from its outermost line there
                known = [x for x in (a, b) if (k, x) in self.floor_levels]
                if not known:
                    continue
                a, b = (ends[0], known[0]) if known[0] > mid else (known[0], ends[1])       # a keyway's floor is measured from the far side of the shaft
                at = self._anchor(found, known[0], v.name, other[0], high == (other[1] > 0))
                pa, pb = ([x if j == k else y for j, y in enumerate(at)] for x in (a, b))
                if self._side_face(pa, v, i) is None or self._side_face(pb, v, i) is None:
                    continue
            v.sides[side].append(dict(a=pa, b=pb, u=sorted((v.uv(pa)[i], v.uv(pb)[i])), text=None, tol=None, ref=False, order=1))

    def _symmetric(self):
        t = '위치 치수가 없는 형상은 중심선에 대칭이다.'
        if t not in self.notes:
            self.notes.append(t)

    def _corner(self, k, val, axis, high):
        pts = [p for p in self.shape.verts if abs(p[k] - val) < .02] or [c['s'] for c in self.shape.circles if 's' in c and abs(c['c'][k] - val) < .02 and abs(c['p'][k] - val) < .02]
        if not pts:
            raise SolidCraftError(f'no corner at {"xyz"[k]}={val}')
        return max(pts, key=lambda p: p[axis] * (1 if high else -1))

    def _wall(self, sh):
        """Thickness that at least three walls or floors share: (t, {axis: [(outer, inner)]}). It is given once, and in the notes."""
        n = {}
        for k in range(3):
            mid = (sh.lo[k] + sh.hi[k]) / 2
            fs = {(key(f['point'][k]), f['plane_normal'][k] > 0) for f in sh.faces if f['surface_type'] == 'plane' and abs(f['plane_normal'][k]) > .999 and f['area'] > 20}
            for a, up in fs:
                for b, up2 in fs:
                    if not up and up2 and .4 < b - a <= 6:
                        o, i = (a, b) if abs(a - mid) >= abs(b - mid) else (b, a)
                        n.setdefault(key(b - a), {}).setdefault(k, []).append((o, i))
        best = max(n, key=lambda t: sum(map(len, n[t].values())), default=None)
        self.ribs = [(t, ps) for t, ps in n.items() if t != best and t <= 3 and sum(map(len, ps.values())) >= 3]
        return (best, n[best]) if best and sum(map(len, n[best].values())) >= 3 and len(n[best]) >= 2 else None

    def _wall_dim(self, found, wall, flat):
        t, pairs = wall
        self.notes.append(f'지시 없는 살두께는 {fmt(t)}mm로 한다.' + ''.join(f' 리브 두께는 {fmt(r)}mm.' for r, _ in self.ribs[:1]))
        for v in sorted(flat, key=lambda v: (not v.is_section, v.name != 'top')):
            for i in (0, 1):
                k = v.world_axis(i)[0]
                for o, q in pairs.get(k, []):
                    a, b = sorted((o, q))
                    if all(x in found[k] and v.name in found[k][x] for x in (a, b)):
                        w = v.world_axis(1 - i)
                        high = True if i == 0 else o > q
                        pa, pb = (self._anchor(found[k], x, v.name, w[0], high == (w[1] > 0)) for x in (a, b))
                        v.sides['top' if i == 0 else 'right' if high else 'left'].append(dict(a=pa, b=pb, u=sorted((v.uv(pa)[i], v.uv(pb)[i])), text=None, tol=None, ref=False, order=0))
                        return

    def _round_things(self, sh, flat, covered):
        """Hole callouts with their count, hole positions, bosses."""
        used = []
        for v in flat:
            if v.is_section:
                continue
            d = v.toward()
            broken = [(v.uv(c['c']), c['r']) for c in sh.circles if c.get('broken')]
            round_seen = [(s[1], s[2]) for s in v.st if s[0] == 'arc' and (abs(s[4]) > 2.5 or any(math.dist(s[1], a) < .02 and abs(s[2] - b) < .02 for a, b in broken))]
            vis = lambda c, r: any(math.dist(c, a) < .02 and abs(r - b) < .02 for a, b in round_seen)
            groups, slots = {}, self._slots(sh, v)
            for j, h in enumerate(sh.holes['holes']):
                if j in used or abs(dot(h['axis'], d)) < .999:
                    continue
                c, g = v.uv(h['center']), h['g']
                radii = [x / 2 for x in (g['diameter'], (g.get('counterbore') or {}).get('diameter'), (g.get('countersink') or {}).get('diameter')) if x]
                if g.get('thread') and not any(vis(c, r) for r in radii):
                    radii.append(float(g['thread'].split('x')[0].strip('M')) / 2)
                if any(vis(c, r) for r in radii) or (key(h['g']['diameter']) not in {key(2 * q['r']) for q in sh.patterns} and self._rim(sh, v, h['center'], radii)):
                    used.append(j)
                    groups.setdefault(id(g), []).append(h)
            cs = []                                     # centres, one list per kind of hole
            for hs in groups.values():
                g = hs[0]['g']
                r = max([g['diameter']] + [(g.get(x) or {}).get('diameter', 0) for x in ('counterbore', 'countersink')]) / 2
                pcd = self._pcd(hs, sh, v)
                rim = lambda h: [c for c in sh.circles if abs(c['r'] - r) < .01 and math.dist(v.uv(c['c']), v.uv(h['center'])) < .01]
                spots = [dict(c=max(rim(h), key=lambda c: dot(c['c'], d))['c'], r=r) for h in hs if rim(h)]
                if not spots:                             # drilled into a curved wall: the rim is no circle, so the leader goes to a point on it
                    tap = [float(g['thread'].split('x')[0].strip('M')) / 2] if g.get('thread') else []
                    placed = False
                    for h in hs:
                        where = self._from_edges(v, h['center'])
                        pts = self._rim(sh, v, h['center'], [g['diameter'] / 2] + tap)
                        if pts:
                            v.calls.append(dict(kind='note', spots=pts[:2], text=hole_text(g) + (f'\n{where}' if where else ''), inside=False))
                            placed = True
                    if placed:
                        continue
                else:
                    v.calls.append(dict(kind='hole', spots=spots, text=hole_text(g, len(hs), f'\nPCD Ø{fmt(pcd)} {len(hs)}등분' if pcd else ''), inside=False))
                if not pcd:
                    cs.append([h['center'] for h in hs])
            for q in sh.patterns:
                seen_arcs = [a for a in q['arcs'] if any(s[0] == 'arc' and math.dist(s[1], v.uv(a['c'])) < .02 and abs(s[2] - a['r']) < .02 for s in v.st)]
                if seen_arcs and not q.get('done') and abs(d[q['k']]) > .999:
                    q['done'] = True
                    v.calls.append(dict(kind='arc', spots=[self._arc_spot(a, v) for a in seen_arcs[:8]], text=f"{q['n']}×R{fmt(q['r'])} 등간격\n중심원 Ø{fmt(q['pcd'], 1)}", inside=False))
            for s in slots:
                v.calls.append(dict(kind='note', spots=[c['p'] for c in s['ends']], text=s['text'], inside=False))
                cs.append(s['centres'])
            self._positions(sh, v, cs, covered)
            # discs and bosses standing towards the viewer
            hole_c = [(v.uv(h['center']), x) for h in sh.holes['holes'] for x in (h['g']['diameter'] / 2, (h['g'].get('counterbore') or {}).get('diameter', 0) / 2, (h['g'].get('countersink') or {}).get('diameter', 0) / 2)]
            boss = {}
            for c in sh.circles:
                w = v.uv(c['c'])
                if vis(w, c['r']) and not any(c is q[1] for q in sh.cones) and not any(math.dist(w, a) < .02 and abs(c['r'] - b) < .05 for a, b in hole_c) and not (v.disc(sh.circles) and abs(c['r'] - max(v.half)) < .25) and self._flat_on(c, v):
                    boss.setdefault(key(c['r']), {})[(key(w[0]), key(w[1]))] = c
            for r, bs in boss.items():
                if any(key(b['r']) == r for b in getattr(self, '_bosses', [])):
                    continue
                self._bosses = getattr(self, '_bosses', []) + list(bs.values())
                n = len(bs)
                v.calls.append(dict(kind='hole', spots=[dict(c=b['c'], r=b['r']) for b in bs.values()], text=(f'{n}×' if n > 1 else '') + f'Ø{fmt(2 * r)}', inside=False))
                self._positions(sh, v, [[b['c'] for b in bs.values()]], covered)
        told = {key(b['r']) for b in getattr(self, '_bosses', [])} | {key(x) for _, x in [(0, h['g']['diameter'] / 2) for h in sh.holes['holes']]} | {key((h['g'].get(n) or {}).get('diameter', 0) / 2) for h in sh.holes['holes'] for n in ('counterbore', 'countersink')}
        whole = [w.disc(sh.circles) for w in flat]
        for c in sh.circles:                             # a round step no view shows face on: as Ø on a side view
            if key(c['r']) in told or any(w and abs(w['r'] - c['r']) < .3 for w in whole) or any(c is q[1] for q in sh.cones) or c.get('broken'):
                continue
            for v in flat:
                a = self._axis_uv(c, v)
                i = None if a is None or math.hypot(*a) < .999 else 0 if abs(a[1]) > .999 else 1
                if i is None:
                    continue
                p, q = ([x + g * c['r'] * y for x, y in zip(c['c'], (v.x, v.y)[i])] for g in (-1, 1))
                m = v.uv(c['c'])
                if not any(s[0] == 'line' and abs(s[1][1 - i] - m[1 - i]) < .02 and abs(s[2][1 - i] - m[1 - i]) < .02 and abs(abs(s[1][i] - s[2][i]) - 2 * c['r']) < .05 for s in v.st):
                    continue
                told.add(key(c['r']))
                up = m[1 - i] >= v.c2[1 - i]
                v.sides[('top' if up else 'bottom') if i == 0 else ('right' if up else 'left')].append(dict(a=p, b=q, u=sorted((v.uv(p)[i], v.uv(q)[i])), text='Ø{value}', tol=None, ref=False, order=1, rim=c['p']))
                break
        left = [h for j, h in enumerate(sh.holes['holes']) if j not in used]
        if left:
            scallops = {key(2 * q['r']) for q in sh.patterns}
            self.missed = sorted({hole_text(h['g']).split('\n')[0] for h in left if key(h['g']['diameter']) not in scallops})

    @staticmethod
    def _rim(sh, v, centre, radii, seen=True):
        """Drawn edge points round a hole seen along its axis, for rims that are no circles (drilled into a curved wall)."""
        c, d = v.uv(centre), v.toward()
        on = lambda p: any(abs(math.dist(v.uv(p), c) - r) < .02 for r in radii)
        wall = [f['name'] for f in sh.faces if f['surface_type'] != 'plane' and not (f.get('cylinder') and abs(dot(f['cylinder']['axis'], d)) > .999)]
        curved = lambda e: any(e['name'].startswith(n + '|') or e['name'].endswith('|' + n) for n in wall)
        return [e['mid'] for e in sh.edges if on(e['mid']) and on(e['start']) and curved(e) and (not seen or v.sees(e['mid']))]

    @staticmethod
    def _from_edges(v, centre):
        """'왼쪽에서 20, 아래에서 24': where a hole sits when no dimension can hold on to its rim. The middle is left out."""
        out = []
        for i, (lo, hi) in enumerate((('왼쪽', '오른쪽'), ('아래', '위'))):
            d = v.uv(centre)[i] - v.c2[i]
            if abs(d) > .02:
                out.append(f'{lo if d < 0 else hi}에서 {fmt(v.half[i] - abs(d))}')
        return ', '.join(out)

    @staticmethod
    def _flat_on(c, v):
        w = v.uv(c['p'])
        return abs(math.dist(w, v.uv(c['c'])) - c['r']) < .01

    def _slots(self, sh, v):
        """Long holes: pairs of half-circles of one radius seen face on."""
        half, out = [a for a in sh.arcs if abs(a['ang'] - math.pi) < .02 and v.faces_arc(a)], []
        seen, by = set(), {}
        close = lambda p, q: math.dist(p, q) < .01
        joined = lambda a, b: any((close(e['start'], p) and close(e['end'], q)) or (close(e['end'], p) and close(e['start'], q)) for e in sh.lines for p in (a['a'], a['b']) for q in (b['a'], b['b']))
        for a in half:
            wa = v.uv(a['c'])
            if not v.sees(a['p']):
                continue
            for b in half:
                wb = v.uv(b['c'])
                if b is not a and abs(a['r'] - b['r']) < .01 and .05 < math.dist(wa, wb) and abs(math.dist(v.uv(a['p']), v.uv(b['p'])) - math.dist(wa, wb) - 2 * a['r']) < .02:
                    k = tuple(sorted([(key(wa[0]), key(wa[1])), (key(wb[0]), key(wb[1]))]))
                    if k not in seen and joined(a, b):          # one long hole, not the far ends of two in a row
                        seen.add(k)
                        by.setdefault((key(2 * a['r']), key(math.dist(wa, wb) + 2 * a['r'])), []).append((a, b))
        for (w, l), ps in by.items():
            if len(ps) == 1 and abs(max(v.half) * 2 - l) < .3 and abs(min(v.half) * 2 - w) < .3:
                continue                                   # the part's own outline
            n = f'{len(ps)}×' if len(ps) > 1 else ''
            out.append(dict(text=f'{n}장공 {fmt(w)}×{fmt(l)}{self._slot_depth(sh, v, *ps[0])}', ends=[x for p in ps for x in p], centres=[[(i + j) / 2 for i, j in zip(a['c'], b['c'])] for a, b in ps]))
            self._slot_r = getattr(self, '_slot_r', set()) | {key(w / 2)}
        return out

    def _slot_depth(self, sh, v, a, b):
        """' 깊이 4.5' for a long hole with a floor, '' for one that goes through."""
        d = v.toward()
        near = [x for x in sh.arcs for y in (a, b) if math.dist(v.uv(x['c']), v.uv(y['c'])) < .02 and abs(x['r'] - y['r']) < .02]
        for f in sh.faces:
            if f['surface_type'] == 'plane' and dot(f['plane_normal'], d) > .999:
                low = [x for x in near if f['name'] in x['name'].split('|') and abs(dot(x['c'], d) - dot(f['point'], d)) < .01]
                ca, cb, q = v.uv(a['c']), v.uv(b['c']), v.uv(f['point'])
                l = math.dist(ca, cb)
                t = max(0, min(1, ((q[0] - ca[0]) * (cb[0] - ca[0]) + (q[1] - ca[1]) * (cb[1] - ca[1])) / l / l))
                inside = math.hypot(ca[0] + t * (cb[0] - ca[0]) - q[0], ca[1] + t * (cb[1] - ca[1]) - q[1]) < a['r']
                if low and inside:
                    rim = [dot(p, d) for e in sh.edges for p in (e['start'], e['mid'], e['end']) if any(abs(math.dist(v.uv(p), c) - a['r']) < .03 for c in (ca, cb))]
                    k = max(range(3), key=lambda i: abs(d[i]))
                    self._told_floors.append((k, key(f['point'][k])))
                    return f" 깊이 {fmt(max(rim) - dot(f['point'], d))}"
        return ''

    def _pcd(self, hs, sh, v):
        """Pitch circle diameter when three or more alike holes divide a circle evenly round the part's centre and the outline is round."""
        if len(hs) < 3 or not v.disc(sh.circles):
            return None
        w = [v.uv(h['center']) for h in hs]
        r = [math.dist(p, v.c2) for p in w]
        if max(r) - min(r) > .02 or r[0] < .1:
            return None
        a = sorted(math.atan2(p[1] - v.c2[1], p[0] - v.c2[0]) for p in w)
        gaps = [(y - x) % (2 * math.pi) for x, y in zip(a, a[1:] + a[:1])]
        return 2 * r[0] if max(gaps) - min(gaps) < .002 else None

    def _positions(self, sh, v, groups, covered):
        """Where round things sit: from the edge to the first, then from one to the next; even rows as '4×30=120'."""
        cs = [c for g in groups for c in g]
        for i in (0, 1):
            k, sg = v.world_axis(i)
            o, so = v.world_axis(1 - i)
            vals = sorted({key(c[k]) for c in cs} - covered[k] - {key(sh.lo[k]), key(sh.hi[k])})
            mid = (sh.lo[k] + sh.hi[k]) / 2
            if v.disc(sh.circles):
                vals = [x for x in vals if abs(x - mid) > .01]             # round part: its centre is the datum
            if not vals:
                continue
            covered[k] |= set(vals)
            rows = []
            for g in groups:                            # a row of three or more at one pitch gets one dimension of its own
                r = sorted({key(c[k]) for c in g})
                gap = [round(b - a, 2) for a, b in zip(r, r[1:])]
                if len(r) > 2 and max(gap) - min(gap) < .011 and len(set(r) & set(vals)) > 1:
                    rows.append((r, gap[0], g))
            high = sum((c[o] - (sh.lo[o] + sh.hi[o]) / 2) * so for c in cs) > 1e-6
            side = ('bottom' if not high and i == 0 and v.name != 'top' else 'top') if i == 0 else ('right' if high else 'left')
            hi_pt = side in ('top', 'right')
            pick = lambda x: max((c for c in cs if abs(c[k] - x) < .01), key=lambda c: c[o] * so * (1 if hi_pt else -1))
            whole = v.disc(sh.circles)
            if whole:
                for x in vals:
                    if not any(abs(x + y - 2 * mid) < .02 and y < x for y in vals):
                        v.sides[side].append(dict(a={'c': whole['c']}, b={'c': pick(x)}, u=sorted((v.uv(whole['c'])[i], v.uv(pick(x))[i])), text=None, tol=None, ref=False, order=2))
                continue
            for r, gap, g in rows:
                q = lambda x: max((c for c in g if abs(c[k] - x) < .01), key=lambda c: c[o] * so * (1 if hi_pt else -1))
                a, b = q(r[0]), q(r[-1])
                v.sides[side].append(dict(a={'c': a}, b={'c': b}, u=sorted((v.uv(a)[i], v.uv(b)[i])), text=f'{len(r) - 1}×{fmt(gap)}={{value}}', tol=None, ref=False, order=2))
                centred = abs(r[0] + r[-1] - 2 * mid) < .02
                if centred:
                    self._symmetric()
                vals = [x for x in vals if x not in (r if centred else r[1:])]
            twins = [(x, y) for x in vals for y in vals if x < y and abs(x + y - 2 * mid) < .02]
            if twins and any(abs(x - mid) < .02 for x in vals):    # what sits on the centre line needs no size of its own
                self._symmetric()
                vals = [x for x in vals if abs(x - mid) > .02]
            if not vals:
                continue
            if len(twins) > 1:
                self._symmetric()
                for a, b in twins:
                    v.sides[side].append(dict(a={'c': pick(a)}, b={'c': pick(b)}, u=sorted((v.uv(pick(a))[i], v.uv(pick(b))[i])), text=None, tol=None, ref=False, order=2))
                vals = [x for x in vals if not any(x in t for t in twins) and abs(x - mid) > .02]
                if not vals:
                    continue
            start = sh.lo[k] if vals[0] - sh.lo[k] <= sh.hi[k] - vals[-1] + .01 else sh.hi[k]
            seq = vals if start == sh.lo[k] else vals[::-1]
            prev = None
            corner = [p for p in sh.verts if abs(p[k] - start) < .02] or [c['s'] for c in sh.circles if 's' in c and abs(c['c'][k] - start) < .02 and abs(c['p'][k] - start) < .02]
            steps = []
            if corner:
                steps.append((max(corner, key=lambda p: p[o] * so * (1 if hi_pt else -1)), {'c': pick(seq[0])}))
            near = max(5, .06 * (sh.hi[k] - sh.lo[k]))
            last = seq[0]
            for x in seq[1:]:
                if abs(x - last) >= near:
                    steps.append(({'c': pick(last)}, {'c': pick(x)}))
                    last = x
                else:                           # too close for the chain: from the nearer edge on its own
                    e = min((sh.lo[k], sh.hi[k]), key=lambda q: abs(q - x))
                    cn = [p for p in sh.verts if abs(p[k] - e) < .02]
                    if cn:
                        steps.append((max(cn, key=lambda p: p[o] * so * (1 if hi_pt else -1)), {'c': pick(x)}))
            for a, b, *t in steps:
                pa, pb = (p['c'] if isinstance(p, dict) else p for p in (a, b))
                v.sides[side].append(dict(a=a, b=b, u=sorted((v.uv(pa)[i], v.uv(pb)[i])), text=t[0] if t else None, tol=None, ref=False, order=2))

    def _overalls(self, flat, lo, hi, sh):
        """Outside size once per axis, in the view that already has most of that axis' dimensions."""
        order = {0: ('top', 'front', 'bottom', 'back'), 1: ('top', 'right', 'left', 'bottom'), 2: ('front', 'right', 'left', 'back')}
        round_done = False
        for k in (2, 0, 1):
            vs = [v for v in flat if any(v.world_axis(i)[0] == k for i in (0, 1))]
            if not vs:
                continue
            v = min(vs, key=lambda v: (-1 if v.name == getattr(self, 'profile', None) and not v.is_section else order[k].index(v.name) if v.name in order[k] else (.5 if v.is_section and k == 2 else 5)))
            i = 0 if v.world_axis(0)[0] == k else 1
            round_here = [w for w in flat if w.disc(sh.circles) and any(w.world_axis(j)[0] == k for j in (0, 1))]
            if round_here:                              # a turned part: its diameter once, on the side view if there is one
                if round_done:
                    continue
                round_done = True
                v = next((w for w in vs if w not in round_here and w.is_section), None) or next((w for w in vs if w not in round_here), v)
                i = 0 if v.world_axis(0)[0] == k else 1
            pair = ('top', 'bottom') if i == 0 else ('left', 'right')
            side = max(pair, key=lambda s: (len(v.sides[s]), s in ('left', 'top')))
            v.overall('h' if i == 0 else 'v', side)

    @staticmethod
    def _arc_spot(a, v):
        c, m = v.uv(a['c']), v.uv(a['p'])
        return dict(c=[x + (y - z) for x, y, z in zip(a['c'], a['p'], a['p'])], r=a['r'], mid=math.atan2(m[1] - c[1], m[0] - c[0]), span=a['ang'] / 2)

    def _radii(self, sh, flat, wall):
        """Rounds seen face on, once per radius with their number; chamfers at 45°."""
        done, small = set(), {}
        slot_r = getattr(self, '_slot_r', set()) | {key(c['r']) for c in sh.circles}
        for v in flat:
            by = {}
            for a in sh.arcs:
                if not v.faces_arc(a) or key(a['r']) in slot_r:
                    continue
                w = v.uv(a['c'])
                if any(s[0] == 'arc' and math.dist(s[1], w) < .02 and abs(s[2] - a['r']) < .02 for s in v.st):
                    by.setdefault(key(a['r']), {})[(key(w[0]), key(w[1]))] = a
            for r in sorted(by, reverse=True):
                if self.part.sheetmetal and any(abs(r - q) < .02 for q in (self.part.sheetmetal['r'], self.part.sheetmetal['r'] + self.part.sheetmetal['t'])):
                    continue
                if r in done or (wall and any(abs(r + wall - q) < .02 for q in done if not isinstance(q, tuple))):
                    continue
                done.add(r)
                spots = list(by[r].values())
                v.calls.append(dict(kind='arc', spots=[self._arc_spot(a, v) for a in spots], text=(f'{len(spots)}×' if len(spots) > 1 else '') + f'R{fmt(r)}', inside=False))
            if self.part.sheetmetal:
                self._bend_angles(sh, v, done)
                continue
            cham = {}
            for s in v.st:
                if s[0] == 'line':
                    dx, dy = abs(s[1][0] - s[2][0]), abs(s[1][1] - s[2][1])
                    if .2 < dx <= 6 and abs(dx - dy) < .01:
                        cham.setdefault(key(dx), []).append(s)
            for c, ss in cham.items():
                if ('C', c) in done:
                    continue
                done.add(('C', c))
                pts = []
                for s in ss:
                    m = [(s[1][0] + s[2][0]) / 2, (s[1][1] + s[2][1]) / 2]
                    pts += [e['mid'] for e in sh.lines if math.dist(v.uv(e['mid']), m) < .05][:1]
                    for big, _ in sh.cones:              # a turned chamfer: its rim, seen edge-on
                        for d in (v.x, v.y):
                            for sg in (1, -1):
                                q = [x + big['r'] * (sg * .9988 * y + .05 * z) for x, y, z in zip(big['c'], d, v.toward())]      # just beside the seam
                                if min(math.dist(v.uv(q), s[1]), math.dist(v.uv(q), s[2])) < .002 * big['r'] + .02 and not any(math.dist(q, z) < .02 for z in pts):
                                    pts.append(q)
                if pts:
                    turned = sum(abs(b['r'] - q['r'] - c) < .01 for b, q in sh.cones)
                    n = turned or len(pts)
                    v.calls.append(dict(kind='note', spots=pts, text=(f'{n}×' if n > 1 else '') + f'C{fmt(c)}', inside=False))

    def _turned_rounds(self, sh, flat):
        """Rounds that run round an axis (a cup's bottom edge, a shaft's shoulder): R on a view square to the axis."""
        told = set()
        for f in sh.faces:
            if f['surface_type'] != 'torus':
                continue
            for v in sorted(flat, key=lambda v: not v.is_section):
                try:
                    r = self.c('drawing.dimension.add', view=v.id, dry_run=True, kind={'torus': {'face': {'point': f['point'], 'path': v.occ} if v.occ else f['point']}})
                except SolidCraftError:
                    continue
                lay = r.get('layout') or {}
                if not r.get('value') or not lay.get('arrows') or key(r['value']) in told or any(c['text'].split('×')[-1] == f"R{fmt(r['value'])}" for w in flat for c in w.calls):
                    break
                told.add(key(r['value']))
                tip, way = lay['arrows'][0]['tip'], lay['arrows'][0]['points']
                at = [(t - a) / v.k + c for t, a, c in zip(tip, v.at, v.c2)]       # the arrow's tip on the view, in model mm
                p = [o + at[0] * x + at[1] * y for o, x, y in zip(v.o, v.x, v.y)]
                v.calls.append(dict(kind='note', spots=[p], text=f"R{fmt(r['value'])}", inside=False, torus=f['point']))
                break

    def _bend_angles(self, sh, v, done):
        """Sheet metal walls that do not stand square: their angle to the base."""
        for s in v.st:
            if s[0] == 'line':
                dx, dy = abs(s[1][0] - s[2][0]), abs(s[1][1] - s[2][1])
                if min(dx, dy) > 1 and math.hypot(dx, dy) > 2.5 * self.part.sheetmetal['t']:
                    ang = round(math.degrees(math.atan2(dy, dx)), 1)
                    m = [(p + q) / 2 for p, q in zip(s[1], s[2])]
                    pts = [e['mid'] for e in sh.lines if math.dist(v.uv(e['mid']), m) < .05][:1]
                    if pts and ('°', ang) not in done:
                        done.add(('°', ang))
                        v.calls.append(dict(kind='note', spots=pts, text=f'바닥과 {fmt(ang, 1)}°', inside=False))

    # ---------- placing everything ----------
    ROW, GAP = 7.0, 9.0

    def _rows(self, v, k):
        """Row and text place of every dimension beside view v at scale k; returns {side: number of rows}."""
        n = {}
        for side, reqs in v.sides.items():
            i = 0 if side in ('top', 'bottom') else 1
            taken, seen, todo = [], set(), []
            for r in reqs:
                r['row'] = None
            for r in reqs:
                sig = (key(r['u'][0]), key(r['u'][1]), r['text'])
                if sig[:2] in seen or r['u'][1] - r['u'][0] < 1e-3:
                    r['row'] = None
                    continue
                seen.add(sig[:2])
                todo.append(r)
            for r in sorted(todo, key=lambda r: (r['order'] == 9, round(r['u'][1] - r['u'][0], 1), r['order'], r['u'][0])):
                a, b = ((x - v.c2[i]) * k for x in r['u'])
                w = text_width(self._label(r, v), CAP) + 1.5
                if w < b - a - .5:
                    opts = [(a, b, None if b - a > w + 8 else (a + b) / 2)]
                else:                               # words outside: first the side nearer the edge, then further along the line
                    far = [(4, 1), (4, -1), (8, 1), (8, -1), (12, 1), (12, -1), (17, 1), (17, -1), (23, 1), (23, -1)]
                    opts = [(a, b + w + o + 1, b + w/2 + o) if g * (1 if a + b >= 0 else -1) > 0 else (a - w - o - 1, b, a - w/2 - o) for o, g in far]
                others = [(q, (x - v.c2[i]) * k) for q in todo if q is not r for x in q['u']]
                row, ok = 0, None
                while ok is None:
                    clear = [o for o in opts if not any(q == row and o[0] < d - .1 and c + .1 < o[1] for q, c, d in taken)]
                    crossed = lambda o: o[2] is not None and len(opts) > 1 and any(o[2] - w/2 < s < o[2] + w/2 and not a - .1 <= s <= b + .1 for q, s in others if q.get('row') is None or q['row'] >= row)
                    ok = next((o for o in clear if not crossed(o)), clear[0] if clear and row > 4 else None)
                    row += ok is None
                taken.append((row, ok[0], ok[1]))
                r['row'], r['t'] = row, ok[2]
            n[side] = 1 + max((r['row'] for r in reqs if r.get('row') is not None), default=-1)
        return n

    def _label(self, r, v):
        x = fmt(r['u'][1] - r['u'][0])
        if 'overall' in r and any(abs(c['r'] * 2 - (r['u'][1] - r['u'][0])) < .25 for c in (self.shape.circles if self.part else [])):
            x = 'Ø' + x
        if r['text']:
            x = r['text'].replace('{value}', x)
        if r['tol']:
            x += ' ' + limit_text(r['tol'])
        return f'({x})' if r['ref'] else x

    def _start(self, v, side):
        for d in self.views.values():                      # the letter of a detail's circle stands outside the view
            if getattr(d, 'is_detail', False) and d.parent is v and side == 'right' and v.c2[0] + v.half[0] - d.region[0][0] - d.region[1] < 8 / v.k:
                return 17.0
        return 14.0 if side in v.section_sides else self.GAP

    def _margins(self, v, k):
        n = self._rows(v, k)
        m = {s: (self._start(v, s) + (c - 1) * self.ROW + 6 if c else (13 if s in v.section_sides else 4)) for s, c in n.items()}
        if v.is_section or getattr(v, 'is_detail', False):
            m['bottom'] += 11 if v.is_section else 20
        if v.calls:
            w = max(text_width(l, CAP) for c in v.calls for l in c['text'].split('\n')) + 8
            m['right' if n['right'] <= n['left'] else 'left'] += min(w, 46)
            if n['top'] == 0 and len(v.calls) > 1:
                m['top'] += 9
        return m

    def _plan(self, k, cells):
        """Column and row sizes for views placed in cells {name: (col, row)}; None when it does not fit."""
        x0, y0, x1, y1 = self.area
        L, R, T, B = {}, {}, {}, {}
        for n, (c, r) in cells.items():
            v = self.views[n]
            if v.is_iso:
                L[c], R[c], T[r], B[r] = max(L.get(c, 0), 30), max(R.get(c, 0), 30), max(T.get(r, 0), 22), max(B.get(r, 0), 22)
                continue
            s = v.own_scale[0] / v.own_scale[1] if v.own_scale else k
            m = self._mcache.get(n) or self._mcache.setdefault(n, self._margins(v, s))
            L[c] = max(L.get(c, 0), v.half[0] * s + m['left'])
            R[c] = max(R.get(c, 0), v.half[0] * s + m['right'])
            T[r] = max(T.get(r, 0), v.half[1] * s + m['top'])
            B[r] = max(B.get(r, 0), v.half[1] * s + m['bottom'])
        w, h = sum(L.values()) + sum(R.values()), sum(T.values()) + sum(B.values())
        if w > x1 - x0 or h > y1 - y0:
            return None
        gx, gy = (x1 - x0 - w) / len(L), (y1 - y0 - h) / len(T)
        pos, x = {}, x0
        cx, cell = {}, {}
        for c in sorted(L):
            g = min(gx, 60)
            cx[c] = x + g/2 + L[c]
            cell[c] = (x, x + g + L[c] + R[c])
            x += g + L[c] + R[c]
        shift = (x1 - x) / 2
        cy, y, cellr = {}, y1, {}
        for r in sorted(T):
            g = min(gy, 45)
            cy[r] = y - g/2 - T[r]
            cellr[r] = (y - g - T[r] - B[r], y)
            y -= g + T[r] + B[r]
        shifty = (y - y0) / 2
        for n, (c, r) in cells.items():
            pos[n] = (cx[c] + shift, cy[r] - shifty)
        self._cell = {n: (cell[c][0] + shift, cellr[r][0] - shifty, cell[c][1] + shift, cellr[r][1] - shifty) for n, (c, r) in cells.items()}
        return pos

    def _arrange(self):
        """Possible places for the views on the grid, third angle."""
        names = list(self.views)
        base, extra, iso = {}, [], [n for n in names if self.views[n].is_iso]
        for n in names:
            v = self.views[n]
            if v.is_iso or v.fixed:
                continue
            if n in ('top', 'front', 'bottom', 'left', 'right', 'back'):
                base[n] = {'top': (1, 0), 'front': (1, 1), 'bottom': (1, 2), 'left': (0, 1), 'right': (2, 1), 'back': (3, 1)}[n]
            elif getattr(v, 'slot', '') == 'front':
                base[n] = (1, 1)
            else:
                extra.append(n)
        free = [(c, r) for r in (1, 0, 2) for c in (2, 1, 3, 0, 4) if (c, r) not in base.values()]
        out = []
        import itertools
        n = len(extra) + len(iso)
        for places in itertools.permutations(free if n < 4 else free[:8], n):
            cells = dict(base)
            cells.update(zip(extra + iso, places))
            out.append(cells)
        return out or [base]

    def layout(self):
        self.area = (15, self.tb[3] + 5, self.W - 15, self.H - 14)
        if self.W - 190 < 60:                      # narrow paper: the title block takes the whole width
            self.area = (14, self.tb[3] + 4, self.W - 14, self.H - 13)
        note_h = self._notes_height()
        self.area = (self.area[0], max(self.area[1], note_h + 18), *self.area[2:])
        if not any(not v.is_iso and not v.fixed for v in self.views.values()):      # pictures only: as large as the paper allows, side by side
            vs = [v for v in self.views.values() if not v.fixed]
            w, h = (self.area[2] - self.area[0]) / max(len(vs), 1), self.area[3] - self.area[1]
            fits = lambda q: all(2 * v.half[0] * q[0] / q[1] <= w - 16 and 2 * v.half[1] * q[0] / q[1] <= h - 16 for v in vs)
            self.scale = self.fixed_scale or next((q for q in SCALES if fits(q)), SCALES[-1])
            for j, v in enumerate(vs):
                v.own_scale = v.own_scale or self.scale
                self.c('drawing.view.edit', view=v.id, set=dict(scale=scale_text(v.own_scale), place=dict(at=[self.area[0] + (j + .5) * w, (self.area[1] + self.area[3]) / 2])))
                v.read()
            return
        grid = self._arrange()
        scales = [self.fixed_scale] if self.fixed_scale else SCALES
        def cost(cells):                           # prefer: iso top right, extras close to where they belong
            t = 0
            for n, (c, r) in cells.items():
                v = self.views[n]
                if v.is_iso:
                    t += abs(c - 2) + 2 * r
                elif n not in UV and getattr(v, 'slot', '') != 'front':
                    p = getattr(v, 'parent', None)
                    pc = cells.get(p.name, (1, 1)) if p else (1, 1)
                    t += 1.5 * abs(c - pc[0]) + 1.5 * abs(r - pc[1]) + (0 if r else .5)
            return t
        grid = sorted(((cost(c), i, c) for i, c in enumerate(grid)), key=lambda t: t[:2])
        for s in scales:
            k = s[0] / s[1]
            best = None
            self._mcache = {}
            for e0, _, cells in grid:
                if best and e0 >= best[0]:
                    break
                pos = self._plan(k, cells)
                if pos:
                    e = e0
                    for n in cells:                  # a pictorial view squeezed into a corner is worth less
                        v = self.views[n]
                        if v.is_iso:
                            x0, y0, x1, y1 = self._cell[n]
                            e += 4 * (1 - min(1, (x1 - x0 - 8) / (2 * v.half[0] * k), (y1 - y0 - 8) / (2 * v.half[1] * k)))
                    if not best or e < best[0]:
                        best = (e, cells, pos, dict(self._cell))
            if best:
                break
        else:
            self.d.say(f'{self.title}: the views do not fit on {self.paper}; use a larger paper')
            s, cells = scales[-1], grid[0][2]
            self.area = (15, 15, self.W * 3, self.H * 3)
            self._mcache = {}
            best = (0, cells, self._plan(s[0] / s[1], cells), dict(self._cell))
        self.scale = s
        _, cells, pos, cell = best
        for v in self.views.values():
            if not v.is_iso:
                self._rows(v, v.own_scale[0] / v.own_scale[1] if v.own_scale else s[0] / s[1])
        self.c('drawing.sheet.set', sheet=self.id, scale=scale_text(s))
        for n, v in self.views.items():
            if v.is_iso or v.fixed:
                continue
            self.c('drawing.view.edit', view=v.id, set=dict(scale=scale_text(v.own_scale or s), place=dict(at=list(pos[n]))))
            v.read()
            if v.is_section:                       # the cutting line sticks out 5 mm on paper on both sides
                (a, b), arrows = v.line
                i = 0 if a[1] == b[1] else 1
                out = 5 / v.parent.k
                a, b = [list(q) for q in (a, b)]
                a[i] -= out
                b[i] += out
                self.c('drawing.view.edit', view=v.id, set=dict(line=dict(kind='full', points=[a, b], arrows=arrows)))
        for n, v in self.views.items():
            if v.is_iso and not v.fixed:
                x0, y0, x1, y1 = cell[n]
                rm = [(x1 - x0) / 2 - 4, (y1 - y0) / 2 - 4]
                k = next((q for q in SCALES if q[0] / q[1] <= (s[0] / s[1]) * 1.01 and all(h * q[0] / q[1] <= m for h, m in zip(v.half, rm))), (1, 100))
                self.c('drawing.view.edit', view=v.id, set=dict(scale=scale_text(v.own_scale or k), place=dict(at=[(x0 + x1) / 2, (y0 + y1) / 2])))
                v.read()

    def _ref(self, p, v, i=0):
        """A model point as SolidCraft's dimensions take it: a corner, or a circle's centre."""
        path = {'path': v.occ} if v.occ else {}
        if isinstance(p, Corner):
            return {'intersection': {k: {'edge': e} for k, e in zip('ab', p.edges)}, **path}
        if isinstance(p, dict):
            d = v.toward()
            c = [c for c in self.shape.circles if math.dist(v.uv(c['c']), v.uv(p['c'])) < .01 and abs(math.dist(v.uv(c['p']), v.uv(c['c'])) - c['r']) < .01]
            if c:
                return {'centre': max(c, key=lambda c: dot(c['c'], d))['p'], **path}
            a = [a for a in self.shape.arcs if math.dist(v.uv(a['c']), v.uv(p['c'])) < .01]
            if a:
                return {'centre': a[0]['p'], **path}
            q = v.uv(p['c'])                        # middle of a long hole: its end's centre has one coordinate, its side's middle the other
            a = [a for a in self.shape.arcs if abs(v.uv(a['c'])[i] - q[i]) < .01 and abs(a['ang'] - math.pi) < .02]
            if a:
                return {'centre': min(a, key=lambda a: math.dist(a['c'], p['c']))['p'], **path}
            e = [e for e in self.shape.lines if abs(v.uv(e['mid'])[i] - q[i]) < .01]
            if not e:
                raise SolidCraftError('nothing on the part to measure to there')
            return {'midpoint': min(e, key=lambda e: math.dist(e['mid'], p['c']))['mid'], **path}
        if min(math.dist(p, q) for q in self.shape.raw + [[9e9] * 3]) > .01:      # not a corner: a hole's centre, or a corner level with it
            c = [c for c in self.shape.circles if math.dist(c['c'], p) < .05]
            if c:
                return {'centre': c[0]['p'], **path}
            u = v.uv(p)
            lv = [q for q in self.shape.verts if abs(v.uv(q)[i] - u[i]) < .02]
            c = [c for c in self.shape.circles if abs(v.uv(c['c'])[i] - u[i]) < .02]
            if lv:
                p = min(lv, key=lambda q: math.dist(q, p))
            elif c:
                return {'centre': min(c, key=lambda c: math.dist(c['c'], p))['p'], **path}
            elif not any(abs(math.dist(c['c'], p) - c['r']) < .01 and abs(math.dist(c['p'], p) - math.sqrt(2) * c['r']) < math.sqrt(2) * c['r'] + .01 for c in self.shape.circles):
                raise SolidCraftError(f'nothing on the part is level with {[round(x, 2) for x in p]}')
        return {'point': p, **path} if path else p

    def _clean_axes(self, v):
        """SolidCraft draws a centre line for every hole it looks at from the side, hidden ones too: leave those out."""
        for q in self.shape.patterns:
            for a in {tuple(round(x, 1) for x in a['c']): a for a in q['arcs']}.values():
                self._no_mark(v, a)
        every = v.strokes()
        st = [s for s in every if s[0] == 'line']
        for c in self.shape.circles:
            ax = self._axis_uv(c, v)
            if ax is not None and math.hypot(*ax) < 1e-3:
                if not any(s[0] == 'arc' and math.dist(s[1], v.uv(c['c'])) < .02 for s in every):
                    self._no_mark(v, c)
                continue
            i = None if ax is None else 0 if abs(ax[0]) < 1e-3 else 1 if abs(ax[1]) < 1e-3 else None
            if i is None or math.hypot(*ax) < 1e-3:
                continue
            u = v.uv(c['c'])
            if i in (0, 1) and self._overlong(v, i, u[i]):
                pass
            elif any(abs(s[1][i] - s[2][i]) < EPS and abs(abs(s[1][i] - u[i]) - c['r']) < .02 for s in st):
                continue
            self._no_mark(v, c)

    def _clean_rims(self, v):
        """The same for holes in curved walls: no centre mark where the hole itself is not drawn."""
        v.st = v.strokes()
        for h in self.shape.holes['holes']:
            if abs(dot(h['axis'], v.toward())) > .999:
                r = [h['g']['diameter'] / 2]
                rim = self._rim(self.shape, v, h['center'], r, seen=False)
                if rim and not self._rim(self.shape, v, h['center'], r):
                    for p in rim:
                        self._no_mark(v, {'p': p})

    def _no_mark(self, v, c):
        try:
            self.c('drawing.auto_center_mark.exclude', view=v.id, edge={'point': c['p'], 'path': v.occ} if v.occ else c['p'])
        except SolidCraftError:
            pass

    def _overlong(self, v, i, val):
        """An axis line of an imported or bored-out hole can run far past the part."""
        x = v.at[i] + (val - v.c2[i]) * v.k
        for g in self.groups('centre_mark', v.id):
            for it in g['items']:
                for s in it.get('path', []):
                    if s['type'] == 'line' and abs(s['a'][i] - x) < .05 and abs(s['b'][i] - x) < .05:
                        j = 1 - i
                        if min(s['a'][j], s['b'][j]) < v.box[j] - 6 or max(s['a'][j], s['b'][j]) > v.box[j + 2] + 6:
                            return True
        return False

    def _axis_uv(self, c, v):
        """The axis of a circle's cylinder on the view's plane."""
        for f in self.shape.faces:
            if f.get('cylinder') and f['name'] in c['name'] and abs(f['cylinder']['radius'] - c['r']) < .01:
                a = f['cylinder']['axis']
                return dot(a, v.x), dot(a, v.y)

    def _turned(self, c, v):
        a = self._axis_uv(c, v)
        return a is not None and math.hypot(*a) < 1e-3

    def _place_dims(self, v):
        self._rows(v, v.k)
        x0, y0, x1, y1 = v.box
        for side, reqs in v.sides.items():
            for r in reqs:
                if r.get('row') is None:
                    continue
                off = self._start(v, side) + r['row'] * self.ROW
                line = {'top': y1 + off, 'bottom': y0 - off, 'left': x0 - off, 'right': x1 + off}[side]
                i = 0 if side in ('top', 'bottom') else 1
                mid = ((r['u'][0] + r['u'][1]) / 2 - v.c2[i]) * v.k + v.at[i]
                kw = {}
                if r['t'] is None:
                    kw['line_through_mm'] = [mid, line] if i == 0 else [line, mid]
                else:
                    t = r['t'] + v.at[i]
                    kw['text_to_mm'] = [t, line + 1 + CAP / 2] if i == 0 else [line - 1 - CAP / 2, t]
                if not self._add_dim(v, r, i, kw, off if side in ('top', 'left') else -off):
                    for o in r.get('instead') or []:           # the size it stood in for comes back
                        self._add_dim(v, o, i, kw, off if side in ('top', 'left') else -off)

    def _add_dim(self, v, r, i, place, offset):
        """Draw one size; without its tolerance, then at SolidCraft's own place, when it is refused. False when nothing was drawn."""
        kw, along = {}, 'horizontal' if i == 0 else 'vertical'
        if r['text']:
            kw['override_text'] = r['text']
        if r['ref']:
            kw['role'] = 'auxiliary'
        tol = {}
        if r['tol']:
            q = limits(r['tol'])
            if q is None:
                tol = dict(tolerance=dict(fit=r['tol']))
            elif min(q) >= 0:
                tol = dict(tolerance=dict(plus=q[0], minus=q[1]))
            else:                                               # both limits on one side of the size: written out
                tol = dict(override_text=(r['text'] or '{value}') + ' ' + limit_text(r['tol']))
        try:
            if 'overall' in r:
                kind = {'overall': {**(r.get('body') or {'body': self.d.world(self.part), **({'path': v.occ} if v.occ else {})}), 'direction': r['overall']}}
            elif r.get('rim'):
                kind = {'linear': dict(a={'point': r['a'], 'path': v.occ} if v.occ else r['a'], b={'point': r['b'], 'path': v.occ} if v.occ else r['b'], direction=along)}
            else:
                kind = self._between(r['a'], r['b'], v, i, along)
        except SolidCraftError as e:
            self.d.say(f'{self.title}: size {self._label(r, v)} in the {v.name} view was left out: {e}')
            return False
        err = None
        for extra, where in ((tol, place), (tol, dict(offset_mm=offset)), ({}, place), ({}, dict(offset_mm=offset)))[:4 if tol else 2]:
            try:
                got = self.c('drawing.dimension.add', view=v.id, kind=kind, **{**kw, **extra, **where})
            except SolidCraftError as e:
                err = err or e
                continue
            self._keep(got)
            if tol and not extra:
                self.d.say(f'{self.title}: the tolerance {r["tol"]} on {fmt(r["u"][1] - r["u"][0])} was refused, the size is drawn without it: {str(err)[:140]}')
            real = got.get('value')
            if real is not None and abs(real - (r['u'][1] - r['u'][0])) > (.3 if 'overall' in r else .06):
                self.d.say(f'{self.title}: the size at {self._label(r, v)} in the {v.name} view measures {fmt(real)}; its points are not where a corner, a hole or a round side is')
            return True
        self.d.say(f'{self.title}: size {self._label(r, v)} in the {v.name} view could not be drawn: {str(err)[:160]}')
        return False

    def _between(self, a, b, v, i, along):
        """What SolidCraft measures between: two corners or centres; when one lies on a round side (a wheel on the floor), the two faces there."""
        try:
            return {'linear': dict(a=self._ref(a, v, i), b=self._ref(b, v, i), direction=along)}
        except SolidCraftError:
            fs = [self._side_face(p, v, i) for p in (a, b)]
            if None in fs:
                raise
            return {'faces': dict(a=fs[0], b=fs[1], direction=along)}

    def _face_pool(self, v):
        return [(f, v.occ) for f in self.shape.faces]

    def _side_face(self, p, v, i):
        """The flat or round face that ends level with point p along paper axis i, nearest to p."""
        k, hits = v.world_axis(i)[0], []
        p = p['c'] if isinstance(p, dict) else p
        for f, path in self._face_pool(v):
            if f['surface_type'] == 'plane' and abs(f['plane_normal'][k]) > .999 and abs(f['point'][k] - p[k]) < .02:
                hits.append((math.dist(f['point'], p), f, path))
            elif f.get('cylinder') and abs(f['cylinder']['axis'][k]) < 1e-3 and min(abs(f['cylinder']['origin'][k] + g * f['cylinder']['radius'] - p[k]) for g in (1, -1)) < .02:
                hits.append((math.dist(f['point'], p), f, path))
        if hits:
            _, f, path = min(hits, key=lambda h: h[0])
            return {'point': f['point'], 'path': path} if path else f['point']

    def _keep(self, r):
        lay = r.get('layout') or {}
        for t in lay.get('text_boxes', []):
            xs, ys = [p[0] for p in t], [p[1] for p in t]
            self.boxes.append((min(xs), min(ys), max(xs), max(ys)))
        self.leads += [tuple(map(tuple, s)) for s in lay.get('dimension_lines', []) + lay.get('extension_lines', []) if len(s) == 2]

    def _clutter(self):
        """Every line on the sheet now, as short segments, and the boxes that are taken."""
        segs, boxes = [], list(self.boxes) + [self.tb]
        for g in self.groups('view') + self.groups('view_label') + self.groups('centre_mark') + self.groups('centre_line'):
            for it in g['items']:
                if it['kind'] == 'stroke' and (g['kind'] != 'view' or it.get('width_mm', 0) > .3):
                    weight = 1 if g['kind'] == 'view' else .4
                    for s in it['path']:
                        if s['type'] == 'line':
                            segs.append((tuple(s['a']), tuple(s['b']), weight))
                        else:
                            p = arc_points(s)
                            segs += [(a, b, weight) for a, b in zip(p, p[1:])]
                elif it['kind'] == 'text' and g['kind'] == 'view_label':
                    x, y = it['origin']
                    boxes.append((x - 1, y - 1, x + text_width(it['text'], 5) + 1, y + 6))
                elif it['kind'] == 'picture':
                    r = it['rect']
                    boxes.append((*r['min'], *r['max']))
        for v in self.views.values():
            if v.is_iso and not any(it['kind'] == 'picture' for g in self.groups('view', v.id) for it in g['items']):
                boxes.append(v.box)
            if v.is_section or getattr(v, 'is_detail', False):
                x, y = v.at[0], v.box[1] - getattr(v, 'label_drop', 8)
                boxes.append((x - 16, y - 4, x + 16, y + 4))
        for a, b in self.leads:
            segs.append((a, b, 2))
        return segs, boxes

    def _place_calls(self, v):
        for call in sorted(v.calls, key=lambda c: c['kind'] != 'arc'):
            lines = call['text'].split('\n')
            segs, boxes = self._clutter()
            w = max(text_width(l, CAP) for l in lines)
            h = len(lines) * CAP + (len(lines) - 1) * 2.6
            best = None
            x0, y0, x1, y1 = v.box
            spots = []
            for s in call['spots']:
                if isinstance(s, dict):
                    spots.append((v.paper(s['c']), s['r'] * v.k, s))
                else:
                    spots.append((v.paper(s), 0, s))
            step = 3
            lim = (self.area[0], self.area[1] - 4, self.area[2], self.area[3] + 2)
            tries = []                                  # every place for the words, cheapest first
            for (px, py), r, s in spots[:8]:
                for ix in range(-int((px - x0 + 50) / step), int((x1 - px + 50) / step) + 1):
                    for iy in range(-int((py - y0 + 34) / step), int((y1 - py + 34) / step) + 1):
                        dx, dy = ix * step, iy * step
                        if math.hypot(dx, dy) < r + 7 or abs(dx) < 6:
                            continue
                        if isinstance(s, dict) and 'span' in s and abs((math.atan2(dy, dx) - s['mid'] + math.pi) % (2 * math.pi) - math.pi) > s['span'] * .9:
                            continue
                        ex_, ey = px + dx, py + dy                       # end of the slanted line; then 5 mm level, then the words
                        left = dx < 0
                        tx = ex_ - 6 if left else ex_ + 6
                        b = (tx - w - .8, ey - h/2 - .8, tx + .8, ey + h/2 + .8) if left else (tx - .8, ey - h/2 - .8, tx + w + .8, ey + h/2 + .8)
                        if b[0] < lim[0] or b[1] < lim[1] or b[2] > lim[2] or b[3] > lim[3]:
                            continue
                        l = math.hypot(dx, dy)
                        cost = l + abs(math.atan2(abs(dy), abs(dx)) - .8) * 8
                        inside = b[0] < x1 and x0 < b[2] and b[1] < y1 and y0 < b[3]
                        cost += 25 if inside and not call['inside'] else 0
                        tries.append((cost, len(tries), b, (px + dx / l * r, py + dy / l * r), (ex_, ey), (tx, ey), s, left, r))
            inked = {}                                  # 1 mm squares with a line in them
            for a, c, wt in segs:
                n = max(1, int(math.dist(a, c) * 1.5))
                for i in range(n + 1):
                    q = (int(a[0] + (c[0] - a[0]) * i / n), int(a[1] + (c[1] - a[1]) * i / n))
                    inked[q] = max(wt, inked.get(q, 0))
            for cost, _, b, tip, elbow, end, s, left, r in sorted(tries, key=lambda t: t[:2]):
                if best and cost >= best[0]:
                    break
                if any(boxes_meet(b, q, .8) for q in boxes):
                    continue
                cost += 500 * max((inked.get((x, y), 0) for x in range(int(b[0]), int(b[2]) + 1) for y in range(int(b[1]), int(b[3]) + 1)), default=0)
                last = 0
                for p, q in ((tip, elbow), (elbow, end)):
                    n = max(1, int(math.dist(p, q)))
                    for i in range(2 if p is tip else 0, n + 1):
                        w = inked.get((int(p[0] + (q[0] - p[0]) * i / n), int(p[1] + (q[1] - p[1]) * i / n)), 0)
                        cost += 6 * w if w and not last else 0
                        last = w
                cost += 60 * sum(seg_hits_box(tip, elbow, q) or seg_hits_box(elbow, end, q) for q in boxes)
                if not best or cost < best[0]:
                    best = (cost, s, tip, elbow, end, b, left, r)
            if not best or best[0] > 480:
                self.d.say(f'{self.title}: no clear place for "{lines[0]}" by the {v.name} view; a larger paper or a detail view would help')
                if not best:
                    continue
            _, s, tip, elbow, end, b, left, r = best
            at = [end[0] - v.at[0], end[1] - v.at[1]]
            if call.get('torus'):
                f = {'point': call['torus'], 'path': v.occ} if v.occ else call['torus']
                try:
                    self._keep(self.c('drawing.dimension.add', view=v.id, kind={'torus': {'face': f}}, text_to_mm=[(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]))
                except SolidCraftError as x:
                    self.d.say(f'{self.title}: {lines[0]} could not be drawn: {str(x)[:160]}')
                continue
            for da in (0, .05, -.05, .15, -.15, .3, -.3) if isinstance(s, dict) else (0,):       # a seam or a gap in the rim: a little further round
                p = s
                if isinstance(s, dict):
                    t = math.atan2(tip[1] - v.paper(s['c'])[1], tip[0] - v.paper(s['c'])[0]) + da
                    p = [c + s['r'] * (math.cos(t) * a + math.sin(t) * q) for c, a, q in zip(s['c'], v.x, v.y)]
                try:
                    self.c('drawing.note.add', anchor={'edge': {'view': v.id, 'edge': {'point': p, 'path': v.occ} if v.occ else p}}, at=at, content=call['text'], cap_mm=CAP, align='right' if left else 'left', at_edge='picked')
                    break
                except SolidCraftError as x:
                    err = x
            else:
                self.d.say(f'{self.title}: the note "{lines[0]}" could not be attached: {str(err)[:160]}')
                continue
            self.boxes.append(b)
            self.leads += [(tip, elbow), (elbow, end)]

    def _drawn(self, v):
        """Returns a test: does a drawn line of view v pass through this point of the paper?"""
        grid = {}
        for g in self.groups('view', v.id):
            for it in g['items']:
                if it['kind'] != 'stroke' or it.get('width_mm', 0) < .3:
                    continue
                for s in it['path']:
                    pts = [s['a'], s['b']] if s['type'] == 'line' else arc_points(s, 72)
                    for a, b in zip(pts, pts[1:]):
                        n = max(1, int(math.dist(a, b) / 2))
                        for i in range(n + 1):
                            grid.setdefault((int((a[0] + (b[0] - a[0]) * i / n) // 4), int((a[1] + (b[1] - a[1]) * i / n) // 4)), set()).add((tuple(a), tuple(b)))

        def drawn(p):
            for a, b in grid.get((int(p[0] // 4), int(p[1] // 4)), ()):
                l = math.dist(a, b)
                if l > 1e-9:
                    t = max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / l / l))
                    if math.hypot(a[0] + t * (b[0] - a[0]) - p[0], a[1] + t * (b[1] - a[1]) - p[1]) < .08:
                        return True
            return False
        return drawn

    def look(self):
        """Words that ended up on a part's outline or on other words, and holes no view shows. Advice only."""
        words, lines = [], []
        for g in self._scene_groups():
            for it in g['items']:
                if it['kind'] == 'text' and g['kind'] in ('dimension', 'note', 'view_label') and it['text'].strip():
                    cap = it['scale'] / .0013643                       # the font's scale to capital height
                    w, (x, y), a = text_width(it['text'], cap), it['origin'], it['angle']
                    c, q = math.cos(a), math.sin(a)
                    xs, ys = [x, x + w * c, x + w * c - cap * q, x - cap * q], [y, y + w * q, y + w * q + cap * c, y + cap * c]
                    words.append((it['text'], (min(xs) + .3, min(ys) + .3, max(xs) - .3, max(ys) - .3), g['object']))
                elif g['kind'] == 'view' and it['kind'] == 'stroke' and it.get('width_mm', 0) > .3:
                    for s in it['path']:
                        pts = [s['a'], s['b']] if s['type'] == 'line' else arc_points(s)
                        lines += zip(pts, pts[1:])
        bad = [t for t, b, _ in words if any(seg_hits_box(p, q, b) for p, q in lines)]
        for i, (t, b, o) in enumerate(words):
            for u, c, k in words[i + 1:]:
                if k != o and boxes_meet(b, c):
                    bad.append(f'{t} / {u}')
        if bad:
            self.d.say(f"{self.title}: words over lines or other words: {', '.join(dict.fromkeys(bad))}")
        if getattr(self, 'missed', None):
            self.d.say(f"{self.title}: no view shows these holes: {', '.join(self.missed)}; add a view or a section")

    def _scene_groups(self):
        self._scene = None
        self.groups('view')
        return self._scene['scene']['groups']

    # ---------- words: title block and notes ----------
    def _notes_height(self):
        ls = self._note_lines()
        return 6 + 5.2 * len(ls) if ls else 0

    def _note_lines(self):
        width, out = (self.tb[0] - 22) if self.tb[0] > 80 else self.W - 30, []
        for i, t in enumerate(dict.fromkeys(self.notes), 1):
            words, line = t.split(' '), f'{i}. '
            for w in words:
                if text_width(line + w, 2.8) > width and line.strip() != f'{i}.':
                    out.append(line.rstrip())
                    line = '    '
                line += w + ' '
            out.append(line.rstrip())
        return out

    def _title_block(self):
        d = self.d
        if not self.part:
            uniq = lambda xs: ' / '.join(dict.fromkeys(x for x in xs if x and x != '없음'))
            made = [p for p in self.shown() if not hasattr(p, 'occs') and not p.bought]
            if self.material is None:
                self.material = '부품표 참조' if any(isinstance(s, Assembly) and s.has_list for s in d.sheets) else uniq(d.mat(p)[4].split(' (')[0] for p in made)
            if self.finish is None:
                self.finish = uniq(p.finish for p in made)
        p = self.part
        m = MATERIALS.get(p.material) or d.own_materials.get(p.material) if p else None
        known = not p or p.material != '재질 미확인'
        g = self.mass if self.mass is not None else p.mass() if p and known else None
        mass = ('' if known else '재질 확인 후') if g is None else (f'{g:.2g} g' if g < .95 else f'{g:.1f} g' if g < 100 else f'{g:.0f} g' if g < 1000 else f'{g/1000:.2f} kg' if g < 1e5 else f'{g/1000:.0f} kg')
        if p:
            longest = max(p.size())
        else:
            bb = [b['bbox'] for b in self.bodies()]
            longest = max(max(b['max'][k] for b in bb) - min(b['min'][k] for b in bb) for k in range(3))
        tol = self.tol if self.tol not in ('f', 'm', 'c') else general_tolerance(self.tol, longest)
        X = -180

        def cell(name, label, text, x0, x1, y0, y1, cap=3.2, align='left', wrap=False, field=None):
            w, room = text_width(text or '', cap), x1 - x0 - 3
            if text and not wrap and w > room:
                small = cap * room / w
                if small < 2.6 and y1 - y0 >= 13 and ' ' in text:       # two lines read better than tiny words
                    wrap, cap = True, min(2.6, max(1.6, cap * 1.8 * room / w))
                else:
                    cap = max(1.4, small)
            c = [{'text': text}] if text else []
            if field:
                c = [{'field': {'source': f[0], 'key': f[1], 'format': {'decimals': None, 'unit': None}}} if isinstance(f, tuple) else {'text': f} for f in field]
            return dict(name=name, label=dict(text=label, cap_mm=2.0), rect_mm=[X + x0, y0, X + x1, y1], kind={'text': dict(align=align, cap_mm=cap, content=c, fit=dict(max_chars=None, wide_max_chars=None, wrap=wrap))})
        cells = [
            cell('title', '품명', self.title, 0, 92, 0, 13, 4.6), cell('number', '도면번호', self.no, 92, 138, 0, 13, 3.6), cell('org', '회사', d.org, 138, 180, 0, 13, 3.4),
            cell('by', '작성', d.by, 0, 34, 13, 23), cell('checked', '검토', d.checked, 34, 68, 13, 23), cell('approved', '승인', '', 68, 102, 13, 23), cell('date', '작성일', d.date, 102, 134, 13, 23),
            cell('rev', '개정', d.rev or '-', 134, 156, 13, 23, align='centre'), cell('sheet', '도면 매수', '{} / {}'.format(*self.page), 156, 180, 13, 23, align='centre'),
            cell('material', '재질', self.material if self.material is not None else (m[4] if m else ''), 0, 68, 23, 33), cell('finish', '표면처리 / 후처리', self.finish if self.finish is not None else (p.finish if p else ''), 68, 134, 23, 33),
            cell('mass', '질량 (1개)' if p else '총 질량', mass, 134, 156, 23, 33, align='centre'), cell('qty', '수량', f'{self.qty or (p.qty if p else 1)} 개', 156, 180, 23, 33, align='centre'),
            cell('tol', '일반공차 (지시 없는 치수, mm)', tol, 0, 112, 33, 46, 2.5, wrap=True), dict(name='projection', label=dict(text='투상법', cap_mm=2.0), rect_mm=[X + 112, 33, X + 138, 46], kind='projection_symbol'),
            cell('unit', '단위', 'mm', 138, 156, 33, 46, align='centre'), cell('scale', '척도', scale_text(self.scale) if self.scale else '-', 156, 180, 33, 46, 3.6, align='centre')]
        self.c('drawing.sheet.set', sheet=self.id, title_block=dict(size_mm=[180, 46], outline_line_mm=.7, cell_line_mm=.25, cells=cells))

    def text(self, x, y, words, cap=2.8, align='left', wrap=None):
        """Plain words on the paper, mm from its lower left corner."""
        self.c('drawing.note.add', anchor=dict(sheet=self.id), at=[x, y], content=words, cap_mm=cap, align=align, **({'wrap_mm': wrap} if wrap else {}))

    def table(self, x, y, head, rows, widths, title=None, cap=2.8, row=6.5, align=None):
        """A ruled table; x, y is its top left corner in paper mm from the sheet's lower left corner (A3: 420 × 297; its title, if any, stands above). Returns its lower edge."""
        n = len(rows) + 1
        ws, xs = widths, [x]
        for w in ws:
            xs.append(xs[-1] + w)
        s = self.c('drawing.sketch.create', owner=self.id, name=title or 'table')
        ln = lambda a, b: self.d.cmd('sketch.line', points=[a, b], infer=False, connect=False)
        for i in range(n + 1):
            ln([x, y - i * row], [xs[-1], y - i * row])
        for q in xs:
            ln([q, y], [q, y - n * row])
        self.d.cmd('sketch.finish')
        if title:
            self.text(x, y + 4.2, title, cap + .6)
        for i, r in enumerate([head] + rows):
            for j, t in enumerate(r):
                a = 'centre' if i == 0 else (align[j] if align else 'left')
                t = fmt(t) if isinstance(t, float) else str(t)
                c = min(cap, cap * (ws[j] - 2.4) / max(text_width(t, cap), .1)) if t else cap
                px = xs[j] + 1.4 if a == 'left' else xs[j] + ws[j] - 1.4 if a == 'right' else xs[j] + ws[j] / 2
                if t:
                    self.text(px, y - (i + .5) * row, t, max(c, 1.8), a)
        return y - n * row

    def _write_notes(self):
        ls = self._note_lines()
        if not ls:
            return
        x, y = 16, 14 + 5.2 * len(ls)
        self.text(x, y, '주 기', 3.6)
        for i, l in enumerate(ls):
            self.text(x + (4.6 if l.startswith('    ') else 0), y - 6 - 5.2 * i, l.strip(), 2.8)

    def draw(self):
        """Lay out and draw everything asked for. d.save() calls it."""
        if self.done:
            return self
        self.done = True
        flat = [v for v in self.views.values() if not v.fixed]
        if flat:
            self.layout()
        for v in self.views.values():
            if v.is_section or getattr(v, 'is_detail', False):
                n = 1 + max((r['row'] for r in v.sides['bottom'] if r.get('row') is not None), default=-1)
                v.label_drop = (9 if v.is_section else 14) + (self._start(v, 'bottom') + (n - 1) * self.ROW if n else 0)
                self.c('drawing.view.edit', view=v.id, set=dict(label=dict(offset=[0, -((v.box[3] - v.box[1]) / 2 + v.label_drop)])))
        for v in self.views.values():
            if self.part and not v.is_iso:
                self._clean_axes(v)
                self._clean_rims(v)
        for v in self.views.values():
            self._place_dims(v)
        for v in self.views.values():
            self._place_calls(v)
        for f in self.todo:
            f()
        self._title_block()
        self._write_notes()
        return self


# ---------- assembly sheet ----------
COLUMNS = [('번호', 'item', 'centre', 11), ('품명', 'name', 'left', 52), ('재질 / 규격', 'material', 'left', 46), ('수량', 'quantity', 'centre', 11), ('비고', 'description', 'left', 38)]


class Assembly(Sheet):
    """Exploded view with numbered balloons, 부품표, and the assembled views with outside sizes."""

    def build(self, views=('front', 'right'), iso='iso', section=None, exploded=True, columns=None):
        d = self.d
        self._number_rows()
        self.has_list = True
        self._lists(columns or COLUMNS, low=self.tb[3] + (70 if views or section else 6))
        self.ex = self.view(iso, exploded=d.explode_id if exploded and getattr(d, 'explode_id', None) else None)
        self.ex.name = 'exploded'
        self.views = {'exploded': self.ex, **{k: v for k, v in self.views.items() if v is not self.ex}}
        self.small = [self.view(v) for v in views if not v.startswith('iso')]
        for v in self.small:
            self.c('drawing.auto_center_mark.set', view=v.id, enabled=False)
        if section:
            of = next(n for n in views if n in ('top', 'front'))
            self.small.append(self.section(of=of, **section))
        return self

    def layout(self):
        o = self.table_box
        left = (15, 16, o[0] - 6, self.H - 14)
        room = (o[0], self.tb[3] + 6, self.W - 14, o[1] - 6)
        if self.notes:
            left = (15, self._notes_height() + 20, *left[2:])
        v = self.ex
        pad = 24
        s = next((q for q in SCALES if all(2 * h * q[0] / q[1] <= r for h, r in zip(v.half, (left[2] - left[0] - 2 * pad, left[3] - left[1] - 12)))), SCALES[-1])
        self.c('drawing.view.edit', view=v.id, set=dict(scale=scale_text(s), place=dict(at=[(left[0] + left[2]) / 2, (left[1] + left[3]) / 2])))
        v.read()
        self.scale = s
        self.left = left
        vs = self.small
        if not vs:
            self.vscale = s
            return
        m, gap = 17, 12
        horiz = room[2] - room[0] >= room[3] - room[1]
        fit = None
        for q in SCALES:
            k = q[0] / q[1]
            w = [2 * v.half[0] * k + m for v in vs]
            h = [2 * v.half[1] * k + m + (8 if v.is_section else 0) for v in vs]
            for way in ((True, False) if horiz else (False, True)):
                if (sum(w) + gap * (len(vs) - 1) <= room[2] - room[0] and max(h) <= room[3] - room[1]) if way else (sum(h) + gap * (len(vs) - 1) <= room[3] - room[1] and max(w) <= room[2] - room[0]):
                    fit = (q, way, w, h)
                    break
            if fit:
                break
        if not fit:
            self.d.say(f'{self.title}: no room for the assembled views beside the parts list; use a larger paper or fewer views')
            fit = (SCALES[-1], True, [1] * len(vs), [1] * len(vs))
        q, way, w, h = fit
        self.vscale = q
        n = len(vs)
        x, y = room[0], room[3]
        g = ((room[2] - room[0] - sum(w)) if way else (room[3] - room[1] - sum(h))) / (n + 1) if n else 0
        for v, a, b in zip(vs, w, h):
            lab = 8 if v.is_section else 0
            if way:
                at = [x + g + m + (a - m) / 2, (room[1] + room[3]) / 2 + (lab + m) / 2 - 2]
                x += g + a
            else:
                at = [(room[0] + room[2]) / 2 + m / 2, y - g - (b - m - lab) / 2]
                y -= g + b
            self.c('drawing.view.edit', view=v.id, set=dict(scale=scale_text(q), place=dict(at=at)))
            v.read()

    def draw(self):
        if self.done:
            return self
        self.done = True
        self.layout()
        self.corners = self._corners()
        for v in self.small:
            if v.is_section:
                v.label_drop = 9 + (12 if 0 else 0)
                (a, b), arrows = v.line
                i = 0 if a[1] == b[1] else 1
                a, b = list(a), list(b)
                a[i] -= 5 / v.parent.k
                b[i] += 5 / v.parent.k
                self.c('drawing.view.edit', view=v.id, set=dict(line=dict(kind='full', points=[a, b], arrows=arrows), label=dict(offset=[0, -((v.box[3] - v.box[1]) / 2 + v.label_drop)])))
                continue
            self._outside(v)
            self._place_dims(v)
        self._balloons()
        for v in self.views.values():
            self._place_calls(v)
        for f in self.todo:
            f()
        s = self.scale
        self.scale = self.vscale
        self._title_block()
        if s != self.vscale:
            self.text(self.ex.box[0], max(self.ex.box[1] - 9, 14), f"{'분해도' if getattr(self.d, 'explode_id', None) else '입체도'}  척도 {scale_text(s)}", 3.2)
        self._write_notes()
        return self

    def _corners(self):
        """Every body's corner points in the design, with the path of its placement."""
        out, self.pool = [], []
        for part in self.shown():
            for name, path in zip(self.d.placed(part), part.paths()):
                t = self.d.s.tool('body_topology', body=name)
                out.append((part, path, t['edges']))
                self.pool += [(f, path) for f in t['faces']]
        return out

    def _face_pool(self, v):
        return self.pool

    def _outside(self, v):
        """Outside sizes of the assembly in this view, once per direction on the sheet."""
        done = self.__dict__.setdefault('_out', set())
        pts = [(p, occ) for _, occ, es in self.corners for e in es for p in (e['start'], e['end'])]
        for i, side in ((0, 'bottom'), (1, 'left')):
            k = v.world_axis(i)[0]
            if k in done:
                continue
            val = lambda q: v.uv(q[0])[i]
            lo, hi = min(map(val, pts)), max(map(val, pts))
            ends = (v.c2[i] - v.half[i], v.c2[i] + v.half[i])
            if lo - ends[0] > .05 or ends[1] - hi > .05:           # a wheel, a flange: the size ends on a round side
                g = v.world_axis(i)[1]
                bb = [b['bbox'] for b in self.bodies()]
                low, high = min(b['min'][k] for b in bb), max(b['max'][k] for b in bb)
                mid = [(min(b['min'][j] for b in bb) + max(b['max'][j] for b in bb)) / 2 for j in range(3)]
                p, q = ([x if j != k else y for j, x in enumerate(mid)] for y in ((low, high) if g > 0 else (high, low)))
                r = dict(a=p, b=q, u=sorted((v.uv(p)[i], v.uv(q)[i])), text=None, tol=None, ref=False, order=9)
                one = [b['bbox'] for b in self.bodies() if abs(b['bbox']['min'][k] - low) < .02 and abs(b['bbox']['max'][k] - high) < .02]
                other = [j for j in range(3) if j != k and one and abs((one[0]['max'][j] - one[0]['min'][j]) - (high - low)) < .05]
                if other:                                      # one round part makes the whole size: Ø, said once
                    part, occ = next((p_, o) for p_, o, _ in self.corners for n in self.d.placed(p_) if next(b for b in self.bodies() if b['name'] == n)['bbox'] == one[0])
                    r.update(overall='horizontal' if i == 0 else 'vertical', body={'body': self.d.world(part), 'path': occ})
                    done.update(other)
                v.sides[side].append(r)
                done.add(k)
                continue
            near = lambda x: min((q for q in pts if abs(val(q) - x) < .01), key=lambda q: v.uv(q[0])[1 - i])
            a, b = near(lo), near(hi)
            v.sides[side].append(dict(a=a[0], b=b[0], u=[lo, hi], text=None, tol=None, ref=False, order=9, paths=(a[1], b[1])))
            done.add(k)

    def _lists(self, columns, low):
        """The parts list at the top right; when it would run into the title block, on sheets of its own behind this one."""
        w, top = sum(c[3] for c in columns), self.H - 10
        parts = self.shown()
        first, rows, o = self._list(self.id, columns, parts, self.W - 10 - w, top)
        self.list_of = {id(p): first for p in parts}
        self.table_box = tuple(o)
        if o[1] >= low:
            self.boxes.append(self.table_box)
            return
        tall = [r[3] - r[1] for r in rows]                      # measured here, dealt out in columns there
        self.c('drawing.table.delete', table=first)
        self.table_box = (self.W - 10 - min(w, 160), self.H - 14, self.W - 10, self.H - 14)
        order = sorted(parts, key=lambda p: self.items[p.comp])
        per, columns_left, page = max(1, int((self.W - 20 + 6) // (w + 6))), 0, None
        while order:
            if not columns_left:
                page, columns_left = ListPage(self.d, self.title.replace('조립도', '').strip() + ' 부품표', self.no, self.paper, None, kind='list', material=self.material, finish=self.finish, mass=self.mass, tol=self.tol), per
                page.hidden = self.hidden
                page.has_list = True
            room, n = top - (self.tb[3] + 8) - 7, 0
            while n < len(order) and sum(tall[:n + 1]) <= room:
                n += 1
            n = max(n, 1)
            t, _, _ = self._list(page.id, columns, order[:n], 10 + (per - columns_left) * (w + 6), top)
            self.list_of.update({id(p): t for p in order[:n]})
            order, tall, columns_left = order[n:], tall[n:], columns_left - 1
        self.notes.append('부품표는 다음 장에 있다.')

    def _list(self, sheet, columns, parts, x, y):
        """One SolidCraft parts list holding just these parts: (id, row boxes, outline)."""
        field = lambda k: [{'field': {'source': 'row', 'key': k, 'format': {'decimals': None, 'unit': None}}}]
        self.d.lists += 1
        tag = f'sckit{self.d.lists}'
        for p in parts:                                      # a hidden column the list is filtered by
            self.d.cmd('component.metadata.set', component=p.comp, properties={tag: 'Y'})
        cols = [dict(name=k, heading=h, align=a, width_mm=w, content=field(k)) for h, k, a, w in columns] + [dict(name=tag, heading=tag, align='left', width_mm=5, printed=False, content=field(tag))]
        t = self.c('drawing.table.add', sheet=sheet, kind='parts_list', set=dict(columns=cols, filter=dict(text=[dict(column=tag, contains='Y')]), cap_mm=2.8, row_height_mm=6.5, heading='top', place=dict(at=[x, y])))['table']
        i = self.c('drawing.table.inspect', table=t)
        return t, [r['rect_mm'] for r in i['rows']], i['outline_mm']

    def _number_rows(self):
        """Own parts first in the order they were made, bought parts after them."""
        bom = lambda: self.d.cmd('assembly.bom')['rows']
        want = [p.comp for p in self.d.parts] + [f.comp for f in self.d.screws]
        rank = lambda r: min((want.index(c) for c in r['components'] if c in want), default=999)
        rows = sorted(bom(), key=rank)
        for i, r in enumerate(rows, 1):                 # out of the way first, then 1, 2, 3 …
            self.d.cmd('assembly.bom.item.set', row=str(next(x['item'] for x in bom() if x['components'] == r['components'])), item=1000 + i)
        for i, r in enumerate(rows, 1):
            self.d.cmd('assembly.bom.item.set', row=str(1000 + i), item=i)
        self.items = {c: i for i, r in enumerate(rows, 1) for c in r['components']}

    def _ref(self, p, v, i=0):
        near = lambda k: math.dist(k[0], p)
        pts = [(x, o) for _, o, es in self.corners for e in es for x in (e['start'], e['end'])]
        q = min(pts, key=near)
        if near(q) > .05:                               # a hole's centre, or the nearest corner level with the point
            rim = [([(a + b) / 2 for a, b in zip(e['start'], e['mid'])], o, e['mid']) for _, o, es in self.corners for e in es if math.dist(e['start'], e['end']) < 1e-6]
            c = [r for r in rim if near(r) < .05]
            if c:
                return {'centre': c[0][2], 'path': c[0][1]}
            lv = [k for k in pts if abs(v.uv(k[0])[i] - v.uv(p)[i]) < .02]
            if not lv:
                raise SolidCraftError(f'no corner of a part level with {p}; the nearest corner is {[round(x, 2) for x in q[0]]}')
            q = min(lv, key=near)
        return {'point': q[0], 'path': q[1]}

    def _balloons(self):
        """One balloon per row of the parts list, in columns left and right of the exploded view."""
        v = self.ex
        moves = dict(self.d.explode_moves(True)) if getattr(self.d, 'explode_id', None) else {}
        drawn = self._drawn(v)
        picks = {}
        for part, occ, es in self.corners:
            mv = moves.get(occ[-1], [0, 0, 0])
            for e in es:
                if e['length'] * v.k < 1.2:
                    continue
                p = v.paper([a + b for a, b in zip(e['mid'], mv)])
                if drawn(p):
                    picks.setdefault(id(part), (part, []))[1].append((p, occ, e['mid']))
        half, tips = {0: [], 1: []}, []
        n = len(picks)
        for part, ps in sorted(picks.values(), key=lambda c: len(c[1])):        # fewest choices first; tips apart, leaders short, sides even
            def cost(c):
                (x, y), _, _ = c[0]
                to = (x - v.box[0], v.box[2] - x)[c[1]]
                return to + 60 * max(0, 1 - min((math.dist((x, y), t) for t in tips), default=99) / 25) + 12 * max(0, len(half[c[1]]) + 1 - (n + 1) // 2)
            best = min(((p, s) for p in ps for s in (0, 1)), key=cost)
            half[best[1]].append((part, best[0]))
            tips.append(best[0][0])
        for s, xs in half.items():
            if not xs:
                continue
            xs.sort(key=lambda c: -c[1][0][1])
            top, bot = min(v.box[3], self.left[3] - 6), max(v.box[1], self.left[1] + 6)
            ys = [c[1][0][1] + 7 for c in xs]
            for i in range(1, len(ys)):
                ys[i] = min(ys[i], ys[i - 1] - 13)
            low = bot - ys[-1]
            if low > 0:
                ys = [y + low for y in ys]
            x = min(v.box[2] + 14, self.left[2] - 6) if s else max(v.box[0] - 14, self.left[0] + 6)
            for (part, (p, occ, m)), y in zip(xs, ys):
                y = min(y, self.left[3] - 5)
                try:
                    self.c('drawing.balloon.add', view=v.id, edge=dict(point=m, path=occ), at=[x - v.at[0], y - v.at[1]], parts_list=self.list_of[id(part)])
                except SolidCraftError as e:
                    self.d.say(f'{self.title}: no balloon for {part.name}: {str(e)[:140]}')
        lost = [p.name for p in self.shown() if id(p) not in picks]
        if lost:
            self.d.say(f"{self.title}: no balloon, because the exploded view hides them or shows them too small: {', '.join(lost[:6])}{f' and {len(lost) - 6} more' if len(lost) > 6 else ''}; change d.explode(...) or draw them on a sheet of their own (only=[…])")


class ListPage(Sheet):
    """A sheet that only carries the rest of a parts list."""

    def draw(self):
        if not self.done:
            self.done = True
            self.scale = None
            self._title_block()
        return self


# ---------- flat pattern sheet ----------
class Flat(Sheet):
    """Flat pattern at scale with blank size, bend lines numbered as in the bend table, and holes."""

    def build(self):
        p = self.part
        self.shape = Shape(p)
        r = self.c('drawing.view.flat', sheet=self.id, body=self.d.world(p), scale='1:1', position_mm=[self.W / 2, self.H / 2])
        v = View(self, 'flat', r['view'])
        v.fixed = v.own_scale = None
        self.views['flat'] = v
        f = self.flat = self.d.cmd('sheet.flat_pattern', body=self.d.world(p))
        m = p.sheetmetal
        self.notes += [f"전개는 K계수 {fmt(m['k'])}, 안쪽 반지름 R{fmt(m['r'])} 기준이다. 절곡기와 금형이 다르면 전개 치수를 다시 맞춘다.",
                       '굽힘선은 표시용이다. 레이저 절단은 DXF의 OUTLINE, CUT 층만 쓴다.', '절단 후 버(burr)를 제거한다.']
        return self

    def layout(self):
        v, f = self.views['flat'], self.flat
        n = len(f['bends'])
        self.tw = 118
        x1 = self.W - 16 - self.tw
        y0 = max(self.tb[3] + 6, self._notes_height() + 20)
        area = (16, y0, x1 - 6, self.H - 15)
        xs, ys = self._stations()
        ml, mb = 14 + 7 * min(len(ys), 4) + 8, 14 + 7 * min(len(xs), 4) + 8
        s = self.fixed_scale or next((q for q in SCALES if 2 * v.half[0] * q[0] / q[1] + ml + 14 <= area[2] - area[0] and 2 * v.half[1] * q[0] / q[1] + mb + 14 <= area[3] - area[1]), SCALES[-1])
        self.scale = s
        self.c('drawing.sheet.set', sheet=self.id, scale=scale_text(s))
        self.c('drawing.view.edit', view=v.id, set=dict(scale=scale_text(s), place=dict(at=[(area[0] + area[2] + ml - 14) / 2, (area[1] + area[3] + mb - 14) / 2])))
        v.read()
        self.area = area

    def _stations(self):
        """Bend lines lying along x or y: their distance from the left and the lower edge."""
        xs, ys = [], []
        for b in self.flat['bends']:
            (x0, y0), (x1, y1) = b['start'], b['end']
            if abs(x0 - x1) < 1e-3:
                xs.append((x0, b['bend'], (y0 + y1) / 2))
            elif abs(y0 - y1) < 1e-3:
                ys.append((y0, b['bend'], (x0 + x1) / 2))
        one = lambda q: sorted({round(a[0], 2): a for a in q}.values())
        return one(xs), one(ys)

    def draw(self):
        if self.done:
            return self
        self.done = True
        self.layout()
        v = self.views['flat']
        lo, hi = [v.c2[i] - v.half[i] for i in (0, 1)], [v.c2[i] + v.half[i] for i in (0, 1)]
        out = self.flat['outline']
        loop = out[0] if out and isinstance(out[0][0], (list, tuple)) else out
        segs = list(zip(loop, loop[1:] + loop[:1]))

        def edge_at(i, val):                          # middle of the longest outline edge lying on x or y = val
            c = [(math.dist(a, b), [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]) for a, b in segs if abs(a[i] - val) < .02 and abs(b[i] - val) < .02]
            return max(c)[1] if c else None
        xs, ys = self._stations()
        for i, st in ((0, xs), (1, ys)):
            a, z = edge_at(i, lo[i]), edge_at(i, hi[i])
            if not (a and z):
                self.d.say(f'{self.title}: the blank has no straight edge on every side; add its size by hand')
                continue
            rows = [({'bend': n}, x - lo[i]) for x, n, _ in st]
            base = (v.box[1] if i == 0 else v.box[0]) - self.GAP
            for j, (ref, d) in enumerate(rows + [({'edge': z}, hi[i] - lo[i])]):
                line = base - j * self.ROW
                w = text_width(fmt(d), CAP) + 8
                kw = dict(line_through_mm=[v.at[i] - v.half[i] * v.k + d * v.k / 2, line] if i == 0 else [line, v.at[i] - v.half[i] * v.k + d * v.k / 2])
                if d * v.k < w:
                    kw = dict(text_to_mm=[v.box[0] - 6, line + 2.5] if i == 0 else [line - 2.5, v.box[1] - 6])
                self._keep(self.c('drawing.dimension.add', view=v.id, kind={'flat_distance': dict(a={'edge': a}, b=ref, direction='horizontal' if i == 0 else 'vertical')}, **kw))
        up = {'up': '위로', 'down': '아래로'}
        ink, said = self._clutter()[0], []
        for b in self.flat['bends']:                 # words beside each bend line, turned upright
            t = f"{b['bend']} {up[b['direction']]} {fmt(b['angle_deg'], 1)}°"
            w = text_width(t, 2.6)
            flat_line = abs(b['start'][1] - b['end'][1]) < abs(b['start'][0] - b['end'][0])
            best = None
            for j, f in enumerate((.5, .35, .65, .22, .78, .1, .9)):
                mx, my = (p + (q - p) * f for p, q in zip(b['start'], b['end']))
                x, y = v.at[0] + (mx - v.c2[0]) * v.k, v.at[1] + (my - v.c2[1]) * v.k
                inward = 1 if (my < v.c2[1] if flat_line else mx < v.c2[0]) else -1
                for side in (inward, -inward):
                    p = (x, y + side * 4.2) if flat_line else (x + side * (w / 2 + 2.5), y)
                    box = (p[0] - w / 2 - .5, p[1] - 2, p[0] + w / 2 + .5, p[1] + 2)
                    cost = 10 * sum(seg_hits_box(p_, q_, box) for p_, q_, _ in ink) + j + (side != inward) * .5 + 10 * sum(boxes_meet(box, z) for z in said)
                    if not best or cost < best[0]:
                        best = (cost, p, box)
            said.append(best[2])
            self.text(*best[1], t, 2.6, 'centre')
        x, y = self.W - 16 - self.tw, self.H - 22
        size = self.flat.get('blank_size_mm') or self.flat['flat_size_mm']
        m = self.part.sheetmetal
        y = self.table(x, y, ['소재', '두께', '전개 크기', 'K', 'R'], [[self.d.mat(self.part)[4].split(' ')[0], fmt(m['t']), f'{fmt(size[0], 1)} × {fmt(size[1], 1)}', fmt(m['k']), fmt(m['r'])]], [28, 14, 46, 14, 16], '소재', align=['centre'] * 5)
        rows = [[b['bend'], up[b['direction']], f"{fmt(b['angle_deg'], 1)}°", 'R' + fmt(b['radius']), fmt(b['allowance']), fmt(b['length'], 1)] for b in self.flat['bends']]
        self.table(x, y - 11, ['번호', '방향', '굽힘 각', '안쪽 R', '굽힘 여유', '길이'], rows, [14, 20, 20, 18, 24, 22], '굽힘표', align=['centre'] * 6)
        self._place_calls(v)
        self._title_block()
        self._write_notes()
        return self


# ---------- before / after sheet ----------
class Change(Sheet):
    """Before on the left, after on the right in the same views; every change numbered, listed, and coloured in the after picture."""

    def build(self, a, b, changes, views):
        self.a, self.b, self.changes = a, b, changes
        self.pairs = []
        for n in views:
            row = []
            for p in (a, b):
                v = self.view(n, source={'source': {'occurrences': [[p.occ]]}}) if n not in self.views else self._again(n, p)
                v.occ, v.fixed = [p.occ], None
                self.views.pop(n, None)
                self.views[f'{n} {p.name}'] = v
                row.append(v)
            self.pairs.append(row)
        return self

    def _again(self, n, p):
        return self.view(n, source={'source': {'occurrences': [[p.occ]]}})

    def draw(self):
        if self.done:
            return self
        self.done = True
        rows = [[chr(9311 + i), c['was'], c['now'] + (f" ({c['where']})" if c.get('where') else ''), c.get('why', '')] for i, c in enumerate(self.changes, 1)]
        th = 6.5 * (len(rows) + 1)
        y0 = max(self.tb[3] + 8, 20 + th + 8)
        area = (15, y0, self.W - 15, self.H - 22)
        half = (area[2] - area[0]) / 2
        h = area[3] - area[1]
        flat = [r for r in self.pairs if not r[0].is_iso]
        iso = [r for r in self.pairs if r[0].is_iso]
        pad, need = 12, 40
        s = SCALES[-1]
        for q in SCALES:
            k = q[0] / q[1]
            hh = [2 * r[1].half[1] * k + pad for r in flat]
            iw = max((2 * r[1].half[0] * .6 * k for r in iso), default=0)
            if max(2 * r[1].half[0] * k for r in flat) + iw + need <= half and sum(hh) <= h:
                s = q
                break
        self.scale = s
        k = s[0] / s[1]
        self.c('drawing.sheet.set', sheet=self.id, scale=scale_text(s))
        hh = [2 * max(v.half[1] for v in r) * k for r in flat]
        gap = (h - sum(hh)) / (len(flat) + 1)
        w = max(2 * v.half[0] for r in flat for v in r) * k
        y = area[3]
        for r, z in zip(flat, hh):
            y -= gap + z / 2
            for j, v in enumerate(r):
                self.c('drawing.view.edit', view=v.id, set=dict(scale=scale_text(s), place=dict(at=[area[0] + j * half + 10 + w / 2 + (24 if j else 0), y])))
                v.read()
            y -= z / 2
        for r in iso:
            for j, v in enumerate(r):
                x0 = area[0] + j * half + 10 + w + (24 if j else 0) + 6
                room = (area[0] + (j + 1) * half - 4 - x0, h * .55)
                if not j:
                    room0 = (area[0] + 2 * half - 4 - (area[0] + half + 10 + w + 30), room[1])
                    q = next((q for q in SCALES if all(2 * max(m) * q[0] / q[1] <= n for m, n in zip(zip(r[0].half, r[1].half), room0))), SCALES[-1])
                self.c('drawing.view.edit', view=v.id, set=dict(scale=scale_text(q), place=dict(at=[x0 + room[0] / 2, area[3] - room[1] / 2 - 4])))
                v.read()
        self.area = (area[0] + half + 2, area[1] - 6, area[2], area[3])
        for r in flat:
            for p, v in zip((self.a, self.b), r):
                self.shape = Shape(p)
                self._clean_axes(v)
                self._clean_rims(v)
        drawn = {}
        for i, c in enumerate(self.changes, 1):
            best = None
            for r in flat:                                      # the view that sees the change's edges best
                v = r[1]
                drawn.setdefault(v.id, self._drawn(v))
                v.st = v.strokes()
                if c.get('holes'):
                    spots = [dict(c=x['c'], r=x['r']) for x in self.shape.circles for q in c['holes'] if abs(x['r'] - q['r']) < .02 and math.dist(v.uv(x['c']), v.uv(q['c'])) < .02 and self._turned(x, v) and drawn[v.id](v.paper(x['p']))]
                    if not spots:
                        spots = [p for q in c['holes'] for p in self._rim(self.shape, v, q['c'], [q['r'], q.get('tap', q['r'])])][:2]
                else:
                    lo, hi = c['box']
                    ins = lambda p: all(a - .02 <= x <= b + .02 for x, a, b in zip(p, lo, hi))
                    spots = [e['mid'] for e in self.shape.lines if ins(e['mid']) and drawn[v.id](v.paper(e['mid']))]
                if spots and (not best or len(spots) > len(best[1])):
                    best = (v, spots)
            if best:
                best[0].calls.append(dict(kind='hole' if isinstance(best[1][0], dict) else 'note', spots=best[1], text=f"{chr(9311 + i)} {c['now']}" + (f"\n{c['where']}" if c.get('where') else ''), inside=False))
            else:
                self.d.say(f"{self.title}: change ({i}) {c['now']} is not visible in these views; pass views=[…]")
        for r in flat:
            self._place_calls(r[1])
        for j, t in enumerate(('변경 전', '변경 후')):
            self.text(area[0] + j * half + 6, self.H - 19, t, 5)
        self.c('drawing.sketch.create', owner=self.id, name='가운데 선')
        self.d.cmd('sketch.line', points=[[area[0] + half, area[1]], [area[0] + half, self.H - 14]], infer=False, connect=False)
        self.d.cmd('sketch.finish')
        tw = self.tb[0] - 22
        self.table(16, 14 + th, ['번호', '변경 전', '변경 후', '이유'], rows, [12, tw * .24, tw * .5, tw * .26 - 12], '변경 내역', align=['centre', 'left', 'left', 'left'])
        self._title_block()
        return self


class General(Assembly):
    """Dimensioned views of the assembled whole (a frame, a piece of furniture) without a parts list."""

    def build(self, views=('top', 'front', 'right'), section=None, iso='iso'):
        isos = [n for n in views if n.startswith('iso')] or ([iso] if iso else [])
        views = [n for n in views if not n.startswith('iso')]
        for n in views:
            self.c('drawing.auto_center_mark.set', view=self.view(n).id, enabled=False)
        self.small = [self.views[n] for n in views]
        if section:
            self.section(**section)
        for n in dict.fromkeys(isos):
            self.view(n)
        self.corners = self._corners()
        for v in self.small:
            self._outside(v)
        return self

    def draw(self):
        if self.done:
            return self
        self.done = True
        Sheet.layout(self)
        for v in self.views.values():
            if v.is_section or getattr(v, 'is_detail', False):
                self.c('drawing.view.edit', view=v.id, set=dict(label=dict(offset=[0, -((v.box[3] - v.box[1]) / 2 + 9)])))
            self._place_dims(v)
        for v in self.views.values():
            self._place_calls(v)
        for f in self.todo:
            f()
        self._title_block()
        self._write_notes()
        return self


class CutList(General):
    """Members on the left, the table of lengths and the totals per section on the right."""

    def build(self, parts):
        from frame import cut_rows, totals
        self.rows = cut_rows(self.d, parts)
        self.sums = totals(self.rows, self.d)
        self.small, self.corners = [], []
        self.material = self.material if self.material is not None else ' / '.join(dict.fromkeys(r[3] for r in self.rows))
        self.view('iso')
        return self

    def draw(self):
        if self.done:
            return self
        self.done = True
        w = [28, 38, 36, 24, 21, 24, 13, 20]
        x, y = self.W - 14 - sum(w), self.H - 24
        n = (y - self.tb[3] - 6 - 6.5 * (len(self.sums) + 3) - 12) // 6.5
        if n < len(self.rows):
            self.d.say(f'{self.title}: {len(self.rows)} rows do not fit above the title block; use paper=\'A2\' or split it with parts=[…]')
        low = self.table(x, y, ['도면번호', '부재', '규격', '재질', '절단 길이', '끝단', '수량', '합계 (m)'],
                         [[r[0], r[1], r[2], r[3], fmt(r[4], 1), r[5], r[6], f'{r[7]:.2f}'] for r in self.rows], w, '절단 목록 (mm)', align=['left', 'left', 'left', 'left', 'right', 'centre', 'centre', 'right'])
        self.table(x + sum(w[:2]), low - 12, ['규격', '재질', '총 길이 (m)', '질량 (kg)'], [[r[0], r[1], f'{r[2]:.2f}', f'{r[3]:.1f}'] for r in self.sums], [36, 24, 30, 28], '규격별 합계 (톱날·여유 제외)', align=['left', 'left', 'right', 'right'])
        v = next(iter(self.views.values()))
        room = (15, max(self.tb[3] + 6, self._notes_height() + 20), x - 8, self.H - 16)
        s = self.fixed_scale or next((q for q in SCALES if all(2 * h * q[0] / q[1] <= b - a for h, a, b in zip(v.half, room[:2], room[2:]))), SCALES[-1])
        self.scale = s
        self.c('drawing.view.edit', view=v.id, set=dict(scale=scale_text(s), place=dict(at=[(room[0] + room[2]) / 2, (room[1] + room[3]) / 2])))
        self._title_block()
        self._write_notes()
        return self
