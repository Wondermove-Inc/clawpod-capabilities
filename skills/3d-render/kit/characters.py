"""A mascot that can act, and drawn looks.

    from characters import Mascot, toon
    m = Mascot(s, '곰', height=100, body='#F2A65A', ears='bear'); m.wave((1, 3)); m.jump(4); m.walk((5, 8), to=(120, 0))

The figure is a soft toy of a few smooth pieces with their pivots in the joints. Give it one clear pose at a time, hold it, let the body lead and the arms follow."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
from motion import ease
from nodes import Nodes, lin, shader


class Mascot:
    """height with ears off. shape: 'round' (big head, small body), 'bean' (one piece), 'tall'. ears: bear, cat, rabbit, none; nose: dot, beak, none.
    body, belly, accent: colours; look: material word (toy, clay, felt, plastic soft). Parts for your own changes: root, torso, head, arm_l, arm_r, leg_l, leg_r, eye_l, eye_r, mouth; m.wear(thing, 'head'|'torso'|'hand_r') lets it carry something."""

    def __init__(self, s, name='마스코트', height=100., body='#F2A65A', belly='#FFE9CF', accent='#E4572E', ears='bear', nose='dot', shape='round', look='toy', at=(0, 0, 0), turn=0):
        self.s, self.h, self.u = s, height, height / 100
        k = self.u
        skin, soft, dark = f'{look} {body}', f'{look} {belly}', 'plastic gloss #1C1A1D'
        self.colours = dict(body=body, belly=belly, accent=accent, look=look)
        bean = shape == 'bean'
        legs = 13 if shape != 'tall' else 24
        th, hh = (38, 0) if not bean else (87, 0)                          # torso height
        if shape == 'tall':
            th = 40
        root = self._pivot(name, (0, 0, 0))
        torso = self._pivot('몸', (0, 0, legs * k), root)
        if bean:
            b = s.loft('몸통', [(0, 34, 30, 2.3), (4, 48, 42, 2.3), (22, 60, 52, 2.2), (48, 58, 50, 2.1), (72, 48, 43, 2.05), (84, 27, 25, 2), (87, .5, .5, 2)], mat=skin, smooth=True)
        else:
            b = s.loft('몸통', [(0, 24, 20, 2.2), (3, 34, 28, 2.2), (14, 42, 34, 2.1), (26, 38, 31, 2.1), (th - 4, 26, 22, 2), (th, 15, 13, 2)], mat=skin, smooth=True)
        self._join(b, torso, k)
        tum = self._egg('배', 26, 8, 26, soft)
        if bean:
            tum.data.transform(Matrix.Diagonal((1.5, 1, 1.45, 1)))
        tum.location = Vector((0, (-23.4 if bean else -14.4), (23 if bean else 15.5))) * s.u
        self._join(tum, torso, k)
        self.torso, self.root = torso, root
        top = th - 6 if not bean else 50
        head = self.head = self._pivot('머리', (0, 0, (legs + top) * k), torso, (0, 0, top * k))
        hw, hhh = (56, 46) if shape == 'round' else (44, 40)
        if not bean:
            v = [(hhh / 2 - hhh / 2 * math.cos(a), hw * math.sin(a) ** .92, hw * .86 * math.sin(a) ** .92, 2.18) for a in np.linspace(.02, math.pi - .02, 15)]
            self._join(s.loft('머리통', v, mat=skin, smooth=True), head, k)
        cy, cz = (-hw * .43, hhh * .46) if not bean else (-22.6, 14)
        self.eyes = []
        for side in (-1, 1):
            e = self._pivot('눈', (0, 0, 0), head, (side * hw * (.215 if not bean else .22) * k, (cy + .9 + (0 if not bean else 1.2)) * k, (cz + 1.5) * k))
            q = s.ball('눈동자', 6.6, (0, 0, -3.3), dark)
            q.data.transform(Matrix.Diagonal((1, .55, 1.18, 1)))
            self._join(q, e, k)
            q = s.ball('반짝', 1.9, (-1.15 + .2, -1.75, .75), 'flat #FFFFFF')
            self._join(q, e, k)
            self.eyes.append(e)
            c = s.ball('볼', 7.2, (0, 0, -3.6), f'{look} {accent}')
            c.data.transform(Matrix.Diagonal((1.15, .25, .8, 1)))
            c.location = Vector((side * hw * .335, cy + (3.6 if not bean else 3.3), cz - 6.5)) * s.u
            c.rotation_euler.z = side * .55
            self._join(c, head, k)
        self.eye_l, self.eye_r = self.eyes
        if nose != 'none':
            if nose == 'beak':
                q = s.loft('부리', [(0, 9, 5.5, 2), (3, 7, 4.4, 2), (6.4, 2.2, 1.8, 2), (7, .3, .3, 2)], mat=f'{look} {accent}', smooth=True)
                q.rotation_euler.x = math.pi / 2
                q.location = Vector((0, cy + 1.2, cz - 2.6)) * s.u
            else:
                if not bean:
                    z = s.loft('주둥이', [(-6, .5, .5, 2), (-5, 10, 5, 2), (0, 17, 9, 2), (4.4, 11, 6, 2), (5.6, .5, .5, 2)], mat=soft, smooth=True)
                    z.location = Vector((0, cy - .1, cz - 6)) * s.u
                    self._join(z, head, k)
                q = s.ball('코', 5, (0, 0, -2.5), dark)
                q.data.transform(Matrix.Diagonal((1.15, .7, .8, 1)))
                q.location = Vector((0, cy - (4.2 if not bean else -.6), cz - 3.4)) * s.u
            self._join(q, head, k)
        self.mouth = None
        if nose != 'beak':
            m = [(2.1 * sd - 2.1 * math.cos(a), -.4 * math.cos((2.1 * sd - 2.1 * math.cos(a)) / 3), .7 - 1.75 * math.sin(a)) for sd in (-1, 1) for a in np.linspace(0 if sd < 0 else .1, math.pi, 12)]
            q = s.tube('입', m, .95, mat=dark, smooth=False)
            q.location = Vector((0, cy - (4.0 if not bean else -.7), cz - 7.6)) * s.u
            self._join(q, head, k)
            self.mouth = q
        self._ears(ears, head, skin, soft, hw, hhh if not bean else 33, k)
        # arms and legs hang from their joints
        ay, az = (24.5 if bean else 15.5), (40 if bean else th - 9)
        self.arms, self.legs = [], []
        for side in (-1, 1):
            a = self._pivot('팔', (0, 0, 0), torso, (side * ay * k, 0, az * k))
            q = s.loft('팔', [(-27, .5, .5, 2), (-26.2, 6, 6, 2), (-24, 10, 10, 2), (-20.5, 11.8, 11.8, 2), (-10, 10, 10, 2), (0, 9, 9, 2), (4, 5.5, 5.5, 2), (5, .5, .5, 2)], mat=skin, smooth=True)
            self._join(q, a, k)
            a.rotation_euler.y = -side * math.radians(24)
            self.arms.append(a)
            g = self._pivot('다리', (0, 0, 0), root, (side * (9.5 if not bean else 11) * k, 0, (legs + 3) * k))
            q = s.loft('다리', [(-legs - 3, 11, 15, 2.6, 0, -2), (-legs - 1, 14.5, 19.5, 2.4, 0, -2.2), (-legs + 4, 14, 17, 2.2, 0, -1), (-legs + 9, 13, 13, 2, 0, 0), (1, 13, 13, 2, 0, 0), (4, .5, .5, 2, 0, 0)], mat=skin, smooth=True)
            self._join(q, g, k)
            self.legs.append(g)
        self.arm_l, self.arm_r = self.arms
        self.leg_l, self.leg_r = self.legs
        s.put(root, at, turn)
        if s.seconds:
            self._blinks()

    # ---- building ----
    def _pivot(self, name, at, parent=None, local=None):
        e = bpy.data.objects.new(name, None)
        self.s.scene.collection.objects.link(e)
        e.empty_display_size = .001
        e.location = Vector(local if local is not None else at) * self.s.u
        e.parent = parent
        return e

    def _egg(self, name, w, d, h, mat, up=0):
        q = self.s.ball(name, 1, (0, 0, 0), mat)
        q.data.transform(Matrix.Translation((0, 0, up * self.s.u)) @ Matrix.Diagonal((w, d, h, 1)) @ Matrix.Translation((0, 0, -.5 * self.s.u)))
        return q

    def _join(self, ob, parent, k):
        """Built at height 100 round its own pivot, scaled to the wanted height."""
        ob.data.transform(Matrix.Scale(k, 4) @ (Matrix.Translation(ob.location) @ ob.rotation_euler.to_matrix().to_4x4()))
        ob.location, ob.rotation_euler = (0, 0, 0), (0, 0, 0)
        ob.parent = parent
        return ob

    def _ears(self, kind, head, skin, soft, hw, hh, k):
        s = self.s
        for side in (-1, 1):
            if kind == 'bear':
                a, b = self._egg('귀', 17, 8.5, 16.5, skin), self._egg('귓속', 10.5, 3.6, 10.5, soft)
                a.location, b.location = Vector((side * hw * .36, 1, hh * .92)) * s.u, Vector((side * hw * .36, -2.6, hh * .92)) * s.u
            elif kind == 'cat':
                a = s.loft('귀', [(-6, 15, 8, 2), (0, 17.5, 8.5, 2), (6, 13.5, 7, 2), (12, 7.5, 4.6, 2), (15.5, 3.4, 2.4, 2), (16.8, .4, .4, 2)], mat=skin, smooth=True)
                b = s.loft('귓속', [(-2, 9, 2.4, 2), (1, 10, 2.5, 2), (6, 7.2, 2.2, 2), (10, 3.2, 1.4, 2), (12, .4, .4, 2)], mat=soft, smooth=True)
                a.location, b.location = Vector((side * hw * .31, 1, hh * .82)) * s.u, Vector((side * hw * .31, -3.4, hh * .84)) * s.u
                a.rotation_euler.y = b.rotation_euler.y = side * .22
            elif kind == 'rabbit':
                a, b = self._egg('귀', 12.5, 7.5, 42, skin, 17), self._egg('귓속', 7, 2.4, 31, soft, 18.5)
                a.location, b.location = Vector((side * hw * .2, 1, hh * .9)) * s.u, Vector((side * hw * .2, -2.7, hh * .9)) * s.u
                a.rotation_euler.y = b.rotation_euler.y = side * .16
            else:
                return
            e = self._pivot('귀', (0, 0, 0), head, tuple(a.location / s.u * k))
            for q in (a, b):
                q.location -= Vector(e.location) / k
                self._join(q, e, k)
            setattr(self, 'ear_l' if side < 0 else 'ear_r', e)

    def wear(self, thing, on='head', at=(0, 0, 0)):
        """Hat, bag, sign, cup: at in studio units from the middle of the head, from the foot of the torso, or from the hand."""
        par = {'head': self.head, 'torso': self.torso, 'hand_l': self.arm_l, 'hand_r': self.arm_r}[on]
        thing.parent = par
        thing.location = Vector(at) * self.s.u + (Vector((0, 0, -22 * self.u * self.s.u)) if on.startswith('hand') else Vector())
        return thing

    # ---- acting ----
    def _blinks(self, every=2.7):
        t, i = 1.1, 0
        while t < self.s.seconds - .3:
            for e in self.eyes:
                self.s._track(e, 'scale', lambda x, t=t: Vector((1, 1, 1 - .93 * max(0, 1 - abs(x - t - .07) / .075))), 'mul')
            i += 1
            t += every * (.75 + .5 * ((i * 7919) % 10) / 10)

    @staticmethod
    def _hump(t, a, b, soft=.3):
        """0 -> 1 -> 0 with soft ends."""
        g = ease('glide')
        return g((t - a) / soft) * (1 - g((t - b + soft) / soft))

    def _rot(self, ob, fn):
        return self.s._track(ob, 'rotation_euler', lambda t: Vector([math.radians(v) for v in fn(t)]))

    def idle(self, breath=1.):
        """Breathing and a little sway over the whole film, in whole cycles (loops)."""
        T = self.s.seconds
        n = max(1, round(T / 2.6))
        w = lambda t, p=0.: math.sin(2 * math.pi * (n * t / T + p))
        self.s._track(self.torso, 'scale', lambda t: Vector((1 + .008 * breath * w(t), 1 + .008 * breath * w(t), 1 + .018 * breath * w(t, .02))), 'mul')
        self._rot(self.head, lambda t: (1.2 * w(t, -.1) * breath, 0, 0))
        for a, sd in zip(self.arms, (-1, 1)):
            self._rot(a, lambda t, sd=sd: (0, -sd * 2.2 * (1 + w(t, -.12)) * breath, 0))
        return self

    def wave(self, time, hand='right', times=None):
        """Hello: the arm goes up, the hand swings, the head leans in. 'right' is the figure's own right hand (on the left in the picture)."""
        a, b = time
        i = 0 if hand == 'right' else 1
        sd = -1 if i == 0 else 1
        n = times or max(2, round((b - a - .7) / .42))
        f = lambda t: self._hump(t, a, b, .42)
        self._rot(self.arms[i], lambda t: (0, -sd * (84 * f(t) + 16 * math.sin(2 * math.pi * n * min(1, max(0, (t - a - .35) / (b - a - .7)))) * f(t)), 0))
        self._rot(self.head, lambda t: (0, -sd * 7 * f(t - .08), 0))
        self._rot(self.torso, lambda t: (0, -sd * 4 * f(t), 0))
        return self

    def nod(self, t0, times=2, deg=13):
        d = .42 * times
        self._rot(self.head, lambda t: (deg * abs(math.sin(math.pi * times * (t - t0) / d)) if t0 < t < t0 + d else 0, 0, 0))
        return self

    def shake(self, t0, times=2, deg=20):
        d = .5 * times
        self._rot(self.head, lambda t: (0, 0, deg * math.sin(2 * math.pi * times * (t - t0) / d) * math.sin(math.pi * (t - t0) / d) if t0 < t < t0 + d else 0))
        return self

    def look(self, time, turn=0, up=0):
        """Head (and a little the body) turns to there and back."""
        f = lambda t: self._hump(t, *time, .38)
        self._rot(self.head, lambda t: (-up * f(t), 0, turn * .75 * f(t)))
        self._rot(self.torso, lambda t: (0, 0, turn * .25 * f(t - .07)))
        return self

    def jump(self, t0, high=None, length=.62, arms=True, turn=0):
        """Crouch, take off, land with weight, settle. t0 = begin of the crouch; about 1.5 s in all."""
        H, k = (high or .34 * self.h) * self.s.u, self.s
        up, dn = t0 + .30, t0 + .30 + length
        air = lambda t: 4 * (t - up) / length * (1 - (t - up) / length) if up < t < dn else 0

        def squash(t):
            if t < t0:
                return 0
            if t < up:
                u = (t - t0) / (up - t0)
                return .20 * math.sin(math.pi * min(1, u * .62) / 1.24 * 2) if u < .75 else .20 * (1 - (u - .75) / .25) ** 1 * .95 - .08 * (u - .75) / .25
            if t < dn:
                return -.08 * (1 - (t - up) / length)
            v = t - dn
            return .22 * math.exp(-7 * v) * math.cos(15 * v) * min(1, v / .05)
        k._track(self.root, 'location', lambda t: Vector((0, 0, H * air(t))))
        k._track(self.root, 'scale', lambda t: Vector((1 + .55 * squash(t), 1 + .55 * squash(t), 1 - squash(t))), 'mul')
        if turn:
            k._track(self.root, 'rotation_euler', lambda t: Vector((0, 0, math.radians(turn) * ease('even')((t - up) / length))))
        if arms:
            f = lambda t: self._hump(t, up - .06, dn + .12, .24) - .35 * self._hump(t, t0, up + .05, .14)
            for a, sd in zip(self.arms, (-1, 1)):
                self._rot(a, lambda t, sd=sd: (0, -sd * 105 * f(t), 0))
        for g, sd in zip(self.legs, (-1, 1)):
            self._rot(g, lambda t, sd=sd: (0, -sd * 14 * air(t), 0))
        return self

    def walk(self, time, to, steps=None):
        """Walks from where it stands to `to` = (x, y), turning into the direction first and back to the front at the end. Feet do not slide."""
        a, b = time
        s, start = self.s, Vector(self.root.location) / self.s.u
        d = Vector((to[0] - start.x, to[1] - start.y))
        n = steps or max(2, round(d.length / (.24 * self.h)))
        face = math.degrees(math.atan2(d.x, -d.y)) - math.degrees(self.root.rotation_euler.z)
        face = (face + 180) % 360 - 180
        turn = .35
        g = lambda t: min(1, max(0, (t - a - turn * .6) / (b - a - turn * 1.2)))
        e = lambda t: g(t) - math.sin(2 * math.pi * g(t)) / (2 * math.pi) * .35
        ph = lambda t: math.pi * n * e(t)
        on = lambda t: self._hump(t, a + .15, b - .1, .25)
        s._track(self.root, 'location', lambda t: Vector((d.x, d.y, 0)) * e(t) * s.u + Vector((0, 0, abs(math.sin(ph(t))) * .035 * self.h * s.u * on(t))))
        self._rot(self.root, lambda t: (0, 0, face * (ease('even')((t - a) / turn) - ease('even')((t - b + turn) / turn))))
        swing = math.degrees(math.asin(min(.8, d.length / n / 2 / (16 * self.u + .1))))
        for g_, sd in zip(self.legs, (-1, 1)):
            self._rot(g_, lambda t, sd=sd: (min(38, swing) * math.cos(ph(t)) * sd * on(t), 0, 0))
        for q, sd in zip(self.arms, (-1, 1)):
            self._rot(q, lambda t, sd=sd: (-30 * math.cos(ph(t)) * sd * on(t), 0, 0))
        self._rot(self.torso, lambda t: (4 * on(t), 4.5 * math.sin(ph(t) + math.pi / 2) * on(t), 0))
        return self

    def point(self, time, side='left', up=80):
        """The arm stretches out to the side (of the picture) and holds: at a product, a headline, a number. The head looks along."""
        i = 0 if side == 'left' else 1
        sd = -1 if i == 0 else 1
        f = lambda t: self._hump(t, *time, .36)
        self._rot(self.arms[i], lambda t: (0, -sd * (up - 14) * f(t) - sd * 7 * math.sin(9 * max(0, t - time[0] - .3)) * math.exp(-5 * max(0, t - time[0] - .3)) * f(t), 0))
        self._rot(self.head, lambda t: (0, sd * 5 * f(t), sd * 26 * f(t + .06)))
        self._rot(self.torso, lambda t: (0, sd * 5 * f(t), sd * 7 * f(t)))
        return self


