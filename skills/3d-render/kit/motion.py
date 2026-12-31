"""Movement in seconds. Moves on one thing add up (a turntable may also float); all is written as keys when the scene is rendered or saved.
The scene as built is the rest position; every move starts from it or ends in it."""
import math
import numpy as np
from mathutils import Vector


def _bezier(x1, y1, x2, y2):
    def f(u):
        if u <= 0 or u >= 1:
            return float(u >= 1)
        a, b = 0., 1.
        for _ in range(40):
            m = (a + b) / 2
            if 3 * (1 - m) ** 2 * m * x1 + 3 * (1 - m) * m * m * x2 + m ** 3 < u:
                a = m
            else:
                b = m
        return 3 * (1 - m) ** 2 * m * y1 + 3 * (1 - m) * m * m * y2 + m ** 3
    return f


def _spring(damp, waves):
    def f(u):
        if u <= 0 or u >= 1:
            return float(u >= 1)
        w = 2 * math.pi * waves
        k = damp / math.sqrt(1 - damp * damp) * w
        g = lambda v: 1 - math.exp(-k * v) * (math.cos(w * v) + k / w * math.sin(w * v))
        return g(u) + (1 - g(1)) * u ** 4
    return f


def _bounce(u):
    """Falls, touches down, two smaller hops."""
    if u <= 0 or u >= 1:
        return float(u >= 1)
    for a, b, h in ((-.46, .46, 1), (.46, .78, .11), (.78, .95, .018), (.95, 1.0001, 0)):
        if a <= u < b:
            m, r = (a + b) / 2, (b - a) / 2
            return 1 - h * (1 - ((u - m) / r) ** 2)
    return 1.


EASE = {'glide': _bezier(.55, 0, .12, 1), 'even': _bezier(.42, 0, .58, 1), 'land': _bezier(.14, .9, .25, 1), 'launch': _bezier(.65, 0, .9, .25),
        'snap': _bezier(.85, 0, .08, 1), 'windup': _bezier(.52, -.42, .16, 1.0), 'heavy': _spring(.78, 1.1), 'settle': _spring(.5, 1.7), 'springy': _spring(.26, 2.8),
        'drop': _bounce, 'line': lambda u: min(1., max(0., u)), 'cut': lambda u: float(u >= 1)}


def _bags(owner):
    """What holds the f-curves of an ID, in Blender 4 and 5."""
    a = owner.animation_data.action
    return [a] if hasattr(a, 'fcurves') else [b for l in a.layers for s in l.strips for b in s.channelbags]


def ease(e):
    return e if callable(e) else EASE[e]


