"""Materials by name: 'oak', 'plastic matt #E4572E', 'glass amber'. Sizes of grain are real, taken from the object's own space."""
import re
import bpy
from nodes import Nodes, lin, shade, shader, source

METALS = {'aluminium': '#F1F1F0', 'aluminum': '#F1F1F0', 'steel': '#C9C6C2', 'stainless': '#CFCDCA', 'chrome': '#E4E6E8', 'gold': '#FFD27A', 'rosegold': '#F3BFA5',
          'copper': '#F0A987', 'brass': '#EBCF8B', 'silver': '#F7F5F0', 'titanium': '#B9B2AA', 'iron': '#8F8B87', 'bronze': '#C79A63'}


def _clean(t):
    return re.sub(r'\s+', ' ', t).strip().lower()


class Mat:
    """One material while it is being made."""

    def __init__(self, name, mm):
        self.m = bpy.data.materials.new(name)
        if not self.m.node_tree:
            self.m.use_nodes = True
        self.mm = mm                                     # length of one millimetre in this scene
        self.t = self.m.node_tree
        self.n = Nodes(self.t)
        self.p = shader(self.m)
        self.co = self.n('TexCoord').outputs['Object']

    def set(self, **kw):
        for k, v in kw.items():
            self.n.put(self.p, k, v)
        return self

    def noise(self, size, detail=4., rough=.55, stretch=(1, 1, 1), dist=0., w=None):
        """Noise with spots of about `size` mm."""
        v = self.co
        if stretch != (1, 1, 1):
            v = self.n('Mapping', Vector=v, Scale=stretch).outputs[0]
        kw = dict(noise_dimensions='4D', W=w) if w is not None else {}
        return self.n('TexNoise', Vector=v, Scale=1 / (size * self.mm), Detail=detail, Roughness=rough, Distortion=dist, **kw).outputs[0]

    def warp(self, size, amount, v=None):
        """The object's space, pushed about by up to `amount` mm in waves of `size` mm."""
        n = self.n
        d = n('VectorMath', operation='SUBTRACT', in0=n('TexNoise', Vector=self.co, Scale=1 / (size * self.mm)).outputs[1], in1=(.5, .5, .5)).outputs[0]
        d = n('VectorMath', operation='SCALE', in0=d, Scale=4 * amount * self.mm).outputs[0]
        return n('VectorMath', operation='ADD', in0=v if v is not None else self.co, in1=d).outputs[0]

    def bump(self, height, depth, normal=None, strength=1.):
        """Relief of `depth` mm."""
        kw = {'Normal': normal} if normal is not None else ({'Normal': source(self.p.inputs['Normal'])} if self.p.inputs['Normal'].is_linked else {})
        b = self.n('Bump', Height=height, Distance=depth * self.mm, Strength=strength, **kw).outputs[0]
        self.n.put(self.p, 'Normal', b)
        return b

    def worn(self, r, spread=.12, size=40):
        """Roughness that is never perfectly even."""
        f = self.noise(size, 5, .6)
        self.set(Roughness=self.n.map(f, .3, .7, r * (1 - spread), min(1, r * (1 + spread)), False))


# ---- recipes: (Mat, colour or None, words) -> None -------------------------------------------------------------

def plastic(x, c, w):
    c = c or '#ECEBE7'
    if 'gloss' in w or 'glossy' in w:
        x.set(Base_Color=c, IOR=1.5, Subsurface_Weight=.06, Subsurface_Radius=(1, .9, .8), Subsurface_Scale=1.2 * x.mm)
        x.worn(.12, .25, 60)
        x.bump(x.noise(14, 1), .012)
    elif 'soft' in w:
        x.set(Base_Color=c, Sheen_Weight=.18, Sheen_Roughness=.45, Specular_IOR_Level=.35)
        x.worn(.62, .08)
        x.bump(x.noise(.25, 2), .006)
    else:
        x.set(Base_Color=c, IOR=1.46, Subsurface_Weight=.05, Subsurface_Radius=(1, .9, .8), Subsurface_Scale=1 * x.mm)
        x.worn(.42, .1)
        x.bump(x.noise(.45, 3, .6), .012)


