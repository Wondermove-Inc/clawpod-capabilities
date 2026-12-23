#!/usr/bin/env python3
"""CADCraft drawing kit: Drawing -> sheet() -> view() -> draw in millimetres -> save(). Guide: references/kit.md

    python3 cadkit.py cmd leader          one engine command and its parameters
    python3 cadkit.py open out/x.dwg      the drawing in the CADCraft window on the desktop
    python3 cadkit.py symbols out/        every symbol of the kit on sheets (PDF, PNG)
"""
import datetime
import itertools
import math
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arch import Arch                                                                                    # noqa: E402
from canvas import (CAP, COMPASS, FACE, LINE, Canvas, arc_pts, area, bounds, circle, fit, flat, grey, inside, paths, perimeter,  # noqa: E402,F401
                    place, points, rect, rgb, round_rect, text_box, text_width, unit, wrap)
from checks import advice                                                                                # noqa: E402
from engine import CadError, Engine, describe, join_pdf, show, to_png                                          # noqa: E402,F401
from fields import Fields                                                                                # noqa: E402
from labels import Busy, around, order                                                                  # noqa: E402
from symbols import SYMBOLS, get_symbol                                                                  # noqa: E402

PAPER = {'A4': (297, 210), 'A3': (420, 297), 'A2': (594, 420), 'A1': (841, 594), 'A0': (1189, 841)}
SIZE = {'A4': 1.0, 'A3': 1.0, 'A2': 1.2, 'A1': 1.4, 'A0': 1.6}            # every annotation and the title block grow with the sheet
SCALES = [1, 2, 5, 10, 20, 25, 30, 40, 50, 60, 100, 150, 200, 250, 300, 400, 500, 600, 1000, 1200, 1500, 2000, 2500, 3000, 5000, 10000]
SCALES_MECH = [.1, .2, .5, 1, 2, 5, 10, 20, 50, 100, 200]
ZOOM = [1.5, 1.4, 1.3, 1.2, 1.1, 1, .9, .8, .7, .6]                       # how far an NTS diagram grows or shrinks to use its place

# key: (layer in the file, screen colour, colour on a colour plot, line weight mm, line type, what it holds)
LAYERS = {
    'frame': ('G-TTLB', 7, None, .5, None, '도곽·표제란'), 'text': ('G-ANNO-TEXT', 7, None, .18, None, '문자'),
    'dim': ('G-ANNO-DIMS', 1, '90,90,90', .13, None, '치수'), 'fill': ('G-PATT', 8, None, .05, None, '채움·해치'),
    'thin': ('G-LINE-THIN', 8, None, .13, None, '가는 선'), 'mid': ('G-LINE-MIDL', 7, None, .25, None, '중간 선'),
    'thick': ('G-LINE-THCK', 7, None, .5, None, '굵은 선'), 'hidden': ('G-LINE-HIDN', 2, None, .18, 'HIDDEN', '숨은선'),
    'center': ('G-LINE-CNTR', 1, '90,90,90', .13, 'CENTER', '중심선'), 'base': ('X-BASE', '165,165,165', '175,175,175', .1, None, '바탕 도면(흐리게)'),
    'wall': ('A-WALL', 7, None, .5, None, '벽·기둥 단면'), 'partition': ('A-WALL-PRTN', 7, None, .35, None, '경량 칸막이'),
    'door': ('A-DOOR', 3, None, .18, None, '문'), 'glass': ('A-GLAZ', 4, None, .18, None, '창·유리'),
    'grid': ('A-GRID', 1, '150,90,60', .13, 'CENTER', '통심선'), 'floor': ('A-FLOR', 9, None, .15, None, '바닥선·계단'),
    'furn': ('A-FURN', '110,110,110', '100,100,100', .15, None, '가구'), 'equip': ('A-EQPM', 6, None, .18, None, '장비'),
    'sanitary': ('P-FIXT', '100,100,100', '100,100,100', .15, None, '위생기구'), 'above': ('A-CLNG', 2, None, .13, 'HIDDEN', '상부·천장선'),
    'zone': ('A-AREA', 2, None, .25, 'PHANTOM', '구역선'),
    'power': ('E-POWR', 2, '#c2410c', .25, None, '전기 기구'), 'light': ('E-LITE', 2, '#a16207', .25, None, '조명'),
    'wire': ('E-WIRE', 5, '#c2410c', .18, None, '배선'), 'panel': ('E-PANL', 2, '#c2410c', .35, None, '분전반·결선'),
    'comm': ('T-COMM', 4, '#0b5cad', .25, None, '통신 기구'), 'cable': ('T-CABL', 5, '#0b5cad', .2, None, '통신 배선'),
    'cctv': ('T-CCTV', 6, '#7c3aed', .25, None, 'CCTV'),
    'fire': ('F-PROT', 1, '#c81e1e', .25, None, '소화·경보'), 'exit': ('F-EXIT', 3, '#067647', .25, None, '피난 유도'),
    'route': ('F-ROUT', 3, '#067647', .7, None, '피난 경로'),
    'pipe': ('P-PIPE', 5, None, .5, None, '배관'), 'pipe2': ('P-PIPE-AUXL', 5, None, .25, None, '보조 배관'), 'valve': ('P-VALV', 3, None, .25, None, '밸브'),
    'vessel': ('P-EQPM', 6, None, .4, None, '기기'), 'inst': ('I-INST', 4, None, .2, None, '계기'), 'signal': ('I-SIGN', 2, None, .13, 'HIDDEN', '신호선'),
    'part': ('M-PART', 7, None, .5, None, '외형선'), 'detail': ('M-DETL', 7, None, .18, None, '가는 실선'), 'hatch': ('M-SECT', 8, None, .13, None, '단면 해치'),
    'property': ('C-PROP', 1, '#b91c1c', .5, 'PHANTOM', '대지경계선'), 'building': ('C-BLDG', 7, None, .6, None, '건물'),
    'road': ('C-ROAD', 8, None, .2, None, '도로·포장'), 'parking': ('C-PKNG', 4, None, .2, None, '주차'),
    'plant': ('L-PLNT', '120,150,120', '#4d7c4d', .13, None, '조경'),
    'CUT': ('CUT', 1, None, .25, None, '절단'), 'ENGRAVE': ('ENGRAVE', 5, None, .18, None, '각인'), 'BEND': ('BEND', 3, None, .18, 'HIDDEN', '접힘'),
    'viewport': ('VIEWPORT', 8, None, .1, None, '뷰포트(출력 안 함)'),
}

# the only line weights DWG and DXF know
WEIGHTS = (0, .05, .09, .13, .15, .18, .2, .25, .3, .35, .4, .5, .53, .6, .7, .8, .9, 1, 1.06, 1.2, 1.4, 1.58, 2, 2.11)


def weight(w):
    return min(WEIGHTS, key=lambda x: abs(x - w))


def scale_text(s, field='arch'):
    if s is None:
        return 'NONE'
    if s < 1:
        return f'{1 / s:g}:1'
    return f'1:{s:g}' if field == 'mech' else f'1/{s:g}'


def resolve(items, U, **more):
    """Scale-dependent items worked out for U model mm per paper mm."""
    out = []
    for d in items:
        if callable(d):
            c = Canvas()
            c.__dict__.update(more)
            d(c, U)
            out += resolve(c.items, U, **more)
        elif 'ph' in d:
            out.append({**d, 'h': d['ph'] * U})
        elif d.get('pscale'):
            out.append({**d, 'sx': d['sx'] * U, 'sy': d['sy'] * U})
        else:
            out.append(d)
    return out


