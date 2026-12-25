"""Packages and devices ready for the user's print: can, bottles, jar, tube, carton, pouch, cup, bag, phone, laptop, card.
Each returns a group standing at `at`; .parts by name in the returned dict. art = s.art(...) or a picture file."""
import functools
import inspect
import math
import numpy as np
from mathutils import Vector
from lettering import Art
from shapes import rrect


def in_mm(*lengths):
    """These things are built in millimetres. In a studio that counts in metres or centimetres they come out at the same true size;
    what the caller gives for `lengths` is in the studio's unit, like everything else there."""
    def wrap(fn):
        sig = inspect.signature(fn)

        @functools.wraps(fn)
        def call(s, *a, **k):
            u, mmu, q = s.u, s._mmu, sig.bind(s, *a, **k)
            if abs(mmu - 1) < 1e-9:
                return fn(s, *a, **k)
            for n in lengths:
                if n in q.arguments and q.arguments[n] is not None:
                    v = q.arguments[n]
                    q.arguments[n] = tuple(x * mmu for x in v) if isinstance(v, (tuple, list)) else v * mmu
            s.u, s._mmu = s.mm, 1.
            try:
                return fn(*q.args, **q.kwargs)
            finally:
                s.u, s._mmu = u, mmu
        return call
    return wrap


def _done(s, name, at, pivot=(0, 0, 0), **parts):
    g = s.group(name, *[p for p in parts.values() if p is not None], at=pivot)
    s.put(g, at=(at[0] + pivot[0], at[1] + pivot[1], at[2] + pivot[2]))
    return g, parts


@in_mm('at', 'd', 'h')
def can(s, name='캔', at=(0, 0, 0), art=None, color='#F2F2F0', d=57, h=146, tab='aluminium satin', open_=False):
    """Slim can (57 x 146) or, with d=66, h=122, the wide one. The print runs all the way round: 179 x 112 mm (207 x 90), its middle in front.
    An art without ground lets the metal shine through."""
    r, n = d / 2, d / 2 - 4.2
    body = s.lathe(name + ' 몸', [(0, 6), (r - 9, 5, 4), (r - 5.5, 0, 1.4), (r - 4, 0, 1.4), (r - 1, 5, 4), (r, 9, 6), (r, h - 17, 7), (n, h - 4.2, 5), (n, h - 3, .3), (n + 1.6, h - 2.4, .8), (n + 1.6, h - .4, .7), (n + .4, h, .5),
                                   (n - 1.2, h - .6, .5), (n - 1.8, h - 6, .8), (n - 3, h - 6.4, .6), (n - 4, h - 4.6, .5), (0, h - 4.4)], mat=f'aluminium satin {color}')
    lid = s.lathe(name + ' 뚜껑', [(n - 1.0, h - .5), (n - 1.7, h - 5.9, .8), (n - 3, h - 6.3, .6), (n - 4, h - 4.5, .5), (0, h - 4.3)], mat='aluminium satin')
    ring = s.plate(name + ' 고리', [(-6.5, 0, 6), (-7.6, 11, 5), (-5, 24, 6), (5, 24, 6), (7.6, 11, 5), (6.5, 0, 6)], 1.2, (0, -4, h - 3.6), tab, .5, holes=[[(-4.2, 13.5, 2.4), (-4.4, 21, 3), (4.4, 21, 3), (4.2, 13.5, 2.4)]])
    rivet = s.cyl(name + ' 리벳', 5, 1.1, (0, 3.5, h - 3.2), edge=.5, mat=tab)
    mouth = s.plate(name + ' 입구', [(0 + 7.2 * math.cos(a) * 1.15, -10.5 + 7.2 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 60, endpoint=False)], .25, (0, 0, h - 4.35), 'plastic matt #0A0A0A' if open_ else 'aluminium satin', .1)
    if art is not None:
        s.print(body, art, at=(0, h / 2 - 3.5), w=math.pi * d, wrap='round', finish='metal')
    return _done(s, name, at, body=body, lid=lid, ring=ring, rivet=rivet, mouth=mouth)