class Motion:
    # ---- the base: values over time ----
    def _track(self, ob, path, fn, mode='add'):
        self._keys.setdefault((ob, path), []).append((mode, fn))
        return ob

    def _ramp(self, time, e):
        t0, t1 = time
        g = ease(e)
        return lambda t: g((t - t0) / max(1e-6, t1 - t0))

    def key(self, owner, path, points, ease='glide'):
        """Anything Blender can animate: s.key(light.data, 'energy', [(0, 0), (1.5, 40), (3, 10, 'land')]).
        Values as Blender has them; a third entry is the easing that leads to that point ('cut' = jumps there, for a change on a cut)."""
        pts = [(p[0], p[1], p[2] if len(p) > 2 else ease) for p in points]

        def f(t):
            if t <= pts[0][0]:
                return pts[0][1]
            for (a, x, _), (b, y, e) in zip(pts, pts[1:]):
                if t < b:
                    k = self._ramp((a, b), e)(t)
                    return x + (y - x) * k if isinstance(x, (int, float)) else tuple(p + (q - p) * k for p, q in zip(x, y))
            return pts[-1][1]
        return self._track(owner, path, f, 'set')

    def follow(self, owner, path, fn):
        """A value from your own function of the time in seconds."""
        return self._track(owner, path, fn, 'set')

    # ---- objects ----
    def move(self, ob, time, by=None, frm=None, ease='glide', back=False):
        """by: goes that far and stays there. frm: comes in from that offset to where it stands. Studio units.
        Lift something before it travels, and let the parts of it arrive one after the other."""
        g, d = self._ramp(time, ease), Vector(by if by is not None else frm) * self.u
        return self._track(ob, 'location', (lambda t: d * g(t)) if by is not None else (lambda t: d * (1 - g(t))))

    def turn(self, ob, time, deg=None, frm=None, ease='glide'):
        """Degrees around z, or (x, y, z)."""
        v = deg if deg is not None else frm
        d, g = Vector([math.radians(a) for a in (v if isinstance(v, (tuple, list)) else (0, 0, v))]), self._ramp(time, ease)
        return self._track(ob, 'rotation_euler', (lambda t: d * g(t)) if deg is not None else (lambda t: d * (g(t) - 1)))

    def grow(self, ob, time, frm=0., to=1., ease='settle'):
        """Size, as a share of the finished size; number or (x, y, z)."""
        a, b = (Vector(v if isinstance(v, (tuple, list)) else (v,) * 3) for v in (frm, to))
        g = self._ramp(time, ease)
        return self._track(ob, 'scale', lambda t: a.lerp(b, g(t)) if 0 <= g(t) <= 1 else a + (b - a) * g(t), 'mul')

    def drop(self, ob, time, height, ease='drop', squash=.0):
        """Falls onto its place from `height`; squash for soft things."""
        self.move(ob, time, frm=(0, 0, height), ease=ease)
        if squash:
            hit = time[0] + (time[1] - time[0]) * .46
            f = lambda t: math.exp(-9 * (t - hit)) * math.cos(26 * (t - hit)) * squash if t > hit else 0
            self._track(ob, 'scale', lambda t: Vector((1 + f(t) * .5, 1 + f(t) * .5, 1 - f(t))), 'mul')
        return ob

    def jump(self, ob, t, by=None, deg=None):
        """Stands somewhere else from the cut at t on: by = offset in studio units, deg = turned by."""
        at = t - 2e-4                                                   # so that the first picture at or after t has it
        if by is not None:
            self.move(ob, (at, at + 1e-4), by=by, ease='cut')
        if deg is not None:
            self.turn(ob, (at, at + 1e-4), deg, ease='cut')
        return ob

    def spin(self, ob, turns=1, axis='z', time=None):
        """Even turning. Without time over the whole film, so that whole turns make a loop without a jump."""
        t0, t1 = time or (0, self.seconds)
        d = Vector([2 * math.pi * turns * (a == axis) for a in 'xyz'])
        return self._track(ob, 'rotation_euler', lambda t: d * ((t - t0) / (t1 - t0) if time is None else min(1, max(0, (t - t0) / (t1 - t0)))))

    def hover(self, ob, up=0., tilt=0., cycles=1, phase=0.):
        """Floats softly: up in studio units, tilt in degrees. Whole cycles loop."""
        w = lambda t, p, c=cycles: math.sin(2 * math.pi * (c * t / self.seconds + phase + p))
        self._track(ob, 'location', lambda t: Vector((0, 0, up * self.u * w(t, 0))))
        return self._track(ob, 'rotation_euler', lambda t: Vector((math.radians(tilt) * w(t, .21), math.radians(tilt) * .7 * w(t, .43), 0))) if tilt else ob

    def show(self, ob, on=0., off=1e9):
        """Visible only from on to off, or in several stretches: s.show(ob, [(0, 1.2), (3.6, 5)])."""
        spans = on if isinstance(on, (list, tuple)) else [(on, off)]
        for o in self.tree(ob):
            self._track(o, 'hide_render', lambda t: not any(a - 1e-6 <= t < b - 1e-6 for a, b in spans), 'set')
        return ob

    def one_by_one(self, things, start, step, length, move, *args, **kw):
        """The same move on many things, each a little later: s.one_by_one(letters, .2, .06, .8, s.move, frm=(0, 0, 40), ease='settle')."""
        for i, o in enumerate(things):
            move(o, (start + i * step, start + i * step + length), *args, **kw)
        return things

    # ---- light ----
    def light_move(self, name, time, turn=None, up=None, power=None, ease='glide'):
        """A studio light travels around the subject (turn=(from, to)) or changes: power=(from, to) as a share of its strength."""
        from light import direction
        L = self.lights[name]
        g = self._ramp(time, ease)
        if turn or up:
            v = L.location - self._c
            r = v.length
            t0, u0 = math.degrees(math.atan2(v.x, -v.y)), math.degrees(math.asin(v.z / r))
            turn, up = turn or (t0, t0), up or (u0, u0)

            def d(t):
                k = g(t)
                return direction(turn[0] + (turn[1] - turn[0]) * k, up[0] + (up[1] - up[0]) * k)
            self._track(L, 'location', lambda t: self._c + d(t) * r, 'set')
            self._track(L, 'rotation_quaternion', lambda t: d(t).to_track_quat('Z', 'Y'), 'set')
            L.rotation_mode = 'QUATERNION'
        if power:
            e = L.data.energy
            self._track(L.data, 'energy', lambda t: e * (power[0] + (power[1] - power[0]) * g(t)), 'set')
        return L

    # ---- writing the keys ----
    def bake(self):
        """Write all moves as keys. Called by render(), look() and save()."""
        at = {f: f for f in range(0, self.scene.frame_end + 2)}         # key -> the frame whose value it takes
        for start, _, _ in self.shots[1:]:                              # a jump on a cut must not smear into either shot: up to the cut the last picture holds, from it on the first
            f0 = math.ceil(self.frame(start) - 1e-4)                    # the first picture of the new shot, as _camera_at has it
            at[f0 - .51], at[f0 - .49] = f0 - 1, f0
        frames = sorted(at)
        for (ob, path), tracks in self._keys.items():
            base = getattr(ob, path)
            base = base.copy() if hasattr(base, 'copy') else base
            self._base[(ob, path)] = base
            rows = []
            for f in frames:
                t, v = (at[f] - 1) / self.fps, base
                for mode, fn in tracks:
                    q = fn(t)
                    if mode == 'set':
                        v = q
                    elif mode == 'mul':
                        v = Vector(a * b for a, b in zip(v, q))
                    else:
                        v = Vector(v) + Vector(q)
                rows.append(tuple(v) if hasattr(v, '__len__') else (float(v),))
            ob.keyframe_insert(path, frame=0)
            full, v = ob.path_from_id(path), np.array(rows)
            for fc in [c for b in _bags(ob.id_data) for c in b.fcurves if c.data_path == full]:
                y = v[:, fc.array_index]
                keep = np.ones(len(y), bool)                            # nothing between two equal neighbours
                keep[1:-1] = (np.abs(y[1:-1] - y[:-2]) > 1e-9) | (np.abs(y[1:-1] - y[2:]) > 1e-9)
                co = np.column_stack([np.array(frames)[keep], y[keep]])
                fc.keyframe_points.add(len(co) - len(fc.keyframe_points))
                fc.keyframe_points.foreach_set('co', co.ravel())
                for k in fc.keyframe_points:
                    k.interpolation = 'LINEAR'
                fc.update()

    def unbake(self):
        """Take the keys away again, so that building can go on from the rest position."""
        for (ob, path), base in self._base.items():
            try:
                full, ad = ob.path_from_id(path), ob.id_data.animation_data
            except ReferenceError:
                continue
            if ad and ad.action:
                for b in _bags(ob.id_data):
                    for fc in [c for c in b.fcurves if c.data_path == full]:
                        b.fcurves.remove(fc)
            setattr(ob, path, base)
        self._base = {}
