"""Buildings, streets, gardens and building sites. Work in metres: s = Studio('사옥', '16:9', seconds=10, unit='m').

    from exteriors import building, street, lawn, hedge, crane, evening_city
    b = building(s, 32, 18, 8, style='fins')         b['floors'] = [{'frame': …, 'skin': …}, …] from the ground up, b['roof'], b['all']

Houses with real depth behind the glass (ceilings, lamps, blinds) look built; a box with a window picture on it looks like a game."""
import math
import random
import bpy
import numpy as np
from mathutils import Vector
from nodes import Nodes, lin, shader
from spaces import _branches, _leafmat, _leaves, merge, pane, planks, tree


def boxes(s, name, items, mat, at=(0, 0, 0), smooth=0):
    """Many plain boxes as one mesh: items = [(x0, y0, z0, x1, y1, z1), ...]."""
    v, f = [], []
    for i, (a, b, c, d, e, g) in enumerate(items):
        k = 8 * i
        v += [(a, b, c), (d, b, c), (d, e, c), (a, e, c), (a, b, g), (d, b, g), (d, e, g), (a, e, g)]
        f += [(k + 3, k + 2, k + 1, k), (k + 4, k + 5, k + 6, k + 7), (k, k + 1, k + 5, k + 4), (k + 1, k + 2, k + 6, k + 5), (k + 2, k + 3, k + 7, k + 6), (k + 3, k, k + 4, k + 7)]
    ob = s.mesh(name, v, f, mat, at, smooth=smooth)
    ob.modifiers.clear()
    return ob


def _lamps(s, power=1.5):
    """What shines in a room: attribute piece = (strength, warmth, -, number of the room). Rooms whose number is below `level` are lit; the level is a value node that can move (light_offices)."""
    key = f'office light {power}'
    if key not in s._mats:
        m = bpy.data.materials.new(key)
        if not m.node_tree:
            m.use_nodes = True
        n = Nodes(m.node_tree)
        at = n('Attribute', attribute_name='piece')
        c = n('SeparateColor', in0=at.outputs['Color'])
        v = n('Value')
        v.name, v.outputs[0].default_value = 'level', 0.
        n.put(shader(m), 'Base Color', '#CFCCC5')
        n.put(shader(m), 'Roughness', .85)
        n.put(shader(m), 'Emission Color', n.mix(c.outputs[1], '#FFC98A', '#FFEBD0'))
        n.put(shader(m), 'Emission Strength', n.math('MULTIPLY', n.math('LESS_THAN', at.outputs['Alpha'], v.outputs[0]), n.math('MULTIPLY', c.outputs[0], power)))
        s._mats[key] = m
    return s._mats[key]


def _far_glass(s):
    """Windows of houses in the distance: a dark mirror that can be lit from inside. Ten times cheaper than real rooms."""
    if 'office light far' not in s._mats:
        m = s.mat('plastic gloss #1B2730', Roughness=.05, bump=0).copy()
        m.name = 'office light far'
        n = Nodes(m.node_tree)
        a, v = n('Attribute', attribute_name='piece').outputs['Alpha'], n('Value')
        v.name, v.outputs[0].default_value = 'level', 0.
        n.put(shader(m), 'Emission Color', '#FFD3A0')
        deep = n('TexNoise', Vector=n('TexCoord').outputs['Object'], Scale=.22 / s.u, Detail=1.).outputs[0]                # never an even sheet of light
        n.put(shader(m), 'Emission Strength', n.math('MULTIPLY', n.math('LESS_THAN', a, v.outputs[0]), n.math('MULTIPLY', n.map(deep, .3, .7, .08, .26), n.math('ADD', .5, a))))
        s._mats['office light far'] = m
    return s._mats['office light far']