@in_mm('at')
def bottle(s, name='병', at=(0, 0, 0), kind='wine', glass=None, art=None, fill=.8, liquid=None, cap=None):
    """kinds: wine 750, soju 360, beer 330, juice 300 (wide neck), dropper 30, perfume 50 (square), pet 500, pump 500. fill = share of the height. art = front label at its own size."""
    P = {  # outer profile, wall, cap (d, h, z), label middle z, default glass, default liquid
        'wine': ([(0, 12), (20, 8, 8), (33, 0, 3), (37.5, 0, 5), (37.5, 196, 36), (14.5, 232, 18), (13.6, 297, .1), (15, 297.2, .6), (15, 304, 1), (13.6, 304.5, .5), (13.2, 312)], 3, None, 95, 'glass green', 'wine #4A0A1C depth 30'),
        'soju': ([(0, 5), (24, 0, 3), (32, 0, 5), (32, 118, 26), (13.5, 158, 14), (12.4, 206, 0)], 2.6, (28, 14, 198), 72, 'glass #9CCBA8', 'water'),
        'beer': ([(0, 5), (24, 0, 3), (30, 0, 5), (30, 128, 26), (13.5, 168, 14), (12.6, 220, .4), (13.6, 221, .5), (13.4, 226, 0)], 2.6, (28, 7, 221), 72, 'glass brown', 'beer #E89A2B depth 60'),
        'juice': ([(0, 4), (24, 0, 3), (32, 0, 6), (32, 100, 22), (19, 124, 9), (18.6, 142, 0)], 2.4, (42, 16, 128), 55, 'glass', 'juice #F0A21E depth 6'),
        'dropper': ([(0, 2), (12, 0, 1.4), (16.5, 0, 2.6), (16.5, 58, 6), (8, 64, 3), (7.5, 73, 0)], 2, (19, 16, 65), 29, 'glass amber', 'oil #E0A24A depth 40'),
        'pet': ([(0, 7), (12, 5, 4), (22, 0, 4), (30, 0, 7), (32, 14, 8), (32, 62, 5), (30.6, 66, 4), (30.6, 124, 4), (32, 128, 6), (32, 146, 26), (13, 186, 12), (12.6, 205, 0)], .9, (30, 15, 193), 95, 'glass', 'water'),
        'pump': ([(0, 3), (22, 0, 2), (38.5, 0, 6), (38.5, 122, 22), (15, 141, 9), (14, 158, 0)], 2.6, None, 55, 'glass amber', 'oil #E8963A depth 90')}
    parts = {}
    if kind == 'perfume':
        gl = glass or 'glass'
        body = s.box(name + ' 유리', 58, 26, 72, r=7, edge=2.4, mat=gl)
        parts['liquid'] = s.box(name + ' 액체', 46.1, 14.1, 60 * fill, (0, 0, 8), r=3.5, edge=1.6, mat=liquid or 'perfume #EFC9A8 depth 60')
        inner = s.box(name + ' 속', 46, 14, 60, (0, 0, 8.05), r=3.5, edge=1.6)
        s.cut(body, inner)
        s.paint(body, gl)
        parts['collar'] = s.cyl(name + ' 목', 17, 5, (0, 0, 71.6), edge=.8, mat='gold satin')
        parts['cap'] = s.box(name + ' 뚜껑', 24, 24, 30, (0, 0, 76.6), r=4, edge=1.2, mat=cap or 'plastic gloss #141414')
        lab, r = 34, None
    else:
        prof, wall, c, lab, gl, li = P[kind]
        top = prof[-1][1]
        body = s.lathe(name + ' 유리', prof, mat=glass or gl, wall=wall)
        if fill:
            parts['liquid'] = s.fill(body, top * fill, liquid or li)
        if c:
            d, h, z = c
            rib = [(d / 2 + (.28 if i % 2 else 0), z + 1 + i * (h - 3) / 40) for i in range(41)] if kind == 'dropper' else []
            parts['cap'] = s.lathe(name + ' 뚜껑', [(d / 2 - 1.2, z), (d / 2, z, .4)] + rib + [(d / 2, z + h, 1.2), (0, z + h)], mat=cap or {'soju': 'aluminium satin #2E8B57', 'beer': 'gold satin', 'juice': 'plastic matt #FFFFFF', 'pet': 'plastic gloss #FFFFFF', 'dropper': 'plastic matt #17181A'}[kind])
        if kind == 'dropper':
            parts['bulb'] = s.lathe(name + ' 고무', [(0, 81), (6.5, 81, .5), (6.8, 100, 6), (0, 105)], mat='rubber #1B1B1D')
            parts['pipe'] = s.cyl(name + ' 관', 5, 58, (0, 0, 9), mat='glass')
        if kind == 'wine':
            parts['cap'] = s.lathe(name + ' 캡슐', [(15.7, 244), (15.7, 313, 1.2), (0, 313.6)], mat=cap or 'foil satin #7A1F2B')
        if kind == 'pump':
            parts['cap'] = s.lathe(name + ' 캡', [(0, 142), (16.2, 142, .6), (16.4, 143)] + [(16.4 + (.35 if i % 2 else 0), 143 + i * .5) for i in range(1, 34)] + [(16.2, 160.5, 1.2), (10, 161.5, .8), (10, 165, 1), (0, 165)], mat=cap or 'plastic matt #17181A')
            parts['stem'] = s.cyl(name + ' 대', 7, 22, (0, 0, 160), mat=cap or 'plastic gloss #17181A')
            head = s.lathe(name + ' 헤드', [(0, 180), (9, 180, 1.2), (9.2, 191, 2.5), (0, 192.5)], mat=cap or 'plastic matt #17181A')
            nozzle = s.tube(name + ' 노즐', [(0, 0, 187), (0, -14, 187.5), (0, -30, 186), (0, -39, 180.5)], 7.5, mat=cap or 'plastic matt #17181A')
            parts['head'] = s.put(s.group(name + ' 펌프', head, nozzle, at=(0, 0, 160)), turn=-58)
    if art is not None:
        s.print(body, art, at=(0, lab), finish='sticker')
    liq = parts.get('liquid')
    if liq is not None and liq.parent == body:
        parts['liquid'] = None
    g, p = _done(s, name, at, body=body, **parts)
    p['liquid'] = liq
    return g, p


