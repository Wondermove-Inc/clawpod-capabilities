"""Finds free places for room names, door numbers, balloons and tags, so that they keep off furniture, door swings and each other."""
import math

from canvas import arc_pts, bounds, paths, place, points, text_box, text_width


def order(n):
    """Late items run in this order: 0 plain, 1 door and symbol tags, 2 balloons, 3 room names."""
    def deco(fn):
        fn.order = n
        return fn
    return deco


def overlap(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def around(x, y, w, h):
    return (x - w / 2, y - h / 2, x + w / 2, y + h / 2)


class Busy:
    """What a label must not cover: things [boxes], and thin lines a label may hide with a blank background."""

    def __init__(self, view, U):
        self.things, self.walls, self.lines = [], [], []
        for d in view.items:
            if callable(d) or d['ghost'] or d['layer'] in ('zone', 'center', 'fill') or (d.get('lw') or 1) < .1:
                continue
            q = {**d, 'sx': d['sx'] * U, 'sy': d['sy'] * U} if d.get('pscale') else {**d, 'h': d['ph'] * U} if 'ph' in d else d
            if d['k'] == 'insert' and 'leaf' in d:
                for x, a0, a1 in swings(d):
                    self.things.append(bounds([place(p, *d['at'], d['rot'], d['sx'], d['sy']) for p in [(x, 0), *arc_pts(x, 0, d['leaf'], a0, a1, 6)]]))
            elif d['k'] == 'insert' or d['k'] in ('text', 'circle', 'ellipse', 'image') or d['k'] == 'poly' and d['closed'] and d['layer'] not in ('property', 'road'):
                self.things.append(bounds(points(q)))
            elif d['k'] in ('poly', 'arc', 'spline'):
                g = 2 * U if d['layer'] == 'route' else .3 * U
                for ps, _ in paths(q):
                    self.things += [(b[0] - g, b[1] - g, b[2] + g, b[3] + g) for b in (bounds(ps[i:i + 2]) for i in range(len(ps) - 1)) if min(b[2] - b[0], b[3] - b[1]) < 4 * U]
        self.things += view.keep_off
        for _, p, g in view._quads():
            b = bounds(p)
            if not g and min(b[2] - b[0], b[3] - b[1]) < 700:
                self.walls.append(b)
        for axis, vals in view._gridlines:
            self.lines += [(p - .3 * U, -1e9, p + .3 * U, 1e9) if axis == 'x' else (-1e9, p - .3 * U, 1e9, p + .3 * U) for p in vals]

    def hit(self, box, walls=True):
        return sum(overlap(box, b) for b in self.things) + (sum(overlap(box, b) for b in self.walls) if walls else 0)

    def crossed(self, box):
        return any(overlap(box, b) for b in self.lines)

    def add(self, box):
        self.things.append(box)

    def add_items(self, items):
        for d in items:
            if d['k'] == 'text':
                self.add(bounds(text_box(d)))
            elif d['k'] == 'dim':
                self.add(bounds(text_box(d['label'])))
            elif d['k'] == 'poly' and d['layer'] in ('wire', 'cable', 'cctv'):
                for ps, _ in paths(d):
                    for p, q in zip(ps, ps[1:]):                 # slanted pieces are cut up, so that their boxes stay narrow
                        n = 1 if min(abs(p[0] - q[0]), abs(p[1] - q[1])) < 1 else 12
                        self.things += [bounds([(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in (k, k + 1)] + [(p[0] + (q[0] - p[0]) * k / n + 1, p[1] + (q[1] - p[1]) * k / n + 1)]) for k in range(n)]

    def best(self, boxes):
        """Index of the first free box off the grid lines, else on one, else of the least covered; and whether it is free."""
        hits = [self.hit(b) for b in boxes]
        free = [i for i, h in enumerate(hits) if not h]
        return next((i for i in free if not self.crossed(boxes[i])), free[0] if free else hits.index(min(hits))), bool(free)


def swings(d):
    """(hinge x, from, to degrees) of the leaves of a door block in its own coordinates."""
    x0, x1 = d['sym'].box[0], d['sym'].box[2]
    return [(x0, 0, 90)] + ([(x1, 90, 180)] if d['leaf'] < (x1 - x0) * .6 else [])


def centre(poly):
    """Centre of gravity."""
    a = x = y = 0
    ox, oy = poly[0][:2]
    for p, q in zip(poly, [*poly[1:], poly[0]]):
        k = (p[0] - ox) * (q[1] - oy) - (q[0] - ox) * (p[1] - oy)
        a, x, y = a + k, x + (p[0] + q[0] - 2 * ox) * k, y + (p[1] + q[1] - 2 * oy) * k
    return (ox + x / 3 / a, oy + y / 3 / a) if a else (ox, oy)


def room_label(c, U, busy, room, lines, inside, at):
    """Writes the lines (text, height, bold) into the room: full size in a free place, smaller, on one line, smallest. True when it stays clear."""
    x0, y0, x1, y1 = room.box
    cx, cy = at
    one = [(' '.join(t for t, _, _ in lines[-2:] if t), lines[-2][1] * .8 if len(lines) > 1 else lines[0][1], True)]
    shapes = [[(t, h * k, b) for t, h, b in lines] for k in (1, .85, .72)]
    shapes.insert(2, one)
    shapes.append([(one[0][0], one[0][1] * .8, True)])
    fallback = None
    near = 28 * U                                                # first close to the wanted place, smaller if need be; only then further away
    for shape, reach in [(q, near) for q in shapes] + [(q, 1e18) for q in shapes]:
        w = max(text_width(t, h, b) for t, h, b in shape) * U + U
        H = sum(h * 1.6 for _, h, _ in shape) * U
        n = 28
        spots = [(cx, cy)] + [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * j / n) for i in range(n + 1) for j in range(n + 1)]
        spots += [(cx + near * i / 7, cy + near * j / 7) for i in range(-7, 8) for j in range(-7, 8)]
        spots = sorted((p for p in spots if math.dist(p, (cx, cy)) <= reach), key=lambda p: math.dist(p, (cx, cy)))
        for crossed in (False, True):                            # a grid line behind the name is the second choice
            for p in spots:
                b = around(*p, w, H)
                if (busy.crossed(b) and not crossed) or not all(inside(q, room.poly) for q in ((b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3]))):
                    continue
                h = busy.hit(b)
                if not h:
                    return write_label(c, U, busy, p, b, shape, crossed) or True
                if fallback is None or h < fallback[0]:
                    fallback = (h, p, b, shape)
    if fallback:
        write_label(c, U, busy, *fallback[1:], True)
    else:
        shape = shapes[-1]
        write_label(c, U, busy, (cx, cy), around(cx, cy, U, U), shape, True)
    return False


def write_label(c, U, busy, p, box, shape, mask):
    busy.add(box)
    y = box[3]
    for t, h, b in shape:
        c.text(p[0], y - h * .8 * U if len(shape) > 1 else p[1], t, h, bold=b, mask=mask)
        y -= h * 1.6 * U