class View(Arch, Fields, Canvas):
    """One drawing at one scale. Coordinates in mm; scale=None picks the largest standard scale that fits, scale='NTS' draws in paper mm."""

    def __init__(self, sheet, title='', scale=None, box=None, below=False, north=None, scalebar=False, number=None):
        super().__init__()
        self.sheet, self.title, self.cell, self.below, self.north, self.scalebar, self.number = sheet, title, box, below, north, scalebar, number
        self.nts = scale == 'NTS'
        self.want = 1 if self.nts else scale
        self.scale = None
        self.levels = {}
        self.rooms, self.used, self.bays, self._done, self.crowd = [], {}, [], {}, {}
        self.homes, self.choices, self.keep_off = [], [], []
        self.init_arch()

    @property
    def field(self):
        return self.sheet.d.field

    # extents of what is really drawn, without texts and dimensions
    @property
    def ext(self):
        solid = [d for d in self.items if not callable(d) and d['k'] not in ('text', 'mask', 'raw') and d['layer'] not in ('grid', 'center') and not d.get('pscale')]
        solid += self.arch_items()
        pts = [p for d in solid for p in points(d)] + [p for d in self.items for p in getattr(d, 'reach', ())]
        return bounds(pts) if pts else (0, 0, 1, 1)

    def resolved(self, U):
        """All items worked out for U; fixed things first, then the labels look for free places."""
        if U in self._done:
            return self._done[U]
        self._sides, self.crowded, self.busy = {}, [], Busy(self, U)
        out = resolve(self.arch_items() + [d for d in self.items if not callable(d)], U)
        for fn in sorted((d for d in self.items if callable(d)), key=lambda f: getattr(f, 'order', 0)):
            got = resolve([fn], U)
            if not getattr(fn, 'order', 0):
                self.busy.add_items(got)
            out += got
        self._done[U], self.crowd[U] = out, self.crowded
        return out

    def put(self, name, x, y, face='S', rot=None, tag=None, tag_at='N', layer=None, mirror=False, size=1, h=2.2, **params):
        """A symbol as a block. face = where its front looks (N E S W); wall things sit with their back's middle at x, y.
        tag = label beside it (at tag_at = N E S W, or the next free side). params: the symbol's own sizes. Names: references/symbols.md, previews/symbols-*.jpg"""
        sym = get_symbol(name, params)
        rot = FACE[face] if rot is None else rot
        d = self.add('insert', layer or sym.layer, sym=sym, at=self._p((x, y)), rot=rot, sx=-size if mirror else size, sy=size, pscale=sym.paper, name=name)
        self.used.setdefault(sym.label, [sym, 0, layer or sym.layer])[1] += 1
        if sym.marks:                                            # letters stay upright
            ghost = self._ghost

            def letters(c, U):
                k = size * (U if sym.paper else 1)
                for mx, my, s, mh in sym.marks:
                    p = place((mx, my), *d['at'], rot, -k if mirror else k, k)
                    c.items.append(dict(k='text', layer=layer or sym.layer, z=1, x=p[0], y=p[1], s=s, h=mh * k, a='MC', rot=0, bold=False, color=None, mask=False, ghost=ghost))
            self.items.append(letters)
        if tag is not None:
            self._beside(d, str(tag), h, tag_at)
        return d

    def _beside(self, d, s, h, side):
        @order(1)
        def run(c, U):
            q = {**d, 'sx': d['sx'] * U, 'sy': d['sy'] * U} if d['pscale'] else d
            if any(n == s and (w is d or not isinstance(w, dict) and math.dist(w, d['at']) < 6 * U) for w, n in self.homes):
                return                                           # the home run beside it already says so
            bx = bounds(points(q))
            w, H = text_width(s, h) * U, h * U
            spots = []
            for t in [side] + [t for t in 'NSEW' if t != side]:
                dx, dy = COMPASS[t]
                spots.append(((bx[0] + bx[2]) / 2 if not dx else bx[0 if dx < 0 else 2] + dx * (U + w / 2), (bx[1] + bx[3]) / 2 if not dy else bx[1 if dy < 0 else 3] + dy * (U + H / 2)))
            boxes = [around(*p, w, H) for p in spots]
            i, _ = self.busy.best(boxes)
            self.busy.add(boxes[i])
            c.text(*spots[i], s, h, layer='base' if d['ghost'] else 'text')
        self.items.append(run)

    def equip(self, name, x, y, w=900, d=600, face='S', no=None, size=True, round=False, layer=None):
        """Any machine or piece of equipment: a body with its front marked, its name (and w×d) written upright inside. no = number in a balloon."""
        q = self.put('body', x, y, face, w=w, d=w if round else d, layer=layer, round=round)
        q['name'] = name
        cx, cy = place((0, -(w if round else d) / 2), *q['at'], q['rot'])
        bw, bh = (w, d) if face in 'NS' else (d, w)
        lines = str(name).split('\n') + ([f'{w:g}×{w if round else d:g}'] if size else [])
        self.used.pop('장비', None)

        @order(1)
        def run(c, U):
            turn = bh > bw * 1.4 and max(text_width(t, 2.2) for t in lines) * U > bw * .9
            W, H = (bh, bw) if turn else (bw, bh)
            use = lines
            for use, hh in ((lines, 2.4), (lines, 2.0), (lines[:-1] or lines, 2.0), (lines[:-1] or lines, 1.7)):
                if max(text_width(t, hh) for t in use) * U < W * .92 and (1 + (len(use) - 1) * LINE) * hh * U < H * .8:
                    c.text(cx, cy, '\n'.join(use), hh, rot=90 if turn else 0, layer='text')
                    return
            self._beside_now(c, U, q, use[0])
        self.items.append(run)
        if no is not None:
            o, self._o = self._o, [(0, 0)]
            self.callout(cx, cy, no, body=(bw, bh))
            self._o = o
        return q

    def _beside_now(self, c, U, d, s):
        self._beside(d, s, 2.0, 'N')
        self.items.pop()(c, U)

    def underlay(self, path, x=0, y=0, scale=1, window=None, pale=True):
        """A received DWG/DXF as the base of this view (a block; the file itself is not touched). window = (x0, y0, x1, y1) in its own coordinates shows only that part;
        scale=1000 for a drawing in metres. pale=True: grey, as one block, its layers renamed X-…; pale=False: as its own editable objects in their
        own layers, dimensions and texts in the kit's style. Returns its extents in this view's coordinates."""
        path = Path(path).resolve()
        with Engine() as E:
            E('open', path=str(path))
            full = [n for p in E('drawing.inspect')['extents'] for n in p]
        at = self._p((x, y))
        box, full = [[b[0] * scale + at[0], b[1] * scale + at[1], b[2] * scale + at[0], b[3] * scale + at[1]] for b in (window or full, full)]
        d = self.add('under', 'base', -5, path=str(path), at=at, scale=scale, pale=pale, box=box, full=full)
        return d['box']

    # dimensions ---------------------------------------------------------------------------------------------------
    def dims(self, side, coords, at=None, level=None, overall=False, text=None):
        """Dimension chain outside the drawing. side N/S: coords are x values; W/E: y values. The first chain sits nearest,
        further calls stack outwards. overall adds the total. at = x or y to start from (default: edge of the drawing). text = list of overrides ('<> ±0.1')."""
        coords = sorted(float(c) for c in coords)
        ox, oy = self._o[-1]
        coords = [c + (ox if side in 'NS' else oy) for c in coords]
        key = (side, at)
        n = level or self.levels.get(key, 0) + 1
        self.levels[key] = max(self.levels.get(key, 0), n)
        at0 = None if at is None else at + (oy if side in 'NS' else ox)

        def run(c, U):
            self._chain(c, U, side, coords, at0, n, text)
        self.items.append(run)
        if overall and len(coords) > 2:
            o, self._o = self._o, [(0, 0)]
            self.dims(side, [coords[0], coords[-1]], at0, n + 1)
            self._o = o

    def _chain(self, c, U, side, coords, at, n, text=None):
        hor, sg = side in 'NS', 1 if side in 'NE' else -1
        if at is None:
            if 'ext' not in self._sides:
                self._sides['ext'] = self.ext
            at = self._sides['ext'][{'W': 0, 'S': 1, 'E': 2, 'N': 3}[side]]
        pos = at + sg * (self._first(side) + (n - 1) * 7.5) * U
        h, gap = 2.5 * U, .8 * U
        segs = [(a, b) for a, b in zip(coords, coords[1:]) if b - a > 1e-6]
        labels = [self._label(b - a, (text or [])[i] if text and i < len(text) else None) for i, (a, b) in enumerate(segs)]
        lines = [v for ax, vals in self._gridlines for v in vals if (ax == 'x') == hor] if side in self.grid_sides else []
        rows, put = {k: [(v - .3 * U, v + .3 * U) for v in lines if coords[0] < v < coords[-1]] for k in (0, 1)}, {}
        order = sorted(range(len(segs)), key=lambda i: text_width(labels[i], h) + U > segs[i][1] - segs[i][0])
        for i in order:                                          # wide ones first; crowded ones go up a row, then sideways
            m, w = sum(segs[i]) / 2, text_width(labels[i], h) + .8 * U
            narrow = w > segs[i][1] - segs[i][0]
            spots = [(m, r) for r in rows if not (narrow and side in 'SE' and r == 0)] + ([] if narrow else [(m + q * k * U / 2, 0) for k in range(1, 40) for q in (1, -1) if abs(q * k * U / 2) + w / 2 < (segs[i][1] - segs[i][0]) / 2]) + [(m + sg2 * k * U / 2, 1) for k in range(1, 80) for sg2 in (1, -1)]
            spots = [q for q in spots if coords[0] <= q[0] - w / 2 and q[0] + w / 2 <= coords[-1]] or spots       # beyond the ends run other lines
            x, r = next(((x, r) for x, r in spots if all(x + w / 2 <= a or x - w / 2 >= b for a, b in rows[r])), spots[0])
            rows[r].append((x - w / 2, x + w / 2))
            put[i] = (x, r)
        m_of = lambda a, b: (a + b) / 2                          # noqa: E731
        for i, (a, b) in enumerate(segs):
            p = [(a, at), (b, at), (a, pos)] if hor else [(at, a), (at, b), (pos, a)]
            x, row = put[i]
            off = gap + h / 2 + row * (h + .6 * U)
            if side in 'SE' and row:                          # crowded values go outside, clear of the extension lines
                off = -off + h + .6 * U
            mid = (x, pos + off) if hor else (pos - off, x)
            row = row or x != m_of(a, b)
            self._dim(c, U, 'lin', p[0], p[1], p[2], 0 if hor else 90, labels[i], (text or [])[i] if text and i < len(text) else None, mid, row > 0)

    def _first(self, side):
        """Distance of the first dimension line: further out where door and window numbers stand outside the wall."""
        e = self._sides.setdefault('ext', self.ext)
        return 15 if any((side == 'W' and x < e[0]) or (side == 'S' and y < e[1]) or (side == 'E' and x > e[2]) or (side == 'N' and y > e[3]) for x, y in self._tags) else 9

    def _label(self, v, text=None):
        n = f'{round(v, 2 if self.field == "mech" else 1):g}' if abs(v) < 1e5 else f'{v:.0f}'
        return n if text is None else str(text).replace('<>', n).replace('%%c', 'Ø').replace('%%p', '±').replace('%%d', '°')

    def _dim(self, c, U, t, p1, p2, at, rot, label, text, mid, moved, segs=None):
        d1, d2 = (unit(p1, at) if t == 'x' else None), None
        if segs is None:
            a, b = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            on = lambda p: (p[0] + (-b) * ((at[0] - p[0]) * -b + (at[1] - p[1]) * a), p[1] + a * ((at[0] - p[0]) * -b + (at[1] - p[1]) * a))   # noqa: E731
            d1, d2 = on(p1), on(p2)
            segs = [[p1, d1], [p2, d2], [d1, d2]]
        c.items.append(dict(k='dim', layer='dim', z=1, t=t, p1=p1, p2=p2, at=at, rot=rot, text=text, mid=mid, moved=moved, segs=segs, ghost=False, value=label,
                            label=dict(s=label, x=mid[0], y=mid[1], h=2.5 * U, a='MC', rot=rot if t in ('lin', 'ali') else 0)))

    def dim(self, p1, p2, off=8, text=None, rot=None):
        """One dimension from p1 to p2; off = distance of the dimension line in paper mm (positive: to the left of p1->p2). rot=0/90 forces horizontal/vertical."""
        p1, p2 = self._p(p1), self._p(p2)

        def run(c, U):
            r = math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0])) if rot is None else rot
            ux, uy = math.cos(math.radians(r)), math.sin(math.radians(r))
            nx, ny = -uy, ux
            base = p1 if ((p1[0] * nx + p1[1] * ny) - (p2[0] * nx + p2[1] * ny)) * off >= 0 else p2
            at = (base[0] + nx * off * U, base[1] + ny * off * U)
            L = (p2[0] - p1[0]) * ux + (p2[1] - p1[1]) * uy
            t0 = (p1[0] - at[0]) * ux + (p1[1] - at[1]) * uy
            r2 = r % 180 if 0 < r % 180 <= 90.001 else r % 180 - 180 if r % 180 else 0       # readable from below or from the right
            tx, ty = -math.sin(math.radians(r2)), math.cos(math.radians(r2))
            lab = self._label(abs(L), text)
            w = text_width(lab, 2.5 * U)
            narrow = w + .6 * U > abs(L)
            along = t0 + L / 2 if not narrow else t0 + L + math.copysign(w / 2 + (5.5 if self.field == 'mech' else 1) * U, L)
            up = 2.05 * U
            mid = (at[0] + ux * along + tx * up, at[1] + uy * along + ty * up)
            self._dim(c, U, 'lin', p1, p2, at, r2 if r2 != -180 else 0, lab, text, mid, narrow)
        self.items.append(run)

    def dia(self, x, y, r, ang=45, text=None, off=8):
        """Ø of a circle on a leader at angle ang. text e.g. '4×<>' or '<> H7'."""
        return self._round('Ø', 2, x, y, r, ang, text, off)

    def rad(self, x, y, r, ang=45, text=None, off=8):
        """Radius of an arc on a leader at angle ang."""
        return self._round('R', 1, x, y, r, ang, text, off)

    def _round(self, sign, k, x, y, r, ang, text, off):
        a = math.radians(ang)
        n = sign + self._label(r * k)
        s = n if text is None else self._label(0, re.sub(r'(%%[cC]|Ø|∅|⌀|\bR)?\s*<>', '\0', text)).replace('\0', n)
        self.leader(x + r * math.cos(a), y + r * math.sin(a), s, (off * math.cos(a), off * math.sin(a)))

    def angle(self, x, y, a0, a1, r=12, text=None):
        """Angle dimension around x, y from a0 to a1 degrees; r = radius in paper mm."""
        x, y = self._p((x, y))

        def run(c, U):
            R = r * U
            p1, p2 = [(x + R * 1.2 * math.cos(math.radians(a)), y + R * 1.2 * math.sin(math.radians(a))) for a in (a0, a1)]
            m = math.radians((a0 + a1) / 2)
            at = (x + R * math.cos(m), y + R * math.sin(m))
            lab = self._label(a1 - a0, text) + ('' if text else '°')
            mid = (x + (R + 3 * U) * math.cos(m), y + (R + 3 * U) * math.sin(m))
            self._dim(c, U, 'ang', p1, p2, at, 0, lab, text, mid, True, segs=[arc_pts(x, y, R, a0, a1)])
            c.items[-1]['vertex'] = (x, y)
        self.items.append(run)

    # notes on the drawing -----------------------------------------------------------------------------------------
    def leader(self, x, y, s, to=(8, 8), dot=False, h=2.5, bold=False, layer='dim'):
        """Text with an arrow to x, y. to = where the text goes, in paper mm from the tip. dot=True for pointing at a surface."""
        x, y = self._p((x, y))

        def run(c, U):
            ex, ey = x + to[0] * U, y + to[1] * U
            sg = 1 if to[0] >= 0 else -1
            land = (ex + sg * 3 * U, ey)
            c.items.append(dict(k='leader', layer=layer, z=1, pts=[(x, y), (ex, ey), land], dot=dot, U=U, ghost=False))
            c.text(land[0] + sg * U, ey, s, h, 'ML' if sg > 0 else 'MR', bold=bold)
        self.items.append(run)

    def callout(self, x, y, n, to=None, r=3.5, body=None):
        """Balloon with a part number. It looks for a free place around the point, first at to (paper mm) when given. body = (width, height) of a thing centred at x, y: the line ends at its edge."""
        x, y = self._p((x, y))

        @order(2)
        def run(c, U):
            spots = ([to] if to else []) + [(q * math.cos(math.radians(a)), q * math.sin(math.radians(a))) for q in (9, 12, 16, 21) for a in (45, 135, 315, 225, 90, 0, 180, 270)]
            if body:                                             # start from the edge instead of the middle
                spots = [(p[0] + math.copysign(min(body[0] / 2 / U, 1e3), p[0]) * (abs(p[0]) > 1), p[1] + math.copysign(body[1] / 2 / U, p[1]) * (abs(p[1]) > 1)) for p in spots]
            i, _ = self.busy.best([around(x + p[0] * U, y + p[1] * U, 2 * r * U, 2 * r * U) for p in spots])
            ex, ey = x + spots[i][0] * U, y + spots[i][1] * U
            tip = (min(max(ex, x - body[0] / 2), x + body[0] / 2), min(max(ey, y - body[1] / 2), y + body[1] / 2)) if body else (x, y)
            self.busy.add(around(ex, ey, 2 * r * U, 2 * r * U))
            ux, uy = unit((ex, ey), tip)
            c.items.append(dict(k='leader', layer='dim', z=1, pts=[tip, (ex + ux * r * U, ey + uy * r * U)], dot=True, U=U, ghost=False))
            c.circle(ex, ey, r * U, layer='mid')
            c.text(ex, ey, n, 3, bold=True)
        self.items.append(run)

    def level(self, x, y, s, side='E'):
        """Level mark ▽ with its text, for elevations and sections."""
        x, y = self._p((x, y))

        def run(c, U):
            sg = 1 if side == 'E' else -1
            t = 1.6 * U
            c.poly([(x, y), (x - t, y + 1.7 * t), (x + t, y + 1.7 * t)], layer='dim', fill=grey(60))
            w = text_width(s, 2.3) + 3
            c.line((x - t, y + 1.7 * t), (x + sg * w * U, y + 1.7 * t), layer='dim')
            c.line((x - 3 * U, y), (x + 3 * U, y), layer='dim')
            c.text(x + sg * 2.2 * U, y + 1.7 * t + .7 * U, s, 2.3, 'BL' if sg > 0 else 'BR')
        self.items.append(run)

    def section_mark(self, p1, p2, name='A', look='N'):
        """Cutting line A–A' with the direction of view."""
        p1, p2 = self._p(p1), self._p(p2)

        def run(c, U):
            ux, uy = unit(p1, p2)
            vx, vy = COMPASS[look]
            c.line(p1, p2, layer='center')
            for (px, py), s, t in ((p1, 1, name), (p2, -1, name + "'")):
                c.line((px, py), (px + s * ux * 6 * U, py + s * uy * 6 * U), layer='thick')
                c.line((px, py), (px + vx * 4 * U, py + vy * 4 * U), layer='mid')
                tip = (px + vx * 7 * U, py + vy * 7 * U)
                c.poly([tip, (px + vx * 4 * U - vy * 1.2 * U, py + vy * 4 * U + vx * 1.2 * U), (px + vx * 4 * U + vy * 1.2 * U, py + vy * 4 * U - vx * 1.2 * U)], layer='mid', fill=grey(0))
                c.text(px - s * ux * 3.4 * U + vx * 3.5 * U, py - s * uy * 3.4 * U + vy * 3.5 * U, t, 3.5, bold=True)
        self.items.append(run)

    def elev_mark(self, x, y, face='N', name='A'):
        """Elevation mark: circle with a filled pointer in the direction of view."""
        x, y = self._p((x, y))

        def run(c, U):
            r = 4 * U
            vx, vy = COMPASS[face]
            c.poly([(x + vx * r * 1.55, y + vy * r * 1.55), (x - vy * r * 1.05 + vx * r * .3, y + vx * r * 1.05 + vy * r * .3), (x + vy * r * 1.05 + vx * r * .3, y - vx * r * 1.05 + vy * r * .3)], layer='mid', fill=grey(40))
            c.mask(arc_pts(x, y, r, 0, 360)[:-1], z=.5)
            c.add('circle', 'mid', 1, c=(x, y), r=r)
            c.text(x, y, name, 3, bold=True)
        self.items.append(run)

    def label(self, x, y, s, h=2.5, **k):
        """Text with the background blanked, for names on top of lines."""
        return self.text(x, y, s, h, mask=True, **k)