@in_mm('at', 'd', 'h')
def jar(s, name='단지', at=(0, 0, 0), d=66, h=48, art=None, mat='ceramic', lid='aluminium satin', cream='plastic soft #FFF9EF'):
    """Cream jar with a screw lid. parts['lid'] can be lifted: s.move(p['lid'], ...)."""
    r = d / 2
    b = s.lathe(name + ' 병', [(0, 0), (r, 0, 7), (r, h * .72, 3), (r - 4, h * .74, 1.5), (r - 4, h * .96)], mat=mat, wall=6)
    c = None
    if cream:                                                             # smoothed with a spatula: one soft spiral up to a small peak
        R, z0, m, k = r - 9.6, h * .885, 44, 120
        v = [(0, 0, z0 + 2.6)] + [(q * math.cos(a), q * math.sin(a), z0 + 2.6 * math.exp(-(q / R / .22) ** 2) + 1.7 * math.cos(2.4 * math.pi * 2 * q / R - a) * math.sin(math.pi * min(1, q / R)) ** .8)
                                  for q in np.linspace(R / m, R, m) for a in np.linspace(0, 2 * math.pi, k, endpoint=False)]
        f = [(0, 1 + i, 1 + (i + 1) % k) for i in range(k)] + [(1 + j * k + i, 1 + (j + 1) * k + i, 1 + (j + 1) * k + (i + 1) % k, 1 + j * k + (i + 1) % k) for j in range(m - 1) for i in range(k)]
        c = s.mesh(name + ' 크림', v, f, cream, smooth=80)
        c.parent = b
    l = s.lathe(name + ' 뚜껑', [(r - 1, h * .76), (r, h * .76, .5), (r, h * 1.22, 2.2), (0, h * 1.22)], mat=lid)
    if art is not None:
        s.print(b, art, at=(0, h * .37))
    g, p = _done(s, name, at, body=b, lid=l)
    p['cream'] = c
    return g, p


@in_mm('at', 'd', 'h')
def tube(s, name='튜브', at=(0, 0, 0), d=40, h=150, art=None, mat='plastic matt #F4F2EE', cap='plastic matt #FFFFFF'):
    """Cosmetic tube standing on its cap, crimped at the top."""
    secs = [(22, d, d, 2)] + [(22 + (h - 28) * t, d * (1 + .5 * t ** 2.2 * .55), max(d * (1 - t ** 1.7), 1.2), 2 + 2 * t) for t in np.linspace(.04, 1, 30)] + [(h, d * 1.275, 1.1, 6)]
    b = s.loft(name + ' 몸', secs, mat=mat)
    ribs = [s.box(name + ' 주름', d * 1.27, 1.7, .5, (0, 0, h - 5 + i * 1.3), edge=.2, mat=mat) for i in range(4)]
    c = s.cyl(name + ' 뚜껑', d * .98, 22, edge=1.4, mat=cap)
    if art is not None:
        s.print(b, art, at=(0, h * .56), wrap='flat')
    return _done(s, name, at, body=b, cap=c, **{f'r{i}': r for i, r in enumerate(ribs)})


