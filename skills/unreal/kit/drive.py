"""Cars on a road: a driving path, wheels that turn with the distance, the body that leans, and cameras fixed to the car, chasing it or standing by the road."""
from .base import *
def ease(t): return t * t * (3 - 2 * t)
class Path:
    """A smooth line through points [(x, y, z), …]; at(d) gives place, heading, pitch and bend after d centimetres."""
    def __init__(self, pts, step=50):
        P = [pts[0]] + list(pts) + [pts[-1]]; self.p = []
        for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
            n = max(2, int(math.dist(b, c) / step))
            for i in range(n): t = i / n; self.p.append([.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in range(3)])
        self.p.append(list(pts[-1])); self.d = [0]
        for a, b in zip(self.p, self.p[1:]): self.d.append(self.d[-1] + math.dist(a, b))
        self.length = self.d[-1]
    def pos(self, d):
        import bisect
        d = max(0, min(self.length - .01, d)); i = bisect.bisect_right(self.d, d) - 1; t = (d - self.d[i]) / max(1e-6, self.d[i + 1] - self.d[i]); return [x + (y - x) * t for x, y in zip(self.p[i], self.p[i + 1])]
    def at(self, d, base=140):
        a, b = self.pos(d - base), self.pos(d + base); h = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])); q = self.pos(d); g = math.hypot(b[0] - a[0], b[1] - a[1]); e, f = self.pos(d + 3 * base), self.pos(d - 3 * base)
        turn = (math.degrees(math.atan2(e[1] - q[1], e[0] - q[0]) - math.atan2(q[1] - f[1], q[0] - f[0])) + 180) % 360 - 180; return q, h, math.degrees(math.atan2(b[2] - a[2], g)), turn
class Keys:
    """Transform keys for actors of a film. One section per actor for the whole film (several would be averaged); at a cut the last value is held, so nothing smears into the next shot."""
    def __init__(self, film): self.f, self.last, self.sec = film, {}, {}
    def channels(self, actor):
        k = actor.get_path_name()
        if k not in self.sec: b = self.f.bind(actor); tr = b.add_track(unreal.MovieScene3DTransformTrack); s = tr.add_section(); s.set_range(0, 100000); self.sec[k] = s.get_all_channels(); q = actor.get_actor_scale3d(); [c.set_default(v) for c, v in zip(self.sec[k][6:9], (q.x, q.y, q.z))]
        return self.sec[k]
    def key(self, ch, frame, values, last=False):
        """frame may be a fraction. The open shutter reaches half a frame back, so a shot's keys begin and end half a frame before its cut."""
        n = math.floor(frame + 1e-6); q = max(0.0, frame - n)
        for c, v in zip(ch, values): c.add_key(unreal.FrameNumber(n), float(v), round(q, 3), unreal.MovieSceneTimeUnit.DISPLAY_RATE, unreal.MovieSceneKeyInterpolation.CONSTANT if last else unreal.MovieSceneKeyInterpolation.LINEAR)
    def write(self, ch, frame, at, rot, key, last=False):
        yaw = rot.yaw; l = self.last.get(key); yaw += 360 * round((l - yaw) / 360) if l is not None else 0; self.last[key] = yaw; self.key(ch, frame, (*at, rot.roll, rot.pitch, yaw), last)
class Drive:
    """One car on one path through a film. dist(t) = centimetres travelled at second t of the film."""
    def __init__(self, film, car, path, seed=3):
        import random
        self.f, self.car, self.path, self.k = film, car, path, Keys(film); r = random.Random(seed); self.n = [(r.uniform(.8, 5), r.uniform(0, 6)) for _ in range(9)]
    def shake(self, t, i, size): return size * sum(math.sin(t * a * 2.1 + b) for a, b in self.n[i:i + 3]) / 3
    def place(self, d, side=0, t=0):
        q, h, p, turn = self.path.at(d); a = math.radians(h); return [q[0] - math.sin(a) * side, q[1] + math.cos(a) * side, q[2] + self.shake(t, 0, .35)], R(p + self.shake(t, 2, .12), h, -turn * .06 + self.shake(t, 4, .15))
    def run(self, t0, t1, dist, side=0, every=1):
        """Keys the body and the wheels between two seconds of the film."""
        F = self.f.fps; f0, f1 = round(t0 * F), round(t1 * F); b = self.k.channels(self.car.body); W = [(self.k.channels(h), c, r) for h, c, r in self.car.wheels.values()]
        for f in [f0 - .5, *range(f0, f1, every), f1 - .52]:
            t = f / F; d = dist(t); at, rot = self.place(d, side(t) if callable(side) else side, t); self.k.write(b, f, at, rot, "body" + str(f0), f == f1 - .52)
            for ch, c, r in W:
                self.k.key(ch, f, (*c, 0, -math.degrees(d / r), 0), f == f1 - .52)
    def camera(self, cam, t0, t1, at, to, dist, side=0, hand=0.0, focus=True):
        """at(t), to(t): in the car's own space (x ahead, y right, z up) unless they return ('world', (x, y, z)). hand: how much the operator's hand shows."""
        F = self.f.fps; f0, f1 = round(t0 * F), round(t1 * F); ch = self.k.channels(cam); foc = []
        def world(v, t):
            if v[0] == "world": return list(v[1])
            q, h, p, _ = self.path.at(dist(t)); s = side(t) if callable(side) else side; a = math.radians(h); x, y, z = v; y += s; return [q[0] + math.cos(a) * x - math.sin(a) * y, q[1] + math.sin(a) * x + math.cos(a) * y, q[2] + z]
        for f in [f0 - .5, *range(f0, f1), f1 - .52]:
            t = f / F; A, B = world(at(t - t0), t), world(to(t - t0), t); A = [v + self.shake(t, 1 + i, hand) for i, v in enumerate(A)]; rot = unreal.MathLibrary.find_look_at_rotation(V(A), V(B)); rot = R(rot.pitch + self.shake(t * .7, 3, hand * .05), rot.yaw + self.shake(t * .7, 5, hand * .05), self.shake(t * .5, 6, hand * .04)); self.k.write(ch, f, A, rot, cam.get_actor_label() + str(f0), f == f1 - .52); foc.append(math.dist(A, B))
        c = cam.get_cine_camera_component(); fs = c.focus_settings; put(fs, focus_method=unreal.CameraFocusMethod.MANUAL, manual_focus_distance=sorted(foc)[len(foc) // 2]); c.set_editor_property("focus_settings", fs)
