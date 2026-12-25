"""Words, numbers and dimensions that point at parts of a 3D picture and stay with them in a film.

    from callouts import callout, number, dimension, arrow, caption
    callout(s, gear, '태양 기어', '18T · SCM415', at=(.2, .8), time=(2, 6))

They are drawn apart from the picture and laid over the finished pixels: always sharp whatever the depth of field, exact colours, no shading.
Places are shares of the picture, (0, 0) = left bottom; sizes are shares of its height (below .018 nobody can read it). They are not part of the saved .blend or GLB."""
import math
import os
import bpy
import numpy as np
from mathutils import Vector
from nodes import Nodes, lin
from output import pixels, save_pixels


class _Glass:
    """The sheet over the picture: a flat scene of its own, one unit = one picture height."""

    def __init__(self, s):
        self.s, self.asp, self.things = s, s.w / s.h, []
        sc = self.scene = bpy.data.scenes.new('words')
        cd = bpy.data.cameras.new('words')
        cam = bpy.data.objects.new('words', cd)
        sc.collection.objects.link(cam)
        cam.location, cd.type, cd.ortho_scale, sc.camera = (self.asp / 2, .5, 5), 'ORTHO', max(self.asp, 1), cam
        r = sc.render
        r.engine, r.film_transparent, r.use_compositing, r.use_sequencer = 'CYCLES', True, False, False
        sc.cycles.samples, sc.cycles.use_adaptive_sampling, sc.cycles.use_denoising, sc.cycles.max_bounces = 24, False, False, 0
        sc.cycles.device, sc.cycles.pixel_filter_type, sc.cycles.filter_width = s.scene.cycles.device, 'BLACKMAN_HARRIS', 1.2
        sc.view_settings.view_transform, sc.view_settings.look = 'Standard', 'None'
        im = r.image_settings
        if hasattr(im, 'media_type'):
            im.media_type = 'IMAGE'
        im.file_format, im.color_mode = 'PNG', 'RGBA'
        first = s._polish

        def polish(path, frame=1):
            first(path, frame)
            self.over(path, (frame - 1) / s.fps)
        s._polish = polish

    def over(self, path, t):
        shown, self.calm = False, []
        for f in self.things:
            shown |= f(t) > 0
        if not shown:
            return
        a = pixels(path).copy()
        r, tmp = self.scene.render, self.s.work('words.png')
        r.resolution_y, r.resolution_x, r.resolution_percentage, r.filepath = a.shape[0], a.shape[1], 100, tmp
        self.s._quiet(lambda: bpy.ops.render.render(write_still=True, scene=self.scene.name))
        o = pixels(tmp)
        os.remove(tmp)
        for q in self.calm:
            _calm(a, *q)
        m, was = o[..., 3:], a[..., 3:].copy()
        a[..., 3:] = m + was * (1 - m)
        a[..., :3] = (o[..., :3] * m + a[..., :3] * was * (1 - m)) / np.maximum(a[..., 3:], 1e-6)
        save_pixels(np.clip(a, 0, 1), path)

    def see(self, p):
        """World point -> picture shares."""
        s = self.s
        cam = s.scene.camera
        c, q = cam.data, cam.matrix_world.normalized().inverted() @ p
        z = c.ortho_scale * c.lens / 36 if c.type == 'ORTHO' else max(-q.z, 1e-9)
        big = max(s.w, s.h)
        return (q.x / z * c.lens / 36 - c.shift_x) * big / s.w + .5, (q.y / z * c.lens / 36 - c.shift_y) * big / s.h + .5

    def add(self, ob, color):
        for c in ob.users_collection:
            c.objects.unlink(ob)
        self.scene.collection.objects.link(ob)
        key = 'callout ' + str(color)
        if key not in self.s._mats:                                     # exact colour that fades with ob.color[3]
            m = bpy.data.materials.new(key)
            if not m.node_tree:
                m.use_nodes = True
            t = m.node_tree
            t.nodes.clear()
            n = Nodes(t)
            mix = n('MixShader', in0=n('ObjectInfo').outputs['Alpha'], in1=n('BsdfTransparent').outputs[0], in2=n('Emission', Color=lin(color)).outputs[0])
            t.links.new(mix.outputs[0], n('OutputMaterial').inputs[0])
            self.s._mats[key] = m
        ob.data.materials.clear()
        ob.data.materials.append(self.s._mats[key])
        return ob

    def poly(self, name, pts, color):
        me = bpy.data.meshes.new(name)
        me.from_pydata([(x, y, 0) for x, y in pts], [], [tuple(range(len(pts)))])
        return self.add(bpy.data.objects.new(name, me), color)

    def rule(self, color):
        """A line of length and thickness 1 along x."""
        return self.poly('line', [(0, -.5), (1, -.5), (1, .5), (0, .5)], color)

    def disc(self, color):
        return self.poly('disc', [(math.cos(a), math.sin(a)) for a in np.linspace(0, 2 * math.pi, 64, endpoint=False)], color)

    def words(self, words, size, color, font, align='left', track=0):
        s = self.s
        keep, s.u = s.u, 1.
        ob = s._bake(s._text(words, size, font, align, track))
        s.u = keep
        return self.add(ob, color)

    def put(self, ob, x, y, k=1., scale=1., layer=0):
        ob.location, ob.color = (x * self.asp, y, layer * .01), (1, 1, 1, k)
        ob.scale = (scale,) * 3
        ob.hide_render = k <= 0

    def line(self, ob, a, b, thick, k=1.):
        dx, dy = (b[0] - a[0]) * self.asp, b[1] - a[1]
        n = math.hypot(dx, dy)
        self.put(ob, *a, k if n > 1e-6 else 0)
        ob.rotation_euler = (0, 0, math.atan2(dy, dx))
        ob.scale = (max(n, 1e-6), thick, 1)