@in_mm('at', 'size')
def carton(s, name='상자', at=(0, 0, 0), size=(80, 40, 150), front=None, side=None, top=None, back=None, mat='paper coated #FFFFFF', inside='paper #F2EFE8', open_=0):
    """Folding box of thin board with sharp, slightly soft folds. front/back/side/top = art or picture filling that face. open_ = lid angle in degrees;
    parts['lid'] turns on its back edge: s.turn(p['lid'], (1, 2), (-110, 0, 0))."""
    w, d, h = size
    t = .5
    parts = {}

    def panel(key, W, H, art, sd):
        o = s.plate(f'{name} {key}', rrect(W, H, .25), t, mat=mat, edge=.18)
        if art is not None:
            s.print(o, art, w=W, side='top', finish='gloss' if 'coated' in mat else 'matt')
        s.put(o, **sd)
        parts[key] = o
        return o
    panel('front', w, h, front, dict(at=(0, -d / 2, h / 2), turn=(90, 0, 0)))
    panel('back', w, h, back, dict(at=(0, d / 2, h / 2), turn=(90, 0, 180)))
    panel('left', d, h, side, dict(at=(-w / 2, 0, h / 2), turn=(90, 0, -90)))
    panel('right', d, h, side, dict(at=(w / 2, 0, h / 2), turn=(90, 0, 90)))
    panel('bottom', w - .4, d - .4, None, dict(at=(0, 0, 0)))
    l = s.plate(name + ' lid', rrect(w, d, .25), t, (0, 0, h), mat, .18)
    if top is not None:
        s.print(l, top, w=w, side='top')
    f = s.plate(name + ' 날개', [(-w / 2 + .6, 0), (w / 2 - .6, 0), (w / 2 - 2.5, -13, 6), (-w / 2 + 2.5, -13, 6)], t, mat=mat, edge=.18)
    s.put(f, at=(0, -d / 2 + .7, h + .1), turn=(90, 0, 0))
    parts['lid'] = s.group(name + ' 뚜껑', l, f, at=(0, d / 2, h + t / 2))
    if open_:
        s.put(parts['lid'], turn=(-open_, 0, 0))
    return _done(s, name, at, **parts)


