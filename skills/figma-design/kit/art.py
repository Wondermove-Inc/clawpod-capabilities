"""Drawn pictures: objects on a 100 x 100 grid, portraits, landscapes, maps and patterns. All vectors in the theme's art colours, so a theme change recolours them."""
import math
import random
import re

# shapes: ('r', x, y, w, h, radius, colour) ('o', cx, cy, rx, ry, colour) ('p', path, colour) ('l', path, colour, weight). Ground line at y = 94.
# colours: 1 sky, 2 sun, 3 main, 4 deep, 5 light, 6 spark
S, SUN, M, D, L, K = 'art1', 'art2', 'art3', 'art4', 'art5', 'art6'
OBJECTS = {
    'cup': [('l', 'M68 52C88 50 88 78 66 76', M, 7), ('p', 'M20 44H74V66C74 84 64 92 47 92S20 84 20 66Z', M), ('p', 'M20 44H34V90C25 86 20 78 20 66Z', D), ('o', 47, 44, 27, 6, L), ('o', 47, 45, 22, 4, D), ('l', 'M38 32C32 25 44 21 38 13M54 32C48 25 60 21 54 13', S, 4)],
    'bread': [('p', 'M10 62C6 40 24 30 34 34C40 24 60 24 66 34C78 28 96 40 90 62C90 84 82 92 50 92S10 84 10 62Z', M), ('p', 'M10 62C10 84 18 92 50 92S90 84 90 62C84 78 70 82 50 82S16 78 10 62Z', D), ('l', 'M30 44C34 52 34 58 32 66M50 40C54 50 54 58 52 68M70 44C73 52 73 58 70 66', L, 5)],
    'plant': [('p', 'M50 62C46 40 34 28 14 26C16 48 30 60 50 62Z', M), ('p', 'M50 58C50 32 62 14 86 10C88 36 74 54 50 58Z', M), ('p', 'M50 58C58 42 68 28 86 10C88 36 74 54 50 58Z', D), ('l', 'M50 72V54', D, 4), ('p', 'M30 66H70L65 94H35Z', K), ('r', 27, 62, 46, 9, 2, SUN)],
    'books': [('r', 12, 78, 72, 15, 3, D), ('r', 16, 81, 64, 9, 1, L), ('r', 20, 62, 66, 15, 3, K), ('r', 24, 65, 58, 9, 1, L), ('p', 'M30 60L36 22L52 25L46 60Z', M), ('l', 'M39 32L47 33.5', L, 3), ('r', 54, 26, 14, 34, 2, SUN), ('r', 57, 32, 8, 3, 1, D)],
    'bag': [('l', 'M36 40V28C36 12 64 12 64 28V40', D, 5), ('p', 'M18 36H82L88 94H12Z', M), ('p', 'M18 36H34L32 94H12Z', D), ('o', 58, 66, 13, 13, SUN)],
    'gift': [('r', 16, 46, 68, 48, 4, M), ('r', 10, 34, 80, 16, 4, D), ('r', 43, 34, 14, 60, 0, SUN), ('p', 'M50 34C30 34 22 12 36 10C46 10 50 24 50 34C50 24 54 10 64 10C78 12 70 34 50 34Z', K)],
    'letter': [('r', 8, 28, 84, 62, 6, M), ('p', 'M20 12H80V60L50 74L20 60Z', L), ('l', 'M32 26H68M32 38H68M32 50H54', S, 4), ('p', 'M8 40L50 70L92 40V84Q92 90 86 90H14Q8 90 8 84Z', D), ('p', 'M10 88L42 62L50 68L58 62L90 88Q88 90 86 90H14Q11 90 10 88Z', M)],
    'house': [('r', 20, 46, 60, 48, 2, L), ('p', 'M8 50L50 12L92 50L84 56L50 26L16 56Z', K), ('r', 60, 14, 10, 18, 1, D), ('p', 'M42 94V70A8 8 0 0 1 58 70V94Z', M), ('r', 26, 54, 12, 14, 2, SUN), ('r', 62, 54, 12, 14, 2, SUN)],
    'shop': [('r', 14, 36, 72, 58, 2, L), ('r', 14, 20, 72, 14, 2, D), ('p', 'M10 34H90L94 50A7 7 0 0 1 80 50A7 7 0 0 1 66 50A7 7 0 0 1 50 50A7 7 0 0 1 34 50A7 7 0 0 1 20 50A7 7 0 0 1 6 50Z', K), ('r', 22, 62, 32, 22, 2, SUN), ('r', 62, 62, 16, 32, 2, M), ('l', 'M22 88H54', D, 3)],
    'tower': [('r', 12, 40, 30, 54, 2, S), ('r', 34, 14, 34, 80, 2, M), ('r', 60, 52, 28, 42, 2, D), *[('r', 41 + 12 * i, 22 + 13 * j, 7, 7, 1, L if (i + j) % 3 else SUN) for i in range(2) for j in range(5)], *[('r', 18, 48 + 12 * j, 10, 4, 1, L) for j in range(3)], *[('r', 72, 60 + 11 * j, 10, 4, 1, SUN) for j in range(3)]],
    'tree': [('r', 46, 58, 8, 36, 2, D), ('o', 50, 38, 28, 30, M), ('p', 'M50 8A28 30 0 0 1 50 68A40 40 0 0 0 50 8Z', D)],
    'pine': [('r', 46, 74, 8, 20, 1, D), ('p', 'M50 6L76 44H64L84 78H16L36 44H24Z', M), ('p', 'M50 6L76 44H64L84 78H50Z', D)],
    'car': [('p', 'M22 56L32 36Q34 32 39 32H63Q67 32 70 35L82 56Z', S), ('p', 'M6 62Q6 54 15 54H84Q94 55 94 66V80H6Z', M), ('r', 6, 74, 88, 8, 2, D), ('l', 'M52 34V54', M, 4), ('o', 26, 82, 11, 11, D), ('o', 26, 82, 4.5, 4.5, L), ('o', 74, 82, 11, 11, D), ('o', 74, 82, 4.5, 4.5, L), ('r', 87, 62, 7, 6, 2, SUN)],
    'truck': [('r', 4, 30, 58, 50, 4, M), ('p', 'M62 44H80Q84 44 86 48L96 64V80H62Z', D), ('p', 'M68 50H79L87 64H68Z', S), ('r', 4, 74, 92, 6, 0, D), ('o', 24, 82, 11, 11, D), ('o', 24, 82, 4.5, 4.5, L), ('o', 78, 82, 11, 11, D), ('o', 78, 82, 4.5, 4.5, L), ('l', 'M14 44H40M14 54H30', L, 4)],
    'bike': [('o', 24, 74, 19, 19, D), ('o', 24, 74, 15, 15, L), ('o', 76, 74, 19, 19, D), ('o', 76, 74, 15, 15, L), ('l', 'M24 74L40 46H66L76 74M40 46L50 74H24M50 74L66 46L62 34H72', K, 4.5), ('l', 'M34 40H46', D, 6)],
    'boat': [('p', 'M52 8L86 64H52Z', M), ('p', 'M46 20V64H18Z', S), ('l', 'M49 8V70', D, 4), ('p', 'M8 70H92L80 92H22Z', K), ('p', 'M8 70H92L88 77H12Z', D)],
    'tent': [('p', 'M50 20L94 92H6Z', M), ('p', 'M50 20L94 92H64Z', D), ('p', 'M50 44L66 92H34Z', L), ('l', 'M50 20V10', D, 4), ('p', 'M50 10L66 14L50 19Z', K)],
    'phone': [('r', 26, 6, 48, 88, 9, D), ('r', 30, 11, 40, 78, 5, L), ('r', 35, 18, 30, 26, 4, M), ('l', 'M36 54H62M36 63H54', S, 4), ('r', 35, 74, 30, 9, 4, K)],
    'laptop': [('r', 14, 26, 72, 50, 5, D), ('r', 18, 30, 64, 42, 2, L), ('r', 24, 37, 22, 28, 2, M), ('l', 'M53 41H76M53 50H70M53 59H74', S, 4), ('p', 'M4 78H96L92 88H8Z', D), ('r', 40, 78, 20, 4, 2, S)],
    'clock': [('o', 50, 52, 41, 41, D), ('o', 50, 52, 34, 34, L), ('p', 'M50 52V18A34 34 0 0 1 82 63Z', SUN), ('l', 'M50 30V52L66 62', D, 5), ('o', 50, 52, 4, 4, K)],
    'camera': [('p', 'M34 26L40 14H60L66 26Z', D), ('r', 6, 26, 88, 62, 9, M), ('r', 6, 44, 88, 22, 0, D), ('o', 50, 56, 24, 24, L), ('o', 50, 56, 16, 16, D), ('o', 45, 51, 5, 5, S), ('r', 76, 32, 10, 7, 2, SUN)],
    'mic': [('l', 'M24 48V52C24 86 76 86 76 52V48M50 78V92M34 93H66', D, 5), ('r', 35, 6, 30, 58, 15, M), ('p', 'M50 6A15 15 0 0 1 65 21V49A15 15 0 0 1 50 64Z', D), ('l', 'M35 26H50M35 36H50', L, 3.5)],
    'headphones': [('l', 'M16 64V50C16 6 84 6 84 50V64', D, 8), ('r', 8, 54, 22, 38, 9, M), ('r', 70, 54, 22, 38, 9, M), ('r', 24, 56, 8, 34, 3, K), ('r', 68, 56, 8, 34, 3, K)],
    'ticket': [('p', 'M8 30H92V46A9 9 0 0 0 92 64V80H8V64A9 9 0 0 0 8 46Z', M), ('l', 'M66 36V74', L, 3.5), ('l', 'M20 46H52M20 58H42', L, 5), ('o', 78, 55, 6, 6, SUN)],
    'coin': [('o', 36, 84, 26, 9, D), ('o', 36, 78, 26, 9, SUN), ('o', 36, 72, 26, 9, D), ('o', 36, 66, 26, 9, SUN), ('o', 66, 40, 27, 27, D), ('o', 64, 38, 27, 27, SUN), ('l', 'M54 28L59 48L64 34L69 48L74 28M52 37H76', D, 3.5)],
    'shield': [('p', 'M50 6L88 20V48C88 72 72 88 50 95C28 88 12 72 12 48V20Z', M), ('p', 'M50 6L88 20V48C88 72 72 88 50 95Z', D), ('l', 'M33 50L46 63L69 36', L, 8)],
    'chart': [('r', 8, 10, 84, 66, 5, L), ('r', 8, 10, 84, 10, 4, D), ('r', 20, 50, 11, 18, 1, S), ('r', 37, 42, 11, 26, 1, S), ('r', 54, 34, 11, 34, 1, M), ('r', 71, 27, 11, 41, 1, K), ('l', 'M50 76V84M34 94L50 82L66 94', D, 5)],
    'bulb': [('p', 'M50 6A30 30 0 0 1 66 62V72H34V62A30 30 0 0 1 50 6Z', SUN), ('l', 'M42 70V48L50 40L58 48V70', D, 3), ('r', 34, 72, 32, 8, 2, D), ('r', 37, 82, 26, 6, 2, M), ('r', 42, 89, 16, 5, 2, D)],
    'chair': [('l', 'M28 66L20 94M72 66L80 94', D, 5), ('p', 'M26 14Q26 8 32 8H68Q74 8 74 14L78 58H22Z', M), ('r', 16, 54, 68, 14, 6, K)],
    'lamp': [('r', 47, 34, 6, 56, 0, D), ('r', 30, 88, 40, 6, 3, D), ('p', 'M32 8H68L82 44H18Z', SUN), ('p', 'M32 8H44L38 44H18Z', K)],
    'bottle': [('r', 42, 4, 16, 10, 2, D), ('p', 'M43 14H57V28C66 34 70 40 70 50V88Q70 94 64 94H36Q30 94 30 88V50C30 40 34 34 43 28Z', M), ('r', 30, 54, 40, 24, 0, L), ('l', 'M38 62H62M38 70H54', D, 3.5)],
    'bowl': [('p', 'M30 46C26 26 44 22 46 34C50 18 72 24 68 46Z', K), ('o', 60, 42, 10, 9, SUN), ('p', 'M8 46H92C92 72 76 88 62 90V94H38V90C24 88 8 72 8 46Z', M), ('p', 'M8 46H92C92 51 91 55 90 59H10C9 55 8 51 8 46Z', D)],
    'flag': [('r', 20, 6, 6, 88, 2, D), ('p', 'M26 12C42 4 56 22 84 12V52C56 62 42 44 26 52Z', K)],
    'stars': [('p', 'M50 10L56 44L90 50L56 56L50 90L44 56L10 50L44 44Z', SUN), ('p', 'M82 12L85 25L98 28L85 31L82 44L79 31L66 28L79 25Z', K)],
}
SKIN = ('#F6D3B8', '#EDBE9B', '#D9A27C', '#B97E58')
HAIR = ('#2A1F1B', '#4A3024', '#1C2030', '#8A5A34', '#B9B4AE')