class Table:
    """rows of cells; header; total=True makes the last row bold. widths in mm, align per column 'L' 'C' 'R'."""

    def __init__(self, rows, header=None, title=None, widths=None, align=None, total=False, h=2.3, row=6, max_width=None, pad=3.6):
        self.args = dict(rows=rows, header=header, title=title, widths=widths, align=align, total=total)
        self.rows = [['' if c is None else f'{c:,}' if type(c) is int else str(c) for c in r] for r in rows]
        self.header = [str(c) for c in header] if header else None
        self.title, self.total, self.th = title, total, h
        allr = ([self.header] if self.header else []) + self.rows
        n = max((len(r) for r in allr), default=1)
        allr = [r + [''] * (n - len(r)) for r in allr]
        self.rows = allr[1:] if self.header else allr
        num = lambda s: s and s.replace(',', '').replace('.', '').replace('-', '').replace('%', '').isdigit()        # noqa: E731
        cols = list(zip(*self.rows)) if self.rows else [()] * n
        self.align = list(align) if align else ['C' if max([len(s) for s in c] or [0]) <= 3 else 'R' if any(map(num, c)) and all(not s or num(s) or s in '-–' for s in c) else 'C' if max([len(s) for s in c] or [0]) <= 7 else 'L' for c in cols]
        width = lambda s: max(text_width(t, h, True) for t in s.split('\n'))         # noqa: E731
        self.cw = list(widths) if widths else [max(width(r[i]) for r in allr) + pad for i in range(n)]
        if max_width and sum(self.cw) > max_width:
            # shortcut: only the widest column wraps; give widths= when several are long
            i = max(range(n), key=lambda j: self.cw[j])
            self.cw[i] = max(14, max_width - sum(self.cw) + self.cw[i])
        self.rows = [['\n'.join(wrap(s, h, self.cw[i] - 2.6)) if width(s) > self.cw[i] - 2 else s for i, s in enumerate(r)] for r in self.rows]
        if self.header:
            self.header = ['\n'.join(wrap(s, h, self.cw[i] - 1.6, True)) if width(s) > self.cw[i] - 1 else s for i, s in enumerate(self.header)]
        tall = lambda r: max(row, max(s.count('\n') for s in r) * h * LINE + row)     # noqa: E731
        self.hh = tall(self.header) if self.header else 0
        self.rh = [tall(r) for r in self.rows]
        self.w = max(sum(self.cw), text_width(title or '', 3.2, True))
        self.h = self.hh + sum(self.rh) + (6 if title else 0)

    def fit(self, w, compact=False):
        """The same table no wider than w (smaller type, then the widest column wraps); None when it can't."""
        k = dict(h=2.1, row=4.7, pad=2.6) if compact else dict(h=self.th, row=6)
        for a in (k, dict(h=2.1, row=k['row'], pad=2.6), dict(h=2.0, row=k['row'], pad=2.4, max_width=w)):
            t = Table(**self.args, **a)
            if t.w <= w:
                return t

    def split(self, high):
        """Pieces no higher than high, each with the heading."""
        rows, out = self.args['rows'], []
        while rows:
            n = len(rows)
            while n > 1 and Table(**{**self.args, 'rows': rows[:n], 'total': False}).h > high:
                n -= 1
            out.append(Table(**{**self.args, 'rows': rows[:n], 'total': self.total and n == len(rows), 'widths': self.cw, 'title': self.title and self.title + (' (계속)' if out else '')}))
            rows = rows[n:]
        return out

    def draw(self, c, x, y):
        """x, y = top left corner."""
        if self.title:
            c.text(x, y - 1.6, self.title, 3.2, 'TL', bold=True)
            y -= 6
        w, H = sum(self.cw), self.hh + sum(self.rh)
        xs = [x + sum(self.cw[:i]) for i in range(len(self.cw) + 1)]
        if self.header:
            c.fill(rect(x, y - self.hh, w, self.hh), color=grey(232))
        if self.total:
            c.fill(rect(x, y - H, w, self.rh[-1]), color=grey(243))
        yy = y
        for j, r in enumerate(([self.header] if self.header else []) + self.rows):
            head = self.header and j == 0
            rh = self.hh if head else self.rh[j - (1 if self.header else 0)]
            for i, s in enumerate(r):
                a = 'C' if head else self.align[i]
                px = {'L': xs[i] + 1.4, 'C': (xs[i] + xs[i + 1]) / 2, 'R': xs[i + 1] - 1.4}[a]
                if s:
                    c.text(px, yy - rh / 2, s, self.th, 'M' + a, bold=bool(head or (self.total and j == len(self.rows) - (0 if self.header else 1))))
            yy -= rh
            if yy > y - H + .01:
                c.line((x, yy), (x + w, yy), layer='mid' if head else 'thin')
        for xx in xs[1:-1]:
            c.line((xx, y), (xx, y - H), layer='thin')
        c.rect(x, y - H, w, H, layer='mid', lw=.35)


