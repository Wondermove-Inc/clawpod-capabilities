"""Rooms, furniture, plants, windows and the light in them. Work in metres: s = Studio('카페', '16:9', unit='m').

    from spaces import room, view, daylight, evening, sofa, chair, table, pendant, plant, planks ...

A room runs from x = 0..w and y = 0..d; y = 0 is the side of the viewer. Every thing stands with its foot at `at`; its front looks to -y (turn it with turn=)."""
import math
import random
import bpy
import numpy as np
from mathutils import Matrix, Vector
from nodes import Nodes, lin, shader
from shapes import rrect
from light import direction, tint

_rnd = random.Random(7)


def merge(s, thing, name=None):
    """A thing of many parts becomes one object: copies of it cost next to nothing (goods, houses, trees by the hundred)."""
    parts, root = s.parts(thing), thing.matrix_world.copy()
    s.deps()
    dg, inv = s.deps(), root.inverted()
    keep = bpy.data.objects.new(name or thing.name, bpy.data.meshes.new(name or thing.name))
    s.scene.collection.objects.link(keep)
    new = []
    for o in parts:
        q = bpy.data.objects.new('part', bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg))
        s.scene.collection.objects.link(q)
        q.matrix_world = inv @ o.matrix_world
        new.append(q)
    s.deps()
    with bpy.context.temp_override(active_object=keep, object=keep, selected_objects=[keep, *new], selected_editable_objects=[keep, *new]):
        bpy.ops.object.join()
    s.remove(thing)
    keep.matrix_world = root
    return keep


def once(s, key, make, name, at=(0, 0, 0), turn=0):
    """The same goods again and again share one mesh: make() builds a group the first time only."""
    cache = s.__dict__.setdefault('_once', {})
    if key not in cache:
        cache[key] = merge(s, make(), name).data
        cache[key].use_fake_user = True
        for o in [o for o in s.scene.objects if o.data == cache[key]]:
            bpy.data.objects.remove(o)
    ob = bpy.data.objects.new(name, cache[key])
    s.scene.collection.objects.link(ob)
    return s.put(ob, at, turn)


def alive(cache, key):
    """Is a stored original still there?"""
    try:
        return bool(cache[key].name)
    except (KeyError, ReferenceError):
        return False


def free_copy(s, thing, name):
    """A copy that stands by itself, whatever group the first one went into."""
    c = s.copy(thing, name=name)
    c.parent, c.matrix_parent_inverse = None, Matrix()
    return c


# ---- wood and tiles that are laid, not wallpaper ---------------------------------------------------------------------
def board(s, size, at=(0, 0, 0), mat='oak', name='판', edge=.0015, r=0, turn=None):
    """A piece of wood (or any panel) x by y by z whose grain follows its longest side and differs from its neighbour's."""
    x, y, z = size
    k = max(range(3), key=lambda i: size[i])
    L, W, T = ((x, y, z), (y, x, z), (z, y, x))[k]
    ob = s.box(name, L, W, T, r=r, edge=min(edge, T * .3), mat=mat)
    off = Vector((_rnd.uniform(-2, 2), _rnd.uniform(-.4, .4), _rnd.uniform(-.05, .05))) * s.u
    ob.data.transform(Matrix.Translation(off + Vector((0, 0, -T / 2 * s.u))))
    R = (Matrix(), Matrix.Rotation(math.pi / 2, 4, 'Z'), Matrix.Rotation(-math.pi / 2, 4, 'Y'))[k]
    ob.matrix_world = Matrix.Translation(Vector((at[0], at[1], at[2] + z / 2)) * s.u) @ (Matrix.Rotation(math.radians(turn), 4, 'Z') if turn else Matrix()) @ R @ Matrix.Translation(-off)
    return ob


def _laid(s, mat, vary):
    """The material, with every piece cut from another place and a little lighter or darker."""
    key = f'laid {mat if isinstance(mat, str) else mat.name} {vary}'
    if key in s._mats:
        return s._mats[key]
    m = s.mat(mat).copy()
    m.name = key
    t, n = m.node_tree, Nodes(m.node_tree)
    a = n('Attribute', attribute_name='piece')
    for co in [q for q in t.nodes if q.type == 'TEX_COORD']:
        ends = [l.to_socket for l in co.outputs['Object'].links]
        if ends:
            v = n('VectorMath', operation='ADD', in0=co.outputs['Object'], in1=a.outputs['Vector']).outputs[0]
            for e in ends:
                t.links.new(v, e)
    p = shader(m)
    from nodes import source
    c = source(p.inputs['Base Color'])
    n.put(p, 'Base Color', n('HueSaturation', Color=c, Value=n.math('ADD', 1 - vary, n.math('MULTIPLY', a.outputs['Alpha'], 2 * vary))).outputs[0])
    s._mats[key] = m
    return m


def grain(s, mat, axis='z'):
    """The same wood with its fibres along z (or y) instead of x: legs, posts, upright parts that are not made with board()."""
    m = s.mat(mat)
    if not any(k in m.name.split() for k in ('oak', 'walnut', 'ash', 'birch', 'cherry', 'ebony', 'wood')):
        return m
    key = f'grain {axis} {m.name}'
    if key not in s._mats:
        q = m.copy()
        q.name = key
        t, n = q.node_tree, Nodes(q.node_tree)
        for co in [x for x in t.nodes if x.type == 'TEX_COORD']:
            ends = [l.to_socket for l in co.outputs['Object'].links]
            if ends:
                v = n('Mapping', Vector=co.outputs['Object'], Rotation=(0, math.pi / 2, 0) if axis == 'z' else (0, 0, math.pi / 2),
                      Scale=(.3, .3, 1) if axis == 'z' else (.3, 1, .3)).outputs[0]      # cut from quiet wood: few lines on a thin leg
                for e in ends:
                    t.links.new(v, e)
        s._mats[key] = q
    return s._mats[key]