@in_mm('at', 'w', 'h', 'd')
def pouch(s, name='파우치', at=(0, 0, 0), w=130, h=200, d=62, art=None, back=None, mat='plastic matt #F2F0EB', seed=2, zip_=True):
    """Stand-up pouch, filled, with welded edges, a gusset at the foot and the small creases of real film. art fills the front."""
    rnd = np.random.default_rng(seed)
    nx, nz = 120, 180
    X, Z = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(0, 1, nz))
    A = np.clip((.93 - np.abs(X)) / .93, 0, 1)                          # flat weld, then the belly
    k = np.clip(Z / .8, 0, 1)
    seam = (1 - (1 - A) ** (2.6 - .8 * k)) ** (.62 + .25 * k)             # wide and round at the foot, slimmer at the top
    fall = np.clip((.80 - Z) / .80, 0, 1) ** .62
    full = seam * fall * (1 - .10 * np.exp(-Z / .05))
    crease = np.zeros_like(X)
    for _ in range(26):                                                  # creases run in from the welded edges and up to the seal
        side, z0, ang, wd, am = rnd.choice([-1, 1]), rnd.uniform(.05, .95), rnd.uniform(-.7, .7), rnd.uniform(.006, .02), rnd.uniform(.2, 1)
        u = (1 - side * X)
        crease += am * np.exp(-((Z - z0 - ang * u * .35) / wd) ** 2) * np.exp(-u / .22) * np.clip(u / .06, 0, 1)
    for _ in range(16):
        x0, ang, wd, am = rnd.uniform(-.8, .8), rnd.uniform(-.25, .25), rnd.uniform(.012, .04), rnd.uniform(.2, .8)
        u = np.clip(.88 - Z, 0, 1)
        crease += am * np.exp(-((X - x0 - ang * u) / wd) ** 2) * np.exp(-u / .12) * (Z < .88)
    y = d / 2 * full + 1.1 * crease * (full > .02)
    if zip_:
        y += .8 * np.exp(-((Z - .845) / .004) ** 2) + .8 * np.exp(-((Z - .858) / .004) ** 2)
    half = w / 2 * (1 - .06 * np.clip(full * np.clip(1 - np.abs(X), 0, 1), 0, 1).max(1, keepdims=True))
    vx, vz = X * half, Z * h
    parts = {}
    v, f = [], []
    for sign in (-1, 1):
        k = len(v)
        v += list(zip(vx.ravel(), (sign * (y + .15)).ravel(), vz.ravel()))
        q = [(k + j * nx + i, k + j * nx + i + 1, k + (j + 1) * nx + i + 1, k + (j + 1) * nx + i) for j in range(nz - 1) for i in range(nx - 1)]
        f += q if sign < 0 else [t[::-1] for t in q]
    m = nx * nz
    f += [(i + 1, i, m + i, m + i + 1) for i in range(nx - 1)] + [((nz - 1) * nx + i, (nz - 1) * nx + i + 1, m + (nz - 1) * nx + i + 1, m + (nz - 1) * nx + i) for i in range(nx - 1)]
    for e in (0, nx - 1):
        f += [(j * nx + e, (j + 1) * nx + e, m + (j + 1) * nx + e, m + j * nx + e) if e == 0 else ((j + 1) * nx + e, j * nx + e, m + j * nx + e, m + (j + 1) * nx + e) for j in range(nz - 1)]
    b = s.mesh(name + ' 봉투', v, f, mat, smooth=60)
    if art is not None:
        s.print(b, art, at=(0, h / 2), w=w, side='front', wrap='flat')
    if back is not None:
        s.print(b, back, at=(0, h / 2), w=w, side='back', wrap='flat')
    return _done(s, name, at, body=b)


@in_mm('at', 'd', 'h')
def cup(s, name='종이컵', at=(0, 0, 0), art=None, d=(58, 84), h=110, mat='paper #FFFFFF', lid='plastic matt #FFFFFF', sleeve=None, fill=None):
    """Paper cup; art runs round. sleeve = colour of a cardboard band. lid=None shows the drink: fill='coffee #3A1E10 depth 6'."""
    a, b = d[0] / 2, d[1] / 2
    c = s.lathe(name + ' 컵', [(0, 3), (a - 1.5, 3), (a - 1.2, 0), (a, 0, .3), (b, h - 2.6), (b + 1.2, h - 2.4, .9), (b + 1.2, h, 1), (b, h)], mat=mat, wall=.9)
    p = {'body': c}
    liq = s.fill(c, h * .82, fill) if fill and not lid else None
    if lid:
        p['lid'] = s.lathe(name + ' 뚜껑', [(b + 2, h - 5), (b + 2.2, h + .6, .8), (b - 1, h + 1.6, .6), (b - 2.5, h + 10, 1.2), (b - 5, h + 10.4, .8), (b - 7, h + 6, 1), (0, h + 6)], mat=lid)
    if sleeve:
        k = (b - a) / h
        p['sleeve'] = s.lathe(name + ' 슬리브', [(a + k * h * .3 + .5, h * .3), (a + k * h * .3 + 1.6, h * .3, .3), (a + k * h * .78 + 1.6, h * .78, .3), (a + k * h * .78 + .5, h * .78)], mat=f'kraft {sleeve}')
    if art is not None:
        s.print(p.get('sleeve', c), art, at=(0, h * .54 if sleeve else h * .5), wrap='round')
    g, p = _done(s, name, at, **p)
    p['drink'] = liq
    return g, p