def powder(x, c, w):
    """Powder coating on metal: matt with the fine orange peel of baked paint; 'gloss' or 'coarse' (hammer finish)."""
    x.set(Base_Color=c or '#2B2D30', IOR=1.5)
    x.worn(.24 if 'gloss' in w else .5, .1)
    x.bump(x.noise(1.6 if 'coarse' in w else .75, 2, .5), .09 if 'coarse' in w else .035)
    x.bump(x.noise(.16, 2, .5), .008)


def clay(x, c, w):
    x.set(Base_Color=c or '#F0C9B0', Roughness=.75, Subsurface_Weight=.25, Subsurface_Radius=(1, .55, .4), Subsurface_Scale=3 * x.mm, Specular_IOR_Level=.25)
    x.bump(x.noise(22, 3, .5), .35)
    x.bump(x.noise(1.6, 3, .6), .04)


def ceramic(x, c, w):
    c = c or '#F2EEE6'
    if 'matt' in w or 'raw' in w:
        x.set(Base_Color=c)
        x.worn(.6, .1)
        x.bump(x.noise(.7, 4, .6), .03)
        return
    speck = x.n.map(x.noise(1.1, 2, .5), .70, .74) if 'speckled' in w else 0
    x.set(Base_Color=x.n.mix(speck, lin(c), shade(c, .25)), Roughness=.4, Coat_Weight=1., Coat_Roughness=.05, Coat_IOR=1.5)
    x.bump(x.noise(18, 2), .12)
    x.set(Coat_Normal=x.p.inputs['Normal'].links[0].from_socket)


def metal(x, c, w):
    base = next((METALS[k] for k in METALS if k in w.split()), '#E2E2E0')
    col = lin(c or base)
    if 'black' in w and not c:
        col = lin('#26272A')
    x.set(Metallic=1., Base_Color=col, Specular_Tint=(1, 1, 1, 1))
    if 'brushed' in w:
        axis = (60, 1, 60) if 'across' in w else (1, 60, 60)         # streaks run along x, or y with 'across'
        f = x.noise(9, 3, .7, stretch=axis)
        x.set(Roughness=x.n.map(f, .25, .75, .2, .38, False), Base_Color=x.n.mix(x.n.map(f, .3, .7), tuple(v * .84 for v in col[:3]) + (1,), col))
        x.bump(f, .006)
    elif 'spun' in w:                                                # turned on a lathe: rings around z
        s = x.n('SeparateXYZ', Vector=x.co)
        r = x.n.math('SQRT', x.n.math('ADD', x.n.math('MULTIPLY', s.outputs[0], s.outputs[0]), x.n.math('MULTIPLY', s.outputs[1], s.outputs[1])))
        f = x.n('TexNoise', noise_dimensions='1D', W=x.n.math('DIVIDE', r, .35 * x.mm), Scale=1., Detail=3.).outputs[0]
        x.set(Roughness=.24, Anisotropic=.75, Tangent=x.n('Tangent', direction_type='RADIAL', axis='Z').outputs[0])
        x.bump(f, .003)
    elif any(k in w for k in ('anodised', 'anodized', 'satin', 'matt', 'blasted')):
        x.worn(.34, .08)
        x.bump(x.noise(.22, 2, .7), .006)
    elif 'cast' in w or 'hammered' in w:
        x.worn(.45)
        x.bump(x.noise(1.2 if 'cast' in w else 9, 3, .6), .08 if 'cast' in w else .5)
    else:
        x.worn(.07, .35, 30)
        x.bump(x.noise(26, 1), .01)


def carpaint(x, c, w):
    c = c or '#B3121D'
    v = x.n('TexVoronoi', Vector=x.co, Scale=1 / (.35 * x.mm))
    flake = x.n('NormalMap', Strength=.12, Color=v.outputs['Color'])
    face = x.n('LayerWeight', Blend=.35).outputs['Facing']
    x.set(Base_Color=x.n.mix(face, lin(c), shade(c, .35)), Metallic=.55, Roughness=.34, Coat_Weight=1., Coat_Roughness=.02, Coat_IOR=1.6)
    x.n.put(x.p, 'Normal', flake)