def planks(s, name, w, d, size=(1.4, .16), mat='oak', at=(0, 0, 0), pattern='boards', gap=.0012, vary=.16, along='x', bond=None):
    """A floor (or a wall: turn it) made of single pieces, corner at `at`. pattern: boards (staggered at random), herringbone, tiles (straight), bricks (half offset)."""
    L, W = size
    rnd, v, f, att = random.Random(11), [], [], []

    def piece(cx, cy, l, b, a):
        c, q = math.cos(a), math.sin(a)
        pts = [(cx + x * c - y * q, cy + x * q + y * c) for x, y in ((-l / 2, -b / 2), (l / 2, -b / 2), (l / 2, b / 2), (-l / 2, b / 2))]
        if max(p[0] for p in pts) < 0 or min(p[0] for p in pts) > w or max(p[1] for p in pts) < 0 or min(p[1] for p in pts) > d:
            return
        pts = _clip(pts, w, d)
        if len(pts) < 3:
            return
        k = len(v)
        e = gap * 1.2
        mx, my = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        n = len(pts)
        for g, z in ((gap / 2, -.004), (gap / 2, -e * .6), (gap / 2 + e, 0)):
            for x, y in pts:
                max(abs(x - mx), abs(y - my), 1e-6)
                v.append((x - math.copysign(min(g, abs(x - mx)), x - mx), y - math.copysign(min(g, abs(y - my)), y - my), z))
        f.append(tuple(range(k + 2 * n, k + 3 * n)))
        for i in range(n):
            j = (i + 1) % n
            f.extend([(k + i, k + j, k + n + j, k + n + i), (k + n + i, k + n + j, k + 2 * n + j, k + 2 * n + i)])
        att.extend([(rnd.uniform(-3, 3), rnd.uniform(-3, 3), rnd.uniform(-.06, .06), rnd.random())] * (3 * n))
    if pattern == 'herringbone':
        k, r = max(2, round(L / W)), math.sqrt(.5)
        L, n = k * W, int((w + d) / W * .8) + 4
        for q in range(-n, n):
            for m in range(-n // k - 2, n // k + 3):
                for x, y, a in ((q * W + 2 * L * m + L / 2, (q + .5) * W, 0), ((q + .5) * W, (q - 2 * k + 1) * W + 2 * L * m + L / 2, math.pi / 2)):
                    piece((x - y) * r + w / 2, (x + y) * r + d / 2, L, W, a + math.pi / 4)
    else:
        a, b = (w, d) if along == 'x' else (d, w)
        for r in range(int(b / W) + 2):
            off = {'boards': rnd.uniform(0, L), 'bricks': (r % 2) * L / 2 if bond is None else r * bond % L}.get(pattern, 0)
            for q in range(-1, int(a / L) + 2):
                x, y = q * L + off - L / 2 + L / 2, r * W + W / 2
                piece(*((x, y) if along == 'x' else (y, x)), L, W, 0 if along == 'x' else math.pi / 2)
    ob = s.mesh(name, v, f, _laid(s, mat, vary), at, smooth=0)
    ob.data.attributes.new('piece', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.array(att, 'f').ravel())
    return ob


def _clip(pts, w, d):
    for ax, lim, sg in ((0, 0, 1), (0, w, -1), (1, 0, 1), (1, d, -1)):
        out = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            ia, ib = (a[ax] - lim) * sg >= 0, (b[ax] - lim) * sg >= 0
            if ia:
                out.append(a)
            if ia != ib:
                t = (lim - a[ax]) / (b[ax] - a[ax])
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        pts = out
        if not pts:
            return []
    return pts


# ---- walls -----------------------------------------------------------------------------------------------------------
def wall(s, a, b, h=2.7, t=.15, openings=(), mat='plaster #F1EDE6', name='벽', skirting='plaster #F4F2EE', cap=None):
    """A wall from point a to b (its middle line), h high, t thick. openings = [(distance from a, foot, width, height), ...] for doors and windows.
    cap: a colour for the cut top (plans, dollhouse views). Where two walls meet, let one run through and the other stop at its face: overlapping ends turn black. Returns a group."""
    a, b = Vector(a[:2]), Vector(b[:2])
    L = (b - a).length
    ops = sorted(openings)
    pieces, x = [], 0.
    for ox, oz, ow, oh in [*ops, (L, 0, 0, 0)]:
        if ox - x > 1e-6:
            pieces.append((x, ox, 0, h))
        if ow:
            if oz > 1e-6:
                pieces.append((ox, ox + ow, 0, oz))
            if h - oz - oh > 1e-6:
                pieces.append((ox, ox + ow, oz + oh, h))
        x = ox + ow
    v, f = [], []
    for x0, x1, z0, z1 in pieces:
        k = len(v)
        v += [(x, y, z) for z in (z0, z1) for x, y in ((x0, -t / 2), (x1, -t / 2), (x1, t / 2), (x0, t / 2))]
        f += [(k + 3, k + 2, k + 1, k), (k + 4, k + 5, k + 6, k + 7), (k, k + 1, k + 5, k + 4), (k + 1, k + 2, k + 6, k + 5), (k + 2, k + 3, k + 7, k + 6), (k + 3, k, k + 4, k + 7)]
    ob = s.mesh(name, v, f, mat, smooth=0)
    parts = [ob]
    if cap:
        parts.append(s.mesh(name + ' 윗면', [(x, y, h + .001) for x0, x1, z0, z1 in pieces if z1 > h - 1e-6 for x, y in ((x0, -t / 2), (x1, -t / 2), (x1, t / 2), (x0, t / 2))],
                            [tuple(range(4 * i, 4 * i + 4)) for i in range(sum(p[3] > h - 1e-6 for p in pieces))], cap, smooth=0))
    if skirting:
        for x0, x1, z0, z1 in pieces:
            if z0 == 0 and z1 > .3:
                parts.append(s.box(name + ' 걸레받이', x1 - x0, t + .024, .07, ((x0 + x1) / 2, 0, 0), edge=.003, mat=skirting))
    g = s.group(name, *parts, at=(0, 0, 0))
    return s.put(g, (*a, 0), math.degrees(math.atan2(b.y - a.y, b.x - a.x)))


def window(s, w, h, at=(0, 0, 0), turn=0, frame='aluminium satin #2A2C2E', bars=(1, 0), depth=.09, bar=.045, glass=True, name='창'):
    """Frame, bars and glass; at = middle of its lower edge. bars = (upright, level) inside the frame."""
    parts = [s.box('틀', bar, depth, h, (x, 0, 0), edge=.002, mat=frame) for x in (-w / 2 + bar / 2, w / 2 - bar / 2)]
    parts += [s.box('틀', w - 2 * bar, depth, bar, (0, 0, z), edge=.002, mat=frame) for z in (0, h - bar)]
    parts += [s.box('살', bar * .8, depth * .7, h - 2 * bar, (-w / 2 + w * (i + 1) / (bars[0] + 1), 0, bar), edge=.002, mat=frame) for i in range(bars[0])]
    parts += [s.box('살', w - 2 * bar, depth * .7, bar * .8, (0, 0, h * (i + 1) / (bars[1] + 1) - bar * .4), edge=.002, mat=frame) for i in range(bars[1])]
    if glass:
        g = s.box('유리', w - bar, .008, h - bar, (0, 0, bar / 2), edge=.0005, mat=pane(s))
        parts.append(g)
    return s.put(s.group(name, *parts, at=(0, 0, 0)), at, turn)


def pane(s, tintc='#F4F8F7', mirror=.0):
    """Thin window glass: lets the light through without noise, mirrors at a flat angle. mirror adds a coating (office fronts)."""
    key = f'pane {tintc} {mirror}'
    if key not in s._mats:
        m = bpy.data.materials.new(key)
        if not m.node_tree:
            m.use_nodes = True
        t = m.node_tree
        t.nodes.clear()
        n = Nodes(t)
        g = n('NewGeometry')                                          # the same from both sides, unlike the Fresnel node
        c = n.math('ABSOLUTE', n('VectorMath', operation='DOT_PRODUCT', in0=g.outputs['Normal'], in1=g.outputs['Incoming']).outputs['Value'])
        fr = n.math('ADD', .04, n.math('MULTIPLY', .96, n.math('POWER', n.math('SUBTRACT', 1, c), 5)))
        ray = n('LightPath')
        see = n.math('MAXIMUM', ray.outputs['Is Shadow Ray'], ray.outputs['Is Diffuse Ray'])
        k = n.math('MULTIPLY', n.math('ADD', fr, mirror, clamp=True), n.math('SUBTRACT', 1, see))
        t.links.new(n('MixShader', in0=k, in1=n('BsdfTransparent', Color=lin(tintc)).outputs[0], in2=n('BsdfGlossy', Roughness=.0).outputs[0]).outputs[0], n('OutputMaterial').inputs[0])
        s._mats[key] = m
    return s._mats[key]


def room(s, w, d, h=2.8, floor=None, walls='plaster #EFEAE2', ceiling='plaster #F6F4F0', windows=(), doors=(), open='front', skirting='plaster #F4F2EE', frame='aluminium satin #2A2C2E'):
    """Floor, ceiling and four walls (left, right, back, front) of a room w wide, d deep, h high.
    windows = [(wall, distance along the wall, sill height, width, height), ...]; along: from the viewer's side for left and right, from the left for back and front. doors the same with sill 0.
    open: walls left out for the camera ('front', 'front ceiling' for a view from above, '' for a closed room)."""
    out = {'floor': floor if hasattr(floor, 'data') else planks(s, '바닥', w, d) if floor is None else s.mesh('바닥', [(0, 0, 0), (w, 0, 0), (w, d, 0), (0, d, 0)], [(0, 1, 2, 3)], floor, smooth=0)}
    t = .2
    line = {'left': ((-t / 2, 0), (-t / 2, d + t)), 'back': ((-t, d + t / 2), (w + t, d + t / 2)), 'right': ((w + t / 2, 0), (w + t / 2, d + t)), 'front': ((-t, -t / 2), (w + t, -t / 2))}
    for k, (a, b) in line.items():
        if k in open:
            continue
        sh = t if k in ('back', 'front') else 0
        ops = [(x + sh, z, ww, hh) for q, x, z, ww, hh in [*windows, *doors] if q == k]
        m = walls.get(k, 'plaster #EFEAE2') if isinstance(walls, dict) else walls
        out[k] = wall(s, a, b, h, t, ops, m, k, skirting)
        for q, x, z, ww, hh in windows:
            if q == k:
                c = {'left': (-t / 2, x + ww / 2), 'right': (w + t / 2, x + ww / 2), 'back': (x + ww / 2, d + t / 2), 'front': (x + ww / 2, -t / 2)}[k]
                out.setdefault('windows', []).append((window(s, ww, hh, (*c, z), {'left': 90, 'right': -90, 'back': 0, 'front': 180}[k], frame), k, ww, hh))
    if 'ceiling' not in open:
        out['ceiling'] = s.box('천장', w + 2 * t, d + 2 * t, .1, (w / 2, d / 2, h), edge=.002, mat=ceiling)
    s._room = out
    return out


# ---- light -----------------------------------------------------------------------------------------------------------
def daylight(s, turn=60, up=35, sun=1., sky=1., color='sun', soft=.8, exposure=None, garden=True):
    """Sun and sky from outside through the windows of room(). turn: 0 = the sun is on the viewer's side, 90 = right, -90 = left, 180 = behind the back wall.
    Each window also gets a panel of sky light just outside, so that the room is clean after few samples.
    garden: soft greenery and sky behind every window; False when you build a street outside, or outside(s, side, picture=...) with the real view. By day lamps stay off or at a third of their power."""
    s.sky(turn, up, sky, sun=False)
    L = s.sun(turn, up, 7.5 * sun, color, soft) if sun else None
    for win, k, w, h in getattr(s, '_room', {}).get('windows', []):
        d = {'left': Vector((-1, 0, 0)), 'right': Vector((1, 0, 0)), 'back': Vector((0, 1, 0)), 'front': Vector((0, -1, 0))}[k]
        ld = bpy.data.lights.new('sky ' + k, 'AREA')
        ld.shape, ld.size, ld.size_y = 'RECTANGLE', w * s.u, h * s.u
        ld.energy, ld.color = 14. * sky * w * h * s.u ** 2, tint('#E3ECFF')
        ob = bpy.data.objects.new('sky ' + k, ld)
        s.scene.collection.objects.link(ob)
        ob.location = win.location + Vector((0, 0, h / 2 * s.u)) + d * .25 * s.u
        ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        ob.visible_camera = ob.visible_glossy = False
        s.lights[f'sky {k} {len(s.lights)}'] = ob
    if garden:
        for k in sorted({q[1] for q in getattr(s, '_room', {}).get('windows', [])}):
            outside(s, k)
    s.tone('film', .35 if exposure is None else exposure)
    s.finish(bloom=.1, vignette=.08)
    return L


def outside(s, side='back', picture=None, dist=14, w=60, z=-3):
    """What is seen through the windows of one wall: soft greenery and sky, out of focus. picture: a photo of the real view instead."""
    m = bpy.data.materials.new('outside ' + side)
    if not m.node_tree:
        m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    n = Nodes(t)
    co = n('TexCoord')
    x, _, up = n('SeparateXYZ', Vector=co.outputs['Generated']).outputs
    if picture:
        c = n('TexImage', image=bpy.data.images.load(picture), Vector=n('CombineXYZ', in0=x, in1=up)).outputs[0]
    else:
        f = n('TexNoise', Vector=co.outputs['Object'], Scale=.35 / s.u, Detail=2., Roughness=.6).outputs[0]
        g = n('TexNoise', Vector=co.outputs['Object'], Scale=1.1 / s.u, Detail=1.5).outputs[0]
        leaf = n.ramp(g, [(.3, '#4E6B42'), (.5, '#86A266'), (.7, '#C9D8A4')])
        c = n.mix(n.map(n.math('ADD', up, n.math('MULTIPLY', n.math('SUBTRACT', f, .5), .5)), .26, .46), leaf, '#E9F1F7')
    t.links.new(n('Emission', Color=c, Strength=3.2).outputs[0], n('OutputMaterial').inputs[0])
    (x0, y0, _), (x1, y1, _) = s.bounds(s._room['floor'])
    at, turn = {'back': (((x0 + x1) / 2, y1 + dist), 0), 'front': (((x0 + x1) / 2, y0 - dist), 180), 'left': ((x0 - dist, (y0 + y1) / 2), 90), 'right': ((x1 + dist, (y0 + y1) / 2), -90)}[side]
    ob = s.mesh('바깥', [(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, w * .4), (-w / 2, 0, w * .4)], [(0, 1, 2, 3)], None, (*at, z), smooth=0)
    ob.rotation_euler.z = math.radians(turn)
    ob.data.materials.append(m)
    ob.visible_shadow = ob.visible_diffuse = False
    s.stage_parts.append(ob)
    return ob


def bulb(s, name, at, power=60, color='#FFDDB4', size=.04):
    """A lamp's light in watts of an old bulb: 40 cosy, 100 bright."""
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy, ld.color, ld.shadow_soft_size = power * .6, tint(color), size * s.u
    ob = bpy.data.objects.new(name, ld)
    s.scene.collection.objects.link(ob)
    ob.location = Vector(at) * s.u
    s.lights[name + str(len(s.lights))] = ob
    return ob


def downlight(s, at, power=60, color='#FFE6C8', cone=70, d=.085, aim=None, trim='plastic matt #F2F0EC'):
    """A small round lamp let into the ceiling at `at` with its cone of light; aim=(x, y, z) for a wall washer."""
    ring = s.lathe('다운라이트', [(d / 2, -.004), (d / 2 + .012, -.004), (d / 2 + .012, 0), (d / 2, .03)], at, trim)
    disc = s.cyl('빛', d * .8, .002, (at[0], at[1], at[2] - .001), mat=s.mat(f'glow {color} x14', Base_Color='#E8E5DE'))
    disc.visible_diffuse = disc.visible_shadow = False
    p = Vector(at) - Vector((0, 0, .02))
    L = s.spot('다운라이트' + str(len(s.lights)), tuple(p), aim or (at[0], at[1], at[2] - 2), 1, cone, color, .7, .02)
    L.data.energy = power * 1.6
    return ring, disc, L


def panel(s, name, at, to, size=(1., 1.), power=100, color='white', seen=False, mirror=True):
    """A shining rectangle at a place, looking at the point `to`: lamp field over a table, the light of an LED wall. power in watts of light; mirror=False: not in reflections."""
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape, ld.size, ld.size_y, ld.energy, ld.color = 'RECTANGLE', size[0] * s.u, size[1] * s.u, power, tint(color)
    ob = bpy.data.objects.new(name, ld)
    s.scene.collection.objects.link(ob)
    ob.location = Vector(at) * s.u
    ob.rotation_euler = (Vector(at) - Vector(to)).to_track_quat('Z', 'Y').to_euler()
    ob.visible_camera, ob.visible_glossy = seen, mirror
    s.lights[name] = ob
    return ob


def strip(s, a, b, power=30, color='#FFE2C0', name='간접등', w=.012, seen=True, aim=(0, 0, 1)):
    """A line of light from a to b: cove, shelf edge, counter foot. power per metre. aim: where it shines."""
    a, b = Vector(a) * s.u, Vector(b) * s.u
    L = (b - a).length
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape, ld.size, ld.size_y, ld.energy, ld.color = 'RECTANGLE', L, w * s.u, power * L / s.u * .5, tint(color)
    ob = bpy.data.objects.new(name, ld)
    s.scene.collection.objects.link(ob)
    x, z = (b - a).normalized(), -Vector(aim).normalized()
    y = z.cross(x)
    ob.matrix_world = Matrix.Translation((a + b) / 2) @ Matrix((x, y, z)).transposed().to_4x4()
    ob.visible_camera = False
    s.lights[name + str(len(s.lights))] = ob
    if seen:
        g = s.box(name, L / s.u, w, .004, mat=f'glow {color} x9')
        g.matrix_world = Matrix.Translation((a + b) / 2 - z * .003 * s.u) @ Matrix((x, y, z)).transposed().to_4x4()
        g.visible_diffuse = g.visible_shadow = False
        ob['glow'] = g.name
    return ob


def day_to_night(s, sun, lamps, time, path=((-62, 38), (-78, 14), (-88, 3)), night=.05, lift=1.4, on=.44):
    """The day passes while the camera looks on. sun: what daylight() gave back; path: its (turn, up) from start to end. lamps: everything that lights up (pendant(), strip(), bulb() ...).
    night = what is left of the sky, lift = how much the camera opens up (stops), on = when the lamps come (share of the time)."""
    from motion import ease as E
    t0, t1 = time
    g = lambda t: min(1, max(0, (t - t0) / (t1 - t0)))
    P = np.array(path, float)
    at = lambda k: [np.interp(k, np.linspace(0, 1, len(P)), P[:, i]) for i in (0, 1)]
    full = sun.data.energy
    q = lambda k: direction(*at(k)).to_track_quat('Z', 'Y')
    sun.rotation_mode = 'QUATERNION'
    s.follow(sun, 'rotation_quaternion', lambda t: q(E('even')(g(t))))
    set_ = lambda k: max(0, 1 - max(0, k - .45) / .3)                 # the sun is gone at 3/4 of the way
    s.follow(sun.data, 'energy', lambda t: full * set_(g(t)) ** 1.5)
    c0, c1 = Vector(sun.data.color), Vector((1., .50, .22))
    s.follow(sun.data, 'color', lambda t: tuple(c0.lerp(c1, min(1, g(t) / .7) ** 1.5)))
    sky = lambda k: night + (1 - night) * (1 - E('even')(min(1, max(0, (k - .25) / .65))))
    blue = Vector((.20, .36, 1.))
    for name, L in s.lights.items():
        if name.startswith('sky '):
            e, c = L.data.energy, Vector(L.data.color)
            s.follow(L.data, 'energy', lambda t, e=e: e * sky(g(t)))
            s.follow(L.data, 'color', lambda t, c=c: tuple(c.lerp(blue, 1 - sky(g(t)))))
    for tree_ in [s.scene.world.node_tree] + [m.node_tree for m in bpy.data.materials if m.name.startswith('outside')]:
        for nd in list(tree_.nodes):
            if nd.type in ('BACKGROUND', 'EMISSION'):
                from nodes import source
                n = Nodes(tree_)
                k = n('Value')
                f = n('Value')
                col, st = source(nd.inputs['Color']), nd.inputs['Strength'].default_value
                n.put(nd, 'Color', n.mix(k.outputs[0], col, (.05, .11, .34, 1)))
                n.put(nd, 'Strength', n.math('MULTIPLY', f.outputs[0], st))
                s.follow(k.outputs[0], 'default_value', lambda t: 1 - sky(g(t)))
                s.follow(f.outputs[0], 'default_value', lambda t: max(.12, sky(g(t))))
    v = s.scene.view_settings
    s._e0 = v.exposure
    s.follow(v, 'exposure', lambda t: s._e0 + lift * (1 - sky(g(t))) ** 1.5)
    dim(s, lamps, [(t0, 0), (t0 + on * (t1 - t0), 0), (t0 + min(1, on + .30) * (t1 - t0), 1)])


def dim(s, lamps, points):
    """Lamps over time: points = [(second, share of full light), ...]. Lights and glowing parts (materials made by glow) alike."""
    for L in lamps:
        if isinstance(L, (list, tuple)):
            dim(s, L, points)
            continue
        for o in s.tree(L):
            if o.type == 'LIGHT':
                e = o.data.energy
                s.key(o.data, 'energy', [(t, e * k) for t, k in points], 'even')
        for o in s.parts(L):
            for i, m in enumerate(o.data.materials):
                if m and 'glow' in m.name:
                    if not m.get('dim'):
                        m['dim'] = 1
                        sock = shader(m).inputs['Emission Strength']
                        e = sock.default_value
                        s.key(sock, 'default_value', [(t, e * k) for t, k in points], 'even')


def expose(s, goal=.5, at=0):
    """Look at a tiny picture and set the exposure so that the middle tones land where a photographer would put them. Last, after day_to_night()."""
    import os
    from output import pixels
    r, c, v = s.scene.render, s.scene.cycles, s.scene.view_settings
    keep = r.resolution_percentage, c.samples, r.filepath, r.use_motion_blur
    moving = s._keys.pop((v, 'exposure'), None)
    s.bake()
    s._camera_at(s.frame(at))
    s.scene.frame_set(round(s.frame(at)))
    r.resolution_percentage, c.samples, r.use_motion_blur = max(4, round(12000 / max(s.w, s.h))), 32, False
    r.filepath = s.work('expose.png')
    for _ in range(3):
        s._quiet(lambda: bpy.ops.render.render(write_still=True))
        a = pixels(r.filepath)[..., :3].mean()
        step = math.log2(max(goal, .02) / max(a, .004)) * 1.9
        v.exposure += step
        if abs(step) < .12:
            break
    os.remove(r.filepath)
    r.resolution_percentage, c.samples, r.filepath, r.use_motion_blur = keep
    s.unbake()
    s._e0 = v.exposure
    if moving:
        s._keys[(v, 'exposure')] = moving
    print(f'· exposure {v.exposure:.2f}')
    return v.exposure


# ---- the camera in a room ----------------------------------------------------------------------------------------------
def view(s, eye, to, lens=24, time=None, path=None, ease='even', fstop=0, focus=None, roll_free=False):
    """A camera at a place (metres), looking at a point; upright lines stay upright. Eye height 1.2 to 1.5; lens 20 to 28 in rooms, 35 to 50 for corners and details.
    path = [(eye, to), ...]: where it goes during `time`, a soft line through all points (walk-through). Slow: under .5 m a second."""
    t = time or (0, s.seconds)
    for old in [q for q in s.shots if time is None or q[0] == t[0]]:
        s.shots.remove(old)
        bpy.data.objects.remove(old[2])
    cd = bpy.data.cameras.new(f'view {len(s.shots) + 1}')
    ob = bpy.data.objects.new(cd.name, cd)
    s.scene.collection.objects.link(ob)
    cd.lens, cd.sensor_width, cd.clip_start, cd.clip_end = lens, 36, .02 * s.u, 60000 * s.u
    cd.dof.use_dof, cd.dof.aperture_fstop = fstop > 0, fstop or 11

    def place(e, q):
        e, q = Vector(e) * s.u, Vector(q) * s.u
        d = q - e
        flat = math.hypot(d.x, d.y)
        up = math.degrees(math.atan2(d.z, flat))
        ob.location = e
        yaw = math.atan2(-d.x, d.y)
        if abs(up) < 28 and not roll_free:
            ob.rotation_euler, cd.shift_y = (math.pi / 2, 0, yaw), d.z / flat * lens / 36
        else:
            ob.rotation_euler, cd.shift_y = (math.pi / 2 + math.radians(up), 0, yaw), 0
        cd.dof.focus_distance = (Vector(focus) * s.u - e).length if focus is not None else d.length
    pts = [(tuple(eye), tuple(to))] + [tuple(map(tuple, p)) for p in path or []]
    place(*pts[0])
    if len(pts) > 1:
        from motion import ease as E
        from shapes import spline
        line = np.array(spline([a + b for a, b in pts], 40)) if len(pts) > 2 else np.array([np.array(pts[0][0] + pts[0][1]) * (1 - k) + np.array(pts[1][0] + pts[1][1]) * k for k in np.linspace(0, 1, 40)])
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        f0, f1 = round(s.frame(t[0])), round(s.frame(t[1]))
        last = None
        for f in range(f0 - 1, f1 + 2):
            k = E(ease)(min(1, max(0, (f - f0) / max(1, f1 - f0)))) * run[-1]
            q = [np.interp(k, run, line[:, i]) for i in range(6)]
            place(q[:3], q[3:])
            if last is not None:                                     # no spin the long way round
                ob.rotation_euler.z += round((last - ob.rotation_euler.z) / (2 * math.pi)) * 2 * math.pi
            last = ob.rotation_euler.z
            for o, p in ((ob, 'location'), (ob, 'rotation_euler'), (cd, 'shift_y'), (cd.dof, 'focus_distance')):
                o.keyframe_insert(p, frame=f)
    s.shots = sorted(s.shots + [(t[0], t[1], ob)], key=lambda q: q[0])
    s.scene.camera = s.shots[0][2]
    return ob


# ---- soft things ---------------------------------------------------------------------------------------------------------
def cushion(s, name, w, d, h, at=(0, 0, 0), mat='linen #CFC6B8', fill=.55, seam=True, seed=1):
    """A filled cushion lying flat: full in the middle, thin at the seam, a little uneven. fill .3 flat seat, .7 plump."""
    n, rnd = 40, random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(6)]
    v, f = [], []
    u = np.linspace(-1, 1, n + 1)
    for sg in (1, -1):
        for a in u:
            for b in u:
                e = ((1 - abs(a) ** (2 + 6 * (1 - fill))) * (1 - abs(b) ** (2 + 6 * (1 - fill)))) ** .42
                pinch = 1 - .045 * fill * (1 - e) * (abs(a * b) < .8) * 1
                x = a * w / 2 * (1 - .05 * fill * (1 - b * b)) * pinch if abs(a) > .6 else a * w / 2 * (1 - .05 * fill * (1 - b * b) * abs(a))
                y = b * d / 2 * (1 - .05 * fill * (1 - a * a) * abs(b))
                wob = 1 + .035 * math.sin(3 * a + ph[0]) * math.sin(2.5 * b + ph[1]) + .02 * math.sin(7 * a + ph[2] + 4 * b)
                v.append((x, y, h / 2 + sg * h / 2 * e * wob * (1 if sg > 0 else .92)))
    m = n + 1
    for i in range(n):
        for j in range(n):
            a = i * m + j
            f.append((a, a + m, a + m + 1, a + 1))
            f.append(tuple(k + m * m for k in (a, a + 1, a + m + 1, a + m)))
    ob = s.mesh(name, v, f, mat, at, smooth=180)
    s._weld(ob, 1e-5)
    s._finish(ob, 180)
    if seam:
        line = [(x, y, h / 2) for x, y in rrect(w * .985, d * .985, min(w, d) * .05)]
        k = s.tube(name + ' 파이핑', line, .006, at, mat, smooth=False, closed=True)
        k.parent, k.location = ob, (0, 0, 0)
    return ob