def scale_path(d, k, dx=0, dy=0):
    """Scale and move an absolute SVG path."""
    out = []
    for cmd, args in re.findall(r'([MLHVCSQTAZ])([^MLHVCSQTAZ]*)', d):
        v = [float(x) for x in re.findall(r'-?\d*\.?\d+', args)]
        if cmd == 'H':
            v = [a * k + dx for a in v]
        elif cmd == 'V':
            v = [a * k + dy for a in v]
        elif cmd == 'A':
            v = [x for i in range(0, len(v), 7) for x in (v[i] * k, v[i + 1] * k, v[i + 2], int(v[i + 3]), int(v[i + 4]), v[i + 5] * k + dx, v[i + 6] * k + dy)]
        else:
            v = [a * k + (dy if i % 2 else dx) for i, a in enumerate(v)]
        out.append(cmd + ' '.join(f'{a:.2f}'.rstrip('0').rstrip('.') for a in v))
    return ''.join(out)


def wave(rng, w, base, amp, n=4, floor=None):
    """A smooth closed hill line across w."""
    pts = [(w * i / n, base + rng.uniform(-amp, amp)) for i in range(n + 1)]
    d = f'M0 {pts[0][1]:.1f}'
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        d += f'C{x0 + (x1 - x0) * .45:.1f} {y0:.1f} {x1 - (x1 - x0) * .45:.1f} {y1:.1f} {x1:.1f} {y1:.1f}'
    return d + (f'V{floor}H0Z' if floor else '')


