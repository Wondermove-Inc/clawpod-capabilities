"""Food and drink: citrus, ice, pour, splash, steam, falling things. Sizes in the studio's unit; what is left out has its true size in every unit."""
import math
import bpy
import numpy as np
from mathutils import Vector
from nodes import Nodes, lin, shade, shader
from packs import droplets, in_mm                                  # noqa: F401  (droplets: cold bottles and cans)

FRUIT = {'yuzu': ('#FFCB14', '#F9CB2B'), 'lemon': ('#F7CF1D', '#F2D43A'), 'orange': ('#F2820F', '#F59A2A'), 'lime': ('#4E9A2B', '#B9D867'), 'grapefruit': ('#EE8A4A', '#E8514A'), 'cheonggyul': ('#3F8F3A', '#F0B73A')}


def _peel(s, c):
    m = s.mat(f'wax {c}', Roughness=.42).copy()
    n = Nodes(m.node_tree)
    p = shader(m)
    co = n('TexCoord').outputs['Object']
    v = n('TexVoronoi', feature='SMOOTH_F1', Vector=co, Scale=1 / (2.1 * s.mm), Smoothness=.35).outputs[0]
    pit = n.map(v, .05, .42)                                              # 0 in the middle of a pore
    big = n('TexNoise', Vector=co, Scale=1 / (16 * s.mm), Detail=3.).outputs[0]
    n.put(p, 'Base Color', n.mix(pit, shade(c, .82), n.mix(n.map(big, .35, .65), shade(c, .90), shade(c, 1.08))))
    n.put(p, 'Normal', n('Bump', Height=n.math('ADD', pit, n.math('MULTIPLY', big, 5.)), Distance=.34 * s.mm, Strength=1.).outputs[0])
    n.put(p, 'Subsurface Weight', .25)
    return m


def _pulp(s, c, d):
    m = s.mat(f'wax {c}').copy()
    n = Nodes(m.node_tree)
    p = shader(m)
    co = n('SeparateXYZ', Vector=n('TexCoord').outputs['Object'])
    a, r = n.math('ARCTAN2', co.outputs[1], co.outputs[0]), n.math('SQRT', n.math('ADD', n.math('POWER', co.outputs[0], 2), n.math('POWER', co.outputs[1], 2)))
    r_ = n.math('DIVIDE', r, d * .5 * s.u)
    # Sacs are drops that point to the middle: long along the radius, their number round the edge stays the same.
    v = n('TexVoronoi', feature='SMOOTH_F1', Smoothness=.25, Vector=n('CombineXYZ', in0=n.math('MULTIPLY', a, 9.), in1=n.math('MULTIPLY', r_, 3.4), in2=0.), Scale=1.).outputs[0]
    skin = n.map(v, .42, .72)
    n.put(p, 'Base Color', n.mix(n.math('MULTIPLY', skin, .55), n.mix(n.map(r_, .15, .9), shade(c, 1.15), shade(c, .88)), n.mix(.4, shade(c, 1.2), '#FFF4D2')))
    n.put(p, 'Normal', n('Bump', Height=n.math('SUBTRACT', 1., v), Distance=.55 * s.mm, Strength=.8).outputs[0])
    for k, x in (('Roughness', .22), ('Subsurface Weight', .85), ('Subsurface Scale', 6 * s.mm), ('Emission Strength', .16), ('Emission Color', shade(c, 1.1)), ('Coat Weight', .5), ('Coat Roughness', .06)):
        n.put(p, k, x)                                                   # the glow stands for light that passes through the thin flesh
    return m


def _pith(s, c):
    """The thin skins between the segments: pale, light shines through."""
    m = s.mat(f'wax {c}').copy()
    n = Nodes(m.node_tree)
    for k, x in (('Base Color', n.mix(.62, lin(c), '#FFF7DF')), ('Subsurface Weight', .8), ('Subsurface Scale', 5 * s.mm), ('Emission Strength', .12), ('Emission Color', lin(c)), ('Roughness', .4)):
        n.put(shader(m), k, x)
    return m


