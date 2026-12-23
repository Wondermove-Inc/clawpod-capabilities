"""Shortcuts for wiring, piping, fire, machined parts and cutting. All are methods of a view."""
import math

from canvas import COMPASS, area, bounds, flat, grey, perimeter, place, points, rect, text_width, unit, wrap
from symbols import get_symbol


def _along(pts):
    """Lengths at the vertices."""
    s = [0]
    for a, b in zip(pts, pts[1:]):
        s.append(s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return s


def at_length(pts, d):
    """(point, direction in degrees) at distance d along the points."""
    s = _along(pts)
    for i in range(len(pts) - 1):
        if d <= s[i + 1] or i == len(pts) - 2:
            u = unit(pts[i], pts[i + 1])
            return (pts[i][0] + u[0] * (d - s[i]), pts[i][1] + u[1] * (d - s[i])), math.degrees(math.atan2(u[1], u[0]))


def scaled(d, U):
    return {**d, 'sx': d['sx'] * U, 'sy': d['sy'] * U} if d.get('pscale') else d


def hub(d, U):
    """Middle of a placed symbol."""
    q = scaled(d, U)
    return place(q['sym'].hub, *q['at'], q['rot'], q['sx'], q['sy'])


def grown(d, U):
    b = bounds(points(scaled(d, U)))
    return b[0] - .4 * U, b[1] - .4 * U, b[2] + .4 * U, b[3] + .4 * U


def trimmed(a, b, bulge, box_a, box_b):
    """The line or arc from a to b without the parts inside the two boxes: (start, end, bulge)."""
    n = 240
    if bulge:
        way = flat([(*a, bulge), b], False, math.degrees(4 * abs(math.atan(bulge))) / n)
    else:
        way = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
    inside = lambda p, q: q and q[0] <= p[0] <= q[2] and q[1] <= p[1] <= q[3]     # noqa: E731
    i, j = 0, len(way) - 1
    while i < j - 1 and inside(way[i], box_a):
        i += 1
    while j > i + 1 and inside(way[j], box_b):
        j -= 1
    return way[i], way[j], math.tan(math.atan(bulge) * (j - i) / (len(way) - 1)) if bulge else 0


def piece(pts, a, b):
    s = _along(pts)
    return [at_length(pts, a)[0], *[p for p, q in zip(pts, s) if a + 1e-6 < q < b - 1e-6], at_length(pts, b)[0]]


class Fields:
    # wiring -------------------------------------------------------------------------------------------------------
    def wire(self, *pts, layer='wire', legend=None, label=None, curve=False, ltype=None, color=None, lw=None):
        """Wire or cable through the points; a point may be a symbol, v.wire(v.put('switch', …), lamp): the line then ends at its edge.
        curve=True bows it like a circuit line between lights; label sits on the line."""
        pts = list(pts[0]) if len(pts) == 1 and not isinstance(pts[0], dict) else list(pts)
        style = dict(layer=layer, ltype=ltype, color=color, lw=lw)
        ends = [p if isinstance(p, dict) else (*self._p(p[:2]), *p[2:]) for p in pts]

        def run(c, U):
            at = [hub(p, U) if isinstance(p, dict) else p[:2] for p in ends]
            boxes = [grown(p, U) if isinstance(p, dict) else None for p in ends]
            longest = None
            chain = []
            for i, (a, b) in enumerate(zip(at, at[1:])):
                bulge = .22 if curve else ends[i][2] if not isinstance(ends[i], dict) and len(ends[i]) > 2 else 0
                p, q, bulge = trimmed(a, b, bulge, boxes[i], boxes[i + 1])
                if chain and boxes[i]:                           # a symbol interrupts the line
                    c.line(*chain, **style)
                    chain = []
                chain = chain[:-1] + [(*p, bulge), q]
                if not longest or math.dist(p, q) > math.dist(*longest[:2]):
                    longest = (p, q, bulge)
            c.line(*chain, **style)
            if label and longest:
                m = flat([(*longest[0], longest[2]), longest[1]], False, 3)
                m = m[len(m) // 2] if len(m) > 2 else ((m[0][0] + m[1][0]) / 2, (m[0][1] + m[1][1]) / 2)
                up = abs(longest[1][1] - longest[0][1]) > abs(longest[1][0] - longest[0][0])
                c.text(*m, label, 2.2, rot=90 if up else 0, mask=True)
        run.legend = legend and dict(style, legend=legend)
        run.reach = [p['at'] if isinstance(p, dict) else p[:2] for p in ends]
        self.items.append(run)

    def home_run(self, x, y=None, to=None, name='', ticks=0):
        """Arrow towards the panel with the circuit number: home_run(x, y, 'W', 'L-1') or home_run(lamp, to='W', name='L-1') from a symbol's edge.
        ticks = number of conductors. The number is written here once: a symbol's tag of the same name is left out."""
        d = x if isinstance(x, dict) else None
        x, y = (0, 0) if d else self._p((x, y))
        if name:
            self.homes.append((d or (x, y), str(name)))

        def run(c, U):
            sx, sy = hub(d, U) if d else (x, y)
            goal = to['at'] if isinstance(to, dict) else None if isinstance(to, str) else self._p(to)
            vx, vy = COMPASS[to] if goal is None else unit((sx, sy), goal)
            if d:
                (sx, sy), *_ = trimmed((sx, sy), (sx + vx * 60 * U, sy + vy * 60 * U), 0, grown(d, U), None)
            L = 11 * U
            t = (sx + vx * L, sy + vy * L)
            c.line((sx, sy), t, layer='wire')
            c.poly([t, (t[0] - vx * 2.2 * U - vy * .7 * U, t[1] - vy * 2.2 * U + vx * .7 * U), (t[0] - vx * 2.2 * U + vy * .7 * U, t[1] - vy * 2.2 * U - vx * .7 * U)], layer='wire', fill=grey(0))
            for i in range(ticks):
                m = (sx + vx * (4 + i * .9) * U, sy + vy * (4 + i * .9) * U)
                c.line((m[0] - (vx + vy) * U, m[1] - (vy - vx) * U), (m[0] + (vx + vy) * U, m[1] + (vy - vx) * U), layer='wire')
            a = {(1, 0): 'ML', (-1, 0): 'MR', (0, 1): 'BC', (0, -1): 'TC'}.get((round(vx), round(vy)), 'ML')
            c.text(t[0] + vx * U, t[1] + vy * U, name, 2.2, a, bold=True)
        self.items.append(run)

    def panel_diagram(self, feeders, main='', source='', name='', system='3Φ4W 380/220V', pitch=None, incoming=('sld_wh',), ground=True, x=0, y=0, rows=None):
        """단선결선도 of a distribution board in a 'NTS' view: incoming line on top, main breaker, bus, one breaker per feeder; long ones go on two or more buses, whichever prints largest.
        feeders: dicts with no, load, breaker, and optionally cable, kind='sld_mccb'|'sld_elb', then=['sld_mc','sld_thr'], end='sld_out'|'sld_motor'|None, kva.
        More than about 28 feeders read better on two sheets. Returns the width."""
        if not rows:                                             # draw it with one, two, three buses: the sheet keeps the one that prints largest
            n = len(feeders)
            ways = [k for k in range(1, 5) if 4 <= math.ceil(n / k) <= 14] or [1]
            start, first, used = len(self.items), None, {k: list(q) for k, q in self.used.items()}
            drawn = []
            for k in ways:
                self.used = {q: list(w) for q, w in used.items()}
                w = self.panel_diagram(feeders, main, source, name, system, pitch, incoming, ground, x, y, k)
                first = first or w
                drawn.append(self.items[start:])
                del self.items[start:]
            self.items += drawn[0]
            self.choices.append([start, len(drawn[0]), drawn])
            return first
        per = math.ceil(len(feeders) / rows)
        pitch = pitch or (28 if per < 6 else 23 if per < 15 else 15)
        w = max(per * pitch, 90)
        level = pitch >= 20                                      # room to write breaker and cable level beside the line
        mx = x + w / 2
        self.text(mx, y + 3, source, 3, 'BC', bold=True)
        yy = y
        self.line((mx, yy), (mx, yy - 4), layer='panel')
        yy -= 4
        for s in incoming:
            self.put(s, mx, yy)
            yy -= 10
        top = yy
        self.line((mx, yy), (mx, yy - 6), layer='panel')
        self.put('sld_mccb', mx, yy - 6)
        self.text(mx + 5, yy - 11, main, 2.6, 'ML', bold=True)
        self.line((mx, yy - 16), (mx, yy - 22), layer='panel')
        yy -= 22
        bus = yy

        def breaks(t):
            if not level:
                return str(t)
            return '\n'.join(q for part in str(t).rsplit(' ', 1) for q in (part.replace('+', '\n+') if text_width(part, 2.2) > pitch - 5 else part).split('\n'))
        for k in range(rows):
            part = feeders[k * per:(k + 1) * per]
            self.line((x, yy), (x + w, yy), layer='panel', lw=1.0)
            self.text(x + 1, yy + 1.6, system if not k else '모선 계속', 2.5, 'BL')
            if k:
                self.line((x, bus), (x - 5, bus), (x - 5, yy), (x, yy), layer='panel', lw=.7)
            deep = max(len(f.get('then', ())) for f in part) * 10
            low = yy - 9 - 10 - deep - 5                         # end of the devices
            for i, f in enumerate(part):
                fx = x + (i + .5) * pitch + (w - per * pitch) / 2
                self.line((fx, yy), (fx, yy - 9), layer='panel')
                self.text(fx - 1.4, yy - 4.5, f.get('no', k * per + i + 1), 2.8, 'MR', bold=True)
                self.put(f.get('kind', 'sld_mccb'), fx, yy - 9)
                self.text(fx + (3.6 if level else 4.4), yy - 14, breaks(f.get('breaker', '')), 2.2, 'ML' if level else 'MC', rot=0 if level else 90)
                fy = yy - 19
                for s in f.get('then', ()):
                    self.put(s, fx, fy)
                    fy -= 10
                end = f.get('end', 'sld_out')
                foot = low - (24 if level else 32)
                self.line((fx, fy), (fx, foot), layer='panel')
                if f.get('cable'):
                    self.text(fx + 1.6 if level else fx - 1.3, low - (15 if level else 20.5), breaks(f['cable']), 2.2, 'ML' if level else 'BC', rot=0 if level else 90)
                if end:
                    self.put(end, fx, foot, **({'mark': 'M'} if end == 'sld_motor' else {}))
                ly = foot - (9.5 if any(q.get('end') == 'sld_motor' for q in part) else 8.5)
                lines = [t for q in str(f.get('load', '')).split('\n') for t in wrap(q, 2.4, pitch - 1.5)] + ([f"{f['kva']:g} kVA"] if f.get('kva') is not None else [])
                self.text(fx, ly, '\n'.join(lines), 2.4, 'TC')
            if ground:
                gx = x + w + 5
                self.line((x + 6, low - 1), (gx, low - 1), layer='panel', lw=.5, ltype='DASHED')
                self.text(x + 5, low - 1, 'E', 2.4, 'MR', bold=True)
                if k == rows - 1:
                    self.line((gx, low - 1), (gx, low - 12), layer='panel')
                    self.put('sld_ground', gx, low - 12)
            edge = low - 5
            yy = ly - 19 if k < rows - 1 else yy
        left = x - (12 if rows > 1 else 7)
        self.rect(left, edge, x + w + 9 - left, top - 2 - edge, layer='panel', lw=.25, ltype='DASHDOT')
        self.text(left + 2, top - 4.5, name, 3.4, 'TL', bold=True)
        return w

    def rack(self, x, y, units, u=42, name='', width=60, step=4.445):
        """Rack elevation in a 'NTS' view (drawn 1:10). units: [(top U, height U, text[, tone])], counted from 1 at the bottom. x, y = lower left corner."""
        H = u * step
        self.rect(x - 4, y - 4, width + 8, H + 8, layer='mid')
        self.rect(x, y, width, H, layer='mid')
        for i in range(u):
            if i:
                self.line((x, y + i * step), (x + width, y + i * step), layer='thin', color=grey(215), lw=.05, z=-3)
            if (i + 1) % 5 == 0 or i in (0, u - 1):
                self.text(x - 5.2, y + (i + .5) * step, i + 1, 1.8, 'MR')
        for top, hu, s, *tone in units:
            yy = y + (top - hu) * step
            self.rect(x + 1.2, yy + .25, width - 2.4, hu * step - .5, layer='comm', fill=grey(tone[0] if tone else 240))
            for sx in (x + 2.6, x + width - 2.6):
                self.circle(sx, yy + hu * step / 2, .5, layer='thin')
            h = 2.2
            while text_width(s, h) > width - 9 and h > 1.4:
                h -= .05
            self.text(x + width / 2, yy + hu * step / 2, s, h)
        self.text(x + width / 2, y + H + 6, name, 2.8, 'BC', bold=True)

    # fire ---------------------------------------------------------------------------------------------------------
    def route(self, *pts, legend='피난 경로', step=16):
        """Evacuation route: broad green line with arrow heads along the way and at the end."""
        pts = list(pts[0]) if len(pts) == 1 else list(pts)
        self.line(*pts, layer='route', legend=legend, ltype='DASHED')
        P = [self._p(p) for p in pts]

        def run(c, U):
            L = _along(P)[-1]
            n = max(1, round(L / (step * U)))
            for i in range(1, n + 1):
                p, a = at_length(P, L * i / n)
                a = math.radians(a)
                q = lambda u, v: (p[0] + (u * math.cos(a) - v * math.sin(a)) * U, p[1] + (u * math.sin(a) + v * math.cos(a)) * U)       # noqa: E731
                c.poly([q(1.6, 0), q(-1.6, 1.7), q(-.7, 0), q(-1.6, -1.7)], layer='route', lw=.13, fill='#067647')
        self.items.append(run)

    def camera(self, x, y, look, angle=90, reach=10000, tag=None, kind='cam_bullet', tag_at=None):
        """Camera with the floor it really sees: the view ends at the walls drawn so far, doors count as shut. look = N E S W or degrees (0 = east)."""
        a0 = {'E': 0, 'N': 90, 'W': 180, 'S': 270}.get(look, look)
        px, py = self._p((x, y))
        walls = [(q[i - 1], q[i]) for _, q, _ in self._quads(False) for i in range(len(q))]
        o = (px + 60 * math.cos(math.radians(a0)), py + 60 * math.sin(math.radians(a0)))
        fan = [o]
        n = max(8, round(angle / 1.5))
        for i in range(n + 1):
            a = math.radians(a0 - angle / 2 + angle * i / n)
            dx, dy = math.cos(a), math.sin(a)
            best = reach
            for p, q in walls:
                ex, ey = q[0] - p[0], q[1] - p[1]
                k = dx * ey - dy * ex
                if abs(k) > 1e-9:
                    t = ((p[0] - o[0]) * ey - (p[1] - o[1]) * ex) / k
                    s = ((p[0] - o[0]) * dy - (p[1] - o[1]) * dx) / k
                    if 0 < t < best and 0 <= s <= 1:
                        best = t
            fan.append((o[0] + dx * best, o[1] + dy * best))
        off = self._o[-1]
        fan = [(p[0] - off[0], p[1] - off[1]) for p in fan]
        self.fill(fan, color='#ece5f8' if self.sheet.d.plot == 'color' else grey(236), z=-3)
        self.poly(fan, layer='cctv', lw=.09, ltype='DASHED', z=-1)
        self.put(kind, x, y, rot=a0 + 90 if kind == 'cam_bullet' else 0, tag=tag, tag_at=tag_at or {0: 'E', 180: 'W'}.get(a0 % 360, 'N' if a0 % 360 < 180 else 'S'))
        return abs(area(fan)) / 1e6

    # piping -------------------------------------------------------------------------------------------------------
    def pipe(self, *pts, items=(), label=None, arrow=True, layer='pipe', legend=None, label_at=None, ltype=None):
        """Pipe through the points in a 'NTS' view. items = [(position, symbol, tag[, params])]: position is the distance from the start in mm, or 0..1 of the
        length; the line stops at each symbol. label = line number (e.g. '50A-STS-CW-101') on the longest straight piece."""
        pts = [tuple(p) for p in (pts[0] if len(pts) == 1 else pts)]
        L = _along(pts)[-1]
        cuts = []
        for pos, name, tag, *more in items:
            d = pos * L if 0 < pos <= 1 else pos
            p, a = at_length(pts, d)
            params = more[0] if more else {}
            sym = get_symbol(name, params)
            up = a % 180 in (90,)
            rot = a if a not in (180, -180) else 0
            if name in ('gauge', 'valve_relief', 'drain'):
                rot = 0 if not up else 90
            else:
                cuts.append((d + (sym.box[0] if a not in (180, -180) else -sym.box[2]), d + (sym.box[2] if a not in (180, -180) else -sym.box[0])))
            flip = name == 'valve_check' and a in (180, -180)
            self.put(name, *p, rot=rot, mirror=flip, tag=tag, tag_at='E' if up else 'N', h=2, **params)
        at = 0
        for a, b in sorted(cuts) + [(L, L)]:
            if a - at > .05:
                self.line(*piece(pts, at, a), layer=layer, legend=legend, ltype=ltype)
            at = b
        if arrow:
            e, a = at_length(pts, L)
            a = math.radians(a)
            q = lambda u, v: (e[0] + u * math.cos(a) - v * math.sin(a), e[1] + u * math.sin(a) + v * math.cos(a))        # noqa: E731
            self.poly([q(0, 0), q(-3.4, 1.15), q(-3.4, -1.15)], layer=layer, lw=.13, fill=grey(0))
        if label:
            segs = list(zip(pts, pts[1:]))
            a, b = segs[label_at] if label_at is not None else max(segs, key=lambda s: math.hypot(s[1][0] - s[0][0], s[1][1] - s[0][1]))
            up = abs(b[1] - a[1]) > abs(b[0] - a[0])
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            free = [m[1] if up else m[0]]
            lo, hi = sorted((a[1], b[1]) if up else (a[0], b[0]))
            w = text_width(label, 2)
            busy = [(at_length(pts, (c0 + c1) / 2)[0], (c1 - c0) / 2 + 5) for c0, c1 in cuts]
            spots = sorted((lo + w / 2 + 2 + i * (hi - lo - w - 4) / 20 for i in range(21)), key=lambda s: abs(s - free[0])) if hi - lo > w + 4 else free
            on = [(p[1] if up else p[0], r) for p, r in busy if abs((p[0] - a[0]) if up else (p[1] - a[1])) < 1]
            s = next((s for s in spots if all(abs(s - p) > r + w / 2 for p, r in on)), spots[0])
            self.text(a[0] - .9, s, label, 2, 'BC', rot=90) if up else self.text(s, a[1] + .9, label, 2, 'BC')

    def tapping(self, x, y, to, kind, no, panel=False):
        """Instrument bubble at to=(x, y), joined to the pipe or vessel at x, y."""
        dx, dy = unit((x, y), to)
        self.line((x, y), (to[0] - dx * 4.2, to[1] - dy * 4.2), layer='inst')
        self.put('instrument', *to, kind=kind, no=str(no), panel=panel)

    # machined parts -----------------------------------------------------------------------------------------------
    def cross(self, x, y, r, over=2.5):
        """Centre lines of a circle."""
        x, y = self._p((x, y))

        def run(c, U):
            e = r + over * U
            c.line((x - e, y), (x + e, y), layer='center')
            c.line((x, y - e), (x, y + e), layer='center')
        self.items.append(run)

    def axis(self, p1, p2, over=3):
        """Centre line running past both ends."""
        p1, p2 = self._p(p1), self._p(p2)

        def run(c, U):
            u = unit(p1, p2)
            c.line((p1[0] - u[0] * over * U, p1[1] - u[1] * over * U), (p2[0] + u[0] * over * U, p2[1] + u[1] * over * U), layer='center')
        self.items.append(run)

    def hole(self, x, y, d, cbore=None, thread=None, hidden=False):
        """Hole seen from above: d; cbore = counterbore or countersink diameter; thread = nominal diameter of the thread (d is then the core)."""
        self.circle(x, y, d / 2, layer='hidden' if hidden else 'part')
        if cbore:
            self.circle(x, y, cbore / 2, layer='part')
        if thread:
            self.arc(x, y, thread / 2, 15, 285, layer='detail')
        self.cross(x, y, max(d, cbore or 0, thread or 0) / 2)

    COARSE = {3: .5, 4: .7, 5: .8, 6: 1, 8: 1.25, 10: 1.5, 12: 1.75, 14: 2, 16: 2, 18: 2.5, 20: 2.5, 22: 2.5, 24: 3, 27: 3, 30: 3.5, 36: 4}

    def thread(self, p1, p2, d, pitch=None, inside=False):
        """Thread seen from the side along the axis p1 -> p2 (end of the thread at p2): thick major line and thin core for a bolt, the other way round inside a cut hole."""
        core = d - 1.0825 * (pitch or self.COARSE.get(d, d * .12))
        u = unit(p1, p2)
        q = lambda p, r: (p[0] - u[1] * r, p[1] + u[0] * r)       # noqa: E731
        big, small = ('detail', 'part') if inside else ('part', 'detail')
        for s in (-1, 1):
            self.line(q(p1, s * d / 2), q(p2, s * d / 2), layer=big)
            self.line(q(p1, s * core / 2), q(p2, s * core / 2), layer=small)
        self.line(q(p2, d / 2), q(p2, -d / 2), layer='part')

    def bolt_circle(self, x, y, pcd, n, d, start=90, **k):
        """n holes on a pitch circle; returns their centres."""
        self.circle(x, y, pcd / 2, layer='center')
        out = []
        for i in range(n):
            a = math.radians(start + 360 * i / n)
            p = (x + pcd / 2 * math.cos(a), y + pcd / 2 * math.sin(a))
            self.hole(*p, d, **k)
            out.append(p)
        return out

    def section(self, *loops, angle=0, size=1):
        """Section lining (45°) of closed outlines; later loops are holes. Turn neighbouring parts with angle=90."""
        self.fill(*loops, pattern='ANSI31', angle=angle, size=size, layer='hatch')

    def finish(self, x, y, text='Ra 1.6', rot=0, machined=True):
        """Surface texture sign standing on the surface at x, y."""
        x, y = self._p((x, y))

        def run(c, U):
            a = math.radians(rot)
            q = lambda u, v: (x + (u * math.cos(a) - v * math.sin(a)) * U, y + (u * math.sin(a) + v * math.cos(a)) * U)       # noqa: E731
            w = text_width(text, 2.2) + 1.5
            c.line(q(-1.73, 3), q(0, 0), q(3.46, 6), q(3.46 + w, 6), layer='detail')
            if machined:
                c.line(q(-1.73, 3), q(1.73, 3), layer='detail')
            c.text(*q(4, 5.4), text, 2.2, 'TL', rot=rot)
        self.items.append(run)

    GDT = {'위치도': 'position', '동심도': 'concentricity', '대칭도': 'symmetry', '평행도': 'parallelism', '직각도': 'perpendicularity', '경사도': 'angularity', '원통도': 'cylindricity',
           '평면도': 'flatness', '진원도': 'circularity', '진직도': 'straightness', '흔들림': 'circularrunout', '온흔들림': 'totalrunout'}

    def gdt(self, x, y, kind, tol, datums='', to=(10, 10), dia=False):
        """Geometric tolerance frame on a leader to x, y: gdt(x, y, '위치도', 0.1, 'AB', dia=True)."""
        x, y = self._p((x, y))

        def run(c, U):
            ex, ey = x + to[0] * U, y + to[1] * U
            sg = 1 if to[0] >= 0 else -1
            w = 6 + text_width(('Ø' if dia else '') + f'{tol:g}', 2.5) + 2 + 4.6 * len(datums)
            left = ex + 3 * U if sg > 0 else ex - (3 + w) * U
            c.items.append(dict(k='leader', layer='dim', z=1, pts=[(x, y), (ex, ey), (ex + sg * 3 * U, ey)], dot=False, U=U, ghost=False))
            box = rect(left, ey - 2.5 * U, w * U, 5 * U)

            def draw(E, U, at):
                E('tolerance', at=at(left, ey), symbol=self.GDT.get(kind, kind), tol1=('%%c' if dia else '') + f'{tol:g}', datums=list(datums))
            c.items.append(dict(k='mask', layer='dim', z=0, pts=box, ghost=False))
            c.raw(draw, z=1, layer='dim')
        self.items.append(run)

    def datum(self, x, y, name='A', to='S', off=7):
        """Datum letter in a box, its triangle sitting on the surface at x, y."""
        x, y = self._p((x, y))

        def run(c, U):
            vx, vy = COMPASS[to]
            b = (x + vx * off * U, y + vy * off * U)
            c.poly([(x + vy * 1.5 * U, y + vx * 1.5 * U), (x - vy * 1.5 * U, y - vx * 1.5 * U), (x + vx * 2.6 * U, y + vy * 2.6 * U)], layer='detail', fill=grey(0))
            c.line((x, y), b, layer='detail')
            c.rect(b[0] - 2.3 * U + vx * 2.3 * U, b[1] - 2.3 * U + vy * 2.3 * U, 4.6 * U, 4.6 * U, layer='detail')
            c.text(b[0] + vx * 2.3 * U, b[1] + vy * 2.3 * U, name, 2.6, bold=True)
        self.items.append(run)

    # cutting ------------------------------------------------------------------------------------------------------
    def nest(self, parts, sheet, gap=5, margin=10):
        """Lays parts out for cutting at 1:1. parts: [(name, outline, count, holes, texts)] with points in mm (a third value bulges into an arc), holes = more outlines
        or (x, y, d) circles, texts = [(x, y, text, height)] to engrave. sheet = (width, height). Returns facts: sheets, cut length, use of material.
        shortcut: rows by height, no turning or nesting inside; turn long parts yourself or use the workshop's nesting for big runs."""
        W, H = sheet
        jobs = []
        for name, outer, count, *more in parts:
            jobs += [(name, outer, *(list(more) + [(), ()])[:2])] * count
        size = lambda j: bounds(flat(j[1]))                       # noqa: E731
        jobs.sort(key=lambda j: -(size(j)[3] - size(j)[1]))
        sheets = 1
        x, y, row, ox = margin, margin, 0, 0
        cut = used = pierce = 0
        placed = []
        self.rect(0, 0, W, H, layer='zone')
        for name, outer, holes, texts in jobs:
            b = size((name, outer))
            w, h = b[2] - b[0], b[3] - b[1]
            if w > W - 2 * margin or h > H - 2 * margin:
                raise ValueError(f"부품 '{name}' {w:g}×{h:g}가 원판 {W:g}×{H:g}(여백 {margin:g})보다 큽니다.")
            if x + w > W - margin + 1e-6:
                x, y, row = margin, y + row + gap, 0
            if y + h > H - margin + 1e-6:
                sheets += 1
                ox += W + 100
                x, y, row = margin, margin, 0
                self.rect(ox, 0, W, H, layer='zone')
            with self.shift(ox + x - b[0], y - b[1]):
                self.poly(outer, layer='CUT')
                cut += perimeter(outer)
                pierce += 1
                used += abs(area(outer))
                for q in holes:
                    pierce += 1
                    if len(q) == 3 and not isinstance(q[0], (tuple, list)):
                        self.circle(q[0], q[1], q[2] / 2, layer='CUT')
                        cut += math.pi * q[2]
                        used -= math.pi * q[2] ** 2 / 4
                    else:
                        self.poly(q, layer='CUT')
                        cut += perimeter(q)
                        used -= abs(area(q))
                for tx, ty, s, th in texts:
                    self.text(tx, ty, s, th, real=True, layer='ENGRAVE')
            placed.append((name, ox + x, y, w, h))
            x, row = x + w + gap, max(row, h)
        return dict(sheets=sheets, cut_m=cut / 1000, pierces=pierce, use=used / (W * H * sheets), placed=placed)