def _calm(a, x0, y0, x1, y1, k, size):
    """The picture behind words goes softly out of focus: a pole or an edge no longer runs through the letters, an even ground stays as it is."""
    H, W = a.shape[:2]
    r = max(2, int(size * H * .9))
    X0, X1, Y0, Y1 = int(x0 * W) - 4 * r, int(x1 * W) + 4 * r, int((1 - y1) * H) - 4 * r, int((1 - y0) * H) + 4 * r
    cx0, cx1, cy0, cy1 = max(0, X0), min(W, X1), max(0, Y0), min(H, Y1)
    if cx1 - cx0 < 2 or cy1 - cy0 < 2:
        return
    b = a[cy0:cy1, cx0:cx1, :3].copy()
    for _ in range(3):
        for ax in (0, 1):
            c = np.cumsum(np.concatenate([np.repeat(b.take([0], ax), r + 1, ax), b, np.repeat(b.take([-1], ax), r, ax)], ax), ax)
            n = b.shape[ax]
            b = (c.take(range(2 * r + 1, 2 * r + 1 + n), ax) - c.take(range(n), ax)) / (2 * r + 1)
    near = lambda p, lo, hi: np.clip(1 - np.maximum(np.maximum(lo - p, p - hi), 0) / (1.3 * r), 0, 1)
    my, mx = near(np.arange(cy0, cy1), (1 - y1) * H, (1 - y0) * H), near(np.arange(cx0, cx1), x0 * W, x1 * W)
    m = (my * my * (3 - 2 * my))[:, None] * (mx * mx * (3 - 2 * mx))[None] * k
    a[cy0:cy1, cx0:cx1, :3] += (b - a[cy0:cy1, cx0:cx1, :3]) * m[..., None]


def _glass(s):
    if not hasattr(s, '_words'):
        s._words = _Glass(s)
    return s._words


def _anchor(s, target):
    """An empty that travels with the thing. target: thing, (thing, (dx, dy, dz)) from its middle, or a point (x, y, z)."""
    off = (0, 0, 0)
    e = bpy.data.objects.new('anchor', None)
    s.scene.collection.objects.link(e)
    e.empty_display_size = .001
    if isinstance(target, (tuple, list)) and len(target) == 2 and not isinstance(target[1], bpy.types.Object):
        target, off = target
    if isinstance(target, (tuple, list)) and isinstance(target[0], (int, float)):
        e.location = Vector(target) * s.u
        return e
    lo, hi = s.bounds(target)
    par = target[0] if isinstance(target, (tuple, list)) else target
    e.parent = par
    e.matrix_parent_inverse = par.matrix_world.inverted()
    e.location = Vector([(a + b) / 2 + o for a, b, o in zip(lo, hi, off)]) * s.u
    return e