@in_mm('at', 'd', 't')
def citrus(s, name='유자', kind='yuzu', d=70, part='slice', at=(0, 0, 0), t=7, seed=1):
    """part: slice (t thick, lying flat), half (cut face up) or whole. kinds: yuzu, lemon, orange, lime, grapefruit, cheonggyul."""
    rnd = np.random.default_rng(seed)
    peel, pulp = FRUIT[kind]
    r = d / 2
    if part == 'whole':
        a = np.linspace(-math.pi / 2, math.pi / 2, 40)
        prof = [(max(0, r * math.cos(q) * (1 - .015 * math.cos(6 * q))), r * .92 + r * .92 * math.sin(q) - (2.2 * math.exp(-((math.pi / 2 - q) / .16) ** 2) * d / 70)) for q in a]
        body = s.lathe(name, prof, at, _peel(s, peel))
        stem = s.cyl(name + ' 꼭지', d * .07, d * .03, (at[0], at[1], at[2] + r * 1.78), mat='rubber #5E7038')
        return s.group(name, body, stem, at=(at[0], at[1], at[2] + r * .92))
    e = min(1.2, t * .2)
    if part == 'half':
        t = r * .92
        skin = s.lathe(name + ' 껍질', [(r * math.sin(q), t - t * math.cos(q)) for q in np.linspace(0, math.pi / 2, 30)] + [(r, t), (r * .955, t - .1), (0, t - .1)], mat=_peel(s, peel))
    else:
        skin = s.lathe(name + ' 껍질', [(r * .945, 0), (r, 0, e), (r, t, e), (r * .945, t), (r * .945, 0)], mat=_peel(s, peel))
    pith = s.cyl(name + ' 속껍질', d * .95, .5 if part == 'half' else t + .16, (0, 0, t - .42 if part == 'half' else -.08), edge=.1, mat=_pith(s, pulp))
    n, parts, mat = int(rnd.integers(9, 12)), [skin, pith], _pulp(s, pulp, d)
    gap, cuts = d * .0035, np.cumsum(np.concatenate([[0], rnd.uniform(.82, 1.18, n)]))
    cuts = cuts / cuts[-1] * 2 * math.pi
    for i in range(n):
        a0, a1 = cuts[i], cuts[i + 1]
        m, R, q = (a0 + a1) / 2, r * (.905 + rnd.uniform(-.012, .008)), gap / math.sin((a1 - a0) / 2) + r * .035
        cx, cy = q * math.cos(m), q * math.sin(m)
        w = (a1 - a0) / 2 - gap / R
        out = [(cx, cy, d * .012)] + [(R * math.cos(m + w * k), R * math.sin(m + w * k), d * .045 if abs(k) == 1 else 0) for k in (-1, -.6, -.2, .2, .6, 1)]
        parts.append(s.plate(name + ' 알맹이', out, 1.4 if part == 'half' else t + 1.0, (0, 0, t - .7 if part == 'half' else -.5), mat, .55 if part == 'half' else .8))
    g = s.group(name, *parts, at=(0, 0, 0 if part == 'half' else t / 2))
    return s.put(g, at=(at[0], at[1], at[2] + (0 if part == 'half' else t / 2)))