class Notes:
    """Numbered notes, wrapped to the width."""

    def __init__(self, notes, title='주기', width=60, h=2.3, numbered=True):
        self.title, self.th, self.w, self.args = title, h, width, (notes, title)
        self.numbered = numbered
        self.lines = []
        for i, n in enumerate(notes, 1):
            for j, t in enumerate(wrap(n, h, width - 5)):
                self.lines.append((f'{i}.' if numbered and not j else '', t))
        self.h = (6 if title else 0) + len(self.lines) * h * 1.75

    def fit(self, w, compact=False):
        return Notes(*self.args, width=min(w, max(self.w, 60)), h=2.1 if compact else self.th, numbered=self.numbered)

    def draw(self, c, x, y):
        if self.title:
            c.text(x, y - 1.6, self.title, 3.2, 'TL', bold=True)
            y -= 6.5
        for n, t in self.lines:
            if n:
                c.text(x, y, n, self.th, 'TL')
            c.text(x + 4.5, y, t, self.th, 'TL')
            y -= self.th * 1.75


class Legend:
    """Symbols with their names; made from what the sheet really uses. k = size."""

    def __init__(self, entries, title='범례', count=False, columns=1, k=1):
        self.e, self.title, self.count, self.columns, self.k = entries, title, count, columns, k
        self.tw = max([text_width(t, 2.3) for e in entries for t in e[1].split('\n')] or [10]) * k + 3
        self.rh = (8.6 if any('\n' in e[1] for e in entries) else 7) * k
        self.cw = 14 * k + self.tw + (9 if count else 0)
        self.n = math.ceil(len(entries) / columns)
        self.w, self.h = self.cw * columns, self.n * self.rh + (6 if title else 0) + (5 if count else 0)

    def fit(self, w, compact=False):
        for n in range(self.columns, 0, -1):
            q = Legend(self.e, self.title, self.count, n, .85 if compact and self.k == 1 else self.k)
            if q.w <= w:
                return q
        room = w - 14 * .9 - (9 if self.count else 0) - 3        # long names on two lines
        two = [(e[0], '\n'.join(wrap(e[1], 2.3 * .9, room)), *e[2:]) for e in self.e]
        q = Legend(two, self.title, self.count, 1, .9)
        return q if room > 15 and self.k == 1 and q.w <= w + .1 and all(e[1].count('\n') < 2 for e in two) else None

    def draw(self, c, x, y):
        k = self.k
        if self.title:
            c.text(x, y - 1.6, self.title, 3.2, 'TL', bold=True)
            y -= 6
        top = y
        if self.count:
            for i in range(self.columns):
                c.text(x + (i + 1) * self.cw - 4.5, y - 2.5, '수량', 2, bold=True)
            y -= 5
            c.line((x, y), (x + self.w, y), layer='mid')
        for i, (what, name, n, layer) in enumerate(self.e):
            xx, yy = x + i // self.n * self.cw, y - (i % self.n + .5) * self.rh
            if callable(what):
                what(c, xx + 7 * k, yy)
            else:
                x0, y0, x1, y1 = what.box
                s = min(k if what.paper else 9, 11 * k / max(x1 - x0, .01), 5.6 * k / max(y1 - y0, .01))
                c.add('insert', layer, sym=what, at=(xx + 7 * k - (x0 + x1) / 2 * s, yy - (y0 + y1) / 2 * s), rot=0, sx=s, sy=s, pscale=False, name='legend')
                for mx, my, t, h in what.marks:
                    c.text(xx + 7 * k - (x0 + x1) / 2 * s + mx * s, yy - (y0 + y1) / 2 * s + my * s, t, h * s, layer=layer)
            c.text(xx + 14 * k, yy, name, 2.3 * k, 'ML')
            if self.count:
                c.text(xx + self.cw - 4.5, yy, '' if n is None else n, 2.3)
            if (i + 1) % self.n and i < len(self.e) - 1:
                c.line((xx, yy - self.rh / 2), (xx + self.cw, yy - self.rh / 2), layer='thin', color=grey(200), lw=.09)
        c.rect(x, y - self.n * self.rh, self.w, top - y + self.n * self.rh, layer='mid', lw=.35)
        for i in range(1, self.columns):
            c.line((x + i * self.cw, top), (x + i * self.cw, y - self.n * self.rh), layer='thin')