def glass(x, c, w):
    tint = {'amber': '#D4924A', 'green': '#6FA57F', 'blue': '#6C98CF', 'smoke': '#8E8E92', 'brown': '#9C6A44'}
    col = lin(c or next((tint[k] for k in tint if k in w.split()), '#FFFFFF'))
    rough = .28 if 'frosted' in w else 0.
    x.set(Base_Color=col, Transmission_Weight=1., Roughness=rough, IOR=1.5)
    if rough:
        x.bump(x.noise(.3, 2), .004)
    out = next(n for n in x.t.nodes if n.type == 'OUTPUT_MATERIAL')
    # Clear shadows instead of black ones: light passes as through coloured film.
    ray = x.n('LightPath')
    face = x.n('LayerWeight', Blend=.25).outputs['Facing']
    veil = x.n('BsdfTransparent', Color=x.n.mix(face, tuple(.25 + .75 * v for v in col[:3]) + (1,) if col[:3] != (1, 1, 1) else (.96, .97, .97, 1), (.35, .35, .35, 1)))
    use = x.n.math('MAXIMUM', ray.outputs['Is Shadow Ray'], ray.outputs['Is Diffuse Ray'])
    x.t.links.new(x.n('MixShader', in0=use, in1=x.p.outputs[0], in2=veil.outputs[0]).outputs[0], out.inputs[0])


def liquid(x, c, w):
    """Colour grows with depth. depth: the thickness in mm at which the full colour is seen."""
    col = lin(c or ('#FFFFFF' if 'water' in w else '#E8A33D'))
    x.set(Base_Color=(1, 1, 1, 1), Transmission_Weight=1., Roughness=0., IOR=1.33)
    out = next(n for n in x.t.nodes if n.type == 'OUTPUT_MATERIAL')
    ray = x.n('LightPath')
    use = x.n.math('MAXIMUM', ray.outputs['Is Shadow Ray'], ray.outputs['Is Diffuse Ray'])
    x.t.links.new(x.n('MixShader', in0=use, in1=x.p.outputs[0], in2=x.n('BsdfTransparent', Color=(1, 1, 1, 1)).outputs[0]).outputs[0], out.inputs[0])
    if col[:3] != (1, 1, 1):
        m = re.search(r'depth (\d+)', w)
        import math
        d = float(m[1]) if m else 40.
        k = [-math.log(max(v, .004)) for v in col[:3]]
        top = max(k)
        vol = x.n('VolumeAbsorption', Color=tuple(1 - v / top for v in k) + (1,), Density=top / (d * x.mm))
        x.t.links.new(vol.outputs[0], out.inputs['Volume'])


def wood(x, c, w):
    pal = {'walnut': ('#3A2417', '#5E3D27', '#7B5236'), 'oak': ('#9A7446', '#BC9462', '#D3AF7D'), 'ash': ('#BFA27B', '#D9C09A', '#E6D3B4'),
           'birch': ('#D2B287', '#E3C9A2', '#EDD9B9'), 'cherry': ('#7A3F22', '#9C5A35', '#B87347'), 'ebony': ('#15100D', '#231A15', '#33261E')}
    a, b, e = pal[next((k for k in pal if k in w.split()), 'oak')]
    if c:
        a, b, e = shade(c, .55), lin(c), shade(c, 1.35)
    n = x.n
    warp = x.noise(190, 2, .5, stretch=(.12, 1, 1))                   # boards run along x
    s = n('SeparateXYZ', Vector=x.co)
    # Annual rings of a log lying below the board: rings in the end grain, long flames on the face.
    y = n.math('ADD', n.math('DIVIDE', s.outputs[1], x.mm), n.math('MULTIPLY', warp, 95))
    z = n.math('ADD', n.math('DIVIDE', s.outputs[2], x.mm), n.math('ADD', 70, n.math('MULTIPLY', x.noise(420, 1, .5, stretch=(.2, 1, 1), dist=.2), 60)))
    r = n.math('SQRT', n.math('ADD', n.math('MULTIPLY', y, y), n.math('MULTIPLY', z, z)))
    ring = n.math('FRACT', n.math('DIVIDE', r, 7.5))
    ring = n.map(ring, 0, .82, 0, 1, False)
    late = n.math('SUBTRACT', ring, n.map(n.math('FRACT', n.math('DIVIDE', r, 7.5)), .86, 1.))
    fibre = x.noise(3.2, 6, .7, stretch=(.03, 1, 1))
    pore = n.map(x.noise(.55, 2, .6, stretch=(.045, 1, 1)), .60, .70)
    tone = n.math('ADD', n.math('MULTIPLY', late, .5), n.math('MULTIPLY', fibre, .55))
    col = n.ramp(tone, [(.22, e), (.52, b), (.86, a)])
    col = n.mix(n.math('MULTIPLY', pore, .55), col, shade(a, .45))
    x.set(Base_Color=col, Roughness=n.map(fibre, .3, .7, .38, .55, False), Specular_IOR_Level=.4)
    if 'lacquered' in w or 'gloss' in w:
        x.set(Coat_Weight=.7, Coat_Roughness=.12)
    x.bump(n.math('SUBTRACT', fibre, n.math('MULTIPLY', pore, .8)), .05)