def _legs(s, w, d, h, t, mat, splay=0., taper=.7, inset=0.):
    out, mat = [], grain(s, mat)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (w / 2 - inset - t / 2), sy * (d / 2 - inset - t / 2)
            out.append(s.loft('다리', [(0, t * taper, t * taper, 2.2, x + sx * splay, y + sy * splay), (h, t, t, 2.2, x, y)], mat=mat, seg=32))
    return out


def _done(s, name, parts, at, turn):
    return s.put(s.group(name, *parts, at=(0, 0, 0)), at, turn)


def sofa(s, at=(0, 0, 0), turn=0, w=2.2, d=.95, seats=3, mat='linen #B9B2A6', legs='walnut', pillows=(), name='소파'):
    """Low modern sofa. pillows: materials of loose cushions."""
    arm, base = .16, .15
    p = [s.box('받침', w, d, .16, (0, 0, base), edge=.03, mat=mat),
         *[s.box('팔걸이', arm, d, .43, (x, 0, base), edge=.05, mat=mat) for x in (-w / 2 + arm / 2, w / 2 - arm / 2)],
         s.box('등판', w - 2 * arm + .02, .16, .56, (0, d / 2 - .08, base), edge=.05, mat=mat)]
    q = (w - 2 * arm) / seats
    for i in range(seats):
        x = -w / 2 + arm + q * (i + .5)
        p.append(cushion(s, '좌석', q - .006, d - .15, .19, (x, -.075, base + .13), mat, .12, seed=i + 1))
        b = cushion(s, '등받이', q - .02, .46, .20, (0, 0, 0), mat, .5, seed=i + 7)
        p.append(s.put(b, (x, d / 2 - .20, base + .30), (76, 0, 0)))
        b.location += Vector((0, -.02, .0)) * s.u
    for i, m in enumerate(pillows):
        x = (-1) ** i * (w / 2 - arm - .24 - .30 * (i // 2))
        p.append(s.put(cushion(s, '쿠션', .48, .48, .16, mat=m, fill=.75, seed=i + 20), (x, -.02 + .02 * i, base + .33), (68, (-1) ** i * 6, (-1) ** i * -10)))
    p += [s.cyl('다리', .035, base, (x, y, 0), mat=legs) for x in (-w / 2 + .12, w / 2 - .12) for y in (-d / 2 + .1, d / 2 - .1)]
    return _done(s, name, p, at, turn)


def armchair(s, at=(0, 0, 0), turn=0, mat='felt #C8B79E', legs='oak', name='암체어'):
    """Round lounge chair."""
    v, f, n, m = [], [], 72, 14
    for i in range(n + 1):                                            # the curved shell, open at the front
        a = math.radians(-128 + 256 * i / n) + math.pi / 2
        hgt = .36 + .10 * math.cos((a - math.pi / 2) * .7) ** 2 - .10 * abs(i / n * 2 - 1) ** 6
        for j in range(m):
            t = 2 * math.pi * j / m
            c, q = math.copysign(abs(math.cos(t)) ** .6, math.cos(t)), math.copysign(abs(math.sin(t)) ** .5, math.sin(t))
            r = .335 + .055 * c
            v.append((r * math.cos(a), r * math.sin(a) * .98, .17 + hgt / 2 + hgt / 2 * q))
    for i in range(n):
        for j in range(m):
            f.append((i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m))
    f += [tuple(range(m)), tuple(range(n * m, n * m + m))[::-1]]
    shell = s.soft(s.mesh('등', v, f, mat, smooth=180), levels=1)
    p = [shell, s.loft('좌석', [(.17, .55, .55, 2.6, 0, -.02), (.20, .60, .60, 2.6, 0, -.03), (.36, .60, .61, 2.6, 0, -.04), (.40, .56, .57, 2.6, 0, -.04), (.415, .40, .42, 2.4, 0, -.04)], mat=mat, smooth=True)]
    p += _legs(s, .52, .52, .18, .035, legs, .03)
    return _done(s, name, p, at, turn)


def chair(s, at=(0, 0, 0), turn=0, kind='wood', mat=None, seat=None, h=.45, name='의자'):
    """kind: wood (dining chair with a curved back), shell (moulded seat on wooden legs), stool (round, h = its height: .45 or .75 at a counter), office (on castors)."""
    if kind == 'stool':
        mat = mat or 'oak'
        up = grain(s, mat)
        p = [s.lathe('좌판', [(0, h - .035), (.14, h - .035, .01), (.17, h - .012, .012), (.165, h, .006), (0, h - .006)], mat=seat or mat)]
        for a in range(4):
            t = math.radians(45 + 90 * a)
            p.append(s.tube('다리', [(.115 * math.cos(t), .115 * math.sin(t), h - .03), (.185 * math.cos(t), .185 * math.sin(t), 0)], .026, mat=up, smooth=False))
        z = h * .32
        r = .115 + .07 * (1 - z / h)
        p.append(s.tube('발걸이', [(r * math.cos(t), r * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)], .012, mat='brass satin' if 'oak' in mat or 'walnut' in mat else mat, closed=True, smooth=False))
        return _done(s, name, p, at, turn)
    if kind == 'office':
        c = mat or 'fabric #3A3D41'
        p = [cushion(s, '좌판', .50, .48, .10, (0, 0, h - .05), c, .25),
             s.lathe('기둥', [(0, .10), (.028, .10), (.028, .26), (.018, .26), (.018, h - .04), (0, h - .04)], mat='chrome')]
        v, f = [], []
        for i in range(25):
            for j in range(33):
                u, t = i / 24 * 2 - 1, j / 32
                hw = .235 * (1 - .18 * t ** 3) * (1 - .10 * (1 - t) ** 4)
                v.append((u * hw, .235 + .055 * math.sin(t * 2.6 - .5) - .05 * u * u, h + .06 + t * .56))
        f = [(i * 33 + j, (i + 1) * 33 + j, (i + 1) * 33 + j + 1, i * 33 + j + 1) for i in range(24) for j in range(32)]
        back = s.mesh('등', v, f, c, smooth=180)
        q = back.modifiers.new('t', 'SOLIDIFY')
        q.thickness, q.offset = .028 * s.u, 1
        p += [back, s.tube('지지대', [(0, .06, h - .03), (0, .24, h - .02), (0, .285, h + .15), (0, .29, h + .32)], .045, mat='plastic matt #232528')]
        for sx in (-1, 1):
            p.append(s.tube('팔걸이', [(sx * .22, .05, h - .02), (sx * .30, .04, h + .02), (sx * .30, .02, h + .19)], .028, mat='plastic matt #232528'))
            p.append(s.box('팔받침', .08, .25, .025, (sx * .30, 0, h + .19), edge=.011, mat='plastic soft #232528'))
        for a in range(5):
            t = math.radians(72 * a + 18)
            p.append(s.loft('발', [(0, .05, .03, 4), (.29, .03, .022, 4)], mat='aluminium satin'))
            p[-1].rotation_euler = (0, math.pi / 2, t)
            p[-1].location = Vector((0, 0, .095)) * s.u
            w_ = s.cyl('바퀴', .055, .045, mat='plastic matt #17181A')
            p.append(s.put(w_, (.29 * math.cos(t) - .0225 * math.sin(t) * 0, .29 * math.sin(t), .0275), (90, 0, 72 * a)))
        return _done(s, name, p, at, turn)
    if kind == 'shell':
        c, leg = mat or 'plastic matt #EDEAE4', grain(s, 'oak')
        v, n, m = [], 40, 36
        for i in range(n + 1):
            t = i / n
            y = np.interp(t, [0, .06, .45, .62, 1], [-.225, -.215, .11, .19, .25])
            z = np.interp(t, [0, .06, .2, .45, .55, .62, .8, 1], [-.022, -.006, -.012, -.022, 0, .06, .21, .375])
            hw = np.interp(t, [0, .1, .4, .6, .85, 1], [.18, .215, .23, .235, .20, .10])
            for j in range(m + 1):
                u = j / m * 2 - 1
                v.append((u * hw, y - .055 * u * u * min(1, max(0, (t - .45) * 3)), h + z + .05 * u ** 4 * (1 - t) + .02 * u * u * (t < .5)))
        f = [(i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1) for i in range(n) for j in range(m)]
        ob = s.soft(s.mesh('좌판', v, f, c, smooth=180), levels=1)
        q = ob.modifiers.new('t', 'SOLIDIFY')
        q.thickness = .009 * s.u
        p = [ob]
        for sx in (-1, 1):
            for y0, y1 in ((-.12, -.22), (.10, .23)):
                p.append(s.tube('다리', [(sx * .12, y0, h - .03), (sx * .22, y1, 0)], .024, mat=leg, smooth=False))
        p += [s.tube('가로대', [(-.13, y, h - .05), (.13, y, h - .05)], .014, mat='steel black satin #222326', smooth=False) for y in (-.12, .10)]
        return _done(s, name, p, at, turn)
    mat = mat or 'oak'
    up = grain(s, mat)
    w, d = .46, .46
    p = [s.box('좌판', w, d, .045, (0, 0, h - .045), r=.05, edge=.012, mat=seat or mat)] if seat else [board(s, (w, d, .028), (0, 0, h - .028), mat, r=.05, edge=.008)]
    for sx in (-1, 1):
        p.append(s.tube('앞다리', [(sx * .19, -.18, h - .02), (sx * .205, -.20, 0)], .030, mat=up, smooth=False))
        p.append(s.tube('뒷다리', [(sx * .205, .24, 0), (sx * .19, .19, h * .7), (sx * .19, .195, h), (sx * .20, .25, h + .33)], .030, mat=up))
        p.append(s.tube('옆대', [(sx * .195, -.18, h - .07), (sx * .19, .19, h - .07)], .022, mat=mat, smooth=False))
    p.append(s.tube('앞대', [(-.19, -.18, h - .07), (.19, -.18, h - .07)], .022, mat=mat, smooth=False))
    p.append(s.tube('등받이', [(-.215, .235, h + .29), (-.10, .285, h + .30), (.10, .285, h + .30), (.215, .235, h + .29)], .03, mat=mat, flat=(.02, .085)))
    return _done(s, name, p, at, turn)


def table(s, w=1.6, d=.8, h=.74, at=(0, 0, 0), turn=0, kind='rect', mat='oak', legs=None, t=.03, name='테이블'):
    """kind: rect (four legs), round (w = diameter, one foot), slab (two solid sides), frame (thin steel legs), drum (solid round block)."""
    legs = legs or mat
    if kind == 'round':
        p = [s.lathe('상판', [(0, h - t), (w / 2 - .02, h - t, .006), (w / 2, h - t / 3, .008), (w / 2, h, .004), (0, h)], mat=mat),
             s.lathe('기둥', [(0, 0), (w * .27, 0, .004), (w * .27, .012, .006), (.035, .03, .05), (.028, .12, .05), (.028, h - t - .02, .02), (.09, h - t), (0, h - t)], mat=legs)]
    elif kind == 'drum':
        p = [s.cyl('원통', w, h, edge=.012, mat=mat)]
    elif kind == 'slab':
        p = [board(s, (w, d, t), (0, 0, h - t), mat), *[board(s, (t, d * .8, h - t), (x, 0, 0), mat) for x in (-w / 2 + .14, w / 2 - .14)]]
    elif kind == 'frame':
        p = [board(s, (w, d, t), (0, 0, h - t), mat, r=.01)]
        st = 'steel black satin #242528' if legs == mat else legs
        for x in (-w / 2 + .06, w / 2 - .06):
            p += [s.box('다리', .035, .035, h - t, (x, y, 0), edge=.003, mat=st) for y in (-d / 2 + .06, d / 2 - .06)]
            p.append(s.box('보', .035, d - .15, .035, (x, 0, h - t - .035), edge=.003, mat=st))
        p.append(s.box('보', w - .15, .035, .035, (0, 0, h - t - .035), edge=.003, mat=st))
    else:
        p = [board(s, (w, d, t), (0, 0, h - t), mat, r=.03, edge=.008), *_legs(s, w - .06, d - .06, h - t, .05, legs, .015, .62)]
        p += [board(s, (w - .24, .02, .07), (0, y, h - t - .07), legs) for y in (-d / 2 + .06, d / 2 - .06)]
    return _done(s, name, p, at, turn)


def bed(s, at=(0, 0, 0), turn=0, w=1.6, d=2.05, frame='oak', linen='linen #EDE8DF', blanket='linen #A7A08F', name='침대'):
    """Head at the back (+y)."""
    p = [s.box('프레임', w + .08, d + .04, .22, (0, 0, .06), edge=.01, mat=frame), board(s, (w + .08, .06, .95), (0, d / 2 + .05, 0), frame),
         s.box('매트리스', w, d, .24, (0, 0, .27), edge=.06, mat=linen)]
    v, f, n, m, _rnd = [], [], 80, 90, random.Random(4)                 # blanket: lies on top, hangs over the sides, with folds
    for i in range(n + 1):
        for j in range(m + 1):
            a, b = i / n * 2 - 1, j / m
            x = a * (w / 2 + .30)
            over = max(0, abs(x) - w / 2 - .02)
            z = .575 + .018 * math.sin(7 * a + 5 * b) * math.sin(6 * b + 1.3 * a) + .012 * math.sin(17 * a - 9 * b)
            fold = .022 * math.sin(b * 41 + a * 2) * min(1, over * 6)
            v.append((math.copysign(min(abs(x), w / 2 + .035) + fold * (over > 0), x), -d / 2 - .03 + b * d * .72, z - over * 1.0 - .02 * (over > 0)))
    f = [(i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1) for i in range(n) for j in range(m)]
    bl = s.mesh('이불', v, f, blanket, smooth=180)
    q = bl.modifiers.new('t', 'SOLIDIFY')
    q.thickness = .03 * s.u
    s.soft(bl, levels=1)
    p.append(bl)
    for i, x in enumerate((-w / 4, w / 4)):
        p.append(s.put(cushion(s, '베개', w / 2 - .10, .46, .17, mat=linen, fill=.7, seed=i + 3), (x, d / 2 - .24, .49), (14, 0, (-1) ** i * 2)))
    return _done(s, name, p, at, turn)


def shelf(s, w=1.2, h=2., d=.32, rows=5, at=(0, 0, 0), turn=0, mat='oak', things=True, back=None, sides=True, seed=2, cols=1, name='선반'):
    """Open shelf; things=True puts books, bowls and boxes on it with air between them, or pass your own list of materials for goods in rows (shop)."""
    t, rnd = .024, random.Random(seed)
    p = [board(s, (t, d, h), (x, 0, 0), mat) for x in ([-w / 2 + t / 2, w / 2 - t / 2] if sides else []) + [-w / 2 + w * i / cols for i in range(1, cols)]]
    if back:
        p.append(s.box('뒤판', w, .012, h, (0, d / 2 - .006, 0), edge=.001, mat=back))
    zs = [h * i / rows * .985 for i in range(rows + 1)] if sides else [h * (i + 1) / rows for i in range(rows)]
    p += [board(s, (w - 2 * t * sides, d - .01, t), (0, 0, z), mat) for z in zs]
    if things:
        for i, z in enumerate(zs[:-1] if sides else zs):
            for c in range(cols):
                a = -w / 2 + w * c / cols + .05
                e = a + w / cols - .1
                gap = h / rows - t
                x = a
                while x < e - .06:
                    if isinstance(things, (list, tuple)):
                        b = .07
                        m = things[(i + c) % len(things)]
                        for y in (-.06, .05):
                            p.append(s.box('상품', b, .07, gap * .55, (x + b / 2, y, z + t), edge=.003, mat=m))
                        x += b + .028
                        continue
                    k = rnd.random()
                    if k < .5:
                        o, x2 = books(s, rnd.randint(4, 9), min(gap * .8, .26), rnd)
                        if x + x2 < e:
                            p.append(s.put(o, (x, -.01, z + t)))
                        else:
                            s.remove(o)
                        x += x2 + rnd.uniform(.03, .14)
                    elif k < .75:
                        r = rnd.uniform(.05, .08)
                        if x + 2 * r < e:
                            p.append(vase(s, (x + r, 0, z + t), min(gap * .7, rnd.uniform(.12, .26)), r * 2, rnd.choice(('ceramic matt #D8CFC2', 'ceramic matt #6E6A60', 'ceramic #EDEAE2', 'ceramic matt #A8643F')), rnd.randint(0, 3)))
                        x += 2 * r + rnd.uniform(.05, .18)
                    else:
                        x += rnd.uniform(.12, .28)
    return _done(s, name, p, at, turn)


BOOKS = ('#D9D2C5', '#8C2F25', '#28405A', '#C9A24B', '#3E4B3C', '#EFECE4', '#1F2022', '#B8705A', '#7E8C95', '#C7B8A3')


def books(s, n, h, rnd=None):
    """n books standing side by side from x = 0; returns (group, width)."""
    rnd, x, p = rnd or _rnd, 0., []
    for i in range(n):
        t, q = rnd.uniform(.012, .038), h * rnd.uniform(.72, 1.)
        d = q * rnd.uniform(.66, .76)
        c = rnd.choice(BOOKS)
        p.append(s.box('책', t, d, q, (x + t / 2, 0, 0), edge=.0015, mat=f'linen {c}' if rnd.random() < .3 else f'paper coated {c}'))
        x += t + .0008
    return s.group('책', *p, at=(0, 0, 0)), x


def vase(s, at=(0, 0, 0), h=.24, d=.14, mat='ceramic matt #D8CFC2', kind=0, name='화병'):
    """kind 0 belly, 1 bottle, 2 bowl, 3 cylinder."""
    r = d / 2
    pr = {0: [(0, 0), (r * .6, 0), (r, h * .4), (r * .7, h * .8), (r * .45, h * .92), (r * .55, h)], 1: [(0, 0), (r * .8, 0), (r, h * .25), (r * .35, h * .6), (r * .28, h * .9), (r * .36, h)],
          2: [(0, 0), (r * .5, 0), (r * .85, h * .22), (r, h * .5)], 3: [(0, 0), (r * .86, 0), (r * .9, h * .1), (r * .9, h * .9), (r * .9, h)]}[kind]
    return s.lathe(name, [pr[0], *pr[1:]] if kind == 3 else [(0, 0)] + _soft(pr[1:]), at, mat, wall=.005)


def _soft(p):
    from shapes import spline
    return spline(p, 10)


def rug(s, w, d, at=(0, 0, 0), turn=0, mat='felt #CFC4B2', name='러그'):
    ob = s.plate(name, rrect(w, d, .02), .014, at, mat, .005)
    return s.put(ob, turn=turn)


def frame(s, w, h, at=(0, 0, 0), turn=0, art=None, mat='oak', name='액자'):
    """A picture on the wall; at = its middle, back against the wall. art: an s.art() or a picture file."""
    b = .02
    p = [board(s, (b, .03, h), (x, 0, -h / 2), mat) for x in (-w / 2 + b / 2, w / 2 - b / 2)] + [board(s, (w - 2 * b, .03, b), (0, 0, z), mat) for z in (-h / 2, h / 2 - b)]
    c = s.box('그림', w - 2 * b, .008, h - 2 * b, (0, .006, -h / 2 + b), edge=.0005, mat='paper #F3EFE7')
    if art:
        s.print(c, art, w=w - 2 * b, finish='matt')
    return _done(s, name, p + [c], at, turn)


def curtain(s, w, h, at=(0, 0, 0), turn=0, mat=None, folds=7, sheer=True, deep=.05, name='커튼'):
    """Hangs from `at` + h down to `at`. folds per metre."""
    n, m, rnd = int(w * folds * 14), 14, random.Random(int(w * 100))
    v = []
    ph = [rnd.uniform(-.8, .8) for _ in range(int(w * folds) + 2)]
    for i in range(n + 1):
        x = i / n * w
        a = x * folds * 2 * math.pi + np.interp(x * folds, range(len(ph)), ph)
        for j in range(m + 1):
            t = j / m
            k = deep * (.55 + .45 * t) * (1 + .3 * math.sin(a * .31))
            v.append((x - w / 2 + .012 * math.sin(2 * a) * t, k * math.sin(a) + .01 * math.sin(a * .5 + 3 * t), h * (1 - t)))
    f = [(i * (m + 1) + j, i * (m + 1) + j + 1, (i + 1) * (m + 1) + j + 1, (i + 1) * (m + 1) + j) for i in range(n) for j in range(m)]
    ob = s.mesh(name, v, f, mat or ('linen #F2EEE6'), smooth=180)
    if sheer:
        key = f'sheer {mat}'
        if key not in s._mats:
            q = s.mat(mat or 'linen #F2EEE6').copy()
            t, n_ = q.node_tree, Nodes(q.node_tree)
            out = next(x for x in t.nodes if x.type == 'OUTPUT_MATERIAL')
            c = shader(q).inputs['Base Color'].links[0].from_socket
            thin = n_('AddShader', in0=n_('MixShader', in0=.55, in1=n_('BsdfTranslucent', Color=c).outputs[0], in2=n_('BsdfTransparent').outputs[0]).outputs[0], in1=n_('Emission', Strength=0.).outputs[0]).outputs[0]
            t.links.new(n_('MixShader', in0=.62, in1=shader(q).outputs[0], in2=thin).outputs[0], out.inputs[0])
            s._mats[key] = q
        ob.data.materials.clear()
        ob.data.materials.append(s._mats[key])
    return s.put(ob, at, turn)


def kitchen(s, w=3., at=(0, 0, 0), turn=0, front='plastic matt #EDEAE4', top='marble', tall=True, hood=True, name='주방', wall=True):
    """A row of units w wide with its back to +y: sink, hob, oven, handle-less fronts, wall units, a tall fridge unit at the right end."""
    d, p = .62, []
    tw = .75 if tall else 0
    b = w - tw
    p += [s.box('걸레받이', w, d - .06, .09, (0, .03, 0), edge=.002, mat='plastic matt #3A3A38'), s.box('하부장', b, d - .02, .76, (-tw / 2, .01, .09), edge=.002, mat=front)]
    n = max(1, round(b / .6))
    for i in range(n):
        x = -w / 2 + b * (i + .5) / n
        for z, h in (((.09, .36), (.46, .37)) if i % 3 != 1 else ((.09, .74),)):
            p.append(s.box('문', b / n - .004, .02, h - .004, (x, -d / 2, z), edge=.0015, mat=front))
    p.append(s.box('상판', b, d + .02, .03, (-tw / 2, -.005, .85), edge=.003, mat=top))
    sx, hx = -w / 2 + b * .28, -w / 2 + b * .74
    p += [s.box('싱크볼', .56, .40, .006, (sx, -.02, .8775), r=.03, edge=.002, mat='stainless satin'), s.box('싱크 속', .50, .34, .004, (sx, -.02, .8815), r=.04, edge=.001, mat='plastic matt #55585A'),
          s.tube('수전', [(sx, .22, .88), (sx, .22, 1.16), (sx, .19, 1.23), (sx, .09, 1.23), (sx, .05, 1.17)], .024, mat='stainless'), s.box('인덕션', .58, .50, .006, (hx, -.01, .88), r=.01, edge=.002, mat='plastic gloss #0C0D0E')]
    if wall:
        p += [s.box('상부장', b, .34, .70, (-tw / 2, d / 2 - .17, 1.45), edge=.002, mat=front)] + [s.box('문', b / n - .004, .02, .69, (-w / 2 + b * (i + .5) / n, d / 2 - .345, 1.455), edge=.0015, mat=front) for i in range(n)]
        p.append(s.box('벽판', b, .012, .56, (-tw / 2, d / 2 - .006, .88), edge=.001, mat=top))
    if tall:
        p += [s.box('냉장고장', tw, d + .04, 2.15, (w / 2 - tw / 2, -.01, 0), edge=.003, mat=front), s.box('문', tw - .01, .02, 1.18, (w / 2 - tw / 2, -d / 2 - .035, .94), edge=.002, mat=front), s.box('문', tw - .01, .02, .80, (w / 2 - tw / 2, -d / 2 - .035, .12), edge=.002, mat=front)]
    return _done(s, name, p, at, turn)


def wardrobe(s, w=2.4, h=2.3, d=.6, at=(0, 0, 0), turn=0, front='plastic matt #EAE6DE', name='붙박이장'):
    n = max(2, round(w / .5))
    p = [s.box('장', w, d - .02, h, (0, .01, 0), edge=.002, mat=front)] + [s.box('문', w / n - .004, .02, h - .10, (-w / 2 + w * (i + .5) / n, -d / 2, .08), edge=.0015, mat=front) for i in range(n)]
    p += [s.box('손잡이', .012, .025, .9, (-w / 2 + w * (i + .5) / n + (w / n / 2 - .04) * (1 if i % 2 == 0 else -1), -d / 2 - .02, .75), edge=.003, mat='brass satin') for i in range(n)]
    return _done(s, name, p, at, turn)


def screen(s, w=1.45, at=(0, 0, 0), turn=0, picture=None, stand=False, glow=False, name='TV'):
    """TV or monitor, at = middle of its lower edge. picture: s.art() or a file that is shown on it."""
    h = w * 9 / 16
    p = [s.box('화면 틀', w, .035, h, edge=.004, mat='plastic matt #151617'), s.box('화면', w - .016, .003, h - .016, (0, -.0185, .008), edge=.0005, mat='plastic gloss #0A0B0D')]
    if picture:
        s.print(p[1], picture, w=w - .016, finish='screen')
    if stand:
        p += [s.box('목', .06, .03, .16, (0, .02, -.12), edge=.004, mat='aluminium satin'), s.box('받침', .24, .18, .01, (0, .03, -.13), r=.02, edge=.003, mat='aluminium satin')]
    return _done(s, name, p, at, turn)


def toilet(s, at=(0, 0, 0), turn=0, name='양변기'):
    c = 'ceramic #F6F5F2'
    p = [s.loft('몸체', [(0, .24, .50, 3, 0, .02), (.15, .25, .52, 3, 0, .01), (.32, .35, .62, 2.6, 0, -.03), (.39, .37, .66, 2.5, 0, -.04)], mat=c, smooth=True), s.loft('덮개', [(.392, .37, .50, 2.4, 0, -.11), (.425, .365, .495, 2.4, 0, -.11), (.435, .33, .46, 2.4, 0, -.11)], mat=c),
         s.box('물탱크', .38, .18, .38, (0, .24, .39), edge=.03, mat=c)]
    return _done(s, name, p, at, turn)


def basin(s, w=.8, at=(0, 0, 0), turn=0, mat='oak', mirror=True, name='세면대'):
    p = [s.box('장', w, .46, .42, (0, 0, .38), edge=.004, mat=mat), s.box('상판', w + .02, .48, .03, (0, 0, .80), edge=.004, mat='marble'), s.loft('볼', [(.83, .34, .28, 2.4), (.95, .44, .36, 2.4), (.955, .43, .35, 2.4), (.86, .28, .22, 2.4)], mat='ceramic #F6F5F2'),
         s.tube('수전', [(0, .19, .83), (0, .19, 1.06), (0, .15, 1.09), (0, .06, 1.08)], .022, mat='chrome')]
    if mirror:
        p.append(s.box('거울', w, .02, .8, (0, .225, 1.15), r=.02, edge=.002, mat='chrome'))
    return _done(s, name, p, at, turn)


def bathtub(s, L=1.6, w=.75, at=(0, 0, 0), turn=0, name='욕조'):
    o = s.box('욕조', L, w, .56, r=.12, edge=.02, mat='ceramic #F6F5F2')
    i = s.loft('속', [(.12, L - .42, w - .30, 5), (.56, L - .14, w - .14, 6), (.60, L - .14, w - .14, 6)], mat='ceramic #F6F5F2')
    s.cut(o, i, edge=.012)
    return _done(s, name, [o], at, turn)


# ---- lamps ----------------------------------------------------------------------------------------------------------------
def pendant(s, at, hang=1., kind='dome', d=.36, mat='steel black satin #1D1E20', power=50, color='#FFDDB4', name='펜던트'):
    """Hanging lamp; at = ceiling point, hang = how far down its lower rim is. kind: dome, globe (opal glass), cone, paper (big, soft)."""
    r, p = d / 2, []
    if kind == 'globe':
        p.append(s.ball('구', d, (0, 0, 0), s.mat(f'glow {color} x3.2', Base_Color='#EFEBE3', Roughness=.18)))
        p.append(s.cyl('캡', .05, .05, (0, 0, d - .012), mat='brass satin'))
        top = d + .03
    elif kind == 'paper':
        pr = [(.05, 0), (r * .8, d * .10), (r, d * .32), (r * .86, d * .55), (.05, d * .66)]
        p.append(s.lathe('종이', _soft(pr), mat=s.mat(f'glow {color} x1.6', Base_Color='#F3EEE4', Roughness=.8)))
        top = d * .66
    else:
        hh = d * (.55 if kind == 'dome' else .8)
        pr = [(r, 0), (r * .97, hh * .25), (r * .75, hh * .66), (r * .3, hh * .95), (.02, hh)] if kind == 'dome' else [(r, 0), (r * .98, hh * .04), (.035, hh), (.02, hh * 1.02)]
        line = _soft(pr) if kind == 'dome' else pr
        sh = s.lathe('갓', line, mat=mat)
        q = sh.modifiers.new('t', 'SOLIDIFY')
        q.thickness = .003 * s.u
        inn = s.lathe('안쪽', [(a * .985, b - .002) for a, b in line], mat='plastic matt #F4EFE6')
        p += [sh, inn, s.ball('전구', .07, (0, 0, hh * .30), s.mat(f'glow {color} x12', Base_Color='#F4F1EA', Roughness=.2))]
        top = hh
    p.append(s.cyl('줄', .005, hang - top if hang > top else .02, (0, 0, top), edge=0, mat='plastic matt #1B1C1E'))
    p.append(s.cyl('천장캡', .10, .025, (0, 0, hang - .025), mat=mat if kind not in ('globe', 'paper') else 'brass satin'))
    L = bulb(s, name, (0, 0, .03 if kind in ('dome', 'cone') else top / 2), power, color, .035 if kind in ('dome', 'cone') else r)
    if kind in ('globe', 'paper'):
        for q in p[:1]:
            q.visible_shadow = q.visible_diffuse = False
    p.append(L)
    return _done(s, name, p, (at[0], at[1], at[2] - hang), 0)


def floor_lamp(s, at=(0, 0, 0), h=1.55, power=55, color='#FFCF9C', name='스탠드'):
    p = [s.cyl('받침', .28, .018, mat='steel black satin #222326'), s.cyl('봉', .014, h - .2, (0, 0, .015), mat='steel black satin #222326'),
         s.lathe('갓', [(.21, h - .30), (.15, h)], mat=s.mat(f'glow {color} x1.5', Base_Color='#EFE8DB', Roughness=.8))]
    p[2].visible_shadow = p[2].visible_diffuse = False
    p.append(bulb(s, name, (0, 0, h - .16), power, color, .06))
    return _done(s, name, p, at, 0)


# ---- plants ------------------------------------------------------------------------------------------------------------------
def _leafmat(s, c, glow=.35):
    key = f'leaf {c}'
    if key not in s._mats:
        m = bpy.data.materials.new(key)
        if not m.node_tree:
            m.use_nodes = True
        t = m.node_tree
        n = Nodes(t)
        a = n('Attribute', attribute_name='piece').outputs['Alpha']
        q = lin(c)
        col = n.mix(a, tuple(v * .62 for v in q[:3]) + (1,), (min(1, q[0] * 1.55), min(1, q[1] * 1.35), q[2] * 1.05, 1))
        p = shader(m)
        n.put(p, 'Base Color', col)
        n.put(p, 'Roughness', .42)
        n.put(p, 'Specular IOR Level', .35)
        tr = n('BsdfTranslucent', Color=n.mix(.35, col, (.55, .7, .12, 1)))
        out = next(x for x in t.nodes if x.type == 'OUTPUT_MATERIAL')
        t.links.new(n('MixShader', in0=glow, in1=p.outputs[0], in2=tr.outputs[0]).outputs[0], out.inputs[0])
        s._mats[key] = m
    return s._mats[key]


def _leaves(s, name, places, shape, mat, seed=1):
    """One mesh of many leaves. places = [(point, direction, length, roll)]; shape = (width share, droop, points along, fold)."""
    rnd = random.Random(seed)
    wd, droop, n, fold = shape
    V, F, A = [], [], []
    for p, d, ln, roll in places:
        d = Vector(d).normalized()
        side = d.cross(Vector((0, 0, 1)))
        side = side.normalized() if side.length > 1e-3 else Vector((1, 0, 0))
        up = side.cross(d)
        side, up = side * math.cos(roll) + up * math.sin(roll), up * math.cos(roll) - side * math.sin(roll)
        k, tone, pos, dd = len(V), rnd.random(), Vector(p), d.copy()
        for i in range(n + 1):
            t = i / n
            w = ln * wd / 2 * (math.sin(math.pi * min(1, t ** .75 * .98 + .02)) ** .8) if i < n else 0
            for q in (-1, 0, 1):
                c = pos + side * (q * w) + up * (abs(q) * w * fold)
                V.append((c.x, c.y, c.z))
                A.append((0, 0, 0, tone))
            dd = (dd + Vector((0, 0, -droop / n))).normalized()
            pos = pos + dd * (ln / n)
        for i in range(n):
            a = k + 3 * i
            F += [(a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4)]
    ob = s.mesh(name, V, F, mat, smooth=180)
    ob.modifiers.clear()
    ob.data.attributes.new('piece', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.array(A, 'f').ravel())
    return ob


def _branches(s, name, segs, mat, n=8):
    """Tapered round pieces: [(p0, p1, r0, r1)]."""
    V, F = [], []
    for a, b, r0, r1 in segs:
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        x = d.orthogonal().normalized()
        y = d.cross(x)
        k = len(V)
        for c, r in ((a, r0), (b, r1)):
            V += [tuple(c + (x * math.cos(t) + y * math.sin(t)) * r) for t in np.arange(n) * 2 * math.pi / n]
        F += [(k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n)]
    ob = s.mesh(name, V, F, mat, smooth=180)
    ob.modifiers.clear()
    return ob


def tree(s, h=6., at=(0, 0, 0), turn=0, kind='round', leaf='#5E7D3A', bark='#6B5B4B', seed=1, dense=1., name='나무', size=1.):
    """A tree of single leaves. kind: round (street tree), slim (upright, young), pine. For rows make two or three and s.copy() them with different turn and size."""
    key = ('tree', h, kind, leaf, seed, dense)
    cache = s.__dict__.setdefault('_plants', {})
    if alive(cache, key):
        return s.put(free_copy(s, cache[key], name), at, turn, cache[key]['size'])
    rnd, segs, ends = random.Random(seed), [], []

    def grow(p, d, ln, r, depth):
        q = p
        for i in range(3):
            d = (d + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-.2, .7))) * .11).normalized()
            q2 = q + d * ln / 3
            segs.append((q, q2, r * (1 - .1 * i), r * (1 - .1 * (i + 1))))
            q = q2
            if depth < 2 or i:
                ends.append((q, d, depth))
        if depth == 0:
            return
        for i in range(rnd.randint(2, 3) + (depth > 3)):
            a = rnd.uniform(0, 2 * math.pi)
            s1 = d.orthogonal().normalized()
            s2 = d.cross(s1)
            spread = rnd.uniform(.35, .78) if kind != 'slim' else rnd.uniform(.25, .5)
            grow(q, (d + (s1 * math.cos(a) + s2 * math.sin(a)) * spread + Vector((0, 0, .12))).normalized(), ln * rnd.uniform(.68, .82), r * .62, depth - 1)
    if kind == 'pine':
        for i in range(24):
            segs.append((Vector((0, 0, h * i / 24)), Vector((0, 0, h * (i + 1) / 24)), .022 * h * (1 - i / 25), .022 * h * (1 - (i + 1) / 25)))
        for i in range(int(130 * dense)):
            t = (i / 130) ** .8
            a, L, z = i * 2.4, h * .25 * (1 - t) ** .85 + .15, h * (.14 + .84 * t)
            p = Vector((0, 0, z))
            d = Vector((math.cos(a), math.sin(a), -.10 + .35 * t)).normalized()
            for k in range(5):
                q = p + d * L / 5
                segs.append((p, q, .012 * (1 - k / 6), .012 * (1 - (k + 1) / 6)))
                p = q
                d = (d + Vector((0, 0, .06))).normalized()
                ends.append((p, d, 0))
        places = [(p + Vector([rnd.uniform(-.04, .04) for _ in range(3)]), d + Vector([rnd.uniform(-1, 1) for _ in range(3)]) * .9, rnd.uniform(.10, .19), rnd.uniform(0, 6)) for p, d, _ in ends for _ in range(int(26 * dense))]
        shp = (.05, .1, 1, 0)
    else:
        crown, wide = (.24, .30) if kind == 'round' else (.20, .15)     # where it begins, how far it reaches (shares of h)
        p, d, n = Vector((0, 0, 0)), Vector((0, 0, 1)), 16
        for i in range(n):                                             # one leader up to the top, limbs all the way in the shape of an egg
            t = i / n
            q = p + d * h * .93 / n
            segs.append((p, q, h * .015 * (1 - t * .9), h * .015 * (1 - (i + 1) / n * .9)))
            if t >= crown:
                u = (t - crown) / (1 - crown)
                reach = h * wide * (.30 + 1.02 * math.sin(math.pi * min(1, u * .84 + .13)) ** .8)
                for j in range(2 if kind == 'round' else 1):
                    a = i * 2.4 + j * 2.9 + rnd.uniform(-.4, .4)
                    grow(q, Vector((math.cos(a), math.sin(a), rnd.uniform(.35, .7) + u * .8)).normalized(), reach * .56 * rnd.uniform(.8, 1.15), h * .0055 * (1.15 - u), 2)
            p, d = q, (d + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 1.2)) * .07).normalized()
        ends.append((p, d, 0))
        k = max(1, 42000 * dense / max(1, len(ends)))
        places = []
        for p, d, dep in ends:
            for _ in range(int(k) + (rnd.random() < k % 1)):
                places.append((p + Vector([rnd.gauss(0, .035 * h) for _ in range(3)]), Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-.7, .4))), rnd.uniform(.010, .018) * h * size, rnd.uniform(-1.2, 1.2)))
        shp = (.62, .5, 2, .15)
    parts = [_branches(s, '가지', segs, f'concrete {bark}'), _leaves(s, '잎', places, shp, _leafmat(s, leaf), seed)]
    g = s.group(name, *parts, at=(0, 0, 0))
    top = s.bounds(g)[1][2]
    g['size'] = h / top
    g.scale = (h / top,) * 3
    cache[key] = g
    return s.put(g, at, turn)