@in_mm('at', 'size')
def bag(s, name='쇼핑백', at=(0, 0, 0), size=(240, 100, 300), art=None, mat='paper #FFFFFF', cord='cotton #2A2A2A'):
    """Paper shopping bag with folded sides and cord handles."""
    w, d, h = size
    t = .7
    fr = s.plate(name + ' 앞', rrect(w, h, .3), t, mat=mat, edge=.2)
    if art is not None:
        s.print(fr, art, w=art.w * art.u / s.u if isinstance(art, Art) else w * .6, side='top')
    ba = s.plate(name + ' 뒤', rrect(w, h, .3), t, mat=mat, edge=.2)
    s.put(fr, at=(0, -d / 2, h / 2), turn=(90, 0, 0))
    s.put(ba, at=(0, d / 2, h / 2), turn=(90, 0, 180))
    parts = dict(front=fr, back=ba, floor=s.box(name + ' 바닥', w - 1, d - 1, .6, mat=mat))
    for k in (-1, 1):                                                    # sides fold inwards a little towards the top
        v = [(k * w / 2, y, z) for y, z in ((-d / 2, 0), (d / 2, 0), (d / 2, h), (-d / 2, h))] + [(k * w / 2, 0, h * .28), (k * (w / 2 - d * .16), 0, h)]
        parts[f'side{k}'] = s.mesh(name + ' 옆', v, [(0, 1, 4), (1, 2, 5, 4), (4, 5, 3, 0)], mat, smooth=0)
        x = w * .17
        parts[f'cord{k}'] = s.tube(name + ' 끈', [(-x, k * (d / 2 - 1), h - 22), (-x, k * (d / 2 + 1), h + 8), (-x * .7, k * (d / 2 + 6), h + 62), (0, k * (d / 2 + 8), h + 84), (x * .7, k * (d / 2 + 6), h + 62), (x, k * (d / 2 + 1), h + 8), (x, k * (d / 2 - 1), h - 22)], 4, mat=cord)
    return _done(s, name, at, **parts)


@in_mm('at', 'size')
def phone(s, name='휴대폰', at=(0, 0, 0), screen=None, size=(71.5, 149.6, 7.9), body='titanium satin #3A3B3E', stand=True, turn=0, tilt=0, glow=1.):
    """Screen picture best 1170 x 2532. stand=True upright facing the camera; False lying on its back. parts['screen'] carries the picture."""
    w, h, t = size
    frame = s.plate(name + ' 틀', rrect(w, h, 11), t, mat=body, edge=1.6)
    glass = s.plate(name + ' 유리', rrect(w - 1.6, h - 1.6, 10.3), .5, (0, 0, t - .22), 'plastic gloss #050506', .3)
    sc = s.plate(name + ' 화면', rrect(w - 4.6, h - 4.6, 8.8), .12, (0, 0, t + .24), 'plastic gloss #050506', .02)
    if screen is not None:
        s.print(sc, screen, w=w - 4.6, side='top', finish='screen')
    cam = s.plate(name + ' 카메라', rrect(18, 5.2, 2.6, (0, h / 2 - 8.4)), .06, (0, 0, t + .35), 'flat #000000', .01)
    keys = [s.box(name + ' 버튼', .9, L, 2.6, (k * (w / 2 + .1), y, t / 2 - 1.3), edge=.4, mat=body) for k, y, L in ((1, 24, 17), (-1, 34, 10), (-1, 18, 10))]
    back = s.plate(name + ' 뒤', rrect(w - 2.4, h - 2.4, 10), .3, (0, 0, -.1), 'plastic matt #3A3B3E', .1)
    g, p = _done(s, name, at, frame=frame, glass=glass, screen=sc, cam=cam, back=back, **{f'k{i}': k for i, k in enumerate(keys)})
    if stand:
        s.put(g, at=(at[0], at[1], at[2] + h / 2 * math.cos(math.radians(tilt)) + t * math.sin(math.radians(tilt))), turn=(90 - tilt, 0, turn))
    else:
        s.put(g, turn=turn)
    return g, p