class Sheet:
    def __init__(self, d, number, title, paper=None, portrait=False, block=None, extra=None, subtitle='', accent='#067647'):
        self.d, self.number, self.title, self.portrait = d, number, title, portrait
        self.paper = paper or d.paper
        w, h = PAPER[self.paper]
        self.k = SIZE[self.paper]
        self.W, self.H = ((h, w) if portrait else (w, h))
        self.w, self.h = self.W / self.k, self.H / self.k
        self.block = block or ('band' if portrait or self.paper == 'A4' or d.field == 'mech' else 'strip')
        self.extra, self.subtitle, self.accent = extra or {}, subtitle, accent
        self.views, self.blocks, self._legend = [], [], None
        self.small, self.tight, self.lost, self.hint = [], [], False, None
        self.on_paper = Canvas()                                  # draw on the sheet itself, in paper mm: s.on_paper.text(…)

    def view(self, title='', scale=None, **k):
        """box=(x0, y0, x1, y1) in 0..1 of the free area to place it yourself; below=True starts a new row; north=degrees draws a north arrow; scalebar=True."""
        v = View(self, title, scale, **k)
        self.views.append(v)
        return v

    def table(self, rows, header=None, title=None, where=None, **k):
        """where: 'strip' (free part of the title strip), 'side' (column beside the drawing), 'bottom' (under it). Without it the place is chosen that leaves the drawing the largest scale."""
        t = Table(rows, header, title, **k)
        self.blocks.append((t, where))
        return t

    def notes(self, notes, title='주기', where=None, width=60):
        """Numbered notes; placed like a table."""
        if notes:
            self.blocks.append((Notes(notes, title, width), where))

    def legend(self, extra=(), title='범례', where=None, count=False, only=None, columns=1):
        """Built from the symbols and named lines used on this sheet. extra = [(symbol name or drawing function(c, x, y), text), …]."""
        self._legend = (extra, title, where, count, only, columns)

    def _make_legend(self):
        extra, title, where, count, only, columns = self._legend
        e = []
        seen = {}
        for v in self.views:
            for label, (sym, n, layer) in v.used.items():
                if (sym.paper or SYMBOLS[sym.base]['group'] == '전기 평면' if only is None else layer in only):
                    if label in seen:
                        seen[label][2] += n
                    else:
                        plain = get_symbol(sym.base, {})     # without the letters of one switch
                        seen[label] = [plain if plain.label == sym.label and plain.box == sym.box else sym, label, n, layer]
        e += [tuple(s) for s in seen.values()]
        lines = {}
        for v in self.views:
            for it in v.items:
                it = getattr(it, 'legend', None) if callable(it) else it
                if it and it.get('legend') and it['legend'] not in lines:
                    lines[it['legend']] = it
        for name, it in lines.items():
            st = {q: it.get(q) for q in ('layer', 'color', 'lw', 'ltype')} 
            st['lts'] = {'PHANTOM': .25, 'CENTER': .35}.get(st['ltype'] or self.d.layers.get(it['layer'], [None] * 6)[4], .5)
            e.append((lambda c, x, y, st=st: c.line((x - 5.5, y), (x + 5.5, y), **st), name, None, None))
        for name, w in {n: (f, n, None, None) for v in self.views for f, n in v.wall_legend()}.items():
            e += [w] if only is None and self.d.field == 'arch' and not seen else []
        e += [(w if callable(w) else get_symbol(w, {}), t, None, None if callable(w) else get_symbol(w, {}).layer) for w, t in extra]
        return [(Legend(e, title, count, columns, 1.35 if self.block == 'poster' else 1), where)] if e else []

    # layout -------------------------------------------------------------------------------------------------------
    TITLE = 10                                                    # height under a drawing for its name

    def layout(self):
        c = self.canvas = Canvas()
        self.sizes, self.lost, self.hint = {}, False, None
        for v in self.views:
            v._done.clear()
        c.items += self.on_paper.items
        m, bind = (8, 8) if self.paper in ('A4', 'A3') else (10, 16)
        x0, y0, x1, y1 = bind, m, self.w - m, self.h - m
        c.rect(x0, y0, x1 - x0, y1 - y0, layer='frame', lw=.7)
        for a, b in (((self.w / 2, 0), (0, m)), ((self.w / 2, self.h), (0, -m)), ((0, self.h / 2), (bind, 0)), ((self.w, self.h / 2), (-m, 0))):
            c.line((a[0] + b[0] * .55, a[1] + b[1] * .55), (a[0] + b[0], a[1] + b[1]), layer='frame', lw=.25)
        if self.block == 'poster':
            free, strip = self._poster(c, x0, y0, x1, y1), None
        elif self.block == 'strip':
            sw = 52
            top, high = self._strip(c, x1 - sw, y0, sw, y1 - y0)
            free, strip = [x0, y0, x1 - sw, y1], (x1 - sw + 2.5, top, sw - 5, high)
        else:
            bh, left = self._band(c, x0, y0, x1 - x0)
            free, strip = [x0, y0 + bh, x1, y1], left
        pad = 5
        f = [free[0] + pad, free[1] + pad, free[2] - pad, free[3] - pad]
        blocks = (self._make_legend() if self._legend else []) + self.blocks
        best = None
        for pick in itertools.product(*[[(v, q, i) for i in range(len(q[2]))] for v in self.views for q in v.choices]):
            for v, q, i in pick:                                 # drawings that come in several shapes: try each
                v.items[q[0]:q[0] + q[1]] = q[2][i]
                q[1] = len(q[2][i])
                v._done.clear()
            self.sizes = {}
            got = self._arrange(blocks, f, strip)
            key = (len(got[2][2]) > 0, got[2][0], got[2][3])
            if best is None or key < best[0]:
                best = (key, pick)
        for v, q, i in best[1]:
            v.items[q[0]:q[0] + q[1]] = q[2][i]
            q[1] = len(q[2][i])
            v._done.clear()
        self.sizes, self.lost = {}, False
        put, room, plan = self._arrange(blocks, f, strip)
        for t, x, y in put:
            t.draw(c, x, y)
        self.tight = plan[2]
        for i, (v, s, q, cx, y, foot) in enumerate(sorted(plan[1], key=lambda t: self.views.index(t[0])), 1):
            v.scale, v.U, v.bb, v.zoom = s, 1 if v.nts else s * self.k, q[2], 1 / s if v.nts else 1
            v.rect = (room[0] + cx - q[0] / 2, room[1] + y, q[0], q[1])
            self._title(c, v, room[0] + cx, room[1] + foot - 3, i if len(self.views) > 1 else None)
        self.small = [(v, h) for v, h in ((v, v.zoom * min([d['h'] for d in v.resolved(v.U) if d['k'] == 'text' and d['s'].strip()] or [9])) for v in self.views if v.nts and v.zoom < 1) if h < 1.95]

    def _arrange(self, blocks, f, strip):
        """Tries the tables, notes and legend in the strip, beside and under the drawing, in normal and compact type,
        and keeps the arrangement with the largest drawing; among equals the one that leaves the least empty paper around it."""
        W, H = f[2] - f[0], f[3] - f[1]
        if not self.views:                                       # a sheet of tables: columns from the top left
            put, x, y, wide = [], 0, H, 0
            for t in (q for t, _ in blocks for q in (t.split(H) if isinstance(t, Table) and t.h > H else [t])):
                if y < H and t.h > y:
                    x, y, wide = x + wide + 10, H, 0
                put.append((t, f[0] + x, f[1] + y))
                y, wide = y - t.h - 8, max(wide, t.w)
            return put, (f[0], f[1]), ((0, 0), [], [], 0)
        n = min(len(blocks), 6)                                  # shortcut: from the 7th block on they go beside the drawing; place them by where= if that is too much
        ways = [([w] if w else ['strip', 'side', 'bottom'] if strip else ['side', 'bottom']) if i < n else [w or 'side'] for i, (_, w) in enumerate(blocks)]
        best, plans = None, {}
        for compact in (False, True) if blocks else (False,):
            for way in itertools.product(*ways):
                got = self._shelve(blocks, way, compact, W, H, strip)
                if not got:
                    continue
                put, w, h, y0 = got
                key = (round(w, 1), round(h, 1))
                if key not in plans:
                    plans[key] = self._solve(w, h)
                plan = plans[key]
                usual = sum((.25 if isinstance(t, Notes) and strip else .06) * (q != ('strip' if isinstance(t, Notes) and strip else 'bottom' if self.portrait else 'side')) for (t, _), q in zip(blocks, way))
                spot = [{'side': 0, 'strip': 1, 'bottom': 2}[q] for (t, _), q in zip(blocks, way) if isinstance(t, Table)]
                mixed = sum(a > b for a, b in zip(spot, spot[1:]))                # tables read in the order they were added
                score = (len(plan[2]) > 0, plan[0], mixed, compact, round(plan[3] + usual, 2))
                if best is None or score < best[0]:
                    best = (score, put, (f[0], f[1] + y0), plan)
            if best and not best[0][0] and best[0][1][0] <= 0:
                break
        if best is None:                                         # more tables than paper: save() moves some to the next sheet
            self.lost = True
            return [], (f[0], f[1]), self._solve(W, H)
        roomy = self._solve(W, H)
        self.hint = roomy[0] < best[3][0] and blocks and max((v.want or 0 for v in self.views), default=0) == 0 and next((s for v, s, *_ in roomy[1] if not v.nts), None)
        put = [(t, x if a == 's' else f[0] + x, y if a == 's' else f[1] + y) for t, x, y, a in best[1]]
        return put, best[2], best[3]

    def _shelve(self, blocks, way, compact, W, H, strip):
        """(places, width and height left for the drawing, its bottom) or None when something doesn't fit."""
        put, col, row = [], [], []
        if strip:
            x, y, w, room = strip
            for (t, _), q in zip(blocks, way):
                if q == 'strip':
                    t = t.fit(w, compact)
                    if not t or t.h > room:
                        return None
                    put.append((t, x, y, 's'))
                    y, room = y - t.h - 5, room - t.h - 5
        w, h, y0 = W, H, 0
        side = [t.fit(W * .5, compact) for (t, _), q in zip(blocks, way) if q == 'side' or q == 'strip' and not strip]
        under = [t for (t, _), q in zip(blocks, way) if q == 'bottom']
        if None in side or any(t.h > H for t in side):
            return None
        if side:
            cols = [[]]
            for t in side:
                if cols[-1] and sum(q.h + 7 for q in cols[-1]) + t.h > H:
                    cols.append([])
                cols[-1].append(t)
            for col in cols:
                cw = max(t.w for t in col)
                w -= cw
                y = H
                for t in col:
                    put.append((t, w, y, ''))
                    y -= t.h + 7
                w -= 7
        under = [t.fit(w, compact) for t in under]
        if None in under:
            return None
        if under:
            rows = [[]]
            for t in under:
                if rows[-1] and sum(q.w + 8 for q in rows[-1]) + t.w > w:
                    rows.append([])
                rows[-1].append(t)
            for row in rows[::-1]:
                rh = max(t.h for t in row)
                gap = min(24, (w - sum(t.w for t in row)) / (len(row) + 1)) if len(row) > 1 else 0
                gap = max(8, gap)
                x = 0 if len(row) == 1 and isinstance(row[0], Notes) else max(0, (w - sum(t.w for t in row) - gap * (len(row) - 1)) / 2)
                for t in row:
                    put.append((t, x, y0 + rh, ''))
                    x += t.w + gap
                y0 += rh + 6
        return (put, w, h - y0, y0) if w > 40 and h - y0 > 40 else None

    def _size(self, v, s):
        """(width, height, bounds, foot) of a view on the sheet at scale s (NTS: s = 1/zoom)."""
        if (v, s) not in self.sizes:
            U = 1 if v.nts else s * self.k
            b = bounds([p for d in v.resolved(U) for p in points(d)] or [(0, 0), (1, 1)])
            u = s if v.nts else U
            self.sizes[v, s] = ((b[2] - b[0]) / u + 2, (b[3] - b[1]) / u + 2, b, max(0, v.ext[1] - b[1]) / u)
        return self.sizes[v, s]

    def _solve(self, W, H):
        """Largest standard scale at which all views fit into W x H: (score, places, views that don't fit, empty share)."""
        T = self.TITLE
        size = self._size
        choice = SCALES_MECH if self.d.field == 'mech' else SCALES
        if self.block == 'poster':
            choice = [5 * i for i in range(1, 100)] + SCALES[SCALES.index(500) + 1:]

        def tall(row):
            foot = max(q[3] for _, _, q in row)
            return max(foot - q[3] + q[1] for _, _, q in row), foot

        def rows_at(s, z=1):
            rows, line, w = [], [], 0
            for v in auto:
                k = 1 / z if v.nts else v.want or s
                q = size(v, k)
                if line and (v.below or w + q[0] > W):
                    rows.append(line)
                    line, w = [], 0
                line.append((v, k, q))
                w += q[0] + 8
            rows.append(line)
            return rows, sum(tall(r)[0] + T for r in rows) <= H and all(sum(q[0] for _, _, q in r) + 8 * (len(r) - 1) <= W for r in rows)
        placed, tight, rank, grow = [], [], 0, 0
        for v in self.views:
            if v.cell:
                x0, y0, x1, y1 = W * v.cell[0], H * v.cell[1], W * v.cell[2], H * v.cell[3]
                fits = lambda s: size(v, s)[0] <= x1 - x0 and size(v, s)[1] <= y1 - y0 - T      # noqa: E731
                opts = [1 / z for z in ZOOM] if v.nts else [v.want] if v.want else choice
                s = next((s for s in opts if fits(s)), opts[-1])
                q = size(v, s)
                if not fits(s) and (q[0] > x1 - x0 + .5 or q[1] > y1 - y0 - T + .5):
                    tight.append(v)
                rank += 0 if v.nts or v.want else choice.index(s)
                grow += s if v.nts else 0
                y = y0 + max(T, (y1 - y0 - q[1] - T) / 2 + T)
                placed.append((v, s, q, (x0 + x1) / 2, y, y))
        auto = [v for v in self.views if not v.cell]
        empty = 0
        if auto:
            free = [v for v in auto if not v.nts and not v.want]
            nts = [v for v in auto if v.nts]
            s, ok = 1, False
            exts = [v.ext for v in free]
            for s in choice if free else [1]:
                if s != choice[-1] and any((e[2] - e[0]) / s / self.k > W or (e[3] - e[1]) / s / self.k > H for e in exts):
                    continue
                rows, ok = rows_at(s)
                if ok:
                    break
            z = 1
            if nts:
                z = next((z for z in ZOOM if (z <= 1 or ok) and rows_at(s, z)[1]), ZOOM[-1])
                rows, ok = rows_at(s, z)
            if not ok:
                tight += auto
            rank += choice.index(s) if free else 0
            grow += 1 / z if nts else 0
            hs = [tall(r)[0] + T for r in rows]
            gap = max(0, (H - sum(hs)) / (len(rows) + 1))
            y = H
            wide = 0
            for r, h in zip(rows, hs):
                y -= gap + h
                used = sum(q[0] for _, _, q in r)
                wide = max(wide, used)
                g = max(4, (W - used) / (len(r) + 1))
                x = max(0, (W - used - g * (len(r) - 1)) / 2)
                for v, s, q in r:
                    placed.append((v, s, q, x + q[0] / 2, y + T + tall(r)[1] - q[3], y + T))
                    x += q[0] + g
            empty = max(0, 1 - wide / W) + max(0, 1 - sum(hs) / H)
        return (rank, round(grow, 3)), placed, tight, round(empty, 2)

    def _title(self, c, v, cx, y, n):
        if not v.title:
            return
        n = v.number or n
        s = scale_text(None if v.nts else v.scale, self.d.field)
        tw = text_width(v.title, 3.8, True)
        sw = 0 if v.nts else text_width('축척 ' + s, 2.3) + 4
        bar = self._bar(v) if v.scalebar and not v.nts else None
        total = (9 if n else 0) + tw + sw + (bar[0] + 8 if bar else 0) + (10 if v.north is not None else 0)
        x = cx - total / 2
        if n:
            c.circle(x + 3.5, y - 1.5, 3.3, layer='mid')
            c.text(x + 3.5, y - 1.5, n, 2.8, bold=True)
            x += 9
        c.text(x, y, v.title, 3.8, 'TL', bold=True)
        c.line((x, y - 5.6), (x + tw + sw, y - 5.6), layer='thick')
        if sw:
            c.text(x + tw + 4, y - 3.8, '축척 ' + s, 2.3, 'BL')
        x += tw + sw + 8
        if bar:
            w, step, cnt, name = bar
            for i in range(cnt):
                c.rect(x + i * w / cnt, y - 5, w / cnt, 1.2, layer='thin', fill=grey(40) if i % 2 == 0 else None)
            for i in range(cnt + 1):
                c.text(x + i * w / cnt, y - 3.2, f'{i * step:g}' + (name if i == cnt else ''), 1.9, 'BC')
            x += w + 8
        if v.north is not None:
            r = 3.8
            q = lambda a, l: (x + 4 + l * math.cos(math.radians(a + v.north)), y - 4.2 + l * math.sin(math.radians(a + v.north)))    # noqa: E731
            c.circle(x + 4, y - 4.2, r, layer='thin')
            c.poly([q(90, r), q(235, r), q(270, r * .45)], layer='thin', fill=grey(0))
            c.poly([q(90, r), q(305, r), q(270, r * .45)], layer='thin')
            c.text(*q(90, r + 2), 'N', 2.4, bold=True)

    def _bar(self, v):
        per = v.U                                              # model mm per design mm
        for step in (10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000):
            if step / per >= 8:
                return 4 * step / per, step if step < 500 else step / 1000, 4, 'mm' if step < 500 else 'm'
        return None

    # title block --------------------------------------------------------------------------------------------------
    def scales(self):
        s = []
        for v in self.views:
            t = scale_text(None if v.nts else v.want or v.scale, self.d.field)
            if t not in s:
                s.append(t)
        s = [t for t in s if t != 'NONE'] or s or ['NONE']
        return ', '.join(s) if len(s) <= 2 else '도면별 표기'

    def _cell(self, c, x, y, w, h, label, value, size=2.6, bold=False, lines=1):
        """y = top."""
        c.rect(x, y - h, w, h, layer='frame', lw=.18)
        if label:
            c.text(x + 1.2, y - 1.1, label, 1.7, 'TL', color=grey(90))
        if value:
            v, s = fit(value, size, w - (3 if label else 1.6), lines, bold)
            while label and v.count('\n') and s * (1 + v.count('\n') * LINE) > h - 4.4 and s > 1.3:
                s -= .05
                v = '\n'.join(wrap(value, s, w - 3, bold))
            c.text(x + w / 2, y - h / 2 - ((1.6 if '\n' in v else 1.1) if label else 0), v, s, bold=bold)

    def _strip(self, c, x, y, w, h):
        d = self.d
        c.line((x, y), (x, y + h), layer='frame', lw=.5)
        cell = lambda *a, **k: self._cell(c, *a, **k)            # noqa: E731
        t = y
        rows = [(13, [('도면번호  DRAWING NO.', self.number, 1, dict(size=5.5, bold=True))]),
                (9, [('축척  SCALE', lambda: f'{self.scales()} ({self.paper})' if self.views else self.paper, .56, {}), ('일자  DATE', d.date, .44, {})]),
                (8.5, [('검토', d.checker, .5, {}), ('승인', d.approver, .5, {})]),
                (8.5, [('설계', d.designer, .5, {}), ('제도', d.author, .5, {})]),
                (17, [('도면명  DRAWING TITLE', self.title, 1, dict(size=4, bold=True, lines=2))]),
                (14.5, [('공사명  PROJECT', d.project, 1, dict(size=3.2, lines=2))])]
        if d.client:
            rows.append((9, [('발주처  CLIENT', d.client, 1, {})]))
        for k in self.extra:
            rows.append((8.5, [(k, self.extra[k], 1, {})]))
        self._scale_cells = []
        for hh, cells in rows:
            t += hh
            xx = x
            for label, value, part, k in cells:
                if callable(value):
                    self._scale_cells.append((xx, t, w * part, hh, label, value, k))
                else:
                    cell(xx, t, w * part, hh, label, value, **k)
                xx += w * part
        rev = (d.revisions or [('0', d.date, '최초 작성')])[-4:]
        for r in reversed(rev):
            text, size = fit(r[2], 2, w - 26.6, 2)
            hh = 5 + (size * LINE) * text.count('\n')
            t += hh
            for xx, ww, s in ((x, 8, r[0]), (x + 8, 17, r[1]), (x + 25, w - 25, text)):
                self._cell(c, xx, t, ww, hh, None, s, size=2, lines=1 + text.count('\n'))
        t += 5
        for xx, ww, s in ((x, 8, '개정'), (x + 8, 17, '일자'), (x + 25, w - 25, '내용')):
            self._cell(c, xx, t, ww, 5, None, s, size=2, bold=True)
        top = y + h
        if d.company:
            for text, size, bold, color in ((d.company, 4, True, None), (d.contact, 2, False, grey(80))):
                if text:
                    v, s = fit(text, size, w - 6, 2, bold)
                    top -= 5 if bold else 3
                    c.text(x + w / 2, top, v, s, 'TC', bold=bold, color=color)
                    top -= s * (1 + v.count('\n') * LINE)
            top -= 5
            c.line((x, top), (x + w, top), layer='frame', lw=.18)
        return top - 3, top - t - 5

    def _band(self, c, x, y, w):
        d = self.d
        mech = d.field == 'mech'
        bw = w if w < 230 else 190
        bx = x + w - bw
        H = 31
        self._scale_cells = []
        last = (d.revisions or [('0', d.date, '최초 작성')])[-1]
        name = '품명  TITLE' if mech else '도면명  DRAWING TITLE'
        extra = list(self.extra.items())
        rows = [(13, [(name, self.title, .68, dict(size=4, bold=True, lines=2)), ('도번  DRAWING NO.' if mech else '도면번호  DRAWING NO.', self.number, .32, dict(size=4.2, bold=True))]),
                (9, [('제품·과제' if mech else '공사명  PROJECT', d.project, .42, dict(lines=2, size=2.5)), ('척도' if mech else '축척', lambda: f'{self.scales()} ({self.paper})' if self.views else self.paper, .2, {}), ('일자', d.date, .19, {}),
                     ('개정', f'{last[0]}  {last[2]}', .19, dict(size=2.2, lines=2))]),
                (9, [('회사' if not mech else '회사', d.company, .36, {}), ('설계', d.designer, .16, {}), ('제도', d.author, .16, {}), ('검토', d.checker, .16, {}), ('승인', d.approver, .16, {})])]
        if extra:
            H += 9
            rows.insert(1, (9, [(k, v, 1 / len(extra), {}) for k, v in extra]))
        t = y + H
        for hh, cells in rows:
            xx = bx
            for label, value, part, k in cells:
                if callable(value):
                    self._scale_cells.append((xx, t, bw * part, hh, label, value, k))
                else:
                    self._cell(c, xx, t, bw * part, hh, label, value, **k)
                xx += bw * part
            t -= hh
        c.line((x, y + H), (x + w, y + H), layer='frame', lw=.5)
        if bx > x + 1:
            c.line((bx, y), (bx, y + H), layer='frame', lw=.5)
        if mech and bx > x + 60:
            self._mech_corner(c, x, y, bx - x, H)
        return H, (x + 3, y + H - 3, bx - x - 6, H - 5) if not mech and bx > x + 60 else None

    def _poster(self, c, x0, y0, x1, y1):
        """For the public: a large title, no title block. extra = facts in the foot line."""
        c.items.clear()
        self._scale_cells = []
        c.items += self.on_paper.items
        col = rgb(self.accent)
        c.fill(rect(0, self.h - 27, self.w, 27), color=col)
        c.text(14, self.h - 13.5, self.title, 9, 'ML', bold=True, color='255,255,255')
        if self.subtitle:
            c.text(self.w - 14, self.h - 13.5, self.subtitle, 4.2, 'MR', color='255,255,255')
        n = max(1, len(self.extra))
        w = (self.w - 28) / n
        if self.extra:
            c.line((14, 20), (self.w - 14, 20), layer='mid', color=col)
        for i, (k, s) in enumerate(self.extra.items()):
            c.text(14 + i * w, 14.5, k, 2.6, 'ML', color=grey(90))
            t, h = fit(s, 4, w - 5, 1, True)
            c.text(14 + i * w, 8.2, t, h, 'ML', bold=True)
        return [9, 20 if self.extra else 6, self.w - 9, self.h - 27]

    def _mech_corner(self, c, x, y, w, h):
        """Third-angle projection sign, unit and the general notes of a part drawing."""
        cx, cy = x + 13, y + h / 2 + 2
        c.text(x + 13, y + 3.2, '투상법: 제3각법', 2)
        c.line((cx - 9, cy), (cx + 10, cy), layer='center')
        c.line((cx + 5, cy - 5), (cx + 5, cy + 5), layer='center')
        c.poly([(cx - 8, cy - 2), (cx - 2, cy - 3.6), (cx - 2, cy + 3.6), (cx - 8, cy + 2)], layer='mid')
        c.circle(cx + 5, cy, 2, layer='mid')
        c.circle(cx + 5, cy, 3.6, layer='mid')
        c.line((x + 26, y), (x + 26, y + h), layer='frame', lw=.18)
        t = Notes(self.d.general or ['치수 단위: mm', '지시 없는 모서리 C0.3', '도면에서 치수를 재지 말 것'], None, w - 32, 2.2)
        t.draw(c, x + 29, y + h - 3)

    def finish_cells(self):
        for a in self._scale_cells:
            *box, label, value, k = a
            self._cell(self.canvas, *box, label, value(), **k)
        self.flat = resolve(self.canvas.items, 1)


