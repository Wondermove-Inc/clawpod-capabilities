"""Geometry helpers and the Canvas: records lines, texts, fills and symbols, later written by the engine.

Model coordinates are millimetres, x to the right, y up. `h` of a text and every size called "paper"
is millimetres on the printed sheet, so it stays readable at any scale.
"""
import math
import re

# advance widths of Noto Sans CJK KR for ASCII 32..126 (맑은 고딕 is within 3 %), 1/1000 em
_ADV = [224, 323, 474, 555, 555, 921, 680, 278, 338, 338, 467, 555, 278, 347, 278, 392, 555, 555, 555, 555, 555, 555, 555, 555, 555, 555,
        278, 278, 555, 555, 555, 474, 946, 608, 657, 638, 688, 589, 552, 689, 728, 293, 535, 646, 543, 812, 723, 742, 633, 742, 635, 596,
        599, 721, 575, 878, 573, 531, 603, 338, 392, 338, 555, 559, 606, 563, 618, 510, 620, 554, 325, 564, 607, 275, 275, 552, 284, 926,
        610, 606, 620, 620, 388, 468, 377, 607, 521, 802, 498, 521, 475, 338, 270, 338, 555]
_WIDE = {'²': 411, '°': 370, '·': 561, 'Ø': 742, 'µ': 628, 'φ': 760}
CAP = 733          # cap height; CAD text height is the cap height
LINE = 5 / 3       # line pitch in text heights


def text_width(s, h=1.0, bold=False):
    w = 0
    for ch in s:
        o = ord(ch)
        w += _ADV[o - 32] if 32 <= o < 127 else _WIDE.get(ch) or (920 if 0xAC00 <= o < 0xD7A4 else 1000)
    return w / CAP * h * (1.05 if bold else 1)


def wrap(s, h, width, bold=False):
    """Break at spaces to fit the width; a single word longer than the width breaks inside."""
    out = []
    for para in str(s).split('\n'):
        line = ''
        for word in para.split(' '):
            t = f'{line} {word}' if line else word
            if text_width(t, h, bold) <= width:
                line = t
                continue
            if line:
                out.append(line)
            while text_width(word, h, bold) > width and len(word) > 1:
                n = len(word)
                while n > 1 and text_width(word[:n], h, bold) > width:
                    n -= 1
                out.append(word[:n])
                word = word[n:]
            line = word
        out.append(line)
    return out


def fit(s, h, width, lines=1, bold=False, least=0.62):
    """(wrapped text, height): shrink a little, wrap when allowed, shrink again."""
    s = str(s)
    size, low = h, min(h, max(h * least, 1.9))
    while size >= low:
        w = wrap(s, size, width, bold) if lines > 1 else s.split('\n')
        if len(w) <= lines and max(text_width(t, size, bold) for t in w) <= width:
            return '\n'.join(w), size
        size -= h * .04
    return '\n'.join(wrap(s, low, width, bold)), low


COMPASS = {'E': (1, 0), 'N': (0, 1), 'W': (-1, 0), 'S': (0, -1)}
FACE = {'S': 0, 'E': 90, 'N': 180, 'W': 270}      # a symbol is drawn facing south (its back at the top)


def unit(a, b):
    d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
    return (b[0] - a[0]) / d, (b[1] - a[1]) / d


def area(poly):
    """Signed area of a polygon (points may carry a bulge as third value: arcs count exactly)."""
    s = 0
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        s += p[0] * q[1] - q[0] * p[1]
        b = p[2] if len(p) > 2 else 0
        if b:
            t = 4 * math.atan(b)
            c = math.hypot(q[0] - p[0], q[1] - p[1])
            r = c / 2 / math.sin(t / 2)
            s += r * r * (t - math.sin(t))
    return s / 2


def perimeter(poly, closed=True):
    s = 0
    for i, p in enumerate(poly[:None if closed else -1]):
        q = poly[(i + 1) % len(poly)]
        c = math.hypot(q[0] - p[0], q[1] - p[1])
        b = p[2] if len(p) > 2 else 0
        s += c if not b else abs(c / 2 / math.sin(2 * math.atan(b)) * 4 * math.atan(b))
    return s


def flat(poly, closed=True, step=10):
    """Polyline with bulges -> plain points."""
    out = []
    n = len(poly)
    for i, p in enumerate(poly):
        out.append((p[0], p[1]))
        b = p[2] if len(p) > 2 else 0
        if b and (closed or i < n - 1):
            q = poly[(i + 1) % n]
            t = 4 * math.atan(b)
            dx, dy = q[0] - p[0], q[1] - p[1]
            k = (1 / b - b) / 4
            cx, cy = (p[0] + q[0]) / 2 - dy * k, (p[1] + q[1]) / 2 + dx * k
            a0, r = math.atan2(p[1] - cy, p[0] - cx), math.hypot(p[0] - cx, p[1] - cy)
            m = max(2, int(abs(math.degrees(t)) / step))
            out += [(cx + r * math.cos(a0 + t * j / m), cy + r * math.sin(a0 + t * j / m)) for j in range(1, m)]
    return out