def stone(x, c, w):
    n = x.n
    if 'marble' in w:
        dark = 'black' in w
        c = lin(c or ('#17181A' if dark else '#EFEDE9'))
        line = lambda size, wide, warp, detail: n.map(n.math('ABSOLUTE', n.math('SUBTRACT', x.noise(size, detail, .58, stretch=(1, .55, 1), dist=warp), .5)), 0, wide, 1, 0)
        some = n.map(x.noise(150, 3, w=3.), .42, .62)                     # a vein comes and goes
        halo = n.math('MULTIPLY', line(230, .07, 1.1, 5), .08 if dark else .32)
        v = n.math('ADD', n.math('ADD', n.math('MULTIPLY', line(230, .011, 1.1, 5), n.math('ADD', n.math('MULTIPLY', some, .6), .3)), halo), n.math('MULTIPLY', line(95, .009, 1.4, 4), n.math('MULTIPLY', some, .45)), clamp=True)
        cloud = n.map(x.noise(330, 4), .35, .7)
        base = n.mix(n.math('MULTIPLY', cloud, .5), c, shade(c, 1.6 if dark else .86))
        x.set(Base_Color=n.mix(v, base, '#D9CDB8' if dark else '#8B8C90'), Subsurface_Weight=0. if dark else .08, Subsurface_Radius=(1, 1, 1), Subsurface_Scale=3 * x.mm)
        x.worn(.10 if 'matt' not in w else .4, .3)
    elif 'travertine' in w:
        c = c or '#D6CBB6'
        wavy = x.warp(60, 5)
        band = n('TexNoise', Vector=n('Mapping', Vector=wavy, Scale=(.05, .05, 1)).outputs[0], Scale=1 / (9 * x.mm), Detail=7., Roughness=.62).outputs[0]
        col = n.ramp(n.math('ADD', n.math('MULTIPLY', band, .75), n.math('MULTIPLY', x.noise(30, 5, .6), .25)), [(.30, shade(c, .50)), (.43, shade(c, .80)), (.55, c), (.72, shade(c, 1.25))])
        hole = n.math('MULTIPLY', n.map(x.noise(6, 5, .7, stretch=(.35, .35, 1.6)), .60, .66), n.map(band, .52, .40))
        x.set(Base_Color=n.mix(hole, col, shade(c, .22)))
        x.worn(.55, .15)
        x.bump(n.math('MULTIPLY', hole, -1.), 1.6)
        x.bump(x.noise(1.2, 4), .05)
    elif 'terrazzo' in w:
        c = c or '#E9E4DB'
        v = n('TexVoronoi', Vector=x.warp(9, 2), Scale=1 / (13 * x.mm), Randomness=1.)
        edge = n('TexVoronoi', feature='DISTANCE_TO_EDGE', Vector=x.warp(9, 2), Scale=1 / (13 * x.mm))
        pick = n('SeparateColor', in0=v.outputs['Color'])
        chip = n.ramp(pick.outputs[0], [(0, '#B9AFA2'), (.3, '#7C7A76'), (.5, '#D8B89A'), (.7, '#F6F4F0'), (.88, '#A65F43')], 'CONSTANT')
        on = n.math('MULTIPLY', n.map(edge.outputs[0], .07, .09), n.math('GREATER_THAN', pick.outputs[1], .42))
        x.set(Base_Color=n.mix(on, lin(c), chip))
        x.worn(.22, .2)
    elif 'granite' in w:
        c = c or '#8E8C89'
        f = x.noise(2.6, 5, .75)
        x.set(Base_Color=n.ramp(f, [(.3, shade(c, .12)), (.45, shade(c, .6)), (.55, c), (.68, shade(c, 1.9))]))
        x.worn(.2 if 'polished' in w else .55)
    elif 'slate' in w or 'basalt' in w:
        c = c or '#3B3D40'
        f = x.noise(60, 8, .65, stretch=(1, 1, 3))
        x.set(Base_Color=n.ramp(f, [(.3, shade(c, .6)), (.7, shade(c, 1.4))]))
        x.worn(.5, .25, 25)
        x.bump(f, 1.5)
        x.bump(x.noise(2.5, 4), .15)
    else:                                                             # limestone, sandstone
        c = c or '#CFC4B2'
        x.set(Base_Color=n.ramp(x.noise(70, 8, .62), [(.3, shade(c, .82)), (.7, shade(c, 1.12))]), Roughness=.8, Specular_IOR_Level=.3)
        x.bump(x.noise(5, 6, .7), .35)