class Drawing:
    """field: 'arch' (buildings, layouts, wiring, site: 1/100, dots) or 'mech' (parts: 1:2, arrows, tolerances). plot: 'mono' | 'color'."""

    def __init__(self, path='out/drawing', project='', company='', contact='', client='', author='', designer='', checker='', approver='',
                 date=None, revisions=None, paper='A3', field='arch', plot='mono', general=None):
        self.path = Path(path).with_suffix('') if Path(path).suffix in ('.dwg', '.dxf', '.pdf') else Path(path)
        self.project, self.company, self.contact, self.client = project, company, contact, client
        self.author, self.designer, self.checker, self.approver = author, designer, checker, approver
        self.date = date or datetime.date.today().isoformat()
        self.revisions, self.paper, self.field, self.plot, self.general = revisions, paper, field, plot, general
        self.sheets, self.layers = [], dict(LAYERS)

    def sheet(self, number, title, **k):
        """paper='A3' portrait=False block='strip'|'band'|'poster' extra={'재질': 'SS275'} (more title cells)."""
        s = Sheet(self, number, title, **k)
        self.sheets.append(s)
        return s

    def new_layer(self, key, color=7, lw=.18, ltype=None, plot_color=None, note=''):
        """Your own layer; use layer=key afterwards."""
        self.layers[key] = (key, color, plot_color, lw, ltype, note or key)

    def save(self, dwg=True, dxf=True, pdf=True, png=True, check=True, dpi=None):
        """Writes NAME.dwg, NAME.dxf, NAME.pdf (all sheets) and one PNG per sheet; returns the paths."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        for s in list(self.sheets):
            s.layout()
            moved, all_ = [], list(s.blocks)
            while (s.lost or s.tight or s.small) and s.views and any(isinstance(t, Table) for t, _ in s.blocks):
                bad = s.lost or s.tight
                was = [v.zoom for v in s.views]
                big = max((b for b in s.blocks if isinstance(b[0], Table)), key=lambda b: b[0].h * b[0].w)
                s.blocks.remove(big)
                s.layout()
                if not bad and [v.zoom for v in s.views] == was:   # no gain: the table may stay
                    s.blocks = [b for b in all_ if b in s.blocks or b is big]
                    s.layout()
                    break
                moved.append(big)
            moved = [b for b in all_ if b in moved]
            if moved:
                q = Sheet(self, f'{s.number}-2', f'{s.title} (표)', paper=s.paper, portrait=s.portrait, block=s.block, extra=s.extra, subtitle=s.subtitle, accent=s.accent)
                q.blocks = moved
                self.sheets.insert(self.sheets.index(s) + 1, q)
                q.layout()
                print(f"참고: {s.number}에 다 들어가지 않거나 글자가 너무 작아져 표({', '.join(t.title or '표' for t, _ in moved)})를 다음 장 {q.number}로 옮김")
        for s in self.sheets:
            s.finish_cells()
        out = []
        with Engine() as E:
            w = Writer(E, self)
            w.write()
            for ext in [e for e, on in (('dwg', dwg), ('dxf', dxf)) if on]:
                p = Path(f'{self.path}.{ext}')
                p.unlink(missing_ok=True)
                E('saveas', path=str(p.resolve()))
                out.append(p)
            if pdf or png:
                out += w.plot(pdf, png, dpi)
        for p in out:
            print('저장:', p)
        if check:
            for t in advice(self):
                print('참고:', t)
        return out

    def cut_file(self, view, path=None, layers=('CUT', 'ENGRAVE', 'BEND')):
        """Plain 1:1 DXF for a laser, waterjet or CNC: only the outlines on these layers, no sheet, no blocks, no fills; engraved letters come as closed outlines."""
        p = Path(path or f'{self.path}-cut.dxf')
        p.parent.mkdir(parents=True, exist_ok=True)
        with Engine() as E:
            w = Writer(E, self)
            items = [d for d in view.resolved(1) if d['layer'] in layers and d['k'] in ('poly', 'circle', 'arc', 'ellipse', 'spline', 'text')]
            w.items([d for d in items if d['k'] != 'text'], 0, 0, 1)
            for d in items:
                if d['k'] == 'text':                              # letters as closed outlines: the machine has no fonts
                    w.items([dict(k='poly', layer=d['layer'], z=0, pts=q, closed=True, ghost=False) for q in outlines(d)], 0, 0, 1)
            p.unlink(missing_ok=True)
            E('export', path=str(p.resolve()), format='dxf', version='2000')
        print('저장:', p)
        return p


_letters = {}


def outlines(d):
    """Contours of a text item as closed polylines in its place, read back from a plot of the text."""
    s = d['s']
    if s not in _letters:
        with Engine() as E, tempfile.TemporaryDirectory() as t:
            E('new', metric=True)
            E('style', name='KR', font='malgun.ttf', current=True)
            E('mtext', at=[0, 0], text=s.replace('\\', '\\\\').replace('{', '\\{').replace('}', '\\}').replace('\n', '\\P'), height=10, attach=5, style='KR')
            box = text_box(dict(s=s, x=0, y=0, h=10, a='MC', rot=0), 12)
            x0, y0, x1, y1 = bounds(box)
            E('line', points=[[x0, y0], [x1, y0]])               # two known lines give the scale and the place
            E('line', points=[[x0, y0], [x0, y1]])
            E('plot', path=f'{t}/t.pdf', layout='Model', device='CADCraft PDF', paper='A3', landscape=True, plotArea='extents', fit=True)
            E('new', metric=True)
            E('pdfimport', path=f'{t}/t.pdf', scale=1)
            got = E('entities', limit=5000)['entities']
        xy = lambda p: (p['x'], p['y'])                          # noqa: E731
        ends = [xy(e['geometry'][k]) for e in got if e['type'] == 'Line' for k in 'ab'] + [xy(v['p']) for e in got if e['type'] == 'Polyline' for v in e['geometry']['vertices']]
        a0, b0, a1, _ = bounds(ends)
        k = (x1 - x0) / (a1 - a0)
        _letters[s] = [[((p[0] - a0) * k + x0, (p[1] - b0) * k + y0) for p in map(xy, (v['p'] for v in q['vertices']))] for e in got if e['type'] == 'Hatch' for q in e['geometry']['loops']]
    cx, cy = (sum(p[i] for p in text_box({**d, 'rot': 0})) / 4 for i in (0, 1))
    return [[place((cx - d['x'] + p[0] * d['h'] / 10, cy - d['y'] + p[1] * d['h'] / 10), d['x'], d['y'], d.get('rot', 0)) for p in q] for q in _letters[s]]


def plot_scale(v, s):
    """Paper mm per model mm of a view's window."""
    return v.zoom * s.k if v.nts else 1 / v.scale


