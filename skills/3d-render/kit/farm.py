"""Greenhouse, growing systems and crops that hold up at table distance. Work in metres.

    from farm import greenhouse, gutter, soil_bed, drip, crop
    crop(s, 'lettuce', at=(0, 0, .8))        lettuce, red lettuce, tomato (2 m on its string), strawberry (hangs over the edge of a gutter)

Every crop is one mesh in a few forms: hundreds cost next to nothing. Turn and size each one a little."""
import math
import random
import bpy
import numpy as np
from mathutils import Matrix, Vector
from nodes import Nodes, lin, shader
from shapes import spline
from spaces import _branches, _done, once
from exteriors import boxes


# ---- leaves ------------------------------------------------------------------------------------------------------------------
def _green(s, name, young, old, vein, gloss=.38, through=.28, blister=0.):
    """Leaf skin: attribute leaf = (along, away from the rib, -, age 0..1)."""
    if name not in s._mats:
        m = bpy.data.materials.new(name)
        if not m.node_tree:
            m.use_nodes = True
        n = Nodes(m.node_tree)
        at = n('Attribute', attribute_name='leaf')
        c = n('SeparateColor', in0=at.outputs['Color'])
        u, v, age = c.outputs[0], c.outputs[1], at.outputs['Alpha']
        rib = n.map(v, .015, .10, 1, 0)
        side = n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', n.math('SUBTRACT', n.math('MULTIPLY', u, 7.), n.math('MULTIPLY', v, 2.2))), .5))
        veins = n.math('MAXIMUM', rib, n.math('MULTIPLY', n.map(side, .03, .16, .6, 0), n.map(v, .95, .6)))
        spot = n('TexNoise', Vector=n('TexCoord').outputs['Object'], Scale=60 / s.u, Detail=3.).outputs[0]
        base = n.mix(n.math('ADD', n.math('MULTIPLY', age, .8), n.math('MULTIPLY', spot, .3), clamp=True), young, old)
        col = n.mix(n.math('MULTIPLY', veins, .6), n.mix(n.map(u, .45, .0, 0, .75), base, vein), vein)
        p = shader(m)
        n.put(p, 'Base Color', col)
        n.put(p, 'Roughness', gloss)
        n.put(p, 'Specular IOR Level', .4)
        h = n.math('SUBTRACT', n.math('MULTIPLY', spot, .7), n.math('MULTIPLY', veins, .9))
        n.put(p, 'Normal', n('Bump', Height=h, Distance=.0016 * s.u, Strength=.8).outputs[0])
        out = next(x for x in m.node_tree.nodes if x.type == 'OUTPUT_MATERIAL')
        back = n('BsdfTranslucent', Color=n.mix(.5, col, (.62, .80, .16, 1)))
        m.node_tree.links.new(n('MixShader', in0=through, in1=p.outputs[0], in2=back.outputs[0]).outputs[0], out.inputs[0])
        s._mats[name] = m
    return s._mats[name]


