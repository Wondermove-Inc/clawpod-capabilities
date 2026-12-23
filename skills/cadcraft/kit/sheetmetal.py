"""Bent sheet metal: flat length, bend lines, flat pattern for the laser and the side profile, from the outside sizes.

    b = Bent([40, 600, 100], width=1200, t=1.5, r=1.5, turn=(90, 90))      # outside sizes along the section, bends between them
    b.flat, b.lines                                                       # 734.79, [bend line positions from the start edge]
    b.pattern(v, holes=[(1, 600, 550, 35)], corner=10)                    # flange 0,1,2…, x, y from that flange's outside edge, diameter
    b.profile(v2)                                                         # side view with its outside dimensions
    s.table(**b.table()); d.save(); d.cut_file(v)                         # CUT and BEND layers at 1:1

turn: degrees each bend turns the sheet, + to the left of the way walked, - to the right: (90, 90) is a U, (-90, 90) a Z.
Outside sizes run to the sharp outer corner. K and the real inside radius belong to the shop's tools: name them as assumed.
"""
import math


class Bent:
    def __init__(self, sizes, width, t, r=None, k=.44, turn=90):
        n = len(sizes) - 1
        self.sizes, self.width, self.t, self.r, self.k = list(map(float, sizes)), width, t, t if r is None else r, k
        self.turn = [turn] * n if isinstance(turn, (int, float)) else list(turn)
        if len(self.turn) != n or any(not 0 < abs(a) < 180 for a in self.turn):
            raise ValueError(f'치수 {n + 1}개에는 굽힘 각도 {n}개(0보다 크고 180보다 작은 각)가 필요합니다.')
        rad = [math.radians(abs(a)) for a in self.turn]
        self.ba = [a * (self.r + k * t) for a in rad]             # bend allowance: length of the neutral line in the bend
        self.back = [(self.r + t) * math.tan(a / 2) for a in rad]     # outside setback: corner to the start of the bend
        self.bd = [2 * s - a for s, a in zip(self.back, self.ba)]      # deduction per bend
        self.flat = sum(self.sizes) - sum(self.bd)
        self.lines = [self.y(i + 1, 0) + self.bd[i] - self.back[i] + self.ba[i] / 2 for i in range(n)]
        self.straight = [q - (self.back[i - 1] if i else 0) - (self.back[i] if i < n else 0) for i, q in enumerate(self.sizes)]
        if min(self.straight) < 0:
            raise ValueError('굽힘 반경에 비해 너무 짧은 면이 있습니다: ' + ', '.join(f'{q:g}' for q, s in zip(self.sizes, self.straight) if s < 0))

    def y(self, flange, y):
        """Place on the flat pattern of a point y mm from the outside edge (corner) where that flange starts."""
        return sum(q - b for q, b in zip(self.sizes[:flange], self.bd)) + y

    def pattern(self, v, holes=(), corner=0, notes=True):
        """Flat pattern in view v: outline and holes on CUT, bend lines on BEND, with dimensions. holes: (flange, x, y, diameter)."""
        v.rect(0, 0, self.width, self.flat, r=corner, layer='CUT')
        for f, x, y, dia in holes:
            v.circle(x, self.y(f, y), dia / 2, layer='CUT')
            v.cross(x, self.y(f, y), dia / 2)
        for i, y in enumerate(self.lines):
            v.line((0, y), (self.width, y), layer='BEND')
            if notes:
                v.leader(self.width * .12, y, f'절곡 {i + 1}: {abs(self.turn[i]):g}° {"위로" if self.turn[i] > 0 else "아래로"}, 내측 R{self.r:g}', (8, 6))
        v.dims('S', [0, *sorted({h[1] for h in holes}), self.width], overall=True)
        v.dims('W', [0, *self.lines, self.flat], overall=True)
        if holes:
            v.dims('E', [0, *sorted({round(self.y(h[0], h[2]), 4) for h in holes}), self.flat])

    def profile(self, v, base=None):
        """Side view, the longest flange (or base) lying flat, dimensioned with the outside sizes."""
        base = self.sizes.index(max(self.sizes)) if base is None else base
        a = -math.radians(sum(self.turn[:base]))
        p, h = (0.0, 0.0), self.t / 2
        left, right, corners, ways, hubs = [], [], [], [], []
        go = lambda p, a, s: (p[0] + math.cos(a) * s, p[1] + math.sin(a) * s)                                     # noqa: E731
        side = lambda p, a, s: (p[0] - math.sin(a) * s, p[1] + math.cos(a) * s)                                   # noqa: E731
        for i, s in enumerate(self.straight):
            q = go(p, a, s)
            ways.append(a)
            if i == 0:
                left.append(side(p, a, h))
                right.append(side(p, a, -h))
            if i == len(self.turn):
                left.append(side(q, a, h))
                right.append(side(q, a, -h))
                break
            sg = 1 if self.turn[i] > 0 else -1
            th = math.radians(self.turn[i])
            m = side(q, a, sg * (self.r + h))                    # centre of the bend
            end = side(m, a + th, -sg * (self.r + h))
            bulge = math.tan(th / 4)
            for face, k in ((left, h), (right, -h)):
                face += [(*side(q, a, k), bulge), side(end, a + th, k)]
            hubs.append(m)
            corners.append(go(side(q, a, -sg * h), a, self.back[i]))
            p, a = end, a + th
        loop, back = list(left), right[::-1]                     # walk back along the other face: each bulge moves to its other end, reversed
        for j, q in enumerate(back):
            nxt = back[j + 1] if j + 1 < len(back) else None
            loop.append((*q[:2], -nxt[2]) if nxt and len(nxt) > 2 else q[:2])
        v.poly(loop, layer='part')
        for i, L in enumerate(self.sizes):
            near = i if i < len(self.turn) else i - 1            # dimension on the outer side of a bend this flange ends in
            sg = 1 if not self.turn or self.turn[near] > 0 else -1
            c = corners[i - 1] if i else side((0, 0), ways[0], -sg * h)
            v.dim(c, go(c, ways[i], L), off=-sg * 9, rot=round(math.degrees(ways[i]), 6))
        if corners:
            (mx, my), (cx, cy) = hubs[0], corners[0]
            q = math.dist(hubs[0], corners[0])
            ux, uy = (cx - mx) / q, (cy - my) / q                # from the outer side, between the dimensions of the two flanges
            v.leader(mx + ux * (self.r + self.t), my + uy * (self.r + self.t), f'내측 R{self.r:g}', (ux * 15, uy * 15))

    def table(self):
        """Rows for s.table: what the flat length was worked out with."""
        rows = [['판 두께 t', f'{self.t:g}'], ['내측 굽힘 R', f'{self.r:g}'], ['K 계수(가정)', f'{self.k:g}']]
        rows += [[f'절곡 {i + 1}: {abs(a):g}°', f'위치 {y:.2f}, 공제 {b:.2f}'] for i, (a, y, b) in enumerate(zip(self.turn, self.lines, self.bd))]
        return dict(rows=rows + [['전개 크기', f'{self.width:g} × {self.flat:.2f}']], header=['항목', '값(mm)'], title='전개 계산')
