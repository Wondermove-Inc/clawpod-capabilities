"""Buildings: walls that join by themselves, openings, rooms with areas worked out from the walls, grid lines, stairs, parking."""
import math

from canvas import COMPASS, area, bounds, circle, flat, grey, inside, rect, text_width, unit
from labels import around, centre, order, overlap, room_label
from symbols import get_symbol

EPS = .01
# kind: (order: later wins at a joint, line layer, fill, name in the legend)
WALLS = {'glass': (0, 'glass', None, '유리 칸막이'), 'dry': (1, 'partition', grey(236), '경량 칸막이벽'), 'block': (2, 'wall', 'ANSI32', '조적벽'),
         'new': (3, 'wall', 'ANSI37', '신설벽'), 'rc': (4, 'wall', grey(150), '콘크리트 벽·기둥'), 'demolish': (-1, 'hidden', None, '철거벽')}


def strip(path, t, closed=False, just='center'):
    """Wall line -> one quad per segment, mitred at the corners. just: the side the thickness goes to, seen along the line; 'in'/'out' for closed lines."""
    path = [tuple(p[:2]) for p in path]
    if closed and path[0] == path[-1]:
        path = path[:-1]
    if just in ('in', 'out'):
        just = 'left' if (area(path) > 0) == (just == 'in') else 'right'
    lo, hi = {'center': (-t / 2, t / 2), 'left': (0, t), 'right': (-t, 0)}[just]
    n = len(path)
    segs = [(path[i], path[(i + 1) % n]) for i in range(n if closed else n - 1)]

    def corner(i, off):
        """Offset point at path[i]."""
        before = segs[(i - 1) % len(segs)] if closed or i > 0 else None
        after = segs[i % len(segs)] if closed or i < n - 1 else None
        p = path[i % n]
        a, b = before or after, after or before
        ua, ub = unit(*a), unit(*b)
        na, nb = (-ua[1], ua[0]), (-ub[1], ub[0])
        k = 1 + na[0] * nb[0] + na[1] * nb[1]
        if k < .2:                                                # hairpin: square end instead of a spike
            return p[0] + na[0] * off, p[1] + na[1] * off
        return p[0] + (na[0] + nb[0]) * off / k, p[1] + (na[1] + nb[1]) * off / k
    return [([corner(i, lo), corner(i + 1, lo), corner(i + 1, hi), corner(i, hi)], s) for i, s in enumerate(segs)]


def cut(poly, p, n):
    """The part of a convex polygon on the side of p that n points to."""
    out = []
    side = [(q[0] - p[0]) * n[0] + (q[1] - p[1]) * n[1] for q in poly]
    for i, q in enumerate(poly):
        j = i - 1
        if (side[i] >= 0) != (side[j] >= 0):
            t = side[j] / (side[j] - side[i])
            r = poly[j]
            out.append((r[0] + (q[0] - r[0]) * t, r[1] + (q[1] - r[1]) * t))
        if side[i] >= 0:
            out.append(q)
    return out if len(out) > 2 and abs(area(out)) > 1 else None


def ccw(poly):
    return list(poly) if area(poly) > 0 else list(poly)[::-1]


def on_edge(p, poly, tol=.05):
    for i, b in enumerate(poly):
        a = poly[i - 1]
        ux, uy = unit(a, b)
        t = (p[0] - a[0]) * ux + (p[1] - a[1]) * uy
        if -tol <= t <= math.hypot(b[0] - a[0], b[1] - a[1]) + tol and abs((p[0] - a[0]) * -uy + (p[1] - a[1]) * ux) < tol:
            return True
    return False