def concrete(x, c, w):
    c = c or '#A9A7A2'
    n = x.n
    f = n.math('ADD', n.math('MULTIPLY', x.noise(420, 6, .6), .6), n.math('MULTIPLY', x.noise(26, 5, .6), .4))
    pit = n.map(x.noise(6, 2, .4), .72, .77)
    x.set(Base_Color=n.mix(pit, n.ramp(f, [(.33, shade(c, .72)), (.52, c), (.7, shade(c, 1.18))]), shade(c, .45)), Specular_IOR_Level=.3)
    x.worn(.72, .12, 120)
    x.bump(n.math('SUBTRACT', x.noise(3, 5, .6), n.math('MULTIPLY', pit, 3)), .16)


def plaster(x, c, w):
    c = c or '#EFE9DF'
    x.set(Base_Color=x.n.ramp(x.noise(380, 5, .6), [(.3, shade(c, .93)), (.7, c)]), Roughness=.85, Specular_IOR_Level=.2)
    x.bump(x.noise(60, 5, .55, stretch=(.6, 1, 1)), 1.1 if 'rough' in w or 'microcement' in w else .25)
    x.bump(x.noise(1.4, 3), .05)


def paper(x, c, w):
    kraft = 'kraft' in w or 'cardboard' in w
    c = c or ('#BF9468' if kraft else '#F6F3EC')
    f = x.noise(1.6, 6, .75, stretch=(.35, 1, 1) if kraft else (1, 1, 1))
    x.set(Base_Color=x.n.mix(x.n.map(f, .3, .7), shade(c, .82 if kraft else .97), lin(c)), Specular_IOR_Level=.3, Sheen_Weight=.05)
    x.worn(.82 if 'coated' not in w else .32, .06)
    x.bump(f, .035 if kraft else .02)
    if 'glossy' in w or 'gloss' in w:
        x.set(Coat_Weight=.8, Coat_Roughness=.08)