class Art:
    def _shapes(self, shapes, k=1.0, dx=0, dy=0, recolor=None):
        out, c = [], lambda x: (recolor or {}).get(x, x)
        for s in shapes:
            if s[0] == 'r':
                _, x, y, w, h, r, col = s
                out.append(self.rect(round(w * k, 2), round(h * k, 2), c(col), round(r * k, 1), name='면').at(round(x * k + dx, 2), round(y * k + dy, 2)))
            elif s[0] == 'o':
                _, cx, cy, rx, ry, col = s
                out.append(self.oval(round(rx * 2 * k, 2), round(ry * 2 * k, 2), c(col)).at(round((cx - rx) * k + dx, 2), round((cy - ry) * k + dy, 2)))
            elif s[0] == 'p':
                out.append(self.path(scale_path(s[1], k, dx, dy), fill=c(s[2]), name='면'))
            else:
                out.append(self.path(scale_path(s[1], k, dx, dy), stroke=c(s[2]), weight=round(s[3] * k, 2), name='선'))
        return out

    def object(self, name, size=120, recolor=None, shapes=None):
        """One drawn object: see art.OBJECTS for the names. recolor={'art3': 'brand'} changes a colour. shapes=[...] draws your own on the same 100 x 100 grid."""
        if shapes is None and name not in OBJECTS:
            self.warnings.append(f'no drawn object {name!r}: {", ".join(OBJECTS)}')
            name = 'stars'
        return self.free(size, size, self._shapes(shapes or OBJECTS[name], size / 100, recolor=recolor), name=f'그림 {name}', clip=False)

    def level(self, path, w, h, t, full='brand', empty='brandSoft', stroke=None, weight=3):
        """A shape filled up to t (0 to 1) of its height: a drop, a jar, a bag, a battery. path: absolute SVG on a 100 x 100 grid."""
        s, t = min(w, h) / 100, max(0, min(1, t or 0))
        look = self.dark if self.mode == 'dark' else self.light
        n = self.path(scale_path(path, s, (w - 100 * s) / 2, (h - 100 * s) / 2), stroke=stroke, weight=weight, name=f'찬 정도 {t:.0%}')
        n.level = (empty, empty, full, full)
        del n.p['fill']
        n.p['fills'] = [dict(type='linearGradient', stops=[dict(color=look.get(c, c), position=round(p, 4)) for c, p in zip(n.level, (0, 1 - t, 1 - t, 1))], **{'from': [.5, 0], 'to': [.5, 1]})]
        return self.free(w, h, n, name='그림', clip=False)

    def scene(self, w, h, *items, back='circle', ground=True, fill='none', radius=0, seed=1):
        """Objects standing on one ground line in front of a simple shape. items: names, or (name, size, x) with x the centre from 0 to 1. back: circle | arch | sun | blob | none."""
        names = [i if isinstance(i, tuple) else (i, None, None) for i in items]
        gy, n = h * .86, len(names)
        s0 = min(h * .62, w / max(1.35, n * .82))
        kids = []
        r = min(w * .42, h * .44)
        if back == 'circle':
            kids.append(self.oval(round(r * 2), fill=S, name='바탕').at(round(w / 2 - r), round(gy - r * 1.72)))
        elif back == 'arch':
            kids.append(self.path(f'M{w / 2 - r:.1f} {gy}V{gy - r * .75:.1f}A{r:.1f} {r:.1f} 0 0 1 {w / 2 + r:.1f} {gy - r * .75:.1f}V{gy}Z', fill=S, name='바탕'))
        elif back == 'sun':
            kids.append(self.path(f'M{w / 2 - r * 1.15:.1f} {gy}A{r * 1.15:.1f} {r * 1.15:.1f} 0 0 1 {w / 2 + r * 1.15:.1f} {gy}Z', fill=SUN, name='바탕'))
        elif back == 'blob':
            kids.append(self.path(scale_path('M18 30C34 4 70 2 86 26C102 50 92 84 62 90C34 96 6 88 6 62C6 48 10 42 18 30Z', min(w, h) / 100, (w - min(w, h)) / 2, (h - min(w, h)) / 2), fill=S, name='바탕'))
        if ground:
            kids.append(self.rect(round(w * .86), max(2, round(h * .012)), D, 2, name='바닥').at(round(w * .07), round(gy)))
        for i, (name, size, x) in enumerate(names):
            size = size or s0 * (1.0 if i == n // 2 else .72)
            cx = w * (x if x is not None else (i + 1) / (n + 1) if n > 1 else .5)
            kids.append(self.object(name, round(size)).at(round(cx - size / 2), round(gy - size * .94)))
        return self.free(w, h, kids, fill=fill, radius=radius, name='그림', clip=radius != 0)

    def landscape(self, w, h, kind='hills', time='day', seed=3, radius=0, *kids):
        """A layered view. kind: hills | sea | city | forest | field. time: day | dusk | night."""
        rng, out = random.Random(seed), []
        sky, orb = {'day': (S, SUN), 'dusk': (SUN, K), 'night': (D, L)}[time]
        far, mid, near = (S, M, D) if time == 'dusk' else ('#FFFFFF22', '#FFFFFF38', '#07080A') if time == 'night' else (L, M, D)
        r = min(w, h) * .15
        ox, oy = w * rng.uniform(.62, .78), h * rng.uniform(.2, .32)
        out.append(self.oval(round(r * 2), fill=orb, name='해' if time != 'night' else '달').at(round(ox - r), round(oy - r)))
        if time == 'night':
            out += [self.oval(rng.choice((2, 3, 4)), fill=L, name='별').at(round(rng.uniform(0, w)), round(rng.uniform(0, h * .45))) for _ in range(int(w / 26))]
        horizon = h * .56
        if kind == 'city':
            for layer, (c, base, tall) in enumerate(((far, .5, .34), (mid, .62, .42), (near, .74, .3))):
                x = -rng.uniform(0, 20)
                while x < w:
                    bw, bh = w * rng.uniform(.07, .13), h * rng.uniform(tall * .45, tall)
                    out.append(self.rect(round(bw + 1), round(h * (1 - base) + bh), c, 0, name='건물').at(round(x), round(h * base - bh)))
                    if layer == 1:
                        out += [self.rect(round(bw * .16), round(bw * .16), SUN if rng.random() < .3 else far, 0, name='창').at(round(x + bw * (.2 + .32 * i)), round(h * base - bh + bw * (.25 + .4 * j))) for i in range(2) for j in range(int(bh / bw / .45)) if rng.random() < .75]
                    x += bw + w * rng.uniform(0, .02)
        elif kind == 'sea':
            out.append(self.path(wave(rng, w, horizon - h * .02, h * .05, 3, h), fill=far, name='섬'))
            for i, c in enumerate((mid, near)):
                y = horizon + i * h * .2
                out.append(self.path(wave(rng, w, y, h * .012, 6, h), fill=c, name='바다'))
                out += [self.rect(round(w * rng.uniform(.06, .16)), max(2, round(h * .008)), far, 'full', name='물결').at(round(rng.uniform(0, w * .85)), round(y + h * rng.uniform(.05, .17))) for _ in range(5)]
        else:
            for i, c in enumerate((far, mid, near)):
                out.append(self.path(wave(rng, w, horizon + i * h * .15, h * (.10 - i * .02), 3 + i, h), fill=c, name='언덕'))
                if kind == 'forest' and i:
                    n = 7 - i
                    out += [self.object('pine', round(h * (.16 + .07 * i))).at(round(w * (j + rng.uniform(.1, .7)) / n - h * .1), round(horizon + i * h * .15 - h * (.10 + .05 * i))) for j in range(n)]
            if kind == 'field':
                out += [self.path(f'M{w * (.5 + (j - 5) * .02):.0f} {horizon + h * .3:.0f}L{w * (.5 + (j - 5) * .22):.0f} {h}', stroke=mid, weight=max(2, h * .008), name='이랑') for j in range(11)]
        return self.free(w, h, out, *kids, fill=sky, radius=radius, name='풍경', clip=True)

    def pattern(self, w, h, kind='arcs', cell=None, seed=5, colors=(S, M, D, SUN, K), fill=L, quiet=0.0, radius=0):
        """A geometric field for covers, posters and brand pieces. kind: arcs | dots | stripes | waves | blocks. quiet: share of cells left empty."""
        rng, out = random.Random(seed), []
        c = cell or w / 6
        if kind in ('arcs', 'blocks'):
            for j in range(math.ceil(h / c)):
                for i in range(math.ceil(w / c)):
                    if rng.random() < quiet:
                        continue
                    x, y, a, b = i * c, j * c, *rng.sample(list(colors), 2)
                    if kind == 'blocks' or rng.random() < .35:
                        out.append(self.rect(round(c + .5, 1), round(c + .5, 1), a, 0, name='칸').at(round(x, 1), round(y, 1)))
                    q = rng.randrange(4) if kind == 'arcs' else rng.randrange(6)
                    d = [f'M{x} {y}H{x + c}A{c} {c} 0 0 1 {x} {y + c}Z', f'M{x + c} {y}V{y + c}A{c} {c} 0 0 1 {x} {y}Z', f'M{x + c} {y + c}H{x}A{c} {c} 0 0 1 {x + c} {y}Z', f'M{x} {y + c}V{y}A{c} {c} 0 0 1 {x + c} {y + c}Z',
                         f'M{x} {y + c / 2}A{c / 2} {c / 2} 0 0 1 {x + c} {y + c / 2}Z', f'M{x} {y}L{x + c} {y + c}H{x}Z'][q]
                    out.append(self.path(d, fill=b, name='조각'))
        elif kind == 'dots':
            for j in range(math.ceil(h / c)):
                for i in range(math.ceil(w / c)):
                    if rng.random() >= quiet:
                        s = c * rng.choice((.28, .5, .72))
                        out.append(self.oval(round(s, 1), fill=rng.choice(colors)).at(round((i + .5) * c - s / 2, 1), round((j + .5) * c - s / 2, 1)))
        elif kind == 'stripes':
            x = 0
            while x < w:
                s = c * rng.choice((.25, .5, 1))
                out.append(self.rect(round(s, 1), h, rng.choice(colors), 0, name='줄').at(round(x, 1), 0))
                x += s
        else:
            n = max(3, round(h / c))
            out = [self.path(wave(rng, w, h * (i + .4) / n, c * .3, 4, h), fill=colors[i % len(colors)], name='물결') for i in range(n)]
        return self.free(w, h, out, fill=fill, radius=radius, name='무늬', clip=True)

    def face(self, seed=0, size=64, name='인물', bg=None):
        """A drawn portrait. The number picks hair, skin, clothes: the same number is the same person."""
        i = int(seed)
        skin, hair = SKIN[(i // 2) % 3], HAIR[i % 4 if i % 9 != 8 else 4]
        style = i % 6
        cloth, ground = (M, K, D, SUN)[i % 4], bg or (S, L, SUN, S)[i % 4]
        if cloth == ground:
            cloth = D
        back = {1: [('p', 'M24 44C22 12 78 12 76 44V74H24Z', hair)], 3: [('p', 'M22 42C20 8 80 8 78 42C80 60 82 70 76 80H24C18 70 20 60 22 42Z', hair)], 4: [('o', 50, 12, 11, 10, hair)]}.get(style, [])
        front = [('p', 'M29 46C27 24 38 18 52 18C66 18 73 26 71 46C66 40 62 34 58 30C50 38 38 38 29 46Z', hair), ('p', 'M28 46C26 22 40 17 50 17S74 22 72 46C68 38 64 34 50 34S32 38 28 46Z', hair), ('p', 'M28 44C24 26 38 14 52 16C68 12 76 26 72 44C70 36 66 32 60 32C48 34 36 30 28 44Z', hair),
                 ('p', 'M28 48C27 24 40 18 50 18S73 24 72 48C68 40 60 34 50 24C42 34 32 40 28 48Z', hair), ('p', 'M28 44C27 24 38 18 50 18S73 24 72 44C66 34 58 32 50 32S34 34 28 44Z', hair), ('p', 'M27 42C24 18 40 13 50 13S77 18 73 42C74 34 68 30 66 28C58 34 40 34 34 28C30 32 27 36 27 42Z', hair)][style]
        shapes = back + [('p', 'M12 100C12 80 30 74 50 74S88 80 88 100Z', cloth), ('p', 'M42 62H58V76C58 82 42 82 42 76Z', skin), ('p', 'M29 42C29 20 71 20 71 42C71 60 62 70 50 70S29 60 29 42Z', skin), front,
                         ('o', 42, 48, 1.9, 2.2, '#2A1F1B'), ('o', 58, 48, 1.9, 2.2, '#2A1F1B'), ('l', 'M45 57C48 60 52 60 55 57', '#2A1F1B', 1.8)]
        if i % 5 == 2:
            shapes += [('l', 'M35 48A7 7 0 0 1 49 48A7 7 0 0 1 35 48M51 48A7 7 0 0 1 65 48A7 7 0 0 1 51 48M49 47H51', '#2A1F1B', 1.6)]
        n = self.free(size, size, self._shapes(shapes, size / 100), fill=ground, radius='full', name=name, clip=True)
        n.p['cornerRadius'] = 999
        return n

    def map(self, w, h, pins=(), route=None, radius='md', seed=4):
        """A city map: blocks, roads, a park, water. pins: [(x, y, label or None, active?)] with x, y from 0 to 1. route: the indexes of the pins to join along the streets, e.g. [0, 2]."""
        rng = random.Random(seed)
        land, road = 'sunken', 'surface'
        out = [self.path(wave(rng, w, h * .86, h * .05, 3, h), fill='art1', name='물'), self.path(scale_path('M6 8H34V30C28 40 14 40 6 32Z', w / 100), fill='goodSoft', name='공원')]
        xs, ys = [w * v for v in (.16, .40, .63, .86)], [h * v for v in (.22, .48, .74)]
        for x in xs:
            out.append(self.path(f'M{x:.0f} 0L{x + w * .03:.0f} {h}', stroke=road, weight=w * (.035 if x in xs[1:3] else .02), name='길'))
        for y in ys:
            out.append(self.path(f'M0 {y:.0f}L{w} {y - h * .05:.0f}', stroke=road, weight=w * (.035 if y == ys[1] else .02), name='길'))
        out.append(self.path(f'M0 {h * .95:.0f}C{w * .3:.0f} {h * .7:.0f} {w * .5:.0f} {h * .4:.0f} {w} {h * .08:.0f}', stroke=road, weight=w * .045, name='큰길'))
        if route:
            pts = [(pins[i][0] * w, pins[i][1] * h) for i in route]
            d = f'M{pts[0][0]:.0f} {pts[0][1]:.0f}' + ''.join(f'H{x:.0f}V{y:.0f}' for x, y in pts[1:])
            out.append(self.path(d, stroke='brand', weight=5, name='경로'))
        for p in pins:
            x, y, label, on = (list(p) + [None, False])[:4]
            if label:
                bubble = self.row(self.text(label, 'label', 'onInverse' if on else 'ink', weight='bold'), pad=(7, 12), fill='inverse' if on else 'surface', radius='full' if self.radius['btn'] == 999 else 'sm', shadow=1, stroke=None if on else 'line', name=f'핀 {label}')
                width = len(label) * 12.5 + 26
                out.append(bubble.at(round(max(6, min(w - width - 6, x * w - width / 2))), round(y * h - 18)))
            else:
                s = 34 if on else 22
                out.append(self.oval(s, fill='brand' if on else 'accent', stroke=self._c('surface'), strokeWeight=4, strokeAlign='inside', effectStyle='Elevation/1 card', name='핀').at(round(x * w - s / 2), round(y * h - s / 2)))
        return self.free(w, h, out, fill=land, radius=radius, name='지도', clip=True)