class Writer:
    """Turns recorded items into engine commands."""
    ATTACH = {a + b: 1 + 3 * i + j for i, a in enumerate('TMB') for j, b in enumerate('LCR')}

    def __init__(self, E, d):
        self.E, self.d, self.state, self.made, self.blocks, self.dstyles, self.ltypes = E, d, {}, set(), {}, {}, set()
        E('new', metric=True)
        E('setvar', name='LTSCALE', value=.35)
        E('setvar', name='ISAVEBAK', value=0)
        E('style', name='KR-B', font='malgunbd.ttf')
        E('style', name='KR', font='malgun.ttf', current=True)
        E('wipeout', frames='off')

    def layer(self, key):
        name, aci, plot, lw, lt, note = self.d.layers.get(key) or (key, 7, None, .18, None, key)
        if key not in self.made:
            self.made.add(key)
            colour = (plot or 7) if self.d.plot == 'color' else aci
            p = dict(name=name, color=rgb(colour), lineweight=weight(lw))
            if lt:
                self.ltype(lt)
                p['linetype'] = lt
            try:
                self.E('layer.new', **p)
            except CadError:                                     # a received drawing brought it along
                self.E('layer.set', **p)
            self.E('layer.set', name=name, description=note, **({'plot': False} if key == 'viewport' else {}))
        return name

    def ltype(self, name):
        if name not in self.ltypes:
            self.ltypes.add(name)
            self.E('linetype', load=name)

    def set(self, layer, color=None, lw=None, lt=None, lts=None):
        """Current layer and overrides for the next objects."""
        E, s = self.E, self.state
        if lt:
            self.ltype(lt)
        if color and ',' in color and self.d.plot == 'mono':
            q = [int(n) for n in color.split(',')]
            color = grey(round(.3 * q[0] + .59 * q[1] + .11 * q[2]))
        lw = None if lw is None else weight(lw)
        for k, v, f in (('layer', layer, lambda: E('layer.current', name=layer)), ('color', color, lambda: E('setvar', name='CECOLOR', value=color or 'ByLayer')),
                        ('lw', lw, lambda: E('lweight', lineweight=lw if lw is not None else 'ByLayer')), ('lt', lt, lambda: E('linetype', current=lt or 'ByLayer')),
                        ('lts', lts or 1, lambda: E('setvar', name='CELTSCALE', value=lts or 1))):
            if s.get(k, 'x') != v:
                f()
                s[k] = v

    def dimstyle(self, U):
        name = f'KR-{U:g}'
        if self.state.get('dim') != name:
            m = self.d.field == 'mech'
            self.E('dimstyle', name=name, current=True, **({} if name in self.dstyles else dict(
                DIMSCALE=U, DIMTXT=2.5, DIMASZ=2.5 if m else 1, DIMDEC=2 if m else 1, DIMZIN=8, DIMADEC=1, DIMAZIN=2, DIMTXSTY='KR', DIMTAD=1, DIMEXO=1 if m else 2, DIMEXE=1.5 if m else .5,
                DIMGAP=.8, DIMBLK='_CLOSEDFILLED' if m else '_DOT', DIMLDRBLK='_CLOSEDFILLED', DIMTIX=1, DIMTIH=0, DIMTOH=0, DIMTMOVE=2, DIMTOFL=1, DIMDSEP='.', DIMCLRT='7')))
            self.dstyles[name] = 1
            self.state['dim'] = name

    def write(self):
        E = self.E
        x = 0
        for i, s in enumerate(self.d.sheets):
            for j, v in enumerate(s.views):
                b = v.bb
                for d in v.items:                                # an underlay shown in part still lies there as a whole
                    if not callable(d) and d['k'] == 'under':
                        b = bounds([b[:2], b[2:], d['full'][:2], d['full'][2:]])
                v.at = (0, 0) if i == j == 0 else (math.ceil((x - b[0]) / 1000) * 1000, 0)
                x = v.at[0] + b[2] + max(5000, (b[2] - b[0]) * .3)
                self.items(v.resolved(v.U), *v.at, 1, v.U)
        E('zoom', mode='extents')
        for s in self.d.sheets:
            E('layout.new', name=s.number, viewport=False)
            E('pagesetup', layout=s.number, device='CADCraft PDF', paper=s.paper, landscape=not s.portrait, paperUnits='mm', margins=[0, 0, 0, 0], scale=1,
              plotStyleTable='None' if self.d.plot == 'color' else 'monochrome.ctb')
            E('layout.set', name=s.number)
            for v in s.views:
                self.set(self.layer('viewport'))
                x, y, w, h = (q * s.k for q in v.rect)
                b = v.bb
                vp = E('mview', p1=[x, y], p2=[x + w, y + h])['viewports'][0]
                E('viewport.set', handle=vp, scale=plot_scale(v, s), center=[(b[0] + b[2]) / 2 + v.at[0], (b[1] + b[3]) / 2 + v.at[1]], locked=True)
            E('pspace')
            self.items(s.flat, 0, 0, s.k)
            E('zoom', mode='extents')
        for n in ('Layout1', 'Layout2'):
            E('layout.delete', name=n)
        if self.d.sheets:
            E('layout.set', name=self.d.sheets[0].number)

    def items(self, items, ox, oy, f, U=1, block=False):
        """Writes items moved by ox, oy and multiplied by f; returns the handles."""
        E = self.E
        hs = []
        P = lambda p: [round(p[0] * f + ox, 6), round(p[1] * f + oy, 6)]             # noqa: E731
        for d in sorted(items, key=lambda d: d['z']):
            k = d['k']
            if k == 'raw':
                self.set(self.layer(d['layer']))
                self.dimstyle(U)
                d['fn'](E, U, lambda x, y: P((x, y)))
                self.state.clear()
                continue
            sym = d.get('sym')
            if sym and sym.name not in self.blocks:
                self.block(sym)
            layer = '0' if block else self.layer('base' if d['ghost'] else d['layer'])
            color, lw = d.get('color'), d.get('lw')
            if d['ghost']:
                color, lw = grey(232) if k == 'fill' else None, None
            self.set(layer, color, lw, d.get('ltype'), d.get('lts'))
            if k == 'poly':
                pts = d['pts']
                if len(pts) == 2 and not any(len(p) > 2 and p[2] for p in pts):
                    if math.dist(P(pts[0]), P(pts[1])) < 1e-4:
                        continue
                    r = E('line', points=[P(p) for p in pts])
                else:
                    r = E('pline', vertices=[{'p': P(p), 'bulge': p[2]} if len(p) > 2 and p[2] else P(p) for p in pts], closed=bool(d['closed']))
            elif k == 'under':
                before = {q['name'] for q in E('drawing.inspect')['layers']}
                if not d['pale']:
                    self.set('0')
                r = E('insert', name='BASE-' + ''.join(ch if ch.isalnum() else '-' for ch in Path(d['path']).stem), file=d['path'], at=P(d['at']), scale=d['scale'], explode=not d['pale'])
                if d['pale']:                                    # its layers get names of their own, so the kit's stay as they are
                    for q in E('drawing.inspect')['layers']:
                        if q['name'] not in before and q['name'] != 'Defpoints':
                            E('layer.set', name=q['name'], color=grey(150), lineweight=.09, newName='X-' + q['name'])
                else:
                    self.restyle(self.handles(r), U)
            elif k == 'circle':
                r = E('circle', center=P(d['c']), radius=d['r'] * f)
            elif k == 'arc':
                r = E('arc', center=P(d['c']), radius=d['r'] * f, start=d['a'][0], end=d['a'][1])
            elif k == 'ellipse':
                a, b = d['rx'] * f, d['ry'] * f
                r = E('ellipse', center=P(d['c']), major=[a, 0] if a >= b else [0, b], ratio=min(a, b) / max(a, b))
            elif k == 'spline':
                r = E('spline', fit=[P(p) for p in d['pts']], closed=bool(d['closed']))
            elif k == 'fill':
                edge = [E('pline', vertices=[{'p': P(p), 'bulge': p[2]} if len(p) > 2 and p[2] else P(p) for p in loop], closed=True)['handle'] for loop in d['loops']]
                p = dict(handles=edge, pattern=d['pattern'], associative=False)
                if d['pattern'] != 'SOLID':
                    base = {'ANSI': .6, 'AR-C': .035, 'AR-S': .035}.get(d['pattern'][:4], .5)
                    p.update(scale=base * d.get('size', 1) * (U if f == 1 else f), angle=d.get('angle', 0))
                r = E('hatch', **p)
                E('erase', handles=edge)
                if not block:                                    # HATCH puts itself behind everything; keep the order written here
                    E('draworder', handles=self.handles(r), order='front')
            elif k == 'mask':
                r = E('wipeout', points=[P(p) for p in d['pts']])
            elif k == 'text':
                if d.get('mask'):
                    r = E('wipeout', points=[P(p) for p in text_box(d, d['h'] * .35)])
                    hs += self.handles(r)
                s = d['s'].replace('\\', '\\\\').replace('{', '\\{').replace('}', '\\}').replace('\n', '\\P')
                self.set(layer, d.get('color'), None, None)
                r = E('mtext', at=P((d['x'], d['y'])), text=s, height=d['h'] * f, attach=self.ATTACH[d['a']], rotation=d.get('rot', 0), style='KR-B' if d.get('bold') else 'KR')
            elif k == 'insert':
                r = E('insert', name=sym.name, at=P(d['at']), scale=[d['sx'] * f, d['sy'] * f], rotation=d['rot'])
            elif k == 'leader':
                self.dimstyle(U)
                pts = [P(p) for p in d['pts']]
                if d['dot']:
                    r = E('pline', vertices=pts)
                    hs += self.handles(r)
                    r = E('donut', center=pts[0], inside=0, outside=1.2 * U)
                else:
                    r = E('leader', points=pts)
            elif k == 'dim':
                self.dimstyle(U)
                p = dict(p1=P(d['p1']), p2=P(d['p2']), at=P(d['at']))
                if d['text']:
                    p['text'] = str(d['text']).replace('Ø', '%%c')
                if d['t'] == 'ang':
                    p.pop('text', None)
                    r = E('dimangular', vertex=P(d['vertex']), **p)
                elif d['rot'] % 90:
                    r = E('dimaligned', **p)
                else:
                    r = E('dimlinear', rotation=d['rot'], **p)
                if d['moved']:
                    E('dimtedit', handles=[r['handle']], at=P(d['mid']))
            elif k == 'image':
                r = E('imageattach', path=os.path.abspath(d['path']), at=P(d['at']), width=d['w'] * f)
            hs += self.handles(r)
        return hs

    @staticmethod
    def handles(r):
        return r.get('handles') or ([r['handle']] if r.get('handle') else []) if isinstance(r, dict) else []

    def restyle(self, handles, U):
        """Received dimensions and texts in the kit's style: one font, dimension type sized for this sheet."""
        E = self.E
        self.dimstyle(U)
        mine = set(handles)
        for kind in ('Dimension', 'Text', 'MText'):
            hs, at = [], 0
            while True:
                q = E('entities', type=kind, limit=5000, offset=at)
                hs += [e['handle'] for e in q['entities'] if e['handle'] in mine]
                at += q['returned']
                if not q['returned'] or at >= q['count']:
                    break
            if hs:
                E('properties.set', handles=hs, **({'dimStyle': f'KR-{U:g}', 'clearOverrides': True} if kind == 'Dimension' else {'style': 'KR'}))

    def block(self, sym):
        self.blocks[sym.name] = 1
        for q in sym.items:                                      # inner symbols first
            if q.get('sym') and q['sym'].name not in self.blocks:
                self.block(q['sym'])
        hs = self.items(sym.items, 0, 0, 1, 1, block=True)
        self.E('-block', name=sym.name, base=[0, 0], handles=hs, keep='delete', description=sym.label)

    def plot(self, pdf, png, dpi):
        E, d = self.E, self.d
        font = E.font if E.font and 'Malgun' not in E.font else None
        if font:                                                 # the plot needs a bold face that exists here; the saved drawing keeps 맑은 고딕
            E('style', name='KR-B', font=font + ' Bold')
        out = []
        with tempfile.TemporaryDirectory() as t:
            parts = []
            for i, s in enumerate(d.sheets):
                p = Path(t) / f'{i:03}.pdf'
                E('plot', path=str(p), layout=s.number)
                parts.append(p)
            if pdf:
                whole = Path(f'{d.path}.pdf')
                if len(parts) == 1:
                    whole.write_bytes(parts[0].read_bytes())
                    out.append(whole)
                elif join_pdf(parts, whole):
                    out.append(whole)
                else:
                    for s, p in zip(d.sheets, parts):
                        q = Path(f'{d.path}-{s.number}.pdf')
                        q.write_bytes(p.read_bytes())
                        out.append(q)
            if png:
                for s, p in zip(d.sheets, parts):
                    out += to_png(p, Path(f'{d.path}-{s.number}.png'), dpi or min(200, round(3300 / max(s.W, s.H) * 25.4)))
        return out


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'cmd':
        describe(sys.argv[2])
    elif len(sys.argv) > 2 and sys.argv[1] == 'open':
        show(sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == 'symbols':
        from catalogue import catalogue
        catalogue(sys.argv[2] if len(sys.argv) > 2 else 'out')
    else:
        print(__doc__)