def fabric(x, c, w):
    n = x.n
    c = c or '#8A8D86'
    pitch = 1.1 if 'knit' in w or 'coarse' in w else (.55 if 'linen' in w or 'canvas' in w else .8)
    v = n('Mapping', Vector=x.co, Rotation=(0, 0, .785) if 'twill' in w else (0, 0, 0)).outputs[0]
    s = n('SeparateXYZ', Vector=x.warp(22, .10 if 'linen' not in w else .3, v))
    nor = n('SeparateXYZ', Vector=n('TexCoord').outputs['Normal'])
    k = 3.14159 / (pitch * x.mm)
    # Threads: use the two axes that lie in the surface, chosen by the normal.
    up = n.math('GREATER_THAN', n.math('ABSOLUTE', nor.outputs[2]), .6)
    side = n.math('GREATER_THAN', n.math('ABSOLUTE', nor.outputs[0]), n.math('ABSOLUTE', nor.outputs[1]))
    a = n.mixf(n.math('MULTIPLY', side, n.math('SUBTRACT', 1, up)), s.outputs[0], s.outputs[1])
    b = n.mixf(up, s.outputs[2], s.outputs[1])
    sa, sb = n.math('SINE', n.math('MULTIPLY', a, k)), n.math('SINE', n.math('MULTIPLY', b, k))
    weave = n.math('MULTIPLY', n.math('ADD', n.math('MULTIPLY', sa, sb), 1), .5)
    fuzz = x.noise(.4, 4, .7)
    h = n.math('ADD', weave, n.math('MULTIPLY', fuzz, .35))
    tone = x.noise(6, 3, .6, stretch=(1, .2, 1)) if 'linen' in w else x.noise(60, 3)
    x.set(Base_Color=n.mix(n.math('MULTIPLY', h, .75, clamp=True), shade(c, .42), n.mix(n.map(tone, .3, .7), shade(c, .84), shade(c, 1.1))),
          Roughness=.95, Sheen_Weight=.35 if 'velvet' not in w else 1., Sheen_Roughness=.4, Sheen_Tint=shade(c, 1.6), Specular_IOR_Level=.15)
    x.bump(h, .22 * pitch)


def silk(x, c, w):
    """Unveiling cloths, ribbons, linings: no weave to see, a broad soft shine."""
    c = c or '#B8C4D8'
    face = x.n('LayerWeight', Blend=.45).outputs['Facing']
    x.set(Base_Color=x.n.mix(face, shade(c, 1.15), shade(c, .55)), Roughness=.36, Anisotropic=.5, Specular_IOR_Level=.7, Specular_Tint=shade(c, 1.8), Sheen_Weight=.5, Sheen_Roughness=.3, Sheen_Tint=shade(c, 2.))
    x.bump(x.noise(.35, 2, stretch=(1, .1, 1)), .01)


def felt(x, c, w):
    c = c or '#6F7B6B'
    f = x.noise(1.2, 8, .8, dist=1.5)
    x.set(Base_Color=x.n.ramp(f, [(.3, shade(c, .7)), (.7, shade(c, 1.15))]), Roughness=1., Sheen_Weight=.6, Sheen_Roughness=.5, Sheen_Tint=shade(c, 1.8), Specular_IOR_Level=.1)
    x.bump(f, .3)


def leather(x, c, w):
    c = c or '#7A4A2B'
    n = x.n
    warp = x.warp(6, .7)
    g = n('TexVoronoi', feature='SMOOTH_F1', Vector=warp, Scale=1 / (1.7 * x.mm), Smoothness=.6).outputs[0]
    x.set(Base_Color=n.mix(n.map(g, .2, .75), n.mix(n.map(x.noise(35, 4), .3, .7), shade(c, .82), shade(c, 1.12)), shade(c, .62)), Roughness=n.map(g, .1, .7, .40, .55), Specular_IOR_Level=.45)
    x.bump(g, -.13)
    x.bump(x.noise(40, 3), .2)


def rubber(x, c, w):
    x.set(Base_Color=c or '#1A1A1B', Specular_IOR_Level=.3)
    x.worn(.7, .1)
    x.bump(x.noise(.5, 3, .6), .02)


def glow(x, c, w):
    m = re.search(r'x ?(\d+(?:\.\d+)?)', w)
    x.set(Base_Color='#000000', Emission_Color=lin(c or '#FFE3B8'), Emission_Strength=float(m[1]) if m else 4., Roughness=.4)


def flat(x, c, w):
    """No light and shade: the colour exactly as given (graphics, toon, screens)."""
    x.set(Base_Color='#000000', Specular_IOR_Level=0., Roughness=1., Emission_Color=lin(c or '#FFFFFF'), Emission_Strength=1.)


def wax(x, c, w):
    x.set(Base_Color=c or '#F4E7CF', Roughness=.38, Subsurface_Weight=.9, Subsurface_Radius=(1, .7, .45), Subsurface_Scale=7 * x.mm, Specular_IOR_Level=.4)
    x.bump(x.noise(16, 2), .1)


