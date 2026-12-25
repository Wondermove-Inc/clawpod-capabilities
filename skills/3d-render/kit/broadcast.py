"""Openers and backgrounds: rolling figures, looping silk."""
import math
import bpy
import numpy as np
from nodes import Nodes, lin, shader, source


def odometer(s, number, size, time, start=None, font='ExtraBold', drum='plastic matt #14284F', ink='plastic gloss #FFFFFF', at=(0, 0, 0)):
    """A figure on drums that roll to it, the small places first and longest: s.odometer '2,847.31' from start (same length). Commas and points stand still.
    Returns the group; the figure faces the camera."""
    start = start or ''.join('0' if c.isdigit() else c for c in number)
    R, w = size * 1.62, size * .74
    digits, parts, x, n = {}, [], 0., len(number)
    for d in '0123456789':
        o = s.text(d, size, size * .05, font, mat=ink, edge=size * .008)
        lo, hi = s.bounds(o)
        digits[d] = o, (lo[2] + hi[2]) / 2, (lo[0] + hi[0]) / 2
    for i, c in enumerate(number):
        if not c.isdigit():
            o = s.text(c, size, size * .06, font, (x + size * .13, -R - size * .02, -digits['0'][1]), ink, edge=size * .008)
            parts.append(o)
            x += size * .26
            continue
        wheel = [s.lathe(f'북 {i}', [(R - size * .10, -w / 2 + size * .007), (R - size * .02, -w / 2 + size * .007, size * .02), (R, -w / 2 + size * .04, size * .02), (R, w / 2 - size * .04, size * .02), (R - size * .02, w / 2 - size * .007, size * .02), (R - size * .10, w / 2 - size * .007)], mat=drum)]
        s.put(wheel[0], turn=(0, 90, 0))
        for k in range(10):
            o, mz, mx = digits[str(k)]
            q = s.copy(o)
            q.data = o.data.copy()
            from mathutils import Matrix
            q.data.transform(Matrix.Rotation(math.radians(-36 * k), 4, 'X') @ Matrix.Translation((-mx * s.u, -R * s.u, -mz * s.u)))
            wheel.append(s.put(q, at=(0, 0, 0)))
        g = s.group(f'자리 {i}', *wheel, at=(0, 0, 0))
        s.put(g, at=(x + w / 2, 0, 0), turn=(36 * int(c), 0, 0))
        place = sum(q.isdigit() for q in number[i:])                      # 1 = last place: turns most and stops last
        steps = (int(c) - int(start[i])) % 10 + 10 * max(0, 5 - place)
        s.turn(g, (time[0], time[1] - (place - 1) * (time[1] - time[0]) * .07), frm=(36 * steps, 0, 0), ease=lambda u: 1 - (1 - min(1, max(0, u))) ** 3 if u < 1 else 1.)
        parts.append(g)
        x += w
    s.remove(*[o for o, _, _ in digits.values()])
    g = s.group('숫자', *parts, at=(x / 2, 0, 0))
    return s.put(g, at=(at[0], at[1], at[2] + R))