def inside(p, poly):
    x, y = p
    c = False
    for i, a in enumerate(poly):
        b = poly[i - 1]
        if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]:
            c = not c
    return c


def bounds(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def rect(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def circle(cx, cy, r):
    return [(cx - r, cy, 1), (cx + r, cy, 1)]


def round_rect(x, y, w, h, r):
    k = math.tan(math.pi / 8)
    r = min(r, w / 2, h / 2)
    return [(x + r, y), (x + w - r, y, k), (x + w, y + r), (x + w, y + h - r, k), (x + w - r, y + h), (x + r, y + h, k),
            (x, y + h - r), (x, y + r, k)]


def arc_pts(cx, cy, r, a0, a1, n=24):
    a1 = a1 if a1 > a0 else a1 + 360
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def place(p, x, y, rot=0, sx=1, sy=1):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    u, v = p[0] * sx, p[1] * sy
    return x + c * u - s * v, y + s * u + c * v


def rgb(c):
    """'#d92b20' or 'r,g,b' or a colour number -> what the engine takes."""
    if c is None:
        return None
    c = str(c)
    return ','.join(str(int(c[i:i + 2], 16)) for i in (1, 3, 5)) if re.fullmatch(r'#[0-9a-fA-F]{6}', c) else c


def grey(v):
    return f'{v},{v},{v}'


class Canvas:
    """Everything drawn is a dict in self.items; callables in self.items are called with U (model mm per paper mm) at the end."""
    layer = 'thin'

    def __init__(self):
        self.items = []
        self._o = [(0, 0)]
        self._ghost = False

    # placing ------------------------------------------------------------------------------------------------------
    def shift(self, dx, dy):
        """with v.shift(5000, 0): … — draw with a moved origin (a second projection, a repeated unit)."""
        canvas = self

        class Shift:
            def __enter__(self):
                a, b = canvas._o[-1]
                canvas._o.append((a + dx, b + dy))
                return canvas

            def __exit__(self, *e):
                canvas._o.pop()
        return Shift()

    def ghost(self):
        """with v.ghost(): … — draw as a pale base (the architecture under a wiring or fire plan)."""
        canvas = self

        class Ghost:
            def __enter__(self):
                self.was, canvas._ghost = canvas._ghost, True
                return canvas

            def __exit__(self, *e):
                canvas._ghost = self.was
        return Ghost()

    def _p(self, p):
        ox, oy = self._o[-1]
        return (p[0] + ox, p[1] + oy, *p[2:])

    def add(self, k, layer=None, z=0, **d):
        d.update(k=k, layer=layer or self.layer, z=z, ghost=self._ghost)
        if d.get('color'):
            d['color'] = rgb(d['color'])
        self.items.append(d)
        return d

    def late(self, fn):
        """fn(canvas, U) draws things whose size depends on the scale; U = model mm per paper mm."""
        ghost, o = self._ghost, self._o[-1]

        def run(c, U):
            was, c._ghost = c._ghost, ghost
            c._o.append(o)
            fn(c, U)
            c._o.pop()
            c._ghost = was
        self.items.append(run)

    # shapes -------------------------------------------------------------------------------------------------------
    def line(self, *pts, layer=None, closed=False, color=None, lw=None, ltype=None, fill=None, legend=None, z=0, lts=None):
        """line((0,0),(100,0),(100,50)); a point (x, y, bulge) starts an arc. lw in mm, ltype CENTER HIDDEN PHANTOM DASHDOT DOT, lts = pattern size.
        fill = '#rrggbb', 'r,g,b' or True (the layer's colour)."""
        pts = [self._p(p) for p in (pts[0] if len(pts) == 1 else pts)]
        if fill:
            self.add('fill', layer, z - 2, loops=[pts], color=None if fill is True else fill, pattern='SOLID')
        return self.add('poly', layer, z, pts=pts, closed=closed, color=color, lw=lw, ltype=ltype, legend=legend, lts=lts)

    def poly(self, pts, closed=True, **k):
        return self.line(list(pts), closed=closed, **k)

    def rect(self, x, y, w, h, r=0, **k):
        return self.poly(round_rect(x, y, w, h, r) if r else rect(x, y, w, h), **k)

    def circle(self, x, y, r, layer=None, color=None, lw=None, ltype=None, fill=None, z=0):
        x, y = self._p((x, y))
        if fill:
            self.add('fill', layer, z - 2, loops=[circle(x, y, r)], color=None if fill is True else fill, pattern='SOLID')
        return self.add('circle', layer, z, c=(x, y), r=r, color=color, lw=lw, ltype=ltype)

    def arc(self, x, y, r, a0, a1, layer=None, color=None, lw=None, ltype=None, z=0):
        """Counter-clockwise from a0 to a1, degrees."""
        return self.add('arc', layer, z, c=self._p((x, y)), r=r, a=(a0, a1), color=color, lw=lw, ltype=ltype)

    def ellipse(self, x, y, rx, ry, layer=None, **k):
        return self.add('ellipse', layer, c=self._p((x, y)), rx=rx, ry=ry, **k)

    def curve(self, *pts, layer=None, closed=False, **k):
        """Smooth curve through the points."""
        return self.add('spline', layer, pts=[self._p(p) for p in (pts[0] if len(pts) == 1 else pts)], closed=closed, **k)

    def fill(self, *loops, color=None, pattern='SOLID', size=1.0, angle=0, layer='fill', z=-2):
        """Area fill; further loops are holes. pattern ANSI31 (section), AR-CONC, AR-SAND, EARTH, GRASS, BRICK, DOTS …; size relative to the usual paper size."""
        color = color or (grey(215) if pattern == 'SOLID' else None)
        return self.add('fill', layer, z, loops=[[self._p(p) for p in loop] for loop in loops], color=color, pattern=pattern, size=size, angle=angle)

    def mask(self, pts, z=1):
        """Hides what lies below (under a label, a crossing)."""
        return self.add('mask', None, z, pts=[self._p(p) for p in pts])

    def text(self, x, y, s, h=2.5, a='MC', rot=0, bold=False, layer='text', color=None, mask=False, real=False, z=2, width=None):
        """a = anchor: T/M/B + L/C/R. h in paper mm (real=True: model mm). mask=True blanks the background. width wraps (same unit as h)."""
        if width:
            s = '\n'.join(wrap(s, h, width, bold))
        x, y = self._p((x, y))
        return self.add('text', layer, z, x=x, y=y, s=str(s), **{'h' if real else 'ph': h}, a=a, rot=rot, bold=bold, color=color, mask=mask)

    def image(self, path, x, y, w, layer=None):
        """PNG/JPG with its lower left corner at x, y. The drawing links to the file: deliver both."""
        return self.add('image', layer, -3, path=str(path), at=self._p((x, y)), w=w)

    def raw(self, fn, z=0, layer=None):
        """Any engine command: v.raw(lambda E, U, at: E('helix', center=at(0, 0), …)); at() maps view coordinates to the model."""
        return self.add('raw', layer, z, fn=fn)


# --- facts about recorded items ---------------------------------------------------------------------------------
_SHIFT = {'L': 0, 'C': -.5, 'R': -1}


def text_box(d, grow=0.0):
    """Corner points of a text item."""
    lines = d['s'].split('\n')
    h = d['h']
    w = max(text_width(t, h, d.get('bold')) for t in lines)
    H = h + (len(lines) - 1) * h * LINE
    x0 = w * _SHIFT[d['a'][1]] - grow
    y0 = {'T': -H, 'M': -H / 2, 'B': 0}[d['a'][0]] - grow
    return [place(p, d['x'], d['y'], d.get('rot', 0)) for p in rect(x0, y0, w + 2 * grow, H + 2 * grow)]


def paths(d):
    """[(points, closed)] of an item, arcs flattened; texts and masks give nothing."""
    k = d['k']
    if k == 'poly':
        return [(flat(d['pts'], d['closed']), d['closed'])]
    if k == 'circle':
        return [(arc_pts(*d['c'], d['r'], 0, 360)[:-1], True)]
    if k == 'arc':
        return [(arc_pts(*d['c'], d['r'], *d['a'], 12), False)]
    if k == 'ellipse':
        return [([(d['c'][0] + d['rx'] * math.cos(t / 12 * math.pi), d['c'][1] + d['ry'] * math.sin(t / 12 * math.pi)) for t in range(24)], True)]
    if k == 'spline':
        return [(d['pts'], d['closed'])]
    if k == 'insert':
        return [([place(p, *d['at'], d['rot'], d['sx'], d['sy']) for p in pts], c) for q in d['sym'].flat_items for pts, c in paths(q)]
    if k == 'dim':
        return [(p, False) for p in d['segs']]
    return []


def points(d):
    """All points that matter for the extents of an item."""
    k = d['k']
    if k == 'text':
        return text_box(d)
    if k == 'fill':
        return [p for loop in d['loops'] for p in flat(loop)]
    if k == 'mask':
        return d['pts']
    if k == 'under':
        return [d['box'][:2], d['box'][2:]]
    if k == 'image':
        return [d['at'], (d['at'][0] + d['w'], d['at'][1] + d['w'] * .6)]
    if k == 'insert':
        x0, y0, x1, y1 = d['sym'].box
        return [place(p, *d['at'], d['rot'], d['sx'], d['sy']) for p in rect(x0, y0, x1 - x0, y1 - y0)]
    pts = [p for ps, _ in paths(d) for p in ps]
    if k == 'dim':
        pts += text_box(d['label'])
    return pts