@in_mm('at', 'L', 'w')
def leaf(s, name='잎', L=60, w=26, at=(0, 0, 0), curl=.25, mat='plastic matt #3E7A36'):
    """One glossy leaf with a middle rib, lying."""
    v, f, N, M, k = [], [], 28, 12, w / 26                                # k: ribs and thickness follow the size of the leaf
    for i in range(N + 1):
        t = i / N
        hw = w / 2 * math.sin(math.pi * t ** .85) ** .8 * (1 - .15 * t) + .15 * k
        for j in range(M + 1):
            q = j / M * 2 - 1
            v.append((L * t, hw * q, L * curl * t * t - abs(q) * hw * -.28 + .5 * k * math.sin(t * 38 - abs(q) * 5) * abs(q) * (1 - abs(q)) - (.5 * k if j == M // 2 else 0)))
    f = [(i * (M + 1) + j, (i + 1) * (M + 1) + j, (i + 1) * (M + 1) + j + 1, i * (M + 1) + j + 1) for i in range(N) for j in range(M)]
    o = s.mesh(name, v, f, s.mat(mat, Roughness=.35, Coat_Weight=.35, Coat_Roughness=.2), at, smooth=80)
    m = o.modifiers.new('thick', 'SOLIDIFY')
    m.thickness = .35 * k * s.u
    return o


@in_mm('at', 'a')
def ice(s, name='얼음', a=26, at=(0, 0, 0), seed=1, clear=True):
    """An ice cube with melted edges and uneven faces."""
    rnd = np.random.default_rng(seed)
    o = s.box(name, a, a * rnd.uniform(.85, 1.05), a * rnd.uniform(.8, 1), at, edge=a * .2)
    tex = bpy.data.textures.new(name, 'CLOUDS')
    tex.noise_scale = a * .8 * s.u
    sub = o.modifiers.new('fine', 'REMESH')
    sub.mode, sub.voxel_size, sub.use_smooth_shade = 'VOXEL', a / 34 * s.u, True
    dsp = o.modifiers.new('melt', 'DISPLACE')
    dsp.texture, dsp.strength, dsp.mid_level = tex, a * .10 * s.u, .5
    sm = o.modifiers.new('smooth', 'SMOOTH')
    sm.iterations = 6
    o = s._bake(o)
    o.data.shade_smooth()
    return s.paint(o, 'glass' if clear else 'ice')


@in_mm('at', 'speed', 'size', 'gravity')
def burst(s, at, t, n=240, speed=480, spread=38, size=(.3, 2.2), up=(0, 0, 1), life=1.2, mat='water', gravity=900, seed=1, drag=1.6):
    """Drops that shoot out of a point at t seconds and fall: opening a can, a splash, juice of a pressed fruit. speed and gravity in units per second (slow motion: smaller). mat='spray' with a light behind it: a fine mist that shines (size=(.05, .5), n=3000); water: single clear drops."""
    rng = np.random.default_rng(seed)
    axis, u = Vector(up).normalized(), s.u
    if mat == 'spray':                                                       # fine drops with light behind them are bright, not dark glass: as water they read as gravel
        mat = s.mat('plastic gloss #FFFFFF', Roughness=.12, Transmission_Weight=.55, Emission_Color='#FFFFFF', Emission_Strength=.10)
    base = [s.ball(f'물보라 {i}', 1, mat=mat) for i in range(3)]
    out = []
    for i in range(n):
        o = base[i] if i < 3 else s.copy(base[i % 3])
        r = size[0] + (size[1] - size[0]) * rng.random() ** 5
        a, b = rng.uniform(0, 2 * math.pi), math.radians(spread) * rng.random() ** .6
        side = axis.orthogonal().normalized()
        d = axis * math.cos(b) + (side * math.cos(a) + axis.cross(side) * math.sin(a)) * math.sin(b)
        v = d * speed * rng.uniform(.35, 1.)
        t0 = t + rng.uniform(0, .10)
        p0 = Vector(at) + Vector(rng.uniform(-2, 2, 3))

        def f(q, v=v, t0=t0, p0=p0):
            k = max(0., q - t0)
            e = (1 - math.exp(-drag * k)) / drag
            return (p0 + v * e + Vector((0, 0, -.5 * gravity * k * k))) * u
        s.follow(o, 'location', f)
        s.follow(o, 'scale', lambda q, r=r, t0=t0: (r * min(1, max(0, (q - t0) / .05)) * min(1, max(0, (t0 + life - q) / .2)),) * 3)
        s.show(o, t, t + life + .1)
        out.append(o)
    return out


@in_mm('at', 'h')
def flame(s, name='불꽃', at=(0, 0, 0), h=32, power=1., seed=1):
    """A candle flame that flickers and lights what is round it. at = tip of the wick; power 1 = a candle on a table in the evening."""
    w = h * .145
    o = s.lathe(name, [(0, 0), (w * .75, h * .14), (w, h * .32), (w * .66, h * .60), (w * .2, h * .87), (0, h)], at, 'glow #FFB347 x14', smooth=True)
    m = o.active_material = o.active_material.copy()
    n = Nodes(m.node_tree)
    z = n.math('DIVIDE', n('SeparateXYZ', Vector=n('TexCoord').outputs['Object']).outputs[2], h * s.u)
    n.put(shader(m), 'Emission Color', n.ramp(z, [(0, '#3A5BD9'), (.16, '#FF8A2B'), (.4, '#FFC668'), (.9, '#FFA43A')]))
    n.put(shader(m), 'Emission Strength', n.map(z, 0, .3, 1.5, 15.))
    o.visible_shadow = False
    ld = bpy.data.lights.new(name, 'POINT')
    ld.color, ld.shadow_soft_size = (1, .56, .24), h * .18 * s.u
    ld.energy = power * 40 * (max(h, 1e-6) * s.u) ** 2 * 10
    lo = bpy.data.objects.new(name + ' 빛', ld)
    s.scene.collection.objects.link(lo)
    lo.location = (0, 0, h * .45 * s.u)
    lo.parent = o
    s.lights[name] = lo
    if s.seconds:                                                     # whole cycles: loops with the film
        c, e = max(1, round(s.seconds * 1.3)), ld.energy
        f = lambda t: .10 * math.sin(2 * math.pi * c * t / s.seconds + seed) + .06 * math.sin(2 * math.pi * (3 * c - 1) * t / s.seconds) + .04 * math.sin(2 * math.pi * (5 * c + 2) * t / s.seconds + 2)
        s.follow(ld, 'energy', lambda t: e * (1 + f(t)))
        s.follow(o, 'scale', lambda t: (1 - .3 * f(t), 1 - .3 * f(t), 1 + f(t)))
        s.follow(o, 'rotation_euler', lambda t: (.05 * math.sin(2 * math.pi * c * t / s.seconds), .07 * math.sin(2 * math.pi * (c + 1) * t / s.seconds + seed), 0))
    return o