@in_mm('at', 'w', 'd')
def laptop(s, name='노트북', at=(0, 0, 0), screen=None, open_=108, w=304, d=212, body='aluminium satin #B8B9BC'):
    """Screen picture 16:10. parts['lid'] turns on the hinge: s.turn(p['lid'], (0, 1.2), frm=(100, 0, 0)) opens it."""
    base = s.plate(name + ' 바닥', rrect(w, d, 11), 11, mat=body, edge=2.2)
    well = s.plate(name + ' 자판틀', rrect(w * .9, d * .47, 4, (0, d * .17)), .3, (0, 0, 10.85), 'plastic matt #17181A', .1)
    kx, ky = w * .9 / 14.6, d * .47 / 6.2
    keys = []
    for r in range(6):
        x = -w * .45 + 2.4
        row = [1] * 14 if r in (0, 1) else [1.5] + [1] * 11 + [1.4] if r == 2 else [1.8] + [1] * 10 + [2] if r == 3 else [2.3] + [1] * 9 + [2.4] if r == 4 else [1, 1, 1, 1.25, 5, 1.25, 1, 1, 1]
        k = (w * .9 - 4.8) / sum(row)
        for q in row:
            keys.append(s.plate(name + ' 키', rrect(q * k - 2, ky - 2.4, 1.6), 1.1, (x + q * k / 2, d * .17 + d * .47 / 2 - 3.6 - (r + .5) * (ky - .6), 11.1), 'plastic matt #232427', .25))
            x += q * k
    pad = s.plate(name + ' 터치패드', rrect(w * .4, d * .33, 4, (0, -d * .28)), .16, (0, 0, 10.9), body, .05)
    lid = s.plate(name + ' 상판', rrect(w, d, 11), 5, mat=body, edge=2)
    bez = s.plate(name + ' 베젤', rrect(w - 3, d - 3, 9.6), .3, (0, 0, 4.85), 'plastic gloss #060607', .1)
    sc = s.plate(name + ' 화면', rrect(w - 12, (w - 12) / 1.6, 5, (0, (d - 3 - (w - 12) / 1.6) / 2 - 5)), .1, (0, 0, 5.12), 'plastic gloss #060607', .02)
    if screen is not None:
        s.print(sc, screen, w=w - 12, side='top', finish='screen')
    lg = s.group(name + ' 뚜껑', lid, bez, sc, at=(0, -d / 2, 0))
    # The lid is built lying with its lower edge at the hinge, then stood up.
    s.put(lg, at=(0, d / 2 - 4, 9.5), turn=(180 - open_, 0, 0))
    g, p = _done(s, name, at, base=base, well=well, pad=pad, lid=lg, **{f'k{i}': k for i, k in enumerate(keys)})
    p['screen'] = sc
    return g, p


@in_mm('at', 'w', 'h', 't', 'r')
def card(s, name='명함', at=(0, 0, 0), w=90, h=50, art=None, back=None, mat='paper #FFFFFF', t=.6, r=0):
    """Business card, invitation, postcard, ticket: a thick sheet lying on the floor."""
    c = s.plate(name, rrect(w, h, r), t, at, mat, .08)
    if art is not None:
        s.print(c, art, w=w, side='top')
    if back is not None:
        s.print(c, back, w=w, side='bottom')
    return c