def _fade(t, time, late=0., d=.35):
    if time is None:
        return 1.
    a, b = min(1, max(0, (t - time[0] - late) / d)), min(1, max(0, (time[1] - t) / .3))
    return (1 - (1 - a) ** 3) * b


def _width(*obs):
    return max(max((v.co.x for v in o.data.vertices), default=0) for o in obs if o)


def callout(s, target, words, sub='', at=(.75, .75), time=None, size=.03, color='#15181C', accent=None, font='SemiBold', plate=None):
    """A dot on the thing, a thin line, words with their left end at `at`. Straight above or below the thing gives the calmest line. sub: a smaller second line (material, size, value).
    What lies behind the words goes out of focus there, so poles and edges don't run through them; plate: a solid colour instead, for very busy pictures."""
    e, g = _anchor(s, target), _glass(s)
    asp, small, thick = g.asp, max(size * .7, .0185), size * .055
    dot, l1, l2 = g.disc(accent or color), g.rule(color), g.rule(color)
    w1, w2 = g.words(words, size, color, font), g.words(sub, small, color, 'Medium') if sub else None
    width, low = _width(w1, w2), size * (1.4 if sub else .55)
    pl = g.poly('plate', [(-size * .5, -low), (width + size * .5, -low), (width + size * .5, size * 1.2), (-size * .5, size * 1.2)], plate) if plate else None

    def f(t):
        x, y = g.see(e.matrix_world.translation)
        k, kt = _fade(t, time), _fade(t, time, .22, .4)
        tx, left = at[0], at[0] + width / 2 / asp < x                    # words to the left of the thing: the line starts at their right end
        end = (tx + (width + size * .45) / asp if left else tx - size * .45 / asp, at[1] + size * .33)
        run = abs(end[0] - x) * asp
        diag = min(abs(end[1] - y), run * .85)
        if at[0] - size * .4 / asp < x < at[0] + (width + size * .4) / asp and abs(at[1] - y) > size * 2:   # right above or below: one straight line, words centred on it
            tx = x - width / 2 / asp
            end = knee = (x, at[1] - low - size * .3 if at[1] > y else at[1] + size * 1.3)
        else:
            knee = (end[0] + (run - diag) / asp * (1 if left else -1), end[1]) if abs(end[1] - y) <= run else (x, end[1])
        p, q = min(1, k * 1.8), max(0, min(1, k * 1.8 - .8))
        g.line(l1, (x, y), (x + (knee[0] - x) * p, y + (knee[1] - y) * p), thick, k)
        g.line(l2, knee, (knee[0] + (end[0] - knee[0]) * q, knee[1]), thick, k)
        g.put(dot, x, y, k, size * .16 * (1.6 - .6 * k), 1)
        g.put(w1, tx, at[1], kt, layer=2)
        if w2:
            g.put(w2, tx, at[1] - size * .3 - small, kt, layer=2)
        if pl:
            g.put(pl, tx, at[1], kt, layer=1)
        elif kt > 0:
            g.calm.append((tx, at[1] - low, tx + width / asp, at[1] + size, kt, size))
        return k
    g.things.append(f)


def number(s, target, n, at=None, time=None, size=.03, color='#FFFFFF', disc='#15181C'):
    """A number in a disc on the thing (or beside it, at=(x, y), with a line): steps, parts lists."""
    e, g = _anchor(s, target), _glass(s)
    l1, d, w = g.rule(disc), g.disc(disc), g.words(str(n), size * 1.05, color, 'Bold', 'center')
    ys = [v.co.y for v in w.data.vertices]
    mid = (min(ys) + max(ys)) / 2

    def f(t):
        p, k = g.see(e.matrix_world.translation), _fade(t, time)
        q = at or p
        g.line(l1, p, q, size * .05, k)
        g.put(d, *q, k, size * .92 * (.6 + .4 * k), 1)
        g.put(w, q[0], q[1] - mid, k, layer=2)
        return k
    g.things.append(f)