# ---- drawn looks ----
def toon(s, thing, light=(-.5, -.6, .65), steps=((.0, .62), (.42, 1.)), line=.007, ink='#1D1A24', tint='#5A4B8A', small=.14):
    """Flat colours with a hard shadow edge and an ink line around everything, from the colours the parts already have; same result in Cycles and EEVEE, no lights needed.
    steps: (from brightness, how bright). line: thickness as a share of the thing's size, 0 = none; parts under `small` of the size (eyes, buttons) get none. Several figures: call it for each one. Use tone('plain') and a flat background with it."""
    lo, hi = s.bounds(thing)
    size = max(b - a for a, b in zip(lo, hi)) * s.u
    d = Vector(light).normalized()
    done = {}
    outline = bpy.data.materials.new('선')
    if not outline.node_tree:
        outline.use_nodes = True
    t = outline.node_tree
    t.nodes.clear()
    n = Nodes(t)
    back = n('NewGeometry').outputs['Backfacing']
    seen = n('LightPath').outputs['Is Camera Ray']
    show = n.math('MULTIPLY', n.math('SUBTRACT', 1, back), 1)
    t.links.new(n('MixShader', in0=n.math('MULTIPLY', show, seen), in1=n('BsdfTransparent').outputs[0], in2=n('Emission', Color=lin(ink)).outputs[0]).outputs[0], n('OutputMaterial').inputs[0])
    for o in s.parts(thing):
        own = max(o.dimensions)
        for i, m in enumerate(o.data.materials):
            if m is None:
                continue
            if m not in done:
                c = shader(m).inputs['Base Color'].default_value if any(q.type == 'BSDF_PRINCIPLED' for q in m.node_tree.nodes) else (1, 1, 1, 1)
                if shader(m).inputs['Emission Strength'].default_value > .5:
                    c = shader(m).inputs['Emission Color'].default_value
                q = bpy.data.materials.new('그림 ' + m.name)
                if not q.node_tree:
                    q.use_nodes = True
                t = q.node_tree
                t.nodes.clear()
                n = Nodes(t)
                f = n.math('MULTIPLY_ADD', n('VectorMath', operation='DOT_PRODUCT', in0=n('NewGeometry').outputs['Normal'], in1=tuple(d)).outputs['Value'], .5, .5)
                dark = n.mix(.35, tuple(c), n.mix(1., tuple(c), lin(tint), 'MULTIPLY'))
                stops = steps
                col = n.mix(n.ramp(f, [(p, 0. if j == 0 else (j / (len(stops) - 1))) for j, (p, _) in enumerate(stops)], 'CONSTANT'), n.mix(1 - steps[0][1], tuple(c), dark), tuple(c))
                t.links.new(n('Emission', Color=col).outputs[0], n('OutputMaterial').inputs[0])
                done[m] = q
            o.data.materials[i] = done[m]
        if line and own > size * small:
            o.data.materials.append(outline)
            m = o.modifiers.new('선', 'SOLIDIFY')
            m.thickness, m.offset, m.use_flip_normals, m.use_rim = min(size * line, own * .05), 1, True, False
            m.material_offset = len(o.data.materials) - 1
    return thing