class _Leaves:
    """Many blades in one mesh."""

    def __init__(self, seed):
        self.V, self.F, self.A, self.k, self.rnd = [], [], [], 0, random.Random(seed)

    def blade(self, at, heading, length, width, rise=30., bend=40., shape=None, ruffle=0., waves=5., cup=.2, teeth=0., age=.5, nu=16, nv=9, roll=0.):
        """heading: degrees round z. rise: angle at the foot, bend: how far it arches over on its way. shape(u) = half width share. teeth: serrated rim."""
        rnd = self.rnd
        shape = shape or (lambda u: np.sin(np.pi * np.clip(u ** .8 * .97 + .03, 0, 1)) ** .8)
        u = np.linspace(0, 1, nu)
        v = np.linspace(-1, 1, nv)
        a = np.radians(rise - bend * u)
        st = length / (nu - 1)
        r = np.concatenate([[0], np.cumsum(np.cos(a[:-1]) * st)])
        z = np.concatenate([[0], np.cumsum(np.sin(a[:-1]) * st)])
        w = width / 2 * shape(u)
        if teeth:
            w = w * (1 - teeth * ((u * 9) % 1))
        U, Vv = np.meshgrid(u, v, indexing='ij')
        ph = rnd.uniform(0, 6.28), rnd.uniform(0, 6.28)
        side = np.where(Vv > 0, ph[0], ph[1])
        off = (cup * Vv ** 2 * w[:, None] + ruffle * length * np.abs(Vv) ** 2.4 * (np.sin(U * waves * 6.283 + side) + .5 * np.sin(U * waves * 13.1 + 2 * side)) * np.clip(U * 2.2, 0, 1)
               + .012 * length * np.sin(U * 23 + ph[0]) * np.sin(Vv * 9 + ph[1]) * (ruffle > 0))
        x = r[:, None] - np.sin(a)[:, None] * off
        zz = z[:, None] + np.cos(a)[:, None] * off
        y = Vv * w[:, None] * (1 - .25 * ruffle * np.abs(Vv))
        if roll:
            c, q = math.cos(math.radians(roll)), math.sin(math.radians(roll))
            y, zz = y * c - (zz - z[:, None]) * q, z[:, None] + y * q + (zz - z[:, None]) * c
        h = math.radians(heading)
        P = np.stack([x * math.cos(h) - y * math.sin(h) + at[0], x * math.sin(h) + y * math.cos(h) + at[1], zz + at[2]], -1).reshape(-1, 3)
        i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing='ij')
        q = (self.k + i * nv + j).ravel()
        self.F.append(np.stack([q, q + nv, q + nv + 1, q + 1], 1))
        self.V.append(P)
        self.A.append(np.stack([U.ravel(), np.abs(Vv).ravel(), np.zeros(U.size), np.full(U.size, min(1, max(0, age + rnd.uniform(-.1, .1))))], 1))
        self.k += len(P)
        return P.reshape(nu, nv, 3)

    def done(self, s, mat, name='잎'):
        ob = s.mesh(name, np.concatenate(self.V).tolist(), np.concatenate(self.F).tolist(), mat, smooth=180)
        ob.data.attributes.new('leaf', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate(self.A).astype('f').ravel())
        return ob


# ---- crops -------------------------------------------------------------------------------------------------------------------
def _lettuce(s, seed, red=False):
    """26 cm across, 17 cm high."""
    L, rnd = _Leaves(seed), random.Random(seed)
    wide = lambda u: np.clip(.18 + 1.15 * u ** 1.1, 0, 1) * np.sqrt(np.clip(1 - np.clip((u - .72) / .285, 0, 1) ** 2, 0, 1)) + .02
    n = 25
    for i in range(n):
        t = i / (n - 1)                                                 # 0 outside and old, 1 heart and young
        L.blade((0, 0, .004 + .012 * t), i * 137.5 + rnd.uniform(-9, 9), (.150 - .072 * t) * rnd.uniform(.92, 1.08), (.128 - .066 * t) * rnd.uniform(.9, 1.1),
                22 + 58 * t ** .8, 34 - 48 * t, wide, .055 + .02 * t, rnd.uniform(3.2, 4.4), .35 + .5 * t, 0, .85 - .85 * t, 26, 15)
    mat = _green(s, 'leaf red lettuce', '#8FA84B', '#6B2430', '#C9D79A', .34) if red else _green(s, 'leaf lettuce', '#B7D26A', '#5E9A34', '#DDEBB4', .34)
    return s.group('상추', L.done(s, mat), at=(0, 0, 0))


def _fruit(s, name, color, kind):
    key = f'fruit {kind} {color}'
    if key not in s._mats:
        m = s.mat(f'plastic gloss {color}', Roughness=.22 if kind == 'tomato' else .3, Subsurface_Weight=.22, Subsurface_Scale=.004 * s.u, bump=0).copy()
        m.name = key
        if kind == 'strawberry':
            n = Nodes(m.node_tree)
            co = n('Attribute', attribute_name='seed').outputs['Vector']
            v = n('TexVoronoi', Vector=co, Scale=1., Randomness=.35)
            d = n.map(v.outputs[0], .10, .17, 1, 0)
            n.put(shader(m), 'Base Color', n.mix(d, color, '#E9C766'))
            n.put(shader(m), 'Normal', n('Bump', Height=n.map(v.outputs[0], .12, .5, 0, 1), Distance=.0011 * s.u).outputs[0])
        s._mats[key] = m
    return s._mats[key]