def silk(s, colors=('#0B1B4D', '#2F6BFF', '#9BE7FF'), height=.16, waves=1.3, mat=None, second=None, where='right', much=.3):
    """Slow waves of cloth that fill the picture and loop without a jump over the whole film: stage, web and slide backgrounds. Sets light and camera too.
    second: another brand colour that keeps its hue, at the 'right', the 'left' or on 'both' sides, over `much` of the width; the rest stays in colors (dark, middle, light), of which the light one then only touches the crests."""
    n0, n1 = 420, 260
    W, D = 2.2, 1.5
    me = bpy.data.meshes.new('silk')
    X, Y = np.meshgrid(np.linspace(-W / 2, W / 2, n0), np.linspace(-D / 2, D / 2, n1))
    f = [(j * n0 + i, j * n0 + i + 1, (j + 1) * n0 + i + 1, (j + 1) * n0 + i) for j in range(n1 - 1) for i in range(n0 - 1)]
    me.from_pydata(np.column_stack([X.ravel(), Y.ravel(), np.zeros(X.size)]).tolist(), [], f)
    ob = bpy.data.objects.new('silk', me)
    s.scene.collection.objects.link(ob)
    me.shade_smooth()
    t = bpy.data.node_groups.new('silk', 'GeometryNodeTree')
    t.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    t.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n = Nodes(t, 'GeometryNode')
    a, b = t.nodes.new('NodeGroupInput'), t.nodes.new('NodeGroupOutput')
    ang = n('ShaderNodeValue')
    co, si = n('ShaderNodeMath', operation='COSINE', in0=ang), n('ShaderNodeMath', operation='SINE', in0=ang)
    p = n('ShaderNodeSeparateXYZ', in0=n('InputPosition').outputs[0])

    def noise(scale, stretch, turn, reach, detail):
        c, k = math.cos(turn), math.sin(turn)
        u = n('ShaderNodeMath', operation='ADD', in0=n('ShaderNodeMath', operation='MULTIPLY', in0=p.outputs[0], in1=c * scale), in1=n('ShaderNodeMath', operation='MULTIPLY', in0=p.outputs[1], in1=k * scale))
        v = n('ShaderNodeMath', operation='ADD', in0=n('ShaderNodeMath', operation='MULTIPLY', in0=p.outputs[0], in1=-k * scale * stretch), in1=n('ShaderNodeMath', operation='MULTIPLY', in0=p.outputs[1], in1=c * scale * stretch))
        q = n('ShaderNodeCombineXYZ', in0=u, in1=v, in2=n('ShaderNodeMath', operation='MULTIPLY', in0=co, in1=reach))
        return n('ShaderNodeTexNoise', noise_dimensions='4D', Vector=q, W=n('ShaderNodeMath', operation='MULTIPLY', in0=si, in1=reach), Scale=1., Detail=detail, Roughness=.35, Distortion=.6).outputs[0]
    h = n('ShaderNodeMath', operation='ADD', in0=n('ShaderNodeMath', operation='MULTIPLY', in0=noise(waves * 1.6, .35, .5, .34, 1.), in1=height * 2.2), in1=n('ShaderNodeMath', operation='MULTIPLY', in0=noise(waves * 4.2, .28, .75, .42, 0.), in1=height * .55))
    sp = n('SetPosition', Geometry=a.outputs[0], Offset=n('ShaderNodeCombineXYZ', in2=h).outputs[0])
    t.links.new(sp.outputs[0], b.inputs[0])
    ob.modifiers.new('silk', 'NODES').node_group = t
    s.follow(ang.outputs[0], 'default_value', lambda q: 2 * math.pi * q / max(s.seconds, 1e-6))
    m = s.mat(mat or f'silk {colors[1]}').copy()
    if mat is None:
        k = Nodes(m.node_tree)
        g = k('SeparateXYZ', Vector=k('NewGeometry').outputs['Position'])
        k.put(shader(m), 'Base Color', k.ramp(k.map(k.math('ADD', g.outputs[0], k.math('MULTIPLY', g.outputs[1], .8)), -1.1, 1.1, 0, 1, False), [(0, colors[0]), (.55, colors[1]), (1, colors[2] if not second else colors[1])]))
        if second:
            x = k('SeparateXYZ', Vector=k('TexCoord').outputs['Window']).outputs[0]
            x = {'right': lambda: x, 'left': lambda: k.math('SUBTRACT', 1., x), 'both': lambda: k.math('ADD', .5, k.math('ABSOLUTE', k.math('SUBTRACT', x, .5)))}[where]()
            x = k.math('ADD', x, k.math('MULTIPLY', k.math('SUBTRACT', g.outputs[2], height * 1.37), .9))      # the border runs with the waves
            edge = 1 - (much if where != 'both' else much / 2)
            k.put(shader(m), 'Base Color', k.mix(k.map(x, edge - .07, edge + .07), source(shader(m).inputs['Base Color']), second))
            for q in ('Specular Tint', 'Sheen Tint'):                     # the shine of silk is white here: a tinted one would shift both colours
                k.put(shader(m), q, (1., 1., 1., 1.))
            k.put(shader(m), 'Sheen Weight', .15)
    ob.data.materials.append(m)
    keep, s.u = s.u, 1.
    s.subject(ob)
    s._s = 1.
    s.world(colors[1], .05)
    s.softbox('back', 150, 24, 1.5, (2.4, .6), 1.1, fade='strip')
    s.softbox('side', -70, 18, 1.6, (.8, 1.6), .5, colors[2], 'down')
    s.softbox('top', 20, 70, 1.8, (1., 1.), .25)
    if second:
        s.tone('true')
        s.lights['back'].data.energy *= .45
        s.lights['side'].data.energy *= .6
        s.lights['side'].data.color = (1, 1, 1)
        s.world('#FFFFFF', .62)
    else:
        s.tone('film')
    s.camera(ob, lens=60, turn=0, up=38, fill=2.5, fstop=4, straight=False)
    s.u = keep
    return ob