@in_mm('size')
def droplets(s, thing, n=900, size=(.35, 3.2), z=(0, 1), seed=1, mat='water', runs=4, mist=1.):
    """Cold, wet surface: beads of water all over a thing (its largest part when it is a group). z = share of its height; they move with it. runs = drops that have run down, mist = how much fine haze lies between."""
    rng = np.random.default_rng(seed)
    ob = max(s.parts(thing), key=lambda o: math.prod(sorted(o.dimensions)[1:]))
    e = ob.evaluated_get(s.deps())
    me = e.to_mesh()
    me.calc_loop_triangles()
    v = np.array([p.co for p in me.vertices])
    t = np.array([q.vertices for q in me.loop_triangles])
    e.to_mesh_clear()
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    nr = np.cross(b - a, c - a)
    area = np.linalg.norm(nr, axis=1)
    lo, hi = v[:, 2].min(), v[:, 2].max()
    mid = ((a + b + c)[:, 2] / 3 - lo) / (hi - lo)
    ok = (mid > z[0]) & (mid < z[1]) & (area > 0)
    out_ = (nr[:, 0] * (a + b + c)[:, 0] + nr[:, 1] * (a + b + c)[:, 1]) > 0
    p = area * ok * out_
    pick = rng.choice(len(t), int(n * 1.6), p=p / p.sum())
    u, w = rng.random((2, len(pick)))
    fl = u + w > 1
    u[fl], w[fl] = 1 - u[fl], 1 - w[fl]
    pos = a[pick] + (b - a)[pick] * u[:, None] + (c - a)[pick] * w[:, None]
    nor = nr[pick] / area[pick][:, None]
    rad = (size[0] + (size[1] - size[0]) * rng.random(len(pick)) ** 4.5) / 2 * s.u
    order, used, cells = np.argsort(-rad), [], {}
    cell = size[1] * s.u
    for i in order:                                                      # beads do not overlap
        q = tuple((pos[i] // cell).astype(int))
        near = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1) for j in cells.get((q[0] + dx, q[1] + dy, q[2] + dz), ())]
        if all(np.linalg.norm(pos[i] - pos[j]) > (rad[i] + rad[j]) * 1.02 for j in near):
            cells.setdefault(q, []).append(i)
            used.append(i)
        if len(used) >= n:
            break
    beads = [(pos[i], nor[i], rad[i]) for i in used]
    from mathutils.bvhtree import BVHTree
    skin = BVHTree.FromPolygons([Vector(q) for q in v], [tuple(map(int, q)) for q in t])

    def on(p):
        q, m, _, _ = skin.find_nearest(Vector(p))
        return np.array(q), np.array(m)
    big = [i for i in used if rad[i] > size[1] * .3 * s.u and .35 < (pos[i][2] - lo) / (hi - lo) < .8] or used[:runs]
    for i in rng.permutation(big)[:runs]:                                # a drop has run down and left a trail of small ones
        L = rng.uniform(.12, .3) * (hi - lo)
        foot = pos[i] - np.array([0, 0, L])
        lane = lambda q: abs(np.hypot(*(q[:2] - pos[i][:2]))) < size[1] * .55 * s.u and foot[2] - size[1] * s.u < q[2] < pos[i][2] + size[1] * s.u
        beads = [q for q in beads if not lane(q[0])]
        k = 0.
        while k < L:
            r = size[1] * s.u * (.10 + .07 * rng.random()) * (1 + .5 * k / L)
            q = pos[i] - np.array([rng.uniform(-.15, .15) * size[1] * s.u, 0, k])
            beads.append((*on(q), r))
            k += r * rng.uniform(2.3, 5.5)
        beads.append((*on(foot), size[1] * .56 * s.u))
    if mist:
        pk = rng.choice(len(t), int(n * 2.5 * mist), p=p / p.sum())
        u, w = rng.random((2, len(pk)))
        fl = u + w > 1
        u[fl], w[fl] = 1 - u[fl], 1 - w[fl]
        q = a[pk] + (b - a)[pk] * u[:, None] + (c - a)[pk] * w[:, None]
        beads += [(x, m, r) for x, m, r in zip(q, nr[pk] / area[pk][:, None], rng.uniform(.05, .17, len(pk)) * s.u * size[1] / 3.2)]
    V, F = [], []
    for at_, nn, r in beads:
        small = r < .2 * s.u * size[1] / 3.2
        rings, seg = (2, 7) if small else (6, 20)
        nz = Vector(nn).normalized()
        tx = nz.cross(Vector((0, 0, 1)))
        tx = tx.normalized() if tx.length > 1e-4 else Vector((1, 0, 0))
        ty = nz.cross(tx)
        k = len(V)
        rel = r / (size[1] / 2 * s.u)
        edge = math.radians(rng.uniform(42, 62))                          # water meets the skin at a flat angle: no coloured rings
        R = r / math.sin(edge)
        stretch, wob = 1 + .3 * rng.random() * rel, rng.uniform(-.10, .10, 2) * min(1, rel * 1.5)
        for j in range(rings + 1):
            h_ = edge * (1 - j / rings)
            for m in range(seg if j < rings else 1):
                an = 2 * math.pi * m / seg
                q = R * math.sin(h_) * (1 + wob[0] * math.cos(2 * an) + wob[1] * math.cos(3 * an + 1))
                V.append(tuple(Vector(at_) + tx * q * math.cos(an) + ty * q * math.sin(an) * stretch + nz * (R * (math.cos(h_) - math.cos(edge)) - r * .03)))
        for j in range(rings - 1):
            F += [(k + j * seg + m, k + j * seg + (m + 1) % seg, k + (j + 1) * seg + (m + 1) % seg, k + (j + 1) * seg + m) for m in range(seg)]
        F += [(k + (rings - 1) * seg + m, k + (rings - 1) * seg + (m + 1) % seg, k + rings * seg) for m in range(seg)]
    d = s.mesh('물방울', [tuple(c / s.u for c in q) for q in V], F, mat, smooth=0)
    d.data.shade_smooth()
    d.modifiers.clear()
    d.parent = ob
    return d