def _berry(s, at, size, color, tilt, heading):
    """A strawberry hanging from `at`: calyx on top, tip down."""
    pr = [(0, 0), (.30, .0), (.48, -.16), (.50, -.36), (.40, -.66), (.22, -.94), (.07, -1.09), (0, -1.12)]
    o = s.lathe('딸기', [(r * size, z * size) for r, z in pr][::-1], mat=None, smooth=True, seg=40)
    co = np.array([v.co for v in o.data.vertices]) / s.u / size
    ang = np.arctan2(co[:, 1], co[:, 0])
    rr = np.hypot(co[:, 0], co[:, 1])
    seed = np.stack([ang * np.maximum(rr, .12) * 8.5, co[:, 2] * 8.5, ang * 0, ang * 0 + 1], 1)
    o.data.attributes.new('seed', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', seed.astype('f').ravel())
    o.data.materials.append(_fruit(s, '딸기', color, 'strawberry'))
    o.location, o.rotation_euler = Vector(at) * s.u, (math.radians(tilt), 0, math.radians(heading))
    return o


def _strawberry(s, seed):
    """Plant with foliage, a few white flowers, berries hanging down in front (-y): stand it 9 to 11 cm behind the edge."""
    L, C, rnd = _Leaves(seed), _Leaves(seed + 50), random.Random(seed)
    stems, p = [], []
    rnd_leaf = lambda u: np.sin(np.pi * np.clip(u ** .72 * .95 + .05, 0, 1)) ** .62
    for i in range(15):
        a, reach, up = i * 137.5 + rnd.uniform(-12, 12), rnd.uniform(.05, .12), rnd.uniform(.09, .19)
        h = math.radians(a)
        tip = Vector((reach * math.cos(h), reach * math.sin(h), up))
        mid = tip * .5 + Vector((0, 0, .03))
        stems += [(Vector((0, 0, 0)), mid, .0022, .0018), (mid, tip, .0018, .0015)]
        for d in (-68, 0, 68):
            L.blade(tuple(tip), a + d, rnd.uniform(.062, .085), rnd.uniform(.055, .07), rnd.uniform(5, 28), rnd.uniform(35, 65), rnd_leaf, .008, 3, .55, .16, rnd.uniform(.3, .9), 19, 9)
    for i in range(rnd.randint(4, 6)):                                  # trusses over the edge
        x, y, z = rnd.uniform(-.10, .10), -rnd.uniform(.125, .155), rnd.uniform(-.13, -.01)
        top, over = Vector((x * .2, -.02, .05)), Vector((x * .8, y * .86, .05))
        end = Vector((x, y, z))
        way = [Vector(q) for q in spline([tuple(q) for q in (top, over, Vector((x, y * 1.02, .015)), end)], 7)]
        stems += [(a_, b_, .0017 - .00003 * j, .0017 - .00003 * (j + 1)) for j, (a_, b_) in enumerate(zip(way, way[1:]))]
        ripe = rnd.random()
        p.append(_berry(s, tuple(end), rnd.uniform(.030, .042) * (.7 if ripe < .22 else 1), '#D9DDA0' if ripe < .22 else ('#C4161C' if ripe > .4 else '#D8483A'), rnd.uniform(-12, 12), rnd.uniform(0, 360)))
        for k in range(7):
            C.blade((*end.xy, end.z + .001), k * 51 + 10, .019, .008, 12, 50, None, 0, 1, .1, 0, .5, 6, 3)
    W = _Leaves(seed + 9)
    for i in range(3):
        a = math.radians(rnd.uniform(200, 340))
        c = Vector((.09 * math.cos(a), .09 * math.sin(a), rnd.uniform(.10, .17)))
        stems.append((Vector((0, 0, .02)), c, .0016, .0012))
        for k in range(5):
            W.blade(tuple(c), k * 72, .013, .013, 18, -10, lambda u: np.sin(np.pi * np.clip(u ** .6 * .93 + .07, 0, 1)) ** .5, 0, 1, .3, 0, 0, 7, 5)
        p.append(s.ball('꽃술', .008, tuple(c), 'wax #E8C53A'))
    p += [L.done(s, _green(s, 'leaf strawberry', '#7FA544', '#2F6A2C', '#B9CF8A', .42)), C.done(s, _green(s, 'leaf calyx', '#8DB34C', '#5E8B34', '#A9C36A')), W.done(s, 'wax #FBFAF4', '꽃'), _branches(s, '줄기', stems, 'wax #A5B65A', 6)]
    return s.group('딸기', *p, at=(0, 0, 0))


def _tomato(s, seed, h=2.0):
    """Vine led up a string; red fruit below, green above."""
    L, rnd = _Leaves(seed), random.Random(seed)
    C = _Leaves(seed + 5)
    stems, p = [((0, 0, 0), (0, 0, h + .5), .0011, .0011)], []
    q = Vector((.012, 0, 0))
    leaflet = lambda u: np.sin(np.pi * np.clip(u ** .85 * .97 + .03, 0, 1)) ** .9
    n = int(h / .062)
    truss = 0
    for i in range(n):
        t = (i + 1) / n
        r = .0075 * (1 - .55 * t)
        w = Vector((.012 * math.cos(i * 1.3), .012 * math.sin(i * 1.3), h * t))
        stems.append((q, w, r * 1.04, r))
        q = w
        a = i * 137.5
        if t > .14 and i % 3 != 1:                                       # a compound leaf, older ones hang more
            ln, droop = (.40 * (1 - .45 * max(0, t - .75) / .25)) * rnd.uniform(.85, 1.1), rnd.uniform(35, 75)
            hd, rise, b = math.radians(a), rnd.uniform(18, 38), w.copy()
            for k in range(6):
                e = math.radians(rise - droop * k / 5)
                d = Vector((math.cos(hd) * math.cos(e), math.sin(hd) * math.cos(e), math.sin(e)))
                b2 = b + d * ln / 6
                stems.append((b, b2, .0032 * (1 - .13 * k), .0032 * (1 - .13 * (k + 1))))
                b = b2
                if k >= 1:
                    for sg in ((-1, 1) if k < 5 else (0,)):
                        L.blade(tuple(b), a + sg * rnd.uniform(52, 72), rnd.uniform(.11, .15) * (.75 if k == 1 else 1), rnd.uniform(.06, .082), math.degrees(e) + rnd.uniform(-8, 12), rnd.uniform(30, 70), leaflet, .02, 2.6, .45, .30, .35 + .6 * (1 - t) + .1, 19, 7)
        elif t > .16 and t < .82 and i % 3 == 1:                         # a truss of fruit
            truss += 1
            hd = math.radians(a + 90)
            b = w.copy()
            m = rnd.randint(5, 7)
            for k in range(m):
                b2 = b + Vector((math.cos(hd) * .028 * (1 - k / m), math.sin(hd) * .028 * (1 - k / m), -.012 - .012 * k * .7))
                stems.append((b, b2, .0024, .0021))
                b = b2
                sg = (-1) ** k
                c = b + Vector((-math.sin(hd) * sg * .024, math.cos(hd) * sg * .024, -.012))
                stems.append((b, c, .0018, .0018))
                ripe = 1.25 - 1.5 * t - .10 * k + rnd.uniform(-.06, .06)
                col = '#C21D14' if ripe > .48 else ('#D9541E' if ripe > .36 else ('#D9A23A' if ripe > .28 else '#8DAA45'))
                size = rnd.uniform(.046, .056) * (1 if ripe > .28 else .8)
                f = s.lathe('토마토', [(rr * size, z * size) for rr, z in ((0, -.86), (.22, -.85), (.44, -.70), (.51, -.44), (.44, -.17), (.24, -.03), (.08, -.04), (0, -.07))], tuple(c), _fruit(s, '토마토', col, 'tomato'), smooth=True, seg=40)
                p.append(f)
                for j in range(5):
                    C.blade((c.x, c.y, c.z - .001), j * 72 + 15, .024, .006, 5, -20, None, 0, 1, .1, 0, .6, 7, 3)
    p += [L.done(s, _green(s, 'leaf tomato', '#86AC48', '#335F2A', '#A9C276', .5)), C.done(s, _green(s, 'leaf calyx', '#8DB34C', '#5E8B34', '#A9C36A')), _branches(s, '줄기', stems, 'wax #7F9C4A', 8)]
    return s.group('토마토', *p, at=(0, 0, 0))


def crop(s, kind='lettuce', at=(0, 0, 0), turn=None, size=None, form=None, name=None):
    """lettuce, red lettuce, strawberry, tomato. form 0-3 picks one of four plants; without it, turn and size each comes out a little different."""
    rnd = s.__dict__.setdefault('_crops', random.Random(12))
    form = rnd.randrange(4) if form is None else form % 4
    make = {'lettuce': lambda: _lettuce(s, 3 + form), 'red lettuce': lambda: _lettuce(s, 13 + form, True), 'strawberry': lambda: _strawberry(s, 23 + form), 'tomato': lambda: _tomato(s, 33 + form)}[kind]
    turn = (rnd.uniform(-14, 14) if kind == 'strawberry' else rnd.uniform(0, 360)) if turn is None else turn
    return s.put(once(s, ('crop', kind, form), make, name or kind), at, turn, rnd.uniform(.88, 1.08) if size is None else size)


# ---- growing systems -----------------------------------------------------------------------------------------------------------
def gutter(s, length, at=(0, 0, 0), turn=0, h=.85, w=.24, kind='nft', crop_=None, gap=.24, name='재배 거터'):
    """A growing gutter from x = 0 to `length`, its top at height h, on legs. kind: nft (closed white channel with net pots: lettuce), substrate (open, filled: strawberry, tomato). crop_: plants it."""
    white = 'plastic matt #F3F4F2'
    p, top = [], h
    if kind == 'nft':
        p.append(s.box('채널', length, w * .52, .07, (length / 2, 0, h - .07), edge=.008, mat=white))
    else:
        p += [s.box('거터', length, .012, .15, (length / 2, y, h - .15), edge=.003, mat=white) for y in (-w / 2, w / 2)] + [s.box('거터 바닥', length, w, .012, (length / 2, 0, h - .15), edge=.003, mat=white)]
        soil = s.box('배지', length - .01, w - .02, .115, (length / 2, 0, h - .14), edge=.012, mat='felt #4A3527')
        p += [soil, *[s.box('마개', .012, w, .15, (x, 0, h - .15), edge=.003, mat=white) for x in (.006, length - .006)]]
        top = h - .025
    n = max(1, round(length / 1.6))
    p.append(boxes(s, '다리', [q for i in range(n + 1) for x in [.12 + (length - .24) * i / n] for q in ((x - .02, -w * .42 - .02, 0, x + .02, -w * .42 + .02, h - .15), (x - .02, w * .42 - .02, 0, x + .02, w * .42 + .02, h - .15), (x - .02, -w * .42, h - .20, x + .02, w * .42, h - .16))], 'aluminium satin'))
    g = _done(s, name, p, at, turn)
    if crop_:
        a = math.radians(turn)
        for i in range(int((length - gap * .8) / gap) + 1):
            x, y = gap * .5 + i * gap, 0. if crop_ != 'strawberry' else -.02
            c = (at[0] + x * math.cos(a) - y * math.sin(a), at[1] + x * math.sin(a) + y * math.cos(a), at[2] + top)
            if kind == 'nft':
                s.put(once(s, 'net pot', lambda: s.group('포트', s.lathe('포트', [(.020, -.02), (.026, .004), (.033, .006), (.033, .010), (.024, .010)], mat='plastic matt #2B2E30'), at=(0, 0, 0)), '포트'), c)
            o = crop(s, crop_, c)
            o.rotation_euler.z += a if crop_ == 'strawberry' else 0
    return g


def soil_bed(s, w, d, at=(0, 0, 0), h=.35, mat='plastic matt #EDEEEA', soil='felt #4A3527', name='베드'):
    """A raised bed w by d, middle at `at`; its soil lies at h - .04, uneven."""
    t = .035
    p = [s.box('틀', w, t, h, (0, y, 0), edge=.006, mat=mat) for y in (-d / 2 + t / 2, d / 2 - t / 2)] + [s.box('틀', t, d - 2 * t, h, (x, 0, 0), edge=.006, mat=mat) for x in (-w / 2 + t / 2, w / 2 - t / 2)]
    nx, ny, rnd = max(6, int(w / .04)), max(6, int(d / .04)), np.random.default_rng(4)
    x, y = np.meshgrid(np.linspace(-w / 2 + t, w / 2 - t, nx), np.linspace(-d / 2 + t, d / 2 - t, ny), indexing='ij')
    z = h - .045 + .010 * np.sin(x * 21) * np.sin(y * 17) + rnd.normal(0, .005, x.shape)
    f = [(i * ny + j, (i + 1) * ny + j, (i + 1) * ny + j + 1, i * ny + j + 1) for i in range(nx - 1) for j in range(ny - 1)]
    p.append(s.mesh('흙', np.stack([x, y, z], -1).reshape(-1, 3).tolist(), f, soil, smooth=180))
    return s.put(s.group(name, *p, at=(0, 0, 0)), at)


def drip(s, start, end, spots, z=None, side=.0, mat='rubber #1C1E20', d=.016, name='점적관'):
    """A black hose from start to end with a thin tube and a stake to every spot (x, y, z at the root)."""
    a, b = Vector(start), Vector(end)
    p = [s.tube('호스', [tuple(a), tuple(a.lerp(b, .5) - Vector((0, 0, .004))), tuple(b)], d, mat=mat)]
    seg = []
    for q in spots:
        q = Vector(q)
        t = min(1, max(0, (q - a).dot(b - a) / (b - a).length_squared))
        c = a.lerp(b, t)
        top = c.lerp(q, .5) + Vector((0, 0, .055))
        pts = [c, c.lerp(top, .55) + Vector((0, 0, .012)), top, q.lerp(top, .35) + Vector((0, 0, .008)), q + Vector((0, 0, .012))]
        seg += [(u, v, .0021, .0021) for u, v in zip(pts, pts[1:])] + [(q + Vector((0, 0, .028)), q - Vector((0, 0, .02)), .0032, .0016)]
    p.append(_branches(s, '스틱', seg, mat, 6))
    return s.group(name, *p, at=(0, 0, 0))


def greenhouse(s, w=8., length=24., at=(0, 0, 0), turn=0, eave=2.6, ridge=4.3, bay=2., open='', cover=True, rail=True, floor='concrete #CFCDC5', milky=.55, name='온실'):
    """Arched house along x (0..length), w across. Film cover, side vents rolled up, end walls. milky: 0 clear glass-like, .55 the usual film: light comes through, the view stays quiet. open: what is left away to see in: 'front' (the side to -y up to the ridge), 'left', 'right' (ends).
    cover=False only for a structural drawing: bare hoops look like a toy, and their tubes run through everything."""
    st = 'steel satin #C3C9CC'
    A = [math.pi * i / 24 for i in range(25)]
    arc = [(-w / 2 * math.cos(a), eave + (ridge - eave) * math.sin(a)) for a in A]
    prof = [(-w / 2, 0)] + arc + [(w / 2, 0)]
    if 'front' in open:
        prof = [q for q in prof if q[0] > -.01]
    n = max(1, round(length / bay))
    seg = []
    for i in range(n + 1):
        x = length * i / n
        seg += [((x, *a), (x, *b), .024, .024) for a, b in zip(prof, prof[1:])]
        if 'front' in open:
            seg.append(((x, 0, ridge), (x, -.01, ridge), .024, .024))
        else:
            seg.append(((x, -w / 2, eave), (x, w / 2, eave), .016, .016))
    for q in ((w / 2, eave), (w / 4, eave + (ridge - eave) * .866), (0, ridge), (w / 2, .9)) + (() if 'front' in open else ((-w / 2, eave), (-w / 4, eave + (ridge - eave) * .866), (-w / 2, .9))):
        seg.append(((0, *q), (length, *q), .016, .016))
    p = [_branches(s, '골조', seg, st, 10), s.box('바닥', length + .8, w + .8, .12, (length / 2, 0, -.12), edge=.02, mat=floor)]
    if cover:
        s.scene.cycles.min_transparent_bounces = 12
        key = f'greenhouse film {milky}'
        if key not in s._mats:
            m = bpy.data.materials.new(key)
            if not m.node_tree:
                m.use_nodes = True
            m.node_tree.nodes.clear()
            n_ = Nodes(m.node_tree)
            g = n_('NewGeometry')
            c = n_.math('ABSOLUTE', n_('VectorMath', operation='DOT_PRODUCT', in0=g.outputs['Normal'], in1=g.outputs['Incoming']).outputs['Value'])
            flat = n_.math('POWER', n_.math('SUBTRACT', 1, c), 3)
            wave = n_('TexNoise', Vector=n_('Mapping', Vector=n_('TexCoord').outputs['Object'], Scale=(1, .3, .3)).outputs[0], Scale=2.2 / s.u, Detail=2.).outputs[0]
            bump = n_('Bump', Height=wave, Distance=.03 * s.u).outputs[0]
            milk = n_('MixShader', in0=.5, in1=n_('BsdfTranslucent', Color='#F2F7F6').outputs[0], in2=n_('BsdfDiffuse', Color='#F2F7F6').outputs[0]).outputs[0]
            thin = n_('MixShader', in0=n_.math('ADD', milky, n_.math('MULTIPLY', flat, .3)), in1=n_('BsdfTransparent', Color='#FBFDFD').outputs[0], in2=milk).outputs[0]
            ray = n_('LightPath')
            sheen = n_.math('MULTIPLY', n_.math('ADD', .05, n_.math('MULTIPLY', flat, .6)), n_.math('SUBTRACT', 1, ray.outputs['Is Shadow Ray']))
            m.node_tree.links.new(n_('MixShader', in0=sheen, in1=thin, in2=n_('BsdfGlossy', Roughness=.12, Normal=bump).outputs[0]).outputs[0], n_('OutputMaterial').inputs[0])
            s._mats[key] = m
        F = s._mats[key]
        skin = [q for q in prof if q[1] >= eave - 1e-6]
        e = 1.008
        xs = np.linspace(0, length, n * 4 + 1)
        v = [(x, y * e, eave + (z - eave) * e - .012 * abs(math.sin(math.pi * x * n / length)) * (z > eave)) for x in xs for y, z in skin]
        m_ = len(skin)
        p.append(s.mesh('필름', v, [(i * m_ + j, (i + 1) * m_ + j, (i + 1) * m_ + j + 1, i * m_ + j + 1) for i in range(len(xs) - 1) for j in range(m_ - 1)], F, smooth=180))
        for y in ((w / 2,) if 'front' in open else (-w / 2, w / 2)):     # side: film below and above, the vent between them rolled up
            for z0, z1 in ((0, .9), (1.75, eave)):
                p.append(s.mesh('측면 필름', [(0, y * e, z0), (length, y * e, z0), (length, y * e, z1), (0, y * e, z1)], [(0, 1, 2, 3)], F, smooth=0))
            p.append(s.tube('말아 올린 필름', [(0, y * 1.02, 1.75), (length, y * 1.02, 1.75)], .085, mat='plastic matt #EEF2F2', smooth=False))
        for side, x in (('left', 0.), ('right', length)):
            if side in open:
                continue
            pts = [(x, y, z) for y, z in prof] + ([(x, 0., 0.)] if 'front' in open else [])
            p.append(s.mesh('끝벽', pts, [tuple(range(len(pts)))], F, smooth=0))
            p.append(_branches(s, '끝벽 틀', [((x, y, 0), (x, y, eave + (ridge - eave) * math.sqrt(max(0, 1 - (2 * y / w) ** 2))), .016, .016) for y in (.0, 1.1, w / 2 - .02)] + [((x, 0, 2.2), (x, 1.1, 2.2), .016, .016)], st, 8))
    if rail:                                                            # heating tubes between the rows double as rails for the harvest trolley
        p += [s.tube('온수 레일', [(1, y + q, .06), (length - .4, y + q, .06)], .05, mat='plastic matt #F0F1EE', smooth=False) for y in np.arange(-w / 2 + 1.6, w / 2 - 1, 1.6) if not ('front' in open and y < -w / 2) for q in (-.2, .2)]
    return _done(s, name, p, at, turn)


def fan(s, at=(0, 0, 0), turn=0, d=.9, speed=1.2, name='순환 팬'):
    """Circulation fan in a ring, axis along x; it turns in a film. Hang it under the ridge."""
    p = [s.lathe('링', [(d / 2, -.10), (d / 2 + .02, -.10), (d / 2 + .02, .10), (d / 2, .10), (d / 2, -.10)], mat='plastic matt #F2F3F1')]
    from vehicles import propeller
    r = propeller(s, d * .94, 'plastic matt #D9DEDF')
    q = s.copy(r, turn=90)
    rot = s.group('날개', r, q, at=(0, 0, 0))
    if s.seconds:
        s.spin(rot, speed * s.seconds)
    p += [rot, s.cyl('모터', .16, .16, (0, 0, -.16), mat='plastic matt #4A4F52')]
    g = s.group(name, *p, at=(0, 0, 0))
    return s.put(g, at, (0, 90, turn))