def building(s, w=30, d=16, floors=6, fh=3.9, at=(0, 0, 0), turn=0, style='fins', bay=1.5, lobby=5.2, skin='aluminium satin #C9CCCE', slab='concrete #C9C6C0', glass='#DCE9E8', seed=1, roof=True, detail=True, name='건물'):
    """style: fins (upright blades before glass), grid (deep stone frame), bands (level bands), brick (walls with single windows). lobby = height of the ground floor. Front to -y."""
    rnd = random.Random(seed)
    G = pane(s, glass, .16) if detail else _far_glass(s)
    out = {'floors': [], 'z': []}
    z = 0.
    lampm = _lamps(s)
    for k in range(floors):
        h = lobby if k == 0 and lobby else fh
        ground = k == 0 and bool(lobby)
        inset = 1.6 if ground and style in ('grid', 'bands') else 0
        W, D = w - 2 * inset, d - 2 * inset
        frame, fac = [], []
        # structure: slab above, columns, core
        cols = [(x, y) for x in np.linspace(-W / 2 + .9, W / 2 - .9, max(2, round(W / 7.5) + 1)) for y in (-D / 2 + .9, D / 2 - .9)]
        frame.append(boxes(s, '기둥', [(x - .28, y - .28, 0, x + .28, y + .28, h - .3) for x, y in cols], slab))
        frame.append(boxes(s, '슬래브', [(-w / 2 + .12, -d / 2 + .12, h - .3, w / 2 - .12, d / 2 - .12, h)], slab))
        frame.append(boxes(s, '코어', [(-w * .16, -d * .16, 0, w * .16, d * .20, h - .3)], 'walnut' if ground else 'plaster #D8D3CA'))
        # rooms behind the glass: ceiling with lamps, each bay group lit or not, blinds at random heights
        cz, v, f, att, blinds, inner, desks = h - .62, [], [], [], [], [], []
        for sd in range(4) if detail else ():
            L, dep = (W, D) if sd % 2 == 0 else (D, W)
            n = max(1, round(L / (bay * 3)))
            rot = {0: lambda x, y: (x, y), 1: lambda x, y: (-y, x), 2: lambda x, y: (-x, -y), 3: lambda x, y: (y, -x)}[sd]

            def add(lst, x0, y0, z0, x1, y1, z1):
                p, q = rot(x0, y0), rot(x1, y1)
                lst.append((min(p[0], q[0]), min(p[1], q[1]), z0, max(p[0], q[0]), max(p[1], q[1]), z1))

            def face(pts, gain):
                k0 = len(v)
                v.extend([(*rot(x, y), z) for x, y, z in pts])
                f.append((k0 + 3, k0 + 2, k0 + 1, k0))
                att.extend([(gain * bright, warm, 0, r)] * 4)
            for i in range(n):
                a0, a1, r = -L / 2 + L * i / n + .02, -L / 2 + L * (i + 1) / n - .02, rnd.random() if not ground else .05 * rnd.random()
                if sd % 2 and (a0 < -L / 2 + 5.7 or a1 > L / 2 - 5.7):        # the corners belong to the rooms on the front
                    continue
                bright, warm = rnd.uniform(.6, 1.25), rnd.random()
                e, q = dep / 2 - .30, dep / 2 - rnd.choice((3.4, 4.6, 5.6))
                face(((a0, -e, cz), (a1, -e, cz), (a1, -q, cz), (a0, -q, cz)), .16)          # ceiling, softly lit
                for j in range(2):                                                          # two slim luminaires
                    x = a0 + (a1 - a0) * (j + .5) / 2
                    face(((x - .07, -e + .5, cz - .03), (x + .07, -e + .5, cz - .03), (x + .07, -q + .5, cz - .03), (x - .07, -q + .5, cz - .03)), 7. if not ground else 9.)
                face(((a0, -q, .12), (a1, -q, .12), (a1, -q, cz), (a0, -q, cz)), .22 if not ground else .30)      # back wall
                if ground:
                    continue
                if i < n - 1:
                    add(inner, a1, -e, .12, a1 + .09, -q, cz)
                for j in range(2):
                    x = a0 + (a1 - a0) * (j + .5) / 2 + rnd.uniform(-.2, .2)
                    y = -e + rnd.choice((.7, 1.1))
                    add(desks, x - .75, y, .82, x + .75, y + .72, .86)
                    add(desks, x - .28, y + .32, .92, x + .28, y + .35, 1.26)
                    if rnd.random() < .45:
                        add(desks, x - .6, -q - .42, .12, x + .5, -q - .06, rnd.choice((1.2, 1.9, 2.2)))
                for j in range(3):
                    if rnd.random() < .34:
                        b0, b1 = a0 + (a1 - a0) * j / 3 + .04, a0 + (a1 - a0) * (j + 1) / 3 - .04
                        add(blinds, b0, -dep / 2 + .16, h - .62 - rnd.choice((.4, .7, 1.1, 1.6)), b1, -dep / 2 + .175, h - .62)
        if detail:
            ce = s.mesh('천장등', v, f, lampm, smooth=0)
            ce.data.attributes.new('piece', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.array(att, 'f').ravel())
            fac.append(ce)
        if inner:
            fac += [boxes(s, '칸막이', inner, 'plaster #CFC8BC'), boxes(s, '책상', desks, 'plastic matt #6E655A')]
        if blinds:
            fac.append(boxes(s, '블라인드', blinds, 'linen #E8E4DA'))
        fac.append(boxes(s, '바닥 마감', [(-W / 2 + .2, -D / 2 + .2, .0, W / 2 - .2, D / 2 - .2, .12)], 'concrete #8F8A82'))
        # skin
        mull, stone, gl, lite = [], [], ([], []), []
        for sd in (0, 1, 2, 3):
            L, dep = (W, D) if sd % 2 == 0 else (D, W)
            n = max(1, round(L / bay))
            b, k_ = L / n, .9996                                        # the sides end a hair before the front: two faces in one place turn black
            rot = {0: lambda x, y: (x, y), 1: lambda x, y: (-y * k_, x * k_), 2: lambda x, y: (-x, -y), 3: lambda x, y: (y * k_, -x * k_)}[sd]

            def box(lst, x0, y0, z0, x1, y1, z1, rot=rot):
                a, c = rot(x0, y0), rot(x1, y1)
                lst.append((min(a[0], c[0]), min(a[1], c[1]), z0, max(a[0], c[0]), max(a[1], c[1]), z1))
            y = -dep / 2
            if style == 'brick' and not ground:
                m = max(1, round(L / 3.2))
                q = L / m
                box(stone, -L / 2, y, 0, L / 2, y + .3, .75)
                box(stone, -L / 2, y, h - .75, L / 2, y + .3, h)
                for i in range(m + 1):
                    x = -L / 2 + i * q
                    box(stone, max(-L / 2, x - q * .24), y, .75, min(L / 2, x + q * .24), y + .3, h - .75)
                for i in range(m):
                    x0, x1 = -L / 2 + i * q + q * .24, -L / 2 + (i + 1) * q - q * .24
                    _glass_quad(gl, rot, x0, x1, y + .20, .75, h - .75, rnd)
                    for x in (x0, (x0 + x1) / 2 - .02, x1 - .05):
                        box(mull, x, y + .14, .75, x + .05, y + .24, h - .75)
                    for zz in (.75, h - .80):
                        box(mull, x0, y + .14, zz, x1, y + .24, zz + .05)
                    box(lite, x0 - .05, y - .06, .70, x1 + .05, y + .1, .75)
                continue
            for i in range(n):
                _glass_quad(gl, rot, -L / 2 + i * b, -L / 2 + (i + 1) * b, y + .10, .12, h - .55 if not ground else h - .35, rnd)
            for i in range(n + 1):
                x = -L / 2 + i * b
                box(mull, x - .03, y + .02, 0, x + .03, y + .16, h)
                if style == 'fins' and not ground:
                    box(lite, x - .035, y - .34, 0, x + .035, y + .02, h)
                if style == 'grid' and i % 2 == 0 and not ground:
                    box(stone, x - .28, y - .42, 0, x + .28, y + .06, h - .62)
            box(mull, -L / 2, y + .02, h - .55 if not ground else h - .35, L / 2, y + .14, h + .02)      # spandrel
            if style == 'grid' and not ground:
                box(stone, -L / 2 - .3, y - .42, h - .62, L / 2 + .3, y + .06, h)
            if style == 'bands' and not ground:
                box(stone, -L / 2 - .5, y - .5, h - 1.0, L / 2 + .5, y + .06, h)
        if ground and style in ('grid', 'bands'):
            fac.append(boxes(s, '필로티 천장', [(-w / 2, -d / 2, h - .3, w / 2, d / 2, h)], 'plaster #E9E5DD'))
            fac.append(boxes(s, '필로티', [(x - .35, y - .35, 0, x + .35, y + .35, h - .3) for x in np.linspace(-w / 2 + .5, w / 2 - .5, max(2, round(w / 8) + 1)) for y in (-d / 2 + .5, d / 2 - .5)], 'limestone'))
        fac.append(boxes(s, '멀리언', mull, 'aluminium satin #3A3D40' if style != 'fins' else skin))
        if stone:
            fac.append(boxes(s, '외장', stone, {'brick': 'brick', 'grid': 'limestone #D9D1C3', 'bands': skin}[style] if style != 'brick' else _brick(s)))
        if lite:
            fac.append(boxes(s, '루버', lite, skin))
        g = s.mesh('유리', *gl, G, smooth=0)
        g.modifiers.clear()
        if not detail:                                                 # every four panes one room
            r = np.repeat([rnd.random() for _ in range(len(gl[1]) // 4 + 1)], 16)[:len(gl[0])]
            g.data.attributes.new('piece', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.column_stack([r * 0, r * 0, r * 0, r]).astype('f').ravel())
        fac.append(g)
        fr, sk = s.group(f'{k + 1}층 골조', *frame, at=(0, 0, 0)), s.group(f'{k + 1}층 외장', *fac, at=(0, 0, 0))
        for o in (fr, sk):
            o.location.z = z * s.u
        out['floors'].append({'frame': fr, 'skin': sk})
        out['z'].append(z)
        z += h
    top = []
    if roof:
        top.append(boxes(s, '파라펫', [(-w / 2, -d / 2, 0, w / 2, -d / 2 + .25, 1.1), (-w / 2, d / 2 - .25, 0, w / 2, d / 2, 1.1), (-w / 2, -d / 2 + .25, 0, -w / 2 + .25, d / 2 - .25, 1.1), (w / 2 - .25, -d / 2 + .25, 0, w / 2, d / 2 - .25, 1.1)], skin if style != 'brick' else _brick(s)))
        top.append(boxes(s, '옥탑', [(-w * .16, -d * .16, 0, w * .16, d * .20, 3.4)], skin))
        top.append(boxes(s, '실외기', [(x, d * .24, .3, x + 1.6, d * .24 + 1.1, 2.) for x in np.arange(-w * .32, w * .28, 2.3)], 'plastic matt #D5D7D8'))
        r = s.group('옥상', *top, at=(0, 0, 0))
        r.location.z = z * s.u
        out['roof'] = r
    out['height'] = z
    out['all'] = s.put(s.group(name, *[o for q in out['floors'] for o in q.values()], *([out['roof']] if roof else []), at=(0, 0, 0)), at, turn)
    return out


def _glass_quad(gl, rot, x0, x1, y, z0, z1, rnd):
    """Each pane leans a hair: reflections break from pane to pane, as on every real front."""
    a, b = rnd.gauss(0, .0022), rnd.gauss(0, .0022)
    k = len(gl[0])
    for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1)):
        gl[0].append((*rot(x, y + a * (x - x0) + b * (z - z0)), z))
    gl[1].append((k, k + 1, k + 2, k + 3))


def _brick(s, color='#9A5B43', mortar='#B9AFA3'):
    """Laid bricks as a material (190 x 57 mm)."""
    key = f'brick {color}'
    if key not in s._mats:
        m = s.mat(f'concrete {color}').copy()
        n = Nodes(m.node_tree)
        co = n('TexCoord')
        p, nr = n('SeparateXYZ', Vector=co.outputs['Object']), n('SeparateXYZ', Vector=co.outputs['Normal'])
        side = n.math('GREATER_THAN', n.math('ABSOLUTE', nr.outputs[0]), .5)
        u = n.mixf(side, p.outputs[0], p.outputs[1])
        b = n('TexBrick', Vector=n('CombineXYZ', in0=u, in1=p.outputs[2]), Color1=color, Color2=tuple(v * .72 for v in lin(color)[:3]) + (1,), Mortar=mortar, Scale=1 / s.u, Mortar_Size=.006, Brick_Width=.2, Row_Height=.067, Bias=-.2)
        n.put(shader(m), 'Base Color', b.outputs[0])
        n.put(shader(m), 'Normal', n('Bump', Height=b.outputs[1], Distance=-.006 * s.u))
        s._mats[key] = m
    return s._mats[key]


# ---- ground ----------------------------------------------------------------------------------------------------------------
def street(s, y=-14, width=9, length=160, walk=5., lanes=2, at=(0, 0), turn=0, cross=None):
    """A road along x with its middle at y: asphalt, kerbs, markings, paved walks on both sides."""
    p = [s.mesh('차도', [(-length / 2, -width / 2, 0), (length / 2, -width / 2, 0), (length / 2, width / 2, 0), (-length / 2, width / 2, 0)], [(0, 1, 2, 3)], s.mat('asphalt #55565A', Roughness=.62), smooth=0)]
    for sg in (-1, 1):
        a = sg * width / 2
        p.append(boxes(s, '연석', [(x, min(a, a + sg * .18), 0, x + .99, max(a, a + sg * .18), .15) for x in np.arange(-length / 2, length / 2, 1.)], 'concrete #BDB9B0'))
        q = planks(s, '보도', length, walk, (.6, .3), 'concrete #A9A399', (-length / 2, a + (sg * .18 if sg > 0 else -.18 - walk), .15), 'bricks', gap=.004, vary=.10)
        p.append(q)
        p.append(s.mesh('길가 선', [(-length / 2, a - sg * .45 - .06, .004), (length / 2, a - sg * .45 - .06, .004), (length / 2, a - sg * .45 + .06, .004), (-length / 2, a - sg * .45 + .06, .004)], [(0, 1, 2, 3)], 'plastic matt #E9E7E0', smooth=0))
    dash = [(x, -.07, .001, x + 3, .07, .005) for x in np.arange(-length / 2, length / 2, 8)]
    p.append(boxes(s, '중앙선', dash if lanes > 2 else [(-length / 2, -.14, .001, length / 2, -.04, .005), (-length / 2, .04, .001, length / 2, .14, .005)], 'plastic matt #E2A92B' if lanes <= 2 else 'plastic matt #E9E7E0'))
    if cross is not None:
        p.append(boxes(s, '횡단보도', [(cross - 2, yy, .001, cross + 2, yy + .45, .006) for yy in np.arange(-width / 2 + .5, width / 2 - .6, .95)], 'plastic matt #E9E7E0'))
    return s.put(s.group('도로', *p, at=(0, 0, 0)), (at[0], at[1] + y, 0), turn)


def paving(s, w, d, at=(0, 0, 0), size=(.9, .45), mat='granite #B3AEA6', name='포장'):
    """Plaza of stone slabs, middle at `at`."""
    return planks(s, name, w, d, size, mat, (at[0] - w / 2, at[1] - d / 2, at[2]), 'bricks', gap=.005, vary=.09)


def skyline(s, near=60, far=280, pitch=66, at=(0, 0), seed=3, gap=None, ground='concrete #A19E96', density=.62, haze=.16):
    """The town around: streets in a grid, blocks with plain houses, small parks. Nothing nearer than `near` to `at` (your site lies in the middle block, about pitch - 12 wide).
    gap=(from, to) in degrees: this side has parks only, for the camera (0 = towards the viewer, 90 = right). haze: how much the air swallows every 40 m; the town steps back behind your building."""
    rnd = random.Random(seed)
    kinds = [merge(s, building(s, 22, 15, f, style=st, seed=9 + i, detail=False, bay=2.4, name='도시')['all']) for i, (f, st) in enumerate(((5, 'brick'), (8, 'grid'), (13, 'bands'), (10, 'fins'), (4, 'grid')))]
    used, p, road, lines, park = set(), [], [], [], []
    n = int(far / pitch) + 1
    R, half, st = far * 6, pitch / 2, 9.
    for i in range(-n, n + 1):
        c = (i + .5) * pitch
        road += [(at[0] - R, at[1] + c - st / 2, -.05, at[0] + R, at[1] + c + st / 2, -.02), (at[0] + c - st / 2, at[1] - R, -.05, at[0] + c + st / 2, at[1] + R, -.019)]
        lines += [(at[0] + x, at[1] + c - .08, -.03, at[0] + x + 4, at[1] + c + .08, -.012) for x in np.arange(-far, far, 9) if abs((x + 2) % pitch - half) > 8] + [(at[0] + c - .08, at[1] + y, -.03, at[0] + c + .08, at[1] + y + 4, -.011) for y in np.arange(-far, far, 9) if abs((y + 2) % pitch - half) > 8]
    spots = []
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, y = i * pitch, j * pitch
            r, a = math.hypot(x, y), math.degrees(math.atan2(x, -y))
            if r > far or (i, j) == (0, 0):
                continue
            free = gap and (a - gap[0]) % 360 < (gap[1] - gap[0]) % 360
            if r < near or free or rnd.random() > density + .25:
                w = pitch / 2 - st / 2 - 3
                park.append((at[0] + x - w, at[1] + y - w, -.04, at[0] + x + w, at[1] + y + w, .02))
                spots += [] if r < near * 1.3 and free else [(at[0] + x + rnd.uniform(-w, w) * .85, at[1] + y + rnd.uniform(-w, w) * .85) for _ in range(9)]
                continue
            for q, (dx, dy) in enumerate(((-13, -14), (13, -14), (-13, 14), (13, 14))):
                if rnd.random() < density:
                    k = rnd.randrange(len(kinds))
                    b = kinds[k] if k not in used else s.copy(kinds[k])
                    used.add(k)
                    p.append(s.put(b, (at[0] + x + dx, at[1] + y + dy, 0), 0 if dy < 0 else 180, rnd.uniform(.85, 1.15)))
                else:
                    spots.append((at[0] + x + dx, at[1] + y + dy))
    s.remove(*[k for i, k in enumerate(kinds) if i not in used])
    if spots:
        one = merge(s, tree(s, 8, seed=21, dense=.16, size=2.3, name='먼 나무'))
        s._plants.clear()
        for i, (x, y) in enumerate(spots):
            p.append(s.put(one if i == 0 else s.copy(one), (x, y, 0), i * 67, .8 + .4 * rnd.random()))
    if park:
        p.append(boxes(s, '공원', park, 'felt #5E6E3C'))
    p += [boxes(s, '길', road, s.mat('asphalt #5A5B5E', Roughness=.7)), boxes(s, '차선', lines, 'plastic matt #DADAD5')]
    p.append(s.mesh('땅', [(-R, -R, -.06), (R, -R, -.06), (R, R, -.06), (-R, R, -.06)], [(0, 1, 2, 3)], ground, smooth=0))
    if haze:
        s.scene.cycles.min_transparent_bounces = 12                    # else rays end at random in the veils: grain in the sky
        m = bpy.data.materials.new('outside haze')
        if not m.node_tree:
            m.use_nodes = True
        m.node_tree.nodes.clear()
        n = Nodes(m.node_tree)
        up = n('SeparateXYZ', Vector=n('TexCoord').outputs['Object']).outputs[2]
        veil = n.map(up, 22 * s.u, 62 * s.u, haze, 0)
        seen = n.math('MULTIPLY', veil, n('LightPath').outputs['Is Camera Ray'])
        m.node_tree.links.new(n('MixShader', in0=seen, in1=n('BsdfTransparent').outputs[0], in2=n('Emission', Color='#C3D3E2', Strength=1.35).outputs[0]).outputs[0], n('OutputMaterial').inputs[0])
        for i in range(6):
            q = near + 12 + 40 * i
            o = s.mesh('안개', [(q * math.cos(a), q * math.sin(a), z) for z in (-.05, 80) for a in np.arange(64) * math.pi / 32], [(j, (j + 1) % 64, 64 + (j + 1) % 64, 64 + j) for j in range(64)], None, (*at, 0), smooth=0)
            o.data.materials.append(m)
            o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
            p.append(o)
    s.stage_parts += p
    return p


def lawn(s, w, d, at=(0, 0, 0), dense=1., h=.07, color='#5F7F35', name='잔디'):
    """Grass with single blades (about 700 a square metre at dense 1: keep it to what the camera sees near by)."""
    n = int(w * d * 700 * dense)
    r = np.random.default_rng(3)
    x, y, a, t, l = r.uniform(-w / 2, w / 2, n), r.uniform(-d / 2, d / 2, n), r.uniform(0, 6.283, n), r.uniform(0, .6, n), h * r.uniform(.6, 1.35, n)
    b = .005 + .004 * r.random(n)
    ca, sa = np.cos(a), np.sin(a)
    v = np.empty((n * 3, 3), 'f')
    v[0::3] = np.stack([x - ca * b, y - sa * b, np.zeros(n)], 1)
    v[1::3] = np.stack([x + ca * b, y + sa * b, np.zeros(n)], 1)
    v[2::3] = np.stack([x - sa * l * t, y + ca * l * t, l], 1)
    me = bpy.data.meshes.new(name)
    me.vertices.add(n * 3)
    me.vertices.foreach_set('co', (v * s.u).ravel())
    me.loops.add(n * 3)
    me.loops.foreach_set('vertex_index', np.arange(n * 3))
    me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(n) * 3)
    me.update()
    tone = np.repeat(np.clip(.5 + .35 * np.sin(x * .9 + 2 * np.sin(y * .5)) * np.sin(y * .7) + r.normal(0, .22, n), 0, 1), 3)
    c = np.zeros((n * 3, 4), 'f')
    c[:, 3] = tone
    me.attributes.new('piece', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c.ravel())
    ob = bpy.data.objects.new(name, me)
    s.scene.collection.objects.link(ob)
    me.materials.append(_leafmat(s, color, .3))
    soil = s.mesh('흙', [(-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (w / 2, d / 2, 0), (-w / 2, d / 2, 0)], [(0, 1, 2, 3)], 'felt #3F4F22', smooth=0)
    return s.put(s.group(name, ob, soil, at=(0, 0, 0)), at)


def hedge(s, w, d=.7, h=.9, at=(0, 0, 0), turn=0, color='#4E6B33', name='생울타리', seed=1):
    """Clipped hedge of leaves along x."""
    rnd = random.Random(seed)
    n = int((w * d + 2 * w * h + 2 * d * h) * 900)
    pl = []
    for _ in range(n):
        q = rnd.random() * (w * d + 2 * (w + d) * h)
        x, y, z = rnd.uniform(-w / 2, w / 2), rnd.uniform(-d / 2, d / 2), rnd.uniform(.03, h)
        if q < w * d:
            z = h
        elif q < w * d + 2 * w * h:
            y = rnd.choice((-d / 2, d / 2))
        else:
            x = rnd.choice((-w / 2, w / 2))
        o = Vector((x / w * 2 if abs(x) > w * .49 else 0, y / d * 2 if abs(y) > d * .49 else 0, 1 if z >= h else .15))
        pl.append((Vector((x, y, z)) + Vector([rnd.gauss(0, .025) for _ in range(3)]), o + Vector([rnd.uniform(-1, 1) for _ in range(3)]) * .9, rnd.uniform(.035, .06), rnd.uniform(-1, 1)))
    lf = _leaves(s, '잎', pl, (.6, .3, 1, .1), _leafmat(s, color, .2), seed)
    inner = s.box('속', w - .08, d - .08, h - .04, edge=.02, mat='felt #2A3A1C')
    return s.put(s.group(name, lf, inner, at=(0, 0, 0)), at, turn)


def lamp_post(s, at=(0, 0, 0), h=4.2, name='가로등', power=120):
    from spaces import bulb
    p = [s.cyl('기둥', .09, h, mat='steel black satin #2A2C2F'), s.cyl('기초', .22, .06, mat='steel black satin #2A2C2F'), s.cyl('등갓', .42, .05, (0, 0, h), edge=.015, mat='steel black satin #2A2C2F'), s.cyl('등', .36, .02, (0, 0, h - .02), mat='glow #FFE0B0 x6')]
    p.append(bulb(s, name, (0, 0, h - .12), power, '#FFD8A6', .12))
    return s.put(s.group(name, *p, at=(0, 0, 0)), at)


# ---- the site --------------------------------------------------------------------------------------------------------------
def crane(s, h=38, jib=32, at=(0, 0, 0), color='#E8B21E', name='타워크레인'):
    """Tower crane. group['top'] is the turning part (spin or turn it), group['hook'] the hook block that can move under the trolley."""
    P = f'plastic matt {color}'
    mast, a = [], .8
    for i in range(int(h / 1.6)):
        z = i * 1.6
        c = [(-a, -a), (a, -a), (a, a), (-a, a)]
        for (x0, y0), (x1, y1) in zip(c, c[1:] + c[:1]):
            mast += [((x0, y0, z), (x0, y0, z + 1.6), .07, .07), ((x0, y0, z), (x1, y1, z), .035, .035), ((x0, y0, z), (x1, y1, z + 1.6), .035, .035)]
    m = _branches(s, '마스트', mast, P, 6)
    foot = s.box('기초', 4.5, 4.5, .8, (0, 0, 0), edge=.03, mat='concrete')
    seg = []

    def truss(x0, x1, w, hh, step):
        n = max(1, round(abs(x1 - x0) / step))
        for i in range(n):
            a0, a1 = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            for y in (-w, w):
                seg.extend([((a0, y, 0), (a1, y, 0), .06, .06), ((a0, y, 0), ((a0 + a1) / 2, 0, hh), .03, .03), ((a1, y, 0), ((a0 + a1) / 2, 0, hh), .03, .03)])
            seg.append(((a0, -w, 0), (a0, w, 0), .03, .03))
            seg.append((((a0 + a1) / 2, 0, hh), ((a0 + a1) / 2 + (a1 - a0) if i < n - 1 else a1, 0, hh if i < n - 1 else 0), .05, .05))
    truss(1., jib, .6, 1.1, 1.9)
    truss(-1., -jib * .32, .6, .7, 1.9)
    for y in (-.6, .6):
        seg += [((-.8, y, 0), (0, 0, 6.5), .06, .06), ((.8, y, 0), (0, 0, 6.5), .06, .06)]
    seg += [((0, 0, 6.5), (jib * .62, 0, 1.1), .025, .025), ((0, 0, 6.5), (jib * .30, 0, 1.1), .025, .025), ((0, 0, 6.5), (-jib * .30, 0, .3), .025, .025)]
    top = [_branches(s, '지브', seg, P, 6), s.box('선회부', 2.2, 2.2, .9, (0, 0, -.95), edge=.05, mat='plastic matt #3A3D40'), s.box('운전실', 1.2, 1.3, 1.9, (1.5, -1.35, -1.6), edge=.08, mat='plastic matt #ECEDEE'), s.box('운전실 유리', 1.22, 1.32, .9, (1.52, -1.35, -.9), edge=.04, mat='glass smoke'),
           *[s.box('웨이트', .55, 1.3, 1.6, (-jib * .32 + .5 + i * .6, 0, -1.5), edge=.03, mat='concrete') for i in range(3)]]
    hx = jib * .6
    hook = s.group('훅', s.box('훅 블록', .4, .25, .7, (0, 0, 0), edge=.04, mat='plastic matt #D62A20'), at=(0, 0, 0))
    hook.location = Vector((hx, 0, -14)) * s.u
    rope = _branches(s, '줄', [((x, 0, 0), (x, 0, 1), .012, .012) for x in (-.14, .14)], 'steel #55585B', 5)
    rope.parent, rope.location = hook, Vector((0, 0, .7)) * s.u
    dr = rope.driver_add('scale', 2).driver                             # always reaches from the block up to the jib
    v = dr.variables.new()
    v.name, v.targets[0].id, v.targets[0].data_path = 'z', hook, 'location[2]'
    dr.expression = f'-z / {s.u} - .7'
    t = s.group('상부', *top, hook, at=(0, 0, 0))
    t.location.z = (int(h / 1.6) * 1.6 + .9) * s.u
    g = s.group(name, m, foot, t, at=(0, 0, 0))
    g['top'], g['hook'] = t.name, hook.name
    return s.put(g, at)


def scaffold(s, w, h, at=(0, 0, 0), turn=0, d=1., net=None, name='비계'):
    """Tube scaffold along x with decks; net: a colour closes it with a dust net."""
    seg = []
    xs, zs = np.linspace(-w / 2, w / 2, max(2, round(w / 1.8) + 1)), np.arange(0, h + .1, 1.9)
    for x in xs:
        for y in (0, -d):
            seg.append(((x, y, 0), (x, y, h + 1), .024, .024))
        seg += [((x, 0, z), (x, -d, z), .02, .02) for z in zs]
    for z in zs:
        for y in (0, -d):
            seg += [((-w / 2, y, z + q), (w / 2, y, z + q), .02, .02) for q in (0, 1.0)]
    p = [_branches(s, '파이프', seg, 'steel satin #B8BBBE', 6), boxes(s, '발판', [(-w / 2, -d + .1, z, w / 2, -.1, z + .05) for z in zs[1:]], 'plywood')]
    if net:
        q = s.mat(f'fabric {net}').copy()
        n = Nodes(q.node_tree)
        o = next(x for x in q.node_tree.nodes if x.type == 'OUTPUT_MATERIAL')
        q.node_tree.links.new(n('MixShader', in0=.35, in1=shader(q).outputs[0], in2=n('BsdfTransparent').outputs[0]).outputs[0], o.inputs[0])
        p.append(s.mesh('분진망', [(-w / 2, -d - .05, 0), (w / 2, -d - .05, 0), (w / 2, -d - .05, h + 1), (-w / 2, -d - .05, h + 1)], [(0, 1, 2, 3)], q, smooth=0))
    return s.put(s.group(name, *p, at=(0, 0, 0)), at, turn)


# ---- light over a day --------------------------------------------------------------------------------------------------------
def open_air(s, turn=-50, up=28, power=1., exposure=None, clouds=.5):
    """Sun and sky for outside pictures. Low sun from the side (up 8 to 30) models a building; noon flattens it. clouds: 0 clear, .5 high thin streaks, 1 nearly covered; they show in the glass too."""
    w = s.sky(turn, up, power)
    if clouds:
        n = Nodes(w.node_tree)
        bg = next(x for x in w.node_tree.nodes if x.type == 'BACKGROUND')
        sky = bg.inputs['Color'].links[0].from_socket
        d = n('SeparateXYZ', Vector=n('TexCoord').outputs['Generated'])
        far = n.math('ADD', n.math('MAXIMUM', d.outputs[2], 0), .14)                  # a flat layer high up: streaks run together towards the horizon
        p = n('CombineXYZ', in0=n.math('DIVIDE', d.outputs[0], far), in1=n.math('MULTIPLY', n.math('DIVIDE', d.outputs[1], far), 2.6))
        big = n('TexNoise', Vector=p, Scale=.55, Detail=9., Roughness=.6, Distortion=.5).outputs[0]
        patch = n('TexNoise', Vector=p, Scale=.16, Detail=2.).outputs[0]
        f = n.math('MULTIPLY', n.map(n.math('ADD', big, n.math('MULTIPLY', n.math('SUBTRACT', patch, .5), .7)), .62 - .24 * clouds, .80 - .20 * clouds), n.map(d.outputs[2], .0, .10))
        k = max(0., min(1., up / 25))
        glow = tuple(a + (b - a) * k for a, b in zip((1., .56, .34), (1., .97, .94)))
        n.put(bg, 'Color', n.mix(n.math('MULTIPLY', f, .85), sky, n('VectorMath', operation='SCALE', in0=glow, Scale=n.math('ADD', .6, n.math('MULTIPLY', n('RGBToBW', Color=sky).outputs[0], 2.1))).outputs[0]))
    s.tone('film', -.2 if exposure is None else exposure)
    s.finish(bloom=.08)
    return s.lights['sun']


def evening_city(s, sun, time, lamps=(), path=((-50, 30), (-68, 12), (-80, 1)), level=.72, lift=1.2, night=.3):
    """Day to night outside: the sun sinks, the sky goes deep blue, one office after the other switches on. sun from open_air(), lamps: lamp_post() and other lights."""
    from spaces import day_to_night
    day_to_night(s, sun, list(lamps), time, path, night, lift, .42)
    t0, t1 = time
    light_offices(s, (t0 + .38 * (t1 - t0), t1), level)


def light_offices(s, time, level=.72):
    """The rooms of all building()s switch on one after the other between two seconds; time=None: on from the start."""
    for m in s._mats.values():
        nd = m.node_tree.nodes.get('level')
        if nd:
            if time:
                s.key(nd.outputs[0], 'default_value', [(time[0], 0), (time[1], level)], 'line')
            else:
                nd.outputs[0].default_value = level