def outline(polys, over=()):
    """Outer and inner edges of overlapping polygons as chains [(points, closed)]; pieces inside or on `over` are left out."""
    polys = [ccw(p) for p in polys]
    boxes = [bounds(p) for p in polys]
    ob = [(ccw(p), bounds(p)) for p in over]
    pieces, seen = [], set()

    def hit(p, bx, m=.1):
        return bx[0] - m <= p[0] <= bx[2] + m and bx[1] - m <= p[1] <= bx[3] + m
    for pi, poly in enumerate(polys):
        for i, b in enumerate(poly):
            a = poly[i - 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < EPS:
                continue
            ux, uy = unit(a, b)
            ts = {0.0, L}
            eb = bounds([a, b])
            for qi, (q, bx) in enumerate(list(zip(polys, boxes)) + ob):
                if qi == pi or bx[0] > eb[2] + 1 or bx[2] < eb[0] - 1 or bx[1] > eb[3] + 1 or bx[3] < eb[1] - 1:
                    continue
                for j, d in enumerate(q):
                    c = q[j - 1]
                    dc, dd = [(p[0] - a[0]) * -uy + (p[1] - a[1]) * ux for p in (c, d)]
                    tc, td = [(p[0] - a[0]) * ux + (p[1] - a[1]) * uy for p in (c, d)]
                    if abs(dc) < .05 and abs(dd) < .05:
                        ts |= {tc, td}
                    elif min(dc, dd) <= .05 and max(dc, dd) >= -.05 and abs(dc - dd) > 1e-9:
                        ts.add(tc + (td - tc) * dc / (dc - dd))
            ts = sorted(t for t in ts if -EPS <= t <= L + EPS)
            for t0, t1 in zip(ts, ts[1:]):
                if t1 - t0 < .05:
                    continue
                m = (a[0] + ux * (t0 + t1) / 2, a[1] + uy * (t0 + t1) / 2)
                o, n = (m[0] + uy * EPS, m[1] - ux * EPS), (m[0] - uy * EPS, m[1] + ux * EPS)
                if any(hit(m, bx) and qi != pi and (inside(o, q) or (inside(n, q) and qi < pi and on_edge(m, q))) for qi, (q, bx) in enumerate(zip(polys, boxes))):
                    continue
                if any(hit(m, bx) and (inside(m, q) or on_edge(m, q)) for q, bx in ob):
                    continue
                s = [(round(a[0] + ux * t, 1) + 0.0, round(a[1] + uy * t, 1) + 0.0) for t in (t0, t1)]
                if tuple(s) not in seen:
                    seen.add(tuple(s))
                    pieces.append(s)
    start = {}
    for s in pieces:
        start.setdefault(s[0], []).append(s)
    ends = {s[1] for s in pieces}
    out = []
    order = sorted(pieces, key=lambda s: s[0] in ends)            # open chains begin where nothing arrives
    used = set()
    for s in order:
        if id(s) in used:
            continue
        chain = [s[0]]
        cur = s
        while cur:
            used.add(id(cur))
            chain.append(cur[1])
            nxt = [q for q in start.get(cur[1], []) if id(q) not in used]
            if cur[1] == chain[0] or not nxt:
                break
            ux, uy = unit(*cur)
            nxt.sort(key=lambda q: math.atan2(ux * unit(*q)[1] - uy * unit(*q)[0], ux * unit(*q)[0] + uy * unit(*q)[1]), reverse=True)
            cur = nxt[0]
        closed = chain[0] == chain[-1]
        pts = chain[:-1] if closed else chain
        keep = []
        for i, p in enumerate(pts):                               # drop points on a straight line
            if not closed and i in (0, len(pts) - 1):
                keep.append(p)
                continue
            u, v = unit(pts[i - 1], p), unit(p, pts[(i + 1) % len(pts)])
            if abs(u[0] * v[1] - u[1] * v[0]) > 1e-4 or u[0] * v[0] + u[1] * v[1] < 0:
                keep.append(p)
        if len(keep) > 1:
            out.append((keep, closed and len(keep) > 2))
    return out


class Room:
    """name, area (m², inside faces of the walls), poly, box = (x0, y0, x1, y1), w and d = clear width and depth of the box."""

    def __init__(self, name, poly, holes=(), no=None, note=''):
        self.name, self.poly, self.holes, self.no, self.note = name, poly, holes, no, note
        self.area = (abs(area(poly)) - sum(abs(area(h)) for h in holes)) / 1e6
        self.box = bounds(flat(poly))
        self.w, self.d = self.box[2] - self.box[0], self.box[3] - self.box[1]

    @property
    def m2(self):
        return f'{self.area:,.2f}'


class Arch:
    def init_arch(self):
        self.walls, self.opens, self.cols, self.virtual, self.doors = [], [], [], [], []
        self._gridlines, self._tags, self.grid_sides = [], [], ''
        self._cache = None

    # walls --------------------------------------------------------------------------------------------------------
    def wall(self, *path, t=100, kind='dry', closed=False, just='center'):
        """wall((0,0),(6000,0),(6000,4000), t=200, kind='rc'). kind: rc concrete, block masonry, dry partition, glass, new, demolish.
        just: which side of the line the thickness lies: center, left, right (seen along the line), in/out (closed)."""
        path = list(path[0]) if len(path) == 1 else list(path)
        self._cache = None
        self.walls.append(dict(path=[self._p(p) for p in path], t=t, kind=kind, closed=closed, just=just, ghost=self._ghost))

    def box(self, x, y, w, h, t=200, kind='rc', just='out'):
        """Four walls around the clear space x, y, w, h (just='in': w and h are outside measures)."""
        self.wall(rect(x, y, w, h), t=t, kind=kind, closed=True, just=just)

    def column(self, x, y, w=500, h=None, round=False, kind='rc'):
        """Column with its centre at x, y."""
        self._cache = None
        x, y = self._p((x, y))
        h = h or w
        poly = [p[:2] for p in flat(circle(x, y, w / 2), step=10)] if round else rect(x - w / 2, y - h / 2, w, h)
        self.cols.append((kind, poly, self._ghost))

    def _quads(self, opened=True):
        out = []
        for wi, w in enumerate(self.walls):
            strips = strip(w['path'], w['t'], w['closed'], w['just'])
            for si, (q, s) in enumerate(strips):
                if not w['closed']:                              # an end that runs into a lighter wall stops at its face
                    for end, other in ((0, s[1]), (1, s[0])) if len(strips) == 1 else ((0, s[1]),) if si == 0 else ((1, s[0]),) if si == len(strips) - 1 else ():
                        q = self._stop(w, q, s[end], other)
                parts = [q]
                if opened:
                    u = unit(*s)
                    for o in self.opens:
                        if o['wall'] == (wi, si):
                            a, b = [(s[0][0] + u[0] * (o['s'] + d), s[0][1] + u[1] * (o['s'] + d)) for d in (-o['w'] / 2, o['w'] / 2)]
                            parts = [r for p in parts for r in (cut(p, a, (-u[0], -u[1])), cut(p, b, u)) if r]
                out += [(w['kind'], p, w['ghost']) for p in parts]
        return out + self.cols

    def _stop(self, w, q, end, start):
        for o in self.walls:
            if o is w or WALLS[o['kind']][0] >= WALLS[w['kind']][0]:
                continue
            for p, s in strip(o['path'], o['t'], o['closed'], o['just']):
                if inside(end, p) and not inside(start, p):
                    u = unit(*s)
                    n = (-u[1], u[0])
                    if (start[0] - end[0]) * n[0] + (start[1] - end[1]) * n[1] < 0:
                        n = (-n[0], -n[1])
                    return cut(q, max(p, key=lambda c: c[0] * n[0] + c[1] * n[1]), n) or q
        return q

    def _find(self, x, y):
        """Nearest wall segment: (indices, position along it, unit vector, thickness, centre of the wall there)."""
        best = None
        for wi, w in enumerate(self.walls):
            for si, (q, s) in enumerate(strip(w['path'], w['t'], w['closed'], w['just'])):
                u = unit(*s)
                L = math.hypot(s[1][0] - s[0][0], s[1][1] - s[0][1])
                a = (x - s[0][0]) * u[0] + (y - s[0][1]) * u[1]
                mid = {'center': 0, 'left': w['t'] / 2, 'right': -w['t'] / 2}.get(w['just'])
                if mid is None:
                    mid = w['t'] / 2 if (area(w['path']) > 0) == (w['just'] == 'in') else -w['t'] / 2
                d = abs((x - s[0][0]) * -u[1] + (y - s[0][1]) * u[0] - mid) + max(0, -a, a - L)
                if best is None or d < best[0]:
                    best = (d, (wi, si), a, u, w['t'], (s[0][0] + u[0] * a - u[1] * mid, s[0][1] + u[1] * a + u[0] * mid), w['kind'], L)
        if best is None or best[0] > 600:
            raise ValueError(f'({x:g}, {y:g}) 근처에 벽이 없습니다. 벽 위의 점을 주세요.')
        return best[1:]

    def _open(self, x, y, w):
        x, y = self._p((x, y))
        i, s, u, t, c, kind, L = self._find(x, y)
        self._cache = None
        self.opens.append(dict(wall=i, s=s, w=w, at=c, t=t))
        if s - w / 2 < -1 or s + w / 2 > L + 1:
            self.opens[-1]['off'] = True
        return u, t, c

    def opening(self, x, y, w=1000):
        """A gap in the wall nearest to x, y."""
        self._open(x, y, w)

    def door(self, x, y, w=900, kind='swing', open='S', hinge=None, tag=None):
        """Door in the wall nearest to x, y (= middle of the opening). open = side it swings to (N E S W), hinge = side of the hinge.
        kind: swing, double, slide, double_slide, auto, folding, shutter, pass (opening only)."""
        u, t, c = self._open(x, y, w)
        if kind == 'pass':
            return
        n = (-u[1], u[0])
        v = COMPASS[open]
        if n[0] * v[0] + n[1] * v[1] < 0:                          # turn so that local +y is the swing side
            u, n = (-u[0], -u[1]), (-n[0], -n[1])
        hv = COMPASS[hinge] if hinge else (-u[0], -u[1])
        mirror = hv[0] * u[0] + hv[1] * u[1] > 0                   # the symbol has its hinge at local -x
        sym = get_symbol('door_' + kind, dict(w=round(w), t=round(t)))
        d = self.add('insert', 'door', sym=sym, at=c, rot=math.degrees(math.atan2(u[1], u[0])), sx=-1 if mirror else 1, sy=1, pscale=False, name='door')
        if kind in ('swing', 'double'):
            d['leaf'] = (w if kind == 'swing' else w / 2)
        self.doors.append((tag, kind, w, '문'))
        self._tag(tag, c, n, t, 'D', w, kind in ('swing', 'double'))

    def window(self, x, y, w=1800, kind='slide', tag=None):
        """Window in the wall nearest to x, y. kind: slide, fix."""
        u, t, c = self._open(x, y, w)
        sym = get_symbol('window_' + kind, dict(w=round(w), t=round(t)))
        self.add('insert', 'glass', sym=sym, at=c, rot=math.degrees(math.atan2(u[1], u[0])), sx=1, sy=1, pscale=False, name='window')
        self.doors.append((tag, kind, w, '창'))
        self._tag(tag, c, self._outward(c, (-u[1], u[0])), t, 'W', w)

    def _outward(self, c, n):
        """-n points away from the building: window numbers stand outside."""
        pts = [p for w in self.walls for p in w['path']]
        mx, my = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        return n if (mx - c[0]) * n[0] + (my - c[1]) * n[1] > 0 else (-n[0], -n[1])

    def _tag(self, tag, c, n, t, what, w, swing=False):
        """Number of a door or window: beside the wall opposite the swing, moved along the wall or into the swing when that is taken."""
        if not tag:
            return
        self._tags.append((c[0] - n[0] * (t / 2 + 600), c[1] - n[1] * (t / 2 + 600)))
        ghost = self._ghost

        @order(1)
        def run(cv, U):
            r = 3.2 * U
            u, far = (n[1], -n[0]), t / 2 + r + U
            at = lambda a, b: (c[0] - n[0] * a + u[0] * b, c[1] - n[1] * a + u[1] * b)      # noqa: E731
            side = w / 2 + r + U
            spots = [at(far, 0), at(far, side), at(far, -side)] + [at(-far, k * side) for k in (1, -1)] + ([at(-max(far, w * .45), 0)] if swing else [at(-far, 0)]) + [at(far + 2 * r, 0), at(far, 2 * side), at(far, -2 * side)]
            i, _ = self.busy.best([around(*p, 2 * r, 2 * r) for p in spots])
            if swing and i:                                      # inside the swing the sector itself is no obstacle
                inner = around(*at(-w * .5, 0), 2 * r, 2 * r)
                own = [q for q in self.busy.things if overlap(q, around(*c, 1, 1))]
                if not sum(overlap(inner, q) for q in self.busy.things + self.busy.walls if q not in own) and w * .9 > 2.2 * r and self.busy.hit(around(*spots[i], 2 * r, 2 * r)):
                    spots, i = [at(-w * .5, 0)], 0
            x, y = spots[i]
            self.busy.add(around(x, y, 2 * r, 2 * r))
            layer = 'base' if ghost else 'thin'
            cv.circle(x, y, r, layer=layer) if what == 'D' else cv.poly([(x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))) for a in range(0, 360, 60)], layer=layer)
            cv.text(x, y, tag, 2)
        self.items.append(run)

    def openings_table(self):
        """Rows (번호, 종류, 폭, 수량) for a door and window schedule, from the tags."""
        names = {'swing': '여닫이문', 'double': '양여닫이문', 'slide': '미닫이', 'double_slide': '양미닫이문', 'auto': '자동문', 'folding': '접이문', 'shutter': '셔터', 'fix': '고정창'}
        n = {}
        for tag, kind, w, what in self.doors:
            if tag:
                k = (tag, '미닫이창' if (what, kind) == ('창', 'slide') else '미닫이문' if kind == 'slide' else names[kind], f'{w:g}')
                n[k] = n.get(k, 0) + 1
        return [[*k, c] for k, c in sorted(n.items())]

    def arch_items(self):
        """Wall outlines and fills as items."""
        if self._cache is not None:
            return self._cache
        out = []
        quads = self._quads()
        for ghost in (True, False):
            for kind in sorted({k for k, _, g in quads if g == ghost}, key=lambda k: WALLS[k][0]):
                order, layer, fill, _ = WALLS[kind]
                mine = [p for k, p, g in quads if k == kind and g == ghost]
                over = [p for k, p, g in quads if WALLS[k][0] > order and g == ghost]
                loops = [p for p, c in outline(mine) if c]
                if fill:
                    solid = ',' in fill
                    out.append(dict(k='fill', layer='fill', z=-1.9 + order / 100, loops=loops, color=fill if solid else None, pattern='SOLID' if solid else fill, size=1, angle=0, ghost=ghost))
                for pts, closed in outline(mine, over):
                    out.append(dict(k='poly', layer=layer, z=-.5, pts=pts, closed=closed, ghost=ghost))
        self._cache = out
        return out

    def wall_legend(self):
        """(drawing function, name) per wall kind used."""
        kinds = sorted({w['kind'] for w in self.walls if not w['ghost']}, key=lambda k: -WALLS[k][0])
        out = []
        for k in kinds:
            _, layer, fill, name = WALLS[k]

            def draw(c, x, y, layer=layer, fill=fill):
                r = rect(x - 5.5, y - 1.3, 11, 2.6)
                if fill:
                    c.fill(r, color=fill if ',' in fill else None, pattern='SOLID' if ',' in fill else fill)
                c.line(r[0], r[1], layer=layer)
                c.line(r[3], r[2], layer=layer)
            out.append((draw, name))
        return out

    # rooms --------------------------------------------------------------------------------------------------------
    def divide(self, *pts, show=True):
        """Boundary between two rooms where there is no wall (dashed)."""
        pts = [self._p(p) for p in pts]
        self.virtual += [q for q, _ in strip(pts, .2)]
        if show:
            self.add('poly', 'zone', pts=pts, closed=False)

    def _spaces(self):
        """Closed spaces between the walls, doors shut: list of polygons."""
        loops = [p for p, c in outline([p for _, p, _ in self._quads(False)] + self.virtual) if c]
        return [p for p in loops if area(p) < 0], [p for p in loops if area(p) > 0]

    def room(self, name, x=None, y=None, poly=None, no=None, note='', at=None, show_area=True, h=3.2):
        """Names the room around the point x, y; its area comes from the walls (inside faces) or from poly.
        The label finds a free spot: near at=(x, y) when given, else near the middle of the room, or near x, y where the middle is far off. Returns a Room (.area m², .w, .d, .box)."""
        if poly:
            poly, holes = [self._p(p) for p in poly], []
            x, y = (x, y) if x is not None else ((bounds(poly)[0] + bounds(poly)[2]) / 2, (bounds(poly)[1] + bounds(poly)[3]) / 2)
        else:
            p = self._p((x, y))
            spaces, solids = self._spaces()
            around = [s for s in spaces if inside(p, s)]
            if not around:
                raise ValueError(f"'{name}': ({x:g}, {y:g})을 둘러싼 벽이 없습니다. 벽이 닫혔는지 보거나 poly=, divide()를 쓰세요.")
            poly = min(around, key=lambda s: abs(area(s)))
            holes = [s for s in solids if inside(s[0], poly) and all(inside(q, poly) for q in s)]
        r = Room(name, poly, holes, no, note)
        r.shared = next((q for q in self.rooms if q.poly == poly), None)
        self.rooms.append(r)
        given = self._p(at or (x, y))
        middle = centre(r.poly)

        @order(3)
        def run(c, U):
            lines = ([(str(no), 2.2, False)] if no else []) + [(name, h, True)] + ([(f'{r.m2} ㎡', 2.4, False)] if show_area and not r.shared else []) + ([(note, 2.2, False)] if note else [])
            wish = given if at or r.shared or math.dist(given, middle) > 45 * U or not inside(middle, r.poly) else middle
            if not room_label(c, U, self.busy, r, lines, inside, wish):
                self.crowded.append(name)
        self.items.append(run)
        return r

    def tint(self, room, color=grey(240)):
        """Colours a room's floor."""
        o, self._o = self._o, [(0, 0)]
        self.fill(room.poly, *room.holes, color=color, z=-4)
        self._o = o

    def rooms_table(self, total='합계', pyeong=False):
        """Rows and header for the area schedule: 번호, 실명, 면적(㎡). A space named twice counts once ('-' at the second name; v.divide() separates them). Total is the sum of the printed values."""
        rows = [[r.no or i, r.name, '-' if r.shared else r.m2] + (['-' if r.shared else f'{r.area / 3.305785:,.1f}'] if pyeong else []) for i, r in enumerate(self.rooms, 1)]
        s = sum(round(r.area, 2) for r in self.rooms if not r.shared)
        rows.append(['', total, f'{s:,.2f}'] + ([f'{s / 3.305785:,.1f}'] if pyeong else []))
        return dict(rows=rows, header=['번호', '실명', '면적(㎡)'] + (['평'] if pyeong else []), title='실별 면적표', total=True)

    # grid, stairs, parking ----------------------------------------------------------------------------------------
    def grid(self, x, y, sides='NW', level=None):
        """Column grid: grid({'X1': 0, 'X2': 6000}, {'Y1': 0, 'Y2': 8000}); bubbles and the chain with the total on the given sides."""
        x = {k: self._p((v, 0))[0] for k, v in x.items()}
        y = {k: self._p((0, v))[1] for k, v in y.items()}
        self.grid_sides += sides
        self._gridlines += [('x', list(x.values())), ('y', list(y.values()))]
        o, self._o = self._o, [(0, 0)]
        for s in sides:
            self.dims(s, list((x if s in 'NS' else y).values()), overall=True, level=level)
        self._o = o

        def run(c, U):
            e = self.ext
            r = 4 * U
            for s in 'NSEW':
                axis, i = (x, {'S': 1, 'N': 3}.get(s)) if s in 'NS' else (y, {'W': 0, 'E': 2}.get(s))
                sg = 1 if s in 'NE' else -1
                n = max([lv for (sd, _), lv in self.levels.items() if sd == s] or [0]) + (1 if s in sides and len(axis) > 2 and level else 0)
                far = e[i] + sg * (self._first(s) + max(0, n - 1) * 7.5 + 6) * U if s in sides else e[i] + sg * 3 * U
                for name, v in axis.items():
                    a, b = ((v, (e[1] + e[3]) / 2), (v, far)) if s in 'NS' else (((e[0] + e[2]) / 2, v), (far, v))
                    c.line(a, b, layer='grid')
                    if s in sides:
                        q = (v, far + sg * r) if s in 'NS' else (far + sg * r, v)
                        c.circle(*q, r, layer='mid')
                        c.text(*q, name, 2.8, bold=True)
        self.items.append(run)

    def stair(self, x, y, w=1200, n=10, tread=280, to='N', up=True, cut=False):
        """Straight flight starting at x, y (middle of the first riser), climbing towards N E S W; n treads. cut=True shows the break line."""
        ux, uy = COMPASS[to]
        nx, ny = -uy, ux
        q = lambda a, b: (x + ux * a + nx * b, y + uy * a + ny * b)          # noqa: E731
        L = n * tread
        for i in range(n + 1):
            self.line(q(i * tread, -w / 2), q(i * tread, w / 2), layer='floor')
        for s in (-1, 1):
            self.line(q(0, s * w / 2), q(L, s * w / 2), layer='floor')
        if cut:
            m = L * .6
            self.line(q(m - 150, -w / 2), q(m, -80), q(m - 90, 0), q(m + 90, 0), q(m, 80), q(m + 150, w / 2), layer='thin')
        a, b = (0, L - tread / 2) if up else (L, tread / 2)
        p, t = self._p(q(a, 0)), self._p(q(b, 0))

        def run(c, U):
            vx, vy = unit(p, t)
            c.circle(*p, .7 * U, layer='thin')
            c.line(p, t, layer='thin')
            c.poly([t, (t[0] - vx * 2.4 * U - vy * .7 * U, t[1] - vy * 2.4 * U + vx * .7 * U), (t[0] - vx * 2.4 * U + vy * .7 * U, t[1] - vy * 2.4 * U - vx * .7 * U)], layer='thin', fill=grey(0))
            c.text(p[0] - vx * 2.6 * U, p[1] - vy * 2.6 * U, 'UP' if up else 'DN', 2.2)
        self.items.append(run)

    BAY = {'일반형': (2500, 5000), '확장형': (2600, 5200), '장애인': (3300, 5000), '경형': (2000, 3600), '평행': (6000, 2000), '이륜': (1000, 2300)}

    def parking(self, x, y, n=1, kind='확장형', face='S', start=1, size=None, car=(), tag=''):
        """A row of n bays, face = where the cars drive out. x, y = a back corner of the first bay; the row then runs
        S: to the east, N: to the west, E: to the north, W: to the south (front of the bays towards face).
        car = numbers of bays shown with a car. Bays are counted for parking_table()."""
        w, d = size or self.BAY[kind]
        ux, uy = {'S': (1, 0), 'N': (-1, 0), 'E': (0, 1), 'W': (0, -1)}[face]
        fx, fy = COMPASS[face]
        q = lambda a, b: (x + ux * a + fx * b, y + uy * a + fy * b)          # noqa: E731
        for i in range(n):
            a = i * w
            self.line(q(a, d), q(a, 0), q(a + w, 0), q(a + w, d), layer='parking')
            if start + i in car:
                self.put('car', *q(a + w / 2, 250), face=face)
            if kind == '장애인':
                self.put('wheelchair_mark', *q(a + w / 2, d * .55), face={'N': 'S', 'S': 'N', 'E': 'W', 'W': 'E'}[face])
        first, last = f'{tag}{start}', f'{tag}{start + n - 1}'
        spots = [(self._p(q((i + .5) * w, d - 450 if start + i not in car else d + 350)), f'{tag}{start + i}') for i in range(n)]
        mid = self._p(q(n * w / 2, d / 2))

        def numbers(c, U):
            step = w if face in 'NS' else 5 * U
            if text_width(last, 2) * U < step * .9 and w > 2.4 * U:
                for p, s in spots:
                    c.text(*p, s, 2)
            else:                                                # too small for single numbers
                c.text(*mid, first if n == 1 else f'{first}–{last}', 2, rot=0 if face in 'NS' else 90)
        self.items.append(numbers)
        self.bays.append((kind, n, w, d))

    def parking_table(self):
        n = {}
        for kind, c, w, d in self.bays:
            n[kind, w, d] = n.get((kind, w, d), 0) + c
        rows = [[k, f'{w / 1000:g} × {d / 1000:g}', c] for (k, w, d), c in n.items()]
        return dict(rows=rows + [['합계', '', sum(r[2] for r in rows)]], header=['구분', '크기(m)', '대수'], title='주차 대수표', total=True)