def ice(x, c, w):
    glass(x, c, 'clear')
    x.set(IOR=1.31, Roughness=x.n.map(x.noise(14, 4, .6), .45, .7, 0, .22))
    x.bump(x.noise(13, 3, .5), .7)


def backdrop(x, c, w):
    """Painted studio paper: takes light, throws no glare."""
    x.set(Base_Color=c or '#EDEBE6', Roughness=.9, Specular_IOR_Level=.12)


def snow(x, c, w):
    x.set(Base_Color=c or '#F7FAFF', Roughness=.7, Subsurface_Weight=.7, Subsurface_Radius=(.5, .8, 1), Subsurface_Scale=12 * x.mm)
    x.bump(x.noise(12, 8, .7), 1.4)


RECIPES = [(('powder', 'powdercoat', 'coated-metal'), powder), (('glass',), glass), (('water', 'liquid', 'juice', 'oil', 'tea', 'perfume', 'wine', 'beer', 'coffee', 'honey'), liquid), (('plastic', 'abs', 'soft-touch', 'silicone', 'acrylic'), plastic),
           (('car', 'carpaint'), carpaint), (tuple(METALS) + ('metal', 'foil'), metal), (('walnut', 'oak', 'ash', 'birch', 'cherry', 'ebony', 'wood', 'plywood'), wood),
           (('marble', 'travertine', 'terrazzo', 'granite', 'slate', 'basalt', 'stone', 'limestone', 'sandstone'), stone), (('concrete', 'cement', 'asphalt'), concrete),
           (('plaster', 'wall', 'microcement', 'paint'), plaster), (('paper', 'kraft', 'cardboard', 'card'), paper), (('silk', 'ribbon'), silk), (('felt', 'wool'), felt),
           (('fabric', 'linen', 'cotton', 'canvas', 'knit', 'velvet', 'twill', 'cloth'), fabric), (('leather',), leather), (('rubber', 'tyre'), rubber), (('ceramic', 'porcelain', 'glaze'), ceramic),
           (('clay', 'toy', 'skin'), clay), (('glow', 'neon', 'light'), glow), (('flat', 'ink'), flat), (('wax', 'candle', 'soap', 'cream'), wax), (('backdrop',), backdrop), (('ice',), ice), (('snow',), snow)]


class Materials:
    def mat(self, words, **tweak):
        """s.mat('walnut'), s.mat('plastic matt #E4572E', Roughness=.3): a new or already made material.
        Tweaks are Principled inputs with _ for blanks. bump=0 takes the relief away."""
        if isinstance(words, bpy.types.Material):
            return words
        key = _clean(words) + repr(sorted(tweak.items()))
        if key in self._mats:
            return self._mats[key]
        col = re.search(r'#[0-9a-fA-F]{3,6}\b', words)
        w = _clean(re.sub(r'#[0-9a-fA-F]{3,6}\b', '', words))
        parts = w.replace(',', ' ').split()
        fn = next((f for names, f in RECIPES if any(n in parts for n in names)), None)
        if parts and parts[0].startswith('ph:'):                                   # 'ph:mossy_rock 300 wet #8A7F6A': a photographed surface, one picture 300 mm wide
            import real
            size = next((float(q) for q in parts[1:] if q.replace('.', '').isdigit()), 300.)
            fn = lambda x, c, w: real.surface(x, parts[0][3:], size, c, w)
        if fn is None:
            raise ValueError(f'unknown material {words!r}; names: ' + ', '.join(n for names, _ in RECIPES for n in names))
        x = Mat(words, self.mm)
        fn(x, col and col[0], w)
        if tweak.pop('bump', 1) == 0:
            for l in list(x.p.inputs['Normal'].links):
                x.t.links.remove(l)
        x.set(**{k: (lin(v) if isinstance(v, str) else v) for k, v in tweak.items()})
        x.m.diffuse_color = lin(col[0]) if col else (.8, .8, .8, 1)
        self._mats[key] = x.m
        return x.m

    def paint(self, ob, words, **tweak):
        """Give an object (or several, or a group) a material."""
        m = self.mat(words, **tweak)
        for o in self.parts(ob):
            if hasattr(o.data, 'materials'):
                o.data.materials.clear()
                o.data.materials.append(m)
        return ob
