"""Camera: say what should fill the picture and from where; distance and shift are solved."""
import math
import bpy
import numpy as np
from mathutils import Euler, Vector
from light import direction


class Camera:
    def camera(self, thing=None, lens=85, turn=0, up=6, fill=.7, place=(.5, .5), straight=None, fstop=None, focus=None,
               time=None, to=None, ease='glide', name=None, flat=False):
        """turn 0 = front, 30 = seen from its right; up = degrees from above; fill = share of the picture's height or width the thing takes, whichever is tighter.
        place = where its middle sits (0,0 = left bottom); (.68, .5) leaves room for words on the left.
        straight keeps upright lines upright (default up to 25 degrees). fstop: 2 very soft background, 8 product, 0 all sharp. focus: what is sharp.
        flat=True: no perspective (isometric scenes with turn=45, up=35; icons, maps, plans).
        Film: time=(from, to) in seconds makes this one shot, to={'turn': 40, 'fill': .8} is where the move ends. Call it again for the next shot."""
        thing = thing if thing is not None else getattr(self, '_subject', None) or self._own()
        for old in [q for q in self.shots if time is None or q[0] == time[0]]:      # said again: the new one counts
            self.shots.remove(old)
            bpy.data.objects.remove(old[2])
        a = dict(lens=lens, turn=turn, up=up, fill=fill, place=place)
        pts = self.points(thing) if thing else []
        if not len(pts):
            raise ValueError('nothing to frame: build something first, or name the thing, camera(thing)')
        straight = not flat and (abs(up) <= 25 if straight is None else straight)
        self._flat = flat
        cd = bpy.data.cameras.new(name or f'camera {len(self.shots) + 1}')
        ob = bpy.data.objects.new(cd.name, cd)
        self.scene.collection.objects.link(ob)
        p0 = self._solve(pts, straight, **a)
        foc = self.points(focus) if focus is not None else pts
        self._apply(ob, p0, foc, fstop)
        cd.clip_start, cd.clip_end = p0['dist'] * .01, p0['dist'] * 200
        t = time or (0, self.seconds)
        if to:
            tgt = to.pop('thing', None) if isinstance(to, dict) else None
            p1 = self._solve(self.points(tgt) if tgt is not None else pts, straight, **{**a, **to})
            from motion import _bags, ease as E
            f0, f1 = round(self.frame(t[0])), round(self.frame(t[1]))
            for f in range(f0 - 1, f1 + 2):
                k = E(ease)(min(1, max(0, (f - f0) / max(1, f1 - f0))))
                q = {n: p0[n] + (p1[n] - p0[n]) * k for n in ('turn', 'up', 'sx', 'sy', 'lens', 'scale')}
                q['dist'] = math.exp(math.log(p0['dist']) + (math.log(p1['dist']) - math.log(p0['dist'])) * k)
                q['c'], q['straight'] = p0['c'].lerp(p1['c'], k), straight
                self._apply(ob, q, foc if tgt is None else None, fstop, dist=None if tgt is None else q['dist'])
                for d, path in ((ob, 'location'), (ob, 'rotation_euler'), (cd, 'shift_x'), (cd, 'shift_y'), (cd, 'lens'), (cd, 'ortho_scale'), (cd.dof, 'focus_distance')):
                    d.keyframe_insert(path, frame=f)
            for b in _bags(ob) + _bags(cd):
                for fc in b.fcurves:
                    for k in fc.keyframe_points:
                        k.interpolation = 'LINEAR'
        self.shots = sorted(self.shots + [(t[0], t[1], ob)], key=lambda q: q[0])
        self.scene.camera = self.shots[0][2]
        return ob

    def _solve(self, pts, straight, lens, turn, up, fill, place):
        c = Vector((pts.min(0) + pts.max(0)) / 2)
        big = max(self.w, self.h)
        rx, ry = self.w / big, self.h / big
        rot = np.array(self._rot(turn, up, straight).to_matrix())
        q = (pts - np.array(c)) @ rot                               # x right, y up, z towards the camera
        e = math.radians(up)

        if self._flat:
            x0, y0, x1, y1 = *q[:, :2].min(0), *q[:, :2].max(0)
            k = max((x1 - x0) / rx, (y1 - y0) / ry) / fill
            return dict(c=c, dist=3 * float(np.linalg.norm(np.ptp(q, 0))) + 1e-6, turn=turn, up=up, lens=lens, straight=False, scale=k,
                        sx=(x0 + x1) / 2 / k - (place[0] - .5) * rx, sy=(y0 + y1) / 2 / k - (place[1] - .5) * ry)

        def seen(dist):
            cy, cz = (dist * math.sin(e), dist * math.cos(e)) if straight else (0, dist)
            z = np.maximum(cz - q[:, 2], 1e-9)
            x, y = q[:, 0] / z * lens / 36, (q[:, 1] - cy) / z * lens / 36
            return x.min(), x.max(), y.min(), y.max()
        lo = (q[:, 2].max() + 1e-6) * 1.02 if straight is False else (max(q[:, 2].max(), 1e-9) / max(math.cos(e), .2)) * 1.02
        hi = lo * 4000 + 1e-3
        for _ in range(80):
            m = math.sqrt(lo * hi)
            x0, x1, y0, y1 = seen(m)
            if max((x1 - x0) / rx, (y1 - y0) / ry) > fill:
                lo = m
            else:
                hi = m
        x0, x1, y0, y1 = seen(hi)
        return dict(c=c, dist=hi, turn=turn, up=up, lens=lens, straight=straight, scale=1.,
                    sx=(x0 + x1) / 2 - (place[0] - .5) * rx, sy=(y0 + y1) / 2 - (place[1] - .5) * ry)

    @staticmethod
    def _rot(turn, up, straight):
        return Euler((math.radians(90 if straight else 90 - up), 0, math.radians(turn)))

    def _apply(self, ob, p, foc, fstop, dist=None):
        cd = ob.data
        ob.location = p['c'] + direction(p['turn'], p['up']) * p['dist']
        ob.rotation_euler = self._rot(p['turn'], p['up'], p['straight'])
        cd.lens, cd.shift_x, cd.shift_y, cd.sensor_width = p['lens'], p['sx'], p['sy'], 36
        cd.type, cd.ortho_scale = ('ORTHO', p['scale']) if self._flat else ('PERSP', 1.)
        cd.dof.use_dof = fstop != 0 and not self._flat
        cd.dof.aperture_fstop = fstop or 11
        cd.dof.aperture_blades = 0
        if foc is not None:
            axis = np.array(ob.rotation_euler.to_matrix() @ Vector((0, 0, -1)))
            z = (foc - np.array(ob.location)) @ axis
            dist = z.min() + (z.max() - z.min()) * .22
        cd.dof.focus_distance = max(dist, 1e-6)