def dimension(s, a, b, words, time=None, size=.024, color='#15181C', off=(0, 0), font='SemiBold'):
    """A dimension line from a to b (points in studio units, or things) with ticks and the value in its middle; off shifts it on the picture away from the thing, with thin extension lines."""
    ea, eb, g = _anchor(s, a), _anchor(s, b), _glass(s)
    asp, th = g.asp, size * .05
    ls, w = [g.rule(color) for _ in range(6)], g.words(words, size, color, font, 'center')
    width = _width(w) * 2 + size * .7

    def f(t):
        A0, B0, k = g.see(ea.matrix_world.translation), g.see(eb.matrix_world.translation), _fade(t, time)
        A, B = [tuple(p + q for p, q in zip(P, off)) for P in (A0, B0)]
        dx, dy = (B[0] - A[0]) * asp, B[1] - A[1]
        L = math.hypot(dx, dy) or 1e-9
        u, v = dx / L, dy / L
        M = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
        hole = min(abs(width / 2 / u) if abs(u) > .3 else 9, abs(size * .85 / v) if abs(v) > .3 else 9, L * .45)
        P = lambda d: (M[0] + u * d / asp, M[1] + v * d)
        g.line(ls[0], P(-hole), P(-hole - (L / 2 - hole) * k), th, k)
        g.line(ls[1], P(hole), P(hole + (L / 2 - hole) * k), th, k)
        c = size * .3
        for l, Q in ((ls[2], A), (ls[3], B)):                        # ticks
            g.line(l, (Q[0] - (u - v) * c / asp, Q[1] - (v + u) * c), (Q[0] + (u - v) * c / asp, Q[1] + (v + u) * c), th * 1.5, k)
        g.line(ls[4], A0, A, th * .6, k)
        g.line(ls[5], B0, B, th * .6, k)
        g.put(w, M[0], M[1] - size * .36, k, layer=2)
        if k > 0:
            g.calm.append((M[0] - width / 2 / asp, M[1] - size * .5, M[0] + width / 2 / asp, M[1] + size * .5, k, size * .6))
        return k
    g.things.append(f)


def arrow(s, a, b, time=None, color='#E8501E', width=.006, head=.024, dash=None):
    """An arrow over the picture from point (or thing) a to b: which way a part goes in, a flow, a danger. dash: length of the strokes (.02) for a line where nothing is yet."""
    ea, eb, g = _anchor(s, a), _anchor(s, b), _glass(s)
    ls = [g.rule(color) for _ in range(24 if dash else 1)]
    tip = g.poly('tip', [(0, 0), (-head, head * .46), (-head, -head * .46)], color)

    def f(t):
        A, B, k = g.see(ea.matrix_world.translation), g.see(eb.matrix_world.translation), _fade(t, time, d=.6)
        B = tuple(p + (q - p) * k for p, q in zip(A, B))
        dx, dy = (B[0] - A[0]) * g.asp, B[1] - A[1]
        L = math.hypot(dx, dy) or 1e-9
        at = lambda d: (A[0] + (B[0] - A[0]) * d / L, A[1] + (B[1] - A[1]) * d / L)
        end = max(1e-6, L - head * .8)
        for i, l in enumerate(ls):
            x0, x1 = (i * dash * 1.7, min(end, i * dash * 1.7 + dash)) if dash else (0, end)
            g.line(l, at(min(x0, end)), at(max(x0, x1)), width, k if x0 < end else 0)
        g.put(tip, *B, k, layer=1)
        tip.rotation_euler = (0, 0, math.atan2(dy, dx))
        return k
    g.things.append(f)


def caption(s, words, at=(.06, .08), size=.04, color='#15181C', font='Bold', time=None, align='left', track=-1, calm=False):
    """Words that belong to the picture, not to a thing: step title, name of the scene, a value. They come up softly and stay on their place. calm: what lies behind goes out of focus."""
    g = _glass(s)
    w = g.words(words, size, color, font, align, track)
    xs = [v.co.x for v in w.data.vertices] or [0]
    lo, hi = min(xs), max(xs)

    def f(t):
        k = _fade(t, time, 0, .6)
        g.put(w, at[0], at[1] - (1 - k) * size * .3, k, layer=2)
        if calm and k > 0:
            g.calm.append((at[0] + lo / g.asp, at[1] - size * .3, at[0] + hi / g.asp, at[1] + size, k, size))
        return k
    g.things.append(f)