def plant(s, kind='rubber', h=1.4, at=(0, 0, 0), turn=0, pot='ceramic matt #D9D3C8', seed=3, name='화분'):
    """In a pot. kind: rubber (large glossy leaves), olive (fine and airy), snake (upright blades), fern (hanging over), dry (pampas in a vase)."""
    rnd = random.Random(seed)
    pr = {'olive': .19, 'rubber': .17, 'snake': .15, 'fern': .13, 'dry': .08}[kind] * min(1.3, max(.4, h / 1.3))
    ph = pr * (1.75 if kind != 'dry' else 3.6)
    p = [s.lathe('화분', [(0, 0), (pr * .78, 0, .01), (pr, ph, 0)] if kind != 'dry' else [(0, 0)] + _soft([(pr * .8, 0), (pr, ph * .3), (pr * .5, ph * .8), (pr * .6, ph)]), mat=pot, wall=.012),
         s.cyl('흙', pr * 1.7, .01, (0, 0, ph * .86), edge=0, mat='felt #3A2B20')]
    base, segs, places = Vector((0, 0, ph * .86)), [], []
    if kind == 'rubber':
        for b in range(3):
            q, d, H = base + Vector((rnd.uniform(-.03, .03), rnd.uniform(-.03, .03), 0)), Vector((rnd.uniform(-.25, .25), rnd.uniform(-.25, .25), 1)).normalized(), (h - ph) * rnd.uniform(.7, .95)
            n = int(H / .075)
            for i in range(n):
                q2 = q + d * H / n
                segs.append((q, q2, .011 * (1 - .5 * i / n), .011 * (1 - .5 * (i + 1) / n)))
                q, d = q2, (d + Vector((rnd.uniform(-.05, .05), rnd.uniform(-.05, .05), .03))).normalized()
                if i > 1:
                    a = i * 2.4 + b
                    places.append((q, Vector((math.cos(a), math.sin(a), .75 + .5 * i / n)), rnd.uniform(.17, .25), rnd.uniform(-.3, .3)))
        lf = _leaves(s, '잎', places, (.52, .75, 8, .18), _leafmat(s, '#2F4F2B', .16), seed)
    elif kind == 'olive':
        g = tree(s, h - ph * .86, kind='round', leaf='#7E8C64', bark='#8A7B66', seed=seed, dense=.035, size=2.8)
        g.location = base * s.u
        p.append(g)
        lf = None
    elif kind == 'snake':
        for i in range(17):
            a, r = rnd.uniform(0, 6.28), rnd.uniform(0, pr * .6)
            places.append((base + Vector((r * math.cos(a), r * math.sin(a), 0)), Vector((math.cos(a) * .16, math.sin(a) * .16, 1)), (h - ph) * rnd.uniform(.55, 1.02), a))
        lf = _leaves(s, '잎', places, (.095, .03, 10, .35), _leafmat(s, '#4C6B45', .08), seed)
    elif kind == 'fern':
        for i in range(46):
            a = i * 2.4
            places.append((base + Vector((.02 * math.cos(a), .02 * math.sin(a), 0)), Vector((math.cos(a), math.sin(a), rnd.uniform(.5, 1.7))), rnd.uniform(.6, 1.) * (h - ph) * 1.1, rnd.uniform(-.2, .2)))
        lf = _leaves(s, '잎', places, (.16, 1.5, 10, .25), _leafmat(s, '#5B7C3C', .3), seed)
    else:
        for i in range(13):
            a, H = rnd.uniform(0, 6.28), (h - ph) * rnd.uniform(.75, 1.05)
            q, d = Vector((0, 0, ph * .6)), Vector((math.cos(a) * .22, math.sin(a) * .22, 1)).normalized()
            for k in range(8):
                q2 = q + d * H / 8
                segs.append((q, q2, .0022, .002))
                if k > 3:
                    places += [(q + (q2 - q) * rnd.random(), d + Vector([rnd.uniform(-1, 1) for _ in range(3)]) * .32, rnd.uniform(.05, .10), rnd.uniform(0, 6)) for _ in range(70)]
                q, d = q2, (d + Vector((math.cos(a) * .035, math.sin(a) * .035, -.01))).normalized()
        lf = _leaves(s, '이삭', places, (.05, .6, 2, 0), _leafmat(s, '#D9C6A2', .4), seed)
    if segs:
        p.append(_branches(s, '줄기', segs, 'concrete #7A6A50'))
    if lf:
        p.append(lf)
    return _done(s, name, p, at, turn)
